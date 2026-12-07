import { useCallback, useEffect, useState } from 'react'
import { scanService } from '../services/scanService'
import { getErrorMessage } from '../api/axios'
import type { Page } from '../types/page'
import type { ScanHistoryItem } from '../types/scan'

export function useScanHistory(page = 0, size = 10) {
  const [data, setData] = useState<Page<ScanHistoryItem> | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchPage = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      setData(await scanService.list(page, size))
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load your history.'))
    } finally {
      setLoading(false)
    }
  }, [page, size])

  useEffect(() => {
    fetchPage()
  }, [fetchPage])

  const remove = async (id: number) => {
    await scanService.remove(id)
    await fetchPage()
  }

  return { data, loading, error, refetch: fetchPage, remove }
}