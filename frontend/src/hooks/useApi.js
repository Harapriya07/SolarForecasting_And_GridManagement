
import { useEffect, useState } from "react";
import { apiGet } from "../services/api";

export function useApi(path, params = {}) {
  const paramsKey = JSON.stringify(params);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    async function load() {
      setLoading(true);
      setError("");

      try {
        const result = await apiGet(path, JSON.parse(paramsKey), {
          signal: controller.signal
        });
        setData(result);
      } catch (err) {
        if (err.name !== "AbortError") setError(err.message);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    load();
    return () => controller.abort();
  }, [path, paramsKey, refreshKey]);

  return {
    data,
    loading,
    error,
    refresh: () => setRefreshKey((value) => value + 1)
  };
}
