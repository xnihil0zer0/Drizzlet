import sys
import os
import math
import pytest
current_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
repo_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.insert(0, repo_root)
sys.path.insert(0, os.path.join(repo_root, 'src'))
from drizzlet.math.quaternion import Quaternion, swing_twist_decompose, apply_ellipsoidal_constraints
from drizzlet.math.viscoelastic import caputo_fractional_derivative, kelvin_voigt_stress
from drizzlet.math.prng import murmurhash3_32, SplitMix32, Xoshiro128StarStar

@pytest.fixture
def t2_function():
    return lambda t: t ** 2

def test_oracle_swing_twist_decomposition_gimbal_lock():
    q = Quaternion(0.0, 1.0, 0.0, 0.0)
    axis = (0.0, 0.0, 1.0)
    q_swing, q_twist = swing_twist_decompose(q, axis)
    q_recon = q_swing * q_twist
    assert math.isclose(abs(q_recon.w * q.w + q_recon.x * q.x + q_recon.y * q.y + q_recon.z * q.z), 1.0, abs_tol=1e-07)
    assert math.isclose(q_twist.w, 1.0, abs_tol=1e-07)
    angle = math.radians(179.9)
    q_near = Quaternion.from_axis_angle((1.0, 0.0, 0.0), angle)
    q_swing_near, q_twist_near = swing_twist_decompose(q_near, axis)
    q_recon_near = q_swing_near * q_twist_near
    assert math.isclose(abs(q_recon_near.w * q_near.w + q_recon_near.x * q_near.x + q_recon_near.y * q_near.y + q_recon_near.z * q_near.z), 1.0, abs_tol=1e-07)

def test_quaternion_swing_twist_decomposition_gimbal_lock():
    return test_oracle_swing_twist_decomposition_gimbal_lock()

def test_oracle_caputo_solver_analytic_t2(t2_function):
    dt = 2e-06
    t = 0.05
    for alpha in [0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0]:
        val = caputo_fractional_derivative(t2_function, alpha, t, dt)
        if alpha == 0.0:
            analytic = t ** 2
        elif alpha == 1.0:
            analytic = 2.0 * t
        else:
            analytic = 2.0 / math.gamma(3.0 - alpha) * t ** (2.0 - alpha)
        assert math.isclose(val, analytic, abs_tol=1e-05)

def test_caputo_solver_analytic_t2(t2_function):
    return test_oracle_caputo_solver_analytic_t2(t2_function)

def test_oracle_prng_reference_vectors():
    assert murmurhash3_32(b'', 0) == 0
    assert murmurhash3_32(b'', 1) == 1364076727
    assert murmurhash3_32(b'', 4294967295) == 2180083513
    assert murmurhash3_32(b'\xff\xff\xff\xff', 0) == 1982413648
    assert murmurhash3_32(b'!Ce\x87', 0) == 4116402539
    assert murmurhash3_32(b'!Ce\x87', 1350757870) == 593689054
    sm = SplitMix32(1)
    assert sm.next_u32() == 2527132011
    assert sm.next_u32() == 314344336
    assert sm.next_u32() == 2535364964
    rng = Xoshiro128StarStar(1)
    assert rng.next_u32() == 2442144158
    assert rng.next_u32() == 3238099751
    assert rng.next_u32() == 3819917871
    rng_manual = Xoshiro128StarStar(1)
    rng_manual._state = [1, 2, 3, 4]
    assert rng_manual.next_u32() == 11520
    assert rng_manual.next_u32() == 0
    assert rng_manual.next_u32() == 5927040

def test_prng_reference_vectors():
    return test_oracle_prng_reference_vectors()

def test_oracle_negative_controls():
    theta_max_x = 1.0
    theta_max_y = 1.0
    theta_max_z = 1.0
    q = Quaternion.from_axis_angle((1.0, 0.0, 0.0), 0.1) * Quaternion.from_axis_angle((0.0, 0.0, 1.0), 0.1)
    q_constrained = apply_ellipsoidal_constraints(q, theta_max_x, theta_max_y, theta_max_z, axis=(0, 0, 1))
    assert math.isclose(q_constrained.w, q.w, abs_tol=1e-07)
    assert math.isclose(q_constrained.x, q.x, abs_tol=1e-07)
    assert math.isclose(q_constrained.y, q.y, abs_tol=1e-07)
    assert math.isclose(q_constrained.z, q.z, abs_tol=1e-07)
    epsilon_history = [0.0, 0.1, 0.2, 0.15, 0.3]
    E_0 = 100.0
    eta = 0.0
    alpha = 0.5
    dt = 0.01
    stress = kelvin_voigt_stress(epsilon_history, alpha, E_0, eta, dt)
    expected_stress = E_0 * epsilon_history[-1]
    assert math.isclose(stress, expected_stress, abs_tol=1e-12)

def test_negative_controls_swing_boundaries():
    return test_oracle_negative_controls()

def test_oracle_integrated_viscoelastic_step():
    c = 2.0
    dt = 0.01
    n = 50
    t = n * dt
    epsilon_history = [c * i * dt for i in range(n + 1)]
    E_0 = 10.0
    eta = 5.0
    alpha = 0.5
    stress = kelvin_voigt_stress(epsilon_history, alpha, E_0, eta, dt)
    analytic_derivative = c * t ** (1.0 - alpha) / math.gamma(2.0 - alpha)
    analytic_stress = E_0 * (c * t) + eta * analytic_derivative
    assert math.isclose(stress, analytic_stress, abs_tol=1e-12)

def test_viscoelastic_integrated_step():
    return test_oracle_integrated_viscoelastic_step()

def test_oracle_xoshiro_periodicity_property():
    rng = Xoshiro128StarStar(42)
    seen_states = set()
    outputs = []
    for _ in range(1000):
        current_state = tuple(rng._state)
        assert current_state not in seen_states, 'State repeated within 1000 steps!'
        assert any((x != 0 for x in current_state)), 'State became all-zero!'
        seen_states.add(current_state)
        val = rng.next_u32()
        assert 0 <= val <= 4294967295
        outputs.append(val)
    assert len(set(outputs)) > 900

def test_prng_xoshiro_periodicity_property():
    return test_oracle_xoshiro_periodicity_property()

def test_oracle_singularities_regression():
    with pytest.raises(ValueError, match='Seed value cannot be zero'):
        Xoshiro128StarStar(0)
    rng = Xoshiro128StarStar(1)
    rng._state = [0, 0, 0, 0]
    with pytest.raises(ValueError, match='State is all-zero'):
        rng.next_u32()
    q = Quaternion(1.0, 0.0, 0.0, 0.0)
    q_swing, q_twist = swing_twist_decompose(q, (0.0, 0.0, 0.0))
    assert q_swing == (1.0, 0.0, 0.0, 0.0)
    assert q_twist == (1.0, 0.0, 0.0, 0.0)
    q_large = Quaternion.from_axis_angle((1.0, 0.0, 0.0), 0.5)
    q_constrained = apply_ellipsoidal_constraints(q_large, 0.0, 0.0, 0.0, axis=(0, 0, 1))
    assert math.isclose(q_constrained.w, 1.0, abs_tol=1e-07)
    assert math.isclose(q_constrained.x, 0.0, abs_tol=1e-07)
    assert math.isclose(q_constrained.y, 0.0, abs_tol=1e-07)
    assert math.isclose(q_constrained.z, 0.0, abs_tol=1e-07)

def test_singularities_regression():
    return test_oracle_singularities_regression()

@pytest.mark.skipif(False, reason='Always run this test')
def test_quaternion_properties_basic():
    q = Quaternion(1.0, 2.0, 3.0, 4.0)
    assert q.w == 1.0
    assert q.x == 2.0
    assert q.y == 3.0
    assert q.z == 4.0
    assert isinstance(q, tuple)
    assert len(q) == 4
    with pytest.raises(TypeError):
        q[0] = 5.0
    q_conj = q.conjugate()
    assert q_conj == (1.0, -2.0, -3.0, -4.0)
    assert q.norm_sq() == 30.0
    assert math.isclose(q.norm(), math.sqrt(30.0), abs_tol=1e-12)
    q1 = Quaternion(1.0, 0.0, 1.0, 0.0)
    q2 = Quaternion(1.0, 0.5, 0.0, 0.0)
    res = q1 * q2
    assert res == (1.0, 0.5, 1.0, -0.5)

def test_quaternion_swing_twist_normal_cases():
    axis = (0.0, 0.0, 1.0)
    q_pure_twist = Quaternion.from_axis_angle(axis, 0.5)
    q_s, q_t = swing_twist_decompose(q_pure_twist, axis)
    assert math.isclose(q_s.w, 1.0, abs_tol=1e-07)
    assert math.isclose(q_s.x, 0.0, abs_tol=1e-07)
    assert math.isclose(q_s.y, 0.0, abs_tol=1e-07)
    assert math.isclose(q_s.z, 0.0, abs_tol=1e-07)
    assert math.isclose(q_t.w, q_pure_twist.w, abs_tol=1e-07)
    assert math.isclose(q_t.z, q_pure_twist.z, abs_tol=1e-07)
    q_pure_swing = Quaternion.from_axis_angle((1.0, 0.0, 0.0), 0.5)
    q_s2, q_t2 = swing_twist_decompose(q_pure_swing, axis)
    assert math.isclose(q_t2.w, 1.0, abs_tol=1e-07)
    assert math.isclose(q_t2.x, 0.0, abs_tol=1e-07)
    assert math.isclose(q_t2.y, 0.0, abs_tol=1e-07)
    assert math.isclose(q_t2.z, 0.0, abs_tol=1e-07)
    assert math.isclose(q_s2.w, q_pure_swing.w, abs_tol=1e-07)
    assert math.isclose(q_s2.x, q_pure_swing.x, abs_tol=1e-07)

def test_caputo_solver_boundaries_alpha():
    f = lambda t: t ** 3
    t = 0.5
    dt = 0.01
    val_0 = caputo_fractional_derivative(f, 0.0, t, dt)
    assert math.isclose(val_0, t ** 3, abs_tol=1e-12)
    val_1 = caputo_fractional_derivative(f, 1.0, t, dt)
    assert 0.7 < val_1 < 0.8
    with pytest.raises(ValueError, match='Fractional order alpha must be in'):
        caputo_fractional_derivative(f, -0.1, t, dt)
    with pytest.raises(ValueError, match='Fractional order alpha must be in'):
        caputo_fractional_derivative(f, 1.1, t, dt)

def test_murmurhash3_types_unsupported():
    h_str = murmurhash3_32('hello', seed=42)
    h_bytes = murmurhash3_32(b'hello', seed=42)
    assert h_str == h_bytes
    h_ba = murmurhash3_32(bytearray(b'hello'), seed=42)
    assert h_ba == h_bytes
    h_mv = murmurhash3_32(memoryview(b'hello'), seed=42)
    assert h_mv == h_bytes
    h_int32 = murmurhash3_32(12345, seed=0)
    h_int64 = murmurhash3_32(1234567890123, seed=0)
    h_large = murmurhash3_32(10 ** 30, seed=0)
    assert isinstance(h_int32, int)
    assert isinstance(h_int64, int)
    assert isinstance(h_large, int)
    with pytest.raises(TypeError, match='Unsupported key type'):
        murmurhash3_32([1, 2, 3])

def test_oracle_monkeypatch_example(monkeypatch):
    state = []

    def mock_next_u32(self):
        state.append(1)
        return 999
    monkeypatch.setattr(SplitMix32, 'next_u32', mock_next_u32)
    sm = SplitMix32(1)
    assert sm.next_u32() == 999
    assert state == [1]