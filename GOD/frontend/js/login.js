/**
 * Blissful Abodes - Login & Registration Page Logic
 */
document.addEventListener('DOMContentLoaded', () => {
  const { escapeHtml, showToast } = window.UI;
  const params = new URLSearchParams(window.location.search);
  const nextUrl = params.get('next') || 'dashboard.html';

  const tabLogin = document.getElementById('tab-login');
  const tabRegister = document.getElementById('tab-register');
  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const alertEl = document.getElementById('auth-alert');

  function setAlert(message, type = 'error') {
    alertEl.innerHTML = message
      ? `<div class="alert alert-${type}">${escapeHtml(message)}</div>`
      : '';
  }

  function switchTab(mode) {
    setAlert('');
    const isReg = mode === 'register';
    tabLogin.classList.toggle('active', !isReg);
    tabLogin.setAttribute('aria-selected', String(!isReg));
    tabRegister.classList.toggle('active', isReg);
    tabRegister.setAttribute('aria-selected', String(isReg));
    loginForm.style.display = isReg ? 'none' : 'flex';
    registerForm.style.display = isReg ? 'flex' : 'none';
  }

  tabLogin.addEventListener('click', () => switchTab('login'));
  tabRegister.addEventListener('click', () => switchTab('register'));

  if (params.get('tab') === 'register') {
    switchTab('register');
  }

  // If already logged in, send straight to dashboard
  if (window.API.getToken() && window.API.getStoredUser()) {
    window.location.href = nextUrl;
    return;
  }

  // Quick Demo Fill buttons
  document.getElementById('fill-guest-btn').addEventListener('click', () => {
    switchTab('login');
    document.getElementById('login-email').value = 'guest@blissfulabodes.com';
    document.getElementById('login-password').value = 'Guest@123';
  });

  document.getElementById('fill-admin-btn').addEventListener('click', () => {
    switchTab('login');
    document.getElementById('login-email').value = 'admin@blissfulabodes.com';
    document.getElementById('login-password').value = 'Admin@123';
  });

  // Login submit
  loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    setAlert('');
    const btn = document.getElementById('login-submit-btn');
    btn.disabled = true;
    btn.textContent = 'Signing in...';

    try {
      const res = await window.API.login({
        email: document.getElementById('login-email').value.trim(),
        password: document.getElementById('login-password').value,
      });
      window.API.setSession(res.token, res.user);
      showToast(res.message, 'success');
      setTimeout(() => {
        window.location.href = nextUrl;
      }, 450);
    } catch (err) {
      setAlert(err.message, 'error');
      btn.disabled = false;
      btn.textContent = 'Sign In';
    }
  });

  // Registration submit
  registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    setAlert('');
    const btn = document.getElementById('register-submit-btn');
    btn.disabled = true;
    btn.textContent = 'Creating account...';

    try {
      const res = await window.API.register({
        name: document.getElementById('reg-name').value.trim(),
        email: document.getElementById('reg-email').value.trim(),
        phone: document.getElementById('reg-phone').value.trim(),
        password: document.getElementById('reg-password').value,
      });
      window.API.setSession(res.token, res.user);
      showToast(res.message, 'success');
      setTimeout(() => {
        window.location.href = nextUrl;
      }, 450);
    } catch (err) {
      setAlert(err.message, 'error');
      btn.disabled = false;
      btn.textContent = 'Create Account';
    }
  });
});
