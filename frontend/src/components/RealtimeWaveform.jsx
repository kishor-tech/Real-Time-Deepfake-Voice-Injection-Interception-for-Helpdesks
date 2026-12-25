import React, { useEffect, useRef, useState } from "react";
import "./RealtimeWaveform.css";

const DEFAULTS = {
  style: "combined",
  sensitivity: 1,
  amplitudeScale: 1,
  frequencyIntensity: 1,
  animationSpeed: 1,
  lineWidth: 2,
  glow: 18,
  barCount: 48,
  smoothing: 0.75,
  visualIntensity: 1,
};

export default function RealtimeWaveform({
  remoteStream = null,
  activeCall = false,
  devices = [],
  onMicrophoneStateChange,
}) {
  const canvasRef = useRef(null);
  const animationRef = useRef(null);
  const contextRef = useRef(null);
  const sourceRef = useRef(null);
  const analyserRef = useRef(null);
  const testStreamRef = useRef(null);

  const [settings, setSettings] = useState(() => {
    try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem("voiceguard_waveform_settings") || "{}") }; }
    catch { return DEFAULTS; }
  });
  const [selectedDevice, setSelectedDevice] = useState("");
  const [testing, setTesting] = useState(false);
  const [permission, setPermission] = useState("Not requested");
  const [sourceLabel, setSourceLabel] = useState("NO AUDIO SOURCE – IDLE");
  const [metrics, setMetrics] = useState({ rms: 0, peak: 0, frequency: 0, silence: true });

  useEffect(() => {
    localStorage.setItem("voiceguard_waveform_settings", JSON.stringify(settings));
  }, [settings]);

  const stopTest = () => {
    if (animationRef.current) cancelAnimationFrame(animationRef.current);
    animationRef.current = null;
    if (sourceRef.current) { sourceRef.current.disconnect(); sourceRef.current = null; }
    if (analyserRef.current) { analyserRef.current.disconnect(); analyserRef.current = null; }
    if (contextRef.current) { contextRef.current.close().catch(() => {}); contextRef.current = null; }
    if (testStreamRef.current) {
      testStreamRef.current.getTracks().forEach((track) => track.stop());
      testStreamRef.current = null;
    }
    setTesting(false);
    setMetrics({ rms: 0, peak: 0, frequency: 0, silence: true });
    onMicrophoneStateChange?.("stopped");
  };

  useEffect(() => {
    if (activeCall && testing) stopTest();
  }, [activeCall]);

  useEffect(() => {
    if (activeCall && remoteStream) {
      attachSource(remoteStream, "CUSTOMER AUDIO – LIVE CALL");
    } else if (!testing) {
      sourceLabel !== "NO AUDIO SOURCE – IDLE" && setSourceLabel("NO AUDIO SOURCE – IDLE");
      stopAnimationOnly();
    }
    return () => {
      if (sourceRef.current) { sourceRef.current.disconnect(); sourceRef.current = null; }
      if (analyserRef.current) { analyserRef.current.disconnect(); analyserRef.current = null; }
      if (contextRef.current) { contextRef.current.close().catch(() => {}); contextRef.current = null; }
      if (animationRef.current) cancelAnimationFrame(animationRef.current);
    };
  }, [remoteStream, activeCall]);

  const stopAnimationOnly = () => {
    if (animationRef.current) cancelAnimationFrame(animationRef.current);
    animationRef.current = null;
  };

  const attachSource = async (stream, label) => {
    stopAnimationOnly();
    if (sourceRef.current) sourceRef.current.disconnect();
    if (analyserRef.current) analyserRef.current.disconnect();
    if (contextRef.current) contextRef.current.close().catch(() => {});
    const context = new AudioContext();
    contextRef.current = context;
    await context.resume();
    const source = context.createMediaStreamSource(stream);
    sourceRef.current = source;
    const analyser = context.createAnalyser();
    analyser.fftSize = 2048;
    analyser.smoothingTimeConstant = settings.smoothing;
    source.connect(analyser);
    analyserRef.current = analyser;
    setSourceLabel(label);
    draw(analyser);
  };

  const startTest = async () => {
    if (activeCall) return;
    setPermission("Requesting permission...");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: selectedDevice ? { deviceId: { exact: selectedDevice }, echoCancellation: false } : { echoCancellation: false },
      });
      testStreamRef.current = stream;
      setPermission("Microphone connected");
      setTesting(true);
      onMicrophoneStateChange?.("started");
      attachSource(stream, "AGENT MICROPHONE – TEST MODE");
    } catch (error) {
      setPermission(error.name === "NotAllowedError" ? "Permission denied" : "Microphone unavailable");
      setTesting(false);
    }
  };

  useEffect(() => {
    if (analyserRef.current) analyserRef.current.smoothingTimeConstant = settings.smoothing;
  }, [settings.smoothing]);

  const draw = (analyser) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingRect?.() || canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const timeData = new Uint8Array(analyser.fftSize);
    const frequencyData = new Uint8Array(analyser.frequencyBinCount);
    let frameCount = 0;

    const render = () => {
      frameCount++;
      if (frameCount % Math.max(1, 2 - Math.round(settings.animationSpeed)) !== 0) {
        animationRef.current = requestAnimationFrame(render);
        return;
      }
      analyser.getByteTimeDomainData(timeData);
      analyser.getByteFrequencyData(frequencyData);
      const width = rect.width;
      const height = rect.height;
      ctx.clearRect(0, 0, width, height);
      ctx.fillStyle = "#0b1120";
      ctx.fillRect(0, 0, width, height);

      let sumSquares = 0;
      let peak = 0;
      let frequencySum = 0;
      for (let i = 0; i < timeData.length; i++) {
        const normalized = (timeData[i] - 128) / 128;
        sumSquares += normalized * normalized;
        peak = Math.max(peak, Math.abs(normalized));
      }
      for (let i = 0; i < frequencyData.length; i++) frequencySum += frequencyData[i];
      const rms = Math.sqrt(sumSquares / timeData.length) * settings.sensitivity;
      const frequency = frequencySum / frequencyData.length / 255;
      setMetrics({
        rms,
        peak: peak * settings.sensitivity,
        frequency,
        silence: rms < 0.015,
      });

      const gradient = ctx.createLinearGradient(0, 0, width, 0);
      gradient.addColorStop(0, "#22d3ee");
      gradient.addColorStop(0.55, "#3b82f6");
      gradient.addColorStop(1, "#8b5cf6");
      ctx.strokeStyle = gradient;
      ctx.fillStyle = "rgba(59,130,246,.28)";
      ctx.lineWidth = settings.lineWidth;
      ctx.shadowBlur = settings.glow;
      ctx.shadowColor = "#38bdf8";

      const drawWave = (mirrored = false) => {
        ctx.beginPath();
        for (let i = 0; i < timeData.length; i++) {
          const x = (i / (timeData.length - 1)) * width;
          const sample = ((timeData[i] - 128) / 128) * settings.amplitudeScale * settings.sensitivity * height * 0.38 * settings.visualIntensity;
          const y = height / 2 + (mirrored ? Math.abs(sample) * (i % 2 ? -1 : 1) : sample);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
      };

      if (settings.style === "filled" || settings.style === "combined") {
        drawWave(false);
        ctx.lineTo(width, height);
        ctx.lineTo(0, height);
        ctx.closePath();
        ctx.fill();
      }
      if (settings.style !== "frequency") {
        drawWave(settings.style === "mirrored");
        ctx.stroke();
      }

      if (settings.style === "frequency" || settings.style === "combined") {
        const count = Math.min(settings.barCount, frequencyData.length);
        const gap = 2;
        const barWidth = width / count - gap;
        ctx.fillStyle = gradient;
        ctx.shadowBlur = settings.glow * 0.45;
        for (let i = 0; i < count; i++) {
          const value = frequencyData[Math.floor(i * frequencyData.length / count)] / 255;
          const barHeight = value * height * 0.55 * settings.frequencyIntensity * settings.visualIntensity;
          const x = i * (width / count);
          ctx.fillRect(x, height - barHeight, Math.max(1, barWidth), barHeight);
        }
      }
      animationRef.current = requestAnimationFrame(render);
    };
    render();
  };

  useEffect(() => () => stopTest(), []);

  const updateSetting = (key, value) => setSettings((current) => ({ ...current, [key]: value }));

  return (
    <div className="realtime-waveform">
      <div className="waveform-source"><span className={activeCall ? "live" : testing ? "test" : ""} />{sourceLabel}</div>
      <canvas ref={canvasRef} className="waveform-canvas" />
      <div className="waveform-meter"><div style={{ width: `${Math.min(100, metrics.rms * 240)}%` }} /></div>
      <div className="waveform-metrics">
        <div><span>RMS</span><strong>{metrics.rms.toFixed(4)}</strong></div>
        <div><span>Peak</span><strong>{metrics.peak.toFixed(4)}</strong></div>
        <div><span>Frequency</span><strong>{(metrics.frequency * 100).toFixed(1)}%</strong></div>
        <div><span>Silence</span><strong>{metrics.silence ? "Detected" : "Active"}</strong></div>
      </div>
      <div className="waveform-controls">
        <label>Visual style<select value={settings.style} onChange={(event) => updateSetting("style", event.target.value)}><option value="line">Line</option><option value="filled">Filled</option><option value="mirrored">Mirrored</option><option value="frequency">Frequency Bars</option><option value="combined">Combined</option></select></label>
        {[
          ["sensitivity", "Sensitivity", 0.25, 3, 0.05],
          ["amplitudeScale", "Amplitude scale", 0.25, 3, 0.05],
          ["frequencyIntensity", "Frequency intensity", 0.25, 3, 0.05],
          ["animationSpeed", "Animation speed", 0.5, 2, 0.25],
          ["lineWidth", "Line thickness", 1, 6, 1],
          ["glow", "Glow intensity", 0, 40, 2],
          ["barCount", "Bar count", 16, 96, 4],
          ["smoothing", "Smoothing", 0, 0.95, 0.05],
          ["visualIntensity", "Visual intensity", 0.25, 2, 0.05],
        ].map(([key, label, min, max, step]) => (
          <label key={key}>{label}<input type="range" min={min} max={max} step={step} value={settings[key]} onChange={(event) => updateSetting(key, Number(event.target.value))} /></label>
        ))}
      </div>
      {!activeCall && (
        <div className="microphone-test">
          <div><span>Microphone status</span><strong>{permission}</strong></div>
          <label>Microphone<select value={selectedDevice} onChange={(event) => setSelectedDevice(event.target.value)}><option value="">Default microphone</option>{devices.map((device) => <option key={device.deviceId} value={device.deviceId}>{device.label || "Microphone"}</option>)}</select></label>
          {!testing ? <button type="button" onClick={startTest}>Start Microphone Test</button> : <button type="button" className="stop" onClick={stopTest}>Stop Microphone Test</button>}
        </div>
      )}
      <button type="button" className="waveform-reset" onClick={() => setSettings(DEFAULTS)}>Reset to Defaults</button>
    </div>
  );
}
