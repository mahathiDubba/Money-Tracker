import pandas as pd
import numpy as np
import joblib
import os
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

MODEL_PATH = "models/forecast_model.pkl"

def train_forecast_model():
    """Train a simple regression model to forecast next month's expense."""
    df = pd.read_csv("data/expenses.csv")

    # Ensure Date column is valid
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date", "Amount"])

    # Group by month
    df["Month"] = df["Date"].dt.to_period("M")
    monthly_expense = df.groupby("Month")["Amount"].sum().reset_index()
    monthly_expense["Month"] = monthly_expense["Month"].astype(str)

    # Create a numeric month index
    monthly_expense["MonthIndex"] = np.arange(len(monthly_expense))

    X = monthly_expense[["MonthIndex"]]
    y = monthly_expense["Amount"]

    model = LinearRegression()
    model.fit(X, y)

    os.makedirs("models", exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print("✅ Forecast model trained and saved!")

def load_forecast_model():
    """Load the trained model or train if missing."""
    if not os.path.exists(MODEL_PATH):
        print("⚠️ Model not found. Training a new one...")
        train_forecast_model()
    model = joblib.load(MODEL_PATH)
    return model

def predict_next_month():
    """Predict next month's total expense."""
    df = pd.read_csv("data/expenses.csv")
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date", "Amount"])
    df["Month"] = df["Date"].dt.to_period("M")

    monthly_expense = df.groupby("Month")["Amount"].sum().reset_index()
    monthly_expense["MonthIndex"] = np.arange(len(monthly_expense))

    model = load_forecast_model()
    next_index = len(monthly_expense)
    forecast_value = model.predict([[next_index]])[0]

    next_month = (monthly_expense["Month"].iloc[-1] + 1).strftime("%Y-%m")
    return next_month, forecast_value
