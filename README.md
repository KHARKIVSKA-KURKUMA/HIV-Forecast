
# HIV/AIDS Analytical Dashboard

## Overview

The HIV/AIDS Analytical Dashboard is a web-based information system
designed to support the analysis and visualization of HIV/AIDS
epidemiological data in Ukraine.

The project aims to facilitate the monitoring of epidemiological
indicators and support data-driven public health analysis.

## Technology Stack

- React 18
- Vite
- JavaScript
- Material UI
- React Router
- Recharts
- React Simple Maps
- Styled Components
- GitHub Pages

## Project Structure

```text
HIV-AIDS-dashboard/
├── .github/workflows/
├── data/
├── public/
├── src/
├── index.html
├── package.json
├── package-lock.json
├── vite.config.js
└── README.md
```

## Installation

Prerequisites:

- Node.js
- npm
- Git

Clone the repository:

```bash
git clone https://github.com/KHARKIVSKA-KURKUMA/HIV-AIDS-dashboard.git
cd HIV-AIDS-dashboard
```

Install dependencies:

```bash
npm ci
```

## Running Locally

Start the development server:

```bash
npm start
```

## Production Build

```bash
npm run build
```

Preview the production build:

```bash
npm run preview
```

## Forecasting Module

The forecasting module is developed as an independent Python
application using Streamlit.

Available forecasting models:

- Naive (non-seasonal)
- Holt
- Holt-Winters
- SARIMA

Model evaluation metrics:

- MAE
- RMSE
- sMAPE

The forecasting horizon ranges from 1 to 6 months.

The module supports automatic model selection based on MAE
and CSV export of forecast results.

Integration into the React dashboard is planned.

[Forecasting application](https://hiv-forecast-ukraine.streamlit.app/)

[Forecasting repository](https://github.com/KHARKIVSKA-KURKUMA/HIV-Forecast)

## System Architecture

The system consists of two independent applications:

- React frontend hosted on GitHub Pages.
- Python forecasting module hosted on Streamlit Community Cloud.

The forecasting module uses SQLite for data storage.

## Deployment

The React application is hosted on GitHub Pages.

[Open HIV/AIDS Analytical Dashboard](https://kharkivska-kurkuma.github.io/HIV-AIDS-dashboard/)

## Limitations

Forecasting results depend on the availability, completeness
and quality of historical data.

Statistical forecasts represent estimated future values
and should not be interpreted as guaranteed outcomes.

The system is intended for analytical and research purposes.
