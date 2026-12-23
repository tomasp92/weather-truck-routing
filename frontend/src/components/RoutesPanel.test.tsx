import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { makeCheckpoint, makePlan, makeRoute } from '@/test/fixtures'
import type { Plan } from '@/types'
import { RoutesPanel } from '@/components/RoutesPanel'

const show = (plan: Plan | null, onSelect = vi.fn()) =>
  render(<RoutesPanel plan={plan} selectedId="route-1" loading={false} onSelect={onSelect} />)

test('says what to do before the first trip', () => {
  show(null)
  expect(screen.getByText(/Enter a trip/)).toBeInTheDocument()
})

test('recommends a route and marks its card', () => {
  show(makePlan())
  expect(screen.getByRole('alert')).toHaveTextContent('Take Route 2. It has fewer Severe miles.')
  const card = screen.getByRole('button', { name: /Route 2/ })
  expect(within(card).getByText('Recommended')).toBeInTheDocument()
  expect(screen.getAllByText('Recommended')).toHaveLength(1)
})

test('advises against the trip when no route is viable', () => {
  const routes = [1, 2, 3].map((number) => makeRoute(number, { viable: false }))
  show(makePlan({ routes, recommendation: { route_id: null, reason: 'All are blocked.' } }))
  expect(screen.getByRole('alert')).toHaveTextContent('Do not travel. All are blocked.')
  expect(screen.getAllByText('Not viable')).toHaveLength(3)
})

test('selects a route', async () => {
  const onSelect = vi.fn()
  show(makePlan(), onSelect)
  await userEvent.click(screen.getByRole('button', { name: /Route 3/ }))
  expect(onSelect).toHaveBeenCalledWith('route-3')
})

test("shows the weather at each checkpoint, in the origin's time", () => {
  const checkpoints = [makeCheckpoint({ mile: 25, wind_mph: 47, rain_in_h: 0.3, risk: 3 })]
  show(makePlan({ routes: [makeRoute(1, { checkpoints })] }))
  const [, row] = within(screen.getByRole('table')).getAllByRole('row')
  const cells = within(row).getAllByRole('cell').map((cell) => cell.textContent)
  expect(cells).toEqual(['25', 'Thu 8:00 AM', '47', '0.30', '0.00', 'Severe'])
})

test('says when the checkpoint interval was widened', () => {
  show(makePlan({ interval_miles: 50 }))
  expect(screen.getByText(/checked every 50 miles/)).toBeInTheDocument()
})

test('credits the service the weather comes from', () => {
  const plan = makePlan({ weather_provider: 'the National Weather Service' })
  render(<RoutesPanel plan={plan} selectedId="route-1" loading={false} onSelect={vi.fn()} />)
  expect(screen.getByText(/Weather by the National Weather Service\./)).toBeInTheDocument()
})
