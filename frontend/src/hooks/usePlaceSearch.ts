import type { AutocompleteInputChangeReason } from '@mui/material/Autocomplete'
import { useState } from 'react'
import { useDebouncedCallback } from 'use-debounce'
import { searchPlaces } from '@/api'
import type { Place } from '@/types'
import { useLatestRequest } from '@/hooks/useLatestRequest'

const SEARCH_DELAY_MS = 250
const MIN_LENGTH = 2

export type PlaceSearchStatus = 'idle' | 'loading' | 'failed'

/** Searches places as the user types. */
export function usePlaceSearch() {
  const [query, setQuery] = useState('')
  const [options, setOptions] = useState<Place[]>([])
  const [status, setStatus] = useState<PlaceSearchStatus>('idle')
  const startRequest = useLatestRequest()

  function showOptions(places: Place[]) {
    setOptions(places)
    setStatus('idle')
  }

  const search = useDebouncedCallback(async (text: string) => {
    const signal = startRequest()
    try {
      showOptions(await searchPlaces(text, signal))
    } catch {
      if (!signal.aborted) setStatus('failed')
    }
  }, SEARCH_DELAY_MS)

  function changeQuery(input: string, reason: AutocompleteInputChangeReason) {
    // The text also changes when an option is chosen. That is not a search.
    const text = reason === 'input' ? input.trim() : ''
    setQuery(text)
    if (text.length >= MIN_LENGTH) {
      // From the first letter, or the pause before the search looks like "no results".
      setStatus('loading')
      void search(text)
    } else {
      setStatus('idle')
      search.cancel()
    }
  }

  const searching = query.length >= MIN_LENGTH

  return { options: searching ? options : [], status, searching, changeQuery }
}
