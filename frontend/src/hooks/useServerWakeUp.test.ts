import { act, renderHook } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import * as api from '@/api'
import { useServerWakeUp } from '@/hooks/useServerWakeUp'

beforeEach(() => void vi.useFakeTimers())

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

test('says nothing when the server answers soon', async () => {
  vi.spyOn(api, 'checkServer').mockResolvedValue(undefined)
  const { result } = renderHook(() => useServerWakeUp())
  await pass(5000)
  expect(result.current).toBe(false)
})

test('tells that the server is waking up until it answers', async () => {
  const checkServer = vi
    .spyOn(api, 'checkServer')
    .mockRejectedValueOnce(new Error('asleep'))
    .mockResolvedValue(undefined)
  const { result } = renderHook(() => useServerWakeUp())
  await pass(2000)
  expect(result.current).toBe(true)
  await pass(1500)
  expect(result.current).toBe(false)
  expect(checkServer).toHaveBeenCalledTimes(2)
})

test('stops asking when the page closes', async () => {
  const checkServer = vi.spyOn(api, 'checkServer').mockRejectedValue(new Error('asleep'))
  const { unmount } = renderHook(() => useServerWakeUp())
  await pass(0)
  unmount()
  await pass(10_000)
  expect(checkServer).toHaveBeenCalledTimes(1)
})
