import { createTheme } from '@mui/material/styles'

export const theme = createTheme({
  palette: {
    primary: { main: '#17324d' },
    background: { default: '#eef1f3', paper: '#ffffff' },
    text: { primary: '#14202b', secondary: '#51606e' },
  },
  shape: { borderRadius: 8 },
  typography: {
    fontFamily: '"Public Sans Variable", system-ui, sans-serif',
    h1: { fontSize: '1.125rem', fontWeight: 700 },
    h2: { fontSize: '1rem', fontWeight: 700 },
    button: { textTransform: 'none', fontWeight: 600 },
  },
})
