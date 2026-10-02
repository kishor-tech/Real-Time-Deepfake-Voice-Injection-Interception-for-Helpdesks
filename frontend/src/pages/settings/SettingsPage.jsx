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

function SettingsPage() {
  const [sensitivity, setSensitivity] = useState(80);
  const [autoTerminate, setAutoTerminate] = useState(true);
  const [desktopNotification, setDesktopNotification] = useState(true);
  const [securityAlert, setSecurityAlert] = useState(true);
  const [sipServer, setSipServer] = useState("sip.voiceguard.local");
  const [sipPort, setSipPort] = useState("5060");
  const [apiKey, setApiKey] = useState("VGAI-••••••••••••");
  const [webhookUrl, setWebhookUrl] = useState("https://example.com/webhook");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/settings")
      .then(res => res.json())
      .then(data => {
        if (data) {
          setSensitivity(data.sensitivity_threshold ?? 80);
          setAutoTerminate(data.auto_block_deepfakes ?? true);
          setDesktopNotification(data.desktop_notifications ?? true);
          setSecurityAlert(data.security_alerts ?? true);
          setSipServer(data.sip_server ?? "sip.voiceguard.local");
          setSipPort(data.sip_port ?? "5060");
          setApiKey(data.api_key ?? "VGAI-••••••••••••");
          setWebhookUrl(data.webhook_url ?? "https://example.com/webhook");
        }
      })
      .catch(err => console.error("Error loading system settings:", err));
  }, []);

  const handleSave = async () => {
    const payload = {
      sensitivity_threshold: sensitivity,
      auto_block_deepfakes: autoTerminate,
      desktop_notifications: desktopNotification,
      security_alerts: securityAlert,
      sip_server: sipServer,
      sip_port: sipPort,
      api_key: apiKey,
      webhook_url: webhookUrl
    };

    try {
      const res = await fetch("http://127.0.0.1:8000/api/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        setSaved(true);
        setTimeout(() => setSaved(false), 3000);
      }
    } catch (e) {
      alert("Error saving settings: " + e.message);
    }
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
  };

  const getSensitivityText = () => {
    if (sensitivity >= 90) return "Very High";
    if (sensitivity >= 80) return "High";
    if (sensitivity >= 60) return "Medium";
    return "Low";
  };

  return (
    <div className="settings-page">
      <Navbar isOnline={true} />

      <div className="settings-container">
        <header className="settings-header">
          <div className="settings-title-section">
            <div className="settings-title-icon"><Settings size={25} /></div>
            <div>
              <h1>System Settings</h1>
              <p>Configure deepfake detection thresholds, notifications, and SIP trunking.</p>
            </div>
          </div>
        </header>

        {saved && (
          <div className="settings-save-message">
            <CheckCircle size={18} />
            <span>Settings saved successfully to backend.</span>
          </div>
        )}

        <main className="settings-content">
          <section className="settings-card">
            <div className="settings-card-header">
              <div className="settings-section-icon settings-indigo"><Shield size={20} /></div>
              <div>
                <h2>Detection Settings</h2>
                <p>Confidence score cutoff to trigger real-time mitigation</p>
              </div>
            </div>
            <div className="settings-divider"></div>

            <div className="settings-control-block">
              <div className="settings-control-top">
                <div>
                  <h3>Detection Sensitivity</h3>
                  <p>Risk score threshold required to flag or block incoming audio streams.</p>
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
                  onChange={(e) => setSensitivity(Number(e.target.value))}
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
                  Current threshold: calls with synthesis risk &gt;= <strong>{sensitivity}%</strong> will trigger alerts.
                </span>
              </div>
            </div>
          </section>

          <section className="settings-card">
            <div className="settings-card-header">
              <div className="settings-section-icon settings-amber"><Bell size={20} /></div>
              <div>
                <h2>Alert Settings</h2>
                <p>Automated responses upon deepfake voice detection</p>
              </div>
            </div>
            <div className="settings-divider"></div>

            <div className="settings-toggle-row">
              <div className="settings-toggle-content">
                <div className="settings-toggle-icon danger"><Phone size={18} /></div>
                <div>
                  <h3>Automatic Call Termination</h3>
                  <p>Drop the active SIP trunk session if synthetic audio is detected.</p>
                </div>
              </div>
              <button 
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
                  <h3>Agent Desktop Notifications</h3>
                  <p>Push alerts directly into the helpdesk agent dashboard.</p>
                </div>
              </div>
              <button 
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
                  <h3>Security Team Escalation</h3>
                  <p>Forward telemetry and forensics to the SOC team.</p>
                </div>
              </div>
              <button 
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
                <h2>Telephony Integration</h2>
                <p>Configure SIP trunk parameters</p>
              </div>
            </div>
            <div className="settings-divider"></div>

            <div className="settings-form-grid">
              <div className="settings-form-group">
                <label><Server size={15} /> SIP Server</label>
                <input 
                  type="text" 
                  value={sipServer} 
                  onChange={(e) => setSipServer(e.target.value)} 
                />
              </div>
              <div className="settings-form-group">
                <label><Activity size={15} /> SIP Port</label>
                <input 
                  type="text" 
                  value={sipPort} 
                  onChange={(e) => setSipPort(e.target.value)} 
                />
              </div>
            </div>
          </section>

          <section className="settings-card">
            <div className="settings-card-header">
              <div className="settings-section-icon settings-purple"><Webhook size={20} /></div>
              <div>
                <h2>API & Webhooks</h2>
                <p>External ingestion and SIEM connectors</p>
              </div>
            </div>
            <div className="settings-divider"></div>

            <div className="settings-form-group">
              <label><KeyRound size={15} /> Ingestion API Key</label>
              <div className="settings-input-with-icon">
                <Lock size={16} />
                <input 
                  type="password" 
                  value={apiKey} 
                  onChange={(e) => setApiKey(e.target.value)} 
                />
              </div>
            </div>

            <div className="settings-form-group">
              <label><Webhook size={15} /> Incident Webhook URL</label>
              <input 
                type="url" 
                value={webhookUrl} 
                onChange={(e) => setWebhookUrl(e.target.value)} 
              />
            </div>
          </section>

          <div className="settings-actions">
            <button className="settings-reset-button" onClick={handleReset}>
              <RotateCcw size={17} /> Reset
            </button>
            <button className="settings-save-button" onClick={handleSave}>
              <Save size={17} /> Save Settings
            </button>
          </div>
        </main>
      </div>
    </div>
  );
}

export default SettingsPage;
