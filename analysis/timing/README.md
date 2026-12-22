# Timing table

`unit_timing.py` derives, for every linked amendment unit, when LotI (*Gesetze im Internet*) first showed the change. Inputs:

| File | Source |
|---|---|
| `inputs/archive_builds.csv` | all 507 archived builds of the four statutes in the QuantLaw archive (438 saves fall within the observed period up to 23 July 2025 reported in Table 2): commit, commit time (the check that retrieved the build), build stamp of the file, size, SHA-256 |
| `inputs/quantlaw/log.md` | the archive's crawl log, one line per check (fetched by `fetch_inputs.py`) |
| `inputs/date_corrections.json` | the 55 Gazette effective-date corrections made in manual review (37 initial + 18 further commencement fixes; column suffix `corrected37`, used in the paper) |
| `data/lag.json` | units, windows, publication dates and effective dates before `date_corrections.json` |
| `data/snapshots/` | statute snapshots (only the build stamp is read) |

The output equals `results/timing/unit_timing.csv` byte-for-byte. Note that `status_corrected37` in `unit_timing.csv` is an intermediate first-full-day interval label (`690` `verified late`); `analysis/paper/timing_numbers.py:classify()` computes the authoritative end-of-effective-day classification reported in Section 5.1 and Figure 5 (`1,143` on time, `578` late, `55` undetermined, `86` retroactive excluded).
