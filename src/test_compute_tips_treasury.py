"""Tests of the TIPS-Treasury basis on made-up yields and swap rates.

No licensed data and no network are needed. The formula is described in README.md.
"""

import math

import pandas as pd
import polars as pl
import pytest

import compute_tips_treasury
import create_ftsfr_datasets
import generate_figures

TENORS = [2, 5, 10, 20]
SWAP_TENORS = [1, 2, 3, 4, 5, 10, 20, 30]
DATE = "2020-01-02"


def write_inputs(folder, real, nominal, swaps, dates=(DATE,)):
    """Write the three input files as the pull scripts do, in percent.

    `real` and `nominal` are one yield for all tenors, or a dict by tenor. `swaps` maps
    a tenor to a rate, or to a list with one rate per date.
    """
    by_tenor = lambda x: x if isinstance(x, dict) else {t: x for t in TENORS}
    pd.DataFrame(
        {"Date": list(dates)} | {f"TIPSY{t:02d}": v for t, v in by_tenor(real).items()}
    ).to_parquet(folder / "fed_tips_yield_curve.parquet")
    pd.DataFrame(
        {f"SVENY{t:02d}": v for t, v in by_tenor(nominal).items()},
        index=pd.DatetimeIndex(dates, name="Date"),
    ).to_parquet(folder / "fed_yield_curve.parquet")
    pd.DataFrame(
        {"Dates": list(dates)}
        | {f"USSWIT{t} BGN Curncy": swaps.get(t) for t in SWAP_TENORS}
    ).to_parquet(folder / "treasury_inflation_swaps.parquet")


def basis(folder):
    df = compute_tips_treasury.compute_tips_treasury(data_dir=folder)
    return df.set_index("date")


def test_hand_computed_value(tmp_path):
    """Real 1% and nominal 2.5%, continuous; swap 2%, annual.

    exp(0.01) = 1.01005017, times 1.02 = 1.03025117; exp(0.025) = 1.02531512.
    The difference is 0.00493605, or 49.3605 bp.
    """
    write_inputs(tmp_path, real=1.0, nominal=2.5, swaps={t: 2.0 for t in SWAP_TENORS})
    row = basis(tmp_path).iloc[0]
    for t in TENORS:
        assert row[f"tips_treas_{t}_rf"] == pytest.approx(302.5117, abs=1e-3)
        assert row[f"nom_zc{t}"] == pytest.approx(253.1512, abs=1e-3)
        assert row[f"arb_{t}"] == pytest.approx(49.3605, abs=1e-3)


def test_no_arbitrage_gives_zero(tmp_path):
    """A nominal yield of r + ln(1 + swap) leaves nothing to earn."""
    nominal = 0.7 + 100 * math.log(1.023)
    write_inputs(tmp_path, 0.7, nominal, {t: 2.3 for t in SWAP_TENORS})
    row = basis(tmp_path).iloc[0]
    for t in TENORS:
        assert row[f"arb_{t}"] == pytest.approx(0, abs=1e-8)


@pytest.mark.parametrize("shift, sign", [(-0.3, 1), (0.3, -1)])
def test_positive_when_treasuries_are_expensive(tmp_path, shift, sign):
    """A Treasury yield below the synthetic one (a high price) gives a positive spread."""
    nominal = 0.7 + 100 * math.log(1.023) + shift
    write_inputs(tmp_path, 0.7, nominal, {t: 2.3 for t in SWAP_TENORS})
    row = basis(tmp_path).iloc[0]
    for t in TENORS:
        assert sign * row[f"arb_{t}"] == pytest.approx(30, abs=1.5)


def test_each_tenor_uses_its_own_columns(tmp_path):
    """Every tenor has its own rates, so that a shifted column gives another number."""
    real = {t: 0.1 + 0.01 * t for t in TENORS}
    nominal = {t: 1.0 + 0.03 * t for t in TENORS}
    swaps = {1: 1.1, 2: 1.2, 3: 1.4, 4: 1.7, 5: 2.1, 10: 2.6, 20: 3.2, 30: 3.9}
    write_inputs(tmp_path, real, nominal, swaps)
    row = basis(tmp_path).iloc[0]
    for t in TENORS:
        expected = 1e4 * (
            math.exp(real[t] / 100) * (1 + swaps[t] / 100) - math.exp(nominal[t] / 100)
        )
        assert row[f"arb_{t}"] == pytest.approx(expected, abs=1e-8)


def test_missing_swap_gives_no_row(tmp_path, monkeypatch):
    """A missing quote is not filled, and does not remove the other tenors."""
    dates = ["2020-01-02", "2020-01-03", "2020-01-06"]
    swaps = {t: [2.0, 2.1, 2.2] for t in SWAP_TENORS}
    swaps[2] = [2.0, None, 2.2]
    write_inputs(tmp_path, 1.0, 2.5, swaps, dates)

    monkeypatch.setattr(compute_tips_treasury, "DATA_DIR", tmp_path)
    monkeypatch.setattr(create_ftsfr_datasets, "DATA_DIR", tmp_path)
    compute_tips_treasury.main()
    create_ftsfr_datasets.main()

    df = pl.read_parquet(tmp_path / "ftsfr_tips_treasury_basis.parquet")
    assert df.columns == ["unique_id", "ds", "y"]
    assert df["y"].is_finite().all()
    counts = dict(df.group_by("unique_id").len().iter_rows())
    assert counts == {"arb_2": 2, "arb_5": 3, "arb_10": 3, "arb_20": 3}
    days = df.filter(pl.col("unique_id") == "arb_2")["ds"].dt.strftime("%Y-%m-%d")
    assert days.to_list() == ["2020-01-02", "2020-01-06"]


def test_summary_table_uses_absolute_values():
    dates = pd.bdate_range("2010-01-04", periods=4)
    df = pd.DataFrame({"arb_2": [-10.0, 20.0, -30.0, 40.0]}, index=dates)
    ours = generate_figures.generate_summary_statistics(df).loc["TIPS-Treasury 2Y"]
    assert (ours["Mean"], ours["p50"], ours["Min"], ours["Max"]) == (25, 25, 10, 40)
