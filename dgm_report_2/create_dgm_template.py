"""
Create DGM Site Data template Excel in the same folder.
Run once: python create_dgm_template.py
"""
import os
import pandas as pd

# Template: exact columns required by the app
COLUMNS = ["SITEID", "SITENAME", "DGM"]

# Example rows - replace with your real data (6 DGMs example)
EXAMPLE_ROWS = [
    ["S001", "North Zone Site A", "Rajesh K."],
    ["S002", "North Zone Site B", "Rajesh K."],
    ["S003", "South Zone Site A", "Priya M."],
    ["S004", "South Zone Site B", "Priya M."],
    ["S005", "East Zone Site A", "Amit S."],
    ["S006", "East Zone Site B", "Amit S."],
    ["S007", "West Zone Site A", "Sneha P."],
    ["S008", "West Zone Site B", "Sneha P."],
    ["S009", "Central Site A", "Vikram D."],
    ["S010", "Central Site B", "Anita R."],
]

def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(folder, "DGM_Site_Data_Template.xlsx")
    df = pd.DataFrame(EXAMPLE_ROWS, columns=COLUMNS)
    df.to_excel(path, index=False)
    print("Created:", path)
    print("Use this file as template: fill SITEID, SITENAME, DGM and upload in the app.")

if __name__ == "__main__":
    main()
