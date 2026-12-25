import React, { useEffect, useRef, useState } from "react";
import "./VoiceSphere.css";

export default function VoiceSphere({ activityLevel = 0, connected = false, listening = false }) {
  const [levels, setLevels] = useState(() => Array.from({ length: 32 }, () => 8));
  const animationRef = useRef(null);

  useEffect(() => {
    let disposed = false;
    const animate = () => {
      if (disposed) return;
      setLevels((previous) =>
        previous.map((value, index) => {
          const calm = 7 + (index % 5);
          const target = connected && listening
            ? calm + activityLevel * (18 + ((index * 7) % 24))
            : calm;
          return value * 0.72 + target * 0.28;
        })
      );
      animationRef.current = requestAnimationFrame(animate);
    };
    animate();
    return () => {
      disposed = true;
      if (animationRef.current) cancelAnimationFrame(animationRef.current);
    };
  }, [activityLevel, connected, listening]);

  return (
    <div className={`voice-sphere ${connected ? "connected" : "idle"} ${listening ? "listening" : ""}`}>
      <div className="voice-sphere-grid" />
      <div className="voice-sphere-rings">
        <span /><span /><span />
      </div>
      <div className="voice-sphere-core">
        <div className="voice-sphere-core-inner" />
      </div>
      <div className="voice-sphere-bars" aria-hidden="true">
        {levels.map((height, index) => (
          <span
            key={index}
            style={{
              height: `${Math.min(84, height)}%`,
              transform: `rotate(${(360 / levels.length) * index}deg) translateY(-82px)`,
            }}
          />
        ))}
      </div>
      <div className="voice-sphere-status">
        <span />
        {connected ? (listening ? "Listening" : "Call connected") : "Idle"}
      </div>
    </div>
  );
}
