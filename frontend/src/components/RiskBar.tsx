import Box from '@mui/material/Box'
import { formatMiles } from '../format'
import { RISK_LEVELS, RISKS } from '../risk'
import type { TruckRoute } from '../types'

interface RiskBarProps {
  route: TruckRoute
}

/** Share of the route's miles at each risk level. */
export function RiskBar({ route }: RiskBarProps) {
  const levels = RISK_LEVELS.map((level) => ({
    ...RISKS[level],
    miles: route.miles_by_risk[RISKS[level].name],
  })).filter((level) => level.miles > 0)

  return (
    <Box>
      <Box sx={{ display: 'flex', gap: '2px', height: 8 }} aria-hidden>
        {levels.map((level) => (
          <Box
            key={level.name}
            sx={{ flexGrow: level.miles, minWidth: 3, bgcolor: level.color, borderRadius: '2px' }}
          />
        ))}
      </Box>
      <Box sx={{ display: 'flex', flexWrap: 'wrap', columnGap: 1.5, mt: 0.5, fontSize: 13 }}>
        {levels.map((level) => (
          <Box key={level.name} component="span" sx={{ color: 'text.secondary' }}>
            <Box component="span" sx={{ color: 'text.primary', fontWeight: 600 }}>
              {formatMiles(level.miles)}
            </Box>{' '}
            {level.label}
          </Box>
        ))}
      </Box>
    </Box>
  )
}
