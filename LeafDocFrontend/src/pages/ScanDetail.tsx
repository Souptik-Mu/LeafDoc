import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import axios from 'axios'
import { ArrowLeft, LoaderCircle } from 'lucide-react'

import { scanService } from '../services/scanService'
import { getErrorMessage } from '../api/axios'
import ScanResultCard from '../components/ScanResultCard'
import type { ScanResponse } from '../types/scan'

export default function ScanDetail() {
  const { id } = useParams()
  const [scan, setScan] = useState<ScanResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const scanId = Number(id)
    if (!Number.isInteger(scanId)) {
      setError('This analysis could not be found.')
      setLoading(false)
      return
    }

    let cancelled = false
    scanService.get(scanId)
      .then(result => { if (!cancelled) setScan(result) })
      .catch(err => {
        if (cancelled) return
        setError(
          axios.isAxiosError(err) && err.response?.status === 404
            ? 'This analysis could not be found.'
            : getErrorMessage(err, 'Unable to load this analysis.'),
        )
      })
      .finally(() => { if (!cancelled) setLoading(false) })

    return () => { cancelled = true }
  }, [id])

  return (
    <section className="simple-page">
      <Link className="history-link" to="/history"><ArrowLeft size={16} /> Back to history</Link>

      {loading && <p className="history-note"><LoaderCircle className="spin" size={18} /> Loading...</p>}
      {error && <p className="history-note history-error" role="alert">{error}</p>}
      {scan && <ScanResultCard result={scan} />}
    </section>
  )
}