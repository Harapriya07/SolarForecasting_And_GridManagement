
const BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");

export async function apiGet(path, params = {}, options = {}) {
  const url = new URL(`${BASE}${path.startsWith("/") ? path : `/${path}`}`);

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      url.searchParams.set(key, String(value));
    }
  });

  let response;

  try {
    response = await fetch(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      signal: options.signal
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Cannot connect to SolarGrid API. Check whether the backend is running.");
  }

  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {}
    throw new Error(`API request failed: ${detail}`);
  }

  return response.json();
}

export const solarApi = {
  health: (options) => apiGet("/health", {}, options),
  clusters: (options) => apiGet("/clusters", {}, options),
  dashboard: (params = {}, options) => apiGet("/dashboard/summary", params, options),
  generation: (params = {}, options) => apiGet("/forecasts/generation", params, options),
  injection: (params = {}, options) => apiGet("/forecasts/injection", params, options),
  events: (params = {}, options) => apiGet("/variability/events", params, options),
  metrics: (params = {}, options) => apiGet("/variability/metrics", params, options),
  recommendations: (params = {}, options) => apiGet("/recommendations", params, options),
  dataAvailability: (options) => apiGet("/integration/data-availability", {}, options),
  feeders: (params = {}, options) => apiGet("/feeders", params, options),
  feederSummary: (params = {}, options) => apiGet("/feeders/summary", params, options),
  feederGeneration: (params = {}, options) => apiGet("/feeders/generation", params, options),
  feederInjection: (params = {}, options) => apiGet("/feeders/injection", params, options),
  feederVariability: (params = {}, options) => apiGet("/feeders/variability", params, options),
  cloudSummary: (params = {}, options) => apiGet("/cloud/summary", params, options),
  cloudEvents: (params = {}, options) => apiGet("/cloud/events", params, options),
  cloudImpact: (params = {}, options) => apiGet("/cloud/impact", params, options),
  voltageSummary: (params = {}, options) => apiGet("/voltage/summary", params, options),
  voltageTimeseries: (params = {}, options) => apiGet("/voltage/timeseries", params, options),
  voltageEvents: (params = {}, options) => apiGet("/voltage/events", params, options),
  voltageSensitivity: (params = {}, options) => apiGet("/voltage/sensitivity", params, options),
  gridActionSummary: (params = {}, options) => apiGet("/grid-actions/summary", params, options),
  gridActionsSelected: (params = {}, options) => apiGet("/grid-actions/selected", params, options),
  gridActionCandidates: (params = {}, options) => apiGet("/grid-actions/candidates", params, options),
  gridActionImpact: (params = {}, options) => apiGet("/grid-actions/impact", params, options),
  gridActionBattery: (params = {}, options) => apiGet("/grid-actions/battery", params, options),
  gridActionViolations: (params = {}, options) => apiGet("/grid-actions/candidates/violations", params, options),
  gridActionConditions: (params = {}, options) => apiGet("/grid-actions/conditions", params, options)
};
