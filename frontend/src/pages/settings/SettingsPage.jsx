import { useState, useEffect } from "react";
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
import Navbar from "../../components/Navbar";

const DEFAULT_SETTINGS = {
  sensitivity_threshold: 80,
  auto_block_deepfakes: true,
  desktop_notifications: true,
  security_alerts: true,
  sip_server: "sip.helpdesk.internal",
  sip_port: "5060",
  api_key: "",
  webhook_url: "",
};

function SettingsPage() {
  const [sensitivity, setSensitivity] = useState(DEFAULT_SETTINGS.sensitivity_threshold);
  const [autoTerminate, setAutoTerminate] = useState(DEFAULT_SETTINGS.auto_block_deepfakes);
  const [desktopNotification, setDesktopNotification] = useState(DEFAULT_SETTINGS.desktop_notifications);
  const [securityAlert, setSecurityAlert] = useState(DEFAULT_SETTINGS.security_alerts);
  const [sipServer, setSipServer] = useState(DEFAULT_SETTINGS.sip_server);
  const [sipPort, setSipPort] = useState(DEFAULT_SETTINGS.sip_port);
  const [apiKey, setApiKey] = useState(DEFAULT_SETTINGS.api_key);
  const [webhookUrl, setWebhookUrl] = useState(DEFAULT_SETTINGS.webhook_url);
  const [saved, setSaved] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/settings")
      .then((res) => {
        if (!res.ok) throw new Error(`Request failed (${res.status})`);
        return res.json();
      })
      .then((data) => {
        if (!data) return;
        setSensitivity(data.sensitivity_threshold ?? DEFAULT_SETTINGS.sensitivity_threshold);
        setAutoTerminate(data.auto_block_deepfakes ?? DEFAULT_SETTINGS.auto_block_deepfakes);
        setDesktopNotification(data.desktop_notifications ?? DEFAULT_SETTINGS.desktop_notifications);
        setSecurityAlert(data.security_alerts ?? DEFAULT_SETTINGS.security_alerts);
        setSipServer(data.sip_server ?? DEFAULT_SETTINGS.sip_server);
        setSipPort(data.sip_port ?? DEFAULT_SETTINGS.sip_port);
        setApiKey(data.api_key ?? DEFAULT_SETTINGS.api_key);
        setWebhookUrl(data.webhook_url ?? DEFAULT_SETTINGS.webhook_url);
      })
      .catch((err) => {
        console.error("Failed to load settings:", err);
        setErrorMsg("Could not load saved settings from the server.");
      });
  }, []);

  const handleSave = async () => {
    setErrorMsg("");
    const payload = {
      sensitivity_threshold: sensitivity,
      auto_block_deepfakes: autoTerminate,
      desktop_notifications: desktopNotification,
      security_alerts: securityAlert,
      sip_server: sipServer,
      sip_port: sipPort,
      api_key: apiKey,
      webhook_url: webhookUrl,
    };

    try {
      const res = await fetch("http://127.0.0.1:8000/api/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        throw new Error(`Server returned ${res.status}`);
      }

      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (e) {
      setErrorMsg(`Couldn't save settings: ${e.message}`);
    }
  };

  const handleReset = () => {
    setSensitivity(DEFAULT_SETTINGS.sensitivity_threshold);
    setAutoTerminate(DEFAULT_SETTINGS.auto_block_deepfakes);
    setDesktopNotification(DEFAULT_SETTINGS.desktop_notifications);
    setSecurityAlert(DEFAULT_SETTINGS.security_alerts);
    setSipServer(DEFAULT_SETTINGS.sip_server);
    setSipPort(DEFAULT_SETTINGS.sip_port);
    setApiKey(DEFAULT_SETTINGS.api_key);
    setWebhookUrl(DEFAULT_SETTINGS.webhook_url);
    setErrorMsg("");
  };

  const getSensitivityLabel = () => {
    if (sensitivity >= 90) return "Strict";
    if (sensitivity >= 80) return "Balanced";
    if (sensitivity >= 65) return "Moderate";
    return "Lenient";
  };

  return (
    <div className="settings-page">
      <Navbar isOnline={true} />

      <div className="settings-container">
        <header className="settings-header">
          <div className="settings-title-section">
            <div className="settings-title-icon"><Settings size={25} /></div>
            <div>
              <h1>Settings</h1>
              <p>Detection thresholds, call alerts, and phone line routing.</p>
            </div>
          </div>
        </header>

        {saved && (
          <div className="settings-save-message">
            <CheckCircle size={18} />
            <span>Changes saved.</span>
          </div>
        )}

        {errorMsg && (
          <div className="settings-info-box">
            <AlertTriangle size={17} />
            <span>{errorMsg}</span>
          </div>
        )}

        <main className="settings-content">
          <section className="settings-card">
            <div className="settings-card-header">
              <div className="settings-section-icon settings-indigo"><Shield size={20} /></div>
              <div>
                <h2>Detection</h2>
                <p>Set how aggressively calls are flagged as synthetic</p>
              </div>
            </div>
            <div className="settings-divider"></div>

            <div className="settings-control-block">
              <div className="settings-control-top">
                <div>
                  <h3>Risk Threshold</h3>
                  <p>Minimum score needed to mark a call as suspicious.</p>
                </div>
                <div className="settings-sensitivity-value">
                  <strong>{sensitivity}%</strong>
                  <span>{getSensitivityLabel()}</span>
                </div>
              </div>

              <div className="settings-slider-wrapper">
                <input
                  type="range"
                  min="50"
                  max="100"
                  value={sensitivity}
                  onChange={(e) => setSensitivity(Number(e.target.value))}
                  className="settings-slider"
                />
                <div className="settings-slider-labels">
                  <span>50%</span>
                  <span>80% (Default)</span>
                  <span>100%</span>
                </div>
              </div>

              <div className="settings-info-box">
                <AlertTriangle size={17} />
                <span>
                  Calls scoring <strong>{sensitivity}%</strong> or higher will be flagged.
                </span>
              </div>
            </div>
          </section>

          <section className="settings-card">
            <div className="settings-card-header">
              <div className="settings-section-icon settings-amber"><Bell size={20} /></div>
              <div>
                <h2>Alerts & Actions</h2>
                <p>What happens when a deepfake is picked up</p>
              </div>
            </div>
            <div className="settings-divider"></div>

            <div className="settings-toggle-row">
              <div className="settings-toggle-content">
                <div className="settings-toggle-icon danger"><Phone size={18} /></div>
                <div>
                  <h3>Disconnect Call</h3>
                  <p>Hang up flagged calls automatically instead of only warning the agent.</p>
                </div>
              </div>
              <button
                type="button"
                className={`settings-toggle ${autoTerminate ? "active" : ""}`}
                onClick={() => setAutoTerminate(!autoTerminate)}
              >
                <span></span>
              </button>
            </div>

            <div className="settings-toggle-row">
              <div className="settings-toggle-content">
                <div className="settings-toggle-icon safe"><Bell size={18} /></div>
                <div>
                  <h3>Agent Popups</h3>
                  <p>Show a live warning banner on the agent&apos;s screen.</p>
                </div>
              </div>
              <button
                type="button"
                className={`settings-toggle ${desktopNotification ? "active" : ""}`}
                onClick={() => setDesktopNotification(!desktopNotification)}
              >
                <span></span>
              </button>
            </div>

            <div className="settings-toggle-row">
              <div className="settings-toggle-content">
                <div className="settings-toggle-icon indigo"><Shield size={18} /></div>
                <div>
                  <h3>Notify Security Team</h3>
                  <p>Send call details to your security queue when a high-risk call hits.</p>
                </div>
              </div>
              <button
                type="button"
                className={`settings-toggle ${securityAlert ? "active" : ""}`}
                onClick={() => setSecurityAlert(!securityAlert)}
              >
                <span></span>
              </button>
            </div>
          </section>

          <section className="settings-card">
            <div className="settings-card-header">
              <div className="settings-section-icon settings-cyan"><Phone size={20} /></div>
              <div>
                <h2>SIP Trunk</h2>
                <p>Connection details for incoming voice traffic</p>
              </div>
            </div>
            <div className="settings-divider"></div>

            <div className="settings-form-grid">
              <div className="settings-form-group">
                <label><Server size={15} /> Host</label>
                <input
                  type="text"
                  value={sipServer}
                  placeholder="sip.example.com"
                  onChange={(e) => setSipServer(e.target.value)}
                />
              </div>
              <div className="settings-form-group">
                <label><Activity size={15} /> Port</label>
                <input
                  type="text"
                  value={sipPort}
                  placeholder="5060"
                  onChange={(e) => setSipPort(e.target.value)}
                />
              </div>
            </div>
          </section>

          <section className="settings-card">
            <div className="settings-card-header">
              <div className="settings-section-icon settings-purple"><Webhook size={20} /></div>
              <div>
                <h2>Integrations</h2>
                <p>API credentials and webhook forwarding</p>
              </div>
            </div>
            <div className="settings-divider"></div>

            <div className="settings-form-group">
              <label><KeyRound size={15} /> API Key</label>
              <div className="settings-input-with-icon">
                <Lock size={16} />
                <input
                  type="password"
                  value={apiKey}
                  placeholder="Enter API key"
                  onChange={(e) => setApiKey(e.target.value)}
                />
              </div>
            </div>

            <div className="settings-form-group">
              <label><Webhook size={15} /> Webhook URL</label>
              <input
                type="url"
                value={webhookUrl}
                placeholder="https://hooks.example.com/alerts"
                onChange={(e) => setWebhookUrl(e.target.value)}
              />
            </div>
          </section>

          <div className="settings-actions">
            <button type="button" className="settings-reset-button" onClick={handleReset}>
              <RotateCcw size={17} /> Reset
            </button>
            <button type="button" className="settings-save-button" onClick={handleSave}>
              <Save size={17} /> Save
            </button>
          </div>
        </main>
      </div>
    </div>
  );
}

export default SettingsPage;
