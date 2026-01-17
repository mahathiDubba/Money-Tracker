import pandas as pd
import os

DATA_PATH = os.path.join("data", "expenses.csv")

def load_data():
    """Load existing expense data or create a new one if not found."""
    if not os.path.exists(DATA_PATH):
        df = pd.DataFrame(columns=["Date", "Category", "Amount", "Description"])
        df.to_csv(DATA_PATH, index=False)
    else:
        df = pd.read_csv(DATA_PATH)
    
    # Ensure date is in datetime format
    if 'Date' in df.columns:
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    
    return df

def save_data(df):
    """Save expense data back to the CSV file."""
    df.to_csv(DATA_PATH, index=False)

def add_expense(date, category, amount, description):
    """Add a new expense record to the dataset."""
    df = load_data()
    new_entry = pd.DataFrame({
        "Date": [pd.to_datetime(date, errors='coerce')],
        "Category": [category],
        "Amount": [float(amount)],
        "Description": [description]
    })
    df = pd.concat([df, new_entry], ignore_index=True)
    save_data(df)
    return df

def get_summary():
    """Return basic summary for display in dashboard."""
    df = load_data()
    total = df['Amount'].sum()
    by_category = df.groupby("Category")['Amount'].sum().sort_values(ascending=False)
    return total, by_category
