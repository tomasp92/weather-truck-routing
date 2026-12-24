import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
import * as api from '@/api'
import App from '@/App'
import { makePlan } from '@/test/fixtures'

// Leaflet needs a real browser to draw.
vi.mock('@/components/LazyMapPanel/MapPanel', () => ({ MapPanel: () => <div /> }))

beforeEach(() => void vi.spyOn(api, 'checkServer').mockResolvedValue(undefined))

test('plans the example trip', async () => {
  vi.spyOn(api, 'createPlan').mockResolvedValue(makePlan())
  render(<App />)
  await userEvent.click(screen.getByRole('button', { name: 'Plan routes' }))
  expect(await screen.findByText('Take Route 2.')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: /Route 2/ })).toHaveAttribute('aria-pressed', 'true')
})

test('shows why a plan failed', async () => {
  vi.spyOn(api, 'createPlan').mockRejectedValue(new api.ApiError('No drivable route was found.'))
  render(<App />)
  await userEvent.click(screen.getByRole('button', { name: 'Plan routes' }))
  expect(await screen.findByText('No drivable route was found.')).toBeInTheDocument()
})
