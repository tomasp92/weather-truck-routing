import Autocomplete, { type AutocompleteInputChangeReason } from '@mui/material/Autocomplete'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useState } from 'react'
import { type PlaceSearchStatus, usePlaceSearch } from '../hooks/usePlaceSearch'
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
  const [text, setText] = useState(value?.label ?? '')
  const { options, status, searching, changeQuery } = usePlaceSearch()

  function changeText(input: string, reason: AutocompleteInputChangeReason) {
    // MUI asks to empty the text when there is no place. The user is still typing it.
    if (reason === 'reset') return
    setText(input)
    changeQuery(input, reason)
    // The text no longer names the chosen place, so the form must not send it.
    if (reason === 'input' && value) onChange(null)
  }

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
