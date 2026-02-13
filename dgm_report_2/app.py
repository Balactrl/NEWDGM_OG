"""
DGM-wise Report Application
Flask backend: file uploads, Excel processing, report generation
"""
import os
import io
import re
from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
from werkzeug.utils import secure_filename
from datetime import datetime, date

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 32MB
# On Vercel, filesystem is read-only except /tmp (uploads are ephemeral per instance)
app.config['UPLOAD_FOLDER'] = '/tmp/uploads' if os.environ.get('VERCEL') else os.path.join(os.path.dirname(__file__), 'uploads')
app.secret_key = os.environ.get('SECRET_KEY', 'dgm-report-secret-key')
app.config['JSON_SORT_KEYS'] = False  # avoid key sorting issues with unusual column names

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Allowed extensions
ALLOWED_EXTENSIONS = {'xlsx', 'xls'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _norm_key(x) -> str:
    """Normalize a column name for matching (case/space/underscore insensitive)."""
    return re.sub(r'[^a-z0-9]+', '', str(x).strip().lower())


def _safe_col_name(c) -> str:
    """
    Ensure column names are JSON-safe strings.
    Excel month headers like 'Nov-25' are sometimes parsed as datetime objects.
    """
    if isinstance(c, (pd.Timestamp, datetime, date)):
        try:
            return c.strftime('%b-%y')  # e.g. Nov-25
        except Exception:
            return str(c)
    return str(c)


def _dedupe_columns(cols):
    """Make duplicate column names unique by suffixing _2, _3, ..."""
    seen = {}
    out = []
    for c in cols:
        base = c
        if base not in seen:
            seen[base] = 1
            out.append(base)
        else:
            seen[base] += 1
            out.append(f"{base}_{seen[base]}")
    return out


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/upload_site', methods=['POST'])
def upload_site():
    """Upload main site data (SITEID, SITENAME, DGM)."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    f = request.files['file']
    if not f or f.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not allowed_file(f.filename):
        return jsonify({'error': 'Only Excel (.xlsx, .xls) allowed'}), 400
    try:
        df = pd.read_excel(f)
        required = {'SITEID', 'SITENAME', 'DGM'}
        if not required.issubset(df.columns):
            return jsonify({'error': 'File must have columns: SITEID, SITENAME, DGM'}), 400
        path = os.path.join(app.config['UPLOAD_FOLDER'], 'site_data.xlsx')
        df.to_excel(path, index=False)
        dgms = sorted(df['DGM'].dropna().astype(str).unique().tolist())
        return jsonify({'success': True, 'dgms': dgms, 'rows': len(df)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload_sheets', methods=['POST'])
def upload_sheets():
    """Upload multi-sheet Excel (each sheet: SITEID, SITENAME)."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    f = request.files['file']
    if not f or f.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not allowed_file(f.filename):
        return jsonify({'error': 'Only Excel (.xlsx, .xls) allowed'}), 400
    try:
        path = os.path.join(app.config['UPLOAD_FOLDER'], 'sheets_data.xlsx')
        f.save(path)  # save first so file is on disk; reading f consumes the stream
        xl = pd.ExcelFile(path)
        sheet_names = xl.sheet_names
        return jsonify({'success': True, 'sheets': sheet_names, 'count': len(sheet_names)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/dgms', methods=['GET'])
def get_dgms():
    """Return list of DGMs from uploaded site data."""
    path = os.path.join(app.config['UPLOAD_FOLDER'], 'site_data.xlsx')
    if not os.path.exists(path):
        return jsonify({'dgms': []})
    try:
        df = pd.read_excel(path)
        if 'DGM' not in df.columns:
            return jsonify({'dgms': []})
        dgms = sorted(df['DGM'].dropna().astype(str).unique().tolist())
        return jsonify({'dgms': dgms})
    except Exception:
        return jsonify({'dgms': []})


@app.route('/api/sheets', methods=['GET'])
def get_sheets():
    """Return sheet names from uploaded sheets file."""
    path = os.path.join(app.config['UPLOAD_FOLDER'], 'sheets_data.xlsx')
    if not os.path.exists(path):
        return jsonify({'sheets': []})
    try:
        xl = pd.ExcelFile(path)
        return jsonify({'sheets': xl.sheet_names})
    except Exception:
        return jsonify({'sheets': []})


@app.route('/api/report', methods=['POST'])
def get_report():
    """
    Generate report: filter by DGM, sheet name, and optional date range.
    Returns merged data (site + sheet) for selected DGM.
    """
    data = request.get_json() or {}
    dgm = data.get('dgm')
    sheet_name = data.get('sheet')
    from_date = data.get('from_date')
    to_date = data.get('to_date')

    site_path = os.path.join(app.config['UPLOAD_FOLDER'], 'site_data.xlsx')
    sheets_path = os.path.join(app.config['UPLOAD_FOLDER'], 'sheets_data.xlsx')

    if not os.path.exists(site_path):
        return jsonify({'error': 'Please upload site data file first'}), 400
    if not os.path.exists(sheets_path):
        return jsonify({'error': 'Please upload sheets data file first'}), 400
    if not dgm:
        return jsonify({'error': 'Select a DGM'}), 400
    if not sheet_name:
        return jsonify({'error': 'Select a sheet/report'}), 400

    try:
        site_df = pd.read_excel(site_path)
        site_df['DGM'] = site_df['DGM'].astype(str).str.strip()
        site_df['SITEID'] = site_df['SITEID'].astype(str).str.strip()
        # Get SITEIDs that belong to this DGM
        dgm_site_ids = site_df[site_df['DGM'] == dgm]['SITEID'].drop_duplicates().tolist()

        # Read Excel with dtype=str to preserve text values (like Location codes)
        sheets_df = pd.read_excel(sheets_path, sheet_name=sheet_name, dtype=str)
        # Normalize ALL column headers to safe strings (handles datetime headers like Nov-25)
        sheets_df.columns = _dedupe_columns([_safe_col_name(c) for c in sheets_df.columns])

        # Accept SITEID column with flexible naming (e.g. Site Id, site_id, SITEID)
        siteid_col = next((c for c in sheets_df.columns if _norm_key(c) == 'siteid'), None)
        if not siteid_col:
            return jsonify({'error': f'Sheet "{sheet_name}" must have a SITEID column (e.g. SITEID / Site Id / site_id)'}), 400
        if siteid_col != 'SITEID':
            sheets_df = sheets_df.rename(columns={siteid_col: 'SITEID'})
        sheets_df['SITEID'] = sheets_df['SITEID'].str.strip()

        # Show only rows where SITEID matches this DGM's sites
        merged = sheets_df[sheets_df['SITEID'].isin(dgm_site_ids)].copy()

        # Optional date filter if sheet has a date column
        # Some Excel headers may be parsed as datetime objects (e.g. month-year like "Nov-25"),
        # so always convert the column name to string before calling .lower().
        date_cols = []
        for c in merged.columns:
            if c == 'SITEID':
                continue
            c_name = str(c)
            if (
                'date' in c_name.lower()
                or c_name in ['Date', 'Due_Date', 'As_On_Date', 'Last_Updated']
            ):
                date_cols.append(c)
        if date_cols and (from_date or to_date):
            col = date_cols[0]
            try:
                # Convert the column to proper datetime, drop non‑parsable rows
                merged[col] = pd.to_datetime(merged[col], errors='coerce')
                merged = merged.dropna(subset=[col])

                # Parse filter bounds safely
                from_ts = pd.to_datetime(from_date, errors='coerce') if from_date else None
                to_ts = pd.to_datetime(to_date, errors='coerce') if to_date else None

                if from_ts is not None and not pd.isna(from_ts):
                    merged = merged[merged[col] >= from_ts]
                if to_ts is not None and not pd.isna(to_ts):
                    merged = merged[merged[col] <= to_ts]
            except Exception:
                # If anything goes wrong with date parsing/comparison,
                # just skip date filtering instead of raising an error.
                pass

        # Try to convert numeric columns and round to 2 decimal places
        # But keep original text values for non-numeric columns like Location
        for c in merged.columns:
            if c == 'SITEID':
                continue
            # Try to convert to numeric (for columns like GP%, Net Sales, etc.)
            try:
                numeric_vals = pd.to_numeric(merged[c], errors='coerce')
                # If more than 50% of values are numeric, treat as numeric column
                if numeric_vals.notna().sum() / len(merged) > 0.5:
                    # Round to 2 decimal places where applicable
                    merged[c] = numeric_vals.round(2).astype(str).str.rstrip('0').str.rstrip('.')
            except:
                pass

        # Convert to records for JSON (ensure values are serializable)
        for c in merged.select_dtypes(include=['datetime64[ns]', 'datetime64']).columns:
            merged[c] = merged[c].astype(str)
        merged = merged.where(pd.notna(merged), '')  # avoid filling datetime with ''
        records = merged.to_dict(orient='records')
        columns = [str(c) for c in merged.columns]
        return jsonify({
            'success': True,
            'columns': columns,
            'data': records,
            'count': len(records),
            'dgm': dgm,
            'sheet': sheet_name
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/export_report', methods=['POST'])
def export_report():
    """Export current report as Excel."""
    data = request.get_json() or {}
    columns = data.get('columns', [])
    rows = data.get('data', [])
    dgm = data.get('dgm', 'Report')
    sheet = data.get('sheet', 'Sheet1')
    if not columns or not rows:
        return jsonify({'error': 'No data to export'}), 400
    try:
        df = pd.DataFrame(rows, columns=columns)
        
        # Round only float columns to 2 decimal places (keep text as-is)
        for c in df.columns:
            if df[c].dtype in ['float64', 'float32']:
                df[c] = df[c].round(2)
        
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=sheet[:31], index=False)
            
            # Get the workbook and worksheet to apply formatting
            workbook = writer.book
            worksheet = writer.sheets[sheet[:31]]
            
            # Apply border to all cells
            from openpyxl.styles import Border, Side, Alignment
            thin_border = Border(
                left=Side(style='thin', color='000000'),
                right=Side(style='thin', color='000000'),
                top=Side(style='thin', color='000000'),
                bottom=Side(style='thin', color='000000')
            )
            
            # Apply borders to all cells with data
            for row in worksheet.iter_rows(min_row=1, max_row=worksheet.max_row, min_col=1, max_col=worksheet.max_column):
                for cell in row:
                    cell.border = thin_border
                    cell.alignment = Alignment(horizontal='left', vertical='center')
        
        buf.seek(0)
        fname = f"DGM_Report_{dgm}_{sheet}.xlsx".replace(' ', '_')
        return send_file(buf, as_attachment=True, download_name=fname, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    
    app.run(host='0.0.0.0', port=5000)
