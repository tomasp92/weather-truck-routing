import { useHeatmapCells } from '../hooks/useHeatmapCells'
import type { Heatmap } from '../types'

interface HeatmapLayerProps {
  heatmap: Heatmap
  hour: number
}

/** A map layer: it has to be rendered inside a MapContainer. */
export function HeatmapLayer({ heatmap, hour }: HeatmapLayerProps) {
  useHeatmapCells(heatmap, hour)
  return null
}
