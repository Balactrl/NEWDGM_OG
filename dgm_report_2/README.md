# DGM-wise Report

Web app to generate **DGM-wise reports** from two Excel files: site data (with DGM) and a multi-sheet file (15–17 sheets with SITEID, SITENAME).

## Features

- **6 DGMs** (example names): names shown in a **single horizontal row**, sorted with bubble sort.
- **Left sidebar**: 3-line menu bar + list of **15 sheet names** (reports).
- **Two file uploads**:
  1. **Site data**: Excel with columns `SITEID`, `SITENAME`, `DGM`.
  2. **Sheets data**: Excel with 15–17 sheets; each sheet has `SITEID`, `SITENAME` (and any other columns).
- **From date / To date** filters (used if a sheet has a date column).
- **Report**: Select one DGM + one sheet → report shows merged data for that DGM’s sites.
- **Export**: Download current report as Excel.

## Run

```bash
cd dgm_report
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000**

## Deploy to Vercel

From the **project root** (parent of `dgm_report_2`):

1. Install Vercel CLI: `npm i -g vercel`
2. Run: `vercel` and follow the prompts, or connect the repo at [vercel.com/new](https://vercel.com/new).

The root has `vercel.json`, `pyproject.toml`, and `requirements.txt` so Vercel detects the Flask app at `dgm_report_2.app:app`. Uploaded files use `/tmp` on Vercel (ephemeral per instance). For persistent storage, add something like [Vercel Blob](https://vercel.com/docs/storage/vercel-blob).

## Excel format

**Site data (one file)**  
| SITEID | SITENAME | DGM        |
|--------|----------|------------|
| S001   | Site A   | Rajesh K.  |
| S002   | Site B   | Priya M.   |

**Sheets data (one file, 15–17 sheets)**  
Each sheet must have at least:

| SITEID | SITENAME | ... (other columns) |
|--------|----------|----------------------|

Sheet names are used as report names in the left panel.

## Example DGM names (for testing)

You can use names like: **Amit S.**, **Priya M.**, **Rajesh K.**, **Sneha P.**, **Vikram D.**, **Anita R.**
