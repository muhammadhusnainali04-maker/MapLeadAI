import api from "./api.js";

export const getLeads = (params) => api.get("/leads", { params }).then((r) => r.data);
export const updateLead = (id, body) => api.patch(`/leads/${id}`, body).then((r) => r.data);
export const deleteLead = (id) => api.delete(`/leads/${id}`);
export const getNotes = (id) => api.get(`/leads/${id}/notes`).then((r) => r.data);
export const addNote = (id, body) => api.post(`/leads/${id}/notes`, { body }).then((r) => r.data);
export const analyzeLead = (id) => api.post(`/leads/${id}/analyze`, null, { timeout: 90000 }).then((r) => r.data);
