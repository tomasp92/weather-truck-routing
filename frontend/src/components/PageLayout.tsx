import Box from '@mui/material/Box'
import type { ReactNode } from 'react'

interface PageLayoutProps {
  header: ReactNode
  children: ReactNode
}

/** Header on top and two columns below: a wide one and a side panel. */
export function PageLayout({ header, children }: PageLayoutProps) {
  return (
    <Box
      sx={{
        minHeight: '100dvh',
        height: { md: '100dvh' },
        display: 'flex',
        flexDirection: 'column',
        gap: 1.5,
        p: 1.5,
      }}
    >
      {header}
      <Box
        component="main"
        sx={{
          flex: 1,
          minHeight: 0,
          display: 'grid',
          gap: 1.5,
          gridTemplateColumns: { xs: 'minmax(0, 1fr)', md: 'minmax(0, 1fr) 440px' },
        }}
      >
        {children}
      </Box>
    </Box>
  )
}
