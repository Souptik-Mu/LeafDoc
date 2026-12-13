/* eslint-disable react-refresh/only-export-components */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'

export type ThemePreference = 'light' | 'dark' | 'system'
export type GardenView = 'grid' | 'list'
export type GardenSort = 'recent' | 'oldest' | 'name-asc' | 'name-desc' | 'crop-asc'

type Settings = {
  theme: ThemePreference
  confirmLogout: boolean
  gardenView: GardenView
  gardenSort: GardenSort
  analysisNotifications: boolean
}

type NotificationResult =
  | { enabled: true }
  | { enabled: false; reason: 'unsupported' | 'denied' }

type SettingsContextValue = Settings & {
  resolvedTheme: 'light' | 'dark'
  setTheme: (value: ThemePreference) => void
  setConfirmLogout: (value: boolean) => void
  setGardenView: (value: GardenView) => void
  setGardenSort: (value: GardenSort) => void
  enableAnalysisNotifications: () => Promise<NotificationResult>
  disableAnalysisNotifications: () => void
  showAnalysisNotification: (title: string, body: string) => void
}

const STORAGE_KEY = 'leafdoc_settings'
const LEGACY_LOGOUT_KEY = 'leafdoc_confirm_logout'

const defaults: Settings = {
  theme: 'system',
  confirmLogout: true,
  gardenView: 'grid',
  gardenSort: 'recent',
  analysisNotifications: false,
}

function readSettings(): Settings {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    const legacyConfirm = localStorage.getItem(LEGACY_LOGOUT_KEY)
    if (!stored) {
      return {
        ...defaults,
        confirmLogout: legacyConfirm !== 'false',
      }
    }

    const parsed = JSON.parse(stored) as Partial<Settings>
    return {
      theme: parsed.theme === 'light' || parsed.theme === 'dark' ? parsed.theme : 'system',
      confirmLogout: typeof parsed.confirmLogout === 'boolean'
        ? parsed.confirmLogout
        : legacyConfirm !== 'false',
      gardenView: parsed.gardenView === 'list' ? 'list' : 'grid',
      gardenSort: ['recent', 'oldest', 'name-asc', 'name-desc', 'crop-asc'].includes(
        parsed.gardenSort ?? '',
      ) ? parsed.gardenSort as GardenSort : 'recent',
      analysisNotifications: parsed.analysisNotifications === true,
    }
  } catch {
    return defaults
  }
}

const SettingsContext = createContext<SettingsContextValue | undefined>(undefined)

export function SettingsProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<Settings>(readSettings)
  const [systemPrefersDark, setSystemPrefersDark] = useState(
    () => typeof window !== 'undefined'
      && typeof window.matchMedia === 'function'
      && window.matchMedia('(prefers-color-scheme: dark)').matches,
  )

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(settings))
      localStorage.setItem(LEGACY_LOGOUT_KEY, String(settings.confirmLogout))
    } catch {
      // The app remains usable if browser storage is unavailable.
    }
  }, [settings])

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return

    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const update = (event: MediaQueryListEvent) => setSystemPrefersDark(event.matches)

    media.addEventListener?.('change', update)
    return () => media.removeEventListener?.('change', update)
  }, [])

  const resolvedTheme: 'light' | 'dark' =
    settings.theme === 'system'
      ? systemPrefersDark ? 'dark' : 'light'
      : settings.theme

  const setTheme = useCallback((theme: ThemePreference) => {
    setSettings(current => ({ ...current, theme }))
  }, [])

  const setConfirmLogout = useCallback((confirmLogout: boolean) => {
    setSettings(current => ({ ...current, confirmLogout }))
  }, [])

  const setGardenView = useCallback((gardenView: GardenView) => {
    setSettings(current => ({ ...current, gardenView }))
  }, [])

  const setGardenSort = useCallback((gardenSort: GardenSort) => {
    setSettings(current => ({ ...current, gardenSort }))
  }, [])

  const enableAnalysisNotifications = useCallback(async (): Promise<NotificationResult> => {
    if (typeof window === 'undefined' || !('Notification' in window)) {
      setSettings(current => ({ ...current, analysisNotifications: false }))
      return { enabled: false, reason: 'unsupported' }
    }

    let permission = Notification.permission
    if (permission === 'default') {
      try {
        permission = await Notification.requestPermission()
      } catch {
        permission = 'denied'
      }
    }

    if (permission !== 'granted') {
      setSettings(current => ({ ...current, analysisNotifications: false }))
      return { enabled: false, reason: 'denied' }
    }

    setSettings(current => ({ ...current, analysisNotifications: true }))
    return { enabled: true }
  }, [])

  const disableAnalysisNotifications = useCallback(() => {
    setSettings(current => ({ ...current, analysisNotifications: false }))
  }, [])

  const showAnalysisNotification = useCallback((title: string, body: string) => {
    if (
      settings.analysisNotifications
      && typeof window !== 'undefined'
      && 'Notification' in window
      && Notification.permission === 'granted'
    ) {
      try {
        new Notification(title, { body })
      } catch {
        // Notification failures must not interrupt a completed analysis.
      }
    }
  }, [settings.analysisNotifications])

  const value = useMemo<SettingsContextValue>(() => ({
    ...settings,
    resolvedTheme,
    setTheme,
    setConfirmLogout,
    setGardenView,
    setGardenSort,
    enableAnalysisNotifications,
    disableAnalysisNotifications,
    showAnalysisNotification,
  }), [
    settings,
    resolvedTheme,
    setTheme,
    setConfirmLogout,
    setGardenView,
    setGardenSort,
    enableAnalysisNotifications,
    disableAnalysisNotifications,
    showAnalysisNotification,
  ])

  return (
    <SettingsContext.Provider value={value}>
      {children}
    </SettingsContext.Provider>
  )
}

export function useSettings() {
  const context = useContext(SettingsContext)
  if (!context) {
    throw new Error('useSettings must be used inside SettingsProvider')
  }
  return context
}
