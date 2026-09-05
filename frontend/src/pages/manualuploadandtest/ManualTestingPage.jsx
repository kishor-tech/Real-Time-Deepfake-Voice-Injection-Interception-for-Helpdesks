import React, { useState } from "react";
import {
  Upload,
  FileAudio,
  Play,
  AlertTriangle,
  ShieldAlert,
  Activity,
  CheckCircle,
  X,
} from "lucide-react";

import "./ManualTestingPage.css";

function ManualTestingPage() {
  const [file, setFile] = useState(null);
  const [audioURL, setAudioURL] = useState("");
  const [testing, setTesting] = useState(false);
  const [result, setResult] = useState(null);

  // -----------------------------
  // File Upload
  // -----------------------------
  const handleFile = (selectedFile) => {
    if (!selectedFile) {
      return;
    }

    if (!selectedFile.type.startsWith("audio/")) {
      alert("Please select a valid audio file.");
      return;
    }

    if (audioURL) {
      URL.revokeObjectURL(audioURL);
    }

    const newAudioURL = URL.createObjectURL(selectedFile);

    setFile(selectedFile);
    setAudioURL(newAudioURL);
    setResult(null);
  };

  // -----------------------------
  // File Input
  // -----------------------------
  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];

    if (selectedFile) {
      handleFile(selectedFile);
    }
  };

  // -----------------------------
  // Drag and Drop
  // -----------------------------
  const handleDrop = (event) => {
    event.preventDefault();

    const selectedFile = event.dataTransfer.files[0];

    if (selectedFile) {
      handleFile(selectedFile);
    }
  };

  // -----------------------------
  // Start Analysis
  // -----------------------------
  const startTest = () => {
    if (!file) {
      alert("Please upload an audio file first.");
      return;
    }

    setTesting(true);
    setResult(null);

    // Temporary frontend result
    // Later this can be replaced with
    // your Python/ML backend API.
    setTimeout(() => {
      setTesting(false);

      setResult({
        risk: 87.4,
        status: "Deepfake Detected",
        spectral: "Anomaly Detected",
        pitch: "Unnatural",
        injection: "Possible",
      });
    }, 2000);
  };

  // -----------------------------
  // Remove File
  // -----------------------------
  const removeFile = () => {
    if (audioURL) {
      URL.revokeObjectURL(audioURL);
    }

    setFile(null);
    setAudioURL("");
    setResult(null);
  };

  return (
    <div className="manual-page">

      {/* =====================================
          HEADER
      ====================================== */}
      <div className="manual-container">

        <header className="manual-header">

          <div className="manual-title-row">

            <div className="manual-title-icon-box">
              <ShieldAlert className="manual-title-icon" />
            </div>

            <div>
              <h1>Manual Audio Testing</h1>

              <p>
                Upload an audio file and test it for possible deepfake voice.
              </p>
            </div>

          </div>

          <div className="manual-system-status">
            <span className="manual-status-dot"></span>
            System Ready
          </div>

        </header>


        {/* =====================================
            UPLOAD + AUDIO PREVIEW
        ====================================== */}

        <div className="manual-grid">


          {/* =================================
              UPLOAD CARD
          ================================= */}

          <section className="manual-card">

            <div className="manual-card-heading">

              <div className="manual-heading-icon">
                <Upload />
              </div>

              <div>
                <h2>Upload Audio</h2>
                <p>Select an audio file for testing</p>
              </div>

            </div>


            {/* Drop Area */}

            <label
              className="manual-drop-area"
              onDragOver={(event) => event.preventDefault()}
              onDrop={handleDrop}
            >

              <input
                type="file"
                accept=".wav,.mp3,.m4a,.ogg,audio/*"
                onChange={handleFileChange}
              />

              <div className="manual-upload-circle">
                <FileAudio />
              </div>

              <h3>Drop your audio file here</h3>

              <p>
                or <span>click to select a file</span>
              </p>

              <small>
                Supported formats: WAV, MP3, M4A, OGG
              </small>

            </label>


            {/* File Information */}

            {file && (

              <div className="manual-file-info">

                <div className="manual-file-top">

                  <div className="manual-file-icon">
                    <FileAudio />
                  </div>

                  <div className="manual-file-name-area">

                    <span>Selected File</span>

                    <strong>
                      {file.name}
                    </strong>

                  </div>

                  <button
                    className="manual-remove-button"
                    onClick={removeFile}
                    type="button"
                  >
                    <X />
                  </button>

                </div>


                <div className="manual-file-details">

                  <div>
                    <span>File Size</span>

                    <strong>
                      {(file.size / 1024 / 1024).toFixed(2)} MB
                    </strong>
                  </div>

                  <div>
                    <span>File Type</span>

                    <strong>
                      {file.type || "Audio"}
                    </strong>
                  </div>

                </div>

              </div>

            )}

          </section>


          {/* =================================
              AUDIO PREVIEW CARD
          ================================= */}

          <section className="manual-card">

            <div className="manual-card-heading">

              <div className="manual-heading-icon">
                <Play />
              </div>

              <div>
                <h2>Audio Preview</h2>
                <p>Listen to the uploaded audio</p>
              </div>

            </div>


            {audioURL ? (

              <div className="manual-preview-content">

                <div className="manual-audio-box">

                  <FileAudio className="manual-preview-icon" />

                  <p>
                    {file?.name}
                  </p>

                  <audio
                    src={audioURL}
                    controls
                    className="manual-audio-player"
                  />

                </div>


                <div className="manual-ready-box">

                  <CheckCircle />

                  <div>

                    <strong>
                      Ready for Testing
                    </strong>

                    <p>
                      Your audio file is ready to be analyzed.
                    </p>

                  </div>

                </div>

              </div>

            ) : (

              <div className="manual-empty-preview">

                <div className="manual-empty-icon">
                  <Play />
                </div>

                <p>
                  Upload an audio file to preview it.
                </p>

              </div>

            )}

          </section>

        </div>


        {/* =====================================
            AUDIO ANALYSIS
        ====================================== */}

        <section className="manual-card manual-analysis-card">

          <div className="manual-card-heading">

            <div className="manual-heading-icon">
              <Activity />
            </div>

            <div>
              <h2>Audio Analysis</h2>

              <p>
                Choose the type of analysis you want to perform
              </p>
            </div>

          </div>


          <div className="manual-analysis-controls">

            <select className="manual-select">

              <option>
                Complete Deepfake Analysis
              </option>

              <option>
                Voice Pattern Analysis
              </option>

              <option>
                Spectral Analysis
              </option>

              <option>
                Injection Detection
              </option>

            </select>


            <button
              className="manual-test-button"
              onClick={startTest}
              disabled={testing}
              type="button"
            >

              {testing ? (
                <>
                  <span className="manual-spinner"></span>
                  Analyzing...
                </>
              ) : (
                <>
                  <Activity />
                  Start Analysis
                </>
              )}

            </button>

          </div>


          {/* Testing Progress */}

          {testing && (

            <div className="manual-testing-box">

              <div className="manual-testing-header">

                <span>
                  AI is analyzing the audio...
                </span>

                <span>
                  Processing
                </span>

              </div>

              <div className="manual-progress">
                <div className="manual-progress-bar"></div>
              </div>

              <p>
                Checking voice patterns, spectral features and
                possible synthetic audio signals.
              </p>

            </div>

          )}

        </section>


        {/* =====================================
            ANALYSIS RESULT
        ====================================== */}

        {result && (

          <section className="manual-card manual-result-card">

            <div className="manual-result-header">

              <div>

                <h2>
                  Analysis Result
                </h2>

                <p>
                  Result from the audio deepfake analysis
                </p>

              </div>

              <div className="manual-result-badge">
                Analysis Complete
              </div>

            </div>


            {/* Result Summary */}

            <div className="manual-result-grid">


              {/* Risk */}

              <div className="manual-risk-card">

                <span>
                  Deepfake Risk
                </span>

                <strong>
                  {result.risk}%
                </strong>

                <div className="manual-risk-progress">
                  <div
                    style={{
                      width: `${result.risk}%`,
                    }}
                  ></div>
                </div>

              </div>


              {/* Status */}

              <div className="manual-status-card">

                <span>
                  Detection Status
                </span>

                <div className="manual-detection-status">

                  <AlertTriangle />

                  <strong>
                    {result.status}
                  </strong>

                </div>

              </div>


              {/* File */}

              <div className="manual-status-card">

                <span>
                  File Tested
                </span>

                <strong className="manual-result-file">
                  {file?.name}
                </strong>

              </div>

            </div>


            {/* Detection Details */}

            <div className="manual-details">

              <h3>
                Detection Details
              </h3>


              <div className="manual-detail-row">

                <span>
                  Spectral Anomaly
                </span>

                <strong className="manual-danger">
                  {result.spectral}
                </strong>

              </div>


              <div className="manual-detail-row">

                <span>
                  Voice Pitch Pattern
                </span>

                <strong className="manual-warning">
                  {result.pitch}
                </strong>

              </div>


              <div className="manual-detail-row">

                <span>
                  Digital Injection
                </span>

                <strong className="manual-danger">
                  {result.injection}
                </strong>

              </div>

            </div>


            {/* Warning */}

            <div className="manual-warning-box">

              <AlertTriangle />

              <div>

                <h3>
                  Warning: Possible Deepfake Voice
                </h3>

                <p>
                  The uploaded audio contains patterns that may
                  indicate synthetic or manipulated speech.
                </p>

              </div>

            </div>

          </section>

        )}

      </div>

    </div>
  );
}

export default ManualTestingPage;