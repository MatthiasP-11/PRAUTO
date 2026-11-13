/**
 * Auto PR receiver (version 2): Apps Script web app bound to the "Product & Creative Research" sheet.
 * The product research run POSTs here. Every request is JSON with the shared secret:
 *   { "secret": "<AUTO_PR_SECRET>", "action": "...", ... }
 *
 * Actions
 *   ping      -> { ok, version, header, rows, url }                      writes nothing
 *   setup     -> builds the version-2 "Auto PR" tab (owner's layout of 2026-11-13). If an older
 *                "Auto PR" tab exists, it is renamed "Auto PR (test 1)" and kept as it is, with
 *                its ticks and feedback. Safe to call again: an existing version-2 tab is only re-styled.
 *   inspect   -> how Mary Ann's "Prod research B&H" is built (header, first rows, formulas,
 *                dropdowns, colour rules), so the run can copy her style.   writes nothing
 *   rows      -> every row of a tab as {header: value} (default "Auto PR"; also "Auto PR (test 1)").
 *   used_ads  -> the used-ad record from the three research tabs.         writes nothing
 *   update    -> { updates: [{ "Row key": k, "ads": [{link, active_since, reach}, ...] }] }
 *                fills only EMPTY ad slots of an existing row; never touches Approved or Feedback.
 *   (none)    -> { run_id, rows: [{<HEADER name>: value}] } appends rows; a row whose Row key
 *                already exists is skipped. "Products image link" also fills the Image cell.
 *
 * After pasting a new version: Deploy > Manage deployments > pencil > Version: New version > Deploy.
 */
var VERSION = 2;
var TAB = 'Auto PR';
var OLD_TAB = 'Auto PR (test 1)';
var MARY_TAB = 'Prod research B&H';
var N_ADS = 6;
var FALLBACK_GREEN = '#b7e1cd';
var COUNTRIES = ['FR', 'BE', 'NL', 'GB', 'IE', 'DE', 'DK', 'SE', 'FI', 'AT', 'CH'];

var HEADER = (function () {
  var h = ['Run date', 'Approved', 'Feedback', 'Kind', 'Market(s)', 'SKU', 'Product name', 'Category',
           'Products image link', 'Image', 'Proven competitor', 'Competitor domain', 'Original country',
           'Competitor price', 'PP link', 'ADV/LIS link'];
  for (var i = 1; i <= N_ADS; i++) h.push('Ad ' + i, 'Ad ' + i + ': active since', 'Ad ' + i + ': reach');
  return h.concat(['Why it passed', 'Match note', 'Run ID', 'Row key']);
})();

var DROPDOWNS = {
  'Kind': ['Relaunch', 'Possible relaunch', 'New funnel'],
  'Market(s)': ['ZA', 'CH', 'ZA + CH'],
  'Category': ['Health', 'Beauty', 'Home', 'Pets', 'Gadgets', 'Outdoor', 'Fashion', 'Jewelry', 'Kids', 'Hobby', 'Other'],
  'Proven competitor': ['Yes', 'No'],
  'Original country': COUNTRIES
};

function doPost(e) {
  var lock = LockService.getDocumentLock();
  try {
    var body = JSON.parse(e.postData.contents);
    var secret = PropertiesService.getScriptProperties().getProperty('AUTO_PR_SECRET');
    if (!secret || body.secret !== secret) return out_({ ok: false, error: 'unauthorized' });
    if (body.action === 'used_ads') return out_(usedAds_());
    if (body.action === 'inspect') return out_(inspect_());
    lock.waitLock(30000);
    if (body.action === 'setup') return out_(setup_());
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    if (body.action === 'rows') return out_(rows_(ss.getSheetByName(body.tab || TAB)));
    var sh = ss.getSheetByName(TAB);
    if (!sh || !isV2_(sh)) return out_({ ok: false, error: 'the version-2 Auto PR tab is missing; call action "setup" first' });
    if (body.action === 'ping') {
      return out_({ ok: true, version: VERSION, header: sh.getRange(1, 1, 1, HEADER.length).getValues()[0],
                    rows: sh.getLastRow() - 1, url: ss.getUrl() + '#gid=' + sh.getSheetId() });
    }
    if (body.action === 'update') return out_(update_(sh, body.updates || []));
    return out_(append_(sh, body.run_id, body.rows || []));
  } catch (err) {
    return out_({ ok: false, error: String(err) });
  } finally {
    try { lock.releaseLock(); } catch (ignored) {}
  }
}

function col_(name) { return HEADER.indexOf(name) + 1; }

function isV2_(sh) {
  return sh.getLastColumn() >= HEADER.length &&
         sh.getRange(1, 1, 1, HEADER.length).getValues()[0].join('|') === HEADER.join('|');
}

function append_(sh, runId, rows) {
  var keyCol = col_('Row key');
  var last = sh.getLastRow();
  var existing = {};
  if (last > 1) sh.getRange(2, keyCol, last - 1, 1).getValues().forEach(function (r) { existing[r[0]] = true; });
  var values = [], skipped = 0;
  rows.forEach(function (row) {
    if (!row['Row key'] || existing[row['Row key']]) { skipped++; return; }
    existing[row['Row key']] = true;
    values.push(HEADER.map(function (h) {
      if (h === 'Run ID') return runId;
      if (h === 'Approved') return false;
      if (h === 'Image') return row['Products image link'] ? '=IMAGE("' + String(row['Products image link']).replace(/"/g, '') + '")' : '';
      var v = row[h];
      return v === undefined || v === null ? '' : v;
    }));
  });
  var first = sh.getLastRow() + 1;
  if (values.length) {
    sh.getRange(first, 1, values.length, HEADER.length).setValues(values);
    sh.getRange(first, col_('Approved'), values.length, 1).insertCheckboxes();
    sh.setRowHeights(first, values.length, 90);
  }
  return { ok: true, appended: values.length, skipped: skipped, first_row: values.length ? first : null };
}

function update_(sh, updates) {
  var last = sh.getLastRow();
  if (last < 2) return { ok: true, updated: 0, not_found: updates.length };
  var keys = sh.getRange(2, col_('Row key'), last - 1, 1).getValues().map(function (r) { return r[0]; });
  var updated = 0, notFound = [], added = 0;
  updates.forEach(function (u) {
    var i = keys.indexOf(u['Row key']);
    if (i < 0) { notFound.push(u['Row key']); return; }
    var r = i + 2;
    var start = col_('Ad 1');
    var cells = sh.getRange(r, start, 1, N_ADS * 3).getValues()[0];
    var have = {};
    for (var s = 0; s < N_ADS; s++) if (cells[s * 3]) have[cells[s * 3]] = true;
    var changed = false;
    (u.ads || []).forEach(function (ad) {
      if (!ad.link || have[ad.link]) return;
      for (var s = 0; s < N_ADS; s++) {
        if (!cells[s * 3]) {
          cells[s * 3] = ad.link; cells[s * 3 + 1] = ad.active_since || ''; cells[s * 3 + 2] = ad.reach || '';
          have[ad.link] = true; changed = true; added++; return;
        }
      }
    });
    if (changed) { sh.getRange(r, start, 1, N_ADS * 3).setValues([cells]); updated++; }
  });
  return { ok: true, updated: updated, ads_added: added, not_found: notFound };
}

function rows_(sh) {
  if (!sh) return { ok: false, error: 'tab not found' };
  var last = sh.getLastRow(), lastCol = sh.getLastColumn();
  if (last < 2) return { ok: true, tab: sh.getName(), rows: [] };
  var header = sh.getRange(1, 1, 1, lastCol).getValues()[0];
  var vals = sh.getRange(2, 1, last - 1, lastCol).getDisplayValues();
  var checks = sh.getRange(2, header.indexOf('Approved') + 1, last - 1, 1).getValues();
  return { ok: true, tab: sh.getName(), header: header, rows: vals.map(function (v, i) {
    var o = { _row: i + 2 };
    header.forEach(function (h, j) { if (h) o[h] = v[j]; });
    if (header.indexOf('Approved') >= 0) o['Approved'] = checks[i][0] === true;
    return o;
  }) };
}

/** Builds the version-2 tab in the owner's layout. */
function setup_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(TAB);
  var renamed = false;
  if (sh && !isV2_(sh)) {
    if (ss.getSheetByName(OLD_TAB)) return { ok: false, error: 'both an old Auto PR tab and "' + OLD_TAB + '" exist' };
    sh.setName(OLD_TAB); renamed = true; sh = null;
  }
  if (!sh) {
    var ref = ss.getSheetByName(OLD_TAB) || ss.getSheetByName(MARY_TAB);
    sh = ss.insertSheet(TAB, ref ? ref.getIndex() - 1 : 0); // just before the old tab
  }
  if (sh.getMaxColumns() < HEADER.length) sh.insertColumnsAfter(sh.getMaxColumns(), HEADER.length - sh.getMaxColumns());
  var maxRows = Math.max(sh.getMaxRows(), 1000);
  if (sh.getMaxRows() < maxRows) sh.insertRowsAfter(sh.getMaxRows(), maxRows - sh.getMaxRows());
  var hdr = sh.getRange(1, 1, 1, HEADER.length);
  hdr.setValues([HEADER]).setFontWeight('bold').setWrap(true).setVerticalAlignment('middle')
     .setBackground('#4a86e8').setFontColor('#ffffff');
  sh.setFrozenRows(1);
  sh.setRowHeight(1, 48);

  var body = function (name) { return sh.getRange(2, col_(name), maxRows - 1, 1); };
  // Approved: a tick box (added per row on append, so empty rows don't count as filled);
  // the cell turns green when ticked (same green as Mary Ann's sheet), no colour otherwise.
  var green = maryGreen_(ss);
  var rules = sh.getConditionalFormatRules().filter(function (r) {
    return r.getRanges().every(function (g) { return g.getColumn() !== col_('Approved'); });
  });
  rules.push(SpreadsheetApp.newConditionalFormatRule()
    .whenFormulaSatisfied('=$' + letter_(col_('Approved')) + '2=TRUE')
    .setBackground(green).setRanges([body('Approved')]).build());
  sh.setConditionalFormatRules(rules);
  // Dropdowns.
  Object.keys(DROPDOWNS).forEach(function (name) {
    body(name).setDataValidation(SpreadsheetApp.newDataValidation()
      .requireValueInList(DROPDOWNS[name], true).setAllowInvalid(true).build());
  });
  // Reach shown as "168k" like Mary Ann's sheet; widths for readability; the image column wide enough to see.
  for (var i = 1; i <= N_ADS; i++) {
    body('Ad ' + i + ': reach').setNumberFormat('0,"k"');
    body('Ad ' + i + ': active since').setNumberFormat('0');
    sh.setColumnWidth(col_('Ad ' + i), 110);
    sh.setColumnWidth(col_('Ad ' + i + ': active since'), 70);
    sh.setColumnWidth(col_('Ad ' + i + ': reach'), 70);
  }
  sh.setColumnWidth(col_('Approved'), 80);
  sh.setColumnWidth(col_('Feedback'), 220);
  sh.setColumnWidth(col_('Product name'), 160);
  sh.setColumnWidth(col_('Products image link'), 120);
  sh.setColumnWidth(col_('Image'), 110);
  sh.setColumnWidth(col_('Why it passed'), 260);
  sh.setColumnWidth(col_('Match note'), 260);
  body('Competitor price').setWrap(true);
  return { ok: true, version: VERSION, renamed_old_tab: renamed, green: green,
           url: ss.getUrl() + '#gid=' + sh.getSheetId() };
}

/** The green Mary Ann's sheet uses for an approved row; falls back to Google's standard light green. */
function maryGreen_(ss) {
  var sh = ss.getSheetByName(MARY_TAB);
  if (!sh) return FALLBACK_GREEN;
  var greens = {};
  sh.getConditionalFormatRules().forEach(function (r) {
    var c = r.getBooleanCondition(); if (!c) return;
    var touchesB = r.getRanges().some(function (g) { return g.getColumn() <= 2 && g.getLastColumn() >= 2; });
    var bg = c.getBackground && c.getBackground();
    if (touchesB && bg && isGreen_(bg)) greens[bg] = (greens[bg] || 0) + 10;
  });
  var n = Math.min(sh.getLastRow() - 1, 400);
  if (n > 0) {
    var v = sh.getRange(2, 2, n, 1).getValues(), b = sh.getRange(2, 2, n, 1).getBackgrounds();
    for (var i = 0; i < n; i++) {
      var t = String(v[i][0]).toLowerCase();
      if ((v[i][0] === true || /approved|yes|ok/.test(t)) && isGreen_(b[i][0])) greens[b[i][0]] = (greens[b[i][0]] || 0) + 1;
    }
  }
  var best = FALLBACK_GREEN, top = 0;
  Object.keys(greens).forEach(function (k) { if (greens[k] > top) { top = greens[k]; best = k; } });
  return best;
}

function isGreen_(hex) {
  var m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(String(hex || ''));
  if (!m) return false;
  var r = parseInt(m[1], 16), g = parseInt(m[2], 16), b = parseInt(m[3], 16);
  return g > r + 20 && g > b + 10;
}

function letter_(c) { var s = ''; while (c > 0) { var m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = (c - m - 1) / 26; } return s; }

/** Read-only look at how Mary Ann's tab is built. */
function inspect_() {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(MARY_TAB);
  var lastCol = Math.min(sh.getLastColumn(), 30);
  var r = sh.getRange(1, 1, 4, lastCol);
  var dv = sh.getRange(2, 1, 1, lastCol).getDataValidations()[0].map(function (d) {
    if (!d) return null;
    return { type: String(d.getCriteriaType()), values: (d.getCriteriaValues() || []).map(function (x) {
      return x && x.getA1Notation ? x.getA1Notation() : (Array.isArray(x) ? x.slice(0, 40) : x); }) };
  });
  var cf = sh.getConditionalFormatRules().slice(0, 40).map(function (rule) {
    var c = rule.getBooleanCondition();
    return { ranges: rule.getRanges().map(function (g) { return g.getA1Notation(); }),
             type: c ? String(c.getCriteriaType()) : 'gradient',
             values: c ? c.getCriteriaValues() : [], background: c && c.getBackground ? c.getBackground() : null };
  });
  return { ok: true, header: r.getValues()[0], display: r.getDisplayValues().slice(1), formulas: r.getFormulas().slice(1),
           backgrounds: r.getBackgrounds().slice(1), validations: dv, conditional_formats: cf,
           row_height: sh.getRowHeight(2), green: maryGreen_(SpreadsheetApp.getActiveSpreadsheet()) };
}

/**
 * The used-ad record: every ad link in the three tabs the team checks by eye.
 * Returns { ok, sources: {name: {cells, fb, afterlib}}, fb: [id...], afterlib: [{id, domain}...] }.
 * The Creative Source Tracker lives in another spreadsheet (owner has access); its column F is the store domain.
 */
var TRACKER_ID = '1P_s2OENIiEpamxcaalG11mYXNJ2TVp2bP02sFaOfoeM';
function usedAds_() {
  var fb = {}, al = {}, sources = {};
  var FB = /ads\/library\/\?[^\s"]*?\bid=(\d+)/g, AL = /afterlib\.com\/sharableAd\?ad_id=([0-9a-f-]+)/gi;
  function scan(name, values, domainCol) {
    var s = sources[name] || { cells: 0, fb: 0, afterlib: 0 };
    values.forEach(function (row) {
      var domain = domainCol >= 0 ? String(row[domainCol] || '').trim().toLowerCase() : '';
      row.forEach(function (cell) {
        var t = String(cell || ''); if (t.indexOf('id=') < 0 && t.indexOf('afterlib') < 0) return;
        s.cells++; var m;
        FB.lastIndex = 0; while ((m = FB.exec(t))) { fb[m[1]] = 1; s.fb++; }
        AL.lastIndex = 0; while ((m = AL.exec(t))) { if (!al[m[1]] || domain) al[m[1]] = domain || al[m[1]] || ''; s.afterlib++; }
      });
    });
    sources[name] = s;
  }
  var tr = SpreadsheetApp.openById(TRACKER_ID).getSheetByName('Creative Source Tracker');
  var tv = tr.getRange(2, 5, tr.getLastRow() - 1, 2).getValues(); // E = Original Ad Link, F = Store Domain
  scan('Creative Source Tracker', tv, 1);
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var t0 = Date.now(), timing = {};
  var cr = ss.getSheetByName('Creative research B&H');
  scan('Creative research B&H', cr.getRange(1, 1, Math.min(cr.getLastRow(), 4000), cr.getLastColumn()).getValues(), -1);
  timing.creative = Date.now() - t0;
  // Prod research B&H: only the top 4,000 rows are filled (the rest is formatting down to row ~51,720),
  // and only rows Mary Ann researched count (column M "Researcher"; rule of Matthias The Great, 2026-11-12).
  var pr = ss.getSheetByName(MARY_TAB);
  var pv = pr.getRange(2, 1, 4000, pr.getLastColumn()).getValues().filter(function (row) {
    return /mary\s*ann/i.test(String(row[12] || ''));
  });
  scan('Prod research B&H', pv, -1);
  sources['Prod research B&H'].mary_ann_rows = pv.length;
  timing.prod = Date.now() - t0;
  sources.timing_ms = timing;
  return { ok: true, sources: sources, fb: Object.keys(fb),
           afterlib: Object.keys(al).map(function (k) { return { id: k, domain: al[k] }; }) };
}

function out_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
