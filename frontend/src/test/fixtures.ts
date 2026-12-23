import type { Checkpoint, Heatmap, Place, Plan, TripRequest, TruckRoute } from '../types'

export const CHICAGO: Place = {
  label: 'Chicago, Illinois',
  lat: 41.85,
  lon: -87.65,
  timezone: 'America/Chicago',
}
export const DENVER: Place = {
  label: 'Denver, Colorado',
  lat: 39.74,
  lon: -104.98,
  timezone: 'America/Denver',
}

export const TRIP: TripRequest = {
  origin: CHICAGO,
  destination: DENVER,
  departure: '2026-12-24T08:00',
  load_lb: 42000,
  interval_miles: 25,
}

export const HEATMAP: Heatmap = {
  cell_height: 0.5,
  cell_width: 0.5,
  cells: [{ lat: 41, lon: -90, risk: Array(49).fill(0) }],
}

export function makeCheckpoint(changes: Partial<Checkpoint> = {}): Checkpoint {
  return {
    mile: 0,
    lat: 41.85,
    lon: -87.65,
    eta: '2026-12-24T14:00:00Z',
    wind_mph: 10,
    gust_mph: 15,
    rain_in_h: 0,
    snow_in_h: 0,
    risk: 0,
    wind_risk: 0,
    rain_risk: 0,
    snow_risk: 0,
    load_rule: null,
    ...changes,
  }
}

export function makeRoute(number: number, changes: Partial<TruckRoute> = {}): TruckRoute {
  return {
    id: `route-${number}`,
    name: `Route ${number}`,
    miles: 1000,
    duration_s: 60_000,
    arrival: '2026-12-25T06:40:00Z',
    geometry: [
      [41.85, -87.65],
      [39.74, -104.98],
    ],
    miles_by_risk: { LOW: 1000, MODERATE: 0, HIGH: 0, SEVERE: 0, NO_TRAVEL: 0 },
    average_risk: 0,
    max_risk: 0,
    viable: true,
    checkpoints: [makeCheckpoint()],
    ...changes,
  }
}

export function makePlan(changes: Partial<Plan> = {}): Plan {
  return {
    id: 'plan-1',
    origin: CHICAGO,
    destination: DENVER,
    departure: '2026-12-24T14:00:00Z',
    load_lb: 42000,
    interval_miles: 25,
    requested_interval_miles: 25,
    provider: 'OSRM (car)',
    weather_provider: 'Open-Meteo',
    routes: [makeRoute(1), makeRoute(2), makeRoute(3)],
    recommendation: { route_id: 'route-2', reason: 'It has fewer Severe miles.' },
    ...changes,
  }
}
