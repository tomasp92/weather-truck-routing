import Box from '@mui/material/Box'
import { RISK_LEVELS, RISKS } from '../risk'

export function Legend() {
  return (
    <Box sx={{ display: 'flex', flexWrap: 'wrap', columnGap: 1.5, fontSize: 13 }}>
      {RISK_LEVELS.map((level) => (
        <Box key={level} sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Box
            sx={{ width: 12, height: 12, borderRadius: '50%', bgcolor: RISKS[level].color }}
          />
          {RISKS[level].label}
        </Box>
      ))}
    </Box>
  )
}
