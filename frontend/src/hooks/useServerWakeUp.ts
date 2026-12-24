import { useEffect, useState } from 'react'
import { checkServer } from '@/api'

const NOTICE_DELAY_MS = 1500
const RETRY_DELAY_MS = 3000
const MAX_ATTEMPTS = 30

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

async function waitForServer(signal: AbortSignal) {
  for (let attempt = 1; attempt <= MAX_ATTEMPTS && !signal.aborted; attempt++) {
    try {
      return await checkServer(signal)
    } catch {
      await wait(RETRY_DELAY_MS)
    }
  }
}

/**
 * Wakes up the server as soon as the page opens, because the free one sleeps
 * when nobody uses it. True while that takes long enough to tell the user.
 */
export function useServerWakeUp(): boolean {
  const [wakingUp, setWakingUp] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const notice = setTimeout(() => setWakingUp(true), NOTICE_DELAY_MS)
    void waitForServer(controller.signal).then(() => {
      clearTimeout(notice)
      if (!controller.signal.aborted) setWakingUp(false)
    })
    return () => {
      clearTimeout(notice)
      controller.abort()
    }
  }, [])

  return wakingUp
}
