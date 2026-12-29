Daily spread between the riskless rate implied by inflation-protected Treasuries (TIPS) and the yield of nominal Treasuries, at 2, 5, 10 and 20 years, July 2004 to May 2025. The measure follows Siriwardane, Sunderam, and Wallen (2025). The yields come from the Federal Reserve and the inflation swap rates from Bloomberg.

## Columns

| Column | Description |
|---|---|
| `unique_id` | Tenor in years: `arb_2`, `arb_5`, `arb_10`, `arb_20` |
| `ds` | Date |
| `y` | TIPS-implied rate minus nominal Treasury yield, in basis points a year, signed |

## Before you use it

- **The spread is signed.** Above zero, TIPS are cheap relative to nominal Treasuries. Below zero, they are expensive. The paper reports absolute values.
- **`arb_2` has a seasonal pattern:** on average -3 basis points in March and 32 in September (2010-2024). The likely reason is that TIPS follow a price index that is not seasonally adjusted. It is weaker at 5 years and small at 10 and 20.
- **Treat `arb_2` in 2004 with care.** It rests on TIPS yields that the authors of the Fed's curve do not report themselves.
- **A few swap quotes look stale or wrong and are kept:** the 10-year from 2004-09-16 to 2004-10-19, the 5-year on 2007-08-24 and 2007-08-27, and the 10-year on 2007-08-27.

## How it is built

**Data.** Zero-coupon yields from the smooth curves that the Fed fits every day to the prices of nominal Treasuries and of TIPS, as published, and the rates of zero-coupon inflation swaps. A day needs all three. A day without a swap quote is missing, not filled (21 to 92 days by tenor).

**The trade.** A zero-coupon TIPS pays a known real amount, plus inflation. An inflation swap exchanges that inflation for a fixed rate $\pi$. Together they pay a known number of dollars, like a nominal Treasury.

**TIPS-implied rate.** The Fed's yields are continuously compounded and the swap rate is compounded once a year. With the real yield $r$ of TIPS, as decimals:

$$
R = e^{r} (1 + \pi) - 1
$$

**Spread.** The nominal Treasury yield $n$ is put on annual compounding too. In basis points:

$$
y = 10000 \left[ R - \left( e^{n} - 1 \right) \right]
$$

## How close it is to the paper

For January 2010 to February 2020, the mean, median, standard deviation, minimum and maximum of the absolute spread match Table 1 of the paper to within rounding, at all four tenors. The [replication notes](../replication_notes.md) have the comparison and the doubtful quotes.

## References

- Siriwardane, E., A. Sunderam, and J. Wallen (2025). "Segmented Arbitrage." *Journal of Finance* 80(5), 2543-2590.
- Fleckenstein, M., F. Longstaff, and H. Lustig (2014). "The TIPS-Treasury Bond Puzzle." *Journal of Finance*.
- The Fed's curves: Gürkaynak, Sack, and Wright, FEDS working papers 2006-28 (nominal) and 2008-05 (TIPS).
