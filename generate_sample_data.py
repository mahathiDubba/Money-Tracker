import pandas as pd
import os

# Define the folder path
os.makedirs("data", exist_ok=True)

# Create sample data
data = [
    ["2025-10-01", "Salary Credit", "Salary", 35000, "Credit (Income)"],
    ["2025-10-02", "Rent Payment", "Bills", 12000, "Debit (Expense)"],
    ["2025-10-03", "Groceries", "Food", 2500, "Debit (Expense)"],
    ["2025-10-05", "Internet Bill", "Bills", 800, "Debit (Expense)"],
    ["2025-10-10", "Freelance Project", "Income", 5000, "Credit (Income)"],
    ["2025-10-15", "Movie Night", "Entertainment", 700, "Debit (Expense)"],
    ["2025-10-18", "Electricity Bill", "Bills", 1000, "Debit (Expense)"],
    ["2025-10-22", "Shopping", "Shopping", 2500, "Debit (Expense)"],
    ["2025-10-28", "Dinner at Café", "Food", 1000, "Debit (Expense)"]
]

# Convert to DataFrame
df = pd.DataFrame(data, columns=["Date", "Description", "Category", "Amount", "Type"])

# Save to CSV
df.to_csv("data/expenses.csv", index=False)

print("✅ Sample data created successfully! (Saved as data/expenses.csv)")
