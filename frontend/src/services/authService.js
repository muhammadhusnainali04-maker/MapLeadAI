import api from "./api.js";

export const getAuthConfig = () => api.get("/auth/config").then((r) => r.data);
export const getMe = () => api.get("/auth/me").then((r) => r.data);
export const login = (body) => api.post("/auth/login", body).then((r) => r.data);
export const register = (body) => api.post("/auth/register", body).then((r) => r.data);
export const logout = () => api.post("/auth/logout");
export const updateProfile = (full_name) => api.patch("/auth/me", { full_name }).then((r) => r.data);
export const changePassword = (body) => api.post("/auth/change-password", body);
