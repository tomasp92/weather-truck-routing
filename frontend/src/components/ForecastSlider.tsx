import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import FormControlLabel from '@mui/material/FormControlLabel'
import Slider from '@mui/material/Slider'
import Switch from '@mui/material/Switch'
import Typography from '@mui/material/Typography'
import { formatTime } from '../format'

interface ForecastSliderProps {
  departure: string
  timeZone: string
  hour: number
  visible: boolean
  status: 'loading' | 'ready' | 'failed'
  /** Why it failed */
  error?: string
  onHourChange: (hour: number) => void
  onVisibleChange: (visible: boolean) => void
  onRetry: () => void
}

const HOUR_MS = 3_600_000
const MARKS = [0, 12, 24, 36, 48].map((value) => ({ value, label: `+${value} h` }))

export function ForecastSlider({
  departure,
  timeZone,
  hour,
  visible,
  status,
  error,
  onHourChange,
  onVisibleChange,
  onRetry,
}: ForecastSliderProps) {
  const time = formatTime(Date.parse(departure) + hour * HOUR_MS, timeZone)

  if (status === 'failed') {
    return (
      <Alert
        severity="warning"
        sx={{ mt: 1 }}
        action={
          <Button color="inherit" size="small" onClick={onRetry}>
            Try again
          </Button>
        }
      >
        The heatmap could not be loaded. {error} The routes are not affected.
      </Alert>
    )
  }
  return (
    <Box sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', columnGap: 3, mt: 1 }}>
      <Box sx={{ minWidth: 230 }}>
        <FormControlLabel
          control={
            <Switch
              size="small"
              checked={visible}
              onChange={(event) => onVisibleChange(event.target.checked)}
            />
          }
          label="Corridor heatmap"
          sx={{ ml: -0.5 }}
        />
        <Typography variant="body2" color="text.secondary" aria-live="polite">
          {status === 'loading' ? 'Loading the forecast…' : time}
        </Typography>
      </Box>
      <Slider
        aria-label="Hours after departure"
        value={hour}
        min={0}
        max={48}
        marks={MARKS}
        disabled={!visible || status === 'loading'}
        valueLabelDisplay="auto"
        valueLabelFormat={(value) => `+${value} h`}
        getAriaValueText={() => time}
        onChange={(_, value) => onHourChange(value as number)}
        sx={{ flex: '1 1 240px', mx: 2 }}
      />
    </Box>
  )
}
