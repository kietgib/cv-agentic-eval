export function RingKpi({ value, display, label, sublabel, color = "#0f6b5c" }) {
  const pct = Math.max(0, Math.min(100, Number(value) || 0));
  const r = 23;
  const c = 2 * Math.PI * r;
  const offset = c - (pct / 100) * c;
  return (
    <div className="card kpi-card">
      <svg className="kpi-ring" viewBox="0 0 58 58" aria-hidden="true">
        <circle cx="29" cy="29" r={r} fill="none" stroke="#e8eeec" strokeWidth="6" />
        <circle
          cx="29"
          cy="29"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          transform="rotate(-90 29 29)"
        />
      </svg>
      <div className="kpi-meta">
        <b>{display}</b>
        <span>{label}</span>
        {sublabel && <small className="muted">{sublabel}</small>}
      </div>
    </div>
  );
}

export function BandDonut({ bands, total }) {
  const segments = [
    { key: "shortlist", label: "Nổi bật (75+)", value: bands.shortlist || 0, color: "#1c6a37" },
    { key: "borderline", label: "Cân nhắc (50–74)", value: bands.borderline || 0, color: "#d9822b" },
    { key: "below_threshold", label: "Chưa đạt (<50)", value: bands.below_threshold || 0, color: "#c0392b" },
  ];
  const r = 54;
  const c = 2 * Math.PI * r;
  let acc = 0;

  return (
    <div className="donut-row">
      <svg className="donut-svg" viewBox="0 0 140 140" role="img" aria-label="Phân bố nhóm điểm">
        <circle cx="70" cy="70" r={r} fill="none" stroke="#edf1f0" strokeWidth="18" />
        {total > 0 &&
          segments.map((seg) => {
            if (!seg.value) return null;
            const dash = (seg.value / total) * c;
            const offset = c - acc;
            acc += dash;
            return (
              <circle
                key={seg.key}
                cx="70"
                cy="70"
                r={r}
                fill="none"
                stroke={seg.color}
                strokeWidth="18"
                strokeDasharray={`${dash} ${c - dash}`}
                strokeDashoffset={offset}
                transform="rotate(-90 70 70)"
              />
            );
          })}
        <text x="70" y="67" textAnchor="middle" fontSize="22" fontWeight="700" fill="#17202a">
          {total}
        </text>
        <text x="70" y="85" textAnchor="middle" fontSize="11" fill="#5c6773">
          hồ sơ
        </text>
      </svg>
      <div className="legend">
        {segments.map((seg) => {
          const pct = total ? Math.round((seg.value / total) * 100) : 0;
          return (
            <div className="legend-item" key={seg.key}>
              <span>
                <i className="dot" style={{ background: seg.color }} />
                {seg.label}
              </span>
              <b>{seg.value} ({pct}%)</b>
            </div>
          );
        })}
      </div>
    </div>
  );
}
