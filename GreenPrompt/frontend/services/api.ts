import type { AnalyzeRequest, AnalyzeResponse } from "@/types/api";
import { API_TIMEOUT_MS } from "@/utils/constants";

export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), API_TIMEOUT_MS);
  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
      signal: controller.signal,
    });
  } catch (err) {
    clearTimeout(timer);
    if ((err as Error).name === "AbortError") throw new ApiError("The request timed out.");
    throw new ApiError(`Cannot reach the API at ${API_BASE_URL}. Start the backend with ./start-dev.sh.`);
  }
  clearTimeout(timer);
  if (!res.ok) {
    let detail = `Request failed (${res.status}).`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (Array.isArray(body?.detail)) detail = body.detail.map((d: { msg?: string }) => d.msg).join("; ");
      else if (typeof body?.message === "string") detail = body.message;
    } catch {
      /* not JSON */
    }
    throw new ApiError(detail, res.status);
  }
  return (await res.json()) as T;
}

export function analyzePrompt(body: AnalyzeRequest): Promise<AnalyzeResponse> {
  return request<AnalyzeResponse>("/v2/analyze", { method: "POST", body: JSON.stringify(body) });
}

export function checkHealth(): Promise<{ status: string; checks: Record<string, string | number> }> {
  return request("/v2/health");
}
