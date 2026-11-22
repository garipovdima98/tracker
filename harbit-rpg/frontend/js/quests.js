    // frontend/js/quests.js
import { api } from './api.js';
import {
  showError, showSuccess, escapeHtml, withButtonLoading
} from './utils.js';

const $ = (id) => document.getElementById(id);

function renderQuests(quests) {
  const grid = $('quests-list');
  if (!quests.length) {
    grid.innerHTML = `<p class="muted center">Квестов пока нет.</p>`;
    return;
  }

  grid.innerHTML = quests.map(q => {
    const pct = Math.round((q.progress / q.target) * 100);
    const isDone = q.completed;
    const isClaimed = q.is_claimed; // Пока всегда false

    let btnHtml = '';
    if (isClaimed) {
      btnHtml = `<button class="btn-sm" disabled style="width:100%">✅ Получено</button>`;
    } else if (isDone) {
      btnHtml = `<button class="btn-primary btn-sm claim-btn" data-id="${q.id}" style="width:100%">🎁 Забрать награду</button>`;
    } else {
      btnHtml = `<button class="btn-sm" disabled style="width:100%">${q.progress} / ${q.target}</button>`;
    }

    return `
      <div class="item-card ${isDone ? 'unlocked' : ''}" style="border-color:${isDone ? 'var(--accent-2)' : ''}">
        <div class="icon" style="font-size:32px">${q.type === 'daily' ? '☀️' : '📅'}</div>
        <h3>${escapeHtml(q.title)}</h3>
        <p class="desc">${escapeHtml(q.desc)}</p>
        
        <div style="margin: 10px 0">
          <div style="background: rgba(255,255,255,0.1); border-radius: 4px; height: 8px; overflow: hidden;">
            <div style="background: var(--accent); height: 100%; width: ${pct}%"></div>
          </div>
          <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--text-muted); margin-top:4px;">
            <span>Прогресс</span>
            <span>${q.progress} / ${q.target}</span>
          </div>
        </div>

        <div style="font-size:12px; color:var(--gold); margin-bottom:12px; text-align:center;">
          🪙 +${q.reward_gold} золота · ✨ +${q.reward_xp} опыта
        </div>

        <div class="price-row">
          ${btnHtml}
        </div>
      </div>
    `;
  }).join('');

  grid.querySelectorAll('.claim-btn').forEach(btn => {
    btn.addEventListener('click', () => claimQuest(btn.dataset.id, btn));
  });
}

async function claimQuest(questId, btn) {
  await withButtonLoading(btn, async () => {
    try {
      const r = await api(`/quests/${questId}/claim`, { method: 'POST' });
      showSuccess(`Награда за «${r.quest}» начислена!`, '🎉 Квест выполнен');
      
      // После получения перезагружаем (если бы была БД — обновилось бы, 
      // а так мы просто перезагрузим список, чтобы кнопка сбросилась)
      await loadQuests();
    } catch (e) {
      showError(e.message);
    }
  }, '⏳');
}

async function loadQuests() {
  try {
    const quests = await api('/quests');
    renderQuests(quests);
  } catch (e) {
    location.href = '/index.html';
  }
}

$('logout').addEventListener('click', async (e) => {
  e.preventDefault();
  try { await api('/auth/logout', { method: 'POST' }); } catch (_) {}
  location.href = '/index.html';
});

loadQuests();