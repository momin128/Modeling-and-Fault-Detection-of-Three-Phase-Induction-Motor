function p = IM_params()
%IM_PARAMS Parameters of the 45 kW submersible induction motor model.
%   Machine data from Appendix Table A1 of the paper. Values marked FITTED (the field supply)
%   are not in the paper; fit_steady_state.py estimated them so that the healthy steady state
%   matches the published dataset (All_stator_csv.csv, healthy class):
%   phase currents 79.55/79.43/80.29 A, speed 2901.5 rpm, torque 165.14 Nm.

% ---- machine (Table A1, "Proposed Model")
p.Rs   = 0.26;        % stator resistance (ohm)
p.Rr   = 0.0901;      % rotor resistance (ohm)
p.Lm   = 2.2619;      % magnetizing inductance (H)
p.Lls  = 4.68e-4;     % stator leakage inductance (H)
p.Llr  = 4.68e-4;     % rotor leakage inductance (H)
p.pp   = 1;           % pole pairs (2 poles)
p.J    = 0.091787;    % rotor inertia (kg m^2)
p.D    = 0.0054;      % friction constant (N m s)
p.TL   = 163.5;       % load torque (N m), as in the Simulink model of Fig. 8

% ---- supply: about 414 V line voltage (Section V: ~417 V), slightly unbalanced as in the field
p.f      = 50.0147;                        % supply frequency (Hz)       FITTED
p.Vrms   = [238.9226 238.6415 239.0235];   % phase voltages, rms (V)     FITTED (unbalance)
p.Vdeg   = [-0.0529 -119.9860 120.0389];   % phase angles (deg)          FITTED

% ---- initial state
p.n0 = 2901.5;        % initial rotor speed (rpm): start at the operating point

% ---- fault settings (Table 1); set by run_IM_cases.m
p.eta_cc   = 0;       % stator inter-turn: fraction of shorted turns in the faulted phase
p.theta_cc = 0;       % stator localization parameter (rad): 0, 2*pi/3 or 4*pi/3 = phase A, B, C
p.eta_0    = 0;       % broken rotor bars: fraction of affected rotor inter-turns
p.t_fault  = 1.0;     % fault instant (s)
p.k_drop   = 1;       % fault current in the stator resistive drop (1 = Fig. 5, 0 = output only)
p.k_out    = 1;       % fault current added to the line current (Section III-A)

% ---- simulation and logging
p.t_end  = 1.6;       % stop time (s)
p.Ts_log = 1e-5;      % logging interval (s): 1e-5 for fault runs, 2e-3 for the healthy run
p.MaxStep = 2e-5;     % solver maximum step (s)
end
