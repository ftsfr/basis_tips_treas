# TIPS-Treasury Basis

Daily spread between the riskless rate implied by TIPS and the yield on nominal Treasuries, at 2, 5, 10 and 20 years, from July 2004 to May 2025.

**Replication.** It replicates the TIPS-Treasury columns of Table 1 in Siriwardane, Sunderam and Wallen (2025): the mean, median, standard deviation, minimum and maximum match the published numbers to within rounding, at all four tenors (see the [replication notes](docs_src/replication_notes.md#comparison-with-the-paper)).

## What you get

| File in `_data/` | Content |
|---|---|
| `ftsfr_tips_treasury_basis.parquet` | Daily spread in basis points: `arb_2`, `arb_5`, `arb_10`, `arb_20` |

Columns: `unique_id` (the tenor), `ds` (date) and `y` (spread).

## Quickstart

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and a Bloomberg Terminal, open on the same computer.

```bash
uv tool install chartbook-cli  # once, for every project
git clone https://github.com/ftsfr/basis_tips_treas.git
cd basis_tips_treas
BLOOMBERG_TERMINAL_OPEN=1 uv run --extra bloomberg doit
```

In PowerShell, the last line is `$env:BLOOMBERG_TERMINAL_OPEN=1; uv run --extra bloomberg doit`.

The files are written to `_data/`, and a site with charts and documentation to `docs/index.html`.
Later, `uv run doit` rebuilds from the Bloomberg files in `_data/` without a terminal.

### Check that your data match ours

To match the data used on the current version of the FTSFR website, run:

```bash
uv run chartbook lock --check
```

It compares your files with the hashes in `chartbook.lock`. They match if every line has a ✓: `exact match`, or
`rows match through <date>` if your pull has newer rows. A ✗ names the dates that differ, for example because the source
has revised its data.

## Before you use the data

- **The spread is signed.** Positive means that TIPS are cheap relative to nominal Treasuries. Siriwardane, Sunderam and Wallen report absolute values.
- **`arb_2` has a seasonal pattern.** It falls early in every year, most likely because TIPS follow a CPI that is not seasonally adjusted. This is not evidence of a change in arbitrage conditions.
- **Treat `arb_2` in 2004 with care.** The Fed's 2-year TIPS yields of that year can be extrapolated.
- **Days without a swap quote are missing.** Nothing is filled.

## Method

```
TIPS-implied rate = 10000 × (exp(r_real + ln(1 + π)) - 1)
spread            = TIPS-implied rate - 10000 × (exp(y) - 1)
```

`r_real` is the zero-coupon TIPS yield, `π` the inflation swap rate and `y` the zero-coupon Treasury yield. The Fed's yields are converted to annual compounding, the convention of the swap rate.

## Data sources

- **Federal Reserve:** zero-coupon yields of nominal Treasuries and TIPS
- **Bloomberg:** inflation swap rates

## References

- Siriwardane, E., A. Sunderam, and J. Wallen (2025). "Segmented Arbitrage." *Journal of Finance* 80(5), 2543-2590.
- Fleckenstein, M., F. Longstaff, and H. Lustig (2014). "The TIPS-Treasury Bond Puzzle." *Journal of Finance*.

## More

- [Documentation of each file](docs_src/dataframes/): what it holds and how it is computed
- [Replication notes](docs_src/replication_notes.md): the method in detail, comparisons with the papers, and limits of the data
- [Changelog](CHANGELOG.md): changes to the data
