
import { useEffect, useState, type FormEvent } from 'react'
import {
  ArrowRight,
  Leaf,
  Pencil,
  Plus,
  ScanLine,
  Sprout,
  Trash2,
  X,
  Check,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import { plantApi } from '../api/plantApi'
import { getErrorMessage } from '../api/axios'
import { useSettings } from '../context/SettingsContext'
import type { Plant } from '../types/plant'
import './Garden.css'

const CROPS = [
  'Tomato',
  'Potato',
  'Pepper',
  'Apple',
  'Peach',
  'Soybean',
  'Orange',
]

type GardenProps = {
  bannerImage: string
  bannerAlt?: string
}

function Garden({ bannerImage, bannerAlt }: GardenProps) {
  const navigate = useNavigate()
  const { gardenView, gardenSort } = useSettings()

  const [plants, setPlants] = useState<Plant[]>([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [renamingId, setRenamingId] = useState<number | null>(null)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editingName, setEditingName] = useState('')
  const [showForm, setShowForm] = useState(false)

  const [plantName, setPlantName] = useState('')
  const [cropName, setCropName] = useState(CROPS[0])
  const [selectedImage, setSelectedImage] = useState<File | null>(null)

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const displayedPlants = [...plants].sort((a, b) => {
    switch (gardenSort) {
      case 'oldest':
        return a.id - b.id
      case 'name-asc':
        return a.nickname.localeCompare(b.nickname)
      case 'name-desc':
        return b.nickname.localeCompare(a.nickname)
      case 'crop-asc':
        return a.cropType.localeCompare(b.cropType)
      case 'recent':
      default:
        return b.id - a.id
    }
  })

  async function loadPlants() {
    setLoading(true)
    setError('')

    try {
      const response = await plantApi.getMyPlants()
      setPlants(response.content ?? [])
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load your garden.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadPlants()
  }, [])

  async function handleAddPlant(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const cleanPlantName = plantName.trim()

    if (!cleanPlantName) {
      setError('Please enter a name for your plant.')
      return
    }

    if (cleanPlantName.length > 20) {
      setError('Plant name must be 20 characters or fewer.')
      return
    }

    if (
      selectedImage &&
      !['image/jpeg', 'image/png', 'image/webp'].includes(selectedImage.type)
    ) {
      setError('Please select a JPG, PNG or WEBP image.')
      return
    }

    setSubmitting(true)
    setError('')
    setSuccess('')

    try {
      // Get the existing plant IDs before creating the new plant.
      const previousPlants = await plantApi.getMyPlants()
      const previousIds = new Set(
        previousPlants.content.map(plant => plant.id)
      )

      // Create the plant using the existing backend API.
      await plantApi.createPlant({
        nickname: cleanPlantName,
        cropName,
      })

      // Fetch the collection again to identify the newly created plant.
      const updatedPlants = await plantApi.getMyPlants()

      const createdPlant = updatedPlants.content.find(
        plant => !previousIds.has(plant.id)
      )

      setPlants(updatedPlants.content)

      if (!createdPlant) {
        setError(
          'Your plant may have been saved, but its ID could not be identified. Please refresh My Garden.'
        )
        return
      }

      // Upload the selected image after the plant has been created.
      if (selectedImage) {
        try {
          await plantApi.uploadPlantImage(createdPlant.id, selectedImage)
        } catch (imageError) {
          setPlantName('')
          setCropName(CROPS[0])
          setSelectedImage(null)
          setShowForm(false)

          setError(
            `Your plant was saved, but its photo could not be uploaded. ${getErrorMessage(
              imageError,
              'Please open Plant Details and try uploading the photo again.'
            )}`
          )
          return
        }
      }

      // Reset the form and refresh the collection.
      setPlantName('')
      setCropName(CROPS[0])
      setSelectedImage(null)
      setShowForm(false)

      await loadPlants()

      setSuccess(
        selectedImage
          ? 'Your plant and its photo have been added successfully.'
          : 'Your plant has been added to My Garden.'
      )
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to add this plant.'))
    } finally {
      setSubmitting(false)
    }
  }

  function handleStartRename(plant: Plant) {
    setEditingId(plant.id)
    setEditingName(plant.nickname)
    setError('')
    setSuccess('')
  }

  function handleCancelRename() {
    setEditingId(null)
    setEditingName('')
  }

  async function handleRenamePlant(plant: Plant) {
    const cleanName = editingName.trim()

    if (!cleanName) {
      setError('Plant name cannot be empty.')
      return
    }

    if (cleanName.length > 20) {
      setError('Plant name must be 20 characters or fewer.')
      return
    }

    if (cleanName === plant.nickname) {
      handleCancelRename()
      return
    }

    setRenamingId(plant.id)
    setError('')
    setSuccess('')

    const previousNickname = plant.nickname
    // Update the card immediately; restore the previous name if the API fails.
    setPlants(current =>
      current.map(item =>
        item.id === plant.id ? { ...item, nickname: cleanName } : item
      )
    )
    setEditingId(null)
    setEditingName('')

    try {
      const updatedPlant = await plantApi.renamePlant(plant.id, cleanName)
      const confirmedName = updatedPlant.nickname || cleanName

      setPlants(current =>
        current.map(item =>
          item.id === plant.id ? { ...item, nickname: confirmedName } : item
        )
      )

      setEditingId(null)
      setEditingName('')
      setSuccess(`Plant renamed successfully to "${confirmedName}".`)
    } catch (err) {
      setPlants(current =>
        current.map(item =>
          item.id === plant.id ? { ...item, nickname: previousNickname } : item
        )
      )
      setError(getErrorMessage(err, 'Unable to rename this plant.'))
    } finally {
      setRenamingId(null)
    }
  }

  async function handleDeletePlant(plant: Plant) {
    const confirmed = window.confirm(
      `Are you sure you want to remove "${plant.nickname}" from your garden?`
    )

    if (!confirmed) return

    setDeletingId(plant.id)
    setError('')
    setSuccess('')
    const previousPlants = plants
    // Remove the card immediately; restore it if the server rejects deletion.
    setPlants(current => current.filter(item => item.id !== plant.id))

    try {
      await plantApi.deletePlant(plant.id)
      setSuccess(`${plant.nickname} was removed from your garden.`)
    } catch (err) {
      setPlants(previousPlants)
      setError(getErrorMessage(err, 'Unable to remove this plant.'))
    } finally {
      setDeletingId(null)
    }
  }

  function openPlantDetails(plantId: number) {
    navigate(`/garden/${plantId}`)
  }

  function openLeafAnalysis() {
    navigate('/analysis')
  }

  return (
    <section className="simple-page garden-page">
      <div className="simple-page-heading">
        <div>
          <p className="eyebrow">YOUR LEAFDOC SPACE</p>
          <h1>My Garden</h1>
          <p className="welcome-description">
            A home for every plant you care for.
          </p>
        </div>
      </div>

      <div className="simple-page-banner garden-page-banner">
        <img
          src={bannerImage}
          alt={bannerAlt ?? 'A beautiful garden with green plants'}
        />
        <div className="simple-page-banner-overlay" />
        <div className="simple-page-banner-copy">
          <span>YOUR PLANTS, YOUR LITTLE WORLD</span>
          <h2>
            Every plant deserves
            <br />
            a little attention.
          </h2>
        </div>
      </div>

      <div className="garden-content">
        <div className="garden-toolbar">
          <div>
            <p className="eyebrow">GROW SOMETHING GOOD</p>
            <h2>Your plants</h2>
            <p className="garden-description">
              Keep your plants together and follow their health journey.
            </p>
          </div>

          <button
            type="button"
            className="garden-add-button"
            onClick={() => {
              setShowForm(value => !value)
              setError('')
              setSuccess('')
            }}
          >
            {showForm ? <X size={18} /> : <Plus size={18} />}
            {showForm ? 'Close form' : 'Add Plant'}
          </button>
        </div>

        {error && (
          <div className="garden-message garden-error" role="alert">
            {error}
          </div>
        )}

        {success && (
          <div className="garden-message garden-success" role="status">
            {success}
          </div>
        )}

        {showForm && (
          <form className="garden-form" onSubmit={handleAddPlant}>
            <div className="garden-form-heading">
              <Sprout size={22} />
              <div>
                <h3>Add a new plant</h3>
                <p>Enter a plant name, select its crop type and add a photo.</p>
              </div>
            </div>

            <div className="garden-form-fields">
              <label>
                Plant Name
                <input
                  type="text"
                  value={plantName}
                  onChange={event => setPlantName(event.target.value)}
                  placeholder="e.g. My Tomato Plant"
                  maxLength={20}
                  required
                />
                <small>Maximum 20 characters.</small>
              </label>

              <label>
                Crop type
                <select
                  value={cropName}
                  onChange={event => setCropName(event.target.value)}
                  required
                >
                  {CROPS.map(crop => (
                    <option key={crop} value={crop}>
                      {crop}
                    </option>
                  ))}
                </select>
                <small>Select the plant's actual crop type.</small>
              </label>

              <label className="garden-image-field">
                Upload Plant Image
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={event =>
                    setSelectedImage(event.target.files?.[0] ?? null)
                  }
                  disabled={submitting}
                />
                <small>
                  {selectedImage
                    ? `Selected: ${selectedImage.name}`
                    : 'Choose a JPG, PNG or WEBP image. Optional.'}
                </small>
              </label>
            </div>

            <button
              type="submit"
              className="garden-submit-button"
              disabled={submitting}
            >
              <Plus size={17} />
              {submitting ? 'Saving plant...' : 'Save Plant'}
            </button>
          </form>
        )}

        <div className="garden-list-heading">
          <h3>My plant collection</h3>
          <span>
            {plants.length} {plants.length === 1 ? 'plant' : 'plants'}
          </span>
        </div>

        {loading ? (
          <div className={`garden-plant-grid garden-skeleton-grid ${gardenView === 'list' ? 'garden-plant-list' : ''}`} role="status" aria-label="Loading your plants">
            {Array.from({ length: 3 }).map((_, index) => (
              <article className="garden-plant-card garden-skeleton-card" key={index}>
                <div className="garden-skeleton-image skeleton-shimmer" />
                <div className="garden-plant-details">
                  <div className="garden-skeleton-line skeleton-shimmer" />
                  <div className="garden-skeleton-line short skeleton-shimmer" />
                  <div className="garden-skeleton-actions">
                    <span className="skeleton-shimmer" />
                    <span className="skeleton-shimmer" />
                  </div>
                </div>
              </article>
            ))}
          </div>
        ) : plants.length === 0 ? (
          <div className="garden-empty-state">
            <div className="garden-empty-icon">
              <Leaf size={30} />
            </div>
            <h3>Your garden is waiting to grow!</h3>
            <p>
              You haven't added any plants yet. Add your first plant to start
              building your personal garden.
            </p>
            <button
              type="button"
              className="garden-empty-button"
              onClick={() => setShowForm(true)}
            >
              <Plus size={17} /> Add your first plant
            </button>
          </div>
        ) : (
          <div className={`garden-plant-grid ${gardenView === 'list' ? 'garden-plant-list' : ''}`}>
            {displayedPlants.map(plant => (
              <article className="garden-plant-card" key={plant.id}>
                <div className="garden-plant-image">
                  {plant.latestImage?.imageUrl ? (
                    <img
                      src={plant.latestImage.imageUrl}
                      alt={`${plant.nickname} plant`}
                    />
                  ) : (
                    <div className="garden-plant-placeholder">
                      <Sprout size={42} />
                      <span>No plant image yet</span>
                    </div>
                  )}
                </div>

                <div className="garden-plant-details">
                  <div className="garden-plant-info">
                    {editingId === plant.id ? (
                      <div className="garden-rename-form">
                        <label htmlFor={`rename-plant-${plant.id}`}>
                          Plant name
                        </label>

                        <input
                          id={`rename-plant-${plant.id}`}
                          type="text"
                          value={editingName}
                          onChange={event =>
                            setEditingName(event.target.value)
                          }
                          maxLength={20}
                          autoFocus
                          disabled={renamingId === plant.id}
                        />

                        <small>Maximum 20 characters.</small>

                        <div className="garden-rename-actions">
                          <button
                            type="button"
                            className="garden-rename-save"
                            onClick={() => void handleRenamePlant(plant)}
                            disabled={renamingId === plant.id}
                          >
                            <Check size={14} />
                            {renamingId === plant.id ? 'Saving...' : 'Save'}
                          </button>

                          <button
                            type="button"
                            className="garden-rename-cancel"
                            onClick={handleCancelRename}
                            disabled={renamingId === plant.id}
                          >
                            <X size={14} />
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <>
                        <h3 className="garden-plant-nickname">{plant.nickname}</h3>
                        <span className="garden-crop-label">
                          {plant.cropType}
                        </span>
                      </>
                    )}
                  </div>

                  {editingId !== plant.id && (
                    <div className="garden-card-actions">
                      <button
                        type="button"
                        className="garden-view-button"
                        onClick={() => openPlantDetails(plant.id)}
                      >
                        View <ArrowRight size={14} />
                      </button>

                      <button
                        type="button"
                        className="garden-analyze-button"
                        onClick={openLeafAnalysis}
                      >
                        <ScanLine size={14} />
                        Analyze Leaf
                      </button>

                      <button
                        type="button"
                        className="garden-rename-button"
                        onClick={() => handleStartRename(plant)}
                        disabled={renamingId !== null || deletingId !== null}
                        aria-label={`Rename ${plant.nickname}`}
                        title="Rename plant"
                      >
                        <Pencil size={14} />
                        Rename
                      </button>

                      <button
                        type="button"
                        className="garden-delete-button"
                        onClick={() => void handleDeletePlant(plant)}
                        disabled={deletingId !== null || renamingId !== null}
                        aria-label={`Remove ${plant.nickname}`}
                        title="Remove plant"
                      >
                        <Trash2 size={17} />
                        {deletingId === plant.id ? 'Removing...' : 'Remove'}
                      </button>
                    </div>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}

export default Garden
