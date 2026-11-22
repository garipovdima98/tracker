// frontend/js/character.js
import { api } from './api.js';
import { escapeHtml, hpClass, showSuccess, showError, withButtonLoading } from './utils.js';

const $ = (id) => document.getElementById(id);

function classIcon(cls) {
  const c = String(cls || '').toLowerCase();
  if (c.includes('warrior') || c.includes('воин')) return '⚔️';
  if (c.includes('mage') || c.includes('маг'))     return '🔮';
  if (c.includes('rogue') || c.includes('разбойник')) return '🗡️';
  return '🛡️';
}

function classLabel(cls) {
  const c = String(cls || '').toLowerCase();
  if (c.includes('warrior') || c.includes('воин')) return 'Воин';
  if (c.includes('mage') || c.includes('маг'))     return 'Маг';
  if (c.includes('rogue') || c.includes('разбойник')) return 'Разбойник';
  return cls || 'Странник';
}

function classBonusLabel(cls) {
  const c = String(cls || '').toLowerCase();
  if (c.includes('warrior') || c.includes('воин')) return '+20% к HP';
  if (c.includes('mage') || c.includes('маг'))     return '+20% к опыту';
  if (c.includes('rogue') || c.includes('разбойник')) return '+20% к золоту';
  return '';
}

function renderChart(days) {
  if (!days.length) return '';
  const maxCount = Math.max(1, ...days.map(d => d.count));
  const W = 100, H = 100, gap = 10;
  const totalW = days.length * W + (days.length - 1) * gap;
  const totalH = H + 30;

  const bars = days.map((d, i) => {
    const h = (d.count / maxCount) * H;
    const x = i * (W + gap);
    const y = H - h;
    const color = d.count > 0 ? 'url(#barGradient)' : 'rgba(255,255,255,0.05)';
    const rectH = Math.max(h, 2);
    return `
      <g>
        <rect x="${x}" y="0" width="${W}" height="${H}" fill="rgba(255,255,255,0.02)" rx="4" />
        <rect x="${x}" y="${H - rectH}" width="${W}" height="${rectH}" rx="4" fill="${color}" />
        <text x="${x + W/2}" y="${H + 20}" text-anchor="middle" font-size="12" fill="#8a90a2">${d.label}</text>
        ${d.count > 0 ? `<text x="${x + W/2}" y="${y - 6}" text-anchor="middle" font-size="12" fill="#e6e8ee" font-weight="600">${d.count}</text>` : ''}
      </g>
    `;
  }).join('');

  return `
    <div style="width:100%; overflow:hidden; padding-top:10px;">
      <svg viewBox="0 0 ${totalW} ${totalH}" width="100%" height="auto" preserveAspectRatio="none" style="display:block;">
        <defs>
          <linearGradient id="barGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#7c5cff"/>
            <stop offset="100%" stop-color="#3b82f6"/>
          </linearGradient>
        </defs>
        <line x1="0" y1="${H}" x2="${totalW}" y2="${H}" stroke="#262b3a" stroke-width="2"/>
        ${bars}
      </svg>
    </div>
  `;
}

function renderHero(c, stats) {
  const hpPct = Math.max(0, Math.min(100, (c.current_hp / c.max_hp) * 100));
  const xpPct = Math.max(0, Math.min(100, (c.current_xp / c.xp_to_next_level) * 100));
  const hpc   = hpClass(c.current_hp, c.max_hp);

  $('char-root').innerHTML = `
    <div class="grid" style="grid-template-columns: 1fr">
      <section class="card hero-card">
        <div style="display:flex; align-items:center; gap:16px; margin-bottom:16px">
          <div style="font-size:56px">${classIcon(c.hero_class)}</div>
          <div>
            <h2 style="margin:0 0 4px">${escapeHtml(c.hero_name)}</h2>
            <p class="muted" style="margin:0">
              ${classLabel(c.hero_class)} · Уровень ${c.hero_level}
              ${classBonusLabel(c.hero_class) ? ` · <span style="color:var(--accent-2)">${classBonusLabel(c.hero_class)}</span>` : ''}
            </p>
          </div>
        </div>

        <div class="bar-label"><span>❤️ Здоровье</span><span>${c.current_hp} / ${c.max_hp}</span></div>
        <div class="bar hp ${hpc}"><span style="width:${hpPct}%"></span></div>

        <div class="bar-label"><span>✨ Опыт</span><span>${c.current_xp} / ${c.xp_to_next_level}</span></div>
        <div class="bar xp"><span style="width:${xpPct}%"></span></div>
      </section>

      <section class="card">
        <h2 class="mt-0">📊 Статистика</h2>
        <div style="display:grid; grid-template-columns:repeat(auto-fill,minmax(160px,1fr)); gap:16px; margin-top:12px">
          <div>
            <div class="muted" style="font-size:12px">Всего выполнено</div>
            <div style="font-size:22px; font-weight:600; color:var(--accent-2)">${stats.total_completed}</div>
          </div>
          <div>
            <div class="muted" style="font-size:12px">Пропущено</div>
            <div style="font-size:22px; font-weight:600; color:var(--danger)">${stats.total_missed}</div>
          </div>
          <div>
            <div class="muted" style="font-size:12px">Макс. серия</div>
            <div style="font-size:22px; font-weight:600">🔥 ${stats.max_streak} дн.</div>
          </div>
          <div>
            <div class="muted" style="font-size:12px">Золото</div>
            <div style="font-size:22px; font-weight:600" class="gold">🪙 ${c.gold}</div>
          </div>
        </div>
      </section>

      <section class="card">
        <h2 class="mt-0">📈 Активность за 14 дней</h2>
        <p class="muted" style="margin:0 0 12px; font-size:13px">Количество выполненных задач по дням</p>
        ${renderChart(stats.days)}
      </section>

      <section class="card">
        <h2 class="mt-0">⚙️ Настройки профиля</h2>
        <div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:24px; margin-top:16px">
          <form id="form-name" style="display:flex; flex-direction:column; gap:12px">
            <h3 style="margin:0; font-size:14px; color:var(--muted)">Сменить имя героя</h3>
            <div class="field" style="margin:0">
              <input id="new-hero-name" value="${escapeHtml(c.hero_name)}" required maxlength="50">
            </div>
            <button type="submit" class="btn-primary">Сохранить имя</button>
          </form>

          <form id="form-pass" style="display:flex; flex-direction:column; gap:12px">
            <h3 style="margin:0; font-size:14px; color:var(--muted)">Сменить пароль</h3>
            <div class="field" style="margin:0">
              <input id="old-pass" type="password" placeholder="Старый пароль" required>
            </div>
            <div class="field" style="margin:0">
              <input id="new-pass" type="password" placeholder="Новый пароль (мин. 6)" required minlength="6">
            </div>
            <button type="submit" class="btn-primary" style="background:var(--accent-2); color:#000">Сменить пароль</button>
          </form>
        </div>
      </section>
    </div>
  `;

  $('form-name').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    await withButtonLoading(btn, async () => {
      try {
        await api('/auth/profile', { method: 'PUT', body: { hero_name: $('new-hero-name').value } });
        showSuccess('Имя героя обновлено');
        init();
      } catch (err) { showError(err.message); }
    });
  });

  $('form-pass').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    await withButtonLoading(btn, async () => {
      try {
        await api('/auth/password', {
          method: 'PUT',
          body: { old_password: $('old-pass').value, new_password: $('new-pass').value }
        });
        showSuccess('Пароль успешно изменен');
        e.target.reset();
      } catch (err) { showError(err.message); }
    });
  });
}

async function init() {
  try {
    const [ch, stats] = await Promise.all([
      api('/character/me'),
      api('/character/stats'),
    ]);
    renderHero(ch, stats);
  } catch (e) {
    location.href = '/index.html';
  }
}

$('logout').addEventListener('click', async (e) => {
  e.preventDefault();
  try { await api('/auth/logout', { method: 'POST' }); } catch (_) {}
  location.href = '/index.html';
});

init();