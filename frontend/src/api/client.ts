export const TOKEN_KEY = "rythu_mitra_token";
export const API_BASE = (import.meta as any).env?.VITE_API_BASE_URL || "";

export function getAuthToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setAuthToken(token: string | null) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore storage errors
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getAuthToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const url = path.startsWith("http") ? path : `${API_BASE}${path}`;
  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail)
        msg = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore json parse errors
    }
    throw new Error(msg);
  }
  return res.json();
}

export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  role: string;
  status: string;
  country: string;
  state: string;
  district: string;
  farm_size_tier: string;
  farming_type: string;
  main_crops: string[];
  preferred_language: string;
  experience_years: number;
  community_points: number;
  primary_farm_name: string;
  soil_type: string;
  badges: string[];
  member_since: string;
  joined_label: string;
  onboarding_completed: boolean;
  initials: string;
  stats?: {
    total_farm_area_ha: number;
    farms_count: number;
    crops_count: number;
    posts_count: number;
    comments_count: number;
    scans_count: number;
  };
}

export interface FarmItem {
  id: number;
  name: string;
  location: string;
  state: string;
  area_ha: number;
  farming_type: string;
  active_fields: number;
  status: string;
  progress_pct: number;
  soil_type: string;
}

export interface CropTimelineItem {
  icon: string;
  stage: string;
  date: string;
  current: boolean;
}

export interface CropItem {
  id: number;
  farm_id: number | null;
  name: string;
  variety: string;
  field_name: string;
  area_ha: number;
  planted_date: string;
  planted_days_ago: number;
  expected_harvest_date: string;
  days_to_harvest: number;
  growth_stage: string;
  growth_pct: number;
  health_status: string;
  health_score: number;
  expected_yield_t_ha: number;
  adjusted_yield_t_ha?: number;
  yield_delta_note: string;
  next_irrigation: string;
  last_fertilizer: string;
  timeline: CropTimelineItem[];
  live_telemetry?: {
    weather_source: string;
    temp_c: number;
    soil_moisture_pct: number;
    et0_mm: number;
    advisory: string;
    avg_solar_mj_m2?: number | null;
  };
}

export interface DiseaseScanItem {
  id: number;
  crop_id: number | null;
  crop_type: string;
  image_filename: string;
  image_url: string;
  file_size_label: string;
  disease_name: string;
  disease_category: string;
  severity: string;
  confidence_pct: number;
  status_summary: string;
  symptoms: string;
  treatment: string;
  prevention: string;
  created_at: string;
}

export interface SoilSampleItem {
  id: number;
  field_name: string;
  soil_type: string;
  tested_date: string;
  overall_score: number;
  condition_label: string;
  ph_level: number;
  nitrogen_mg_kg: number;
  phosphorus_mg_kg: number;
  potassium_mg_kg: number;
  moisture_pct: number;
  insight: string;
  report_filename: string;
  history_scores: { month: string; score: number }[];
}

export interface WeatherData {
  location: string;
  source?: string;
  updated_at?: string;
  date_label: string;
  temp_c: number;
  feels_like_c: number;
  high_c: number;
  low_c: number;
  condition: string;
  humidity_pct: number;
  wind_kmh: number;
  wind_dir: string;
  rain_chance_pct: number;
  rain_mm: string;
  uv_index: string;
  uv_note: string;
  sunrise: string;
  sunset: string;
  farming_score: number;
  condition_rating: string;
  advisory_title: string;
  advisory_body: string;
  soil_moisture_pct?: number;
  soil_temp_c?: number;
  et0_mm?: number;
  agro?: {
    source: string;
    avg_temp_c: number;
    avg_humidity_pct: number;
    rain_7d_mm: number;
    avg_solar_mj_m2: number;
    yield_factor: number;
  } | null;
  hourly: { time: string; temp: string; rain: string; icon: string }[];
  forecast_7d: {
    day: string;
    date?: string;
    condition: string;
    high: number;
    low: number;
    rain: string;
    rain_mm?: number;
  }[];
}

export interface LiveSoilTelemetry {
  source: string;
  location: string;
  soil_moisture_pct: number;
  soil_temp_c: number;
  et0_mm: number;
  soilgrids_ph?: number | null;
  soilgrids_nitrogen_g_kg?: number | null;
  soilgrids_organic_carbon_g_kg?: number | null;
  updated_at: string;
}

export interface MarketPriceItem {
  id: number;
  crop_name: string;
  category?: string;
  variety?: string;
  grade?: string;
  state?: string;
  district?: string;
  market_name: string;
  distance_km?: number | null;
  min_price?: number;
  min_price_display?: string;
  max_price?: number;
  max_price_display?: string;
  price: number;
  price_display: string;
  msp?: number | null;
  msp_display?: string | null;
  above_msp?: boolean | null;
  change_pct: number;
  change_display: string;
  trend_series: number[];
  arrival_date?: string;
  unit?: string;
}

export interface IndiaMarketLocations {
  states: string[];
  districts_by_state: Record<string, { district: string; market_name: string }[]>;
  categories: string[];
}

export interface ConversationItem {
  id: number;
  title: string;
  bucket: string;
  language: string;
  messages: { id: number; role: "user" | "assistant"; content: string }[];
}

export interface CalendarActivityItem {
  id: number;
  crop_id: number | null;
  title: string;
  category: string;
  field_name: string;
  activity_date: string;
  activity_time: string;
  status: string;
  notes: string;
}

export interface CommunityPostItem {
  id: number;
  author_name: string;
  author_initials: string;
  avatar_variant: number;
  group_name: string;
  time_label: string;
  content: string;
  image_variant: number;
  likes_count: number;
  comments_count: number;
  liked: boolean;
  comments: { id: number; author_name: string; content: string }[];
}

export const api = {
  // Auth & Profile
  login: (email: string, password: string) =>
    request<{ access_token: string; user: UserProfile }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  register: (payload: {
    full_name: string;
    email: string;
    phone: string;
    country: string;
    password: string;
  }) =>
    request<{ access_token: string; user: UserProfile }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  forgotPassword: (email: string, phone = "") =>
    request<{
      sent?: boolean;
      verified?: boolean;
      mode: string;
      reset_token?: string;
      message: string;
    }>("/api/v1/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email, phone }),
    }),
  resetPassword: (reset_token: string, new_password: string) =>
    request<{ reset: boolean; message: string }>("/api/v1/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ reset_token, new_password }),
    }),
  me: () => request<{ user: UserProfile }>("/api/v1/auth/me"),
  saveOnboarding: (payload: Record<string, unknown>) =>
    request<{ user: UserProfile }>("/api/v1/auth/onboarding", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  updateProfile: (payload: Record<string, unknown>) =>
    request<{ user: UserProfile }>("/api/v1/auth/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  // Dashboard, Farms, Crops
  dashboard: () => request<any>("/api/v1/dashboard"),
  farms: (q = "", statusFilter = "") =>
    request<{ farms: FarmItem[]; total_harvest_t?: number }>(
      `/api/v1/farms?q=${encodeURIComponent(q)}&status_filter=${encodeURIComponent(statusFilter)}`,
    ),
  createFarm: (payload: Record<string, unknown>) =>
    request<{ farm: FarmItem }>("/api/v1/farms", { method: "POST", body: JSON.stringify(payload) }),
  crops: (q = "", statusFilter = "") =>
    request<{ crops: CropItem[]; live_agro?: any }>(
      `/api/v1/crops?q=${encodeURIComponent(q)}&status_filter=${encodeURIComponent(statusFilter)}`,
    ),
  createCrop: (payload: Record<string, unknown>) =>
    request<{ crop: CropItem }>("/api/v1/crops", { method: "POST", body: JSON.stringify(payload) }),
  getCrop: (id: number) => request<{ crop: CropItem }>(`/api/v1/crops/${id}`),
  updateCrop: (id: number, payload: Record<string, unknown>) =>
    request<{ crop: CropItem }>(`/api/v1/crops/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  // Disease & Soil
  diseaseCatalog: () =>
    request<{
      crops: Array<{
        crop_type: string;
        disease_name: string;
        symptoms: string;
        prevention: string;
      }>;
      ai_provider?: string;
    }>("/api/v1/disease/catalog"),
  diseaseScans: (cropType = "", severity = "") =>
    request<{
      scans: DiseaseScanItem[];
      stats?: {
        total_scans: number;
        healthy_count: number;
        attention_count: number;
        high_risk_count: number;
        avg_confidence_pct: number;
      };
      ai_provider?: string;
    }>(
      `/api/v1/disease/scans?crop_type=${encodeURIComponent(cropType)}&severity=${encodeURIComponent(severity)}`,
    ),
  getDiseaseScan: (scanId: number) =>
    request<{ scan: DiseaseScanItem; ai_provider?: string }>(`/api/v1/disease/scans/${scanId}`),
  deleteDiseaseScan: (scanId: number) =>
    request<{ deleted: boolean; id: number }>(`/api/v1/disease/scans/${scanId}`, {
      method: "DELETE",
    }),
  analyzeDisease: (cropType: string, file?: File | null, language = "English", notes = "") => {
    const fd = new FormData();
    fd.append("crop_type", cropType);
    fd.append("language", language);
    if (notes.trim()) fd.append("notes", notes.trim());
    if (file) fd.append("image", file);
    return request<{ scan: DiseaseScanItem; ai_provider?: string }>("/api/v1/disease/analyze", {
      method: "POST",
      body: fd,
    });
  },
  soilSamples: () =>
    request<{ samples: SoilSampleItem[]; live_telemetry?: LiveSoilTelemetry | null }>(
      "/api/v1/soil/samples",
    ),
  createSoilSample: (payload: Record<string, unknown>) =>
    request<{ sample: SoilSampleItem }>("/api/v1/soil/samples", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  uploadSoilReport: (fieldName: string, file: File) => {
    const fd = new FormData();
    fd.append("field_name", fieldName);
    fd.append("report", file);
    return request<{ sample: SoilSampleItem }>("/api/v1/soil/upload", { method: "POST", body: fd });
  },

  // Weather & Markets
  weather: (location = "Warangal, India") =>
    request<{ locations: string[]; weather: WeatherData }>(
      `/api/v1/weather?location=${encodeURIComponent(location)}`,
    ),
  marketLocations: () => request<IndiaMarketLocations>("/api/v1/markets/locations"),
  markets: (
    country = "India",
    currency = "INR",
    state = "",
    district = "",
    category = "",
    q = "",
  ) =>
    request<any>(
      `/api/v1/markets?country=${encodeURIComponent(country)}&currency=${encodeURIComponent(currency)}&state=${encodeURIComponent(state)}&district=${encodeURIComponent(district)}&category=${encodeURIComponent(category)}&q=${encodeURIComponent(q)}`,
    ),
  createPriceAlert: (payload: Record<string, unknown>) =>
    request<any>("/api/v1/markets/alerts", { method: "POST", body: JSON.stringify(payload) }),

  // Assistant & Calendar
  conversations: () =>
    request<{ conversations: ConversationItem[]; ai_provider?: string }>(
      "/api/v1/assistant/conversations",
    ),
  createConversation: (title = "New farm advisory", language = "English") =>
    request<{ conversation: ConversationItem; ai_provider?: string }>(
      "/api/v1/assistant/conversations",
      {
        method: "POST",
        body: JSON.stringify({ title, language }),
      },
    ),
  sendChatMessage: (convId: number, content: string, language = "English") =>
    request<{ conversation: ConversationItem; ai_provider?: string }>(
      `/api/v1/assistant/conversations/${convId}/messages`,
      {
        method: "POST",
        body: JSON.stringify({ content, language }),
      },
    ),
  sendChatMediaMessage: (
    convId: number,
    content: string,
    language = "English",
    image?: File | null,
  ) => {
    const fd = new FormData();
    fd.append("content", content);
    fd.append("language", language);
    if (image) fd.append("image", image);
    return request<{ conversation: ConversationItem; ai_provider?: string }>(
      `/api/v1/assistant/conversations/${convId}/messages/media`,
      { method: "POST", body: fd },
    );
  },
  deleteConversation: (convId: number) =>
    request<{ deleted: boolean }>(`/api/v1/assistant/conversations/${convId}`, {
      method: "DELETE",
    }),
  activities: () => request<{ activities: CalendarActivityItem[] }>("/api/v1/calendar/activities"),
  createActivity: (payload: Record<string, unknown>) =>
    request<{ activity: CalendarActivityItem }>("/api/v1/calendar/activities", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateActivity: (id: number, payload: Record<string, unknown>) =>
    request<{ activity: CalendarActivityItem }>(`/api/v1/calendar/activities/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  // Community, Knowledge, Schemes, Notifications, Contact
  community: () => request<{ posts: CommunityPostItem[]; groups: any[] }>("/api/v1/community"),
  createPost: (content: string, group_name: string) =>
    request<{ post: CommunityPostItem }>("/api/v1/community/posts", {
      method: "POST",
      body: JSON.stringify({ content, group_name }),
    }),
  toggleLike: (postId: number) =>
    request<{ post: CommunityPostItem }>(`/api/v1/community/posts/${postId}/like`, {
      method: "POST",
    }),
  addComment: (postId: number, content: string) =>
    request<{ post: CommunityPostItem }>(`/api/v1/community/posts/${postId}/comments`, {
      method: "POST",
      body: JSON.stringify({ content }),
    }),
  knowledge: (q = "") =>
    request<{ articles: any[] }>(`/api/v1/knowledge?q=${encodeURIComponent(q)}`),
  schemes: (q = "") => request<any>(`/api/v1/schemes?q=${encodeURIComponent(q)}`),
  applyScheme: (id: number) => request<any>(`/api/v1/schemes/${id}/apply`, { method: "POST" }),
  notifications: () => request<any>("/api/v1/notifications"),
  markRead: (id: number) => request<any>(`/api/v1/notifications/${id}/read`, { method: "PATCH" }),
  markAllRead: () => request<any>("/api/v1/notifications/read-all", { method: "POST" }),
  submitContact: (payload: Record<string, unknown>) =>
    request<{ id: number; status: string; message: string }>("/api/v1/contact", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Admin
  adminOverview: () => request<any>("/api/v1/admin/overview"),
  adminUsers: (q = "", statusFilter = "") =>
    request<{ users: any[] }>(
      `/api/v1/admin/users?q=${encodeURIComponent(q)}&status_filter=${encodeURIComponent(statusFilter)}`,
    ),
  adminCreateUser: (payload: Record<string, unknown>) =>
    request<{ user: any }>("/api/v1/admin/users", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  adminUpdateUser: (id: number, status: string) =>
    request<any>(`/api/v1/admin/users/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  adminContent: (q = "", statusFilter = "") =>
    request<{ content: any[] }>(
      `/api/v1/admin/content?q=${encodeURIComponent(q)}&status_filter=${encodeURIComponent(statusFilter)}`,
    ),
  adminCreateContent: (payload: Record<string, unknown>) =>
    request<{ item: any }>("/api/v1/admin/content", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  adminUpdateContent: (id: number, status: string) =>
    request<any>(`/api/v1/admin/content/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  adminAnalytics: () => request<{ rows: any[] }>("/api/v1/admin/analytics"),
  downloadAdminCsv: async () => {
    const token = getAuthToken();
    const headers = new Headers();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    const res = await fetch(`${API_BASE}/api/v1/admin/export`, { headers });
    if (!res.ok) throw new Error(`Export failed (${res.status})`);
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "rythu-mitra-report.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};
