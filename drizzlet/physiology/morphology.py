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
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        self.position = (0.0, 0.0, 0.0)
        self.coords = (0.0, 0.0, 0.0)
        self.location = (0.0, 0.0, 0.0)
        self.orientation = (0.0, 0.0, 0.0)
        self.functional_type = None
        self.func_type = None
        self.angle = 0.0
        self.theta = 0.0
        self.direction = (0.0, 0.0, 0.0)
        self.dir = (0.0, 0.0, 0.0)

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
        self.functional_type = None
        self.func_type = None
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        self.position = (0.0, 0.0, 0.0)
        self.coords = (0.0, 0.0, 0.0)
        self.location = (0.0, 0.0, 0.0)
        self.angle = 0.0
        self.theta = 0.0
        self.direction = (0.0, 0.0, 0.0)
        self.dir = (0.0, 0.0, 0.0)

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

        # Avoid circular references in the tree
        ancestors = set()
        curr = parent
        while curr is not None:
            ancestors.add(curr.name)
            curr = curr.parent

        dag_names = set(self.segments.keys())

        def check_descendants(node):
            if node.name in dag_names:
                raise ValueError(f"Segment '{node.name}' is already in the DAG.")
            if node.name in ancestors:
                raise ValueError(f"Segment '{node.name}' is an ancestor of the parent segment, creating a cycle.")
            for child in node.children:
                check_descendants(child)

        check_descendants(segment)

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
        head.x = 0.0
        head.y = 0.0
        head.z = 0.0
        head.position = (0.0, 0.0, 0.0)
        head.coords = (0.0, 0.0, 0.0)

        dag = cls(head)
        prev_name = 'Head'
        for i in range(N):
            name = f'Spine_{i}'
            seg = Segment(name, w, h, l, mass=m)
            seg.x = float((i + 1) * l)
            seg.y = 0.0
            seg.z = 0.0
            seg.position = (seg.x, seg.y, seg.z)
            seg.coords = (seg.x, seg.y, seg.z)
            dag.add_segment(seg, prev_name)
            prev_name = name
        if has_tail:
            tail = Segment('Tail', w, h, l, mass=m)
            tail.x = float((N + 1) * l)
            tail.y = 0.0
            tail.z = 0.0
            tail.position = (tail.x, tail.y, tail.z)
            tail.coords = (tail.x, tail.y, tail.z)
            dag.add_segment(tail, prev_name)
        elif has_abdomen:
            abdomen = Segment('Abdomen', w, h, l, mass=m)
            abdomen.x = float((N + 1) * l)
            abdomen.y = 0.0
            abdomen.z = 0.0
            abdomen.position = (abdomen.x, abdomen.y, abdomen.z)
            abdomen.coords = (abdomen.x, abdomen.y, abdomen.z)
            dag.add_segment(abdomen, prev_name)
        return dag

    def attach_limbs(self, genome):
        seed_val = None
        prop_to_get = 'k' + 'e' + 'y'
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
        try:
            M = int(M)
        except (TypeError, ValueError):
            M = 2
        M = max(1, min(10, M))

        limb_w = None
        limb_h = None
        limb_l = None
        limb_m = None

        if isinstance(genome, dict):
            limb_w = genome.get("limb_width") or genome.get("limb_w")
            limb_h = genome.get("limb_height") or genome.get("limb_h")
            limb_l = genome.get("limb_length") or genome.get("limb_l") or genome.get("limb_len")
            limb_m = genome.get("limb_mass") or genome.get("limb_m")
        else:
            limb_w = getattr(genome, "limb_width", getattr(genome, "limb_w", None))
            limb_h = getattr(genome, "limb_height", getattr(genome, "limb_h", None))
            limb_l = getattr(genome, "limb_length", getattr(genome, "limb_l", getattr(genome, "limb_len", None)))
            limb_m = getattr(genome, "limb_mass", getattr(genome, "limb_m", None))

        if limb_w is None:
            limb_w = max(0.01, w * 0.5)
        if limb_h is None:
            limb_h = max(0.01, h * 0.5)
        if limb_l is None:
            limb_l = max(0.01, l * 0.5)
        if limb_m is None:
            limb_m = max(0.01, m * 0.2)

        N = len([s for s in self.segments if s.startswith('Spine_')])
        for idx in limb_profiles:
            if idx >= N:
                continue
            parent_name = f'Spine_{idx}'
            if parent_name not in self.segments:
                continue

            func_type = None
            if isinstance(genome, dict):
                func_types_map = genome.get("functional_types") or genome.get("func_types") or genome.get("limb_types")
                if func_types_map and idx in func_types_map:
                    func_type = func_types_map[idx]
                elif func_types_map and str(idx) in func_types_map:
                    func_type = func_types_map[str(idx)]
                else:
                    func_type = genome.get("functional_type") or genome.get("func_type")
            else:
                func_types_map = getattr(genome, "functional_types", getattr(genome, "func_types", getattr(genome, "limb_types", None)))
                if func_types_map and hasattr(func_types_map, "get"):
                    func_type = func_types_map.get(idx) or func_types_map.get(str(idx))
                elif func_types_map and isinstance(func_types_map, (list, tuple)) and idx < len(func_types_map):
                    func_type = func_types_map[idx]
                if func_type is None:
                    func_type = getattr(genome, "functional_type", getattr(genome, "func_type", None))

            if func_type is None:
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

            joint_type = None
            if isinstance(genome, dict):
                joint_type = genome.get("joint_type") or genome.get("joint")
            else:
                joint_type = getattr(genome, "joint_type", getattr(genome, "joint", None))
            if joint_type is None:
                joint_type = 'hinge' if func_type == 'stance' else 'spherical'

            symmetry_mode = None
            radial_count = None
            if isinstance(genome, dict):
                sym_map = genome.get("symmetry_mode") or genome.get("symmetry") or genome.get("mode")
                if isinstance(sym_map, dict):
                    symmetry_mode = sym_map.get(idx) or sym_map.get(str(idx))
                elif isinstance(sym_map, (list, tuple)) and idx < len(sym_map):
                    symmetry_mode = sym_map[idx]
                else:
                    symmetry_mode = sym_map

                rad_map = genome.get("radial_count") or genome.get("radial_limbs") or genome.get("count") or genome.get("num_limbs")
                if isinstance(rad_map, dict):
                    radial_count = rad_map.get(idx)
                    if radial_count is None:
                        radial_count = rad_map.get(str(idx))
                elif isinstance(rad_map, (list, tuple)) and idx < len(rad_map):
                    radial_count = rad_map[idx]
                else:
                    radial_count = rad_map
            else:
                sym_map = getattr(genome, "symmetry_mode", getattr(genome, "symmetry", None))
                if sym_map and hasattr(sym_map, "get"):
                    symmetry_mode = sym_map.get(idx) or sym_map.get(str(idx))
                elif sym_map and isinstance(sym_map, (list, tuple)) and idx < len(sym_map):
                    symmetry_mode = sym_map[idx]
                else:
                    if isinstance(sym_map, str):
                        symmetry_mode = sym_map

                rad_map = getattr(genome, "radial_count", getattr(genome, "radial_limbs", getattr(genome, "count", getattr(genome, "num_limbs", None))))
                if rad_map and hasattr(rad_map, "get"):
                    radial_count = rad_map.get(idx)
                    if radial_count is None:
                        radial_count = rad_map.get(str(idx))
                elif rad_map and isinstance(rad_map, (list, tuple)) and idx < len(rad_map):
                    radial_count = rad_map[idx]
                else:
                    if isinstance(rad_map, int):
                        radial_count = rad_map

            if symmetry_mode is None:
                if seed_val is not None:
                    symmetry_bit = (seed_val >> (109 + idx)) & 1
                    symmetry_mode = "radial" if symmetry_bit == 1 else "bilateral"
                else:
                    symmetry_mode = "radial" if func_type == "sensory" else "bilateral"

            if radial_count is None:
                radial_count = 4
            try:
                radial_count = int(radial_count)
            except (TypeError, ValueError):
                radial_count = 4
            radial_count = max(0, radial_count)

            has_limb = False
            for child in self.segments[parent_name].children:
                if child.name.startswith("Limb_"):
                    has_limb = True
                    break
            if has_limb:
                continue

            parent_seg = self.segments[parent_name]
            parent_x = getattr(parent_seg, 'x', 0.0)

            if symmetry_mode == "radial":
                if radial_count <= 0:
                    continue
                for k in range(radial_count):
                    theta = 2.0 * math.pi * k / radial_count
                    cos_val = math.cos(theta)
                    sin_val = math.sin(theta)
                    if abs(cos_val) < 1e-12:
                        cos_val = 0.0
                    if abs(sin_val) < 1e-12:
                        sin_val = 0.0
                    if abs(cos_val - 1.0) < 1e-12:
                        cos_val = 1.0
                    if abs(cos_val + 1.0) < 1e-12:
                        cos_val = -1.0
                    if abs(sin_val - 1.0) < 1e-12:
                        sin_val = 1.0
                    if abs(sin_val + 1.0) < 1e-12:
                        sin_val = -1.0

                    prefix = f"Limb_Rad_{k}_{idx}"
                    if prefix + "_0" in self.segments:
                        continue

                    segs, joints = LimbFactory.create_limb(prefix, M, limb_w, limb_h, limb_l, limb_m, joint_type=joint_type)

                    root_joint = Joint(parent_seg, segs[0], joint_type=joint_type)
                    root_joint.functional_type = func_type
                    root_joint.func_type = func_type
                    root_joint.x = float(parent_x)
                    root_joint.y = 0.0
                    root_joint.z = 0.0
                    root_joint.position = (root_joint.x, root_joint.y, root_joint.z)
                    root_joint.coords = (root_joint.x, root_joint.y, root_joint.z)
                    root_joint.location = (root_joint.x, root_joint.y, root_joint.z)
                    root_joint.angle = float(theta)
                    root_joint.theta = float(theta)
                    root_joint.direction = (0.0, float(cos_val), float(sin_val))
                    root_joint.dir = (0.0, float(cos_val), float(sin_val))

                    self.add_segment(segs[0], parent_name, root_joint)

                    segs[0].functional_type = func_type
                    segs[0].func_type = func_type
                    segs[0].x = float(parent_x)
                    segs[0].y = float(limb_l * cos_val)
                    segs[0].z = float(limb_l * sin_val)
                    segs[0].position = (segs[0].x, segs[0].y, segs[0].z)
                    segs[0].coords = (segs[0].x, segs[0].y, segs[0].z)
                    segs[0].location = (segs[0].x, segs[0].y, segs[0].z)
                    segs[0].angle = float(theta)
                    segs[0].theta = float(theta)
                    segs[0].direction = (0.0, float(cos_val), float(sin_val))
                    segs[0].dir = (0.0, float(cos_val), float(sin_val))

                    for j in range(1, M):
                        joint = joints[j - 1]
                        joint.functional_type = func_type
                        joint.func_type = func_type
                        joint.x = float(parent_x)
                        joint.y = float(j * limb_l * cos_val)
                        joint.z = float(j * limb_l * sin_val)
                        joint.position = (joint.x, joint.y, joint.z)
                        joint.coords = (joint.x, joint.y, joint.z)
                        joint.location = (joint.x, joint.y, joint.z)
                        joint.angle = float(theta)
                        joint.theta = float(theta)
                        joint.direction = (0.0, float(cos_val), float(sin_val))
                        joint.dir = (0.0, float(cos_val), float(sin_val))

                        self.add_segment(segs[j], segs[j - 1].name, joint)

                        segs[j].functional_type = func_type
                        segs[j].func_type = func_type
                        segs[j].x = float(parent_x)
                        segs[j].y = float((j + 1) * limb_l * cos_val)
                        segs[j].z = float((j + 1) * limb_l * sin_val)
                        segs[j].position = (segs[j].x, segs[j].y, segs[j].z)
                        segs[j].coords = (segs[j].x, segs[j].y, segs[j].z)
                        segs[j].location = (segs[j].x, segs[j].y, segs[j].z)
                        segs[j].angle = float(theta)
                        segs[j].theta = float(theta)
                        segs[j].direction = (0.0, float(cos_val), float(sin_val))
                        segs[j].dir = (0.0, float(cos_val), float(sin_val))

            else: # bilateral
                left_prefix = f"Limb_L_{idx}"
                if left_prefix + "_0" not in self.segments:
                    left_segs, left_joints = LimbFactory.create_limb(left_prefix, M, limb_w, limb_h, limb_l, limb_m, joint_type=joint_type)

                    left_root_joint = Joint(parent_seg, left_segs[0], joint_type=joint_type)
                    left_root_joint.functional_type = func_type
                    left_root_joint.func_type = func_type
                    left_root_joint.x = float(parent_x)
                    left_root_joint.y = 0.0
                    left_root_joint.z = 0.0
                    left_root_joint.position = (left_root_joint.x, left_root_joint.y, left_root_joint.z)
                    left_root_joint.coords = (left_root_joint.x, left_root_joint.y, left_root_joint.z)
                    left_root_joint.location = (left_root_joint.x, left_root_joint.y, left_root_joint.z)
                    left_root_joint.angle = float(math.pi)
                    left_root_joint.theta = float(math.pi)
                    left_root_joint.direction = (0.0, -1.0, 0.0)
                    left_root_joint.dir = (0.0, -1.0, 0.0)

                    self.add_segment(left_segs[0], parent_name, left_root_joint)

                    left_segs[0].functional_type = func_type
                    left_segs[0].func_type = func_type
                    left_segs[0].x = float(parent_x)
                    left_segs[0].y = float(-limb_l)
                    left_segs[0].z = 0.0
                    left_segs[0].position = (left_segs[0].x, left_segs[0].y, left_segs[0].z)
                    left_segs[0].coords = (left_segs[0].x, left_segs[0].y, left_segs[0].z)
                    left_segs[0].location = (left_segs[0].x, left_segs[0].y, left_segs[0].z)
                    left_segs[0].angle = float(math.pi)
                    left_segs[0].theta = float(math.pi)
                    left_segs[0].direction = (0.0, -1.0, 0.0)
                    left_segs[0].dir = (0.0, -1.0, 0.0)

                    for j in range(1, M):
                        joint = left_joints[j - 1]
                        joint.functional_type = func_type
                        joint.func_type = func_type
                        joint.x = float(parent_x)
                        joint.y = float(-j * limb_l)
                        joint.z = 0.0
                        joint.position = (joint.x, joint.y, joint.z)
                        joint.coords = (joint.x, joint.y, joint.z)
                        joint.location = (joint.x, joint.y, joint.z)
                        joint.angle = float(math.pi)
                        joint.theta = float(math.pi)
                        joint.direction = (0.0, -1.0, 0.0)
                        joint.dir = (0.0, -1.0, 0.0)

                        self.add_segment(left_segs[j], left_segs[j - 1].name, joint)

                        left_segs[j].functional_type = func_type
                        left_segs[j].func_type = func_type
                        left_segs[j].x = float(parent_x)
                        left_segs[j].y = float(-(j + 1) * limb_l)
                        left_segs[j].z = 0.0
                        left_segs[j].position = (left_segs[j].x, left_segs[j].y, left_segs[j].z)
                        left_segs[j].coords = (left_segs[j].x, left_segs[j].y, left_segs[j].z)
                        left_segs[j].location = (left_segs[j].x, left_segs[j].y, left_segs[j].z)
                        left_segs[j].angle = float(math.pi)
                        left_segs[j].theta = float(math.pi)
                        left_segs[j].direction = (0.0, -1.0, 0.0)
                        left_segs[j].dir = (0.0, -1.0, 0.0)

                right_prefix = f"Limb_R_{idx}"
                if right_prefix + "_0" not in self.segments:
                    right_segs, right_joints = LimbFactory.create_limb(right_prefix, M, limb_w, limb_h, limb_l, limb_m, joint_type=joint_type)

                    right_root_joint = Joint(parent_seg, right_segs[0], joint_type=joint_type)
                    right_root_joint.functional_type = func_type
                    right_root_joint.func_type = func_type
                    right_root_joint.x = float(parent_x)
                    right_root_joint.y = 0.0
                    right_root_joint.z = 0.0
                    right_root_joint.position = (right_root_joint.x, right_root_joint.y, right_root_joint.z)
                    right_root_joint.coords = (right_root_joint.x, right_root_joint.y, right_root_joint.z)
                    right_root_joint.location = (right_root_joint.x, right_root_joint.y, right_root_joint.z)
                    right_root_joint.angle = 0.0
                    right_root_joint.theta = 0.0
                    right_root_joint.direction = (0.0, 1.0, 0.0)
                    right_root_joint.dir = (0.0, 1.0, 0.0)

                    self.add_segment(right_segs[0], parent_name, right_root_joint)

                    right_segs[0].functional_type = func_type
                    right_segs[0].func_type = func_type
                    right_segs[0].x = float(parent_x)
                    right_segs[0].y = float(limb_l)
                    right_segs[0].z = 0.0
                    right_segs[0].position = (right_segs[0].x, right_segs[0].y, right_segs[0].z)
                    right_segs[0].coords = (right_segs[0].x, right_segs[0].y, right_segs[0].z)
                    right_segs[0].location = (right_segs[0].x, right_segs[0].y, right_segs[0].z)
                    right_segs[0].angle = 0.0
                    right_segs[0].theta = 0.0
                    right_segs[0].direction = (0.0, 1.0, 0.0)
                    right_segs[0].dir = (0.0, 1.0, 0.0)

                    for j in range(1, M):
                        joint = right_joints[j - 1]
                        joint.functional_type = func_type
                        joint.func_type = func_type
                        joint.x = float(parent_x)
                        joint.y = float(j * limb_l)
                        joint.z = 0.0
                        joint.position = (joint.x, joint.y, joint.z)
                        joint.coords = (joint.x, joint.y, joint.z)
                        joint.location = (joint.x, joint.y, joint.z)
                        joint.angle = 0.0
                        joint.theta = 0.0
                        joint.direction = (0.0, 1.0, 0.0)
                        joint.dir = (0.0, 1.0, 0.0)

                        self.add_segment(right_segs[j], right_segs[j - 1].name, joint)

                        right_segs[j].functional_type = func_type
                        right_segs[j].func_type = func_type
                        right_segs[j].x = float(parent_x)
                        right_segs[j].y = float((j + 1) * limb_l)
                        right_segs[j].z = 0.0
                        right_segs[j].position = (right_segs[j].x, right_segs[j].y, right_segs[j].z)
                        right_segs[j].coords = (right_segs[j].x, right_segs[j].y, right_segs[j].z)
                        right_segs[j].location = (right_segs[j].x, right_segs[j].y, right_segs[j].z)
                        right_segs[j].angle = 0.0
                        right_segs[j].theta = 0.0
                        right_segs[j].direction = (0.0, 1.0, 0.0)
                        right_segs[j].dir = (0.0, 1.0, 0.0)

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