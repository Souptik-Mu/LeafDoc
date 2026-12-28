import { useEffect, useState } from 'react'
import { CheckCircle2, Info, Leaf } from 'lucide-react'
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
  const card = result.diagnosisCard
  const [checked, setChecked] = useState<Record<number, boolean>>({})

  useEffect(() => { setChecked({}) }, [result.createdAt])

  const Icon = result.scanStatus === 'HEALTHY' ? CheckCircle2 : card ? Leaf : Info

  return (
    <div className="leaf-result" aria-live="polite">
      <div className="leaf-result-title">
        <Icon size={21} />
        <div>
          <span>ANALYSIS RESULT</span>
          <h3>{card?.headline ?? disease?.name ?? copy.message}</h3>
        </div>
      </div>

      {result.imageUrl && (
        <img src={result.imageUrl} alt="Analysed leaf" style={{ maxWidth: '100%', borderRadius: 12, margin: '12px 0' }} />
      )}

      <div className="leaf-result-badges">
        <span className={`leaf-health-status ${copy.tone}`}>{copy.badge}</span>
        {card && card.status !== 'HEALTHY' && <span className="leaf-urgency">{card.urgency}</span>}
      </div>

      {card ? (
        <>
          <div className="leaf-confidence">
            <div className="leaf-confidence-head">
              <span>Confidence: <strong>{card.confidenceBand.toLowerCase()}</strong></span>
              <strong>{card.confidencePercent}%</strong>
            </div>
            <div className="leaf-confidence-bar">
              <div className={card.confidenceBand.toLowerCase()} style={{ width: `${card.confidencePercent}%` }} />
            </div>
          </div>

          {card.summary && <p>{card.summary}</p>}
          {result.cropName && <p className="leaf-crop-line"><strong>Crop:</strong> {result.cropName}</p>}

          {card.nextSteps.length > 0 && (
            <div className="leaf-result-list">
              <strong>What to do next</strong>
              <div className="leaf-steps">
                {card.nextSteps.map((step, i) => (
                  <label className={`leaf-step ${checked[i] ? 'done' : ''}`} key={`step-${i}`}>
                    <input
                      type="checkbox"
                      checked={!!checked[i]}
                      onChange={() => setChecked(prev => ({ ...prev, [i]: !prev[i] }))}
                    />
                    <span>{step}</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          {card.alternatives.length > 0 && (
            <div className="leaf-alternatives">
              <span>Also considered:</span>
              {card.alternatives.map((alt, i) => (
                <span className="leaf-alt-chip" key={`alt-${i}`}>
                  {alt.displayName} · {alt.percent}%
                </span>
              ))}
            </div>
          )}

          {card.photoQuality?.rating !== 'GOOD' && card.photoQuality?.tips.length ? (
            <div className="leaf-photo-tips">
              <strong>Photo tips</strong>
              <ul>{card.photoQuality.tips.map((tip, i) => <li key={`tip-${i}`}>{tip}</li>)}</ul>
            </div>
          ) : null}

          <details className="leaf-expander">
            <summary>Full care guide</summary>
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
          </details>

          {card.details?.rawPredictions.length ? (
            <details className="leaf-expander">
              <summary>Technical details</summary>
              {card.details.modelInfo && (
                <p className="leaf-model-info">
                  Model: {card.details.modelInfo.modelName} {card.details.modelInfo.modelVersion}
                </p>
              )}
              <ul className="leaf-raw-predictions">
                {card.details.rawPredictions.map((p, i) => (
                  <li key={`raw-${i}`}>{p.mlClassLabel} — {(p.confidenceScore * 100).toFixed(1)}%</li>
                ))}
              </ul>
            </details>
          ) : null}
        </>
      ) : (
        <>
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
        </>
      )}

      <p style={{ opacity: 0.6, fontSize: 13 }}>Analysed on {new Date(result.createdAt).toLocaleString()}</p>
    </div>
  )
}
