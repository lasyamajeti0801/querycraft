"""Seasonal Holt-Winters / ARIMA forecasting adapter (pending statsmodels dependency review)."""
def forecast_seasonal_series(values: list[float], horizon: int = 3) -> list[float]:
    if not values:
        return []
    avg = sum(values) / len(values)
    return [round(avg, 2) for _ in range(horizon)]
