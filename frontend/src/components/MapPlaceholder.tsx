import Paper from '@mui/material/Paper'
import Typography from '@mui/material/Typography'

/** Takes the map's place while its code loads, so the page does not jump. */
export function MapPlaceholder() {
  return (
    <Paper
      variant="outlined"
      sx={{ display: 'grid', placeItems: 'center', minHeight: { xs: 480, md: 0 } }}
    >
      <Typography color="text.secondary">Loading the map…</Typography>
    </Paper>
  )
}
