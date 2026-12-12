import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { post } from '../api'
import { useAuth, useToast } from '../auth'
import { Top } from '../components/Layout'
import { AiTag, Field, ListEditor, TagPicker } from '../components/ui'

const EXAMPLES = [
  'Our warehouses are taking too long to process incoming goods. Trucks wait 45 minutes at the dock. We want 25% faster processing in 60 days, budget 5-10 lakh.',
  'Citizens wait 12-15 days for income and caste certificates because documents are checked manually and many applications are sent back. Need 40% faster processing, budget 10-25 lakh.',
  'Patients in our OPD wait more than 90 minutes to see a doctor and complaints are rising. Reduce waiting time within 2 months.',
  'Our campus electricity bill keeps increasing and hostels waste energy at night. Cut consumption by 20% in 90 days.',
]

export default function ChallengeNew() {
  const { meta } = useAuth()
  const toast = useToast()
  const nav = useNavigate()
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [d, setD] = useState(null)
  const [extra, setExtra] = useState(null)

  const runCopilot = async () => {
    setBusy(true); setErr('')
    try {
      const r = await post('/ai/copilot', { problem })
      const { clarifying_questions, engine, ...rest } = r
      setD({ ...rest, raw_problem: problem, annual_process_cost: 0, deadline: '' })
      setExtra({ clarifying_questions, engine })
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  const save = async (status) => {
    setBusy(true); setErr('')
    try {
      const { metric_unit, ...body } = d
      const c = await post('/challenges', { ...body, status, target_value: Number(d.target_value), pilot_days: Number(d.pilot_days), budget_min: Number(d.budget_min), budget_max: Number(d.budget_max), annual_process_cost: Number(d.annual_process_cost || 0) })
      toast(status === 'open' ? 'Challenge published — AI is matching innovators' : 'Draft saved')
      nav(`/app/challenges/${c.id}`)
    } catch (x) { setErr(x.message); setBusy(false) }
  }
  const s = (k) => (e) => setD({ ...d, [k]: e.target.value })

  return (
    <>
      <Top crumbs="Innovation › Post a problem" title="Post a problem" />
      <div className="grid g-side">
        <div>
          <div className="card">
            <h3>1 · Describe the problem in your own words</h3>
            <p className="small muted">No need to write a tender. Describe what's going wrong, roughly how bad it is, and any budget or time limits. The Challenge Copilot turns it into a structured, measurable challenge.</p>
            <textarea rows={5} value={problem} onChange={(e) => setProblem(e.target.value)} placeholder="e.g. Our warehouses are taking too long to process incoming goods…" />
            <div className="row" style={{ marginTop: 10 }}>
              <button className="btn accent" disabled={busy || problem.trim().length < 15} onClick={runCopilot}>{busy && !d ? <span className="spin" /> : '✦'} Run Challenge Copilot</button>
              <span className="xs muted">or try an example:</span>
              {EXAMPLES.map((e, i) => <button key={i} className="btn sm" onClick={() => setProblem(e)}>Example {i + 1}</button>)}
            </div>
            {err && <div className="alert err" style={{ marginTop: 12 }}>{err}</div>}
          </div>
          {d && (
            <div className="card">
              <h3>2 · Review the structured challenge</h3>
              <Field label="Challenge title"><input value={d.title} onChange={s('title')} /></Field>
              <Field label="Description (shown to innovators)"><textarea rows={5} value={d.description} onChange={s('description')} /></Field>
              <div className="grid g3">
                <Field label="Sector"><select value={d.sector} onChange={s('sector')}>{meta.sectors.map((o) => <option key={o}>{o}</option>)}</select></Field>
                <Field label="Category"><input value={d.category} onChange={s('category')} /></Field>
                <Field label="Primary KPI"><input value={d.target_metric} onChange={s('target_metric')} /></Field>
              </div>
              <div className="grid g4">
                <Field label="Direction"><select value={d.metric_direction} onChange={s('metric_direction')}><option value="decrease">Decrease</option><option value="increase">Increase</option></select></Field>
                <Field label="Target improvement %"><input type="number" min="1" max="100" value={d.target_value} onChange={s('target_value')} /></Field>
                <Field label="Pilot days"><input type="number" min="7" max="365" value={d.pilot_days} onChange={s('pilot_days')} /></Field>
                <Field label="Deadline"><input type="date" value={d.deadline} onChange={s('deadline')} /></Field>
              </div>
              <div className="grid g3">
                <Field label="Budget min (₹ lakh)"><input type="number" min="0" value={d.budget_min} onChange={s('budget_min')} /></Field>
                <Field label="Budget max (₹ lakh)"><input type="number" min="0" value={d.budget_max} onChange={s('budget_max')} /></Field>
                <Field label="Annual cost of this process (₹ lakh)" hint="Optional — lets the Impact Calculator estimate savings & ROI"><input type="number" min="0" value={d.annual_process_cost} onChange={s('annual_process_cost')} /></Field>
              </div>
              <Field label="KPIs"><ListEditor value={d.kpis} onChange={(v) => setD({ ...d, kpis: v })} placeholder="Add KPI" /></Field>
              <Field label="Success criteria"><ListEditor value={d.success_criteria} onChange={(v) => setD({ ...d, success_criteria: v })} placeholder="Add criterion" /></Field>
              <Field label="Relevant technologies"><TagPicker options={meta.technologies} value={d.required_tech} onChange={(v) => setD({ ...d, required_tech: v })} /></Field>
              <div className="row">
                <button className="btn primary" disabled={busy} onClick={() => save('open')}>Publish challenge</button>
                <button className="btn" disabled={busy} onClick={() => save('draft')}>Save as draft</button>
              </div>
            </div>
          )}
        </div>
        <div>
          {extra ? (
            <div className="ai-box">
              <AiTag engine={extra.engine}>Challenge Copilot</AiTag>
              <div className="stack small">
                <div><b>Challenge:</b> {d.title}</div>
                <div><b>Target:</b> {d.metric_direction === 'decrease' ? 'Reduce' : 'Increase'} {d.target_metric?.toLowerCase()} by {d.target_value}%</div>
                <div><b>Pilot:</b> {d.pilot_days} days</div>
                <div><b>Budget:</b> ₹{d.budget_min}–{d.budget_max} lakh</div>
                <div><b>KPIs:</b> {d.kpis.join(', ')}</div>
              </div>
              <div className="hr" />
              <b className="small">Questions to sharpen your challenge</b>
              <ul className="clean qm small">{extra.clarifying_questions.map((q) => <li key={q}>{q}</li>)}</ul>
            </div>
          ) : (
            <div className="card small muted">
              <h3>How it works</h3>
              <ul className="clean dot"><li>Copilot structures your problem into a challenge</li><li>Solution Matcher ranks innovators instantly</li><li>Experts evaluate proposals with AI assistance</li><li>Run a controlled pilot and track KPIs</li><li>Verified impact → procurement package</li></ul>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
