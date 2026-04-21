"""
=============================================================================
STEP 4: DEMAND FORECASTING
=============================================================================
Uses time-series forecasting to predict product demand for the next quarter.
This helps Daxwell answer: "How much of each product category should we
order from our factories in the next 90 days?"

Forecasting approach (in priority order):
    1. Facebook Prophet        (pip install prophet)
    2. Holt-Winters Smoothing  (pip install statsmodels)
    3. Pure NumPy fallback     (built-in — always works, no install needed)

Forecasts produced:
    1. Overall daily revenue   -> 90-day horizon
    2. Weekly demand by category
    3. Channel-level monthly revenue

Author: Tejas Prashant Bhanushali
=============================================================================
"""

import pandas as pd
import numpy as np
import os
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
AGG_DIR = os.path.join(BASE_DIR, "data", "aggregated")
FORECAST_DIR = os.path.join(BASE_DIR, "data", "forecasts")
os.makedirs(FORECAST_DIR, exist_ok=True)

FORECAST_HORIZON = 90
WEEKLY_HORIZON = 13
MONTHLY_HORIZON = 3

# Detect best available engine
MODE = "numpy"
try:
    from prophet import Prophet
    MODE = "prophet"
    print("  [Engine] Facebook Prophet")
except ImportError:
    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        MODE = "statsmodels"
        print("  [Engine] Holt-Winters (statsmodels)")
    except ImportError:
        print("  [Engine] Pure NumPy fallback (zero-dependency)")
        print("           Tip: pip install prophet  for higher accuracy")


class NumpyForecaster:
    """
    Lightweight trend + seasonality forecaster.
    Uses OLS linear trend + average seasonal pattern + residual noise.
    No external dependencies required.
    """

    def __init__(self, period=7):
        self.period = period

    def fit(self, y):
        self.n = len(y)
        t = np.arange(self.n)
        self.coefs = np.polyfit(t, y, 1)
        trend = np.polyval(self.coefs, t)
        detrended = y - trend
        p = self.period
        self.seasonal = np.array([detrended[i::p].mean() for i in range(p)])
        self.seasonal -= self.seasonal.mean()
        seasonal_rep = np.array([self.seasonal[i % p] for i in range(self.n)])
        self.resid_std = (detrended - seasonal_rep).std()
        return self

    def predict(self, h):
        t = np.arange(self.n, self.n + h)
        trend = np.polyval(self.coefs, t)
        seasonal = np.array([self.seasonal[i % self.period] for i in range(h)])
        fc = np.clip(trend + seasonal, 0, None)
        ci = self.resid_std * 1.96 * np.sqrt(np.arange(1, h + 1) / self.period)
        return pd.DataFrame({
            "forecast": np.round(fc, 2),
            "lower":    np.round(np.clip(fc - ci, 0, None), 2),
            "upper":    np.round(fc + ci, 2),
        })


def _make_dates(last_date, horizon, freq):
    return pd.date_range(
        start=last_date + pd.tseries.frequencies.to_offset(freq),
        periods=horizon, freq=freq
    )


def universal_forecast(series, horizon, freq="D", period=7):
    """
    Single interface for all three engines.
    Returns DataFrame: date, forecast, lower, upper
    """
    y = series.values.astype(float)
    last_date = series.index[-1]

    if MODE == "prophet":
        df_p = series.reset_index()
        df_p.columns = ["ds", "y"]
        m = Prophet(yearly_seasonality=True,
                    weekly_seasonality=(freq == "D"),
                    daily_seasonality=False,
                    changepoint_prior_scale=0.05)
        m.add_country_holidays(country_name="US")
        m.fit(df_p)
        future = m.make_future_dataframe(periods=horizon, freq=freq)
        fc = m.predict(future).tail(horizon)
        return pd.DataFrame({
            "date":     fc["ds"].values,
            "forecast": np.clip(fc["yhat"].values, 0, None).round(2),
            "lower":    np.clip(fc["yhat_lower"].values, 0, None).round(2),
            "upper":    fc["yhat_upper"].values.round(2),
        })

    elif MODE == "statsmodels":
        sp = min(period, max(2, len(y) // 3))
        try:
            m = ExponentialSmoothing(y, trend="add", seasonal="add",
                                     seasonal_periods=sp).fit(optimized=True)
        except Exception:
            m = ExponentialSmoothing(y, trend="add").fit(optimized=True)
        fv = m.forecast(horizon)
        std = np.std(y - m.fittedvalues) * 1.96
        return pd.DataFrame({
            "date":     _make_dates(last_date, horizon, freq),
            "forecast": np.clip(fv, 0, None).round(2),
            "lower":    np.clip(fv - std, 0, None).round(2),
            "upper":    (fv + std).round(2),
        })

    else:
        m = NumpyForecaster(period=period).fit(y)
        fc = m.predict(horizon)
        return pd.DataFrame({
            "date":     _make_dates(last_date, horizon, freq),
            "forecast": fc["forecast"].values,
            "lower":    fc["lower"].values,
            "upper":    fc["upper"].values,
        })


# =============================================================================
# FORECAST 1: Daily Revenue
# =============================================================================
def forecast_daily_revenue():
    print("\n-- Forecast 1: Daily Revenue (90-day horizon) --\n")

    df = pd.read_csv(os.path.join(AGG_DIR, "daily_sales_timeseries.csv"))
    df["order_date"] = pd.to_datetime(df["order_date"])
    daily = df.set_index("order_date")["daily_revenue"].resample("D").sum().ffill()

    result = universal_forecast(daily, FORECAST_HORIZON, freq="D", period=7)
    result.to_csv(os.path.join(FORECAST_DIR, "daily_revenue_forecast.csv"), index=False)

    # Combined actual + forecast for chart
    hist = daily.reset_index().rename(columns={"order_date": "date", "daily_revenue": "value"})
    hist["type"] = "actual"
    fc_combined = result.rename(columns={"forecast": "value"})
    fc_combined["type"] = "forecast"
    pd.concat([hist[["date", "value", "type"]],
               fc_combined[["date", "value", "type"]]], ignore_index=True).to_csv(
        os.path.join(FORECAST_DIR, "revenue_actual_vs_forecast.csv"), index=False
    )

    print(f"  Engine:                  {MODE}")
    print(f"  Projected Q revenue:     ${result['forecast'].sum():>12,.2f}")
    print(f"  Avg daily forecast:      ${result['forecast'].mean():>12,.2f}")
    return result


# =============================================================================
# FORECAST 2: Weekly Units by Category
# =============================================================================
def forecast_category_demand():
    print("\n-- Forecast 2: Weekly Demand by Category (13 weeks) --\n")

    sales = pd.read_csv(os.path.join(CLEAN_DIR, "sales_orders.csv"))
    products = pd.read_csv(os.path.join(CLEAN_DIR, "products.csv"))
    sales["order_date"] = pd.to_datetime(sales["order_date"])
    sales["category"] = sales["sku"].map(products.set_index("sku")["category"])

    all_fc = []
    for cat in sorted(sales["category"].dropna().unique()):
        weekly = (
            sales[sales["category"] == cat]
            .set_index("order_date")
            .resample("W-MON")["quantity_cases"]
            .sum().ffill()
        )
        if len(weekly) < 8:
            continue
        r = universal_forecast(weekly, WEEKLY_HORIZON, freq="W-MON", period=13)
        r["category"] = cat
        r["forecast"] = r["forecast"].clip(lower=0).round(0).astype(int)
        all_fc.append(r)
        print(f"  {cat:<22s}  ->  {r['forecast'].sum():>8,} units (next 13 weeks)")

    if all_fc:
        pd.concat(all_fc, ignore_index=True).to_csv(
            os.path.join(FORECAST_DIR, "category_demand_forecast.csv"), index=False
        )
    return all_fc


# =============================================================================
# FORECAST 3: Monthly Channel Revenue
# =============================================================================
def forecast_channel_revenue():
    print("\n-- Forecast 3: Monthly Channel Revenue (3 months) --\n")

    monthly = pd.read_csv(os.path.join(AGG_DIR, "monthly_revenue_by_channel.csv"))
    monthly["date"] = pd.to_datetime(
        monthly["order_year"].astype(str) + "-" +
        monthly["order_month"].astype(str).str.zfill(2) + "-01"
    )

    all_fc = []
    for ch in sorted(monthly["channel"].unique()):
        ts = (
            monthly[monthly["channel"] == ch]
            .sort_values("date").set_index("date")["total_revenue"]
            .resample("MS").sum().ffill()
        )
        if len(ts) < 6:
            continue
        r = universal_forecast(ts, MONTHLY_HORIZON, freq="MS", period=12)
        r["channel"] = ch
        r["forecast"] = r["forecast"].clip(lower=0).round(2)
        all_fc.append(r)
        print(f"  {ch:<15s}  ->  ${r['forecast'].sum():>12,.2f} (next 3 months)")

    if all_fc:
        pd.concat(all_fc, ignore_index=True).to_csv(
            os.path.join(FORECAST_DIR, "channel_revenue_forecast.csv"), index=False
        )
    return all_fc


# =============================================================================
# BACKTEST: Walk-Forward Validation
# =============================================================================
def backtest():
    print("\n-- Backtest: Walk-Forward Validation (MAPE) --\n")

    df = pd.read_csv(os.path.join(AGG_DIR, "daily_sales_timeseries.csv"))
    df["order_date"] = pd.to_datetime(df["order_date"])
    daily = df.set_index("order_date")["daily_revenue"].resample("D").sum().ffill()

    # Use weekly sums to smooth out daily noise before backtesting
    weekly = daily.resample("W-MON").sum()
    n = len(weekly)
    errors = []
    for fold in range(4):
        cut = n - 8 + fold * 2
        if cut < 20:
            continue
        train = weekly.iloc[:cut]
        actual = weekly.iloc[cut:cut + 2].values
        fc = universal_forecast(train, 2, freq="W-MON", period=13)
        pred = fc["forecast"].values[:len(actual)]
        mape = np.mean(np.abs((actual - pred) / (actual + 1e-6))) * 100
        errors.append(mape)

    if errors:
        avg_mape = round(np.mean(errors), 2)
        print(f"  Average MAPE:            {avg_mape}%")
        print(f"  Forecast accuracy:       {round(100 - avg_mape, 2)}%")
        return avg_mape


# =============================================================================
# MAIN
# =============================================================================
def main():
    print("=" * 65)
    print("  DAXWELL SUPPLY CHAIN - DEMAND FORECASTING")
    print("=" * 65)

    forecast_daily_revenue()
    forecast_category_demand()
    forecast_channel_revenue()
    backtest()

    print(f"\n{'=' * 65}")
    print("  FORECASTING COMPLETE")
    print(f"{'=' * 65}")
    print(f"\n  Output -> {FORECAST_DIR}")
    for f in sorted(os.listdir(FORECAST_DIR)):
        if not f.startswith("."):
            kb = os.path.getsize(os.path.join(FORECAST_DIR, f)) / 1024
            print(f"    {f:<45s} {kb:.1f} KB")
    print()


if __name__ == "__main__":
    main()
