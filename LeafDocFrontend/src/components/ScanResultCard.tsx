import { CheckCircle2 } from 'lucide-react'
import type { ScanResponse, ScanStatus } from '../types/scan'

const STATUS_COPY: Record<ScanStatus, { badge: string; tone: 'healthy' | 'attention'; message: string }> = {
  HEALTHY: { badge: 'Healthy leaf', tone: 'healthy', message: 'Your leaf looks healthy.' },
  DISEASE_DETECTED: { badge: 'Further care may be needed', tone: 'attention', message: 'A disease was detected.' },
  UNCERTAIN: { badge: 'Not certain', tone: 'attention', message: "We're not confident enough to name a disease. Try a clearer, well-lit photo." },
  UNSUPPORTED: { badge: 'Not supported', tone: 'attention', message: "This leaf or crop isn't supported yet." },
}

const LIST_KEYS = ['symptoms', 'causes', 'treatment', 'prevention', 'careTips'] as const

export default function ScanResultCard({ result }: { result: ScanResponse }) {
  const copy = STATUS_COPY[result.scanStatus]
  const disease = result.disease

  return (
    <div className="leaf-result" aria-live="polite">
      <div className="leaf-result-title">
        <CheckCircle2 size={21} />
        <div>
          <span>ANALYSIS RESULT</span>
          <h3>{disease?.name ?? copy.message}</h3>
        </div>
      </div>

      {result.imageUrl && (
        <img src={result.imageUrl} alt="Analysed leaf" style={{ maxWidth: '100%', borderRadius: 12, margin: '12px 0' }} />
      )}

      <span className={`leaf-health-status ${copy.tone}`}>{copy.badge}</span>
      {disease && <p>{copy.message}</p>}
      {result.cropName && <p><strong>Crop:</strong> {result.cropName}</p>}
      {disease?.description && <p>{disease.description}</p>}

      {LIST_KEYS.map(key => {
        const values = disease?.[key]
        if (!values?.length) return null
        const label = key === 'careTips' ? 'Care tips' : key.charAt(0).toUpperCase() + key.slice(1)
        return (
          <div className="leaf-result-list" key={key}>
            <strong>{label}</strong>
            <ul>{values.map((item, i) => <li key={`${key}-${i}`}>{item}</li>)}</ul>
          </div>
        )
      })}

      <p style={{ opacity: 0.6, fontSize: 13 }}>Analysed on {new Date(result.createdAt).toLocaleString()}</p>
    </div>
  )
}