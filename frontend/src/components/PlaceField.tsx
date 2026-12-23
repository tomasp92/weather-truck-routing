import Autocomplete from '@mui/material/Autocomplete'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { usePlaceSearch } from '../hooks/usePlaceSearch'
import type { Place } from '../types'

interface PlaceFieldProps {
  label: string
  value: Place | null
  error?: string
  onChange: (place: Place | null) => void
}

export function PlaceField({ label, value, error, onChange }: PlaceFieldProps) {
  const { options, status, searching, changeQuery } = usePlaceSearch()

  return (
    <Autocomplete
      options={options}
      value={value}
      onChange={(_, place) => onChange(place)}
      onInputChange={(_, input, reason) => changeQuery(input, reason)}
      // The server already filtered the options.
      filterOptions={(all) => all}
      getOptionLabel={(place) => place.label}
      getOptionKey={(place) => `${place.lat},${place.lon}`}
      isOptionEqualToValue={(a, b) => a.lat === b.lat && a.lon === b.lon}
      loading={status === 'loading'}
      noOptionsText={
        status === 'failed'
          ? 'The search failed. Try typing again.'
          : searching
            ? 'No US places found'
            : 'Type a US city'
      }
      renderOption={({ key, ...props }, place) => (
        <li key={key} {...props}>
          <span>
            {place.label}
            {place.detail && (
              <Typography component="span" variant="body2" color="text.secondary">
                {' '}
                · {place.detail}
              </Typography>
            )}
          </span>
        </li>
      )}
      renderInput={(params) => (
        <TextField {...params} label={label} required error={!!error} helperText={error} />
      )}
      size="small"
      fullWidth
    />
  )
}
