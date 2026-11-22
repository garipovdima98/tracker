// frontend/js/inventory.js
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
  const items = await api('/inventory');
  const ul = $('inv-list');

  if (!items.length) {
    ul.innerHTML = `<li class="muted center" style="padding:20px">
      Пусто. Загляни в <a href="/shop.html">магазин</a> 🛒
    </li>`;
    return;
  }

  ul.innerHTML = items.map(it => {
    const type = normalizeItemType(it.item_type);
    let actionBtn = '';

    if (type === 'equipment') {
      actionBtn = it.equipped
        ? `<button class="btn-sm" data-id="${it.id}" data-act="unequip">Снять</button>`
        : `<button class="btn-primary btn-sm" data-id="${it.id}" data-act="equip">Надеть</button>`;
    } else if (type === 'potion') {
      actionBtn = `<button class="btn-primary btn-sm" data-id="${it.id}" data-act="use">
                     Использовать (×${it.quantity})
                   </button>`;
    }

    return `
      <li class="task-item">
        <div style="display:flex; align-items:center; gap:14px; flex:1; min-width:0">
          <span style="font-size:30px">${itemIcon(it.item_type)}</span>
          <div>
            <strong>
              ${escapeHtml(it.title)}
              ${it.equipped ? '<span class="badge">надето</span>' : ''}
            </strong>
            <div class="meta">${itemDescription(it)}</div>
          </div>
        </div>
        ${actionBtn}
      </li>
    `;
  }).join('');

  ul.querySelectorAll('button[data-act]').forEach(btn => {
    btn.addEventListener('click', () => doAction(+btn.dataset.id, btn.dataset.act, btn));
  });
}

async function doAction(invId, action, btn) {
  await withButtonLoading(btn, async () => {
    try {
      let r;
      if (action === 'equip')   r = await api(`/inventory/${invId}/equip`,   { method: 'POST' });
      if (action === 'unequip') r = await api(`/inventory/${invId}/unequip`, { method: 'POST' });
      if (action === 'use')     r = await api(`/inventory/${invId}/use`,     { method: 'POST' });

      if (action === 'equip')   showSuccess(`«${r.item}» надет`, '⚔️ Экипировано');
      if (action === 'unequip') showSuccess(`«${r.item}» снят`, '⚔️ Снято');
      if (action === 'use' && r?.healed > 0) {
        showSuccess(`Восстановлено ${r.healed} HP (${r.hp}/${r.max_hp})`, `💚 ${r.item}`);
      }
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