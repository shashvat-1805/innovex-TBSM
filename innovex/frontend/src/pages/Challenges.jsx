import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { get, lakh, pct } from '../api'
import { useAuth } from '../auth'
import { Top } from '../components/Layout'
import { Badge, Empty, ErrorBox, Loading, useFetch } from '../components/ui'

export default function Challenges() {
  const { user, meta } = useAuth()
  const nav = useNavigate()
  const [q, setQ] = useState('')
  const [sector, setSector] = useState('')
  const [status, setStatus] = useState('active')
  const [mine, setMine] = useState(false)
  const { data, error, loading } = useFetch(() => get(`/challenges?q=${encodeURIComponent(q)}&sector=${encodeURIComponent(sector)}&mine=${mine}`), [q, sector, mine])
  const rows = useMemo(() => (data || []).filter((c) => status === 'all' || (status === 'active' ? ['open', 'evaluating', 'piloting'].includes(c.status) : c.status === status)), [data, status])
  return (
    <>
      <Top crumbs="Innovation" title="Challenges">
        {user.role === 'org_admin' && <Link className="btn accent" to="/app/challenges/new">+ Post a problem</Link>}
      </Top>
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="row">
          <input placeholder="Search challenges…" value={q} onChange={(e) => setQ(e.target.value)} style={{ flex: 2, minWidth: 200 }} />
          <select value={sector} onChange={(e) => setSector(e.target.value)} style={{ flex: 1, minWidth: 140 }}><option value="">All sectors</option>{meta.sectors.map((s) => <option key={s}>{s}</option>)}</select>
          <select value={status} onChange={(e) => setStatus(e.target.value)} style={{ flex: 1, minWidth: 140 }}>
            <option value="active">Active</option><option value="open">Open</option><option value="evaluating">Evaluating</option><option value="piloting">Piloting</option><option value="closed">Closed</option><option value="all">All</option>
          </select>
          {user.organization && <label className="check small"><input type="checkbox" checked={mine} onChange={(e) => setMine(e.target.checked)} />Only mine</label>}
        </div>
      </div>
      {loading && <Loading />}<ErrorBox error={error} />
      {data && (rows.length ? (
        <div className="card" style={{ padding: 0 }}>
          <table className="t"><thead><tr><th style={{ paddingLeft: 20 }}>Challenge</th><th>Organization</th><th>Sector</th><th>Target</th><th>Budget</th><th>Proposals</th><th>Status</th></tr></thead>
            <tbody>{rows.map((c) => (
              <tr key={c.id} className="click" onClick={() => nav(`/app/challenges/${c.id}`)}>
                <td style={{ paddingLeft: 20 }}><b>{c.title}</b><div className="xs muted">{c.category} · {c.target_metric}</div></td>
                <td className="small">{c.org_name}<div className="xs muted">{c.org_type}</div></td>
                <td><span className="chip">{c.sector}</span></td>
                <td className="num">{pct(c.target_value)}<div className="xs muted">{c.pilot_days} days</div></td>
                <td className="num small">{lakh(c.budget_min)}–{lakh(c.budget_max)}</td>
                <td className="num">{c.proposal_count}</td>
                <td><Badge v={c.status} /></td>
              </tr>))}</tbody>
          </table>
        </div>) : <Empty>No challenges match these filters.</Empty>)}
    </>
  )
}
