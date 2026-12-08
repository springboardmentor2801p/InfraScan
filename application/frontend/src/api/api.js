
import axios from "axios";

export function getApiErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  const status = error?.response?.status;
  const detail = error?.response?.data?.detail;

  if (status === 401) {
    return typeof detail === "string" && detail.trim()
      ? detail
      : "Your session has expired. Sign in again to continue.";
  }
  if (status === 403) return "Your account does not have access to this information.";
  if (status >= 500) {
    return "InfraScan could not complete this request. Try again, or contact your administrator if the problem continues.";
  }
  if (error?.code === "ERR_NETWORK" || (error?.isAxiosError && !error?.response)) {
    return "Could not reach the InfraScan API. Check that the backend is running, then try again.";
  }
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const firstMessage = detail.find((item) => typeof item?.msg === "string")?.msg;
    if (firstMessage) return firstMessage;
  }
  return fallback;
}

// Use Vite's same-origin API proxy during local development. Set
// VITE_API_BASE_URL for deployments that expose the API at another URL.
const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";

// Standard API client (30 s timeout for uploads, history, assets)
const api = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
});

// Long-timeout client for ML inspection (CPU inference can take 60–120 s)
export const mlApi = axios.create({
  baseURL: BASE_URL,
  timeout: 180000,
});

function attachToken(config) {
  const token = localStorage.getItem("infrascan_token");
  // Preserve an explicit per-request token (notably the freshly issued token
  // used by login's /auth/me verification) instead of replacing it with a
  // stale token left in localStorage.
  if (token && !config.headers?.Authorization && !config.headers?.authorization) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}

api.interceptors.request.use(attachToken);
mlApi.interceptors.request.use(attachToken);

export default api;
