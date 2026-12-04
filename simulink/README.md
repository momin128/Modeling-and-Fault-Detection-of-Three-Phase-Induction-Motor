# Re-implemented Simulink model of the 45 kW induction motor

This folder rebuilds the Simulink model of Fig. 8 of the paper from the equations in
Sections II–III (Eqs. (9), (11), (15)–(18), (29) and (37)), Table 1 and Appendix Table A1.
The original `.slx` file is not available, so this is a **re-implementation**, not the model
that produced the published datasets.

## Files

| File | Purpose |
|---|---|
| `IM_params.m` | Machine, supply, fault and solver parameters |
| `build_IM_model.m` | Builds `IM_fault_model.slx` with the subsystems of Fig. 8 |
| `run_IM_cases.m` | Runs healthy, stator 15/25 % and rotor 15/25 % cases and writes `generated/*.csv` |
| `fit_steady_state.py` | Fits the parameters missing from the paper to the healthy dataset |
| `compare_with_paper.py` | Compares the regenerated and published datasets per class (run from this folder after `run_IM_cases`) |
| `diagnostics/` | Test scripts used while checking the fault model |

Run in MATLAB (R2026a used; Simulink only, no extra toolboxes):

```matlab
build_IM_model          % creates IM_fault_model.slx
run_IM_cases(99750)     % same number of healthy samples as the published dataset
```

## Parameters

All machine parameters are from Appendix Table A1, including L_ls = L_lr = 0.468 mH. Only
the field supply is not in the paper; it was fitted so that the healthy steady state matches
the published dataset (`fit_steady_state.py`):

| Parameter | Value | Basis |
|---|---|---|
| Supply frequency | 50.015 Hz | Healthy current and torque at the recorded speed (2901.5 rpm) |
| Phase voltages | 238.92 / 238.64 / 239.02 V rms (≈ 414 V line; Section V: ≈ 417 V) | Same fit, plus the measured current unbalance (79.55 / 79.43 / 80.29 A) |

## Modelling choices

* **Load:** constant 163.5 N m and friction 0.0054 N m s, as in Fig. 8. The model starts at the operating speed because the motor cannot start against the full load at its starting torque.
* **Stator fault (Eq. (29), Table 1):** the fault current is added to the line current (Section III-A). Because the short-circuit branch lies behind R_s in parallel with L_m (Fig. 5), the line current also produces the stator resistive drop. Adding the fault current to the torque equation instead makes the model unstable (L_m = 2.26 H). The gains `p.k_drop` and `p.k_out` switch these couplings for testing.
* **Rotor fault (Eq. (37), Table 1):** the rotor resistance becomes R_eq = 0.909 R_r (15 %) or 0.857 R_r (25 %) at the fault instant.
* **Sampling:** healthy every 2 ms; faults every 10 µs, from 0.1 s before to 0.5 s after the fault (as in Section V). RMS uses a one-cycle moving window.

## Agreement with the published datasets

Full table: `results/comparison_with_published.csv`. The regenerated CSVs (`generated/`, about 100 MB) are not stored in the repository; `run_IM_cases(99750)` recreates them.

| Case | Matches | Differs |
|---|---|---|
| Healthy | Currents, speed and torque to within 0.01 | – |
| Stator 15 % / 25 % | Mean speed (within 2–3 rpm), mean torque, torque ripple (37 vs 41 N m and 58 vs 65 N m), phase-C current | Phase A and B currents too high (A 142 vs 109 A, B 129 vs 62 A at 15 %) |
| Rotor 15 % / 25 % | Direction of change (speed rises, RMS current stays near 80 A) | Speed rise about half of published (2909 vs 2924 rpm at 15 %); smaller transient oscillation |

The equations in the paper do not fix how the original model coupled the stator fault current
to the machine, or how R_eq was applied. These details are needed to reproduce the published
fault data exactly; they should be taken from the original model if it can be recovered.

**Physical note:** Eq. (37) as used in Table 1 *lowers* the rotor resistance for broken bars,
so the speed rises. Broken bars normally *raise* the effective rotor resistance and lower the
speed. A reviewer may question this.
