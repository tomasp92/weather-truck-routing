import Autocomplete from '@mui/material/Autocomplete'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useEffect, useState } from 'react'
import { searchPlaces } from '../api'
import type { Place } from '../types'

interface Props {
  label: string
  value: Place | null
  error?: string
  onChange: (place: Place | null) => void
}

const SEARCH_DELAY_MS = 250

export function PlaceField({ label, value, error, onChange }: Props) {
  const [query, setQuery] = useState('')
  const [options, setOptions] = useState<Place[]>([])
  const [status, setStatus] = useState<'idle' | 'loading' | 'failed'>('idle')

  const text = query.trim()
  const shouldSearch = text.length >= 2 && text !== value?.label

  useEffect(() => {
    if (!shouldSearch) return
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      setStatus('loading')
      try {
        setOptions(await searchPlaces(text, controller.signal))
        setStatus('idle')
      } catch {
        if (!controller.signal.aborted) setStatus('failed')
      }
    }, SEARCH_DELAY_MS)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [text, shouldSearch])

  return (
    <Autocomplete
      options={shouldSearch ? options : []}
      value={value}
      onChange={(_, place) => onChange(place)}
      onInputChange={(_, input) => setQuery(input)}
      // The server already filtered the options.
      filterOptions={(all) => all}
      getOptionLabel={(place) => place.label}
      getOptionKey={(place) => `${place.lat},${place.lon}`}
      isOptionEqualToValue={(a, b) => a.lat === b.lat && a.lon === b.lon}
      loading={status === 'loading'}
      noOptionsText={
        status === 'failed'
          ? 'The search failed. Try typing again.'
          : shouldSearch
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
