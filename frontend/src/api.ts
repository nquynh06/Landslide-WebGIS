import { API_BASE_URL } from "./config";
import type {
  PredictionRequest,
  PredictionResult,
  PredictionStatus,
  ProvinceCollection,
  RainfallForecast,
  LithologyCollection,
} from "./types";

interface ApiErrorBody {
  detail?: string | Array<{ loc?: Array<string | number>; msg?: string }> | {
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
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
        ...init?.headers,
      },
    });
  } catch {
    throw new ApiError("Không kết nối được backend. Kiểm tra BE đang chạy và cấu hình địa chỉ API.");
  }
  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new ApiError(`Backend trả phản hồi không hợp lệ (HTTP ${response.status}).`);
  }

  if (!response.ok) {
    const detail = (body as ApiErrorBody | null)?.detail;
    if (typeof detail === "string") throw new ApiError(detail);
    if (Array.isArray(detail)) {
      throw new ApiError(detail.map(error => `${error.loc?.slice(1).join(".") ?? "Đầu vào"}: ${error.msg ?? "không hợp lệ"}`).join("; "));
    }
    throw new ApiError(detail?.message ?? `Yêu cầu API thất bại (HTTP ${response.status}).`, detail?.code);
  }
  return body as T;
}

export function getProvinceBoundaries(): Promise<ProvinceCollection> {
  return request<ProvinceCollection>("/boundaries/provinces");
}

export function getStudyOutline(): Promise<ProvinceCollection> {
  return request<ProvinceCollection>("/boundaries/study-area");
}

export function getLithologyGeometry(): Promise<LithologyCollection> {
  return request<LithologyCollection>("/boundaries/lithology");
}

export function getPredictionStatus(): Promise<PredictionStatus> {
  return request<PredictionStatus>("/predictions/status");
}

export function getRainfallForecast(location: { longitude: number; latitude: number }, day: string, signal?: AbortSignal): Promise<RainfallForecast> {
  const query = new URLSearchParams({ longitude: String(location.longitude), latitude: String(location.latitude), prediction_date: day });
  return request<RainfallForecast>(`/rainfall/forecast?${query}`, { signal });
}

export function submitPrediction(payload: PredictionRequest): Promise<PredictionResult> {
  return request<PredictionResult>("/predictions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
