% Try the possible couplings of the stator fault current (sign in the R_s drop and in the output)
build_IM_model; load_system('IM_fault_model');
combos = [1 1; -1 1; 1 -1; -1 -1; 0 1];
for c = 1:size(combos,1)
    p = IM_params(); p.t_end = 1.6; p.Ts_log = 1e-4; p.eta_cc = 0.15;
    p.k_drop = combos(c,1); p.k_out = combos(c,2); assignin('base','p',p);
    so = sim('IM_fault_model','SrcWorkspace','base');
    t = so.get('t'); i = squeeze(so.get('i_s_abc')); if size(i,1) ~= numel(t), i = i.'; end
    n = so.get('speed_rpm'); T = so.get('torque_Nm'); k = t > 1.3;
    fprintf('k_drop %+d k_out %+d: Irms %6.1f %6.1f %6.1f | peak A %6.1f | n %7.1f std %5.1f | T %6.1f std %5.1f\n', ...
        p.k_drop, p.k_out, sqrt(mean(i(k,:).^2)), max(abs(i(k,1))), mean(n(k)), std(n(k)), mean(T(k)), std(T(k)));
end
fprintf('published 15%%:            Irms  108.9   62.4   95.5 | peak A  172.2 | n  2888.0 std  11.1 | T  164.8 std  41.2\n');
