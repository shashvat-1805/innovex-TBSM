import { useState } from 'react'
import { Link } from 'react-router-dom'
import { get, lakh, pct } from '../api'
import { useAuth } from '../auth'
import { Top } from '../components/Layout'
import { Badge, Empty, ErrorBox, Loading, useFetch } from '../components/ui'

export default function Startups() {
  const { meta } = useAuth()
  const [q, setQ] = useState('')
  const [tech, setTech] = useState('')
  const [sector, setSector] = useState('')
  const s = useFetch(() => get(`/startups?q=${encodeURIComponent(q)}&tech=${encodeURIComponent(tech)}&sector=${encodeURIComponent(sector)}`), [q, tech, sector])
  return (
    <>
      <Top crumbs="Innovation" title="Innovators" />
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="row">
          <input placeholder="Search startups, MSMEs, labs…" value={q} onChange={(e) => setQ(e.target.value)} style={{ flex: 2, minWidth: 200 }} />
          <select value={tech} onChange={(e) => setTech(e.target.value)} style={{ flex: 1 }}><option value="">All technologies</option>{meta.technologies.map((t) => <option key={t}>{t}</option>)}</select>
          <select value={sector} onChange={(e) => setSector(e.target.value)} style={{ flex: 1 }}><option value="">All sectors</option>{meta.sectors.map((t) => <option key={t}>{t}</option>)}</select>
        </div>
      </div>
      {s.loading && <Loading />}<ErrorBox error={s.error} />
      {s.data && (s.data.length ? (
        <div className="grid g3">{s.data.map((x) => (
          <Link key={x.id} to={`/app/startups/${x.id}`} className="card" style={{ color: 'inherit', textDecoration: 'none', display: 'flex', flexDirection: 'column', marginTop: 0 }}>
            <div className="row between"><h3 style={{ margin: 0 }}>{x.name}</h3>{x.passport.trust_level && <Badge v={x.passport.trust_level} />}</div>
            <div className="xs muted">{x.kind} · {x.city} · {x.readiness}</div>
            <p className="small" style={{ margin: '8px 0', flex: 1 }}>{x.tagline}</p>
            <div>{x.technologies.slice(0, 4).map((t) => <span className="chip" key={t}>{t}</span>)}</div>
            <div className="hr" style={{ margin: '10px 0' }} />
            <div className="row between xs"><span>{x.passport.verified_pilots} verified pilots · avg {pct(x.passport.average_impact_pct)}</span><span className="num">{lakh(x.price_min)}–{lakh(x.price_max)}</span></div>
          </Link>))}</div>) : <Empty>No innovators found.</Empty>)}
    </>
  )
}
