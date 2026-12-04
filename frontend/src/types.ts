export interface ProvinceFeature {
  type: "Feature";
  id: string;
  geometry: {
    type: "Polygon" | "MultiPolygon";
    coordinates: unknown;
  };
  properties: {
    province: string;
  };
}

export interface ProvinceCollection {
  type: "FeatureCollection";
  features: ProvinceFeature[];
}

export interface LithologyCollection {
  type: "FeatureCollection";
  features: Array<{
    type: "Feature";
    id: string;
    geometry: ProvinceFeature["geometry"];
    properties: { litho_id: number | null; litho: string | null; xx: string | null };
  }>;
}

export interface PredictionStatus {
  status: "ready" | "unavailable";
  model_configured: boolean;
  gis_configured: boolean;
  runtime_configured: boolean;
  analysis_radius_m: 3500;
  prediction_scope: "susceptibility_with_input_rainfall";
  message: string;
}

export interface PredictionRequest {
  longitude: number;
  latitude: number;
  prediction_date: string;
  rain_24h_mm?: number;
  rainfall_source?: "manual" | "open_meteo_forecast";
  province: string;
}

export interface PredictionResult extends PredictionRequest {
  features: Record<string, number> | null;
  rain_24h_mm: number;
  rainfall_source: "manual" | "open_meteo_forecast";
  rainfall_forecast: RainfallForecast | null;
  analysis_radius_m: 3500;
  threshold: number | null;
  prediction_status: string;
  score: number | null;
  predicted_label: 0 | 1 | null;
  gis_coverage: number | null;
  prediction_scope: "susceptibility_with_input_rainfall";
  message: string;
}

export interface LocationAddress {
  longitude: number;
  latitude: number;
  province: string | null;
  district: string | null;
}

export interface RegionPredictionRequest {
  prediction_date: string;
  province: string | null;
  limit: number;
}

export interface RegionScanProgress {
  stage: "preparing" | "verifying" | "gis" | "rainfall" | "model" | "ranking";
  percent: number;
  completed: number;
  total: number;
  message: string;
}

export interface RegionPredictionPoint extends PredictionResult {
  rank: number;
  district: string | null;
}

export interface RegionPredictionResult {
  prediction_date: string;
  province: string | null;
  points: RegionPredictionPoint[];
  candidate_count: number;
  evaluated_count: number;
  skipped_count: number;
  grid_spacing_m: number;
  min_separation_m: number;
  analysis_radius_m: 3500;
  message: string;
}

export interface RainfallForecast {
  longitude: number;
  latitude: number;
  prediction_date: string;
  rain_24h_mm: number;
  source: "open_meteo_forecast";
  provider: "Open-Meteo";
  weather_model: "ecmwf_ifs";
  timezone: "Asia/Ho_Chi_Minh";
  window_start: string;
  window_end: string;
  fetched_at: string;
  grid_longitude: number;
  grid_latitude: number;
  spatial_aggregation: "forecast_grid_cell";
}
