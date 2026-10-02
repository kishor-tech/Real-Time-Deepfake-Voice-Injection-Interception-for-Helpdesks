import React, { useState, useEffect, useRef } from 'react';
import './AgentDashboard.css';
import Navbar from '../../components/Navbar';

export default function AgentDashboard() {
  const [callStatus, setCallStatus] = useState('safe');
  const [riskScore, setRiskScore] = useState(0.0);
  const [anomalies, setAnomalies] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [audioHeights, setAudioHeights] = useState([40, 65, 30, 85, 95, 45, 20, 60, 75, 90, 100, 80, 50, 30, 70, 85, 40, 90, 60, 30, 75, 40, 20, 55]);
  const socketRef = useRef(null);

  useEffect(() => {
    const socket = new WebSocket('ws://127.0.0.1:8000/ws/audio-stream');
    socketRef.current = socket;

    socket.onopen = () => {
      console.log('Connected to VoiceGuard WebSocket Stream');
      setIsConnected(true);
    };

    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setRiskScore(data.risk_score);
      setCallStatus(data.is_deepfake ? 'threat' : 'safe');
      setAnomalies(data.anomalies || []);
      setAudioHeights(prev => prev.map(() => Math.floor(Math.random() * 85) + 15));
    };

    socket.onclose = () => {
      console.log('Stream disconnected');
      setIsConnected(false);
    };

    return () => {
      if (socketRef.current) socketRef.current.close();
    };
  }, []);

  return (
    <div className="dashboard-container">
      <Navbar isOnline={isConnected} />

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
                  <strong>Anomaly Flagged:</strong> {anomalies.length > 0 ? anomalies.join(' • ') : 'Synthetic vocal artifact detected.'}
                </span>
              </div>
            )}
          </div>
        </div>

        <div>
          <div className="dashboard-card">
            <p className="card-title-sm">Deepfake Risk Assessment</p>
            
            <div className={`score-box ${callStatus}`}>
              <span className="score-number">{riskScore}%</span>
              <span className="score-label">
                {callStatus === 'threat' ? 'High Risk - Deepfake Voice' : 'Low Risk - Human Caller'}
              </span>
            </div>

            <div className="metric-row">
              <span className="metric-name">Spectral Anomalies</span>
              <span className={callStatus === 'threat' ? 'metric-status-threat' : 'metric-status-safe'}>
                {callStatus === 'threat' ? 'Detected ⚠️' : 'Normal'}
              </span>
            </div>
            <div className="metric-row">
              <span className="metric-name">Software Injection</span>
              <span className={callStatus === 'threat' ? 'metric-status-threat' : 'metric-status-safe'}>
                {callStatus === 'threat' ? 'Positive ⚠️' : 'Negative'}
              </span>
            </div>
            <div className="metric-row">
              <span className="metric-name">Pitch Consistency</span>
              <span className={callStatus === 'threat' ? 'metric-status-warning' : 'metric-status-safe'}>
                {callStatus === 'threat' ? 'Unnatural' : 'Natural'}
              </span>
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