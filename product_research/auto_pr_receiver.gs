/**
 * Auto PR receiver (version 10, see VERSION below): Apps Script web app bound to the "Product & Creative Research" sheet.
 * The product research run POSTs here. Every request is JSON with the shared secret:
 *   { "secret": "<AUTO_PR_SECRET>", "action": "...", ... }
 *
 * Actions
 *   ping      -> { ok, version, header, rows, url }                      writes nothing
 *   setup     -> builds the version-2 "Auto PR" tab (owner's layout of 2026-11-13). If an older
 *                "Auto PR" tab exists, it is renamed "Auto PR (test 1)" and kept as it is, with
 *                its ticks and feedback. Safe to call again: an existing version-2 tab is only re-styled.
 *   inspect   -> how Mary Ann's "Prod research B&H" is built (header, first rows, formulas,
 *                dropdowns), so the run can copy her style.   writes nothing
 *   rows      -> every row of a tab as {header: value} (default "Auto PR"; also "Auto PR (test 1)").
 *   used_ads  -> the used-ad record from the three research tabs.         writes nothing
 *   set_ads   -> { rows: [{ "Row key": k, "ads": [{link, active_since, reach}, ...] }] }
 *                replaces the ad slots of a row in the given order (best ad first).
 *   set_fields-> { rows: [{ "Row key": k, "fields": {<column>: value, ...} }] }  (version 6)
 *                changes single cells of a row (e.g. Kind, SKU, Products image link); never touches
 *                Approved, Feedback, Run ID or Row key. A new "Products image link" also refreshes the Image cell.
 *   update    -> { updates: [{ "Row key": k, "ads": [{link, active_since, reach}, ...] }] }
 *                fills only EMPTY ad slots of an existing row; never touches Approved or Feedback.
 *   (none)    -> { run_id, rows: [{<HEADER name>: value}] } appends rows; a row whose Row key
 *                already exists is skipped. "Products image link" also fills the Image cell.
 *
 *   tabs      -> { book: "main"|"tracker" } every tab of that spreadsheet with its size (version 7). writes nothing
 *   read_tab  -> { book, tab, start, n } rows start..start+n-1 of a tab as text; links hidden behind cell text
 *                (rich-text links, HYPERLINK formulas) are added to the cell text.            writes nothing
 *   find_shops-> { domains: ["shop.com", ...] } for each shop, the research tabs of both spreadsheets that mention it
 *                (version 10). Uses the sheet's own search, so the big tabs are not copied out. Tab names as in
 *                "Found in" (tracker tabs start with "Tracker: "); skips "Auto PR", "Auto PR (test 1)",
 *                "Funnelish Competitors", hidden tabs and header rows. Stops after about 4.5 minutes and returns
 *                the shops it did not reach in "left", to be sent again.     writes nothing
 *                -> { ok, found: {domain: [tab, ...]}, left: [domain, ...] }
 *   comp_setup-> creates the "Funnelish Competitors" tab right of "Auto PR" (safe to call again).
 *   comp_add_cols -> { cols: [{name, after}] } adds columns to "Funnelish Competitors" by name;
 *   comp_dropdown -> { col, values } makes a column of "Funnelish Competitors" a dropdown;
 *   comp_write-> { rows: [{<COMP_HEADER name>: value}] } adds or updates competitors by "Shop domain";
 *                never touches the "Owner notes" column.
 *
 * After pasting a new version: Deploy > Manage deployments > pencil > Version: New version > Deploy.
 */
var VERSION = 10;
var TAB = 'Auto PR';
var OLD_TAB = 'Auto PR (test 1)';
var MARY_TAB = 'Prod research B&H';
var N_ADS = 6;
var FALLBACK_GREEN = '#b7e1cd';
var COUNTRIES = ['FR', 'BE', 'NL', 'GB', 'IE', 'DE', 'DK', 'SE', 'FI', 'AT', 'CH'];

var HEADER = (function () {
  var h = ['Run date', 'Approved', 'Feedback', 'Kind', 'Market(s)', 'SKU', 'Product name', 'Category',
           'Products image link', 'Image', 'Proven competitor', 'Competitor domain', 'Original country',
           'Competitor price', 'ADV/LIS link', 'PP link'];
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
    if (body.action === 'tabs') return out_(tabs_(book_(body.book)));
    if (body.action === 'find_shops') return out_(findShops_(body.domains || []));
    if (body.action === 'read_tab') return out_(readTab_(book_(body.book), body.tab, body.start || 1, body.n || 1000));
    lock.waitLock(30000);
    if (body.action === 'setup') return out_(setup_(body.green));
    if (body.action === 'comp_setup') return out_(compSetup_());
    if (body.action === 'comp_write') return out_(compWrite_(body.rows || []));
    if (body.action === 'comp_add_cols') return out_(compAddCols_(body.cols || []));
    if (body.action === 'comp_dropdown') return out_(compDropdown_(body.col, body.values || []));
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    if (body.action === 'rows') return out_(rows_(ss.getSheetByName(body.tab || TAB)));
    var sh = ss.getSheetByName(TAB);
    if (!sh || !isV2_(sh)) return out_({ ok: false, error: 'the version-2 Auto PR tab is missing; call action "setup" first' });
    if (body.action === 'ping') {
      return out_({ ok: true, version: VERSION, header: sh.getRange(1, 1, 1, HEADER.length).getValues()[0],
                    rows: sh.getLastRow() - 1, url: ss.getUrl() + '#gid=' + sh.getSheetId() });
    }
    if (body.action === 'update') return out_(update_(sh, body.updates || []));
    if (body.action === 'set_ads') return out_(setAds_(sh, body.rows || []));
    if (body.action === 'set_fields') return out_(setFields_(sh, body.rows || []));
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

/** Replaces Ad 1..6 of existing rows (by Row key) with the given ads, in order; never touches Approved or Feedback. */
function setAds_(sh, items) {
  var last = sh.getLastRow();
  if (last < 2) return { ok: true, set: 0, not_found: items.length };
  var keys = sh.getRange(2, col_('Row key'), last - 1, 1).getValues().map(function (r) { return r[0]; });
  var done = 0, notFound = [];
  items.forEach(function (it) {
    var i = keys.indexOf(it['Row key']);
    if (i < 0) { notFound.push(it['Row key']); return; }
    var cells = [];
    for (var s = 0; s < N_ADS; s++) {
      var ad = (it.ads || [])[s] || {};
      cells.push(ad.link || '', ad.active_since || '', ad.reach || '');
    }
    sh.getRange(i + 2, col_('Ad 1'), 1, N_ADS * 3).setValues([cells]);
    done++;
  });
  return { ok: true, set: done, not_found: notFound };
}

/** Changes single cells of existing rows (by Row key); never touches Approved, Feedback, Run ID or Row key. */
function setFields_(sh, items) {
  var last = sh.getLastRow();
  if (last < 2) return { ok: true, set: 0, not_found: items.length };
  var keys = sh.getRange(2, col_('Row key'), last - 1, 1).getValues().map(function (r) { return r[0]; });
  var locked = { 'Approved': 1, 'Feedback': 1, 'Run ID': 1, 'Row key': 1, 'Image': 1 };
  var done = 0, notFound = [], skipped = [];
  items.forEach(function (it) {
    var i = keys.indexOf(it['Row key']);
    if (i < 0) { notFound.push(it['Row key']); return; }
    var f = it.fields || {};
    Object.keys(f).forEach(function (name) {
      var c = col_(name);
      if (c < 1 || locked[name]) { skipped.push(name); return; }
      sh.getRange(i + 2, c).setValue(f[name] === null || f[name] === undefined ? '' : f[name]);
      if (name === 'Products image link') {
        sh.getRange(i + 2, col_('Image')).setValue(f[name] ? '=IMAGE("' + String(f[name]).replace(/"/g, '') + '")' : '');
      }
    });
    done++;
  });
  return { ok: true, set: done, not_found: notFound, skipped_fields: skipped };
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
function setup_(greenArg) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(TAB);
  var renamed = false;
  var fresh = false;
  if (sh && !isV2_(sh) && reorder_(sh)) {
    // same columns in an older order (e.g. PP before ADV/LIS): moved in place, rows kept
  } else if (sh && !isV2_(sh)) {
    if (sh.getLastRow() <= 1) {
      sh.clear(); fresh = true; // an empty, half-built tab from an earlier attempt: build on it
    } else {
      if (ss.getSheetByName(OLD_TAB)) return { ok: false, error: 'both an old Auto PR tab and "' + OLD_TAB + '" exist' };
      sh.setName(OLD_TAB); renamed = true; sh = null;
    }
  }
  if (!sh) {
    var ref = ss.getSheetByName(OLD_TAB) || ss.getSheetByName(MARY_TAB);
    sh = ss.insertSheet(TAB, ref ? ref.getIndex() - 1 : 0); // just before the old tab
    fresh = true;
  }
  if (sh.getMaxColumns() < HEADER.length) sh.insertColumnsAfter(sh.getMaxColumns(), HEADER.length - sh.getMaxColumns());
  var maxRows = Math.max(sh.getMaxRows(), 1000);
  if (sh.getMaxRows() < maxRows) sh.insertRowsAfter(sh.getMaxRows(), maxRows - sh.getMaxRows());
  if (fresh) {
    sh.getRange(1, 1, 1, HEADER.length).setValues([HEADER]).setFontWeight('bold').setWrap(true)
      .setVerticalAlignment('middle').setBackground('#4a86e8').setFontColor('#ffffff');
    sh.setFrozenRows(1);
    sh.setRowHeight(1, 48);
  }

  var body = function (name) { return sh.getRange(2, col_(name), maxRows - 1, 1); };
  // Approved: a tick box (added per row on append, so empty rows don't count as filled);
  // the cell turns green when ticked (same green as Mary Ann's sheet), no colour otherwise.
  // Reading Mary Ann's colour rules is too slow on her 51,000-row tab (it froze the script), so the
  // green comes from the request or is Google's standard light green.
  var green = /^#[0-9a-f]{6}$/i.test(String(greenArg || '')) ? greenArg : FALLBACK_GREEN;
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
    if (fresh) sh.setColumnWidth(col_('Ad ' + i), 110);
    if (fresh) sh.setColumnWidth(col_('Ad ' + i + ': active since'), 70);
    if (fresh) sh.setColumnWidth(col_('Ad ' + i + ': reach'), 70);
  }
  if (fresh) sh.setColumnWidth(col_('Approved'), 80);
  if (fresh) sh.setColumnWidth(col_('Feedback'), 220);
  if (fresh) sh.setColumnWidth(col_('Product name'), 160);
  if (fresh) sh.setColumnWidth(col_('Products image link'), 120);
  if (fresh) sh.setColumnWidth(col_('Image'), 110);
  if (fresh) sh.setColumnWidth(col_('Why it passed'), 260);
  if (fresh) sh.setColumnWidth(col_('Match note'), 260);
  body('Competitor price').setWrap(true);
  return { ok: true, version: VERSION, renamed_old_tab: renamed, green: green,
           url: ss.getUrl() + '#gid=' + sh.getSheetId() };
}

function letter_(c) { var s = ''; while (c > 0) { var m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = (c - m - 1) / 26; } return s; }

/** Moves columns so the tab matches HEADER when it holds exactly the same columns; true when done. */
function reorder_(sh) {
  if (sh.getLastColumn() < HEADER.length) return false;
  var cur = sh.getRange(1, 1, 1, HEADER.length).getValues()[0];
  if (cur.slice().sort().join('|') !== HEADER.slice().sort().join('|')) return false;
  for (var i = 0; i < HEADER.length; i++) {
    var now = sh.getRange(1, 1, 1, HEADER.length).getValues()[0];
    var at = now.indexOf(HEADER[i]) + 1;
    if (at !== i + 1) sh.moveColumns(sh.getRange(letter_(at) + ':' + letter_(at)), i + 1);
  }
  return isV2_(sh);
}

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
  var cf = [];
  return { ok: true, header: r.getValues()[0], display: r.getDisplayValues().slice(1), formulas: r.getFormulas().slice(1),
           backgrounds: r.getBackgrounds().slice(1), validations: dv, conditional_formats: cf,
           row_height: sh.getRowHeight(2) };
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

/* ---------- version 7: reading every tab, and the Funnelish competitor list ---------- */
var COMP_TAB = 'Funnelish Competitors';
var COMP_HEADER = ['Shop domain', 'Active / not active', 'Other stores (same competitor)', 'Funnel hosts', 'Funnelish proof (example link)', 'Checked on', 'Facebook page IDs',
                   'Facebook page names', 'Top product names', 'Markets / languages', 'Main niches', 'Found in',
                   'Status', 'Notes', 'Owner notes'];

function book_(name) {
  return name === 'tracker' ? SpreadsheetApp.openById(TRACKER_ID) : SpreadsheetApp.getActiveSpreadsheet();
}

function tabs_(ss) {
  return { ok: true, name: ss.getName(), tabs: ss.getSheets().map(function (sh) {
    return { name: sh.getName(), gid: sh.getSheetId(), rows: sh.getLastRow(), cols: sh.getLastColumn(), hidden: sh.isSheetHidden() };
  }) };
}

function readTab_(ss, tab, start, n) {
  var sh = ss.getSheetByName(tab);
  if (!sh) return { ok: false, error: 'tab not found: ' + tab };
  var last = sh.getLastRow(), lastCol = sh.getLastColumn();
  if (start > last || lastCol < 1) return { ok: true, tab: tab, last: last, rows: [] };
  n = Math.min(n, last - start + 1);
  var rng = sh.getRange(start, 1, n, lastCol);
  var vals = rng.getDisplayValues(), forms = rng.getFormulas(), rich = rng.getRichTextValues();
  var HL = /HYPERLINK\(\s*"([^"]+)"/i;
  var rows = vals.map(function (row, i) {
    return row.map(function (v, j) {
      var extra = [];
      var m = HL.exec(forms[i][j] || ''); if (m) extra.push(m[1]);
      var rt = rich[i][j];
      if (rt) {
        var u = rt.getLinkUrl(); if (u) extra.push(u);
        rt.getRuns().forEach(function (r) { var l = r.getLinkUrl(); if (l) extra.push(l); });
      }
      extra = extra.filter(function (x, k) { return extra.indexOf(x) === k && String(v).indexOf(x) < 0; });
      return extra.length ? (v + ' ' + extra.join(' ')).trim() : v;
    });
  });
  return { ok: true, tab: tab, start: start, last: last, cols: lastCol, rows: rows };
}

function compSetup_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(COMP_TAB);
  if (!sh) {
    var pr = ss.getSheetByName(TAB);
    sh = ss.insertSheet(COMP_TAB, pr ? pr.getIndex() : ss.getSheets().length); // index is 0-based: right of Auto PR
  }
  if (sh.getLastRow() === 0) {  // only on a brand-new tab: never undo the owner's column order
    sh.getRange(1, 1, 1, COMP_HEADER.length).setValues([COMP_HEADER]).setFontWeight('bold').setBackground('#d9e2f3').setWrap(true);
    sh.setFrozenRows(1); sh.setFrozenColumns(1);
    var widths = [190, 220, 320, 95, 210, 230, 260, 140, 170, 200, 110, 260, 260];
    widths.forEach(function (w, i) { sh.setColumnWidth(i + 1, w); });
  }
  return { ok: true, tab: COMP_TAB, index: sh.getIndex(), url: ss.getUrl() + '#gid=' + sh.getSheetId() };
}

// cols: [{name, after}] inserts a new column right after the column named `after` (or at the end); skips names that exist.
function compAddCols_(cols) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(COMP_TAB);
  if (!sh) return { ok: false, error: 'call comp_setup first' };
  var added = [];
  cols.forEach(function (c) {
    var header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
    if (header.indexOf(c.name) >= 0) return;
    var j = header.indexOf(c.after), at;
    if (j >= 0) { sh.insertColumnAfter(j + 1); at = j + 2; } else { at = header.length + 1; }
    sh.getRange(1, at).setValue(c.name).setFontWeight('bold').setBackground('#d9e2f3').setWrap(true);
    sh.setColumnWidth(at, c.width || 160);
    added.push(c.name);
  });
  return { ok: true, added: added, header: sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0] };
}

// Turns the column named `col` (row 2 down) into a dropdown with `values`; other text is shown as a warning, not refused.
function compDropdown_(col, values) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(COMP_TAB);
  if (!sh) return { ok: false, error: 'call comp_setup first' };
  var header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  var j = header.indexOf(col);
  if (j < 0 || !values.length) return { ok: false, error: 'unknown column or no values', header: header };
  var rule = SpreadsheetApp.newDataValidation().requireValueInList(values, true).setAllowInvalid(true).build();
  sh.getRange(2, j + 1, sh.getMaxRows() - 1, 1).setDataValidation(rule);
  return { ok: true, col: col, values: values };
}

function compWrite_(items) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(COMP_TAB);
  if (!sh) return { ok: false, error: 'call comp_setup first' };
  var header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  var keyCol = header.indexOf('Shop domain'), own = header.indexOf('Owner notes');
  var last = sh.getLastRow(), at = {};
  if (last > 1) sh.getRange(2, keyCol + 1, last - 1, 1).getValues().forEach(function (r, i) { at[String(r[0]).toLowerCase()] = i + 2; });
  var added = 0, updated = 0, appendRows = [];
  items.forEach(function (it) {
    var key = String(it['Shop domain'] || '').trim().toLowerCase(); if (!key) return;
    if (at[key]) {
      var row = sh.getRange(at[key], 1, 1, header.length).getValues()[0];
      header.forEach(function (h, j) { if (j !== own && h in it) row[j] = it[h]; });
      sh.getRange(at[key], 1, 1, header.length).setValues([row]); updated++;
    } else {
      appendRows.push(header.map(function (h, j) { return j === own ? '' : (it[h] == null ? '' : it[h]); }));
      at[key] = -1; added++;
    }
  });
  if (appendRows.length) sh.getRange(sh.getLastRow() + 1, 1, appendRows.length, header.length).setValues(appendRows).setWrap(true).setVerticalAlignment('top');
  return { ok: true, added: added, updated: updated, rows: sh.getLastRow() - 1 };
}

function out_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/* ---------- version 10: which research tabs mention a shop ("Found in") ---------- */
var FIND_SKIP = { 'Auto PR': 1, 'Auto PR (test 1)': 1, 'Funnelish Competitors': 1 };
var TWO_PART = { 'co.uk': 1, 'com.au': 1, 'co.za': 1, 'com.br': 1 };
var URL_RE = /https?:\/\/[^\s"'<>,]+|(?<![\w.@])(?:[a-z0-9-]+\.)+[a-z]{2,}(?:\/[^\s"'<>,]*)?/gi;

function rootOf_(host) {
  var p = String(host || '').toLowerCase().split(':')[0].replace(/^\.+|\.+$/g, '').split('.');
  var two = p.slice(-2).join('.');
  return TWO_PART[two] ? p.slice(-3).join('.') : two;
}

function rootsIn_(text) {
  var roots = {}, m;
  URL_RE.lastIndex = 0;
  while ((m = URL_RE.exec(String(text))) !== null) {
    var host = m[0].replace(/^[a-z][a-z0-9+.-]*:\/\//i, '').replace(/^\/\//, '').split(/[\/?#]/)[0].toLowerCase();
    host = host.split('@').pop();
    if (host.indexOf('facebook.com') >= 0 || host.indexOf('.') < 0) continue;
    roots[rootOf_(host)] = 1;
  }
  return roots;
}

function findShops_(domains) {
  var t0 = Date.now(), found = {}, left = [];
  var books = [{ ss: SpreadsheetApp.getActiveSpreadsheet(), prefix: '' }, { ss: SpreadsheetApp.openById(TRACKER_ID), prefix: 'Tracker: ' }];
  books.forEach(function (b) {
    b.order = {};
    b.ss.getSheets().forEach(function (sh, i) { b.order[sh.getName()] = sh.isSheetHidden() || FIND_SKIP[sh.getName()] ? -1 : i; });
  });
  domains.forEach(function (d) {
    d = String(d || '').toLowerCase().trim();
    if (!d) return;
    if (Date.now() - t0 > 270000) { left.push(d); return; }
    var tabs = [];
    books.forEach(function (b) {
      var seen = {}, hits = [];
      [false, true].forEach(function (formulas) {
        hits = hits.concat(b.ss.createTextFinder(d).matchCase(false).matchFormulaText(formulas).findAll());
      });
      var mine = [];
      hits.forEach(function (rg) {
        var sh = rg.getSheet(), name = sh.getName();
        if (seen[name] || b.order[name] === undefined || b.order[name] < 0 || rg.getRow() < 2) return;
        var text = rg.getDisplayValue() + ' ' + rg.getFormula();
        var rt = rg.getRichTextValue();
        if (rt) {
          if (rt.getLinkUrl()) text += ' ' + rt.getLinkUrl();
          rt.getRuns().forEach(function (r) { if (r.getLinkUrl()) text += ' ' + r.getLinkUrl(); });
        }
        if (!rootsIn_(text)[d]) return;           // "myshop.com" is not "shop.com"
        seen[name] = 1;
        mine.push(name);
      });
      mine.sort(function (x, y) { return b.order[x] - b.order[y]; });
      mine.forEach(function (name) { tabs.push(b.prefix + name.trim()); });
    });
    found[d] = tabs;
  });
  return { ok: true, version: VERSION, found: found, left: left, seconds: Math.round((Date.now() - t0) / 1000) };
}
