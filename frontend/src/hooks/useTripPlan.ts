import { useState } from 'react'
import { ApiError, createPlan, type FieldErrors } from '../api'
import type { Plan, TripRequest } from '../types'
import { useLatestRequest } from './useLatestRequest'

/** The current plan, its selected route, and the state of the request behind it. */
export function useTripPlan(onPlanned: (plan: Plan) => void) {
  const [plan, setPlan] = useState<Plan | null>(null)
  const [selectedId, setSelectedId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const startRequest = useLatestRequest()

  async function submitTrip(trip: TripRequest) {
    const signal = startRequest()
    setLoading(true)
    setError('')
    setFieldErrors({})
    try {
      const result = await createPlan(trip, signal)
      setPlan(result)
      setSelectedId(result.recommendation.route_id ?? result.routes[0].id)
      onPlanned(result)
    } catch (reason) {
      if (signal.aborted) return
      setError(reason instanceof ApiError ? reason.message : 'Something went wrong.')
      if (reason instanceof ApiError) setFieldErrors(reason.fields)
    }
    setLoading(false)
  }

  return { plan, selectedId, loading, error, fieldErrors, setSelectedId, submitTrip }
}
