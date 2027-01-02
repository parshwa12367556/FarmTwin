import { fmtTime, fmtVal } from "../utils";
import { EmptyState } from "./ui";

export interface SeriesPoint {
  label: string;
  value: number;
}

/** Renders only supplied real points. No interpolation of missing values or fabricated data. */
export function LineChart({
  title, points, unit, color = "#176B45",
}: {
  title: string;
  points: SeriesPoint[];
  unit?: string;
  color?: string;
}) {
  const valid = points.filter((p) => Number.isFinite(p.value));
  if (!valid.length) {
    return <EmptyState icon="chart" title={`No ${title.toLowerCase()} history`} message="Record real readings to plot a trend." />;
  }
  const ordered = valid.length > 1 ? valid : [valid[0], valid[0]];
  const width = 620;
  const height = 180;
  const pad = { l: 52, r: 16, t: 16, b: 34 };
  const min = Math.min(...ordered.map((p) => p.value));
  const max = Math.max(...ordered.map((p) => p.value));
  const span = max - min || Math.abs(max) * 0.1 || 1;
  const lo = min - span * 0.1;
  const hi = max + span * 0.1;
  const x = (i: number) => pad.l + (i / (ordered.length - 1)) * (width - pad.l - pad.r);
  const y = (v: number) => pad.t + (1 - (v - lo) / (hi - lo)) * (height - pad.t - pad.b);
  const path = ordered.map((p, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(" ");
  const area = `${path} L${x(ordered.length - 1).toFixed(1)},${height - pad.b} L${pad.l},${height - pad.b} Z`;
  const first = ordered[0];
  const last = ordered[ordered.length - 1];

  return (
    <div className="chart-block">
      <div className="chart-head">
        <b>{title}</b>
        <span className="small muted">
          {fmtVal(ordered.length, "points")} · latest {fmtVal(last.value, unit)}
        </span>
      </div>
      <svg className="chart-svg" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${title} trend`}>
        {[0, 0.5, 1].map((f) => {
          const v = lo + (hi - lo) * f;
          return (
            <g key={f}>
              <line x1={pad.l} x2={width - pad.r} y1={y(v)} y2={y(v)} stroke="#DCDAD3" strokeDasharray="3 3" />
              <text x={pad.l - 6} y={y(v) + 4} textAnchor="end" fill="#474743" fontSize="10">{fmtVal(v)}</text>
            </g>
          );
        })}
        <path d={area} fill={color} fillOpacity="0.12" />
        <path d={path} fill="none" stroke={color} strokeWidth="2" />
        {ordered.map((p, i) => (
          <circle key={i} cx={x(i)} cy={y(p.value)} r={ordered.length <= 30 ? 3 : 1.8} fill={color} />
        ))}
        <text x={pad.l} y={height - 10} fill="#474743" fontSize="10">{fmtTime(first.label)}</text>
        <text x={width - pad.r} y={height - 10} textAnchor="end" fill="#474743" fontSize="10">{fmtTime(last.label)}</text>
      </svg>
    </div>
  );
}
