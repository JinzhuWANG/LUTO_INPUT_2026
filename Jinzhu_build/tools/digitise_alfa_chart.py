"""Pixel-digitise the ALFA/MLA chart 'Quarterly feedlot turnoff by days on feed - historic':
a 100 % stacked area chart with 5 bands (<60, 60-99, 100-199, 200-299, 300+ DOF) and yearly x labels.

usage:  python -I digitise_alfa_chart.py IMAGE OUT_DIR --url URL --last-quarter 2026Q3
            [--mla-csv dof_turnoff_digitised_mla_slide.csv]
writes: OUT_DIR/dof_turnoff_digitised_alfa_chart.csv, OUT_DIR/check_digitised_alfa.txt, OUT_DIR/overlay_alfa_chart.png

Method (all programmatic):
 1. Plotted area = longest run of non-white columns on three middle rows (x0..x1).
 2. y calibration: this chart shows NO gridlines (the area covers them and no stubs are drawn), so the
    11 y-axis labels (100 %, 90 %, ..., 0 %) are used: row profile of dark pixels left of the plot ->
    11 text-line clusters -> centre row of each (Excel centres each label on its gridline) -> least-squares
    line pct -> row. Independent check: the area's own top edge must sit at 100 % and its bottom edge at 0 %.
 3. x: the yearly labels ('15' ... '26') below the plot -> clusters -> centres -> linear fit (px per year).
    Quarter step = px per year / 4. Quarter count = (x1 - x0) / step + 1 must be an integer (checked).
    Each label is taken to mark the March quarter of that year, so the first point = Mar-(first label)
    and the last point = --last-quarter; both are checked (label '15' centre vs x0, count vs date span),
    and the date alignment is validated against the MLA slide series (lag test) and the published
    Sep-2026 shares.
 4. Reference colours = median RGB of the 5 legend swatches.
 5. Each quarter column: 3-px strip (kept inside x0+1..x1-1); strip-mean RGB per row -> nearest reference
    colour ('mixed' if far from all or ambiguous). Boundary between adjacent bands = midpoint between the
    last pure row of the lower band and the first pure row of the upper band. A band with no pure pixels
    in the column (only the thin '<60' band at times) is given by colour unmixing of the mixed rows
    between its neighbours (see unmix()), and the method field says so.
"""
import sys, csv, hashlib, os, argparse, statistics
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('image'); ap.add_argument('outdir')
ap.add_argument('--url', required=True)
ap.add_argument('--last-quarter', required=True, help='e.g. 2026Q3 (survey quarter of the release)')
ap.add_argument('--mla-csv', default='')
a = ap.parse_args()

img = Image.open(a.image).convert('RGB'); W, H = img.size
px = img.load(); gp = img.convert('L').load()
sha = hashlib.sha256(open(a.image, 'rb').read()).hexdigest()
rep = []
def log(*s): rep.append(' '.join(str(x) for x in s))
def nonwhite(p): return sum(p) < 690
BANDS = ['<60', '60-99', '100-199', '200-299', '300+']      # bottom -> top
METHOD = 'pixel-digitised from ALFA chart, approximate ±1–2 pp'

# 1. plotted area
ymid = H // 2
def longest_run(y):
    runs, s = [], None
    for x in range(W + 1):
        on = x < W and nonwhite(px[x, y])
        if on and s is None: s = x
        if not on and s is not None: runs.append((s, x - 1)); s = None
    return max(runs, key=lambda r: r[1] - r[0])
rr = [longest_run(y) for y in (ymid - 40, ymid, ymid + 40)]
x0, x1 = max(r[0] for r in rr), min(r[1] for r in rr)
log(f'plotted area x: {x0}..{x1} (longest non-white runs on rows {ymid-40},{ymid},{ymid+40}: {rr})')
# area top/bottom edges (non-white run through the middle row) at a few inner columns
def vrun(x):
    t = b = ymid
    while t > 0 and nonwhite(px[x, t - 1]): t -= 1
    while b < H - 1 and nonwhite(px[x, b + 1]): b += 1
    return t, b
edges = [vrun(x) for x in (x0 + 3, (x0 + x1) // 2, x1 - 3)]
log('area vertical extent (first/last non-white row) at 3 columns:', edges)

# 2. y calibration from y-axis label centres
lab_cols = range(x0 - 50, x0 - 8)
rowprof = {y: sum(1 for x in lab_cols if gp[x, y] < 200) for y in range(0, H)}
lines, s = [], None
for y in range(0, H + 1):
    on = y < H and rowprof[y] > 0
    if on and s is None: s = y
    if not on and s is not None: lines.append((s, y - 1)); s = None
lines = [l for l in lines if 5 <= l[1] - l[0] <= 20 and edges[0][0] - 15 <= (l[0] + l[1]) / 2 <= edges[0][1] + 15]
cent = [(l[0] + l[1]) / 2 for l in lines]
log(f'y-axis label text lines in columns {lab_cols.start}..{lab_cols.stop-1}: {lines}')
assert len(cent) == 11, f'expected 11 y labels, got {len(cent)}'
pcts = [100 - 10 * i for i in range(11)]
mxp = sum(pcts) / 11; myc = sum(cent) / 11
b = sum((p - mxp) * (c - myc) for p, c in zip(pcts, cent)) / sum((p - mxp) ** 2 for p in pcts)
c0 = myc - b * mxp
row0, row100 = c0, c0 + 100 * b
res = [c - (c0 + b * p) for p, c in zip(pcts, cent)]
log(f'y fit: row = {c0:.2f} + {b:.4f}*pct -> row(0%)={row0:.2f}, row(100%)={row100:.2f}, px per pp={-b:.3f}, max |resid|={max(map(abs, res)):.2f} px')
log(f'check: area top edge rows {[e[0] for e in edges]} vs row(100%) {row100:.2f}; bottom edge rows {[e[1] for e in edges]} vs row(0%) {row0:.2f}')
def pct_of(r): return (row0 - r) / (row0 - row100) * 100

# 3. x calibration from yearly labels
lt, lb = int(row0) + 8, int(row0) + 40
colprof = [sum(1 for y in range(lt, lb) if gp[x, y] < 200) for x in range(W)]
cl, s = [], None
for x in range(x0 - 30, min(W, x1 + 40) + 1):
    on = x < W and colprof[x] > 0
    if on and s is None: s = x
    if not on and s is not None: cl.append((s, x - 1)); s = None
# merge glyphs of one label (gap <= 4 px)
lab = []
for c in cl:
    if lab and c[0] - lab[-1][1] <= 4: lab[-1] = (lab[-1][0], c[1])
    else: lab.append(c)
lab = [l for l in lab if l[1] - l[0] >= 6]
lc = [(l[0] + l[1]) / 2 for l in lab]
log(f'x labels (rows {lt}..{lb}): {len(lc)} label clusters at centres {[round(v,1) for v in lc]}')
k = list(range(len(lc))); mk = sum(k) / len(k); ml = sum(lc) / len(lc)
pxyr = sum((i - mk) * (v - ml) for i, v in zip(k, lc)) / sum((i - mk) ** 2 for i in k)
xl0 = ml - pxyr * mk
log(f'x fit: label centre = {xl0:.2f} + {pxyr:.3f}*k ; max |resid| {max(abs(v-(xl0+pxyr*i)) for i,v in zip(k,lc)):.2f} px; quarter step {pxyr/4:.3f} px')
nq_f = (x1 - x0) / (pxyr / 4) + 1
log(f'quarters spanned by the plotted area: (x1-x0)/step + 1 = {nq_f:.2f}; first label centre {lc[0]:.1f} vs x0 {x0} (diff {lc[0]-x0:+.1f} px)')
ly, lq = int(a.last_quarter[:4]), int(a.last_quarter[-1])
first_year = None
nq = round(nq_f)
# first quarter implied by nq and the last quarter
idx_last = ly * 4 + (lq - 1); idx_first = idx_last - (nq - 1)
fy, fq = divmod(idx_first, 4); fq += 1
log(f'=> {nq} quarters, first point {fy}-Q{fq}, last point {ly}-Q{lq}. Labels assumed to mark Q1 (March) of each year: first label is year '
    f'{fy} Q{fq} ' + ('(consistent)' if fq == 1 and abs(lc[0] - x0) < 3 else '(CHECK: first point is not at the first label)'))
quarters = []
for i in range(nq):
    yq = idx_first + i; quarters.append((yq // 4, yq % 4 + 1))
step = (x1 - x0) / (nq - 1)
ticks = [x0 + i * step for i in range(nq)]

# 4. legend swatches -> reference colours. A swatch is a solid square: a run of 8..20 non-white columns
#    of near-uniform colour that repeats unchanged 6 rows lower (text glyph strokes are 1-3 px wide or 1-2 rows tall).
def runs_on(y):
    rr, s = [], None
    for x in range(0, W + 1):
        on = x < W and nonwhite(px[x, y])
        if on and s is None: s = x
        if not on and s is not None: rr.append((s, x - 1)); s = None
    return rr
def uniform(y, s0, s1):
    cols = [px[x, y] for x in range(s0 + 1, s1)]
    return all(max(abs(c[i] - cols[0][i]) for i in range(3)) < 25 for c in cols)
refs = None
for y in range(lb, H - 8):
    cand = [(s0, s1) for s0, s1 in runs_on(y) if 8 <= s1 - s0 + 1 <= 20 and uniform(y, s0, s1)
            and uniform(y + 6, s0, s1) and all(nonwhite(px[x, y + 6]) for x in range(s0 + 1, s1))]
    if len(cand) >= 5:
        sw = cand[:5]
        refs = {}
        for band, (s0, s1) in zip(BANDS, sw):
            cx = (s0 + s1) // 2
            pts = [px[cx + dx, y + 3 + dy] for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)]
            refs[band] = tuple(int(statistics.median(p[i] for p in pts)) for i in range(3))
        log(f'legend swatches found on row {y} (x runs): {sw}')
        break
assert refs, 'legend swatches not found'
refs['white'] = (255, 255, 255)
log('reference colours:', refs)

def classify(rgb):
    d = sorted((sum((u - v) ** 2 for u, v in zip(rgb, r)) ** 0.5, kk) for kk, r in refs.items())
    (d1, k1), (d2, _) = d[0], d[1]
    if d1 > 45 or d1 > 0.6 * d2: return 'mixed'
    return k1

def unmix(rows_rgb, ca, cb, cc):
    """fraction-weighted thickness (in rows) of colour cb in mixed rows lying between pure ca (below) and
    pure cc (above): each row is modelled as a mix of its two nearest of (ca, cb, cc) and the weight of
    cb is summed."""
    tot = 0.0
    for m in rows_rgb:
        best = None
        for p, q in ((ca, cb), (cb, cc), (ca, cc)):
            v = [q[i] - p[i] for i in range(3)]; w = [m[i] - p[i] for i in range(3)]
            t = max(0.0, min(1.0, sum(v[i] * w[i] for i in range(3)) / max(1e-9, sum(x * x for x in v))))
            err = sum((p[i] + t * v[i] - m[i]) ** 2 for i in range(3))
            if best is None or err < best[0]: best = (err, p, q, t)
        _, p, q, t = best
        if p == cb: tot += 1 - t
        elif q == cb: tot += t
    return tot

out = []; colchk = []
ov = img.copy(); dr = ImageDraw.Draw(ov)
# rows scanned: from just above the 100 % row down to the last row of the filled area found at
# non-label columns (rows below it hold the x-axis tick marks, light grey ~ the 100-199 colour)
r_top, r_bot = int(row100) - 4, min(e[1] for e in edges)
log(f'rows scanned per column: {r_top}..{r_bot}')
for (yr, q), xt in zip(quarters, ticks):
    xc = min(max(round(xt), x0 + 2), x1 - 2); strip = [xc - 1, xc, xc + 1]
    mrgb = {y: tuple(sum(px[x, y][i] for x in strip) / 3 for i in range(3)) for y in range(r_top, r_bot + 1)}
    cls = {y: classify(m) for y, m in mrgb.items()}
    def rows(kk): return [y for y, v in cls.items() if v == kk]
    present = [bd for bd in BANDS if rows(bd)]
    # boundaries between consecutive PRESENT bands (bottom->top), in image rows
    bnds = {}
    for lo, up in zip(present[:-1], present[1:]):
        bnds[(lo, up)] = (max(rows(up)) + min(rows(lo))) / 2
    notes = []
    # missing band(s): only handled when a single band is missing between two present ones, or at the bottom
    share = {}
    edge_bot = max(rows(present[0])) + 0.5; edge_top = min(rows(present[-1])) - 0.5
    for bd in BANDS:
        if bd in present: continue
        i = BANDS.index(bd)
        if i == 0 and present[0] == BANDS[1]:
            # '<60' missing at the bottom: unmix rows between 0 % row and first pure '60-99' row
            seg = [mrgb[y] for y in range(int(round(row0)) , max(rows(BANDS[1])), -1) if cls[y] == 'mixed']
            th = unmix(seg, refs['white'], refs[bd], refs[BANDS[1]])
            share[bd] = th / (row0 - row100) * 100
            notes.append(f'{bd} no pure pixels: unmixed {len(seg)} mixed rows -> {th:.2f} rows')
        else:
            share[bd] = float('nan'); notes.append(f'{bd} no pure pixels: NOT RESOLVED')
    # shares of present bands from boundaries (bottom at row0, top at row100)
    pres_b = [row0] + [bnds[(lo, up)] for lo, up in zip(present[:-1], present[1:])] + [row100]
    extra_bottom = share.get('<60', 0.0) if '<60' not in present else 0.0
    for j, bd in enumerate(present):
        share[bd] = pct_of(pres_b[j + 1]) - pct_of(pres_b[j])
    if '<60' not in present and present[0] == '60-99':
        share['60-99'] -= extra_bottom          # the unmixed '<60' sliver is carved out of the bottom band
    used = (f'top(100%)={row100:.1f},' + ','.join(f'b_{lo}/{up}={bnds[(lo,up)]:.1f}' for lo, up in zip(present[:-1], present[1:]))
            + f',bottom(0%)={row0:.1f};strip_x={strip[0]}-{strip[-1]};area_edges_detected={edge_top},{edge_bot}')
    if notes: used += ';' + ';'.join(notes)
    colchk.append(((yr, q), sum(share.values()), pct_of(edge_top), pct_of(edge_bot)))
    for bd in BANDS:
        out.append([yr, f'Q{q}', bd, f'{share[bd]:.1f}', xc, used, METHOD + ('; colour-unmixed thin band' if bd not in present else ''),
                    os.path.basename(a.image), sha, a.url])
    out.append([yr, f'Q{q}', '<100', f'{share["<60"] + share["60-99"]:.1f}', xc, used, METHOD + '; derived = <60 + 60-99',
                os.path.basename(a.image), sha, a.url])
    dr.line([(xc, r_top), (xc, r_bot)], fill=(255, 0, 0), width=1)
    for yy in pres_b[1:-1]:
        dr.line([(xc - 4, yy), (xc + 4, yy)], fill=(255, 0, 255), width=2)
for gy in (row0, row100):
    dr.line([(x0 - 8, gy), (x1 + 8, gy)], fill=(0, 200, 255), width=1)
for v in lc:
    dr.line([(v, row0 + 3), (v, row0 + 9)], fill=(255, 0, 0), width=2)
ov.save(os.path.join(a.outdir, 'overlay_alfa_chart.png'))
with open(os.path.join(a.outdir, 'dof_turnoff_digitised_alfa_chart.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['year', 'quarter', 'dof_band', 'share_of_turnoff_pct_approx', 'px_x', 'px_rows_used', 'method', 'source_file', 'source_sha256', 'source_url'])
    w.writerows(out)

# ---------- checks ----------
log('')
log(f'quarters digitised: {len(quarters)} ({quarters[0][0]}-Q{quarters[0][1]} .. {quarters[-1][0]}-Q{quarters[-1][1]}), rows: {len(out)}')
val = {(r[0], r[1], r[2]): float(r[3]) for r in out}
log('(a) published numbers (ALFA/MLA Sep-2026 release text) vs digitised:')
pubs = [((2026, 'Q3', '<100'), 11.5), ((2026, 'Q3', '100-199'), 72.8)]
for (kq, pv) in pubs:
    log(f'    {kq[0]}-{kq[1]} {kq[2]:8s} digitised {val[kq]:5.1f}  published {pv:5.1f}  diff {val[kq]-pv:+.1f} pp')
for yq, pv in (((2026, 'Q3'), 15.7), ((2025, 'Q3'), 12.6)):
    d = val[(yq[0], yq[1], '200-299')] + val[(yq[0], yq[1], '300+')]
    log(f'    {yq[0]}-{yq[1]} 200+      digitised {d:5.1f}  published {pv:5.1f}  diff {d-pv:+.1f} pp')
if (2025, 'Q1', '<100') in val:
    for bd, pv in zip(['<100', '100-199', '200-299', '300+'], [20.0, 66.2, 5.1, 8.7]):
        log(f'    2025-Q1 {bd:8s} digitised {val[(2025,"Q1",bd)]:5.1f}  MLA pie {pv:5.1f}  diff {val[(2025,"Q1",bd)]-pv:+.1f} pp')
log('(b) column sums and area span (top edge should be 100 %, bottom edge 0 %):')
worst = 0
for yq, ssum, et, eb in colchk:
    sp = et - eb; worst = max(worst, abs(ssum - 100), abs(sp - 100))
    if abs(ssum - 100) > 0.5 or abs(sp - 100) > 0.5:
        log(f'    {yq[0]}-Q{yq[1]}: sum {ssum:.2f}, span {sp:.2f}  <-- outside 100±0.5')
log(f'    all {len(colchk)} columns: max |sum-100| and |span-100| = {worst:.2f} pp')
if a.mla_csv:
    mla = {}
    for r in csv.DictReader(open(a.mla_csv, encoding='utf-8')):
        mla[(int(r['year']), r['quarter'], r['dof_band'])] = float(r['share_of_turnoff_pct_approx'])
    log('(c) date alignment / agreement with the MLA-slide digitisation (bands <100, 100-199, 200-299, 300+),')
    log('    lag = ALFA quarter index shifted by L against the MLA series; RMS over the overlap:')
    def qi(y, q): return y * 4 + int(q[1]) - 1
    alf = {(qi(y, q), bd): v for (y, q, bd), v in val.items()}
    ml = {(qi(y, q), bd): v for (y, q, bd), v in mla.items()}
    for L in (-2, -1, 0, 1, 2):
        d = [alf[(i + L, bd)] - v for (i, bd), v in ml.items() if (i + L, bd) in alf]
        if d: log(f'    L={L:+d}: n={len(d)}  RMS {statistics.mean(x*x for x in d)**0.5:.2f} pp  max |diff| {max(map(abs,d)):.2f} pp')
    d0 = [(i, bd, alf[(i, bd)] - v) for (i, bd), v in ml.items() if (i, bd) in alf]
    big = sorted(d0, key=lambda t: -abs(t[2]))[:5]
    log('    largest differences at L=0: ' + '; '.join(f'{i//4}-Q{i%4+1} {bd} {dd:+.1f}' for i, bd, dd in big))
open(os.path.join(a.outdir, 'check_digitised_alfa.txt'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
print('\n'.join(rep))
