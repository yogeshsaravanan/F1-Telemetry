export default function Gauges({ sample }) {
  const s = sample || {};
  const v = (x, d = 0) => (x == null ? "--" : Number(x).toFixed(d));

  return (
    <div className="gauges">
      <div className="gauge">
        <div><span className="val" style={{ color: "var(--teal)" }}>{v(s.speed)}</span><span className="unit">km/h</span></div>
        <div className="lbl">Speed</div>
      </div>
      <div className="gauge">
        <div><span className="val">{s.gear ?? "--"}</span></div>
        <div className="lbl">Gear</div>
      </div>
      <div className="gauge">
        <div><span className="val" style={{ color: "var(--amber)" }}>{v(s.rpm)}</span></div>
        <div className="lbl">RPM</div>
      </div>
      <div className="gauge">
        <div>
          <span className={`drs ${s.drs ? "on" : "off"}`}>{s.drs ? "DRS OPEN" : "DRS"}</span>
        </div>
        <div className="lbl">Throttle {v(s.throttle)}% · Brake {v(s.brake)}%</div>
      </div>
    </div>
  );
}
