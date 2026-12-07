# HIV Incidence Forecasting in Ukraine

## Overview

HIV-Forecast is a Python-based analytical application designed
for short-term forecasting of monthly new HIV cases across
the regions of Ukraine.

The project applies statistical time series forecasting methods
to regional epidemiological data and provides an interactive
interface for model comparison and forecast visualization.

## Live Application

[Open HIV Forecast](https://hiv-forecast-ukraine.streamlit.app/)

## Features

- Regional HIV incidence analysis.
- Interactive selection of Ukrainian regions.
- Monthly forecasting with a horizon of 1–6 months.
- Manual and automatic forecasting model selection.
- Comparison of forecasting accuracy.
- Historical and predicted data visualization.
- Missing observations handling.
- CSV export of forecasting results.

## Forecasting Models

| Model        | Description                                               |
| ------------ | --------------------------------------------------------- |
| Naive        | Non-seasonal baseline using the last observed value       |
| Holt         | Exponential smoothing with a damped trend                 |
| Holt-Winters | Exponential smoothing with trend and additive seasonality |
| SARIMA       | Seasonal autoregressive integrated moving average         |

The Naive model is used as a baseline for evaluating
more complex forecasting methods.

Seasonal models use a seasonal period of 12 months.

## Model Evaluation

Forecasting models are evaluated using expanding-window
one-step-ahead validation.

The following accuracy metrics are calculated:

- MAE — Mean Absolute Error.
- RMSE — Root Mean Squared Error.
- sMAPE — Symmetric Mean Absolute Percentage Error.

Automatic model selection is based on the lowest MAE.

## Technology Stack

- Python
- Streamlit
- Pandas
- NumPy
- Matplotlib
- Statsmodels
- SQLite
- Streamlit Community Cloud

## Main Project Components

```text
HIV-Forecast/
├── EDA/
├── bd/
│   └── hiv_monitor.db
├── data/
├── service/
├── sources/
├── app.py
├── hiv_forecast_experiment.py
├── main.py
├── population.py
├── population_etl.py
├── quality_analysis.py
├── spatial_temporal_analysis.py
├── visualize_forecasts.py
├── requirements.txt
└── README.md
```

## Installation

Clone the repository:

```bash
git clone https://github.com/KHARKIVSKA-KURKUMA/HIV-Forecast.git
cd HIV-Forecast
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment.

Windows:

```bash
.venv\Scripts\activate
```

Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Running the Application

```bash
python -m streamlit run app.py
```

The application will be available at:

http://localhost:8501

## Database

The application uses a SQLite database located at:

```text
bd/hiv_monitor.db
```

Monthly regional observations are retrieved from the
monitoring_data table.

The forecasting module uses the following indicators:

- Disease group: HIV.
- Indicator: new cases.
- Period type: month.
- Geographic level: regional.

Missing observations are handled using time-based interpolation.

## User Guide

1. Open the Streamlit application.
2. Select a region in the sidebar.
3. Set the forecasting horizon from 1 to 6 months.
4. Select a forecasting model or Automatic selection.
5. Click Generate forecast.
6. Review the forecasting accuracy metrics.
7. Explore historical and predicted values.
8. Compare the available forecasting models.
9. Download the forecast as a CSV file.

## System Integration

The forecasting application is developed as an independent
Python module intended for integration into the HIV/AIDS
Analytical Dashboard.

The React frontend and Python forecasting application
are maintained in separate repositories.

Main dashboard:

https://github.com/KHARKIVSKA-KURKUMA/HIV-AIDS-dashboard

## Deployment

The forecasting application is deployed using
Streamlit Community Cloud.

Entry point: app.py

Dependencies: requirements.txt

## Limitations

- Forecast accuracy depends on historical data quality.
- Missing observations may affect forecasting results.
- Short time series may reduce seasonal model reliability.
- Historical patterns may not reflect future epidemiological changes.
- Forecasting results are statistical estimates rather than
  guaranteed future outcomes.

The application is intended for analytical and research purposes.
