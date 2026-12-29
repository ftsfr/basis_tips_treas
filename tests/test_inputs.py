"""The three pulled files: units, dates, and levels that are known."""

import numpy as np
import pandas as pd
import pytest

TENORS = [2, 5, 10, 20]


def test_dates_are_weekdays_in_order(tips, nominal, swaps):
    for df in (tips, nominal, swaps):
        assert df.index.is_monotonic_increasing and df.index.is_unique
        assert df.index.dayofweek.max() <= 4
    assert tips.index.min() == pd.Timestamp("1999-01-04")  # the start of the Fed's TIPS curve


def test_both_fed_curves_are_there_on_the_same_days(tips, nominal):
    """A lost file or a wrong number of header lines would leave gaps."""
    days = nominal.loc["2004-07-21":, "SVENY10"].dropna().index
    assert days.isin(tips.index).mean() > 0.999
    per_year = days.to_series().groupby(days.year).size().loc[2005:2024]
    assert per_year.between(247, 253).all()


@pytest.mark.parametrize("tenor", TENORS)
def test_nominal_minus_real_yield_is_the_breakeven_of_the_fed(tips, nominal, tenor):
    """
    The TIPS file has the Fed's own breakeven, from the nominal curve.

    So the two files have the same units, compounding, days, and tenors.
    """
    ours = nominal[f"SVENY{tenor:02d}"] - tips[f"TIPSY{tenor:02d}"]
    gap = (ours - tips[f"BKEVEN{tenor:02d}"]).loc["2004-07-21":].dropna().abs()
    assert len(gap) > 5_000
    assert gap.max() < 0.02  # the Fed revises the nominal curve a little


def test_real_yields_on_known_days(tips):
    """In percent. The 10-year is lowest in the summer of 2021, near -1.2 on Treasury's curve."""
    assert tips["TIPSY10"].idxmin().strftime("%Y-%m") == "2021-08"
    assert tips["TIPSY10"].min() == pytest.approx(-1.17, abs=0.1)
    assert tips.loc["2000-01", "TIPSY10"].mean() > 4  # the first years, before TIPS were liquid
    assert tips.loc["2023-10", "TIPSY10"].mean() == pytest.approx(2.4, abs=0.2)


def test_inflation_swaps_on_known_days(swaps):
    """In percent a year. Deflation is priced after Lehman, high inflation in March 2022."""
    assert swaps[2].idxmin() == pd.Timestamp("2008-12-10") and swaps[2].min() < -3
    assert swaps[2].idxmax().strftime("%Y-%m") == "2022-03" and 4 < swaps[2].max() < 6
    # Expected inflation over ten years moves little: the target of the Fed is 2%
    assert swaps.loc["2010":"2019", 10].dropna().between(1.2, 3.2).all()
    # The crisis is priced as a short episode, so the curve is steep
    assert swaps.loc["2008-12", 10].mean() - swaps.loc["2008-12", 2].mean() > 3


def test_swap_quotes_are_not_stale(swaps):
    """The 10-year quote is frozen for 23 days in 2004 (see the notes), and never again."""
    for tenor in TENORS:
        quotes = swaps.loc["2005":, tenor].dropna()
        assert (quotes != quotes.shift()).cumsum().value_counts().max() <= 5, tenor


def test_most_swap_quotes_are_there(swaps):
    share = swaps[TENORS].loc["2005":].notna().mean()
    assert (share > 0.98).all()
    missing = swaps.loc["2005":, TENORS].isna()
    assert missing.groupby(missing.index.year).sum().max().max() < 30


@pytest.mark.parametrize("tenor", TENORS)
def test_swaps_move_with_the_breakeven_of_the_same_day(tips, swaps, tenor):
    """If Bloomberg's date were one day off, the lead or the lag would have the correlation."""
    both = pd.concat([swaps[tenor], tips[f"BKEVEN{tenor:02d}"]], axis=1, keys="sb").dropna()
    both = both.diff().loc["2010":]
    assert both["s"].corr(both["b"]) > 0.7
    for shift in (-1, 1):
        assert both["s"].corr(both["b"].shift(shift)) < 0.3


@pytest.mark.parametrize("tenor", TENORS)
def test_swap_and_breakeven_have_the_same_tenor_and_units(tips, swaps, tenor):
    """Annual swap rate against continuous breakeven, in percent, outside of the crisis."""
    breakeven = 100 * (np.exp(tips[f"BKEVEN{tenor:02d}"] / 100) - 1)
    gap = (swaps[tenor] - breakeven).loc["2010":].dropna()
    # The basis of the papers: the swap is above the breakeven by a quarter of a percent
    assert 0.1 < gap.mean() < 0.35
    assert gap.abs().max() < 0.8
