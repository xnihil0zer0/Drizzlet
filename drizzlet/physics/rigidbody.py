"""
Verlet particle solver implementation in pure Python.
This module provides a position-based Verlet integrator and collision resolver
that handles overlap resolution and collision response without velocity explosions.
"""
from typing import List, Tuple, Union, Optional

class VerletParticle:
    """
    A particle represented in Verlet integration.
    
    Attributes:
        position (List[float]): Current position of the particle.
        previous_position (List[float]): Position of the particle in the previous timestep.
        acceleration (List[float]): Current acceleration of the particle.
        mass (float): Mass of the particle. If <= 0 or inf, treated as immovable.
        radius (float): Radius of the particle.
    """

    def __init__(self, position: Union[List[float], Tuple[float, ...]], previous_position: Union[List[float], Tuple[float, ...]], acceleration: Union[List[float], Tuple[float, ...]], mass: float, radius: float) -> None:
        self.position = list(position)
        self.previous_position = list(previous_position)
        self.acceleration = list(acceleration)
        self.mass = float(mass)
        self.radius = float(radius)

class VerletSolver:
    """
    A solver that performs Verlet integration and collision resolution.
    
    Attributes:
        boundaries (list): A list of boundary constraints.
        gravity (List[float]): Gravity vector applied to all particles.
        restitution (float): Bounciness coefficient (restitution) for collisions.
    """

    def __init__(self, boundaries: Optional[list]=None, gravity: Optional[Union[List[float], Tuple[float, ...]]]=None, restitution: float=0.5) -> None:
        self.boundaries = boundaries if boundaries is not None else []
        self.gravity = list(gravity) if gravity is not None else []
        self.restitution = float(restitution)

    def integrate(self, particles: List[VerletParticle], dt: float, substeps: int=4) -> None:
        """
        Integrates particle positions over dt using substepping.
        
        Args:
            particles (List[VerletParticle]): The list of particles to integrate.
            dt (float): The main time step duration.
            substeps (int): The number of substeps to divide dt into.
        """
        if substeps <= 0 or dt <= 0.0:
            return
        dt_sub = dt / substeps
        for _ in range(substeps):
            for p in particles:
                new_pos = []
                for i in range(len(p.position)):
                    acc = p.acceleration[i]
                    if i < len(self.gravity):
                        acc += self.gravity[i]
                    val = 2.0 * p.position[i] - p.previous_position[i] + acc * dt_sub ** 2
                    new_pos.append(val)
                p.previous_position = list(p.position)
                p.position = new_pos
            self.resolve_collisions(particles)

    def resolve_collisions(self, particles: List[VerletParticle]) -> None:
        """
        Resolves overlap and applies collision response for all particles
        against each other and boundaries.
        
        Args:
            particles (List[VerletParticle]): The list of particles to resolve.
        """
        parsed_boundaries = []
        for b in self.boundaries:
            parsed = self._parse_boundary_spec(b)
            if parsed is not None:
                parsed_boundaries.append(parsed)
        iterations = 4
        n_particles = len(particles)
        for _ in range(iterations):
            for i in range(n_particles):
                p1 = particles[i]
                w1 = 0.0 if p1.mass <= 0.0 or p1.mass == float('inf') else 1.0 / p1.mass
                for j in range(i + 1, n_particles):
                    p2 = particles[j]
                    w2 = 0.0 if p2.mass <= 0.0 or p2.mass == float('inf') else 1.0 / p2.mass
                    if w1 == 0.0 and w2 == 0.0:
                        continue
                    dim = min(len(p1.position), len(p2.position))
                    diff = [x1 - x2 for x1, x2 in zip(p1.position[:dim], p2.position[:dim])]
                    dist = sum((x ** 2 for x in diff)) ** 0.5
                    r_sum = p1.radius + p2.radius
                    if dist < r_sum:
                        if dist > 0.0:
                            n = [d / dist for d in diff]
                        else:
                            n = [0.0] * dim
                            n[0] = 1.0
                        overlap = r_sum - dist
                        w_sum = w1 + w2
                        ratio1 = w1 / w_sum
                        ratio2 = w2 / w_sum
                        dp1 = [x * overlap * ratio1 for x in n]
                        dp2 = [-x * overlap * ratio2 for x in n]
                        p1_new = list(p1.position)
                        p2_new = list(p2.position)
                        for d_idx in range(dim):
                            p1_new[d_idx] += dp1[d_idx]
                            p2_new[d_idx] += dp2[d_idx]
                        v1 = [x - prev for x, prev in zip(p1.position, p1.previous_position)]
                        v2 = [x - prev for x, prev in zip(p2.position, p2.previous_position)]
                        v_rel_vec = [v1_i - v2_i for v1_i, v2_i in zip(v1[:dim], v2[:dim])]
                        v_rel = sum((vr * ni for vr, ni in zip(v_rel_vec, n)))
                        if v_rel < 0.0:
                            J = -(1.0 + self.restitution) * v_rel / w_sum
                            v1_new = list(v1)
                            v2_new = list(v2)
                            for d_idx in range(dim):
                                v1_new[d_idx] += J * w1 * n[d_idx]
                                v2_new[d_idx] -= J * w2 * n[d_idx]
                        else:
                            v1_new = v1
                            v2_new = v2
                        p1.position = p1_new
                        p2.position = p2_new
                        p1.previous_position = [x - vi for x, vi in zip(p1.position, v1_new)]
                        p2.previous_position = [x - vi for x, vi in zip(p2.position, v2_new)]
            for b_spec in parsed_boundaries:
                b_type = b_spec[0]
                if b_type == 'plane':
                    _, normal, point = b_spec
                    for p in particles:
                        dim = min(len(p.position), len(normal))
                        pos = p.position[:dim]
                        diff = [x - pt for x, pt in zip(pos, point[:dim])]
                        dist = sum((d * n for d, n in zip(diff, normal[:dim])))
                        if dist < p.radius:
                            overlap = p.radius - dist
                            p_new = list(p.position)
                            for d_idx in range(dim):
                                p_new[d_idx] += normal[d_idx] * overlap
                            v = [x - prev for x, prev in zip(p.position, p.previous_position)]
                            v_n = sum((vi * ni for vi, ni in zip(v[:dim], normal[:dim])))
                            if v_n < 0.0:
                                v_new = list(v)
                                for d_idx in range(dim):
                                    v_new[d_idx] -= (1.0 + self.restitution) * v_n * normal[d_idx]
                            else:
                                v_new = v
                            p.position = p_new
                            p.previous_position = [x - vi for x, vi in zip(p.position, v_new)]
                elif b_type == 'container':
                    _, center, radius = b_spec
                    for p in particles:
                        dim = min(len(p.position), len(center))
                        pos = p.position[:dim]
                        diff = [x - c for x, c in zip(pos, center[:dim])]
                        dist = sum((x ** 2 for x in diff)) ** 0.5
                        max_dist = radius - p.radius
                        if dist > max_dist:
                            if dist > 0.0:
                                normal = [-d / dist for d in diff]
                            else:
                                normal = [0.0] * dim
                                normal[0] = 1.0
                            overlap = dist - max_dist
                            p_new = list(p.position)
                            for d_idx in range(dim):
                                p_new[d_idx] += normal[d_idx] * overlap
                            v = [x - prev for x, prev in zip(p.position, p.previous_position)]
                            v_n = sum((vi * ni for vi, ni in zip(v[:dim], normal[:dim])))
                            if v_n < 0.0:
                                v_new = list(v)
                                for d_idx in range(dim):
                                    v_new[d_idx] -= (1.0 + self.restitution) * v_n * normal[d_idx]
                            else:
                                v_new = v
                            p.position = p_new
                            p.previous_position = [x - vi for x, vi in zip(p.position, v_new)]

    def _parse_boundary_spec(self, b) -> Optional[tuple]:
        """
        Parses a boundary spec of various formats into a unified representation.
        
        Returns:
            Either ('plane', normal, point) or ('container', center, radius) or None.
        """
        center = None
        radius = None
        if hasattr(b, 'center'):
            center = getattr(b, 'center')
            radius = getattr(b, 'radius', None)
        elif isinstance(b, dict) and 'center' in b:
            center = b.get('center')
            radius = b.get('radius')
        if center is not None and radius is not None:
            return ('container', [float(x) for x in center], float(radius))
        normal = None
        point = None
        distance = None
        if hasattr(b, 'normal'):
            normal = getattr(b, 'normal')
            if hasattr(b, 'point'):
                point = getattr(b, 'point')
            elif hasattr(b, 'distance'):
                distance = getattr(b, 'distance')
        elif isinstance(b, dict):
            normal = b.get('normal')
            point = b.get('point')
            distance = b.get('distance')
        elif isinstance(b, (list, tuple)) and len(b) == 2:
            normal = b[0]
            second = b[1]
            if isinstance(second, (list, tuple)):
                point = second
            else:
                try:
                    point = [float(x) for x in second]
                except (TypeError, ValueError):
                    distance = second
        if normal is None:
            return None
        normal = [float(x) for x in normal]
        L = sum((x ** 2 for x in normal)) ** 0.5
        if L > 0.0:
            normal = [x / L for x in normal]
        else:
            normal = [0.0] * len(normal)
            normal[0] = 1.0
        if point is not None:
            point = [float(x) for x in point]
        elif distance is not None:
            point = [x * float(distance) for x in normal]
        else:
            point = [0.0] * len(normal)
        return ('plane', normal, point)