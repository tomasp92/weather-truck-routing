import Autocomplete from '@mui/material/Autocomplete'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { usePlaceField } from '../hooks/usePlaceField'
import type { PlaceSearchStatus } from '../hooks/usePlaceSearch'
import type { Place } from '../types'

interface PlaceFieldProps {
  label: string
  value: Place | null
  error?: string
  onChange: (place: Place | null) => void
}

function emptyListMessage(status: PlaceSearchStatus, searching: boolean): string {
  if (status === 'failed') return 'The search failed. Try typing again.'
  if (searching) return 'No US places found'
  return 'Type a US city'
}

export function PlaceField({ label, value, error, onChange }: PlaceFieldProps) {
  const { text, options, status, searching, changeText } = usePlaceField(value, onChange)

  return (
    <Autocomplete
      options={options}
      value={value}
      onChange={(_, place) => onChange(place)}
      inputValue={text}
      onInputChange={(_, input, reason) => changeText(input, reason)}
      // The server already filtered the options.
      filterOptions={(all) => all}
      getOptionLabel={(place) => place.label}
      getOptionKey={(place) => `${place.lat},${place.lon}`}
      isOptionEqualToValue={(a, b) => a.lat === b.lat && a.lon === b.lon}
      loading={status === 'loading'}
      noOptionsText={emptyListMessage(status, searching)}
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
