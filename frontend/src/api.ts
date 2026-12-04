import { API_BASE_URL } from "./config";
import type {
  PredictionRequest,
  PredictionResult,
  PredictionStatus,
  ProvinceCollection,
  RainfallForecast,
  LithologyCollection,
  LocationAddress,
  RegionPredictionRequest,
  RegionPredictionResult,
  RegionScanProgress,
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

export function submitRegionPrediction(payload: RegionPredictionRequest, signal?: AbortSignal): Promise<RegionPredictionResult> {
  return request<RegionPredictionResult>("/predictions/regions", {
    method: "POST", body: JSON.stringify(payload), signal,
  });
}

export async function streamRegionPrediction(payload: RegionPredictionRequest,
  onProgress: (progress: RegionScanProgress) => void, signal?: AbortSignal): Promise<RegionPredictionResult> {
  const response = await fetch(`${API_BASE_URL}/predictions/regions/stream`, {
    method: "POST", headers: { "Content-Type": "application/json", Accept: "application/x-ndjson" },
    body: JSON.stringify(payload), signal,
  }).catch(error => {
    if (signal?.aborted) throw error;
    throw new ApiError("Không kết nối được backend để theo dõi tiến trình quét.");
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null) as ApiErrorBody | null;
    const detail = body?.detail;
    if (typeof detail === "string") throw new ApiError(detail);
    if (Array.isArray(detail)) throw new ApiError(detail.map(e => e.msg).join("; "));
    throw new ApiError(detail?.message ?? `Không quét được vùng (HTTP ${response.status}).`, detail?.code);
  }
  if (!response.body) throw new ApiError("Backend không trả luồng tiến trình quét.");
  const reader = response.body.getReader(), decoder = new TextDecoder();
  let pending = "";
  function consume(line: string): RegionPredictionResult | undefined {
    if (!line.trim()) return;
    let event: { type: string; data?: unknown; error?: { message?: string; code?: string } };
    try { event = JSON.parse(line); } catch { throw new ApiError("Tiến trình quét trả dữ liệu không hợp lệ."); }
    if (event.type === "progress") onProgress(event.data as RegionScanProgress);
    if (event.type === "error") throw new ApiError(event.error?.message ?? "Không hoàn tất được quét vùng.", event.error?.code);
    if (event.type === "result") return event.data as RegionPredictionResult;
  }
  try {
    while (true) {
      const { value, done } = await reader.read();
      pending += decoder.decode(value, { stream: !done });
      const lines = pending.split("\n");
      pending = lines.pop() ?? "";
      for (const line of lines) {
        const result = consume(line);
        if (result) return result;
      }
      if (done) {
        const result = consume(pending);
        if (result) return result;
        throw new ApiError("Kết nối quét bị gián đoạn trước khi nhận đủ kết quả. Hãy thử lại.");
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export function getLocationAddress(location: { longitude: number; latitude: number }, signal?: AbortSignal): Promise<LocationAddress> {
  const query = new URLSearchParams({ longitude: String(location.longitude), latitude: String(location.latitude) });
  return request<LocationAddress>(`/boundaries/location?${query}`, { signal });
}
