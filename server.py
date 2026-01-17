from flask import Flask, request, jsonify
import os
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import pandas as pd
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

# --- Load Environment Variables ---
load_dotenv() 

# --- Import your existing logic modules ---
from modules.checklist_generator import ChecklistGenerator 
from modules.categorizer import CategoryPredictor


# --- DATABASE PATH SETUP (Robust, Absolute Path) ---
basedir = os.path.abspath(os.path.dirname(__file__))
data_folder = os.path.join(basedir, 'data')
DB_URI = 'sqlite:///' + os.path.join(data_folder, 'money_tracker.db') 


# --- APP SETUP & CONFIGURATION ---
app = Flask(__name__)

app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'default_fallback_key') 
app.config['SQLALCHEMY_DATABASE_URI'] = DB_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- DATABASE MODEL: User ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

    transactions = db.relationship('Transaction', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
# --- DATABASE MODEL: Transaction ---
class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    Date = db.Column(db.Date, nullable=False)
    Description = db.Column(db.String(200), nullable=False)
    Amount = db.Column(db.Float, nullable=False)
    Type = db.Column(db.String(50), nullable=False)
    Category = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    # 🚨 CRITICAL FIX: Add 'id' to the dictionary output
    def to_dict(self):
        # Helper function to convert DB object to a dictionary for JSON output
        return {
            'id': self.id, # <--- THIS IS THE MISSING FIELD
            'Date': self.Date.strftime('%Y-%m-%d'),
            'Description': self.Description,
            'Amount': self.Amount,
            'Type': self.Type,
            'Category': self.Category
        }

# -----------------------------------------------------------------------
# --- FLASK API ROUTES (For Streamlit Frontend) ---
# -----------------------------------------------------------------------

# --- NEW AUTHENTICATION ROUTES ---

@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"error": "Missing username or password"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "User already exists"}), 409

    new_user = User(username=username)
    new_user.set_password(password)
    
    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"message": "User created successfully!", "user_id": new_user.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Database error: {e}"}), 500

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    user = User.query.filter_by(username=username).first()

    if user and user.check_password(password):
        # Success: Return the user's ID to be stored in the frontend session
        return jsonify({"message": "Login successful", "user_id": user.id, "username": user.username}), 200
    
    return jsonify({"error": "Invalid username or password"}), 401

# --- MODIFIED /api/transactions Routes (Crucial for filtering) ---

@app.route('/api/transactions', methods=['GET'])
def get_all_transactions():
    """Fetches all transactions for the logged-in user."""
    user_id = request.args.get('user_id') 

    if not user_id:
        return jsonify({"error": "User ID required"}), 400

    try:
        user_id = int(user_id)
    except ValueError:
        return jsonify({"error": "Invalid User ID format"}), 400

    # Query only transactions belonging to this user
    transactions = db.session.scalars(db.select(Transaction).filter_by(user_id=user_id)).all()
    # 🚨 This now correctly uses the modified to_dict() with the 'id'
    all_transactions = [t.to_dict() for t in transactions] 
    
    # NOTE: Wrap list in a dictionary to align with Streamlit's load_data structure
    return jsonify({"transactions": all_transactions}), 200

@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    """Adds a new transaction, associating it with the user."""
    data = request.get_json()
    user_id = data.get('user_id')
    
    if not data or not user_id:
        return jsonify({"error": "No data or User ID provided"}), 400

    try:
        new_transaction = Transaction(
            Date=datetime.strptime(data['Date'], '%Y-%m-%d').date(),
            Description=data['Description'],
            Amount=float(data['Amount']),
            Type=data['Type'],
            Category=data['Category'],
            user_id=int(user_id) # Assign the current user's ID
        )
        
        db.session.add(new_transaction)
        db.session.commit()
        
        return jsonify({"message": "Transaction added successfully!", "id": new_transaction.id}), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Error adding transaction: {e}"}), 500

# 🟢 NEW: DELETE Route for the Streamlit Delete button
@app.route('/api/transactions/<int:transaction_id>', methods=['DELETE'])
def delete_transaction_route(transaction_id):
    """Deletes a specific transaction by ID, ensuring it belongs to the user."""
    user_id = request.args.get('user_id', type=int)

    if not user_id:
        return jsonify({"error": "User ID required"}), 400
    
    # 🚨 CRITICAL: Ensure the user owns the transaction before deletion
    transaction = db.session.scalars(
        db.select(Transaction).filter_by(id=transaction_id, user_id=user_id)
    ).first()

    if not transaction:
        return jsonify({"error": "Transaction not found or not authorized"}), 404

    try:
        db.session.delete(transaction)
        db.session.commit()
        return jsonify({"message": "Transaction deleted"}), 200 # Using 200 is fine, 204 is also common
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Error deleting transaction: {e}"}), 500


# -----------------------------------------------------------------------
# --- MAIN EXECUTION ---
# -----------------------------------------------------------------------
if __name__ == '__main__':
    with app.app_context():
        # Ensure the 'data' folder exists before creating the DB file
        os.makedirs(data_folder, exist_ok=True)
        db.create_all()
        
    print("\n* Flask API running on http://127.0.0.1:5000/\n")
    # Set debug=False for production, but it's useful for development
    app.run(debug=True, port=5000)