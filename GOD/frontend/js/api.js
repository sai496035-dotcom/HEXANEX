/**
 * Blissful Abodes - Centralized REST API Client
 * Automatically attaches the JWT Bearer token and parses JSON responses.
 */
(function (window) {
  const DEFAULT_API_BASE =
    window.location.port === '5500' || window.location.protocol === 'file:'
      ? 'http://127.0.0.1:5000/api'
      : '/api';

  const TOKEN_KEY = 'blissful_abodes_token';
  const USER_KEY = 'blissful_abodes_user';

  function getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }

  function setSession(token, user) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  function getStoredUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  async function request(endpoint, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    };

    const token = getToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    const fetchOptions = {
      method: options.method || 'GET',
      headers,
    };

    if (options.body !== undefined) {
      fetchOptions.body = JSON.stringify(options.body);
    }

    let response;
    try {
      response = await fetch(`${DEFAULT_API_BASE}${endpoint}`, fetchOptions);
    } catch {
      throw new Error('Unable to reach the Blissful Abodes server. Please make sure Flask is running.');
    }

    let data = {};
    try {
      data = await response.json();
    } catch {
      data = {};
    }

    if (!response.ok) {
      const err = new Error(data.error || `Request failed (${response.status})`);
      err.status = response.status;
      throw err;
    }

    return data;
  }

  window.API = {
    getToken,
    setSession,
    clearSession,
    getStoredUser,
    request,
    health: () => request('/health'),
    register: (payload) => request('/auth/register', { method: 'POST', body: payload }),
    login: (payload) => request('/auth/login', { method: 'POST', body: payload }),
    logout: () => request('/auth/logout', { method: 'POST' }),
    me: () => request('/auth/me'),
    updateProfile: (payload) => request('/auth/me', { method: 'PUT', body: payload }),

    getRooms: (params = {}) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null && String(v).trim() !== '') {
          qs.set(k, v);
        }
      });
      const query = qs.toString();
      return request(`/rooms${query ? `?${query}` : ''}`);
    },
    getRoom: (id) => request(`/rooms/${encodeURIComponent(id)}`),
    createRoom: (payload) => request('/rooms', { method: 'POST', body: payload }),
    updateRoom: (id, payload) => request(`/rooms/${encodeURIComponent(id)}`, { method: 'PUT', body: payload }),
    deleteRoom: (id) => request(`/rooms/${encodeURIComponent(id)}`, { method: 'DELETE' }),

    getBookings: (params = {}) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null && String(v).trim() !== '') qs.set(k, v);
      });
      const query = qs.toString();
      return request(`/bookings${query ? `?${query}` : ''}`);
    },
    getBooking: (id) => request(`/bookings/${encodeURIComponent(id)}`),
    createBooking: (payload) => request('/bookings', { method: 'POST', body: payload }),
    updateBooking: (id, payload) => request(`/bookings/${encodeURIComponent(id)}`, { method: 'PUT', body: payload }),
    cancelBooking: (id) => request(`/bookings/${encodeURIComponent(id)}/cancel`, { method: 'PATCH' }),
    deleteBooking: (id) => request(`/bookings/${encodeURIComponent(id)}`, { method: 'DELETE' }),

    getReviews: (params = {}) => {
      const qs = new URLSearchParams(params).toString();
      return request(`/reviews${qs ? `?${qs}` : ''}`);
    },
    createReview: (payload) => request('/reviews', { method: 'POST', body: payload }),
    deleteReview: (id) => request(`/reviews/${encodeURIComponent(id)}`, { method: 'DELETE' }),

    getDashboardStats: () => request('/dashboard/stats'),
    submitInquiry: (payload) => request('/inquiries', { method: 'POST', body: payload }),
    getInquiries: () => request('/inquiries'),
  };
})(window);
