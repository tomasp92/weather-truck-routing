import { lazy, Suspense } from 'react'
import { ErrorBoundary } from './components/ErrorBoundary'
import { MapPlaceholder } from './components/MapPlaceholder'
import { PageLayout } from './components/PageLayout'
import { RoutesPanel } from './components/RoutesPanel'
import { TripHeader } from './components/TripHeader'
import { useTripPlan } from './hooks/useTripPlan'

// Leaflet is a big library. Loading it apart lets the form appear first.
const MapPanel = lazy(async () => {
  const { MapPanel } = await import('./components/MapPanel')
  return { default: MapPanel }
})

export default function App() {
  const { plan, selectedId, loading, error, fieldErrors, setSelectedId, submitTrip } = useTripPlan()

  return (
    <PageLayout
      header={
        <TripHeader loading={loading} error={error} fieldErrors={fieldErrors} onSubmit={submitTrip} />
      }
    >
      <ErrorBoundary resetKey={plan?.id}>
        <Suspense fallback={<MapPlaceholder />}>
          <MapPanel plan={plan} selectedId={selectedId} onSelect={setSelectedId} />
        </Suspense>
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
