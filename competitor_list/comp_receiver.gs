/**
 * Competitor spreadsheet receiver (version 11). Bound to the "Funnelish Competitors" spreadsheet.
 * Flow B writes the "Funnelish Competitors" tab; flow C (Ad Library Research) writes only its own two tabs,
 * "Ad Library Research" (results) and "Activity log", and only reads the competitor list.
 * Every request is JSON with the shared secret: { "secret": "<AUTO_PR_SECRET>", "action": "...", ... }
 * The secret is the script property AUTO_PR_SECRET (Project Settings > Script Properties).
 *
 * Flow B ("Funnelish Competitors" tab):
 *   ping          -> { ok, version, header, rows, tabs }                              writes nothing
 *   read_tab      -> { tab, start, n } rows of any tab as text                         writes nothing
 *   comp_setup    -> creates the tab with its header if it doesn't exist (an existing tab keeps its column order)
 *   comp_add_cols -> { cols: [{name, after}] } adds columns by name
 *   comp_dropdown -> { col, values } makes a column a dropdown
 *   comp_write    -> { rows: [{<column name>: value}] } adds or updates competitors by "Shop domain";
 *                    never touches "Owner notes"; never changes an "Added on" that is already filled.
 *   comp_set_col  -> { col, values: {domain: value}, only_empty } sets one column for many shops in one write
 *                    (version 3). Never "Owner notes" or "Shop domain"; "Added on" only where it is empty.
 *   comp_new_colour -> { days, colour } rows whose "Added on" is within the last <days> days (default 7) get a
 *                    light colour, worked out by the sheet itself every day (version 3).
 *   comp_delete   -> { domains: [...] } deletes the rows of these shop domains; a row with something in
 *                    "Owner notes" is never deleted (it is reported as kept).
 *
 * Flow C (version 3):
 *   alr_setup     -> creates "Ad Library Research" and "Activity log" right of "Funnelish Competitors"
 *                    (same layout as the "Auto PR" tab, plus Tier). Safe to call again: existing tabs are re-styled.
 *   alr_rows      -> every row of "Ad Library Research" as {header: value}, Approved as true/false.  writes nothing
 *   alr_append    -> { run_id, rows: [{<column>: value}] } adds result rows; a row whose Row key exists is skipped.
 *                    "Products image link" also fills the Image cell.
 *   alr_set_ads   -> { rows: [{ "Row key": k, "ads": [{link, active_since, reach}, ...] }] } replaces Ad 1..6.
 *   alr_set_fields-> { rows: [{ "Row key": k, "fields": {<column>: value} }] } changes single cells; never
 *                    Approved, Feedback, Run ID, Row key or Image.
 *   log_append    -> { rows: [{<log column>: value}] } adds activity-log lines; a line with the same Run ID and
 *                    Facebook page ID as an existing line is skipped, so a resend is safe.
 *   alr_layout    -> { source_id, source_tab, apply } (version 4) reads the look of another tab (the old "Auto PR"
 *                    tab): header colours, fonts, column widths, hidden columns, text wrapping, number formats, row
 *                    heights, frozen rows. With apply: true it copies that look onto "Ad Library Research", column by
 *                    column by header name (Tier gets the look of "Proven competitor"). Never changes cell contents.
 *   (version 6) new column "Ad 1: started on" after "Ad 1: active since"; alr_setup inserts it into the existing
 *                    tab without touching other cells. alr_set_ads takes an optional started_on on the first ad.
 *   alr_flag      -> { rows: [{ "Row key": k, "ads": [3, 5] }] } (version 7) light grey cells for these ads of the
 *                    row (creative not checked for duplicates yet, owner 25 Nov); the row's other ad cells lose the grey.
 *   alr_delete    -> { keys: [Row key, ...] } (version 5) deletes these result rows. A row with the Approved box
 *                    ticked or something in Feedback is never deleted (it is reported as kept).
 *
 * Flow D (version 9): approved rows go to the "Prod research_OFFIC_CH" tab of the "New Product Research" spreadsheet
 * (QUOTE_ID). The account that publishes this script needs edit rights on that spreadsheet.
 *   q_inspect     -> header, the Category drop-down list, the last row with Category / Brand Name / links filled,
 *                    and the next <n> rows after it (row number and SKU).                          writes nothing
 *   q_snapshot    -> { from, to } a picture (PDF, base64) of the header row and rows from..to, columns A to
 *                    "FB link", made by Google from the sheet itself, plus the rows' values (owner, 15 Dec:
 *                    a screenshot after every move). Needs the "connect to an external service" permission.
 *   q_write       -> { rows: [{ "Row key": k, row: <CH tab row>, category, sku, brand, adv, pp, fb }] } fills only
 *                    Category, SKU (only when sku is given), Brand Name, Advertorial link, Competitor link and
 *                    FB link of that row, then ticks "Moved to quotation sheet" on the research row. A row is
 *                    refused when its research row isn't approved or is already moved, when one of those CH cells
 *                    (other than SKU) is already filled, or when the category isn't in the drop-down list.
 *                    Version 10: a category with commas ("Pain (Joint, Back, Leg)") is written with the drop-down
 *                    taken off for a moment and put back, because Google splits it at the commas otherwise. Each
 *                    row is saved before its research row is ticked; a failing row is reported, the rest go on.
 *
 * After changing the code: Deploy > Manage deployments > pencil > Version: New version > Deploy.
 */
var VERSION = 12;
var COMP_TAB = 'Funnelish Competitors';
var COMP_HEADER = ['Shop domain', 'Active / not active', 'Other stores (same competitor)', 'Funnel hosts', 'Funnelish proof (example link)', 'Checked on', 'Facebook page IDs',
                   'Facebook page names', 'Top product names', 'Markets / languages', 'Main niches', 'Found in',
                   'Status', 'Notes', 'Owner notes'];
var NEVER_SET = { 'Owner notes': 1, 'Shop domain': 1 };
var NEW_COLOUR = '#fff2cc';  // light yellow

var ALR_TAB = 'Ad Library Research';
var QUOTE_ID = '1SeKRRJc6NYOxa2AzLEzVw6zcMbGgoRclsQ01i3_Dt8o';   // "New Product Research" (not a secret)
var QUOTE_TAB = 'Prod research_OFFIC_CH';
var QUOTE_HEAD_ROW = 2;                                          // row 1 is the merged "SWITZERLAND MARKET" title
var QUOTE_FILL = ['Category', 'Brand Name', 'Advertorial link', 'Competitor link', 'FB link'];
var LOG_TAB = 'Activity log';
var N_ADS = 6;
var GREEN = '#b7e1cd';       // same light green as the "Auto PR" tab
var COUNTRIES = ['FR', 'BE', 'NL', 'GB', 'IE', 'DE', 'DK', 'SE', 'FI', 'AT', 'CH'];
var ALR_HEADER = (function () {
  var h = ['Run date', 'Approved', 'Feedback', 'Kind', 'Market(s)', 'SKU', 'Product name', 'Category',
           'Products image link', 'Image', 'Proven competitor', 'Tier', 'Competitor domain', 'Original country',
           'Competitor price', 'ADV/LIS link', 'PP link'];
  for (var i = 1; i <= N_ADS; i++) {
    h.push('Ad ' + i, 'Ad ' + i + ': active since');
    if (i === 1) h.push('Ad 1: started on');           // version 6 (owner, 25 Nov): the date Ad 1 started
    h.push('Ad ' + i + ': reach');
  }
  // version 8 (owner, 27 Nov): column AK, ticked when the row was moved to the quotation sheet
  // version 11 (owner, 5 Dec): last column "Found by" says which flow found the row (Flow C or Flow E: Faster Research)
  return h.concat(['Moved to quotation sheet', 'Why it passed', 'Match note', 'Run ID', 'Row key', 'Found by']);
})();
var ALR_DROPDOWNS = {
  'Kind': ['Relaunch', 'New funnel'],   // owner's rules 32-34: proven relaunch, else new funnel
  'Market(s)': ['ZA', 'CH', 'ZA + CH'],
  'Category': ['Health', 'Beauty', 'Home', 'Pets', 'Gadgets', 'Outdoor', 'Fashion', 'Jewelry', 'Kids', 'Hobby', 'Other'],
  'Proven competitor': ['Yes', 'No'],
  'Tier': ['A', 'B', 'C', 'D'],
  'Original country': COUNTRIES,
  'Found by': ['Flow C', 'Flow E: Faster Research']
};
var LOG_HEADER = ['Run ID', 'Date', 'Shop domain', 'Facebook page ID', 'Tier', 'Ads pulled', 'Ad 1 candidates',
                  'Rows written', 'Result note', 'Next check due'];

function doPost(e) {
  var lock = LockService.getDocumentLock();
  try {
    var body = JSON.parse(e.postData.contents);
    var secret = PropertiesService.getScriptProperties().getProperty('AUTO_PR_SECRET');
    if (!secret || body.secret !== secret) return out_({ ok: false, error: 'unauthorized' });
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    if (body.action === 'ping') {
      var sh = ss.getSheetByName(COMP_TAB);
      return out_({ ok: true, version: VERSION, tab_found: !!sh, rows: sh ? sh.getLastRow() - 1 : 0,
                    header: sh ? sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0] : [],
                    tabs: ss.getSheets().map(function (t) { return t.getName(); }) });
    }
    if (body.action === 'read_tab') return out_(readTab_(ss, body.tab || COMP_TAB, body.start || 1, body.n || 1000));
    if (body.action === 'alr_rows') return out_(alrRows_(ss));
    if (body.action === 'q_inspect') return out_(qInspect_(body.n || 60));
    lock.waitLock(30000);
    if (body.action === 'comp_setup') return out_(compSetup_());
    if (body.action === 'comp_write') return out_(compWrite_(body.rows || []));
    if (body.action === 'comp_add_cols') return out_(compAddCols_(body.cols || []));
    if (body.action === 'comp_delete') return out_(compDelete_(body.domains || []));
    if (body.action === 'comp_dropdown') return out_(compDropdown_(body.col, body.values || []));
    if (body.action === 'comp_set_col') return out_(compSetCol_(body.col, body.values || {}, !!body.only_empty));
    if (body.action === 'comp_new_colour') return out_(compNewColour_(body.days || 7, body.colour));
    if (body.action === 'alr_setup') return out_(alrSetup_(ss));
    if (body.action === 'alr_append') return out_(alrAppend_(ss, body.run_id, body.rows || []));
    if (body.action === 'alr_set_ads') return out_(alrSetAds_(ss, body.rows || []));
    if (body.action === 'alr_set_fields') return out_(alrSetFields_(ss, body.rows || []));
    if (body.action === 'alr_flag') return out_(alrFlag_(ss, body.rows || []));
    if (body.action === 'alr_delete') return out_(alrDelete_(ss, body.keys || []));
    if (body.action === 'log_append') return out_(logAppend_(ss, body.rows || []));
    if (body.action === 'q_snapshot') return out_(qSnapshot_(Number(body.from), Number(body.to)));
    if (body.action === 'q_write') return out_(qWrite_(ss, body.rows || []));
    if (body.action === 'alr_layout') return out_(alrLayout_(ss, body.source_id, body.source_tab, !!body.apply));
    return out_({ ok: false, error: 'unknown action ' + body.action });
  } catch (err) {
    return out_({ ok: false, error: String(err) });
  } finally {
    try { lock.releaseLock(); } catch (x) {}
  }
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
    sh = ss.insertSheet(COMP_TAB);
  }
  if (sh.getLastRow() === 0) {  // only on a brand-new tab: never undo the owner's column order
    sh.getRange(1, 1, 1, COMP_HEADER.length).setValues([COMP_HEADER]).setFontWeight('bold').setBackground('#d9e2f3').setWrap(true);
    sh.setFrozenRows(1); sh.setFrozenColumns(1);
    var widths = [190, 220, 320, 95, 210, 230, 260, 140, 170, 200, 110, 260, 260];
    widths.forEach(function (w, i) { sh.setColumnWidth(i + 1, w); });
  }
  return { ok: true, tab: COMP_TAB, index: sh.getIndex(), url: ss.getUrl() + '#gid=' + sh.getSheetId() };
}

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
      header.forEach(function (h, j) {
        if (j === own || !(h in it)) return;
        if (h === 'Added on' && String(row[j]).trim()) return;   // the day a shop came in never changes
        row[j] = it[h];
      });
      sh.getRange(at[key], 1, 1, header.length).setValues([row]); updated++;
    } else {
      appendRows.push(header.map(function (h, j) { return j === own ? '' : (it[h] == null ? '' : it[h]); }));
      at[key] = -1; added++;
    }
  });
  if (appendRows.length) {                               // make room first: the tab doesn't grow by itself
    var free = sh.getMaxRows() - sh.getLastRow();
    if (free < appendRows.length) sh.insertRowsAfter(sh.getMaxRows(), appendRows.length - free + 500);
  }
  if (appendRows.length) sh.getRange(sh.getLastRow() + 1, 1, appendRows.length, header.length).setValues(appendRows).setWrap(true).setVerticalAlignment('top');
  return { ok: true, added: added, updated: updated, rows: sh.getLastRow() - 1 };
}

function compDelete_(domains) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(COMP_TAB);
  if (!sh) return { ok: false, error: 'no tab' };
  var header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  var keyCol = header.indexOf('Shop domain'), own = header.indexOf('Owner notes');
  var want = {}; domains.forEach(function (d) { want[String(d).trim().toLowerCase()] = true; });
  var last = sh.getLastRow(); if (last < 2) return { ok: true, deleted: [], kept: [] };
  var vals = sh.getRange(2, 1, last - 1, header.length).getValues();
  var del = [], kept = [];
  for (var i = vals.length - 1; i >= 0; i--) {           // bottom-up, so row numbers stay right
    var d = String(vals[i][keyCol]).trim().toLowerCase().split(/\s+/)[0];
    if (!want[d]) continue;
    if (own >= 0 && String(vals[i][own]).trim()) { kept.push(d); continue; }
    sh.deleteRow(i + 2); del.push(d);
  }
  return { ok: true, deleted: del, kept: kept, rows: sh.getLastRow() - 1 };
}

/** One column for many shops in a single write (version 3). */
function compSetCol_(col, values, onlyEmpty) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(COMP_TAB);
  if (!sh) return { ok: false, error: 'no tab' };
  if (NEVER_SET[col]) return { ok: false, error: 'column ' + col + ' is never set by comp_set_col' };
  var header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  var keyCol = header.indexOf('Shop domain'), c = header.indexOf(col);
  if (c < 0) return { ok: false, error: 'unknown column ' + col, header: header };
  if (col === 'Added on') onlyEmpty = true;
  var last = sh.getLastRow(); if (last < 2) return { ok: true, set: 0, not_found: Object.keys(values) };
  var keys = sh.getRange(2, keyCol + 1, last - 1, 1).getValues();
  var rng = sh.getRange(2, c + 1, last - 1, 1), cells = rng.getValues();
  var want = {}; Object.keys(values).forEach(function (d) { want[String(d).trim().toLowerCase()] = values[d]; });
  var seen = {}, set = 0, kept = 0;
  keys.forEach(function (k, i) {
    var d = String(k[0]).trim().toLowerCase().split(/\s+/)[0];
    if (!(d in want)) return;
    seen[d] = 1;
    if (onlyEmpty && String(cells[i][0]).trim()) { kept++; return; }
    if (String(cells[i][0]) === String(want[d])) return;
    cells[i][0] = want[d]; set++;
  });
  if (set) rng.setValues(cells);
  return { ok: true, col: col, set: set, kept_filled: kept,
           not_found: Object.keys(want).filter(function (d) { return !seen[d]; }) };
}

/** Rows added in the last <days> days get a light colour; the sheet works it out again every day (version 3). */
function compNewColour_(days, colour) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(COMP_TAB);
  if (!sh) return { ok: false, error: 'no tab' };
  var header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  var c = header.indexOf('Added on');
  if (c < 0) return { ok: false, error: 'add the "Added on" column first (comp_add_cols)' };
  colour = /^#[0-9a-f]{6}$/i.test(String(colour || '')) ? colour : NEW_COLOUR;
  var L = letter_(c + 1), rng = sh.getRange(2, 1, sh.getMaxRows() - 1, sh.getMaxColumns());
  // "Added on" may hold a real date or a text like 2026-11-23: both are read as a date
  var f = '=AND($' + L + '2<>"",IFERROR(DATEVALUE($' + L + '2),$' + L + '2)>=TODAY()-' + Number(days) + ')';
  var rules = sh.getConditionalFormatRules().filter(function (r) {
    var b = r.getBooleanCondition(); return !(b && String(b.getCriteriaValues()[0] || '').indexOf('TODAY()-') >= 0);
  });
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenFormulaSatisfied(f).setBackground(colour).setRanges([rng]).build());
  sh.setConditionalFormatRules(rules);
  sh.getRange(2, c + 1, sh.getMaxRows() - 1, 1).setNumberFormat('yyyy-mm-dd');
  return { ok: true, formula: f, colour: colour };
}

/* ---------- flow C: "Ad Library Research" and "Activity log" (version 3) ---------- */

function letter_(c) { var s = ''; while (c > 0) { var m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = (c - m - 1) / 26; } return s; }
function alrCol_(name) { return ALR_HEADER.indexOf(name) + 1; }

function headerOk_(sh, header) {
  return sh.getLastColumn() >= header.length &&
         sh.getRange(1, 1, 1, header.length).getValues()[0].join('|') === header.join('|');
}

function newTab_(ss, name, header, after) {
  var sh = ss.getSheetByName(name), fresh = false;
  if (sh && sh.getLastRow() > 0 && !headerOk_(sh, header))
    throw new Error('tab "' + name + '" exists with other columns; not changed');
  if (!sh) { sh = ss.insertSheet(name, after.getIndex()); fresh = true; }   // right of <after>
  if (sh.getLastRow() === 0) fresh = true;
  if (sh.getMaxColumns() < header.length) sh.insertColumnsAfter(sh.getMaxColumns(), header.length - sh.getMaxColumns());
  if (sh.getMaxRows() < 1000) sh.insertRowsAfter(sh.getMaxRows(), 1000 - sh.getMaxRows());
  if (fresh) {
    sh.getRange(1, 1, 1, header.length).setValues([header]).setFontWeight('bold').setWrap(true)
      .setVerticalAlignment('middle').setBackground('#4a86e8').setFontColor('#ffffff');
    sh.setFrozenRows(1); sh.setRowHeight(1, 48);
  }
  return { sh: sh, fresh: fresh };
}

function alrSetup_(ss) {
  var comp = ss.getSheetByName(COMP_TAB);
  if (!comp) return { ok: false, error: 'no "' + COMP_TAB + '" tab' };
  // version 6: insert "Ad 1: started on" into a tab that still has the old columns (nothing else moves or changes)
  var old = ss.getSheetByName(ALR_TAB), added = false;
  if (old && old.getLastRow() > 0 && !headerOk_(old, ALR_HEADER)) {
    var before = ALR_HEADER.filter(function (h) { return h !== 'Ad 1: started on'; });
    if (headerOk_(old, before)) {
      var c = before.indexOf('Ad 1: active since') + 1;
      old.insertColumnAfter(c); old.getRange(1, c + 1).setValue('Ad 1: started on'); old.setColumnWidth(c + 1, 90); added = true;
    }
  }
  // version 11: add "Found by" as the last column of a tab that has all the other columns (nothing else moves)
  var foundAdded = false;
  if (old && old.getLastRow() > 0 && !headerOk_(old, ALR_HEADER) && headerOk_(old, ALR_HEADER.slice(0, -1))) {
    var fc = ALR_HEADER.length;
    if (old.getMaxColumns() < fc) old.insertColumnsAfter(old.getMaxColumns(), fc - old.getMaxColumns());
    old.getRange(1, fc - 1).copyTo(old.getRange(1, fc), SpreadsheetApp.CopyPasteType.PASTE_FORMAT, false);
    old.getRange(1, fc).setValue('Found by'); old.setColumnWidth(fc, 150); foundAdded = true;
  }
  var a = newTab_(ss, ALR_TAB, ALR_HEADER, comp), sh = a.sh, n = sh.getMaxRows() - 1;
  var body = function (name) { return sh.getRange(2, alrCol_(name), n, 1); };
  // Approved: tick boxes are added per row on append; the cell turns green when ticked
  var rules = sh.getConditionalFormatRules().filter(function (r) {
    return r.getRanges().every(function (g) { return g.getColumn() !== alrCol_('Approved'); });
  });
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenFormulaSatisfied('=$' + letter_(alrCol_('Approved')) + '2=TRUE')
    .setBackground(GREEN).setRanges([body('Approved')]).build());
  sh.setConditionalFormatRules(rules);
  Object.keys(ALR_DROPDOWNS).forEach(function (name) {
    body(name).setDataValidation(SpreadsheetApp.newDataValidation()
      .requireValueInList(ALR_DROPDOWNS[name], true).setAllowInvalid(true).build());
  });
  for (var i = 1; i <= N_ADS; i++) {
    body('Ad ' + i + ': reach').setNumberFormat('0,"k"');
    body('Ad ' + i + ': active since').setNumberFormat('0');
    if (a.fresh) { sh.setColumnWidth(alrCol_('Ad ' + i), 110); sh.setColumnWidth(alrCol_('Ad ' + i + ': active since'), 70);
                   sh.setColumnWidth(alrCol_('Ad ' + i + ': reach'), 70); }
  }
  if (a.fresh) {
    [['Approved', 80], ['Feedback', 220], ['Product name', 160], ['Products image link', 120], ['Image', 110],
     ['Tier', 50], ['Why it passed', 260], ['Match note', 260]].forEach(function (w) { sh.setColumnWidth(alrCol_(w[0]), w[1]); });
  }
  body('Competitor price').setWrap(true);
  body('Ad 1: started on').setNumberFormat('yyyy-mm-dd');
  var g = newTab_(ss, LOG_TAB, LOG_HEADER, sh), lg = g.sh;
  if (g.fresh) [130, 95, 190, 150, 50, 80, 90, 80, 360, 110].forEach(function (w, i) { lg.setColumnWidth(i + 1, w); });
  lg.getRange(2, 2, lg.getMaxRows() - 1, 1).setNumberFormat('yyyy-mm-dd');
  lg.getRange(2, 10, lg.getMaxRows() - 1, 1).setNumberFormat('yyyy-mm-dd');
  lg.getRange(2, 4, lg.getMaxRows() - 1, 1).setNumberFormat('@');   // page IDs stay text, not rounded numbers
  return { ok: true, version: VERSION, results_tab_new: a.fresh, log_tab_new: g.fresh, started_on_added: added, found_by_added: foundAdded,
           results_url: ss.getUrl() + '#gid=' + sh.getSheetId(), log_url: ss.getUrl() + '#gid=' + lg.getSheetId() };
}

function alrTab_(ss) {
  var sh = ss.getSheetByName(ALR_TAB);
  if (!sh || !headerOk_(sh, ALR_HEADER)) throw new Error('the "' + ALR_TAB + '" tab is missing; call alr_setup first');
  return sh;
}

function alrKeys_(sh) {
  var last = sh.getLastRow();
  return last < 2 ? [] : sh.getRange(2, alrCol_('Row key'), last - 1, 1).getValues().map(function (r) { return String(r[0]); });
}

function imageFormula_(link) { return link ? '=IMAGE("' + String(link).replace(/"/g, '') + '")' : ''; }

function alrAppend_(ss, runId, rows) {
  var sh = alrTab_(ss), have = {};
  alrKeys_(sh).forEach(function (k) { have[k] = true; });
  var values = [], skipped = [];
  rows.forEach(function (row) {
    var k = String(row['Row key'] || '');
    if (!k || have[k]) { skipped.push(k); return; }
    have[k] = true;
    values.push(ALR_HEADER.map(function (h) {
      if (h === 'Run ID') return runId || row['Run ID'] || '';
      if (h === 'Approved') return false;
      if (h === 'Moved to quotation sheet') return false;
      if (h === 'Image') return imageFormula_(row['Products image link']);
      var v = row[h]; return v === undefined || v === null ? '' : v;
    }));
  });
  var first = sh.getLastRow() + 1;
  if (values.length) {
    var free = sh.getMaxRows() - sh.getLastRow();
    if (free < values.length) sh.insertRowsAfter(sh.getMaxRows(), values.length - free + 500);
    sh.getRange(first, 1, values.length, ALR_HEADER.length).setValues(values).setVerticalAlignment('top');
    sh.getRange(first, alrCol_('Approved'), values.length, 1).insertCheckboxes();
    sh.getRange(first, alrCol_('Moved to quotation sheet'), values.length, 1).insertCheckboxes();
    sh.setRowHeights(first, values.length, 90);
  }
  return { ok: true, appended: values.length, skipped: skipped, first_row: values.length ? first : null };
}

function alrSetAds_(ss, items) {
  var sh = alrTab_(ss), keys = alrKeys_(sh), done = 0, notFound = [];
  items.forEach(function (it) {
    var i = keys.indexOf(String(it['Row key']));
    if (i < 0) { notFound.push(it['Row key']); return; }
    var c0 = alrCol_('Ad 1'), c1 = alrCol_('Ad ' + N_ADS + ': reach'), rng = sh.getRange(i + 2, c0, 1, c1 - c0 + 1);
    var now = rng.getValues()[0], m = {};
    for (var s = 0; s < N_ADS; s++) {
      var ad = (it.ads || [])[s] || {}, n = 'Ad ' + (s + 1);
      m[n] = ad.link || ''; m[n + ': active since'] = ad.active_since || ''; m[n + ': reach'] = ad.reach || '';
    }
    var first = (it.ads || [])[0] || {};             // keep the date when the call doesn't send one
    m['Ad 1: started on'] = first.started_on || now[alrCol_('Ad 1: started on') - c0];
    rng.setValues([ALR_HEADER.slice(c0 - 1, c1).map(function (h) { return m[h] === undefined ? '' : m[h]; })]); done++;
  });
  return { ok: true, set: done, not_found: notFound };
}

var FLAG_GREY = '#d9d9d9';
function alrFlag_(ss, items) {
  var sh = alrTab_(ss), keys = alrKeys_(sh), done = 0, notFound = [];
  items.forEach(function (it) {
    var i = keys.indexOf(String(it['Row key']));
    if (i < 0) { notFound.push(it['Row key']); return; }
    var flagged = {}; (it.ads || []).forEach(function (n) { flagged[Number(n)] = true; });
    for (var s = 1; s <= N_ADS; s++) {
      var a = alrCol_('Ad ' + s), z = alrCol_('Ad ' + s + ': reach');
      sh.getRange(i + 2, a, 1, z - a + 1).setBackground(flagged[s] ? FLAG_GREY : null);
    }
    done++;
  });
  return { ok: true, set: done, not_found: notFound };
}

function alrDelete_(ss, keys) {
  var sh = alrTab_(ss), have = alrKeys_(sh), want = {}, del = [], kept = [];
  keys.forEach(function (k) { want[String(k)] = true; });
  var ap = alrCol_('Approved'), fb = alrCol_('Feedback');
  for (var i = have.length - 1; i >= 0; i--) {            // bottom-up, so row numbers stay right
    if (!want[have[i]]) continue;
    var row = i + 2;
    if (sh.getRange(row, ap).getValue() === true || String(sh.getRange(row, fb).getValue()).trim()) { kept.push(have[i]); continue; }
    sh.deleteRow(row); del.push(have[i]);
  }
  var missing = keys.filter(function (k) { return have.indexOf(String(k)) < 0; });
  return { ok: true, deleted: del, kept: kept, not_found: missing, rows: sh.getLastRow() - 1 };
}

function alrSetFields_(ss, items) {
  var sh = alrTab_(ss), keys = alrKeys_(sh), done = 0, notFound = [], skipped = [];
  var locked = { 'Approved': 1, 'Feedback': 1, 'Run ID': 1, 'Row key': 1, 'Image': 1, 'Moved to quotation sheet': 1 };
  items.forEach(function (it) {
    var i = keys.indexOf(String(it['Row key']));
    if (i < 0) { notFound.push(it['Row key']); return; }
    var f = it.fields || {};
    Object.keys(f).forEach(function (name) {
      var c = alrCol_(name);
      if (c < 1 || locked[name]) { skipped.push(name); return; }
      sh.getRange(i + 2, c).setValue(f[name] === null || f[name] === undefined ? '' : f[name]);
      if (name === 'Products image link') sh.getRange(i + 2, alrCol_('Image')).setValue(imageFormula_(f[name]));
    });
    done++;
  });
  return { ok: true, set: done, not_found: notFound, skipped_fields: skipped };
}

function alrRows_(ss) {
  var sh = ss.getSheetByName(ALR_TAB);
  if (!sh) return { ok: true, tab_found: false, rows: [] };
  var last = sh.getLastRow(), lastCol = sh.getLastColumn();
  if (last < 2) return { ok: true, tab_found: true, header: ALR_HEADER, rows: [] };
  var header = sh.getRange(1, 1, 1, lastCol).getValues()[0];
  var vals = sh.getRange(2, 1, last - 1, lastCol).getDisplayValues();
  var checks = sh.getRange(2, alrCol_('Approved'), last - 1, 1).getValues();
  return { ok: true, tab_found: true, header: header, rows: vals.map(function (v, i) {
    var o = { _row: i + 2 };
    header.forEach(function (h, j) { if (h) o[h] = v[j]; });
    o['Approved'] = checks[i][0] === true;
    return o;
  }) };
}

function logAppend_(ss, rows) {
  var sh = ss.getSheetByName(LOG_TAB);
  if (!sh || !headerOk_(sh, LOG_HEADER)) return { ok: false, error: 'the "' + LOG_TAB + '" tab is missing; call alr_setup first' };
  var last = sh.getLastRow(), have = {};
  if (last > 1) sh.getRange(2, 1, last - 1, 4).getDisplayValues().forEach(function (r) { have[r[0] + '|' + r[3]] = true; });
  var values = [], skipped = 0;
  rows.forEach(function (row) {
    var k = String(row['Run ID'] || '') + '|' + String(row['Facebook page ID'] || '');
    if (have[k]) { skipped++; return; }
    have[k] = true;
    values.push(LOG_HEADER.map(function (h) { var v = row[h]; return v === undefined || v === null ? '' : v; }));
  });
  if (values.length) {
    var free = sh.getMaxRows() - sh.getLastRow();
    if (free < values.length) sh.insertRowsAfter(sh.getMaxRows(), values.length - free + 1000);
    sh.getRange(sh.getLastRow() + 1, 1, values.length, LOG_HEADER.length).setValues(values);
  }
  return { ok: true, appended: values.length, skipped: skipped, rows: sh.getLastRow() - 1 };
}

/** Reads the look of another tab and, with apply, copies it onto "Ad Library Research" by header name (version 4). */
function alrLayout_(ss, sourceId, sourceTab, apply) {
  var src = SpreadsheetApp.openById(sourceId).getSheetByName(sourceTab);
  if (!src) return { ok: false, error: 'source tab not found: ' + sourceTab };
  var n = src.getLastColumn();
  var hr = src.getRange(1, 1, 1, n), br = src.getRange(2, 1, 1, n);
  var names = hr.getValues()[0], look = {};
  var bg = hr.getBackgrounds()[0], fc = hr.getFontColors()[0], fw = hr.getFontWeights()[0], fs = hr.getFontSizes()[0],
      hw = hr.getWraps()[0], ha = hr.getHorizontalAlignments()[0], va = hr.getVerticalAlignments()[0];
  var bws = br.getWrapStrategies()[0], bnf = br.getNumberFormats()[0], bfs = br.getFontSizes()[0],
      bva = br.getVerticalAlignments()[0], bha = br.getHorizontalAlignments()[0];
  names.forEach(function (h, j) {
    if (!h) return;
    look[h] = { bg: bg[j], font: fc[j], weight: fw[j], size: fs[j], wrap: hw[j], align: ha[j], valign: va[j],
                width: src.getColumnWidth(j + 1), hidden: src.isColumnHiddenByUser(j + 1),
                body_wrap: String(bws[j]), body_format: bnf[j], body_size: bfs[j], body_valign: bva[j], body_align: bha[j] };
  });
  var res = { ok: true, version: VERSION, source: sourceTab, header_height: src.getRowHeight(1), row_height: src.getRowHeight(2),
              frozen_rows: src.getFrozenRows(), frozen_cols: src.getFrozenColumns(), columns: look };
  if (!apply) return res;
  var sh = alrTab_(ss), header = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  var rows = Math.max(sh.getMaxRows() - 1, 1), last = sh.getLastRow(), applied = [], missing = [];
  header.forEach(function (h, j) {
    var L = look[h] || (h === 'Tier' ? look['Proven competitor'] : null);
    if (!L) { missing.push(h); return; }
    var c = j + 1;
    sh.getRange(1, c).setBackground(L.bg).setFontColor(L.font).setFontWeight(L.weight).setFontSize(L.size)
      .setWrap(L.wrap).setHorizontalAlignment(L.align).setVerticalAlignment(L.valign);
    sh.setColumnWidth(c, h === 'Tier' ? 60 : L.width);
    if (L.hidden) sh.hideColumns(c); else sh.showColumns(c);
    var body = sh.getRange(2, c, rows, 1);
    body.setWrapStrategy(SpreadsheetApp.WrapStrategy[L.body_wrap] || SpreadsheetApp.WrapStrategy.WRAP)
        .setFontSize(L.body_size).setVerticalAlignment(L.body_valign).setHorizontalAlignment(L.body_align);
    if (L.body_format && L.body_format !== 'General' && !/^Ad \d+$/.test(h)) body.setNumberFormat(L.body_format);
    applied.push(h);
  });
  sh.setRowHeight(1, res.header_height);
  if (last > 1) sh.setRowHeights(2, last - 1, res.row_height);
  sh.setFrozenRows(res.frozen_rows); sh.setFrozenColumns(res.frozen_cols);
  res.applied = applied.length; res.missing = missing;
  return res;
}

/* ---------- Flow D: approved rows to the quotation sheet (version 9) ---------- */

function qSheet_() {
  var sh = SpreadsheetApp.openById(QUOTE_ID).getSheetByName(QUOTE_TAB);
  if (!sh) throw new Error('tab not found: ' + QUOTE_TAB);
  var head = sh.getRange(QUOTE_HEAD_ROW, 1, 1, sh.getLastColumn()).getDisplayValues()[0]
    .map(function (h) { return String(h).trim(); });
  var col = {};
  ['SKU'].concat(QUOTE_FILL).forEach(function (name) {
    var c = head.indexOf(name) + 1;
    if (c < 1) throw new Error('column not found in ' + QUOTE_TAB + ': ' + name);
    col[name] = c;
  });
  return { sh: sh, head: head, col: col };
}

/** The values a cell's drop-down allows (list, or a range of cells), or null when it has no drop-down. */
function qDropdown_(cell) {
  var dv = cell.getDataValidation();
  if (!dv) return null;
  var t = dv.getCriteriaType(), v = dv.getCriteriaValues();
  if (t === SpreadsheetApp.DataValidationCriteria.VALUE_IN_LIST) return v[0].map(String);
  if (t === SpreadsheetApp.DataValidationCriteria.VALUE_IN_RANGE)
    return v[0].getDisplayValues().map(function (r) { return String(r[0]); }).filter(function (x) { return x !== ''; });
  return null;
}

/** Last row (from the top) where any of Category / Brand Name / links is filled. */
function qLastFilled_(q) {
  var last = q.sh.getLastRow(), first = QUOTE_HEAD_ROW + 1;
  if (last < first) return QUOTE_HEAD_ROW;
  var cols = QUOTE_FILL.map(function (n) { return q.sh.getRange(first, q.col[n], last - first + 1, 1).getDisplayValues(); });
  for (var i = last - first; i >= 0; i--) {
    for (var j = 0; j < cols.length; j++) if (String(cols[j][i][0]).trim() !== '') return first + i;
  }
  return QUOTE_HEAD_ROW;
}

function qInspect_(n) {
  var q = qSheet_(), lastFilled = qLastFilled_(q), maxRows = q.sh.getMaxRows();
  var lists = {};
  [QUOTE_HEAD_ROW + 1, lastFilled, lastFilled + 1].forEach(function (r) {
    if (r <= QUOTE_HEAD_ROW || r > maxRows) return;
    var l = qDropdown_(q.sh.getRange(r, q.col['Category']));
    lists['row ' + r] = l;
  });
  var next = [], count = Math.min(n, maxRows - lastFilled);
  if (count > 0) {
    var skus = q.sh.getRange(lastFilled + 1, q.col['SKU'], count, 1).getDisplayValues();
    for (var i = 0; i < count; i++) next.push({ row: lastFilled + 1 + i, sku: skus[i][0] });
  }
  var lastRows = [];
  if (lastFilled > QUOTE_HEAD_ROW) {
    var from = Math.max(QUOTE_HEAD_ROW + 1, lastFilled - 2);
    lastRows = q.sh.getRange(from, 1, lastFilled - from + 1, q.head.length).getDisplayValues();
  }
  return { ok: true, tab: QUOTE_TAB, header: q.head, columns: q.col, last_filled_row: lastFilled,
           max_rows: maxRows, category_lists: lists, next_rows: next, last_rows: lastRows };
}

// Owner, 15 Dec: after every move a picture of the quotation sheet. Google's own PDF export of the header row and
// the written rows (real colours and borders), fetched with the script's own sign-in.
// DriveApp.getFileById(QUOTE_ID)  <- mention only, so Google asks for Drive read rights (the export needs them)
function qSnapshot_(from, to) {
  var q = qSheet_();
  if (!(from > QUOTE_HEAD_ROW) || !(to >= from) || to - from > 60) throw new Error('bad rows: ' + from + '-' + to);
  var lastCol = q.col['FB link'], letter = q.sh.getRange(1, lastCol).getA1Notation().replace(/\d+/g, '');
  function pdf(r1, r2) {
    var url = 'https://docs.google.com/spreadsheets/d/' + QUOTE_ID + '/export?format=pdf&gid=' + q.sh.getSheetId() +
      '&range=' + encodeURIComponent('A' + r1 + ':' + letter + r2) +
      '&size=A3&portrait=false&fitw=true&gridlines=true&printtitle=false&sheetnames=false&pagenum=UNDEFINED' +
      '&top_margin=0.2&bottom_margin=0.2&left_margin=0.2&right_margin=0.2';
    var res = UrlFetchApp.fetch(url, { headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() }, muteHttpExceptions: true });
    if (res.getResponseCode() !== 200) throw new Error('export failed: HTTP ' + res.getResponseCode());
    return Utilities.base64Encode(res.getBlob().getBytes());
  }
  return { ok: true, version: VERSION, from: from, to: to, last_column: letter,
           header_pdf: pdf(QUOTE_HEAD_ROW, QUOTE_HEAD_ROW), rows_pdf: pdf(from, to),
           header: q.sh.getRange(QUOTE_HEAD_ROW, 1, 1, lastCol).getDisplayValues()[0],
           rows: q.sh.getRange(from, 1, to - from + 1, lastCol).getDisplayValues() };
}

function qWrite_(ss, items) {
  var q = qSheet_(), alr = alrTab_(ss), keys = alrKeys_(alr);
  var moved = alrCol_('Moved to quotation sheet'), appr = alrCol_('Approved');
  var written = [], refused = [];
  items.forEach(function (it) {
    var k = String(it['Row key'] || ''), i = keys.indexOf(k), r = Number(it.row);
    function no(why) { refused.push({ 'Row key': k, row: r, why: why }); }
    if (i < 0) return no('research row not found');
    if (alr.getRange(i + 2, appr).getValue() !== true) return no('research row not approved');
    if (alr.getRange(i + 2, moved).getValue() === true) return no('already moved');
    if (!(r > QUOTE_HEAD_ROW)) return no('bad CH tab row');
    if (r > q.sh.getMaxRows()) q.sh.insertRowsAfter(q.sh.getMaxRows(), r - q.sh.getMaxRows());
    var busy = QUOTE_FILL.filter(function (n) { return String(q.sh.getRange(r, q.col[n]).getDisplayValue()).trim() !== ''; });
    if (busy.length) return no('CH tab row not empty: ' + busy.join(', '));
    var list = qDropdown_(q.sh.getRange(r, q.col['Category']));
    if (list && list.indexOf(String(it.category)) < 0) return no('category not in the drop-down list: ' + it.category);
    try {
      var cat = q.sh.getRange(r, q.col['Category']), dv = cat.getDataValidation();
      if (dv) cat.clearDataValidations();
      cat.setValue(it.category || '');
      SpreadsheetApp.flush();
      if (dv) cat.setDataValidation(dv);
      if (it.sku) q.sh.getRange(r, q.col['SKU']).setValue(it.sku);
      q.sh.getRange(r, q.col['Brand Name']).setValue(it.brand || '');
      q.sh.getRange(r, q.col['Advertorial link']).setValue(it.adv || '');
      q.sh.getRange(r, q.col['Competitor link']).setValue(it.pp || '');
      q.sh.getRange(r, q.col['FB link']).setValue(it.fb || '');
      SpreadsheetApp.flush();
    } catch (err) {
      return no('not written: ' + String(err));
    }
    alr.getRange(i + 2, moved).setValue(true);
    SpreadsheetApp.flush();
    written.push({ 'Row key': k, row: r });
  });
  SpreadsheetApp.flush();
  return { ok: true, written: written, refused: refused };
}

function out_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
