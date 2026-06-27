import sys
import os
import math
import pytest

def find_repo_root():
    current = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    while True:
        if os.path.isdir(os.path.join(current, 'drizzlet')):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    current_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    return os.path.abspath(os.path.join(current_dir, '..', '..'))
repo_root = find_repo_root()
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
from drizzlet.physiology.morphology import Segment, Joint, SkeletonDAG, LimbFactory
from drizzlet.math.quaternion import Quaternion

def test_oracle_fixed_genome_determinism():
    key = 6 | 100 << 4 | 150 << 12 | 200 << 20 | 120 << 28 | 80 << 36 | 1 << 45 | 1 << 46 | 1 << 48 | 1 << 80 | 4 << 82 | 0 << 87 | 1 << 89 | 2 << 93 | 1 << 110 | 0 << 111 | 1 << 113
    dag1 = SkeletonDAG.assemble_spine(key)
    dag1.attach_limbs(key)
    dag2 = SkeletonDAG.assemble_spine(key)
    dag2.attach_limbs(key)
    assert len(dag1.segments) == 48
    assert len(dag1.joints) == 47
    assert len(dag1.segments) == len(dag2.segments)
    assert len(dag1.joints) == len(dag2.joints)
    for name, seg1 in dag1.segments.items():
        assert name in dag2.segments
        seg2 = dag2.segments[name]
        assert seg1.dimensions == seg2.dimensions
        assert seg1.mass == seg2.mass
        assert seg1.position == seg2.position
        assert seg1.orientation == seg2.orientation
        assert seg1.functional_type == seg2.functional_type
    spine_segs = [s for s in dag1.segments if s.startswith('Spine_')]
    assert len(spine_segs) == 6
    head = dag1.segments['Head']
    assert math.isclose(head.w, 100 / 255.0, abs_tol=1e-07)
    assert math.isclose(head.h, 150 / 255.0, abs_tol=1e-07)
    assert math.isclose(head.l, 200 / 255.0, abs_tol=1e-07)
    assert math.isclose(head.mass, 120 / 255.0, abs_tol=1e-07)
    assert 'Tail' in dag1.segments
    assert 'Abdomen' not in dag1.segments

def test_oracle_dag_structure_matches_segments():
    genome_dict = {'N': 4, 'width': 1.0, 'height': 1.0, 'length': 1.5, 'mass': 2.0, 'has_tail': True, 'limb_profiles': [1, 3], 'limb_segment_count': 3, 'limb_width': 0.5, 'limb_height': 0.5, 'limb_length': 0.75, 'limb_mass': 0.4, 'symmetry_mode': {1: 'bilateral', 3: 'radial'}, 'radial_count': {3: 4}, 'functional_types': {1: 'stance', 3: 'sensory'}, 'joint_type': 'spherical'}
    dag = SkeletonDAG.assemble_spine(genome_dict)
    dag.attach_limbs(genome_dict)
    assert len(dag.segments) == 24
    head = dag.segments['Head']
    assert head.parent is None
    assert any((c.name == 'Spine_0' for c in head.children))
    spine_0 = dag.segments['Spine_0']
    assert spine_0.parent is head
    assert any((c.name == 'Spine_1' for c in spine_0.children))
    spine_1 = dag.segments['Spine_1']
    assert spine_1.parent is spine_0
    assert any((c.name == 'Spine_2' for c in spine_1.children))
    assert any((c.name == 'Limb_L_1_0' for c in spine_1.children))
    assert any((c.name == 'Limb_R_1_0' for c in spine_1.children))
    l_0 = dag.segments['Limb_L_1_0']
    l_1 = dag.segments['Limb_L_1_1']
    l_2 = dag.segments['Limb_L_1_2']
    assert l_0.parent is spine_1
    assert l_1.parent is l_0
    assert l_2.parent is l_1
    assert len(l_2.children) == 0

def test_oracle_inertia_tensor_math():
    w, h, l, m = (2.0, 3.0, 4.0, 12.0)
    seg = Segment('Test', w, h, l, mass=m)
    expected_xx = 12.0 / 12.0 * (2.0 ** 2 + 3.0 ** 2)
    expected_yy = 12.0 / 12.0 * (4.0 ** 2 + 3.0 ** 2)
    expected_zz = 12.0 / 12.0 * (4.0 ** 2 + 2.0 ** 2)
    assert math.isclose(seg.inertia_tensor[0][0], expected_xx)
    assert math.isclose(seg.inertia_tensor[1][1], expected_yy)
    assert math.isclose(seg.inertia_tensor[2][2], expected_zz)
    for i in range(3):
        for j in range(3):
            if i != j:
                assert seg.inertia_tensor[i][j] == 0.0
    seg_density = Segment('TestDensity', w, h, l, density=0.5)
    assert math.isclose(seg_density.mass, 12.0)
    assert math.isclose(seg_density.inertia_tensor[0][0], expected_xx)

def test_oracle_swing_twist_limit_boundaries():
    p = Segment('Parent', 1, 1, 1, mass=1)
    c = Segment('Child', 1, 1, 1, mass=1)
    joint = Joint(p, c, joint_type='spherical', theta_max_x=1.0, theta_max_y=0.5, theta_max_z=0.2)
    assert joint.validate_rotation(0.5, 0.2, 0.1) is True
    assert joint.validate_rotation(1.0, 0.0, 0.0) is True
    assert joint.validate_rotation(0.0, 0.5, 0.0) is True
    assert joint.validate_rotation(0.0, 0.0, 0.2) is True
    assert joint.validate_rotation(0.0, 0.0, -0.2) is True
    assert joint.validate_rotation(1.0 + 4.9e-10, 0.0, 0.0) is True
    assert joint.validate_rotation(1.0 + 5.1e-10, 0.0, 0.0) is False
    assert joint.validate_rotation(0.0, 0.0, 0.2 + 9.9e-10) is True
    assert joint.validate_rotation(0.0, 0.0, 0.2 + 1.01e-09) is False
    assert joint.validate_rotation(0.0, 0.0, -0.2 - 9.9e-10) is True
    assert joint.validate_rotation(0.0, 0.0, -0.2 - 1.01e-09) is False
    q_in = Quaternion.from_axis_angle((1.0, 0.0, 0.0), 0.1)
    assert joint.validate_quaternion(q_in) is True
    q_out = Quaternion.from_axis_angle((1.0, 0.0, 0.0), 2.0)
    assert joint.validate_quaternion(q_out) is False
    assert joint.validate_quaternion(q_in, axis=(0, 1, 0)) is True
    assert joint.validate_quaternion(None) is True

def test_oracle_appendage_bilateral_radial_placement():
    genome_bilat = {'N': 2, 'width': 1.0, 'height': 1.0, 'length': 2.0, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 2, 'limb_length': 1.0, 'symmetry_mode': {0: 'bilateral'}, 'functional_types': {0: 'stance'}}
    dag_bilat = SkeletonDAG.assemble_spine(genome_bilat)
    dag_bilat.attach_limbs(genome_bilat)
    l0 = dag_bilat.segments['Limb_L_0_0']
    r0 = dag_bilat.segments['Limb_R_0_0']
    l1 = dag_bilat.segments['Limb_L_0_1']
    r1 = dag_bilat.segments['Limb_R_0_1']
    assert l0.position == (2.0, -1.0, 0.0)
    assert r0.position == (2.0, 1.0, 0.0)
    assert l1.position == (2.0, -2.0, 0.0)
    assert r1.position == (2.0, 2.0, 0.0)
    assert l0.x == r0.x
    assert l0.y == -r0.y
    assert l0.z == r0.z == 0.0
    genome_radial = {'N': 1, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 1, 'limb_length': 2.0, 'symmetry_mode': {0: 'radial'}, 'radial_count': {0: 3}, 'functional_types': {0: 'sensory'}}
    dag_radial = SkeletonDAG.assemble_spine(genome_radial)
    dag_radial.attach_limbs(genome_radial)
    rad0 = dag_radial.segments['Limb_Rad_0_0_0']
    rad1 = dag_radial.segments['Limb_Rad_1_0_0']
    rad2 = dag_radial.segments['Limb_Rad_2_0_0']
    assert math.isclose(rad0.y, 2.0, abs_tol=1e-07)
    assert math.isclose(rad0.z, 0.0, abs_tol=1e-07)
    assert math.isclose(rad1.y, -1.0, abs_tol=1e-07)
    assert math.isclose(rad1.z, math.sqrt(3.0), abs_tol=1e-07)
    assert math.isclose(rad2.y, -1.0, abs_tol=1e-07)
    assert math.isclose(rad2.z, -math.sqrt(3.0), abs_tol=1e-07)

def test_oracle_no_circular_dependency_loops():
    head = Segment('Head', 1, 1, 1, mass=1)
    dag = SkeletonDAG(head)
    s0 = Segment('S0', 1, 1, 1, mass=1)
    s1 = Segment('S1', 1, 1, 1, mass=1)
    dag.add_segment(s0, 'Head')
    dag.add_segment(s1, 'S0')
    dup_s = Segment('S0', 1, 1, 1, mass=1)
    with pytest.raises(ValueError) as exc:
        dag.add_segment(dup_s, 'S1')
    assert 'already exists' in str(exc.value)
    s2 = Segment('S2', 1, 1, 1, mass=1)
    s2.children.append(s0)
    with pytest.raises(ValueError) as exc:
        dag.add_segment(s2, 'S1')
    assert 'already in the DAG' in str(exc.value)
    s2.children.clear()
    del dag.segments['Head']
    s3 = Segment('S3', 1, 1, 1, mass=1)
    s3.children.append(Segment('Head', 1, 1, 1, mass=1))
    with pytest.raises(ValueError) as exc:
        dag.add_segment(s3, 'S1')
    assert 'creating a cycle' in str(exc.value)
    dag.segments['Head'] = head

def test_oracle_full_morphology_pipeline():
    genome = {'N': 5, 'width': 1.2, 'height': 0.8, 'length': 1.6, 'mass': 3.0, 'has_tail': True, 'has_abdomen': True, 'limb_profiles': [0, 2, 4], 'limb_segment_count': 3, 'limb_width': 0.4, 'limb_height': 0.4, 'limb_length': 0.8, 'limb_mass': 0.6, 'symmetry_mode': {0: 'radial', 2: 'bilateral', 4: 'radial'}, 'radial_count': {0: 3, 4: 5}, 'functional_types': {0: 'sensory', 2: 'stance', 4: 'prehensile'}, 'joint_type': 'spherical'}
    dag = SkeletonDAG.assemble_spine(genome)
    dag.attach_limbs(genome)
    assert dag.validate() is True
    assert len(dag.segments) == 37
    assert 'Tail' in dag.segments
    assert 'Abdomen' not in dag.segments
    order = dag.get_segments_in_order()
    assert len(order) == 37
    assert order[0].name == 'Head'
    assert order[1].name == 'Spine_0'
    assert dag.segments['Limb_Rad_0_0_0'].functional_type == 'sensory'
    assert dag.segments['Limb_L_2_0'].functional_type == 'stance'
    assert dag.segments['Limb_Rad_0_4_0'].functional_type == 'prehensile'

def test_oracle_random_genome_decoding_invariants():

    def lcg_generator(seed=12345):
        state = seed
        while True:
            state = (1103515245 * state + 12345) % 2 ** 31
            yield state
    gen = lcg_generator()
    for _ in range(30):
        val = 0
        for shift in (0, 31, 62, 93):
            val |= next(gen) << shift
        val &= 2 ** 128 - 1
        try:
            dag = SkeletonDAG.assemble_spine(val)
            dag.attach_limbs(val)
            assert dag.validate() is True
            assert len(dag.segments) >= 2
            spine_count = len([s for s in dag.segments if s.startswith('Spine_')])
            assert 1 <= spine_count <= 10
            for name, seg in dag.segments.items():
                assert isinstance(seg.x, float)
                assert isinstance(seg.y, float)
                assert isinstance(seg.z, float)
                assert math.isfinite(seg.x)
                assert math.isfinite(seg.y)
                assert math.isfinite(seg.z)
            for joint in dag.joints:
                assert joint.theta_max_x > 0.0
                assert joint.theta_max_y > 0.0
                assert joint.theta_max_z >= 0.0
        except ValueError as e:
            err_msg = str(e)
            assert any((term in err_msg for term in ['positive', 'in [1, 10]', 'must be', 'cannot be']))

def test_spine_edge_cases():
    genome_n1 = {'N': 1, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0}
    dag_n1 = SkeletonDAG.assemble_spine(genome_n1)
    assert len([s for s in dag_n1.segments if s.startswith('Spine_')]) == 1
    assert dag_n1.validate() is True
    genome_n10 = {'N': 10, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0}
    dag_n10 = SkeletonDAG.assemble_spine(genome_n10)
    assert len([s for s in dag_n10.segments if s.startswith('Spine_')]) == 10
    assert dag_n10.validate() is True
    genome_n0 = {'N': 0, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0}
    with pytest.raises(ValueError):
        SkeletonDAG.assemble_spine(genome_n0)
    genome_n11 = {'N': 11, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0}
    with pytest.raises(ValueError):
        SkeletonDAG.assemble_spine(genome_n11)
    genome_none = {'N': None, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0}
    with pytest.raises(ValueError):
        SkeletonDAG.assemble_spine(genome_none)

def test_limb_segment_count_boundaries():
    genome_m1 = {'N': 2, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 1, 'symmetry_mode': {0: 'bilateral'}}
    dag_m1 = SkeletonDAG.assemble_spine(genome_m1)
    dag_m1.attach_limbs(genome_m1)
    assert 'Limb_L_0_0' in dag_m1.segments
    assert 'Limb_L_0_1' not in dag_m1.segments
    genome_m10 = {'N': 2, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 10, 'symmetry_mode': {0: 'bilateral'}}
    dag_m10 = SkeletonDAG.assemble_spine(genome_m10)
    dag_m10.attach_limbs(genome_m10)
    assert 'Limb_L_0_9' in dag_m10.segments
    assert 'Limb_L_0_10' not in dag_m10.segments
    genome_m12 = {'N': 2, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 12, 'symmetry_mode': {0: 'bilateral'}}
    dag_m12 = SkeletonDAG.assemble_spine(genome_m12)
    dag_m12.attach_limbs(genome_m12)
    assert 'Limb_L_0_9' in dag_m12.segments
    assert 'Limb_L_0_10' not in dag_m12.segments
    key_m_default = 2 | 100 << 4 | 100 << 12 | 100 << 20 | 100 << 28 | 1 << 44 | 4 << 82
    dag_default_m_key = SkeletonDAG.assemble_spine(key_m_default)
    dag_default_m_key.attach_limbs(key_m_default)
    assert 'Limb_L_0_3' in dag_default_m_key.segments
    assert 'Limb_L_0_4' not in dag_default_m_key.segments
    genome_default_m_dict = {'N': 2, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0, 'limb_profiles': [0], 'symmetry_mode': {0: 'bilateral'}}
    dag_default_m_dict = SkeletonDAG.assemble_spine(genome_default_m_dict)
    dag_default_m_dict.attach_limbs(genome_default_m_dict)
    assert 'Limb_L_0_1' in dag_default_m_dict.segments
    assert 'Limb_L_0_2' not in dag_default_m_dict.segments
    genome_invalid_m = {'N': 2, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 'invalid', 'symmetry_mode': {0: 'bilateral'}}
    dag_invalid_m = SkeletonDAG.assemble_spine(genome_invalid_m)
    dag_invalid_m.attach_limbs(genome_invalid_m)
    assert 'Limb_L_0_1' in dag_invalid_m.segments
    assert 'Limb_L_0_2' not in dag_invalid_m.segments

def test_segment_degenerate_dimensions():
    with pytest.raises(ValueError):
        Segment('Test', None, 1.0, 1.0, mass=1.0)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, None, 1.0, mass=1.0)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, 1.0, None, mass=1.0)
    with pytest.raises(TypeError):
        Segment('Test', 'invalid', 1.0, 1.0, mass=1.0)
    with pytest.raises(ValueError):
        Segment('Test', 0.0, 1.0, 1.0, mass=1.0)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, -0.5, 1.0, mass=1.0)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, 1.0, 1.0, mass=0.0)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, 1.0, 1.0, mass=-1.0)
    with pytest.raises(TypeError):
        Segment('Test', 1.0, 1.0, 1.0, mass='invalid')
    with pytest.raises(ValueError):
        Segment('Test', 1.0, 1.0, 1.0, density=0.0)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, 1.0, 1.0, density=-1.0)
    with pytest.raises(TypeError):
        Segment('Test', 1.0, 1.0, 1.0, density='invalid')
    with pytest.raises(ValueError) as exc:
        Segment('Test', 1.0, 1.0, 1.0)
    assert 'Either mass or density' in str(exc.value)
    seg = Segment('Test', 2.0, 2.0, 2.0, mass=5.0, density=10.0)
    assert seg.mass == 5.0

def test_joint_limits_validation():
    p = Segment('Parent', 1, 1, 1, mass=1)
    c = Segment('Child', 1, 1, 1, mass=1)
    with pytest.raises(TypeError):
        Joint(p, c, theta_max_x='invalid')
    with pytest.raises(TypeError):
        Joint(p, c, theta_max_y='invalid')
    with pytest.raises(TypeError):
        Joint(p, c, theta_max_z='invalid')
    with pytest.raises(ValueError):
        Joint(p, c, theta_max_x=0.0)
    with pytest.raises(ValueError):
        Joint(p, c, theta_max_x=-0.5)
    with pytest.raises(ValueError):
        Joint(p, c, theta_max_y=0.0)
    with pytest.raises(ValueError):
        Joint(p, c, theta_max_y=-0.5)
    with pytest.raises(ValueError):
        Joint(p, c, theta_max_z=-0.5)
    joint_z0 = Joint(p, c, theta_max_z=0.0)
    assert joint_z0.theta_max_z == 0.0
    hinge = Joint(p, c, joint_type='hinge', theta_max_x=0.5)
    assert hinge.validate_rotation(0.2, 0.0, 0.0) is True
    assert hinge.validate_rotation(0.2, 9.9e-07, 0.0) is True
    assert hinge.validate_rotation(0.2, 1.01e-06, 0.0) is False
    assert hinge.validate_rotation(0.2, -9.9e-07, 0.0) is True
    assert hinge.validate_rotation(0.2, -1.01e-06, 0.0) is False
    assert hinge.validate_rotation(0.2, 0.0, 9.9e-07) is True
    assert hinge.validate_rotation(0.2, 0.0, 1.01e-06) is False
    assert hinge.validate_rotation(0.2, 0.0, -9.9e-07) is True
    assert hinge.validate_rotation(0.2, 0.0, -1.01e-06) is False
    assert hinge.validate_rotation(0.5, 0.0, 0.0) is True
    assert hinge.validate_rotation(0.5 + 9.9e-10, 0.0, 0.0) is True
    assert hinge.validate_rotation(0.5 + 1.01e-09, 0.0, 0.0) is False
    assert hinge.validate_rotation(-0.5, 0.0, 0.0) is True
    assert hinge.validate_rotation(-0.5 - 9.9e-10, 0.0, 0.0) is True
    assert hinge.validate_rotation(-0.5 - 1.01e-09, 0.0, 0.0) is False

def test_limb_factory_direct():
    segs, joints = LimbFactory.create_limb('Prefix', 0, 1.0, 1.0, 1.0, 1.0)
    assert segs == []
    assert joints == []
    segs, joints = LimbFactory.create_limb('Prefix', 1, 1.0, 2.0, 3.0, 4.0)
    assert len(segs) == 1
    assert len(joints) == 0
    assert segs[0].name == 'Prefix_0'
    assert segs[0].dimensions == (1.0, 2.0, 3.0)
    assert segs[0].mass == 4.0
    segs, joints = LimbFactory.create_limb('Prefix', 3, 1.0, 2.0, 3.0, 4.0, joint_type='hinge')
    assert len(segs) == 3
    assert len(joints) == 2
    assert segs[0].name == 'Prefix_0'
    assert segs[1].name == 'Prefix_1'
    assert segs[2].name == 'Prefix_2'
    assert joints[0].parent is segs[0]
    assert joints[0].child is segs[1]
    assert joints[0].joint_type == 'hinge'
    assert joints[1].parent is segs[1]
    assert joints[1].child is segs[2]

def test_dag_validation_failures():
    head = Segment('Head', 1, 1, 1, mass=1)
    dag = SkeletonDAG(head)
    s0 = Segment('S0', 1, 1, 1, mass=1)
    dag.add_segment(s0, 'Head')
    s0.children.append(head)
    assert dag.validate() is False
    head2 = Segment('Head', 1, 1, 1, mass=1)
    dag2 = SkeletonDAG(head2)
    s1 = Segment('S1', 1, 1, 1, mass=1)
    dag2.add_segment(s1, 'Head')
    s1.parent = None
    assert dag2.validate() is False
    head3 = Segment('Head', 1, 1, 1, mass=1)
    dag3 = SkeletonDAG(head3)
    s2 = Segment('S2', 1, 1, 1, mass=1)
    dag3.segments['S2'] = s2
    assert dag3.validate() is False

def test_limb_attachment_edge_cases():
    genome_skip = {'N': 1, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0, 'limb_profiles': [1], 'limb_segment_count': 1, 'symmetry_mode': {1: 'bilateral'}}
    dag_skip = SkeletonDAG.assemble_spine(genome_skip)
    dag_skip.attach_limbs(genome_skip)
    assert len(dag_skip.segments) == 2
    genome_dup_limb = {'N': 1, 'width': 1.0, 'height': 1.0, 'length': 1.0, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 1, 'symmetry_mode': {0: 'bilateral'}}
    dag_dup = SkeletonDAG.assemble_spine(genome_dup_limb)
    spine_0 = dag_dup.segments['Spine_0']
    dummy_limb = Segment('Limb_dummy', 1.0, 1.0, 1.0, mass=1.0)
    spine_0.children.append(dummy_limb)
    dag_dup.segments['Limb_dummy'] = dummy_limb
    dag_dup.attach_limbs(genome_dup_limb)
    assert len(dag_dup.segments) == 3

def test_segment_dimension_validation():
    seg = Segment('Test', '2.5', '3.5', '4.5', mass='12.5')
    assert seg.w == 2.5
    assert seg.h == 3.5
    assert seg.l == 4.5
    assert seg.mass == 12.5
    seg_dense = Segment('TestDense', 2, 2, 2, density=5)
    assert isinstance(seg_dense.mass, float)
    assert seg_dense.mass == 40.0
    seg_tiny = Segment('TestTiny', 1e-09, 1e-09, 1e-09, mass=1e-09)
    assert seg_tiny.w == 1e-09
    with pytest.raises(ValueError):
        Segment('Test', -1e-09, 1.0, 1.0, mass=1.0)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, -1e-09, 1.0, mass=1.0)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, 1.0, -1e-09, mass=1.0)
    seg_m_tiny = Segment('TestMTiny', 1.0, 1.0, 1.0, mass=1e-09)
    assert seg_m_tiny.mass == 1e-09
    with pytest.raises(ValueError):
        Segment('Test', 1.0, 1.0, 1.0, mass=-1e-09)
    with pytest.raises(ValueError):
        Segment('Test', 1.0, 1.0, 1.0, density=-1e-09)

def test_segment_attribute_initialization():
    seg = Segment('AttrTest', 2.0, 3.0, 4.0, mass=12.0)
    assert seg.name == 'AttrTest'
    assert seg.w == 2.0
    assert seg.h == 3.0
    assert seg.l == 4.0
    assert seg.width == 2.0
    assert seg.height == 3.0
    assert seg.length == 4.0
    assert seg.dimensions == (2.0, 3.0, 4.0)
    assert seg.x == 0.0
    assert seg.y == 0.0
    assert seg.z == 0.0
    assert seg.position == (0.0, 0.0, 0.0)
    assert seg.coords == (0.0, 0.0, 0.0)
    assert seg.location == (0.0, 0.0, 0.0)
    assert seg.orientation == (0.0, 0.0, 0.0)
    assert seg.functional_type is None
    assert seg.func_type is None
    assert seg.angle == 0.0
    assert seg.theta == 0.0
    assert seg.direction == (0.0, 0.0, 0.0)
    assert seg.dir == (0.0, 0.0, 0.0)
    assert seg.children == []
    assert seg.parent is None

def test_joint_attribute_initialization():
    p = Segment('Parent', 1, 1, 1, mass=1)
    c = Segment('Child', 1, 1, 1, mass=1)
    joint_def = Joint(p, c)
    assert joint_def.joint_type == 'spherical'
    assert joint_def.theta_max_x == math.pi / 4
    assert joint_def.theta_max_y == math.pi / 4
    assert joint_def.theta_max_z == math.pi / 4
    assert joint_def.parent is p
    assert joint_def.child is c
    assert joint_def.functional_type is None
    assert joint_def.func_type is None
    assert joint_def.x == 0.0
    assert joint_def.y == 0.0
    assert joint_def.z == 0.0
    assert joint_def.position == (0.0, 0.0, 0.0)
    assert joint_def.coords == (0.0, 0.0, 0.0)
    assert joint_def.location == (0.0, 0.0, 0.0)
    assert joint_def.angle == 0.0
    assert joint_def.theta == 0.0
    assert joint_def.direction == (0.0, 0.0, 0.0)
    assert joint_def.dir == (0.0, 0.0, 0.0)
    with pytest.raises(ValueError):
        Joint(p, c, theta_max_x=-1.0)
    with pytest.raises(ValueError):
        Joint(p, c, theta_max_y=-1.0)
    with pytest.raises(ValueError):
        Joint(p, c, theta_max_z=-1.0)

def test_quaternion_l2_threshold(monkeypatch):
    p = Segment('Parent', 1, 1, 1, mass=1)
    c = Segment('Child', 1, 1, 1, mass=1)
    joint = Joint(p, c)
    import drizzlet.math.quaternion
    delta_in = math.sqrt(9.9e-09)
    monkeypatch.setattr(drizzlet.math.quaternion, 'apply_ellipsoidal_constraints', lambda q, tx, ty, tz, axis: Quaternion(1.0 - delta_in, 0.0, 0.0, 0.0))
    assert joint.validate_quaternion(Quaternion(1.0, 0.0, 0.0, 0.0)) is True
    delta_out = math.sqrt(1.01e-08)
    monkeypatch.setattr(drizzlet.math.quaternion, 'apply_ellipsoidal_constraints', lambda q, tx, ty, tz, axis: Quaternion(1.0 - delta_out, 0.0, 0.0, 0.0))
    assert joint.validate_quaternion(Quaternion(1.0, 0.0, 0.0, 0.0)) is False

def test_radial_limb_coordinates():
    genome_rad = {'N': 1, 'width': 1.0, 'height': 1.0, 'length': 1.5, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 3, 'limb_length': 2.0, 'symmetry_mode': {0: 'radial'}, 'radial_count': {0: 4}, 'functional_types': {0: 'sensory'}}
    dag = SkeletonDAG.assemble_spine(genome_rad)
    dag.attach_limbs(genome_rad)
    assert dag.segments['Limb_Rad_0_0_0'].y == 2.0
    assert dag.segments['Limb_Rad_0_0_0'].z == 0.0
    assert dag.segments['Limb_Rad_1_0_0'].y == 0.0
    assert dag.segments['Limb_Rad_1_0_0'].z == 2.0
    assert dag.segments['Limb_Rad_2_0_0'].y == -2.0
    assert dag.segments['Limb_Rad_2_0_0'].z == 0.0
    assert dag.segments['Limb_Rad_3_0_0'].y == 0.0
    assert dag.segments['Limb_Rad_3_0_0'].z == -2.0
    assert dag.segments['Limb_Rad_1_0_0'].y == 0.0
    assert dag.segments['Limb_Rad_1_0_0'].z == 2.0
    assert dag.segments['Limb_Rad_1_0_1'].y == 0.0
    assert dag.segments['Limb_Rad_1_0_1'].z == 4.0
    assert dag.segments['Limb_Rad_1_0_2'].y == 0.0
    assert dag.segments['Limb_Rad_1_0_2'].z == 6.0
    joints_map = {(j.parent.name, j.child.name): j for j in dag.joints}
    j0 = joints_map['Limb_Rad_1_0_0', 'Limb_Rad_1_0_1']
    assert j0.y == 0.0
    assert j0.z == 2.0
    j1 = joints_map['Limb_Rad_1_0_1', 'Limb_Rad_1_0_2']
    assert j1.y == 0.0
    assert j1.z == 4.0

def test_bilateral_limb_coordinates():
    genome_bilat = {'N': 1, 'width': 1.0, 'height': 1.0, 'length': 1.5, 'mass': 1.0, 'limb_profiles': [0], 'limb_segment_count': 3, 'limb_length': 2.0, 'symmetry_mode': {0: 'bilateral'}, 'functional_types': {0: 'prehensile'}}
    dag = SkeletonDAG.assemble_spine(genome_bilat)
    dag.attach_limbs(genome_bilat)
    assert dag.segments['Limb_L_0_0'].y == -2.0
    assert dag.segments['Limb_L_0_1'].y == -4.0
    assert dag.segments['Limb_L_0_2'].y == -6.0
    assert dag.segments['Limb_R_0_0'].y == 2.0
    assert dag.segments['Limb_R_0_1'].y == 4.0
    assert dag.segments['Limb_R_0_2'].y == 6.0
    joints_map = {(j.parent.name, j.child.name): j for j in dag.joints}
    jl0 = joints_map['Limb_L_0_0', 'Limb_L_0_1']
    assert jl0.y == -2.0
    jl1 = joints_map['Limb_L_0_1', 'Limb_L_0_2']
    assert jl1.y == -4.0
    jr0 = joints_map['Limb_R_0_0', 'Limb_R_0_1']
    assert jr0.y == 2.0
    jr1 = joints_map[('R_0_1', 'R_0_2') if ('R_0_1', 'R_0_2') in joints_map else ('Limb_R_0_1', 'Limb_R_0_2')]
    assert jr1.y == 4.0

def test_dag_cycle_forcing():
    head = Segment('Head', 1.0, 1.0, 1.0, mass=1.0)
    dag = SkeletonDAG(head)

    class CycleForcingDict(dict):

        def __contains__(self, item):
            return item == 'Head'

        def keys(self):
            return []

        def __getitem__(self, item):
            if item == 'Head':
                return head
            raise KeyError(item)
    dag.segments = CycleForcingDict()
    new_seg = Segment('NewSeg', 1.0, 1.0, 1.0, mass=1.0)
    new_seg.children.append(head)
    with pytest.raises(ValueError) as exc:
        dag.add_segment(new_seg, 'Head')
    assert 'creating a cycle' in str(exc.value)

def test_custom_genome_objects():

    class CustomGenome:

        def __init__(self):
            self.N = 3
            self.width = 1.0
            self.height = 1.0
            self.length = 1.0
            self.mass = 1.0
            self.has_tail = False
            self.has_abdomen = True
            self.limb_profiles = [1]
            self.limb_segment_count = 2
            self.symmetry_mode = 'bilateral'
            self.functional_type = 'stance'
            self.joint_type = 'hinge'
    g = CustomGenome()
    dag = SkeletonDAG.assemble_spine(g)
    dag.attach_limbs(g)
    assert len([s for s in dag.segments if s.startswith('Spine_')]) == 3
    assert 'Abdomen' in dag.segments
    assert 'Limb_L_1_0' in dag.segments
    assert dag.joints[-1].joint_type == 'hinge'

def test_dag_dfs_order():
    head = Segment('Head', 1.0, 1.0, 1.0, mass=1.0)
    dag = SkeletonDAG(head)
    s0 = Segment('Spine_0', 1.0, 1.0, 1.0, mass=1.0)
    s1 = Segment('Spine_1', 1.0, 1.0, 1.0, mass=1.0)
    dag.add_segment(s0, 'Head')
    dag.add_segment(s1, 'Head')
    order = dag.get_segments_in_order()
    assert order == [head, s0, s1]

def test_degenerate_dimensions_clamp():
    genome_tiny = {'N': 1, 'structure': {'width': 0.005, 'height': 0.005, 'length': 0.005, 'mass': 0.005}, 'limb_profiles': [0]}
    dag = SkeletonDAG.assemble_spine(genome_tiny)
    dag.attach_limbs(genome_tiny)
    limb = dag.segments['Limb_Rad_0_0_0']
    assert limb.w == 0.01
    assert limb.h == 0.01
    assert limb.l == 0.01
    assert limb.mass == 0.01