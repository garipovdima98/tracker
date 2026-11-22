// frontend/js/dashboard.js
import { api } from './api.js';
import {
  showToast, showError, showSuccess,
  escapeHtml, hpClass, withButtonLoading
} from './utils.js';

const $ = (id) => document.getElementById(id);

// ═══════════ КАРТОЧКА ГЕРОЯ ═══════════
function renderHero(c) {
  const hpPct = Math.max(0, Math.min(100, (c.current_hp / c.max_hp) * 100));
  const xpPct = Math.max(0, Math.min(100, (c.current_xp / c.xp_to_next_level) * 100));
  const hpc   = hpClass(c.current_hp, c.max_hp);

  $('hero-card').innerHTML = `
    <h2>
      ${escapeHtml(c.hero_name)}
      <span class="lvl">Уровень ${c.hero_level}</span>
    </h2>
    <p class="class-line">
      ${escapeHtml(c.hero_class)} · <span class="gold">🪙 ${c.gold} золота</span>
    </p>

    <div class="bar-label"><span>❤️ Здоровье</span><span>${c.current_hp} / ${c.max_hp}</span></div>
    <div class="bar hp ${hpc}"><span style="width:${hpPct}%"></span></div>

    <div class="bar-label"><span>✨ Опыт</span><span>${c.current_xp} / ${c.xp_to_next_level}</span></div>
    <div class="bar xp"><span style="width:${xpPct}%"></span></div>
  `;
}

// ═══════════ СПИСОК ЗАДАЧ ═══════════
function renderTasks(tasks) {
  const ul = $('task-list');
  if (!tasks.length) {
    ul.innerHTML = `<li class="muted center" style="padding:20px">
      Задач пока нет. Добавь первую выше 👆
    </li>`;
    return;
  }

  ul.innerHTML = tasks.map(t => `
    <li class="task-item ${t.done_today ? 'done' : ''}">
      <div style="flex:1; min-width:0">
        <strong>${escapeHtml(t.title)}</strong>
        <div class="meta">
          <span>+${t.xp_reward} опыта</span>
          <span>+${t.gold_reward} 🪙</span>
          <span>−${t.hp_penalty} HP</span>
          <span>🔥 серия: ${t.streak_days}</span>
        </div>
      </div>
      ${t.done_today
        ? `<span class="done-mark">✓ выполнено</span>`
        : `<button class="btn-primary btn-sm" data-id="${t.id}">Выполнено</button>`}
    </li>
  `).join('');

  ul.querySelectorAll('button[data-id]').forEach(btn =>
    btn.addEventListener('click', () => completeTask(+btn.dataset.id, btn))
  );
}

// ═══════════ ВЫПОЛНЕНИЕ ЗАДАЧИ ═══════════
async function completeTask(taskId, btn) {
  await withButtonLoading(btn, async () => {
    try {
      const r = await api(`/tasks/${taskId}/complete`, { method: 'POST' });

            // Основной тост с наградой
      const rewards = [`+${r.xp_gained} опыта`, `+${r.gold_gained} 🪙`];
      const bonuses = [];
      if (r.equip_bonus_pct) bonuses.push(`экипировка +${r.equip_bonus_pct}%`);
      if (r.class_bonus?.xp)  bonuses.push(`класс +${r.class_bonus.xp}% опыта`);
      if (r.class_bonus?.gold) bonuses.push(`класс +${r.class_bonus.gold}% золота`);

      let text = `${rewards.join(', ')} · серия: ${r.streak} дн.`;
      if (bonuses.length) text += ` · бонусы: ${bonuses.join(', ')}`;

      showToast({
        type: 'success',
        title: `✅ «${r.task_title}»`,
        text,
        duration: 3500,
      });

      // Повышение уровня — отдельный тост
      if (r.leveled_up) {
        setTimeout(() => showToast({
          type: 'reward',
          title: `🎉 Новый уровень: ${r.level}!`,
          text: 'Максимальное здоровье увеличено!',
          duration: 5000,
        }), 350);
        $('hero-card').classList.add('level-up');
        setTimeout(() => $('hero-card').classList.remove('level-up'), 1200);
      }

      // Достижения — по одному тосту
      if (r.achievements?.length) {
        r.achievements.forEach((a, i) => {
          setTimeout(() => showToast({
            type: 'reward',
            title: `🏆 Достижение: ${a.title}`,
            text: a.description || '',
            duration: 6000,
          }), 500 + i * 400);
        });
      }

      await refresh();
    } catch (e) {
      showError(e.message);
    }
  }, '⏳');
}

// ═══════════ ОБНОВЛЕНИЕ ДАННЫХ ═══════════
async function refresh() {
  try {
    const [ch, tasks] = await Promise.all([
      api('/character/me'),
      api('/tasks'),
    ]);
    renderHero(ch);
    renderTasks(tasks);
  } catch (e) {
    location.href = '/index.html';
  }
}

// ═══════════ КНОПКА «СБРОСИТЬ ДЕНЬ» ═══════════
$('reset-day-btn').addEventListener('click', async (e) => {
  if (!confirm('Сбросить день?\n\nВсе ежедневные задачи, не выполненные вчера, получат штраф.\nСерия сбросится. При 0 HP персонаж потеряет уровень.')) {
    return;
  }
  await withButtonLoading(e.target, async () => {
    try {
      const r = await api('/cron/daily-reset', { method: 'POST' });
      let text = `Обработано пропусков: ${r.processed}`;
      if (r.deaths) text += ` · 💀 смертей: ${r.deaths}`;
      showToast({
        type: r.processed ? 'info' : 'success',
        title: '🔄 Сброс выполнен',
        text,
      });
      if (r.new_achievements?.length) {
        r.new_achievements.forEach((a, i) => {
          setTimeout(() => showToast({
            type: 'reward',
            title: `🏆 Достижение: ${a.title}`,
            text: a.description || '',
            duration: 6000,
          }), 400 + i * 400);
        });
      }
      await refresh();
    } catch (err) {
      showError(err.message);
    }
  }, '⏳');
});

// ═══════════ СОЗДАНИЕ ЗАДАЧИ ═══════════
const DIFFICULTY_DEFAULTS = {
  easy:   { xp: 10, gold: 5,  hp: 5  },
  medium: { xp: 25, gold: 15, hp: 10 },
  hard:   { xp: 50, gold: 40, hp: 20 },
};

$('task-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const title = $('task-title').value.trim();
  if (!title) return;

  const difficulty = $('task-difficulty').value;
  const task_type  = $('task-type').value;
  const d = DIFFICULTY_DEFAULTS[difficulty];

  try {
    await api('/tasks', {
      method: 'POST',
      body: {
        title, description: '', task_type, difficulty,
        xp_reward: d.xp, gold_reward: d.gold, hp_penalty: d.hp,
      },
    });
    $('task-title').value = '';
    showSuccess(`«${title}» добавлена`, '➕ Задача создана');
    await refresh();
  } catch (err) {
    showError(err.message);
  }
});

// ═══════════ ВЫХОД ═══════════
$('logout').addEventListener('click', async (e) => {
  e.preventDefault();
  try { await api('/auth/logout', { method: 'POST' }); } catch (_) {}
  location.href = '/index.html';
});

// ═══════════ СТАРТ ═══════════
refresh();