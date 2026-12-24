import { lazy, Suspense } from 'react'
import { CodeLoadError } from '@/codeLoadError'
import type { MapPanelProps } from '@/components/LazyMapPanel/MapPanel'
import { MapPlaceholder } from '@/components/MapPlaceholder'

const MapPanel = lazy(async () => {
  try {
    const { MapPanel } = await import('@/components/LazyMapPanel/MapPanel')
    return { default: MapPanel }
  } catch (cause) {
    // React remembers this failure, so rendering again would not download it again.
    throw new CodeLoadError('The map could not be downloaded.', { cause })
  }
})

/**
 * The map panel, downloaded apart from the rest of the page: Leaflet is a big
 * library, and this lets the form appear first.
 */
export function LazyMapPanel(props: MapPanelProps) {
  return (
    <Suspense fallback={<MapPlaceholder />}>
      <MapPanel {...props} />
    </Suspense>
  )
}
