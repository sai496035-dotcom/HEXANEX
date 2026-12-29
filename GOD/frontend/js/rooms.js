/**
 * Blissful Abodes - Rooms Catalog, Filtering & Live Availability Page
 */
document.addEventListener('DOMContentLoaded', () => {
  const { escapeHtml, formatDate, todayISO, showToast, roomCardHTML } = window.UI;

  const params = new URLSearchParams(window.location.search);
  const searchEl = document.getElementById('filter-search');
  const cityEl = document.getElementById('filter-city');
  const typeEl = document.getElementById('filter-type');
  const guestsEl = document.getElementById('filter-guests');
  const maxPriceEl = document.getElementById('filter-max-price');
  const sortEl = document.getElementById('filter-sort');
  const checkInEl = document.getElementById('filter-checkin');
  const checkOutEl = document.getElementById('filter-checkout');

  checkInEl.min = todayISO(0);
  checkOutEl.min = todayISO(1);

  // Hydrate controls from URL query string
  if (params.get('search')) searchEl.value = params.get('search');
  if (params.get('guests')) guestsEl.value = params.get('guests');
  if (params.get('max_price')) maxPriceEl.value = params.get('max_price');
  if (params.get('sort')) sortEl.value = params.get('sort');
  if (params.get('check_in')) checkInEl.value = params.get('check_in');
  if (params.get('check_out')) checkOutEl.value = params.get('check_out');

  let dropdownsPopulated = false;

  function populateDropdowns(filters) {
    if (dropdownsPopulated || !filters) return;
    (filters.cities || []).forEach((city) => {
      const opt = document.createElement('option');
      opt.value = city;
      opt.textContent = city;
      cityEl.appendChild(opt);
    });
    (filters.types || []).forEach((type) => {
      const opt = document.createElement('option');
      opt.value = type;
      opt.textContent = type;
      typeEl.appendChild(opt);
    });

    if (params.get('city')) cityEl.value = params.get('city');
    if (params.get('type')) typeEl.value = params.get('type');
    dropdownsPopulated = true;
  }

  async function fetchAndRenderRooms() {
    const grid = document.getElementById('rooms-grid');
    const countEl = document.getElementById('results-count');
    const datesLabel = document.getElementById('active-dates-label');

    const query = {
      search: searchEl.value.trim(),
      city: dropdownsPopulated ? cityEl.value : params.get('city') || '',
      type: dropdownsPopulated ? typeEl.value : params.get('type') || '',
      guests: guestsEl.value,
      max_price: maxPriceEl.value,
      sort: sortEl.value,
    };

    const ci = checkInEl.value;
    const co = checkOutEl.value;
    if (ci && co) {
      if (co <= ci) {
        showToast('Check-out date must be after check-in date.', 'error');
        return;
      }
      query.check_in = ci;
      query.check_out = co;
      datesLabel.textContent = `Showing availability for ${formatDate(ci)} – ${formatDate(co)}`;
    } else {
      datesLabel.textContent = '';
    }

    grid.innerHTML = '<p style="color:var(--text-muted);">Searching sanctuaries...</p>';

    try {
      const data = await window.API.getRooms(query);
      populateDropdowns(data.filters);

      countEl.textContent = `Showing ${data.count} ${data.count === 1 ? 'abode' : 'abodes'}`;

      if (!data.rooms.length) {
        grid.innerHTML = `
          <div class="empty-state" style="grid-column: 1 / -1;">
            <h3>No matching sanctuaries found</h3>
            <p>Try clearing one or more filters to explore all available stays.</p>
          </div>
        `;
        return;
      }

      grid.innerHTML = data.rooms.map(roomCardHTML).join('');
    } catch (err) {
      grid.innerHTML = `<div class="alert alert-error" style="grid-column: 1 / -1;">${escapeHtml(err.message)}</div>`;
      countEl.textContent = 'Unable to load rooms';
    }
  }

  document.getElementById('filter-form').addEventListener('submit', (e) => {
    e.preventDefault();
    fetchAndRenderRooms();
  });

  sortEl.addEventListener('change', fetchAndRenderRooms);
  document.getElementById('check-dates-btn').addEventListener('click', () => {
    if (!checkInEl.value || !checkOutEl.value) {
      showToast('Please select both check-in and check-out dates.', 'error');
      return;
    }
    fetchAndRenderRooms();
  });

  document.getElementById('reset-filters-btn').addEventListener('click', () => {
    searchEl.value = '';
    cityEl.value = '';
    typeEl.value = '';
    guestsEl.value = '';
    maxPriceEl.value = '';
    sortEl.value = 'featured';
    checkInEl.value = '';
    checkOutEl.value = '';
    window.history.replaceState({}, '', 'rooms.html');
    fetchAndRenderRooms();
  });

  fetchAndRenderRooms();
});
