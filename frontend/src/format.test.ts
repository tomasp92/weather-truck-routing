import { expect, test } from 'vitest'
import { formatDuration, formatTime, formatWeekdayAndTime, nextFullHour, toLocalInput } from './format'

const NOON_UTC = new Date('2026-12-24T12:30:00Z')

test('formatDuration', () => {
  expect(formatDuration(59 * 60)).toBe('59 min')
  expect(formatDuration(3600 * 17 + 60 * 5)).toBe('17 h 5 min')
  expect(formatDuration(3599)).toBe('1 h 0 min')
})

test('times are shown in the zone of the origin', () => {
  expect(toLocalInput(NOON_UTC, 'America/Chicago')).toBe('2026-12-24T06:30')
  expect(toLocalInput(NOON_UTC, 'America/Los_Angeles')).toBe('2026-12-24T04:30')
  expect(formatTime(NOON_UTC.toISOString(), 'America/Chicago')).toMatch(/Thu, Dec 24.*6:30.AM CST/)
})

test('formatWeekdayAndTime', () => {
  expect(formatWeekdayAndTime('2026-12-24T14:00:00Z', 'America/Chicago')).toMatch(/^Thu 8:00.AM$/)
})

test('midnight is 00, not 24', () => {
  expect(toLocalInput(new Date('2026-12-24T06:00:00Z'), 'America/Chicago')).toBe('2026-12-24T00:00')
})

test('nextFullHour', () => {
  expect(nextFullHour(NOON_UTC).toISOString()).toBe('2026-12-24T13:00:00.000Z')
})
