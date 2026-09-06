import React, { useState } from 'react';
import './AgentDashboard.css';
import { Link } from 'react-router-dom';
export default function AgentDashboard() {
  const [callStatus, setCallStatus] = useState('threat'); // 'threat' | 'safe' | 'terminated'

 
  const audioHeights = [40, 65, 30, 85, 95, 45, 20, 60, 75, 90, 100, 80, 50, 30, 70, 85, 40, 90, 60, 30, 75, 40, 20, 55];

  return (
    <div className="dashboard-container">
    
      <header className="dashboard-header">
        <div className="brand-section">
          <svg className="brand-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
          </svg>
          <h1 className="brand-title">VoiceGuard AI</h1>
        </div>

        <nav className="nav-links">
          <Link to="/agentdashboard" className="nav-item active">Live Dashboard</Link>
          <Link to="/manual-test" className="nav-item">Manual Test</Link>
          <Link to="/calllogs" className="nav-item">Call Logs</Link>
          {/* <Link to="/settings" className="nav-item">Settings</Link> */}
        </nav>

        <div className="status-pill">
          <span className="status-dot"></span>
          SYSTEM ACTIVE
        </div>
      </header>

      <main className="dashboard-grid">
        
       
        <div>
         
          <div className="dashboard-card">
            <div className="call-header-flex">
              <div>
                <p className="card-title-sm">Active Caller Session</p>
                <h2 className="phone-number">+1 (555) 019-2834</h2>
              </div>
              <span className="voip-tag">SIP / VoIP Inbound</span>
            </div>

            <div className="call-meta-grid">
              <div>
                <p className="meta-label">Call Duration</p>
                <p className="meta-value">00:02:14</p>
              </div>
              <div>
                <p className="meta-label">Target Desk</p>
                <p className="meta-value">Support Desk #04</p>
              </div>
              <div>
                <p className="meta-label">Audio Stream</p>
                <p className="meta-value">G.711 PCM 8kHz</p>
              </div>
            </div>
          </div>

        
          <div className="dashboard-card">
            <p className="card-title-sm">Real-Time Audio Stream Analysis</p>

            <div className="waveform-container">
              {audioHeights.map((height, i) => (
                <div
                  key={i}
                  className={`waveform-bar ${i > 14 && callStatus === 'threat' ? 'threat' : ''}`}
                  style={{ height: `${height}%` }}
                />
              ))}
            </div>

          
            {callStatus === 'threat' && (
              <div className="alert-banner">
                <span>⚠️</span>
                <span>
                  <strong>Anomaly Flagged:</strong> Synthetic phase mismatch detected at 00:01:45. Digital injection signature present.
                </span>
              </div>
            )}
          </div>
        </div>

       
        <div>
          {/* Threat Score Assessment */}
          <div className="dashboard-card">
            <p className="card-title-sm">Deepfake Risk Assessment</p>
            
            <div className={`score-box ${callStatus}`}>
              <span className="score-number">
                {callStatus === 'threat' ? '94.2%' : '2.1%'}
              </span>
              <span className="score-label">
                {callStatus === 'threat' ? 'High Risk - Deepfake Voice' : 'Low Risk - Human Caller'}
              </span>
            </div>

          
            <div className="metric-row">
              <span className="metric-name">Spectral Anomalies</span>
              <span className="metric-status-threat">Detected ⚠️</span>
            </div>
            <div className="metric-row">
              <span className="metric-name">Software Injection</span>
              <span className="metric-status-threat">Positive ⚠️</span>
            </div>
            <div className="metric-row">
              <span className="metric-name">Pitch Consistency</span>
              <span className="metric-status-warning">Unnatural</span>
            </div>
          </div>

          <div className="dashboard-card">
            <p className="card-title-sm">Immediate Actions</p>

            <button 
              className="btn-action btn-terminate"
              onClick={() => setCallStatus('terminated')}
            >
              🚫 Terminate Call Immediately
            </button>

            <button className="btn-action btn-escalate">
              📢 Escalate to Security
            </button>

            <button 
              className="btn-action btn-override"
              onClick={() => setCallStatus('safe')}
            >
              ✅ Override: Mark as Safe
            </button>
          </div>
        </div>

      </main>
    </div>
  );
}