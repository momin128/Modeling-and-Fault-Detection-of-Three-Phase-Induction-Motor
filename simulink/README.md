# MATLAB/Simulink models

Simulink models of the 45 kW, 2-pole submersible induction motor used to generate the stator and
rotor datasets in `data/`. They are saved in MATLAB R2022b and need Simulink and Simscape Electrical
(the RMS, `dq0 to abc` and `powergui` blocks).

## Files

| File | Content |
|---|---|
| `Stator_Fault.slx` | d–q induction machine with the stator inter-turn fault subsystem (`Stator_fault_system`) |
| `Rotor_Fault.slx` | d–q induction machine with the broken-rotor-bar fault (equivalent rotor resistance) |
| `plant_voltage_an.xlsx`, `plant_voltage_bn.xlsx`, `plant_voltage_cn.xlsx` | Measured RMS phase voltages of the motor's supply, one value per second for 600 s (about 241.3 / 241.9 / 241.4 V) |
| `test2.m` | Torque–speed characteristic of the motor from the equivalent-circuit parameters, with the operating point (2900 rpm, 163 N·m) |
| `Read_Me.txt` | Short run instructions |

## How to run

1. Import each voltage file into the MATLAB workspace as a two-column matrix `[time, voltage]` with the
   names `an`, `bn` and `cn`, for example:
   ```matlab
   an = readmatrix('plant_voltage_an.xlsx');
   bn = readmatrix('plant_voltage_bn.xlsx');
   cn = readmatrix('plant_voltage_cn.xlsx');
   ```
2. Open `Stator_Fault.slx` or `Rotor_Fault.slx` and run it. The simulation runs from 17 s to 22 s
   (variable-step solver, maximum step 10 µs) and the fault is applied at 20 s by a step block.
3. **Healthy case:** use `Stator_Fault.slx` with the `Stator_fault_system` block turned off, or with the
   fault step delayed beyond the stop time.

## Model structure

* **Supply:** the measured RMS voltages are multiplied by 1.41 and applied as 50 Hz sine waves
  (`MATLAB Function` block: `A sin(2π·50t)`, `B sin(2π·50t − 2π/3)`, `C sin(2π·50t + 2π/3)`).
* **Machine:** stator and rotor flux equations in the synchronous d–q frame, flux-to-current
  conversion, electromagnetic torque (factor 3/2 · P, from the d–q currents and Lm) and the mechanical
  system.
  Parameters (`Machine Parameters` block): Rs = 0.26 Ω, Rr = 0.0901 Ω, Lls = Llr = 0.468 mH,
  Lm = 2.2619 H, J = 0.091787 kg·m², 1 pole pair, 3000 rpm synchronous speed. Load torque 163.5 N·m and
  friction constant 0.0054 N·m·s at the top level.
* **Stator inter-turn fault:** the `Stator_fault_system` computes the fault currents
  `i_dscc`, `i_qscc` from the d–q voltages, the reference-frame angle and the fault fraction η_cc (gain
  2/(3·6.03)); they are added to the stator line current. The phase-A voltage component is scaled by a
  step block at the fault instant. The saved file is set for the 15 % case (η_cc = 0.15, phase-A factor
  0.85).
* **Broken rotor bars:** the rotor resistance is replaced by `R_eq = Rr / (1 + 2η/3)` from the fault
  instant, where η is the `Constant` block times the following gain. The saved file is set for the
  25 % case.

To simulate the other severity, change the `Constant` block inside `Induction Machine` (and, for the
stator fault, the `After` value of the step block in `CLARKE_TRANSFORMATION/alpha`).

## Outputs

Phase currents, RMS currents (one-cycle window), rotor speed and electromagnetic torque are available
at the `Induction Machine` outputs and scopes. The datasets in `data/` contain these eight signals; see
`DATA_SOURCES.md` for the sampling of each class.
