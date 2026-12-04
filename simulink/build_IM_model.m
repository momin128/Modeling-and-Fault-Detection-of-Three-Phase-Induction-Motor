function build_IM_model(mdl)
%BUILD_IM_MODEL Build the Simulink model of the faulty induction motor (Fig. 8 of the paper).
%   build_IM_model            creates IM_fault_model.slx in this folder
%   The layout follows Fig. 8: Power Source -> abc/dq transformer -> Flux calculation ->
%   Fluxes to Currents -> Electromagnetic Torque -> Mechanical System, with the stator
%   inter-turn fault subsystem (Eq. (29), Table 1) adding the fault current to the stator
%   current, and the broken-rotor-bar fault changing the rotor resistance (Eq. (37), Table 1).
%   All equations are from Sections II-III of the paper (Eqs. (9), (11), (15)-(18), (29), (37)).

if nargin < 1, mdl = 'IM_fault_model'; end
here = fileparts(mfilename('fullpath'));
if bdIsLoaded(mdl), close_system(mdl, 0); end
f = fullfile(here, [mdl '.slx']);
if exist(f, 'file'), delete(f); end
new_system(mdl); open_system(mdl);

set_param(mdl, 'Solver', 'ode45', 'StopTime', 'p.t_end', 'MaxStep', 'p.MaxStep', ...
    'RelTol', '1e-7', 'AbsTol', '1e-7', 'SaveOutput', 'off', 'SaveTime', 'off', ...
    'ReturnWorkspaceOutputs', 'on', ...
    'InitFcn', 'if ~exist(''p'',''var''), p = IM_params(); end');
annotate(mdl, [20 10], ['Induction motor with stator inter-turn and broken-rotor-bar faults ' ...
    '(d-q model, Sections II-III). Parameters: IM_params.m; cases: run_IM_cases.m']);

% =====================================================================================
% Machine parameters (Table A1)
ss = subsys(mdl, 'Machine Parameters', [30 520 130 640]);
names = {'Lm', 'Llr', 'Lls', 'polepair', 'inertia'};
vals  = {'p.Lm', 'p.Llr', 'p.Lls', 'p.pp', 'p.J'};
for k = 1:5
    add_block('simulink/Sources/Constant', [ss '/' names{k}], 'Value', vals{k}, ...
        'Position', [40 30+50*k 110 50+50*k]);
    add_block('simulink/Sinks/Out1', [ss '/' names{k} '_out'], 'Position', [180 33+50*k 210 47+50*k]);
    add_line(ss, [names{k} '/1'], [names{k} '_out/1']);
    add_block('simulink/Signal Routing/Goto', [mdl '/Goto_' names{k}], 'GotoTag', names{k}, ...
        'TagVisibility', 'global', 'Position', [230 495+35*k 290 515+35*k]);
    add_line(mdl, sprintf('Machine Parameters/%d', k), ['Goto_' names{k} '/1'], 'autorouting', 'on');
end

% =====================================================================================
% Power source (measured, slightly unbalanced 417 V supply)
ss = subsys(mdl, 'Power Source', [30 170 130 250]);
add_block('simulink/Sources/Clock', [ss '/Clock'], 'Position', [30 40 50 60]);
mfun([ss '/Supply'], [100 25 220 75], [ ...
    'function Vabc = Supply(t, Vrms, Vdeg, f)\n' ...
    '%% Three-phase supply reconstructed from the field measurement (Section IV, Fig. 9)\n' ...
    'Vabc = sqrt(2) * Vrms(:) .* sin(2*pi*f*t + Vdeg(:)*pi/180);\n']);
constant(ss, 'Vrms', 'p.Vrms(:)', [20 80 80 100]);
constant(ss, 'Vdeg', 'p.Vdeg(:)', [20 115 80 135]);
constant(ss, 'f', 'p.f', [20 150 80 170]);
add_block('simulink/Sinks/Out1', [ss '/Vabc'], 'Position', [270 43 300 57]);
add_line(ss, 'Clock/1', 'Supply/1'); add_line(ss, 'Vrms/1', 'Supply/2');
add_line(ss, 'Vdeg/1', 'Supply/3');  add_line(ss, 'f/1', 'Supply/4');
add_line(ss, 'Supply/1', 'Vabc/1');

% =====================================================================================
% Theta and speed: synchronous frame angle wt = integral of omega_s
ss = subsys(mdl, 'Theta and speed', [190 330 300 390]);
constant(ss, 'omega_s', '2*pi*p.f', [30 40 100 60]);
add_block('simulink/Continuous/Integrator', [ss '/Integrator'], 'Position', [150 35 180 65]);
add_block('simulink/Sinks/Out1', [ss '/wt'], 'Position', [230 43 260 57]);
add_block('simulink/Sinks/Out1', [ss '/w_s'], 'Position', [230 93 260 107]);
add_line(ss, 'omega_s/1', 'Integrator/1'); add_line(ss, 'Integrator/1', 'wt/1');
add_line(ss, 'omega_s/1', 'w_s/1');
goto(mdl, 'wt', [360 335 410 355]);  add_line(mdl, 'Theta and speed/1', 'Goto_wt/1', 'autorouting', 'on');
goto(mdl, 'ws', [360 375 410 395]);  add_line(mdl, 'Theta and speed/2', 'Goto_ws/1', 'autorouting', 'on');

% =====================================================================================
% Three-phase to rotating two-phase transformer, Eq. (9) (power invariant)
mfun([mdl '/Three phase to d-q'], [230 170 360 250], [ ...
    'function vdq = abc2dq(Vabc, theta)\n' ...
    '%% Eq. (9): [T_s]_{abc->dq}\n' ...
    'a = [0 -2*pi/3 2*pi/3];\n' ...
    'T = sqrt(2/3) * [cos(theta + a); -sin(theta + a)];\n' ...
    'vdq = T * Vabc(:);\n']);
from(mdl, 'wt', [160 260 200 280]);
add_line(mdl, 'Power Source/1', 'Three phase to d-q/1', 'autorouting', 'on');
add_line(mdl, 'From_wt/1', 'Three phase to d-q/2', 'autorouting', 'on');
goto(mdl, 'dq', [420 160 460 180]);
add_line(mdl, 'Three phase to d-q/1', 'Goto_dq/1', 'autorouting', 'on');

% =====================================================================================
% Rotor-fault resistance, Eq. (37) / Table 1: R_eq = R_r - alpha/(1+alpha) R_r, alpha = 2/3 eta_0
ss = subsys(mdl, 'Broken rotor bar fault', [430 440 560 500]);
add_block('simulink/Sources/Step', [ss '/Fault instant'], 'Time', 'p.t_fault', 'Before', '0', ...
    'After', '1', 'Position', [30 40 60 70]);
mfun([ss '/R_eq'], [110 30 230 90], [ ...
    'function Rr_eq = R_eq(u, Rr, eta0)\n' ...
    '%% Eq. (37) as used in Table 1 (R_eq = 0.909 R_r for 15%%, 0.857 R_r for 25%%)\n' ...
    'alpha = 2/3 * eta0 * u;\n' ...
    'Rr_eq = Rr - alpha / (1 + alpha) * Rr;\n']);
constant(ss, 'Rr', 'p.Rr', [30 90 70 110]);
constant(ss, 'eta_0', 'p.eta_0', [30 130 70 150]);
add_block('simulink/Sinks/Out1', [ss '/Rr_eq'], 'Position', [280 53 310 67]);
add_line(ss, 'Fault instant/1', 'R_eq/1'); add_line(ss, 'Rr/1', 'R_eq/2');
add_line(ss, 'eta_0/1', 'R_eq/3'); add_line(ss, 'R_eq/1', 'Rr_eq/1');

% =====================================================================================
% Flux calculation, Eqs. (15)-(16) with v_r = 0 (short-circuited cage)
ss = subsys(mdl, 'Flux calculation', [520 200 680 400]);
inport(ss, 'V_s dq', 1); inport(ss, 'i_s dq', 2); inport(ss, 'omega_s', 3);
inport(ss, 'omega_r', 4); inport(ss, 'i_r dq', 5); inport(ss, 'R_r', 6);
mfun([ss '/dflux'], [150 40 300 260], [ ...
    'function [dls, dlr] = dflux(vs, is, ws, wr, ir, Rr, Rs, ls, lr)\n' ...
    '%% Eq. (15): v_s = R_s i_s + d(l_s)/dt + w_s J l_s\n' ...
    '%% Eq. (16): 0   = R_r i_r + d(l_r)/dt + (w_s - w_r) J l_r\n' ...
    'Jm = [0 -1; 1 0];\n' ...
    'dls = vs - Rs * is - ws * Jm * ls;\n' ...
    'dlr = -Rr * ir - (ws - wr) * Jm * lr;\n']);
constant(ss, 'Rs', 'p.Rs', [40 300 80 320]);
add_block('simulink/Continuous/Integrator', [ss '/Int_s'], 'InitialCondition', '[0;0]', 'Position', [360 60 390 90]);
add_block('simulink/Continuous/Integrator', [ss '/Int_r'], 'InitialCondition', '[0;0]', 'Position', [360 200 390 230]);
add_block('simulink/Sinks/Out1', [ss '/flux_s (dq)'], 'Position', [450 68 480 82]);
add_block('simulink/Sinks/Out1', [ss '/flux_r (dq)'], 'Position', [450 208 480 222]);
for k = 1:6, add_line(ss, sprintf('In%d/1', k), sprintf('dflux/%d', k)); end
add_line(ss, 'Rs/1', 'dflux/7');
add_line(ss, 'dflux/1', 'Int_s/1'); add_line(ss, 'dflux/2', 'Int_r/1');
add_line(ss, 'Int_s/1', 'flux_s (dq)/1'); add_line(ss, 'Int_r/1', 'flux_r (dq)/1');
add_line(ss, 'Int_s/1', 'dflux/8'); add_line(ss, 'Int_r/1', 'dflux/9');
from(mdl, 'dq',    [440 205 480 225]);
from(mdl, 'isdq',  [440 245 480 265]);
from(mdl, 'ws',    [440 285 480 305]);
from(mdl, 'wrads', [440 325 480 345]);
from(mdl, 'irdq',  [440 365 480 385]);
add_line(mdl, 'From_dq/1', 'Flux calculation/1', 'autorouting', 'on');
add_line(mdl, 'From_isdq/1', 'Flux calculation/2', 'autorouting', 'on');
add_line(mdl, 'From_ws/1', 'Flux calculation/3', 'autorouting', 'on');
add_line(mdl, 'From_wrads/1', 'Flux calculation/4', 'autorouting', 'on');
add_line(mdl, 'From_irdq/1', 'Flux calculation/5', 'autorouting', 'on');
add_line(mdl, 'Broken rotor bar fault/1', 'Flux calculation/6', 'autorouting', 'on');

% =====================================================================================
% Fluxes to currents, inverse of Eq. (11)
mfun([mdl '/Fluxes to Currents'], [760 200 900 400], [ ...
    'function [is, ir] = flux2cur(ls, lr, Lm, Llr, Lls)\n' ...
    '%% Inverse of the inductance matrix of Eq. (11)\n' ...
    'Ls = Lls + Lm; Lr = Llr + Lm; d = Ls * Lr - Lm^2;\n' ...
    'is = (Lr * ls - Lm * lr) / d;\n' ...
    'ir = (Ls * lr - Lm * ls) / d;\n']);
from(mdl, 'Lm',  [700 300 740 320]);
from(mdl, 'Llr', [700 340 740 360]);
from(mdl, 'Lls', [700 380 740 400]);
add_line(mdl, 'Flux calculation/1', 'Fluxes to Currents/1', 'autorouting', 'on');
add_line(mdl, 'Flux calculation/2', 'Fluxes to Currents/2', 'autorouting', 'on');
add_line(mdl, 'From_Lm/1', 'Fluxes to Currents/3', 'autorouting', 'on');
add_line(mdl, 'From_Llr/1', 'Fluxes to Currents/4', 'autorouting', 'on');
add_line(mdl, 'From_Lls/1', 'Fluxes to Currents/5', 'autorouting', 'on');
goto(mdl, 'isdq', [1060 130 1110 150]);   % fed from the line current (Sum) below
goto(mdl, 'irdq', [960 330 1010 350]); add_line(mdl, 'Fluxes to Currents/2', 'Goto_irdq/1', 'autorouting', 'on');

% =====================================================================================
% Stator inter-turn fault system, Eq. (29) / Table 1
add_block('simulink/Sources/Constant', [mdl '/eta_cc'], 'Value', 'p.eta_cc', 'Position', [420 20 470 40]);
add_block('simulink/Sources/Step', [mdl '/Fault step'], 'Time', 'p.t_fault', 'Before', '0', ...
    'After', '1', 'Position', [420 55 450 85]);
add_block('simulink/Math Operations/Product', [mdl '/multiply'], 'Position', [500 30 530 70]);
add_line(mdl, 'eta_cc/1', 'multiply/1'); add_line(mdl, 'Fault step/1', 'multiply/2');
mfun([mdl '/Stator_inter_turn_fault_system'], [600 30 760 130], [ ...
    'function icc = scc(ETcc, vdq, theta, Rs, theta_cc)\n' ...
    '%% Eq. (29): i''_dq,cc = 2/3 eta_cc/R_s P(-theta) Q(theta_cc) P(theta) v_s,dq\n' ...
    'P  = [cos(theta) -sin(theta); sin(theta) cos(theta)];   %% d-q -> alpha-beta\n' ...
    'c = cos(theta_cc); s = sin(theta_cc);\n' ...
    'Q  = [c^2 c*s; c*s s^2];                                 %% Eq. (26)\n' ...
    'icc = 2/3 * ETcc / Rs * (P'' * Q * P * vdq);\n']);
from(mdl, 'dq', [530 80 570 100]); from(mdl, 'wt', [530 110 570 130]);
constant(mdl, 'Rs_cc', 'p.Rs', [530 140 570 160]);
constant(mdl, 'theta_cc', 'p.theta_cc', [530 170 570 190]);
add_line(mdl, 'multiply/1', 'Stator_inter_turn_fault_system/1', 'autorouting', 'on');
add_line(mdl, 'From_dq1/1', 'Stator_inter_turn_fault_system/2', 'autorouting', 'on');
add_line(mdl, 'From_wt1/1', 'Stator_inter_turn_fault_system/3', 'autorouting', 'on');
add_line(mdl, 'Rs_cc/1', 'Stator_inter_turn_fault_system/4', 'autorouting', 'on');
add_line(mdl, 'theta_cc/1', 'Stator_inter_turn_fault_system/5', 'autorouting', 'on');

% line current = regular current + fault current (Section III-A)
add_block('simulink/Math Operations/Sum', [mdl '/Sum'], 'Inputs', '++', 'Position', [1020 60 1040 80]);
add_block('simulink/Math Operations/Gain', [mdl '/k_out'], 'Gain', 'p.k_out', 'Position', [960 40 990 70]);
add_line(mdl, 'Stator_inter_turn_fault_system/1', 'k_out/1', 'autorouting', 'on');
add_line(mdl, 'k_out/1', 'Sum/1', 'autorouting', 'on');
add_line(mdl, 'Fluxes to Currents/1', 'Sum/2', 'autorouting', 'on');
% The fault branch Q_cc is in parallel with L_m behind R_s (Fig. 5), so the line current
% (regular + fault current) produces the stator resistive drop in Eq. (15).
add_block('simulink/Math Operations/Gain', [mdl '/k_drop'], 'Gain', 'p.k_drop', 'Position', [960 100 990 130]);
add_block('simulink/Math Operations/Sum', [mdl '/Sum_drop'], 'Inputs', '++', 'Position', [1020 120 1040 140]);
add_line(mdl, 'Stator_inter_turn_fault_system/1', 'k_drop/1', 'autorouting', 'on');
add_line(mdl, 'k_drop/1', 'Sum_drop/1', 'autorouting', 'on');
add_line(mdl, 'Fluxes to Currents/1', 'Sum_drop/2', 'autorouting', 'on');
add_line(mdl, 'Sum_drop/1', 'Goto_isdq/1', 'autorouting', 'on');
mfun([mdl '/dq to abc'], [1100 40 1200 110], [ ...
    'function iabc = dq2abc(idq, theta)\n' ...
    '%% Inverse of Eq. (9)\n' ...
    'a = [0 -2*pi/3 2*pi/3];\n' ...
    'T = sqrt(2/3) * [cos(theta + a); -sin(theta + a)];\n' ...
    'iabc = T'' * idq;\n']);
from(mdl, 'wt', [1040 100 1080 120]);
add_line(mdl, 'Sum/1', 'dq to abc/1', 'autorouting', 'on');
add_line(mdl, 'From_wt2/1', 'dq to abc/2', 'autorouting', 'on');

% =====================================================================================
% Electromagnetic torque, Eq. (17): T_em = P/2 L_m (i_sq i_rd - i_sd i_rq)
mfun([mdl '/Electromagnetic Torque calculation'], [1100 230 1250 400], [ ...
    'function Tem = torque(is, ir, Lm, pp)\n' ...
    '%% Eq. (17), air-gap torque from the winding currents\n' ...
    'Tem = pp * Lm * (is(2) * ir(1) - is(1) * ir(2));\n']);
from(mdl, 'Lm', [1020 320 1060 340]); from(mdl, 'polepair', [1000 360 1060 380]);
add_line(mdl, 'Fluxes to Currents/1', 'Electromagnetic Torque calculation/1', 'autorouting', 'on');
add_line(mdl, 'Fluxes to Currents/2', 'Electromagnetic Torque calculation/2', 'autorouting', 'on');
add_line(mdl, 'From_Lm1/1', 'Electromagnetic Torque calculation/3', 'autorouting', 'on');
add_line(mdl, 'From_polepair/1', 'Electromagnetic Torque calculation/4', 'autorouting', 'on');

% =====================================================================================
% Mechanical system, Eq. (18): d(w_m)/dt = (T_em - D w_m - T_L) / J
ss = subsys(mdl, 'Mechanical System', [1400 230 1560 400]);
inport(ss, 'EM Torque', 1); inport(ss, 'Pole Pairs', 2); inport(ss, 'Shaft Inertia', 3);
constant(ss, 'Total Friction', 'p.D', [30 200 90 220]);
constant(ss, 'Load Torque', 'p.TL', [30 240 90 260]);
mfun([ss '/dwm'], [150 40 270 160], [ ...
    'function a = dwm(Tem, J, D, TL, wm)\n' ...
    'a = (Tem - D * wm - TL) / J;\n']);
add_block('simulink/Continuous/Integrator', [ss '/Int_w'], 'InitialCondition', 'p.n0*pi/30', ...
    'Position', [320 85 350 115]);
add_block('simulink/Math Operations/Gain', [ss '/to rpm'], 'Gain', '30/pi', 'Position', [420 30 460 60]);
add_block('simulink/Math Operations/Product', [ss '/electrical'], 'Position', [420 140 450 170]);
add_block('simulink/Sinks/Out1', [ss '/omega_r (RPM)'], 'Position', [510 38 540 52]);
add_block('simulink/Sinks/Out1', [ss '/omega_r elec rad per s'], 'Position', [510 148 540 162]);
add_line(ss, 'In1/1', 'dwm/1'); add_line(ss, 'In3/1', 'dwm/2');
add_line(ss, 'Total Friction/1', 'dwm/3'); add_line(ss, 'Load Torque/1', 'dwm/4');
add_line(ss, 'dwm/1', 'Int_w/1'); add_line(ss, 'Int_w/1', 'dwm/5', 'autorouting', 'on');
add_line(ss, 'Int_w/1', 'to rpm/1', 'autorouting', 'on'); add_line(ss, 'to rpm/1', 'omega_r (RPM)/1');
add_line(ss, 'Int_w/1', 'electrical/1', 'autorouting', 'on'); add_line(ss, 'In2/1', 'electrical/2', 'autorouting', 'on');
add_line(ss, 'electrical/1', 'omega_r elec rad per s/1');
from(mdl, 'polepair', [1300 320 1360 340]); from(mdl, 'inertia', [1300 360 1360 380]);
add_line(mdl, 'Electromagnetic Torque calculation/1', 'Mechanical System/1', 'autorouting', 'on');
add_line(mdl, 'From_polepair1/1', 'Mechanical System/2', 'autorouting', 'on');
add_line(mdl, 'From_inertia/1', 'Mechanical System/3', 'autorouting', 'on');
goto(mdl, 'wrads', [1620 330 1670 350]);
add_line(mdl, 'Mechanical System/2', 'Goto_wrads/1', 'autorouting', 'on');

% =====================================================================================
% Logging
logger(mdl, 'i_s_abc', [1260 60 1330 90]);   add_line(mdl, 'dq to abc/1', 'log_i_s_abc/1', 'autorouting', 'on');
logger(mdl, 'speed_rpm', [1620 240 1690 270]); add_line(mdl, 'Mechanical System/1', 'log_speed_rpm/1', 'autorouting', 'on');
logger(mdl, 'torque_Nm', [1300 170 1370 200]); add_line(mdl, 'Electromagnetic Torque calculation/1', 'log_torque_Nm/1', 'autorouting', 'on');
logger(mdl, 'i_s_dq', [960 420 1030 450]); add_line(mdl, 'Fluxes to Currents/1', 'log_i_s_dq/1', 'autorouting', 'on');
logger(mdl, 'i_cc_dq', [800 140 870 170]); add_line(mdl, 'Stator_inter_turn_fault_system/1', 'log_i_cc_dq/1', 'autorouting', 'on');
logger(mdl, 'wt', [300 420 370 450]); add_line(mdl, 'Theta and speed/1', 'log_wt/1', 'autorouting', 'on');
add_block('simulink/Sources/Clock', [mdl '/Clock'], 'Position', [1560 120 1580 140]);
logger(mdl, 't', [1620 115 1690 145]); add_line(mdl, 'Clock/1', 'log_t/1');

save_system(mdl, f);
fprintf('saved %s\n', f);
end

% ------------------------------------------------------------------------- helpers
function ss = subsys(mdl, name, pos)
ss = [mdl '/' name];
add_block('built-in/Subsystem', ss, 'Position', pos);
end

function inport(ss, name, k)
add_block('simulink/Sources/In1', sprintf('%s/In%d', ss, k), 'Port', num2str(k), ...
    'Position', [20 40*k 50 40*k+14]);
set_param(sprintf('%s/In%d', ss, k), 'Name', sprintf('In%d', k));
ph = get_param(sprintf('%s/In%d', ss, k), 'PortHandles'); %#ok<NASGU>
set_param(sprintf('%s/In%d', ss, k), 'AttributesFormatString', name);
end

function constant(sys, name, value, pos)
add_block('simulink/Sources/Constant', [sys '/' name], 'Value', value, 'Position', pos);
end

function goto(mdl, tag, pos)
add_block('simulink/Signal Routing/Goto', [mdl '/Goto_' tag], 'GotoTag', tag, ...
    'TagVisibility', 'global', 'Position', pos);
end

function from(mdl, tag, pos)
name = ['From_' tag]; k = 0;
while getSimulinkBlockHandle([mdl '/' name]) > 0
    k = k + 1; name = sprintf('From_%s%d', tag, k);
end
add_block('simulink/Signal Routing/From', [mdl '/' name], 'GotoTag', tag, 'Position', pos);
end

function logger(mdl, var, pos)
add_block('simulink/Sinks/To Workspace', [mdl '/log_' var], 'VariableName', var, ...
    'SaveFormat', 'Array', 'SampleTime', 'p.Ts_log', 'MaxDataPoints', 'inf', 'Position', pos);
end

function mfun(path, pos, code)
add_block('simulink/User-Defined Functions/MATLAB Function', path, 'Position', pos);
rt = sfroot;
ch = rt.find('-isa', 'Stateflow.EMChart', 'Path', path);
ch.Script = sprintf(code);
end

function annotate(mdl, pos, txt)
try, a = Simulink.Annotation([mdl '/' txt]); catch, return, end
try, a.Position = [pos pos + [600 20]]; catch, end
end
