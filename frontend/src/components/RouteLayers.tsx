import { memo, useEffect } from 'react'
import { CircleMarker, Polyline, Popup, Tooltip, useMap } from 'react-leaflet'
import { formatTime } from '../format'
import { RISKS } from '../risk'
import type { Checkpoint, Plan, TruckRoute } from '../types'

interface Props {
  plan: Plan
  selectedId: string
  onSelect: (id: string) => void
}

/** The routes and their checkpoints. Memoized: the slider must not redraw them. */
export const RouteLayers = memo(function RouteLayers({ plan, selectedId, onSelect }: Props) {
  const map = useMap()

  useEffect(() => {
    map.fitBounds(
      plan.routes.flatMap((route) => route.geometry),
      { padding: [30, 30] },
    )
  }, [map, plan])

  // The selected route goes last, so it is drawn on top.
  const ordered = [...plan.routes].sort(
    (a, b) => Number(a.id === selectedId) - Number(b.id === selectedId),
  )
  return ordered.map((route) => (
    <RouteLayer
      // Leaflet stacks by insertion, so a change of selection has to re-insert.
      key={`${plan.id}-${route.id}-${route.id === selectedId}`}
      route={route}
      selected={route.id === selectedId}
      timeZone={plan.origin.timezone}
      onSelect={onSelect}
    />
  ))
})

interface RouteLayerProps {
  route: TruckRoute
  selected: boolean
  timeZone: string
  onSelect: (id: string) => void
}

function RouteLayer({ route, selected, timeZone, onSelect }: RouteLayerProps) {
  const select = { click: () => onSelect(route.id) }
  return (
    <>
      <Polyline
        positions={route.geometry}
        pathOptions={{ color: '#fff', weight: selected ? 9 : 6, opacity: 0.9 }}
        eventHandlers={select}
      />
      <Polyline
        positions={route.geometry}
        pathOptions={{ color: selected ? '#17324d' : '#8496a7', weight: selected ? 5 : 3 }}
        eventHandlers={select}
      >
        <Tooltip
          permanent
          direction="top"
          position={route.geometry[Math.floor(route.geometry.length / 2)]}
          className={selected ? 'route-label selected' : 'route-label'}
        >
          {route.name}
        </Tooltip>
      </Polyline>
      {route.checkpoints.map((point) => (
        <CircleMarker
          key={point.mile}
          center={[point.lat, point.lon]}
          radius={selected ? 6 : 3.5}
          pathOptions={{
            color: '#fff',
            weight: selected ? 1.5 : 1,
            fillColor: RISKS[point.risk].color,
            fillOpacity: 1,
          }}
          eventHandlers={select}
        >
          {selected && (
            <Popup>
              <CheckpointDetails point={point} timeZone={timeZone} />
            </Popup>
          )}
        </CircleMarker>
      ))}
    </>
  )
}

interface CheckpointDetailsProps {
  point: Checkpoint
  timeZone: string
}

function CheckpointDetails({ point, timeZone }: CheckpointDetailsProps) {
  const conditions = [
    ['Wind', `${Math.round(point.wind_mph)} mph`, point.wind_risk],
    ['Rain', `${point.rain_in_h.toFixed(2)} in/h`, point.rain_risk],
    ['Snow', `${point.snow_in_h.toFixed(2)} in/h`, point.snow_risk],
  ] as const
  return (
    <div style={{ minWidth: 190, lineHeight: 1.5 }}>
      <strong>
        Mile {Math.round(point.mile)} · {RISKS[point.risk].label} risk
      </strong>
      <div>ETA {formatTime(point.eta, timeZone)}</div>
      {conditions.map(([name, value, risk]) => (
        <div key={name}>
          {name}: {value} ({RISKS[risk].label})
        </div>
      ))}
      {point.gust_mph !== null && <div>Gusts: {Math.round(point.gust_mph)} mph (not scored)</div>}
      {point.load_rule && <div>Raised by load: {point.load_rule}</div>}
    </div>
  )
}
