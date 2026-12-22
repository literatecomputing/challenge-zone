/**
 * Challenge Zone, Google Sheet version.
 * Paste this into Extensions > Apps Script of a Google Sheet, add index.html beside it,
 * then Deploy > New deployment > Web app (Execute as: Me, Who has access: Anyone).
 * The Questions, Roster, Responses, Images and Settings tabs are created the first time the app is opened.
 */
const Q_COLS = ['id', 'topic', 'type', 'prompt', 'billy', 'choices', 'left', 'right', 'explainPrompt', 'feedback', 'resources'];
const R_COLS = ['time', 'student', 'qid', 'kind', 'attempt', 'value', 'correct', 'rating', 'explanation'];

function doGet() {
  setup_();
  return HtmlService.createHtmlOutputFromFile('index').setTitle('Challenge Zone')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function tab_(name) { return SpreadsheetApp.getActive().getSheetByName(name); }

function setup_() {
  const make = (name, header) => { if (!tab_(name)) SpreadsheetApp.getActive().insertSheet(name).appendRow(header); };
  make('Questions', Q_COLS);
  make('Roster', ['name']);
  make('Responses', R_COLS);
  make('Images', ['id', 'data (split across cells)']);
  if (!tab_('Settings')) {
    make('Settings', ['key', 'value']);
    tab_('Settings').appendRow(['title', 'Challenge Zone']);
    tab_('Settings').appendRow(['password', Utilities.getUuid().slice(0, 13)]);
  }
}

// Every row of a tab as an object keyed by the header row. Display values, so everything is a string.
function rows_(name) {
  const v = tab_(name).getDataRange().getDisplayValues();
  const head = v.shift();
  return v.map(r => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}

// A leading apostrophe makes Sheets store text as typed, so a student's "=..." is never run as a formula.
function txt_(v, limit) { return "'" + String(v == null ? '' : v).slice(0, limit); }

/** Called from index.html. Returns JSON text. Same three operations as server.py. */
function api(op, a) {
  a = a || {};
  const settings = Object.fromEntries(rows_('Settings').map(r => [r.key, r.value]));
  const teacher = !!settings.password && a.password === settings.password;
  const roster = rows_('Roster').map(r => String(r.name).trim()).filter(String);

  if (op === 'get') {
    const questions = rows_('Questions').filter(q => q.id);
    const responses = rows_('Responses');
    if (!teacher) responses.forEach(r => { if (r.student !== a.student) r.student = ''; });
    const quiz = questions.length ? { title: settings.title || 'Challenge Zone', roster: roster.join('\n'), questions: questions } : null;
    return JSON.stringify({ quiz: quiz, responses: responses, teacher: teacher });
  }

  if (op === 'add') {
    const r = a.row || {};
    const student = String(r.student || '').trim().slice(0, 80);
    if (!student || (roster.length && roster.indexOf(student) < 0)) throw new Error('Unknown student');
    if (r.kind !== 'answer' && r.kind !== 'rating') throw new Error('Bad kind');
    tab_('Responses').appendRow([
      txt_(new Date().toISOString(), 40), txt_(student, 80), txt_(r.qid, 80), r.kind, Math.floor(Number(r.attempt)) || 0,
      txt_(r.value, 2000), r.correct ? 1 : 0, Math.max(1, Math.min(5, Math.floor(Number(r.rating)) || 0)), txt_(r.explanation, 5000),
    ]);
    return JSON.stringify({ ok: true });
  }

  if (op === 'setQuiz') {
    if (!teacher) throw new Error('Teacher password needed');
    const q = a.quiz;
    if (!q || !Array.isArray(q.questions)) throw new Error('Bad quiz');
    const write = (name, data) => { const s = tab_(name); s.clearContents(); s.getRange(1, 1, data.length, data[0].length).setValues(data); };
    write('Questions', [Q_COLS].concat(q.questions.map(x => Q_COLS.map(k => txt_(x[k], 40000)))));
    write('Roster', [['name']].concat(String(q.roster || '').split('\n').map(n => n.trim()).filter(String).map(n => [txt_(n, 80)])));
    write('Settings', [['key', 'value'], ['title', txt_(q.title, 200)], ['password', txt_(settings.password, 200)]]);
    return JSON.stringify({ ok: true });
  }

  if (op === 'addImage') {
    if (!teacher) throw new Error('Teacher password needed');
    const data = String(a.data || '');
    if (data.length > 500000 || !/^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+\/=]+$/.test(data)) throw new Error('Not a picture, or too big');
    const id = 'i' + Utilities.getUuid().replace(/-/g, '').slice(0, 16);
    // A cell holds 50,000 characters at most, so the picture is spread along the row.
    tab_('Images').appendRow([id].concat((data.match(/.{1,45000}/g) || []).map(chunk => "'" + chunk)));
    return JSON.stringify({ id: id });
  }

  if (op === 'image') {
    const s = tab_('Images');
    const hit = a.id && s.getRange('A:A').createTextFinder(String(a.id)).matchEntireCell(true).findNext();
    const data = hit ? s.getRange(hit.getRow(), 2, 1, Math.max(1, s.getLastColumn() - 1)).getDisplayValues()[0].join('') : null;
    return JSON.stringify({ data: data });
  }

  throw new Error('Unknown op');
}
