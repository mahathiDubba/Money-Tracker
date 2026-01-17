import pandas as pd
from datetime import datetime, timedelta
import numpy as np

class ChecklistGenerator:
    """
    Analyzes transaction history to predict recurring monthly expenses.
    (Less strict filtering to ensure your bills show up.)
    """
    
    def __init__(self):
        # The Streamlit app calls ChecklistGenerator() without arguments
        pass

    def generate_checklist(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generates a DataFrame of recurring items based on historical data.
        """
        if df.empty:
            return pd.DataFrame(columns=["Description", "Category", "Average Amount", "Next Due"])

        # 1. Prepare Data
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        df.dropna(subset=['Date', 'Description', 'Amount', 'Type'], inplace=True)

        # 2. Focus on common recurring bills.
        # EXPLICITLY INCLUDE 'Bills', 'Rent', and 'SIP' to ensure they are picked up.
        recurring_expenses = df[
            (df['Type'] == 'Debit (Expense)') & 
            (df['Category'].isin(['Bills', 'Rent', 'SIP', 'Investment'])) 
        ].copy()

        if recurring_expenses.empty:
            return pd.DataFrame(columns=["Description", "Category", "Average Amount", "Next Due"])

        recurring_expenses['GroupKey'] = recurring_expenses['Description'] + '_' + recurring_expenses['Category']

        recurring_items = []
        today = pd.to_datetime(datetime.now().date())

        for key, group in recurring_expenses.groupby('GroupKey'):
            group = group.sort_values(by='Date', ascending=False)
            
            # Must have at least one payment
            if group.empty:
                continue

            last_date = group['Date'].iloc[0]
            
            # Default period is 30 days
            days_to_add = 30
            
            # If multiple payments exist, try to calculate the actual average period
            if len(group) >= 2:
                date_diffs = group['Date'].diff().dropna().dt.days
                if not date_diffs.empty:
                    avg_period = np.mean(date_diffs)
                    # Use the calculated average period if it's monthly (25-35 days)
                    if 25 <= avg_period <= 35:
                        days_to_add = int(round(avg_period))
            
            avg_amount = group['Amount'].mean()
            estimated_next_due = last_date + timedelta(days=days_to_add)
            
            # CRITERION: Item is considered 'due' if the last payment was over 25 days ago
            days_since_last_paid = (today - last_date).days
            
            # Show the item if it's highly likely to be due now or soon
            if days_since_last_paid >= 25 or estimated_next_due >= today:
            
                recurring_items.append({
                    "Description": group['Description'].iloc[0],
                    "Category": group['Category'].iloc[0],
                    "Average Amount": avg_amount,
                    "Next Due": estimated_next_due.date(),
                })

        # 3. Finalize and Clean Output
        checklist_df = pd.DataFrame(recurring_items).drop_duplicates(subset=['Description', 'Category'])
        
        checklist_df['Month'] = today.strftime("%B %Y")
        
        if not checklist_df.empty:
            checklist_df = checklist_df.sort_values(by='Next Due')
            checklist_df = checklist_df[[
                "Description", "Category", "Average Amount", "Next Due", "Month"
            ]]
            
        return checklist_df