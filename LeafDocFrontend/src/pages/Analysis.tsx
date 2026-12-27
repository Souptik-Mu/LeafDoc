
import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ArrowUpRight, LoaderCircle, UploadCloud } from 'lucide-react'

import { scanService } from '../services/scanService'
import { getErrorMessage } from '../api/axios'
import ScanResultCard from '../components/ScanResultCard'
import { useSettings } from '../context/SettingsContext'
import type { ScanResponse } from '../types/scan'

const ALLOWED_TYPES = ['image/jpeg', 'image/png']
const ALLOWED_EXTENSIONS = ['.jpg', '.jpeg', '.png']
const MAX_BYTES = 2 * 1024 * 1024 // 2 MB

type AnalysisProps = {
  bannerImage?: string
  bannerAlt?: string
  bannerTitle?: ReactNode
  bannerLabel?: string
}

type ImageValidationResult = {
  valid: boolean
  message: string
}

function validateImageFile(file: File | null | undefined): ImageValidationResult {
  if (!file) {
    return {
      valid: false,
      message: 'Please select a leaf image before continuing.',
    }
  }

  if (file.size === 0) {
    return {
      valid: false,
      message: 'The selected image is empty. Please choose another image.',
    }
  }

  if (file.size > MAX_BYTES) {
    return {
      valid: false,
      message: 'Image is too large. Please choose an image of 2 MB or smaller.',
    }
  }

  const extension = file.name
    .slice(file.name.lastIndexOf('.'))
    .toLowerCase()

  if (!ALLOWED_EXTENSIONS.includes(extension)) {
    return {
      valid: false,
      message: 'Invalid file extension. Only JPG and PNG images are supported.',
    }
  }

  if (!ALLOWED_TYPES.includes(file.type)) {
    return {
      valid: false,
      message: 'Invalid image format. Please select a valid JPG or PNG image.',
    }
  }

  return {
    valid: true,
    message: '',
  }
}

function validateImageReadable(file: File): Promise<ImageValidationResult> {
  return new Promise(resolve => {
    let objectUrl = ''

    try {
      objectUrl = URL.createObjectURL(file)

      const image = new Image()

      image.onload = () => {
        const readable = image.naturalWidth > 0 && image.naturalHeight > 0

        resolve({
          valid: readable,
          message: readable
            ? ''
            : 'The selected image has invalid dimensions or cannot be opened.',
        })

        URL.revokeObjectURL(objectUrl)
      }

      image.onerror = () => {
        URL.revokeObjectURL(objectUrl)

        resolve({
          valid: false,
          message: 'This image is corrupted or cannot be opened. Please choose another image.',
        })
      }

      image.src = objectUrl
    } catch {
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl)
      }

      resolve({
        valid: false,
        message: 'Unable to read this image. Please choose another image.',
      })
    }
  })
}

export default function Analysis({
  bannerImage,
  bannerAlt,
  bannerTitle,
  bannerLabel,
}: AnalysisProps) {
  const fileInput = useRef<HTMLInputElement>(null)
  const selectionCheckRef = useRef(0)

  const { showAnalysisNotification } = useSettings()

  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [preview, setPreview] = useState('')
  const [validating, setValidating] = useState(false)
  const [result, setResult] = useState<ScanResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // Release the previous preview URL when it is replaced or removed.
  useEffect(() => {
    return () => {
      if (preview) {
        URL.revokeObjectURL(preview)
      }
    }
  }, [preview])

  async function chooseImage(file?: File) {
    // Ignore cancellation of the file picker.
    if (!file) return

    const currentCheck = ++selectionCheckRef.current

    // Clear the previous selection so an invalid new file cannot
    // accidentally leave the old image ready for analysis.
    setSelectedFile(null)
    setPreview('')
    setResult(null)
    setError('')

    const basicValidation = validateImageFile(file)

    if (!basicValidation.valid) {
      setError(basicValidation.message)

      if (fileInput.current) {
        fileInput.current.value = ''
      }

      return
    }

    setValidating(true)

    try {
      const readability = await validateImageReadable(file)

      // Ignore an earlier validation if the user selected another file.
      if (currentCheck !== selectionCheckRef.current) return

      if (!readability.valid) {
        setError(readability.message)

        if (fileInput.current) {
          fileInput.current.value = ''
        }

        return
      }

      const previewUrl = URL.createObjectURL(file)

      setSelectedFile(file)
      setPreview(previewUrl)
      setError('')
    } catch {
      if (currentCheck === selectionCheckRef.current) {
        setError('Unable to process this image. Please choose another file.')
      }
    } finally {
      if (currentCheck === selectionCheckRef.current) {
        setValidating(false)
      }
    }
  }

  function reset() {
    // Invalidate any image validation currently in progress.
    selectionCheckRef.current += 1

    setSelectedFile(null)
    setPreview('')
    setResult(null)
    setError('')
    setValidating(false)

    if (fileInput.current) {
      fileInput.current.value = ''
    }
  }

  async function submitAnalysis() {
    if (!selectedFile || loading || validating) {
      return
    }

    // Validate again before sending the image to the backend.
    const validation = validateImageFile(selectedFile)

    if (!validation.valid) {
      setError(validation.message)
      return
    }

    setLoading(true)
    setError('')

    try {
      const scanResult = await scanService.create(selectedFile)

      setResult(scanResult)

      const resultDescription = scanResult.disease?.name
        ? `Analysis result: ${scanResult.disease.name}`
        : `Analysis result: ${scanResult.scanStatus.replaceAll('_', ' ').toLowerCase()}`

      showAnalysisNotification(
        'LeafDoc analysis complete',
        resultDescription,
      )
    } catch (err) {
      setError(
        getErrorMessage(
          err,
          'Unable to analyse this image. Please try another clear leaf photo.',
        ),
      )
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
          <p className="welcome-description">
            Upload a leaf photo to explore its health and possible disease.
          </p>
        </div>
      </div>

      <section className="leaf-upload-panel">
        <div className="leaf-upload-heading">
          <div>
            <span className="eyebrow">START YOUR CHECK-UP</span>
            <h2>Upload a leaf image</h2>
            <p>
              Choose a clear, well-lit photo showing the leaf you want to check.
            </p>
          </div>
        </div>

        <input
          ref={fileInput}
          className="leaf-file-input"
          type="file"
          accept=".jpg,.jpeg,.png,image/jpeg,image/png"
          disabled={loading || validating}
          onChange={event => {
            void chooseImage(event.target.files?.[0])
          }}
        />

        <div className="leaf-upload-actions">
          {!selectedFile ? (
            <button
              type="button"
              className="leaf-choose-button"
              disabled={loading || validating}
              onClick={() => fileInput.current?.click()}
            >
              {validating ? (
                <>
                  <LoaderCircle className="spin" size={17} />
                  Validating image...
                </>
              ) : (
                <>
                  <UploadCloud size={18} />
                  Upload image
                </>
              )}
            </button>
          ) : (
            <button
              type="button"
              className="leaf-analyse-button"
              disabled={loading || validating}
              onClick={submitAnalysis}
            >
              {loading ? (
                <>
                  <LoaderCircle className="spin" size={17} />
                  Analysing...
                </>
              ) : (
                <>
                  Analyse Image
                  <ArrowUpRight size={17} />
                </>
              )}
            </button>
          )}

          <span className="leaf-file-hint">
            {selectedFile
              ? selectedFile.name
              : 'JPG or PNG, up to 2 MB'}
          </span>
        </div>

        {preview && (
          <div className="leaf-preview">
            <img src={preview} alt="Selected leaf preview" />

            <span>Image ready for analysis</span>

            <button
              type="button"
              className="leaf-change-image"
              disabled={loading}
              onClick={reset}
            >
              Choose another image
            </button>
          </div>
        )}

        {error && (
          <p className="leaf-upload-error" role="alert">
            {error}
          </p>
        )}

        {result && <ScanResultCard result={result} />}
      </section>

      {bannerImage && (
        <div className="analysis-bottom-image">
          <img
            src={bannerImage}
            alt={bannerAlt ?? 'Leaf health and plant care illustration'}
          />
        </div>
      )}

      {bannerTitle && (
        <div className="analysis-stage-caption">
          <span>{bannerLabel}</span>
          <h2>{bannerTitle}</h2>
          <p>
            Notice the changes, understand your plant's needs, and give it
            thoughtful care at every stage.
          </p>
        </div>
      )}
    </section>
  )
}
