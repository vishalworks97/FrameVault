const BASE_URL = "/api";

function getStoredAuth() {
  try {
    const raw = localStorage.getItem("framevault_auth");
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function apiFetch(endpoint, options = {}) {
  const auth = getStoredAuth();
  const headers = {
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(auth?.token ? { Authorization: `Bearer ${auth.token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    if (
      response.status === 401 &&
      !endpoint.startsWith("/auth/login") &&
      !endpoint.startsWith("/auth/signup")
    ) {
      window.dispatchEvent(new CustomEvent("framevault:unauthorized"));
    }
    const errBody = await response.json().catch(() => ({}));
    const detailMsg = Array.isArray(errBody.detail)
      ? errBody.detail.map((d) => d.msg).join(", ")
      : errBody.detail;
    throw new Error(errBody.message || detailMsg || `Request failed (${response.status})`);
  }

  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  adminAccess: () =>
  apiFetch("/admin/access"),
  addMovie: (movie) =>
    apiFetch("/admin/movies", {
      method: "POST",
      body: JSON.stringify(movie),
    }),

  deleteMovie: (id) =>
    apiFetch(`/admin/movies/${id}`, {
      method: "DELETE",
    }),
  getMovies: ({ keyword = "", year = "", genreId = "", directorId = "", sort = "title" } = {}) => {
    const params = new URLSearchParams();
    if (keyword.trim()) params.set("keyword", keyword.trim());
    if (year) params.set("year", String(year));
    if (genreId) params.set("genreId", String(genreId));
    if (directorId) params.set("directorId", String(directorId));
    if (sort) params.set("sort", sort);
    const qs = params.toString();
    return apiFetch(`/movies${qs ? `?${qs}` : ""}`);
  },
  getYears: () => apiFetch("/movies/years"),
  getMovieDetails: (id) => apiFetch(`/movies/details?id=${id}`),
  getGenres: () => apiFetch("/genres"),
  getActors: (keyword = "") =>
    apiFetch(`/actors${keyword.trim() ? `?keyword=${encodeURIComponent(keyword.trim())}` : ""}`),
  getActorMovies: (actorId) => apiFetch(`/movies/actor?id=${actorId}`),
  getDirectors: (keyword = "") =>
    apiFetch(`/directors${keyword.trim() ? `?keyword=${encodeURIComponent(keyword.trim())}` : ""}`),
  getDirectorMovies: (directorId) => apiFetch(`/movies/director?id=${directorId}`),

  login: (username, password) =>
    apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  signup: (username, password) =>
    apiFetch("/auth/signup", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  me: () => apiFetch("/auth/me"),

  getWatchlist: (userId) => apiFetch(`/watchlist?userId=${userId}`),
  modifyWatchlist: (userId, movieId, action) =>
    apiFetch("/watchlist", {
      method: "POST",
      body: JSON.stringify({ userId, movieId, action }),
    }),

  addReview: (userId, movieId, rating, comment) =>
    apiFetch("/reviews", {
      method: "POST",
      body: JSON.stringify({ userId, movieId, rating, comment }),
    }),
  updateReview: (reviewId, rating, comment) =>
    apiFetch(`/reviews/${reviewId}`, {
      method: "PUT",
      body: JSON.stringify({ rating, comment }),
    }),
  deleteReview: (reviewId) =>
    apiFetch(`/reviews/${reviewId}`, {
      method: "DELETE",
    }),
};
