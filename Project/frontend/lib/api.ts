import type { ApiErrorBody, Envelope } from "./types";

export class ApiError extends Error {
  status: number;
  body: ApiErrorBody | null;
  constructor(status: number, body: ApiErrorBody | null, message: string) {
    super(message);
    this.status = status;
    this.body = body;
  }
}

export const API = "/api/v1";

async function readError(res: Response): Promise<ApiErrorBody | null> {
  try {
    return (await res.json()) as ApiErrorBody;
  } catch {
    return null;
  }
}

export async function apiGet<T>(path: string): Promise<Envelope<T>> {
  const res = await fetch(`${API}${path}`, { headers: { accept: "application/json" } });
  if (!res.ok) {
    const body = await readError(res);
    throw new ApiError(res.status, body, body?.detail ?? body?.error ?? `HTTP ${res.status}`);
  }
  return (await res.json()) as Envelope<T>;
}

export async function apiPost<T>(path: string, body: unknown): Promise<Envelope<T>> {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "content-type": "application/json", accept: "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const errBody = await readError(res);
    throw new ApiError(res.status, errBody, errBody?.detail ?? errBody?.error ?? `HTTP ${res.status}`);
  }
  return (await res.json()) as Envelope<T>;
}

export function errorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 502) return "The data service is unavailable. Try again later.";
    return err.message;
  }
  return err instanceof Error ? err.message : "Unknown error";
}
