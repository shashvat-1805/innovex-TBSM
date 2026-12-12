import { useState } from 'react'
import { get, post, ROLE_LABEL } from '../api'
import { useToast } from '../auth'
import { Top } from '../components/Layout'
import { Badge, Loading, Tabs, useFetch } from '../components/ui'

export default function Admin() {
  const [tab, setTab] = useState('audit')
  const toast = useToast()
  const users = useFetch(() => get('/admin/users'))
  const audit = useFetch(() => get('/admin/audit?limit=300'))
  const [q, setQ] = useState('')
  const toggle = async (id) => { try { await post(`/admin/users/${id}/toggle`); users.reload(); toast('Updated') } catch (x) { toast(x.message, 'err') } }
  const rows = (audit.data || []).filter((a) => !q || JSON.stringify(a).toLowerCase().includes(q.toLowerCase()))
  return (
    <>
      <Top crumbs="Administration" title="Admin & audit trail" />
      <Tabs value={tab} onChange={setTab} tabs={[{ key: 'audit', label: 'Audit trail', count: audit.data?.length }, { key: 'users', label: 'Users', count: users.data?.length }]} />
      {tab === 'audit' && (audit.data ? <div className="card">
        <input placeholder="Filter…" value={q} onChange={(e) => setQ(e.target.value)} style={{ marginBottom: 10, maxWidth: 320 }} />
        <table className="t small"><thead><tr><th>Time</th><th>User</th><th>Action</th><th>Entity</th><th>Detail</th></tr></thead>
          <tbody>{rows.map((a) => <tr key={a.id}><td className="num xs">{new Date(a.created_at).toLocaleString()}</td><td>{a.user}<div className="xs muted">{ROLE_LABEL[a.role]}</div></td><td><span className="chip">{a.action}</span></td><td>{a.entity} #{a.entity_id}</td><td className="muted" style={{ maxWidth: 360, wordBreak: 'break-word' }}>{a.detail}</td></tr>)}</tbody></table>
      </div> : <Loading />)}
      {tab === 'users' && (users.data ? <div className="card">
        <table className="t"><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Linked to</th><th>Status</th><th /></tr></thead>
          <tbody>{users.data.map((u) => <tr key={u.id}><td>{u.name}</td><td className="small">{u.email}</td><td>{ROLE_LABEL[u.role]}</td><td className="small">{u.organization?.name || u.startup?.name || '—'}</td><td><Badge v={u.is_active ? 'completed' : 'failed'}>{u.is_active ? 'active' : 'disabled'}</Badge></td><td>{u.role !== 'admin' && <button className="btn sm" onClick={() => toggle(u.id)}>{u.is_active ? 'Disable' : 'Enable'}</button>}</td></tr>)}</tbody></table>
      </div> : <Loading />)}
    </>
  )
}
