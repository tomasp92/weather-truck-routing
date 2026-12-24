import { act, renderHook, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import * as api from '@/api'
import { HEATMAP } from '@/test/fixtures'
import { useHeatmap } from '@/hooks/useHeatmap'

const render = (planId?: string) =>
  renderHook(({ id }) => useHeatmap(id), { initialProps: { id: planId } })

test('loads nothing until there is a plan', () => {
  const get = vi.spyOn(api, 'getHeatmap').mockResolvedValue(HEATMAP)
  render(undefined)
  expect(get).not.toHaveBeenCalled()
})

test('a new plan starts at hour 0 without the previous heatmap', async () => {
  vi.spyOn(api, 'getHeatmap').mockResolvedValue(HEATMAP)
  const { result, rerender } = render('plan-1')
  await waitFor(() => expect(result.current.status).toBe('ready'))
  act(() => result.current.setHour(24))
  expect(result.current.hour).toBe(24)

  rerender({ id: 'plan-2' })
  expect(result.current.hour).toBe(0)
  expect(result.current.heatmap).toBeUndefined()
  expect(result.current.status).toBe('loading')
  await waitFor(() => expect(result.current.status).toBe('ready'))
})

test('can be retried after a failure', async () => {
  const get = vi.spyOn(api, 'getHeatmap').mockRejectedValueOnce(new api.ApiError('down'))
  const { result } = render('plan-1')
  await waitFor(() => expect(result.current.status).toBe('failed'))
  expect(result.current.error).toBe('down')

  get.mockResolvedValueOnce(HEATMAP)
  act(() => result.current.retry())
  expect(result.current.status).toBe('loading')
  await waitFor(() => expect(result.current.heatmap).toEqual(HEATMAP))
})
