import { useEffect, useState } from 'react'
import { get, put } from '../api'
import { useAuth, useToast } from '../auth'
import { Top } from '../components/Layout'
import { ErrorBox, Field, Loading, TagPicker, useFetch } from '../components/ui'
import { MiniPassport } from './Dashboard'
import { PassportHistory } from './StartupDetail'

export default function Profile() {
  const { meta } = useAuth()
  const toast = useToast()
  const me = useFetch(() => get('/startups/me'))
  const [f, setF] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { if (me.data) { const { passport, id, name, ...rest } = me.data; setF(rest) } }, [me.data])
  if (me.loading || !f) return me.error ? <ErrorBox error={me.error} /> : <Loading />
  const s = (k, num) => (e) => setF({ ...f, [k]: num ? Number(e.target.value) : e.target.value })
  const save = async () => {
    setBusy(true)
    try { await put('/startups/me', f); toast('Profile saved'); me.reload() } catch (x) { toast(x.message, 'err') } finally { setBusy(false) }
  }
  return (
    <>
      <Top crumbs="Profile" title={me.data.name} />
      <div className="grid g-side">
        <div className="card">
          <h3>Solution profile <span className="xs muted" style={{ fontWeight: 400 }}>used by the AI Solution Matcher</span></h3>
          <Field label="Tagline"><input value={f.tagline} onChange={s('tagline')} /></Field>
          <Field label="Description"><textarea rows={5} value={f.description} onChange={s('description')} /></Field>
          <div className="grid g3">
            <Field label="Type"><select value={f.kind} onChange={s('kind')}>{meta.startup_kinds.map((o) => <option key={o}>{o}</option>)}</select></Field>
            <Field label="Readiness"><select value={f.readiness} onChange={s('readiness')}>{meta.readiness.map((o) => <option key={o}>{o}</option>)}</select></Field>
            <Field label="City"><input value={f.city} onChange={s('city')} /></Field>
          </div>
          <div className="grid g4">
            <Field label="Deployments"><input type="number" min="0" value={f.deployments} onChange={s('deployments', 1)} /></Field>
            <Field label="Team size"><input type="number" min="1" value={f.team_size} onChange={s('team_size', 1)} /></Field>
            <Field label="Price from (₹L)"><input type="number" min="0" value={f.price_min} onChange={s('price_min', 1)} /></Field>
            <Field label="Price to (₹L)"><input type="number" min="0" value={f.price_max} onChange={s('price_max', 1)} /></Field>
          </div>
          <Field label="Technologies"><TagPicker options={meta.technologies} value={f.technologies} onChange={(v) => setF({ ...f, technologies: v })} /></Field>
          <Field label="Sectors"><TagPicker options={meta.sectors} value={f.sectors} onChange={(v) => setF({ ...f, sectors: v })} /></Field>
          <Field label="Website"><input value={f.website} onChange={s('website')} /></Field>
          <label className="check small" style={{ marginBottom: 12 }}><input type="checkbox" checked={f.security_certified} onChange={(e) => setF({ ...f, security_certified: e.target.checked })} />We hold a security certification (ISO 27001 / VAPT report)</label>
          <button className="btn primary" disabled={busy} onClick={save}>Save profile</button>
        </div>
        <div>
          <MiniPassport pp={me.data.passport} />
          <div className="card" style={{ marginTop: 16 }}><h3>Your pilots</h3><PassportHistory pp={me.data.passport} /></div>
        </div>
      </div>
    </>
  )
}
