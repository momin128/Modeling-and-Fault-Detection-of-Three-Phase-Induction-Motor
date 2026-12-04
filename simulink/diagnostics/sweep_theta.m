load_system('IM_fault_model');
for th = [0 30 60 90 120 150]
    p = IM_params(); p.t_end = 1.6; p.Ts_log = 1e-4; p.eta_cc = 0.15; p.theta_cc = th*pi/180;
    assignin('base','p',p); so = sim('IM_fault_model','SrcWorkspace','base');
    t = so.get('t'); i = squeeze(so.get('i_s_abc')); if size(i,1) ~= numel(t), i = i.'; end
    n = so.get('speed_rpm'); T = so.get('torque_Nm'); k = t > 0.9 & t <= 1.5;
    fprintf('theta_cc %3d: Irms %6.1f %6.1f %6.1f | n %7.1f std %5.1f | T std %5.1f\n', th, sqrt(mean(i(k,:).^2)), mean(n(k)), std(n(k)), std(T(k)));
end
fprintf('published 15%%: Irms 108.9 62.4 95.5 | n 2888.0 std 11.1 | T std 41.2\n');
