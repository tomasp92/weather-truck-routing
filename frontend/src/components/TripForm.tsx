import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import InputAdornment from '@mui/material/InputAdornment'
import MenuItem from '@mui/material/MenuItem'
import TextField from '@mui/material/TextField'
import { useState, type FormEvent } from 'react'
import type { FieldErrors } from '../api'
import { nextFullHour, toLocalInput } from '../format'
import type { Place, TripRequest } from '../types'
import { PlaceField } from './PlaceField'

interface Props {
  loading: boolean
  errors: FieldErrors
  onSubmit: (trip: TripRequest) => void
}

const CHICAGO: Place = {
  label: 'Chicago, Illinois',
  lat: 41.85003,
  lon: -87.65005,
  timezone: 'America/Chicago',
}
const DENVER: Place = {
  label: 'Denver, Colorado',
  lat: 39.73915,
  lon: -104.9847,
  timezone: 'America/Denver',
}
const MAX_LOAD_LB = 80_000
const INTERVALS = [10, 25, 50]

export function TripForm({ loading, errors, onSubmit }: Props) {
  const [origin, setOrigin] = useState<Place | null>(CHICAGO)
  const [destination, setDestination] = useState<Place | null>(DENVER)
  const [departure, setDeparture] = useState(() => toLocalInput(nextFullHour(), CHICAGO.timezone))
  const [departureEdited, setDepartureEdited] = useState(false)
  const [load, setLoad] = useState('42000')
  const [interval, setInterval] = useState(25)

  function changeOrigin(place: Place | null) {
    setOrigin(place)
    // The time is local to the origin, so the default depends on it.
    if (place && !departureEdited) setDeparture(toLocalInput(nextFullHour(), place.timezone))
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!origin || !destination) return
    onSubmit({
      origin,
      destination,
      departure,
      load_lb: Number(load),
      interval_miles: interval,
    })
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
      <PlaceField label="Origin" value={origin} error={errors.origin} onChange={changeOrigin} />
      <PlaceField
        label="Destination"
        value={destination}
        error={errors.destination}
        onChange={setDestination}
      />
      <TextField
        label="Departure (origin's local time)"
        type="datetime-local"
        value={departure}
        onChange={(event) => {
          setDeparture(event.target.value)
          setDepartureEdited(true)
        }}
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
        value={interval}
        onChange={(event) => setInterval(Number(event.target.value))}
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
