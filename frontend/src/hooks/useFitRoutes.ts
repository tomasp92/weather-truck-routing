import { useEffect } from 'react'
import { useMap } from 'react-leaflet'
import type { Plan } from '../types'

/** Moves the map to show all the routes of a new plan. */
export function useFitRoutes(plan: Plan) {
  const map = useMap()

  useEffect(() => {
    map.fitBounds(
      plan.routes.flatMap((route) => route.geometry),
      { padding: [30, 30] },
    )
  }, [map, plan])
}
