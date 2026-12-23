import { useState } from 'react'
import { getHeatmap } from '../api'
import type { Heatmap } from '../types'
import { useLatestRequest } from './useLatestRequest'

/** The corridor heatmap, and the hour and visibility chosen for it. */
export function useHeatmap() {
  const [heatmap, setHeatmap] = useState<Heatmap | null>(null)
  const [failed, setFailed] = useState(false)
  const [visible, setVisible] = useState(true)
  const [hour, setHour] = useState(0)
  const startRequest = useLatestRequest()

  async function loadHeatmap(planId: string) {
    const signal = startRequest()
    setHeatmap(null)
    setFailed(false)
    try {
      setHeatmap(await getHeatmap(planId, signal))
    } catch {
      if (!signal.aborted) setFailed(true)
    }
  }

  const status: 'loading' | 'ready' | 'failed' = failed ? 'failed' : heatmap ? 'ready' : 'loading'

  return { heatmap, status, visible, hour, setVisible, setHour, loadHeatmap }
}
