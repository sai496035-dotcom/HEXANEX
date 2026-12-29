/**
 * Blissful Abodes - Room Detail, Live Price Calculator, Booking & Reviews
 */
document.addEventListener('DOMContentLoaded', () => {
  const { escapeHtml, formatCurrency, formatDate, todayISO, showToast } = window.UI;
  const params = new URLSearchParams(window.location.search);
  const roomId = params.get('id');

  const loadingEl = document.getElementById('room-loading');
  const containerEl = document.getElementById('room-detail-container');
  let activeRoom = null;

  if (!roomId) {
    loadingEl.innerHTML = '<div class="alert alert-error">No suite selected. <a href="rooms.html" style="text-decoration:underline;">Browse all stays</a>.</div>';
    return;
  }

  const ciEl = document.getElementById('book-checkin');
  const coEl = document.getElementById('book-checkout');
  ciEl.min = todayISO(0);
  ciEl.value = params.get('check_in') || todayISO(3);
  coEl.min = todayISO(1);
  coEl.value = params.get('check_out') || todayISO(5);

  function calculateBreakdown() {
    if (!activeRoom) return;
    const subtotalEl = document.getElementById('breakdown-subtotal');
    const taxesEl = document.getElementById('breakdown-taxes');
    const totalEl = document.getElementById('breakdown-total');
    const labelEl = document.getElementById('breakdown-nights-label');

    const ci = new Date(ciEl.value);
    const co = new Date(coEl.value);
    if (!ciEl.value || !coEl.value || isNaN(ci) || isNaN(co) || co <= ci) {
      labelEl.textContent = 'Select valid check-in & check-out dates';
      subtotalEl.textContent = '₹0';
      taxesEl.textContent = '₹0';
      totalEl.textContent = '₹0';
      return;
    }

    const nights = Math.round((co - ci) / (1000 * 60 * 60 * 24));
    const subtotal = activeRoom.price_per_night * nights;
    const taxes = Math.round(subtotal * 0.12);
    const total = subtotal + taxes;

    labelEl.textContent = `${formatCurrency(activeRoom.price_per_night)} × ${nights} night${nights > 1 ? 's' : ''}`;
    subtotalEl.textContent = formatCurrency(subtotal);
    taxesEl.textContent = formatCurrency(taxes);
    totalEl.textContent = formatCurrency(total);
  }

  ciEl.addEventListener('change', () => {
    if (coEl.value <= ciEl.value) {
      const next = new Date(ciEl.value);
      next.setDate(next.getDate() + 1);
      coEl.value = next.toISOString().split('T')[0];
    }
    coEl.min = ciEl.value;
    calculateBreakdown();
  });
  coEl.addEventListener('change', calculateBreakdown);

  function prefillUserInfo() {
    const user = window.API.getStoredUser();
    const token = window.API.getToken();
    const signinNote = document.getElementById('booking-signin-note');
    const reviewForm = document.getElementById('review-form');
    const reviewPrompt = document.getElementById('review-login-prompt');

    if (user && token) {
      document.getElementById('book-name').value = user.name || '';
      document.getElementById('book-email').value = user.email || '';
      document.getElementById('book-phone').value = user.phone || '';
      signinNote.textContent = `Booking as ${user.name} (${user.email})`;
      reviewForm.style.display = 'flex';
      reviewPrompt.style.display = 'none';
    } else {
      signinNote.innerHTML = 'You will be prompted to <a href="login.html" style="color:var(--brand-primary); font-weight:600; text-decoration:underline;">sign in</a> before confirming.';
      reviewForm.style.display = 'none';
      reviewPrompt.style.display = 'block';
    }
  }

  function renderReviews(reviews) {
    const list = document.getElementById('room-reviews-list');
    const countEl = document.getElementById('detail-review-count');
    const user = window.API.getStoredUser();

    countEl.textContent = `${reviews.length} review${reviews.length === 1 ? '' : 's'}`;
    if (!reviews.length) {
      list.innerHTML = '<p style="color:var(--text-muted);">Be the first guest to share a note about this sanctuary.</p>';
      return;
    }

    list.innerHTML = reviews
      .map((r) => {
        const canDelete = user && (user.role === 'admin' || user.id === r.user_id);
        return `
          <article class="review-card" style="padding:20px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <div class="review-stars">${'★'.repeat(r.rating)}${'☆'.repeat(5 - r.rating)}</div>
              ${
                canDelete
                  ? `<button type="button" class="btn btn-outline btn-sm" data-delete-review="${escapeHtml(r.id)}">Delete</button>`
                  : `<span style="font-size:0.8rem; color:var(--text-muted);">${formatDate(r.created_at)}</span>`
              }
            </div>
            <p class="review-text">"${escapeHtml(r.comment)}"</p>
            <div class="review-author" style="border-top:none; padding-top:0;">
              <strong>${escapeHtml(r.user_name)}</strong>
              <span>${formatDate(r.created_at)}</span>
            </div>
          </article>
        `;
      })
      .join('');

    list.querySelectorAll('[data-delete-review]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        if (!confirm('Delete this review?')) return;
        try {
          await window.API.deleteReview(btn.dataset.deleteReview);
          showToast('Review deleted.', 'success');
          loadRoom();
        } catch (err) {
          showToast(err.message, 'error');
        }
      });
    });
  }

  async function loadRoom() {
    try {
      const data = await window.API.getRoom(roomId);
      activeRoom = data.room;

      document.title = `${activeRoom.title} — Blissful Abodes`;
      const imgSrc = activeRoom.image_url.startsWith('/') ? activeRoom.image_url.slice(1) : activeRoom.image_url;
      document.getElementById('detail-image').src = imgSrc;
      document.getElementById('detail-image').alt = activeRoom.title;
      document.getElementById('detail-location').textContent = `${activeRoom.city}, ${activeRoom.state}`;
      document.getElementById('detail-title').textContent = activeRoom.title;
      document.getElementById('detail-property').textContent = activeRoom.property_name;
      document.getElementById('detail-type').textContent = activeRoom.room_type;
      document.getElementById('detail-guests').textContent = `Up to ${activeRoom.max_guests} guests`;
      document.getElementById('detail-bedrooms').textContent = `${activeRoom.bedrooms} bedroom${activeRoom.bedrooms > 1 ? 's' : ''}`;
      document.getElementById('detail-size').textContent = `${activeRoom.size_sqft} sq ft`;
      document.getElementById('detail-rating').textContent = `★ ${Number(activeRoom.rating || 4.8).toFixed(1)}`;
      document.getElementById('detail-description').textContent = activeRoom.description;
      document.getElementById('book-price').textContent = formatCurrency(activeRoom.price_per_night);

      const availBadge = document.getElementById('book-availability-badge');
      const submitBtn = document.getElementById('book-submit-btn');
      if (activeRoom.is_available) {
        availBadge.textContent = 'Available';
        availBadge.className = 'status-badge status-confirmed';
        submitBtn.disabled = false;
      } else {
        availBadge.textContent = 'Unavailable';
        availBadge.className = 'status-badge status-cancelled';
        submitBtn.disabled = true;
      }

      // Guest dropdown
      const guestSelect = document.getElementById('book-guests');
      guestSelect.innerHTML = '';
      for (let i = 1; i <= activeRoom.max_guests; i++) {
        const opt = document.createElement('option');
        opt.value = i;
        opt.textContent = `${i} Guest${i > 1 ? 's' : ''}`;
        if (i === Math.min(2, activeRoom.max_guests)) opt.selected = true;
        guestSelect.appendChild(opt);
      }

      // Amenities
      document.getElementById('detail-amenities').innerHTML = (activeRoom.amenities || [])
        .map((a) => `<div class="amenity-chip"><span class="amenity-dot"></span><span>${escapeHtml(a)}</span></div>`)
        .join('');

      // Show existing reserved date ranges transparently
      const rangesBox = document.getElementById('reserved-ranges-box');
      const ranges = activeRoom.reserved_ranges || [];
      if (ranges.length) {
        rangesBox.style.display = 'block';
        rangesBox.innerHTML =
          `<strong>Upcoming reserved dates:</strong> ` +
          ranges.map((rg) => `${formatDate(rg.check_in)} – ${formatDate(rg.check_out)}`).join(' · ');
      } else {
        rangesBox.style.display = 'none';
      }

      renderReviews(activeRoom.reviews || []);
      calculateBreakdown();
      prefillUserInfo();

      loadingEl.style.display = 'none';
      containerEl.style.display = 'grid';
    } catch (err) {
      loadingEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
    }
  }

  // Handle booking submission
  document.getElementById('booking-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const alertEl = document.getElementById('booking-alert');
    alertEl.innerHTML = '';

    if (!window.API.getToken()) {
      showToast('Please sign in to complete your reservation.', 'error');
      const next = encodeURIComponent(`room-detail.html?id=${roomId}`);
      setTimeout(() => {
        window.location.href = `login.html?next=${next}`;
      }, 650);
      return;
    }

    const btn = document.getElementById('book-submit-btn');
    btn.disabled = true;
    btn.textContent = 'Confirming...';

    try {
      const payload = {
        room_id: activeRoom.id,
        check_in: ciEl.value,
        check_out: coEl.value,
        guests: Number(document.getElementById('book-guests').value),
        guest_name: document.getElementById('book-name').value.trim(),
        guest_email: document.getElementById('book-email').value.trim(),
        guest_phone: document.getElementById('book-phone').value.trim(),
        special_requests: document.getElementById('book-requests').value.trim(),
      };
      const res = await window.API.createBooking(payload);
      alertEl.innerHTML = `<div class="alert alert-success">${escapeHtml(res.message)} Redirecting to your dashboard...</div>`;
      showToast(res.message, 'success');
      setTimeout(() => {
        window.location.href = 'dashboard.html';
      }, 1200);
    } catch (err) {
      alertEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      showToast(err.message, 'error');
      btn.disabled = false;
      btn.textContent = 'Confirm Reservation';
    }
  });

  // Handle review submission
  document.getElementById('review-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      const res = await window.API.createReview({
        room_id: activeRoom.id,
        rating: Number(document.getElementById('review-rating').value),
        comment: document.getElementById('review-comment').value.trim(),
      });
      document.getElementById('review-comment').value = '';
      showToast(res.message, 'success');
      loadRoom();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  loadRoom();
});
