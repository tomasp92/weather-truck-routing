import { act, renderHook } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import * as api from '@/api'
import { CHICAGO } from '@/test/fixtures'
import { usePlaceSearch } from '@/hooks/usePlaceSearch'

beforeEach(() => {
  vi.useFakeTimers()
})

const pause = () => act(() => vi.advanceTimersByTimeAsync(300))

test('sends one request once the user stops typing', async () => {
  const search = vi.spyOn(api, 'searchPlaces').mockResolvedValue([CHICAGO])
  const { result } = renderHook(() => usePlaceSearch())

  for (const text of ['Ch', 'Chi', 'Chic']) {
    act(() => result.current.changeQuery(text, 'input'))
    await act(() => vi.advanceTimersByTimeAsync(100))
  }
  expect(search).not.toHaveBeenCalled()

  await pause()
  expect(search).toHaveBeenCalledTimes(1)
  expect(search).toHaveBeenCalledWith('Chic', expect.any(AbortSignal))
  expect(result.current.options).toEqual([CHICAGO])
})

test('does not search for one letter, nor when an option is chosen', async () => {
  const search = vi.spyOn(api, 'searchPlaces').mockResolvedValue([])
  const { result } = renderHook(() => usePlaceSearch())

  act(() => result.current.changeQuery('C', 'input'))
  await pause()
  act(() => result.current.changeQuery('Chicago', 'input'))
  act(() => result.current.changeQuery('Chicago, Illinois', 'selectOption'))
  await pause()
  expect(search).not.toHaveBeenCalled()
})

test('is loading from the first letters, not without results', async () => {
  vi.spyOn(api, 'searchPlaces').mockResolvedValue([CHICAGO])
  const { result } = renderHook(() => usePlaceSearch())
  act(() => result.current.changeQuery('Ch', 'input'))
  expect(result.current.status).toBe('loading')
  await pause()
  expect(result.current.status).toBe('idle')

  act(() => result.current.changeQuery('Chi', 'input'))
  act(() => result.current.changeQuery('C', 'input'))
  expect(result.current.status).toBe('idle')
})

test('reports a failed search', async () => {
  vi.spyOn(api, 'searchPlaces').mockRejectedValue(new api.ApiError('down'))
  const { result } = renderHook(() => usePlaceSearch())
  act(() => result.current.changeQuery('Chicago', 'input'))
  await pause()
  expect(result.current.status).toBe('failed')
})
