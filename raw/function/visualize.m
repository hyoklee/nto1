clc
%The first time I run the script I’ll always have to select a file to
%use. If I then need
%to run the script again and I don’t feel like going to
%look for the file every
%time, I press 1 and it will use the file from the
%previous run.
disp('Use last file or choose new file')
disp('1- last file')
disp('2- new file')
digitazione=input('');
if digitazione==1
 
 clearvars -except pathname_file_name
 close all
 
else
 clear all
 close all
 [file_name pathname]=uigetfile('*.h5');
 
 pathname_file_name=strcat(pathname,file_name);
 
end
%The data in the Logger is stored according to a specific
%logic: each value is associated with a timestamp.
%The timestamp refers to the standard date 1-1-1970 and a specific GMT,
%so all times need to be shifted to the recording date +3 hours.
shift_h=2;
h5disp(pathname_file_name);
%% RESPIRATION
% timstamp
t=h5read(pathname_file_name,'/RESPIRATION_3_CH/0x026fffff/t');
%THORAX, XIPHOID AND ABDOME
r_A=h5read(pathname_file_name,'/RESPIRATION_3_CH/0x026fffff/abd/vEng');
r_T=h5read(pathname_file_name,'/RESPIRATION_3_CH/0x026fffff/trx/vEng');
r_X=h5read(pathname_file_name,'/RESPIRATION_3_CH/0x026fffff/xif/vEng');
fc=50;
delta_t=1/fc;

inizio=datetime(1970,1,1,shift_h,0,0,t(1));
fine=datetime(1970,1,1,shift_h,0,0,t(end));
R_sum=r_A+r_T+r_X;

% figure(1)
% subplot(2,1,1)
% 
% plot(t,r_A,'-r');
% grid on
% hold on
% plot(t,r_T,'-g');
% grid on
% hold on
% plot(t,r_X,'-y');
% grid on
% legend('abd','thx','xif')
% subplot(2,1,2)
% plot(t,R_sum);
% grid on
% legend('SUM')
% figure(2)
% periodogram(r_A+r_T+r_X);
% for i=1:length(t)
% datetime_t(i)=datetime(1970,1,1,0,0,0,t(i));
% 
% end

datetime_t=datetime(1970,1,1,shift_h,0,0,t);
%rifaccio il plot di prima, ora l'asse X ha senso
figure(1)
subplot(2,1,1)
plot(datetime_t,r_A,'-r');
grid on
hold on
plot(datetime_t,r_T,'-g');
grid on
hold on
plot(datetime_t,r_X,'-y');
grid on

legend('abd','thx','xif')
subplot(2,1,2)
plot(datetime_t,R_sum);
grid on
legend('SUM')
%faccio lo stesso con l'ECG, lo stesso posso fare con 
%tutti gli altri
%segnali
%% ELECTRO
ECG_t=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/t');
ECGl1=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/l1/vEng');
ECGl2=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/l2/vEng');
ECGv1=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/v1/vEng');
ECGv2=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/v2/vEng');
ECGv3=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/v3/vEng');
ECGv4=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/v4/vEng');
ECGv5=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/v5/vEng');
ECGv6=h5read(pathname_file_name,'/ELECTROCARDIOGRAM_8_CH/0x026ffffe/v6/vEng');
fc=500;
delta_t=1/fc;
datetime_t=datetime(1970,1,1,shift_h,0,0,ECG_t);
figure(2)
subplot(4,1,1)
plot(datetime_t,ECGl1,'-r');title('ECG_l1');
grid on
subplot(4,1,2)
plot(datetime_t,ECGl2);title('ECG_l2');
grid on
subplot(4,1,3)
plot(datetime_t,ECGv1);title('ECG_v1');
grid on
subplot(4,1,4)
plot(datetime_t,ECGv2);title('ECG_v2');
grid on
figure(3)
subplot(4,1,1)
plot(datetime_t,ECGv3);title('ECG_v3');
grid on
subplot(4,1,2)
plot(datetime_t,ECGv4);title('ECG_v4');
grid on
subplot(4,1,3)
plot(datetime_t,ECGv5);title('ECG_v5');
grid on
subplot(4,1,4)
plot(datetime_t,ECGv6);title('ECG_v6');
[hr_bpm, hr_filtered] = mio(datetime_t,ECGl2);
%% ECG
ECG_t=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/t');
ECG_la=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/la/vEng');
ECG_ll=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/ll/vEng');
ECG_ra=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/ra/vEng');
ECG_v1=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/v1/vEng');
ECG_v2=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/v2/vEng');
ECG_v3=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/v3/vEng');
ECG_v4=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/v4/vEng');
ECG_v5=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/v5/vEng');
ECG_v6=h5read(pathname_file_name,'/ECG_LEAD_OFF_8_CH/0x026ffffe/v6/vEng');
fc=1;
delta_t=1/fc;
datetime_t=datetime(1970,1,1,shift_h,0,0,ECG_t);
%rifaccio il plot di prima, ora l'asse X ha senso
figure(3)
subplot(5,1,1)
plot(datetime_t,ECG_la,'-r');title('ECG_la');
grid on
subplot(5,1,2)
plot(datetime_t,ECG_ll);title('ECG_ll');
grid on
subplot(5,1,3)
plot(datetime_t,ECG_ra);title('ECG_ra');
grid on
subplot(5,1,4)
plot(datetime_t,ECG_v1);title('ECG_v1');
grid on
subplot(5,1,5)
plot(datetime_t,ECG_v2);title('ECG_v2');
grid on
figure(4)
subplot(4,1,1)
plot(datetime_t,ECG_v3);title('ECG_v3');
grid on
subplot(4,1,2)
plot(datetime_t,ECG_v4);title('ECG_v4');
grid on
subplot(4,1,3)
plot(datetime_t,ECG_v5);title('ECG_v5');
grid on
subplot(4,1,4)
plot(datetime_t,ECG_v6);title('ECG_v6');
grid on
%% ACC
ACC_t=h5read(pathname_file_name,'/ACCELEROMETER_3D/0x0268fd9f/t');
datetime_ACC_t=datetime(1970,1,1,shift_h,0,0,ACC_t);
A_x=h5read(pathname_file_name,'/ACCELEROMETER_3D/0x0268fd9f/x/vEng');
A_y=h5read(pathname_file_name,'/ACCELEROMETER_3D/0x0268fd9f/y/vEng');
A_z=h5read(pathname_file_name,'/ACCELEROMETER_3D/0x0268fd9f/z/vEng');
fc=100;
figure(4)
subplot(3,1,1)
plot(datetime_ACC_t,A_x);title('A:x');
subplot(3,1,2);plot(datetime_ACC_t,A_y);title('A:y')
subplot(3,1,3);plot(datetime_ACC_t,A_z);title('A:z')
%% O2
o2_t=h5read(pathname_file_name,'/SPO2/0x0268fc4f/t');
datetime_o2_t=datetime(1970,1,1,shift_h,0,0,o2_t);
spo2=h5read(pathname_file_name,'/SPO2/0x0268fc4f/spo2_eng/vEng');
perf=h5read(pathname_file_name,'/SPO2/0x0268fc4f/spo2_perfusion_eng/vEng');
quality=h5read(pathname_file_name,'/SPO2/0x0268fc4f/spo2_quality_eng/vEng');
status=h5read(pathname_file_name,'/SPO2/0x0268fc4f/spo2_status_eng/vEng');
fc=0.67;
figure(5)
subplot(4,1,1)
plot(datetime_o2_t,spo2);title('SPO2');
subplot(4,1,2);plot(datetime_o2_t,perf);title('SPO2_perfusion')
subplot(4,1,3);plot(datetime_o2_t,quality);title('SPO2_quality')
subplot(4,1,4);plot(datetime_o2_t,status);title('SPO2_status')
%% Temperature
t_1=h5read(pathname_file_name,'/TEMPERATURE/0x00000001/t');
T_1=h5read(pathname_file_name,'/TEMPERATURE/0x00000001/0/vEng');
t_2=h5read(pathname_file_name,'/TEMPERATURE/0x0268fe4f/t');
T_2=h5read(pathname_file_name,'/TEMPERATURE/0x0268fe4f/0/vEng');
datetime_t1=datetime(1970,1,1,shift_h,0,0,t_1);
datetime_t2=datetime(1970,1,1,shift_h,0,0,t_2);
fc=1;
figure(6)
subplot(2,1,1)
plot(datetime_t1,T_1,'-r');title('  t1 ');
grid on
subplot(2,1,2)
plot(datetime_t2,T_2,'-b');title('  t2 ');
grid on
