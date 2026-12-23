# Housing permits and county fertility, 1990–2025

**Interactive page:** https://lymanstone.github.io/housing-permits-county-fertility/

Does permitting more housing predict more births? This project matches county births, women ages 15–49, building permits by type of structure, and housing stock from 1990 to 2025, and then tests the link several ways. The page has three parts, with a switch at the top: the effect of homebuilding on fertility, the effect of fertility on homebuilding, and the two side by side. It shows the figures for four outcomes: the general fertility rate (GFR, births per 1,000 women ages 15–49), the crude birth rate (CBR, births per 1,000 residents), the number of births, and age-standardized fertility.

## Headline

Percent change for each 1% added to a county's housing stock, compared with other counties in the same state and year. Standard errors in parentheses.

| Outcome | Single-family, year 4 | Single-family, year 10 | 5+ units, year 4 | 5+ units, year 10 |
|---|---|---|---|---|
| GFR | +0.69\*\*\* (0.07) | +0.26\*\*\* (0.04) | −0.06 (0.11) | −0.21 (0.17) |
| CBR | +0.73\*\*\* (0.07) | +0.25\*\*\* (0.03) | +0.10 (0.08) | −0.01 (0.15) |
| Births | +1.90\*\*\* (0.09) | +1.09\*\*\* (0.05) | +0.38\*\*\* (0.09) | +0.31\*\* (0.14) |
| Age-standardized fertility | +0.54\*\*\* (0.07) | +0.23\*\*\* (0.04) | −0.12 (0.09) | −0.25 (0.15) |

\* p<0.10, \*\* p<0.05, \*\*\* p<0.01.

- Fertility rates rise where houses go up. Buildings with 5+ units show no gain overall. Where new 5+ buildings average under 15 units, the GFR does rise (+0.58% by year 7). Where they average 15 or more, it hardly moves (−0.04%).
- Births rise more than rates do, mostly because there are more women.
- The single-family effect on the GFR is about what the women living in the new houses would produce on their own (0.63% expected, 0.69% estimated). That does not show whether the births are extra. Birth rates in new houses are measured after women move in, so they already include any births the house made possible.
- Who lives there explains only part of the difference by type of home. Women in new detached houses had 49 more births per 1,000 than women in new buildings with 50 or more units. The gap is 28 when they match on age, marriage, race, education, birthplace, and local area, and 15 when they also match on bedrooms.
- When I use only the part of local permitting predicted by national building booms, the effect on fertility rates disappears. Births still rise.
- None of 16 reforms and tax deadlines was followed by a detectable gain in any of the four outcomes over the main window (years 2–8). That is weak evidence, since a typical case would need a GFR change of about 9% to stand out.

So permits for houses are good predictors of local births, but this does not show that building houses raises national fertility.

## Does it run the other way?

One response is that births signal demand to builders, so births lead to homebuilding. The second part of the page tests that. Homes permitted over five years for every 10,000 existing homes, when the measure runs 10% higher (standard errors in parentheses; averages are about 415 houses and 151 units in 5+ buildings):

| Measure | Houses | Houses, past permits weighted by year | 5+ units |
|---|---|---|---|
| GFR | +18\*\*\* (6) | −4 (4) | −27\*\*\* (5) |
| CBR | +13\*\* (5) | −5 (4) | −15\*\*\* (5) |
| Births | +29\*\*\* (7) | +13\*\*\* (4) | +2 (3) |
| Age-standardized fertility | +23\*\*\* (5) | −4 (4) | −32\*\*\* (5) |

- The rise in houses is small and fragile. It is near zero when past permits are weighted by year, without births from 2004–2011, and for whole commuting zones. It is larger (34 to 45 for the GFR) with county fixed effects.
- The number of births predicts more houses, but not once the number of women is held constant and past permits are weighted by year.
- In 874 small counties where about 86% of the yearly surprise in births is chance, 100 extra babies are followed by 8 more homes by year 4 (95% interval −13 to 28).
- House permits climb before a jump in the GFR and fall after it.
- Holding past births constant leaves the houses-to-GFR estimate about where it was (0.55% to 0.60% at year 4, against 0.58% on the same county-years without it). The estimate for 5+ units rises from about zero to about 0.2%.
- Deaths, put in place of births, "predict" the same decline in 5+ units, so that decline is not an effect of births.
- Side by side: permits for houses worth 1% of the stock are followed by a GFR 1.38% higher on average over four years. A GFR 1% higher is followed by house permits higher by 0.0025% of the stock a year. Sized by typical one-year surprises, the two are 9.2% and 3.7% of a typical surprise on the other side. Sized as 1% of an average year's permits, the order flips (0.01% and 0.30%).

This does not rule out families or builders acting on births they already expect.

## Files

- `index.html`: the interactive page. It is self-contained, with the code, the data, and d3 v7 inside it. Every figure and table has buttons to download the picture (PNG) and the data (CSV).
- `data/county_year_panel.zip`: the tidy county-year panel as a CSV, 3,139 counties × 1980–2025 (births from 1991).
- `data/panel.parquet`: the same panel with the extra columns the models use.
- `data/`: also holds the stock-by-type counts, the ACS tabulations, and the county list of reforms.
- `output/`: every estimate, as CSV files.
- `scripts/`: the pipeline.
- `page/` and `publish/`: the source of the page, and the data files it draws from.
- `raw/manifest.txt` and `raw/manifest2.txt`: addresses of most of the source files. The files themselves (about 600 MB) are not here.

### Panel columns

| Column | Meaning |
|---|---|
| `births`, `deaths` | July of the prior year through June of `year` (1991 = July 1990–June 1991) |
| `women_15_49`, `women_15_19` … `women_45_49`, `population` | Average of the July estimates that bracket the birth year |
| `gfr`, `cbr` | Births per 1,000 women ages 15–49, and per 1,000 residents |
| `age_std_fertility_ratio` | Births ÷ births expected at national age-specific rates |
| `tfr_indirect` | National TFR × that ratio |
| `housing_units` | Census estimate for July of `year` |
| `permits_1unit`, `_2unit`, `_3_4unit`, `_5plus`, `_total` | Units authorized in the calendar year (with Census imputation) |
| `bldgs_*` | Buildings authorized |
| `pct_stock_*` | 100 × units permitted ÷ prior year's housing units |
| `hpi`, `income_pc` | FHFA house price index, and BEA personal income per person |
| `in_main_sample` | 1,594 counties with 5,000+ women ages 15–49 in 1991 and permits in 90%+ of years (94% of births) |

### Result files

| File | What it holds |
|---|---|
| `x2_lp.csv`, `x8_irf.csv` | Paths before and after permits, by type of building |
| `x3_scaled.csv` | Effect per 1% of the housing stock actually added |
| `x4_agg.csv` | Commuting-zone and state versions, neighboring-county permits, and decade changes in stock |
| `x5_*.csv`, `x5b_*.csv` | Permit surges and collapses (`x5b` drops counties hit by Katrina and the Camp Fire, and is what the page uses) |
| `x6_*.csv`, `x6b_late.csv` | Reforms: synthetic controls, placebo tests, and later years |
| `x7_robust.csv`, `x8_het.csv` | Robustness checks and types of county |
| `x9_*.csv` | Births by type and age of home (ACS), and the national stock (AHS) |
| `x10_typegap.csv`, `x10_levels.csv` | What the birth gap between houses and large apartment buildings is made of (ACS) |
| `r1_irf.csv`, `r2_long.csv` | Permits by years since births rise 10%: 0–10 years, and up to 28 years (39 for 1970–2015 cohorts) |
| `r3_es.csv`, `r3_summary.csv` | Permits before and after sudden rises and drops in fertility |
| `r4_abortion.csv`, `r5_*.csv` | Births that changed because of distance to an abortion provider, or by chance |
| `r6_granger.csv`, `r6_sd.csv` | How much each side's past explains about the other |
| `r7_forward.csv` | Effect per 1% of the stock with past births held constant |
| `r8_robust.csv`, `r8_total.csv` | Five-year permit totals by specification |
| `r9_compare.csv`, `r9_avg.csv` | The two directions side by side |

In `r1`, `r2`, and `r8`, permits are in percent of the housing stock per 10% more births (0.18 = 18 homes per 10,000). In `r9` they are per 1%. In these files `lgfr`, `lcbr`, `lbirths`, and `lsfr` are the logs of the GFR, CBR, births, and age-standardized fertility. `u1`, `u2`, `u34`, and `u5` are permits for buildings with 1, 2, 3–4, and 5+ units.

## Method

- **Panel model.** The outcome is the change in the log of the outcome from the permit year to each later year. State-by-year or commuting-zone-by-year effects are removed. All permit types enter together with four years of lags. Counties are weighted by women ages 15–49, and errors are clustered by state.
- **Per 1% added.** Cumulative permits are instrumented with the first year's permits, since a good permit year usually leads to more.
- **Shocks.** Counties whose permits jumped or collapsed relative to their state are compared with same-state counties that had no such break.
- **Shift-share.** Local permits are predicted from each county's 1980s building mix and national building of each type outside the state.
- **Births to building.** The outcome is permits in later years as a share of the housing stock. The predictor is the log of the birth measure, holding constant four years of its own past and four years of permits by type, with the same fixed effects, weights, and clustering. Five-year totals divide by the average rise in births over those years, instrumented with the first year.
- **Reforms.** Each place is compared with a synthetic control. p-values come from running the same test on places without a reform.

## Things to know

- Births run July to June, and permits run by calendar year. A birth in year t+1 is the first that could follow a permit in year t.
- There is no separate full-year 1990 birth count in these files. The first full year is July 1990–June 1991.
- The 2000 and 2010 transition years come from Census evaluation files. 2010 can show a one-year blip in single counties for that reason.
- The last two or three years are provisional. In past releases they moved by about 4–8% on average per county.
- Permits are missing for about 4% of county-years, mostly rural counties with no permit system.
- Permits for 5+ units are not split by size. `permits_5plus / bldgs_5plus` gives average units per building. The page splits county-years at an average of 15 units: all of a county's 5+ units in a year go in one group, so either group can include some buildings of other sizes. The 15-unit line is my choice, not a Census category. In `output/x8_irf.csv`, `uS` is under 15 and `uL` is 15 or more. In `output/x7_robust.csv`, the `bsize` rows use that split and a three-way one (under 15, 15–29, and 30 or more).
- Boundaries follow the older counties. Connecticut's planning regions are mapped back to counties, and a few splits and mergers are pooled (Broomfield with Boulder, Alaska areas, Bedford city, and others).
- The AHS public file has no county codes, so it is only a national check. County stock comes from the censuses, Census housing unit estimates, and the ACS.

## Rerunning it

Run each script from the project folder with `python -E -X utf8 -P scripts/<name>`. With the files here you can start from the estimates:

`x2_lp.py`, `x3_scaled.py`, `x4_agg.py`, `x5_shocks.py`, `x5b_nodisaster.py`, `x6_reforms.py`, `x6b_late.py`, `x7_robust.py`, `x8_irf.py`, `r1_irf.py`, `r2_long.py`, `r3_shocks.py`, `r5_luck.py`, `r6_h2h.py`, `r7_forward.py`, `r8_robust.py` (then `r8_robust.py total`), `r9_compare.py` (then `r9_compare.py avg`), `y1_publish.py`, `y3_reverse.py`, and `y2_page.py`, which writes the page to `site/index.html`.

`r4_abortion.py` needs `access_countyxmonth.csv` from the Myers Abortion Facility Database in `raw/abortion/`, and `r0_birthhist.py` needs `VST01.xls` from USA Counties and `pe-02.csv` from Census in `raw/births80/`. Their outputs that the other scripts use are in `data/`, except the distance file.

The earlier steps need the source files. `00_hud.py`, `01_components.py`, and `02_panel.py` build the panel. `x6a_reformmap.py` maps the reform trackers to counties, and `x9_pums.py` and `x10_typegap.py` read ACS microdata. `01_components.py` also reads national age-specific birth rates, and the two ACS scripts read their microdata, from folders outside this one, so change those paths first. `t_engine.py` checks the fixed-effects code in `lib.py` against pyfixest.

They need numpy, pandas, scipy, and pyarrow. The two reform trackers and the parking tracker belong to their owners, so I left out their files and kept only the county list built from them.

## Sources

- [Census Population Estimates](https://www.census.gov/programs-surveys/popest.html): births, deaths, population by age and sex, and housing units
- [Census Building Permits Survey](https://www.census.gov/construction/bps/) and [HUD SOCDS](https://socds.huduser.gov/permits/): permits
- Decennial censuses, [American Community Survey](https://www.census.gov/programs-surveys/acs), and [American Housing Survey](https://www.census.gov/programs-surveys/ahs.html): housing stock and births by type of home
- [USA Counties](https://www.census.gov/library/publications/2011/compendia/usa-counties-2011.html): births for 1970–1990
- [Myers Abortion Facility Database](https://osf.io/8dg7r/): distance to the nearest abortion provider. The file belongs to its author, so it is not here.
- National births by race and ethnicity (NCHS) over women ages 15–49, in `data/natl_gfr_group.csv`
- [FHFA](https://www.fhfa.gov/data/hpi) house prices and [BEA](https://www.bea.gov/data/income-saving/personal-income-county-metro-and-other-areas) personal income
- UC Berkeley Othering & Belonging Institute zoning reform tracker, NAHB zoning reform tracker, and [Parking Reform Network](https://parkingreform.org/) mandates map

The page font is a subset of Lato, copyright tyPoland Lukasz Dziedzic, under the [SIL Open Font License 1.1](https://openfontlicense.org), and renamed as that license requires. The logo belongs to the Institute for Family Studies.
