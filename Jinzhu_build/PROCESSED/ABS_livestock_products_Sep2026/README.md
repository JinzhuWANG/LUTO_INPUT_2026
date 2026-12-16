# Beef and veal produced, by year

`process_ABS_livestock_products_Sep2026.py` sums the quarterly ABS series by calendar year (CY: Mar, Jun, Sep and Dec
quarters of the year) and financial year (FY t: Sep and Dec of t-1, Mar and Jun of t). Only complete years are written.

| Item | Series | Unit |
|---|---|---|
| beef produced (cattle excl. calves) | A117733801R | t carcass weight |
| veal produced (calves) | A117733887R | t carcass weight |
| beef and veal produced | the sum of the two | t carcass weight |
| cattle slaughtered (excl. calves) | Table 3 | head |
| calves slaughtered | Table 4 | head |

- Output: `abs_beef_veal_production.csv` (YEAR, BASIS, ITEM, VALUE, UNIT) and `abs_beef_veal_production.png`.
- Used in step 5 of `PROCESSED/Feedlot_gain_share/`: CY2010 beef and veal is 2,128,598 t.
