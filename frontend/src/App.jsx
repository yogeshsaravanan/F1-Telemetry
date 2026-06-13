import { useEffect, useState } from "react";
import { useTelemetrySocket } from "./hooks/useTelemetrySocket";
import { api } from "./api/client";
import SessionControls from "./components/SessionControls";
import Gauges from "./components/Gauges";
import SpeedTrace from "./components/SpeedTrace";
import ThrottleBrake from "./components/ThrottleBrake";
import TrackMap from "./components/TrackMap";
import LapAnalysis from "./components/LapAnalysis";

export default function App() {
  const { connected, latest, buffer } = useTelemetrySocket(600);
  const [status, setStatus] = useState({ running: false });

  const refreshStatus = () => api.status().then(setStatus).catch(() => {});
  useEffect(() => {
    refreshStatus();
    const id = setInterval(refreshStatus, 3000);
    return () => clearInterval(id);
  }, []);

  // Chart performance: render at most ~200 points (the buffer is already capped).
  const chartData = buffer.length > 200
    ? buffer.filter((_, i) => i % Math.ceil(buffer.length / 200) === 0)
    : buffer;

  const live = status.running && connected;

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="bar" />
          <div>
            <h1>F1 Telemetry Stream</h1>
            <div className="idx">01 // REAL-TIME TELEMETRY</div>
          </div>
        </div>
        <span className="status-pill">
          <span className={`dot ${live ? "live" : ""}`} />
          {live ? `LIVE · ${status.driver} · ${status.source} · ${status.speed}×` : "IDLE"}
        </span>
      </header>

      <div className="panel" style={{ marginBottom: 16 }}>
        <h3>Session control</h3>
        <SessionControls running={status.running} onChange={refreshStatus} />
      </div>

      <div className="panel" style={{ marginBottom: 16 }}>
        <Gauges sample={latest} />
      </div>

      <div className="grid">
        <div className="panel">
          <h3>Speed trace</h3>
          <SpeedTrace data={chartData} />
        </div>
        <div className="panel">
          <h3>Throttle vs brake</h3>
          <ThrottleBrake data={chartData} />
        </div>
      </div>

      <div className="section-title">Track position</div>
      <div className="panel">
        <h3>Live racing line (colour = speed)</h3>
        <TrackMap data={buffer} latest={latest} />
      </div>

      <div className="section-title">Lap analysis</div>
      <div className="panel">
        <h3>Historical aggregates via REST + InfluxDB</h3>
        <LapAnalysis driver={status.driver} />
      </div>
    </div>
  );
}
