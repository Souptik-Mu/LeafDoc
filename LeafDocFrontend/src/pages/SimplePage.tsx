import { useEffect, useRef, useState } from 'react'
import { ArrowUpRight, CheckCircle2, LoaderCircle, LogOut, UploadCloud } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import type { SimplePageProps } from '../types/SimplePage'
import { logout } from '../services/authService'

interface ScanResult {
  disease?: {
    name?: string
    description?: string
    symptoms?: string[]
    causes?: string[]
    treatment?: string[]
    prevention?: string[]
    careTips?: string[]
  }
  scanStatus?: string
  cropName?: string
  healthy?: boolean
}

async function analyseLeaf(file: File): Promise<ScanResult> {
  const apiBase = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') ?? ''
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${apiBase}/api/scans/analyze`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || 'Analysis failed. Please try again.')
  }

  return await response.json()
}

function SimplePage({ title, subtitle, bannerImage, bannerAlt, bannerTitle, bannerLabel }: SimplePageProps) {
  const fileInput = useRef<HTMLInputElement>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState<ScanResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [loggingOut, setLoggingOut] = useState(false)
  const navigate = useNavigate()

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])

  function chooseImage(file?: File) {
    if (!file) return
    if (!file.type.startsWith('image/')) {
      setError('Please choose an image file.')
      return
    }
    setSelectedFile(file)
    setPreview(URL.createObjectURL(file))
    setResult(null)
    setError('')
  }

  async function submitAnalysis() {
    if (!selectedFile || loading) return
    setLoading(true)
    setError('')
    try {
      setResult(await analyseLeaf(selectedFile))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  async function handleLogout() {
    if (loggingOut) return
    setLoggingOut(true)
    try {
      await logout()
    } catch {
      // Redirect even if the server session has already expired.
    } finally {
      localStorage.removeItem('leafdoc_user')
      sessionStorage.removeItem('leafdoc_user')
      navigate('/login', { replace: true })
    }
  }

  return (
    <section className="simple-page">
      <div className="simple-page-heading">
        
        <div>
          <p className="eyebrow">YOUR LEAFDOC SPACE</p>
          <h1>{title}</h1>
          <p className="welcome-description">{subtitle}</p>
        </div>
      </div>

      {title === 'Leaf Analysis' && (
        <section className="leaf-upload-panel">
          <div className="leaf-upload-heading">
            
            <div><span className="eyebrow">START YOUR CHECK-UP</span><h2>Upload a leaf image</h2><p>Choose a clear, well-lit photo showing the leaf you want to check.</p></div>
          </div>
          <input ref={fileInput} className="leaf-file-input" type="file" accept="image/png,image/jpeg,image/webp,image/*" onChange={event => chooseImage(event.target.files?.[0])} />
          <div className="leaf-upload-actions">
            {!selectedFile ? (
              <button type="button" className="leaf-choose-button" onClick={() => fileInput.current?.click()}><UploadCloud size={18} /> Upload image</button>
            ) : (
              <button type="button" className="leaf-analyse-button" disabled={loading} onClick={submitAnalysis}>
                {loading ? <><LoaderCircle className="spin" size={17} /> Analysing...</> : <>Analyse Image <ArrowUpRight size={17} /></>}
              </button>
            )}
            <span className="leaf-file-hint">{selectedFile ? selectedFile.name : 'Choose a JPG, PNG or WEBP leaf photo'}</span>
          </div>
          {preview && <div className="leaf-preview"><img src={preview} alt="Selected leaf preview" /><span>Image ready for analysis</span><button type="button" className="leaf-change-image" onClick={() => { setSelectedFile(null); setPreview(''); setResult(null); setError(''); if (fileInput.current) fileInput.current.value = '' }}>Choose another image</button></div>}
          {error && <p className="leaf-upload-error" role="alert">{error}</p>}
          {result && (
            <div className="leaf-result" aria-live="polite">
              <div className="leaf-result-title"><CheckCircle2 size={21} /><div><span>ANALYSIS RESULT</span><h3>{result.disease?.name || result.scanStatus || 'Analysis complete'}</h3></div></div>
              {result.cropName && <p><strong>Crop:</strong> {result.cropName}</p>}
              {result.disease?.description && <p>{result.disease.description}</p>}
              {result.healthy !== undefined && <span className={`leaf-health-status ${result.healthy ? 'healthy' : 'attention'}`}>{result.healthy ? 'Healthy leaf' : 'Further care may be needed'}</span>}
              {(['symptoms', 'causes', 'treatment', 'prevention', 'careTips'] as const).map(key => {
                const values = result.disease?.[key]
                if (!values?.length) return null
                const label = key === 'careTips' ? 'Care tips' : key.charAt(0).toUpperCase() + key.slice(1)
                return <div className="leaf-result-list" key={key}><strong>{label}</strong><ul>{values.map((item, index) => <li key={`${key}-${index}`}>{item}</li>)}</ul></div>
              })}
            </div>
          )}
        </section>
      )}

      {bannerImage && title !== 'Leaf Analysis' && (
        <div className={`simple-page-banner ${title === 'Analysis History' ? 'history-page-banner' : title === 'Favourites' ? 'favourites-page-banner' : title === 'My Profile' ? 'profile-page-banner' : title === 'Settings' ? 'settings-page-banner' : ''}`}>
          <img src={bannerImage} alt={bannerAlt ?? 'Green plants growing in natural light'} />
          <div className="simple-page-banner-overlay" />
          <div className="simple-page-banner-copy">
            <span>{title === 'Analysis History' ? 'YOUR PLANTS, YOUR JOURNEY' : title === 'Favourites' ? 'A COLLECTION CLOSE TO YOUR HEART' : title === 'My Profile' ? 'YOUR PERSONAL LEAFDOC SPACE' : title === 'Settings' ? 'YOUR PREFERENCES, YOUR WAY' : 'GROW AT YOUR OWN PACE'}</span>
            <h2>{title === 'Analysis History' ? <>Every plant has a story<br />worth remembering.</> : title === 'Favourites' ? <>The plants you love,<br />all in one place.</> : title === 'My Profile' ? <>Your space,<br />your gardening journey.</> : title === 'Settings' ? <>Make your space<br />feel just right.</> : <>Every plant deserves<br />a little attention.</>}</h2>
          </div>
        </div>
      )}

      {title === 'Leaf Analysis' && bannerImage && (
        <div className="analysis-bottom-image">
          <img src={bannerImage} alt={bannerAlt ?? 'Leaf health and plant care illustration'} />
        </div>
      )}

      {title === 'Leaf Analysis' && bannerTitle && (
        <div className="analysis-stage-caption">
          <span>{bannerLabel}</span><h2>{bannerTitle}</h2>
          <p>Notice the changes, understand your plant's needs, and give it thoughtful care at every stage.</p>
        </div>
      )}

      {title === 'My Profile' ? (
        <div className="profile-logout-panel"><div><strong>Account session</strong><p>Sign out of your LeafDoc account on this device.</p></div><button type="button" onClick={handleLogout} disabled={loggingOut}><LogOut size={17} /> {loggingOut ? 'Signing out...' : 'Log out'}</button></div>
      ) : null}
    </section>
  )
}

export default SimplePage
