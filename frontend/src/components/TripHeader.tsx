import Alert from '@mui/material/Alert'
import Paper from '@mui/material/Paper'
import Typography from '@mui/material/Typography'
import type { FieldErrors } from '@/api'
import type { TripRequest } from '@/types'
import { TripForm } from '@/components/TripForm'

interface TripHeaderProps {
  loading: boolean
  error: string
  fieldErrors: FieldErrors
  onSubmit: (trip: TripRequest) => void
}

export function TripHeader({ loading, error, fieldErrors, onSubmit }: TripHeaderProps) {
  return (
    <Paper component="header" variant="outlined" sx={{ p: 2 }}>
      <Typography variant="h1" sx={{ mb: 1.5 }}>
        Weather-aware truck routing
      </Typography>
      <TripForm loading={loading} errors={fieldErrors} onSubmit={onSubmit} />
      {error && (
        <Alert severity="error" sx={{ mt: 1.5 }}>
          {error}
        </Alert>
      )}
    </Paper>
  )
}
