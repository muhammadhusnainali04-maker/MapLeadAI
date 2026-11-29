export function errorMessage(err) {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]) {
    const field = detail[0].loc?.at(-1);
    const msg = String(detail[0].msg ?? "").replace(/^Value error, /, "");
    return field && field !== "body" ? `${field}: ${msg}` : msg || "Please check the form fields.";
  }
  if (err?.code === "ERR_NETWORK" || err?.code === "ECONNABORTED")
    return "Cannot reach the backend. Check that it is running.";
  return "Something went wrong. Please try again.";
}
