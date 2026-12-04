# Concept: time base of the recordings

**Definition.** Every modality group has its own time vector `t`: int64 **milliseconds since 1970-01-01 00:00 UTC**, one value per sample. The paper lists `.t` in seconds *(per descriptor)*; the authors' `visualize.m` treats it as milliseconds ([source-authors-code.md](source-authors-code.md)).

**Where it appears**
- **Dataset:** `/<MODALITY>/<id>/t` in every `.h5` ([source-zenodo-23168228.md](source-zenodo-23168228.md)).
- **Paper:** Table 5 (date, start time, duration per session); "absolute timestamps were referenced to GMT+3" *(per descriptor)*.
- **Checks:** `tstats` in [`verify/verify_session.py`](../verify/verify_session.py); the Table 5 comparison in [`verify/aggregate.py`](../verify/aggregate.py).

## Offset to local time

Saudi Arabia is UTC+3 all year. With +3 h, no session starts within 5 minutes of Table 5 (0 of 42). The median difference is 61 minutes.

| Sessions | Table 5 start minus first timestamp (UTC) |
|---|---|
| July to October 2023 (31 sessions) | about +2 h |
| November 2023 to January 2024 (11 sessions) | about +1 h |

Examples: `20230717` starts 19:46:38 UTC against 21:46 in Table 5; `20231118` starts 05:55:54 UTC against 06:55. Many Table 5 start times are round numbers. The cause of the two offsets was not established.

## Durations

Duration is the last timestamp of any channel minus the first.

| Measure | Value |
|---|---|
| Shortest, longest | 00:55:10 (`20230902`), 09:15:09 (`20230901`) |
| Total | 148.7 h |
| Measured against Table 5 | shorter in all but one session |
| Difference | median 70 s, maximum 326 s (`20231004`) |
| Within 5 s, within 60 s | 4 of 42, 20 of 42 |

## File-name dates

- `20240108.zip` holds timestamps from 2024-01-13 06:04:42 to 08:03:56 UTC.
- `20240113.zip` holds 2024-01-13 09:15:31 onward. The two do not overlap.
- No recording in the archive is dated 2024-01-08. Every other zip starts on its file-name date (UTC).

## Synchronisation across channels

| Measure | Median | Maximum |
|---|---|---|
| Spread of channel start times | 60.4 s | 943 s |
| Spread of channel end times | 15.8 s | 5,405 s (90 min) |

ECG, respiration and acceleration start within 0.2 s of each other. Temperature and lead-off start up to 1.8 s later. SpO2 starts a median of 64 s later.

**Related:** [concept-completeness.md](concept-completeness.md), [verify_paper_claims.md](verify_paper_claims.md)
