# Creates FAKE customers, accounts and bank-statement-style transactions for the demo.
import os
import csv
import random
from datetime import date, timedelta

os.makedirs("data", exist_ok=True)
random.seed(42)  # same fake data every time

names = ["Ravi Kumar", "Anita Sharma", "Mohan Rao", "Priya Nair", "Arjun Mehta"]
account_types = ["Savings", "Current"]
DETAILS = ["UPI/GROCERY STORE", "NEFT/ELECTRICITY BILL", "POS/FUEL STATION",
           "POS/RESTAURANT", "ATM CASH WDL", "NEFT/SALARY CREDIT", "CHQ PAID"]

# Build accounts first, so account numbers match between the two files
accounts = []
for i, name in enumerate(names, start=1):
    for j, acc_type in enumerate(account_types):
        accounts.append({
            "customer_id": f"C{i:03d}",
            "name": name,
            "account_no": f"XXXX{i}{j}{random.randint(1000, 9999)}",  # fake number
            "account_type": acc_type,
            "balance": random.randint(50000, 150000),  # opening balance
        })

with open("data/customers.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["customer_id", "name", "account_no", "account_type", "balance"])
    for a in accounts:
        w.writerow([a["customer_id"], a["name"], a["account_no"], a["account_type"], a["balance"]])

# Statement-style transactions, with a running balance
start = date(2026, 1, 1)
with open("data/transactions.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["customer_id", "Account No", "DATE", "TRANSACTION DETAILS", "CHQ.NO.",
                "VALUE DATE", "WITHDRAWAL AMT", "DEPOSIT AMT", "BALANCE AMT"])
    for a in accounts:
        balance = a["balance"]
        dates = sorted(start + timedelta(days=random.randint(0, 250)) for _ in range(20))
        for d in dates:
            details = random.choice(DETAILS)
            amount = random.randint(200, 3000)
            cheque = str(random.randint(100000, 999999)) if details == "CHQ PAID" else ""
            if "SALARY" in details:
                deposit, withdrawal = amount, ""
                balance += amount
            else:
                deposit, withdrawal = "", amount
                balance -= amount
            w.writerow([a["customer_id"], a["account_no"], d.strftime("%d-%m-%Y"), details,
                        cheque, d.strftime("%d-%m-%Y"), withdrawal, deposit, balance])

print("Created data/customers.csv and data/transactions.csv")