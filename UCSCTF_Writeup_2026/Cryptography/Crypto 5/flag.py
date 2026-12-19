import json
import math
import hashlib
import subprocess
from fractions import Fraction

# ==============================================================================
# 1. ĐỌC DỮ LIỆU ĐẦU VÀO
# ==============================================================================
with open("output.json", "r") as f:
    d = json.load(f)

to_int = lambda v: v if isinstance(v, int) else int(v, 16)

N = to_int(d["N"])
K = to_int(d["warp_steps"])
tb = to_int(d["trunc_bits"])
b0 = to_int(d["b0_sync"])
al = [to_int(a) for a in d["hnp_alphas"]]
be = [to_int(b) for b in d["hnp_betas"]]
hints = [to_int(h) for h in d["hnp_msb_hints"]]
st = to_int(d["sync_token"])
A = [to_int(c) for c in d["A_coeffs"]]
B = [to_int(c) for c in d["B_coeffs"]]
yf = to_int(d["y_final"])
x_tag = d["x_secret_tag"]
iv_hex = d["iv"]
ct_hex = d["ciphertext"]

# ==============================================================================
# 2. GIAI ĐOẠN 1: KHÔI PHỤC S_sec BẰNG HNP + LLL
# ==============================================================================
def lll_reduce(basis, delta=0.75):
    n, m = len(basis), len(basis[0])
    B_mat = [[Fraction(x) for x in row] for row in basis]

    def gram_schmidt():
        ortho = [[Fraction(0)] * m for _ in range(n)]
        mu = [[Fraction(0)] * n for _ in range(n)]
        for i in range(n):
            ortho[i] = list(B_mat[i])
            for j in range(i):
                denom = sum(ortho[j][k] ** 2 for k in range(m))
                if denom != 0:
                    mu[i][j] = sum(B_mat[i][k] * ortho[j][k] for k in range(m)) / denom
                    for k in range(m):
                        ortho[i][k] -= mu[i][j] * ortho[j][k]
        return ortho, mu

    ortho, mu = gram_schmidt()
    k = 1
    while k < n:
        for j in range(k - 1, -1, -1):
            if abs(mu[k][j]) > Fraction(1, 2):
                q = round(mu[k][j])
                for col in range(m):
                    B_mat[k][col] -= q * B_mat[j][col]
                ortho, mu = gram_schmidt()
        if sum(ortho[k][c] ** 2 for c in range(m)) >= (Fraction(delta) - mu[k][k - 1] ** 2) * sum(ortho[k - 1][c] ** 2 for c in range(m)):
            k += 1
        else:
            B_mat[k], B_mat[k - 1] = B_mat[k - 1], B_mat[k]
            ortho, mu = gram_schmidt()
            k = max(k - 1, 1)
    return [[int(x) for x in row] for row in B_mat]

m_cnt = len(al)
B_bound = 2 ** (tb - 1)
M = [[0] * (m_cnt + 2) for _ in range(m_cnt + 2)]
for i in range(m_cnt):
    M[i][i] = N * N
    M[m_cnt][i] = al[i] * N
    M[m_cnt + 1][i] = ((be[i] - (hints[i] << tb) - B_bound) % N) * N
M[m_cnt][m_cnt] = B_bound
M[m_cnt + 1][m_cnt + 1] = B_bound * N

L = lll_reduce(M)
S_sec = None
for row in L:
    if abs(row[m_cnt + 1]) == B_bound * N:
        sgn = 1 if row[m_cnt + 1] == B_bound * N else -1
        cand = (sgn * row[m_cnt] // B_bound) % N
        if all((((al[i] * cand + be[i]) % N) >> tb) == hints[i] for i in range(m_cnt)):
            S_sec = cand
            break

print(f"[+] S_sec = {hex(S_sec)}")

# ==============================================================================
# 3. GIAI ĐOẠN 2: PHÂN TÍCH THỪA SỐ N TỪ V_sing
# ==============================================================================
V_sing = (st - pow(S_sec, 3, N) - S_sec * b0) % N
p = math.gcd(V_sing, N)
q = N // p
assert p * q == N and 1 < p < N
print(f"[+] p = {p}")
print(f"[+] q = {q}")

# ==============================================================================
# 4. GIAI ĐOẠN 3: TUYẾN TÍNH HÓA HÀM HỮU TỶ BẬC 3 & GIẢI x
# ==============================================================================
poly_deriv = lambda P, mod: [(i * P[i]) % mod for i in range(1, len(P))]

def poly_mul(u, v, mod):
    res = [0] * (len(u) + len(v) - 1)
    for i, a in enumerate(u):
        for j, b in enumerate(v):
            res[i + j] = (res[i + j] + a * b) % mod
    while len(res) > 1 and res[-1] == 0:
        res.pop()
    return res

def poly_sub(u, v, mod):
    res = [((u[i] if i < len(u) else 0) - (v[i] if i < len(v) else 0)) % mod for i in range(max(len(u), len(v)))]
    while len(res) > 1 and res[-1] == 0:
        res.pop()
    return res

def poly_mod(u, v, mod):
    u = list(u)
    inv = pow(v[-1], -1, mod)
    while len(u) >= len(v) and not (len(u) == 1 and u[0] == 0):
        coef = (u[-1] * inv) % mod
        shift = len(u) - len(v)
        for i in range(len(v)):
            u[shift + i] = (u[shift + i] - coef * v[i]) % mod
        while len(u) > 1 and u[-1] == 0:
            u.pop()
    return u

def poly_gcd(u, v, mod):
    while not (len(v) == 1 and v[0] == 0):
        u, v = v, poly_mod(u, v, mod)
    inv = pow(u[-1], -1, mod)
    return [(c * inv) % mod for c in u]

# Tìm đa thức chứa 2 điểm rẽ nhánh r1, r2 qua Wronskian W = A'B - AB'
W = poly_sub(poly_mul(poly_deriv(A, N), B, N), poly_mul(A, poly_deriv(B, N), N), N)
G = poly_gcd(W, poly_deriv(W, N), N)
c_g, b_g = G[0], G[1]

def f_mod(x, m):
    num = sum(c * pow(x, i, m) for i, c in enumerate(A)) % m
    den = sum(c * pow(x, i, m) for i, c in enumerate(B)) % m
    return (num * pow(den, -1, m)) % m

def sqrt_mod(a, prime):
    a %= prime
    if pow(a, (prime - 1) // 2, prime) != 1:
        return None
    if prime % 4 == 3:
        return pow(a, (prime + 1) // 4, prime)
    s, e = prime - 1, 0
    while s % 2 == 0:
        s //= 2
        e += 1
    n = 2
    while pow(n, (prime - 1) // 2, prime) != prime - 1:
        n += 1
    x, b, g, r = pow(a, (s + 1) // 2, prime), pow(a, s, prime), pow(n, s, prime), e
    while True:
        t, m = b, 0
        for m in range(r):
            if t == 1:
                break
            t = pow(t, 2, prime)
        if m == 0:
            return x
        gs = pow(g, 2 ** (r - m - 1), prime)
        g, x, b, r = (gs * gs) % prime, (x * gs) % prime, (b * g) % prime, m

def solve_for_prime(prime):
    bp, cp = b_g % prime, c_g % prime
    D = (bp * bp - 4 * cp) % prime
    inv2 = pow(2, -1, prime)

    def fq2_mul(u, v):
        a0, a1, a2 = (u[0] * v[0]) % prime, (u[0] * v[1] + u[1] * v[0]) % prime, (u[1] * v[1]) % prime
        return ((a0 - a2 * cp) % prime, (a1 - a2 * bp) % prime)

    def fq2_inv(u):
        inv_n = pow((u[0] * u[0] - u[0] * u[1] * bp + u[1] * u[1] * cp) % prime, -1, prime)
        return (((u[0] - u[1] * bp) * inv_n) % prime, (-u[1] * inv_n) % prime)

    def fq2_pow(u, exp):
        res, b = (1, 0), u
        while exp > 0:
            if exp & 1:
                res = fq2_mul(res, b)
            b = fq2_mul(b, b)
            exp >>= 1
        return res

    r1, r2 = (0, 1), ((-bp) % prime, (-1) % prime)
    to_z = lambda v: fq2_mul(((v - r1[0]) % prime, (-r1[1]) % prime), fq2_inv(((v - r2[0]) % prime, (-r2[1]) % prime)))

    tx = 1234567
    z0, z1 = to_z(tx), to_z(f_mod(tx, prime))
    k = fq2_mul(z1, fq2_inv(fq2_pow(z0, 3)))

    order = prime * prime - 1
    exp_k = ((pow(3, K, 2 * order) - 1) // 2) % order
    zx_pow = fq2_mul(to_z(yf), fq2_inv(fq2_pow(k, exp_k)))

    sq_m3 = sqrt_mod(-3, prime)
    if sq_m3 is not None:
        omega = (((-1 + sq_m3) * inv2) % prime, 0)
    else:
        k_sq = sqrt_mod((-3 * pow(D, -1, prime)) % prime, prime)
        omega = (((-1 + k_sq * bp) * inv2) % prime, k_sq % prime)
    omega2 = fq2_mul(omega, omega)

    t = order // 3
    proj_t = (3 * pow(3, -1, t)) % order
    zt = fq2_pow(fq2_pow(zx_pow, proj_t), pow(pow(3, K, t), -1, t))

    cands = []
    for zx in [zt, fq2_mul(zt, omega), fq2_mul(zt, omega2)]:
        num = fq2_mul(zx, r2)
        num = ((num[0] - r1[0]) % prime, (num[1] - r1[1]) % prime)
        elem = fq2_mul(num, fq2_inv(((zx[0] - 1) % prime, zx[1])))
        if elem[1] == 0:
            cands.append(elem[0])
    return cands

xp_list = solve_for_prime(p)
xq_list = solve_for_prime(q)

# ==============================================================================
# 5. GHÉP CRT VÀ GIẢI MÃ AES-CBC
# ==============================================================================
inv_p_q = pow(p, -1, q)
for xp in xp_list:
    for xq in xq_list:
        x = (xp + p * ((xq - xp) * inv_p_q % q)) % N
        if hashlib.sha256(x.to_bytes(64, "big")).hexdigest()[:16] == x_tag:
            print(f"[+] x = {hex(x)}")
            key_hex = hashlib.sha256(S_sec.to_bytes(64, "big") + x.to_bytes(64, "big")).hexdigest()
            res = subprocess.run(
                f"echo '{ct_hex}' | xxd -r -p | openssl enc -aes-256-cbc -d -K {key_hex} -iv {iv_hex}",
                shell=True, capture_output=True
            )
            print(f"[★] FLAG: {res.stdout.decode()}")
