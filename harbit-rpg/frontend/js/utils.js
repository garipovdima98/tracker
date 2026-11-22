// frontend/js/utils.js

// ═══════════ ТОСТЫ ═══════════
export function showToast({ type = 'info', title, text, duration = 3500 } = {}) {
  const root = document.getElementById('toast-root');
  if (!root) { console.warn('Нет #toast-root'); return; }

  const icons = {
    success: '✅',
    error:   '⚠️',
    info:    '💬',
    reward:  '🏆',
  };

  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.innerHTML = `
    <div class="toast-icon">${icons[type] || '💬'}</div>
    <div class="toast-body">
      ${title ? `<div class="toast-title">${escapeHtml(title)}</div>` : ''}
      ${text  ? `<div class="toast-text">${escapeHtml(text)}</div>`  : ''}
    </div>
  `;
  root.appendChild(el);

  setTimeout(() => {
    el.classList.add('out');
    setTimeout(() => el.remove(), 320);
  }, duration);
}

export function showError(msg) { showToast({ type: 'error', title: 'Ошибка', text: msg }); }
export function showSuccess(msg, title = 'Готово') { showToast({ type: 'success', title, text: msg }); }
export function showInfo(msg, title = '') { showToast({ type: 'info', title, text: msg }); }

// ═══════════ БЕЗОПАСНЫЙ HTML ═══════════
export function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, ch => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  }[ch]));
}

// ═══════════ НОРМАЛИЗАЦИЯ ТИПОВ ═══════════
export function normalizeItemType(t) {
  if (!t) return '';
  const s = String(t).trim().toLowerCase();
  if (['equipment', 'экипировка', 'оружие', 'доспех', 'доспехи', 'equip'].includes(s)) return 'equipment';
  if (['potion', 'зелье', 'эликсир'].includes(s)) return 'potion';
  return s;
}

export function itemIcon(type) {
  return normalizeItemType(type) === 'potion' ? '🧪' : '🗡️';
}

// ═══════════ HP-ЦВЕТ ═══════════
export function hpClass(current, max) {
  const pct = max ? current / max : 0;
  if (pct <= 0.3) return 'low';
  if (pct <= 0.6) return 'mid';
  return '';
}

// ═══════════ БЛОКИРОВКА КНОПКИ ═══════════
export async function withButtonLoading(btn, asyncFn, loadingText = '...') {
  if (!btn) return asyncFn();
  const orig = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = loadingText;
  try {
    return await asyncFn();
  } finally {
    btn.disabled = false;
    btn.innerHTML = orig;
  }
}