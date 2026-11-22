// frontend/js/achievements.js
import { api } from './api.js';
import { escapeHtml } from './utils.js';

const $ = (id) => document.getElementById(id);

function conditionLabel(type, value) {
  const t = (type || "").toLowerCase().replace(/ /g, '').replace(/_/g, '');
  if (t.includes('серия') || t.includes('streak'))             return `Серия ${value} дн.`;
  if (t.includes('уровень') || t.includes('level'))             return `Уровень ${value}`;
  if (t.includes('задач') || t.includes('taskscompleted'))      return `Выполнено ${value} задач`;
  if (t.includes('золот') || t.includes('gold'))                return `${value} 🪙 золота`;
  if (t.includes('hpfull') || t.includes('полноеhp'))           return `Полное здоровье`;
  if (t.includes('itemsbought') || t.includes('куплено'))       return `Куплено ${value} предметов`;
  if (t.includes('taskscreated') || t.includes('создано'))      return `Создано ${value} задач`;
  if (t.includes('daysregistered') || t.includes('днейсрегистрации')) return `${value} дней с регистрации`;
  return `${type} ≥ ${value}`;
}

async function render() {
  const ach = await api('/achievements');
  const unlocked = ach.filter(a => a.unlocked).length;
  $('ach-progress').textContent = `Получено: ${unlocked} из ${ach.length}`;

  const grid = $('ach-grid');
  if (!ach.length) {
    grid.innerHTML = `<p class="muted center">Достижений пока нет.</p>`;
    return;
  }

  grid.innerHTML = ach.map(a => `
    <div class="ach-card ${a.unlocked ? 'unlocked' : 'locked'}">
      <div class="icon">${a.unlocked ? '🏆' : '🔒'}</div>
      <h3>${escapeHtml(a.title)}</h3>
      <p class="desc">${escapeHtml(a.description || '')}</p>
      <p class="cond">${conditionLabel(a.condition_type, a.condition_value)}</p>
    </div>
  `).join('');
}

$('logout').addEventListener('click', async (e) => {
  e.preventDefault();
  try { await api('/auth/logout', { method: 'POST' }); } catch (_) {}
  location.href = '/index.html';
});

render();