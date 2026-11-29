const KEY = "maplead.pageSize";

export function getPageSize() {
  try {
    const n = Number(localStorage.getItem(KEY));
    return [10, 25, 50, 100].includes(n) ? n : 25;
  } catch {
    return 25;
  }
}

export function setPageSize(n) {
  try {
    localStorage.setItem(KEY, String(n));
  } catch {
    /* storage unavailable: ignore */
  }
}
