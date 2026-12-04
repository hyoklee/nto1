# Source: Spinazzola & Prono, "An N-of-1 longitudinal and multimodal physiological dataset from para-handcycling training and endurance competition"

- **DOI:** [10.1038/s41597-026-08691-1](https://doi.org/10.1038/s41597-026-08691-1)
- **Journal:** *Scientific Data* (Springer Nature), 2026. Article in press: received 2026-06-19, accepted 2026-10-28, issued 2026-11-22 (Crossref). No volume or page yet.
- **Authors:** Elisabetta Spinazzola, Luciano Prono.
- **License:** CC BY-NC-ND 4.0.
- **Files:** [`raw/paper.pdf`](../raw/paper.pdf) (the "reference" PDF), [`raw/crossref_10.1038_s41597-026-08691-1.json`](../raw/crossref_10.1038_s41597-026-08691-1.json).
- **Data:** [source-zenodo-23168228.md](source-zenodo-23168228.md).

Everything on this page is *(per descriptor)*. What the data show is in [verify_paper_claims.md](verify_paper_claims.md).

## Study

- **Participant:** one 42-year-old man with stable, partial lumbosacral spinal cord injury and paraplegia. Written informed consent; protocol approved by the KAUST Institutional Biosafety and Bioethics Committee.
- **Period:** seven months, July 2023 to January 2024. A training phase, then a 30-day handcycle journey of over 3,000 km from the east to the west of Saudi Arabia, ending at KAUST.
- **Device:** Healer R3 garment by L.I.F.E. Italia S.r.l., a Class IIa medical device, with a KoR 1 logger and the Healer Cloud pipeline.
- **Records:** 42 recordings of 1 to 9 hours: 36 training, 6 race.

## Signals

| Group | Channels | Unit | Rate | Derived variable |
|---|---|---|---|---|
| ECG | `l1`, `l2`, `v1` to `v6` | mV | 500 Hz | HR, PRQ (lead II) |
| ECG lead-off | `la`, `ll`, `ra`, `v1` to `v6` | mV | 1 Hz | quality check |
| Respiration | `abd`, `trx`, `xif` | RUS | 50 Hz | RR, PRQ |
| Acceleration | `x`, `y`, `z` | m/s² | 100 Hz, 16 bit | Az |
| Temperature | `t1` (skin), `t2` (ambient) | °C | 1 Hz, 16 bit | Tskin, Tenv |
| SpO2 | saturation, perfusion, quality, status | % | 1 Hz | SpO2 |

The paper lists the time vector `.t` in seconds, and timestamps as referenced to GMT+3.

## Processing claims

- **ECG:** second-order Butterworth band-pass, 4 to 20 Hz, applied forward and backward (zero phase). R peaks on lead II with an adaptive threshold that varies across segments. HR counted over consecutive 60 s windows of 30,000 samples.
- **Detector check:** 98.56% of R peaks matched by reference tools, median timing difference 4.87 ms, HR difference 2 bpm on average.
- **Completeness:** expected samples (nominal rate × time span of each `.t`) were compared with delivered samples. The paper reports no dropped samples, timestamp continuity at the nominal rate, and no missing segments. Table 8 lists acquisition loss as 0 for every modality, and SpO2 as present in 42 of 42 sessions.
- **Synchronisation:** verified by comparing the start and end timestamps of each channel's time vector.
- **Temperature:** `t1` differs from `t2` by at most 3.46 °C. The sensor failed in 20 sessions; Tskin and Tenv use the other 22.
- **PRQ:** HR / RR per minute. Values fall in the 2 to 10 range of the literature, around 4 to 5.

## Reported values

| Quantity | Value |
|---|---|
| HR min / average / max (Table 7) | 99 / 139 / 180 bpm |
| RR min / average / max | 23 / 32 / 40 breaths/min |
| SpO2 min / average / max | 90 / 95 / 100 % |
| Tskin min / average / max | 35 / 37 / 39 °C |
| SpO2 quality exclusions (Table 8) | 13.8 ± 11.8% per session, 38.8% total |
| Shapiro-Wilk on session means | HR W 0.975 p 0.235; RR 0.968, 0.116; Tenv 0.946, 0.106; Tskin 0.956, 0.103; SpO2 0.920, 0.0007; Accz 0.923, 0.0009 |
| Spearman HR and SpO2 | rho 0.391, p 0.011, 42 sessions |
| Spearman Tskin and Accz | rho 0.471, p 0.027, 22 sessions |

Table 3 gives a mean ± standard deviation for each device channel, and Table 5 gives date, start time, duration, phase and notes for each session. Both are embedded in [`verify/aggregate.py`](../verify/aggregate.py) as `TABLE3` and `TABLE5`.

## Related

- [source-zenodo-23168228.md](source-zenodo-23168228.md), [source-authors-code.md](source-authors-code.md)
- [concept-prq.md](concept-prq.md), [concept-heart-rate-counter.md](concept-heart-rate-counter.md), [concept-completeness.md](concept-completeness.md), [concept-time-base.md](concept-time-base.md)
