/**
 * Blissful Abodes - Shared UI, Auth Navbar Sync, Formatting & Toast Helpers
 */
(function (window) {
  function formatCurrency(amount) {
    const num = Number(amount) || 0;
    return '₹' + num.toLocaleString('en-IN', { maximumFractionDigits: 0 });
  }

  function formatDate(iso) {
    if (!iso) return '—';
    const parts = String(iso).split('T')[0].split('-');
    if (parts.length !== 3) return iso;
    const d = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function todayISO(offsetDays = 0) {
    const d = new Date();
    d.setDate(d.getDate() + offsetDays);
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
  }

  function showToast(message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(8px)';
      toast.style.transition = 'all 0.25s ease';
      setTimeout(() => toast.remove(), 260);
    }, 3600);
  }

  function renderNavActions() {
    const actionsEl = document.getElementById('nav-actions');
    if (!actionsEl) return;

    const user = window.API.getStoredUser();
    const token = window.API.getToken();

    if (user && token) {
      const initials = (user.name || 'G')
        .split(' ')
        .map((p) => p[0])
        .slice(0, 2)
        .join('')
        .toUpperCase();

      actionsEl.innerHTML = `
        <a href="dashboard.html" class="user-pill" title="Open Dashboard">
          <span class="user-avatar">${escapeHtml(initials)}</span>
          <span class="user-name">${escapeHtml(user.name.split(' ')[0])}</span>
        </a>
        <button type="button" class="btn btn-outline btn-sm" id="nav-logout-btn">Sign Out</button>
      `;

      const logoutBtn = document.getElementById('nav-logout-btn');
      if (logoutBtn) {
        logoutBtn.addEventListener('click', async () => {
          try {
            await window.API.logout();
          } catch {
            // ignore network error during logout
          }
          window.API.clearSession();
          showToast('Signed out successfully.', 'success');
          setTimeout(() => {
            window.location.href = 'index.html';
          }, 400);
        });
      }
    } else {
      actionsEl.innerHTML = `
        <a href="login.html" class="btn btn-outline btn-sm">Sign In</a>
        <a href="login.html?tab=register" class="btn btn-primary btn-sm">Join Now</a>
      `;
    }
  }

  function initNavbar() {
    const navbar = document.querySelector('.navbar');
    if (navbar) {
      window.addEventListener('scroll', () => {
        navbar.classList.toggle('scrolled', window.scrollY > 12);
      });
    }

    const toggleBtn = document.getElementById('mobile-toggle');
    const navLinks = document.getElementById('nav-links');
    if (toggleBtn && navLinks) {
      toggleBtn.addEventListener('click', () => {
        const isOpen = navLinks.classList.toggle('open');
        toggleBtn.setAttribute('aria-expanded', String(isOpen));
      });
    }

    renderNavActions();
  }

  async function verifySessionIfPresent() {
    if (!window.API.getToken()) return null;
    try {
      const data = await window.API.me();
      if (data.user) {
        window.API.setSession(window.API.getToken(), data.user);
        renderNavActions();
        return data.user;
      }
    } catch (err) {
      if (err.status === 401) {
        window.API.clearSession();
        renderNavActions();
      }
    }
    return null;
  }

  function roomCardHTML(room) {
    const imgSrc = room.image_url.startsWith('/') ? room.image_url.slice(1) : room.image_url;
    const availTag =
      room.available_for_dates === false
        ? '<span class="status-badge status-cancelled" style="margin-bottom:8px;">Booked for selected dates</span>'
        : '';

    return `
      <article class="room-card">
        <div class="room-media">
          <a href="room-detail.html?id=${encodeURIComponent(room.id)}">
            <img src="${escapeHtml(imgSrc)}" alt="${escapeHtml(room.title)}" loading="lazy" />
          </a>
          <span class="room-badge">${escapeHtml(room.room_type)}</span>
          <span class="room-rating-badge">★ ${Number(room.rating || 4.8).toFixed(1)}</span>
        </div>
        <div class="room-body">
          <div class="room-location">${escapeHtml(room.city)}, ${escapeHtml(room.state)}</div>
          <h3 class="room-title">
            <a href="room-detail.html?id=${encodeURIComponent(room.id)}">${escapeHtml(room.title)}</a>
          </h3>
          ${availTag}
          <p class="room-desc">${escapeHtml(room.short_description)}</p>
          <div class="room-meta">
            <span>Up to ${room.max_guests} guests</span>
            <span>·</span>
            <span>${room.bedrooms} bed${room.bedrooms > 1 ? 's' : ''}</span>
            <span>·</span>
            <span>${room.size_sqft} sq ft</span>
          </div>
          <div class="room-footer">
            <div class="room-price">${formatCurrency(room.price_per_night)} <span>/ night</span></div>
            <a href="room-detail.html?id=${encodeURIComponent(room.id)}" class="btn btn-primary btn-sm">View Suite</a>
          </div>
        </div>
      </article>
    `;
  }

  document.addEventListener('DOMContentLoaded', () => {
    initNavbar();
    verifySessionIfPresent();
  });

  window.UI = {
    formatCurrency,
    formatDate,
    escapeHtml,
    todayISO,
    showToast,
    renderNavActions,
    roomCardHTML,
  };
})(window);
