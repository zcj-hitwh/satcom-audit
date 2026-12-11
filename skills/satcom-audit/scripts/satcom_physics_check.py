#!/usr/bin/env python3
"""Evidence checks for declared satellite-link assumptions. Python 3.9+, stdlib only."""
import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path

C = 299792458.0
KEY = ("network", "slot", "realization")
POLICY = ("geometry_id", "visibility")


def finite(value):
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("expected a finite number")
    return n


def positive(value):
    n = finite(value)
    if n <= 0:
        raise ValueError("expected a positive number")
    return n


def nonnegative(value):
    n = finite(value)
    if n < 0:
        raise ValueError("expected a nonnegative number")
    return n


def finding(rule, status, evidence, **values):
    for v in values.values():
        if isinstance(v, (float, int)) and not math.isfinite(v):
            raise ValueError("calculation outside supported numeric range")
    return dict(rule=rule, status=status, evidence=evidence, values=values)


def decision(holds):
    return "PASS" if holds else "FAIL"


def geometry(a):
    lower = a.slant_km * (1e6 / C)
    v = dict(slant_km=a.slant_km, vacuum_min_ms=lower)
    if a.one_way_ms is None:
        return [finding("G1", "INFO", "One-way light time on the stated path.", **v)]
    return [finding("G1", decision(a.one_way_ms + a.atol_ms >= lower),
                    "One-way delay cannot be below d/c beyond stated rounding allowance.",
                    **v, reported_ms=a.one_way_ms, atol_ms=a.atol_ms)]


def waveform(a):
    cycles = a.bandwidth_mhz * a.spread_us
    phase = 360 * cycles
    v = dict(bandwidth_mhz=a.bandwidth_mhz, spread_us=a.spread_us,
             phase_cycles=cycles, phase_swing_deg=phase)
    if a.phase_budget_deg is None:
        rows = [finding("W1", "INFO", "Unwrapped two-path relative phase swing across B.", **v)]
    else:
        rows = [finding("W1", decision(phase <= a.phase_budget_deg),
                        "Compare unwrapped swing with the declared phase budget.",
                        **v, phase_budget_deg=a.phase_budget_deg)]
    if a.cp_us is not None:
        margin = a.cp_us - a.spread_us
        rows.append(finding("W2", decision(margin >= 0) if a.claim_cp_covers else "INFO",
                            "Ideal timing margin for the stated residual arrival span.",
                            cp_us=a.cp_us, spread_us=a.spread_us, margin_us=margin))
    elif a.claim_cp_covers:
        rows.append(finding("W2", "INSUFFICIENT", "The CP duration is missing."))
    if a.residual_hz is not None and a.scs_khz is not None:
        rows.append(finding("W3", "INFO", "Normalized residual carrier offset after compensation.",
                            residual_hz=a.residual_hz, scs_khz=a.scs_khz,
                            normalized_cfo=a.residual_hz / a.scs_khz / 1000))
    elif a.residual_hz is not None or a.scs_khz is not None:
        rows.append(finding("W3", "INSUFFICIENT", "Provide residual offset and subcarrier spacing together."))
    return rows


def power(a):
    if a.cluster_cap_w is None and a.per_sat_cap_w is None:
        raise ValueError("specify --cluster-cap-w, --per-sat-cap-w, or both")
    rows = []
    if a.cluster_cap_w is not None:
        total = math.fsum(a.per_sat_w)
        rows.append(finding("P1", decision(total <= a.cluster_cap_w + a.atol_w),
                            "Sum simultaneous powers at the same reference plane.",
                            total_w=total, cap_w=a.cluster_cap_w, atol_w=a.atol_w))
    if a.per_sat_cap_w is not None:
        peak = max(a.per_sat_w)
        rows.append(finding("P2", decision(peak <= a.per_sat_cap_w + a.atol_w),
                            "Compare each satellite with the common per-satellite cap.",
                            peak_w=peak, cap_w=a.per_sat_cap_w, atol_w=a.atol_w))
    return rows


def timing(a):
    ratio = a.compute_ms / a.update_ms
    return [finding("T1", decision(ratio <= 1) if a.claim_serial_deadline else "INFO",
                    "Serial critical-path compute time divided by the control-update deadline.",
                    compute_ms=a.compute_ms, update_ms=a.update_ms, ratio=ratio)]


def metric(a):
    if len(a.raw_mbps) != len(a.completion) or any(x > 1 for x in a.completion):
        raise ValueError("pair equally many rates and completion fractions in [0, 1]")
    value = statistics.mean(r * q for r, q in zip(a.raw_mbps, a.completion))
    wrong_order = statistics.mean(a.raw_mbps) * statistics.mean(a.completion)
    v = dict(draws=len(a.raw_mbps), mean_product_mbps=value, product_means_mbps=wrong_order)
    if a.claimed_mbps is None:
        return [finding("M1", "INFO", "Mean of within-realization products, equally weighted.", **v)]
    return [finding("M1", decision(abs(a.claimed_mbps - value) <= a.atol_mbps),
                    "Check the claimed effective mean using the declared absolute tolerance.",
                    **v, claimed_mbps=a.claimed_mbps, atol_mbps=a.atol_mbps)]


def receipts(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not set(KEY + POLICY) <= set(fields):
            raise ValueError(f"{path}: require unique headers including {', '.join(KEY + POLICY)}")
        records = {}
        for row in reader:
            if None in row or any(row[k] is None for k in fields):
                raise ValueError(f"{path}:{reader.line_num}: malformed row width")
            key = tuple(row[k].strip() for k in KEY)
            if not all(key) or key in records:
                raise ValueError(f"{path}:{reader.line_num}: blank or duplicate sample key {key}")
            records[key] = (tuple(row[k].strip() for k in POLICY), reader.line_num)
        if not records:
            raise ValueError(f"{path}: empty receipt table")
        return records


def pairs(a):
    left, right = receipts(a.left), receipts(a.right)
    common = sorted(left.keys() & right.keys())
    defects, unknowns = [], []
    for k in sorted(left.keys() ^ right.keys()):
        defects.append(dict(key=k, field="presence", left_line=left.get(k, (None, None))[1],
                            right_line=right.get(k, (None, None))[1]))
    for k in common:
        for i, name in enumerate(POLICY):
            x, y = left[k][0][i], right[k][0][i]
            if not x or not y or x != y:
                (unknowns if not x or not y else defects).append(
                    dict(key=k, field=name, left=x, right=y,
                         left_line=left[k][1], right_line=right[k][1]))
    status = ("FAIL" if a.claim_matched else "REVIEW") if defects else (
        "INSUFFICIENT" if unknowns else "PASS")
    def by_field(rows):
        groups = {}
        for row in rows:
            examples = groups.setdefault(row["field"], [])
            if len(examples) < 5:
                examples.append(row)
        return groups

    return [finding("D1", status, "Compare sample membership and declared geometry/visibility labels.",
                    left=str(a.left), right=str(a.right), paired_keys=len(common),
                    discrepancies=len(defects), unknown_fields=len(unknowns),
                    examples_by_field=by_field(defects), unknowns_by_field=by_field(unknowns))]


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--json", action="store_true", help="machine-readable output (before subcommand)")
    sub = p.add_subparsers(dest="command", required=True)

    def group(name, help_text, action):
        g = sub.add_parser(name, help=help_text, description=help_text, allow_abbrev=False)
        g.set_defaults(action=action)
        return g

    g = group("geometry", "One-way slant-path light-time lower bound.", geometry)
    g.add_argument("--slant-km", type=positive, required=True)
    g.add_argument("--one-way-ms", type=nonnegative)
    g.add_argument("--atol-ms", type=nonnegative, default=0.0)
    g = group("waveform", "Residual delay, CP margin and residual Doppler scale.", waveform)
    g.add_argument("--bandwidth-mhz", type=positive, required=True)
    g.add_argument("--spread-us", type=nonnegative, required=True, help="residual path span at one receiver")
    g.add_argument("--phase-budget-deg", type=nonnegative, help="author-declared allowable full-band phase swing")
    g.add_argument("--cp-us", type=nonnegative, help="actual CP of the symbol checked")
    g.add_argument("--claim-cp-covers", action="store_true")
    g.add_argument("--residual-hz", type=finite, help="signed offset after compensation")
    g.add_argument("--scs-khz", type=positive)
    g = group("power", "Simultaneous conducted powers at one reference plane.", power)
    g.add_argument("--per-sat-w", nargs="+", type=nonnegative, required=True)
    g.add_argument("--per-sat-cap-w", type=nonnegative)
    g.add_argument("--cluster-cap-w", type=nonnegative)
    g.add_argument("--atol-w", type=nonnegative, default=0.0)
    g = group("timing", "Compute-to-deadline ratio for one update.", timing)
    g.add_argument("--compute-ms", type=nonnegative, required=True)
    g.add_argument("--update-ms", type=positive, required=True)
    g.add_argument("--claim-serial-deadline", action="store_true")
    g = group("metric", "Mean of paired effective-rate products for equal-weight draws.", metric)
    g.add_argument("--raw-mbps", type=nonnegative, nargs="+", required=True)
    g.add_argument("--completion", type=nonnegative, nargs="+", required=True)
    g.add_argument("--claimed-mbps", type=nonnegative)
    g.add_argument("--atol-mbps", type=nonnegative, default=1e-9)
    g = group("pairs", "Compare two UTF-8 CSV receipt tables for a single paired contrast.", pairs)
    g.add_argument("--left", required=True)
    g.add_argument("--right", required=True)
    g.add_argument("--claim-matched", action="store_true",
                   help="test the explicit claim of identical keys, geometry and visibility rule")
    return p


def main(argv=None):
    p = parser()
    a = p.parse_args(argv)
    try:
        rows = a.action(a)
        payload = json.dumps(dict(schema_version=1, check=a.command, findings=rows),
                             ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, OSError, OverflowError, csv.Error) as exc:
        p.error(str(exc))
    if a.json:
        print(payload)
    else:
        for row in rows:
            print(f"{row['status']:12} {row['rule']}  {row['evidence']}")
            print(" " * 17 + json.dumps(row["values"], ensure_ascii=True, allow_nan=False))
    if any(r["status"] == "FAIL" for r in rows):
        return 1
    if any(r["status"] in ("REVIEW", "INSUFFICIENT") for r in rows):
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
