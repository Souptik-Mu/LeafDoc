import { useState } from 'react'
import { Link } from 'react-router-dom'
import { LoaderCircle, Trash2 } from 'lucide-react'

import { useScanHistory } from '../hooks/useScanHistory'
import { getErrorMessage } from '../api/axios'
import type { ScanStatus } from '../types/scan'

import analysisHistoryImage from '../assets/ANALYSIS HISTORY PAGE IMAGE.jpg'

const STATUS_LABEL: Record<ScanStatus, string> = {
  HEALTHY: 'Healthy',
  DISEASE_DETECTED: 'Disease detected',
  UNCERTAIN: 'Uncertain',
  UNSUPPORTED: 'Unsupported',
}

export default function History() {
  const [page, setPage] = useState(0)
  const { data, loading, error, refetch, remove } = useScanHistory(page)
  const [confirmId, setConfirmId] = useState<number | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [actionError, setActionError] = useState('')

  async function confirmDelete(id: number) {
    setDeleting(true)
    setActionError('')
    try {
      const wasLastOnPage = data?.content.length === 1 && page > 0
      await remove(id)
      if (wasLastOnPage) setPage(p => p - 1)
    } catch (err) {
      setActionError(getErrorMessage(err, 'Unable to delete this analysis.'))
    } finally {
      setDeleting(false)
      setConfirmId(null)
    }
  }

  return (
    <section className="simple-page">
      <div className="simple-page-heading">
        <div>
          <p className="eyebrow">YOUR LEAFDOC SPACE</p>
          <h1>Analysis History</h1>
          <p className="welcome-description">Your previous plant analyses, all in one place.</p>
        </div>
      </div>

      {loading && !data && (
        <p className="history-note"><LoaderCircle className="spin" size={18} /> Loading your history...</p>
      )}

      {error && (
        <p className="history-note history-error" role="alert">
          {error} <button type="button" className="history-link" onClick={refetch}>Try again</button>
        </p>
      )}

      {actionError && <p className="history-note history-error" role="alert">{actionError}</p>}

      {data && data.empty && !error && (
        <div className="history-empty">
          <h3>No analyses yet</h3>
          <p>Upload a leaf photo to create your first one.</p>
          <Link className="history-link" to="/analysis">Analyse a leaf</Link>
        </div>
      )}

      {data && !data.empty && (
        <ul className="history-list">
          {data.content.map(item => (
            <li className="history-row" key={item.id}>
              <Link className="history-main" to={`/history/${item.id}`}>
                <strong>{item.title}</strong>
                <span>{new Date(item.createdAt).toLocaleString()}</span>
              </Link>

              <span className={`status-badge status-${item.status.toLowerCase()}`}>
                {STATUS_LABEL[item.status]}
              </span>

              {confirmId === item.id ? (
                <span className="history-confirm">
                  Delete?
                  <button type="button" disabled={deleting} onClick={() => confirmDelete(item.id)}>Yes</button>
                  <button type="button" disabled={deleting} onClick={() => setConfirmId(null)}>No</button>
                </span>
              ) : (
                <button type="button" className="history-delete" aria-label="Delete analysis" onClick={() => setConfirmId(item.id)}>
                  <Trash2 size={17} />
                </button>
              )}
            </li>
          ))}
        </ul>
      )}

      {data && data.totalPages > 1 && (
        <div className="history-pager">
          <button type="button" disabled={data.first || loading} onClick={() => setPage(p => p - 1)}>Previous</button>
          <span>Page {data.number + 1} of {data.totalPages}</span>
          <button type="button" disabled={data.last || loading} onClick={() => setPage(p => p + 1)}>Next</button>
        </div>
      )}

      <div className="simple-page-banner history-page-banner">
        <img src={analysisHistoryImage} alt="A collection of different indoor plants arranged together in natural sunlight" />
        <div className="simple-page-banner-overlay" />
        <div className="simple-page-banner-copy">
          <span>YOUR PLANTS, YOUR JOURNEY</span>
          <h2>Every plant has a story<br />worth remembering.</h2>
        </div>
      </div>
    </section>
  )
}