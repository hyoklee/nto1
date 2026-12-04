# Concept: pulse-respiration quotient (PRQ)

**Definition.** PRQ = HR / RR: heartbeats per breath, one value per minute. The literature reports 2 to 10 in men, and about 4 to 5 at rest *(per descriptor)*.

**Where it appears**
- **Paper:** Equation 1 and Figure 7 (distribution per session) *(per descriptor)*; [source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md).
- **Dataset:** `PRQ.mat` in every session zip, computed from columns `hr` and `rr` of `Variable.mat`; [source-zenodo-23168228.md](source-zenodo-23168228.md).
- **Code:** `PRQ.m`; [source-authors-code.md](source-authors-code.md).

## Measured

| Check | Result |
|---|---|
| `PRQ.mat` equals `hr ./ rr` of `Variable.mat` | 42 of 42 sessions |
| Values | 8,834; mean 4.44, median 4.38 |
| Within 2 to 10 | 100.0% |
| Within 4 to 5 | 65.5%; pooled histogram peak in 4.0 to 4.5 |
| Per-session histogram peak within 4 to 5 | 36 of 42 sessions (range 3.75 to 5.25) |

The 190 values of `20240113` are a copy of `20240109` ([verify_paper_claims.md](verify_paper_claims.md)).

## Caveat

PRQ is exact as arithmetic, but it inherits its inputs:

- `hr` cannot fall under about 100 ([concept-heart-rate-counter.md](concept-heart-rate-counter.md)).
- `rr` spans only 23 to 39 over 8,834 minutes, with a standard deviation of 1.98. An independent estimate from the respiration channels differs from it by 8.7 breaths per minute on average. Which one is right is open.

With HR near 140 and RR near 32, a ratio near 4.4 follows.

**Related:** [concept-heart-rate-counter.md](concept-heart-rate-counter.md)
