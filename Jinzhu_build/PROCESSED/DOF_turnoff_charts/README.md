# Turnoff by days on feed: digitised

`process_DOF_turnoff_charts.py` runs the two digitisers on the RAW images:
- `digitise_mla_slide.py` (MLA slide, Sep-14 to Mar-25);
- `digitise_alfa_chart.py` (ALFA chart, Mar-15 to Sep-26).

Both were written by Denethor for the review and are used unchanged; their docstrings give the method in full.

**Method.**
- The plot box and the y scale (0-100 %) are found from the axis labels, and the quarter positions from the year
  labels.
- Each quarter's column is read 3 px wide; each band's height is the run of pixels nearest its legend colour. The
  thin '<60' band is found by colour unmixing where it has no pure pixels.
- The precision is about +-1 percentage point.

**Checks** (`check_digitised.txt`, `check_digitised_alfa.txt`; the overlays show every boundary read):
- the slide's last quarter against its own pie 'Turnoff - Q1 2025' (20.0 / 66.2 / 5.1 / 8.7 %);
- the ALFA chart's Sep-26 quarter against the release text (11.5 / 72.8 / 15.7 %);
- the two charts against each other over Mar-15 to Mar-25: RMS 0.22 pp at zero lag, and 2.8 pp at one quarter off,
  which confirms the date alignment.

| File | Content |
|---|---|
| `dof_turnoff_digitised_mla_slide.csv`, `dof_turnoff_digitised_alfa_chart.csv` | year, quarter, band, share of turnoff (%), the pixels read, the source file, sha256 and URL. The ALFA table also has the band '<100' = <60 + 60-99 |
| `overlay_*.png`, `check_*.txt` | the visual and numerical checks |

The values are identical to the review's digitised tables.

Used in step 3 of `PROCESSED/Feedlot_gain_share/`: the annual mean of the quarters, ALFA for 2015-2025 and MLA for
2014.
