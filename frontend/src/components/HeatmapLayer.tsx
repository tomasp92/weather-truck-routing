import { useHeatmapCells } from '../hooks/useHeatmapCells'
import type { Heatmap } from '../types'

interface Props {
  heatmap: Heatmap
  hour: number
}

/** A map layer: it has to be rendered inside a MapContainer. */
export function HeatmapLayer({ heatmap, hour }: Props) {
  useHeatmapCells(heatmap, hour)
  return null
}
