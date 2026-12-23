import { useState } from 'react'
import { nextFullHour, toLocalInput } from '../format'
import type { Place, TripRequest } from '../types'

const CHICAGO: Place = {
  label: 'Chicago, Illinois',
  lat: 41.85003,
  lon: -87.65005,
  timezone: 'America/Chicago',
}
const DENVER: Place = {
  label: 'Denver, Colorado',
  lat: 39.73915,
  lon: -104.9847,
  timezone: 'America/Denver',
}

/** The values of the trip form, starting with an example trip. */
export function useTripForm() {
  const [origin, setOrigin] = useState<Place | null>(CHICAGO)
  const [destination, setDestination] = useState<Place | null>(DENVER)
  const [departure, setDeparture] = useState(() => toLocalInput(nextFullHour(), CHICAGO.timezone))
  const [departureEdited, setDepartureEdited] = useState(false)
  const [load, setLoad] = useState('42000')
  const [intervalMiles, setIntervalMiles] = useState(25)
  const [submitAttempted, setSubmitAttempted] = useState(false)

  function changeOrigin(place: Place | null) {
    setOrigin(place)
    // The time is local to the origin, so the default depends on it.
    if (place && !departureEdited) setDeparture(toLocalInput(nextFullHour(), place.timezone))
  }

  function changeDeparture(value: string) {
    setDeparture(value)
    setDepartureEdited(true)
  }

  /** The request for the API, or null (and the error is shown) if a place is missing. */
  function buildTrip(): TripRequest | null {
    setSubmitAttempted(true)
    if (!origin || !destination) return null
    return {
      origin,
      destination,
      departure,
      load_lb: Number(load),
      interval_miles: intervalMiles,
    }
  }

  const placeError = (place: Place | null) =>
    submitAttempted && !place ? 'Choose a city from the list.' : undefined

  return {
    origin,
    destination,
    departure,
    load,
    intervalMiles,
    originError: placeError(origin),
    destinationError: placeError(destination),
    changeOrigin,
    changeDeparture,
    setDestination,
    setLoad,
    setIntervalMiles,
    buildTrip,
  }
}
