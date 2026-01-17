import pandas as pd
import numpy as np
import os
import joblib
from sklearn.cluster import KMeans
from datetime import datetime

MODEL_PATH = "models/budget_model.pkl"
DATA_PATH = "data/expenses.csv"

def train_budget_model():
    """Train a simple clustering model for budget recommendation."""
    data = {
        "avg_monthly_expense": [1000, 3000, 5000, 8000, 12000, 20000],
        "savings_goal": [200, 800, 1200, 2000, 4000, 8000]
    }

    df = pd.DataFrame(data)
    kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
    kmeans.fit(df)

    os.makedirs("models", exist_ok=True)
    joblib.dump(kmeans, MODEL_PATH)
    print("✅ Budget model trained and saved successfully!")

def load_budget_model():
    """Load or train model."""
    if not os.path.exists(MODEL_PATH):
        print("⚠️ No budget model found. Training new one...")
        train_budget_model()
    return joblib.load(MODEL_PATH)

def recommend_budget(user_expense=None):
    """Smart budget recommendation based on history and ML clustering."""
    model = load_budget_model()

    # Handle default
    if user_expense is None:
        user_expense = 5000.0

    # Load data for historical comparison
    if os.path.exists(DATA_PATH):
        df = pd.read_csv(DATA_PATH)
        if not df.empty and "Date" in df.columns and "Amount" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
            df["Month"] = df["Date"].dt.to_period("M")
            monthly_avg = df.groupby("Month")["Amount"].mean().sort_index()

            if len(monthly_avg) > 1:
                change = ((monthly_avg.iloc[-1] - monthly_avg.iloc[-2]) / monthly_avg.iloc[-2]) * 100
                trend_msg = f"📊 You spent {abs(change):.1f}% {'more' if change > 0 else 'less'} than last month."
            else:
                trend_msg = "📊 Not enough data for trend analysis."
        else:
            trend_msg = "📊 No valid expense data found."
    else:
        trend_msg = "📊 No previous data found."

    # ML prediction cluster
    cluster = model.predict([[user_expense, user_expense * 0.2]])[0]

    if cluster == 0:
        category = "🟢 Saver"
        suggestion = f"Keep it up! Ideal budget: ₹{user_expense * 1.1:.2f}"
    elif cluster == 1:
        category = "🟡 Balanced Spender"
        suggestion = f"Good control. Suggested budget: ₹{user_expense * 1.05:.2f}"
    else:
        category = "🔴 High Spender"
        suggestion = f"Consider reducing expenses. Target budget: ₹{user_expense * 0.9:.2f}"

    return f"{category} — {suggestion}\n{trend_msg}"
