import { act, renderHook } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import * as api from '@/api'
import { makePlan, TRIP } from '@/test/fixtures'
import { useTripPlan } from '@/hooks/useTripPlan'

test('selects the recommended route', async () => {
  vi.spyOn(api, 'createPlan').mockResolvedValue(makePlan())
  const { result } = renderHook(() => useTripPlan())
  await act(() => result.current.submitTrip(TRIP))
  expect(result.current.selectedId).toBe('route-2')
  expect(result.current.loading).toBe(false)
})

test('selects the first route when none is recommended', async () => {
  const plan = makePlan({ recommendation: { route_id: null, reason: 'No route is viable.' } })
  vi.spyOn(api, 'createPlan').mockResolvedValue(plan)
  const { result } = renderHook(() => useTripPlan())
  await act(() => result.current.submitTrip(TRIP))
  expect(result.current.selectedId).toBe('route-1')
})

test('shows the errors of the server, and clears them on the next try', async () => {
  const error = new api.ApiError('Please check the form.', { departure: 'Too far ahead.' })
  const create = vi.spyOn(api, 'createPlan').mockRejectedValueOnce(error)
  const { result } = renderHook(() => useTripPlan())

  await act(() => result.current.submitTrip(TRIP))
  expect(result.current.error).toBe('Please check the form.')
  expect(result.current.fieldErrors.departure).toBe('Too far ahead.')
  expect(result.current.loading).toBe(false)

  create.mockResolvedValueOnce(makePlan())
  await act(() => result.current.submitTrip(TRIP))
  expect(result.current.error).toBe('')
  expect(result.current.fieldErrors).toEqual({})
})

test('a new trip cancels the previous one', async () => {
  const create = vi
    .spyOn(api, 'createPlan')
    .mockImplementationOnce(
      (_, signal) =>
        new Promise((_resolve, reject) => {
          signal.addEventListener('abort', () => reject(signal.reason))
        }),
    )
    .mockResolvedValueOnce(makePlan({ id: 'second' }))
  const { result } = renderHook(() => useTripPlan())

  await act(async () => {
    const first = result.current.submitTrip(TRIP)
    await Promise.all([first, result.current.submitTrip(TRIP)])
  })
  expect(create).toHaveBeenCalledTimes(2)
  expect(result.current.plan?.id).toBe('second')
  expect(result.current.error).toBe('')
  expect(result.current.loading).toBe(false)
})
