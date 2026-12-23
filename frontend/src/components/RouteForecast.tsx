import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import type { Plan, TruckRoute } from '@/types'
import { CheckpointTable } from '@/components/CheckpointTable'

interface RouteForecastProps {
  plan: Plan
  route: TruckRoute
}

export function RouteForecast({ plan, route }: RouteForecastProps) {
  return (
    <Box>
      <Typography variant="h2" sx={{ mt: 1 }}>
        {route.name}: weather at each arrival time
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
        Times are local to {plan.origin.label}. Travel times by {plan.provider}, without rest stops.
        Weather by {plan.weather_provider}.
      </Typography>
      <CheckpointTable route={route} timeZone={plan.origin.timezone} />
    </Box>
  )
}
