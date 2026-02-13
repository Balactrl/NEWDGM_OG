"""
Create multi-sheet Excel template (10-15 sheets) with SITEID, SITENAME
plus Stock, Assets and Pending Rent related columns.
Run: python create_sheets_template.py
"""
import os
import pandas as pd
from datetime import datetime, timedelta

# Same sites as DGM template so both files work together in the app
SITES = [
    ("S001", "North Zone Site A"),
    ("S002", "North Zone Site B"),
    ("S003", "South Zone Site A"),
    ("S004", "South Zone Site B"),
    ("S005", "East Zone Site A"),
    ("S006", "East Zone Site B"),
    ("S007", "West Zone Site A"),
    ("S008", "West Zone Site B"),
    ("S009", "Central Site A"),
    ("S010", "Central Site B"),
]


def make_base_rows():
    """One row per site for all sheets."""
    return [{"SITEID": sid, "SITENAME": sname} for sid, sname in SITES]


def add_date_column(rows, col_name="Date", days_ago=0):
    for i, r in enumerate(rows):
        r[col_name] = (datetime.now() - timedelta(days=days_ago + i)).strftime("%Y-%m-%d")
    return rows


def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(folder, "Sheets_Data_Template.xlsx")

    sheets_config = [
        # Stock related
        ("Stock_Summary", ["SITEID", "SITENAME", "Item_Code", "Item_Name", "Quantity", "Unit", "Stock_Value", "Date"]),
        ("Stock_Details", ["SITEID", "SITENAME", "SKU", "Description", "Qty_On_Hand", "Qty_Reserved", "Reorder_Level", "Last_Updated"]),
        ("Stock_Movement", ["SITEID", "SITENAME", "Movement_Type", "Item_Code", "Quantity", "Reference", "Date"]),
        ("Inventory", ["SITEID", "SITENAME", "Category", "Total_Items", "Total_Value", "As_On_Date"]),
        ("Warehouse_Stock", ["SITEID", "SITENAME", "Warehouse_Code", "Item_Code", "Qty", "Value", "Date"]),
        # Assets related
        ("Assets_Register", ["SITEID", "SITENAME", "Asset_ID", "Asset_Name", "Category", "Purchase_Value", "Date_Acquired"]),
        ("Assets_List", ["SITEID", "SITENAME", "Asset_Code", "Description", "Location", "Condition", "Current_Value"]),
        ("Fixed_Assets", ["SITEID", "SITENAME", "Asset_ID", "Depreciation_Amount", "Book_Value", "As_On_Date"]),
        ("Assets_Depreciation", ["SITEID", "SITENAME", "Asset_ID", "FY_Amount", "Accumulated", "Date"]),
        # Pending rent related
        ("Pending_Rent", ["SITEID", "SITENAME", "Tenant_ID", "Rent_Amount", "Due_Date", "Days_Overdue", "Status"]),
        ("Rent_Outstanding", ["SITEID", "SITENAME", "Period", "Amount_Due", "Amount_Paid", "Balance", "Date"]),
        ("Rent_Receivable", ["SITEID", "SITENAME", "Invoice_No", "Amount", "Due_Date", "Remarks"]),
        ("Lease_Pending", ["SITEID", "SITENAME", "Lease_Ref", "Monthly_Rent", "Pending_Months", "Total_Pending", "Date"]),
        ("Rent_Due", ["SITEID", "SITENAME", "Property_Code", "Rent_Amount", "Due_Date", "Status"]),
    ]

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet_name, columns in sheets_config:
            rows = make_base_rows()
            # Add extra columns with sample values
            n = len(rows)
            if "Item_Code" in columns:
                for i, r in enumerate(rows):
                    r["Item_Code"] = f"ITM{i+1:03d}"
                    r["Item_Name"] = "Sample Item " + str(i + 1)
                    r["Quantity"] = (i + 1) * 10
                    r["Unit"] = "Nos"
                    r["Stock_Value"] = (i + 1) * 1500
                    r["Date"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "SKU" in columns:
                for i, r in enumerate(rows):
                    r["SKU"] = f"SKU-{i+1}"
                    r["Description"] = "Stock item " + str(i + 1)
                    r["Qty_On_Hand"] = 50 + i * 5
                    r["Qty_Reserved"] = i * 2
                    r["Reorder_Level"] = 20
                    r["Last_Updated"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "Movement_Type" in columns:
                for i, r in enumerate(rows):
                    r["Movement_Type"] = "IN" if i % 2 == 0 else "OUT"
                    r["Item_Code"] = f"ITM{i+1:03d}"
                    r["Quantity"] = 5 + i
                    r["Reference"] = f"REF-{100+i}"
                    r["Date"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "Category" in columns and "Total_Items" in columns:
                for i, r in enumerate(rows):
                    r["Category"] = ["Electronics", "Furniture", "Consumables"][i % 3]
                    r["Total_Items"] = 100 + i * 15
                    r["Total_Value"] = 50000 + i * 5000
                    r["As_On_Date"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "Warehouse_Code" in columns:
                for i, r in enumerate(rows):
                    r["Warehouse_Code"] = f"WH-{i+1}"
                    r["Item_Code"] = f"ITM{i+1:03d}"
                    r["Qty"] = 25 + i * 3
                    r["Value"] = 10000 + i * 1000
                    r["Date"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "Asset_ID" in columns and "Asset_Name" in columns:
                for i, r in enumerate(rows):
                    r["Asset_ID"] = f"AST{i+1:04d}"
                    r["Asset_Name"] = "Asset " + str(i + 1)
                    r["Category"] = ["IT", "Furniture", "Vehicle"][i % 3]
                    r["Purchase_Value"] = 50000 + i * 5000
                    r["Date_Acquired"] = (datetime.now() - timedelta(days=365 - i * 30)).strftime("%Y-%m-%d")
            elif "Asset_Code" in columns:
                for i, r in enumerate(rows):
                    r["Asset_Code"] = f"A{i+1:03d}"
                    r["Description"] = "Office asset " + str(i + 1)
                    r["Location"] = "Block " + str(i + 1)
                    r["Condition"] = "Good"
                    r["Current_Value"] = 40000 - i * 2000
            elif "Depreciation_Amount" in columns:
                for i, r in enumerate(rows):
                    r["Asset_ID"] = f"AST{i+1:04d}"
                    r["Depreciation_Amount"] = 5000 + i * 200
                    r["Book_Value"] = 45000 - i * 3000
                    r["As_On_Date"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "FY_Amount" in columns:
                for i, r in enumerate(rows):
                    r["Asset_ID"] = f"AST{i+1:04d}"
                    r["FY_Amount"] = 6000
                    r["Accumulated"] = 12000 + i * 1000
                    r["Date"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "Tenant_ID" in columns:
                for i, r in enumerate(rows):
                    r["Tenant_ID"] = f"T{i+1:03d}"
                    r["Rent_Amount"] = 25000 + i * 2000
                    r["Due_Date"] = (datetime.now() - timedelta(days=15 - i)).strftime("%Y-%m-%d")
                    r["Days_Overdue"] = max(0, 10 - i)
                    r["Status"] = "Pending" if i < 7 else "Partially Paid"
            elif "Period" in columns:
                for i, r in enumerate(rows):
                    r["Period"] = f"{(datetime.now().month - 1) or 12:02d}-{datetime.now().year}"
                    r["Amount_Due"] = 30000 + i * 1000
                    r["Amount_Paid"] = 0 if i % 2 == 0 else 15000
                    r["Balance"] = 30000 - (0 if i % 2 == 0 else 15000)
                    r["Date"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "Invoice_No" in columns:
                for i, r in enumerate(rows):
                    r["Invoice_No"] = f"INV-2024-{i+1:04d}"
                    r["Amount"] = 28000 + i * 1500
                    r["Due_Date"] = (datetime.now() + timedelta(days=5 + i)).strftime("%Y-%m-%d")
                    r["Remarks"] = "Rent for month"
            elif "Lease_Ref" in columns:
                for i, r in enumerate(rows):
                    r["Lease_Ref"] = f"LEASE-{i+1:03d}"
                    r["Monthly_Rent"] = 35000
                    r["Pending_Months"] = 1 + (i % 3)
                    r["Total_Pending"] = 35000 * (1 + (i % 3))
                    r["Date"] = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            elif "Property_Code" in columns:
                for i, r in enumerate(rows):
                    r["Property_Code"] = f"PROP-{i+1}"
                    r["Rent_Amount"] = 22000 + i * 1000
                    r["Due_Date"] = (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d")
                    r["Status"] = "Due" if i % 2 == 0 else "Overdue"

            df = pd.DataFrame(rows)
            # Ensure column order
            df = df[[c for c in columns if c in df.columns]]
            df.to_excel(writer, sheet_name=sheet_name[:31], index=False)

    print("Created:", path)
    print("Sheets:", len(sheets_config))
    for name, _ in sheets_config:
        print("  -", name)
    print("Use this as 'Sheets Data' upload in the app (with DGM_Site_Data_Template.xlsx).")

if __name__ == "__main__":
    main()
