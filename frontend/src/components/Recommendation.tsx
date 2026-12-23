import Alert from '@mui/material/Alert'
import type { Plan } from '../types'

interface RecommendationProps {
  plan: Plan
}

export function Recommendation({ plan }: RecommendationProps) {
  const { route_id: recommendedId, reason } = plan.recommendation
  const recommended = plan.routes.find((route) => route.id === recommendedId)

  return (
    <>
      <Alert severity={recommended ? 'success' : 'error'}>
        <strong>{recommended ? `Take ${recommended.name}.` : 'Do not travel.'}</strong> {reason}
      </Alert>
      {plan.interval_miles !== plan.requested_interval_miles && (
        <Alert severity="info">
          This trip is long, so the weather was checked every {plan.interval_miles} miles.
        </Alert>
      )}
    </>
  )
}
