import React, { useState } from "react";
import {
  Settings,
  Shield,
  Bell,
  Phone,
  Webhook,
  Save,
  RotateCcw,
  CheckCircle,
  AlertTriangle,
  Lock,
  Activity,
  Server,
  KeyRound,
} from "lucide-react";

import "./SettingsPage.css";

function SettingsPage() {
  // Detection settings
  const [sensitivity, setSensitivity] = useState(80);

  // Alert settings
  const [autoTerminate, setAutoTerminate] = useState(true);
  const [desktopNotification, setDesktopNotification] = useState(true);
  const [securityAlert, setSecurityAlert] = useState(true);

  // Integration settings
  const [sipServer, setSipServer] = useState("sip.voiceguard.local");
  const [sipPort, setSipPort] = useState("5060");
  const [apiKey, setApiKey] = useState("VGAI-••••••••••••");
  const [webhookUrl, setWebhookUrl] = useState(
    "https://example.com/webhook"
  );

  const [saved, setSaved] = useState(false);

  const handleSave = () => {
    setSaved(true);

    setTimeout(() => {
      setSaved(false);
    }, 3000);
  };

  const handleReset = () => {
    setSensitivity(80);
    setAutoTerminate(true);
    setDesktopNotification(true);
    setSecurityAlert(true);
    setSipServer("sip.voiceguard.local");
    setSipPort("5060");
    setApiKey("VGAI-••••••••••••");
    setWebhookUrl("https://example.com/webhook");

    setSaved(false);
  };

  const getSensitivityText = () => {
    if (sensitivity >= 90) return "Very High";
    if (sensitivity >= 80) return "High";
    if (sensitivity >= 60) return "Medium";
    return "Low";
  };

  return (
    <div className="settings-page">
      <div className="settings-container">

        {/* Header */}
        <header className="settings-header">
          <div className="settings-title-section">
            <div className="settings-title-icon">
              <Settings size={25} />
            </div>

            <div>
              <h1>System Settings</h1>
              <p>
                Configure deepfake detection, alerts and telephony integration.
              </p>
            </div>
          </div>

          <div className="settings-system-status">
            <span className="settings-status-dot"></span>
            <span>SYSTEM ACTIVE</span>
          </div>
        </header>

        {/* Save message */}
        {saved && (
          <div className="settings-save-message">
            <CheckCircle size={18} />
            <span>Settings saved successfully.</span>
          </div>
        )}

        {/* Main Content */}
        <main className="settings-content">

          {/* Detection Settings */}
          <section className="settings-card">
            <div className="settings-card-header">
              <div className="settings-section-icon settings-indigo">
                <Shield size={20} />
              </div>

              <div>
                <h2>Detection Settings</h2>
                <p>
                  Control how sensitive the deepfake detection system should be.
                </p>
              </div>
            </div>

            <div className="settings-divider"></div>

            {/* Sensitivity */}
            <div className="settings-control-block">

              <div className="settings-control-top">
                <div>
                  <h3>Detection Sensitivity</h3>
                  <p>
                    Set the confidence level required to trigger a deepfake
                    alert.
                  </p>
                </div>

                <div className="settings-sensitivity-value">
                  <strong>{sensitivity}%</strong>
                  <span>{getSensitivityText()}</span>
                </div>
              </div>

              <div className="settings-slider-wrapper">
                <input
                  type="range"
                  min="50"
                  max="100"
                  value={sensitivity}
                  onChange={(e) =>
                    setSensitivity(Number(e.target.value))
                  }
                  className="settings-slider"
                />

                <div className="settings-slider-labels">
                  <span>50% - Low</span>
                  <span>80% - Recommended</span>
                  <span>100% - Maximum</span>
                </div>
              </div>

              <div className="settings-info-box">
                <AlertTriangle size={17} />

                <span>
                  Current threshold: alerts will be triggered when the
                  detection confidence reaches <strong>{sensitivity}%</strong>.
                </span>
              </div>
            </div>
          </section>

          {/* Alert Settings */}
          <section className="settings-card">

            <div className="settings-card-header">
              <div className="settings-section-icon settings-amber">
                <Bell size={20} />
              </div>

              <div>
                <h2>Alert Settings</h2>
                <p>
                  Configure how the system responds when suspicious audio is
                  detected.
                </p>
              </div>
            </div>

            <div className="settings-divider"></div>

            {/* Auto Terminate */}
            <div className="settings-toggle-row">
              <div className="settings-toggle-content">
                <div className="settings-toggle-icon danger">
                  <Phone size={18} />
                </div>

                <div>
                  <h3>Automatic Call Termination</h3>
                  <p>
                    Automatically terminate calls when a high-risk deepfake is
                    detected.
                  </p>
                </div>
              </div>

              <button
                className={`settings-toggle ${
                  autoTerminate ? "active" : ""
                }`}
                onClick={() => setAutoTerminate(!autoTerminate)}
                aria-label="Toggle automatic call termination"
              >
                <span></span>
              </button>
            </div>

            {/* Desktop notification */}
            <div className="settings-toggle-row">
              <div className="settings-toggle-content">
                <div className="settings-toggle-icon safe">
                  <Bell size={18} />
                </div>

                <div>
                  <h3>Agent Desktop Notifications</h3>
                  <p>
                    Show an alert notification to the helpdesk agent when a
                    suspicious call is detected.
                  </p>
                </div>
              </div>

              <button
                className={`settings-toggle ${
                  desktopNotification ? "active" : ""
                }`}
                onClick={() =>
                  setDesktopNotification(!desktopNotification)
                }
                aria-label="Toggle desktop notifications"
              >
                <span></span>
              </button>
            </div>

            {/* Security alert */}
            <div className="settings-toggle-row">
              <div className="settings-toggle-content">
                <div className="settings-toggle-icon indigo">
                  <Shield size={18} />
                </div>

                <div>
                  <h3>Security Team Alerts</h3>
                  <p>
                    Send high-risk incidents to the security team for further
                    investigation.
                  </p>
                </div>
              </div>

              <button
                className={`settings-toggle ${
                  securityAlert ? "active" : ""
                }`}
                onClick={() => setSecurityAlert(!securityAlert)}
                aria-label="Toggle security team alerts"
              >
                <span></span>
              </button>
            </div>
          </section>

          {/* Telephony Integration */}
          <section className="settings-card">

            <div className="settings-card-header">
              <div className="settings-section-icon settings-cyan">
                <Phone size={20} />
              </div>

              <div>
                <h2>Telephony Integration</h2>
                <p>
                  Configure the SIP / VoIP connection used by VoiceGuard AI.
                </p>
              </div>
            </div>

            <div className="settings-divider"></div>

            <div className="settings-form-grid">

              {/* SIP Server */}
              <div className="settings-form-group">
                <label>
                  <Server size={15} />
                  SIP Server
                </label>

                <input
                  type="text"
                  value={sipServer}
                  onChange={(e) => setSipServer(e.target.value)}
                  placeholder="sip.example.com"
                />
              </div>

              {/* SIP Port */}
              <div className="settings-form-group">
                <label>
                  <Activity size={15} />
                  SIP Port
                </label>

                <input
                  type="text"
                  value={sipPort}
                  onChange={(e) => setSipPort(e.target.value)}
                  placeholder="5060"
                />
              </div>

            </div>

            <div className="settings-connection-status">
              <span className="settings-status-dot"></span>

              <div>
                <strong>Telephony Connection</strong>
                <p>Connection configured and ready.</p>
              </div>

              <span className="settings-connected-badge">
                CONNECTED
              </span>
            </div>
          </section>

          {/* API & Webhook */}
          <section className="settings-card">

            <div className="settings-card-header">
              <div className="settings-section-icon settings-purple">
                <Webhook size={20} />
              </div>

              <div>
                <h2>API & Webhook Integration</h2>
                <p>
                  Connect VoiceGuard AI with external systems and security
                  services.
                </p>
              </div>
            </div>

            <div className="settings-divider"></div>

            {/* API Key */}
            <div className="settings-form-group">
              <label>
                <KeyRound size={15} />
                API Key
              </label>

              <div className="settings-input-with-icon">
                <Lock size={16} />

                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                />
              </div>

              <span className="settings-input-help">
                Used to authenticate VoiceGuard API requests.
              </span>
            </div>

            {/* Webhook */}
            <div className="settings-form-group">
              <label>
                <Webhook size={15} />
                Webhook URL
              </label>

              <input
                type="url"
                value={webhookUrl}
                onChange={(e) => setWebhookUrl(e.target.value)}
                placeholder="https://example.com/webhook"
              />

              <span className="settings-input-help">
                Security alerts can be sent to this webhook endpoint.
              </span>
            </div>

          </section>

          {/* Bottom Actions */}
          <div className="settings-actions">

            <button
              className="settings-reset-button"
              onClick={handleReset}
            >
              <RotateCcw size={17} />
              Reset
            </button>

            <button
              className="settings-save-button"
              onClick={handleSave}
            >
              <Save size={17} />
              Save Settings
            </button>

          </div>

        </main>

        {/* Footer */}
        <footer className="settings-footer">
          <div>
            <Activity size={15} />
            VoiceGuard AI Detection Engine
          </div>

          <span>Configuration Panel • v1.0</span>
        </footer>

      </div>
    </div>
  );
}

export default SettingsPage;