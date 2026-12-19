
import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import './AgentDashboard.css';
import Navbar from '../../components/Navbar';
import { logoutUser } from '../../utils/logout';

export default function AgentDashboard() {
  const navigate = useNavigate();

  const [callStatus, setCallStatus] = useState('safe');
  const [riskScore, setRiskScore] = useState(0.0);
  const [anomalies, setAnomalies] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingError, setRecordingError] = useState('');

  const [audioHeights, setAudioHeights] = useState([
    40, 65, 30, 85, 95, 45, 20, 60, 75, 90, 100, 80,
    50, 30, 70, 85, 40, 90, 60, 30, 75, 40, 20, 55
  ]);

  const socketRef = useRef(null);
  const streamRef = useRef(null);
  const audioContextRef = useRef(null);
  const processorRef = useRef(null);
  const sourceRef = useRef(null);
  const gainRef = useRef(null);

  const resampleAudio = (input, inputRate, outputRate) => {
    if (inputRate === outputRate) return input;

    const ratio = inputRate / outputRate;
    const outputLength = Math.floor(input.length / ratio);
    const output = new Float32Array(outputLength);

    for (let i = 0; i < outputLength; i++) {
      const position = i * ratio;
      const index = Math.floor(position);
      const fraction = position - index;

      const first = input[index] || 0;
      const second = input[index + 1] || first;

      output[i] = first + (second - first) * fraction;
    }

    return output;
  };


useEffect(() => {
  let disposed = false;

  const socket = new WebSocket(
    'ws://127.0.0.1:8000/ws/audio-stream'
  );

  socketRef.current = socket;

  socket.onopen = () => {
    if (disposed) {
      socket.close();
      return;
    }

    console.log('Connected to VoiceGuard WebSocket Stream');
    setIsConnected(true);
  };

  socket.onmessage = (event) => {
    if (disposed) return;

    try {
      const data = JSON.parse(event.data);

      if (typeof data.risk_score === 'number') {
        setRiskScore(data.risk_score);
        setCallStatus(data.is_deepfake ? 'threat' : 'safe');
        setAnomalies(data.anomalies || []);

        setAudioHeights(prev =>
          prev.map(() => Math.floor(Math.random() * 85) + 15)
        );
      }

      if (data.error) {
        console.error('VoiceGuard stream error:', data.error);
      }
    } catch (error) {
      console.error('Invalid WebSocket response:', error);
    }
  };

  socket.onclose = () => {
    if (!disposed) {
      console.log('Stream disconnected');
      setIsConnected(false);
    }
  };

  socket.onerror = (error) => {
    if (!disposed) {
      console.error('WebSocket error:', error);
    }
  };

  return () => {
    disposed = true;
    stopRecording();

    if (socketRef.current === socket) {
      socketRef.current = null;
    }

    // If still connecting, close after the connection opens.
    if (socket.readyState === WebSocket.CONNECTING) {
      socket.addEventListener('open', () => socket.close(), {
        once: true
      });
    } else if (socket.readyState === WebSocket.OPEN) {
      socket.close();
    }
  };
}, []);


  const startRecording = async () => {
    if (isRecording) return;

    setRecordingError('');

    if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) {
      setRecordingError(
        'VoiceGuard server is not connected. Please check the backend.'
      );
      return;
    }

    try {
      const microphoneStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });

      streamRef.current = microphoneStream;

      const audioContext = new AudioContext();
      audioContextRef.current = audioContext;

      await audioContext.resume();

      const source = audioContext.createMediaStreamSource(microphoneStream);
      sourceRef.current = source;

      const processor = audioContext.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;

      const gain = audioContext.createGain();
      gain.gain.value = 0;
      gainRef.current = gain;

      processor.onaudioprocess = (event) => {
        const socket = socketRef.current;

        if (!socket || socket.readyState !== WebSocket.OPEN) return;

        const input = event.inputBuffer.getChannelData(0);

        const resampled = resampleAudio(
          input,
          audioContext.sampleRate,
          16000
        );

        const pcm16 = new Int16Array(resampled.length);

        for (let i = 0; i < resampled.length; i++) {
          const sample = Math.max(-1, Math.min(1, resampled[i]));

          pcm16[i] = sample < 0
            ? sample * 32768
            : sample * 32767;
        }

        socket.send(pcm16.buffer);
      };

      source.connect(processor);
      processor.connect(gain);
      gain.connect(audioContext.destination);

      setIsRecording(true);
      console.log('Microphone recording started');

    } catch (error) {
      console.error('Microphone error:', error);

      setRecordingError(
        error.name === 'NotAllowedError'
          ? 'Microphone permission denied. Please allow microphone access.'
          : error.message || 'Unable to start microphone recording.'
      );

      stopRecording();
    }
  };

  const stopRecording = () => {
    if (processorRef.current) {
      processorRef.current.onaudioprocess = null;
      processorRef.current.disconnect();
      processorRef.current = null;
    }

    if (sourceRef.current) {
      sourceRef.current.disconnect();
      sourceRef.current = null;
    }

    if (gainRef.current) {
      gainRef.current.disconnect();
      gainRef.current = null;
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }

    if (audioContextRef.current) {
      audioContextRef.current.close().catch(console.error);
      audioContextRef.current = null;
    }

    setIsRecording(false);
    console.log('Microphone recording stopped');
  };

  // Logout handler

const handleLogout = () => {
  stopRecording();

  const socket = socketRef.current;

  if (socket) {
    if (socket.readyState === WebSocket.OPEN) {
      socket.close();
    } else if (socket.readyState === WebSocket.CONNECTING) {
      socket.addEventListener('open', () => socket.close(), {
        once: true
      });
    }

    socketRef.current = null;
  }

  logoutUser(navigate);
};


  return (
    <div className="dashboard-container">

      <Navbar isOnline={isConnected} />

      {/* Logout button */}
      <div style={{
        display: 'flex',
        justifyContent: 'flex-end',
        padding: '12px 24px'
      }}>
        <button
          type="button"
          onClick={handleLogout}
          style={{
            background: '#dc2626',
            color: '#ffffff',
            border: 'none',
            padding: '10px 20px',
            borderRadius: '8px',
            cursor: 'pointer',
            fontWeight: '600'
          }}
        >
          Logout
        </button>
      </div>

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
                <p className="meta-value">16 kHz PCM Mono</p>
              </div>
            </div>
          </div>

          <div className="dashboard-card">
            <p className="card-title-sm">Real-Time Audio Stream Analysis</p>

            <div className="waveform-container">
              {audioHeights.map((height, i) => (
                <div
                  key={i}
                  className={`waveform-bar ${
                    i > 14 && callStatus === 'threat' ? 'threat' : ''
                  }`}
                  style={{ height: `${height}%` }}
                />
              ))}
            </div>

            {callStatus === 'threat' && (
              <div className="alert-banner">
                <span>⚠️</span>
                <span>
                  <strong>Anomaly Flagged:</strong>{' '}
                  {anomalies.length > 0
                    ? anomalies.join(' • ')
                    : 'Synthetic vocal artifact detected.'}
                </span>
              </div>
            )}

            <div style={{
              display: 'flex',
              gap: '12px',
              marginTop: '20px',
              flexWrap: 'wrap'
            }}>
              <button
                className="btn-action btn-escalate"
                onClick={startRecording}
                disabled={!isConnected || isRecording}
                type="button"
              >
                {isRecording ? 'Recording...' : '🎙️ Start Recording'}
              </button>

              <button
                className="btn-action btn-terminate"
                onClick={stopRecording}
                disabled={!isRecording}
                type="button"
              >
                ⏹ Stop Recording
              </button>
            </div>

            <p style={{ marginTop: '10px' }}>
              Microphone Status:{' '}
              <strong>
                {isRecording
                  ? 'Recording and streaming'
                  : 'Microphone inactive'}
              </strong>
            </p>

            {recordingError && (
              <div className="alert-banner">
                <span>⚠️</span>
                <span>{recordingError}</span>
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
                {callStatus === 'threat'
                  ? 'High Risk - Deepfake Voice'
                  : 'Low Risk - Not Flagged'}
              </span>
            </div>

            <div className="metric-row">
              <span className="metric-name">Spectral Anomalies</span>
              <span className={
                callStatus === 'threat'
                  ? 'metric-status-threat'
                  : 'metric-status-safe'
              }>
                {callStatus === 'threat' ? 'Detected ⚠️' : 'Normal'}
              </span>
            </div>

            <div className="metric-row">
              <span className="metric-name">Software Injection</span>
              <span className={
                callStatus === 'threat'
                  ? 'metric-status-threat'
                  : 'metric-status-safe'
              }>
                {callStatus === 'threat' ? 'Positive ⚠️' : 'Not Measured'}
              </span>
            </div>

            <div className="metric-row">
              <span className="metric-name">Pitch Consistency</span>
              <span className={
                callStatus === 'threat'
                  ? 'metric-status-warning'
                  : 'metric-status-safe'
              }>
                {callStatus === 'threat'
                  ? 'Potential Anomaly'
                  : 'Not Measured'}
              </span>
            </div>
          </div>

          <div className="dashboard-card">
            <p className="card-title-sm">Immediate Actions</p>

            <button
              className="btn-action btn-terminate"
              onClick={() => setCallStatus('terminated')}
            >
              Terminate Call Immediately
            </button>

            <button className="btn-action btn-escalate">
              Escalate to Security
            </button>

            <button
              className="btn-action btn-override"
              onClick={() => setCallStatus('safe')}
            >
              Override: Mark as Safe
            </button>
          </div>
        </div>

      </main>
    </div>
  );
}
