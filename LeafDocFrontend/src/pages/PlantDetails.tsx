
import { useEffect, useState, type ChangeEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, ImagePlus, LoaderCircle, Sprout, Trash2 } from 'lucide-react'

import { plantApi } from '../api/plantApi'
import { getErrorMessage } from '../api/axios'
import type { Plant, PlantImage } from '../types/plant'

import './PlantDetails.css'

export default function PlantDetails() {
  const { plantId: id } = useParams<{ plantId: string }>()
  const navigate = useNavigate()

  const plantId = Number(id)

  const [plant, setPlant] = useState<Plant | null>(null)
  const [images, setImages] = useState<PlantImage[]>([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function loadDetails() {
    if (!Number.isInteger(plantId) || plantId <= 0) {
      setError('Invalid plant ID.')
      setLoading(false)
      return
    }

    try {
      setError('')

      const [plantData, imageData] = await Promise.all([
        plantApi.getPlant(plantId),
        plantApi.getPlantImages(plantId),
      ])

      setPlant(plantData)
      setImages(imageData.content ?? [])
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load plant details.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadDetails()
  }, [plantId])

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    if (!file) return

    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setError('Please select a JPG, PNG or WEBP image.')
      event.target.value = ''
      return
    }

    setUploading(true)
    setError('')
    setSuccess('')

    try {
      await plantApi.uploadPlantImage(plantId, file)
      await loadDetails()
      setSuccess('Plant photo uploaded successfully.')
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to upload this photo.'))
    } finally {
      setUploading(false)
      event.target.value = ''
    }
  }

  async function handleDeleteImage(imageId: number) {
    if (!window.confirm('Are you sure you want to delete this plant photo?')) {
      return
    }

    try {
      setError('')
      setSuccess('')

      await plantApi.deletePlantImage(plantId, imageId)

      setImages(current =>
        current.filter(image => image.id !== imageId)
      )

      setSuccess('Plant photo deleted successfully.')
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to delete this photo.'))
    }
  }

  if (loading) {
    return (
      <section className="simple-page">
        <p>Loading plant details...</p>
      </section>
    )
  }

  if (!plant) {
    return (
      <section className="simple-page">
        <p className="plant-details-error">{error || 'Plant not found.'}</p>
        <button
          type="button"
          className="plant-back-button"
          onClick={() => navigate('/garden')}
        >
          <ArrowLeft size={17} /> Back to My Garden
        </button>
      </section>
    )
  }

  return (
    <section className="simple-page plant-details-page">
      <button
        type="button"
        className="plant-back-button"
        onClick={() => navigate('/garden')}
      >
        <ArrowLeft size={17} /> Back to My Garden
      </button>

      <div className="simple-page-heading">
        <div>
          <p className="eyebrow">YOUR LEAFDOC SPACE</p>
          <h1>{plant.nickname}</h1>
          <p className="welcome-description">
            Your personal plant details and photo collection.
          </p>
        </div>
      </div>

      <div className="plant-info-panel">
        <div className="plant-info-icon">
          <Sprout size={30} />
        </div>
        <div>
          <span className="garden-crop-label">CROP TYPE</span>
          <h2>{plant.cropType}</h2>
          <p>Plant ID: {plant.id}</p>
        </div>
      </div>

      <div className="plant-photos-toolbar">
        <div>
          <h2>Plant Photos</h2>
          <p>Keep photographs of this plant together.</p>
        </div>

        <label className="plant-upload-button">
          {uploading
            ? <LoaderCircle className="spin" size={17} />
            : <ImagePlus size={17} />}
          {uploading ? 'Uploading...' : 'Upload More Photos'}
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={handleUpload}
            disabled={uploading}
            hidden
          />
        </label>
      </div>

      {error && (
        <p className="plant-details-error" role="alert">
          {error}
        </p>
      )}

      {success && (
        <p className="plant-details-success" role="status">
          {success}
        </p>
      )}

      {images.length === 0 ? (
        <div className="plant-photos-empty">
          <ImagePlus size={34} />
          <h3>No photos uploaded yet</h3>
          <p>Upload your first photo to start this plant's photo collection.</p>
        </div>
      ) : (
        <div className="plant-photos-grid">
          {images.map(image => (
            <article className="plant-photo-card" key={image.id}>
              <img
                src={image.imageUrl}
                alt={`${plant.nickname} photo`}
              />

              <div className="plant-photo-footer">
                <span>{new Date(image.createdAt).toLocaleString()}</span>

                <button
                  type="button"
                  onClick={() => void handleDeleteImage(image.id)}
                  title="Delete photo"
                  aria-label="Delete photo"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}
