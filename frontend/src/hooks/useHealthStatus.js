import { useCallback, useEffect, useState } from "react";
import { getApiHealth, getDatabaseHealth } from "../services/healthService.js";

const loading = { state: "loading", detail: "" };

function toError(err) {
  if (err.response?.data?.detail) return { state: "error", detail: err.response.data.detail };
  if (err.code === "ERR_NETWORK" || err.code === "ECONNABORTED")
    return { state: "error", detail: "Cannot reach the backend. Check that it is running." };
  return { state: "error", detail: "Something went wrong while checking." };
}

export default function useHealthStatus() {
  const [api, setApi] = useState(loading);
  const [database, setDatabase] = useState(loading);
  const [checkedAt, setCheckedAt] = useState(null);

  const check = useCallback(async () => {
    setApi(loading);
    setDatabase(loading);
    const [a, d] = await Promise.allSettled([getApiHealth(), getDatabaseHealth()]);
    setApi(
      a.status === "fulfilled"
        ? { state: "ok", detail: `${a.value.service} v${a.value.version} (${a.value.environment})` }
        : toError(a.reason)
    );
    setDatabase(
      d.status === "fulfilled"
        ? { state: "ok", detail: `SQLite ${d.value.version}` }
        : toError(d.reason)
    );
    setCheckedAt(new Date());
  }, []);

  useEffect(() => {
    check();
  }, [check]);

  return { api, database, checkedAt, check };
}
