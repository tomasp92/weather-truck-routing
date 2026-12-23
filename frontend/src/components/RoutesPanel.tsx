import Box from '@mui/material/Box'
import Paper from '@mui/material/Paper'
import Typography from '@mui/material/Typography'
import type { Plan } from '@/types'
import { Recommendation } from '@/components/Recommendation'
import { RouteCard } from '@/components/RouteCard'
import { RouteForecast } from '@/components/RouteForecast'

interface RoutesPanelProps {
  plan: Plan | null
  selectedId: string
  loading: boolean
  onSelect: (id: string) => void
}

/** The recommendation, the routes to compare, and the weather along the selected one. */
export function RoutesPanel({ plan, selectedId, loading, onSelect }: RoutesPanelProps) {
  const selected = plan?.routes.find((route) => route.id === selectedId)

  return (
    <Paper
      component="section"
      aria-label="Routes"
      variant="outlined"
      sx={{ p: 2, overflowY: 'auto', minHeight: 0 }}
    >
      {plan && selected ? (
        <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: 'minmax(0, 1fr)' }}>
          <Recommendation plan={plan} />
          {plan.routes.map((route) => (
            <RouteCard
              key={route.id}
              route={route}
              timeZone={plan.origin.timezone}
              recommended={route.id === plan.recommendation.route_id}
              selected={route.id === selectedId}
              onSelect={onSelect}
            />
          ))}
          <RouteForecast plan={plan} route={selected} />
        </Box>
      ) : (
        <Typography color="text.secondary">
          {loading
            ? 'Finding three routes and checking the weather along each one. This can take about 15 seconds.'
            : 'Enter a trip to compare three routes by the weather the truck will meet on each one.'}
        </Typography>
      )}
    </Paper>
  )
}
