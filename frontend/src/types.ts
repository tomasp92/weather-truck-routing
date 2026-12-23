export type RiskLevel = 0 | 1 | 2 | 3 | 4

export interface Place {
  label: string
  detail?: string
  lat: number
  lon: number
  timezone: string
}

export interface TripRequest {
  origin: Place
  destination: Place
  /** Wall-clock time at the origin: "2026-12-24T08:00" */
  departure: string
  load_lb: number
  interval_miles: number
}

export interface Checkpoint {
  mile: number
  lat: number
  lon: number
  eta: string
  wind_mph: number
  gust_mph: number | null
  rain_in_h: number
  snow_in_h: number
  risk: RiskLevel
  wind_risk: RiskLevel
  rain_risk: RiskLevel
  snow_risk: RiskLevel
  load_rule: string | null
}

export type RiskName = 'LOW' | 'MODERATE' | 'HIGH' | 'SEVERE' | 'NO_TRAVEL'

export interface TruckRoute {
  id: string
  name: string
  miles: number
  duration_s: number
  arrival: string
  geometry: [number, number][]
  miles_by_risk: Record<RiskName, number>
  average_risk: number
  max_risk: RiskLevel
  viable: boolean
  checkpoints: Checkpoint[]
}

export interface Plan {
  id: string
  origin: Place
  destination: Place
  departure: string
  load_lb: number
  interval_miles: number
  requested_interval_miles: number
  provider: string
  weather_provider: string
  routes: TruckRoute[]
  recommendation: { route_id: string | null; reason: string }
}

export interface Heatmap {
  cell_height: number
  cell_width: number
  cells: { lat: number; lon: number; risk: (RiskLevel | null)[] }[]
}
