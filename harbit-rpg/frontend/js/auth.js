// frontend/js/auth.js
import { api } from './api.js';

const $ = (id) => document.getElementById(id);

const loginForm = $('login-form');
const regForm   = $('register-form');
const errBox    = $('error');
const subtitle  = $('subtitle');
const switchBtn = $('switch-btn');
const switchTxt = $('switch-text');

let mode = 'login';

function setMode(m) {
  mode = m;
  const isLogin = m === 'login';
  loginForm.style.display = isLogin ? 'block' : 'none';
  regForm.style.display   = isLogin ? 'none'  : 'block';
  subtitle.textContent = isLogin
    ? 'Войдите, чтобы продолжить приключение'
    : 'Создайте героя и начните путь';
  switchTxt.textContent = isLogin ? 'Нет аккаунта?' : 'Уже есть аккаунт?';
  switchBtn.textContent = isLogin ? 'Зарегистрироваться' : 'Войти';
  hideError();
}

function showInlineError(msg) {
  errBox.textContent = msg;
  errBox.classList.add('show');
}
function hideError() { errBox.classList.remove('show'); }

switchBtn.addEventListener('click', () => setMode(mode === 'login' ? 'register' : 'login'));

loginForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideError();
  try {
    await api('/auth/login', { method: 'POST', body: Object.fromEntries(new FormData(loginForm)) });
    location.href = '/dashboard.html';
  } catch (err) {
    showInlineError(err.message);
  }
});

regForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideError();
  try {
    await api('/auth/register', { method: 'POST', body: Object.fromEntries(new FormData(regForm)) });
    location.href = '/dashboard.html';
  } catch (err) {
    showInlineError(err.message);
  }
});

// ЛОГИКА БОНУСОВ КЛАССА
const classSelect = document.getElementById('reg-class');
if (classSelect) {
  const classHint = document.getElementById('class-hint');
  const classDesc = {
    warrior: 'Бонус: +20% к максимальному здоровью (HP).',
    mage: 'Бонус: +20% к получаемому опыту (XP).',
    rogue: 'Бонус: +20% к получаемому золоту.'
  };

  const updateHint = () => {
    if (classHint) classHint.textContent = classDesc[classSelect.value] || '';
  };

  classSelect.addEventListener('change', updateHint);
  updateHint();
}

// Автовход
(async () => {
  try { await api('/auth/me'); location.href = '/dashboard.html'; }
  catch (_) {}
})();