import pandas as pd
import os

DATA_PATH = "data/expenses.csv"

def generate_financial_tips():
    """Generate smart financial advice based on spending patterns."""
    if not os.path.exists(DATA_PATH):
        return ["⚠️ No expense data found yet. Add expenses to get personalized tips!"]

    df = pd.read_csv(DATA_PATH)
    if df.empty or "Category" not in df.columns or "Amount" not in df.columns:
        return ["⚠️ Not enough valid data to generate tips."]

    # Aggregate spending by category
    category_spending = df.groupby("Category")["Amount"].sum().sort_values(ascending=False)

    tips = []
    total_spent = category_spending.sum()
    if total_spent == 0:
        return ["⚠️ No recorded spending yet."]

    # Check for top spending categories
    top_category = category_spending.idxmax()
    top_percent = (category_spending.max() / total_spent) * 100

    if top_percent > 40:
        tips.append(f"💡 You’re spending {top_percent:.1f}% on **{top_category}** — consider reducing it slightly.")
    else:
        tips.append(f"✅ Your spending is well balanced across categories.")

    # Category-specific suggestions
    for cat, amt in category_spending.items():
        if cat.lower() == "food" and amt > 2000:
            tips.append("🍔 Try cooking at home twice a week — could save ₹500+ monthly.")
        elif cat.lower() == "transport" and amt > 1000:
            tips.append("🚗 Consider using public transport or shared rides to save fuel costs.")
        elif cat.lower() == "shopping" and amt > 1500:
            tips.append("🛍️ Limit impulsive buys — make a list before shopping!")
        elif cat.lower() == "entertainment" and amt > 800:
            tips.append("🎬 Try more free activities like reading or walks to cut entertainment costs.")
        elif cat.lower() == "utilities" and amt > 1200:
            tips.append("💡 Turn off unused appliances — electricity bills can drop by 10-15%.")
        elif cat.lower() == "education" and amt > 2000:
            tips.append("📚 Consider free or discounted online courses instead of costly ones.")
        elif cat.lower() == "groceries" and amt > 2500:
            tips.append("🛒 Use discount apps or bulk buy essentials to save more.")

    if len(tips) < 2:
        tips.append("🎯 You’re on track! Keep monitoring your spending habits.")

    return tips
