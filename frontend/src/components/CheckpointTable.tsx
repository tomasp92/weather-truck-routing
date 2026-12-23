import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import { memo } from 'react'
import { formatTime } from '../format'
import type { TruckRoute } from '../types'
import { RiskChip } from './RiskChip'

interface CheckpointTableProps {
  route: TruckRoute
  timeZone: string
}

export const CheckpointTable = memo(function CheckpointTable({ route, timeZone }: CheckpointTableProps) {
  return (
    <Table
      size="small"
      aria-label={`Checkpoints of ${route.name}`}
      sx={{
        '& th, & td': { px: 0.5, fontVariantNumeric: 'tabular-nums' },
        '& th': { color: 'text.secondary', lineHeight: 1.3 },
      }}
    >
      <TableHead>
        <TableRow>
          <TableCell align="right">Mile</TableCell>
          <TableCell>ETA</TableCell>
          <TableCell align="right">Wind mph</TableCell>
          <TableCell align="right">Rain in/h</TableCell>
          <TableCell align="right">Snow in/h</TableCell>
          <TableCell>Risk</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {route.checkpoints.map((point) => (
          <TableRow key={point.mile} title={point.load_rule ?? undefined}>
            <TableCell align="right">{Math.round(point.mile)}</TableCell>
            <TableCell sx={{ whiteSpace: 'nowrap' }}>{shortTime(point.eta, timeZone)}</TableCell>
            <TableCell align="right">{Math.round(point.wind_mph)}</TableCell>
            <TableCell align="right">{point.rain_in_h.toFixed(2)}</TableCell>
            <TableCell align="right">{point.snow_in_h.toFixed(2)}</TableCell>
            <TableCell>
              <RiskChip level={point.risk} />
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
})

/** "Thu 8:00 AM": the full date is on the route card. */
function shortTime(iso: string, timeZone: string) {
  const [weekday, , time] = formatTime(iso, timeZone).split(', ')
  return `${weekday} ${time.replace(/ [A-Z+\-0-9:]+$/, '')}`
}
