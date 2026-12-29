"""The published file: Table 1 of the paper, known episodes, and the format."""

import numpy as np
import pandas as pd
import pytest

from generate_figures import SSW_TABLE_1

TENORS = [2, 5, 10, 20]
STATISTICS = ["mean", "median", "std", "min", "max"]


@pytest.mark.parametrize("tenor", TENORS)
def test_table_1(basis, tenor):
    """Siriwardane, Sunderam, and Wallen: absolute spreads, January 2010 to February 2020."""
    size = basis.loc["2010-01":"2020-02", tenor].dropna().abs()
    paper = SSW_TABLE_1[f"arb_{tenor}"]
    # The paper rounds to one basis point
    assert (size.agg(STATISTICS) - paper[:5]).abs().max() <= 0.51
    assert size.autocorr(1) == pytest.approx(paper[5], abs=0.003)
    # They fill missing swap quotes, we do not: 35 days at two years
    assert paper[8] - len(size) == (35 if tenor == 2 else 0)


def test_spread_is_the_synthetic_minus_the_treasury_yield(basis, tips, nominal, swaps):
    """A second calculation, on every day with the three rates, and on no other day."""
    for tenor in TENORS:
        annual = 100 * np.exp(tips[f"TIPSY{tenor:02d}"] / 100) * (1 + swaps[tenor] / 100)
        treasury = 100 * np.exp(nominal[f"SVENY{tenor:02d}"] / 100)
        expected = 100 * (annual - treasury).dropna()
        ours = basis[tenor].dropna()
        assert list(ours.index) == list(expected.index)
        assert np.allclose(ours, expected, atol=1e-6)


def test_tips_are_cheap_nearly_always(basis):
    """The puzzle of Fleckenstein, Longstaff, and Lustig. At two years the season hides it."""
    share = (basis > 0).mean()
    assert (share[[5, 10, 20]] > 0.97).all()
    assert (basis.loc["2006":"2023", 20].dropna() <= 0).sum() <= 1  # it turns negative in 2025
    assert share[2] > 0.85
    assert (basis.mean() > 15).all()


def test_the_basis_peaks_after_lehman(basis):
    """
    Fleckenstein, Longstaff, and Lustig: over 100 bp in the last months of 2008.

    A price error in one bond of a pair can reach 200 bp. Ours are smooth curves.
    """
    peak = basis.idxmax()
    assert peak.between("2008-11-01", "2008-12-31").all()
    assert basis[[2, 5]].max().between(200, 260).all()
    assert basis[[10, 20]].max().between(100, 140).all()
    before = basis.loc["2004-07":"2007-12"].mean()
    crisis = basis.loc["2008-10":"2009-03"].mean()
    assert (crisis > 1.8 * before).all()


def test_mean_in_the_sample_of_fleckenstein_longstaff_and_lustig(basis):
    """54.5 bp for their 29 pairs of bonds, July 2004 to November 2009: we are below that."""
    assert basis.loc[:"2009-11-19"].mean().between(25, 55).all()


def test_march_2020_is_small_next_to_2008(basis):
    """TIPS were sold too, but the basis moved by tens of basis points, not hundreds."""
    march = basis.loc["2020-03"]
    assert march.max().max() < 80
    assert march[2].mean() > basis.loc["2020-02", 2].mean()


def test_two_year_basis_has_the_season_of_the_cpi(basis):
    """TIPS follow a CPI without seasonal adjustment, so the range falls with the tenor."""
    sample = basis.loc["2010":"2024"]
    by_month = sample.groupby(sample.index.month).mean()
    assert by_month[2].idxmin() in (2, 3, 4) and by_month[2].idxmax() in (8, 9, 10)
    assert (by_month.max() - by_month.min()).is_monotonic_decreasing


def test_jumps_belong_to_the_crisis(basis):
    """A bad quote in calm times would show as a jump. The known ones are in the notes."""
    calm = basis.drop(basis.loc["2008-09":"2009-03"].index)
    for tenor, limit in [(2, 35), (5, 30), (10, 25), (20, 30)]:
        assert calm[tenor].dropna().diff().loc[:"2008-08"].abs().max() < limit
        assert calm[tenor].dropna().loc["2009-04":].diff().abs().max() < limit


def test_file_format(data):
    df = pd.read_parquet(data("ftsfr_tips_treasury_basis.parquet"))
    assert list(df.columns) == ["unique_id", "ds", "y"]
    assert set(df["unique_id"]) == {f"arb_{t}" for t in TENORS}
    assert pd.api.types.is_datetime64_any_dtype(df["ds"])
    assert not df.duplicated(["unique_id", "ds"]).any()
    assert np.isfinite(df["y"]).all()
    # Every tenor starts with the swap quotes, in July 2004
    assert (df.groupby("unique_id")["ds"].min() == pd.Timestamp("2004-07-21")).all()
