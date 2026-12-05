# Data sources

Both datasets were generated with the MATLAB/Simulink model of the 45 kW, 2-pole submersible
induction motor described in Sections II–IV of the paper (machine parameters in Table A1, fault
settings in Table 1). The models are in `simulink/`. No measured fault data are included.

## Files

| File | Rows | Healthy (0) | 15 % fault (1) | 25 % fault (2) | SHA-256 |
|---|---:|---:|---:|---:|---|
| `data/All_stator_csv.csv` | 219,760 | 99,750 | 60,005 | 60,005 | `657deae92a86da3fb8aabf368f00ef863b3345f00864c140313d5c79833ac17d` |
| `data/All_rotor_csv.csv` | 219,760 | 99,750 | 60,005 | 60,005 | `b533142b24941f33050084e61cc06a660e6d7cf24bc26322c746a62b3d51dfe2` |

The files are UTF-8 with a byte-order mark; read them with `pd.read_csv(path, encoding="utf-8-sig")`.
The healthy class is the same simulation in both files (same rows, different order).

## Columns

| Column | Unit | Meaning |
|---|---|---|
| `is(a)`, `is(b)`, `is(c)` | A | Instantaneous stator phase currents |
| `is_a(rms)`, `is_b(rms)`, `is_c(rms)` | A | RMS stator phase currents (one-cycle window) |
| `speed(rpm)` | rpm | Rotor speed |
| `torque(nm)` | N·m | Electromagnetic torque |
| `Target` | – | 0 = healthy, 1 = 15 % fault, 2 = 25 % fault |

## Simulation conditions

* **Supply:** three-phase voltage source reconstructed from field measurements of the motor's supply
  (about 417 V line-to-line, slightly unbalanced; Section IV, Fig. 9).
* **Load:** full load; the healthy steady state is about 2,901 rpm, 165 N·m and 80 A RMS per phase.
* **Healthy:** steady state for 199.5 s, sampled every 2 ms (99,750 samples).
* **Stator fault:** inter-turn short circuit in phase A with 15 % or 25 % of the turns shorted
  (Eq. (29)). Sampled every 10 µs for 0.6 s after the fault onset at t = 20 s (60,005 samples per class).
* **Rotor fault:** broken rotor bars with severity 15 % or 25 % (Eq. (37)). Same sampling as the stator
  fault.

Mean values per class (stator file):

| Class | Speed (rpm) | Torque (N·m) | Phase-A RMS current (A) |
|---|---:|---:|---:|
| Healthy | 2901.5 | 165.1 | 79.6 |
| 15 % inter-turn fault | 2888.0 | 164.8 | 108.9 |
| 25 % inter-turn fault | 2877.1 | 164.6 | 129.8 |

## Derived data

The nine-class dataset of notebook 02 is built from these two files in the notebook: phase-B and
phase-C stator faults are created by relabelling the phases of the phase-A fault data, using the
120° symmetry of the machine. No other data are used.

## Licence

The data are released under [CC BY 4.0](LICENSE-DATA). Please cite the paper when using them.
