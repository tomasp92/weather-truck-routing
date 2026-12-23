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

  function startLoading() {
    setLoading(true)
    setError('')
    setFieldErrors({})
  }

  function showPlan(result: Plan) {
    setPlan(result)
    setSelectedId(result.recommendation.route_id ?? result.routes[0].id)
    setLoading(false)
  }

  function showError(reason: unknown) {
    const known = reason instanceof ApiError
    setError(known ? reason.message : 'Something went wrong.')
    setFieldErrors(known ? reason.fields : {})
    setLoading(false)
  }

  async function submitTrip(trip: TripRequest) {
    const signal = startRequest()
    startLoading()
    try {
      const result = await createPlan(trip, signal)
      showPlan(result)
      onPlanned(result)
    } catch (reason) {
      if (!signal.aborted) showError(reason)
    }
  }

  return { plan, selectedId, loading, error, fieldErrors, setSelectedId, submitTrip }
}
