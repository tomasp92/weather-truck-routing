import { useEffect, useState } from 'react'
import { ApiError, getHeatmap } from '../api'
import type { Heatmap } from '../types'

/** What came back for a plan: its heatmap, or why there is none. */
interface HeatmapResult {
  planId: string
  heatmap?: Heatmap
  error?: string
}

function statusOf(result: HeatmapResult | undefined): 'loading' | 'ready' | 'failed' {
  if (!result) return 'loading'
  return result.heatmap ? 'ready' : 'failed'
}

/**
 * Loads the heatmap of a plan, and keeps the hour and visibility chosen for it.
 *
 * The result and the hour remember their plan. When the plan changes they stop
 * matching, so the new one starts loading at hour 0 without resetting anything.
 */
export function useHeatmap(planId: string | undefined) {
  const [result, setResult] = useState<HeatmapResult>()
  const [choice, setChoice] = useState<{ planId?: string; hour: number }>({ hour: 0 })
  const [visible, setVisible] = useState(true)
  const [attempt, setAttempt] = useState(1)

  useEffect(() => {
    if (!planId) return
    const controller = new AbortController()
    getHeatmap(planId, controller.signal)
      .then((heatmap) => setResult({ planId, heatmap }))
      .catch((reason) => {
        if (controller.signal.aborted) return
        // The server's message can say how long to wait before trying again.
        const error = reason instanceof ApiError ? reason.message : 'Something went wrong.'
        setResult({ planId, error })
      })
    return () => controller.abort()
  }, [planId, attempt])

  function retry() {
    setResult(undefined)
    setAttempt(attempt + 1)
  }

  const current = result?.planId === planId ? result : undefined

  return {
    heatmap: current?.heatmap,
    error: current?.error,
    status: statusOf(current),
    visible,
    hour: choice.planId === planId ? choice.hour : 0,
    setVisible,
    setHour: (hour: number) => setChoice({ planId, hour }),
    retry,
  }
}
