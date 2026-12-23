import Chip from '@mui/material/Chip'
import { RISKS } from '../risk'
import type { RiskLevel } from '../types'

interface RiskChipProps {
  level: RiskLevel
}

export function RiskChip({ level }: RiskChipProps) {
  const risk = RISKS[level]
  return (
    <Chip
      size="small"
      label={risk.label}
      sx={{ bgcolor: risk.color, color: risk.text, fontWeight: 600, height: 20 }}
    />
  )
}
