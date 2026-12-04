function run_IM_cases(n_healthy)
%RUN_IM_CASES Simulate the healthy and faulty cases of Table 1 and export the datasets.
%   run_IM_cases            healthy record of 10 s (5,000 samples at 2 ms), quick check
%   run_IM_cases(99750)     healthy record of the same length as the published dataset
%
%   Output (folder generated/): All_stator_csv.csv and All_rotor_csv.csv with the same columns
%   as the published datasets, plus one CSV per case. Following Section V:
%   * healthy: steady state, sampled every 2 ms;
%   * faults:  sampled every 1e-5 s from 0.1 s before to 0.5 s after the fault (60,001 samples).
%   RMS values use a moving window of one supply cycle, like the Simulink RMS block.

if nargin < 1, n_healthy = 5000; end
here = fileparts(mfilename('fullpath'));
addpath(here);
mdl = 'IM_fault_model';
if ~exist(fullfile(here, [mdl '.slx']), 'file'), build_IM_model(mdl); end
load_system(fullfile(here, [mdl '.slx']));
out = fullfile(here, 'generated'); if ~exist(out, 'dir'), mkdir(out); end

% ---------------------------------------------------------------- healthy
p = IM_params();
t_settle = 1.0;                         % start-up transient of fluxes
p.t_end = t_settle + n_healthy * 2e-3 + 0.05;
p.Ts_log = 1e-4; p.t_fault = 1e9;
H = simulate(mdl, p);
k = find(H.t >= t_settle, 1);
idx = k:20:numel(H.t);                  % 1e-4 s -> 2 ms
idx = idx(1:n_healthy);
healthy = table_of(H, idx, 0);
writetable(healthy, fullfile(out, 'healthy.csv'));
fprintf('healthy: %d samples\n', height(healthy));

% ---------------------------------------------------------------- faults (Table 1)
cases = { 'stator_15', 'eta_cc', 0.15, 1
          'stator_25', 'eta_cc', 0.25, 2
          'rotor_15',  'eta_0',  0.15, 1
          'rotor_25',  'eta_0',  0.25, 2 };
T = struct();
for c = 1:size(cases, 1)
    p = IM_params();
    p.(cases{c, 2}) = cases{c, 3};
    p.t_fault = 1.0; p.t_end = 1.6; p.Ts_log = 1e-5;
    S = simulate(mdl, p);
    idx = find(S.t >= p.t_fault - 0.1 - 1e-9 & S.t <= p.t_fault + 0.5 + 1e-9);
    T.(cases{c, 1}) = table_of(S, idx, cases{c, 4});
    writetable(T.(cases{c, 1}), fullfile(out, [cases{c, 1} '.csv']));
    fprintf('%s: %d samples\n', cases{c, 1}, numel(idx));
end

writetable([healthy; T.stator_15; T.stator_25], fullfile(out, 'All_stator_csv.csv'));
writetable([healthy; T.rotor_15; T.rotor_25], fullfile(out, 'All_rotor_csv.csv'));
fprintf('datasets written to %s\n', out);
end

% -------------------------------------------------------------------------
function S = simulate(mdl, p)
assignin('base', 'p', p);
tic; so = sim(mdl, 'SrcWorkspace', 'base'); el = toc;
S.t = so.get('t'); S.n = so.get('speed_rpm'); S.T = so.get('torque_Nm');
S.i = squeeze(so.get('i_s_abc')); if size(S.i, 1) ~= numel(S.t), S.i = S.i.'; end
% RMS over one supply cycle (moving window), as the RMS block of the original model
w = max(1, round(1 / (p.f * p.Ts_log)));
S.rms = sqrt(movmean(S.i .^ 2, [w - 1, 0], 1));
fprintf('  simulated %.2f s in %.1f s\n', p.t_end, el);
end

function tb = table_of(S, idx, label)
tb = array2table([S.i(idx, :), S.rms(idx, :), S.n(idx), S.T(idx), repmat(label, numel(idx), 1)], ...
    'VariableNames', {'is(a)', 'is(b)', 'is(c)', 'is_a(rms)', 'is_b(rms)', 'is_c(rms)', ...
                      'speed(rpm)', 'torque(nm)', 'Target'});
end
