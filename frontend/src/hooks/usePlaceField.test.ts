import { act, renderHook } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { CHICAGO, DENVER } from '@/test/fixtures'
import { usePlaceField } from '@/hooks/usePlaceField'

test('typing discards the chosen place, but keeps the text', () => {
  const onChange = vi.fn()
  const { result } = renderHook(() => usePlaceField(CHICAGO, onChange))
  expect(result.current.text).toBe(CHICAGO.label)

  act(() => result.current.changeText('D', 'input'))
  expect(onChange).toHaveBeenCalledWith(null)

  // MUI sends this because there is no place any more.
  act(() => result.current.changeText('', 'reset'))
  expect(result.current.text).toBe('D')
})

test('choosing an option shows its name and does not discard it', () => {
  const onChange = vi.fn()
  const { result } = renderHook(() => usePlaceField(null, onChange))
  act(() => result.current.changeText(DENVER.label, 'selectOption'))
  expect(result.current.text).toBe(DENVER.label)
  expect(onChange).not.toHaveBeenCalled()
})
