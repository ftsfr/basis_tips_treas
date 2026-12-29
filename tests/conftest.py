"""Shared helpers. Tests that need the data skip when the files are not there."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "_data"
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="session")
def data():
    """Path of a file in _data. The test is skipped if it has not been built."""

    def path(name):
        file = DATA_DIR / name
        if not file.exists():
            pytest.skip(f"needs _data/{name}: run `uv run doit` first")
        return file

    return path


@pytest.fixture(scope="session")
def tips(data):
    """The Fed's TIPS file, days in rows. Percent, continuously compounded."""
    import pandas as pd

    df = pd.read_parquet(data("fed_tips_yield_curve.parquet"))
    return df.set_index(pd.to_datetime(df["Date"])).drop(columns="Date")


@pytest.fixture(scope="session")
def nominal(data):
    """The Fed's nominal file, days in rows. Percent, continuously compounded."""
    import pandas as pd

    return pd.read_parquet(data("fed_yield_curve.parquet"))


@pytest.fixture(scope="session")
def swaps(data):
    """Inflation swap rates in percent, one column per tenor in years, from July 2004."""
    import pandas as pd

    df = pd.read_parquet(data("treasury_inflation_swaps.parquet"))
    df = df.set_index(pd.to_datetime(df["Dates"])).drop(columns="Dates")
    df = df[[c for c in df if c[6].isdigit()]]
    df.columns = [int(c.split()[0].removeprefix("USSWIT")) for c in df]
    return df.apply(pd.to_numeric).loc["2004-07-21":]


@pytest.fixture(scope="session")
def basis(data):
    """The published file: days in rows, tenors in years in columns, in basis points."""
    import pandas as pd

    df = pd.read_parquet(data("ftsfr_tips_treasury_basis.parquet"))
    wide = df.pivot(index="ds", columns="unique_id", values="y")
    wide.columns = [int(name.removeprefix("arb_")) for name in wide.columns]
    return wide.sort_index(axis=1)
