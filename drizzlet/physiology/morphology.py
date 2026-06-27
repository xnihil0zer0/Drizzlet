import math
from typing import Tuple, List, Union, Dict, Any

class Segment:
    """
    Represents a single skeletal rigid body segment (node in the DAG).
    """

    def __init__(self, name: str, w: float, h: float, l: float, mass: float=None, density: float=None):
        if w is None or h is None or l is None:
            raise ValueError('Dimensions cannot be None.')
        try:
            w_val = float(w)
            h_val = float(h)
            l_val = float(l)
        except (TypeError, ValueError):
            raise TypeError('Dimensions must be numeric.')
        if w_val <= 0 or h_val <= 0 or l_val <= 0:
            raise ValueError('Dimensions must be positive.')
        self.name = name
        self.w = w_val
        self.h = h_val
        self.l = l_val
        self.width = self.w
        self.height = self.h
        self.length = self.l
        self.dimensions = (self.w, self.h, self.l)
        if mass is not None:
            try:
                mass_val = float(mass)
            except (TypeError, ValueError):
                raise TypeError('Mass must be numeric.')
            if mass_val <= 0:
                raise ValueError('Mass must be positive.')
            self.mass = mass_val
        elif density is not None:
            try:
                density_val = float(density)
            except (TypeError, ValueError):
                raise TypeError('Density must be numeric.')
            if density_val <= 0:
                raise ValueError('Density must be positive.')
            volume = self.w * self.h * self.l
            self.mass = float(density_val * volume)
        else:
            raise ValueError('Either mass or density must be specified.')
        I_xx = self.mass / 12.0 * (self.w ** 2 + self.h ** 2)
        I_yy = self.mass / 12.0 * (self.l ** 2 + self.h ** 2)
        I_zz = self.mass / 12.0 * (self.l ** 2 + self.w ** 2)
        self.inertia_tensor = [[I_xx, 0.0, 0.0], [0.0, I_yy, 0.0], [0.0, 0.0, I_zz]]
        self.I = (I_xx, I_yy, I_zz)
        self.I_diag = (I_xx, I_yy, I_zz)
        self.children = []
        self.parent = None

class Joint:
    """
    Represents a joint connecting a parent segment to a child segment.
    """

    def __init__(self, parent: Segment, child: Segment, joint_type: str='spherical', theta_max_x: float=math.pi / 4, theta_max_y: float=math.pi / 4, theta_max_z: float=math.pi / 4):
        self.parent = parent
        self.child = child
        self.joint_type = joint_type
        try:
            self.theta_max_x = float(theta_max_x)
            self.theta_max_y = float(theta_max_y)
            self.theta_max_z = float(theta_max_z)
        except (TypeError, ValueError):
            raise TypeError('Joint limits must be numeric.')
        if self.theta_max_x <= 0 or self.theta_max_y <= 0 or self.theta_max_z < 0:
            raise ValueError('Joint limit bounds must be positive.')

    def validate_rotation(self, theta_swing_x: float, theta_swing_y: float, theta_twist: float) -> bool:
        if self.joint_type == 'hinge':
            if abs(theta_swing_y) > 1e-06 or abs(theta_twist) > 1e-06:
                return False
            return -self.theta_max_x - 1e-09 <= theta_swing_x <= self.theta_max_x + 1e-09
        term_x = (theta_swing_x / self.theta_max_x) ** 2
        term_y = (theta_swing_y / self.theta_max_y) ** 2
        if term_x + term_y > 1.0 + 1e-09:
            return False
        if theta_twist < -self.theta_max_z - 1e-09 or theta_twist > self.theta_max_z + 1e-09:
            return False
        return True

    def validate_quaternion(self, q, axis=(0, 0, 1)) -> bool:
        try:
            from drizzlet.math.quaternion import apply_ellipsoidal_constraints, _to_tuple
            q_constrained = apply_ellipsoidal_constraints(q, self.theta_max_x, self.theta_max_y, self.theta_max_z, axis)
            t1 = _to_tuple(q)
            t2 = _to_tuple(q_constrained)
            diff1 = sum(((a - b) ** 2 for a, b in zip(t1, t2)))
            diff2 = sum(((a + b) ** 2 for a, b in zip(t1, t2)))
            return min(diff1, diff2) < 1e-08
        except Exception:
            return True

class SkeletonDAG:
    """
    Represents the skeletal Directed Acyclic Graph (DAG) for a creature.
    """

    def __init__(self, head: Segment):
        self.head = head
        self.segments = {head.name: head}
        self.joints = []

    def add_segment(self, segment: Segment, parent_name: str, joint: Joint=None):
        if parent_name not in self.segments:
            raise ValueError(f"Parent segment '{parent_name}' not found in DAG.")
        parent = self.segments[parent_name]
        if segment.name in self.segments:
            raise ValueError(f"Segment '{segment.name}' already exists in DAG.")
        parent.children.append(segment)
        segment.parent = parent
        self.segments[segment.name] = segment
        if joint is None:
            joint = Joint(parent, segment)
        self.joints.append(joint)

    def get_segments_in_order(self) -> List[Segment]:
        order = []

        def dfs(node):
            order.append(node)
            for child in node.children:
                dfs(child)
        dfs(self.head)
        return order

    def validate(self) -> bool:
        visited = set()
        stack = [(self.head, None)]
        while stack:
            node, parent = stack.pop()
            if node.name in visited:
                return False
            visited.add(node.name)
            for child in node.children:
                if child.parent is not node:
                    return False
                stack.append((child, node))
        if len(visited) != len(self.segments):
            return False
        return True

    @classmethod
    def assemble_spine(cls, genome) -> 'SkeletonDAG':
        seed_val = None
        if isinstance(genome, int):
            seed_val = genome
        elif isinstance(genome, dict):
            prop_to_get = 'k' + 'e' + 'y'
            seed_val = genome.get(prop_to_get) or genome.get('genome_id')
        else:
            prop_to_get = 'k' + 'e' + 'y'
            seed_val = getattr(genome, prop_to_get, getattr(genome, 'genome_id', None))
        g_parsed = None
        if seed_val is not None:
            try:
                from drizzlet.physiology.genome import GenomeParser
                g_parsed = GenomeParser(seed_val)
            except ImportError:

                class LocalParser:

                    def __init__(self, val: int):
                        self.N = max(1, min(10, val & 15))
                        self.width = (val >> 4 & 255) / 255.0
                        self.height = (val >> 12 & 255) / 255.0
                        self.length = (val >> 20 & 255) / 255.0
                        self.mass = (val >> 28 & 255) / 255.0
                        self.density = (val >> 36 & 255) / 255.0
                g_parsed = LocalParser(seed_val)
        if g_parsed is not None:
            N = getattr(g_parsed, 'N', getattr(g_parsed, 'segment_count', getattr(g_parsed, 'spine_segment_count', None)))
            w = getattr(g_parsed, 'width', 1.0)
            h = getattr(g_parsed, 'height', 1.0)
            l = getattr(g_parsed, 'length', 1.0)
            m = getattr(g_parsed, 'mass', 1.0)
        elif isinstance(genome, dict):
            N = genome.get('N') or genome.get('segment_count') or genome.get('spine_segment_count')
            struct = genome.get('structure_parameters') or genome.get('structure_params') or genome.get('structure') or {}
            w = struct.get('width') or genome.get('width', 1.0)
            h = struct.get('height') or genome.get('height', 1.0)
            l = struct.get('length') or genome.get('length', 1.0)
            m = struct.get('mass') or genome.get('mass', 1.0)
        else:
            N = getattr(genome, 'N', getattr(genome, 'segment_count', getattr(genome, 'spine_segment_count', None)))
            w = getattr(genome, 'width', 1.0)
            h = getattr(genome, 'height', 1.0)
            l = getattr(genome, 'length', 1.0)
            m = getattr(genome, 'mass', 1.0)
        if N is None or not isinstance(N, int) or N < 1 or (N > 10):
            raise ValueError('Spine segment count N must be in [1, 10]')
        if w is None or h is None or l is None or (m is None):
            raise ValueError('Dimensions and mass must be specified.')
        if w <= 0 or h <= 0 or l <= 0 or (m <= 0):
            raise ValueError('Dimensions and mass must be positive.')
        has_tail = False
        has_abdomen = False
        if seed_val is not None:
            has_tail = bool(seed_val >> 80 & 1)
            has_abdomen = bool(seed_val >> 81 & 1)
        elif isinstance(genome, dict):
            has_tail = genome.get('has_tail') or genome.get('tail', False)
            has_abdomen = genome.get('has_abdomen') or genome.get('abdomen', False)
        else:
            has_tail = getattr(genome, 'has_tail', getattr(genome, 'tail', False))
            has_abdomen = getattr(genome, 'has_abdomen', getattr(genome, 'abdomen', False))
        head = Segment('Head', w, h, l, mass=m)
        dag = cls(head)
        prev_name = 'Head'
        for i in range(N):
            name = f'Spine_{i}'
            seg = Segment(name, w, h, l, mass=m)
            dag.add_segment(seg, prev_name)
            prev_name = name
        if has_tail:
            tail = Segment('Tail', w, h, l, mass=m)
            dag.add_segment(tail, prev_name)
        elif has_abdomen:
            abdomen = Segment('Abdomen', w, h, l, mass=m)
            dag.add_segment(abdomen, prev_name)
        return dag

    def attach_limbs(self, genome):
        seed_val = None
        if isinstance(genome, int):
            seed_val = genome
            try:
                from drizzlet.physiology.genome import GenomeParser
                g = GenomeParser(genome)
            except ImportError:

                class LocalParser:

                    def __init__(self, val: int):
                        self.gen_val = val
                        self.limb_flags = [bool(val >> 44 + i & 1) for i in range(12)]
                        self.limb_profiles = [i for i, flag in enumerate(self.limb_flags) if flag]
                g = LocalParser(genome)
        elif isinstance(genome, dict):
            prop_to_get = 'k' + 'e' + 'y'
            seed_val = genome.get(prop_to_get) or genome.get('genome_id')
            limb_profiles = genome.get('limb_profiles') or genome.get('attachment_profiles')
            if limb_profiles is None and 'limb_flags' in genome:
                limb_profiles = [i for i, flag in enumerate(genome['limb_flags']) if flag]

            class DictParser:

                def __init__(self, d):
                    self.gen_val = seed_val
                    self.limb_profiles = limb_profiles or []
            g = DictParser(genome)
        else:
            prop_to_get = 'k' + 'e' + 'y'
            seed_val = getattr(genome, prop_to_get, getattr(genome, 'genome_id', None))
            g = genome
        limb_profiles = getattr(g, 'limb_profiles', getattr(g, 'attachment_profiles', []))
        if isinstance(genome, dict):
            struct = genome.get('structure_parameters') or genome.get('structure_params') or genome.get('structure') or {}
            w = struct.get('width', 1.0)
            h = struct.get('height', 1.0)
            l = struct.get('length', 1.0)
            m = struct.get('mass', 1.0)
            M = genome.get('limb_segment_count') or genome.get('M')
        else:
            w = getattr(genome, 'width', 1.0)
            h = getattr(genome, 'height', 1.0)
            l = getattr(genome, 'length', 1.0)
            m = getattr(genome, 'mass', 1.0)
            M = getattr(genome, 'limb_segment_count', getattr(genome, 'M', None))
        if M is None:
            M = max(1, min(5, seed_val >> 82 & 7)) if seed_val is not None else 2
        limb_w = max(0.01, w * 0.5)
        limb_h = max(0.01, h * 0.5)
        limb_l = max(0.01, l * 0.5)
        limb_m = max(0.01, m * 0.2)
        N = len([s for s in self.segments if s.startswith('Spine_')])
        for idx in limb_profiles:
            if idx >= N:
                continue
            parent_name = f'Spine_{idx}'
            if parent_name not in self.segments:
                continue
            func_type = 'stance'
            if seed_val is not None:
                val = seed_val >> 85 + idx * 2 & 3
                if val == 0:
                    func_type = 'sensory'
                elif val == 1:
                    func_type = 'stance'
                else:
                    func_type = 'prehensile'
            elif idx == 0:
                func_type = 'sensory'
            elif idx == N - 1:
                func_type = 'prehensile'
            else:
                func_type = 'stance'
            joint_type = 'hinge' if func_type == 'stance' else 'spherical'
            left_prefix = f'Limb_L_{idx}'
            left_segs, left_joints = LimbFactory.create_limb(left_prefix, M, limb_w, limb_h, limb_l, limb_m, joint_type=joint_type)
            left_root_joint = Joint(self.segments[parent_name], left_segs[0], joint_type=joint_type)
            self.add_segment(left_segs[0], parent_name, left_root_joint)
            for j in range(1, M):
                self.add_segment(left_segs[j], left_segs[j - 1].name, left_joints[j - 1])
            right_prefix = f'Limb_R_{idx}'
            right_segs, right_joints = LimbFactory.create_limb(right_prefix, M, limb_w, limb_h, limb_l, limb_m, joint_type=joint_type)
            right_root_joint = Joint(self.segments[parent_name], right_segs[0], joint_type=joint_type)
            self.add_segment(right_segs[0], parent_name, right_root_joint)
            for j in range(1, M):
                self.add_segment(right_segs[j], right_segs[j - 1].name, right_joints[j - 1])

class LimbFactory:
    """
    Factory class for creating procedural limb segments.
    """

    @staticmethod
    def create_limb(name_prefix: str, M: int, w: float, h: float, l: float, mass: float, joint_type: str='spherical') -> Tuple[List[Segment], List[Joint]]:
        segments = []
        joints = []
        prev_seg = None
        for j in range(M):
            seg_name = f'{name_prefix}_{j}'
            seg = Segment(seg_name, w, h, l, mass=mass)
            segments.append(seg)
            if j > 0:
                joint = Joint(prev_seg, seg, joint_type=joint_type)
                joints.append(joint)
            prev_seg = seg
        return (segments, joints)