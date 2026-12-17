import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, "") ||
  "http://localhost:8000/api/v1";

export const AUTH_TOKEN_STORAGE_KEY = "shyft_auth_token";
export const AUTH_USER_STORAGE_KEY = "shyft_auth_user";

export function getStoredAuthToken() {
  try {
    return window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredAuthSession(token, user) {
  try {
    if (token) {
      window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
    } else {
      window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
    }
    if (user) {
      window.localStorage.setItem(AUTH_USER_STORAGE_KEY, JSON.stringify(user));
    } else {
      window.localStorage.removeItem(AUTH_USER_STORAGE_KEY);
    }
  } catch {
    // Ignore storage errors in restricted environments
  }
}

export function clearStoredAuthSession() {
  setStoredAuthSession(null, null);
}

/**
 * Shared Axios instance configured for the Shyft Studio v1 backend API.
 */
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 45000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const token = getStoredAuthToken();
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status ?? null;
    const reqUrl = String(error.config?.url || "");
    const isAuthCredentialEndpoint =
      reqUrl.includes("/auth/login") || reqUrl.includes("/auth/register");

    if (status === 401 && !isAuthCredentialEndpoint && typeof window !== "undefined") {
      clearStoredAuthSession();
      window.dispatchEvent(new window.CustomEvent("shyft:unauthorized"));
    }

    const normalizedMessage =
      error.response?.data?.error?.message ||
      error.response?.data?.message ||
      error.message ||
      "An unexpected network error occurred.";

    return Promise.reject({
      status,
      code: error.response?.data?.error?.code ?? "NETWORK_ERROR",
      message: normalizedMessage,
      data: error.response?.data ?? null,
    });
  }
);

export default apiClient;
