/**
 * Blissful Abodes - Guest & Admin Dashboard (Full CRUD)
 * Supports:
 * - Guest: stats, view/search/filter/edit/cancel/delete own bookings, update profile
 * - Admin: global stats, all bookings CRUD + status control, rooms CRUD, view inquiries
 */
document.addEventListener('DOMContentLoaded', () => {
  const { escapeHtml, formatCurrency, formatDate, showToast } = window.UI;

  if (!window.API.getToken()) {
    window.location.href = 'login.html?next=dashboard.html';
    return;
  }

  let currentUser = window.API.getStoredUser();
  let isAdmin = currentUser?.role === 'admin';
  let bookingsCache = [];
  let roomsCache = [];

  // Modal helpers
  function openModal(id) {
    document.getElementById(id).classList.add('open');
  }
  function closeModal(id) {
    document.getElementById(id).classList.remove('open');
  }
  document.querySelectorAll('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => closeModal(btn.dataset.closeModal));
  });
  document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.classList.remove('open');
    });
  });

  // Tab switching
  const tabBtns = document.querySelectorAll('.tab-btn');
  const panels = {
    bookings: document.getElementById('panel-bookings'),
    rooms: document.getElementById('panel-rooms'),
    inquiries: document.getElementById('panel-inquiries'),
    profile: document.getElementById('panel-profile'),
  };

  tabBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.tab;
      tabBtns.forEach((b) => b.classList.toggle('active', b === btn));
      Object.entries(panels).forEach(([k, el]) => {
        if (el) el.style.display = k === target ? 'block' : 'none';
      });
      if (target === 'rooms' && isAdmin) loadAdminRooms();
      if (target === 'inquiries' && isAdmin) loadInquiries();
    });
  });

  async function initDashboard() {
    try {
      const meRes = await window.API.me();
      currentUser = meRes.user;
      window.API.setSession(window.API.getToken(), currentUser);
      isAdmin = currentUser.role === 'admin';
    } catch {
      window.API.clearSession();
      window.location.href = 'login.html?next=dashboard.html';
      return;
    }

    document.getElementById('dash-role-eyebrow').textContent = isAdmin ? 'Hospitality Admin Console' : 'Guest Portal';
    document.getElementById('dash-greeting').textContent = `Welcome, ${currentUser.name}`;
    document.getElementById('dash-subtitle').textContent = isAdmin
      ? 'Oversee reservations, manage suites & villas, and review concierge notes.'
      : 'View upcoming stays, modify reservation dates, or manage your profile.';
    document.getElementById('bookings-heading').textContent = isAdmin ? 'All Guest Reservations' : 'Your Reservations';

    if (isAdmin) {
      document.getElementById('tab-rooms-btn').style.display = 'inline-flex';
      document.getElementById('tab-inquiries-btn').style.display = 'inline-flex';
      document.getElementById('eb-status-group').style.display = 'flex';
    }

    // Populate profile form
    document.getElementById('prof-name').value = currentUser.name || '';
    document.getElementById('prof-email').value = currentUser.email || '';
    document.getElementById('prof-phone').value = currentUser.phone || '';

    await Promise.all([loadStats(), loadBookings()]);
  }

  async function loadStats() {
    const grid = document.getElementById('stats-grid');
    const storageBadge = document.getElementById('storage-badge');
    try {
      const data = await window.API.getDashboardStats();
      const s = data.stats;

      if (data.storage_mode === 'mongodb') {
        storageBadge.textContent = '● MongoDB Connected';
        storageBadge.className = 'storage-badge';
      } else {
        storageBadge.textContent = '● Preview Mode (In-Memory)';
        storageBadge.className = 'storage-badge preview';
        storageBadge.title = 'Start MongoDB locally or set MONGO_URI in .env for persistent storage.';
      }

      if (data.role === 'admin') {
        grid.innerHTML = `
          <div class="stat-card">
            <div class="stat-label">Confirmed Revenue</div>
            <div class="stat-value">${formatCurrency(s.confirmed_revenue)}</div>
            <div class="stat-sub">${s.total_bookings} total reservations</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Active Abodes</div>
            <div class="stat-value">${s.available_rooms} / ${s.total_rooms}</div>
            <div class="stat-sub">Available across portfolio</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Pending Approvals</div>
            <div class="stat-value">${s.pending_bookings}</div>
            <div class="stat-sub">${s.upcoming_bookings} upcoming stays</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Registered Guests</div>
            <div class="stat-value">${s.total_guests}</div>
            <div class="stat-sub">${s.total_inquiries} concierge inquiries</div>
          </div>
        `;
      } else {
        grid.innerHTML = `
          <div class="stat-card">
            <div class="stat-label">Total Bookings</div>
            <div class="stat-value">${s.total_bookings}</div>
            <div class="stat-sub">${s.completed_stays} completed stays</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Upcoming Stays</div>
            <div class="stat-value">${s.upcoming_stays}</div>
            <div class="stat-sub">${data.next_stay ? escapeHtml(data.next_stay.room_city) : 'Plan your next trip'}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Total Invested</div>
            <div class="stat-value">${formatCurrency(s.total_spent)}</div>
            <div class="stat-sub">Including 12% GST</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Cancelled</div>
            <div class="stat-value">${s.cancelled_stays}</div>
            <div class="stat-sub">Flexible modifications</div>
          </div>
        `;
      }
    } catch (err) {
      grid.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
    }
  }

  async function loadBookings() {
    const tbody = document.getElementById('bookings-table-body');
    const search = document.getElementById('booking-search').value.trim();
    const status = document.getElementById('booking-status-filter').value;

    try {
      const data = await window.API.getBookings({ search, status });
      bookingsCache = data.bookings || [];

      if (!bookingsCache.length) {
        tbody.innerHTML = `
          <tr>
            <td colspan="6" style="text-align:center; padding:36px; color:var(--text-muted);">
              No reservations found. <a href="rooms.html" style="color:var(--brand-primary); font-weight:600; text-decoration:underline;">Explore stays</a>
            </td>
          </tr>
        `;
        return;
      }

      tbody.innerHTML = bookingsCache
        .map((b) => {
          const thumb = b.room_image.startsWith('/') ? b.room_image.slice(1) : b.room_image;
          const canModify = isAdmin || (b.status !== 'cancelled' && b.status !== 'completed');
          const canCancel = b.status !== 'cancelled' && b.status !== 'completed';
          return `
            <tr>
              <td>
                <div class="table-room-cell">
                  <img src="${escapeHtml(thumb)}" alt="" class="table-thumb" />
                  <div>
                    <div style="font-weight:700; color:var(--brand-primary); font-size:0.82rem;">${escapeHtml(b.booking_ref)}</div>
                    <div style="font-weight:600;">${escapeHtml(b.room_title)}</div>
                    <div style="font-size:0.8rem; color:var(--text-muted);">${escapeHtml(b.room_city)}</div>
                  </div>
                </div>
              </td>
              <td>
                <div style="font-weight:600;">${escapeHtml(b.guest_name)}</div>
                <div style="font-size:0.8rem; color:var(--text-muted);">${b.guests} guest${b.guests > 1 ? 's' : ''}</div>
              </td>
              <td>
                <div>${formatDate(b.check_in)} →</div>
                <div>${formatDate(b.check_out)}</div>
                <div style="font-size:0.78rem; color:var(--text-muted);">${b.nights} night${b.nights > 1 ? 's' : ''}</div>
              </td>
              <td style="font-weight:700; color:var(--brand-primary);">${formatCurrency(b.total_price)}</td>
              <td><span class="status-badge status-${escapeHtml(b.status)}">${escapeHtml(b.status.replace('_', ' '))}</span></td>
              <td>
                <div class="action-group">
                  ${canModify ? `<button type="button" class="btn btn-outline btn-sm" data-edit-booking="${escapeHtml(b.id)}">Edit</button>` : ''}
                  ${canCancel ? `<button type="button" class="btn btn-danger btn-sm" data-cancel-booking="${escapeHtml(b.id)}">Cancel</button>` : ''}
                  <button type="button" class="btn btn-outline btn-sm" data-delete-booking="${escapeHtml(b.id)}" title="Delete record">Delete</button>
                </div>
              </td>
            </tr>
          `;
        })
        .join('');

      tbody.querySelectorAll('[data-edit-booking]').forEach((btn) => {
        btn.addEventListener('click', () => openEditBookingModal(btn.dataset.editBooking));
      });
      tbody.querySelectorAll('[data-cancel-booking]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          if (!confirm('Are you sure you want to cancel this reservation?')) return;
          try {
            const res = await window.API.cancelBooking(btn.dataset.cancelBooking);
            showToast(res.message, 'success');
            await Promise.all([loadStats(), loadBookings()]);
          } catch (err) {
            showToast(err.message, 'error');
          }
        });
      });
      tbody.querySelectorAll('[data-delete-booking]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          if (!confirm('Permanently delete this booking record from the database?')) return;
          try {
            const res = await window.API.deleteBooking(btn.dataset.deleteBooking);
            showToast(res.message, 'success');
            await Promise.all([loadStats(), loadBookings()]);
          } catch (err) {
            showToast(err.message, 'error');
          }
        });
      });
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6"><div class="alert alert-error">${escapeHtml(err.message)}</div></td></tr>`;
    }
  }

  let searchTimer;
  document.getElementById('booking-search').addEventListener('input', () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadBookings, 260);
  });
  document.getElementById('booking-status-filter').addEventListener('change', loadBookings);

  function openEditBookingModal(id) {
    const b = bookingsCache.find((x) => x.id === id);
    if (!b) return;
    document.getElementById('edit-booking-alert').innerHTML = '';
    document.getElementById('eb-id').value = b.id;
    document.getElementById('eb-checkin').value = b.check_in;
    document.getElementById('eb-checkout').value = b.check_out;
    document.getElementById('eb-guests').value = b.guests;
    document.getElementById('eb-phone').value = b.guest_phone || '';
    document.getElementById('eb-requests').value = b.special_requests || '';
    document.getElementById('eb-status').value = b.status;
    document.getElementById('edit-booking-title').textContent = `Edit ${b.booking_ref}`;
    openModal('edit-booking-modal');
  }

  document.getElementById('edit-booking-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('eb-id').value;
    const alertEl = document.getElementById('edit-booking-alert');
    alertEl.innerHTML = '';

    const payload = {
      check_in: document.getElementById('eb-checkin').value,
      check_out: document.getElementById('eb-checkout').value,
      guests: Number(document.getElementById('eb-guests').value),
      guest_phone: document.getElementById('eb-phone').value.trim(),
      special_requests: document.getElementById('eb-requests').value.trim(),
    };
    if (isAdmin) {
      payload.status = document.getElementById('eb-status').value;
    }

    try {
      const res = await window.API.updateBooking(id, payload);
      closeModal('edit-booking-modal');
      showToast(res.message, 'success');
      await Promise.all([loadStats(), loadBookings()]);
    } catch (err) {
      alertEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
    }
  });

  // Admin: Rooms CRUD
  async function loadAdminRooms() {
    const tbody = document.getElementById('rooms-admin-tbody');
    tbody.innerHTML = '<tr><td colspan="7" style="text-align:center; padding:24px;">Loading rooms...</td></tr>';
    try {
      const data = await window.API.getRooms();
      roomsCache = data.rooms || [];
      tbody.innerHTML = roomsCache
        .map((r) => {
          const thumb = r.image_url.startsWith('/') ? r.image_url.slice(1) : r.image_url;
          return `
            <tr>
              <td>
                <div class="table-room-cell">
                  <img src="${escapeHtml(thumb)}" alt="" class="table-thumb" />
                  <div>
                    <div style="font-weight:700;">${escapeHtml(r.title)}</div>
                    <div style="font-size:0.8rem; color:var(--text-muted);">${escapeHtml(r.property_name)}</div>
                  </div>
                </div>
              </td>
              <td>${escapeHtml(r.city)}, ${escapeHtml(r.state)}</td>
              <td>${escapeHtml(r.room_type)}</td>
              <td style="font-weight:700; color:var(--brand-primary);">${formatCurrency(r.price_per_night)}</td>
              <td>${r.max_guests} guests · ${r.bedrooms} BR</td>
              <td>
                <span class="status-badge ${r.is_available ? 'status-confirmed' : 'status-cancelled'}">
                  ${r.is_available ? 'Active' : 'Paused'}
                </span>
              </td>
              <td>
                <div class="action-group">
                  <button type="button" class="btn btn-outline btn-sm" data-edit-room="${escapeHtml(r.id)}">Edit</button>
                  <button type="button" class="btn btn-danger btn-sm" data-delete-room="${escapeHtml(r.id)}">Delete</button>
                </div>
              </td>
            </tr>
          `;
        })
        .join('');

      tbody.querySelectorAll('[data-edit-room]').forEach((btn) => {
        btn.addEventListener('click', () => openRoomModal(btn.dataset.editRoom));
      });
      tbody.querySelectorAll('[data-delete-room]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          if (!confirm('Delete this abode from MongoDB?')) return;
          try {
            const res = await window.API.deleteRoom(btn.dataset.deleteRoom);
            showToast(res.message, 'success');
            await Promise.all([loadAdminRooms(), loadStats()]);
          } catch (err) {
            showToast(err.message, 'error');
          }
        });
      });
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="7"><div class="alert alert-error">${escapeHtml(err.message)}</div></td></tr>`;
    }
  }

  function openRoomModal(roomId = null) {
    document.getElementById('room-modal-alert').innerHTML = '';
    const form = document.getElementById('room-form');
    form.reset();

    if (roomId) {
      const r = roomsCache.find((x) => x.id === roomId);
      if (!r) return;
      document.getElementById('room-modal-title').textContent = 'Edit Abode';
      document.getElementById('rm-id').value = r.id;
      document.getElementById('rm-title').value = r.title;
      document.getElementById('rm-property').value = r.property_name;
      document.getElementById('rm-city').value = r.city;
      document.getElementById('rm-state').value = r.state;
      document.getElementById('rm-type').value = r.room_type;
      document.getElementById('rm-price').value = r.price_per_night;
      document.getElementById('rm-guests').value = r.max_guests;
      document.getElementById('rm-bedrooms').value = r.bedrooms;
      document.getElementById('rm-size').value = r.size_sqft;
      document.getElementById('rm-image').value = r.image_url;
      document.getElementById('rm-amenities').value = (r.amenities || []).join(', ');
      document.getElementById('rm-desc').value = r.description;
      document.getElementById('rm-featured').checked = Boolean(r.featured);
      document.getElementById('rm-available').checked = Boolean(r.is_available);
    } else {
      document.getElementById('room-modal-title').textContent = 'Add New Abode';
      document.getElementById('rm-id').value = '';
      document.getElementById('rm-image').value = '/images/room-ocean-suite.jpg';
      document.getElementById('rm-available').checked = true;
    }

    openModal('room-modal');
  }

  document.getElementById('add-room-btn').addEventListener('click', () => openRoomModal(null));

  document.getElementById('room-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const alertEl = document.getElementById('room-modal-alert');
    alertEl.innerHTML = '';

    const id = document.getElementById('rm-id').value;
    const payload = {
      title: document.getElementById('rm-title').value.trim(),
      property_name: document.getElementById('rm-property').value.trim(),
      city: document.getElementById('rm-city').value.trim(),
      state: document.getElementById('rm-state').value.trim(),
      room_type: document.getElementById('rm-type').value,
      price_per_night: Number(document.getElementById('rm-price').value),
      max_guests: Number(document.getElementById('rm-guests').value),
      bedrooms: Number(document.getElementById('rm-bedrooms').value),
      size_sqft: Number(document.getElementById('rm-size').value),
      image_url: document.getElementById('rm-image').value.trim(),
      amenities: document.getElementById('rm-amenities').value,
      description: document.getElementById('rm-desc').value.trim(),
      featured: document.getElementById('rm-featured').checked,
      is_available: document.getElementById('rm-available').checked,
    };

    try {
      const res = id ? await window.API.updateRoom(id, payload) : await window.API.createRoom(payload);
      closeModal('room-modal');
      showToast(res.message, 'success');
      await Promise.all([loadAdminRooms(), loadStats()]);
    } catch (err) {
      alertEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
    }
  });

  // Admin: Inquiries list
  async function loadInquiries() {
    const tbody = document.getElementById('inquiries-tbody');
    try {
      const data = await window.API.getInquiries();
      if (!data.inquiries.length) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:28px; color:var(--text-muted);">No inquiries or subscribers yet.</td></tr>';
        return;
      }
      tbody.innerHTML = data.inquiries
        .map(
          (i) => `
          <tr>
            <td><span class="status-badge ${i.type === 'newsletter' ? 'status-checked_in' : 'status-confirmed'}">${escapeHtml(i.type)}</span></td>
            <td>${escapeHtml(i.name || '—')}</td>
            <td>${escapeHtml(i.email)}</td>
            <td style="max-width:340px;">${escapeHtml(i.message || 'Subscribed to seasonal notes')}</td>
            <td>${formatDate(i.created_at)}</td>
          </tr>
        `
        )
        .join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="5"><div class="alert alert-error">${escapeHtml(err.message)}</div></td></tr>`;
    }
  }

  // Profile update
  document.getElementById('profile-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const alertEl = document.getElementById('profile-alert');
    alertEl.innerHTML = '';

    const payload = {
      name: document.getElementById('prof-name').value.trim(),
      phone: document.getElementById('prof-phone').value.trim(),
    };
    const newPw = document.getElementById('prof-new-pw').value;
    if (newPw) {
      payload.current_password = document.getElementById('prof-current-pw').value;
      payload.new_password = newPw;
    }

    try {
      const res = await window.API.updateProfile(payload);
      window.API.setSession(window.API.getToken(), res.user);
      currentUser = res.user;
      window.UI.renderNavActions();
      document.getElementById('dash-greeting').textContent = `Welcome, ${currentUser.name}`;
      document.getElementById('prof-current-pw').value = '';
      document.getElementById('prof-new-pw').value = '';
      alertEl.innerHTML = `<div class="alert alert-success">${escapeHtml(res.message)}</div>`;
      showToast(res.message, 'success');
    } catch (err) {
      alertEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
    }
  });

  initDashboard();
});
