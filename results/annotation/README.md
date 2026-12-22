# Double-annotation ratings (Table 5, Sections 3.2 and 5.4, Appendix C)

`paired_ratings.csv` holds the 900 cases rated independently using separate accounts by two
legally trained authors (300 cases per task, 1,800 individual ratings forming 900 pairs).
`cases.csv` maps every `case_id` across all three tasks to its statute, amendment unit
(`law`, `window`, `document_id`, `unit_id`, `in_cohort`), Task 2 candidate statute-node paths
(`target_before`, `target_after`), and case subtype (`subtype`), enabling direct joins to
`results/timing/extracted_units.csv` and `results/units/qwen_seed0.csv`.
`analysis/paper/annotation.py` recomputes all agreement rates, Cohen's kappa values and stratum
breakdowns in `reference/paper_numbers.json` via `python3 -m analysis.paper`.

| Task value | Rows | Columns in `paired_ratings.csv` |
|---|---|---|
| `task1_text_and_dates` | 300 | `stratum` (`correct`, `real`, `synthetic`); `display_flag` (`shortened_ending` or `full_ending`, plus `;retroactive` where effective date precedes publication); `key_primary` (unit text correct), `key_secondary` (shown date correct), `key_date` (`shown_date|reference_date`); `rater*_primary` (unit text), `rater*_secondary` (date), `rater*_extra` (supplied ISO date on date rejection) |
| `task2_links` | 300 | `stratum` (`positive`, `negative`, or `audit:<subtype>`); `key_primary` (expected target node); `rater*_primary` (target node), `rater*_secondary` (LotI change correct when target is accepted) |
| `task3_legal_assessment` | 300 | `stratum` (final unit class under Section 5.2's three criteria, not a sampling stratum: `exact_match` for the 196 assessed exact matches; `mismatch:text_mismatch`, `mismatch:target_set_nonexact`, or `mismatch:kind_mismatch` for the 104 assessed mismatches, matching `results/units/qwen_seed0.csv`); `display_flag` (`identical_display` or `differing_display`); `key_primary` (which masked side A or B held the pipeline); `rater*_primary` (`<source_verdict>|masked=<A/B/both/neither>`), `rater*_secondary` (`pipeline=<substantive/non_substantive>;loti=<...>`), `rater*_extra` (`pipeline_xref=<0/1>;loti_xref=<0/1>`) |

## Task 3 and the source texts

Under the [Task 3 instructions](guidelines_de.md), both raters chose the pipeline alone in S283,
S468 and S479 (Section 5.4).

In two cases (S468 and S479), the benchmark inputs contain the original amendment instructions. Separate legislative acts subsequently modified these instructions before they took effect. The LotI snapshots reflect those modifications.
See the [Gazette sources](../../docs/DATASHEET.md#composition).

## Instructions and consent

`guidelines_de.md` contains the verbatim German instructions
displayed in the annotation interface across all three tasks. In summary:
- *Task 1 (Unit text and effective dates):* Compare the shown amendment unit text and effective date
  against the official Federal Law Gazette document (counting missing dates as wrong, and entering
  the true Gazette commencement date whenever a shown date is rejected).
- *Task 2 (Target nodes):* Given the amendment unit and a statute node in the earlier and later LotI
  snapshots, judge whether the unit legally targets that node, and—whenever accepted—whether LotI
  implemented the unit's change correctly at that node.
- *Task 3 (Legal assessment):* Given the amendment unit, earlier statute text, and two randomly
  masked candidate outputs A and B (pipeline vs. LotI), select which version(s) legally implement
  the unit (`A only`, `B only`, `both`, or `neither`). For every rejected candidate, classify the
  error as *substantive* (alters legal meaning, scope, or cross-reference target) or
  *non-substantive* (purely formal, such as punctuation, abbreviation formatting, or removing a
  repealed node where LotI retains `"weggefallen"`), and mark whether a cross-reference error is
  present.

**Annotators, consent and privacy.** Neither annotator participated in building the dataset; one
passed the German first state examination in law and the other holds a bachelor's degree in law.
Both annotated as part of their employment and consented to participate and to release their paired
ratings. Account identifiers, free-text comments and per-save timestamps are withheld to protect
annotator privacy; consequently, the active-time estimates in Appendix C (about 7 and 17 hours,
obtained by summing inter-save intervals of at most 15 minutes) cannot be recomputed from the
released CSV files.
