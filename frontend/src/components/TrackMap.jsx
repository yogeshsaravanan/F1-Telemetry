import { useMemo } from "react";

// Maps speed (km/h) to a colour from cool (slow) to hot (fast).
function speedColor(speed) {
  const t = Math.max(0, Math.min(1, speed / 340));
  if (t < 0.4) return "#3b82f6";       // blue  — slow
  if (t < 0.7) return "#2dd4bf";       // teal  — medium
  if (t < 0.88) return "#f5a623";      // amber — fast
  return "#e10600";                    // red   — flat out
}

export default function TrackMap({ data, latest }) {
  const { segments, car, view } = useMemo(() => {
    if (!data.length) return { segments: [], car: null, view: "0 0 100 100" };

    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const p of data) {
      minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
      minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
    }
    const pad = 40;
    const w = (maxX - minX) || 1;
    const h = (maxY - minY) || 1;
    const sx = (x) => ((x - minX) / w) * 600 + pad;
    const sy = (y) => (1 - (y - minY) / h) * 400 + pad;

    const segs = [];
    for (let i = 1; i < data.length; i++) {
      segs.push({
        x1: sx(data[i - 1].x), y1: sy(data[i - 1].y),
        x2: sx(data[i].x), y2: sy(data[i].y),
        c: speedColor(data[i].speed),
      });
    }
    const last = latest || data[data.length - 1];
    return {
      segments: segs,
      car: last ? { x: sx(last.x), y: sy(last.y) } : null,
      view: `0 0 ${600 + pad * 2} ${400 + pad * 2}`,
    };
  }, [data, latest]);

  if (!segments.length) return <div className="empty">Waiting for position data…</div>;

  return (
    <svg viewBox={view} width="100%" style={{ display: "block" }}>
      {segments.map((s, i) => (
        <line key={i} x1={s.x1} y1={s.y1} x2={s.x2} y2={s.y2}
          stroke={s.c} strokeWidth={4} strokeLinecap="round" opacity={0.85} />
      ))}
      {car && (
        <>
          <circle cx={car.x} cy={car.y} r={9} fill="none" stroke="#fff" strokeWidth={1.5} opacity={0.5} />
          <circle cx={car.x} cy={car.y} r={5.5} fill="#fff" />
        </>
      )}
    </svg>
  );
}
