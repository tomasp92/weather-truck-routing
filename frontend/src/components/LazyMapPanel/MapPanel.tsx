import Box from '@mui/material/Box'
import Paper from '@mui/material/Paper'
import { useHeatmap } from '@/hooks/useHeatmap'
import type { Plan } from '@/types'
import { BaseMap } from '@/components/BaseMap'
import { ForecastSlider } from '@/components/ForecastSlider'
import { HeatmapLayer } from '@/components/HeatmapLayer'
import { Legend } from '@/components/Legend'
import { RouteLayers } from '@/components/RouteLayers'

export interface MapPanelProps {
  plan: Plan | null
  selectedId: string
  onSelect: (id: string) => void
}

/** The map and its controls. It owns the heatmap, which nothing else uses. */
export function MapPanel({ plan, selectedId, onSelect }: MapPanelProps) {
  const { heatmap, status, error, visible, hour, setVisible, setHour, retry } = useHeatmap(plan?.id)

  return (
    <Paper
      variant="outlined"
      sx={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', minHeight: 0 }}
    >
      <Box sx={{ flex: 1, minHeight: { xs: 360, md: 0 } }}>
        <BaseMap>
          {heatmap && visible && <HeatmapLayer heatmap={heatmap} hour={hour} />}
          {plan && <RouteLayers plan={plan} selectedId={selectedId} onSelect={onSelect} />}
        </BaseMap>
      </Box>
      <Box sx={{ px: 2, py: 1.5, borderTop: 1, borderColor: 'divider' }}>
        <Legend />
        {plan && (
          <ForecastSlider
            departure={plan.departure}
            timeZone={plan.origin.timezone}
            hour={hour}
            visible={visible}
            status={status}
            error={error}
            onHourChange={setHour}
            onVisibleChange={setVisible}
            onRetry={retry}
          />
        )}
      </Box>
    </Paper>
  )
}
