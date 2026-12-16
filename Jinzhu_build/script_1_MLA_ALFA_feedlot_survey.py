"""National cattle on feed, quarterly turnoff, capacity and utilisation from the MLA Lot Feeding Briefs and the ALFA/MLA
feedlot survey media releases downloaded by RAW/MLA_ALFA_feedlot_survey.py (its SOURCES dict lists every PDF) into RAW/MLA_ALFA_feedlot_survey/.

    python script_1_MLA_ALFA_feedlot_survey.py            (needs pdftotext, from poppler)

Text is extracted with `pdftotext -raw`; nothing inside the PDFs is executed. Writes to PROCESSED/MLA_ALFA_feedlot_survey/:
    mla_feedlot_quarterly.csv  one row per quarter and source: on feed at quarter end, quarterly turnoff, capacity,
                               utilisation; the row used for each quarter is marked 'used' in `note`
    mla_feedlot_annual.csv     calendar-year (CY) and financial-year (FY) rows: turnoff sum, mean of the four
                               quarter-end on-feed counts, implied days on feed = 365 x mean on feed / turnoff
    parse_log.txt              what was read from each PDF, the header fixes applied, and the disagreements

Selection: for each quarter, the most recently published document that reports it (later documents carry revisions).
HEADER_FIXES (below) lists the one misprinted column header found in a source PDF; the README (section script_1)
traces it.
Parser written by Denethor (2026-12-16) for the #135 review; only the way the source list is read was changed here.
"""
import argparse
import importlib.util
import csv
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
          "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
QEND = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
DATE_RE = re.compile(r"\b(Mar|Jun|Sep|Dec)-(\d{2})\b")
COMMA_NUM_RE = re.compile(r"\d{1,3}(?:,\d{3})+")
FIELDS = ["cof", "turnoff", "capacity", "util"]


def run_pdftotext(exe, pdf):
    out = subprocess.run([exe, "-raw", "-enc", "UTF-8", pdf, "-"],
                         capture_output=True, check=True)
    return out.stdout.decode("utf-8", errors="replace")


def despace(line):
    """Undo letter-spaced text ("A u s tralia 69 0,6 30") seen in some 2016 briefs."""
    toks = line.split()
    if len(toks) >= 6 and sum(len(t) <= 2 for t in toks) / len(toks) > 0.4:
        return "".join(toks)
    return None


def nums_comma(s):
    return [int(x.replace(",", "")) for x in COMMA_NUM_RE.findall(s)]


def parse_dates(s):
    return [(2000 + int(y), (MONTHS[m] - 1) // 3 + 1) for m, y in DATE_RE.findall(s)]


def lines_with_pages(text):
    out = []
    for p, page in enumerate(text.split("\f"), start=1):
        for ln in page.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            d = despace(ln)
            if d is not None:
                # re-insert separators so dates / words tokenise again
                d = re.sub(r"(Mar|Jun|Sep|Dec)-(\d{2})", r" \1-\2 ", d)
                d = re.sub(r"^([A-Za-z]+)", r"\1 ", d)
                ln = d
            out.append((p, ln))
    return out


def parse_mla_brief(lines, log):
    """MLA Lot Feeding Brief layout (2016+): Table 1 has a 9-date header and an
    'Australia' row with capacity x3, on feed x3, utilisation x3; Table 3 has a
    3-date header followed by state rows and an 'Australia' turn-off row."""
    recs = []
    n = len(lines)
    for i, (p, ln) in enumerate(lines):
        ds = parse_dates(ln)
        stripped = DATE_RE.sub("", ln).replace("Feedlot size (head)", "").strip()
        if len(ds) == 9 and len(set(ds[3:6])) == 3:
            # each group (capacity / on feed / utilisation) uses its own header dates
            for j in range(i + 1, min(i + 12, n)):
                pj, lj = lines[j]
                if lj.startswith("Australia"):
                    v = nums_comma(lj)
                    tail = [int(x) for x in re.findall(r"\b\d{1,3}\b", COMMA_NUM_RE.sub(" ", lj))]
                    if len(v) >= 6:
                        for k in range(3):
                            recs.append((ds[k], "capacity", v[k], pj, "Table 1"))
                            recs.append((ds[3 + k], "cof", v[3 + k], pj, "Table 1"))
                            if len(tail) >= 3:
                                recs.append((ds[6 + k], "util", tail[k], pj, "Table 1"))
                    break
        elif len(ds) == 3 and len(set(ds)) == 3 and stripped in ("", "Head", "head"):
            # candidate turn-off header; reject if the block is the size table (Total row)
            for j in range(i + 1, min(i + 10, n)):
                pj, lj = lines[j]
                if parse_dates(lj) and j > i + 1:
                    break
                if lj.startswith("Total"):
                    break
                if lj.startswith("Australia"):
                    v = nums_comma(lj)
                    if len(v) == 3 and max(v) < 1_500_000:
                        for k, q in enumerate(ds):
                            recs.append((q, "turnoff", v[k], pj, "Table 3"))
                    break
    return recs


BLOCK_KEYS = [("numbers on feed", "cof"), ("capacity", "capacity"), ("total capacity", "capacity"),
              ("utilisation", "util"), ("total turnoff", "turnoff"), ("turnoff", "turnoff")]


def parse_alfa(lines, log):
    """ALFA/MLA media-release layout: blocks headed 'Numbers on Feed / Capacity /
    Utilisation / Total Turnoff (year ending|quarterly)' followed by rows
    'Mon-YY NSW VIC QLD SA WA Total'."""
    recs = []
    block = None
    annual = False
    for p, ln in lines:
        low = ln.lower()
        for key, b in BLOCK_KEYS:
            if low.startswith(key):
                block = b
                annual = "year" in low
                break
        if "(quarterly)" in low:
            annual = False
            block = "turnoff"
        if "(year" in low:
            annual = True
        m = re.match(r"^(Mar|Jun|Sep|Dec)-(\d{2})\s+(.*)$", ln)
        if not m or block is None:
            continue
        q = (2000 + int(m.group(2)), (MONTHS[m.group(1)] - 1) // 3 + 1)
        rest = m.group(3)
        if block == "util":
            vals = [int(x) for x in re.findall(r"(\d+)%", rest)]
            if len(vals) == 6:
                recs.append((q, "util", vals[-1], p, "util table"))
            continue
        toks = rest.split()
        try:
            vals = [int(t.replace(",", "")) for t in toks]
        except ValueError:
            continue
        if len(vals) != 6:
            continue
        total = vals[-1]
        ssum = sum(vals[:5])
        flag = "" if ssum == total else f"states sum {ssum} != total"
        if block == "turnoff":
            # year-ending (annual) totals are > 2.0M head; quarterly turn-off < 1.2M
            if total > 1_500_000:
                if q[1] == 4:
                    recs.append((q, "cy_turnoff", total, p, "year-ending turnoff table"))
                continue
        recs.append((q, block, total, p, (block + " table" + ("; " + flag if flag else ""))))
    # Fallback / cross-check: the size-by-state appendix ends with an 'Australia'
    # section whose 'Total' row is capacity x3 then on feed x3 for
    # (survey quarter, previous quarter, same quarter a year earlier).
    if recs:
        sq = survey_quarter(recs)
        prev = (sq[0], sq[1] - 1) if sq[1] > 1 else (sq[0] - 1, 4)
        trip = [sq, prev, (sq[0] - 1, sq[1])]
        in_aus = False
        for p, ln in lines:
            if ln == "Australia":
                in_aus = True
            elif in_aus and ln.startswith("Total"):
                v = nums_comma(ln)
                if len(v) == 6:
                    for k in range(3):
                        recs.append((trip[k], "capacity", v[k], p, "Australia size-table Total row"))
                        recs.append((trip[k], "cof", v[3 + k], p, "Australia size-table Total row"))
                in_aus = False
    return recs


# Column headers misprinted in a source PDF: (file, field, quarter as printed) -> (corrected quarter, or None = drop,
# reason). The file is file_name(url) of the RAW download.
HEADER_FIXES = {
    ('mla_lot-feeding-brief_august-2017.pdf', 'cof', (2016, 4)): (
        (2016, 2),
        'Table 1 on-feed year-ago column printed Dec-16 but value 910,967 is Jun-16 (Tables 2-3 of the same brief use '
        'Jun-16); capacity column 1,240,389 is the real Dec-16 value'),
    ('mla_lot-feeding-brief_august-2017.pdf', 'util', (2016, 4)): (
        None,
        'year-ago utilisation 73% = 910,967 / 1,240,389 mixes Jun-16 on-feed with Dec-16 capacity'),
}


def survey_quarter(recs):
    qs = [r[0] for r in recs if r[1] in FIELDS]
    return max(qs) if qs else None


def main():
    root = Path(__file__).resolve().parent
    raw = root / 'RAW' / 'MLA_ALFA_feedlot_survey'
    spec = importlib.util.spec_from_file_location('download', root / 'RAW' / 'MLA_ALFA_feedlot_survey.py')
    download = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(download)
    a = argparse.Namespace(downloads=str(raw), outdir=str(root / 'PROCESSED' / 'MLA_ALFA_feedlot_survey'), pdftotext='pdftotext')

    log = []
    srcs = []
    for key, url in download.SOURCES.items():
        quarter = re.search(r'survey quarter (\d{4}-Q\d)', key).group(1)
        srcs.append({'url': url, 'survey_quarter': quarter, 'publisher': 'MLA' if key.startswith('MLA') else 'ALFA',
                     'filename': download.file_name(url)})

    fixes = HEADER_FIXES

    # values[(year,q)][field] -> list of (value, url, page, survey_q, detail)
    values = defaultdict(lambda: defaultdict(list))
    cy_reported = defaultdict(list)  # year -> [(total, survey quarter of source)]
    for s in srcs:
        pdf = os.path.join(a.downloads, s["filename"])
        if not os.path.exists(pdf):
            log.append(f"MISSING {s['filename']}")
            continue
        text = run_pdftotext(a.pdftotext, pdf)
        lines = lines_with_pages(text)
        recs = parse_mla_brief(lines, log) if s["publisher"] == "MLA" else parse_alfa(lines, log)
        sq = survey_quarter(recs)
        exp = s["survey_quarter"]
        if sq is None or f"{sq[0]}-Q{sq[1]}" != exp:
            log.append(f"WARN {s['filename']}: max quarter parsed {sq} vs listed {exp}")
        fixed = []
        for q, fld, v, page, det in recs:
            fx = fixes.get((s["filename"], fld, q))
            if fx:
                log.append(f"FIX {s['filename']}: {fld} printed {q} -> {fx[0]} ({fx[1]})")
                if fx[0] is None:
                    continue
                q, det = fx[0], det + f"; header printed {q[0]}-Q{q[1]}, corrected: {fx[1]}"
            fixed.append((q, fld, v, page, det))
        recs = fixed
        seen = {}
        for q, fld, v, page, det in recs:
            if (q, fld) in seen:  # keep first occurrence within one document
                if seen[(q, fld)] != v:
                    log.append(f"INTERNAL {s['filename']}: {q} {fld} {seen[(q, fld)]} vs {v} ({det})")
                continue
            seen[(q, fld)] = v
            if fld == "cy_turnoff":
                cy_reported[q[0]].append((v, exp))
                continue
            values[q][fld].append((v, s["url"], page, exp, det))
        log.append(f"{s['filename']} [{exp}]: " + ", ".join(
            f"{q[0]}Q{q[1]} {fld}={v}" for q, fld, v, _, _ in sorted(recs)))

    # ---- quarterly long table ----
    rows = []
    chosen = {}
    disagreements = []
    for q in sorted(values):
        year, qq = q
        # group by source url
        per_src = defaultdict(dict)
        meta = {}
        for fld in FIELDS:
            for v, url, page, sqx, det in values[q][fld]:
                per_src[url][fld] = v
                meta.setdefault(url, [sqx, set(), []])
                meta[url][1].add(str(page))
                for part in det.split("; ")[1:]:
                    meta[url][2].append(f"{fld}: {part}")
        # Selection: the most recently published release that reports this
        # quarter is the primary row (later releases carry revisions, and
        # MLA's later FY/CY totals use them). Fields it lacks are filled from
        # the next most recent release. Other releases that give a different
        # value for any field get their own row flagged DISAGREE.
        qlabel = f"{year}-Q{qq}"
        order = sorted(per_src, key=lambda u: (meta[u][0], u), reverse=True)
        fname = lambda u: u.rsplit("/", 1)[-1]
        prim = order[0]
        chosen_v = dict(per_src[prim])
        filled = []
        for fld in FIELDS:
            if fld in chosen_v:
                continue
            for u in order[1:]:
                if fld in per_src[u]:
                    chosen_v[fld] = per_src[u][fld]
                    filled.append(f"{fld} from {meta[u][0]} release {u}")
                    break
        chosen[q] = chosen_v
        agree, dis_rows, prim_dis = [], [], []
        for u in order[1:]:
            d = per_src[u]
            diffs = [f for f in FIELDS if f in d and f in chosen_v and d[f] != chosen_v[f]]
            if not diffs:
                agree.append(meta[u][0])
                continue
            for f in diffs:
                prim_dis.append(f"DISAGREE: {f} {d[f]:,} in {meta[u][0]} release {fname(u)}")
                disagreements.append((qlabel, f, chosen_v[f], d[f], meta[u][0]))
            dnote = [f"not used; DISAGREE: " + ", ".join(
                f"{f} {chosen_v[f]:,} in {meta[prim][0] if f in per_src[prim] else 'other'} release (used)"
                for f in diffs)]
            dnote.append("this release surveyed " + meta[u][0])
            dnote += meta[u][2]
            dis_rows.append((u, d, dnote))
        pnote = [f"used: latest release reporting this quarter (surveyed {meta[prim][0]})"]
        if agree:
            pnote.append(f"same values in {len(agree)} other release(s): " + ",".join(sorted(set(agree))))
        pnote += filled + prim_dis + meta[prim][2]
        out = [(prim, chosen_v, pnote)] + dis_rows
        for url, d, notes in out:
            rows.append({
                "year": year, "quarter": qq, "period_end": f"{year}-{QEND[qq]}",
                "cattle_on_feed_head": d.get("cof", ""), "turnoff_head": d.get("turnoff", ""),
                "capacity_head": d.get("capacity", ""), "utilisation_pct": d.get("util", ""),
                "source_url": url, "page": ";".join(sorted(meta[url][1])),
                "note": "; ".join(notes)})

    os.makedirs(a.outdir, exist_ok=True)
    cols = ["year", "quarter", "period_end", "cattle_on_feed_head", "turnoff_head",
            "capacity_head", "utilisation_pct", "source_url", "page", "note"]
    with open(os.path.join(a.outdir, "mla_feedlot_quarterly.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # ---- annual table ----
    years = sorted({q[0] for q in chosen})
    arows = []

    def annual(label, kind, qs):
        to = [chosen.get(q, {}).get("turnoff") for q in qs]
        co = [chosen.get(q, {}).get("cof") for q in qs]
        nt = sum(v is not None for v in to)
        nc = sum(v is not None for v in co)
        notes = []
        tsum = sum(to) if nt == 4 else ""
        if nt < 4:
            notes.append("turnoff missing for " + " ".join(f"{y}-Q{k}" for (y, k), v in zip(qs, to) if v is None))
        mean = round(sum(c for c in co if c is not None) / nc) if nc else ""
        if 0 < nc < 4:
            notes.append(f"mean on feed over {nc} quarter-ends only")
        dof = round(365 * mean / tsum, 1) if (tsum and nc == 4) else ""
        if kind == "CY" and cy_reported.get(qs[0][0]):
            latest_by_val = {}
            for v, sq in cy_reported[qs[0][0]]:
                latest_by_val[v] = max(sq, latest_by_val.get(v, sq))
            rep_vals = sorted(latest_by_val.items(), key=lambda t: t[1])
            txt = " / ".join(f"{v:,} (latest in {sq} release)" for v, sq in rep_vals)
            cmp_ = ""
            if tsum != "":
                cmp_ = "; quarterly sum " + ("matches" if rep_vals[-1][0] == tsum else "DIFFERS")
            notes.append(f"ALFA year-ending total {txt}{cmp_}")
        arows.append({"period_type": kind, "period": label, "turnoff_head": tsum,
                      "mean_cattle_on_feed_head": mean, "implied_days_on_feed": dof,
                      "n_quarters_turnoff": nt, "n_quarters_on_feed": nc,
                      "note": "; ".join(notes)})

    for y in years:
        annual(str(y), "CY", [(y, 1), (y, 2), (y, 3), (y, 4)])
    for y in years:
        annual(f"{y}-{str(y + 1)[2:]}", "FY", [(y, 3), (y, 4), (y + 1, 1), (y + 1, 2)])
    arows = [r for r in arows if r["n_quarters_turnoff"] or r["n_quarters_on_feed"]]
    with open(os.path.join(a.outdir, "mla_feedlot_annual.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(arows[0].keys()))
        w.writeheader()
        w.writerows(arows)

    # ---- log ----
    allq = sorted(chosen)
    first, last = allq[0], allq[-1]
    missing = []
    y, k = first
    while (y, k) <= last:
        c = chosen.get((y, k), {})
        miss = [f for f in ("cof", "turnoff") if f not in c]
        if miss:
            missing.append(f"{y}-Q{k} ({'/'.join(miss)})")
        k += 1
        if k == 5:
            y, k = y + 1, 1
    log.append(f"\nCoverage {first} .. {last}; quarters missing cof or turnoff: {missing}")
    log.append("Disagreements (quarter, field, value used, other value, survey quarter of other release):")
    for d in sorted(set(disagreements)):
        log.append("  " + str(d))
    with open(os.path.join(a.outdir, "parse_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log[-(len(disagreements) + 3):]))


def check(outdir):
    """Check against the build of 2026-12-16 (README, Rebuild): PASS / FAIL per item, exit code 1 on any FAIL."""
    with open(os.path.join(outdir, "mla_feedlot_annual.csv"), newline="", encoding="utf-8") as f:
        annual = {int(r["period"]): r for r in csv.DictReader(f) if r["period_type"] == "CY"}
    checks = [
        ("mean cattle on feed CY2010 (head)", float(annual[2010]["mean_cattle_on_feed_head"]), 751304, 0),
        ("mean cattle on feed CY2025 (head)", float(annual[2025]["mean_cattle_on_feed_head"]), 1552433, 0),
        ("implied days on feed CY2010", float(annual[2010]["implied_days_on_feed"]), 108.2, 0.05),
        ("implied days on feed CY2025", float(annual[2025]["implied_days_on_feed"]), 154.7, 0.05),
    ]
    failed = 0
    for name, value, expected, tolerance in checks:
        passed = abs(value - expected) <= tolerance
        failed += not passed
        print(f'{"PASS" if passed else "FAIL"}  {name:55s} {value:>14,.4f}  expected {expected:>14,.4f} +- {tolerance:g}')
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
    check(Path(__file__).resolve().parent / "PROCESSED" / "MLA_ALFA_feedlot_survey")
