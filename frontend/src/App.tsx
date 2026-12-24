import { ErrorBoundary } from '@/components/ErrorBoundary'
import { LazyMapPanel } from '@/components/LazyMapPanel'
import { PageLayout } from '@/components/PageLayout'
import { RoutesPanel } from '@/components/RoutesPanel'
import { TripHeader } from '@/components/TripHeader'
import { useServerWakeUp } from '@/hooks/useServerWakeUp'
import { useTripPlan } from '@/hooks/useTripPlan'

export default function App() {
  const serverWakingUp = useServerWakeUp()
  const { plan, selectedId, loading, error, fieldErrors, setSelectedId, submitTrip } = useTripPlan()

  return (
    <PageLayout
      header={
        <TripHeader
          serverWakingUp={serverWakingUp}
          loading={loading}
          error={error}
          fieldErrors={fieldErrors}
          onSubmit={submitTrip}
        />
      }
    >
      <ErrorBoundary resetKey={plan?.id}>
        <LazyMapPanel plan={plan} selectedId={selectedId} onSelect={setSelectedId} />
      </ErrorBoundary>
      <ErrorBoundary resetKey={plan?.id}>
        <RoutesPanel
          plan={plan}
          selectedId={selectedId}
          loading={loading}
          onSelect={setSelectedId}
        />
      </ErrorBoundary>
    </PageLayout>
  )
}
