import { useEffect, useState } from 'react'
import { searchPlaces } from '../api'
import type { Place } from '../types'

const SEARCH_DELAY_MS = 250

/** Searches places as the user types, once they pause (debounced). */
export function usePlaceSearch(selected: Place | null) {
  const [query, setQuery] = useState('')
  const [options, setOptions] = useState<Place[]>([])
  const [status, setStatus] = useState<'idle' | 'loading' | 'failed'>('idle')

  const text = query.trim()
  const shouldSearch = text.length >= 2 && text !== selected?.label

  useEffect(() => {
    if (!shouldSearch) return
    const controller = new AbortController()

    function showOptions(places: Place[]) {
      setOptions(places)
      setStatus('idle')
    }

    const timer = setTimeout(async () => {
      setStatus('loading')
      try {
        showOptions(await searchPlaces(text, controller.signal))
      } catch {
        if (!controller.signal.aborted) setStatus('failed')
      }
    }, SEARCH_DELAY_MS)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [text, shouldSearch])

  return { options: shouldSearch ? options : [], status, shouldSearch, setQuery }
}
