# modules/categorizer.py

import pandas as pd
from datetime import datetime, timedelta

class CategoryPredictor:
    def __init__(self, data_path="data/expenses.csv"):
        self.data_path = data_path
        try:
            self.df = pd.read_csv(self.data_path)
        except FileNotFoundError:
            self.df = pd.DataFrame(columns=["Date", "Description", "Category", "Amount", "Type"])

    def predict_category(self, description):
        """Predict category from transaction description (basic keyword model)"""
        keywords = {
            "bill": "Bills",
            "rent": "Bills",
            "wifi": "Bills",
            "electricity": "Bills",
            "recharge": "Bills",
            "subscription": "Bills",
            "food": "Food",
            "restaurant": "Food",
            "movie": "Entertainment",
            "shop": "Shopping",
            "salary": "Salary",
            "freelance": "Income",
        }

        desc = description.lower()
        for word, category in keywords.items():
            if word in desc:
                return category
        return "Other"

    def predict_next_month(self):
        """
        Predict checklist for next month using recurring patterns (Bills, Subscriptions, etc.)
        """

        if self.df.empty:
            return []

        self.df["Date"] = pd.to_datetime(self.df["Date"], errors="coerce")
        self.df["Month"] = self.df["Date"].dt.to_period("M")

        # Focus only on Debit (Expense) entries
        expenses = self.df[self.df["Type"].str.contains("Debit", na=False)]

        # Identify repeating or monthly-like patterns
        recurring = (
            expenses.groupby("Description")["Month"]
            .nunique()
            .reset_index()
            .query("Month >= 2")  # appeared in at least 2 months
        )

        checklist = []
        for _, row in recurring.iterrows():
            desc = row["Description"]
            cat = expenses.loc[expenses["Description"] == desc, "Category"].iloc[0]
            avg_amt = expenses.loc[expenses["Description"] == desc, "Amount"].mean()
            checklist.append(
                {
                    "Description": desc,
                    "Category": cat,
                    "Average Amount": round(avg_amt, 2),
                    "Next Due": (self.df["Date"].max() + timedelta(days=30)).strftime("%Y-%m-%d"),
                }
            )

        return checklist
