import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { TripHeader } from '@/components/TripHeader'

const show = (serverWakingUp: boolean) =>
  render(
    <TripHeader
      serverWakingUp={serverWakingUp}
      loading={false}
      error=""
      fieldErrors={{}}
      onSubmit={vi.fn()}
    />,
  )

test('says that the server is waking up, and waits to plan', () => {
  show(true)
  expect(screen.getByText(/is waking up/)).toBeInTheDocument()
  expect(screen.getByRole('button', { name: /Plan routes/ })).toBeDisabled()
})

test('says nothing when the server is up', () => {
  show(false)
  expect(screen.queryByText(/is waking up/)).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Plan routes' })).toBeEnabled()
})
