import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import requests
import uuid 
from modules.checklist_generator import ChecklistGenerator

# 🟢 CONFIGURATION FOR API (Now includes Auth endpoints)
FLASK_API_URL = "http://127.0.0.1:5000/api/transactions"
FLASK_AUTH_URL = "http://127.0.0.1:5000/api" # Base URL for login/signup

# Global DataFrame placeholder
df = pd.DataFrame() 

# --- DATA LOADING (MODIFIED FOR AUTH) ---
@st.cache_data(ttl=300) 
def load_data(user_id):
    """Fetches data from the Flask API, filtered by user_id."""
    if not user_id:
        return pd.DataFrame()
        
    try:
        # 🟢 CRITICAL: Pass user_id as a query parameter
        response = requests.get(FLASK_API_URL, params={'user_id': user_id})
        
        if response.status_code == 200:
            data = response.json()
            df_loaded = pd.DataFrame(data)
            
            if not df_loaded.empty:
                df_loaded['Date'] = pd.to_datetime(df_loaded['Date'])
                df_loaded['Amount'] = pd.to_numeric(df_loaded['Amount'])
            
            return df_loaded
        else:
            st.error(f"Failed to fetch data from API. Status: {response.status_code}")
            return pd.DataFrame()
    except requests.exceptions.ConnectionError:
        st.error("🚨 Connection Error: Is your Flask server running?")
        return pd.DataFrame()


# ---------- CONFIGURATION ----------
st.set_page_config(page_title="Money Tracker", page_icon="💰", layout="centered")

# ---------- INITIALIZE SESSION (MODIFIED) ----------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
# 🟢 NEW: Store the User ID after successful login
if "user_id" not in st.session_state:
    st.session_state.user_id = None 


# --- LOGIN / SIGNUP PAGE (MODIFIED) ---
def login_page():
    st.title("💰 Smart Money Tracker")
    st.subheader("Account Access")

    option = st.radio("Select Option:", ["Login", "Sign Up"], horizontal=True)

    with st.form("auth_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button(option)
    
    if submit:
        if option == "Login":
            url = f"{FLASK_AUTH_URL}/login"
            response = requests.post(url, json={"username": username, "password": password})
            
            if response.status_code == 200:
                data = response.json()
                st.session_state.logged_in = True
                st.session_state.username = data['username']
                st.session_state.user_id = data['user_id'] # 🟢 Store the ID
                st.success(f"Welcome back, {st.session_state.username}! 🎉")
                st.rerun()
            else:
                st.error(response.json().get('error', 'Login failed. Check credentials.'))

        elif option == "Sign Up":
            url = f"{FLASK_AUTH_URL}/signup"
            response = requests.post(url, json={"username": username, "password": password})
            
            if response.status_code == 201:
                st.success("✅ Account created successfully! Please log in.")
            else:
                st.error(response.json().get('error', 'Sign Up failed.'))

    st.markdown("---")
    st.caption("Made with ❤️ using Streamlit")

@st.cache_data(ttl=60)
def load_data(user_id):
    """Fetches transaction data from the Flask API for the specific user."""
    if not user_id:
        return pd.DataFrame() 

    try:
        url = f"{FLASK_API_URL}?user_id={user_id}" 
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json().get('transactions', [])
            df = pd.DataFrame(data)
            
            if not df.empty:
                df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
                df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce')
                # Ensure 'id' exists and is a string for button keys
                if 'id' in df.columns:
                    df['id'] = df['id'].astype(str)
                df.dropna(subset=['Date', 'Amount'], inplace=True)
                return df
            return pd.DataFrame()
        # ... (error handling)
    except Exception as e:
        # ... (error handling)
        return pd.DataFrame()

def delete_transaction(transaction_id, user_id):
    """Sends a DELETE request to the API for a specific transaction."""
    try:
        # Note: We assume the Flask API supports DELETE on /api/transactions/{id}?user_id=...
        url = f"{FLASK_API_URL}/{transaction_id}?user_id={user_id}"
        response = requests.delete(url, timeout=10)
        
        if response.status_code == 200 or response.status_code == 204:
            st.success("Transaction deleted successfully! Refreshing data...")
            load_data.clear()
            # Rerunning immediately to reflect the deletion
            st.rerun() 
        elif response.status_code == 404:
            st.error("Error: Transaction not found.")
        else:
            st.error(f"Failed to delete transaction. Status: {response.status_code}. Response: {response.text}")
    except requests.exceptions.ConnectionError:
        st.error("API connection failed during deletion. Ensure Flask server is running.")
    except Exception as e:
        st.error(f"An unexpected error occurred during deletion: {e}")

# ---------- MAIN APP AFTER LOGIN (MODIFIED) ----------
def main_app():
    # 🟢 CRITICAL: Load data using the user_id
    global df
    df = load_data(st.session_state.user_id)
    
    # Ensure df is accessible and loaded, otherwise display error
    if st.session_state.user_id is None:
        st.error("Authentication session lost. Please log out and log in again.")
        return

    st.sidebar.title(f"Welcome, {st.session_state.username} 👋")
    page = st.sidebar.radio(
        "Navigate to:",
        ["🏠 Home", "➕ Add Expense", "📊 Budget Recommendation", "📝 Checklist", "📈 Dashboard"]
    )

    # --- HOME PAGE ---
    if page == "🏠 Home":
        # ... (Home page content remains the same) ...
        st.title("💰 Smart Money Tracker")
        st.markdown("### Welcome to your personal finance assistant 💸")
        # ... (rest of the home page) ...

     # --- ADD EXPENSE PAGE ---
    elif page == "➕ Add Expense":
        st.title("➕ Add Expense / Income")

        sub_page = st.radio(
            "Select Option",
            ["💵 Add New Entry", "📋 View All Records"],
            horizontal=True
        )

        # --- Add Entry Section (MODIFIED) ---
        if sub_page == "💵 Add New Entry":
            st.subheader("💰 Add a New Transaction")

            with st.form("expense_form"):
                date = st.date_input("Date")
                description = st.text_input("Description (e.g., Grocery, Salary, Rent)")
                amount = st.number_input("Amount (₹)", min_value=0.0, format="%.2f")
                trans_type = st.selectbox("Type", ["Credit (Income)", "Debit (Expense)"])
                category = st.selectbox(
                    "Category",
                    ["Food", "Travel", "Shopping", "Bills", "Salary", "Entertainment", "Other"]
                )
                submit = st.form_submit_button("Save Entry")

                if submit:
                    if not description.strip():
                        st.error("⚠️ Please enter a valid description.")
                    elif amount <= 0:
                        st.error("⚠️ Amount must be greater than ₹0.")
                    else:
                        # 🟢 MODIFIED API CALL: Include user_id
                        new_data = {
                            "Date": date.strftime('%Y-%m-%d'),
                            "Description": description,
                            "Amount": amount,
                            "Type": trans_type,
                            "Category": category,
                            "user_id": st.session_state.user_id # 🟢 CRITICAL: Send user_id
                        }
                        
                        try:
                            api_response = requests.post(FLASK_API_URL, json=new_data)
                            
                            if api_response.status_code == 201:
                                st.success(f"✅ Entry Added Successfully! ({trans_type} - {category})") 
                                st.cache_data.clear() 
                                st.rerun() 
                            else:
                                st.error(f"❌ Failed to add transaction. Server error: {api_response.json().get('error', 'Unknown error')}")
                                
                        except requests.exceptions.ConnectionError:
                            st.error("🚨 Connection error: Is your Flask server running?")
            
        # --- View Records Section ---
       # ---------- VIEW ALL RECORDS SECTION ----------
        elif sub_page == "📄 View All Records":
         st.header("📄 All Financial Records")
    
        # 🟢 CRITICAL: Load data using the user_id (Ensure this function is defined above)
         df = load_data(st.session_state.user_id) 

         if df.empty:
          st.info("No records found.")
          return

    # Critical check: Must have a unique ID for the delete button keying
        if 'id' not in df.columns:
         st.error("Missing 'id' field in transaction data. Cannot enable deletion.")
         st.dataframe(df, use_container_width=True) 
         return

        st.warning("⚠️ Clicking 'Delete' is irreversible. Ensure your Flask server is running.")
    
        df_display = df.sort_values(by='Date', ascending=False)
    
    # --- 1. Display Header Row ---
        col_date, col_desc, col_cat, col_amt, col_del = st.columns([1, 2, 1, 1, 0.8])
        col_date.markdown("**Date**")
        col_desc.markdown("**Description**")
        col_cat.markdown("**Category**")
        col_amt.markdown("**Amount**")
        col_del.markdown("**Action**")
        st.markdown("---") 
    
    # --- 2. Display Interactive Rows ---
        for index, row in df_display.iterrows():
        # Re-create columns for each row
         col_date, col_desc, col_cat, col_amt, col_del = st.columns([1, 2, 1, 1, 0.8])
        
         transaction_id_str = str(row['id']) 
         date_str = row['Date'].strftime('%Y-%m-%d')
         amount_str = f"₹ {row['Amount']:,.2f}"
        
         col_date.write(date_str)
         col_desc.write(f"**{row['Description']}** ({row['Type']})")
         col_cat.write(row['Category'])
         col_amt.write(amount_str)
        
        # The Delete button calls the function defined at the top level
        if col_del.button("❌ Delete", key=f"del_{transaction_id_str}", type="primary"):
            delete_transaction(transaction_id_str, st.session_state.user_id)  

    # --- BUDGET RECOMMENDATION PAGE ---
    elif page == "📊 Budget Recommendation":
        st.title("📊 Budget Recommendation")

        if df.empty:
            st.warning("No data available. Please add income and expenses first.")
            return

        # ... (rest of budget logic using the globally loaded df remains the same) ...
        total_income = df[df["Type"].str.contains("Income", case=False, na=False)]["Amount"].sum()
        total_expense = df[df["Type"].str.contains("Expense", case=False, na=False)]["Amount"].sum()
        savings = total_income - total_expense
        # ... (rest of the page logic) ...
        st.subheader("💰 Current Expense Summary")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Income", f"₹{total_income:,.2f}")
        col2.metric("Total Expense", f"₹{total_expense:,.2f}")
        col3.metric("Savings", f"₹{savings:,.2f}")

        # ... (rest of charts and recommendations) ...
        # Expense by category
        st.subheader("📈 Expense by Category")

        category_expense = (
            df[df["Type"].str.contains("Expense", case=False, na=False)]
            .groupby("Category")["Amount"]
            .sum()
        )

        if not category_expense.empty:
            colors = plt.cm.Paired(range(len(category_expense)))

            fig, ax = plt.subplots(figsize=(6, 6))
            wedges, texts, autotexts = ax.pie(
                category_expense,
                labels=None,
                autopct='%1.1f%%',
                startangle=90,
                colors=colors,
                textprops={'color': "white", 'weight': 'bold', 'fontsize': 9}
            )

            ax.legend(
                wedges,
                [f"{cat} (₹{amt:,.0f})" for cat, amt in zip(category_expense.index, category_expense)],
                title="Categories",
                loc="center left",
                bbox_to_anchor=(1, 0, 0.5, 1),
                fontsize=9
            )

            ax.set_title("Expenses by Category", fontsize=14, fontweight='bold')
            plt.tight_layout()
            st.pyplot(fig)
        else:
            st.info("No expense data available yet.")
        # Budget recommendations
        st.subheader("🧠 Suggested Budget Allocation (based on your data)")

        if total_income > 0:
            st.write("Here’s an ideal budget distribution based on the **50/30/20 rule** and your current data:")

            needs = total_income * 0.5
            wants = total_income * 0.3
            savings_target = total_income * 0.2

            col1, col2, col3 = st.columns(3)
            col1.metric("💼 Needs (50%)", f"₹{needs:,.2f}")
            col2.metric("🎉 Wants (30%)", f"₹{wants:,.2f}")
            col3.metric("🏦 Savings (20%)", f"₹{savings_target:,.2f}")

            if total_expense > total_income:
                st.warning("⚠️ Your expenses exceed your income. Try cutting down on non-essential spending.")
            elif savings < savings_target:
                st.info("💡 You're saving less than recommended. Consider reducing entertainment or shopping expenses.")
            else:
                st.success("✅ You're managing your finances well! Keep it up 💪")

        else:
            st.warning("No income data found. Add income entries to get budget suggestions.")

    # --- CHECKLIST PAGE ---
    elif page == "📝 Checklist":
      st.title("📝 Monthly Checklist")
    
    # 1. Initialize State Dictionaries (for stable tracking)
      if "completion_status" not in st.session_state:
        st.session_state.completion_status = {}
        
      if "custom_checklist_data" not in st.session_state:
        st.session_state.custom_checklist_data = [] 

    # 2. Get Auto-Generated Data
    
    # 🚨 FIX: Instantiate ChecklistGenerator WITHOUT arguments
      try:
        cg = ChecklistGenerator()
      except Exception as e:
        st.error(f"Error initializing ChecklistGenerator: {e}. Please ensure the class is correctly imported.")
        return

      df_all = df.copy() # Get the data
    
      if df_all.empty:
        st.warning("No data available to generate a checklist. Please add entries first.")
        return

    # 🚨 FIX: Pass the DataFrame to the generation method instead
    # Auto-generated checklist items
      auto_checklist_df = cg.generate_checklist(df_all)
    
    # =========================================================
    # 3. Custom Checklist Section
    # =========================================================
      st.markdown("### ➕ Add Custom Checklist Item")

      with st.form("custom_checklist_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            custom_description = st.text_input("Description", placeholder="e.g., Credit Card Bill")
            custom_amount = st.number_input("Amount (₹)", min_value=0.0, step=100.0)
        with col2:
            custom_category = st.text_input("Category", placeholder="e.g., Bills / Personal")
            custom_due = st.date_input("Next Due Date", datetime.now())

        add_button = st.form_submit_button("Add to Checklist")

      if add_button and custom_description and custom_amount > 0:
        new_item = {
            "Description": custom_description,
            "Month": datetime.now().strftime("%B %Y"),
            "Category": custom_category if custom_category else "Custom",
            "Average Amount": custom_amount,
            "Next Due": pd.to_datetime(custom_due),
        }
        st.session_state.custom_checklist_data.append(new_item)
        st.success(f"✅ Added '{custom_description}' to checklist!")
        st.rerun() # Rerun to apply the change immediately

    # 4. Combine Auto + Custom into a Single DataFrame
      custom_checklist_df = pd.DataFrame(st.session_state.custom_checklist_data)
    
      if 'Next Due' in auto_checklist_df.columns:
        auto_checklist_df['Next Due'] = pd.to_datetime(auto_checklist_df['Next Due'])

    # Combine dataframes
      if auto_checklist_df.empty and custom_checklist_df.empty:
        st.info("No items to display in the checklist.")
        return
      elif auto_checklist_df.empty:
        full_checklist_df = custom_checklist_df
      elif custom_checklist_df.empty:
        full_checklist_df = auto_checklist_df
      else:
        full_checklist_df = pd.concat(
            [auto_checklist_df, custom_checklist_df],
            ignore_index=True
        )

    # 5. Display and Update Checklist (Using Session State for Persistence)
      st.markdown("### ✅ Monthly Checklist")
      st.markdown("Mark items you have paid:")
    
      completed_count = 0
    
    # Iterate through the combined DataFrame to create checkboxes
      for i, row in full_checklist_df.iterrows():
        # Create a STABLE unique key based on content for the completion status
        stable_state_key = f"{row['Description']}_{row['Next Due'].date()}"
        
        # Initialize completion status if this is a new item
        if stable_state_key not in st.session_state.completion_status:
            st.session_state.completion_status[stable_state_key] = False

        # Get the current status from state
        is_completed = st.session_state.completion_status[stable_state_key]

        display_text = (
            f"**{row['Description']}** — ₹{row['Average Amount']:.2f} ({row['Category']}) "
            f"— Due: **{row['Next Due'].strftime('%Y-%m-%d')}**"
        )
        
        # Checkbox key must be unique and stable across reruns
        checked = st.checkbox(
            display_text,
            value=is_completed,
            key=f"check_{i}_{stable_state_key}" # Unique key for Streamlit component
        )

        # Update the state dictionary if the value changes
        if checked != is_completed:
            st.session_state.completion_status[stable_state_key] = checked
            st.rerun() # Rerun to apply the checkmark visually and update summary
            
        if checked:
            completed_count += 1

    # 6. Summary and DataFrames
      st.markdown("---")
      st.write(f"**Completed items:** **`{completed_count}`** / **`{len(full_checklist_df)}`**")

    # Display Auto-generated items
      if not auto_checklist_df.empty:
        st.subheader("Predicted recurring items (Auto-generated)")
        st.dataframe(auto_checklist_df.style.format({
            "Average Amount": "₹ {:,.2f}", 
            "Next Due": lambda t: t.strftime('%Y-%m-%d')
        }), use_container_width=True)

    # Display Custom items
      if not custom_checklist_df.empty:
        st.subheader("Custom items")
        # Attach the 'Completed' status for display purposes only
        custom_checklist_df['Completed'] = custom_checklist_df.apply(
            lambda row: st.session_state.completion_status.get(f"{row['Description']}_{row['Next Due'].date()}", False), 
            axis=1
        )
        st.dataframe(custom_checklist_df, use_container_width=True)


    # 7. Optional: Clear buttons
      col_clear_auto, col_clear_custom = st.columns(2)
      with col_clear_auto:
        # Reset the completion status for all items
        if st.button("Reset Completion Status"):
            st.session_state.completion_status = {}
            st.rerun()
            
      with col_clear_custom:
        # Clear the list of custom items
        if st.button("Clear All Custom Items"):
            st.session_state.custom_checklist_data = []
            st.rerun()
    # --- DASHBOARD PAGE ---
    elif page == "📈 Dashboard":
        st.title("📈 Dashboard")
        st.info("This will display all your financial summaries and insights.")
        if df.empty:
         st.warning("No data available. Please add some transactions first.")
         return

        st.markdown("### 📊 Overview Summary")

        total_income = df[df["Type"].str.contains("Income", case=False)]["Amount"].sum()
        total_expense = df[df["Type"].str.contains("Expense", case=False)]["Amount"].sum()
        balance = total_income - total_expense

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Income", f"₹{total_income:,.2f}")
        col2.metric("Total Expense", f"₹{total_expense:,.2f}")
        col3.metric("Current Balance", f"₹{balance:,.2f}")

        st.markdown("---")
        st.subheader("📅 Monthly Expense Trend")

        # Monthly Trend
        df["Month"] = df["Date"].dt.to_period("M").astype(str)
        monthly_trend = df[df["Type"].str.contains("Expense", case=False)].groupby("Month")["Amount"].sum()

        if not monthly_trend.empty:
         fig, ax = plt.subplots(figsize=(7, 3))
         ax.plot(monthly_trend.index, monthly_trend.values, marker="o")
         ax.set_xlabel("Month")
         ax.set_ylabel("Total Expenses (₹)")
         ax.set_title("Monthly Expense Trend")
         plt.xticks(rotation=45)
         st.pyplot(fig)
        else:
         st.info("Add more expenses to view the trend.")

        st.markdown("---")
        st.subheader("📂 Expense Breakdown by Category")

        category_expense = (
         df[df["Type"].str.contains("Expense", case=False)]
         .groupby("Category")["Amount"]
         .sum()
         .sort_values(ascending=False)
         )

        if not category_expense.empty:
         fig, ax = plt.subplots(figsize=(7, 4))
         ax.bar(category_expense.index, category_expense.values)
         ax.set_xlabel("Category")
         ax.set_ylabel("Amount (₹)")
         ax.set_title("Category-wise Expenses")
         plt.xticks(rotation=45)
         st.pyplot(fig)
        else:
         st.info("No expenses found for category breakdown.")

        st.markdown("---")
        st.subheader("💵 Income vs Expense Comparison")

        df["IE"] = df["Type"].apply(lambda x: "Income" if "Income" in x else "Expense")
        comp = df.groupby("IE")["Amount"].sum()

        fig, ax = plt.subplots(figsize=(5, 3))
        ax.bar(comp.index, comp.values)
        ax.set_title("Income vs Expense")
        st.pyplot(fig)

        st.markdown("---")
        st.subheader("🔥 Top 5 Highest Expense Categories")

        top_5 = category_expense.head(5)
        st.table(top_5.reset_index().rename(columns={"index": "Category", "Amount": "Total Spent"}))

     # Logout option
    if st.sidebar.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.user_id = None # 🟢 CRITICAL: Clear User ID on logout
        st.cache_data.clear()
        st.rerun()

# ---------- MAIN EXECUTION ----------
if not st.session_state.logged_in:
    login_page()
else:
    main_app()