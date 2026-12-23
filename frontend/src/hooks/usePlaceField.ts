import type { AutocompleteInputChangeReason } from '@mui/material/Autocomplete'
import { useState } from 'react'
import type { Place } from '@/types'
import { usePlaceSearch } from '@/hooks/usePlaceSearch'

/** The text of a place field, kept in step with the chosen place and the search. */
export function usePlaceField(place: Place | null, onChange: (place: Place | null) => void) {
  const [text, setText] = useState(place?.label ?? '')
  const { options, status, searching, changeQuery } = usePlaceSearch()

  function changeText(input: string, reason: AutocompleteInputChangeReason) {
    // MUI asks to empty the text when there is no place. The user is still typing it.
    if (reason === 'reset') return
    setText(input)
    changeQuery(input, reason)
    // The text no longer names the chosen place, so the form must not send it.
    if (reason === 'input' && place) onChange(null)
  }

  return { text, options, status, searching, changeText }
}
