import { useEffect, useState } from "react";
import { api } from "../api/client";

export default function SessionControls({ running, onChange }) {
  const [sessions, setSessions] = useState([]);
  const [sel, setSel] = useState(0);
  const [driver, setDriver] = useState("VER");
  const [speed, setSpeed] = useState(2);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.sessions().then((d) => {
      setSessions(d.sessions);
      if (d.sessions[0]) setDriver(d.sessions[0].drivers[0]);
    }).catch(() => {});
  }, []);

  const session = sessions[sel];

  const start = async () => {
    if (!session) return;
    setBusy(true);
    try {
      await api.start({ ...session, driver, speed: Number(speed) });
      onChange?.();
    } finally { setBusy(false); }
  };
  const stop = async () => {
    setBusy(true);
    try { await api.stop(); onChange?.(); } finally { setBusy(false); }
  };

  return (
    <div className="controls">
      <div className="field">
        <label>Session</label>
        <select value={sel} onChange={(e) => setSel(Number(e.target.value))}>
          {sessions.map((s, i) => (
            <option key={i} value={i}>{s.year} {s.gp} — {s.session}</option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>Driver</label>
        <select value={driver} onChange={(e) => setDriver(e.target.value)}>
          {session?.drivers.map((d) => <option key={d} value={d}>{d}</option>)}
        </select>
      </div>
      <div className="field">
        <label>Replay speed</label>
        <input type="number" min="0.5" max="20" step="0.5"
          value={speed} onChange={(e) => setSpeed(e.target.value)} />
      </div>
      {running
        ? <button className="btn-stop" onClick={stop} disabled={busy}>Stop stream</button>
        : <button className="btn-go" onClick={start} disabled={busy}>Start stream</button>}
    </div>
  );
}
