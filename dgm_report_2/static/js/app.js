/**
 * DGM-wise Report - Frontend logic
 * Bubble sort for DGM names, file uploads, report fetch & display
 */

(function () {
  'use strict';

  const API = {
    uploadSite: '/api/upload_site',
    uploadSheets: '/api/upload_sheets',
    dgms: '/api/dgms',
    sheets: '/api/sheets',
    report: '/api/report',
    exportReport: '/api/export_report'
  };

  // Bubble sort (ascending) - returns new array
  function bubbleSort(arr) {
    const a = arr.slice();
    let swapped;
    do {
      swapped = false;
      for (let i = 0; i < a.length - 1; i++) {
        if (String(a[i]).localeCompare(String(a[i + 1]), undefined, { sensitivity: 'base' }) > 0) {
          [a[i], a[i + 1]] = [a[i + 1], a[i]];
          swapped = true;
        }
      }
    } while (swapped);
    return a;
  }

  let state = {
    selectedDgm: null,
    selectedSheet: null,
    lastReport: null,
    columnFilters: {} // Store filter state for each column
  };

  const els = {
    menuToggle: document.getElementById('menuToggle'),
    appWrap: document.getElementById('appWrap'),
    sidebar: document.getElementById('sidebar'),
    dgmRow: document.getElementById('dgmRow'),
    sheetList: document.getElementById('sheetList'),
    siteFile: document.getElementById('siteFile'),
    sheetsFile: document.getElementById('sheetsFile'),
    siteFileText: document.getElementById('siteFileText'),
    sheetsFileText: document.getElementById('sheetsFileText'),
    siteStatus: document.getElementById('siteStatus'),
    sheetsStatus: document.getElementById('sheetsStatus'),
    fromDate: document.getElementById('fromDate'),
    toDate: document.getElementById('toDate'),
    reportEmpty: document.getElementById('reportEmpty'),
    reportContainer: document.getElementById('reportContainer'),
    reportTableWrap: document.getElementById('reportTableWrap'),
    reportTable: document.getElementById('reportTable'),
    reportThead: document.getElementById('reportThead'),
    reportTbody: document.getElementById('reportTbody'),
    reportCount: document.getElementById('reportCount'),
    exportBtn: document.getElementById('exportBtn'),
    filterDropdown: document.getElementById('filterDropdown'),
    filterSearch: document.getElementById('filterSearch'),
    filterList: document.getElementById('filterList'),
    filterSelectAll: document.getElementById('filterSelectAll'),
    filterClear: document.getElementById('filterClear'),
    filterApply: document.getElementById('filterApply'),
    filterCancel: document.getElementById('filterCancel')
  };

  function setStatus(id, message, type) {
    const el = els[id];
    if (!el) return;
    el.textContent = message;
    el.className = 'upload-status' + (type ? ' ' + type : '');
  }

  function fetchDgms() {
    fetch(API.dgms)
      .then(r => r.json())
      .then(data => {
        const dgms = data.dgms || [];
        const sorted = bubbleSort(dgms);
        renderDgmRow(sorted);
      })
      .catch(() => renderDgmRow([]));
  }

  function renderDgmRow(dgms) {
    els.dgmRow.innerHTML = '';
    if (dgms.length === 0) {
      els.dgmRow.innerHTML = '<span class="dgm-placeholder">Upload site data to see DGMs</span>';
      return;
    }
    dgms.forEach(dgm => {
      const chip = document.createElement('span');
      chip.className = 'dgm-chip' + (state.selectedDgm === dgm ? ' active' : '');
      chip.textContent = dgm;
      chip.dataset.dgm = dgm;
      chip.addEventListener('click', () => selectDgm(dgm));
      els.dgmRow.appendChild(chip);
    });
  }

  function selectDgm(dgm) {
    state.selectedDgm = dgm;
    els.dgmRow.querySelectorAll('.dgm-chip').forEach(c => {
      c.classList.toggle('active', c.dataset.dgm === dgm);
    });
    if (state.selectedSheet) loadReport();
  }

  function fetchSheets() {
    fetch(API.sheets)
      .then(r => r.json())
      .then(data => {
        const sheets = data.sheets || [];
        renderSheetList(sheets);
      })
      .catch(() => renderSheetList([]));
  }

  function renderSheetList(sheets) {
    els.sheetList.innerHTML = '';
    if (sheets.length === 0) {
      els.sheetList.innerHTML = '<li class="sheet-placeholder">Upload sheets file to see list</li>';
      return;
    }
    sheets.forEach(sheet => {
      const li = document.createElement('li');
      li.textContent = sheet;
      li.dataset.sheet = sheet;
      li.classList.toggle('active', state.selectedSheet === sheet);
      li.addEventListener('click', () => selectSheet(sheet));
      els.sheetList.appendChild(li);
    });
  }

  function selectSheet(sheet) {
    state.selectedSheet = sheet;
    state.columnFilters = {}; // Reset filters when changing sheet
    els.sheetList.querySelectorAll('li').forEach(li => {
      li.classList.toggle('active', li.dataset.sheet === sheet);
    });
    if (state.selectedDgm) loadReport();
  }

  function loadReport() {
    if (!state.selectedDgm || !state.selectedSheet) return;
    const payload = {
      dgm: state.selectedDgm,
      sheet: state.selectedSheet,
      from_date: els.fromDate.value || null,
      to_date: els.toDate.value || null
    };
    fetch(API.report, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
      .then(r => r.json().then(data => ({ ok: r.ok, data })))
      .then(({ ok, data }) => {
        if (!ok) {
          showReportError(data.error || 'Failed to load report');
          return;
        }
        state.lastReport = data;
        applyColumnFilters();
        els.exportBtn.disabled = false;
      })
      .catch(() => showReportError('Network error'));
  }

  // Apply column filters to the data
  function applyColumnFilters() {
    if (!state.lastReport) return;
    
    let filteredData = state.lastReport.data.slice();
    
    // Apply each column filter
    Object.keys(state.columnFilters).forEach(col => {
      const filterValues = state.columnFilters[col];
      if (filterValues && filterValues.length > 0) {
        filteredData = filteredData.filter(row => {
          const val = String(row[col] ?? '');
          return filterValues.includes(val);
        });
      }
    });
    
    renderReport({
      ...state.lastReport,
      data: filteredData,
      count: filteredData.length
    });
  }

  function showReportError(msg) {
    els.reportEmpty.textContent = msg;
    els.reportEmpty.classList.remove('hidden');
    els.reportTableWrap.classList.add('hidden');
    els.exportBtn.disabled = true;
  }

  function formatCellValue(val) {
    if (val === null || val === undefined || val === '') return '';
    // If it's already a string, return as-is (for text columns like Location)
    if (typeof val === 'string') return escapeHtml(val);
    // If it's a number
    if (typeof val === 'number') {
      // Only format if number has decimal places
      if (val % 1 !== 0) {
        return val.toFixed(2);
      }
      return String(val);
    }
    return escapeHtml(String(val));
  }

  let currentFilterColumn = null;

  function renderReport(data) {
    const { columns, data: rows, count, dgm, sheet } = data;
    
    els.reportEmpty.classList.add('hidden');
    els.reportTableWrap.classList.remove('hidden');
    
    // Render headers with filter icons
    els.reportThead.innerHTML = '<tr>' + columns.map(c => {
      const hasFilter = state.columnFilters[c] && state.columnFilters[c].length > 0;
      return '<th>' +
        '<div class="th-content">' +
        '<span>' + escapeHtml(c) + '</span>' +
        '<button type="button" class="filter-icon' + (hasFilter ? ' active' : '') + '" data-col="' + c + '" title="Filter">▼</button>' +
        '</div>' +
      '</th>';
    }).join('') + '</tr>';
    
    // Add click handlers to filter icons
    els.reportThead.querySelectorAll('.filter-icon').forEach(btn => {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        openFilterDropdown(this.dataset.col, columns, rows);
      });
    });
    
    els.reportTbody.innerHTML = rows.length
      ? rows.map(row =>
          '<tr>' + columns.map(col => {
            const val = row[col];
            const displayVal = formatCellValue(val);
            return '<td>' + displayVal + '</td>';
          }).join('') + '</tr>'
        ).join('')
      : '<tr><td colspan="' + columns.length + '" class="report-no-rows">No rows found. Only sites under this DGM (matching SITEID) are shown.</td></tr>';
    els.reportCount.textContent = 'Total rows: ' + count + ' (DGM: ' + dgm + ', Sheet: ' + sheet + ')';
    els.exportBtn.disabled = rows.length === 0;
  }

  function openFilterDropdown(column, allColumns, currentRows) {
    currentFilterColumn = column;
    
    // Get unique values from the original data (not filtered)
    const allValues = state.lastReport.data.map(row => String(row[column] ?? ''));
    const uniqueValues = [...new Set(allValues)].sort();
    
    // Get currently selected values for this column
    const selectedValues = state.columnFilters[column] || uniqueValues.slice();
    
    // Render filter list
    renderFilterList(uniqueValues, selectedValues);
    
    // Show dropdown
    els.filterDropdown.classList.remove('hidden');
    
    // Find the button by iterating since column names may contain special characters
    const filterBtns = els.reportThead.querySelectorAll('.filter-icon');
    let filterBtn = null;
    filterBtns.forEach(btn => {
      if (btn.dataset.col === column) {
        filterBtn = btn;
      }
    });
    
    if (!filterBtn) {
      console.error('Filter button not found for column:', column);
      return;
    }
    
    // Get the parent th element for better positioning
    const thElement = filterBtn.closest('th');
    const thRect = thElement.getBoundingClientRect();
    const containerRect = els.reportTableWrap.getBoundingClientRect();
    
    // Calculate position relative to the container
    let leftPos = thRect.left - containerRect.left;
    let topPos = (thRect.bottom - containerRect.top) + 2;
    
    const dropdownWidth = 220;
    
    // Position the dropdown absolutely within the container
    els.filterDropdown.style.position = 'absolute';
    els.filterDropdown.style.left = Math.max(0, leftPos) + 'px';
    els.filterDropdown.style.top = topPos + 'px';
    els.filterDropdown.style.width = dropdownWidth + 'px';
    els.filterDropdown.style.zIndex = '99999';
  }

  function renderFilterList(values, selectedValues) {
    const searchTerm = els.filterSearch.value.toLowerCase();
    const filteredValues = values.filter(v => v.toLowerCase().includes(searchTerm));
    
    els.filterList.innerHTML = filteredValues.map(val => {
      const isChecked = selectedValues.includes(val) ? 'checked' : '';
      return '<label class="filter-item" onclick="event.stopPropagation();">' +
        '<input type="checkbox" value="' + escapeHtml(val) + '" ' + isChecked + ' onclick="event.stopPropagation();"> ' +
        '<span onclick="event.stopPropagation();">' + escapeHtml(val) + '</span>' +
      '</label>';
    }).join('');
  }

  function escapeHtml(s) {
    const div = document.createElement('div');
    div.textContent = s;
    return div.innerHTML;
  }

  // File upload: site data
  els.siteFile.addEventListener('change', function () {
    const file = this.files[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    setStatus('siteStatus', 'Uploading...');
    fetch(API.uploadSite, { method: 'POST', body: form })
      .then(r => r.json())
      .then(data => {
        if (data.error) {
          setStatus('siteStatus', data.error, 'error');
          return;
        }
        els.siteFileText.textContent = file.name;
        setStatus('siteStatus', 'Uploaded. ' + (data.rows || 0) + ' rows, ' + (data.dgms || []).length + ' DGMs.', 'success');
        fetchDgms();
      })
      .catch(() => setStatus('siteStatus', 'Upload failed', 'error'));
  });

  // File upload: sheets data
  els.sheetsFile.addEventListener('change', function () {
    const file = this.files[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    setStatus('sheetsStatus', 'Uploading...');
    fetch(API.uploadSheets, { method: 'POST', body: form })
      .then(r => r.json())
      .then(data => {
        if (data.error) {
          setStatus('sheetsStatus', data.error, 'error');
          return;
        }
        els.sheetsFileText.textContent = file.name;
        setStatus('sheetsStatus', 'Uploaded. ' + (data.count || 0) + ' sheets.', 'success');
        if (data.sheets && data.sheets.length) {
          renderSheetList(data.sheets);
        }
        fetchSheets();
      })
      .catch(() => setStatus('sheetsStatus', 'Upload failed', 'error'));
  });

  // Export
  els.exportBtn.addEventListener('click', function () {
    if (!state.lastReport) return;
    fetch(API.exportReport, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        columns: state.lastReport.columns,
        data: state.lastReport.data,
        dgm: state.lastReport.dgm,
        sheet: state.lastReport.sheet
      })
    })
      .then(r => {
        if (!r.ok) return r.json().then(d => Promise.reject(d.error || 'Export failed'));
        return r.blob();
      })
      .then(blob => {
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = 'DGM_Report_' + (state.lastReport.dgm || 'Report').replace(/\s/g, '_') + '_' + (state.lastReport.sheet || 'Sheet').replace(/\s/g, '_') + '.xlsx';
        a.click();
        URL.revokeObjectURL(a.href);
      })
      .catch(err => alert(typeof err === 'string' ? err : 'Export failed'));
  });

  // Menu toggle: click 3-line menu to slide open/close report list
  els.menuToggle.addEventListener('click', function () {
    els.sidebar.classList.toggle('open');
    if (els.appWrap) els.appWrap.classList.toggle('sidebar-open');
  });

  // Date change: reload report if we have selection
  els.fromDate.addEventListener('change', loadReport);
  els.toDate.addEventListener('change', loadReport);

  // Filter dropdown event handlers
  els.filterSearch.addEventListener('input', function() {
    if (currentFilterColumn) {
      const allValues = state.lastReport.data.map(row => String(row[currentFilterColumn] ?? ''));
      const uniqueValues = [...new Set(allValues)].sort();
      const selectedValues = state.columnFilters[currentFilterColumn] || uniqueValues.slice();
      renderFilterList(uniqueValues, selectedValues);
    }
  });

  els.filterSelectAll.addEventListener('click', function() {
    const checkboxes = els.filterList.querySelectorAll('input[type="checkbox"]');
    checkboxes.forEach(cb => cb.checked = true);
  });

  els.filterClear.addEventListener('click', function() {
    const checkboxes = els.filterList.querySelectorAll('input[type="checkbox"]');
    checkboxes.forEach(cb => cb.checked = false);
  });

  els.filterApply.addEventListener('click', function() {
    if (currentFilterColumn) {
      const checkboxes = els.filterList.querySelectorAll('input[type="checkbox"]:checked');
      const selectedValues = Array.from(checkboxes).map(cb => cb.value);
      
      if (selectedValues.length === 0) {
        delete state.columnFilters[currentFilterColumn];
      } else {
        state.columnFilters[currentFilterColumn] = selectedValues;
      }
      
      applyColumnFilters();
      els.filterDropdown.classList.add('hidden');
      els.filterSearch.value = '';
    }
  });

  els.filterCancel.addEventListener('click', function() {
    els.filterDropdown.classList.add('hidden');
    els.filterSearch.value = '';
    currentFilterColumn = null;
  });

  // Close filter dropdown when clicking outside or scrolling
  document.addEventListener('click', function(e) {
    const isFilterIcon = e.target.classList.contains('filter-icon') || e.target.closest('.filter-icon');
    const isInsideDropdown = els.filterDropdown.contains(e.target);
    if (!isInsideDropdown && !isFilterIcon) {
      els.filterDropdown.classList.add('hidden');
    }
  });
  
  // Close dropdown on resize to prevent it from floating in wrong position
  window.addEventListener('resize', function() {
    els.filterDropdown.classList.add('hidden');
  });

  // Initial load
  fetchDgms();
  fetchSheets();
})();
