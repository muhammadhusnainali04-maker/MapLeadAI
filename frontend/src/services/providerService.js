import api from "./api.js";

export const getProviders = () => api.get("/providers").then((r) => r.data);
export const getAIStatus = () => api.get("/ai/status").then((r) => r.data);
