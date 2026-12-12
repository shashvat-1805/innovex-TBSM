// Small dependency-free SVG charts.

export function LineChart({ points, target, promised, xMax, height = 230, yLabel = 'Improvement %', projected }) {
  const W = 640, H = height, L = 44, R = 16, T = 14, B = 30
  const xs = points.map((p) => p.x)
  const maxX = Math.max(xMax || 0, ...xs, 1)
  const vals = [...points.map((p) => p.y), target || 0, promised || 0, projected?.y || 0, 0]
  const maxY = Math.max(...vals) * 1.15 || 10
  const minY = Math.min(0, ...points.map((p) => p.y))
  const sx = (x) => L + (x / maxX) * (W - L - R)
  const sy = (y) => T + (1 - (y - minY) / (maxY - minY || 1)) * (H - T - B)
  const path = points.map((p, i) => `${i ? 'L' : 'M'}${sx(p.x).toFixed(1)},${sy(p.y).toFixed(1)}`).join(' ')
  const area = points.length ? `${path} L${sx(points[points.length - 1].x)},${sy(minY)} L${sx(points[0].x)},${sy(minY)} Z` : ''
  const ticks = 5
  const last = points[points.length - 1]
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label={`${yLabel} over time`} style={{ display: 'block' }}>
      {[...Array(ticks + 1)].map((_, i) => {
        const v = minY + ((maxY - minY) * i) / ticks
        return <g key={i}><line x1={L} x2={W - R} y1={sy(v)} y2={sy(v)} stroke="#eeebe4" /><text x={L - 6} y={sy(v) + 4} fontSize="10.5" textAnchor="end" fill="#5d6673" fontFamily="IBM Plex Mono">{Math.round(v)}</text></g>
      })}
      {[0, 0.25, 0.5, 0.75, 1].map((f) => <text key={f} x={sx(maxX * f)} y={H - 10} fontSize="10.5" textAnchor="middle" fill="#5d6673" fontFamily="IBM Plex Mono">d{Math.round(maxX * f)}</text>)}
      {target ? <g><line x1={L} x2={W - R} y1={sy(target)} y2={sy(target)} stroke="#138a53" strokeDasharray="5 4" strokeWidth="1.5" /><text x={W - R} y={sy(target) - 5} fontSize="11" textAnchor="end" fill="#138a53" fontWeight="600">Target {target}%</text></g> : null}
      {promised && promised !== target ? <g><line x1={L} x2={W - R} y1={sy(promised)} y2={sy(promised)} stroke="#c97f05" strokeDasharray="2 4" strokeWidth="1.5" /><text x={L + 4} y={sy(promised) - 5} fontSize="11" fill="#c97f05" fontWeight="600">Promised {promised}%</text></g> : null}
      {area && <path d={area} fill="rgba(29,68,104,.08)" />}
      {path && <path d={path} fill="none" stroke="#1d4468" strokeWidth="2.4" strokeLinejoin="round" />}
      {projected && last && <line x1={sx(last.x)} y1={sy(last.y)} x2={sx(projected.x)} y2={sy(projected.y)} stroke="#1d4468" strokeDasharray="4 4" strokeWidth="1.6" opacity=".6" />}
      {points.map((p, i) => <circle key={i} cx={sx(p.x)} cy={sy(p.y)} r="3.6" fill="#fff" stroke="#1d4468" strokeWidth="2"><title>{`Day ${p.x}: ${p.y}%`}</title></circle>)}
      <text x={12} y={T + 4} fontSize="10.5" fill="#5d6673" transform={`rotate(-90 12 ${H / 2})`} textAnchor="middle" style={{ transformOrigin: 'center' }} />
    </svg>
  )
}

export function FanChart({ horizons, target }) {
  const W = 520, H = 200, L = 40, R = 10, T = 12, B = 32
  const maxY = Math.max(target || 0, ...horizons.map((h) => h.p90)) * 1.15 || 10
  const bw = (W - L - R) / horizons.length
  const sy = (y) => T + (1 - y / maxY) * (H - T - B)
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Simulated outcome ranges">
      {[0, 0.5, 1].map((f) => <g key={f}><line x1={L} x2={W - R} y1={sy(maxY * f)} y2={sy(maxY * f)} stroke="#eeebe4" /><text x={L - 6} y={sy(maxY * f) + 4} fontSize="10.5" textAnchor="end" fill="#5d6673" fontFamily="IBM Plex Mono">{Math.round(maxY * f)}%</text></g>)}
      {horizons.map((h, i) => {
        const cx = L + bw * i + bw / 2
        return (
          <g key={h.days}>
            <rect x={cx - 22} y={sy(h.p90)} width="44" height={Math.max(2, sy(h.p10) - sy(h.p90))} rx="5" fill="rgba(245,165,36,.25)" />
            <line x1={cx - 22} x2={cx + 22} y1={sy(h.p50)} y2={sy(h.p50)} stroke="#0b1f33" strokeWidth="3" />
            <text x={cx} y={sy(h.p90) - 6} fontSize="11" textAnchor="middle" fill="#0b1f33" fontWeight="600">{h.p50}%</text>
            <text x={cx} y={H - 12} fontSize="11.5" textAnchor="middle" fill="#5d6673" fontFamily="IBM Plex Mono">{h.days} days</text>
          </g>
        )
      })}
      {target ? <g><line x1={L} x2={W - R} y1={sy(target)} y2={sy(target)} stroke="#138a53" strokeDasharray="5 4" /><text x={W - R} y={sy(target) - 4} fontSize="11" textAnchor="end" fill="#138a53" fontWeight="600">Target {target}%</text></g> : null}
    </svg>
  )
}

export function HBars({ rows, max }) {
  const m = max || Math.max(...rows.map((r) => r.value), 1)
  return (
    <div className="stack" style={{ marginTop: 4 }}>
      {rows.map((r) => (
        <div key={r.label}>
          <div className="row between small"><span>{r.label}</span><span className="num">{r.display ?? r.value}</span></div>
          <div className={`bar ${r.tone || ''}`}><i style={{ width: `${(r.value / m) * 100}%` }} /></div>
        </div>
      ))}
    </div>
  )
}

export function Graph({ nodes, links }) {
  // Layered layout: problem -> technology -> startup -> pilot -> outcome
  const order = ['problem', 'technology', 'startup', 'pilot', 'outcome']
  const color = { problem: '#c97f05', technology: '#6b4fbb', startup: '#1d4468', pilot: '#2563a8', outcome: '#138a53' }
  const cols = order.map((k) => nodes.filter((n) => n.kind === k))
  const W = 1000, rowH = 34
  const H = Math.max(...cols.map((c) => c.length), 1) * rowH + 50
  const pos = {}
  cols.forEach((c, ci) => c.forEach((n, ri) => { pos[n.id] = { x: 90 + ci * ((W - 180) / 4), y: 40 + ri * rowH + ((H - 50 - c.length * rowH) / 2) } }))
  return (
    <div style={{ overflowX: 'auto' }}>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ minWidth: 760 }} role="img" aria-label="Solution graph">
        {order.map((k, i) => <text key={k} x={90 + i * ((W - 180) / 4)} y={16} textAnchor="middle" fontSize="11" fontWeight="700" fill={color[k]} style={{ textTransform: 'uppercase', letterSpacing: '.1em' }}>{k}</text>)}
        {links.map((l, i) => {
          const a = pos[l.source], b = pos[l.target]
          if (!a || !b) return null
          const mx = (a.x + b.x) / 2
          return <path key={i} d={`M${a.x},${a.y} C${mx},${a.y} ${mx},${b.y} ${b.x},${b.y}`} fill="none" stroke="#cfc9bc" strokeWidth="1.2" opacity=".8" />
        })}
        {nodes.map((n) => pos[n.id] && (
          <g key={n.id} transform={`translate(${pos[n.id].x},${pos[n.id].y})`}>
            <circle r="6" fill={color[n.kind]} />
            <text x={n.kind === 'outcome' ? 10 : 0} y={n.kind === 'outcome' ? 4 : -9} textAnchor={n.kind === 'outcome' ? 'start' : 'middle'} fontSize="10.5" fill="#17202b">{n.label.length > 26 ? n.label.slice(0, 25) + '…' : n.label}</text>
          </g>
        ))}
      </svg>
    </div>
  )
}
