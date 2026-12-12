import { Link, useParams } from 'react-router-dom'
import { get, lakh, pct } from '../api'
import { Top } from '../components/Layout'
import { Badge, Empty, ErrorBox, Loading, useFetch } from '../components/ui'
import { MiniPassport } from './Dashboard'

export function PassportHistory({ pp }) {
  return pp.history.length ? (
    <table className="t"><thead><tr><th>Pilot</th><th>Organization</th><th>Result</th><th>Target</th><th>Validated</th><th>Status</th></tr></thead>
      <tbody>{pp.history.map((h) => <tr key={h.pilot_id}><td><Link to={`/app/pilots/${h.pilot_id}`}>{h.challenge}</Link></td><td className="small">{h.organization}</td><td className="num">{pct(h.achieved_pct)}</td><td className="num">{pct(h.target_pct)}</td><td>{h.validated ? '✓' : '—'}</td><td><Badge v={h.status} /></td></tr>)}</tbody></table>
  ) : <Empty>No pilots yet.</Empty>
}

export default function StartupDetail() {
  const { id } = useParams()
  const s = useFetch(() => get(`/startups/${id}`), [id])
  if (s.loading) return <Loading />
  if (s.error) return <ErrorBox error={s.error} />
  const x = s.data
  return (
    <>
      <Top crumbs={<><Link to="/app/startups">Innovators</Link> › {x.kind}</>} title={x.name}><Badge v={x.readiness} />{x.security_certified && <Badge v="completed">security verified</Badge>}</Top>
      <div className="grid g-side">
        <div>
          <div className="card">
            <p><b>{x.tagline}</b></p>
            <p className="small">{x.description}</p>
            <div className="grid g4 small" style={{ marginTop: 10 }}>
              <div><div className="xs muted">Deployments</div><b className="num">{x.deployments}</b></div>
              <div><div className="xs muted">Team</div><b className="num">{x.team_size}</b></div>
              <div><div className="xs muted">Price range</div><b className="num">{lakh(x.price_min)}–{lakh(x.price_max)}</b></div>
              <div><div className="xs muted">City</div><b>{x.city || '—'}</b></div>
            </div>
            <div className="hr" />
            <div>{x.technologies.map((t) => <span className="chip" key={t}>{t}</span>)}</div>
            <div className="xs muted" style={{ marginTop: 6 }}>Sectors: {x.sectors.join(', ')}</div>
          </div>
          <div className="card"><h3>Pilot history (Impact ledger)</h3><PassportHistory pp={x.passport} /></div>
        </div>
        <MiniPassport pp={x.passport} />
      </div>
    </>
  )
}
