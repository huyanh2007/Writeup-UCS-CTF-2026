#!/usr/bin/env python3
import json, hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

class Engine:
    def __init__(self, d):
        self.A = [int(c, 16) for c in d["A_coeffs"]]
        self.B = [int(c, 16) for c in d["B_coeffs"]]
        self.K = int(d["warp_steps"], 16)

    @staticmethod
    def f(x, A, B, m):
        num = (((A[3] * x + A[2]) % m * x + A[1]) % m * x + A[0]) % m
        den = (((B[3] * x + B[2]) % m * x + B[1]) % m * x + B[0]) % m
        return (num * pow(den, -1, m)) % m

    def tr(self, x, s, m):
        for _ in range(s):
            x = self.f(x, self.A, self.B, m)
        return x

    @staticmethod
    def dc(w, b, D, l, p):
        for _ in range(l):
            w, b = (D[0] * w * w + D[1] * w + D[2] * b + D[3]) % p, (D[4] * b * b) % p
        return w

    @staticmethod
    def st(w0, w1, w2, S, p):
        return (
            S[0] * pow(w1, 3, p)
            + w1 * w1 % p * (S[1] * w2 + S[2] * w0 + S[3])
            + w1 * (S[4] * w2 * w2 + S[5] * w0 * w0 + S[6] * w2 + S[7] * w0)
            + S[8] * w2 * w2
            + S[9] * pow(w0, 3, p)
        ) % p

    @staticmethod
    def mx(y, c, p):
        e1 = sum(y) % p
        e2 = (y[0]*y[1] + y[0]*y[2] + y[0]*y[3] + y[1]*y[2] + y[1]*y[3] + y[2]*y[3]) % p
        e3 = (y[0]*y[1]*y[2] + y[0]*y[1]*y[3] + y[0]*y[2]*y[3] + y[1]*y[2]*y[3]) % p
        e4 = (y[0]*y[1]*y[2]*y[3]) % p
        return [
            (e1 * e1 + c[0] * e2 + c[1] * e3) % p,
            (e1 * e2 + c[2] * e3 + c[3] * e1) % p,
            (e2 * e2 + c[4] * e1 % p * e3 + c[5] * e1) % p,
            (e2 * e3 + c[6] * e4 + c[7] * e1 % p * e1) % p,
            (e3 * e3 + c[8] * e1 % p * e4 + c[9] * e2) % p,
        ]

    def tier1(self, d, ks, flg):
        p, M, L = int(d["p"], 16), int(d["grid_threads"], 16), int(d["dickson_steps"], 16)
        sb, ss, b0 = int(d["seed_base"], 16), int(d["seed_stride"], 16), int(d["b0_dickson"], 16)
        D = [int(x, 16) for x in d["D_params"]]
        S = [int(x, 16) for x in d["S_stencil"]]
        C = [int(x, 16) for x in d["M_coeffs"]]
        ln = lambda t: self.dc(self.tr((sb + t * ss) % p, self.K, p), b0, D, L, p)
        acc = 0
        for t in range(M):
            acc = (acc + self.st(ln(t), ln(t + 1), ln(t + 2), S, p)) % p
        yk = [self.tr(k, 2, p) for k in ks]
        regs = [(r + pow(acc, i + 1, p)) % p for i, r in enumerate(self.mx(yk, C, p))]
        key = hashlib.sha256(b"".join(k.to_bytes(16, "big") for k in sorted(ks))).digest()
        iv = hashlib.md5(b"CHRONOS_TIER1_V2").digest()
        return {"blinded_registers": [hex(r) for r in regs], "iv": iv.hex(), "ciphertext": AES.new(key, AES.MODE_CBC, iv).encrypt(pad(flg, 16)).hex()}

    def tier2(self, d, S_sec, V_sing, x, flg):
        N, tb, b0 = int(d["N"], 16), int(d["trunc_bits"]), int(d["b0_sync"], 16)
        al, be = [int(a, 16) for a in d["hnp_alphas"]], [int(b, 16) for b in d["hnp_betas"]]
        hints = [((al[i] * S_sec + be[i]) % N) >> tb for i in range(len(al))]
        st = (V_sing + pow(S_sec, 3, N) + S_sec * b0) % N
        yf = self.tr(x, self.K, N)
        key = hashlib.sha256(S_sec.to_bytes(64, "big") + x.to_bytes(64, "big")).digest()
        iv = hashlib.md5(b"CHRONOS_TIER2_V2").digest()
        return {"hnp_msb_hints": [hex(h) for h in hints], "sync_token": hex(st), "y_final": hex(yf), "iv": iv.hex(), "ciphertext": AES.new(key, AES.MODE_CBC, iv).encrypt(pad(flg, 16)).hex()}
