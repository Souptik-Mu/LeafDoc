
import { Link } from 'react-router-dom'
import LandingFooter from '../components/LandingFooter'
import {
  ArrowUpRight,
  Leaf,
  Sprout,
  Heart,
  Upload,
  Search,
  ClipboardCheck,
} from 'lucide-react'
import LandingHeader from '../components/LandingHeader'
import heroImage from '../assets/landing-hero.jpg'
import aboutImage from '../assets/about-leaf.jpg'
import analysisImage from '../assets/feature-analysis.jpg'
import gardenImage from '../assets/feature-garden.jpg'
import historyImage from '../assets/feature-history.jpg'
import './Landing.css'

function Landing() {
  return (
    <div className="landing-page">
      <LandingHeader />

      <main>
        <section className="landing-hero" id="home">
          <div className="hero-content">
            <span className="hero-eyebrow">
              THE JOY OF GROWING STARTS HERE
            </span>

            <h1>
              A little more
              <span> green.</span>
              <br />
              A lot more
              <span> life.</span>
            </h1>

            <p>
              From your first houseplant to a growing rooftop garden,
              make every moment with your plants more meaningful.
              Discover a smarter way to understand and care for them.
            </p>

            <div className="hero-actions">
              <Link to="/register" className="hero-primary-button">
                Discover LEAFDOC <ArrowUpRight size={19} />
              </Link>

              <Link to="/login" className="hero-secondary-button">
                Already a member? Log in
              </Link>
            </div>
          </div>

          <div className="hero-visual">
            <div className="hero-image-frame">
              <img
                src={heroImage}
                alt="Colourful ornamental plant with vibrant leaves"
                className="hero-image"
              />
            </div>
          </div>
        </section>

        <section className="about-section" id="about">
          <div className="about-intro">
            <span className="about-eyebrow">A LITTLE ABOUT US</span>

            <h2>
              Growing plants is easy.
              <br />
              <span>Understanding them</span>
              <br />
              is where we begin.
            </h2>
          </div>

          <div className="about-content">
            <div className="about-image-wrap">
              <img
                src={aboutImage}
                alt="A person carefully examining a green plant leaf"
                className="about-image"
              />
              <span className="about-image-caption">
                EVERY LEAF HAS SOMETHING TO TELL
              </span>
            </div>

            <div className="about-story">
              <div className="about-mark">
                <Leaf size={35} strokeWidth={1.3} />
                <span>ROOTED IN CARE</span>
              </div>

              <p className="about-lead">
                A healthier plant begins with understanding what
                its leaves are trying to tell us.
              </p>

              <p>
                LEAFDOC is designed to help everyday gardeners identify
                possible plant diseases through leaf image
                analysis. Simply upload an image of a plant leaf and
                explore what its visible condition may indicate.
              </p>

              <p>
                But caring for plants doesn't stop at identifying a
                problem. LEAFDOC also brings together personal garden
                management and analysis history, helping you organise
                your plants and keep track of their care journey.
              </p>
            </div>
          </div>

          <div className="about-values">
            <div className="about-value">
              <Sprout size={23} />
              <div>
                <h3>Identify with insight</h3>
                <p>Explore possible plant diseases through leaf images.</p>
              </div>
            </div>

            <div className="about-value">
              <Heart size={23} />
              <div>
                <h3>Care with confidence</h3>
                <p>Keep your personal plant collection organised.</p>
              </div>
            </div>

            <div className="about-value">
              <Leaf size={23} />
              <div>
                <h3>Track your progress</h3>
                <p>Revisit previous analyses as your plants grow.</p>
              </div>
            </div>
          </div>
        </section>

        <section className="how-section" id="how-it-works">
          <div className="how-heading">
            <span className="how-eyebrow">A SIMPLE WAY TO BEGIN</span>

            <h2>
              From a leaf image
              <br />
              to a clearer <span>picture.</span>
            </h2>

            <p>
              Understanding your plant's condition can begin
              with just a photograph. Here is how LEAFDOC works.
            </p>
          </div>

          <div className="how-steps">
            <article className="how-step">
              <div className="how-icon">
                <Upload size={29} strokeWidth={1.7} />
              </div>
              <span className="how-step-label">STEP 01</span>
              <h3>Upload a leaf image</h3>
              <p>
                Choose a clear picture of the plant leaf
                you want to check.
              </p>
            </article>

            <article className="how-step">
              <div className="how-icon">
                <Search size={29} strokeWidth={1.7} />
              </div>
              <span className="how-step-label">STEP 02</span>
              <h3>Examine your leaf</h3>
              <p>
                LEAFDOC analyses the visible condition
                of the uploaded leaf image.
              </p>
            </article>

            <article className="how-step">
              <div className="how-icon">
                <ClipboardCheck size={29} strokeWidth={1.7} />
              </div>
              <span className="how-step-label">STEP 03</span>
              <h3>Explore the results</h3>
              <p>
                Review the findings and learn more about
                caring for your plant.
              </p>
            </article>
          </div>

          <div className="how-action">
            <Link to="/analysis" className="how-button">
              Try Leaf Analysis <ArrowUpRight size={18} />
            </Link>
          </div>
        </section>

        <section className="features-section" id="features">
          <div className="features-heading">
            <span className="features-eyebrow">
              A LITTLE CARE GOES A LONG WAY
            </span>

            <h2>
              Your garden deserves
              <br />
              a little more <span>attention.</span>
            </h2>

            <p>
              From understanding a single leaf to keeping track
              of your growing collection, everything has its place.
            </p>
          </div>

          <div className="features-grid">
            <article className="feature-card feature-card-peach">
              <div className="feature-image-wrap">
                <img
                  src={analysisImage}
                  alt="Close-up of a fresh green leaf"
                  className="feature-image"
                />
              </div>

              <div className="feature-card-content">
                <span className="feature-kicker">UNDERSTAND YOUR PLANTS</span>
                <h3>Every leaf tells a story.</h3>
                <p>
                  Give your plant a closer look. Upload a leaf image
                  and explore what its condition may be telling you.
                </p>
                <Link to="/analysis" className="feature-link">
                  Explore Leaf Analysis <ArrowUpRight size={17} />
                </Link>
              </div>
            </article>

            <article className="feature-card feature-card-lavender">
              <div className="feature-image-wrap">
                <img
                  src={gardenImage}
                  alt="A collection of healthy indoor potted plants"
                  className="feature-image"
                />
              </div>

              <div className="feature-card-content">
                <span className="feature-kicker">MAKE ROOM FOR GREEN</span>
                <h3>A garden of your own.</h3>
                <p>
                  Bring your plants together in one place.
                  Keep your personal garden organised as it grows.
                </p>
                <Link to="/garden" className="feature-link">
                  Explore My Garden <ArrowUpRight size={17} />
                </Link>
              </div>
            </article>

            <article className="feature-card feature-card-green">
              <div className="feature-image-wrap">
                <img
                  src={historyImage}
                  alt="A botanical notebook surrounded by greenery"
                  className="feature-image"
                />
              </div>

              <div className="feature-card-content">
                <span className="feature-kicker">LOOK BACK AND LEARN</span>
                <h3>Every step matters.</h3>
                <p>
                  Your plant-care journey is worth remembering.
                  Revisit your previous analysis results whenever you need.
                </p>
                <Link to="/history" className="feature-link">
                  Explore Analysis History <ArrowUpRight size={17} />
                </Link>
              </div>
            </article>
          </div>

          <div className="garden-quote">
            <p>
              “A greener home begins with the little things
              <br />
              we do every day.”
            </p>
            <span className="quote-caption">
              GROW WITH CARE. GROW WITH LEAFDOC.
            </span>
          </div>
        </section>
      </main>

      <LandingFooter />
    </div>
  )
}

export default Landing
