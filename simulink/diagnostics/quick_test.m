p = IM_params(); p.t_end = 1.6; p.Ts_log = 1e-4; p.eta_cc = 0.15; assignin('base','p',p);
load_system('IM_fault_model'); tic; so = sim('IM_fault_model','SrcWorkspace','base'); toc
t = so.get('t'); i = so.get('i_s_abc'); n = so.get('speed_rpm'); T = so.get('torque_Nm');
disp(size(t)); disp(size(i)); disp(size(n)); disp(size(T));
i = squeeze(i); if size(i,1) ~= numel(t), i = i.'; end
k = t>0.8 & t<1.0;
fprintf('healthy 0.8-1.0 s: Irms %.2f %.2f %.2f  n %.2f  T %.2f\n', sqrt(mean(i(k,:).^2)), mean(n(k)), mean(T(k)));
k = t>1.3;
fprintf('fault 15%%: Irms %.2f %.2f %.2f  n %.2f (%.2f..%.2f) T %.2f std %.2f\n', sqrt(mean(i(k,:).^2)), mean(n(k)), min(n(k)), max(n(k)), mean(T(k)), std(T(k)));
isd = squeeze(so.get('i_s_dq')); if size(isd,1) ~= numel(t), isd = isd.'; end
icc = squeeze(so.get('i_cc_dq')); if size(icc,1) ~= numel(t), icc = icc.'; end
th = so.get('wt'); a = [0 -2*pi/3 2*pi/3];
toabc = @(x) [sqrt(2/3)*(cos(th+a(1)).*x(:,1) - sin(th+a(1)).*x(:,2)), sqrt(2/3)*(cos(th+a(2)).*x(:,1) - sin(th+a(2)).*x(:,2)), sqrt(2/3)*(cos(th+a(3)).*x(:,1) - sin(th+a(3)).*x(:,2))];
iw = toabc(isd); ic = toabc(icc); k = t>1.3;
fprintf('winding Irms %.2f %.2f %.2f | fault Irms %.2f %.2f %.2f\n', sqrt(mean(iw(k,:).^2)), sqrt(mean(ic(k,:).^2)));
il = iw - ic; fprintf('winding - fault Irms %.2f %.2f %.2f\n', sqrt(mean(il(k,:).^2)));
