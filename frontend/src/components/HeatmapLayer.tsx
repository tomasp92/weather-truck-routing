import L from 'leaflet'
import { useEffect, useRef } from 'react'
import { useMap } from 'react-leaflet'
import { RISKS } from '../risk'
import type { Heatmap, RiskLevel } from '../types'

interface Props {
  heatmap: Heatmap
  hour: number
}

const PANE = 'heatmap'

function cellStyle(level: RiskLevel | null): L.PathOptions {
  if (level === null) return { stroke: false, fillOpacity: 0 }
  // Low is fainter so that problem areas stand out.
  return { stroke: false, fillColor: RISKS[level].color, fillOpacity: level === 0 ? 0.28 : 0.6 }
}

/**
 * Draws on a canvas outside React. Moving the slider only restyles the cells
 * whose risk changed, so neither the map nor the other layers render again.
 */
export function HeatmapLayer({ heatmap, hour }: Props) {
  const map = useMap()
  const cells = useRef<{ shape: L.Rectangle; level: RiskLevel | null }[]>([])

  useEffect(() => {
    if (!map.getPane(PANE)) {
      // Above the tiles (200) and below the routes (400).
      map.createPane(PANE).style.zIndex = '350'
    }
    const renderer = L.canvas({ pane: PANE, padding: 0.3 })
    const halfHeight = heatmap.cell_height / 2
    const halfWidth = heatmap.cell_width / 2
    cells.current = heatmap.cells.map(({ lat, lon, risk }) => ({
      level: risk[0],
      shape: L.rectangle(
        [
          [lat - halfHeight, lon - halfWidth],
          [lat + halfHeight, lon + halfWidth],
        ],
        { ...cellStyle(risk[0]), pane: PANE, renderer, interactive: false },
      ),
    }))
    const layer = L.layerGroup(cells.current.map((cell) => cell.shape)).addTo(map)
    return () => {
      layer.remove()
      renderer.remove()
    }
  }, [map, heatmap])

  useEffect(() => {
    cells.current.forEach((cell, index) => {
      const level = heatmap.cells[index].risk[hour]
      if (level !== cell.level) {
        cell.level = level
        cell.shape.setStyle(cellStyle(level))
      }
    })
  }, [heatmap, hour])

  return null
}
