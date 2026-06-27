import math
from typing import Tuple, Union, List

def _normalize_vector(v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    norm = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if norm < 1e-12:
        return (0.0, 0.0, 0.0)
    return (v[0] / norm, v[1] / norm, v[2] / norm)

def _cross_product(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

def _dot_product(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def _get_local_axes(axis: Tuple[float, float, float]) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]:
    w = _normalize_vector(axis)
    if w == (0.0, 0.0, 0.0):
        w = (0.0, 0.0, 1.0)
    if abs(w[0]) < 1e-06 and abs(w[1]) < 1e-06:
        sign = 1.0 if w[2] >= 0 else -1.0
        return ((1.0, 0.0, 0.0), (0.0, sign, 0.0), w)
    if abs(w[0]) < 0.707:
        u = (1.0 - w[0] * w[0], -w[0] * w[1], -w[0] * w[2])
    else:
        u = (-w[1] * w[0], 1.0 - w[1] * w[1], -w[1] * w[2])
    u = _normalize_vector(u)
    v = _cross_product(w, u)
    return (u, v, w)

def project_to_ellipse(x0: float, y0: float, a: float, b: float) -> Tuple[float, float]:
    a = abs(a)
    b = abs(b)
    if a <= 1e-09 and b <= 1e-09:
        return (0.0, 0.0)
    if a <= 1e-09:
        return (0.0, max(-b, min(b, y0)))
    if b <= 1e-09:
        return (max(-a, min(a, x0)), 0.0)
    if (x0 / a) ** 2 + (y0 / b) ** 2 <= 1.0:
        return (x0, y0)
    low = 0.0
    high = math.sqrt(a * a * x0 * x0 + b * b * y0 * y0)
    for _ in range(50):
        mid = 0.5 * (low + high)
        val = (a * x0 / (a * a + mid)) ** 2 + (b * y0 / (b * b + mid)) ** 2
        if val > 1.0:
            low = mid
        else:
            high = mid
    L = 0.5 * (low + high)
    x = a * a * x0 / (a * a + L)
    y = b * b * y0 / (b * b + L)
    return (x, y)

class Quaternion(tuple):
    """
    Pure-Python Quaternion implementation inheriting from tuple for performance,
    immutability, and 100% tuple compatibility.
    """

    def __new__(cls, w: float, x: float, y: float, z: float):
        return super().__new__(cls, (float(w), float(x), float(y), float(z)))

    @property
    def w(self) -> float:
        return self[0]

    @property
    def x(self) -> float:
        return self[1]

    @property
    def y(self) -> float:
        return self[2]

    @property
    def z(self) -> float:
        return self[3]

    def __mul__(self, other: Union['Quaternion', Tuple[float, float, float, float], List[float]]) -> 'Quaternion':
        if isinstance(other, (tuple, list)) and len(other) == 4:
            w1, x1, y1, z1 = self
            w2, x2, y2, z2 = other
            return Quaternion(w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2)
        elif isinstance(other, (int, float)):
            return Quaternion(self[0] * other, self[1] * other, self[2] * other, self[3] * other)
        return NotImplemented

    def __rmul__(self, other: Union[int, float]) -> 'Quaternion':
        if isinstance(other, (int, float)):
            return Quaternion(self[0] * other, self[1] * other, self[2] * other, self[3] * other)
        return NotImplemented

    def conjugate(self) -> 'Quaternion':
        return Quaternion(self[0], -self[1], -self[2], -self[3])

    def norm_sq(self) -> float:
        return self[0] ** 2 + self[1] ** 2 + self[2] ** 2 + self[3] ** 2

    def norm(self) -> float:
        return math.sqrt(self.norm_sq())

    def normalize(self) -> 'Quaternion':
        n = self.norm()
        if n < 1e-12:
            return Quaternion(1.0, 0.0, 0.0, 0.0)
        return Quaternion(self[0] / n, self[1] / n, self[2] / n, self[3] / n)

    def inverse(self) -> 'Quaternion':
        ns = self.norm_sq()
        if ns < 1e-12:
            return Quaternion(1.0, 0.0, 0.0, 0.0)
        return Quaternion(self[0] / ns, -self[1] / ns, -self[2] / ns, -self[3] / ns)

    def to_axis_angle(self) -> Tuple[Tuple[float, float, float], float]:
        q = self.normalize()
        qw, qx, qy, qz = q
        if qw < 0:
            qw, qx, qy, qz = (-qw, -qx, -qy, -qz)
        angle = 2.0 * math.acos(max(-1.0, min(1.0, qw)))
        sin_half = math.sqrt(max(0.0, 1.0 - qw * qw))
        if sin_half < 1e-08:
            axis = (1.0, 0.0, 0.0)
        else:
            axis = (qx / sin_half, qy / sin_half, qz / sin_half)
        return (axis, angle)

    @classmethod
    def from_axis_angle(cls, axis: Tuple[float, float, float], angle: float) -> 'Quaternion':
        ax, ay, az = axis
        norm = math.sqrt(ax * ax + ay * ay + az * az)
        if norm < 1e-12:
            return cls(1.0, 0.0, 0.0, 0.0)
        ax, ay, az = (ax / norm, ay / norm, az / norm)
        sin_half = math.sin(angle / 2.0)
        cos_half = math.cos(angle / 2.0)
        return cls(cos_half, ax * sin_half, ay * sin_half, az * sin_half)

    def __repr__(self) -> str:
        return f'Quaternion({self[0]:.6f}, {self[1]:.6f}, {self[2]:.6f}, {self[3]:.6f})'

def _to_tuple(q: Union[Quaternion, Tuple[float, float, float, float], List[float]]) -> Tuple[float, float, float, float]:
    if hasattr(q, 'w'):
        return (float(q.w), float(q.x), float(q.y), float(q.z))
    if isinstance(q, (tuple, list)) and len(q) == 4:
        return (float(q[0]), float(q[1]), float(q[2]), float(q[3]))
    raise TypeError(f'Invalid quaternion representation: {type(q)}')

def _preserve_type(input_q, result_tuple):
    if isinstance(input_q, Quaternion):
        return Quaternion(*result_tuple)
    if isinstance(input_q, list):
        return list(result_tuple)
    if isinstance(input_q, tuple):
        return result_tuple
    return Quaternion(*result_tuple)

def multiply(q1, q2):
    t1 = _to_tuple(q1)
    t2 = _to_tuple(q2)
    w1, x1, y1, z1 = t1
    w2, x2, y2, z2 = t2
    res = (w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2)
    return _preserve_type(q1, res)

def conjugate(q):
    w, x, y, z = _to_tuple(q)
    return _preserve_type(q, (w, -x, -y, -z))

def inverse(q):
    w, x, y, z = _to_tuple(q)
    ns = w * w + x * x + y * y + z * z
    if ns < 1e-12:
        return _preserve_type(q, (1.0, 0.0, 0.0, 0.0))
    return _preserve_type(q, (w / ns, -x / ns, -y / ns, -z / ns))

def normalize(q):
    w, x, y, z = _to_tuple(q)
    n = math.sqrt(w * w + x * x + y * y + z * z)
    if n < 1e-12:
        return _preserve_type(q, (1.0, 0.0, 0.0, 0.0))
    return _preserve_type(q, (w / n, x / n, y / n, z / n))

def from_axis_angle(axis, angle):
    return Quaternion.from_axis_angle(axis, angle)

def to_axis_angle(q):
    qw, qx, qy, qz = _to_tuple(q)
    if qw < 0:
        qw, qx, qy, qz = (-qw, -qx, -qy, -qz)
    n = math.sqrt(qw * qw + qx * qx + qy * qy + qz * qz)
    if n < 1e-12:
        return ((1.0, 0.0, 0.0), 0.0)
    qw, qx, qy, qz = (qw / n, qx / n, qy / n, qz / n)
    angle = 2.0 * math.acos(max(-1.0, min(1.0, qw)))
    sin_half = math.sqrt(max(0.0, 1.0 - qw * qw))
    if sin_half < 1e-08:
        axis = (1.0, 0.0, 0.0)
    else:
        axis = (qx / sin_half, qy / sin_half, qz / sin_half)
    return (axis, angle)

def swing_twist_decompose(q, axis=(0, 0, 1)):
    qw, qx, qy, qz = _to_tuple(q)
    ax, ay, az = axis
    ax_norm = ax * ax + ay * ay + az * az
    if ax_norm < 1e-12:
        ax, ay, az = (0.0, 0.0, 1.0)
        ax_norm = 1.0
    else:
        ax_len = math.sqrt(ax_norm)
        ax, ay, az = (ax / ax_len, ay / ax_len, az / ax_len)
    proj_v = qx * ax + qy * ay + qz * az
    v_tx, v_ty, v_tz = (proj_v * ax, proj_v * ay, proj_v * az)
    norm_sq = qw * qw + proj_v * proj_v
    if norm_sq < 1e-12:
        q_twist_tup = (1.0, 0.0, 0.0, 0.0)
        q_swing_tup = (qw, qx, qy, qz)
    else:
        norm = math.sqrt(norm_sq)
        q_twist_tup = (qw / norm, v_tx / norm, v_ty / norm, v_tz / norm)
        tw, tx, ty, tz = q_twist_tup
        q_twist_inv = (tw, -tx, -ty, -tz)
        q_swing_tup = (qw * tw - qx * -tx - qy * -ty - qz * -tz, qw * -tx + qx * tw + qy * -tz - qz * -ty, qw * -ty - qx * -tz + qy * tw + qz * -tx, qw * -tz + qx * -ty - qy * -tx + qz * tw)
    sw, sx, sy, sz = q_swing_tup
    s_norm = math.sqrt(sw * sw + sx * sx + sy * sy + sz * sz)
    if s_norm > 1e-12:
        q_swing_tup = (sw / s_norm, sx / s_norm, sy / s_norm, sz / s_norm)
    else:
        q_swing_tup = (1.0, 0.0, 0.0, 0.0)
    return (_preserve_type(q, q_swing_tup), _preserve_type(q, q_twist_tup))

def apply_ellipsoidal_constraints(q, theta_max_x, theta_max_y, theta_max_z, axis=(0, 0, 1)):
    q_swing, q_twist = swing_twist_decompose(q, axis)
    u, v, w_axis = _get_local_axes(axis)
    sw, sx, sy, sz = _to_tuple(q_swing)
    if sw < 0:
        sw, sx, sy, sz = (-sw, -sx, -sy, -sz)
    s_vec = (sx, sy, sz)
    s_x_proj = _dot_product(s_vec, u)
    s_y_proj = _dot_product(s_vec, v)
    theta_s = 2.0 * math.acos(max(-1.0, min(1.0, sw)))
    sin_half = math.sqrt(max(0.0, 1.0 - sw * sw))
    if sin_half > 1e-08:
        theta_swing_x = theta_s * (s_x_proj / sin_half)
        theta_swing_y = theta_s * (s_y_proj / sin_half)
    else:
        theta_swing_x = 2.0 * s_x_proj
        theta_swing_y = 2.0 * s_y_proj
    tw, tx, ty, tz = _to_tuple(q_twist)
    if tw < 0:
        tw, tx, ty, tz = (-tw, -tx, -ty, -tz)
    t_vec = (tx, ty, tz)
    t_proj = _dot_product(t_vec, w_axis)
    theta_twist = 2.0 * math.atan2(t_proj, tw)
    max_z = abs(theta_max_z)
    theta_twist_clamped = max(-max_z, min(max_z, theta_twist))
    theta_sx_clamped, theta_sy_clamped = project_to_ellipse(theta_swing_x, theta_swing_y, theta_max_x, theta_max_y)
    theta_s_clamped = math.sqrt(theta_sx_clamped * theta_sx_clamped + theta_sy_clamped * theta_sy_clamped)
    if theta_s_clamped > 1e-08:
        u_x_clamped = theta_sx_clamped / theta_s_clamped
        u_y_clamped = theta_sy_clamped / theta_s_clamped
        axis_clamped = (u_x_clamped * u[0] + u_y_clamped * v[0], u_x_clamped * u[1] + u_y_clamped * v[1], u_x_clamped * u[2] + u_y_clamped * v[2])
        axis_clamped = _normalize_vector(axis_clamped)
        sin_s = math.sin(theta_s_clamped / 2.0)
        cos_s = math.cos(theta_s_clamped / 2.0)
        q_swing_clamped = (cos_s, axis_clamped[0] * sin_s, axis_clamped[1] * sin_s, axis_clamped[2] * sin_s)
    else:
        q_swing_clamped = (1.0, 0.0, 0.0, 0.0)
    sin_t = math.sin(theta_twist_clamped / 2.0)
    cos_t = math.cos(theta_twist_clamped / 2.0)
    q_twist_clamped = (cos_t, w_axis[0] * sin_t, w_axis[1] * sin_t, w_axis[2] * sin_t)
    sw_c, sx_c, sy_c, sz_c = q_swing_clamped
    tw_c, tx_c, ty_c, tz_c = q_twist_clamped
    q_constrained = (sw_c * tw_c - sx_c * tx_c - sy_c * ty_c - sz_c * tz_c, sw_c * tx_c + sx_c * tw_c + sy_c * tz_c - sz_c * ty_c, sw_c * ty_c - sx_c * tz_c + sy_c * tw_c + sz_c * tx_c, sw_c * tz_c + sx_c * ty_c - sy_c * tx_c + sz_c * tw_c)
    return _preserve_type(q, q_constrained)