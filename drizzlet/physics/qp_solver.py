from typing import List, Optional

class QPCBFSolver:

    def __init__(self, gamma: float=1.0, slack_weight: float=1000.0):
        """
        Initializes the QP-CBF solver.
        
        :param gamma: CBF relaxation rate parameter.
        :param slack_weight: Weight penalizing safety constraint violation (slack variable).
        """
        self.gamma = gamma
        self.slack_weight = slack_weight

    def project_force_tangent(self, force: List[float], normal: List[float], mu: float) -> List[float]:
        """
        Projects a force vector onto the Coulomb friction cone defined by normal and friction coefficient mu.
        
        :param force: Force vector (list of floats).
        :param normal: Surface normal vector pointing outward/into the contact space (list of floats).
        :param mu: Friction coefficient.
        :return: Projected force vector satisfying ||f_t|| <= mu * f_n and f_n >= 0.
        """
        dim = len(force)
        if dim == 0:
            return []
        norm_normal = sum((n_i ** 2 for n_i in normal)) ** 0.5
        if norm_normal > 1e-09:
            normal = [n_i / norm_normal for n_i in normal]
        else:
            normal = [0.0] * dim
        f_n_val = sum((f_i * n_i for f_i, n_i in zip(force, normal)))
        f_t_vec = [f_i - f_n_val * n_i for f_i, n_i in zip(force, normal)]
        norm_f_t = sum((t_i ** 2 for t_i in f_t_vec)) ** 0.5
        if mu <= 0.0:
            return [max(0.0, f_n_val) * n_i for n_i in normal]
        if norm_f_t <= mu * f_n_val and f_n_val >= 0.0:
            return list(force)
        if f_n_val + mu * norm_f_t <= 0.0:
            return [0.0] * dim
        scale = (f_n_val + mu * norm_f_t) / (1.0 + mu ** 2)
        if norm_f_t > 1e-09:
            t_dir = [t_i / norm_f_t for t_i in f_t_vec]
        else:
            t_dir = [0.0] * dim
        return [scale * (n_i + mu * t_dir_i) for n_i, t_dir_i in zip(normal, t_dir)]

    def solve(self, x: List[float], u_nominal: List[float], h_val: float, dh_dx: List[float], friction_mu: float, Q_matrix: Optional[List[List[float]]]=None, c_vector: Optional[List[float]]=None) -> List[float]:
        """
        Solves the QP-CBF optimization problem to find a safe control input.
        Minimizes 0.5 * u^T * Q * u + c^T * u subject to CBF and friction cone constraints.
        
        :param x: Current state vector.
        :param u_nominal: Nominal control input vector.
        :param h_val: Value of the Control Barrier Function h(x).
        :param dh_dx: Gradient of h(x) with respect to state x.
        :param friction_mu: Friction coefficient at contact points.
        :param Q_matrix: Quadratic cost matrix Q.
        :param c_vector: Linear cost vector c.
        :return: Safe control input vector u_safe.
        """
        n_u = len(u_nominal)
        if n_u == 0:
            return []
        if Q_matrix is None:
            Q = [[1.0 if i == j else 0.0 for j in range(n_u)] for i in range(n_u)]
        else:
            Q = [list(row) for row in Q_matrix]
        if c_vector is None:
            c = [-u_nom for u_nom in u_nominal]
        else:
            c = list(c_vector)
        epsilon = 1e-06
        Q_reg = [[Q[i][j] + (epsilon if i == j else 0.0) for j in range(n_u)] for i in range(n_u)]

        def invert_matrix(matrix: List[List[float]]) -> List[List[float]]:
            n = len(matrix)
            augmented = [row + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(matrix)]
            for i in range(n):
                pivot_row = i
                for r in range(i + 1, n):
                    if abs(augmented[r][i]) > abs(augmented[pivot_row][i]):
                        pivot_row = r
                if pivot_row != i:
                    augmented[i], augmented[pivot_row] = (augmented[pivot_row], augmented[i])
                pivot = augmented[i][i]
                if abs(pivot) < 1e-12:
                    raise ValueError('Cost matrix is near-singular.')
                augmented[i] = [val / pivot for val in augmented[i]]
                for r in range(n):
                    if r != i:
                        factor = augmented[r][i]
                        augmented[r] = [val_r - factor * val_i for val_r, val_i in zip(augmented[r], augmented[i])]
            return [row[n:] for row in augmented]
        try:
            Q_inv = invert_matrix(Q_reg)
        except ValueError:
            Q_inv = [[1.0 / (Q_reg[i][i] + 0.001) if i == j else 0.0 for j in range(n_u)] for i in range(n_u)]
        Q_tilde_inv = [[0.0] * (n_u + 1) for _ in range(n_u + 1)]
        for i in range(n_u):
            for j in range(n_u):
                Q_tilde_inv[i][j] = Q_inv[i][j]
        Q_tilde_inv[n_u][n_u] = 1.0 / self.slack_weight
        c_tilde = c + [0.0]
        A = []
        b = []
        cbf_row = [-dh_dx_i for dh_dx_i in dh_dx]
        if len(cbf_row) > n_u:
            cbf_row = cbf_row[:n_u]
        elif len(cbf_row) < n_u:
            cbf_row = cbf_row + [0.0] * (n_u - len(cbf_row))
        cbf_row.append(-1.0)
        A.append(cbf_row)
        b.append(self.gamma * h_val)
        slack_row = [0.0] * n_u + [-1.0]
        A.append(slack_row)
        b.append(0.0)

        def get_tangents(normal: List[float]) -> List[List[float]]:
            d = len(normal)
            if d <= 1:
                return []
            elif d == 2:
                return [[-normal[1], normal[0]]]
            elif d == 3:
                if abs(normal[0]) < 0.9:
                    v = [1.0, 0.0, 0.0]
                else:
                    v = [0.0, 1.0, 0.0]
                dot_v_n = sum((vi * ni for vi, ni in zip(v, normal)))
                t1 = [vi - dot_v_n * ni for vi, ni in zip(v, normal)]
                norm_t1 = sum((t ** 2 for t in t1)) ** 0.5
                if norm_t1 > 1e-09:
                    t1 = [t / norm_t1 for t in t1]
                else:
                    t1 = [0.0] * d
                t2 = [normal[1] * t1[2] - normal[2] * t1[1], normal[2] * t1[0] - normal[0] * t1[2], normal[0] * t1[1] - normal[1] * t1[0]]
                return [t1, t2]
            else:
                basis = []
                for i in range(d):
                    v = [1.0 if j == i else 0.0 for j in range(d)]
                    dot_v_n = sum((vi * ni for vi, ni in zip(v, normal)))
                    v_proj = [vi - dot_v_n * ni for vi, ni in zip(v, normal)]
                    for b_vec in basis:
                        dot_v_b = sum((vj * bj for vj, bj in zip(v_proj, b_vec)))
                        v_proj = [vj - dot_v_b * bj for vj, bj in zip(v_proj, b_vec)]
                    norm_v = sum((vj ** 2 for vj in v_proj)) ** 0.5
                    if norm_v > 1e-09:
                        basis.append([vj / norm_v for vj in v_proj])
                return basis
        if friction_mu is not None and friction_mu >= 0.0:
            cbf_grad = [g for g in dh_dx]
            if len(cbf_grad) > n_u:
                cbf_grad = cbf_grad[:n_u]
            elif len(cbf_grad) < n_u:
                cbf_grad = cbf_grad + [0.0] * (n_u - len(cbf_grad))
            norm_grad = sum((g ** 2 for g in cbf_grad)) ** 0.5
            if norm_grad > 1e-09:
                normal = [g / norm_grad for g in cbf_grad]
                tangents = get_tangents(normal)
                normal_row = [-n_i for n_i in normal] + [0.0]
                A.append(normal_row)
                b.append(0.0)
                for t in tangents:
                    row1 = [t_i - friction_mu * n_i for t_i, n_i in zip(t, normal)] + [0.0]
                    row2 = [-t_i - friction_mu * n_i for t_i, n_i in zip(t, normal)] + [0.0]
                    A.append(row1)
                    b.append(0.0)
                    A.append(row2)
                    b.append(0.0)
        m = len(A)
        A_T = [[A[i][j] for i in range(m)] for j in range(n_u + 1)]
        M1 = [[0.0] * m for _ in range(n_u + 1)]
        for i in range(n_u + 1):
            for j in range(m):
                M1[i][j] = sum((Q_tilde_inv[i][k] * A_T[k][j] for k in range(n_u + 1)))
        H = [[0.0] * m for _ in range(m)]
        for i in range(m):
            for j in range(m):
                H[i][j] = sum((A[i][k] * M1[k][j] for k in range(n_u + 1)))
        Q_inv_c = [sum((Q_tilde_inv[i][j] * c_tilde[j] for j in range(n_u + 1))) for i in range(n_u + 1)]
        d = [0.0] * m
        for i in range(m):
            d[i] = sum((A[i][j] * Q_inv_c[j] for j in range(n_u + 1))) + b[i]
        trace_H = sum((H[i][i] for i in range(m)))
        alpha = 1.0 / (trace_H + 1e-06)
        lambda_val = [0.0] * m
        tol = 1e-09
        for _ in range(1000):
            grad = [sum((H[i][j] * lambda_val[j] for j in range(m))) + d[i] for i in range(m)]
            converged = True
            new_lambda = [0.0] * m
            for i in range(m):
                val = lambda_val[i] - alpha * grad[i]
                new_lambda[i] = max(0.0, val)
                if abs(new_lambda[i] - lambda_val[i]) > tol:
                    converged = False
            lambda_val = new_lambda
            if converged:
                break
        AT_lambda = [sum((A_T[i][j] * lambda_val[j] for j in range(m))) for i in range(n_u + 1)]
        c_plus_AT_lambda = [c_tilde[i] + AT_lambda[i] for i in range(n_u + 1)]
        w_opt = [0.0] * (n_u + 1)
        for i in range(n_u + 1):
            w_opt[i] = -sum((Q_tilde_inv[i][j] * c_plus_AT_lambda[j] for j in range(n_u + 1)))
        return w_opt[:n_u]