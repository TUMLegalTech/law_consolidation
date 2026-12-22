# Third-party and source notices

## German federal legal text

The XML snapshots contain German-language federal legal norms obtained from
the Federal Ministry of Justice and Federal Office of Justice service
*Gesetze im Internet* (Laws on the Internet, LotI):

- https://www.gesetze-im-internet.de/
- https://www.gesetze-im-internet.de/hinweise.html

The service states that German-language legal norms in all offered formats are
available for free use and reuse. Its download guidance identifies XML as the
format intended for automated processing and publishes the DTD referenced by
the bundled XML files. That express reuse statement is the release basis for
the supplied XML format, including its documentary metadata. The snapshots
retain the service's metadata and DTD reference. Dated historical XML snapshots
and the archive check log (`analysis/timing/inputs/quantlaw/`) were obtained
from the public archive `QuantLaw/gesetze-im-internet` (see attribution and
upstream notice files in `analysis/timing/inputs/quantlaw/`).

German Copyright Act (UrhG) section 5(1) states that laws, ordinances, official
decrees and notices, decisions, and officially authored headnotes do not enjoy
copyright protection:

- https://www.gesetze-im-internet.de/urhg/__5.html

The Markdown files under `data/amendment_trees/` contain verbatim passages,
sometimes extensive, and structural/line references derived from German
federal amendment acts published in the *Bundesgesetzblatt* (Federal Law
Gazette). `data/application.json` also embeds Gazette-derived source context in
`parent_context_text` and short source fragments in `path_signals[].raw_text`.
The full reviewed corpus (`results/timing/extracted_units.csv`) spans Gazette
documents published from February 2017 through December 2025; the 1,862 linked
units bundled in `data/amendment_trees/` and `data/application.json` come from
130 documents promulgated from December 2018 through July 2025 and are retained
as inputs needed to reproduce amendment application.

For issues through 2022, the federal service points to the freely accessible
archive of digital copies of the paper-only Gazette. Since 1 January 2023, the
federal promulgation platform supplies the official electronic Gazette:

- https://www.bgbl.de/xaver/bgbl/start.xav
- https://www.recht.bund.de/

For these Gazette-derived fields, the release relies on the status of laws and
ordinances under UrhG section 5(1). It does not apply CC BY 4.0 to, claim
ownership of, or purport to relicense that official text. The CC BY 4.0 grant
in `DATA_LICENSE.md` applies field-by-field only to the authors' original
selection, structuring, manifests, and annotations—not wholesale to every byte
of a JSON or Markdown file that also embeds official text.

This notice is deliberately limited to the German-language legal text bundled
here. It does not cover translations, website design, seals, private standards,
or third-party material merely referenced by a law. Reusers should retain this
provenance and reassess the rights position if they add or substitute source
material. Markdown image references inherited from source conversion are inert;
no referenced page images, seals, or translations are bundled. This notice
records the release basis; it is not legal advice.

## Models and inference services

All LLM runs reported in the paper were executed on self-hosted instances using
vLLM (Apache License 2.0) with open-weight models downloaded from Hugging Face
(no model weights are bundled in this repository):

- `Qwen/Qwen3.6-35B-A3B-FP8` (Apache License 2.0): https://huggingface.co/Qwen/Qwen3.6-35B-A3B-FP8
- `google/gemma-4-26B-A4B-it` (Gemma Terms of Use): https://huggingface.co/google/gemma-4-26B-A4B-it
- `vLLM` (Apache License 2.0): https://github.com/vllm-project/vllm

For users without local GPUs, `configs/reviewer.toml` and `configs/deepinfra.yaml`
provide an optional hosted API route via DeepInfra (`Qwen/Qwen3.6-35B-A3B`),
governed by the user's own provider account and DeepInfra's terms:

- https://huggingface.co/Qwen/Qwen3.6-35B-A3B
- https://deepinfra.com/Qwen/Qwen3.6-35B-A3B
- https://deepinfra.com/terms
