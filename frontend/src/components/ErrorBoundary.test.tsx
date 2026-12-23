import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { ErrorBoundary } from './ErrorBoundary'

function Broken(): never {
  throw new Error('broken')
}

test('replaces only what crashed, and recovers with a new key', () => {
  vi.spyOn(console, 'error').mockImplementation(() => {})
  const page = (key: string, broken: boolean) => (
    <>
      <p>Form</p>
      <ErrorBoundary resetKey={key}>{broken ? <Broken /> : <p>Map</p>}</ErrorBoundary>
    </>
  )
  const { rerender } = render(page('plan-1', true))
  expect(screen.getByText('Form')).toBeInTheDocument()
  expect(screen.getByRole('alert')).toHaveTextContent('stopped working')

  rerender(page('plan-2', false))
  expect(screen.getByText('Map')).toBeInTheDocument()
})
