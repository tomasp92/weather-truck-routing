import type { RiskLevel, RiskName } from '@/types'

interface RiskStyle {
  name: RiskName
  label: string
  color: string
  /** Text color with enough contrast on `color` */
  text: string
}

/** Indexed by risk level */
export const RISKS: Record<RiskLevel, RiskStyle> = {
  0: { name: 'LOW', label: 'Low', color: '#2e9e5b', text: '#000' },
  1: { name: 'MODERATE', label: 'Moderate', color: '#f2c230', text: '#000' },
  2: { name: 'HIGH', label: 'High', color: '#f0811f', text: '#000' },
  3: { name: 'SEVERE', label: 'Severe', color: '#cf2e2e', text: '#fff' },
  4: { name: 'NO_TRAVEL', label: 'No Travel', color: '#26262e', text: '#fff' },
}

export const RISK_LEVELS: RiskLevel[] = [0, 1, 2, 3, 4]
