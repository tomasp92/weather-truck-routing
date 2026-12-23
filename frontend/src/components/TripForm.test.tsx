import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import * as api from '@/api'
import { DENVER } from '@/test/fixtures'
import { TripForm } from '@/components/TripForm'

const SEATTLE = { label: 'Seattle, Washington', lat: 47.6, lon: -122.3, timezone: 'America/Los_Angeles' }

test('submits the trip', async () => {
  const onSubmit = vi.fn()
  render(<TripForm loading={false} errors={{}} onSubmit={onSubmit} />)
  const load = screen.getByLabelText(/Load weight/)
  await userEvent.clear(load)
  await userEvent.type(load, '35000')
  fireEvent.change(screen.getByLabelText(/Departure/), { target: { value: '2026-12-24T08:00' } })
  await userEvent.click(screen.getByRole('button', { name: 'Plan routes' }))

  expect(onSubmit).toHaveBeenCalledWith(
    expect.objectContaining({
      origin: expect.objectContaining({ label: 'Chicago, Illinois' }),
      destination: expect.objectContaining({ label: DENVER.label }),
      departure: '2026-12-24T08:00',
      load_lb: 35000,
      interval_miles: 25,
    }),
  )
})

test('the origin can be searched and changed', async () => {
  vi.spyOn(api, 'searchPlaces').mockResolvedValue([SEATTLE])
  const onSubmit = vi.fn()
  render(<TripForm loading={false} errors={{}} onSubmit={onSubmit} />)
  const origin = screen.getByLabelText(/Origin/, { selector: 'input' })
  await userEvent.clear(origin)
  await userEvent.type(origin, 'Seattle')
  await userEvent.click(await screen.findByRole('option', { name: /Seattle/ }))
  await userEvent.click(screen.getByRole('button', { name: 'Plan routes' }))
  expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ origin: SEATTLE }))
})

test('a city that was typed but not chosen is not sent', async () => {
  vi.spyOn(api, 'searchPlaces').mockResolvedValue([])
  const onSubmit = vi.fn()
  render(<TripForm loading={false} errors={{}} onSubmit={onSubmit} />)
  const origin = screen.getByLabelText(/Origin/, { selector: 'input' })
  await userEvent.type(origin, 'Dallas{Enter}')
  expect(origin).toHaveValue('Dallas')
  expect(onSubmit).not.toHaveBeenCalled()
  expect(screen.getByText('Choose a city from the list.')).toBeInTheDocument()
})

test('shows the error of each field', () => {
  render(<TripForm loading={false} errors={{ load_lb: 'Too heavy.' }} onSubmit={vi.fn()} />)
  expect(screen.getByText('Too heavy.')).toBeInTheDocument()
  expect(screen.getByLabelText(/Load weight/)).toBeInvalid()
})
