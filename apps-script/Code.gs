/**
 * Training log sync. Paste this into the Apps Script editor of your "Workout Log" spreadsheet
 * (Extensions > Apps Script), set SECRET, then Deploy > New deployment > Web app:
 *   Execute as: Me      Who has access: Anyone
 * Copy the web app URL into the app under "Sheet sync and backup", along with the same secret.
 *
 * The sheet needs two tabs named exactly "Sets" and "Sessions" with the header rows the app expects.
 */
var SECRET = 'change-me-to-something-long';
var MAX_HISTORY_ROWS = 3000;

function doPost(e) {
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var b = JSON.parse(e.postData.contents);
    if (b.secret !== SECRET) return out_({ ok: false, error: 'auth' });
    if (b.action === 'ping') return out_({ ok: true, sheet: SpreadsheetApp.getActiveSpreadsheet().getName() });
    if (b.action === 'append') return out_(append_(b));
    if (b.action === 'history') return out_({ ok: true, sets: tail_('Sets', 8), sessions: tail_('Sessions', 6) });
    return out_({ ok: false, error: 'bad_action' });
  } catch (err) {
    return out_({ ok: false, error: String(err) });
  } finally {
    lock.releaseLock();
  }
}

function doGet() {
  return ContentService.createTextOutput('Training log sync is running. The app talks to this link with POST.');
}

/* Each part (sets, session) is written once per key, so a retried request never adds duplicate rows. */
function append_(b) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var props = PropertiesService.getScriptProperties();
  var done = [];
  if (b.rows && b.rows.length && !props.getProperty('sets:' + b.key)) {
    var sets = ss.getSheetByName('Sets');
    var r1 = sets.getLastRow() + 1;
    sets.getRange(r1, 8, b.rows.length, 1).setNumberFormat('@');            // "Logged at" stays text
    sets.getRange(r1, 1, b.rows.length, b.rows[0].length).setValues(b.rows);
    props.setProperty('sets:' + b.key, '1');
    done.push('sets');
  }
  if (b.session && !props.getProperty('session:' + b.key)) {
    var sess = ss.getSheetByName('Sessions');
    var r2 = sess.getLastRow() + 1;
    sess.getRange(r2, 5, 1, 2).setNumberFormat('@');                         // notes and "Logged at" stay text
    sess.getRange(r2, 1, 1, b.session.length).setValues([b.session]);
    props.setProperty('session:' + b.key, '1');
    done.push('session');
  }
  return { ok: true, done: done };
}

function tail_(name, cols) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(name);
  var last = sh.getLastRow();
  if (last < 2) return [];
  var start = Math.max(2, last - MAX_HISTORY_ROWS + 1);
  return sh.getRange(start, 1, last - start + 1, cols).getDisplayValues();
}

function out_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
