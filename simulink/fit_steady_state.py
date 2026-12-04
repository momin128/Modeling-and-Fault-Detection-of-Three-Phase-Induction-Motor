"""Fit the missing leakage inductance and the supply (positive + negative sequence) to the
healthy steady state of the published dataset, using the per-phase equivalent circuit of the
d-q model (power-invariant, so Lm, Rs, Rr enter unchanged)."""
import numpy as np
from scipy.optimize import least_squares
import json

Rs, Rr, Lm, f, pp = 0.26, 0.0901, 2.2619, 50.0, 1
J, D, TL = 0.091787, 0.0054, 163.5
w = 2 * np.pi * f
# healthy targets from All_stator_csv.csv (class 0)
I_t = np.array([79.550, 79.433, 80.292]); n_t = 2901.493
wm = n_t * 2 * np.pi / 60; T_t = TL + D * wm            # torque balance: 165.14 Nm (data: 165.141)
s1 = 1 - n_t / (60 * f / pp)


def Z(s, L):
    zr = Rr / s + 1j * w * L
    zm = 1j * w * Lm
    return Rs + 1j * w * L + zr * zm / (zr + zm), zm / (zr + zm)


def torque(V, s, L):
    z, k = Z(s, L); I = V / z; Ir = I * k
    return 3 * abs(Ir) ** 2 * Rr / s / (w / pp), abs(I)


# 1) positive sequence. Leakage inductances from Table A1 (Lls = Llr = 0.468 mH). The field
#    supply voltage and frequency are not in the paper; they are fitted so that the healthy
#    current and the torque balance at the recorded speed are both met.
L = 4.68e-4
def r1(x):
    global w, s1
    V, fx = x
    w = 2 * np.pi * fx; s1 = 1 - n_t / (60 * fx / pp)
    T, I = torque(V, s1, L)
    return [(T - T_t) / T_t, (I - I_t.mean()) / I_t.mean()]
sol = least_squares(r1, [240.0, 50.0], bounds=([200, 49.5], [260, 50.5]))
V1, f = sol.x; r1(sol.x)
print(f"V1 = {V1:.3f} V (line {V1*np.sqrt(3):.1f} V), f = {f:.4f} Hz, slip = {s1:.5f}, residual {np.round(sol.fun, 6)}")

# 2) negative sequence V2 (complex) to reproduce the phase-current unbalance
z1, _ = Z(s1, L); z2, _ = Z(2 - s1, L)
a = np.exp(2j * np.pi / 3)
def r2(x):
    V2 = x[0] + 1j * x[1]
    I1, I2 = V1 / z1, V2 / z2
    Iabc = np.array([I1 + I2, a**2 * I1 + a * I2, a * I1 + a**2 * I2])
    return np.abs(Iabc) - I_t
s2 = least_squares(r2, [0.1, 0.1])
V2 = s2.x[0] + 1j * s2.x[1]
Vabc = np.array([V1 + V2, a**2 * V1 + a * V2, a * V1 + a**2 * V2])
print("residual currents:", np.round(r2(s2.x), 4))
print("phase voltages rms:", np.round(np.abs(Vabc), 3), "angles deg:", np.round(np.degrees(np.angle(Vabc)), 3))
out = dict(f=f, V1=V1, Lls=L, Llr=L, Vabc_rms=np.abs(Vabc).tolist(), Vabc_deg=np.degrees(np.angle(Vabc)).tolist(),
           slip=s1, T=T_t, note="Lls, Llr from Table A1; supply fitted to healthy class of All_stator_csv.csv")
json.dump(out, open("fitted_parameters.json", "w"), indent=2)
