import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, get, lakh, pct, post } from '../api'
import { useAuth, useToast } from '../auth'
import { LineChart } from '../components/charts'
import { Top } from '../components/Layout'
import { AiTag, Badge, Bar, ErrorBox, Field, Loading, Markdown, Modal, Pipeline, useFetch } from '../components/ui'

export default function PilotDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const toast = useToast()
  const d = useFetch(() => get(`/pilots/${id}`), [id])
  const [pkg, setPkg] = useState(null)
  if (d.loading && !d.data) return <Loading />
  if (d.error) return <ErrorBox error={d.error} />
  const { pilot: p, analysis: a, impact: im, advice: adv, can_manage, can_validate } = d.data
  const update = (data) => d.setData({ ...d.data, ...data })
  const act = (fn, msg) => async (...args) => {
    try { const r = await fn(...args); update(r); if (msg) toast(msg); return true } catch (x) { toast(x.message, 'err'); return false }
  }
  const openPkg = async () => {
    try { setPkg(await api(`/pilots/${id}/procurement-package`, { text: true })) } catch (x) { toast(x.message, 'err') }
  }
  const stage = p.status === 'active' ? 2 : p.decision === 'scale' ? 5 : p.status === 'failed' ? 3 : 4
  const last = a.series[a.series.length - 1]
  return (
    <>
      <Top crumbs={<><Link to="/app/pilots">Pilots</Link> › <Link to={`/app/challenges/${p.challenge_id}`}>{p.challenge_title}</Link></>} title={`Pilot #${p.id} · ${p.startup_name}`}>
        <Badge v={p.status} />{p.decision && <Badge v={p.decision}>decision: {p.decision}</Badge>}
        <button className="btn accent sm" onClick={openPkg}>✦ Procurement package</button>
      </Top>
      <Pipeline stage={stage} />
      <div style={{ height: 16 }} />

      <div className="grid g-side">
        <div>
          <div className={`verified ${im.verified ? '' : 'pending'}`}>
            <div className="lab">{im.verified ? '● VERIFIED IMPACT' : '○ ' + im.verification_label}</div>
            <div className="big">{im.headline.length ? im.headline.join(' · ') : 'Awaiting measurements'}</div>
            <div className="line small">Promised {pct(p.promised_pct)} · Target {pct(p.target_pct)} · Measured {pct(im.achieved_pct)} ({im.vs_promise_pct >= 0 ? '+' : ''}{im.vs_promise_pct} pts vs promise) · Baseline {p.baseline} {p.metric_unit}</div>
          </div>

          <div className="card" style={{ marginTop: 16 }}>
            <div className="row between"><h3 style={{ margin: 0 }}>{p.metric_name} — improvement vs baseline</h3><span className="xs muted">{p.direction === 'decrease' ? 'lower is better' : 'higher is better'} · day {a.days_elapsed} of {p.duration_days}</span></div>
            <LineChart points={a.series.map((s) => ({ x: s.day, y: s.improvement }))} target={p.target_pct} promised={p.promised_pct} xMax={p.duration_days}
              projected={p.status === 'active' && last ? { x: p.duration_days, y: a.projected_improvement_pct } : null} />
            {can_manage && p.status === 'active' && <MeasureForm pid={p.id} nextDay={Math.min(p.duration_days, (last?.day ?? -7) + 7)} unit={p.metric_unit} onSave={act((b) => post(`/pilots/${p.id}/measurements`, b), 'Measurement recorded — AI re-analysed the pilot')} />}
            {a.series.length > 0 && <details style={{ marginTop: 10 }}><summary className="small">Measurement log ({p.measurements.length})</summary>
              <table className="t small"><thead><tr><th>Day</th><th>Value</th><th>Improvement</th><th>Cost spent</th><th>Note</th></tr></thead><tbody>
                {p.measurements.map((m, i) => <tr key={m.id}><td className="num">{m.day}</td><td className="num">{m.value} {p.metric_unit}</td><td className="num">{pct(a.series[i]?.improvement)}</td><td className="num">{lakh(m.cost_spent)}</td><td>{m.note}</td></tr>)}
              </tbody></table></details>}
          </div>

          <div className="card">
            <h3>Pilot log — milestones, incidents, feedback, evidence</h3>
            <Timeline events={p.events} />
            {(can_manage || user.role === 'innovator') && p.status === 'active' && <EventForm role={user.role} day={a.days_elapsed} onSave={act((b) => post(`/pilots/${p.id}/events`, b), 'Logged')} />}
          </div>

          <div className="card">
            <h3>Impact ledger <span className="xs muted" style={{ fontWeight: 400 }}>every claim linked to evidence</span></h3>
            <table className="t small"><thead><tr><th>Claim</th><th>Evidence</th><th>Status</th></tr></thead>
              <tbody>{im.impact_ledger.map((r) => <tr key={r.claim}><td>{r.claim}</td><td className="muted">{r.evidence}</td><td><Badge v={r.status === 'met' ? 'completed' : 'failed'}>{r.status}</Badge></td></tr>)}</tbody></table>
          </div>
        </div>

        <div>
          <div className="ai-box">
            <AiTag engine={a.engine}>Pilot Analyst</AiTag>
            <div className="row between"><Badge v={a.status} /><span className="xs muted">day {a.days_elapsed}/{p.duration_days}</span></div>
            <div className="grid g2" style={{ marginTop: 10 }}>
              <div><div className="xs muted">Current</div><div className="score">{pct(a.current_improvement_pct)}</div></div>
              <div><div className="xs muted">Projected at end</div><div className="score">{pct(a.projected_improvement_pct)}</div></div>
            </div>
            <div className="stack small" style={{ marginTop: 10 }}>
              <div><div className="row between xs"><span>Time elapsed</span><span className="num">{a.progress_pct}%</span></div><Bar value={a.progress_pct} /></div>
              <div><div className="row between xs"><span>Budget used ({lakh(a.budget_spent)} of {lakh(p.budget)})</span><span className="num">{a.budget_burn_pct}%</span></div><Bar value={a.budget_burn_pct} tone={a.budget_burn_pct > a.progress_pct + 20 ? '' : 'saffron'} /></div>
              <div className="row between"><span>Incidents (high/med/low)</span><span className="num">{a.incidents.high}/{a.incidents.medium}/{a.incidents.low}</span></div>
              <div className="row between"><span>User satisfaction</span><span className="num">{a.satisfaction_pct ?? '—'}{a.satisfaction_pct !== null ? '%' : ''} <span className="muted">({a.feedback_count})</span></span></div>
              <div className="row between"><span>Trend</span><span className="num">{a.trend_per_day >= 0 ? '+' : ''}{a.trend_per_day} pts/day</span></div>
            </div>
            {a.alerts.length > 0 && <div className="alert warn small" style={{ marginTop: 10 }}>{a.alerts.map((x) => <div key={x}>⚠ {x}</div>)}</div>}
          </div>

          <div className="ai-box" style={{ marginTop: 14 }}>
            <AiTag engine={im.engine}>Impact Calculator</AiTag>
            <table className="t small"><tbody>
              <tr><td>Measured improvement</td><td className="num"><b>{pct(im.achieved_pct)}</b></td></tr>
              <tr><td>Absolute change</td><td className="num">{im.absolute_change}</td></tr>
              <tr><td>Projected annual savings</td><td className="num"><b>{lakh(im.annual_savings_lakh)}</b></td></tr>
              <tr><td>Pilot cost</td><td className="num">{lakh(im.pilot_cost_lakh)}</td></tr>
              <tr><td>3-year ROI on scale-up</td><td className="num">{im.roi_pct !== null ? `${im.roi_pct}%` : '—'}</td></tr>
              <tr><td>Payback</td><td className="num">{im.payback_months ? `${im.payback_months} months` : '—'}</td></tr>
              {im.co2_avoided_t && <tr><td>CO₂ avoided (est.)</td><td className="num">{im.co2_avoided_t} t/yr</td></tr>}
            </tbody></table>
          </div>

          <div className="ai-box" style={{ marginTop: 14 }}>
            <AiTag engine={adv.engine}>Scale Advisor</AiTag>
            <div className={`decision ${adv.recommendation}`}>Recommended: {adv.recommendation.toUpperCase()}</div>
            <div className="xs muted">confidence {Math.round(adv.confidence * 100)}% · human approval required</div>
            <p className="small" style={{ marginTop: 8 }}>{adv.narrative}</p>
            {adv.cross_org_reuse && <div className="alert info small">↻ {adv.cross_org_reuse}</div>}
            {adv.plan && <details style={{ marginTop: 8 }} open={adv.recommendation === 'scale'}><summary className="small"><b>Auto-generated {adv.recommendation === 'scale' ? 'rollout' : ''} plan</b></summary>
              <div className="small stack" style={{ marginTop: 8 }}>
                {adv.plan.rollout_plan.map((r) => <div key={r.phase}><b>{r.phase}</b> <span className="muted">wk {r.weeks}</span><div>{r.scope}</div></div>)}
                <div><b>Estimated cost:</b> {lakh(adv.plan.estimated_cost_lakh)} · <b>Timeline:</b> {adv.plan.timeline_weeks} weeks · <b>Sites:</b> {adv.plan.sites}</div>
                <div><b>Infrastructure:</b> {adv.plan.infrastructure.join('; ')}</div>
                <div><b>Training:</b> {adv.plan.training.join('; ')}</div>
                <div><b>Risks:</b> {adv.plan.risks.join('; ')}</div>
              </div></details>}
            {can_manage && !['completed', 'failed'].includes(p.status) && <DecisionForm rec={adv.recommendation} onSave={act((b) => post(`/pilots/${p.id}/decision`, b), 'Decision recorded')} />}
            {p.decision && <div className="alert ok small" style={{ marginTop: 10 }}>Human decision: <b>{p.decision.toUpperCase()}</b>{p.decision_notes ? ` — ${p.decision_notes}` : ''}{p.failure_reason ? ` — ${p.failure_reason}` : ''}</div>}
          </div>

          <div className="card" style={{ marginTop: 14 }}>
            <h3>Independent validation</h3>
            {p.validated ? <div className="alert ok small">✓ Validated — {p.validation_notes || 'no notes'}</div> : <div className="small muted">Results have not yet been independently validated.</div>}
            {can_validate && <ValidateForm onSave={act((b) => post(`/pilots/${p.id}/validate`, b), 'Validation recorded')} />}
          </div>
        </div>
      </div>
      {pkg && <Modal title="Procurement decision package" onClose={() => setPkg(null)}>
        <div className="row no-print" style={{ marginBottom: 10 }}>
          <button className="btn sm" onClick={() => { const b = new Blob([pkg], { type: 'text/markdown' }); const u = URL.createObjectURL(b); const l = document.createElement('a'); l.href = u; l.download = `INNOVEX-procurement-pilot-${p.id}.md`; l.click(); URL.revokeObjectURL(u) }}>Download .md</button>
          <button className="btn sm" onClick={() => { const w = window.open('', '_blank'); if (!w) return; w.document.write(`<html><head><title>Procurement package — Pilot ${p.id}</title><style>body{font-family:system-ui;max-width:800px;margin:30px auto;line-height:1.5}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:4px 8px}</style></head><body>${document.getElementById('pkg').innerHTML}</body></html>`); w.document.close(); w.print() }}>Print / PDF</button>
        </div>
        <div id="pkg"><Markdown text={pkg} /></div>
      </Modal>}
    </>
  )
}

const KIND_ICON = { milestone: '◆', incident: '▲', feedback: '★', evidence: '▣' }
function Timeline({ events }) {
  if (!events.length) return <div className="small muted">Nothing logged yet.</div>
  return (
    <div className="stack" style={{ maxHeight: 320, overflow: 'auto' }}>
      {events.map((e) => (
        <div key={e.id} className="row small" style={{ alignItems: 'flex-start', gap: 12 }}>
          <span className="num xs muted" style={{ width: 44 }}>day {e.day}</span>
          <span style={{ color: e.kind === 'incident' ? 'var(--red)' : e.kind === 'feedback' ? 'var(--saffron-d)' : 'var(--ink-3)' }}>{KIND_ICON[e.kind]}</span>
          <div style={{ flex: 1 }}><b>{e.title}</b> <span className="xs muted">{e.kind}</span>{e.kind === 'incident' && <> <Badge v={e.severity} /></>}{e.rating && <span className="num"> · {'★'.repeat(e.rating)}{'☆'.repeat(5 - e.rating)}</span>}{e.detail && <div className="muted">{e.detail}</div>}</div>
        </div>))}
    </div>
  )
}

function MeasureForm({ nextDay, unit, onSave }) {
  const [f, setF] = useState({ day: nextDay, value: '', cost_spent: '', note: '' })
  const save = async () => { if (await onSave({ day: Number(f.day), value: Number(f.value), cost_spent: Number(f.cost_spent || 0), note: f.note })) setF({ day: Number(f.day) + 7, value: '', cost_spent: f.cost_spent, note: '' }) }
  return (
    <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--line)' }}>
      <b className="small">Record KPI measurement</b>
      <div className="row" style={{ marginTop: 6 }}>
        <input type="number" min="0" value={f.day} onChange={(e) => setF({ ...f, day: e.target.value })} style={{ width: 90 }} aria-label="Day" placeholder="Day" />
        <input type="number" step="any" value={f.value} onChange={(e) => setF({ ...f, value: e.target.value })} style={{ width: 150 }} aria-label="Value" placeholder={`Value (${unit || 'unit'})`} />
        <input type="number" step="any" min="0" value={f.cost_spent} onChange={(e) => setF({ ...f, cost_spent: e.target.value })} style={{ width: 170 }} aria-label="Cumulative cost" placeholder="Cumulative cost ₹L" />
        <input value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} style={{ flex: 1, minWidth: 120 }} placeholder="Note" />
        <button className="btn primary sm" disabled={f.value === ''} onClick={save}>Add</button>
      </div>
    </div>
  )
}

function EventForm({ role, day, onSave }) {
  const kinds = role === 'innovator' ? ['milestone', 'evidence'] : ['incident', 'feedback', 'milestone', 'evidence']
  const [f, setF] = useState({ kind: kinds[0], title: '', detail: '', severity: 'low', rating: 4, day })
  const save = async () => { if (await onSave({ ...f, day: Number(f.day), rating: f.kind === 'feedback' ? Number(f.rating) : null })) setF({ ...f, title: '', detail: '' }) }
  return (
    <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--line)' }}>
      <div className="row">
        <select value={f.kind} onChange={(e) => setF({ ...f, kind: e.target.value })} style={{ width: 130 }}>{kinds.map((k) => <option key={k}>{k}</option>)}</select>
        <input value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="Title" style={{ flex: 1, minWidth: 160 }} />
        {f.kind === 'incident' && <select value={f.severity} onChange={(e) => setF({ ...f, severity: e.target.value })} style={{ width: 110 }}><option>low</option><option>medium</option><option>high</option></select>}
        {f.kind === 'feedback' && <select value={f.rating} onChange={(e) => setF({ ...f, rating: e.target.value })} style={{ width: 90 }} aria-label="Rating">{[5, 4, 3, 2, 1].map((r) => <option key={r} value={r}>{r}★</option>)}</select>}
        <input type="number" value={f.day} onChange={(e) => setF({ ...f, day: e.target.value })} style={{ width: 80 }} aria-label="Day" />
        <button className="btn sm" disabled={f.title.length < 2} onClick={save}>Log</button>
      </div>
      <input value={f.detail} onChange={(e) => setF({ ...f, detail: e.target.value })} placeholder="Details (optional)" style={{ marginTop: 6 }} />
    </div>
  )
}

function DecisionForm({ rec, onSave }) {
  const [decision, setDecision] = useState(rec)
  const [notes, setNotes] = useState('')
  const [reason, setReason] = useState('')
  return (
    <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #f0dcb4' }}>
      <b className="small">Your decision (human approval)</b>
      <div className="row" style={{ marginTop: 6 }}>{['scale', 'extend', 'modify', 'stop'].map((k) => <button key={k} className={`btn sm ${decision === k ? 'primary' : ''}`} onClick={() => setDecision(k)}>{k}</button>)}</div>
      <Field label="Notes"><input value={notes} onChange={(e) => setNotes(e.target.value)} /></Field>
      {decision === 'stop' && <Field label="Why is it being stopped? (saved to the Failure Vault)"><textarea rows={2} value={reason} onChange={(e) => setReason(e.target.value)} /></Field>}
      <button className="btn good sm" disabled={decision === 'stop' && !reason.trim()} onClick={() => onSave({ decision, notes, failure_reason: reason })}>Approve: {decision.toUpperCase()}</button>
      {decision !== rec && <span className="xs muted"> (differs from AI recommendation)</span>}
    </div>
  )
}

function ValidateForm({ onSave }) {
  const [notes, setNotes] = useState('')
  return (
    <div style={{ marginTop: 10 }}>
      <Field label="Validation notes"><input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. Cross-checked against system logs" /></Field>
      <div className="row"><button className="btn good sm" onClick={() => onSave({ verified: true, notes })}>Validate results</button><button className="btn danger sm" onClick={() => onSave({ verified: false, notes })}>Reject evidence</button></div>
    </div>
  )
}
