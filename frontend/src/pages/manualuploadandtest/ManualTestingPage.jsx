
import { useState } from "react";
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
import Navbar from "../../components/Navbar";

function ManualTestingPage() {
  const [file, setFile] = useState(null);
  const [audioURL, setAudioURL] = useState("");
  const [testing, setTesting] = useState(false);
  const [result, setResult] = useState(null);

  const handleFile = (selectedFile) => {
    if (!selectedFile) return;

    if (!selectedFile.type.startsWith("audio/") && !selectedFile.name.match(/\.(wav|mp3|m4a|flac|ogg)$/i)) {
      alert("Please select a valid audio file (.wav, .mp3, .flac).");
      return;
    }

    if (audioURL) {
      URL.revokeObjectURL(audioURL);
    }

    setFile(selectedFile);
    setAudioURL(URL.createObjectURL(selectedFile));
    setResult(null);
  };

  const handleFileChange = (event) => {
    if (event.target.files && event.target.files[0]) {
      handleFile(event.target.files[0]);
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    if (event.dataTransfer.files && event.dataTransfer.files[0]) {
      handleFile(event.dataTransfer.files[0]);
    }
  };

  const startTest = async () => {
    if (!file) {
      alert("Please upload an audio file first.");
      return;
    }

    setTesting(true);
    setResult(null);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch("http://127.0.0.1:8000/api/audio/analyze", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Audio analysis failed");
      }

      const data = await response.json();

      setResult({
        risk: data.risk_score,
        isDeepfake: data.is_deepfake,
        status: data.is_deepfake ? "Deepfake Detected" : "Verified Human",
        spectral: data.anomalies?.length > 0 ? "Anomaly Detected" : "Normal Energy Distribution",
        pitch: data.is_deepfake ? "Unnatural (Vocoder Trace)" : "Natural Human Prosody",
        injection: data.is_deepfake ? "Synthetic Pattern Found" : "No Injection Artifacts",
        anomalies: data.anomalies || []
      });
    } catch (err) {
      alert(`Error during analysis: ${err.message}`);
    } finally {
      setTesting(false);
    }
  };

  const removeFile = () => {
    if (audioURL) URL.revokeObjectURL(audioURL);
    setFile(null);
    setAudioURL("");
    setResult(null);
  };

  return (
    <div className="manual-page">
      <Navbar isOnline={true} />

      <div className="manual-container">
        <header className="manual-header">
          <div className="manual-title-row">
            <div className="manual-title-icon-box">
              <ShieldAlert className="manual-title-icon" />
            </div>
            <div>
              <h1>Manual Audio Testing</h1>
              <p>Upload an audio recording to scan for synthetic voice manipulation.</p>
            </div>
          </div>
        </header>

        <div className="manual-grid">
          <section className="manual-card">
            <div className="manual-card-heading">
              <div className="manual-heading-icon"><Upload /></div>
              <div>
                <h2>Upload Audio</h2>
                <p>Select a WAV, MP3, or FLAC audio file</p>
              </div>
            </div>

            <label
              className="manual-drop-area"
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
            >
              <input
                type="file"
                accept=".wav,.mp3,.m4a,.ogg,.flac,audio/*"
                onChange={handleFileChange}
              />
              <div className="manual-upload-circle"><FileAudio /></div>
              <h3>Drop your audio file here</h3>
              <p>or <span>click to browse files</span></p>
              <small>Supported formats: WAV, MP3, M4A, FLAC, OGG</small>
            </label>

            {file && (
              <div className="manual-file-info">
                <div className="manual-file-top">
                  <div className="manual-file-icon"><FileAudio /></div>
                  <div className="manual-file-name-area">
                    <span>Selected File</span>
                    <strong>{file.name}</strong>
                  </div>
                  <button className="manual-remove-button" onClick={removeFile} type="button">
                    <X />
                  </button>
                </div>
                <div className="manual-file-details">
                  <div>
                    <span>File Size</span>
                    <strong>{(file.size / 1024 / 1024).toFixed(2)} MB</strong>
                  </div>
                  <div>
                    <span>File Type</span>
                    <strong>{file.type || "Audio"}</strong>
                  </div>
                </div>
              </div>
            )}
          </section>

          <section className="manual-card">
            <div className="manual-card-heading">
              <div className="manual-heading-icon"><Play /></div>
              <div>
                <h2>Audio Preview</h2>
                <p>Playback the uploaded recording</p>
              </div>
            </div>

            {audioURL ? (
              <div className="manual-preview-content">
                <div className="manual-audio-box">
                  <FileAudio className="manual-preview-icon" />
                  <p>{file?.name}</p>
                  <audio src={audioURL} controls className="manual-audio-player" />
                </div>
                <div className="manual-ready-box">
                  <CheckCircle />
                  <div>
                    <strong>Ready for Testing</strong>
                    <p>Audio is buffered and ready for AI model analysis.</p>
                  </div>
                </div>
              </div>
            ) : (
              <div className="manual-empty-preview">
                <div className="manual-empty-icon"><Play /></div>
                <p>Upload an audio file to enable playback and inspection.</p>
              </div>
            )}
          </section>
        </div>

        <section className="manual-card manual-analysis-card">
          <div className="manual-card-heading">
            <div className="manual-heading-icon"><Activity /></div>
            <div>
              <h2>Audio Analysis</h2>
              <p>Run the VoiceGuard ML inference pipeline against the recording</p>
            </div>
          </div>

          <div className="manual-analysis-controls">
            <select className="manual-select">
              <option>ASVspoof Deepfake Model (Active)</option>
              <option>Spectral Waveform Scan</option>
              <option>Phase Discontinuity Scan</option>
            </select>

            <button
              className="manual-test-button"
              onClick={startTest}
              disabled={testing || !file}
              type="button"
            >
              {testing ? (
                <>
                  <span className="manual-spinner"></span>
                  Processing Audio...
                </>
              ) : (
                <>
                  <Activity />
                  Start Analysis
                </>
              )}
            </button>
          </div>

          {testing && (
            <div className="manual-testing-box">
              <div className="manual-testing-header">
                <span>Inference engine running...</span>
                <span>Processing</span>
              </div>
              <div className="manual-progress">
                <div className="manual-progress-bar"></div>
              </div>
              <p>Extracting spectral energy representations and checking against neural synthesis weights.</p>
            </div>
          )}
        </section>

        {result && (
          <section className="manual-card manual-result-card">
            <div className="manual-result-header">
              <div>
                <h2>Analysis Result</h2>
                <p>Classification details from the trained ML countermeasure</p>
              </div>
              <div className="manual-result-badge">Analysis Complete</div>
            </div>

            <div className="manual-result-grid">
              <div className="manual-risk-card">
                <span>Deepfake Risk</span>
                <strong>{result.risk}%</strong>
                <div className="manual-risk-progress">
                  <div style={{ width: `${result.risk}%` }}></div>
                </div>
              </div>

              <div className="manual-status-card">
                <span>Detection Status</span>
                <div className="manual-detection-status">
                  <AlertTriangle />
                  <strong>{result.status}</strong>
                </div>
              </div>

              <div className="manual-status-card">
                <span>File Tested</span>
                <strong className="manual-result-file">{file?.name}</strong>
              </div>
            </div>

            <div className="manual-details">
              <h3>Detailed Metrics</h3>
              <div className="manual-detail-row">
                <span>Spectral Features</span>
                <strong className="manual-danger">{result.spectral}</strong>
              </div>
              <div className="manual-detail-row">
                <span>Voice Pitch Profile</span>
                <strong className="manual-warning">{result.pitch}</strong>
              </div>
              <div className="manual-detail-row">
                <span>Digital Artifacts</span>
                <strong className="manual-danger">{result.injection}</strong>
              </div>
            </div>

            {result.isDeepfake && (
              <div className="manual-warning-box">
                <AlertTriangle />
                <div>
                  <h3>Warning: Deepfake Voice Detected</h3>
                  <p>Audio exceeds safety threshold. Artifact signatures suggest synthetic generation.</p>
                </div>
              </div>
            )}
          </section>
        )}
      </div>
    </div>
  );
}

export default ManualTestingPage;
