# Parts prices vs the car they go on: US CPI, 2019 to 2026

## The question

In a service centre the parts line is usually the biggest number on the job card, and the
customer compares it to one thing: what the car is worth. So the question I wanted to answer
is not "did parts get more expensive" but **did parts get more expensive faster than the car
they are being fitted to, and faster than the labour that fits them?**

If parts outrun the car, every repair looks less worth doing, and the mix of work shifts
towards older cars kept alive on the cheapest possible parts. If parts outrun labour, the
parts share of the bill rises and the margin conversation changes. Both are things a parts
or service business has to price for, and neither shows up in a single inflation headline.

## The data

Four monthly consumer price indices from the US Bureau of Labor Statistics, pulled from the
BLS public API (v2 endpoint, no key needed) on **20 December 2026**. The raw API responses are
saved in `data/raw/` exactly as returned, so every number below can be rebuilt.

| Series ID | What it measures | Seasonal adjustment |
|---|---|---|
| CUSR0000SETD03 | Motor vehicle parts and equipment | Seasonally adjusted |
| CUUR0000SETD01 | Motor vehicle maintenance and repair | Not adjusted |
| CUSR0000SETA02 | Used cars and trucks | Seasonally adjusted |
| CUUR0000SA0 | All items (the general CPI) | Not adjusted |

Coverage used: January 2019 to November 2026. `CUUR0000SA0` is there as the yardstick, so a
reader can see whether parts inflation was unusual or just the general inflation of the period.

A note on the repair series: BLS did not publish a value for a number of months in 2023 to
2026 (14 of the 95 months in the window). Instead of dropping those years or inventing values,
I use a trailing 12-month mean of the index, which needs at least 9 of the 12 months to print a
point. The monthly CSV keeps the published values untouched alongside the smoothed line.

## What I did

1. Indexed every series to its own 2019 average, so four indices with different bases can be
   compared as percentage change.
2. Smoothed each with a trailing 12-month mean to take out the monthly noise and to carry the
   repair series across its unpublished months.
3. Compared the annual averages, year on year, to see when the paths separated.
4. Divided the parts index by the used-car index. That ratio is the one that matters at the
   counter: how much of a car one basket of parts costs.

Everything is in `build.py`, about 200 lines of plain Python with pandas and matplotlib.

## What I found

**1. Parts prices rose 78% since 2019. The car they go on rose 27%.**

| | Change since the 2019 average, to November 2026 |
|---|---|
| Motor vehicle parts and equipment | **+78%** |
| Motor vehicle maintenance and repair | +49% |
| All items | +31% |
| Used cars and trucks | +27% |

Parts inflation ran at roughly two and a half times the general rate. That is not a story
about inflation in general; it is specific to the parts line.

![Total price change since 2019](chart_4_total_change.png)

**2. The ratio moved 32% in seven years.** Measured in used cars, a basket of parts cost 100
in 2019 and 132 in November 2026. It did not move in a straight line: it fell to 77 in
mid-2022, when used-car prices spiked 47% in two years and parts looked cheap by comparison,
then climbed 71% from that trough as used-car prices fell back and parts kept going.

![Parts index divided by the used-car index](chart_3_parts_vs_car.png)

**3. The paths separated in 2023 and never rejoined.** In 2022 used cars and parts both rose
about 13%. From 2023 the used-car index turned negative (-7.1%, -5.9%, then -2.6% in 2026)
while parts rose 17.1%, 7.4%, 8.6% and 5.0%. Four straight years in opposite directions.

![Year-on-year change, annual averages](chart_2_annual_change.png)

**4. Labour did not lead the way.** Repair prices rose 12.5% in 2022, then cooled to 1.5% in
2024, and came back to 6.5% in 2026. Over the whole period labour rose 49% against 78% for
parts, so the parts share of a repair bill is structurally higher than it was in 2019.

![The four indices since 2019](chart_1_index.png)

**What this means if you price parts or run a workshop.** The pressure in the job card is
coming from the material, not the labour. Any pricing model that applies a single inflation
assumption to both lines has been under-pricing parts for four years. It also explains a
pattern that shows up in the workshop before it shows up in the data: customers keeping older
cars longer, and asking for the cheapest part that will fit rather than the part they would
have chosen in 2019.

## The honest limitation

The CPI is an index of what **households pay**, quality-adjusted, nationally averaged. It is
not a parts-counter price list. It blends parts sold over the counter with parts fitted in a
workshop, and it does not separate original-equipment parts from aftermarket, or one brand
from another. So this says the price of parts as a category outran the price of used cars as a
category. It cannot tell you what happened to a specific water pump, or to your own supplier's
price list, or to parts prices in Egypt rather than the United States. 2026 also covers ten
months, not twelve, so the latest year is a partial year throughout.

## Files

| File | What it is |
|---|---|
| `build.py` | Rebuilds every number and chart from the raw API responses |
| `data/raw/bls_*.json` | The four BLS API responses, unedited |
| `us_autoparts_prices_vs_used_cars_2019_2026.csv` | Monthly long format: value, index (2019 = 100), 12-month trailing index |
| `chart_1_index.png` | The four indices since 2019 |
| `chart_2_annual_change.png` | Year-on-year change, annual averages |
| `chart_3_parts_vs_car.png` | The parts index divided by the used-car index |
| `chart_4_total_change.png` | Total change since 2019, all four series |

To rebuild: `pip install pandas matplotlib` then `python build.py`. It reads only the files in
`data/raw/`, makes no network calls, and takes about a second.

## Data source

US Bureau of Labor Statistics, CPI series CUSR0000SETD03, CUUR0000SETD01, CUSR0000SETA02 and
CUUR0000SA0, retrieved 20 December 2026 from the BLS public API:
`https://api.bls.gov/publicAPI/v2/timeseries/data/<series id>?startyear=2019&endyear=2026`

Public data. Nothing personal or private in this repository.
