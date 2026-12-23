import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import type { ReactNode } from 'react'
import { ErrorBoundary as Boundary, type FallbackProps } from 'react-error-boundary'

interface ErrorBoundaryProps {
  /** When it changes, the content is tried again. */
  resetKey?: string
  children: ReactNode
}

/** Keeps a component that crashes from blanking the rest of the page. */
export function ErrorBoundary({ resetKey, children }: ErrorBoundaryProps) {
  return (
    <Boundary FallbackComponent={ErrorMessage} resetKeys={[resetKey]}>
      {children}
    </Boundary>
  )
}

function ErrorMessage({ resetErrorBoundary }: FallbackProps) {
  return (
    <Alert
      severity="error"
      action={
        <Button color="inherit" size="small" onClick={resetErrorBoundary}>
          Try again
        </Button>
      }
    >
      This part of the page stopped working.
    </Alert>
  )
}
