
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
  UserPlus
} from "lucide-react";

import "./Home.css";

const navigation = [
  { label: "Home", path: "/" },
  { label: "Voice Detection", path: "/login" },
  { label: "AI Analysis", path: "/login" },
  { label: "Call Monitoring", path: "/login" }
];

const features = [
  {
    icon: AudioLines,
    title: "Voice Detection",
    description:
      "Analyze voice recordings and identify suspicious synthetic speech patterns.",
    path: "/login"
  },
  {
    icon: ScanSearch,
    title: "AI Analysis",
    description:
      "Use intelligent audio analysis to help distinguish genuine and manipulated voices.",
    path: "/login"
  },
  {
    icon: FileSearch,
    title: "Call Monitoring",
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
          {navigation.map((item) => (
            <Link
              key={item.label}
              to={item.path}
              className="nav-link"
            >
              {item.label}
            </Link>
          ))}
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

       
        <section className="hero-section">

          <div className="hero-content">

            <div className="hero-eyebrow">
              <span className="status-dot"></span>
              AI-POWERED VOICE SECURITY
            </div>

            <h1>
              Trust the voice.
              <br />
              <span>Verify the source.</span>
            </h1>

            <p className="hero-description">
              Protect conversations from AI-generated voice fraud.
              VoiceGuard AI helps detect suspicious audio, analyze
              recordings, and support safer communication.
            </p>

            <div className="hero-actions">

              <Link to="/login" className="primary-button">
                Get Started
                <ArrowRight size={18} />
              </Link>

              <Link to="/register" className="secondary-button">
                Create Account
                <UserPlus size={18} />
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

        
        <section className="features-section">

          <div className="section-heading">

            <div>
              <span className="section-kicker">
                WHAT WE DO
              </span>

              <h2>
                Security built around every voice.
              </h2>
            </div>

            <p>
              A unified workspace for analyzing audio and
              monitoring suspicious voice activity.
            </p>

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

     
        <section className="home-cta">

          <div>
            <span className="section-kicker">
              TAKE CONTROL
            </span>

            <h2>
              Make every conversation more secure.
            </h2>

            <p>
              Sign in to access your VoiceGuard AI workspace.
            </p>

          </div>

          <Link to="/login" className="primary-button">
            Login Now
            <ArrowRight size={18} />
          </Link>

        </section>

      </main>

     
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
