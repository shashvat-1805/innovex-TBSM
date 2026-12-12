import { Link, useNavigate } from 'react-router-dom'
import { get, lakh, pct } from '../api'
import { useAuth } from '../auth'
import { Badge, Empty, ErrorBox, Loading, Pipeline, Ring, Stat, useFetch } from '../components/ui'
import Aurora from '../reactbits/Aurora'

const greeting = () => { const h = new Date().getHours(); return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening' }

export default function Dashboard() {
  const { user } = useAuth()
  const ov = useFetch(() => get('/insights/overview'))
  return (
    <>
      <div className="hero-banner">
        <Aurora colorStops={['#1e3a8a', '#f5a524', '#0e7490']} amplitude={0.9} blend={0.6} speed={0.5} height={0.6} intro={false} mouseInteraction={false} />
        <div className="row between" style={{ alignItems: 'flex-end' }}>
          <div>
            <div className="eyebrow">{{ org_admin: 'Organization workspace', innovator: 'Innovator workspace', evaluator: 'Evaluator workspace', admin: 'Platform administration' }[user.role]}</div>
            <h1>{greeting()}, {user.name.split(' (')[0].split(' ').filter((w) => !w.endsWith('.'))[0]}</h1>
            <p>{{ org_admin: 'Post problems, review AI-ranked innovators, run pilots and scale what is proven to work.', innovator: 'AI-matched challenges, your proposals and your Innovation Passport — all in one place.', evaluator: 'Score proposals with AI assistance and independently validate pilot results.', admin: 'Platform health, trust leaderboard and the complete audit trail.' }[user.role]}</p>
          </div>
          <div className="row">
            {user.role === 'org_admin' && <Link className="btn accent" to="/app/challenges/new">✦ Post a problem</Link>}
            {user.role === 'innovator' && <Link className="btn accent" to="/app/challenges">Find challenges</Link>}
            {user.role === 'evaluator' && <Link className="btn accent" to="/app/evaluate">Open evaluation queue</Link>}
            <Link className="btn" to="/app/insights">Insights</Link>
          </div>
        </div>
      </div>
      <Pipeline stage={user.role === 'innovator' ? 0 : user.role === 'evaluator' ? 1 : 2} />
      <div style={{ height: 16 }} />
      {ov.data && (
        <div className="grid g4" style={{ marginBottom: 16 }}>
          <Stat icon="◎" k="Open challenges" num={ov.data.open_challenges} s={`${ov.data.challenges} total · ${ov.data.organizations} organizations`} />
          <Stat icon="✦" k="Innovators" num={ov.data.innovators} s={`${ov.data.proposals} proposals submitted`} />
          <Stat icon="▲" k="Active pilots" num={ov.data.active_pilots} s={`${ov.data.completed_pilots} completed · ${ov.data.failed_pilots} failed`} />
          <Stat icon="✓" k="Avg verified impact" num={ov.data.avg_verified_impact ?? 0} suffix="%" s={`${ov.data.scaled} solutions scaled`} />
        </div>
      )}
      {user.role === 'org_admin' && <OrgDash />}
      {user.role === 'innovator' && <InnovatorDash />}
      {user.role === 'evaluator' && <EvaluatorDash />}
      {user.role === 'admin' && <AdminDash />}
    </>
  )
}

function OrgDash() {
  const nav = useNavigate()
  const ch = useFetch(() => get('/challenges?mine=true'))
  const pl = useFetch(() => get('/pilots'))
  return (
    <div className="grid g-side">
      <div className="card">
        <h3>Your challenges</h3>
        {ch.loading ? <Loading /> : <ErrorBox error={ch.error} />}
        {ch.data && (ch.data.length ? (
          <table className="t"><thead><tr><th>Challenge</th><th>Status</th><th>Target</th><th>Proposals</th></tr></thead><tbody>
            {ch.data.filter((c) => c.status !== 'closed').concat(ch.data.filter((c) => c.status === 'closed')).slice(0, 10).map((c) => (
              <tr key={c.id} className="click" onClick={() => nav(`/app/challenges/${c.id}`)}>
                <td><b>{c.title}</b><div className="xs muted">{c.category} · {c.pilot_days}-day pilot · {lakh(c.budget_min)}–{lakh(c.budget_max)}</div></td>
                <td><Badge v={c.status} /></td><td className="num">{pct(c.target_value)}</td><td className="num">{c.proposal_count}</td>
              </tr>))}
          </tbody></table>) : <Empty>No challenges yet. <Link to="/app/challenges/new">Post your first problem →</Link></Empty>)}
      </div>
      <div className="card">
        <h3>Your pilots</h3>
        {pl.data?.length ? pl.data.slice(0, 8).map((p) => (
          <Link key={p.id} to={`/app/pilots/${p.id}`} style={{ display: 'block', padding: '8px 0', borderBottom: '1px solid #efece5', color: 'inherit' }}>
            <div className="row between"><b className="small">{p.challenge_title}</b><Badge v={p.analysis_status} /></div>
            <div className="xs muted">{p.startup_name} · achieved {pct(p.achieved_pct)} vs target {pct(p.target_pct)}</div>
          </Link>)) : <Empty>No pilots yet</Empty>}
      </div>
    </div>
  )
}

function InnovatorDash() {
  const opp = useFetch(() => get('/startups/me/opportunities'))
  const mine = useFetch(() => get('/proposals/mine'))
  const me = useFetch(() => get('/startups/me'))
  const pp = me.data?.passport
  return (
    <div className="grid g-side">
      <div>
        <div className="card">
          <h3>AI-matched opportunities <span className="engine">challenge auto-matching</span></h3>
          {opp.loading && <Loading />}
          {opp.data?.length === 0 && <Empty>No open challenges right now.</Empty>}
          {opp.data?.slice(0, 6).map((c) => (
            <div key={c.id} className="row" style={{ padding: '10px 0', borderBottom: '1px solid #efece5', alignItems: 'flex-start' }}>
              <Ring value={c.match.score} size={56} />
              <div style={{ flex: 1 }}>
                <Link to={`/app/challenges/${c.id}`}><b>{c.title}</b></Link> <Badge v={c.status} />
                <div className="xs muted">{c.org_name} · {c.sector} · {lakh(c.budget_min)}–{lakh(c.budget_max)} · ranked #{c.match.rank} of {c.match.of}</div>
                <div className="xs" style={{ marginTop: 3 }}>{c.match.reasons.slice(0, 3).join(' · ')}</div>
              </div>
            </div>))}
        </div>
        <div className="card">
          <h3>Your proposals</h3>
          {mine.data?.length ? (
            <table className="t"><thead><tr><th>Challenge</th><th>AI score</th><th>Risk</th><th>Status</th></tr></thead><tbody>
              {mine.data.map((p) => <tr key={p.id}><td><Link to={`/app/proposals/${p.id}`}>{p.challenge_title}</Link></td><td className="num">{p.ai_analysis?.overall_score ?? '—'}/10</td><td><Badge v={p.risk_report?.overall} /></td><td><Badge v={p.status} /></td></tr>)}
            </tbody></table>) : <Empty>No proposals yet</Empty>}
        </div>
      </div>
      {pp && <MiniPassport pp={pp} />}
    </div>
  )
}

export function MiniPassport({ pp }) {
  return (
    <div className="passport">
      <div className="top"><div><div className="lv">Innovation Passport · {pp.trust_level}</div><b style={{ fontFamily: 'var(--display)', fontSize: 18 }}>{pp.name}</b></div><div className="score" style={{ color: '#fff' }}>{pp.trust_score}</div></div>
      <div className="body">
        <div className="kv">
          <span>Verified pilots</span><b>{pp.verified_pilots}</b>
          <span>Successful</span><b>{pp.successful_pilots}</b>
          <span>Average impact</span><b>{pct(pp.average_impact_pct)}</b>
          <span>Government deployments</span><b>{pp.government_deployments}</b>
          <span>Corporate deployments</span><b>{pp.corporate_deployments}</b>
          <span>Independent validations</span><b>{pp.independent_validations}</b>
          <span>Security status</span><b>{pp.security_status}</b>
        </div>
        <div className="seal" style={pp.verified_pilots ? {} : { background: '#f3f1ec', color: 'var(--muted)' }}>{pp.badge}</div>
      </div>
    </div>
  )
}

function EvaluatorDash() {
  const q = useFetch(() => get('/proposals/queue'))
  const pl = useFetch(() => get('/pilots'))
  const toValidate = (pl.data || []).filter((p) => !p.validated && p.achieved_pct !== null && p.status !== 'failed')
  return (
    <div className="grid g2">
      <div className="card"><h3>Proposals awaiting your evaluation</h3>
        {(q.data || []).filter((p) => !p.evaluated_by_me).slice(0, 8).map((p) => (
          <Link key={p.id} to={`/app/proposals/${p.id}`} style={{ display: 'block', padding: '8px 0', borderBottom: '1px solid #efece5', color: 'inherit' }}>
            <b className="small">{p.startup_name}</b> → {p.challenge_title}<div className="xs muted">AI pre-score {p.ai_analysis?.overall_score}/10 · risk {p.risk_report?.overall}</div>
          </Link>))}
        {q.data && !q.data.filter((p) => !p.evaluated_by_me).length && <Empty>All caught up ✓</Empty>}
      </div>
      <div className="card"><h3>Pilot results to validate independently</h3>
        {toValidate.map((p) => <Link key={p.id} to={`/app/pilots/${p.id}`} style={{ display: 'block', padding: '8px 0', borderBottom: '1px solid #efece5', color: 'inherit' }}><b className="small">{p.challenge_title}</b><div className="xs muted">{p.startup_name} · {p.org_name} · measured {pct(p.achieved_pct)}</div></Link>)}
        {pl.data && !toValidate.length && <Empty>Nothing pending</Empty>}
      </div>
    </div>
  )
}

function AdminDash() {
  const lb = useFetch(() => get('/insights/leaderboard'))
  const au = useFetch(() => get('/admin/audit?limit=12'))
  return (
    <div className="grid g2">
      <div className="card"><h3>Trust leaderboard</h3>
        <table className="t"><tbody>{(lb.data || []).map((r, i) => <tr key={r.startup_id}><td className="num">{i + 1}</td><td><Link to={`/app/startups/${r.startup_id}`}>{r.name}</Link></td><td><Badge v={r.trust_level} /></td><td className="num">{r.trust_score}</td></tr>)}</tbody></table>
      </div>
      <div className="card"><h3>Recent activity</h3>
        <table className="t"><tbody>{(au.data || []).map((a) => <tr key={a.id}><td className="xs muted">{new Date(a.created_at).toLocaleString()}</td><td className="small">{a.user}</td><td><span className="chip">{a.action}</span> {a.entity} #{a.entity_id}</td></tr>)}</tbody></table>
      </div>
    </div>
  )
}
