import Chip from '@mui/material/Chip'
import { RISKS } from '../risk'
import type { RiskLevel } from '../types'

export function RiskChip({ level }: { level: RiskLevel }) {
  const risk = RISKS[level]
  return (
    <Chip
      size="small"
      label={risk.label}
      sx={{ bgcolor: risk.color, color: risk.text, fontWeight: 600, height: 20 }}
    />
  )
}
