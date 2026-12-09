// Client of the NAR API (S09). Every call is a GET on the one door; nothing talks to a database.
export const API = (import.meta.env.VITE_API as string | undefined) ?? "http://127.0.0.1:8000";

export type RiskClass = "high" | "elevated" | "low";

export interface Drivers {
  days_since_rain: number | null;
  vpd_max: number | null;
  wind_max: number | null;
  t_max: number | null;
  t_max_anom: number | null;
  rh_min: number | null;
  fire_7d: number | null;
  nb_fire_3d: number | null;
}

export interface CellProps {
  cell_id: string;
  governorate: string;
  risk: number;
  rank: number;
  risk_class: RiskClass;
  observed_fire: number;
  climatology: number | null;
  lat: number;
  lon: number;
  drivers: Partial<Drivers>;
}

export interface Feature<P, G = { type: string; coordinates: unknown }> {
  type: "Feature";
  geometry: G;
  properties: P;
}

export interface RiskDay {
  date: string;
  n: number;
  features: Feature<CellProps, { type: "Polygon"; coordinates: number[][][] }>[];
}

export interface FireProps {
  cell_id: string;
  date: string;
  n_det: number;
  frp_sum: number;
  event_id: string;
  governorate: string;
}

export interface FiresDay {
  date: string;
  n: number;
  features: Feature<FireProps, { type: "Point"; coordinates: [number, number] }>[];
}

export interface UnitProps {
  unit_id: string;
  home_region: string;
  base_name: string;
  status: string;
  cell_id: string | null;
  km_from_base: number;
  base: [number, number];
}

export interface DecisionsDay {
  date: string;
  strategy: string;
  features: Feature<UnitProps, { type: "Point"; coordinates: [number, number] }>[];
}

export interface AgentMessage {
  msg_id: string;
  ts: string;
  sim_date: string | null;
  run: string;
  sender: string;
  receiver: string;
  performative: string;
  conversation_id?: string;
  content: Record<string, unknown> & { type?: string };
}

export interface SeasonDay {
  date: string;
  fires: number;
  fires_in_high: number;
}

export interface BacktestRow {
  strategy: string;
  fires: "all" | "new_ignitions";
  n: number;
  covered_20km_pct: number;
  ci95_low: number;
  ci95_high: number;
  mean_km?: number;
  vs_FIXED?: string; // paired gain in points with its 95 % interval, e.g. "+18.5 [8.4, 28.3]"
  vs_CLIMATOLOGY?: string;
}

export interface Backtest {
  label: string;
  period: { start: string; end: string };
  rows: BacktestRow[];
}

export interface Health {
  status: string;
  risk_days: { first: string; last: string };
  model: { _id: string; split_name: string } | null;
}

async function get<T>(path: string, signal?: AbortSignal): Promise<T> {
  const r = await fetch(API + path, { signal });
  if (!r.ok) throw new Error(`${path} → ${r.status}`);
  return (await r.json()) as T;
}

export interface DayData {
  risk: RiskDay;
  fires: FiresDay;
  decisions: DecisionsDay | null;
  messages: AgentMessage[];
}

const cache = new Map<string, Promise<DayData>>();

/** Everything the screen shows for one day, cached so the replay never waits twice. */
export function loadDay(date: string): Promise<DayData> {
  let p = cache.get(date);
  if (!p) {
    p = Promise.all([
      get<RiskDay>(`/risk?date=${date}`),
      get<FiresDay>(`/fires?date=${date}`),
      get<DecisionsDay>(`/decisions?date=${date}&strategy=NAR`).catch(() => null),
      get<{ messages: AgentMessage[] }>(`/messages?date=${date}&run=NAR&limit=400`).then((m) => m.messages),
    ]).then(([risk, fires, decisions, messages]) => ({ risk, fires, decisions, messages }));
    p.catch(() => cache.delete(date));
    cache.set(date, p);
  }
  return p;
}

export const loadHealth = () => get<Health>("/health");
export const loadSeason = (start: string, end: string) =>
  get<{ days: SeasonDay[] }>(`/season?start=${start}&end=${end}`).then((s) => s.days);
export const loadBacktest = () => get<Backtest>("/backtest");
