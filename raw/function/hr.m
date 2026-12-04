function [t,hr_bpm, hr_filtered] = hr(datetime_t,ECGl2)
N=length(datetime_t);
fs=500;
Ts=N/fs;
Tm=Ts/60;
Lhr=round(Tm);
ecg=ECGl2;
 order = 2; % Filter order
    low_cutoff = 4; % Low cutoff frequency (Hz)
    high_cutoff = 20; % High cutoff frequency (Hz)
    Wn = [low_cutoff, high_cutoff] / (fs/2); % Normalized cutoff frequencies
hr_bpm=[];
nw=floor(Tm);%round(length(datetime_t)/30000);
for i=1:1:nw
    s=ecg((i-1)*30000+1:i*30000);
    [b, a] = butter(order, Wn, 'bandpass'); % Design Butterworth filter
    ecg_filtered = filter(b, a, s);
     threshold = min(ecg_filtered);%0.5; % R-peak detection threshold
    [~, r_peaks] = findpeaks(ecg_filtered, 'MinPeakHeight', 0.37,'MinPeakDistance',150);
    hr = length(r_peaks); % Convert to beats per minute (bpm)
hr_bpm=cat(1,hr_bpm,hr);
%%
figure(1)
 plot(tt,ecg_filtered);hold on;scatter(tt(r_peaks),ecg_filtered(r_peaks));title(strcat('hr:',string(mean(hr_bpm))));
 %pause;
end
[b, a] = butter(order, 20/ (fs/2), 'low'); % Design Butterworth filter
    hr_filtered = filter(b, a, hr_bpm);
    t=linspace(datetime_t(1),datetime_t(end),length(hr_filtered));
%     figure
% plot(t,hr_bpm);hold on;plot(t,hr_filtered);title(string(mean(hr_filtered)));
end