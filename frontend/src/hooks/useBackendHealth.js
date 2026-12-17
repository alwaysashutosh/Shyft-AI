import { useCallback, useEffect, useState } from "react";
import { healthService } from "@/services/healthService";

/**
 * Fetches API availability and MongoDB connectivity status from the backend.
 */
export function useBackendHealth() {
  const [apiHealth, setApiHealth] = useState({ status: "checking", data: null, error: null });
  const [dbHealth, setDbHealth] = useState({ status: "checking", data: null, error: null });
  const [isRefreshing, setIsRefreshing] = useState(false);

  const checkHealth = useCallback(async () => {
    setIsRefreshing(true);

    const [apiResult, dbResult] = await Promise.allSettled([
      healthService.getApiHealth(),
      healthService.getDatabaseHealth(),
    ]);

    if (apiResult.status === "fulfilled") {
      setApiHealth({ status: "healthy", data: apiResult.value, error: null });
    } else {
      setApiHealth({
        status: "unreachable",
        data: null,
        error: apiResult.reason?.message || "API is unreachable",
      });
    }

    if (dbResult.status === "fulfilled") {
      setDbHealth({ status: "connected", data: dbResult.value, error: null });
    } else {
      const dbPayload = dbResult.reason?.data;
      setDbHealth({
        status: dbPayload?.database_status || "disconnected",
        data: dbPayload || null,
        error: dbPayload?.message || dbResult.reason?.message || "Database check failed",
      });
    }

    setIsRefreshing(false);
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  return {
    apiHealth,
    dbHealth,
    isRefreshing,
    refreshHealth: checkHealth,
  };
}
