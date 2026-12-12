import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import AuthShell from '../components/AuthShell'
import { Field, TagPicker } from '../components/ui'

export default function Register() {
  const { register, meta } = useAuth()
  const nav = useNavigate()
  const [f, setF] = useState({ role: 'org_admin', name: '', email: '', password: '', organization_name: '', organization_type: 'Government', sector: 'Government', city: '',
    startup_name: '', startup_kind: 'Startup', tagline: '', description: '', technologies: [], sectors: [], readiness: 'mvp' })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const s = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setErr('')
    try { await register(f); nav('/app') } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  return (
    <AuthShell title="Bring your problem. Or bring your solution.">
      <form onSubmit={submit}>
        <h1>Create your account</h1>
        <p className="muted" style={{ marginTop: -4, marginBottom: 18 }}>Join as an organization, an innovator or an independent evaluator.</p>
        <div className="grid g3" style={{ marginBottom: 14 }}>
          {[['org_admin', 'Organization', 'We have a problem'], ['innovator', 'Innovator', 'We have a solution'], ['evaluator', 'Evaluator', 'Independent expert']].map(([v, t, d]) => (
            <button type="button" key={v} onClick={() => setF({ ...f, role: v })} className={`role-pick ${f.role === v ? 'on' : ''}`} style={{}}>
              <b>{t}</b><div className="xs muted">{d}</div>
            </button>
          ))}
        </div>
        <div className="grid g2">
          <Field label="Your name"><input required value={f.name} onChange={s('name')} /></Field>
          <Field label="Work email"><input type="email" required value={f.email} onChange={s('email')} /></Field>
        </div>
        <Field label="Password" hint="At least 8 characters with letters and numbers"><input type="password" required minLength={8} value={f.password} onChange={s('password')} /></Field>
        {f.role === 'org_admin' && <>
          <Field label="Organization name"><input required value={f.organization_name} onChange={s('organization_name')} /></Field>
          <div className="grid g3">
            <Field label="Type"><select value={f.organization_type} onChange={s('organization_type')}>{meta.org_types.map((o) => <option key={o}>{o}</option>)}</select></Field>
            <Field label="Sector"><select value={f.sector} onChange={s('sector')}>{meta.sectors.map((o) => <option key={o}>{o}</option>)}</select></Field>
            <Field label="City"><input value={f.city} onChange={s('city')} /></Field>
          </div>
        </>}
        {f.role === 'innovator' && <>
          <div className="grid g2">
            <Field label="Startup / company name"><input required value={f.startup_name} onChange={s('startup_name')} /></Field>
            <Field label="Type"><select value={f.startup_kind} onChange={s('startup_kind')}>{meta.startup_kinds.map((o) => <option key={o}>{o}</option>)}</select></Field>
          </div>
          <Field label="Tagline"><input value={f.tagline} onChange={s('tagline')} /></Field>
          <Field label="What does your solution do?" hint="Used by the AI Solution Matcher — be specific about the problems you solve and integrations you support."><textarea value={f.description} onChange={s('description')} /></Field>
          <Field label="Technologies"><TagPicker options={meta.technologies} value={f.technologies} onChange={(v) => setF({ ...f, technologies: v })} /></Field>
          <Field label="Sectors served"><TagPicker options={meta.sectors} value={f.sectors} onChange={(v) => setF({ ...f, sectors: v })} /></Field>
          <Field label="Readiness"><select value={f.readiness} onChange={s('readiness')}>{meta.readiness.map((o) => <option key={o}>{o}</option>)}</select></Field>
        </>}
        {err && <div className="alert err" style={{ marginBottom: 12 }}>{err}</div>}
        <button className="btn primary" style={{ width: '100%', justifyContent: 'center' }} disabled={busy}>{busy ? <span className="spin" /> : 'Create account'}</button>
        <p className="small" style={{ marginTop: 14, marginBottom: 0 }}>Already registered? <Link to="/login">Sign in</Link></p>
      </form>
    </AuthShell>
  )
}
