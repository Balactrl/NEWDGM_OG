"""
Create sample Excel files for testing DGM Report.
Run once: python create_sample_data.py
"""
import os
import pandas as pd
from datetime import datetime, timedelta

# Example 6 DGMs (bubble sort will show them alphabetically)
DGMS = ["Amit S.", "Anita R.", "Priya M.", "Rajesh K.", "Sneha P.", "Vikram D."]

# Example site IDs and names - assign to DGMs
SITES = [
    ("S001", "North Zone A", "Rajesh K."),
    ("S002", "North Zone B", "Rajesh K."),
    ("S003", "South Zone A", "Priya M."),
    ("S004", "South Zone B", "Priya M."),
    ("S005", "East Zone A", "Amit S."),
    ("S006", "East Zone B", "Amit S."),
    ("S007", "West Zone A", "Sneha P."),
    ("S008", "West Zone B", "Sneha P."),
    ("S009", "Central A", "Vikram D."),
    ("S010", "Central B", "Anita R."),
]

# 15 sheet names (reports)
SHEET_NAMES = [
    "Attendance", "Compliance", "Daily_Log", "Equipment", "Inventory",
    "Maintenance", "Quality_Check", "Safety", "Shift_Report", "Site_Status",
    "Training", "Vendor_Visit", "Work_Progress", "Incident_Log", "Summary"
]

def main():
    base = os.path.dirname(__file__)
    os.makedirs(os.path.join(base, "sample_data"), exist_ok=True)

    # 1. Site data (SITEID, SITENAME, DGM)
    site_df = pd.DataFrame(SITES, columns=["SITEID", "SITENAME", "DGM"])
    site_path = os.path.join(base, "sample_data", "site_data.xlsx")
    site_df.to_excel(site_path, index=False)
    print("Created:", site_path)

    # 2. Multi-sheet file: 15 sheets, each with SITEID, SITENAME + extra columns
    sheets_path = os.path.join(base, "sample_data", "sheets_data.xlsx")
    with pd.ExcelWriter(sheets_path, engine="openpyxl") as writer:
        for sheet in SHEET_NAMES:
            # All sites appear in each sheet; add a date column for date filter demo
            rows = []
            for sid, sname, _ in SITES:
                d = datetime.now() - timedelta(days=len(rows) % 30)
                rows.append({
                    "SITEID": sid,
                    "SITENAME": sname,
                    "Value": sheet + "_" + sid,
                    "Date": d.strftime("%Y-%m-%d"),
                })
            pd.DataFrame(rows).to_excel(writer, sheet_name=sheet[:31], index=False)
    print("Created:", sheets_path)
    print("You can upload these from sample_data/ in the app.")

if __name__ == "__main__":
    main()
