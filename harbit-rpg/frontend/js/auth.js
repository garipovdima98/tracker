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

function showError(msg) { errBox.textContent = msg; errBox.classList.add('show'); }
function hideError()    { errBox.classList.remove('show'); }

switchBtn.addEventListener('click', () => setMode(mode === 'login' ? 'register' : 'login'));

loginForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideError();
  try {
    await api('/auth/login', { method: 'POST', body: Object.fromEntries(new FormData(loginForm)) });
    location.href = '/dashboard.html';
  } catch (err) { showError(err.message); }
});

regForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideError();
  try {
    await api('/auth/register', { method: 'POST', body: Object.fromEntries(new FormData(regForm)) });
    location.href = '/dashboard.html';
  } catch (err) { showError(err.message); }
});

(async () => {
  try { await api('/auth/me'); location.href = '/dashboard.html'; }
  catch (_) { /* не авторизован */ }
})();