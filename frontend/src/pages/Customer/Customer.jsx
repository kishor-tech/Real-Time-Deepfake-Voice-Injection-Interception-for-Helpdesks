
import React from "react";
import { useNavigate } from "react-router-dom";
import { logoutUser } from "../../utils/logout";
import "./Customer.css";

export default function Customer() {
  const navigate = useNavigate();

  const recentScans = [
    {
      id: 1,
      file: "customer_call_01.wav",
      date: "18 Dec 2026",
      result: "Genuine Voice",
      status: "safe",
    },
    {
      id: 2,
      file: "unknown_recording.mp3",
      date: "17 Dec 2026",
      result: "Deepfake Detected",
      status: "threat",
    },
    {
      id: 3,
      file: "support_call.wav",
      date: "15 Dec 2026",
      result: "Genuine Voice",
      status: "safe",
    },
  ];

  return (
    <div className="customer-dashboard">
      <header className="customer-header">
        <div>
          <h2>VoiceGuard AI</h2>
          <p>Customer Portal</p>
        </div>

        <button
          className="customer-logout"
          onClick={() => logoutUser(navigate)}
        >
          Logout
        </button>
      </header>

      <main className="customer-main">
        <section className="customer-welcome">
          <div>
            <p>Customer Dashboard</p>
            <h1>Welcome back!</h1>
            <span>
              Protect yourself from AI-generated and manipulated voices.
            </span>
          </div>
        </section>

        <section className="customer-stats">
          <div className="customer-card">
            <h3>Total Scans</h3>
            <h1>12</h1>
            <p>Audio files analysed</p>
          </div>

          <div className="customer-card">
            <h3>Genuine Voices</h3>
            <h1>9</h1>
            <p>Verified recordings</p>
          </div>

          <div className="customer-card">
            <h3>Threats Detected</h3>
            <h1>3</h1>
            <p>Potential deepfake audio</p>
          </div>
        </section>

        <section className="customer-upload">
          <h2>Analyse an Audio File</h2>
          <p>Upload an audio recording to check whether it contains a deepfake voice.</p>

          <div className="upload-area">
            <div className="upload-icon">🎙️</div>
            <h3>Upload your audio file</h3>
            <p>Supported formats: WAV, MP3, FLAC, M4A</p>

            <label className="upload-button">
              Choose Audio
              <input type="file" accept="audio/*" hidden />
            </label>
          </div>
        </section>

        <section className="customer-history">
          <h2>Recent Analysis</h2>

          <div className="history-table">
            <table>
              <thead>
                <tr>
                  <th>Audio File</th>
                  <th>Date</th>
                  <th>Analysis Result</th>
                </tr>
              </thead>

              <tbody>
                {recentScans.map((scan) => (
                  <tr key={scan.id}>
                    <td>{scan.file}</td>
                    <td>{scan.date}</td>
                    <td>
                      <span className={`scan-status ${scan.status}`}>
                        {scan.result}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  );
}
