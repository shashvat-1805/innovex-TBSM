import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import AuthShell from '../components/AuthShell'
import { Field } from '../components/ui'

const DEMO = [
  ['gov@innovex.in', 'Government', 'Maharashtra Innovation Cell'],
  ['logistics@innovex.in', 'Corporate', 'Konkan Logistics'],
  ['city@innovex.in', 'Smart City', 'Pune — active pilot'],
  ['hospital@innovex.in', 'Hospital', 'Sahyadri Care'],
  ['visionai@innovex.in', 'Innovator', 'VisionAI startup'],
  ['documind@innovex.in', 'Innovator', 'DocuMind MSME'],
  ['evaluator@innovex.in', 'Evaluator', 'Independent expert'],
  ['admin@innovex.in', 'Admin', 'Platform & audit'],
]

export default function Login() {
  const { login } = useAuth()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const submit = async (e, em = email, pw = password) => {
    e?.preventDefault()
    setBusy(true); setErr('')
    try { await login(em, pw); nav('/app') } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  return (
    <AuthShell title="Welcome back to the innovation operating system.">
      <div>
        <h1>Sign in</h1>
        <p className="muted" style={{ marginTop: -4, marginBottom: 22 }}>Continue to your INNOVEX workspace.</p>
        <form onSubmit={submit}>
          <Field label="Email"><input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
          <Field label="Password"><input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
          {err && <div className="alert err" style={{ marginBottom: 12 }}>{err}</div>}
          <button className="btn primary lg" style={{ width: '100%', justifyContent: 'center' }} disabled={busy}>{busy ? <span className="spin" /> : 'Sign in'}</button>
        </form>
        <div className="hr" />
        <div className="small muted" style={{ marginBottom: 8 }}>Explore with a demo account — one click, password <b className="mono">Demo@1234</b></div>
        <div className="demo-acc">
          {DEMO.map(([em, role, who]) => <button key={em} type="button" disabled={busy} onClick={() => submit(null, em, 'Demo@1234')}><b>{role}</b>{who}</button>)}
        </div>
        <p className="small" style={{ marginTop: 16, marginBottom: 0 }}>New here? <Link to="/register">Create an account</Link> · <Link to="/">Home</Link></p>
      </div>
    </AuthShell>
  )
}
