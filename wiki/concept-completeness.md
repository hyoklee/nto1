# Concept: acquisition completeness (dropped samples)

**Definition.** For one channel, the expected number of samples is the time span of its `t` vector times the nominal rate. Completeness compares that with the samples delivered. A gap is a step in `t` of more than 1.5 nominal intervals. This is the test the paper describes ([source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md)).

**Where it appears**
- **Paper:** "no dropped samples across the dataset"; Table 8 lists acquisition loss 0 for every modality *(per descriptor)*.
- **Checks:** `tstats` in [`verify/verify_session.py`](../verify/verify_session.py); gap sizes in [`verify/investigate.py`](../verify/investigate.py).

## Measured, 42 sessions

| Modality | Nominal | Sessions with gaps | Gaps | Missing samples | Missing |
|---|---|---|---|---|---|
| ECG | 500 Hz | 35 of 42 | 1,750 | 5,089,239 | 1.90% |
| Respiration | 50 Hz | 38 of 42 | 1,656 | 508,950 | 1.90% |
| Acceleration | 100 Hz | 39 of 42 | 1,696 | 1,017,901 | 1.90% |
| Lead-off, `t1`, `t2` | 1 Hz | 25 of 42 | 258 | 10,173 | 1.90% |
| SpO2 | 1 Hz | 41 of 41 | 890 | 146,491 | 30.07% |

The median sample interval is exactly nominal in every session (2, 20, 10 and 1000 ms), and no channel steps backward in time.

## Gap sizes

| Channel | Under 1 s | 1 to 10 s | 10 to 60 s | 1 to 10 min | Over 10 min | Time not covered |
|---|---|---|---|---|---|---|
| ECG | 1,574 | 33 | 113 | 29 | 1 | 10,179 s of 148.7 h |
| SpO2 | 0 | 72 | 431 | 335 | 52 | 146,491 s of 135.3 h |

- The short ECG gaps are typically 0.1 s, the size of one packet of 50 samples.
- All 176 ECG gaps of 1 s or more overlap a gap in acceleration and in respiration. The whole device stream stopped.

## Sessions with long gaps (ECG)

| Session | Gaps | Time missing | Largest gap |
|---|---|---|---|
| `20230912` | 401 | 5,490 s (91 min) | 454 s |
| `20230929` | 69 | 2,996 s (50 min) | 2,020 s |
| `20231001` | 40 | 799 s | 223 s |
| `20230910` | 53 | 767 s | 69 s |
| `20230924` | 12 | 47 s | 46 s |
| `20231004` | 341 | 21 s | 0.1 s |
| `20240113` | 195 | 14 s | 0.1 s |

Seven sessions have no ECG gap at all: `20230714`, `20230717`, `20230724`, `20230725`, `20230928`, `20231230`, `20231231`.

## SpO2

- `20230901` has no `SPO2` group.
- The other 41 sessions deliver 0.655 samples per second on average (0.228 to 0.973).
- 32.1% of all session time has no SpO2 sample. The authors' own `visualize.m` uses 0.67 Hz for SpO2 ([source-authors-code.md](source-authors-code.md)).

**Related:** [concept-time-base.md](concept-time-base.md), [verify_paper_claims.md](verify_paper_claims.md)
