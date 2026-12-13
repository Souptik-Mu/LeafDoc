import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ArrowUpRight, LoaderCircle, UploadCloud } from 'lucide-react'

import { scanService } from '../services/scanService'
import { getErrorMessage } from '../api/axios'
import ScanResultCard from '../components/ScanResultCard'
import { useSettings } from '../context/SettingsContext'
import type { ScanResponse } from '../types/scan'

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const MAX_BYTES = 2 * 1024 * 1024 // backend limit: 2 MB

type AnalysisProps = {
  bannerImage?: string
  bannerAlt?: string
  bannerTitle?: ReactNode
  bannerLabel?: string
}

export default function Analysis({ bannerImage, bannerAlt, bannerTitle, bannerLabel }: AnalysisProps) {
  const fileInput = useRef<HTMLInputElement>(null)
  const { showAnalysisNotification } = useSettings()
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState<ScanResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])

  function chooseImage(file?: File) {
    if (!file) return
    if (!ALLOWED_TYPES.includes(file.type)) {
      setError('Please choose a JPG, PNG or WEBP image.')
      return
    }
    if (file.size > MAX_BYTES) {
      setError('Image is too large. Please choose one under 2 MB.')
      return
    }
    setSelectedFile(file)
    setPreview(URL.createObjectURL(file))
    setResult(null)
    setError('')
  }

  function reset() {
    setSelectedFile(null)
    setPreview('')
    setResult(null)
    setError('')
    if (fileInput.current) fileInput.current.value = ''
  }

  async function submitAnalysis() {
    if (!selectedFile || loading) return
    setLoading(true)
    setError('')
    try {
      const scanResult = await scanService.create(selectedFile)
      setResult(scanResult)
      const resultDescription = scanResult.disease?.name
        ? `Analysis result: ${scanResult.disease.name}`
        : `Analysis result: ${scanResult.scanStatus.replaceAll('_', ' ').toLowerCase()}`
      showAnalysisNotification('LeafDoc analysis complete', resultDescription)
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to analyse this image. Please try another clear leaf photo.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="simple-page">
      <div className="simple-page-heading">
        <div>
          <p className="eyebrow">YOUR LEAFDOC SPACE</p>
          <h1>Leaf Analysis</h1>
          <p className="welcome-description">Upload a leaf photo to explore its health and possible disease.</p>
        </div>
      </div>

      <section className="leaf-upload-panel">
        <div className="leaf-upload-heading">
          <div>
            <span className="eyebrow">START YOUR CHECK-UP</span>
            <h2>Upload a leaf image</h2>
            <p>Choose a clear, well-lit photo showing the leaf you want to check.</p>
          </div>
        </div>

        <input
          ref={fileInput}
          className="leaf-file-input"
          type="file"
          accept="image/png,image/jpeg,image/webp"
          onChange={event => chooseImage(event.target.files?.[0])}
        />

        <div className="leaf-upload-actions">
          {!selectedFile ? (
            <button type="button" className="leaf-choose-button" onClick={() => fileInput.current?.click()}>
              <UploadCloud size={18} /> Upload image
            </button>
          ) : (
            <button type="button" className="leaf-analyse-button" disabled={loading} onClick={submitAnalysis}>
              {loading ? <><LoaderCircle className="spin" size={17} /> Analysing...</> : <>Analyse Image <ArrowUpRight size={17} /></>}
            </button>
          )}
          <span className="leaf-file-hint">{selectedFile ? selectedFile.name : 'JPG, PNG or WEBP, up to 2 MB'}</span>
        </div>

        {preview && (
          <div className="leaf-preview">
            <img src={preview} alt="Selected leaf preview" />
            <span>Image ready for analysis</span>
            <button type="button" className="leaf-change-image" onClick={reset}>Choose another image</button>
          </div>
        )}

        {error && <p className="leaf-upload-error" role="alert">{error}</p>}
        {result && <ScanResultCard result={result} />}
      </section>

      {bannerImage && (
        <div className="analysis-bottom-image">
          <img src={bannerImage} alt={bannerAlt ?? 'Leaf health and plant care illustration'} />
        </div>
      )}

      {bannerTitle && (
        <div className="analysis-stage-caption">
          <span>{bannerLabel}</span>
          <h2>{bannerTitle}</h2>
          <p>Notice the changes, understand your plant's needs, and give it thoughtful care at every stage.</p>
        </div>
      )}
    </section>
  )
}