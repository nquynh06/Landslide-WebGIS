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
  rain_24h_mm: number;
  province: string;
}

export interface PredictionResult extends PredictionRequest {
  analysis_radius_m: 3500;
  threshold: number | null;
  prediction_status: string;
  score: number | null;
  predicted_label: 0 | 1 | null;
  gis_coverage: number | null;
  prediction_scope: "susceptibility_with_input_rainfall";
  message: string;
}
