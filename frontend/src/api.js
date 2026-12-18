import axios from "axios";

const TOKEN_KEY = "brightcart_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

// In production the API is served under /api on the same origin. In dev, Vite proxies /api.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  // The local LLM can take a while to load the model on the first request.
  timeout: 240000,
});

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const url = error.config?.url || "";
    if (status === 401 && !url.includes("/auth/login")) {
      clearToken();
      window.dispatchEvent(new Event("brightcart:unauthorized"));
    }
    return Promise.reject(error);
  }
);

export function errorMessage(error) {
  const detail = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  if (detail) return JSON.stringify(detail);
  return error.message || "Request failed.";
}

export default api;
