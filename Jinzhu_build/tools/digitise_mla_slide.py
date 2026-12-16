"""Pixel-digitise the MLA slide 'Quarterly turnoff by length of Days on Feed' (Slide1-1.jpg):
a 100 % stacked area chart, Sep-14 .. Mar-25, 4 bands (0-100, 100-199, 200-299, 300+ DOF).

usage:  python -I digitise_mla_slide.py IMAGE OUT_DIR [--url URL] [--pie 20.0,66.2,5.1,8.7]
writes: OUT_DIR/dof_turnoff_digitised_mla_slide.csv
        OUT_DIR/check_digitised_mla_slide.txt   (calibration + checks)
        OUT_DIR/overlay_mla_slide.png            (sampled columns + detected boundaries)

Method (all programmatic, nothing read by eye):
 1. y calibration: the 11 horizontal gridlines (0 %..100 % every 10 %) show as short light-grey stubs
    just left of the plot area. Row profile of darkness over the stub columns -> local maxima -> 11 rows;
    least-squares line pct -> row. 0 % and 100 % rows come from that fit.
 2. x ticks: the category labels (Sep-14 .. Mar-25) are rotated text below the plot. Column profile of
    darkness in the label band -> clusters of text columns -> darkness-weighted centre of each cluster.
    The number of clusters must equal the number of quarters (43). Cross-check: linear spacing between
    the left and right edges of the plotted area.
 3. Band reference colours: median RGB of the legend swatches (found as the 4 dark/saturated squares
    in the legend row).
 4. Each column: a 3-px-wide strip centred on the tick (clipped to the plot area at the two ends);
    each row's strip-mean RGB is classified to the nearest reference colour (or 'mixed' if the distance
    to the nearest reference exceeds a threshold, or the nearest-to-second-nearest ratio is ambiguous).
    Boundary between two adjacent bands = midpoint between the last pure row of the lower band and the
    first pure row of the upper band. Shares = boundary distances / (row(0 %) - row(100 %)).
"""
import sys, csv, hashlib, os, argparse, statistics
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('image'); ap.add_argument('outdir')
ap.add_argument('--url', default='https://www.beefcentral.com/wp-content/uploads/2025/07/Slide1-1.jpg')
ap.add_argument('--pie', default='20.0,66.2,5.1,8.7')
ap.add_argument('--published', default='', help='published 2025-Q1 values for check (c), same order')
a = ap.parse_args()

img = Image.open(a.image).convert('RGB'); W, H = img.size
gray = img.convert('L')
px = img.load(); gp = gray.load()
sha = hashlib.sha256(open(a.image, 'rb').read()).hexdigest()
rep = []
def log(*s): rep.append(' '.join(str(x) for x in s))

BANDS = ['<100', '100-199', '200-299', '300+']          # bottom -> top
NAMES = {'<100': 'green 0-100 DOF', '100-199': 'yellow 100-199 DOF', '200-299': 'grey 200-299 DOF', '300+': 'red 300 or more DOF'}

# ---------- plot area: bounding box of non-white pixels in the chart region (left half of slide) ----------
def nonwhite(p): return sum(p) < 690
# coarse search window: chart occupies roughly x 60..900, y 120..560 on this 1280x720 slide
X0s, X1s, Y0s, Y1s = int(W*0.05), int(W*0.70), int(H*0.16), int(H*0.78)
ymid = (Y0s + Y1s)//2
# the filled area is the longest run of columns that are non-white on three rows
runs, s = [], None
for x in range(X0s, X1s + 1):
    on = x < X1s and nonwhite(px[x, ymid]) and nonwhite(px[x, ymid+20]) and nonwhite(px[x, ymid-20])
    if on and s is None: s = x
    if not on and s is not None: runs.append((s, x-1)); s = None
ax0, ax1 = max(runs, key=lambda r: r[1]-r[0])
log(f'plotted area x range (non-white run at rows {ymid-20},{ymid},{ymid+20}): {ax0}..{ax1}')

# ---------- 1. y calibration from gridline stubs left of the plot area ----------
# vertical extent of the filled area (non-white rows in a column just inside the left edge)
vtop = vbot = ymid                      # contiguous non-white run through the middle row
while vtop > 0 and nonwhite(px[ax0 + 3, vtop - 1]): vtop -= 1
while vbot < H - 1 and nonwhite(px[ax0 + 3, vbot + 1]): vbot += 1
log(f'filled area rows at x={ax0+3}: {vtop}..{vbot}')
stub_cols = range(ax0-4, ax0)
prof = {y: sum(255 - gp[x, y] for x in stub_cols) for y in range(vtop-4, vbot+5)}
peaks = [y for y in prof if prof[y] > 40 and prof[y] >= prof.get(y-1, 0) and prof[y] > prof.get(y+1, 0)]
# merge peaks closer than 4 px (keep the strongest)
grid = []
for y in sorted(peaks):
    if grid and y - grid[-1] < 4:
        if prof[y] > prof[grid[-1]]: grid[-1] = y
    else: grid.append(y)
log('gridline stub columns', f'{stub_cols.start}..{stub_cols.stop-1}', 'peak rows:', grid)
if len(grid) != 11:
    log('WARNING: expected 11 gridlines, found', len(grid))
pcts = [100 - 10*i for i in range(len(grid))]                 # top row = 100 %
n = len(grid); mx = sum(pcts)/n; my = sum(grid)/n
b = sum((p-mx)*(g-my) for p, g in zip(pcts, grid)) / sum((p-mx)**2 for p in pcts)
c = my - b*mx
row0, row100 = c, c + 100*b
resid = [g - (c + b*p) for p, g in zip(pcts, grid)]
log(f'y fit: row = {c:.2f} + {b:.4f}*pct  -> row(0%)={row0:.2f}, row(100%)={row100:.2f}, px per pp={-b:.3f}, max |resid|={max(abs(r) for r in resid):.2f} px')
def pct_of(row): return (row0 - row) / (row0 - row100) * 100

# ---------- 2. x ticks from label centres ----------
lab_top, lab_bot = int(round(row0)) + 4, int(round(row0)) + 62
colprof = [sum(255 - gp[x, y] for y in range(lab_top, lab_bot)) for x in range(W)]
clusters, s = [], None
for x in range(ax0 - 15, ax1 + 15):
    on = colprof[x] > 300
    if on and s is None: s = x
    if not on and s is not None: clusters.append((s, x-1)); s = None
clusters = [cl for cl in clusters if cl[1] - cl[0] >= 4]
centres = [sum(x*colprof[x] for x in range(c0, c1+1)) / sum(colprof[x] for x in range(c0, c1+1)) for c0, c1 in clusters]
quarters = []
y_, q_ = 2014, 3
while (y_, q_) <= (2025, 1):
    quarters.append((y_, q_)); q_ += 1
    if q_ == 5: q_ = 1; y_ += 1
log(f'label band rows {lab_top}..{lab_bot}; text clusters found: {len(centres)}; quarters Sep-14..Mar-25: {len(quarters)}')
if len(centres) != len(quarters): print(chr(10).join(rep)); print(clusters)
assert len(centres) == len(quarters), 'tick count != quarter count'
lin = [ax0 + i*(ax1-ax0)/(len(quarters)-1) for i in range(len(quarters))]
dev = [cx - lx for cx, lx in zip(centres, lin)]
log(f'label centres vs linear spacing between area edges ({ax0}..{ax1}, step {(ax1-ax0)/(len(quarters)-1):.3f}): '
    f'mean diff {statistics.mean(dev):+.2f} px, max |diff| {max(abs(d) for d in dev):.2f} px')
# Tick x used for sampling: linear spacing between the first and last plotted columns. In an Excel
# area chart with the axis 'on tick marks' the area's left/right edges ARE the first/last data points,
# so this is the most direct estimate; the label centres (rotated text, offset by the glyph baseline)
# serve as the count check (43) and agree within the max |diff| logged above.
ticks = [round(lx) for lx in lin]
log('tick x used (linear spacing):', ticks)

# ---------- 3. reference colours from legend swatches ----------
leg_row = None
for y in range(int(row0) + 60, H - 40):
    sat = [x for x in range(ax0, W - 300) if max(px[x, y]) - min(px[x, y]) > 60 or sum(px[x, y]) < 330]
    if len(sat) > 25: leg_row = y; break
# swatch = run of >=8 coloured columns on that row (text glyphs are thinner); take the middle 3x3 of each
sw, s = [], None
for x in range(ax0, W - 300):
    p = px[x, leg_row + 4]
    on = max(p) - min(p) > 60 or sum(p) < 330
    if on and s is None: s = x
    if not on and s is not None:
        if x - s >= 8: sw.append((s, x-1))
        s = None
refs = {}
for band, (s0, s1) in zip(BANDS, sw[:4]):
    cx = (s0 + s1)//2; pts = [px[cx+dx, leg_row+4+dy] for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)]
    refs[band] = tuple(int(statistics.median(p[i] for p in pts)) for i in range(3))
refs['white'] = (255, 255, 255)
log('legend swatches (x runs) at row', leg_row + 4, ':', sw[:4]); log('reference colours:', refs)
assert len(refs) == 5, 'legend swatches not found'

def classify(rgb):
    d = sorted((sum((u-v)**2 for u, v in zip(rgb, r))**0.5, k) for k, r in refs.items())
    (d1, k1), (d2, k2) = d[0], d[1]
    if d1 > 45 or d1 > 0.6*d2: return 'mixed'
    return k1

# ---------- 4. sample each column ----------
rows_out = []
ov = img.copy(); dr = ImageDraw.Draw(ov)
r_top, r_bot = int(round(row100)) - 3, int(round(row0)) + 3
colsums = []
for (yr, q), x in zip(quarters, ticks):
    # 3-px strip centred on the tick, shifted inwards at the two ends so that it stays inside the
    # plotted area and off its anti-aliased first/last column (ax0, ax1)
    lo_ok, hi_ok = ax0 + 1, ax1 - 1
    xc = min(max(x, lo_ok + 1), hi_ok - 1)
    strip = [xc - 1, xc, xc + 1]
    cls = {}
    for y in range(r_top, r_bot + 1):
        m = tuple(sum(px[xx, y][i] for xx in strip)/len(strip) for i in range(3))
        cls[y] = classify(m)
    def rows(k): return [y for y, v in cls.items() if v == k]
    bnd = {}
    # top of chart (100 %): first pure red row below white; bottom (0 %): last pure green row
    order = BANDS[::-1]                       # top -> bottom in image coordinates
    for upper, lower in zip(order[:-1], order[1:]):
        up, lo = rows(upper), rows(lower)
        if not up or not lo:
            bnd[(upper, lower)] = None; continue
        bnd[(upper, lower)] = (max(up) + min(lo)) / 2   # midpoint of the mixed pixels between pure runs
    tops = rows('300+'); bots = rows('<100')
    edge_top = (min(tops) - 0.5) if tops else None; edge_bot = (max(bots) + 0.5) if bots else None
    # band shares from calibrated rows (0 % / 100 % from the gridline fit)
    if None in bnd.values():
        seq = ''.join({'<100': 'G', '100-199': 'Y', '200-299': 'K', '300+': 'R', 'white': 'w', 'mixed': '?'}[cls[y]] for y in range(r_top, r_bot + 1))
        print(chr(10).join(rep)); print('FAILED column', yr, q, x, strip, seq); sys.exit(1)
    b_rk = bnd[('300+', '200-299')]; b_ky = bnd[('200-299', '100-199')]; b_yg = bnd[('100-199', '<100')]
    shares = {
        '<100': pct_of(b_yg) - 0, '100-199': pct_of(b_ky) - pct_of(b_yg),
        '200-299': pct_of(b_rk) - pct_of(b_ky), '300+': 100 - pct_of(b_rk)}
    colsums.append(((yr, q), sum(shares.values()), pct_of(edge_top) if edge_top else None, pct_of(edge_bot) if edge_bot else None))
    used = (f'top(100%)={row100:.1f},b_300/200-299={b_rk:.1f},b_200-299/100-199={b_ky:.1f},'
            f'b_100-199/<100={b_yg:.1f},bottom(0%)={row0:.1f};strip_x={strip[0]}-{strip[-1]};'
            f'area_edges_detected={edge_top},{edge_bot}')
    for band in BANDS:
        rows_out.append([yr, f'Q{q}', band, f'{shares[band]:.1f}', x, used,
                         'pixel-digitised from MLA slide, approximate ±1–2 pp',
                         os.path.basename(a.image), sha, a.url])
    # overlay
    dr.line([(x, r_top), (x, r_bot)], fill=(0, 0, 255), width=1)
    for yy in (b_rk, b_ky, b_yg):
        dr.line([(x-4, yy), (x+4, yy)], fill=(255, 0, 255), width=2)
for gy in (row0, row100):
    dr.line([(ax0-8, gy), (ax1+8, gy)], fill=(0, 200, 255), width=1)
for cx in centres:
    dr.line([(cx, row0+2), (cx, row0+8)], fill=(255, 0, 0), width=1)   # label centres (red ticks)
ov.save(os.path.join(a.outdir, 'overlay_mla_slide.png'))

out_csv = os.path.join(a.outdir, 'dof_turnoff_digitised_mla_slide.csv')
with open(out_csv, 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['year', 'quarter', 'dof_band', 'share_of_turnoff_pct_approx', 'px_x', 'px_rows_used', 'method', 'source_file', 'source_sha256', 'source_url'])
    w.writerows(rows_out)

# ---------- checks ----------
log('')
log(f'quarters digitised: {len(quarters)} (Sep-14 .. Mar-25), rows: {len(rows_out)}')
last = {r[2]: float(r[3]) for r in rows_out if (r[0], r[1]) == (2025, 'Q1')}
pie = dict(zip(BANDS, [float(v) for v in a.pie.split(',')]))
log('(a) Mar-25 column vs pie "Turnoff – Q1 2025":')
for bnd_ in BANDS:
    log(f'    {bnd_:8s} digitised {last[bnd_]:5.1f}  pie {pie[bnd_]:5.1f}  diff {last[bnd_]-pie[bnd_]:+.1f} pp')
log(f'    max |diff| = {max(abs(last[k]-pie[k]) for k in BANDS):.1f} pp')
log('(b) column sums (shares sum by construction from the 0/100 % calibration; the independent check is the detected')
log('    area edges: top edge should be at 100 %, bottom edge at 0 %; sum = 100 - (top-edge shortfall) - (bottom-edge offset)):')
worst = 0
for (yq, ssum, et, eb) in colsums:
    indep = (et - eb) if (et is not None and eb is not None) else float('nan')
    worst = max(worst, abs(ssum - 100), abs(indep - 100))
    flag = '' if abs(indep - 100) <= 0.5 else '  <-- outside 100±0.5'
    log(f'    {yq[0]}-Q{yq[1]}: sum of shares {ssum:6.2f}; area span by detected edges {indep:6.2f} %'
        f' (top edge {et:6.2f} %, bottom edge {eb:5.2f} %){flag}')
log(f'    max |column sum - 100| (both measures) = {worst:.2f} pp')
if a.published:
    pub = dict(zip(BANDS, [float(v) for v in a.published.split(',')]))
    log('(c) 2025 Q1 digitised vs published row in dof_turnoff.csv:')
    for bnd_ in BANDS:
        log(f'    {bnd_:8s} digitised {last[bnd_]:5.1f}  published {pub[bnd_]:5.1f}  diff {last[bnd_]-pub[bnd_]:+.1f} pp')
open(os.path.join(a.outdir, 'check_digitised.txt'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
print('\n'.join(rep))
