import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { get, lakh, pct } from '../api'
import { Top } from '../components/Layout'
import { Badge, Bar, Empty, ErrorBox, Loading, useFetch } from '../components/ui'

export default function Pilots() {
  const [status, setStatus] = useState('')
  const p = useFetch(() => get(`/pilots?status=${status}`), [status])
  const nav = useNavigate()
  return (
    <>
      <Top crumbs="Innovation" title="Pilots">
        <select value={status} onChange={(e) => setStatus(e.target.value)} style={{ width: 170 }}><option value="">All pilots</option><option value="active">Active</option><option value="completed">Completed</option><option value="failed">Failed</option></select>
      </Top>
      {p.loading && <Loading />}<ErrorBox error={p.error} />
      {p.data && (p.data.length ? (
        <div className="card" style={{ padding: 0 }}>
          <table className="t"><thead><tr><th style={{ paddingLeft: 20 }}>Pilot</th><th>Organization</th><th>Innovator</th><th style={{ width: 200 }}>Result vs target</th><th>Budget</th><th>Validated</th><th>Status</th></tr></thead>
            <tbody>{p.data.map((x) => (
              <tr key={x.id} className="click" onClick={() => nav(`/app/pilots/${x.id}`)}>
                <td style={{ paddingLeft: 20 }}><b>{x.challenge_title}</b><div className="xs muted">{x.metric_name} · {x.duration_days} days</div></td>
                <td className="small">{x.org_name}</td><td className="small">{x.startup_name}</td>
                <td><div className="row between xs"><span className="num">{pct(x.achieved_pct)}</span><span className="muted">target {pct(x.target_pct)}</span></div><Bar value={Math.max(0, x.achieved_pct || 0)} max={Math.max(x.target_pct * 1.4, x.achieved_pct || 0)} tone={(x.achieved_pct || 0) >= x.target_pct ? 'green' : 'saffron'} /></td>
                <td className="num small">{lakh(x.budget)}</td><td>{x.validated ? '✓' : '—'}</td>
                <td><Badge v={x.analysis_status} /></td>
              </tr>))}</tbody></table>
        </div>) : <Empty>No pilots yet.</Empty>)}
    </>
  )
}
