"""Numbers of the double-annotation study (Sections 3.2 and 5.4, Table 5, Appendix C).

Inputs: ``results/annotation/paired_ratings.csv`` (900 cases across Tasks 1--3, 1,800
individual ratings forming 900 pairs), ``results/annotation/cases.csv`` (case-to-unit
crosswalk), ``results/timing/extracted_units.csv`` and ``results/units/qwen_seed0.csv``.
Computes pre-adjudication raw agreement, unweighted Cohen's kappa, and stratum
breakdowns in ``reference/paper_numbers.json``.
"""

from __future__ import annotations

from collections import Counter

from analysis.common import files
from analysis.paper import runs as r


def _kappa(pairs: list[tuple[str, str]]) -> tuple[int, int, float | None]:
    n = len(pairs)
    agree = sum(a == b for a, b in pairs)
    ca = Counter(a for a, _ in pairs)
    cb = Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if abs(1.0 - pe) < 1e-12:
        return n, agree, None
    po = agree / n
    return n, agree, (po - pe) / (1.0 - pe)


def _fmt_table5(pairs: list[tuple[str, str]]) -> str:
    n, agree, k = _kappa(pairs)
    pct = f"{100 * agree / n:.1f}" if agree < n else "100"
    k_str = "--" if k is None else f"{k:.3f}"
    return f"n={n}, agree={agree} ({pct}%), kappa={k_str}"


def _parse_kv(field: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in field.split(";"):
        if "=" in item:
            k, v = item.split("=", 1)
            out[k] = v
    return out


def numbers() -> dict[str, dict[str, str]]:
    rows = files.read_csv(r.RESULTS / "annotation" / "paired_ratings.csv")
    cases = {
        (row["task"], row["case_id"]): row
        for row in files.read_csv(r.RESULTS / "annotation" / "cases.csv")
    }
    extracted = {
        (row["law"], row["document_id"], row["unit_id"]): row
        for row in files.read_csv(r.RESULTS / "timing" / "extracted_units.csv")
    }
    qwen_main = {
        (row["law"], row["document_id"], row["unit_id"]): row
        for row in files.read_csv(r.RESULTS / "units" / "qwen_seed0.csv")
    }
    if len(cases) != len(rows):
        raise ValueError("cases.csv must have one row per case in paired_ratings.csv")

    t1 = [x for x in rows if x["task"] == "task1_text_and_dates"]
    t2 = [x for x in rows if x["task"] == "task2_links"]
    t3 = [x for x in rows if x["task"] == "task3_legal_assessment"]

    reclass: dict[str, str] = {}
    for row in t3:
        c_row = cases[(row["task"], row["case_id"])]
        unit_key = (c_row["law"], c_row["document_id"], c_row["unit_id"])
        jc = qwen_main[unit_key]["joint_class"]
        expected_subtype = (
            "exact_match" if jc == "match_all_three" else f"mismatch:{jc}"
        )
        if c_row["subtype"] != expected_subtype or row["stratum"] != expected_subtype:
            raise ValueError(
                f"Task 3 class mismatch against qwen_seed0.csv for {row['case_id']}"
            )
        reclass[row["case_id"]] = jc

    def src(row: dict[str, str], who: str) -> str:
        return row[f"{who}_primary"].split("|")[0]

    def pipe_ok(row: dict[str, str], who: str) -> bool:
        return src(row, who) in ("both", "pipeline")

    def loti_ok(row: dict[str, str], who: str) -> bool:
        return src(row, who) in ("both", "loti")

    def err_cls(row: dict[str, str], who: str, which: str) -> str:
        return _parse_kv(row[f"{who}_secondary"]).get(which, "")

    def xref_flag(row: dict[str, str], who: str, which: str) -> int:
        return int(_parse_kv(row[f"{who}_extra"]).get(f"{which}_xref", "0"))

    def msk(row: dict[str, str], who: str) -> str:
        return row[f"{who}_primary"].split("masked=")[1]

    t3_exact = [x for x in t3 if reclass[x["case_id"]] == "match_all_three"]
    t3_mism = [x for x in t3 if reclass[x["case_id"]] != "match_all_three"]
    t3_ident = [x for x in t3_mism if x["display_flag"] == "identical_display"]
    t3_diff = [x for x in t3_mism if x["display_flag"] == "differing_display"]

    table5 = {
        "1. Unit text": _fmt_table5(
            [(x["rater1_primary"], x["rater2_primary"]) for x in t1]
        ),
        "1. Effective date": _fmt_table5(
            [(x["rater1_secondary"], x["rater2_secondary"]) for x in t1]
        ),
        "2. Target node": _fmt_table5(
            [(x["rater1_primary"], x["rater2_primary"]) for x in t2]
        ),
        "2. LotI change correct": _fmt_table5(
            [
                (x["rater1_secondary"], x["rater2_secondary"])
                for x in t2
                if x["rater1_primary"] == "yes" and x["rater2_primary"] == "yes"
            ]
        ),
        "3. Correct-text verdict (by source)": _fmt_table5(
            [(src(x, "rater1"), src(x, "rater2")) for x in t3]
        ),
        "3. Correct-text verdict (masked A/B)": _fmt_table5(
            [(msk(x, "rater1"), msk(x, "rater2")) for x in t3]
        ),
        "3. Pipeline mismatches (by source)": _fmt_table5(
            [(src(x, "rater1"), src(x, "rater2")) for x in t3_mism]
        ),
        "3. Pipeline mismatches (masked A/B)": _fmt_table5(
            [(msk(x, "rater1"), msk(x, "rater2")) for x in t3_mism]
        ),
        "3. Differing wording (by source)": _fmt_table5(
            [(src(x, "rater1"), src(x, "rater2")) for x in t3_diff]
        ),
        "3. Differing wording (masked A/B)": _fmt_table5(
            [(msk(x, "rater1"), msk(x, "rater2")) for x in t3_diff]
        ),
    }

    # Appendix C: Task 1 details
    t1_cases = [cases[(x["task"], x["case_id"])] for x in t1]
    for item in t1_cases:
        unit_key = (item["law"], item["document_id"], item["unit_id"])
        if extracted[unit_key]["in_cohort"] != item["in_cohort"]:
            raise ValueError(f"cohort mismatch in cases.csv for {item['case_id']}")
    t1_unlinked = sum(item["in_cohort"] == "0" for item in t1_cases)

    t1_corr = [x for x in t1 if x["stratum"] == "correct"]
    t1_both_fields = sum(
        x["rater1_primary"] == "yes"
        and x["rater2_primary"] == "yes"
        and x["rater1_secondary"] == "yes"
        and x["rater2_secondary"] == "yes"
        for x in t1_corr
    )

    def _error_stratum_summary(stratum_name: str) -> str:
        sub = [x for x in t1 if x["stratum"] == stratum_name]
        dates = [x for x in sub if x["key_secondary"] == "no"]
        texts = [x for x in sub if x["key_primary"] == "no"]
        d_rej = sum(
            x["rater1_secondary"] == "no" and x["rater2_secondary"] == "no"
            for x in dates
        )
        t_rej = sum(
            x["rater1_primary"] == "no" and x["rater2_primary"] == "no" for x in texts
        )
        return (
            f"{d_rej + t_rej}/{len(sub)} "
            f"({d_rej}/{len(dates)} dates, {t_rej}/{len(texts)} texts)"
        )

    def both_either(rows_sub: list[dict[str, str]], col: str, val: str) -> str:
        c1 = f"rater1_{col}"
        c2 = f"rater2_{col}"
        b = sum(x[c1] == val and x[c2] == val for x in rows_sub)
        e = sum(x[c1] == val or x[c2] == val for x in rows_sub)
        return f"{b} / {e}"

    app_c: dict[str, str] = {
        "Task 1: unlinked units": str(t1_unlinked),
        "Task 1: retroactive units": str(
            sum("retroactive" in x["display_flag"] for x in t1)
        ),
        "Task 1: reviewed-correct dates endorsed (both / at least one)": (
            both_either(t1_corr, "secondary", "yes")
        ),
        "Task 1: reviewed-correct wordings endorsed (both / at least one)": (
            both_either(t1_corr, "primary", "yes")
        ),
        "Task 1: dataset items confirmed on both fields": (
            f"{t1_both_fields}/{len(t1_corr)}"
        ),
        "Task 1: incorrect pre-correction LLM outputs rejected (both)": (
            _error_stratum_summary("real")
        ),
        "Task 1: purposeful errors rejected (both)": (
            _error_stratum_summary("synthetic")
        ),
    }

    # Appendix C: Task 2 details
    t2_pos = [x for x in t2 if x["stratum"] == "positive"]
    t2_neg = [x for x in t2 if x["stratum"] == "negative"]
    t2_aud = [x for x in t2 if x["stratum"].startswith("audit:")]
    aud_both = sum(
        x["rater1_primary"] == x["key_primary"] == x["rater2_primary"] for x in t2_aud
    )
    aud_either = sum(
        x["rater1_primary"] == x["key_primary"]
        or x["rater2_primary"] == x["key_primary"]
        for x in t2_aud
    )

    def _t2_subtype_match(subtype: str) -> str:
        sub = [
            x
            for x in t2_aud
            if cases[(x["task"], x["case_id"])]["subtype"] == subtype
        ]
        matched = sum(
            x["rater1_primary"] == x["key_primary"] == x["rater2_primary"] for x in sub
        )
        return f"{matched}/{len(sub)}"

    app_c["Task 2: reviewed-correct links confirmed (both / at least one)"] = (
        both_either(t2_pos, "primary", "yes")
    )
    app_c["Task 2: deliberate non-links rejected (both / at least one)"] = both_either(
        t2_neg, "primary", "no"
    )
    app_c["Task 2: target-error cases matching key (both / at least one)"] = (
        f"{aud_both} / {aud_either}"
    )
    app_c["Task 2: target-error breakdown (extra / missed / erroneous reviewed)"] = (
        f"{_t2_subtype_match('pipeline_extra_target')} extra, "
        f"{_t2_subtype_match('pipeline_missed_target')} missed, "
        f"{_t2_subtype_match('erroneous_reviewed_target')} erroneous reviewed"
    )

    # Section 5.4 and Appendix C: Task 3 details
    ex_both = sum(pipe_ok(x, "rater1") and pipe_ok(x, "rater2") for x in t3_exact)
    id_both = sum(pipe_ok(x, "rater1") and pipe_ok(x, "rater2") for x in t3_ident)
    app_c["Task 3: exact matches accepted by both"] = f"{ex_both}/{len(t3_exact)}"
    app_c["Task 3: identical-display mismatches accepted by both"] = (
        f"{id_both}/{len(t3_ident)}"
    )
    r1_acc_mism = sum(pipe_ok(x, "rater1") for x in t3_mism)
    r2_acc_mism = sum(pipe_ok(x, "rater2") for x in t3_mism)
    both_acc_mism = sum(pipe_ok(x, "rater1") and pipe_ok(x, "rater2") for x in t3_mism)
    either_acc_mism = sum(pipe_ok(x, "rater1") or pipe_ok(x, "rater2") for x in t3_mism)
    app_c["Task 3: individual pipeline acceptances among 104 mismatches"] = (
        f"{min(r1_acc_mism, r2_acc_mism)} and {max(r1_acc_mism, r2_acc_mism)}"
    )
    app_c[
        f"Task 3: pipeline accepted among {len(t3_mism)} mismatches "
        "(both -- at least one)"
    ] = f"{both_acc_mism}--{either_acc_mism}/{len(t3_mism)}"

    agreed_diff = Counter(
        src(x, "rater1") for x in t3_diff if src(x, "rater1") == src(x, "rater2")
    )
    app_c["Task 3: agreed verdicts on 98 differing-wording mismatches"] = (
        f"{agreed_diff['both']} both, {agreed_diff['loti']} LotI only, "
        f"{agreed_diff['pipeline']} pipeline only ({sum(agreed_diff.values())} agreed)"
    )

    jr_pipe = [
        x for x in t3_mism if not pipe_ok(x, "rater1") and not pipe_ok(x, "rater2")
    ]
    jr_loti = [
        x for x in t3_mism if not loti_ok(x, "rater1") and not loti_ok(x, "rater2")
    ]
    jr_loti_subst = sum(
        err_cls(x, "rater1", "loti") == "substantive" == err_cls(x, "rater2", "loti")
        for x in jr_loti
    )
    jr_loti_split = sum(
        err_cls(x, "rater1", "loti") != err_cls(x, "rater2", "loti") for x in jr_loti
    )
    app_c["Task 3: jointly rejected LotI passages"] = (
        f"{len(jr_loti)} ({jr_loti_subst} both substantive, {jr_loti_split} split)"
    )
    app_c["Task 3: jointly rejected pipeline passages, error-class agreement"] = (
        _fmt_table5(
            [
                (err_cls(x, "rater1", "pipeline"), err_cls(x, "rater2", "pipeline"))
                for x in jr_pipe
            ]
        )
    )
    jr_pipe_subst = sum(
        err_cls(x, "rater1", "pipeline")
        == "substantive"
        == err_cls(x, "rater2", "pipeline")
        for x in jr_pipe
    )
    jr_pipe_nons = sum(
        err_cls(x, "rater1", "pipeline")
        == "non_substantive"
        == err_cls(x, "rater2", "pipeline")
        for x in jr_pipe
    )
    jr_pipe_split = len(jr_pipe) - jr_pipe_subst - jr_pipe_nons
    jr_split_key = (
        "Task 3: jointly rejected pipeline passages "
        "(substantive / non-substantive / split)"
    )
    app_c[jr_split_key] = f"{jr_pipe_subst} / {jr_pipe_nons} / {jr_pipe_split}"

    both_subst = sum(
        err_cls(x, "rater1", "pipeline")
        == "substantive"
        == err_cls(x, "rater2", "pipeline")
        for x in t3_mism
    )
    either_subst = sum(
        err_cls(x, "rater1", "pipeline") == "substantive"
        or err_cls(x, "rater2", "pipeline") == "substantive"
        for x in t3_mism
    )
    subst_key = (
        f"Task 3: substantive pipeline errors among {len(t3_mism)} mismatches "
        "(both -- at least one)"
    )
    app_c[subst_key] = f"{both_subst}--{either_subst}/{len(t3_mism)}"
    splits = [x for x in t3 if src(x, "rater1") != src(x, "rater2")]
    nons_splits = [
        x
        for x in splits
        if {
            err_cls(x, who, "pipeline")
            for who in ("rater1", "rater2")
            if not pipe_ok(x, who)
        }
        == {"non_substantive"}
    ]
    repealed_nons_splits = sum(
        reclass[x["case_id"]] == "kind_mismatch" for x in nons_splits
    )
    app_c[
        "Task 3: verdict splits where rejecting rater classed pipeline non-substantive"
    ] = (
        f"{len(nons_splits)}/{len(splits)} "
        f"({repealed_nons_splits} repealed-node kind mismatches)"
    )

    xref_pairs: list[tuple[str, str]] = [
        (
            str(xref_flag(x, "rater1", "pipeline")),
            str(xref_flag(x, "rater2", "pipeline")),
        )
        for x in jr_pipe
    ] + [
        (str(xref_flag(x, "rater1", "loti")), str(xref_flag(x, "rater2", "loti")))
        for x in jr_loti
    ]
    xref_both_pipe = sum(
        xref_flag(x, "rater1", "pipeline") == 1 == xref_flag(x, "rater2", "pipeline")
        for x in jr_pipe
    )
    xref_both_loti = sum(
        xref_flag(x, "rater1", "loti") == 1 == xref_flag(x, "rater2", "loti")
        for x in jr_loti
    )
    xref_either = sum(a == "1" or b == "1" for a, b in xref_pairs)
    app_c["Task 3: cross-reference agreement across 64 jointly rejected passages"] = (
        f"{_fmt_table5(xref_pairs)}; "
        f"both={xref_both_pipe + xref_both_loti} "
        f"({xref_both_pipe} pipeline, {xref_both_loti} LotI), "
        f"at least one={xref_either}"
    )

    return {
        "Table 5": table5,
        "Sections 3.2 and 5.4, and Appendix C": app_c,
    }
