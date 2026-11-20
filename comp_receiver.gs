/**
 * Competitor list receiver: bound to the competitor spreadsheet, writes only its "Funnelish Competitors" tab.
 * The product research tool POSTs JSON with the shared secret: { "secret": "<AUTO_PR_SECRET>", "action": "...", ... }
 * The secret is the script property AUTO_PR_SECRET (Project Settings > Script Properties).
 *
 * Actions:
 *   ping          -> { ok, version, header, rows }
 *   read_tab      -> { tab, start, n } rows of a tab as text
 *   comp_setup    -> creates the tab with its header if it doesn't exist (an existing tab keeps its column order)
 *   comp_add_cols -> { cols: [{name, after}] } adds columns by name
 *   comp_dropdown -> { col, values } makes a column a dropdown
 *   comp_write    -> { rows: [{<column name>: value}] } adds or updates competitors by "Shop domain";
 *                    never touches the "Owner notes" column.
 *   comp_delete   -> { domains: [...] } deletes the rows of these shop domains; a row with something in
 *                    "Owner notes" is never deleted (it is reported as kept).
 *
 * After changing the code: Deploy > Manage deployments > pencil > Version: New version > Deploy.
 */
var VERSION = 2;
var COMP_TAB = 'Funnelish Competitors';
var COMP_HEADER = ['Shop domain', 'Active / not active', 'Other stores (same competitor)', 'Funnel hosts', 'Funnelish proof (example link)', 'Checked on', 'Facebook page IDs',
                   'Facebook page names', 'Top product names', 'Markets / languages', 'Main niches', 'Found in',
                   'Status', 'Notes', 'Owner notes'];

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
                    header: sh ? sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0] : [] });
    }
    if (body.action === 'read_tab') return out_(readTab_(ss, body.tab || COMP_TAB, body.start || 1, body.n || 1000));
    lock.waitLock(30000);
    if (body.action === 'comp_setup') return out_(compSetup_());
    if (body.action === 'comp_write') return out_(compWrite_(body.rows || []));
    if (body.action === 'comp_add_cols') return out_(compAddCols_(body.cols || []));
    if (body.action === 'comp_delete') return out_(compDelete_(body.domains || []));
    if (body.action === 'comp_dropdown') return out_(compDropdown_(body.col, body.values || []));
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
      header.forEach(function (h, j) { if (j !== own && h in it) row[j] = it[h]; });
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

function out_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
