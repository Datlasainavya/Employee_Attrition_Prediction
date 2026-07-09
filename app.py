from flask import Flask, render_template, request
import numpy as np
import pandas as pd
import pickle
import sqlite3
import os

app = Flask(__name__)

DB_PATH = "employee.db"

def init_db():
    """Ensures database exists with correct unique configurations."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employee_predictions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        age INTEGER,
        income INTEGER,
        satisfaction INTEGER,
        years INTEGER,
        overtime INTEGER,
        jobrole INTEGER,
        prediction TEXT,
        UNIQUE(age, income, satisfaction, years, overtime, jobrole)
    )
    """)
    conn.commit()
    conn.close()

# Force initialization on startup
init_db()

try:
    model = pickle.load(open("model.pkl", "rb"))
except FileNotFoundError:
    model = None
    print("Warning: model.pkl not found!")

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/predict", methods=["POST"])
def predict():
    if model is None:
        return render_template("index.html", prediction_text="Error: Model missing.")

    # 1. Gather inputs
    try:
        age = int(request.form["age"])
        income = int(request.form["income"])
        satisfaction = int(request.form["satisfaction"])
        years = int(request.form["years"])
        overtime = int(request.form["overtime"])
        jobrole = int(request.form["jobrole"])
    except (ValueError, KeyError):
        return render_template("index.html", prediction_text="Error: Invalid form inputs.")

    # ADDED: DATA VALIDATION GATEWAY
    # Reject illogical numbers BEFORE feeding them to the model
    
    if age < 18 or age > 100:
        return render_template("index.html", prediction_text="Error: Age must be a realistic number between 18 and 100.")
        
    if income <= 0:
        return render_template("index.html", prediction_text="Error: Monthly income must be a positive number greater than 0.")
        
    if years < 0:
        return render_template("index.html", prediction_text="Error: 'Years at Company' cannot be a negative number.")

    if years > (age - 18):
        return render_template("index.html", prediction_text="Error: 'Years at Company' cannot logically be greater than your total working age.")
        
    if satisfaction < 1 or satisfaction > 4:
        return render_template("index.html", prediction_text="Error: Job Satisfaction must be an integer score from 1 to 4.")

    # 2. Build DataFrame
    input_data = pd.DataFrame(
        [[age, income, satisfaction, years, overtime, jobrole]],
        columns=['Age', 'MonthlyIncome', 'JobSatisfaction', 'YearsAtCompany', 'OverTime', 'JobRole']
    )

    # 3. Model Prediction
    prediction = model.predict(input_data)
    result = "Employee likely to leave" if prediction[0] == 1 else "Employee likely to stay"

    # 4. Database operations protected inside a try-catch block
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
        INSERT INTO employee_predictions
        (age, income, satisfaction, years, overtime, jobrole, prediction)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (age, income, satisfaction, years, overtime, jobrole, result))
        conn.commit()
        print("Database Action: Row saved successfully.")
    except sqlite3.IntegrityError:
        # THIS CATCHES THE ERROR AND PREVENTS THE CRASH
        conn.rollback()
        print("Database Action: Duplicate detected. Blocked safely without crashing!")
    finally:
        conn.close()        

    return render_template("index.html", prediction_text=result,
    age=age,
    income=income,
    satisfaction=satisfaction,
    years=years,
    overtime=overtime,
    jobrole=jobrole)

if __name__ == "__main__":
    app.run(debug=True)
