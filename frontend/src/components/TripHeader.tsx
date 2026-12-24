import Alert from '@mui/material/Alert'
import Paper from '@mui/material/Paper'
import Typography from '@mui/material/Typography'
import type { FieldErrors } from '@/api'
import type { TripRequest } from '@/types'
import { TripForm } from '@/components/TripForm'

interface TripHeaderProps {
  serverWakingUp: boolean
  loading: boolean
  error: string
  fieldErrors: FieldErrors
  onSubmit: (trip: TripRequest) => void
}

export function TripHeader({
  serverWakingUp,
  loading,
  error,
  fieldErrors,
  onSubmit,
}: TripHeaderProps) {
  return (
    <Paper component="header" variant="outlined" sx={{ p: 2 }}>
      <Typography variant="h1" sx={{ mb: 1.5 }}>
        Weather-aware truck routing
      </Typography>
      <TripForm loading={loading || serverWakingUp} errors={fieldErrors} onSubmit={onSubmit} />
      {serverWakingUp && (
        <Alert severity="info" sx={{ mt: 1.5 }}>
          The free server was asleep and is waking up. This can take about a minute.
        </Alert>
      )}
      {error && (
        <Alert severity="error" sx={{ mt: 1.5 }}>
          {error}
        </Alert>
      )}
    </Paper>
  )
}
