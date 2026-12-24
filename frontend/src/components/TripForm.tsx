import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import InputAdornment from '@mui/material/InputAdornment'
import MenuItem from '@mui/material/MenuItem'
import TextField from '@mui/material/TextField'
import type { FormEvent } from 'react'
import type { FieldErrors } from '@/api'
import { useTripForm } from '@/hooks/useTripForm'
import type { TripRequest } from '@/types'
import { PlaceField } from '@/components/PlaceField'

interface TripFormProps {
  loading: boolean
  errors: FieldErrors
  onSubmit: (trip: TripRequest) => void
}

const MAX_LOAD_LB = 80_000
const INTERVALS = [10, 25, 50]

export function TripForm({ loading, errors, onSubmit }: TripFormProps) {
  const {
    origin,
    destination,
    departure,
    load,
    intervalMiles,
    originError,
    destinationError,
    changeOrigin,
    changeDeparture,
    setDestination,
    setLoad,
    setIntervalMiles,
    buildTrip,
  } = useTripForm()

  function submit(event: FormEvent) {
    event.preventDefault()
    const trip = buildTrip()
    if (trip) onSubmit(trip)
  }

  return (
    <Box
      component="form"
      onSubmit={submit}
      sx={{
        display: 'grid',
        gap: 1.5,
        alignItems: 'start',
        gridTemplateColumns: {
          xs: '1fr',
          sm: '1fr 1fr',
          lg: 'minmax(0, 1.3fr) minmax(0, 1.3fr) minmax(0, 1.3fr) minmax(0, 0.9fr) minmax(0, 0.9fr) auto',
        },
      }}
    >
      <PlaceField
        label="Origin"
        value={origin}
        error={originError ?? errors.origin}
        onChange={changeOrigin}
      />
      <PlaceField
        label="Destination"
        value={destination}
        error={destinationError ?? errors.destination}
        onChange={setDestination}
      />
      <TextField
        label="Departure (origin's local time)"
        type="datetime-local"
        value={departure}
        onChange={(event) => changeDeparture(event.target.value)}
        error={!!errors.departure}
        helperText={errors.departure}
        slotProps={{ inputLabel: { shrink: true } }}
        size="small"
        required
      />
      <TextField
        label="Load weight"
        type="number"
        value={load}
        onChange={(event) => setLoad(event.target.value)}
        error={!!errors.load_lb}
        helperText={errors.load_lb}
        slotProps={{
          htmlInput: { min: 0, max: MAX_LOAD_LB, step: 'any' },
          input: { endAdornment: <InputAdornment position="end">lb</InputAdornment> },
        }}
        size="small"
        required
      />
      <TextField
        select
        label="Check weather every"
        value={intervalMiles}
        onChange={(event) => setIntervalMiles(Number(event.target.value))}
        size="small"
      >
        {INTERVALS.map((miles) => (
          <MenuItem key={miles} value={miles}>
            {miles} miles
          </MenuItem>
        ))}
      </TextField>
      <Button type="submit" variant="contained" loading={loading} sx={{ height: 40, px: 3 }}>
        Plan routes
      </Button>
    </Box>
  )
}
