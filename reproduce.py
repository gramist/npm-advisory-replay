"""Recalculate the published contrasts from grouped counts, offline."""

import argparse
import csv
from collections import Counter
from datetime import date, timedelta
from fractions import Fraction as F
from itertools import permutations
from math import factorial, prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = {"sep2023": 195, "sep2024": 194, "sep2025": 193}
PANELS = (*SIZES, "pooled")
ENDS = ("2026-06-29", "2026-09-30")
SAMPLES = ("sep2025", "validation")
ENGINES = ("osv", "trivy")


def check(test, message):
    if not test:
        raise ValueError(message)


def read(stem, labels, size):
    """Read designated text columns and parse remaining nonempty cells as counts."""
    with (HERE / (stem + ".csv")).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    check(len(rows) == size, stem + " row count")
    for row in rows:
        for key, value in row.items():
            if key not in labels and value != "":
                check(value.isdigit(), stem + " invalid count in " + key)
                row[key] = int(value)
    return rows


def save(directory, stem, rows):
    if directory is None:
        return
    with (directory / (stem + ".csv")).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def pct(value):
    return f"{float(value * 100):.6f}"


def rate(n, d):
    return f"{n}/{d} ({100*n/d:.2f}%)"


def contrast(first, second):
    def shares(r):
        return F(r["H"], r["C"]), F(r["H"], r["MA"])

    early, late = shares(first), shares(second)
    return tuple(b - a for a, b in zip(early, late))


def reach(out):
    rows = read("reach", {"series", "panel", "start", "end"}, 260)
    intervals = {}
    rates = []
    for r in rows:
        key = (r["series"], r["panel"], r["end"])
        check(key not in intervals, "Repeated interval")
        intervals[key] = r
        c, a, ma, h = (r[k] for k in ("C", "A", "MA", "H"))
        check(h <= ma <= a <= c and ma > 0, "Inconsistent reach counts")
        start, end = (date.fromisoformat(r[k]) for k in ("start", "end"))
        days = (end - start).days
        if r["series"] == "rolling":
            check(days == 92 and (end + timedelta(days=1)).day == 1, "Rolling dates")
        elif r["series"] == "equal":
            check(days == 93, "Equal windows")
        else:
            check(r["series"] == "selected" and days > 0, "Selected dates")
        rates.append(dict(r, days=days, raw_pct=pct(F(h, c)),
                          active_named_pct=pct(F(ma, c)), conditional_pct=pct(F(h, ma))))
    save(out, "rates", rates)
    print("Reach by window [raw, conditional]")
    for series, panel in (("equal", "sep2025"), ("selected", "sep2025"),
                          ("selected", "validation")):
        pair = [intervals[series, panel, end] for end in ENDS]
        check(pair[0]["end"] == pair[1]["start"], "Split date")
        for r in pair:
            print(f"  {series} {panel} ({r['start']}, {r['end']}]  "
                  f"{rate(r['H'], r['C'])}, {rate(r['H'], r['MA'])}")
        delta = contrast(*pair)
        print("    Changes (pp)", *(pct(x) for x in delta))
    equal = [intervals["equal", "sep2025", end] for end in ENDS]
    check([(r["H"], r["C"], r["MA"]) for r in equal] ==
          [(239, 1199, 267), (239, 816, 297)], "Equal-window counts")
    check(all(equal[1][k] == intervals["selected", "sep2025", ENDS[1]][k]
              for k in ("start", "C", "A", "MA", "H")), "Shared late interval")
    print("Rolling pairs with raw increase and conditional decrease")
    pairs = []
    for panel in PANELS:
        windows = {end: r for (s, p, end), r in intervals.items()
                   if s == "rolling" and p == panel}
        check(len(windows) == 58, "Month-end count")
        group = []
        for end, b in sorted(windows.items()):
            a = windows.get(b["start"])
            if a is None:
                continue
            raw, cond = contrast(a, b)
            year = "2025" if panel == "pooled" else panel[-4:]
            post = int(a["start"] >= year + "-09-29")
            group.append(dict(panel=panel, start=a["start"], split=b["start"], end=end,
                              post_collection=post, raw_pp=pct(raw), conditional_pp=pct(cond),
                              raw_up_conditional_down=int(raw > 0 and cond < 0)))
        post = [r for r in group if r["post_collection"]]
        number = sum(r["raw_up_conditional_down"] for r in group)
        check(len(group) == 33 and number == (9 if panel == "sep2024" else 8),
              "Adjacent calendar comparison")
        print(f"  {panel} {number}/{len(group)}  after collection "
              f"{sum(r['raw_up_conditional_down'] for r in post)}/{len(post)}")
        pairs.extend(group)
    save(out, "adjacent", pairs)
    return {(p, e): r for (s, p, e), r in intervals.items()
            if s == "selected" and p in SAMPLES and e in ENDS}


def contributions(first, second):
    """Average each factor's marginal contribution over every substitution order."""
    result = [F(0)] * len(first)
    for order in permutations(range(len(first))):
        current = list(first)
        for i in order:
            before = prod(current)
            current[i] = second[i]
            result[i] += (prod(current) - before) / factorial(len(first))
    check(sum(result) == prod(second) - prod(first), "Factor accounting")
    return result


def factors(selected, out):
    results = []
    for panel in SAMPLES:
        rows = [selected[panel, end] for end in ENDS]
        triples = [(F(r["A"], r["C"]), F(r["MA"], r["A"]), F(r["H"], r["MA"]))
                   for r in rows]
        two = contributions(*[(a * b, c) for a, b, c in triples])
        three = contributions(*triples)
        check(sum(two) == sum(three) == contrast(*rows)[0], "Reach identity")
        results.append(dict(panel=panel, raw_pp=pct(sum(two)), active_named_pp=pct(two[0]),
                            matching_pp=pct(two[1]), retention_3_pp=pct(three[0]),
                            name_among_active_3_pp=pct(three[1]), matching_3_pp=pct(three[2])))
        print(f"  {panel} raw change {pct(sum(two))} pp  "
              f"active named {pct(two[0])}, matching {pct(two[1])}")
    save(out, "contributions", results)


def standardization(selected, out):
    rows = read("strata", {"panel", "mode"}, 206)
    results = []
    print("Common support, directly standardized matching")
    for panel in SAMPLES:
        for mode in ("single", "all_name_sets"):
            group = [r for r in rows if r["panel"] == panel and r["mode"] == mode]
            shared = [r for r in group if r["n1"] and r["n2"]]
            check(all(r["frequency"] and r["n1"] + r["n2"] and r["h1"] <= r["n1"]
                      and r["h2"] <= r["n2"] for r in group), "Invalid stratum")

            def totals(subset):
                return [sum(r[col] * r["frequency"] for r in subset)
                        for col in ("n1", "h1", "n2", "h2")]

            n1, h1, n2, h2 = totals(group)
            c1, m1, c2, m2 = totals(shared)
            count = sum(r["frequency"] for r in shared)
            if mode == "all_name_sets":
                observed = [selected[panel, e][k] for e in ENDS for k in ("MA", "H")]
                check([n1, h1, n2, h2] == observed, "All-target stratum totals")
            s1 = s2 = mix = full_mix = full_within = F(0)
            for r in shared:
                f = r["frequency"]
                q1, q2 = F(r["h1"], r["n1"]), F(r["h2"], r["n2"])
                w1, w2 = F(r["n1"], c1), F(r["n2"], c2)
                v1, v2 = F(r["n1"], n1), F(r["n2"], n2)
                s1 += f * (w1 + w2) * q1 / 2
                s2 += f * (w1 + w2) * q2 / 2
                mix += f * (w2 - w1) * (q1 + q2) / 2
                full_mix += f * (v2 - v1) * (q1 + q2) / 2
                full_within += f * (v1 + v2) * (q2 - q1) / 2
            exclusive = F(h2 - m2, n2) - F(h1 - m1, n1)
            delta = F(h2, n2) - F(h1, n1)
            check(delta == full_mix + full_within + exclusive, "Full decomposition")
            check(F(m2, c2) - F(m1, c1) == mix + s2 - s1, "Common decomposition")
            if (panel, mode) == ("sep2025", "single"):
                check((count, pct(s1), pct(s2)) == (46, "89.577290", "77.195544"),
                      "Common single-name estimates")
            results.append(dict(panel=panel, mode=mode, n1=n1, h1=h1, n2=n2, h2=h2,
                                shared_strata=count, shared_n1=c1, shared_h1=m1,
                                shared_n2=c2, shared_h2=m2, standard1_pct=pct(s1),
                                standard2_pct=pct(s2), shared_mix_pp=pct(mix),
                                shared_within_pp=pct(s2 - s1), full_pp=pct(delta),
                                full_mix_pp=pct(full_mix), full_within_pp=pct(full_within),
                                one_period_only_pp=pct(exclusive)))
            print(f"  {panel} {mode} ({count} shared)  {pct(s1)}% to {pct(s2)}%  "
                  f"change {pct(s2 - s1)} pp")
    save(out, "standardized", results)


def diagnostic_checks(selected):
    print("Position among active, named nonmatches")
    rows = read("positions", {"panel", "end", "unit"}, 8)
    for r in rows:
        selected_row = selected[r["panel"], r["end"]]
        total = sum(r[k] for k in ("below", "above", "gap", "point_list_absent",
                                   "mixed", "unknown"))
        if r["unit"] == "advisory":
            check(total == selected_row["MA"] - selected_row["H"], "Nonmatch totals")
        else:
            check(r["unit"] == "coordinate" and not r["mixed"], "Coordinate categories")
        if r["dated_below"] != "":
            check(r["after_window_start"] <= r["after_september_2025"] <=
                  r["dated_below"] <= r["below"], "Lower-bound chronology")
        print(f"  {r['panel']} {r['end']} {r['unit']} below {rate(r['below'], total)}")
    print("First-edition to closing-edition conditional reach")
    for r in read("editions", {"panel", "end"}, 4):
        base = selected[r["panel"], r["end"]]
        check((r["close_named"], r["close_native_hits"]) == (base["MA"], base["H"]),
              "Closing observations")
        check(r["entry_named"] - r["entry_only_names"] ==
              r["close_named"] - r["close_only_names"], "Name overlap")
        check(r["entry_native_hits"] - r["initial_only_hits"] ==
              r["close_native_hits"] - r["final_only_hits"], "Hit overlap")
        print(f"  {r['panel']} {r['end']} "
              f"{rate(r['entry_native_hits'], r['entry_named'])} to "
              f"{rate(r['close_native_hits'], r['close_named'])}")


def audits(out):
    labels = {"engine", "panel", "start", "end"}
    rows = read("audit", labels, 342)
    keys = set()
    totals = {(engine, scope): Counter() for engine in ENGINES
              for scope in ("post", "before_or_crossing", "all")}
    for r in rows:
        engine, panel = r["engine"], r["panel"]
        start = date.fromisoformat(r["start"])
        end = date.fromisoformat(r["end"])
        key = engine, panel, start
        check(key not in keys and engine in ENGINES and panel in SIZES, "Audit key")
        keys.add(key)
        check((start + timedelta(days=1)).day == (end + timedelta(days=1)).day == 1
              and 28 <= (end - start).days <= 31, "Audit month ends")
        check(r["comparisons"] == SIZES[panel], "Cohort size")
        check(r["id_set_changed"] + r["count_unchanged"] ==
              r["comparisons"] + r["count_unchanged_ids_changed"], "ID set accounting")
        check(r["coordinates_changed"] ==
              r["id_set_changed"] + r["same_id_set_different_coordinates"],
              "Coordinate accounting")
        check(r["both_counts_unchanged_ids_changed"] <= r["count_unchanged_ids_changed"]
              <= r["count_unchanged"], "Count exchanges")
        scope = "post" if r["start"] >= panel[-4:] + "-09-30" else "before_or_crossing"
        for subset in (scope, "all"):
            totals[engine, subset].update({k: v for k, v in r.items() if k not in labels})
    print("Changed ID set among comparisons with equal ID counts after collection")
    for engine, expected in (("osv", (43, 4943)), ("trivy", (46, 4941))):
        t = totals[engine, "post"]
        fraction = t["count_unchanged_ids_changed"], t["count_unchanged"]
        check(fraction == expected and t["comparisons"] == 15156, "Post-collection audit")
        check(totals[engine, "all"]["comparisons"] == 33174, "Comparison count")
        print(f"  {engine} {rate(*fraction)}  all post-collection comparisons "
              f"{t['comparisons']}, gains on previously flagged names "
              f"{rate(t['gained_id_events_on_preflagged_names'], t['gained_id_events'])}")
    save(out, "audit_totals", [dict(engine=e, scope=s, **t) for (e, s), t in totals.items()])


def stocks(out):
    rows = read("stocks", {"panel", "engine", "scope"}, 64)
    part = ("at_least_one_root_direct", "all_mapped_transitive", "direct_indeterminate")
    print("Opening and closing file-advisory stocks")
    for panel in (*SIZES, "validation"):
        for engine in ENGINES:
            group = {r["scope"]: r for r in rows if (r["panel"], r["engine"]) == (panel, engine)}
            for end in ("opening", "closing"):
                check(sum(group[k][end] for k in part) == group["all"][end],
                      "Direct-status partition")
            a, b = group["all"]["opening"], group["all"]["closing"]
            print(f"  {panel} {engine} {a} to {b} ({b/a:.4f} times)")
    save(out, "stock_ratios", [
        dict(r, ratio=f"{r['closing']/r['opening']:.6f}" if r["opening"] else "")
        for r in rows
    ])


def prior():
    rows = read("prior", set(), 4)
    check({(r["pinned"], r["repository"]) for r in rows} ==
          {(0, 0), (0, 1), (1, 0), (1, 1)}, "Evidence cells")
    print("Opening-date version support")
    for key, expected in (("advisories", (31, 13, 10, 21)),
                          ("file_advisory_pairs", (673, 163, 103, 230))):
        n = sum(r[key] for r in rows)
        pinned = sum(r[key] for r in rows if r["pinned"])
        repository = sum(r[key] for r in rows if r["repository"])
        both = sum(r[key] for r in rows if r["pinned"] and r["repository"])
        union = pinned + repository - both
        check((n, pinned, repository, union) == expected, "Historical support")
        print(f"  {key} pinned {rate(pinned, n)}, repository {rate(repository, n)}, "
              f"either {rate(union, n)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tables", type=Path, help="write derived CSVs to this directory")
    out = parser.parse_args().tables
    if out is not None:
        out.mkdir(exist_ok=True, parents=True)
    selected = reach(out)
    print("Contributions to the 180-day to 93-day contrast")
    factors(selected, out)
    standardization(selected, out)
    diagnostic_checks(selected)
    audits(out)
    stocks(out)
    prior()
    print("All aggregate checks passed.")


if __name__ == "__main__":
    main()
