"""
Oracle test suite for verifying Verlet integration, active ragdoll fatigue, and QP-CBF solver.
"""
import sys
import os
import math
from typing import List
import pytest
current_dir = os.path.dirname(os.path.abspath(__file__))
root_found = False
for _ in range(5):
    if os.path.exists(os.path.join(current_dir, 'drizzlet')):
        sys.path.insert(0, current_dir)
        root_found = True
        break
    current_dir = os.path.dirname(current_dir)
if not root_found:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from drizzlet.physics.rigidbody import VerletParticle, VerletSolver
from drizzlet.physics.qp_solver import QPCBFSolver
from drizzlet.physics.active_ragdoll import ActiveRagdollJoint, MuscleFatigueSystem

def test_oracle_verlet_overlap():
    """
    Verify Verlet solver resolves overlapping collisions over 4 substeps without velocity explosion.
    Uses highly overlapping particles at high velocity towards each other.
    """
    p1 = VerletParticle(position=[0.0, 0.0], previous_position=[-0.00125, 0.0], acceleration=[0.0, 0.0], mass=1.0, radius=1.0)
    p2 = VerletParticle(position=[1.0, 0.0], previous_position=[1.00125, 0.0], acceleration=[0.0, 0.0], mass=1.0, radius=1.0)
    solver = VerletSolver(restitution=0.5)
    solver.integrate([p1, p2], dt=0.01, substeps=4)
    dist = math.sqrt((p1.position[0] - p2.position[0]) ** 2 + (p1.position[1] - p2.position[1]) ** 2)
    assert dist >= 1.99
    dt_sub = 0.01 / 4
    v1_impl = (p1.position[0] - p1.previous_position[0]) / dt_sub
    v2_impl = (p2.position[0] - p2.previous_position[0]) / dt_sub
    assert abs(v1_impl) < 2.0
    assert abs(v2_impl) < 2.0

def test_oracle_pd_fatigue_scaling():
    """
    Verify PD controller torque scales down as muscle fatigue increases.
    Also verifies damage factor of 1.0 showing zero applied PD torque.
    """
    joint = ActiveRagdollJoint(current_angle=0.0, target_angle=1.0, angular_velocity=0.0, torque_limit=100.0, Kp_max=10.0, Kd=1.0)
    tau_full = joint.calculate_torque(stamina=1.0, damage_factor=0.0)
    assert abs(tau_full - 10.0) < 1e-06
    tau_half = joint.calculate_torque(stamina=0.5, damage_factor=0.0)
    assert abs(tau_half - 5.0) < 1e-06
    tau_damaged = joint.calculate_torque(stamina=1.0, damage_factor=1.0)
    assert abs(tau_damaged - 0.0) < 1e-06
    system = MuscleFatigueSystem(stamina=1.0, recovery_tau=10.0, fatigue_gamma=0.5)
    joint_active = ActiveRagdollJoint(current_angle=0.0, target_angle=1.0, angular_velocity=2.0, torque_limit=100.0, Kp_max=10.0, Kd=1.0)
    system.tick([joint_active], dt=0.1, damage_factor=0.0)
    assert abs(system.stamina - 0.2) < 1e-06
    joint_idle = ActiveRagdollJoint(current_angle=0.0, target_angle=0.0, angular_velocity=0.0, torque_limit=100.0, Kp_max=10.0, Kd=1.0)
    system.tick([joint_idle], dt=1.0, damage_factor=0.0)
    assert abs(system.stamina - 0.28) < 1e-06

def test_oracle_qp_cbf_wall_avoidance():
    """
    Verify QP solver projects forces onto Coulomb friction cone and projects
    forces heading straight towards safety boundaries tangent/zero.
    """
    solver = QPCBFSolver(gamma=1.0, slack_weight=1000.0)
    proj = solver.project_force_tangent(force=[1.0, 0.5], normal=[0.0, 1.0], mu=0.5)
    assert abs(proj[0] - 0.4) < 1e-05
    assert abs(proj[1] - 0.8) < 1e-05
    proj_straight = solver.project_force_tangent(force=[0.0, -1.0], normal=[0.0, 1.0], mu=0.5)
    assert abs(proj_straight[0]) < 1e-05
    assert abs(proj_straight[1]) < 1e-05
    u_safe = solver.solve(x=[0.1, 0.0], u_nominal=[1.0, 2.0], h_val=0.1, dh_dx=[1.0, 0.0], friction_mu=0.5)
    assert len(u_safe) == 2
    assert u_safe[1] <= 0.5 * u_safe[0] + 1e-05

def test_oracle_skeletal_torque_clamp():
    """
    Verify skeletal torque clamping prevents torque values from exceeding joint limit thresholds.
    """
    joint_pos = ActiveRagdollJoint(current_angle=0.0, target_angle=2.0, angular_velocity=0.0, torque_limit=5.0, Kp_max=100.0, Kd=1.0)
    torque_pos = joint_pos.calculate_torque(stamina=1.0, damage_factor=0.0)
    assert torque_pos == 5.0
    joint_neg = ActiveRagdollJoint(current_angle=2.0, target_angle=0.0, angular_velocity=0.0, torque_limit=5.0, Kp_max=100.0, Kd=1.0)
    torque_neg = joint_neg.calculate_torque(stamina=1.0, damage_factor=0.0)
    assert torque_neg == -5.0
    joint_neg_limit = ActiveRagdollJoint(current_angle=0.0, target_angle=1.0, angular_velocity=0.0, torque_limit=-10.0, Kp_max=10.0, Kd=1.0)
    torque_neg_limit = joint_neg_limit.calculate_torque(stamina=1.0, damage_factor=0.0)
    assert torque_neg_limit == 0.0

def test_oracle_combined_physics_loop():
    """
    Verify simultaneous fatigue depletion and boundary avoidance in a combined loop.
    """
    p = VerletParticle(position=[0.5, 0.0], previous_position=[0.5, 0.0], acceleration=[0.0, 0.0], mass=1.0, radius=0.1)
    joint = ActiveRagdollJoint(current_angle=0.0, target_angle=1.0, angular_velocity=0.5, torque_limit=5.0, Kp_max=10.0, Kd=0.5)
    fatigue = MuscleFatigueSystem(stamina=1.0, recovery_tau=5.0, fatigue_gamma=0.2)
    qp = QPCBFSolver(gamma=1.0, slack_weight=100.0)
    solver = VerletSolver(restitution=0.0)
    dt = 0.1
    for _ in range(10):
        tau = joint.calculate_torque(fatigue.stamina, damage_factor=0.0)
        fatigue.tick([joint], dt=dt, damage_factor=0.0)
        u_nominal = [-tau, 0.0]
        h_val = p.position[0] - p.radius
        dh_dx = [1.0, 0.0]
        u_safe = qp.solve(x=p.position, u_nominal=u_nominal, h_val=h_val, dh_dx=dh_dx, friction_mu=0.5)
        p.acceleration = [u_safe[0] / p.mass, u_safe[1] / p.mass]
        solver.integrate([p], dt=dt, substeps=4)
    assert fatigue.stamina < 1.0
    assert p.position[0] >= p.radius - 1e-05

def test_oracle_energy_bounds_property():
    """
    Verify energy bounds property (no energy explosion).
    """
    boundary = {'center': [0.0, 0.0], 'radius': 5.0}
    solver = VerletSolver(boundaries=[boundary], restitution=0.8)
    p1 = VerletParticle(position=[-1.0, 0.0], previous_position=[-0.8, 0.0], acceleration=[0.0, 0.0], mass=1.0, radius=0.5)
    p2 = VerletParticle(position=[1.0, 0.0], previous_position=[0.8, 0.0], acceleration=[0.0, 0.0], mass=1.0, radius=0.5)
    p3 = VerletParticle(position=[0.0, 1.0], previous_position=[0.0, 0.8], acceleration=[0.0, 0.0], mass=2.0, radius=0.5)
    particles = [p1, p2, p3]
    dt = 0.05
    substeps = 4
    dt_sub = dt / substeps

    def get_ke(parts):
        ke = 0.0
        for p in parts:
            vx = (p.position[0] - p.previous_position[0]) / dt_sub
            vy = (p.position[1] - p.previous_position[1]) / dt_sub
            ke += 0.5 * p.mass * (vx ** 2 + vy ** 2)
        return ke
    initial_ke = get_ke(particles)
    for _ in range(20):
        solver.integrate(particles, dt=dt, substeps=substeps)
        current_ke = get_ke(particles)
        assert current_ke < initial_ke * 1.5

def test_oracle_cbf_boundary_crossing_prevention():
    """
    Verify CBF boundary crossing prevention under continuous force.
    """
    qp = QPCBFSolver(gamma=1.0, slack_weight=1000.0)
    radius = 0.01
    x = [0.05, 0.0]
    dt = 0.01
    for _ in range(50):
        h_val = x[0] - radius
        dh_dx = [1.0, 0.0]
        u_safe = qp.solve(x=x, u_nominal=[-100.0, 0.0], h_val=h_val, dh_dx=dh_dx, friction_mu=0.5)
        x[0] += dt * u_safe[0]
        x[1] += dt * u_safe[1]
        assert x[0] >= radius - 1e-07

def test_oracle_verlet_zero_dt():
    """
    Verify Verlet solver handling of dt <= 0 or substeps <= 0 does not change state.
    """
    p = VerletParticle(position=[1.0, 2.0], previous_position=[0.9, 1.9], acceleration=[1.0, 1.0], mass=1.0, radius=0.5)
    solver = VerletSolver()
    solver.integrate([p], dt=0.0, substeps=4)
    assert p.position == [1.0, 2.0]
    assert p.previous_position == [0.9, 1.9]
    solver.integrate([p], dt=0.1, substeps=0)
    assert p.position == [1.0, 2.0]
    assert p.previous_position == [0.9, 1.9]

def test_oracle_pd_stamina_limits():
    """
    Verify MuscleFatigueSystem stamina clamping behaviour.
    """
    system_high = MuscleFatigueSystem(stamina=1.5, recovery_tau=1.0, fatigue_gamma=1.0)
    assert system_high.stamina == 1.0
    system_low = MuscleFatigueSystem(stamina=-0.5, recovery_tau=1.0, fatigue_gamma=1.0)
    assert system_low.stamina == 0.0
    joint_active = ActiveRagdollJoint(current_angle=0.0, target_angle=1.0, angular_velocity=10.0, torque_limit=100.0, Kp_max=100.0, Kd=1.0)
    system_low.tick([joint_active], dt=1.0, damage_factor=0.0)
    assert system_low.stamina == 0.0
    system_rec = MuscleFatigueSystem(stamina=0.9, recovery_tau=0.01, fatigue_gamma=1.0)
    joint_idle = ActiveRagdollJoint(current_angle=0.0, target_angle=0.0, angular_velocity=0.0, torque_limit=10.0, Kp_max=1.0, Kd=1.0)
    system_rec.tick([joint_idle], dt=1.0, damage_factor=0.0)
    assert system_rec.stamina == 1.0

def test_oracle_qp_near_singular():
    """
    Verify QPCBFSolver near-singular cost matrix handling and empty/zero-dimensional inputs.
    """
    solver = QPCBFSolver()
    u_nominal = [1.0, 2.0]
    Q_matrix = [[0.0, 0.0], [0.0, 0.0]]
    u_safe = solver.solve(x=[0.0, 0.0], u_nominal=u_nominal, h_val=1.0, dh_dx=[1.0, 0.0], friction_mu=0.5, Q_matrix=Q_matrix)
    assert len(u_safe) == 2
    u_empty = solver.solve(x=[], u_nominal=[], h_val=1.0, dh_dx=[], friction_mu=0.5)
    assert u_empty == []

def test_oracle_verlet_plane_boundary():
    """
    Verify Verlet solver resolves collision with a plane boundary constraint.
    """
    boundary = {'normal': [0.0, 1.0], 'point': [0.0, 0.0]}
    solver = VerletSolver(boundaries=[boundary], restitution=0.6)
    p = VerletParticle(position=[0.0, 0.1], previous_position=[0.0, 0.2], acceleration=[0.0, 0.0], mass=1.0, radius=0.5)
    solver.integrate([p], dt=0.01, substeps=1)
    assert p.position[1] >= 0.5 - 1e-06
    v_impl_y = (p.position[1] - p.previous_position[1]) / 0.01
    assert v_impl_y > 0.0

def test_oracle_qp_cbf_friction_cone_boundary():
    """
    Verify QPCBFSolver project_force_tangent boundary cases.
    """
    solver = QPCBFSolver()
    proj_mu_zero = solver.project_force_tangent(force=[1.0, 1.0], normal=[0.0, 1.0], mu=0.0)
    assert abs(proj_mu_zero[0]) < 1e-09
    assert abs(proj_mu_zero[1] - 1.0) < 1e-09
    proj_inside = solver.project_force_tangent(force=[0.1, 1.0], normal=[0.0, 1.0], mu=0.5)
    assert abs(proj_inside[0] - 0.1) < 1e-09
    assert abs(proj_inside[1] - 1.0) < 1e-09
    proj_zero_norm = solver.project_force_tangent(force=[1.0, 1.0], normal=[0.0, 0.0], mu=0.5)
    assert len(proj_zero_norm) == 2