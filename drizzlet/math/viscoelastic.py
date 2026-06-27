import math
from typing import Callable, Sequence

def _l1_approximation(history: Sequence[float], alpha: float, dt: float) -> float:
    var_0 = len(history) - 1
    if var_0 <= 0:
        return 0.0
    alpha = max(0.0, min(1.0, alpha))
    var_1 = 0.0
    for var_2 in range(var_0):
        var_3 = history[var_0 - var_2] - history[var_0 - var_2 - 1]
        if var_2 == 0:
            var_4 = 1.0
        else:
            var_5 = 1.0 - alpha
            if var_5 < 1e-08:
                var_4 = var_2 ** var_5 * math.expm1(var_5 * math.log1p(1.0 / var_2))
            else:
                var_4 = (var_2 + 1) ** var_5 - var_2 ** var_5
        var_1 += var_3 * var_4
    var_6 = math.gamma(2.0 - alpha)
    return var_1 / (var_6 * dt ** alpha)

def caputo_fractional_derivative(f_func: Callable[[float], float], alpha: float, t: float, dt: float) -> float:
    if t < 0.0:
        raise ValueError('Time t must be non-negative.')
    if dt <= 0.0:
        raise ValueError('Time step dt must be positive.')
    if not 0.0 <= alpha <= 1.0:
        raise ValueError('Fractional order alpha must be in [0, 1].')
    if t == 0.0:
        return 0.0
    if not callable(f_func):
        return 0.0
    var_0 = max(1, round(t / dt))
    var_1 = t / var_0
    var_2 = [f_func(var_6 * var_1) for var_6 in range(var_0 + 1)]
    return _l1_approximation(var_2, alpha, var_1)

def kelvin_voigt_stress(epsilon_history: Sequence[float], alpha: float, E_0: float, eta: float, dt: float) -> float:
    if not epsilon_history:
        raise ValueError('epsilon_history cannot be empty.')
    if dt <= 0.0:
        raise ValueError('Time step dt must be positive.')
    if not 0.0 <= alpha <= 1.0:
        raise ValueError('Fractional order alpha must be in [0, 1].')
    if E_0 < 0.0 or eta < 0.0:
        raise ValueError('E_0 and eta must be non-negative.')
    var_0 = epsilon_history[-1]
    var_1 = _l1_approximation(epsilon_history, alpha, dt)
    return E_0 * var_0 + eta * var_1