import Box from '@mui/material/Box'
import ButtonBase from '@mui/material/ButtonBase'
import Chip from '@mui/material/Chip'
import Typography from '@mui/material/Typography'
import { formatDuration, formatMiles, formatTime } from '@/format'
import type { TruckRoute } from '@/types'
import { RiskBar } from '@/components/RiskBar'

interface RouteCardProps {
  route: TruckRoute
  timeZone: string
  recommended: boolean
  selected: boolean
  onSelect: (id: string) => void
}

export function RouteCard({ route, timeZone, recommended, selected, onSelect }: RouteCardProps) {
  return (
    <ButtonBase
      onClick={() => onSelect(route.id)}
      aria-pressed={selected}
      sx={{
        display: 'block',
        width: '100%',
        textAlign: 'left',
        p: 1.5,
        borderRadius: 1,
        border: 1,
        borderColor: selected ? 'primary.main' : 'divider',
        boxShadow: selected ? (theme) => `inset 0 0 0 1px ${theme.palette.primary.main}` : 'none',
        '&:hover': { borderColor: 'primary.main' },
        '&.Mui-focusVisible': { outline: '3px solid #7aa7d6' },
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, minHeight: 24 }}>
        <Typography variant="h2" component="h3">
          {route.name}
        </Typography>
        {recommended && <Chip size="small" color="primary" label="Recommended" />}
        {!route.viable && <Chip size="small" color="error" variant="outlined" label="Not viable" />}
      </Box>
      <Typography sx={{ mt: 0.25 }}>
        <strong>{formatDuration(route.duration_s)}</strong> · {formatMiles(route.miles)}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
        Arrives {formatTime(route.arrival, timeZone)}
        <br />
        Average risk {route.average_risk.toFixed(2)} of 4
      </Typography>
      <RiskBar route={route} />
    </ButtonBase>
  )
}
