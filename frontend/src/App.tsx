import { MapPanel } from './components/MapPanel'
import { PageLayout } from './components/PageLayout'
import { RoutesPanel } from './components/RoutesPanel'
import { TripHeader } from './components/TripHeader'
import { useTripPlan } from './hooks/useTripPlan'

export default function App() {
  const { plan, selectedId, loading, error, fieldErrors, setSelectedId, submitTrip } = useTripPlan()

  return (
    <PageLayout
      header={
        <TripHeader loading={loading} error={error} fieldErrors={fieldErrors} onSubmit={submitTrip} />
      }
    >
      <MapPanel plan={plan} selectedId={selectedId} onSelect={setSelectedId} />
      <RoutesPanel
        plan={plan}
        selectedId={selectedId}
        loading={loading}
        onSelect={setSelectedId}
      />
    </PageLayout>
  )
}
