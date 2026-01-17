import pandas as pd
import numpy as np
import os
from sklearn.linear_model import LinearRegression
from datetime import datetime
import joblib

MODEL_PATH = "models/category_forecast_model.pkl"

def train_category_forecast():
    """Train a simple regression model to predict next month’s category expenses."""
    if not os.path.exists("data/expenses.csv"):
        print("⚠️ No data found to train model.")
        return None

    df = pd.read_csv("data/expenses.csv")
    if df.empty or "Date" not in df.columns or "Amount" not in df.columns or "Category" not in df.columns:
        print("⚠️ Insufficient data to train model.")
        return None

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date", "Amount"])
    df["Month"] = df["Date"].dt.to_period("M")

    monthly = df.groupby(["Month", "Category"])["Amount"].sum().reset_index()
    monthly["Month"] = monthly["Month"].astype(str)

    # Encode months numerically
    monthly["Month_Num"] = monthly["Month"].apply(lambda x: int(x.split("-")[0]) * 12 + int(x.split("-")[1]))

    model = LinearRegression()
    X = monthly[["Month_Num"]]
    y = monthly["Amount"]
    model.fit(X, y)

    os.makedirs("models", exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print("✅ Category forecast model trained and saved successfully!")


def predict_next_month_category_forecast():
    """Predict spending per category for the next month."""
    if not os.path.exists(MODEL_PATH):
        train_category_forecast()

    df = pd.read_csv("data/expenses.csv")
    if df.empty:
        return None, None

    model = joblib.load(MODEL_PATH)
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Month"] = df["Date"].dt.to_period("M")

    monthly = df.groupby(["Month", "Category"])["Amount"].sum().reset_index()
    monthly["Month"] = monthly["Month"].astype(str)
    monthly["Month_Num"] = monthly["Month"].apply(lambda x: int(x.split("-")[0]) * 12 + int(x.split("-")[1]))

    last_month_num = monthly["Month_Num"].max()
    next_month_num = last_month_num + 1

    categories = monthly["Category"].unique()
    predictions = {}
    for cat in categories:
        cat_data = monthly[monthly["Category"] == cat]
        if len(cat_data) > 1:
            X = cat_data[["Month_Num"]]
            y = cat_data["Amount"]
            local_model = LinearRegression()
            local_model.fit(X, y)
            pred = local_model.predict([[next_month_num]])[0]
            predictions[cat] = max(pred, 0)
        else:
            predictions[cat] = float(cat_data["Amount"].mean()) if not cat_data.empty else 0.0

    next_month = (datetime.now().month % 12) + 1
    next_month_name = datetime(1900, next_month, 1).strftime("%B")

    return next_month_name, predictions
