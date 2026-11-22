// frontend/js/shop.js
import { api } from './api.js';
import {
  showToast, showError, showSuccess,
  escapeHtml, normalizeItemType, itemIcon, withButtonLoading
} from './utils.js';

const $ = (id) => document.getElementById(id);

function itemDescription(it) {
  const parts = [];
  if (it.xp_bonus) parts.push(`+${it.xp_bonus}% к опыту`);
  if (it.hp_heal)  parts.push(`+${it.hp_heal} HP`);
  return parts.join(' · ') || '—';
}

async function render() {
  const [ch, items] = await Promise.all([
    api('/character/me'),
    api('/shop/items'),
  ]);
  $('gold-balance').textContent = `🪙 ${ch.gold}`;

  const grid = $('shop-grid');
  if (!items.length) {
    grid.innerHTML = `<p class="muted center">Предметов пока нет.</p>`;
    return;
  }

  grid.innerHTML = items.map(it => `
    <div class="item-card">
      <div class="icon">${itemIcon(it.item_type)}</div>
      <h3>${escapeHtml(it.title)}</h3>
      <p class="desc">${itemDescription(it)}</p>
      <div class="price-row">
        <span class="price">🪙 ${it.price}</span>
        <button class="btn-primary btn-sm" data-id="${it.id}">Купить</button>
      </div>
    </div>
  `).join('');

  grid.querySelectorAll('button[data-id]').forEach(btn => {
    btn.addEventListener('click', () => buyItem(+btn.dataset.id, btn));
  });
}

async function buyItem(itemId, btn) {
  await withButtonLoading(btn, async () => {
    try {
      const r = await api(`/shop/buy/${itemId}`, { method: 'POST' });
      let text = `Осталось золота: ${r.gold_left}`;
      if (r.healed > 0) text = `Восстановлено ${r.healed} HP · ` + text;
      showSuccess(text, `✅ Куплено: ${r.item}`);
      await render();
    } catch (e) {
      showError(e.message);
    }
  }, '⏳');
}

$('logout').addEventListener('click', async (e) => {
  e.preventDefault();
  try { await api('/auth/logout', { method: 'POST' }); } catch (_) {}
  location.href = '/index.html';
});

render();