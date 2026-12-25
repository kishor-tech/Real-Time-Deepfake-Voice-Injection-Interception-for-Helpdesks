import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { PhoneIncoming, PhoneOff, Check, X, Mic, MicOff, Wifi } from "lucide-react";
import Navbar from "../../components/Navbar";
import api from "../../api/axios";
import { logoutUser } from "../../utils/logout";
import { useAuth } from "../../auth/AuthContext.jsx";
import RealtimeWaveform from "../../components/RealtimeWaveform.jsx";
import "./AgentDashboard.css";

function getStoredUser() {
  const raw = localStorage.getItem("voiceguard_user") || sessionStorage.getItem("voiceguard_user");
  try { return raw ? JSON.parse(raw) : null; } catch { return null; }
}

function getToken() {
  return localStorage.getItem("voiceguard_access_token") || sessionStorage.getItem("voiceguard_access_token");
}

export default function AgentDashboard() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const user = getStoredUser();
  const [incoming, setIncoming] = useState(null);
  const [activeCall, setActiveCall] = useState(null);
  const [callStatus, setCallStatus] = useState("idle");
  const [connectionStatus, setConnectionStatus] = useState("Disconnected");
  const [muted, setMuted] = useState(false);
  const [duration, setDuration] = useState(0);
  const [error, setError] = useState("");
  const [riskScore, setRiskScore] = useState(0);
  const [detectionStatus, setDetectionStatus] = useState("PENDING");
  const [anomalies, setAnomalies] = useState([]);
  const [lastAnalysis, setLastAnalysis] = useState("-");
  const [activityLevel, setActivityLevel] = useState(0);
  const [remoteStream, setRemoteStream] = useState(null);
  const [devices, setDevices] = useState([]);

  const lobbyRef = useRef(null);
  const peerRef = useRef(null);
  const streamRef = useRef(null);
  const remoteAudioRef = useRef(null);
  const callIdRef = useRef(null);
  const analyserContextRef = useRef(null);
  const analyserRef = useRef(null);
  const analyserFrameRef = useRef(null);
  const heartbeatRef = useRef(null);

  const cleanupCall = () => {
    if (analyserFrameRef.current) cancelAnimationFrame(analyserFrameRef.current);
    analyserFrameRef.current = null;
    analyserRef.current = null;
    if (analyserContextRef.current) {
      analyserContextRef.current.close().catch(() => {});
      analyserContextRef.current = null;
    }
    setActivityLevel(0);
    setRemoteStream(null);
    if (peerRef.current) {
      peerRef.current.close();
      peerRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  };

  useEffect(() => {
    const token = getToken();
    const socket = new WebSocket(`ws://127.0.0.1:8000/ws/calls?token=${encodeURIComponent(token)}`);
    lobbyRef.current = socket;
    socket.onopen = () => setConnectionStatus("Lobby connected");
    heartbeatRef.current = setInterval(() => {
      if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify({ type: "ping" }));
    }, 15000);
    socket.onclose = () => setConnectionStatus("Disconnected");
    socket.onerror = () => setConnectionStatus("Connection error");
    socket.onmessage = async (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "incoming_call") setIncoming(message.call);
      if (message.type === "call_accepted") setActiveCall(message.call);
      if (message.type === "call_ended") {
        setCallStatus("ended");
        setConnectionStatus("Call ended");
        setIncoming(null);
        cleanupCall();
      }
      if (message.type === "detection_update") {
        setRiskScore(message.result.risk_score);
        setDetectionStatus(message.result.status);
        setAnomalies(message.result.anomalies || []);
        setLastAnalysis(new Date(message.result.timestamp).toLocaleTimeString());
      }
      if (message.type === "offer" && peerRef.current) {
        try {
          await peerRef.current.setRemoteDescription(new RTCSessionDescription(message.payload));
          const answer = await peerRef.current.createAnswer();
          await peerRef.current.setLocalDescription(answer);
          socket.send(JSON.stringify({ type: "answer", call_id: message.call_id, payload: answer }));
        } catch (err) {
          setError("Could not answer the WebRTC call.");
        }
      }
      if (message.type === "ice-candidate" && peerRef.current) {
        try { await peerRef.current.addIceCandidate(new RTCIceCandidate(message.payload)); } catch {}
      }
    };
    return () => {
      if (heartbeatRef.current) clearInterval(heartbeatRef.current);
      if (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING) socket.close();
      cleanupCall();
    };
  }, []);

  useEffect(() => {
    navigator.mediaDevices?.enumerateDevices?.()
      .then((items) => setDevices(items.filter((item) => item.kind === "audioinput")))
      .catch(() => setDevices([]));
  }, []);

  useEffect(() => {
    if (callStatus !== "active") return;
    const timer = setInterval(() => setDuration((value) => value + 1), 1000);
    return () => clearInterval(timer);
  }, [callStatus]);

  const startRemoteAnalyser = async (stream) => {
    if (analyserRef.current) return;
    try {
      const context = new AudioContext();
      analyserContextRef.current = context;
      await context.resume();
      const source = context.createMediaStreamSource(stream);
      const analyser = context.createAnalyser();
      analyser.fftSize = 256;
      analyser.smoothingTimeConstant = 0.75;
      source.connect(analyser);
      analyserRef.current = analyser;
      const data = new Uint8Array(analyser.frequencyBinCount);
      const update = () => {
        if (!analyserRef.current) return;
        analyser.getByteFrequencyData(data);
        let sum = 0;
        for (let i = 0; i < data.length; i++) sum += data[i];
        const average = sum / data.length / 255;
        setActivityLevel(Math.min(1, average * 2.8));
        analyserFrameRef.current = requestAnimationFrame(update);
      };
      update();
    } catch {
      setActivityLevel(0);
    }
  };

  const createPeer = (stream, callId) => {
    const pc = new RTCPeerConnection({
      iceServers: [{ urls: "stun:stun.l.google.com:19302" }]
    });
    stream.getTracks().forEach((track) => pc.addTrack(track, stream));
    pc.onicecandidate = (event) => {
      if (event.candidate && lobbyRef.current?.readyState === WebSocket.OPEN) {
        lobbyRef.current.send(JSON.stringify({ type: "ice-candidate", call_id: callId, payload: event.candidate }));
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
        setRemoteStream(event.streams[0]);
        startRemoteAnalyser(event.streams[0]);
      }
    };
    peerRef.current = pc;
  };

  const acceptCall = async (call) => {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      streamRef.current = stream;
      setMuted(false);
      const response = await api.post("/calls/accept", { call_id: call.call_id });
      const accepted = response.data.call;
      callIdRef.current = accepted.call_id;
      setIncoming(null);
      setActiveCall(accepted);
      setCallStatus("connecting");
      setDuration(0);
      createPeer(stream, accepted.call_id);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Unable to accept the call.");
    }
  };

  const rejectCall = async (call) => {
    try { await api.post("/calls/reject", { call_id: call.call_id }); } catch {}
    setIncoming(null);
  };

  const endCall = async () => {
    if (activeCall?.call_id) {
      try { await api.post("/calls/end", { call_id: activeCall.call_id }); } catch {}
    }
    setCallStatus("ended");
    setConnectionStatus("Call ended");
    cleanupCall();
  };

  const toggleMute = () => {
    if (!streamRef.current) return;
    const nextMuted = !muted;
    streamRef.current.getAudioTracks().forEach((track) => { track.enabled = !nextMuted; });
    setMuted(nextMuted);
  };

  const handleLogout = () => {
    cleanupCall();
    if (lobbyRef.current?.readyState === WebSocket.OPEN) lobbyRef.current.close();
    logout();
    logoutUser(navigate);
  };

  const riskClass = riskScore >= 70 ? "threat" : riskScore >= 40 ? "warning" : "safe";

  return (
    <div className="dashboard-container">
      <Navbar isOnline={connectionStatus !== "Disconnected"} />
      <div className="agent-top-actions"><span>Agent: {user?.name || "Agent"}</span><button type="button" onClick={handleLogout}>Logout</button></div>

      {incoming && (
        <div className="incoming-call-modal">
          <div className="incoming-call-card">
            <PhoneIncoming size={28} />
            <div><p>Incoming customer call</p><h2>{incoming.customer_name || "Customer"}</h2><span>{incoming.call_id}</span></div>
            <button className="incoming-accept" onClick={() => acceptCall(incoming)}><Check size={18} />Accept</button>
            <button className="incoming-reject" onClick={() => rejectCall(incoming)}><X size={18} />Reject</button>
          </div>
        </div>
      )}

      {error && <div className="agent-error">{error}</div>}

      <main className="dashboard-grid">
        <div>
          <div className="dashboard-card voice-sphere-card">
            <p className="card-title-sm">Real-Time Audio Waveform</p>
            <RealtimeWaveform
              remoteStream={remoteStream}
              activeCall={callStatus === "active"}
              devices={devices}
              onMicrophoneStateChange={() => {}}
            />
          </div>
          <div className="dashboard-card">
            <div className="call-header-flex">
              <div><p className="card-title-sm">Active Customer Session</p><h2 className="phone-number">{activeCall?.customer_name || "No active call"}</h2></div>
              <span className="voip-tag">{callStatus === "active" ? "LIVE CALL" : callStatus === "connecting" ? "CONNECTING" : "WAITING"}</span>
            </div>
            <div className="call-meta-grid">
              <div><p className="meta-label">Call Duration</p><p className="meta-value">{formatAgentDuration(duration)}</p></div>
              <div><p className="meta-label">Call ID</p><p className="meta-value">{activeCall?.call_id || "-"}</p></div>
              <div><p className="meta-label">Connection</p><p className="meta-value"><Wifi size={14} /> {connectionStatus}</p></div>
            </div>
          </div>

          {activeCall && (
            <div className="dashboard-card">
              <p className="card-title-sm">Live Customer Voice</p>
              <div className="agent-call-actions">
                <button className="btn-action btn-escalate" onClick={toggleMute}>{muted ? <Mic size={18} /> : <MicOff size={18} />}{muted ? "Unmute Microphone" : "Mute Microphone"}</button>
                <button className="btn-action btn-terminate" onClick={endCall}><PhoneOff size={18} />End Call</button>
              </div>
            </div>
          )}
        </div>

        <div>
          <div className="dashboard-card">
            <p className="card-title-sm">Deepfake Risk Assessment</p>
            <div className={`score-box ${riskClass}`}>
              <span className="score-number">{riskScore}%</span>
              <span className="score-label">{detectionStatus === "DEEPFAKE_BLOCKED" ? "High Risk - Deepfake Voice" : detectionStatus === "PENDING" ? "Awaiting analysis" : "Low / Medium Risk"}</span>
            </div>
            <div className="metric-row"><span className="metric-name">Detection Status</span><span className={`metric-status-${riskClass}`}>{detectionStatus}</span></div>
            <div className="metric-row"><span className="metric-name">Last Analysis</span><span>{lastAnalysis}</span></div>
            {anomalies.length > 0 && <div className="alert-banner"><span>⚠️</span><span>{anomalies.join(" • ")}</span></div>}
          </div>
        </div>
      </main>
      <audio ref={remoteAudioRef} autoPlay />
    </div>
  );
}

function formatAgentDuration(seconds) {
  const value = Math.max(0, Number(seconds) || 0);
  const hours = Math.floor(value / 3600);
  const minutes = Math.floor((value % 3600) / 60);
  const secs = value % 60;
  return hours
    ? `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`
    : `${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}
