import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { CodeLoadError } from '@/codeLoadError'
import { ErrorBoundary } from '@/components/ErrorBoundary'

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

test('offers to reload the page when a part of it was not downloaded', () => {
  vi.spyOn(console, 'error').mockImplementation(() => {})
  function NotDownloaded(): never {
    throw new CodeLoadError('The map could not be downloaded.')
  }
  render(
    <ErrorBoundary>
      <NotDownloaded />
    </ErrorBoundary>,
  )
  expect(screen.getByRole('alert')).toHaveTextContent('The map could not be downloaded.')
  expect(screen.getByRole('button', { name: 'Reload the page' })).toBeInTheDocument()
})
