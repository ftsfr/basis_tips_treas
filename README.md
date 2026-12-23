# TIPS-Treasury Basis

TIPS-Treasury arbitrage spread measuring relative value between TIPS and nominal Treasuries.

## Overview

The TIPS-implied risk-free rate is:

```
TIPS-implied RF = 10000 × (exp(r_real + ln(1 + π)) - 1)
```

Where:
- r_real: TIPS real yield (continuously compounded, decimal)
- π: Inflation swap rate (compounded annually, decimal)

The arbitrage spread is, in basis points:
```
Arb = TIPS-implied RF - 10000 × (exp(y) - 1)
```

where y is the nominal zero-coupon Treasury yield (`SVENY`, continuously compounded).

Both Fed yields are converted to annual compounding, the convention of the swap rate.
Subtracting `SVENY` as published would make the spread too high by about y²/2: 8 bp at a
yield of 4%, and 3 to 7 bp on average in this sample, depending on the tenor.

## Interpretation

- **Positive spread**: TIPS appear cheap relative to nominal Treasuries
- **Negative spread**: TIPS appear expensive

The file holds **signed** spreads. Siriwardane, Sunderam and Wallen report absolute values.

## Tenors

- 2-year (arb_2)
- 5-year (arb_5)
- 10-year (arb_10)
- 20-year (arb_20)

## Comparison with the paper

Absolute spreads in basis points, January 2010 to February 2020. The paper's numbers are
from Table 1 (p. 61) of HBS Working Paper 24-030, a working paper version of the article.
`_output/tips_treasury_summary.csv` is written by `src/generate_figures.py`.

| Tenor | Source | Mean | p50 | Std. Dev | Min | Max | AR1 | N |
|---|---|---|---|---|---|---|---|---|
| 2Y | here | 21 | 23 | 12 | 0 | 54 | 0.970 | 2,506 |
| 2Y | paper | 21 | 23 | 12 | 0 | 54 | 0.968 | 2,541 |
| 5Y | here | 19 | 20 | 8 | 0 | 56 | 0.981 | 2,541 |
| 5Y | paper | 19 | 20 | 8 | 0 | 56 | 0.981 | 2,541 |
| 10Y | here | 25 | 25 | 7 | 1 | 40 | 0.976 | 2,541 |
| 10Y | paper | 25 | 25 | 7 | 1 | 40 | 0.976 | 2,541 |
| 20Y | here | 26 | 26 | 8 | 1 | 47 | 0.974 | 2,541 |
| 20Y | paper | 26 | 26 | 8 | 1 | 47 | 0.974 | 2,541 |

Until December 2026 our summary table used signed spreads and printed 0 for a negative
minimum. For the 2-year it showed a mean of 20 and a standard deviation of 14, and hid 304
negative days. The data file was not affected.

## Missing and doubtful quotes

- **Missing swap quotes stay missing.** From July 2004 to May 2025 there is a Fed yield but
  no swap quote on 92 days for the 2-year, 55 for the 5-year, 21 for the 10-year and 57 for
  the 20-year. Most are in 2004 and 2005: 34 of them, for every tenor but the 10-year, are
  one gap from 2004-09-17 to 2004-11-04. The papers appear to fill such days. Fleckenstein, Longstaff
  and Lustig say so (appendix), and the 2,541 days of Siriwardane, Sunderam and Wallen for
  the 2-year imply it: we have 35 fewer, and carrying the last quote forward gives all the
  numbers of their Table 1. We leave them missing, because a filled day is not an
  observation.
- **A frozen 10-year quote.** The 10-year swap quote is 2.720 from 2004-09-16 to 2004-09-24
  and 2.715 from 2004-09-27 to 2004-10-19. On those 23 days `arb_10` moves only with the
  Fed's yields.
- **Odd quotes.** On 2007-08-24 and 2007-08-27 the 5-year swap quote falls by about 0.25 to
  0.3 percentage points and then returns, so `arb_5` is 27 and 23 bp instead of about 50.
  On 2007-08-27 the 10-year quote jumps, and `arb_10` is 54 bp instead of about 36. We keep
  them: Fleckenstein, Longstaff and Lustig describe no filter, and the outlier filter of
  Siriwardane, Sunderam and Wallen (Internet Appendix A.1.9) is for other trades.
- **The 2-year before 2005.** Gürkaynak, Sack and Wright (2010; FEDS 2008-05, p. 14) do not
  report TIPS yields under five years before the end of 2004, because the curve would at
  times be extrapolated beyond the bonds outstanding. The Fed's file has them, and the 74
  values of `arb_2` in 2004 use them. Treat them with care.

## A seasonal pattern in the short tenors

`arb_2` falls early in every year. In 2010-2024 its average is -3 bp in March and 32 bp in
September, and nearly all its negative days are between January and May. The range between
the lowest and highest month is 35 bp for the 2-year, 13 for the 5-year, 8 for the 10-year
and 5 for the 20-year.

TIPS are indexed to the CPI that is not seasonally adjusted. Gürkaynak, Sack and Wright
(FEDS 2008-05, pp. 13-14) explain that TIPS yields therefore vary with the season of the
quote date and of the maturity date, and that this matters at short maturities. Their curve
smooths the differences between maturity months; the movement over the year is still in it.
Siriwardane, Sunderam and Wallen (HBS Working Paper 24-030) describe no adjustment, and we
make none. Our reading, which we have not tested with CPI data, is that this explains most of
the pattern: the range shrinks roughly in proportion to maturity, as a seasonal in the price
level would. The yearly movement of `arb_2` is therefore not good evidence of a change in
arbitrage conditions.

## Data Sources

- **Federal Reserve**: Zero-coupon Treasury yields (GSW model)
- **Federal Reserve**: Zero-coupon TIPS yields
- **Bloomberg**: Treasury inflation swaps

## Outputs

- `ftsfr_tips_treasury_basis.parquet`: Daily arbitrage spreads for all tenors

## Requirements

- Bloomberg Terminal (for inflation swaps)
- Python 3.12, which uv installs if it is missing

## Setup

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). On the first run it installs Python and every
   package, at the versions in `uv.lock`
2. Run pipeline: `uv run doit`

To pull from Bloomberg, open the Bloomberg Terminal on the same computer and run

```bash
BLOOMBERG_TERMINAL_OPEN=1 uv run --extra bloomberg doit
```

In PowerShell: `$env:BLOOMBERG_TERMINAL_OPEN=1; uv run --extra bloomberg doit`. This overwrites the Bloomberg files in
`_data`. It also installs `xbbg` 0.7.7 and Bloomberg's `blpapi`. Without the setting, `uv run doit` uses the files in
`_data` and does not contact Bloomberg.

`uv run pytest src` runs the tests. They use made-up numbers and need no data and no network.

## Academic References

### Primary Papers

- **Fleckenstein, Longstaff, and Lustig (2014)** - "The TIPS-Treasury Bond Puzzle"
  - Journal of Finance
  - Documents persistent mispricing between TIPS and nominal Treasuries

- **Siriwardane, Sunderam, and Wallen (2025)** - "Segmented Arbitrage"
  - Journal of Finance 80(5), 2543-2590, [doi:10.1111/jofi.13469](https://doi.org/10.1111/jofi.13469)
  - Links TIPS-Treasury basis to financial constraints
  - Source of the method here: the Fed's zero-coupon curves and inflation swaps at 2, 5, 10
    and 20 years
  - The Internet Appendix (October 2023, eq. A.7, p. 7) writes the spread as the TIPS yield plus
    the swap rate minus the Treasury yield. The Fed's yields and the swap rate have
    different compounding, so adding them as quoted gives a spread about 2 bp too high on
    average (mostly between 0 and 5 bp). We compound exactly.

### Key Findings of Fleckenstein, Longstaff, and Lustig

These are results for 29 matched pairs of bonds from July 2004 to November 2009, not for
the constant-maturity series in this repository. On the same dates our four tenors average
29 to 49 bp.

- Mispricing can exceed $20 per $100 notional
- Average mispricing is 54.5 basis points, can exceed 200 bps
- Slow-moving capital explains persistence of arbitrage
