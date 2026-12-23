import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Paper from '@mui/material/Paper'
import Typography from '@mui/material/Typography'
import { useCallback, useEffect, useRef, useState } from 'react'
import { MapContainer, TileLayer } from 'react-leaflet'
import { ApiError, createPlan, getHeatmap, type FieldErrors } from './api'
import { CheckpointTable } from './components/CheckpointTable'
import { ForecastSlider } from './components/ForecastSlider'
import { HeatmapLayer } from './components/HeatmapLayer'
import { Legend } from './components/Legend'
import { RouteCard } from './components/RouteCard'
import { RouteLayers } from './components/RouteLayers'
import { TripForm } from './components/TripForm'
import type { Heatmap, Plan, TripRequest } from './types'

const US_CENTER: [number, number] = [39.5, -96]

export default function App() {
  const [plan, setPlan] = useState<Plan | null>(null)
  const [selectedId, setSelectedId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})

  const [heatmap, setHeatmap] = useState<Heatmap | null>(null)
  const [heatmapFailed, setHeatmapFailed] = useState(false)
  const [heatmapVisible, setHeatmapVisible] = useState(true)
  const [hour, setHour] = useState(0)

  const pending = useRef<AbortController>(null)

  const loadHeatmap = useCallback(async (planId: string, signal: AbortSignal) => {
    setHeatmap(null)
    setHeatmapFailed(false)
    try {
      setHeatmap(await getHeatmap(planId, signal))
    } catch {
      if (!signal.aborted) setHeatmapFailed(true)
    }
  }, [])

  /** Aborts whatever is still loading for the previous trip. */
  function startRequest() {
    pending.current?.abort()
    pending.current = new AbortController()
    return pending.current.signal
  }

  useEffect(() => () => pending.current?.abort(), [])

  async function submit(trip: TripRequest) {
    const signal = startRequest()
    setLoading(true)
    setError('')
    setFieldErrors({})
    try {
      const result = await createPlan(trip, signal)
      setPlan(result)
      setSelectedId(result.recommendation.route_id ?? result.routes[0].id)
      setHour(0)
      // Not awaited: the routes are useful before the heatmap arrives.
      void loadHeatmap(result.id, signal)
    } catch (reason) {
      if (signal.aborted) return
      setError(reason instanceof ApiError ? reason.message : 'Something went wrong.')
      if (reason instanceof ApiError) setFieldErrors(reason.fields)
    }
    setLoading(false)
  }

  const selected = plan?.routes.find((route) => route.id === selectedId)
  const timeZone = plan?.origin.timezone ?? 'UTC'

  return (
    <Box
      sx={{
        minHeight: '100dvh',
        height: { md: '100dvh' },
        display: 'flex',
        flexDirection: 'column',
        gap: 1.5,
        p: 1.5,
      }}
    >
      <Paper component="header" variant="outlined" sx={{ p: 2 }}>
        <Typography variant="h1" sx={{ mb: 1.5 }}>
          Weather-aware truck routing
        </Typography>
        <TripForm loading={loading} errors={fieldErrors} onSubmit={submit} />
        {error && (
          <Alert severity="error" sx={{ mt: 1.5 }}>
            {error}
          </Alert>
        )}
      </Paper>

      <Box
        component="main"
        sx={{
          flex: 1,
          minHeight: 0,
          display: 'grid',
          gap: 1.5,
          gridTemplateColumns: { xs: 'minmax(0, 1fr)', md: 'minmax(0, 1fr) 440px' },
        }}
      >
        <Paper
          variant="outlined"
          sx={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', minHeight: 0 }}
        >
          <Box sx={{ flex: 1, minHeight: { xs: 360, md: 0 } }}>
            <MapContainer center={US_CENTER} zoom={4} scrollWheelZoom>
              <TileLayer
                url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              />
              {heatmap && heatmapVisible && <HeatmapLayer heatmap={heatmap} hour={hour} />}
              {plan && <RouteLayers plan={plan} selectedId={selectedId} onSelect={setSelectedId} />}
            </MapContainer>
          </Box>
          <Box sx={{ px: 2, py: 1.5, borderTop: 1, borderColor: 'divider' }}>
            <Legend />
            {plan && (
              <Box sx={{ mt: 1 }}>
                <ForecastSlider
                  departure={plan.departure}
                  timeZone={timeZone}
                  hour={hour}
                  visible={heatmapVisible}
                  status={heatmapFailed ? 'failed' : heatmap ? 'ready' : 'loading'}
                  onHourChange={setHour}
                  onVisibleChange={setHeatmapVisible}
                  onRetry={() => loadHeatmap(plan.id, startRequest())}
                />
              </Box>
            )}
          </Box>
        </Paper>

        <Paper
          component="section"
          aria-label="Routes"
          variant="outlined"
          sx={{ p: 2, overflowY: 'auto', minHeight: 0 }}
        >
          {plan && selected ? (
            <PlanPanel
              plan={plan}
              selectedId={selectedId}
              onSelect={setSelectedId}
              timeZone={timeZone}
            />
          ) : (
            <Typography color="text.secondary">
              {loading
                ? 'Finding three routes and checking the weather along each one. This can take about 15 seconds.'
                : 'Enter a trip to compare three routes by the weather the truck will meet on each one.'}
            </Typography>
          )}
        </Paper>
      </Box>
    </Box>
  )
}

interface PlanPanelProps {
  plan: Plan
  selectedId: string
  timeZone: string
  onSelect: (id: string) => void
}

function PlanPanel({ plan, selectedId, timeZone, onSelect }: PlanPanelProps) {
  const { route_id: recommendedId, reason } = plan.recommendation
  const recommended = plan.routes.find((route) => route.id === recommendedId)
  const selected = plan.routes.find((route) => route.id === selectedId)!
  return (
    <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: 'minmax(0, 1fr)' }}>
      <Alert severity={recommended ? 'success' : 'error'}>
        <strong>{recommended ? `Take ${recommended.name}.` : 'Do not travel.'}</strong> {reason}
      </Alert>
      {plan.interval_miles !== plan.requested_interval_miles && (
        <Alert severity="info">
          This trip is long, so the weather was checked every {plan.interval_miles} miles.
        </Alert>
      )}
      {plan.routes.map((route) => (
        <RouteCard
          key={route.id}
          route={route}
          timeZone={timeZone}
          recommended={route.id === recommendedId}
          selected={route.id === selectedId}
          onSelect={onSelect}
        />
      ))}
      <Box>
        <Typography variant="h2" sx={{ mt: 1 }}>
          {selected.name}: weather at each arrival time
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          Times are local to {plan.origin.label}. Travel times by {plan.provider}, without rest stops.
        </Typography>
        <CheckpointTable route={selected} timeZone={timeZone} />
      </Box>
    </Box>
  )
}
