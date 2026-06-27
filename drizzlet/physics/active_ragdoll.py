from typing import List

class ActiveRagdollJoint:
    """
    Represents a single physical joint in an active ragdoll system, driven by a
    PD controller with maximum gain limit, damping, and torque limits.
    """

    def __init__(self, current_angle: float, target_angle: float, angular_velocity: float, torque_limit: float, Kp_max: float, Kd: float):
        self.current_angle = current_angle
        self.target_angle = target_angle
        self.angular_velocity = angular_velocity
        self.torque_limit = torque_limit
        self.Kp_max = Kp_max
        self.Kd = Kd
        self.torque = 0.0

    def calculate_torque(self, stamina: float, damage_factor: float) -> float:
        """
        Calculates and returns the joint torque using the PD control law:
        tau = Kp * (target_angle - current_angle) - Kd * angular_velocity.
        The proportional gain Kp is scaled by stamina and damage_factor:
        Kp = Kp_max * stamina * (1.0 - damage_factor).
        The final torque is clamped within [-torque_limit, torque_limit].
        """
        effective_damage = max(0.0, min(1.0, damage_factor))
        Kp = self.Kp_max * stamina * (1.0 - effective_damage)
        tau = Kp * (self.target_angle - self.current_angle) - self.Kd * self.angular_velocity
        limit = max(0.0, self.torque_limit)
        self.torque = max(-limit, min(limit, tau))
        return self.torque

class MuscleFatigueSystem:
    """
    Tracks and updates muscle stamina based on mechanical work and recovery rate.
    """

    def __init__(self, stamina: float, recovery_tau: float, fatigue_gamma: float):
        self.stamina = max(0.0, min(1.0, stamina))
        self.recovery_tau = recovery_tau
        self.fatigue_gamma = fatigue_gamma

    def tick(self, joints: List[ActiveRagdollJoint], dt: float, damage_factor: float) -> None:
        """
        Simulates one timestep of duration dt.
        Updates the torque of each joint and integrates the muscle stamina:
        dS_muscle/dt = (1.0 - S_muscle) / recovery_tau - fatigue_gamma * sum_j |tau_j * omega_j|
        Stamina is clamped to [0.0, 1.0].
        """
        for joint in joints:
            joint.calculate_torque(self.stamina, damage_factor)
        if dt <= 0.0:
            return
        power_sum = 0.0
        for joint in joints:
            power_sum += abs(joint.torque * joint.angular_velocity)
        if self.recovery_tau > 0.0:
            recovery_term = (1.0 - self.stamina) / self.recovery_tau
        else:
            recovery_term = 0.0
        depletion_term = self.fatigue_gamma * power_sum
        self.stamina += dt * (recovery_term - depletion_term)
        self.stamina = max(0.0, min(1.0, self.stamina))