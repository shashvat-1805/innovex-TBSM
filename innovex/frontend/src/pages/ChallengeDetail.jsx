import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { get, lakh, patch, pct, post } from '../api'
import { useAuth, useToast } from '../auth'
import { FanChart } from '../components/charts'
import { Top } from '../components/Layout'
import { AiTag, Badge, Bar, Empty, ErrorBox, Field, Loading, Pipeline, Ring, Tabs, useFetch } from '../components/ui'

const STAGE = { draft: 0, open: 0, evaluating: 1, piloting: 2, closed: 4 }

export default function ChallengeDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const toast = useToast()
  const ch = useFetch(() => get(`/challenges/${id}`), [id])
  const [tab, setTab] = useState('overview')
  const [simFor, setSimFor] = useState(null)
  if (ch.loading && !ch.data) return <Loading />
  if (ch.error) return <ErrorBox error={ch.error} />
  const c = ch.data
  const canSeeProposals = c.can_manage || user.role === 'evaluator' || user.role === 'innovator'
  const tabs = [
    { key: 'overview', label: 'Overview' },
    { key: 'matches', label: '✦ AI matches' },
    canSeeProposals && { key: 'proposals', label: user.role === 'innovator' ? 'My proposal' : 'Proposals', count: user.role === 'innovator' ? undefined : c.proposal_count },
    { key: 'simulate', label: '✦ Pilot simulator' },
    { key: 'similar', label: 'Cross-org reuse' },
    user.role === 'innovator' && !c.my_proposal_id && ['open', 'evaluating'].includes(c.status) && { key: 'submit', label: 'Submit proposal' },
  ].filter(Boolean)
  const setStatus = async (status) => {
    try { await patch(`/challenges/${id}`, { status }); toast(`Status set to ${status}`); ch.reload() } catch (x) { toast(x.message, 'err') }
  }
  return (
    <>
      <Top crumbs={<><Link to="/app/challenges">Challenges</Link> › {c.org_name}</>} title={c.title}>
        <Badge v={c.status} />
        {c.can_manage && c.status === 'draft' && <button className="btn primary sm" onClick={() => setStatus('open')}>Publish</button>}
        {c.can_manage && ['open', 'evaluating'].includes(c.status) && <button className="btn sm" onClick={() => setStatus('closed')}>Close challenge</button>}
        {user.role === 'innovator' && c.my_proposal_id && <Link className="btn sm" to={`/app/proposals/${c.my_proposal_id}`}>View my proposal</Link>}
        {user.role === 'innovator' && !c.my_proposal_id && ['open', 'evaluating'].includes(c.status) && <button className="btn accent sm" onClick={() => setTab('submit')}>Submit proposal</button>}
      </Top>
      <Pipeline stage={STAGE[c.status] ?? 0} />
      <div style={{ height: 14 }} />
      <Tabs tabs={tabs} value={tab} onChange={setTab} />
      {tab === 'overview' && <Overview c={c} />}
      {tab === 'matches' && <Matches c={c} onSimulate={(sid) => { setSimFor({ startup_id: sid }); setTab('simulate') }} />}
      {tab === 'proposals' && <Proposals c={c} onSimulate={(pid) => { setSimFor({ proposal_id: pid }); setTab('simulate') }} />}
      {tab === 'simulate' && <Simulator c={c} initial={simFor} />}
      {tab === 'similar' && <Similar c={c} />}
      {tab === 'submit' && <SubmitProposal c={c} onDone={() => ch.reload()} />}
    </>
  )
}

function Overview({ c }) {
  return (
    <div className="grid g-side">
      <div className="card">
        <h3>The problem</h3>
        <p style={{ whiteSpace: 'pre-wrap' }}>{c.description}</p>
        {c.raw_problem && c.raw_problem !== c.description && <details className="small muted"><summary>Original problem statement</summary><p style={{ marginTop: 6 }}>{c.raw_problem}</p></details>}
        <div className="hr" />
        <div className="grid g2">
          <div><h3>KPIs</h3><ul className="clean dot small">{c.kpis.map((k) => <li key={k}>{k}</li>)}</ul></div>
          <div><h3>Success criteria</h3><ul className="clean plus small">{c.success_criteria.map((k) => <li key={k}>{k}</li>)}</ul></div>
        </div>
      </div>
      <div className="card">
        <h3>Challenge card</h3>
        <table className="t small"><tbody>
          <tr><td className="muted">Organization</td><td>{c.org_name}<div className="xs muted">{c.org_type}</div></td></tr>
          <tr><td className="muted">Sector</td><td>{c.sector}</td></tr>
          <tr><td className="muted">Category</td><td>{c.category}</td></tr>
          <tr><td className="muted">Target</td><td><b>{c.metric_direction === 'decrease' ? '↓' : '↑'} {pct(c.target_value)}</b> {c.target_metric}</td></tr>
          <tr><td className="muted">Pilot</td><td>{c.pilot_days} days</td></tr>
          <tr><td className="muted">Budget</td><td className="num">{lakh(c.budget_min)} – {lakh(c.budget_max)}</td></tr>
          {c.deadline && <tr><td className="muted">Deadline</td><td>{c.deadline}</td></tr>}
        </tbody></table>
        <div style={{ marginTop: 10 }}>{c.required_tech.map((t) => <span className="chip" key={t}>{t}</span>)}</div>
      </div>
    </div>
  )
}

function Matches({ c, onSimulate }) {
  const m = useFetch(() => get(`/challenges/${c.id}/matches`), [c.id])
  if (m.loading) return <Loading label="Matching innovators…" />
  if (m.error) return <ErrorBox error={m.error} />
  const labels = { text_similarity: 'Problem fit', technology_fit: 'Technology', sector_fit: 'Industry', budget_fit: 'Budget', readiness: 'Readiness', track_record: 'Track record' }
  return (
    <>
      <div className="ai-box" style={{ marginBottom: 14 }}>
        <AiTag engine={m.data.engine}>Solution Matcher</AiTag>
        <div className="small">{m.data.method} Weights: {Object.entries(m.data.weights).map(([k, v]) => `${labels[k]} ${v}%`).join(' · ')}</div>
      </div>
      {m.data.matches.map((x) => (
        <div className="card" key={x.startup_id}>
          <div className="row" style={{ alignItems: 'flex-start', gap: 18 }}>
            <Ring value={x.score} />
            <div style={{ flex: 1, minWidth: 240 }}>
              <div className="row"><Link to={`/app/startups/${x.startup_id}`}><h3 style={{ margin: 0 }}>{x.name}</h3></Link><Badge v={x.readiness} />{x.trust_level && <Badge v={x.trust_level}>{x.trust_level}</Badge>}</div>
              <div className="small muted">{x.tagline}</div>
              <div className="grid g2" style={{ marginTop: 10 }}>
                <div><b className="small">Why?</b><ul className="clean plus small">{x.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
                  {x.gaps.length > 0 && <><b className="small">Gaps</b><ul className="clean minus small">{x.gaps.map((r) => <li key={r}>{r}</li>)}</ul></>}</div>
                <div className="stack">{Object.entries(x.breakdown).map(([k, v]) => <div key={k}><div className="row between xs"><span>{labels[k]}</span><span className="num">{v}</span></div><Bar value={v} tone={v >= 70 ? 'green' : 'saffron'} /></div>)}</div>
              </div>
            </div>
            <button className="btn sm" onClick={() => onSimulate(x.startup_id)}>Simulate pilot</button>
          </div>
        </div>
      ))}
    </>
  )
}

function Proposals({ c, onSimulate }) {
  const p = useFetch(() => get(`/challenges/${c.id}/proposals`), [c.id])
  const nav = useNavigate()
  if (p.loading) return <Loading />
  if (p.error) return <ErrorBox error={p.error} />
  if (!p.data.length) return <Empty>No proposals yet.</Empty>
  const sorted = [...p.data].sort((a, b) => (b.evaluation_avg ?? b.ai_analysis?.overall_score ?? 0) - (a.evaluation_avg ?? a.ai_analysis?.overall_score ?? 0))
  return (
    <div className="card" style={{ padding: 0 }}>
      <table className="t">
        <thead><tr><th style={{ paddingLeft: 20 }}>Innovator</th><th>Claim</th><th>Cost</th><th>AI pre-score</th><th>Expert score</th><th>Risk</th><th>Status</th><th /></tr></thead>
        <tbody>{sorted.map((x) => (
          <tr key={x.id} className="click" onClick={() => nav(`/app/proposals/${x.id}`)}>
            <td style={{ paddingLeft: 20 }}><b>{x.startup_name}</b><div className="xs muted" style={{ maxWidth: 360 }}>{x.summary.slice(0, 120)}{x.summary.length > 120 ? '…' : ''}</div></td>
            <td className="num">{pct(x.claimed_improvement)}</td><td className="num">{lakh(x.cost)}</td>
            <td className="num">{x.ai_analysis?.overall_score ?? '—'}/10</td>
            <td className="num">{x.evaluation_avg ?? '—'}{x.evaluation_count ? <span className="xs muted"> ({x.evaluation_count})</span> : ''}</td>
            <td><Badge v={x.risk_report?.overall} /></td><td><Badge v={x.status} /></td>
            <td><button className="btn sm" onClick={(e) => { e.stopPropagation(); onSimulate(x.id) }}>Simulate</button></td>
          </tr>))}</tbody>
      </table>
    </div>
  )
}

function Simulator({ c, initial }) {
  const st = useFetch(() => get('/startups'))
  const props = useFetch(() => get(`/challenges/${c.id}/proposals`).catch(() => []), [c.id])
  const [sel, setSel] = useState(initial?.proposal_id ? `p${initial.proposal_id}` : initial?.startup_id ? `s${initial.startup_id}` : '')
  const [h, setH] = useState('30,60,90')
  const [res, setRes] = useState(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const run = async (value = sel) => {
    if (!value) return
    setBusy(true); setErr('')
    const body = value[0] === 'p' ? { proposal_id: Number(value.slice(1)) } : { startup_id: Number(value.slice(1)) }
    try { setRes(await post(`/challenges/${c.id}/simulate`, { ...body, horizons: h.split(',').map((x) => Number(x.trim())).filter(Boolean) })) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  return (
    <div className="grid g-side">
      <div className="card">
        <h3>Innovation digital twin</h3>
        <p className="small muted">Before spending money: what happens if we run this pilot for 30, 60 or 90 days? The simulator calibrates the vendor's claim with its maturity and verified history and runs a Monte-Carlo model.</p>
        <div className="row">
          <select value={sel} onChange={(e) => setSel(e.target.value)} style={{ flex: 2, minWidth: 220 }}>
            <option value="">Choose a proposal or innovator…</option>
            {(props.data || []).length > 0 && <optgroup label="Proposals">{props.data.map((p) => <option key={p.id} value={`p${p.id}`}>{p.startup_name} — claims {p.claimed_improvement}%</option>)}</optgroup>}
            <optgroup label="Any innovator">{(st.data || []).map((s) => <option key={s.id} value={`s${s.id}`}>{s.name}</option>)}</optgroup>
          </select>
          <input value={h} onChange={(e) => setH(e.target.value)} style={{ width: 120 }} aria-label="Horizons in days" title="Horizons (days), comma-separated" />
          <button className="btn accent" disabled={!sel || busy} onClick={() => run()}>{busy ? <span className="spin" /> : '✦'} Simulate</button>
        </div>
        {err && <div className="alert err" style={{ marginTop: 10 }}>{err}</div>}
        {res && <div style={{ marginTop: 16 }}><FanChart horizons={res.horizons} target={res.target_pct} />
          <table className="t small"><thead><tr><th>Duration</th><th>Pessimistic (P10)</th><th>Expected (P50)</th><th>Optimistic (P90)</th><th>P(meet target)</th><th>Est. cost</th></tr></thead>
            <tbody>{res.horizons.map((x) => <tr key={x.days} style={x.days === res.recommended_duration ? { background: 'var(--saffron-l)' } : {}}><td className="num">{x.days} days{x.days === res.recommended_duration ? ' ★' : ''}</td><td className="num">{pct(x.p10)}</td><td className="num"><b>{pct(x.p50)}</b></td><td className="num">{pct(x.p90)}</td><td className="num">{x.probability_meet_target}%</td><td className="num">{lakh(x.estimated_cost_lakh)}</td></tr>)}</tbody></table></div>}
      </div>
      {res && <div className="ai-box"><AiTag engine={res.engine}>Pilot Simulator</AiTag>
        <div className="small stack"><div><b>Recommended duration:</b> {res.recommended_duration} days</div><div><b>Claimed:</b> {pct(res.claimed_pct)} · <b>Calibration:</b> ×{res.calibration_factor}</div><p className="muted">{res.explanation}</p></div></div>}
    </div>
  )
}

function Similar({ c }) {
  const s = useFetch(() => get(`/challenges/${c.id}/similar`), [c.id])
  if (s.loading) return <Loading />
  if (s.error) return <ErrorBox error={s.error} />
  return (
    <div className="card">
      <div className="ai-box" style={{ marginBottom: 14 }}><AiTag>Cross-organization reuse</AiTag><div className="score">{s.data.message}</div>
        <div className="small muted">When one organization proves a solution, others with the same problem can adopt it faster using the verified evidence.</div></div>
      {s.data.similar.length ? <table className="t"><thead><tr><th>Challenge</th><th>Organization</th><th>Sector</th><th>Status</th><th>Similarity</th></tr></thead>
        <tbody>{s.data.similar.map((x) => <tr key={x.challenge_id}><td><Link to={`/app/challenges/${x.challenge_id}`}>{x.title}</Link></td><td className="small">{x.organization}</td><td className="small">{x.sector}</td><td><Badge v={x.status} /></td><td style={{ width: 140 }}><div className="row xs"><span className="num">{x.similarity}%</span></div><Bar value={x.similarity} /></td></tr>)}</tbody></table>
        : <Empty>No similar challenges yet.</Empty>}
    </div>
  )
}

function SubmitProposal({ c, onDone }) {
  const toast = useToast()
  const nav = useNavigate()
  const [f, setF] = useState({ summary: '', approach: '', claimed_improvement: c.target_value, cost: c.budget_max, timeline_days: c.pilot_days, integrations: '', evidence: '', data_handling: '' })
  const [pre, setPre] = useState(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const s = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const body = () => ({ ...f, challenge_id: c.id, claimed_improvement: Number(f.claimed_improvement), cost: Number(f.cost), timeline_days: Number(f.timeline_days) })
  const precheck = async () => { setBusy(true); setErr(''); try { setPre(await post('/proposals/precheck', body())) } catch (x) { setErr(x.message) } finally { setBusy(false) } }
  const submit = async () => {
    setBusy(true); setErr('')
    try { const p = await post('/proposals', body()); toast('Proposal submitted'); onDone(); nav(`/app/proposals/${p.id}`) } catch (x) { setErr(x.message); setBusy(false) }
  }
  return (
    <div className="grid g-side">
      <div className="card">
        <h3>Your proposal</h3>
        <Field label="Summary — what will you do?"><textarea rows={3} value={f.summary} onChange={s('summary')} /></Field>
        <Field label="Implementation approach" hint="Week-by-week plan, how the baseline will be measured, acceptance tests"><textarea rows={5} value={f.approach} onChange={s('approach')} /></Field>
        <div className="grid g3">
          <Field label={`Claimed improvement % (target ${c.target_value}%)`}><input type="number" min="0" max="100" value={f.claimed_improvement} onChange={s('claimed_improvement')} /></Field>
          <Field label={`Pilot cost ₹ lakh (budget ≤ ${c.budget_max})`}><input type="number" min="0" value={f.cost} onChange={s('cost')} /></Field>
          <Field label="Timeline (days)"><input type="number" min="1" value={f.timeline_days} onChange={s('timeline_days')} /></Field>
        </div>
        <Field label="Integrations required"><input value={f.integrations} onChange={s('integrations')} placeholder="e.g. WMS REST API, SMS gateway" /></Field>
        <Field label="Evidence from previous work"><textarea rows={3} value={f.evidence} onChange={s('evidence')} placeholder="Deployments, measured results, certifications" /></Field>
        <Field label="Data handling & security"><textarea rows={2} value={f.data_handling} onChange={s('data_handling')} placeholder="Hosting location, encryption, personal data" /></Field>
        {err && <div className="alert err" style={{ marginBottom: 10 }}>{err}</div>}
        <div className="row"><button className="btn accent" disabled={busy || f.summary.length < 10} onClick={precheck}>✦ AI pre-check</button><button className="btn primary" disabled={busy || f.summary.length < 10} onClick={submit}>Submit proposal</button></div>
      </div>
      <div>
        {pre ? <div className="ai-box">
          <AiTag engine={pre.analysis.engine}>Proposal pre-check</AiTag>
          <div className="row between"><span className="small">Predicted AI score</span><span className="score">{pre.analysis.overall_score}/10</span></div>
          <div className="row between" style={{ marginTop: 6 }}><span className="small">Risk level</span><Badge v={pre.risk.overall} /></div>
          {pre.analysis.missing_evidence.length > 0 && <><div className="hr" /><b className="small">Add this before submitting</b><ul className="clean qm small">{pre.analysis.missing_evidence.map((x) => <li key={x}>{x}</li>)}</ul></>}
          {pre.analysis.weaknesses.length > 0 && <><b className="small">Weak points</b><ul className="clean minus small">{pre.analysis.weaknesses.map((x) => <li key={x}>{x}</li>)}</ul></>}
          {pre.risk.risks.length > 0 && <><b className="small">Risks evaluators will see</b><ul className="clean minus small">{pre.risk.risks.map((r, i) => <li key={i}>{r.category}: {r.finding}</li>)}</ul></>}
        </div> : <div className="card small muted"><h3>Tip</h3>Run the AI pre-check to see what evaluators' AI assistant will flag — missing evidence, budget fit, risks — before you submit.</div>}
      </div>
    </div>
  )
}
