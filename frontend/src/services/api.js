
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
});

let unauthorizedHandler = null;

export const setUnauthorizedHandler = (handler) => {
  unauthorizedHandler = handler;
};

export const getRetryAfterSeconds = (error) => {
  if (!axios.isAxiosError(error)) {
    return null;
  }

  const retryAfter = error.response?.headers?.["retry-after"];

  if (!retryAfter) {
    return null;
  }

  const seconds = Number(retryAfter);

  return Number.isFinite(seconds) && seconds > 0
    ? seconds
    : null;
};

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const url = error.config?.url || "";

    const normalizedUrl = url
      .split("?")[0]
      .replace(/\/+$/, "");

    const isAuthEndpoint =
      normalizedUrl.endsWith("/auth/login") ||
      normalizedUrl.endsWith("/auth/register");

    if (status === 401 && !isAuthEndpoint) {
      unauthorizedHandler?.();
    }

    return Promise.reject(error);
  }
);

export default api;
