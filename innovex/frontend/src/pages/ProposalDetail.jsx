import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { get, lakh, pct, post } from '../api'
import { useAuth, useToast } from '../auth'
import { Top } from '../components/Layout'
import { AiTag, Badge, Bar, ErrorBox, Field, Loading, Modal, useFetch } from '../components/ui'

const CRITERIA = ['innovation', 'feasibility', 'cost', 'security', 'scalability', 'team', 'impact']

export default function ProposalDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const toast = useToast()
  const nav = useNavigate()
  const p = useFetch(() => get(`/proposals/${id}`), [id])
  const ch = useFetch(() => (p.data ? get(`/challenges/${p.data.challenge_id}`) : Promise.resolve(null)), [p.data?.challenge_id])
  const [busy, setBusy] = useState(false)
  const [select, setSelect] = useState(false)
  if (p.loading && !p.data) return <Loading />
  if (p.error) return <ErrorBox error={p.error} />
  const x = p.data
  const a = x.ai_analysis || {}
  const r = x.risk_report || {}
  const canEval = ['evaluator', 'org_admin', 'admin'].includes(user.role) && (user.role !== 'org_admin' || ch.data?.can_manage)
  const canDecide = ch.data?.can_manage && user.role !== 'evaluator'
  const mine = x.evaluations?.find((e) => e.evaluator_id === user.id)
  const avgByCrit = Object.fromEntries(CRITERIA.map((k) => {
    const v = (x.evaluations || []).map((e) => e.scores[k]).filter((n) => n !== undefined)
    return [k, v.length ? v.reduce((s, n) => s + n, 0) / v.length : null]
  }))
  const reanalyze = async () => { setBusy(true); try { p.setData(await post(`/proposals/${id}/reanalyze`)); toast('Re-analyzed') } catch (e) { toast(e.message, 'err') } finally { setBusy(false) } }
  const decide = async (status, extra = {}) => {
    setBusy(true)
    try {
      const res = await post(`/proposals/${id}/decision`, { status, ...extra })
      toast(`Proposal ${status}`)
      if (res.pilot_id) nav(`/app/pilots/${res.pilot_id}`); else p.reload()
    } catch (e) { toast(e.message, 'err') } finally { setBusy(false) }
  }
  return (
    <>
      <Top crumbs={<><Link to={`/app/challenges/${x.challenge_id}`}>{x.challenge_title}</Link> › Proposal</>} title={`${x.startup_name} — proposal`}>
        <Badge v={x.status} />
        <button className="btn sm" disabled={busy} onClick={reanalyze}>✦ Re-run AI analysis</button>
        {canDecide && x.status !== 'selected' && <>
          {x.status !== 'shortlisted' && <button className="btn sm" disabled={busy} onClick={() => decide('shortlisted')}>Shortlist</button>}
          <button className="btn danger sm" disabled={busy || x.status === 'rejected'} onClick={() => decide('rejected')}>Reject</button>
          <button className="btn good sm" disabled={busy} onClick={() => setSelect(true)}>Select for pilot →</button>
        </>}
      </Top>
      <div className="grid g-side">
        <div>
          <div className="card">
            <h3>Proposal</h3>
            <p><b>{x.summary}</b></p>
            {x.approach && <p className="small" style={{ whiteSpace: 'pre-wrap' }}>{x.approach}</p>}
            <div className="grid g3" style={{ marginTop: 8 }}>
              <div><div className="xs muted">Claimed improvement</div><div className="score">{pct(x.claimed_improvement)}</div><div className="xs muted">target {pct(ch.data?.target_value)}</div></div>
              <div><div className="xs muted">Pilot cost</div><div className="score">{lakh(x.cost)}</div><div className="xs muted">budget ≤ {lakh(ch.data?.budget_max)}</div></div>
              <div><div className="xs muted">Timeline</div><div className="score">{x.timeline_days}d</div><div className="xs muted">pilot {ch.data?.pilot_days} days</div></div>
            </div>
            <div className="hr" />
            <table className="t small"><tbody>
              <tr><td className="muted" style={{ width: 170 }}>Integrations</td><td>{x.integrations || '—'}</td></tr>
              <tr><td className="muted">Evidence</td><td>{x.evidence || '—'}</td></tr>
              <tr><td className="muted">Data handling</td><td>{x.data_handling || '—'}</td></tr>
            </tbody></table>
          </div>
          <div className="card">
            <h3>Competitive evaluation <span className="xs muted" style={{ fontWeight: 400 }}>AI assists · humans decide</span></h3>
            <table className="t"><thead><tr><th>Criterion</th><th>AI suggested</th><th>Experts (avg)</th><th style={{ width: '35%' }} /></tr></thead>
              <tbody>{CRITERIA.map((k) => <tr key={k}><td style={{ textTransform: 'capitalize' }}>{k}</td><td className="num">{a.suggested_scores?.[k] ?? '—'}</td><td className="num"><b>{avgByCrit[k]?.toFixed(1) ?? '—'}</b></td><td><Bar value={avgByCrit[k] ?? a.suggested_scores?.[k] ?? 0} max={10} tone={avgByCrit[k] !== null ? 'green' : 'saffron'} /></td></tr>)}</tbody></table>
            {(x.evaluations || []).length > 0 && <><div className="hr" />{x.evaluations.map((e) => <div key={e.id} className="small" style={{ marginBottom: 8 }}><b>{e.evaluator}</b> · avg <span className="num">{e.average}</span> · recommends <Badge v={e.recommendation === 'select' ? 'selected' : e.recommendation === 'reject' ? 'rejected' : 'shortlisted'}>{e.recommendation}</Badge>{e.comments && <div className="muted">“{e.comments}”</div>}</div>)}</>}
            {canEval && <EvalForm pid={x.id} suggested={a.suggested_scores} mine={mine} onSaved={(d) => { p.setData(d); toast('Evaluation saved') }} />}
          </div>
        </div>
        <div>
          <div className="ai-box">
            <AiTag engine={a.engine}>Proposal Analyzer</AiTag>
            <div className="row between"><span className="small">AI pre-score</span><span className="score">{a.overall_score}/10</span></div>
            <p className="small" style={{ marginTop: 8 }}>{a.summary}</p>
            {a.strengths?.length > 0 && <><b className="small">Strengths</b><ul className="clean plus small">{a.strengths.map((s) => <li key={s}>{s}</li>)}</ul></>}
            {a.weaknesses?.length > 0 && <><b className="small">Weaknesses</b><ul className="clean minus small">{a.weaknesses.map((s) => <li key={s}>{s}</li>)}</ul></>}
            {a.missing_evidence?.length > 0 && <><b className="small">Missing evidence</b><ul className="clean qm small">{a.missing_evidence.map((s) => <li key={s}>{s}</li>)}</ul></>}
          </div>
          <div className="ai-box" style={{ marginTop: 14 }}>
            <AiTag engine={r.engine}>Risk Copilot</AiTag>
            <div className="row between"><span className="small">Overall risk</span><span className="row"><Badge v={r.overall} /><span className="num small">{r.score}/100</span></span></div>
            <div className="stack" style={{ marginTop: 10 }}>
              {(r.risks || []).map((k, i) => <div key={i} className="small" style={{ borderLeft: `3px solid var(--${k.level === 'high' ? 'red' : k.level === 'medium' ? 'amber' : 'green'})`, paddingLeft: 10 }}>
                <b>{k.category}</b> <Badge v={k.level} /><div>{k.finding}</div><div className="muted xs">Mitigation: {k.mitigation}</div></div>)}
              {!(r.risks || []).length && <div className="small muted">No significant risks detected.</div>}
            </div>
            <div className="hr" />
            <b className="small">AI Red-Team — questions to ask before investing</b>
            <ul className="clean qm small">{(r.red_team || []).map((q) => <li key={q}>{q}</li>)}</ul>
          </div>
        </div>
      </div>
      {select && <SelectModal ch={ch.data} onClose={() => setSelect(false)} onConfirm={(v) => { setSelect(false); decide('selected', v) }} />}
    </>
  )
}

function EvalForm({ pid, suggested, mine, onSaved }) {
  const [scores, setScores] = useState(mine?.scores || Object.fromEntries(CRITERIA.map((k) => [k, Math.round(suggested?.[k] ?? 5)])))
  const [comments, setComments] = useState(mine?.comments || '')
  const [rec, setRec] = useState(mine?.recommendation || 'shortlist')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const save = async () => {
    setBusy(true); setErr('')
    try { onSaved(await post(`/proposals/${pid}/evaluations`, { scores, comments, recommendation: rec })) } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  return (
    <>
      <div className="hr" />
      <h3>{mine ? 'Update your evaluation' : 'Your evaluation'}</h3>
      <div className="grid g4">{CRITERIA.map((k) => <Field key={k} label={k[0].toUpperCase() + k.slice(1)}><input type="number" min="0" max="10" step="0.5" value={scores[k]} onChange={(e) => setScores({ ...scores, [k]: Number(e.target.value) })} /></Field>)}
        <Field label="Recommendation"><select value={rec} onChange={(e) => setRec(e.target.value)}><option value="select">Select</option><option value="shortlist">Shortlist</option><option value="reject">Reject</option></select></Field></div>
      <Field label="Comments"><textarea rows={2} value={comments} onChange={(e) => setComments(e.target.value)} /></Field>
      {err && <div className="alert err" style={{ marginBottom: 8 }}>{err}</div>}
      <button className="btn primary" disabled={busy} onClick={save}>Save evaluation</button> <span className="xs muted">Pre-filled from AI suggestions — adjust with your own judgement.</span>
    </>
  )
}

function SelectModal({ ch, onClose, onConfirm }) {
  const [baseline, setBaseline] = useState('')
  const [unit, setUnit] = useState('')
  return (
    <Modal title="Start a controlled pilot" onClose={onClose}>
      <p className="small">Selecting this proposal starts a <b>{ch?.pilot_days}-day pilot</b>. Record the current (baseline) value of the primary KPI — <b>{ch?.target_metric}</b> — so the platform can measure real-world impact against it.</p>
      <div className="grid g2">
        <Field label={`Baseline ${ch?.target_metric}`}><input type="number" min="0" step="any" value={baseline} onChange={(e) => setBaseline(e.target.value)} autoFocus /></Field>
        <Field label="Unit"><input value={unit} onChange={(e) => setUnit(e.target.value)} placeholder="e.g. minutes, days, %" /></Field>
      </div>
      <div className="row"><button className="btn good" disabled={!(Number(baseline) > 0)} onClick={() => onConfirm({ baseline: Number(baseline), metric_unit: unit })}>Confirm & start pilot</button><button className="btn" onClick={onClose}>Cancel</button></div>
    </Modal>
  )
}
