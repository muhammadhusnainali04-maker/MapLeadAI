import api from "./api.js";

export const createSearch = (body) => api.post("/searches", body, { timeout: 120000 }).then((r) => r.data);
export const getSearches = () => api.get("/searches").then((r) => r.data);
