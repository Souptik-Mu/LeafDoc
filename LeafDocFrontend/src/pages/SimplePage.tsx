import { useEffect, useState } from 'react'
import { Plus, UploadCloud, X, Leaf, LoaderCircle } from 'lucide-react'

import type { SimplePageProps } from '../types/SimplePage'
import { uploadLeafImage, type ScanResult } from '../services/scanService'

function SimplePage({
  title,
  subtitle,
  icon,
  bannerImage,
  bannerAlt,
  bannerTitle,
  bannerLabel,
}: SimplePageProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<ScanResult | null>(null)

  useEffect(() => {
    if (!selectedFile) {
      setPreview(null)
      return
    }

    const imageUrl = URL.createObjectURL(selectedFile)
    setPreview(imageUrl)

    return () => URL.revokeObjectURL(imageUrl)
  }, [selectedFile])

  function handleImageChange(
    event: React.ChangeEvent<HTMLInputElement>
  ) {
    const file = event.target.files?.[0]

    if (!file) return

    setError('')
    setResult(null)

    const allowedTypes = [
      'image/jpeg',
      'image/png',
      'image/webp',
    ]

    if (!allowedTypes.includes(file.type)) {
      setError('Please select a JPG, PNG or WebP image.')
      setSelectedFile(null)
      event.target.value = ''
      return
    }

    if (file.size > 2 * 1024 * 1024) {
      setError('Image size must not exceed 2 MB.')
      setSelectedFile(null)
      event.target.value = ''
      return
    }

    setSelectedFile(file)
  }

  async function handleUpload() {
    if (!selectedFile) {
      setError('Please select a leaf image first.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await uploadLeafImage(selectedFile)
      setResult(response)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Something went wrong during analysis.'
      )
    } finally {
      setLoading(false)
    }
  }

  function resetUpload() {
    setSelectedFile(null)
    setResult(null)
    setError('')
  }

  return (
    <section className="simple-page">
      <div className="simple-page-heading">
        <div className="simple-page-icon">{icon}</div>

        <div>
          <p className="eyebrow">YOUR LEAFDOC SPACE</p>
          <h1>{title}</h1>
          <p className="welcome-description">{subtitle}</p>
        </div>
      </div>

      {bannerImage && (
        <div
          className={`simple-page-banner ${
            title === 'Leaf Analysis'
              ? 'analysis-stage-banner'
              : title === 'Analysis History'
                ? 'history-page-banner'
                : title === 'Favourites'
                  ? 'favourites-page-banner'
                  : title === 'My Profile'
                    ? 'profile-page-banner'
                    : title === 'Settings'
                      ? 'settings-page-banner'
                      : ''
          }`}
        >
          <img
            src={bannerImage}
            alt={bannerAlt ?? 'Green plants growing in natural light'}
          />

          {title !== 'Leaf Analysis' && (
            <>
              <div className="simple-page-banner-overlay" />
              <div className="simple-page-banner-copy">
                <span>{bannerLabel ?? 'YOUR LEAFDOC JOURNEY'}</span>
                <h2>{bannerTitle ?? 'Every plant deserves a little attention.'}</h2>
              </div>
            </>
          )}
        </div>
      )}

      {title === 'Leaf Analysis' && (
        <>
          <div className="analysis-stage-caption">
            <span>{bannerLabel}</span>
            <h2>{bannerTitle}</h2>
            <p>
              Notice the changes, understand your plant's needs, and
              give it thoughtful care at every stage.
            </p>
          </div>

          <div className="leaf-upload-card">
            <div className="upload-heading">
              <Leaf size={25} />
              <div>
                <h2>Upload Your Leaf Image</h2>
                <p>
                  Select a clear picture of a plant leaf to check
                  its health.
                </p>
              </div>
            </div>

            <label
              htmlFor="leaf-image-input"
              className="leaf-upload-area"
            >
              {preview ? (
                <img
                  src={preview}
                  alt="Selected leaf preview"
                  className="leaf-preview"
                />
              ) : (
                <>
                  <UploadCloud size={42} />
                  <strong>Choose a leaf image</strong>
                  <span>Click here to browse your device</span>
                  <small>JPG, PNG or WebP · Maximum 2 MB</small>
                </>
              )}
            </label>

            <input
              id="leaf-image-input"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={handleImageChange}
              hidden
            />

            {selectedFile && (
              <div className="selected-file">
                <span>{selectedFile.name}</span>
                <button
                  type="button"
                  onClick={resetUpload}
                  aria-label="Remove selected image"
                  disabled={loading}
                >
                  <X size={18} />
                </button>
              </div>
            )}

            {error && (
              <p className="upload-error">{error}</p>
            )}

            <button
              type="button"
              className="analyse-button"
              onClick={handleUpload}
              disabled={!selectedFile || loading}
            >
              {loading ? (
                <>
                  <LoaderCircle className="spin-icon" size={19} />
                  Analysing Leaf...
                </>
              ) : (
                <>
                  <Leaf size={19} />
                  Analyse Leaf
                </>
              )}
            </button>

            {result && (
              <div className="scan-result">
                <h3>Analysis Result</h3>

                <p>
                  <strong>Crop:</strong>{' '}
                  {result.cropName || 'Not identified'}
                </p>

                <p>
                  <strong>Disease:</strong>{' '}
                  {result.disease?.name || 'Unknown diagnosis'}
                </p>

                <p>
                  <strong>Status:</strong> {result.scanStatus}
                </p>

                <p>
                  <strong>Healthy:</strong>{' '}
                  {result.healthy ? 'Yes' : 'No'}
                </p>

                {result.disease?.description && (
                  <p>
                    <strong>Description:</strong>{' '}
                    {result.disease.description}
                  </p>
                )}

                {result.disease?.symptoms && (
                  <>
                    <h4>Symptoms</h4>
                    <ul>
                      {result.disease.symptoms.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </>
                )}

                {result.disease?.causes && (
                  <>
                    <h4>Possible Causes</h4>
                    <ul>
                      {result.disease.causes.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </>
                )}

                {result.disease?.treatment && (
                  <>
                    <h4>Treatment</h4>
                    <ul>
                      {result.disease.treatment.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </>
                )}

                {result.disease?.prevention && (
                  <>
                    <h4>Prevention</h4>
                    <ul>
                      {result.disease.prevention.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </>
                )}

                <button
                  type="button"
                  className="analyse-button"
                  onClick={resetUpload}
                >
                  Analyse Another Image
                </button>
              </div>
            )}
          </div>
        </>
      )}

      {title !== 'Leaf Analysis' && (
        <div className="simple-page-note">
          <Plus size={19} />
          <div>
            <strong>Let's build your green space.</strong>
            <p>
              This section's features will be added next, based on
              the functions available in the LEAFDOC project.
            </p>
          </div>
        </div>
      )}
    </section>
  )
}

export default SimplePage
