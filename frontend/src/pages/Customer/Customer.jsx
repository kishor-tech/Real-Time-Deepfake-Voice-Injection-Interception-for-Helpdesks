import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  LayoutDashboard, PhoneCall, History, LogOut, Menu, X,
  Mic, MicOff, PhoneOff, Wifi, ShieldCheck, Search, RefreshCw
} from "lucide-react";
import api from "../../api/axios";
import { logoutUser } from "../../utils/logout";
import { useAuth } from "../../auth/AuthContext.jsx";
import "./Customer.css";

function getStoredUser() {
  const raw = localStorage.getItem("voiceguard_user") || sessionStorage.getItem("voiceguard_user");
  try { return raw ? JSON.parse(raw) : null; } catch { return null; }
}

function getToken() {
  return localStorage.getItem("voiceguard_access_token") || sessionStorage.getItem("voiceguard_access_token");
}

function formatDuration(seconds) {
  const value = Math.max(0, Number(seconds) || 0);
  const hours = Math.floor(value / 3600);
  const minutes = Math.floor((value % 3600) / 60);
  const secs = value % 60;
  return hours
    ? `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`
    : `${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export default function Customer({ initialView = "dashboard" }) {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const user = getStoredUser();
  const [activeView, setActiveView] = useState(initialView);
  const [history, setHistory] = useState([]);
  const [metrics, setMetrics] = useState({ total_calls: 0, deepfakes_blocked: 0, verified_human: 0 });
  const [availability, setAvailability] = useState({ available: false, agent_count: 0 });
  const [call, setCall] = useState(null);
  const [callStatus, setCallStatus] = useState("idle");
  const [connectionStatus, setConnectionStatus] = useState("Disconnected");
  const [micStatus, setMicStatus] = useState("Not requested");
  const [muted, setMuted] = useState(false);
  const [duration, setDuration] = useState(0);
  const [error, setError] = useState("");
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");
  const [historySearch, setHistorySearch] = useState("");
  const [historyStatus, setHistoryStatus] = useState("ALL");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [historyReload, setHistoryReload] = useState(0);
  const [exportScope, setExportScope] = useState("filtered");
  const [exportStatus, setExportStatus] = useState("");
  const [historyPage, setHistoryPage] = useState(1);
  const [historyPageInfo, setHistoryPageInfo] = useState({ total: 0, pages: 1 });

  const lobbyRef = useRef(null);
  const peerRef = useRef(null);
  const streamRef = useRef(null);
  const remoteAudioRef = useRef(null);
  const detectionRef = useRef(null);
  const audioContextRef = useRef(null);
  const processorRef = useRef(null);
  const bufferRef = useRef(new Float32Array(0));
  const detectionTimerRef = useRef(null);
  const callIdRef = useRef(null);

  useEffect(() => {
    setActiveView(initialView);
  }, [initialView]);

  const resample = (input, inputRate) => {
    if (inputRate === 16000) return input;
    const ratio = inputRate / 16000;
    const output = new Float32Array(Math.floor(input.length / ratio));
    for (let i = 0; i < output.length; i++) {
      const position = i * ratio;
      const index = Math.floor(position);
      const fraction = position - index;
      output[i] = (input[index] || 0) * (1 - fraction) + (input[index + 1] || input[index] || 0) * fraction;
    }
    return output;
  };

  const floatToPcm16 = (samples) => {
    const pcm = new Int16Array(samples.length);
    for (let i = 0; i < samples.length; i++) {
      const value = Math.max(-1, Math.min(1, samples[i]));
      pcm[i] = value < 0 ? value * 32768 : value * 32767;
    }
    return pcm;
  };

  const stopLocalAudio = () => {
    if (detectionTimerRef.current) clearInterval(detectionTimerRef.current);
    detectionTimerRef.current = null;
    if (processorRef.current) {
      processorRef.current.onaudioprocess = null;
      processorRef.current.disconnect();
      processorRef.current = null;
    }
    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (detectionRef.current) {
      detectionRef.current.close();
      detectionRef.current = null;
    }
  };

  const cleanupCall = () => {
    if (peerRef.current) {
      peerRef.current.close();
      peerRef.current = null;
    }
    stopLocalAudio();
  };

  useEffect(() => {
    const load = async () => {
        setHistoryLoading(true);
        setHistoryError("");
      try {
        const [metricsRes, availabilityRes] = await Promise.all([
          api.get("/call-logs/metrics"),
          api.get("/calls/availability"),
        ]);
        setMetrics(metricsRes.data || {});
        setAvailability(availabilityRes.data || { available: false, agent_count: 0 });
      } catch (err) {
        setHistoryError(err.response?.data?.detail || "Unable to load customer call data.");
        setError(err.response?.data?.detail || "Unable to load customer call data.");
        setHistory([]);
      } finally {
        setHistoryLoading(false);
      }
    };
    load();

    const token = getToken();
    const socket = new WebSocket(`ws://127.0.0.1:8000/ws/calls?token=${encodeURIComponent(token)}`);
    lobbyRef.current = socket;
    socket.onopen = () => setConnectionStatus("Lobby connected");
    socket.onclose = () => setConnectionStatus("Disconnected");
    socket.onerror = () => setConnectionStatus("Connection error");
    socket.onmessage = async (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "call_accepted") {
        setCall(message.call);
        setCallStatus("connecting");
        setConnectionStatus("Agent accepted");
        try {
          if (!peerRef.current) return;
          const offer = await peerRef.current.createOffer();
          await peerRef.current.setLocalDescription(offer);
          socket.send(JSON.stringify({ type: "offer", call_id: message.call.call_id, payload: offer }));
        } catch (err) {
          setError("Could not establish the WebRTC connection.");
        }
      }
      if (message.type === "answer") {
        if (peerRef.current && !peerRef.current.currentRemoteDescription) {
          await peerRef.current.setRemoteDescription(new RTCSessionDescription(message.payload));
          setConnectionStatus("Connected");
        }
      }
      if (message.type === "ice-candidate" && peerRef.current) {
        try { await peerRef.current.addIceCandidate(new RTCIceCandidate(message.payload)); } catch {}
      }
      if (message.type === "call_rejected") {
        setCallStatus("rejected");
        setError("No agent accepted the call.");
        cleanupCall();
      }
      if (message.type === "call_ended") {
        setCallStatus("ended");
        setConnectionStatus("Call ended");
        cleanupCall();
      }
    };
    return () => {
      if (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING) socket.close();
      cleanupCall();
    };
  }, []);

  useEffect(() => {
    let active = true;
    const loadHistory = async () => {
      setHistoryLoading(true);
      setHistoryError("");
      try {
        const response = await api.get("/call-logs/page", {
          params: { search: historySearch, status: historyStatus, page: historyPage, page_size: 20 },
        });
        if (active) {
          setHistory(response.data.records || []);
          setHistoryPageInfo({ total: response.data.total || 0, pages: response.data.pages || 1 });
        }
      } catch (err) {
        if (active) {
          setHistory([]);
          setHistoryError(err.response?.data?.detail || "Unable to load call history.");
        }
      } finally {
        if (active) setHistoryLoading(false);
      }
    };
    loadHistory();
    return () => { active = false; };
  }, [historySearch, historyStatus, historyReload, historyPage]);

  useEffect(() => {
    if (callStatus !== "active" && callStatus !== "connecting") return;
    const timer = setInterval(() => setDuration((value) => value + 1), 1000);
    return () => clearInterval(timer);
  }, [callStatus]);

  const createPeer = (stream) => {
    const pc = new RTCPeerConnection({
      iceServers: [{ urls: "stun:stun.l.google.com:19302" }]
    });
    stream.getTracks().forEach((track) => pc.addTrack(track, stream));
    pc.onicecandidate = (event) => {
      if (event.candidate && callIdRef.current && lobbyRef.current?.readyState === WebSocket.OPEN) {
        lobbyRef.current.send(JSON.stringify({ type: "ice-candidate", call_id: callIdRef.current, payload: event.candidate }));
      }
    };
    pc.onconnectionstatechange = () => {
      setConnectionStatus(pc.connectionState);
      if (pc.connectionState === "connected") setCallStatus("active");
    };
    pc.ontrack = (event) => {
      if (remoteAudioRef.current) {
        remoteAudioRef.current.srcObject = event.streams[0];
        remoteAudioRef.current.play().catch(() => {});
      }
    };
    peerRef.current = pc;
  };

  const startDetection = (stream) => {
    if (!call) return;
    const token = getToken();
    const socket = new WebSocket(`ws://127.0.0.1:8000/ws/detection/${call.call_id}?token=${encodeURIComponent(token)}`);
    detectionRef.current = socket;
    socket.onopen = async () => {
      const context = new AudioContext();
      audioContextRef.current = context;
      await context.resume();
      const source = context.createMediaStreamSource(stream);
      const processor = context.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;
      processor.onaudioprocess = (event) => {
        const resampled = resample(event.inputBuffer.getChannelData(0), context.sampleRate);
        bufferRef.current = new Float32Array([...bufferRef.current, ...resampled]).slice(-16000 * 3);
      };
      source.connect(processor);
      processor.connect(context.destination);
      detectionTimerRef.current = setInterval(() => {
        if (socket.readyState === WebSocket.OPEN && bufferRef.current.length > 0) {
          socket.send(floatToPcm16(bufferRef.current).buffer);
        }
      }, 500);
    };
  };

  const callAgent = async () => {
    setError("");
    if (!availability.available) {
      setError("No agent is currently available.");
      return;
    }
    try {
      setMicStatus("Requesting permission...");
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      streamRef.current = stream;
      setMicStatus("Microphone connected");
      setMuted(false);
      const response = await api.post("/calls/request");
      const nextCall = response.data.call;
      callIdRef.current = nextCall.call_id;
      setCall(nextCall);
      setCallStatus("ringing");
      setConnectionStatus("Waiting for an agent");
      createPeer(stream);
    } catch (err) {
      setMicStatus(err.name === "NotAllowedError" ? "Permission denied" : "Unable to access microphone");
      setError(err.response?.data?.detail || err.message || "Unable to start the call.");
    }
  };

  const endCall = async () => {
    if (call?.call_id) {
      try { await api.post("/calls/end", { call_id: call.call_id }); } catch {}
    }
    setCallStatus("ended");
    setConnectionStatus("Call ended");
    setHistoryReload((value) => value + 1);
    cleanupCall();
  };

  const toggleMute = () => {
    if (!streamRef.current) return;
    const nextMuted = !muted;
    streamRef.current.getAudioTracks().forEach((track) => { track.enabled = !nextMuted; });
    setMuted(nextMuted);
  };

  const exportCustomerCsv = async () => {
    setExportStatus("Preparing CSV...");
    try {
      const params = exportScope === "filtered"
        ? { search: historySearch, status: historyStatus }
        : { search: "", status: "ALL" };
      const response = await api.get("/call-logs/export/csv", { params, responseType: "blob" });
      const url = window.URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `voiceguard_customer_call_logs_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      setExportStatus("CSV downloaded.");
    } catch (err) {
      setExportStatus(err.response?.data?.detail || "Unable to export call logs.");
    }
  };


  useEffect(() => {
    if (callStatus === "active" && call && streamRef.current && !detectionRef.current) {
      startDetection(streamRef.current);
    }
  }, [callStatus, call]);

  const navigateView = (view) => {
    setActiveView(view);
    if (view === "dashboard") navigate("/customer-home");
    if (view === "call") navigate("/customer-make-call");
    if (view === "history") navigate("/customer-call-logs");
    setSidebarOpen(false);
  };

  const activeCallCard = callStatus !== "idle" && callStatus !== "ended" && callStatus !== "rejected";

  return (
    <div className="customer-dashboard">
      <button className="customer-mobile-menu" type="button" aria-label="Toggle customer navigation" aria-expanded={sidebarOpen} onClick={() => setSidebarOpen((open) => !open)}>
        {sidebarOpen ? <X size={22} /> : <Menu size={22} />}
      </button>
      {sidebarOpen && <button className="customer-sidebar-backdrop" type="button" aria-label="Close navigation" onClick={() => setSidebarOpen(false)} />}
      <aside className={`customer-sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="customer-brand"><ShieldCheck size={24} /><div><strong>VoiceGuard AI</strong><span>Customer Portal</span></div></div>
        <nav>
          <button className={activeView === "dashboard" ? "active" : ""} onClick={() => navigateView("dashboard")}><LayoutDashboard size={18} />Customer Dashboard</button>
          <button className={activeView === "call" ? "active" : ""} onClick={() => navigateView("call")}><PhoneCall size={18} />Make a Call</button>
          <button className={activeView === "history" ? "active" : ""} onClick={() => navigateView("history")}><History size={18} />Call Logs</button>
        </nav>
        <button className="customer-sidebar-logout" onClick={() => { logout(); logoutUser(navigate); }}><LogOut size={18} />Logout</button>
      </aside>

      <main className="customer-main">
        {activeView === "dashboard" && (
          <>
            <section className="customer-welcome"><div><p>Customer Dashboard</p><h1>Welcome back, {user?.name || "Customer"}!</h1><span>Connect with a VoiceGuard support agent.</span></div></section>
            <section className="customer-stats">
              <div className="customer-card"><h3>Total Calls</h3><h1>{metrics.total_calls}</h1><p>Calls made</p></div>
              <div className="customer-card"><h3>Completed Calls</h3><h1>{metrics.verified_human + metrics.deepfakes_blocked}</h1><p>Call records</p></div>
              <div className="customer-card"><h3>Calls Active</h3><h1>{activeCallCard ? 1 : 0}</h1><p>Currently active or ringing</p></div>
            </section>
            <section className="customer-history"><h2>Recent Call History</h2><HistoryTable history={history.slice(0, 5)} /></section>
          </>
        )}
        {activeView === "call" && (
          <section className="customer-call-support">
            <div className="support-heading"><div><p>Call Support</p><h2>{availability.available ? "Agents are available" : "No agent available"}</h2></div><span className={availability.available ? "available" : "unavailable"}>{availability.agent_count} online</span></div>
            {activeCallCard ? (
              <div className="active-call-panel">
                <div><span className="call-state-dot" /><strong>{callStatus === "ringing" ? "Ringing" : callStatus === "connecting" ? "Connecting" : "Connected"}</strong><p>Agent: {call?.agent_name || "Waiting for agent"}</p></div>
                <div className="call-duration">{formatDuration(duration)}</div>
                <div className="call-status-grid"><span><Wifi size={16} />{connectionStatus}</span><span>{muted ? <MicOff size={16} /> : <Mic size={16} />}{micStatus}</span></div>
                <div className="call-actions"><button className="mute-call" onClick={toggleMute}>{muted ? <Mic size={18} /> : <MicOff size={18} />}{muted ? "Unmute" : "Mute"}</button><button className="end-call" onClick={endCall}><PhoneOff size={18} />End Call</button></div>
              </div>
            ) : (
              <button className="call-agent-button" onClick={callAgent}><PhoneCall size={22} />Call an Agent</button>
            )}
            {error && <div className="customer-error">{error}</div>}
          </section>
        )}
        {activeView === "history" && (
          <section className="customer-history customer-history-page">
            <div className="customer-history-heading">
              <div><p>Call records</p><h2>My Call History</h2><span>Review your saved VoiceGuard calls and detection records.</span></div>
              <div className="history-export-actions">
                <select aria-label="CSV export scope" value={exportScope} onChange={(event) => setExportScope(event.target.value)}>
                  <option value="filtered">Export filtered results</option>
                  <option value="all">Export all authorized records</option>
                </select>
                <button className="history-refresh" type="button" onClick={exportCustomerCsv}>Export CSV</button>
                <button className="history-refresh" type="button" onClick={() => setHistoryReload((value) => value + 1)}><RefreshCw size={16} />Refresh</button>
              </div>
            </div>
            {exportStatus && <p className="history-export-status">{exportStatus}</p>}
            <div className="customer-history-metrics">
              <div><span>Total Calls</span><strong>{metrics.total_calls ?? 0}</strong></div>
              <div><span>Completed</span><strong>{metrics.completed_calls ?? 0}</strong></div>
              <div><span>Active</span><strong>{metrics.active_calls ?? 0}</strong></div>
            </div>
            <div className="customer-history-toolbar">
              <label className="customer-search">
                <Search size={17} />
                <input aria-label="Search call records" value={historySearch} onChange={(event) => { setHistoryPage(1); setHistorySearch(event.target.value); }} placeholder="Search Call ID or agent" />
              </label>
              <label className="customer-status-filter">
                <span>Status</span>
                <select aria-label="Filter call status" value={historyStatus} onChange={(event) => { setHistoryPage(1); setHistoryStatus(event.target.value); }}>
                  <option value="ALL">All statuses</option>
                  <option value="completed">Completed</option>
                  <option value="active">Active</option>
                  <option value="ringing">Pending / Ringing</option>
                  <option value="rejected">Rejected</option>
                </select>
              </label>
              {(historySearch || historyStatus !== "ALL") && (
                <button type="button" className="history-clear" onClick={() => { setHistorySearch(""); setHistoryStatus("ALL"); }}>Clear filters</button>
              )}
            </div>
            {historyLoading && <div className="history-skeleton" aria-label="Loading call history"><span /><span /><span /></div>}
            {!historyLoading && historyError && <div className="customer-error"><span>{historyError}</span><button type="button" onClick={() => setHistoryReload((value) => value + 1)}>Retry</button></div>}
            {!historyLoading && !historyError && <HistoryTable history={history} />}
            {!historyLoading && !historyError && historyPageInfo.total > 0 && (
              <div className="customer-pagination">
                <button type="button" disabled={historyPage <= 1} onClick={() => setHistoryPage((value) => Math.max(1, value - 1))}>Previous</button>
                <span>Page {historyPage} of {historyPageInfo.pages} · {historyPageInfo.total} records</span>
                <button type="button" disabled={historyPage >= historyPageInfo.pages} onClick={() => setHistoryPage((value) => value + 1)}>Next</button>
              </div>
            )}
          </section>
        )}
      </main>
      <audio ref={remoteAudioRef} autoPlay />
    </div>
  );
}

function HistoryTable({ history }) {
  if (!history.length) return <p className="customer-empty">No call history found.</p>;
  return (
    <>
      <div className="history-table">
        <table>
          <thead><tr><th>Call ID</th><th>Date &amp; Time</th><th>Agent</th><th>Duration</th><th>Status</th><th>Voice Analysis</th><th>Risk</th><th>Attack Type</th><th>Anomalies</th></tr></thead>
          <tbody>{history.map((item) => (
            <tr key={item.call_id || item.id}>
              <td>{item.call_id || item.id}</td>
              <td>{formatCallTimestamp(item.timestamp || item.created_at || item.start_time || item.started_at)}</td>
              <td>{item.agent_name || item.agent || "Unassigned"}</td>
              <td>{formatDuration(item.duration)}</td>
              <td><span className={`call-status-badge ${statusClass(item.status)}`}>{item.status || "Unknown"}</span></td>
              <td>{item.detection_status || "NOT_ANALYZED"}</td>
              <td>{item.risk_score == null ? "Unavailable" : `${Number(item.risk_score).toFixed(1)}%`}</td>
              <td>{item.attack_type || "-"}</td>
              <td>{(item.anomalies || []).join("; ") || "None"}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      <div className="history-mobile-cards">
        {history.map((item) => (
          <article key={`mobile-${item.call_id || item.id}`} className="history-mobile-card">
            <div><span>Call ID</span><strong>{item.call_id || item.id}</strong></div>
            <div><span>Date &amp; Time</span><strong>{formatCallTimestamp(item.timestamp || item.created_at || item.start_time || item.started_at)}</strong></div>
            <div><span>Agent</span><strong>{item.agent_name || item.agent || "Unassigned"}</strong></div>
            <div><span>Duration</span><strong>{formatDuration(item.duration)}</strong></div>
            <div><span>Status</span><strong className={`call-status-badge ${statusClass(item.status)}`}>{item.status || "Unknown"}</strong></div>
            <div><span>AI Risk</span><strong>{Number(item.risk_score || 0).toFixed(1)}%</strong></div>
          </article>
        ))}
      </div>
    </>
  );
}

function formatCallTimestamp(value) {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date unavailable";
  return date.toLocaleString(undefined, {
    day: "2-digit", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

function statusClass(status) {
  const value = String(status || "").toLowerCase();
  if (value === "completed") return "completed";
  if (value === "rejected") return "rejected";
  if (value === "active") return "active";
  return "pending";
}
