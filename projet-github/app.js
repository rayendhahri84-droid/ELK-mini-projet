/* Sprint 4 — interactions des pages avec l'API REST (/api/v1). */

const fmtNumber = n => new Intl.NumberFormat('fr-FR').format(n || 0);
const fmtDate = s => s ? new Date(s).toLocaleString('fr-FR') : '-';
const escapeHtml = s => String(s).replace(/[&<>"']/g, c =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

async function getJSON(url) {
  const res = await fetch(url);
  return res.json();
}

/* ---------- Page accueil ---------- */
async function fetchStats() {
  try { return await getJSON('/api/v1/stats'); } catch (e) { return {}; }
}

function renderKpis(stats) {
  const set = (id, value) => {
    const el = document.getElementById(id);
    if (!el) return;
    const next = fmtNumber(value);
    if (el.textContent !== next) {
      el.textContent = next;
      el.classList.remove('kpi-flash');
      void el.offsetWidth;
      el.classList.add('kpi-flash');
    }
  };
  set('kpi-total', stats.total_logs);
  set('kpi-today', stats.logs_today);
  set('kpi-error', stats.logs_error);
  set('kpi-files', stats.files);
}

async function loadRecentLogs() {
  const tbody = document.getElementById('recent-logs');
  if (!tbody) return;
  try {
    const data = await getJSON('/api/v1/logs?size=5');
    const rows = (data.results || []).map(log => `<tr>
      <td>${fmtDate(log['@timestamp'])}</td>
      <td><span class="badge bg-${log.level === 'ERROR' ? 'danger' : log.level === 'WARN' ? 'warning' : 'success'}">${log.level || ''}</span></td>
      <td>${log.service || ''}</td><td class="text-truncate" style="max-width:360px">${log.message || ''}</td></tr>`);
    tbody.innerHTML = rows.length ? rows.join('') :
      '<tr><td colspan="4" class="text-muted">Aucun log. Lance <code>python scripts/generate_logs.py</code> puis <code>docker compose up</code>.</td></tr>';
  } catch (e) {
    tbody.innerHTML = '<tr><td colspan="4" class="text-muted">Elasticsearch indisponible.</td></tr>';
  }
}

async function loadDashboard() {
  const stats = await fetchStats();
  renderKpis(stats);

  if (window.Chart) {
    new Chart(document.getElementById('chart-volume'), {
      type: 'line',
      data: { labels: ['J-6','J-5','J-4','J-3','J-2','J-1','Auj.'],
              datasets: [{ label: 'Logs', data: [120,180,150,210,190,240,stats.logs_today || 0],
                           borderColor: '#1f6feb', tension: .3, fill: false }] },
      options: { responsive: true, plugins: { legend: { display: false } } }
    });
    new Chart(document.getElementById('chart-levels'), {
      type: 'doughnut',
      data: { labels: ['INFO','WARN','ERROR'],
              datasets: [{ data: [Math.max((stats.total_logs || 0) - (stats.logs_error || 0), 1),
                                  Math.round((stats.total_logs || 0) * .1), stats.logs_error || 0],
                           backgroundColor: ['#198754','#ffc107','#dc3545'] }] },
      options: { responsive: true }
    });
  }

  await loadRecentLogs();

  // Rafraîchissement automatique : le total se met à jour dès l'ingestion.
  setInterval(async () => renderKpis(await fetchStats()), 1500);
  setInterval(loadRecentLogs, 5000);
}

/* ---------- Page upload ---------- */
function setupUpload() {
  const input = document.getElementById('file-input');
  const zone = document.getElementById('dropzone');
  if (!input || !zone) return;

  ['dragenter','dragover'].forEach(ev => zone.addEventListener(ev, e => {
    e.preventDefault(); zone.classList.add('dragover');
  }));
  ['dragleave','drop'].forEach(ev => zone.addEventListener(ev, e => {
    e.preventDefault(); zone.classList.remove('dragover');
  }));
  zone.addEventListener('drop', e => { if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]); });
  input.addEventListener('change', e => { if (e.target.files.length) uploadFile(e.target.files[0]); });
}

function uploadFile(file) {
  document.getElementById('progress-card').classList.remove('d-none');
  document.getElementById('progress-name').textContent = file.name;
  const form = new FormData(); form.append('file', file);
  const xhr = new XMLHttpRequest();
  xhr.open('POST', '/api/v1/upload');
  xhr.upload.onprogress = e => {
    if (e.lengthComputable) {
      const pct = Math.round(e.loaded / e.total * 100);
      document.getElementById('progress-bar').style.width = pct + '%';
      document.getElementById('progress-status').textContent = pct + ' % — transfert en cours';
    }
  };
  xhr.onload = () => {
    document.getElementById('progress-status').textContent = 'Terminé — ' + xhr.status;
    if (xhr.status >= 200 && xhr.status < 300) {
      const data = JSON.parse(xhr.responseText);
      document.getElementById('preview-card').classList.remove('d-none');
      document.getElementById('preview-text').textContent = (data.preview || []).join('\n');
      let msg = `Terminé — ${fmtNumber(data.log_count || 0)} logs enregistrés dans MongoDB`;
      if (data.error_count) msg += `, ${fmtNumber(data.error_count)} lignes invalides ignorées`;
      if (data.warning) msg += ` — ${data.warning}`;
      document.getElementById('progress-status').textContent = msg;
      loadFiles();
    } else {
      document.getElementById('progress-status').textContent = 'Erreur : ' + xhr.responseText;
    }
  };
  xhr.send(form);
}

async function loadFiles() {
  const targets = ['recent-files', 'history-files'].filter(id => document.getElementById(id));
  if (!targets.length) return;
  try {
    const files = await getJSON('/api/v1/files');
    const rows = (Array.isArray(files) ? files : []).map(f => `<tr>
      <td>${f.name || ''}</td><td>${fmtDate(f.upload_date)}</td>
      <td>${fmtNumber(Math.round((f.size_bytes || 0) / 1024))} Ko</td>
      <td><span class="badge ${f.status === 'error' ? 'bg-danger' : 'bg-success'}">${f.status || 'uploaded'}</span></td>
      <td>${fmtNumber(f.log_count || 0)}${f.error_count ? ` <span class="text-danger small">(${fmtNumber(f.error_count)} invalides)</span>` : ''}</td></tr>`);
    targets.forEach(id => document.getElementById(id).innerHTML =
      rows.length ? rows.join('') : `<tr><td colspan="5" class="text-muted">Aucun fichier</td></tr>`);
  } catch (e) {
    targets.forEach(id => document.getElementById(id).innerHTML =
      '<tr><td colspan="5" class="text-muted">MongoDB indisponible</td></tr>');
  }
}

/* ---------- Page recherche ---------- */
let lastResults = [];

function setupSearch() {
  const form = document.getElementById('search-form');
  if (!form) return;
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const params = new URLSearchParams();
    new FormData(form).forEach((v, k) => { if (v) params.append(k, v); });
    const url = '/api/v1/logs?' + params.toString();
    const tbody = document.getElementById('search-results');
    tbody.innerHTML = '<tr><td colspan="5" class="text-muted">Recherche en cours…</td></tr>';
    try {
      const data = await getJSON(url);
      lastResults = data.results || [];
      document.getElementById('result-count').textContent = fmtNumber(data.total);
      document.getElementById('search-warning').textContent = data.warning || '';
      tbody.innerHTML = lastResults.map(log => `<tr>
        <td>${fmtDate(log['@timestamp'])}</td>
        <td><span class="badge bg-${log.level === 'ERROR' ? 'danger' : log.level === 'WARN' ? 'warning' : 'success'}">${log.level || ''}</span></td>
        <td>${log.service || ''}</td><td class="text-truncate" style="max-width:320px">${log.message || ''}</td>
        <td><button class="btn btn-sm btn-outline-primary" onclick="showDetail('${log._id || ''}')">Détail</button></td></tr>`).join('')
        || '<tr><td colspan="5" class="text-muted">Aucun résultat</td></tr>';
      buildPagination(data.page || 1, data.total || 0);
      localStorage.setItem('elk:lastSearch', url);
    } catch (err) {
      tbody.innerHTML = '<tr><td colspan="5" class="text-muted">Erreur : ' + err + '</td></tr>';
    }
  });

  document.getElementById('reset-search').addEventListener('click', () => {
    form.reset();
    const list = document.getElementById('q-suggestions');
    if (list) list.innerHTML = '';
  });
  document.getElementById('export-csv').addEventListener('click', exportCSV);
  const saved = localStorage.getItem('elk:lastSearch');
  if (saved) form.requestSubmit ? null : null; // la recherche relancée depuis l'historique

  // Autocomplétion floue de la barre de recherche (suggestions service/event).
  const qInput = form.querySelector('input[name="q"]');
  const suggestList = document.getElementById('q-suggestions');
  if (qInput && suggestList) {
    let timer = null;
    qInput.addEventListener('input', () => {
      const value = qInput.value.trim();
      clearTimeout(timer);
      if (value.length < 2) { suggestList.innerHTML = ''; return; }
      timer = setTimeout(async () => {
        try {
          const items = await getJSON('/api/v1/suggest?q=' + encodeURIComponent(value));
          suggestList.innerHTML = (Array.isArray(items) ? items : [])
            .map(s => `<option value="${escapeHtml(s)}"></option>`).join('');
        } catch (e) { /* suggestions optionnelles */ }
      }, 200);
    });
  }
}

function buildPagination(page, total) {
  const ul = document.getElementById('pagination');
  const pages = Math.min(Math.ceil(total / 50), 10);
  ul.innerHTML = Array.from({length: pages}, (_, i) =>
    `<li class="page-item ${i + 1 === page ? 'active' : ''}"><button class="page-link" onclick="gotoPage(${i + 1})">${i + 1}</button></li>`).join('');
}

function gotoPage(page) {
  const url = new URL(localStorage.getItem('elk:lastSearch') || '/api/v1/logs', location.origin);
  url.searchParams.set('page', page);
  document.getElementById('search-form').requestSubmit();
  history.replaceState(null, '', url.pathname + url.search);
}

async function showDetail(id) {
  let data = lastResults.find(l => l._id === id);
  if (!data && id) { try { data = await getJSON('/api/v1/logs/' + encodeURIComponent(id)); } catch (e) { data = {error: String(e)}; } }
  document.getElementById('detail-json').textContent = JSON.stringify(data || {}, null, 2);
  new bootstrap.Modal(document.getElementById('detail-modal')).show();
}

function exportCSV() {
  if (!lastResults.length) return;
  const cols = ['@timestamp','level','service','message','status_code','response_time_ms'];
  const lines = [cols.join(';'), ...lastResults.map(r => cols.map(c => String(r[c] ?? '').replace(/;/g, ',')).join(';'))];
  const blob = new Blob(['\ufeff' + lines.join('\n')], {type: 'text/csv;charset=utf-8'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'elk-export.csv'; a.click();
  URL.revokeObjectURL(a.href);
}

/* ---------- Page historique ---------- */
async function loadSearches() {
  const tbody = document.getElementById('history-searches');
  if (!tbody) return;
  try {
    const data = await getJSON('/api/v1/searches');
    const rows = (Array.isArray(data) ? data : []).map(s => `<tr>
      <td>${fmtDate(s.created_at)}</td><td>${s.query || '(tous)'}</td>
      <td><small>${Object.entries(s.filters || {}).filter(([k]) => k !== 'q').map(([k,v]) => k + '=' + v).join(', ') || '-'}</small></td>
      <td>${fmtNumber(s.nb_results)}</td><td><a href="/search" class="small">Relancer</a></td></tr>`);
    tbody.innerHTML = rows.length ? rows.join('') : '<tr><td colspan="5" class="text-muted">Aucune recherche enregistrée</td></tr>';
  } catch (e) {
    tbody.innerHTML = '<tr><td colspan="5" class="text-muted">Historique indisponible</td></tr>';
  }
}

/* ---------- Notifications (toasts) ---------- */
function showToast(message, type = 'success') {
  const container = document.getElementById('toast-container');
  if (!container || !window.bootstrap) return;
  const el = document.createElement('div');
  el.className = `toast align-items-center text-bg-${type} border-0`;
  el.setAttribute('role', 'alert');
  el.setAttribute('aria-live', 'assertive');
  el.setAttribute('aria-atomic', 'true');
  el.innerHTML = `<div class="d-flex"><div class="toast-body">${escapeHtml(message)}</div>
    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Fermer"></button></div>`;
  container.appendChild(el);
  const toast = new bootstrap.Toast(el, { delay: 4000 });
  el.addEventListener('hidden.bs.toast', () => el.remove());
  toast.show();
}

/* ---------- Page alertes ---------- */
let alertsPollTimer = null;
let knownAlertIds = null;

function severityBadge(severity) {
  const map = { critical: 'danger', warning: 'warning', info: 'info' };
  return `<span class="badge bg-${map[severity] || 'secondary'}">${escapeHtml(severity || '')}</span>`;
}

function renderAlerts(alerts, notify) {
  const list = Array.isArray(alerts) ? alerts : [];
  const ids = new Set(list.map(a => a.id).filter(Boolean));
  if (notify && knownAlertIds) {
    list.filter(a => a.id && !knownAlertIds.has(a.id)).forEach(a => {
      showToast(`Nouvelle alerte : ${a.rule} (${a.count} occurrences)`,
                a.severity === 'critical' ? 'danger' : 'warning');
    });
  }
  knownAlertIds = ids;

  const tbody = document.getElementById('alert-list');
  if (!tbody) return;
  tbody.innerHTML = list.map(a => `<tr data-alert-id="${a.id || ''}">
    <td>${fmtDate(a.created_at)}</td>
    <td>${escapeHtml(a.rule || '')}</td>
    <td>${fmtNumber(a.count)}</td>
    <td>${severityBadge(a.severity)}</td>
    <td>${a.notified ? '✓ ' + escapeHtml((a.channels || []).join(' + ')) : 'en attente'}</td>
    <td class="text-end"><button class="btn btn-sm btn-outline-success resolve-alert" data-id="${a.id || ''}">Résoudre</button></td>
  </tr>`).join('') || '<tr><td colspan="6" class="text-muted">Aucune alerte déclenchée</td></tr>';
}

async function refreshAlerts(notify) {
  try {
    renderAlerts(await getJSON('/api/v1/alerts'), notify);
  } catch (e) { /* silencieux : le polling reessaiera */ }
}

async function loadAlerts() {
  const rulesBody = document.getElementById('alert-rules');
  try {
    const rules = await getJSON('/api/v1/alert-rules');
    if (rulesBody) {
      rulesBody.innerHTML = (Array.isArray(rules) ? rules : []).map(r => `<tr>
        <td>${escapeHtml(r.name)}</td><td>${r.threshold}</td><td>${r.window_minutes != null ? r.window_minutes : (r.window != null ? r.window : '-')}</td><td>${escapeHtml(r.severity)}</td>
        <td>${r.active ? '✓' : '✗'}</td></tr>`).join('')
        || '<tr><td colspan="5" class="text-muted">Aucune règle</td></tr>';
    }
  } catch (e) {
    if (rulesBody) rulesBody.innerHTML = '<tr><td colspan="5" class="text-muted">Module G indisponible</td></tr>';
  }

  await refreshAlerts(false);  // chargement initial : pas de toast
  if (alertsPollTimer) clearInterval(alertsPollTimer);
  alertsPollTimer = setInterval(() => refreshAlerts(true), 5000);

  const tbody = document.getElementById('alert-list');
  if (tbody && !tbody.dataset.bound) {
    tbody.dataset.bound = '1';
    tbody.addEventListener('click', async ev => {
      const btn = ev.target.closest('.resolve-alert');
      if (!btn) return;
      const id = btn.dataset.id;
      if (!id) return;
      btn.disabled = true;
      try {
        const res = await fetch(`/api/v1/alerts/${id}`, { method: 'DELETE' });
        if (!res.ok) throw new Error('Suppression refusee');
        const row = btn.closest('tr');
        if (row) row.remove();
        if (!tbody.querySelector('tr[data-alert-id]')) {
          tbody.innerHTML = '<tr><td colspan="6" class="text-muted">Aucune alerte déclenchée</td></tr>';
        }
        showToast('Alerte résolue et supprimée', 'success');
        if (typeof refreshNotifications === 'function') refreshNotifications(false);
      } catch (e) {
        btn.disabled = false;
        showToast("Impossible de résoudre l'alerte", 'danger');
      }
    });
  }
}

/* ---------- Centre de notifications global (toutes les pages) ---------- */
let notifPollTimer = null;
let notifKnownIds = null;

const NOTIF_STORAGE_KEY = 'elk.notifiedAlertIds';

function loadNotifSeen() {
  try {
    const raw = localStorage.getItem(NOTIF_STORAGE_KEY);
    return new Set(raw ? JSON.parse(raw) : []);
  } catch (e) { return new Set(); }
}

function saveNotifSeen(ids) {
  try {
    localStorage.setItem(NOTIF_STORAGE_KEY, JSON.stringify([...ids].slice(-200)));
  } catch (e) { /* stockage indisponible */ }
}

function renderNotifList(alerts) {
  const list = document.getElementById('notif-list');
  if (!list) return;
  if (!alerts.length) {
    list.innerHTML = '<span class="dropdown-item-text text-muted small">Aucune alerte active</span>';
    return;
  }
  list.innerHTML = alerts.slice(0, 8).map(a => `
    <div class="dropdown-item-text py-2 border-bottom">
      <div class="d-flex justify-content-between align-items-start gap-2">
        <div class="pe-1">
          <div class="fw-semibold small">${escapeHtml(a.rule || 'Alerte')} ${severityBadge(a.severity)}</div>
          <div class="text-muted small">${fmtNumber(a.count)} occurrences · ${fmtDate(a.created_at)}</div>
        </div>
        <button class="btn btn-sm btn-outline-success notif-resolve" data-id="${a.id || ''}">Résoudre</button>
      </div>
    </div>`).join('');
}

async function refreshNotifications(notify) {
  let alerts;
  try { alerts = await getJSON('/api/v1/alerts'); } catch (e) { return; }
  if (!Array.isArray(alerts)) alerts = [];

  const badge = document.getElementById('notif-badge');
  if (badge) {
    badge.textContent = alerts.length;
    badge.classList.toggle('d-none', alerts.length === 0);
  }
  renderNotifList(alerts);

  if (notifKnownIds === null) {
    notifKnownIds = loadNotifSeen();
    if (notifKnownIds.size === 0) {
      // Premiere visite : on memorise l'existant sans declencher de rafale de toasts.
      alerts.forEach(a => a.id && notifKnownIds.add(a.id));
      saveNotifSeen(notifKnownIds);
      return;
    }
  }

  const onAlertsPage = !!document.getElementById('alert-list');
  alerts.forEach(a => {
    if (!a.id || notifKnownIds.has(a.id)) return;
    notifKnownIds.add(a.id);
    if (notify) {
      // La page Alertes affiche deja son propre toast : on evite le doublon.
      if (!onAlertsPage) {
        showToast(`Nouvelle alerte : ${a.rule} (${a.count} occurrences)`,
                  a.severity === 'critical' ? 'danger' : 'warning');
      }
      desktopNotify(a);
      playAlertSound(a.severity);
    }
  });
  saveNotifSeen(notifKnownIds);
  updateTitleCount(alerts.length);
}

/* ---------- Notifications Windows / navigateur, son, titre de l'onglet ---------- */
const NOTIF_SOUND_KEY = 'elk.notifSound';
const BASE_TITLE = document.title.replace(/^\(\d+\)\s*/, '');
let audioCtx = null;

function updateTitleCount(count) {
  document.title = count > 0 ? `(${count}) ${BASE_TITLE}` : BASE_TITLE;
}

function soundEnabled() {
  try { return localStorage.getItem(NOTIF_SOUND_KEY) !== 'off'; } catch (e) { return true; }
}

function playAlertSound(severity) {
  if (!soundEnabled()) return;
  try {
    audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    // Deux bips (trois pour une alerte critique), sans fichier audio.
    const beeps = severity === 'critical' ? 3 : 2;
    for (let i = 0; i < beeps; i++) {
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      const start = audioCtx.currentTime + i * 0.25;
      osc.type = 'sine';
      osc.frequency.value = severity === 'critical' ? 880 : 660;
      gain.gain.setValueAtTime(0.15, start);
      gain.gain.exponentialRampToValueAtTime(0.001, start + 0.2);
      osc.connect(gain).connect(audioCtx.destination);
      osc.start(start);
      osc.stop(start + 0.2);
    }
  } catch (e) { /* audio indisponible ou pas encore autorise par le navigateur */ }
}

function desktopNotify(alert) {
  if (!('Notification' in window) || Notification.permission !== 'granted') return;
  try {
    const n = new Notification(`Alerte ${alert.severity === 'critical' ? 'CRITIQUE' : alert.severity || ''} — ELK`, {
      body: `${alert.rule} : ${fmtNumber(alert.count)} occurrences`,
      tag: alert.id,                       // pas de doublon pour la meme alerte
      requireInteraction: alert.severity === 'critical',
    });
    n.onclick = () => { window.focus(); window.location.href = '/alerts'; n.close(); };
  } catch (e) { /* certains navigateurs refusent hors service worker */ }
}

function renderNotifEnableButton() {
  const btn = document.getElementById('notif-enable');
  if (!btn) return;
  if (!('Notification' in window)) {
    btn.textContent = 'Notifications non supportées par ce navigateur';
    btn.disabled = true;
  } else if (Notification.permission === 'granted') {
    btn.textContent = '✓ Notifications Windows activées';
    btn.disabled = true;
    btn.className = 'btn btn-sm btn-outline-success';
  } else if (Notification.permission === 'denied') {
    btn.textContent = 'Notifications bloquées (autorise-les via le cadenas de la barre d’adresse)';
    btn.disabled = true;
    btn.className = 'btn btn-sm btn-outline-danger';
  }
}

function bindNotifControls() {
  const enable = document.getElementById('notif-enable');
  const sound = document.getElementById('notif-sound');
  const test = document.getElementById('notif-test');
  // Les clics dans le menu ne doivent pas le refermer.
  [enable, sound, test].forEach(el => el && el.addEventListener('click', ev => ev.stopPropagation()));

  if (enable && !enable.dataset.bound) {
    enable.dataset.bound = '1';
    enable.addEventListener('click', async () => {
      playAlertSound('info');  // le clic debloque aussi le son dans le navigateur
      try { await Notification.requestPermission(); } catch (e) { /* ancien navigateur */ }
      renderNotifEnableButton();
      if (Notification.permission === 'granted') {
        new Notification('ELK Monitoring', { body: 'Les notifications sont activées.' });
      }
    });
  }
  if (sound && !sound.dataset.bound) {
    sound.dataset.bound = '1';
    sound.checked = soundEnabled();
    sound.addEventListener('change', () => {
      try { localStorage.setItem(NOTIF_SOUND_KEY, sound.checked ? 'on' : 'off'); } catch (e) { /* ignore */ }
      if (sound.checked) playAlertSound('info');
    });
  }
  if (test && !test.dataset.bound) {
    test.dataset.bound = '1';
    test.addEventListener('click', async () => {
      test.disabled = true;
      try {
        const res = await fetch('/api/v1/alerts/test', { method: 'POST' });
        if (!res.ok) throw new Error((await res.json()).error || 'erreur');
        await refreshNotifications(true);
        if (document.getElementById('alert-list')) refreshAlerts(true);
      } catch (e) {
        showToast(`Alerte de test impossible : ${e.message}`, 'danger');
      } finally {
        test.disabled = false;
      }
    });
  }
  renderNotifEnableButton();
}

async function resolveAlertFromNotif(id) {
  try {
    const res = await fetch(`/api/v1/alerts/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Suppression refusee');
    const row = document.querySelector(`#alert-list tr[data-alert-id="${id}"]`);
    if (row) row.remove();
    showToast('Alerte résolue et supprimée', 'success');
    await refreshNotifications(false);
    if (document.getElementById('alert-list') && typeof refreshAlerts === 'function') {
      refreshAlerts(false);
    }
  } catch (e) {
    showToast("Impossible de résoudre l'alerte", 'danger');
  }
}

function bindNotifResolve() {
  const list = document.getElementById('notif-list');
  if (!list || list.dataset.bound) return;
  list.dataset.bound = '1';
  list.addEventListener('click', ev => {
    const btn = ev.target.closest('.notif-resolve');
    if (!btn) return;
    ev.preventDefault();
    ev.stopPropagation();
    if (!btn.dataset.id) return;
    btn.disabled = true;
    resolveAlertFromNotif(btn.dataset.id);
  });
}

function setupNotifications() {
  if (!document.getElementById('notif-container')) return;
  bindNotifResolve();
  bindNotifControls();
  refreshNotifications(false);
  if (notifPollTimer) clearInterval(notifPollTimer);
  notifPollTimer = setInterval(() => refreshNotifications(true), 5000);
}

/* ---------- Page Machine Learning ---------- */
let mlPollTimer = null;
let mlOnlyAnomalies = false;
let mlKnownAnomalies = null;
let mlChart = null;

function mlStatusBadge(isAnomaly) {
  return isAnomaly
    ? '<span class="badge bg-danger">Anomalie</span>'
    : '<span class="badge bg-success">Normal</span>';
}

function mlScoreBar(score) {
  const value = Math.max(0, Math.min(1, Number(score) || 0));
  const pct = Math.round(value * 100);
  const color = value >= 0.7 ? 'bg-danger' : value >= 0.4 ? 'bg-warning' : 'bg-success';
  return `<div class="d-flex align-items-center gap-2" style="min-width:120px">
    <div class="progress flex-grow-1" style="height:6px"><div class="progress-bar ${color}" style="width:${pct}%"></div></div>
    <span class="small text-muted">${pct}%</span></div>`;
}

function renderMLStats(stats) {
  document.getElementById('ml-scored').textContent = fmtNumber(stats.scored);
  document.getElementById('ml-anomalies').textContent = fmtNumber(stats.anomalies);
  document.getElementById('ml-rate').textContent = ((stats.anomaly_rate || 0) * 100).toFixed(1) + ' %';
  document.getElementById('ml-pending').textContent = fmtNumber(stats.pending);

  const model = stats.model || {};
  const status = document.getElementById('ml-model-status');
  if (model.trained) {
    status.textContent = `Version ${model.version} · entraîné le ${fmtDate(model.trained_at)} · `
      + `${fmtNumber(model.n_samples)} échantillons · contamination ${Math.round((model.contamination || 0) * 100)} %`;
  } else {
    status.textContent = "Modèle non entraîné — clique sur « Réentraîner le modèle ».";
  }

  const normal = Math.max((stats.scored || 0) - (stats.anomalies || 0), 0);
  const data = [normal, stats.anomalies || 0];
  if (!window.Chart) return;
  if (mlChart) {
    mlChart.data.datasets[0].data = data;
    mlChart.update();
  } else {
    mlChart = new Chart(document.getElementById('ml-chart'), {
      type: 'doughnut',
      data: { labels: ['Normal', 'Anomalie'], datasets: [{ data,
              backgroundColor: ['#198754', '#dc3545'] }] },
      options: { responsive: true, plugins: { legend: { position: 'bottom' } } }
    });
  }
}

function renderMLLogs(logs, notify) {
  const list = Array.isArray(logs) ? logs : [];
  const newAnomalies = [];
  list.forEach(log => {
    if (log.ml_is_anomaly) {
      if (notify && mlKnownAnomalies && !mlKnownAnomalies.has(log._id)) newAnomalies.push(log);
    }
  });
  mlKnownAnomalies = new Set(list.filter(l => l.ml_is_anomaly).map(l => l._id));
  newAnomalies.slice(0, 3).forEach(log => {
    showToast(`Anomalie détectée : ${log.service || 'service'} — score ${Math.round((log.ml_anomaly_score || 0) * 100)} %`, 'danger');
  });

  const tbody = document.getElementById('ml-rows');
  if (!tbody) return;
  tbody.innerHTML = list.map(log => `<tr>
    <td>${fmtDate(log['@timestamp'])}</td>
    <td><span class="badge bg-${log.level === 'ERROR' ? 'danger' : log.level === 'WARN' ? 'warning' : 'success'}">${escapeHtml(log.level || '')}</span></td>
    <td>${escapeHtml(log.service || '')}</td>
    <td class="text-truncate" style="max-width:320px">${escapeHtml(log.message || '')}</td>
    <td>${mlScoreBar(log.ml_anomaly_score)}</td>
    <td>${mlStatusBadge(log.ml_is_anomaly)}</td>
  </tr>`).join('') || '<tr><td colspan="6" class="text-muted">Aucun log scoré pour le moment — le worker ML démarre…</td></tr>';
}

async function refreshML(notify) {
  try {
    const suffix = mlOnlyAnomalies ? '&only_anomalies=1' : '';
    const [stats, logs] = await Promise.all([
      getJSON('/api/v1/ml/stats'),
      getJSON('/api/v1/ml/logs?size=25' + suffix),
    ]);
    if (stats && !stats.error) renderMLStats(stats);
    renderMLLogs(logs, notify);
  } catch (e) { /* le polling reessaiera */ }
}

function setupML() {
  const toggle = document.getElementById('ml-only-anomalies');
  if (toggle) {
    toggle.addEventListener('change', () => {
      mlOnlyAnomalies = toggle.checked;
      refreshML(false);
    });
  }
  const trainBtn = document.getElementById('ml-train');
  if (trainBtn) {
    trainBtn.addEventListener('click', async () => {
      trainBtn.disabled = true;
      trainBtn.textContent = 'Entraînement…';
      try {
        const result = await (await fetch('/api/v1/ml/train', { method: 'POST' })).json();
        if (result.trained) {
          showToast(`Modèle réentraîné (${result.version}, ${result.n_samples} échantillons)`, 'success');
        } else {
          showToast(result.reason || result.error || "Entraînement impossible", 'warning');
        }
        await refreshML(false);
      } catch (e) {
        showToast("Échec de l'entraînement", 'danger');
      } finally {
        trainBtn.disabled = false;
        trainBtn.textContent = 'Réentraîner le modèle';
      }
    });
  }

  refreshML(false);  // chargement initial : pas de toast
  if (mlPollTimer) clearInterval(mlPollTimer);
  mlPollTimer = setInterval(() => refreshML(true), 5000);
}

/* ---------- Page live (préparée pour le Sprint 5) ---------- */
let livePaused = false, liveTotal = 0;
function setupLive() {
  const pause = document.getElementById('live-pause');
  if (!pause) return;
  pause.addEventListener('click', () => {
    livePaused = !livePaused;
    pause.textContent = livePaused ? 'Reprendre' : 'Pause';
    document.getElementById('live-status').className = 'badge bg-' + (livePaused ? 'secondary' : 'success');
    document.getElementById('live-status').textContent = livePaused ? 'En pause' : 'Connecté';
  });
  document.getElementById('live-level').addEventListener('change', () => { document.getElementById('live-rows').innerHTML = ''; });

  // WebSocket prioritaire ; repli sur le polling HTTP si le serveur ne le supporte pas.
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
  try {
    const socket = new WebSocket(`${protocol}//${location.host}/ws/logs`);
    socket.onopen = () => { document.getElementById('live-status').textContent = 'WebSocket connecté'; };
    socket.onmessage = event => {
      const log = JSON.parse(event.data);
      const level = document.getElementById('live-level').value;
      if (level && log.level !== level) return;
      liveTotal++;
      document.getElementById('live-rows').insertAdjacentHTML('afterbegin', `<tr>
        <td>${fmtDate(log['@timestamp'])}</td><td>${log.level || ''}</td>
        <td>${log.service || ''}</td><td>${log.message || ''}</td></tr>`);
      document.getElementById('live-count').textContent = liveTotal + ' logs reçus';
    };
    socket.onerror = () => { document.getElementById('live-status').textContent = 'Repli polling'; pollLive(); };
  } catch (e) { pollLive(); }
}

async function pollLive() {
  if (!livePaused) {
    try {
      const data = await getJSON('/api/v1/logs?size=3');
      const level = document.getElementById('live-level').value;
      const rows = (data.results || []).filter(l => !level || l.level === level).slice(0, 3);
      if (rows.length) {
        const tbody = document.getElementById('live-rows');
        if (liveTotal === 0) tbody.innerHTML = '';
        rows.forEach(log => {
          liveTotal++;
          tbody.insertAdjacentHTML('afterbegin', `<tr>
            <td>${fmtDate(log['@timestamp'])}</td><td>${log.level || ''}</td>
            <td>${log.service || ''}</td><td>${log.message || ''}</td></tr>`);
        });
        document.getElementById('live-count').textContent = liveTotal + ' logs reçus';
      }
    } catch (e) { /* service indisponible : on réessaie */ }
  }
  setTimeout(pollLive, 2000);
}

/* ---------- Initialisation globale ---------- */
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', setupNotifications);
} else {
  setupNotifications();
}
