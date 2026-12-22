import pandas as pd
import numpy as np
import plotly.graph_objects as go
from statsmodels.regression.linear_model import OLS
from statsmodels.tools.tools import add_constant
from settings import config

DATA_DIR = config("DATA_DIR")
OUTPUT_DIR = config("OUTPUT_DIR")

# Siriwardane, Sunderam and Wallen, "Segmented Arbitrage", HBS Working Paper 24-030,
# Table 1 (p. 61): daily absolute spreads in basis points, January 2010 to February 2020.
SSW_TABLE_1 = {
    "arb_2": [21, 23, 12, 0, 54, 0.968, "Jan-2010", "Feb-2020", 2541],
    "arb_5": [19, 20, 8, 0, 56, 0.981, "Jan-2010", "Feb-2020", 2541],
    "arb_10": [25, 25, 7, 1, 40, 0.976, "Jan-2010", "Feb-2020", 2541],
    "arb_20": [26, 26, 8, 1, 47, 0.974, "Jan-2010", "Feb-2020", 2541],
}


def load_tips_treasury_data(
    file_path="/tips_treasury_implied_rf.parquet", filter_columns=True
):
    """
    Load TIPS-Treasury arbitrage data from parquet file.

    Parameters:
        file_path (str): Path to the parquet file
        filter_columns (bool): If True, return only arbitrage columns

    Returns:
        pd.DataFrame: DataFrame with the requested data
    """
    try:
        # Read the parquet file
        df = pd.read_parquet(file_path)

        # Set the date as index
        if "date" in df.columns:
            df.index = df["date"]

        # Extract only arbitrage columns if requested
        if filter_columns:
            arb_cols = [col for col in df.columns if col.startswith("arb_")]
            df = df[arb_cols]

        return df

    except Exception as e:
        print(f"Error loading data: {e}")
        return None


# Function to calculate AR(1) coefficient for an entire series
def ar1_coefficient(series):
    # Drop NaN values
    series = series.dropna()

    if len(series) <= 1:
        return np.nan

    y = series[1:].values
    X = add_constant(series[:-1].values)

    try:
        model = OLS(y, X).fit()
        return model.params[1]  # AR(1) coefficient
    except:
        return np.nan


def generate_summary_statistics(
    test_df, start_date=None, end_date=None, save_path=None
):
    """
    Generate summary statistics of the ABSOLUTE spreads, in basis points, next to the
    numbers printed in Table 1 of Siriwardane, Sunderam and Wallen. Theirs cover January
    2010 to February 2020, so the two compare only on those dates.

    Parameters:
        test_df (pd.DataFrame): DataFrame containing arbitrage data
        start_date (str): Start date in format 'YYYY-MM-DD' (optional)
        end_date (str): End date in format 'YYYY-MM-DD' (optional)
        save_path (str): Path to save the summary statistics as a CSV file

    Returns:
        pd.DataFrame: Summary statistics with renamed indices and formatted values
    """
    if start_date and end_date:
        df = test_df.loc[start_date:end_date].copy()
    elif start_date:
        df = test_df.loc[start_date:].copy()
    elif end_date:
        df = test_df.loc[:end_date].copy()
    else:
        df = test_df.copy()

    arb_cols = [
        col for col in df.columns if col.startswith("arb_") and not col.endswith("_AR1")
    ]

    summary = pd.DataFrame()

    col_name_map = {
        "arb_2": "TIPS-Treasury 2Y",
        "arb_5": "TIPS-Treasury 5Y",
        "arb_10": "TIPS-Treasury 10Y",
        "arb_20": "TIPS-Treasury 20Y",
    }

    for col in arb_cols:
        series = df[col].abs()

        ar1_val = ar1_coefficient(series)

        stats = {
            "Mean": round(series.mean()),
            "p50": round(series.median()),
            "Std. Dev": round(series.std()),
            "Min": round(series.min()),
            "Max": round(series.max()),
            "AR1": round(ar1_val, 3),
            "First": series.first_valid_index().strftime("%b-%Y")
            if not pd.isna(series.first_valid_index())
            else "N/A",
            "Last": series.last_valid_index().strftime("%b-%Y")
            if not pd.isna(series.last_valid_index())
            else "N/A",
            "N": int(series.count()),
        }

        col_name = col_name_map.get(col, col)

        summary[col_name] = pd.Series(stats)
        if col in SSW_TABLE_1:
            summary[f"{col_name} (SSW Table 1)"] = pd.Series(
                SSW_TABLE_1[col], index=stats.keys()
            )

    summary.index.name = "Absolute spread (bps)"
    if save_path:
        summary.to_csv(save_path)

    return summary.T


def plot_tips_treasury_spreads(
    data_df,
    start_date=None,
    end_date=None,
    save_path=None,
):
    """
    Plot TIPS-Treasury spreads over time using Plotly.

    Parameters:
        data_df (pd.DataFrame): DataFrame containing arbitrage data
        start_date (str): Start date in format 'YYYY-MM-DD' (optional)
        end_date (str): End date in format 'YYYY-MM-DD' (optional)
        save_path (str): If provided, save figure to this path as HTML

    Returns:
        plotly.graph_objects.Figure: The figure object
    """
    # Apply date filter
    if start_date and end_date:
        plot_df = data_df.loc[start_date:end_date]
    elif start_date:
        plot_df = data_df.loc[start_date:]
    elif end_date:
        plot_df = data_df.loc[:end_date]
    else:
        plot_df = data_df

    legend_name_map = {"arb_2": "2Y", "arb_5": "5Y", "arb_10": "10Y", "arb_20": "20Y"}

    fig = go.Figure()

    for col in plot_df.columns:
        fig.add_trace(
            go.Scatter(
                x=plot_df.index,
                y=plot_df[col],
                mode="lines",
                name=legend_name_map.get(col, col),
            )
        )

    title = "TIPS-Treasury Arbitrage Spreads"
    if start_date or end_date:
        title += f" ({start_date[:4] if start_date else ''}-{end_date[:4] if end_date else ''})"
    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Spread (bps)",
    )

    # Save if a path is provided
    if save_path:
        fig.write_html(save_path)

    return fig


if __name__ == "__main__":
    data_path = f"{DATA_DIR}/tips_treasury_implied_rf.parquet"
    fig_path = f"{OUTPUT_DIR}/tips_treasury_spreads.html"
    summary_stats_path = f"{OUTPUT_DIR}/tips_treasury_summary.csv"

    arb_data = load_tips_treasury_data(file_path=data_path)
    summary_stats = generate_summary_statistics(
        arb_data, "2010-01-01", "2020-02-28", save_path=summary_stats_path
    )
    fig = plot_tips_treasury_spreads(arb_data, save_path=fig_path)
