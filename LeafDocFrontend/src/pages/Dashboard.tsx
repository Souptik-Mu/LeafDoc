
import { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  ArrowUpRight,
  BookOpen,
  Flower2,
  Leaf,
  Sprout,
} from 'lucide-react'
import { NavLink } from 'react-router-dom'

import overviewImage from '../assets/OVERVIEW PAGE IMAGE 1.jpg'
import myGardenImage from '../assets/OVERVIEW PAGE - MY GARDEN IMAGE.jpg'
import leafAnalysisImage from '../assets/LEAF ANALYSIS PAGE IMAGE.jpg'
import pastAnalysesImage from '../assets/PAST ANALYSES IMAGE OVERVIEW PAGE.jpg'

import { plantApi } from '../api/plantApi'
import { scanService } from '../services/scanService'
import { getErrorMessage } from '../api/axios'
import type { Plant } from '../types/plant'
import type { ScanHistoryItem, ScanStatus } from '../types/scan'

const STATUS_LABEL: Record<ScanStatus, string> = {
  HEALTHY: 'Healthy',
  DISEASE_DETECTED: 'Disease detected',
  UNCERTAIN: 'Uncertain',
  UNSUPPORTED: 'Unsupported',
}

function formatDate(value: string) {
  const date = new Date(value)

  return Number.isNaN(date.getTime())
    ? 'Date unavailable'
    : date.toLocaleDateString(undefined, {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
      })
}

function Dashboard() {
  const [plants, setPlants] = useState<Plant[]>([])
  const [plantCount, setPlantCount] = useState<number | null>(null)
  const [plantLoading, setPlantLoading] = useState(true)
  const [plantError, setPlantError] = useState('')

  const [scans, setScans] = useState<ScanHistoryItem[]>([])
  const [scanCount, setScanCount] = useState<number | null>(null)
  const [scanLoading, setScanLoading] = useState(true)
  const [scanError, setScanError] = useState('')

  const loadDashboard = useCallback(async () => {
    setPlantLoading(true)
    setScanLoading(true)
    setPlantError('')
    setScanError('')

    const [plantResult, scanResult] = await Promise.allSettled([
      plantApi.getMyPlants(0, 5),
      scanService.list(0, 5),
    ])

    if (plantResult.status === 'fulfilled') {
      setPlants(plantResult.value.content)
      setPlantCount(plantResult.value.totalElements)
    } else {
      setPlantError(
        getErrorMessage(plantResult.reason, 'Unable to load your plants.'),
      )
    }

    if (scanResult.status === 'fulfilled') {
      setScans(scanResult.value.content)
      setScanCount(scanResult.value.totalElements)
    } else {
      setScanError(
        getErrorMessage(scanResult.reason, 'Unable to load your analyses.'),
      )
    }

    setPlantLoading(false)
    setScanLoading(false)
  }, [])

  useEffect(() => {
    void loadDashboard()
  }, [loadDashboard])

  return (
    <section className="dashboard">
      <div className="welcome-row">
        <div>
          <p className="eyebrow">
            <span className="eyebrow-line" />
            YOUR PERSONAL GARDEN COMPANION
          </p>

          <h1>
            Let your garden
            <br />
            <em>thrive.</em>
          </h1>

          <p className="welcome-description">
            A little knowledge, a little care, and a whole lot of green.
            Welcome to your plant care space.
          </p>
        </div>

        <div className="welcome-date">
          <span className="date-sun">☀</span>
          <span>MAKE TODAY A GREEN DAY</span>
        </div>
      </div>

      <div className="feature-banner overview-banner">
        <img
          className="feature-image"
          src={overviewImage}
          alt="A single green indoor plant in a ceramic pot, lit by natural sunlight"
        />

        <div className="feature-overlay" />

        <div className="feature-content">
          <span className="feature-kicker">
            <Leaf size={15} />
            A LITTLE MORE ABOUT YOUR PLANTS
          </span>

          <h2>
            Every leaf has
            <br />
            a story to tell.
          </h2>

          <p>
            Discover what your plants are telling you. Explore their health,
            understand their needs, and find the right care to help your
            home garden flourish.
          </p>

          <NavLink to="/analysis" className="feature-button">
            Analyse a leaf <ArrowUpRight size={17} />
          </NavLink>
        </div>

        <div className="feature-caption">
          GROW WITH CARE <span>•</span> GROW WITH CONFIDENCE
        </div>
      </div>

      {/* Dynamic dashboard overview */}
      <section className="dashboard-live" aria-label="Your LeafDoc overview">
        <div className="dashboard-live-heading">
          <div>
            <p className="eyebrow">YOUR LEAFDOC AT A GLANCE</p>
            <h2>A little progress, every day.</h2>
          </div>

          <button
            type="button"
            className="dashboard-refresh"
            onClick={() => void loadDashboard()}
            disabled={plantLoading || scanLoading}
          >
            <Activity size={16} />
            Refresh
          </button>
        </div>

        <div className="dashboard-stat-grid">
          <div className="dashboard-stat-card">
            <span className="dashboard-stat-icon"><Sprout size={20} /></span>
            <div>
              <span className="dashboard-stat-label">MY PLANTS</span>
              <strong>
                {plantLoading && plantCount === null
                  ? '—'
                  : plantError && plantCount === null
                    ? '—'
                    : plantCount ?? 0}
              </strong>
              <span className="dashboard-stat-caption">Plants in your garden</span>
            </div>
          </div>

          <div className="dashboard-stat-card">
            <span className="dashboard-stat-icon"><Activity size={20} /></span>
            <div>
              <span className="dashboard-stat-label">LEAF ANALYSES</span>
              <strong>
                {scanLoading && scanCount === null
                  ? '—'
                  : scanError && scanCount === null
                    ? '—'
                    : scanCount ?? 0}
              </strong>
              <span className="dashboard-stat-caption">Analyses completed</span>
            </div>
          </div>
        </div>

        <div className="dashboard-recent-grid">
          <div className="dashboard-recent-panel">
            <div className="dashboard-panel-heading">
              <div>
                <span className="dashboard-panel-kicker">YOUR GREEN CORNER</span>
                <h3>Recently added plants</h3>
              </div>
              <NavLink to="/garden" className="dashboard-panel-link">
                My Garden <ArrowUpRight size={15} />
              </NavLink>
            </div>

            {plantLoading && plants.length === 0 && (
              <div className="dashboard-list-skeleton" role="status" aria-label="Loading your plants">
                {Array.from({ length: 3 }).map((_, index) => (
                  <div className="dashboard-skeleton-row" key={index}>
                    <span className="dashboard-skeleton-avatar skeleton-shimmer" />
                    <span className="dashboard-skeleton-copy">
                      <i className="skeleton-shimmer" />
                      <i className="short skeleton-shimmer" />
                    </span>
                  </div>
                ))}
              </div>
            )}

            {plantError && (
              <p className="dashboard-error" role="alert">
                {plantError}
                <button type="button" onClick={() => void loadDashboard()}>
                  Retry
                </button>
              </p>
            )}

            {!plantLoading && !plantError && plants.length === 0 && (
              <div className="dashboard-empty">
                <Sprout size={22} />
                <p>Your garden is waiting for its first plant.</p>
                <NavLink to="/garden">Add a plant</NavLink>
              </div>
            )}

            {plants.length > 0 && (
              <ul className="dashboard-plant-list">
                {plants.map(plant => (
                  <li key={plant.id}>
                    <span className="dashboard-plant-icon"><Leaf size={17} /></span>
                    <span className="dashboard-plant-copy">
                      <strong>{plant.nickname}</strong>
                      <span>{plant.cropType}</span>
                    </span>
                    <ArrowUpRight size={16} className="dashboard-row-arrow" />
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="dashboard-recent-panel">
            <div className="dashboard-panel-heading">
              <div>
                <span className="dashboard-panel-kicker">YOUR GROWTH JOURNEY</span>
                <h3>Recent analyses</h3>
              </div>
              <NavLink to="/history" className="dashboard-panel-link">
                View all <ArrowUpRight size={15} />
              </NavLink>
            </div>

            {scanLoading && scans.length === 0 && (
              <div className="dashboard-list-skeleton" role="status" aria-label="Loading your analyses">
                {Array.from({ length: 3 }).map((_, index) => (
                  <div className="dashboard-skeleton-row" key={index}>
                    <span className="dashboard-skeleton-avatar scan skeleton-shimmer" />
                    <span className="dashboard-skeleton-copy">
                      <i className="skeleton-shimmer" />
                      <i className="short skeleton-shimmer" />
                    </span>
                    <i className="dashboard-skeleton-badge skeleton-shimmer" />
                  </div>
                ))}
              </div>
            )}

            {scanError && (
              <p className="dashboard-error" role="alert">
                {scanError}
                <button type="button" onClick={() => void loadDashboard()}>
                  Retry
                </button>
              </p>
            )}

            {!scanLoading && !scanError && scans.length === 0 && (
              <div className="dashboard-empty">
                <Activity size={22} />
                <p>No analyses yet. Your first leaf check-up starts here.</p>
                <NavLink to="/analysis">Analyse a leaf</NavLink>
              </div>
            )}

            {scans.length > 0 && (
              <ul className="dashboard-scan-list">
                {scans.map(scan => (
                  <li key={scan.id}>
                    <NavLink
                      to={`/history/${scan.id}`}
                      className="dashboard-scan-main"
                    >
                      <span className="dashboard-scan-title">{scan.title}</span>
                      <span className="dashboard-scan-date">
                        {formatDate(scan.createdAt)}
                      </span>
                    </NavLink>

                    <span className={`status-badge status-${scan.status.toLowerCase()}`}>
                      {STATUS_LABEL[scan.status]}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      <div className="section-heading">
        <div>
          <p className="eyebrow">EXPLORE LEAFDOC</p>
          <h2>Your garden journey</h2>
        </div>

        <span className="section-note">
          A little progress every day.
        </span>
      </div>

      <div className="feature-grid">
        <NavLink to="/garden" className="visual-card garden-card">
          <img
            src={myGardenImage}
            alt="A collection of plants in a home garden"
          />

          <div className="visual-card-shade" />

          <div className="visual-card-content">
            <span className="visual-card-icon">
              <Sprout size={19} />
            </span>

            <div>
              <span className="visual-card-label">YOUR GREEN CORNER</span>
              <h3>My Garden</h3>
              <p>Keep your plants organised and close.</p>
            </div>

            <span className="visual-card-arrow">
              <ArrowUpRight size={19} />
            </span>
          </div>
        </NavLink>

        <NavLink to="/analysis" className="visual-card analysis-card">
          <img src={leafAnalysisImage} alt="Colourful green leaves" />

          <div className="visual-card-shade" />

          <div className="visual-card-content">
            <span className="visual-card-icon">
              <Activity size={19} />
            </span>

            <div>
              <span className="visual-card-label">LISTEN TO YOUR LEAVES</span>
              <h3>Leaf Analysis</h3>
              <p>Explore what your leaf might be telling you.</p>
            </div>

            <span className="visual-card-arrow">
              <ArrowUpRight size={19} />
            </span>
          </div>
        </NavLink>

        <NavLink to="/history" className="visual-card history-card">
          <img
            src={pastAnalysesImage}
            alt="Past plant analyses and plant care records"
          />

          <div className="visual-card-shade" />

          <div className="visual-card-content">
            <span className="visual-card-icon">
              <BookOpen size={19} />
            </span>

            <div>
              <span className="visual-card-label">YOUR GROWTH JOURNEY</span>
              <h3>Past Analyses</h3>
              <p>Revisit your previous plant check-ups.</p>
            </div>

            <span className="visual-card-arrow">
              <ArrowUpRight size={19} />
            </span>
          </div>
        </NavLink>
      </div>

      <div className="bottom-feature">
        <div className="bottom-feature-icon">
          <Flower2 size={23} />
        </div>

        <div>
          <strong>Rooted in care. Growing with knowledge.</strong>
          <p>
            Thoughtful plant care begins with understanding what your plants need.
          </p>
        </div>

        <Leaf className="bottom-leaf" size={44} />
      </div>
    </section>
  )
}

export default Dashboard
