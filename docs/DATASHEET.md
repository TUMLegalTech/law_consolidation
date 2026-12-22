# Datasheet: amendment units, snapshot windows, links and effective dates

Structure after Gebru et al., "Datasheets for Datasets". Numbers are counted from the files in `data/` of this
repository unless a source is named.

## Motivation

- **Purpose.** Two questions about German federal consolidated law: (1) when an amending act enters into force,
  does the non-official consolidated text of the portal Laws on the Internet (*Gesetze im Internet*, LotI)
  already contain the change; (2) how far an automatic system gets when it applies the amendment instructions of the
  Federal Law Gazette (*Bundesgesetzblatt*, BGBl.) to the earlier text of a statute.
- **Creators.** Max Prior, Felix Fricke, Niklas Wais, Julius Vernie, and Matthias Grabmair (Technical University of Munich).
- **Funding.** Named after the review period.

## Composition

- **Instances.** An *amendment unit* is one instruction of an amending act that changes one of four statutes
  (for example "In § 41b Absatz 2 Satz 1 werden nach den Wörtern ... eingefügt."). The release holds 1,862 units
  from 130 Gazette documents (149 document–statute pairs), promulgated from 6 Dec 2018 to 22 Jul 2025.

  | Statute | Snapshot windows | Units |
  |---|---:|---:|
  | Bürgerliches Gesetzbuch (BGB) | 43 | 265 |
  | Einkommensteuergesetz (EStG) | 56 | 951 |
  | Handelsgesetzbuch (HGB) | 21 | 367 |
  | Strafgesetzbuch (StGB) | 29 | 279 |
  | **Total** | **149** | **1,862** |

- **Snapshot windows.** A window is a pair of consecutive retained XML snapshots of a statute on LotI (178 distinct
  XML files across 149 windows, after skipping 215 intermediate rebuilds across 79 windows whose canonical wording had
  not changed; earliest window start 10 Jun 2019, latest window end 23 Jul 2025). Every linked unit belongs to the
  window in which its change first appears in the portal's text.
- **Personal data and sensitive content.** No personal data of private individuals is bundled: the XML snapshots and
  extracted amendment units consist of public German federal statutory text (promulgation signatory blocks are omitted
  from extracted units), and the double-annotation release (`results/annotation/`) omits account identifiers,
  timestamps and free-text comments.
- **Files and fields.**
  - `data/application.json` (blind input): per window the statute, dates and earlier snapshot; per unit the Gazette
    document id, promulgation date (`published_at`), the amendment tree file, the parent context text of the
    instruction and precomputed path signals (candidate references such as § and Absatz).
  - `data/amendment_trees/<law>/<doc>__<unit>.md`: the instruction text with the lines above it in the amending act.
  - `data/evaluation.json` (withheld from blind runs): per unit the reviewed *links*, i.e. the target keys of the
    statute positions the unit changed (5,492 links in all; every unit has at least one).
  - `data/lag.json`: per unit the effective date (`gold_date`) before the 55 Gazette effective-date corrections made in
    manual review, the promulgation date and the window used by the standalone `mv-law lag` check.
  - `data/snapshots/<law>/<date>.xml`: the portal's XML downloads; `data/manifest.json` and `data/SHA256SUMS`: hashes.
- **Labels and how they were made.** Links and effective dates were set by one author in a
  labelling tool that pre-filled the date proposed by an extraction pipeline; for 97.0 % of the units the stored date
  equals that proposal. No written guideline, reviewer id or timestamp was stored.
- **Double annotation.** Two legally trained authors rated 300 cases per task (1,800 individual ratings forming 900
  pairs) using separate accounts; we report paired judgments without third-party adjudication
  (`results/annotation/paired_ratings.csv`, `results/annotation/cases.csv`, `analysis/paper/annotation.py`).
- **Known issues.**
  - **Effective dates.** Section 5.1 uses all 55 [date corrections](../analysis/timing/inputs/date_corrections.json)
    and the [end-of-day rule](../analysis/paper/timing_numbers.py). The suffix `corrected37` covers the 37 initial and 18 further fixes.
  - **Source context.** The six EStG units in 2022/51/1 (span 5, nodes 2–5) and 2022/51/3 (span 1, nodes 1–2)
    omit the governing § 72 from their instructions and hints.
  - **Targets.** The scored links retain the § 13(1) no. 2 EStG target rejected in Task 2 case L490 (Appendix C).
    Two BGB paths in 2021/21/2 span-1-node-24 (§§ 1858, 1889) occur in neither snapshot. In EStG 2024/387/1
    span-4-node-19, the link to § 50(2) names a parent whose descendants alone changed.
  - Instruction texts: the Gazette PDFs were converted to Markdown with a PDF converter and then checked by one
    author. Of 7,402 text lines of the units, 7,389 occur in the text layer of the Gazette PDF, 3 nearly and 10 not;
    47 units contain an image placeholder (67 in all; each stands for the Gazette's page-footer logo at a page or
    column break); at 2 of them, both in one unit, the number of a new section is missing from the unit text
    (§ 1836 and § 1872 in BGB 2021/21/2 span-1-node-24; the headings follow the placeholder without their section
    number). Two StGB units (2019/23/3 span-1-node-10, 2021/10/6 span-1-node-18) contain a Gazette footnote.
  - **Amendments to instructions in [Task 3](../results/annotation/README.md#task-3-and-the-source-texts).**
    - **S468 · § 185 StGB.** [The instruction](../data/amendment_trees/stgb/2021_13_2__span-1-node-12.md) says
      “von Schriften”. A separate act in the same Gazette issue of 1 April 2021
      ([Articles 15 and 18, BGBl. 2021 I, pp. 473–474](https://media.offenegesetze.de/bgbl1/2021/bgbl1_2021_13_original.pdf#page=73))
      substituted “eines Inhalts” on 2 April, before the 3 April commencement. Article 15 no. 1(b)
      made the same change to the [§ 241(4) instruction](../data/amendment_trees/stgb/2021_13_2__span-1-node-27.md).
    - **S479 · § 52(22b) EStG.** [The 2019 instruction](../data/amendment_trees/estg/2019_48_1__span-5-node-5.md)
      refers to “§§ 51, 51a” in sentence 2. [Article 39, BGBl. 2020 I, p. 3133](https://media.offenegesetze.de/bgbl1/2020/bgbl1_2020_65.pdf#page=39)
      added “des Bewertungsgesetzes” to that reference on 29 December 2020 ([Article 50(1)](https://www.buzer.de/50_JStG_2020.htm)),
      before the provision took effect on 1 January 2025.
  - Snapshots: `data/snapshots/hgb/2019-07-18.xml` is a re-serialised copy of the archived file; it raises the count
    of observed changes without a linked unit (471 of 5,639 instead of 419 of 5,587 with the archived file).
  - The portal is not an official source; its text can itself deviate from the Gazette.

## Collection process

- **Gazette.** Amending acts of the Federal Law Gazette, Part I, February 2017 to December 2025 (184 distinct Gazette
  documents, or 209 document–statute pairs across the four statutes; the 1,862 linked units come from 130 documents
  promulgated from 6 Dec 2018 to 22 Jul 2025), obtained as PDF (for issues up to 2022 the archive of the paper Gazette,
  since 2023 the electronic Gazette at https://www.recht.bund.de/).
- **Portal snapshots.** XML downloads of LotI as archived by the repository QuantLaw/gesetze-im-internet
  (https://github.com/QuantLaw/gesetze-im-internet, data branch). Its crawl log records roughly weekly checks from
  10 Jun 2019 until 29 Apr 2020 (46 checks) and usually daily checks from 3 May 2020 to 23 Jul 2025 (with 13 gaps
  longer than a day); every XML file carries the portal's build stamp. Its licence notice is in
  `analysis/timing/inputs/quantlaw/`.
- **Selection.** 2,515 units were reviewed across the acts amending the four statutes in the period, of which 1,862
  (74.0%) were linked to a statute window and 653 were unlinked: 536 took effect before the first snapshot, 85 took
  effect after the last snapshot, eight BGB units changed only the table of contents, five spanned two statute windows,
  one had no effective date, and 18 remaining units were examined individually (eight online on time whose observed
  changes had been linked to other units, nine needing no change on LotI during the observed period, and one whose unit
  text was missing).

## Preprocessing

- XML snapshots are parsed into a canonical tree of statute positions (paragraph, Absatz, Nummer, Buchstabe, ...);
  target keys name such positions. The diff of two snapshots gives the observed changes of a window.
- The scorer compares each unit's attributed targets, change kinds and normalized own text with the later snapshot.
  A heading change counts as a direct modification. The own-text comparison excludes the heading and child nodes.

## Uses

- Intended: research on the timeliness of consolidated law and on automatic consolidation; evaluation of systems
  that apply amendment instructions.
- Not intended: legal advice or any use as an authoritative text. Outputs of systems evaluated on this data are drafts
  that need checking against the Gazette.

## Distribution and licence

- Software: Apache License 2.0 (`LICENSE`).
- Annotations, manifests and selection: CC BY 4.0 (`DATA_LICENSE.md`).
- Per-unit result tables of every reported run (`results/`): CC BY 4.0 (`DATA_LICENSE.md`).
- Official legal text (snapshots, instruction texts): not relicensed; reused under § 5(1) UrhG and the portal's reuse
  statement (`THIRD_PARTY_NOTICES.md`).

## Maintenance

- Updates or errata: released as tagged versions with a changelog.
