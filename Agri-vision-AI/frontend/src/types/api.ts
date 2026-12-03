export type Role =
  | "SUPER_ADMIN"
  | "AGRICULTURAL_ADMIN"
  | "AGRICULTURAL_EXPERT"
  | "FARMER"
  | "RESEARCHER";

export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  display_name: string;
  role: Role;
  role_display: string;
  phone: string;
  address: string;
  district: string;
  state: string;
  country: string;
  postal_code: string;
  profile_image: string | null;
  is_active?: boolean;
  is_verified: boolean;
  date_joined: string;
  last_login: string | null;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Crop {
  id: number;
  name: string;
  scientific_name: string;
  category: string;
  season: string;
  duration_days: number | null;
  ideal_temperature_min: number | null;
  ideal_temperature_max: number | null;
  ideal_rainfall_min: number | null;
  ideal_rainfall_max: number | null;
  ideal_ph_min: number | null;
  ideal_ph_max: number | null;
  nitrogen_requirement: number | null;
  phosphorus_requirement: number | null;
  potassium_requirement: number | null;
  water_requirement_mm: number | null;
  description: string;
  is_active: boolean;
}

export interface Farm {
  id: number;
  owner: number;
  owner_name: string;
  owner_email: string;
  name: string;
  location_name: string;
  latitude: string | null;
  longitude: string | null;
  area_hectares: string;
  soil_type: string;
  soil_type_display: string;
  irrigation_type: string;
  irrigation_type_display: string;
  water_source: string;
  ownership_type: string;
  established_date: string | null;
  is_active: boolean;
  notes: string;
  crop_count: number;
  created_at: string;
  updated_at: string;
}

export interface FarmerProfile {
  id: number;
  user: number;
  username: string;
  email: string;
  display_name: string;
  full_name: string;
  date_of_birth: string | null;
  gender: string;
  phone: string;
  village: string;
  district: string;
  state: string;
  country: string;
  address: string;
  experience_years: number;
  primary_crop: string;
  bio: string;
  is_verified: boolean;
  farm_count: number;
}

export interface MonthlyFinance {
  month: string;
  expenses: number;
  revenue: number;
}

export interface DashboardData {
  scope: string;
  farms: {
    count: number;
    total_area_hectares: number;
  };
  financials: {
    expenses: number;
    revenue: number;
    profit: number;
    monthly: MonthlyFinance[];
  };
  activity: {
    crop_recommendations: number;
    disease_detections: number;
    diseased_leaf_detections: number;
    yield_predictions: number;
    soil_tests: number;
    weather_snapshots: number;
    irrigation_plans: number;
    unread_notifications: number;
  };
  averages: {
    yield_prediction: number;
    leaf_confidence: number;
  };
  crop_distribution: Array<{ name: string; count: number }>;
  disease_distribution: Array<{ disease_name: string; count: number }>;
  recent: {
    disease_detections: Array<{
      id: number;
      crop_name: string;
      disease_name: string;
      confidence: number;
      is_healthy: boolean | null;
      created_at: string;
    }>;
    yield_predictions: Array<{
      id: number;
      crop_name: string;
      year: number;
      predicted_yield: number;
      unit: string;
      created_at: string;
    }>;
    crop_recommendations: Array<{
      id: number;
      recommended_crop: string;
      confidence: number;
      created_at: string;
    }>;
  };
  platform: {
    total_users: number | null;
  };
}

export interface ModelMetrics {
  [key: string]: unknown;
}

export interface MLModel {
  id: number;
  name: string;
  version: string;
  task: string;
  task_display: string;
  algorithm: string;
  artifact_path: string;
  preprocessor_path: string;
  label_encoder_path: string;
  metrics: ModelMetrics;
  dataset_info: Record<string, unknown>;
  features: string[];
  metadata: Record<string, unknown>;
  status: string;
  status_display: string;
  is_active: boolean;
  trained_at: string | null;
  description: string;
  created_at: string;
  updated_at: string;
}

export interface MLModelSummary {
  total_models: number;
  active_models: number;
  by_task: Array<{ task: string; models: number; active: number }>;
  predictions: number;
  failed_predictions: number;
}

export interface TopPrediction {
  crop?: string;
  label?: string;
  confidence: number;
}

export interface CropRecommendation {
  id: number;
  user: number;
  farm: number | null;
  farm_name: string | null;
  model: number;
  model_name: string;
  model_version: string;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  temperature: number;
  humidity: number;
  soil_ph: number;
  rainfall: number;
  recommended_crop: string;
  confidence: number;
  confidence_percent: number;
  top_predictions: TopPrediction[];
  input_factors: Array<{ feature: string; importance: number; importance_percent: number }>;
  explanation: string;
  created_at: string;
  model_details?: {
    name: string;
    version: string;
    algorithm: string;
    metrics: ModelMetrics;
  };
}

export interface DiseaseDetection {
  id: number;
  user: number;
  farm: number | null;
  farm_name: string | null;
  crop: number | null;
  crop_name_display: string | null;
  model: number | null;
  model_name: string | null;
  model_version: string | null;
  image: string;
  image_url: string | null;
  status: string;
  predicted_label: string;
  crop_name: string;
  disease_name: string;
  confidence: number;
  confidence_percent: number;
  is_healthy: boolean | null;
  top_predictions: TopPrediction[];
  recommendations: string[];
  error_message: string;
  completed_at: string | null;
  created_at: string;
  model_details?: {
    name: string;
    version: string;
    algorithm: string;
    metrics: ModelMetrics;
  };
}

export interface YieldPrediction {
  id: number;
  user: number;
  farm: number | null;
  farm_name: string | null;
  crop: number | null;
  crop_display: string | null;
  model: number | null;
  model_name: string | null;
  model_version: string | null;
  crop_name: string;
  season: string;
  state: string;
  year: number;
  area_hectares: number;
  rainfall: number;
  temperature: number;
  humidity: number;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  soil_ph: number;
  fertilizer: number;
  pesticide: number;
  historical_yield: number | null;
  predicted_yield: number;
  unit: string;
  confidence_low: number | null;
  confidence_high: number | null;
  features_used: Record<string, unknown>;
  model_metrics: ModelMetrics;
  created_at: string;
  model_details?: {
    name: string;
    version: string;
    algorithm: string;
    metrics: ModelMetrics;
  };
}

export interface SoilTest {
  id: number;
  user: number;
  user_display: string;
  farm: number;
  farm_name: string;
  sampled_on: string;
  source: string;
  source_display: string;
  lab_name: string;
  soil_ph: number;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  organic_carbon: number | null;
  moisture_percent: number | null;
  electrical_conductivity: number | null;
  assessment: {
    overall_score?: number;
    findings?: string[];
    ph?: { value: number; status: string; guidance: string };
    nutrients?: Record<string, { value: number; status: string; guidance: string }>;
    organic_carbon?: { value: number | null; status: string; guidance: string };
    disclaimer?: string;
  };
  fertilizer_support: Record<string, unknown>;
  notes: string;
  created_at: string;
}

export interface IrrigationRecommendation {
  id: number;
  user: number;
  farm: number;
  farm_name: string;
  crop: number | null;
  crop_name: string | null;
  crop_stage: string;
  soil_moisture_percent: number;
  temperature_c: number;
  rainfall_mm: number;
  area_hectares: number;
  reference_et0_mm_day: number;
  crop_coefficient: number;
  net_water_requirement_mm: number;
  recommended_total_liters: number;
  recommended_liters_per_hectare: number;
  frequency_days: number;
  schedule: Array<{ date: string; liters: number; millimeters: number; note: string }>;
  water_usage_liters: number;
  notes: string;
  created_at: string;
}

export interface FertilizerRecommendation {
  id: number;
  user: number;
  farm: number;
  farm_name: string;
  crop: number | null;
  crop_name: string | null;
  soil_test: number | null;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  soil_ph: number;
  area_hectares: number;
  deficiencies: Array<{ nutrient: string; status: string; current: number; target: number }>;
  recommendations: string[];
  estimated_quantities: Record<string, unknown>;
  disclaimer: string;
  is_lab_confirmed: boolean;
  created_at: string;
}

export interface Expense {
  id: number;
  user: number;
  farm: number | null;
  farm_name: string | null;
  crop: number | null;
  crop_name: string | null;
  category: string;
  category_display: string;
  season: string;
  expense_date: string;
  amount: string;
  description: string;
  quantity: number | null;
  unit: string;
  vendor: string;
  created_at: string;
}

export interface Revenue {
  id: number;
  user: number;
  farm: number | null;
  farm_name: string | null;
  crop: number | null;
  crop_name: string | null;
  season: string;
  revenue_date: string;
  quantity: number;
  unit: string;
  unit_price: string;
  amount: string;
  buyer: string;
  notes: string;
  created_at: string;
}

export interface FinanceSummary {
  expense_total: string;
  revenue_total: string;
  profit: string;
  by_category: Array<{ category: string; total: string }>;
  monthly: Array<{ month: string; expenses: string | number; revenue: string | number }>;
}

export interface Notification {
  id: number;
  user: number;
  user_display: string;
  title: string;
  message: string;
  notification_type: string;
  notification_type_display: string;
  action_url: string;
  is_read: boolean;
  read_at: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface WeatherSnapshot {
  id: number;
  user: number;
  farm: number;
  farm_name: string;
  source: string;
  is_sample_data: boolean;
  data_status: string;
  temperature_c: number;
  humidity_percent: number;
  rainfall_mm: number;
  wind_speed_ms: number | null;
  condition: string;
  forecast: Array<{
    date: string;
    temperature_min_c: number;
    temperature_max_c: number;
    humidity_percent: number;
    rainfall_mm: number;
    condition: string;
    is_sample_data: boolean;
  }>;
  alerts: Array<{ type: string; severity: string; message: string }>;
  insights: string[];
  fetched_at: string;
  created_at: string;
}

export interface FarmDashboard {
  farm: Farm;
  crop_history: Array<{
    id: number;
    farm: number;
    farm_name: string;
    crop: number;
    crop_name: string;
    crop_category: string;
    season: string;
    year: number;
    area_hectares: string;
    yield_amount: string | null;
    production_amount: string | null;
    notes: string;
    created_at: string;
  }>;
  soil_tests: Array<{
    id: number;
    sampled_on: string;
    soil_ph: number;
    nitrogen: number;
    phosphorus: number;
    potassium: number;
    source: string;
    source_label: string;
  }>;
  expenses: Array<{
    id: number;
    category: string;
    amount: string;
    expense_date: string;
  }>;
  revenue: Array<{
    id: number;
    amount: string;
    revenue_date: string;
  }>;
}

export interface AuditLog {
  id: number;
  user: number | null;
  user_display: string;
  action: string;
  action_display: string;
  method: string;
  path: string;
  status_code: number | null;
  entity_type: string;
  entity_id: string;
  description: string;
  ip_address: string | null;
  created_at: string;
}

export interface PredictionLog {
  id: number;
  model: number | null;
  model_name: string | null;
  task: string;
  user: number | null;
  user_display: string;
  input_data: Record<string, unknown>;
  output_data: Record<string, unknown>;
  latency_ms: number | null;
  success: boolean;
  error_message: string;
  created_at: string;
}
