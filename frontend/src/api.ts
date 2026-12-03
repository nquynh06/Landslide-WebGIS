import { API_BASE_URL } from "./config";
import type {
  PredictionRequest,
  PredictionResult,
  PredictionStatus,
  ProvinceCollection,
} from "./types";

interface ApiErrorBody {
  detail?: {
    code?: string;
    message?: string;
  };
}

export class ApiError extends Error {
  readonly code: string | undefined;

  constructor(message: string, code?: string) {
    super(message);
    this.name = "ApiError";
    this.code = code;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });
  const body: unknown = await response.json();

  if (!response.ok) {
    const detail = (body as ApiErrorBody).detail;
    throw new ApiError(
      detail?.message ?? `API request failed with status ${response.status}.`,
      detail?.code,
    );
  }
  return body as T;
}

export function getProvinceBoundaries(): Promise<ProvinceCollection> {
  return request<ProvinceCollection>("/boundaries/provinces");
}

export function getPredictionStatus(): Promise<PredictionStatus> {
  return request<PredictionStatus>("/predictions/status");
}

export function submitPrediction(payload: PredictionRequest): Promise<PredictionResult> {
  return request<PredictionResult>("/predictions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
