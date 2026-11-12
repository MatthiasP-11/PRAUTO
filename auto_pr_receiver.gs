/**
 * Auto PR receiver: Apps Script web app bound to the "Product & Creative Research" sheet.
 * The product research run POSTs its rows here; this appends them to the "Auto PR" tab.
 *
 * Contract (request body, JSON):
 *   { "secret": "<AUTO_PR_SECRET>", "run_id": "2026-11-12T19-00", "rows": [ {<HEADER name>: value, ...}, ... ] }
 *   or { "secret": "...", "action": "ping" }  -> returns the tab's header and row count, writes nothing.
 * Response (JSON): { "ok": true, "appended": n, "skipped": m, "first_row": r } or { "ok": false, "error": "..." }
 *
 * Safe to run twice: a row whose "Row key" is already in the tab is skipped.
 * Install: Extensions > Apps Script in the sheet, paste this file, set the Script property
 * AUTO_PR_SECRET, Deploy > New deployment > Web app (Execute as: Me, Who has access: Anyone).
 */
var TAB = 'Auto PR';
var HEADER = [
  'Run date', 'Run ID', 'Row key', 'Approved', 'Feedback',
  'Kind', 'Market(s)', 'SKU', 'Product name', 'Funnel type', 'Competitor domain',
  'PP link', 'ADV/LIS link',
  'Ad 1', 'Ad 2', 'Ad 3', 'Ad 4', 'Ad 5', 'Ad 6', 'Ad sources',
  'Days running', 'Active ads (page)', 'Reach', 'Reach per day', 'Competitor price',
  'Product image', 'Why it passed', 'Match note'
];

function doPost(e) {
  var lock = LockService.getDocumentLock();
  try {
    var body = JSON.parse(e.postData.contents);
    var secret = PropertiesService.getScriptProperties().getProperty('AUTO_PR_SECRET');
    if (!secret || body.secret !== secret) return out_({ ok: false, error: 'unauthorized' });
    lock.waitLock(30000);
    var sh = sheet_();
    if (body.action === 'used_ads') return out_(usedAds_());
    if (body.action === 'ping') {
      return out_({ ok: true, header: sh.getRange(1, 1, 1, HEADER.length).getValues()[0], rows: sh.getLastRow() - 1 });
    }
    var rows = body.rows || [];
    var keyCol = HEADER.indexOf('Row key') + 1;
    var last = sh.getLastRow();
    var existing = {};
    if (last > 1) {
      sh.getRange(2, keyCol, last - 1, 1).getValues().forEach(function (r) { existing[r[0]] = true; });
    }
    var values = [];
    var skipped = 0;
    rows.forEach(function (row) {
      if (!row['Row key'] || existing[row['Row key']]) { skipped++; return; }
      existing[row['Row key']] = true;
      values.push(HEADER.map(function (h) {
        if (h === 'Run ID') return body.run_id;
        if (h === 'Approved') return false;
        var v = row[h];
        return v === undefined || v === null ? '' : v;
      }));
    });
    var first = sh.getLastRow() + 1;
    if (values.length) {
      sh.getRange(first, 1, values.length, HEADER.length).setValues(values);
      sh.getRange(first, HEADER.indexOf('Approved') + 1, values.length, 1).insertCheckboxes();
    }
    return out_({ ok: true, appended: values.length, skipped: skipped, first_row: values.length ? first : null });
  } catch (err) {
    return out_({ ok: false, error: String(err) });
  } finally {
    try { lock.releaseLock(); } catch (ignored) {}
  }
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
  var pr = ss.getSheetByName('Prod research B&H');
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

function sheet_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(TAB);
  if (!sh) {
    sh = ss.insertSheet(TAB);
    sh.getRange(1, 1, 1, HEADER.length).setValues([HEADER]).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
  return sh;
}

function out_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
