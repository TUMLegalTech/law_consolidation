"""Numbers of Sections 3.2, 4 and 5.1, Figures 4 and 5, Table 2, and Appendix A.

The input is the per-unit timing table that ``analysis/timing/unit_timing.py`` derives
from the archive's log of checks, the build stamps of the archived files and the
reviewed effective dates including the verified Gazette commencement corrections
(``results/timing/unit_timing.csv``), together with ``analysis/timing/inputs/`` and
``data/evaluation.json``.

A unit is *late* if the archive still found the old text on a day after the effective
date, *on time* if the file with the change was built on or before the effective date,
and *undetermined* otherwise. Units that took effect before their act was published are
left out. Days are calendar days in Germany.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from statistics import median
from zoneinfo import ZoneInfo

from analysis.common import files
from analysis.paper import runs as r

BERLIN = ZoneInfo("Europe/Berlin")
EFFECTIVE = "effective_date_corrected37"
LAWS = ("bgb", "stgb", "estg", "hgb")
CUTOFF = date(2025, 7, 23)
WEEKLY_END = date(2020, 4, 29)
DAILY_START = date(2020, 5, 3)


def _utc(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def classify(row: dict[str, str]) -> str | None:
    """``on time``, ``late`` or ``undetermined``; None for a retroactive unit."""
    effective = date.fromisoformat(row[EFFECTIVE])
    if effective < date.fromisoformat(row["promulgation_date"]):
        return None
    built = datetime.fromisoformat(row["first_build_stamp"]).date()
    if built <= effective:
        return "on time"
    old_text = _utc(row["last_check_before_retrieval_utc"]).astimezone(BERLIN).date()
    return "late" if old_text > effective else "undetermined"


def _saved_date(row: dict[str, str]) -> date:
    return _utc(row["retrieval_check_utc"]).astimezone(BERLIN).date()


def _check_dates_from_log() -> list[date]:
    log_path = r.ROOT / "analysis" / "timing" / "inputs" / "quantlaw" / "log.md"
    dates = [
        datetime.fromisoformat(line[2:].strip()).date()
        for line in log_path.read_text(encoding="utf-8").splitlines()
        if line.startswith("- 20")
    ]
    return [day for day in dates if day <= CUTOFF]


def numbers() -> dict[str, dict[str, str]]:
    rows = files.read_csv(r.RESULTS / "timing" / "unit_timing.csv")
    status = [(row, classify(row)) for row in rows]
    counted = [(row, kind) for row, kind in status if kind]
    out: dict[str, str] = {
        "units": str(len(rows)),
        "units that took effect before publication": str(len(rows) - len(counted)),
        "units compared": str(len(counted)),
    }
    for law in (*LAWS, "all"):
        mine = [kind for row, kind in counted if law in ("all", row["law"])]
        for kind in ("on time", "late", "undetermined"):
            number = mine.count(kind)
            out[f"{law}: {kind}"] = f"{number} ({100 * number / len(mine):.1f}%)"
    late = sum(kind == "late" for _, kind in counted)
    unknown = sum(kind == "undetermined" for _, kind in counted)
    out["share if all undetermined units were late"] = (
        f"{100 * (late + unknown) / len(counted):.1f}%"
    )
    other = [kind for row, kind in counted if row["law"] != "estg"]
    out["late share outside the Income Tax Act"] = (
        f"{100 * other.count('late') / len(other):.1f}%"
    )
    out.update(_delays([row for row, kind in counted if kind == "late"]))
    out.update(_dense(counted))

    undetermined_rows = [row for row, kind in counted if kind == "undetermined"]
    undet_weekly = sum(
        _utc(row["last_check_before_retrieval_utc"]).astimezone(BERLIN).date()
        <= WEEKLY_END
        for row in undetermined_rows
    )
    undet_oct2024 = sum(
        row[EFFECTIVE].startswith("2024-10-")
        and _utc(row["last_check_before_retrieval_utc"]).astimezone(BERLIN).date()
        > WEEKLY_END
        for row in undetermined_rows
    )
    if undet_weekly + undet_oct2024 != len(undetermined_rows):
        raise ValueError("undetermined units do not partition into weekly + Oct 2024")
    out["undetermined, during weekly checks through 2020-04-29"] = str(undet_weekly)
    out["undetermined, in October 2024 three-day check gap"] = str(undet_oct2024)

    earlier_ontime = [
        (
            date.fromisoformat(row[EFFECTIVE])
            - datetime.fromisoformat(row["first_build_stamp"]).date()
        ).days
        for row, kind in counted
        if kind == "on time"
        and (
            date.fromisoformat(row[EFFECTIVE])
            - datetime.fromisoformat(row["first_build_stamp"]).date()
        )
        > timedelta(days=1)
    ]
    out["on time, file built on the day before the effective day"] = str(
        sum(
            kind == "on time"
            and date.fromisoformat(row[EFFECTIVE])
            - datetime.fromisoformat(row["first_build_stamp"]).date()
            == timedelta(days=1)
            for row, kind in counted
        )
    )
    out["on time, file built on the effective day"] = str(
        sum(
            kind == "on time" and row["first_build_date"] == row[EFFECTIVE]
            for row, kind in counted
        )
    )
    out["on time, file built earlier than the day before"] = (
        f"{len(earlier_ontime)} ({', '.join(str(d) for d in earlier_ontime)} "
        "days earlier)"
    )
    saved_after_ontime = [
        row
        for row, kind in counted
        if kind == "on time" and _saved_date(row) > date.fromisoformat(row[EFFECTIVE])
    ]
    out["on time, snapshot first saved after the effective date"] = str(
        len(saved_after_ontime)
    )
    out["on time, saved after effective date, built on effective date"] = str(
        sum(row["first_build_date"] == row[EFFECTIVE] for row in saved_after_ontime)
    )
    out["on time, saved after effective date, built day before"] = str(
        sum(
            date.fromisoformat(row[EFFECTIVE])
            - datetime.fromisoformat(row["first_build_stamp"]).date()
            == timedelta(days=1)
            for row in saved_after_ontime
        )
    )
    saved_late_upper = sum(
        _saved_date(row) > date.fromisoformat(row[EFFECTIVE]) for row, _ in counted
    )
    out["saved-date late share upper bound"] = (
        f"{100 * saved_late_upper / len(counted):.1f}%"
    )

    check_dates = _check_dates_from_log()
    weekly_checks = [day for day in check_dates if day <= WEEKLY_END]
    first_daily = min(day for day in check_dates if day > WEEKLY_END)
    daily_gaps = [
        (check_dates[i] - check_dates[i - 1]).days
        for i in range(1, len(check_dates))
        if check_dates[i - 1] >= DAILY_START
        and (check_dates[i] - check_dates[i - 1]).days > 1
    ]
    gaps_2020_all = [
        i
        for i in range(1, len(check_dates))
        if check_dates[i].year == 2020
        and (check_dates[i] - check_dates[i - 1]).days > 1
    ]
    gaps_2020_weekly = [i for i in gaps_2020_all if check_dates[i] <= DAILY_START]
    out["checks during weekly period (2019-06-10 to 2020-04-29)"] = str(
        len(weekly_checks)
    )
    out["daily checks start date"] = first_daily.isoformat()
    out["check gaps > 1 day during daily period (2020-05-03 to 2025-07-23)"] = str(
        len(daily_gaps)
    )
    out["2020 check gaps > 1 day before daily period"] = (
        f"{len(gaps_2020_weekly)} of {len(gaps_2020_all)}"
    )

    units = files.read_csv(r.RESULTS / "timing" / "extracted_units.csv")
    evaluation = files.read_json(r.ROOT / "data" / "evaluation.json")
    builds = files.read_csv(
        r.ROOT / "analysis" / "timing" / "inputs" / "archive_builds.csv"
    )
    builds_by_law: dict[str, list[str]] = {law: [] for law in LAWS}
    for build in builds:
        builds_by_law[build["law"]].append(
            build["archive_file"].removesuffix(".xml")
        )
    skipped_snapshots = 0
    windows_with_skipped = 0
    win_counts_by_law = {law: 0 for law in LAWS}
    win_sizes: list[int] = []
    for window in evaluation["windows"]:
        w_law = window["law"].lower()
        win_counts_by_law[w_law] += 1
        win_sizes.append(len(window["source_units"]))
        between = [
            snap
            for snap in builds_by_law[w_law]
            if window["from_date"] < snap < window["to_date"]
        ]
        skipped_snapshots += len(between)
        windows_with_skipped += bool(between)

    linked_rows = [row for row in units if row["in_cohort"] == "1"]
    unlinked_rows = [row for row in units if row["in_cohort"] == "0"]
    toc_only = [row for row in unlinked_rows if row["table_of_contents_only"] == "1"]
    two_win = [
        row
        for row in unlinked_rows
        if row["table_of_contents_only"] != "1" and row["windows_assigned"] == "2"
    ]
    rest_unlinked = [
        row
        for row in unlinked_rows
        if row["table_of_contents_only"] != "1" and row["windows_assigned"] != "2"
    ]
    before_first = [
        row for row in rest_unlinked if row["status"] == "before_first_diff"
    ]
    after_last = [
        row for row in rest_unlinked if row["effective_after_last_snapshot"] == "1"
    ]
    no_date = [
        row
        for row in rest_unlinked
        if row["status"] == "after_last_diff"
        and row["effective_after_last_snapshot"] == ""
    ]
    remaining = [
        row
        for row in rest_unlinked
        if row["status"] == "no_assignment_possible"
        or (
            row["status"] == "after_last_diff"
            and row["effective_after_last_snapshot"] == "0"
        )
    ]
    doc_statute_pairs = sum(
        len({row["document_id"] for row in units if row["law"] == law})
        for law in LAWS
    )
    section4: dict[str, str] = {
        "Federal Law Gazette documents": str(
            len({row["document_id"] for row in units})
        ),
        "document-statute pairs": str(doc_statute_pairs),
        "linked Federal Law Gazette documents": str(
            len({row["document_id"] for row in linked_rows})
        ),
        "statute windows": str(len(evaluation["windows"])),
        "statute window size range": f"{min(win_sizes)} to {max(win_sizes)}",
        "skipped intermediate snapshots across windows": (
            f"{skipped_snapshots} across {windows_with_skipped}"
        ),
        "reviewed units": str(len(units)),
        "linked": str(len(linked_rows)),
        "linked share": f"{100 * len(linked_rows) / len(units):.1f}%",
        "unlinked": str(len(unlinked_rows)),
        "unlinked, before the first snapshot": str(len(before_first)),
        "unlinked, take effect after the last snapshot": str(len(after_last)),
        "unlinked, changed only the Civil Code table of contents": str(len(toc_only)),
        "unlinked, spanned two statute windows": str(len(two_win)),
        "unlinked, no effective date": str(len(no_date)),
        "unlinked, remaining examined": str(len(remaining)),
    }
    for law in LAWS:
        law_units = [row for row in units if row["law"] == law]
        section4[f"{law}: documents"] = str(
            len({row["document_id"] for row in law_units})
        )
        section4[f"{law}: statute windows"] = str(win_counts_by_law[law])
        section4[f"{law}: reviewed units"] = str(len(law_units))
        section4[f"{law}: linked units"] = str(
            sum(row["law"] == law for row in linked_rows)
        )

    checks_csv = {
        int(row["year"]): row
        for row in files.read_csv(r.RESULTS / "timing" / "checks_per_year.csv")
    }
    table2: dict[str, str] = {}
    for year in range(2019, 2026):
        year_days = [day for day in check_dates if day.year == year]
        intervals = [
            (check_dates[i] - check_dates[i - 1]).days
            for i in range(1, len(check_dates))
            if check_dates[i].year == year
        ]
        gaps = [gap for gap in intervals if gap > 1]
        med_str = f"{median(intervals):g}"
        max_str = str(max(gaps)) if gaps else "-"
        csv_row = checks_csv[year]
        if (
            int(csv_row["checks"]) != len(year_days)
            or f"{float(csv_row['median_days_between_checks']):g}" != med_str
            or int(csv_row["gaps_of_more_than_one_day"]) != len(gaps)
            or (csv_row["longest_gap_days_between_checks"] or "-") != max_str
        ):
            raise ValueError(f"checks_per_year.csv row for {year} differs from log.md")
        table2[f"{year}: checks, median gap, gaps > 1 day, longest gap"] = (
            f"{len(year_days)}, {med_str}, {len(gaps)}, {max_str}"
        )

    total_saves = 0
    for law in LAWS:
        save_dates = sorted(
            _utc(b["commit_time_utc"]).astimezone(BERLIN).date()
            for b in builds
            if b["law"] == law
        )
        in_period = [d for d in save_dates if d <= CUTOFF]
        total_saves += len(in_period)
        intervals = sorted(
            (in_period[i + 1] - in_period[i]).days for i in range(len(in_period) - 1)
        )
        p25 = intervals[int(0.25 * (len(intervals) - 1))]
        p90 = intervals[int(0.90 * (len(intervals) - 1))]
        table2[f"{law}: saves, p25, median, p90, longest interval"] = (
            f"{len(in_period)}, {p25}, {median(intervals):g}, {p90}, {intervals[-1]}"
        )
    table2["saves across all four statutes"] = str(total_saves)
    return {
        "Section 4 and Figure 4": section4,
        "Section 5.1, Figure 5 and Appendix A": out,
        "Table 2": table2,
    }


def _delays(late: list[dict[str, str]]) -> dict[str, str]:
    shortest, longest, saved_longest = [], [], []
    for row in late:
        effective = date.fromisoformat(row[EFFECTIVE])
        built = datetime.fromisoformat(row["first_build_stamp"]).date()
        check = _utc(row["last_check_before_retrieval_utc"]).astimezone(BERLIN).date()
        saved = _saved_date(row)
        shortest.append((check - effective).days)
        longest.append((built - effective).days)
        saved_longest.append((saved - effective).days)
    return {
        "late units, median delay in days": (
            f"{median(shortest):g} to {median(longest):g}"
        ),
        "late units, saved-date median delay upper bound in days": (
            f"{median(saved_longest):g}"
        ),
    }


def _dense(counted: list[tuple[dict[str, str], str]]) -> dict[str, str]:
    """Units whose last check with the old text and first check with the new text are
    at most one day apart."""
    mine: list[tuple[str, str]] = []
    saved_late = 0
    for row, kind in counted:
        old = _utc(row["last_check_before_retrieval_utc"]).astimezone(BERLIN).date()
        new = _utc(row["retrieval_check_utc"]).astimezone(BERLIN).date()
        if (new - old).days <= 1:
            mine.append((row["law"], kind))
            if new > date.fromisoformat(row[EFFECTIVE]):
                saved_late += 1
    late = sum(kind == "late" for _, kind in mine)
    out = {
        "densely checked units": str(len(mine)),
        "densely checked units, late": f"{late} ({100 * late / len(mine):.1f}%)",
        "densely checked units, saved-date late upper bound": (
            f"{100 * saved_late / len(mine):.1f}%"
        ),
    }
    for law in LAWS:
        law_kinds = [kind for row_law, kind in mine if row_law == law]
        law_late = law_kinds.count("late")
        out[f"densely checked units ({law}), late"] = (
            f"{law_late}/{len(law_kinds)} ({100 * law_late / len(law_kinds):.1f}%)"
        )
    return out
