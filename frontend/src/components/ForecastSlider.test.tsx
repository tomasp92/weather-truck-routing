import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { ForecastSlider } from '@/components/ForecastSlider'

function show(status: 'loading' | 'ready' | 'failed') {
  const actions = { onHourChange: vi.fn(), onVisibleChange: vi.fn(), onRetry: vi.fn() }
  render(
    <ForecastSlider
      departure="2026-12-24T14:00:00Z"
      timeZone="America/Chicago"
      hour={12}
      visible
      status={status}
      error={status === 'failed' ? 'Try again in 52 seconds.' : undefined}
      {...actions}
    />,
  )
  return actions
}

test('shows the time of the chosen hour and reports changes', () => {
  const { onHourChange } = show('ready')
  expect(screen.getByText(/Dec 24, 8:00 PM/)).toBeInTheDocument()
  fireEvent.change(screen.getByRole('slider'), { target: { value: 30 } })
  expect(onHourChange).toHaveBeenCalledWith(30)
})

test('cannot be moved while the forecast loads', () => {
  show('loading')
  expect(screen.getByRole('slider')).toBeDisabled()
})

test('says why it failed and offers to try again', async () => {
  const { onRetry } = show('failed')
  expect(screen.getByRole('alert')).toHaveTextContent('Try again in 52 seconds.')
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(onRetry).toHaveBeenCalled()
})
