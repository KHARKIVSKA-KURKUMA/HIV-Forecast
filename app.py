import sqlite3
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

from statsmodels.tsa.holtwinters import (
    ExponentialSmoothing,
    Holt
)
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="HIV Forecast",
    page_icon="📈",
    layout="wide"
)

st.title("HIV Incidence Forecasting")
st.caption(
    "Short-term forecasting of monthly HIV cases "
    "based on regional medical statistics"
)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "bd" / "hiv_monitor.db"


@st.cache_data
def load_data():
    if not DB_PATH.is_file():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    conn = sqlite3.connect(
        f"file:{DB_PATH.as_posix()}?mode=ro",
        uri=True
    )

    query = """
        SELECT
            period_start,
            period_type,
            region_code,
            region_name,
            disease_group,
            indicator_name,
            absolute_value,
            quality_flag
        FROM monitoring_data
        WHERE period_type = 'month'
          AND disease_group = 'ВІЛ'
          AND indicator_name = 'нові випадки'
    """

    df = pd.read_sql_query(query, conn)
    conn.close()

    return df


try:
    df = load_data()

except Exception as e:
    st.error(f"Database loading error: {e}")
    st.stop()


if df.empty:
    st.error("No monthly HIV data found in the database.")
    st.stop()


df["period_start"] = pd.to_datetime(
    df["period_start"],
    errors="coerce"
)

df["absolute_value"] = pd.to_numeric(
    df["absolute_value"],
    errors="coerce"
)

df = df.dropna(
    subset=[
        "period_start",
        "region_name",
        "absolute_value"
    ]
)

df = df[df["absolute_value"] >= 0]

df = df[
    ~df["region_name"].str.contains(
        "Україна",
        case=False,
        na=False
    )
]

if "quality_flag" in df.columns:
    df = df[
        df["quality_flag"].fillna("ok") != "missing"
    ]

if df.empty:
    st.error("No valid regional data available.")
    st.stop()


regions = sorted(df["region_name"].unique())


st.sidebar.header("Forecast settings")

selected_region = st.sidebar.selectbox(
    "Select region",
    regions
)

forecast_horizon = st.sidebar.slider(
    "Forecast horizon (months)",
    min_value=1,
    max_value=6,
    value=3
)

model_options = [
    "Automatic selection",
    "Naive",
    "Holt",
    "Holt-Winters",
    "SARIMA"
]

selected_model = st.sidebar.selectbox(
    "Forecasting model",
    model_options
)

st.sidebar.divider()

st.sidebar.caption(
    "The forecast is based on monthly new HIV cases."
)


region_df = df[
    df["region_name"] == selected_region
].copy()

monthly = (
    region_df
    .groupby("period_start")["absolute_value"]
    .sum()
    .sort_index()
)

monthly.index = pd.DatetimeIndex(monthly.index)

monthly = monthly.asfreq("MS")

missing_count = int(monthly.isna().sum())

if missing_count > 0:
    st.warning(
        f"There are {missing_count} missing months in the "
        "selected region. Missing values will be interpolated "
        "for model training. This may affect forecast accuracy."
    )

    monthly = monthly.interpolate(
        method="time",
        limit_direction="both"
    )

monthly = monthly.dropna()

if len(monthly) < 24:
    st.error(
        "At least 24 months of observations are required "
        "for forecasting."
    )
    st.stop()

if len(monthly) < 36:
    st.warning(
        "The time series is relatively short. "
        "Seasonal models may be less reliable."
    )


def naive_forecast(series, steps):
    last_value = series.iloc[-1]

    predictions = np.repeat(
        last_value,
        steps
    )

    return np.maximum(predictions, 0)


def holt_forecast(series, steps):
    model = Holt(
        series,
        damped_trend=True,
        initialization_method="estimated"
    )

    fitted = model.fit(optimized=True)

    return np.maximum(
        fitted.forecast(steps).to_numpy(),
        0
    )


def holt_winters_forecast(series, steps):
    model = ExponentialSmoothing(
        series,
        trend="add",
        damped_trend=True,
        seasonal="add",
        seasonal_periods=12,
        initialization_method="estimated"
    )

    fitted = model.fit(optimized=True)

    return np.maximum(
        fitted.forecast(steps).to_numpy(),
        0
    )


def sarima_forecast(series, steps):
    model = SARIMAX(
        series,
        order=(1, 1, 1),
        seasonal_order=(1, 1, 1, 12),
        enforce_stationarity=False,
        enforce_invertibility=False
    )

    fitted = model.fit(disp=False)

    return np.maximum(
        fitted.forecast(steps).to_numpy(),
        0
    )


FORECAST_FUNCTIONS = {
    "Naive": naive_forecast,
    "Holt": holt_forecast,
    "Holt-Winters": holt_winters_forecast,
    "SARIMA": sarima_forecast
}


def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))
    rmse = np.sqrt(np.mean(errors ** 2))

    denominator = np.abs(actual) + np.abs(predicted)

    smape_values = np.zeros_like(denominator)

    np.divide(
        2 * np.abs(errors),
        denominator,
        out=smape_values,
        where=denominator != 0
    )

    smape = np.mean(smape_values) * 100

    return {
        "MAE": mae,
        "RMSE": rmse,
        "sMAPE": smape
    }


def evaluate_model(series, model_name):

    validation_size = min(12, len(series) - 24)

    if validation_size < 1:
        raise ValueError(
            "Not enough observations for validation."
        )

    predictions = []
    actual_values = []

    for i in range(validation_size):

        train_end = len(series) - validation_size + i

        train = series.iloc[:train_end]
        actual = series.iloc[train_end]

        if len(train) < 24:
            continue

        forecast_function = FORECAST_FUNCTIONS[model_name]

        prediction = forecast_function(train, 1)[0]

        predictions.append(prediction)
        actual_values.append(actual)

    if not predictions:
        raise ValueError("Model validation failed.")

    return calculate_metrics(
        actual_values,
        predictions
    )


@st.cache_data(show_spinner=False)
def compare_models(series_values, dates):

    series = pd.Series(
        series_values,
        index=pd.DatetimeIndex(dates)
    )

    results = []

    for model_name in FORECAST_FUNCTIONS:

        try:
            metrics = evaluate_model(
                series,
                model_name
            )

            results.append({
                "Model": model_name,
                **metrics
            })

        except Exception:
            continue

    if not results:
        raise ValueError(
            "All forecasting models failed."
        )

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        "MAE"
    ).reset_index(drop=True)

    return results_df


st.divider()

st.subheader("Forecast")

if st.button(
    "Generate forecast",
    type="primary",
    use_container_width=True
):

    with st.spinner(
        "Evaluating models and generating forecast..."
    ):

        try:

            comparison = compare_models(
                tuple(monthly.values),
                tuple(monthly.index.strftime("%Y-%m-%d"))
            )

            if selected_model == "Automatic selection":

                best_model = comparison.iloc[0]["Model"]

            else:

                best_model = selected_model

            selected_metrics = comparison[
                comparison["Model"] == best_model
            ]

            if selected_metrics.empty:
                raise ValueError(
                    f"Model {best_model} could not be evaluated."
                )

            forecast_function = FORECAST_FUNCTIONS[
                best_model
            ]

            forecast_values = forecast_function(
                monthly,
                forecast_horizon
            )

            forecast_dates = pd.date_range(
                start=monthly.index[-1] + pd.DateOffset(months=1),
                periods=forecast_horizon,
                freq="MS"
            )

            forecast_df = pd.DataFrame({
                "Month": forecast_dates,
                "Forecast": forecast_values
            })

            st.session_state["forecast_df"] = forecast_df
            st.session_state["comparison"] = comparison
            st.session_state["best_model"] = best_model
            st.session_state["selected_metrics"] = (
                selected_metrics.iloc[0].to_dict()
            )
            st.session_state["region"] = selected_region
            st.session_state["horizon"] = forecast_horizon
            st.session_state["history"] = monthly.copy()

        except Exception as e:

            st.error(
                f"Forecast generation failed: {e}"
            )


if "forecast_df" in st.session_state:

    if (
        st.session_state["region"] != selected_region
        or st.session_state["horizon"] != forecast_horizon
    ):
        st.info(
            "Settings have changed. Generate a new forecast."
        )
        st.stop()

    forecast_df = st.session_state["forecast_df"]
    comparison = st.session_state["comparison"]
    best_model = st.session_state["best_model"]
    metrics = st.session_state["selected_metrics"]
    history = st.session_state["history"]

    st.success(
        f"Forecast generated using: {best_model}"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "MAE",
        f"{metrics['MAE']:.2f}"
    )

    col2.metric(
        "RMSE",
        f"{metrics['RMSE']:.2f}"
    )

    col3.metric(
        "sMAPE",
        f"{metrics['sMAPE']:.2f}%"
    )

    st.subheader("Historical data and forecast")

    fig, ax = plt.subplots(figsize=(12, 5))

    ax.plot(
        history.index,
        history.values,
        label="Historical data",
        linewidth=2
    )

    ax.plot(
        forecast_df["Month"],
        forecast_df["Forecast"],
        label="Forecast",
        marker="o",
        linestyle="--",
        linewidth=2
    )

    ax.axvline(
        history.index[-1],
        linestyle=":",
        alpha=0.7
    )

    ax.set_title(
        f"HIV New Cases Forecast - {selected_region}"
    )

    ax.set_xlabel("Month")
    ax.set_ylabel("Number of new cases")

    ax.legend()
    ax.grid(alpha=0.3)

    fig.tight_layout()

    st.pyplot(fig)

    plt.close(fig)

    st.subheader("Forecast values")

    display_forecast = forecast_df.copy()

    display_forecast["Month"] = (
        display_forecast["Month"].dt.strftime("%Y-%m")
    )

    display_forecast["Forecast"] = (
        display_forecast["Forecast"].round(2)
    )

    st.dataframe(
        display_forecast,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Model comparison")

    comparison_display = comparison.copy()

    for column in ["MAE", "RMSE", "sMAPE"]:
        comparison_display[column] = (
            comparison_display[column].round(3)
        )

    st.dataframe(
        comparison_display,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Models are compared using expanding-window "
        "one-step-ahead validation. Lower MAE, RMSE "
        "and sMAPE indicate smaller forecasting errors. "
        "sMAPE is calculated using the symmetric "
        "mean absolute percentage error formula."
    )

    csv = forecast_df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="Download forecast as CSV",
        data=csv,
        file_name="hiv_forecast.csv",
        mime="text/csv"
    )