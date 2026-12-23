import { useCallback, useEffect, useRef } from 'react'

/** Returns a function that aborts the previous request and gives a signal for the next one. */
export function useLatestRequest() {
  const pending = useRef<AbortController>(null)

  useEffect(() => () => pending.current?.abort(), [])

  return useCallback(() => {
    pending.current?.abort()
    pending.current = new AbortController()
    return pending.current.signal
  }, [])
}
