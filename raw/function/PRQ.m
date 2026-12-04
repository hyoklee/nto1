folder=dir('./Maglietta_Matteo');
T=zeros(42,2);
for i =3:44
pathname_file_name1=strcat(folder(i).folder,'\',folder(i).name);
addpath(pathname_file_name1);
load('Variable.mat');
hr=table2array(DataTable(:,1));
rr=table2array(DataTable(:,2));
pqr=hr./rr;
% save(strcat(pathname_file_name1,'\PQR.mat'),'pqr');
T(i,1)=mean(pqr);
T(i,1)=std(pqr);
figure(1);
% subplot(1,2,1)
hist(pqr,10);hold on;
% axis([2 10 0 length(hr)/2]);xlabel('PQR');ylabel('f-PQR');
% subplot(1,2,2)
figure(2)
plot(pqr);xlabel('time');ylabel('PQR');hold on;
% savefig(s,strcat(pathname_file_name1,'\pqr.fig'));
% close all
clear DataTable hr rr 
end
