import 'leaflet/dist/leaflet.css'
import '@/components/BaseMap.css'
import type { ReactNode } from 'react'
import { MapContainer, TileLayer } from 'react-leaflet'

const US_CENTER: [number, number] = [39.5, -96]

interface BaseMapProps {
  children: ReactNode
}

/** The street map. Its children are the layers drawn on it. */
export function BaseMap({ children }: BaseMapProps) {
  return (
    <MapContainer center={US_CENTER} zoom={4} scrollWheelZoom>
      <TileLayer
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      />
      {children}
    </MapContainer>
  )
}
