import axios from "axios";
import { notifyUnauthorized } from "./session.js";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api",
  timeout: 8000,
  withCredentials: true, // the login session lives in an httpOnly cookie
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url ?? "";
    if (error.response?.status === 401 && !url.startsWith("/auth/")) notifyUnauthorized();
    return Promise.reject(error);
  }
);

export default api;
