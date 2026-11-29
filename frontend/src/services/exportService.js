import api from "./api.js";

export const getExports = () => api.get("/exports").then((r) => r.data);

// Requests a file from the backend and saves it in the browser.
export async function downloadExport(payload) {
  try {
    const res = await api.post("/exports", payload, { responseType: "blob", timeout: 60000 });
    const match = /filename="?([^";]+)"?/.exec(res.headers["content-disposition"] || "");
    const filename = match ? match[1] : `maplead-leads.${payload.format}`;
    const url = URL.createObjectURL(res.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    return filename;
  } catch (err) {
    // Error bodies arrive as blobs when responseType is "blob"; turn them back into JSON.
    if (err.response?.data instanceof Blob) {
      try {
        err.response.data = JSON.parse(await err.response.data.text());
      } catch {
        /* keep generic message */
      }
    }
    throw err;
  }
}
