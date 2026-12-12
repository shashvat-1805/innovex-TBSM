import { useState } from 'react'
import { Link } from 'react-router-dom'
import { get, pct } from '../api'
import { Graph, HBars } from '../components/charts'
import { Top } from '../components/Layout'
import { Badge, Empty, Loading, Tabs, useFetch } from '../components/ui'

export default function Insights() {
  const [tab, setTab] = useState('heat')
  return (
    <>
      <Top crumbs="Intelligence" title="Insights & innovation radar" />
      <Tabs value={tab} onChange={setTab} tabs={[{ key: 'heat', label: 'Problem heatmap' }, { key: 'radar', label: 'Innovation radar' }, { key: 'graph', label: 'Solution graph' }, { key: 'vault', label: 'Failure vault' }, { key: 'board', label: 'Trust leaderboard' }]} />
      {tab === 'heat' && <Heatmap />}
      {tab === 'radar' && <Radar />}
      {tab === 'graph' && <SolutionGraph />}
      {tab === 'vault' && <Vault />}
      {tab === 'board' && <Board />}
    </>
  )
}

function Heatmap() {
  const h = useFetch(() => get('/insights/heatmap'))
  if (!h.data) return <Loading />
  const { sectors, categories, cells, max, top_problems } = h.data
  const cell = (s, c) => cells.find((x) => x.sector === s && x.category === c)?.count || 0
  return (
    <div className="grid g-side">
      <div className="card" style={{ overflowX: 'auto' }}>
        <h3>Which problems organizations face most</h3>
        <table className="t heat"><thead><tr><th>Sector</th>{categories.map((c) => <th key={c} style={{ textAlign: 'center' }}>{c}</th>)}</tr></thead>
          <tbody>{sectors.map((s) => <tr key={s}><td><b>{s}</b></td>{categories.map((c) => { const v = cell(s, c); const a = v / (max || 1); return <td key={c} className="cell" style={{ background: v ? `rgba(245,165,36,${0.15 + a * 0.75})` : '#faf9f6', color: a > 0.6 ? '#0b1f33' : '#5d6673' }}>{v || ''}</td> })}</tr>)}</tbody></table>
      </div>
      <div className="card"><h3>Top problem categories</h3><HBars rows={top_problems.map((t) => ({ label: t.category, value: t.count, tone: 'saffron' }))} /></div>
    </div>
  )
}

function Radar() {
  const r = useFetch(() => get('/insights/radar'))
  if (!r.data) return <Loading />
  const rings = ['Adopt', 'Trial', 'Assess', 'Hold']
  return (
    <>
      <div className="grid g4" style={{ marginBottom: 16 }}>
        {rings.map((ring) => <div className="card" key={ring} style={{ marginTop: 0 }}><h3>{ring}</h3><div className="xs muted" style={{ marginBottom: 8 }}>{{ Adopt: '2+ successful pilots', Trial: 'Proven once or high demand & supply', Assess: 'Emerging demand', Hold: 'Supply without demand' }[ring]}</div>
          {r.data.technologies.filter((t) => t.ring === ring).map((t) => <span key={t.technology} className="chip">{t.technology}</span>)}</div>)}
      </div>
      <div className="grid g2">
        <div className="card"><h3>Demand vs supply by technology</h3>
          <table className="t small"><thead><tr><th>Technology</th><th>Challenges</th><th>Innovators</th><th>Proven pilots</th><th>Gap</th></tr></thead>
            <tbody>{r.data.technologies.map((t) => <tr key={t.technology}><td>{t.technology}</td><td className="num">{t.demand}</td><td className="num">{t.supply}</td><td className="num">{t.proven_pilots}</td><td className="num" style={{ color: t.gap > 0 ? 'var(--red)' : 'var(--green)' }}>{t.gap > 0 ? '+' : ''}{t.gap}</td></tr>)}</tbody></table></div>
        <div className="card"><h3>Opportunity gaps for innovators</h3><p className="small muted">Technologies organizations ask for more than the platform can supply.</p>
          {r.data.opportunities.length ? <HBars rows={r.data.technologies.filter((t) => t.gap > 0).map((t) => ({ label: t.technology, value: t.gap, tone: 'saffron' }))} /> : <Empty>Supply meets demand.</Empty>}</div>
      </div>
    </>
  )
}

function SolutionGraph() {
  const g = useFetch(() => get('/insights/graph'))
  if (!g.data) return <Loading />
  return <div className="card"><h3>Problem ↔ Technology ↔ Startup ↔ Pilot ↔ Outcome</h3><Graph nodes={g.data.nodes} links={g.data.links} /></div>
}

function Vault() {
  const v = useFetch(() => get('/insights/failure-vault'))
  if (!v.data) return <Loading />
  return (
    <div className="grid g-side">
      <div className="card"><h3>Failed pilots — and why</h3>
        {v.data.failures.length ? v.data.failures.map((f) => (
          <div key={f.pilot_id} style={{ padding: '10px 0', borderBottom: '1px solid #efece5' }}>
            <div className="row between"><Link to={`/app/pilots/${f.pilot_id}`}><b>{f.challenge}</b></Link><span className="num small">{pct(f.achieved_pct)} / {pct(f.target_pct)}</span></div>
            <div className="xs muted">{f.organization} · {f.startup} · {f.technologies.join(', ')}</div>
            <div className="small" style={{ marginTop: 4 }}>{f.failure_reason}</div>
          </div>)) : <Empty>No failed pilots recorded.</Empty>}
      </div>
      <div className="card"><h3>Common causes</h3><HBars rows={v.data.common_causes.map((c) => ({ label: c.cause, value: c.count }))} />
        <p className="xs muted" style={{ marginTop: 12 }}>Learnings from failures are shared across organizations so the same mistakes aren't repeated.</p></div>
    </div>
  )
}

function Board() {
  const b = useFetch(() => get('/insights/leaderboard'))
  if (!b.data) return <Loading />
  return (
    <div className="card"><h3>Innovation Passport leaderboard</h3>
      <table className="t"><thead><tr><th>#</th><th>Innovator</th><th>Level</th><th>Trust score</th><th>Pilots</th><th>Avg impact</th><th>Badge</th></tr></thead>
        <tbody>{b.data.map((r, i) => <tr key={r.startup_id}><td className="num">{i + 1}</td><td><Link to={`/app/startups/${r.startup_id}`}>{r.name}</Link></td><td><Badge v={r.trust_level} /></td><td className="num"><b>{r.trust_score}</b></td><td className="num">{r.successful_pilots}/{r.verified_pilots}</td><td className="num">{pct(r.average_impact_pct)}</td><td className="small muted">{r.badge}</td></tr>)}</tbody></table>
    </div>
  )
}
