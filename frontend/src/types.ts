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
