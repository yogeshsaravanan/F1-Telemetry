import { useState } from "react";
import { api } from "../api/client";

export default function LapAnalysis({ driver }) {
  const [summary, setSummary] = useState(null);
  const [err, setErr] = useState(null);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    if (!driver) return;
    setLoading(true); setErr(null);
    try {
      setSummary(await api.summary(driver));
    } catch (e) {
      setErr("No stored data yet — InfluxDB needs a few seconds of stream.");
      setSummary(null);
    } finally { setLoading(false); }
  };

  const rows = summary && [
    ["Samples stored", summary.samples],
    ["Max speed", `${summary.max_speed} km/h`],
    ["Avg speed", `${summary.avg_speed} km/h`],
    ["Avg throttle", `${summary.avg_throttle} %`],
    ["Top gear", summary.top_gear],
    ["Max RPM", summary.max_rpm],
  ];

  return (
    <div>
      <button className="btn-go" onClick={load} disabled={loading || !driver}>
        {loading ? "Querying…" : `Analyse ${driver || ""} (InfluxDB)`}
      </button>
      <div style={{ marginTop: 14 }}>
        {err && <div className="empty">{err}</div>}
        {rows && rows.map(([k, v]) => (
          <div className="summary-row" key={k}>
            <span className="k">{k}</span><span className="v">{v}</span>
          </div>
        ))}
        {!rows && !err && <div className="empty">Run a stream, then query lap aggregates.</div>}
      </div>
    </div>
  );
}
