/**
 * Blissful Abodes - Home Page Logic
 * Loads featured abodes, populates destination dropdown, guest reviews,
 * hero search redirect, newsletter signup, and concierge contact form.
 */
document.addEventListener('DOMContentLoaded', () => {
  const { escapeHtml, todayISO, showToast, roomCardHTML } = window.UI;

  // Set default dates in the floating availability bar
  const checkInInput = document.getElementById('search-checkin');
  const checkOutInput = document.getElementById('search-checkout');
  if (checkInInput && checkOutInput) {
    checkInInput.min = todayISO(0);
    checkInInput.value = todayISO(2);
    checkOutInput.min = todayISO(1);
    checkOutInput.value = todayISO(4);

    checkInInput.addEventListener('change', () => {
      if (checkOutInput.value <= checkInInput.value) {
        const next = new Date(checkInInput.value);
        next.setDate(next.getDate() + 1);
        checkOutInput.value = next.toISOString().split('T')[0];
      }
      checkOutInput.min = checkInInput.value;
    });
  }

  // Hero Search -> redirect to rooms.html with query params
  const heroForm = document.getElementById('hero-search-form');
  if (heroForm) {
    heroForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const params = new URLSearchParams();
      const city = document.getElementById('search-city').value;
      const ci = checkInInput.value;
      const co = checkOutInput.value;
      const guests = document.getElementById('search-guests').value;

      if (ci && co && co <= ci) {
        showToast('Check-out date must be after check-in date.', 'error');
        return;
      }

      if (city) params.set('city', city);
      if (ci) params.set('check_in', ci);
      if (co) params.set('check_out', co);
      if (guests) params.set('guests', guests);

      window.location.href = `rooms.html?${params.toString()}`;
    });
  }

  // Load featured rooms & populate cities dropdown
  async function loadHomeRooms() {
    const grid = document.getElementById('featured-rooms-grid');
    try {
      const data = await window.API.getRooms({ featured: 'true' });
      const allData = await window.API.getRooms();

      const citySelect = document.getElementById('search-city');
      if (citySelect && allData.filters && allData.filters.cities) {
        allData.filters.cities.forEach((city) => {
          const opt = document.createElement('option');
          opt.value = city;
          opt.textContent = city;
          citySelect.appendChild(opt);
        });
      }

      const totalRoomsEl = document.getElementById('stat-total-rooms');
      const totalCitiesEl = document.getElementById('stat-total-cities');
      if (totalRoomsEl) totalRoomsEl.textContent = allData.count || 8;
      if (totalCitiesEl && allData.filters?.cities) {
        totalCitiesEl.textContent = allData.filters.cities.length;
      }

      if (!data.rooms.length) {
        grid.innerHTML = '<div class="empty-state"><h3>No featured stays yet</h3></div>';
        return;
      }
      grid.innerHTML = data.rooms.slice(0, 6).map(roomCardHTML).join('');
    } catch (err) {
      grid.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
    }
  }

  // Load verified guest reviews
  async function loadReviews() {
    const grid = document.getElementById('home-reviews-grid');
    if (!grid) return;
    try {
      const data = await window.API.getReviews({ limit: 3 });
      if (!data.reviews.length) {
        grid.innerHTML = '<p style="color:var(--text-muted);">No guest notes yet.</p>';
        return;
      }
      grid.innerHTML = data.reviews
        .map(
          (r) => `
          <article class="review-card">
            <div class="review-stars">${'★'.repeat(r.rating)}${'☆'.repeat(5 - r.rating)}</div>
            <p class="review-text">"${escapeHtml(r.comment)}"</p>
            <div class="review-author">
              <strong>${escapeHtml(r.user_name)}</strong>
              <span>${escapeHtml(r.room_title)}</span>
            </div>
          </article>
        `
        )
        .join('');
    } catch {
      grid.innerHTML = '<p style="color:var(--text-muted);">Unable to load guest reviews right now.</p>';
    }
  }

  // Newsletter form -> POST /api/inquiries
  const newsletterForm = document.getElementById('newsletter-form');
  if (newsletterForm) {
    newsletterForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const emailEl = document.getElementById('newsletter-email');
      const feedback = document.getElementById('newsletter-feedback');
      feedback.textContent = '';

      try {
        const res = await window.API.submitInquiry({
          type: 'newsletter',
          email: emailEl.value.trim(),
        });
        feedback.textContent = res.message;
        feedback.style.color = '#a6e9c8';
        emailEl.value = '';
        showToast(res.message, 'success');
      } catch (err) {
        feedback.textContent = err.message;
        feedback.style.color = '#f8b4ac';
        showToast(err.message, 'error');
      }
    });
  }

  // Concierge contact form -> POST /api/inquiries
  const contactForm = document.getElementById('contact-form');
  if (contactForm) {
    contactForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const feedback = document.getElementById('contact-feedback');
      feedback.textContent = '';

      try {
        const res = await window.API.submitInquiry({
          type: 'contact',
          name: document.getElementById('contact-name').value.trim(),
          email: document.getElementById('contact-email').value.trim(),
          message: document.getElementById('contact-message').value.trim(),
        });
        feedback.textContent = res.message;
        feedback.style.color = '#a6e9c8';
        contactForm.reset();
        showToast(res.message, 'success');
      } catch (err) {
        feedback.textContent = err.message;
        feedback.style.color = '#f8b4ac';
        showToast(err.message, 'error');
      }
    });
  }

  loadHomeRooms();
  loadReviews();
});
