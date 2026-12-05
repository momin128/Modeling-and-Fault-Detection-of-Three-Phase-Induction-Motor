% initialization of variables for programs
r1 = 0.26;
x1 = 0.1470;
r2 = 0.0901;
x2 = 0.1470;
xm = 710.59684;
v_phase = 415/sqrt(3);
n_sync = 3000;
w_sync = 314.159;
%j = sqrt(-1);

% caculating thevenin voltage

v_th = (v_phase *xm)/(sqrt(r1^2 + (x1+xm)^2));

% calculating equivalent impedace

z_th = (j*xm *(r1 + j*x1))/(r1 + j*(x1 + xm));
r_th = real (z_th);
x_th = imag (z_th);

s = (0:1:50) / 50;
s(1) = 0.001;

nm = (1-s) * n_sync;

% calculating torque

for ii = 1:51
  t_ind1(ii) = (3*v_th^2*(r2/s(ii)))/(w_sync*((r_th + r2/s(ii))^2 + (x_th + x2)^2));
end

for ii = 1:51
  t_ind2(ii) = (3*v_th^2*((2*r2)/s(ii)))/(w_sync*((r_th + (2*r2)/s(ii))^2 + (x_th + x2)^2));
end

% ploting the torques

plot(nm,t_ind1,'color','b','LineWidth',2.0);
hold on ;
plot(2900,163,'-*')
%plot(nm,t_ind2,'color','k','LineWidth',2.0,'LineStyle','-.');
xlabel ('\bf RPM');
ylabel ('\bf\tau (Nm)');
title ('\bfInduction Motor Torque-Speed Charactersitics');
legend ('Torque-curve');
text(2900-400,163,'Operating Load');
grid on;
hold off;











