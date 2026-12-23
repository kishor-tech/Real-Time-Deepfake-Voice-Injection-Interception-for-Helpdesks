
import React from "react";
import { Link } from "react-router-dom";

import {
  ShieldCheck,
  Activity,
  AudioLines,
  FileSearch,
  ArrowRight,
  LockKeyhole,
  ScanSearch,
  ChevronRight,
  LogIn,
  UserPlus,
  PhoneCall,
  Headphones,
  Radio,
  Fingerprint
} from "lucide-react";

import "./Home.css";

const features = [
  {
    icon: AudioLines,
    title: "Real-Time Voice Detection",
    description:
      "Analyze voice recordings and identify suspicious synthetic speech patterns.",
    path: "/login"
  },
  {
    icon: ScanSearch,
    title: "AI-Powered Analysis",
    description:
      "Examine audio characteristics and identify potential voice manipulation.",
    path: "/login"
  },
  {
    icon: FileSearch,
    title: "Call History & Reports",
    description:
      "Review call activity, detection results, and previous analysis records.",
    path: "/login"
  }
];

function Home() {
  return (
    <div className="home-page">

      {/* HEADER */}
      <header className="home-header">

        <Link to="/" className="home-brand">
          <div className="brand-icon">
            <ShieldCheck size={23} />
          </div>

          <span>VoiceGuard AI</span>
        </Link>

        <nav className="home-nav">
          <Link to="/" className="nav-link">
            Home
          </Link>

          <a href="#features" className="nav-link">
            Features
          </a>

          <a href="#how-it-works" className="nav-link">
            How It Works
          </a>

          <a href="#access" className="nav-link">
            Get Started
          </a>
        </nav>

        <div className="home-auth-actions">

          <Link to="/login" className="home-login-btn">
            <LogIn size={16} />
            Login
          </Link>

          <Link to="/register" className="home-register-btn">
            <UserPlus size={16} />
            Register
          </Link>

        </div>

      </header>

      <main>

        {/* HERO SECTION */}
        <section className="hero-section">

          <div className="hero-content">

            <div className="hero-eyebrow">
              <span className="status-dot"></span>
              REAL-TIME AI VOICE SECURITY
            </div>

            <h1>
              Trust the voice.
              <br />
              <span>Verify the source.</span>
            </h1>

            <p className="hero-description">
              Protect conversations from AI-generated voice fraud.
              VoiceGuard AI analyzes voice signals, identifies
              suspicious audio patterns, and helps support safer
              customer communication.
            </p>

            <div className="hero-actions">

              <Link to="/login" className="primary-button">
                <PhoneCall size={18} />
                Make a Call
                <ArrowRight size={18} />
              </Link>

              <Link to="/register" className="secondary-button">
                <UserPlus size={18} />
                Create Account
              </Link>

            </div>

            <div className="hero-trust">

              <div className="trust-icon">
                <LockKeyhole size={17} />
              </div>

              <span>
                Designed for safer digital communication
              </span>

            </div>

          </div>

          <div className="hero-visual">

            <div className="visual-glow"></div>

            <div className="security-card">

              <div className="security-card-top">

                <div className="security-symbol">
                  <ShieldCheck size={29} />
                </div>

                <span className="live-indicator">
                  <span></span>
                  SYSTEM READY
                </span>

              </div>

              <div className="visual-heading">
                <span>VOICE INTELLIGENCE</span>

                <h2>Audio Protection</h2>

                <p>Analyze. Detect. Protect.</p>
              </div>

              <div className="waveform">

                {Array.from({ length: 40 }, (_, i) => (
                  <span
                    key={i}
                    style={{
                      height: `${
                        16 + Math.abs(Math.sin(i * 0.65)) * 64
                      }%`,
                      animationDelay: `${(i % 7) * 0.12}s`
                    }}
                  />
                ))}

              </div>

              <div className="visual-bottom">

                <div>
                  <span className="visual-label">
                    ANALYSIS ENGINE
                  </span>

                  <strong>AI Voice Detection</strong>
                </div>

                <Activity size={22} />

              </div>

            </div>

            <div className="floating-tag tag-one">
              <ShieldCheck size={17} />
            </div>

            <div className="floating-tag tag-two">
              <Activity size={17} />
            </div>

          </div>

        </section>

        {/* CUSTOMER AND AGENT WORKSPACE */}
        <section
          className="features-section"
          id="access"
        >

          <div className="section-heading">

            <div>
              <span className="section-kicker">
                GET STARTED
              </span>

              <h2>
                Choose your workspace.
              </h2>
            </div>

            {/* <p>
              Separate workspaces for customers and
              authorized agents.
            </p> */}

          </div>

          <div className="feature-grid">

            {/* CUSTOMER WORKSPACE */}
            <article className="feature-card access-card">

              <div className="feature-icon">
                <Headphones size={24} />
              </div>

              <h3>Customer Workspace</h3>

              <p>
                Create an account, initiate calls, and
                review your call history.
              </p>

              <div className="hero-actions">

                <Link
                  to="/login"
                  className="primary-button"
                >
                  <PhoneCall size={17} />
                  Make a Call
                </Link>

                <Link
                  to="/login"
                  className="secondary-button"
                >
                  <LogIn size={17} />
                  Login
                </Link>

              </div>

              <Link
                to="/register"
                className="feature-link"
              >
                Create Customer Account
                <ChevronRight size={16} />
              </Link>

            </article>

            {/* AGENT WORKSPACE */}
            <article className="feature-card access-card">

              <div className="feature-icon">
                <ShieldCheck size={24} />
              </div>

              <h3>Agent Workspace</h3>

              <p>
                Monitor live calls, perform manual voice tests,
                and review AI detection reports.
              </p>

              <div className="hero-actions">

                <Link
                  to="/login"
                  className="primary-button"
                >
                  <LogIn size={17} />
                  Agent Login
                  <ArrowRight size={17} />
                </Link>

              </div>

              <span className="feature-link">
                Authorized Agent Access
                <LockKeyhole size={16} />
              </span>

            </article>

          </div>

        </section>

        {/* FEATURES SECTION */}
        <section className="features-section" id="features">

          <div className="section-heading">

            <div>
              <span className="section-kicker">
                OUR CAPABILITIES
              </span>

              <h2>
                Security built around every voice.
              </h2>
            </div>

            {/* <p>
              A unified platform for voice detection,
              AI analysis, and call monitoring.
            </p> */}

          </div>

          <div className="feature-grid">

            {features.map((feature, index) => {

              const Icon = feature.icon;

              return (
                <article
                  className="feature-card"
                  key={feature.title}
                >

                  <div className="feature-icon">
                    <Icon size={23} />
                  </div>

                  <span className="feature-number">
                    0{index + 1}
                  </span>

                  <h3>{feature.title}</h3>

                  <p>{feature.description}</p>

                  <Link
                    to={feature.path}
                    className="feature-link"
                  >
                    Login to explore
                    <ChevronRight size={16} />
                  </Link>

                </article>
              );

            })}

          </div>

        </section>

        {/* HOW IT WORKS */}
        <section
          className="features-section"
          id="how-it-works"
        >

          <div className="section-heading">

            <div>
              <span className="section-kicker">
                HOW IT WORKS
              </span>

              <h2>
                Three steps to safer conversations.
              </h2>
            </div>

          </div>

          <div className="feature-grid">

            <article className="feature-card">

              <div className="feature-icon">
                <PhoneCall size={23} />
              </div>

              <span className="feature-number">01</span>

              <h3>Start a Call</h3>

              <p>
                Start a customer call through the VoiceGuard
                platform.
              </p>

            </article>

            <article className="feature-card">

              <div className="feature-icon">
                <Radio size={23} />
              </div>

              <span className="feature-number">02</span>

              <h3>Analyze Voice</h3>

              <p>
                Process audio and examine voice patterns using
                the configured AI detection system.
              </p>

            </article>

            <article className="feature-card">

              <div className="feature-icon">
                <Fingerprint size={23} />
              </div>

              <span className="feature-number">03</span>

              <h3>Review Results</h3>

              <p>
                View detection results and suspicious activity
                for further review.
              </p>

            </article>

          </div>

        </section>

        {/* CALL TO ACTION */}
        <section className="home-cta">

          <div>

            <span className="section-kicker">
              VOICEGUARD AI
            </span>

            <h2>
              Make every conversation more secure.
            </h2>

            <p>
              Detect suspicious voice activity and support
              safer digital communication.
            </p>

          </div>

          <Link to="/login" className="primary-button">
            Get Started
            <ArrowRight size={18} />
          </Link>

        </section>

      </main>

      {/* FOOTER */}
      <footer className="home-footer">

        <Link to="/" className="footer-brand">
          <ShieldCheck size={19} />
          VoiceGuard AI
        </Link>

        <span>
          AI-powered voice security platform
        </span>

        <span>
          © {new Date().getFullYear()} VoiceGuard AI
        </span>

      </footer>

    </div>
  );
}

export default Home;
