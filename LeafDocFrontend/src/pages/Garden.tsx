
import { useEffect, useState, type FormEvent } from 'react'
import { ArrowRight, Leaf, Plus, Sprout, Trash2, X } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import { plantApi } from '../api/plantApi'
import { getErrorMessage } from '../api/axios'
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

  const [plants, setPlants] = useState<Plant[]>([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [showForm, setShowForm] = useState(false)

  const [nickname, setNickname] = useState('')
  const [cropName, setCropName] = useState(CROPS[0])

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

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

    const cleanNickname = nickname.trim()

    if (!cleanNickname) {
      setError('Please enter a nickname for your plant.')
      return
    }

    if (cleanNickname.length > 20) {
      setError('Plant nickname must be 20 characters or fewer.')
      return
    }

    setSubmitting(true)
    setError('')
    setSuccess('')

    try {
      await plantApi.createPlant({
        nickname: cleanNickname,
        cropName,
      })

      setNickname('')
      setCropName(CROPS[0])
      setShowForm(false)
      setSuccess('Your plant has been added to My Garden.')

      await loadPlants()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to add this plant.'))
    } finally {
      setSubmitting(false)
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

    try {
      await plantApi.deletePlant(plant.id)

      setPlants(current =>
        current.filter(item => item.id !== plant.id)
      )

      setSuccess(`${plant.nickname} was removed from your garden.`)
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to remove this plant.'))
    } finally {
      setDeletingId(null)
    }
  }

  function openPlantDetails(plantId: number) {
    navigate(`/garden/${plantId}`)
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
                <p>Give your plant a name and select its crop type.</p>
              </div>
            </div>

            <div className="garden-form-fields">
              <label>
                Plant nickname
                <input
                  type="text"
                  value={nickname}
                  onChange={event => setNickname(event.target.value)}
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
            </div>

            <button
              type="submit"
              className="garden-submit-button"
              disabled={submitting}
            >
              <Plus size={17} />
              {submitting ? 'Adding plant...' : 'Save Plant'}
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
          <div className="garden-empty-state">
            <div className="garden-empty-icon">
              <Sprout size={30} />
            </div>
            <h3>Loading your garden...</h3>
            <p>Please wait while we fetch your plants.</p>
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
          <div className="garden-plant-grid">
            {plants.map(plant => (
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
                    <span className="garden-crop-label">
                      {plant.cropType}
                    </span>
                    <h3>{plant.nickname}</h3>
                  </div>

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
                      className="garden-delete-button"
                      onClick={() => void handleDeletePlant(plant)}
                      disabled={deletingId === plant.id}
                      aria-label={`Remove ${plant.nickname}`}
                      title="Remove plant"
                    >
                      <Trash2 size={17} />
                      {deletingId === plant.id ? 'Removing...' : 'Remove'}
                    </button>
                  </div>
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
