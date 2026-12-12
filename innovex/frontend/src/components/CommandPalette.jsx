import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { get } from '../api'
import { useAuth } from '../auth'

export default function CommandPalette({ open, onClose }) {
  const { user } = useAuth()
  const nav = useNavigate()
  const [q, setQ] = useState('')
  const [idx, setIdx] = useState(0)
  const [data, setData] = useState({ challenges: [], startups: [], pilots: [] })
  const inputRef = useRef(null)

  useEffect(() => {
    if (!open) return
    setQ(''); setIdx(0)
    setTimeout(() => inputRef.current?.focus(), 20)
    Promise.all([get('/challenges').catch(() => []), get('/startups').catch(() => []), get('/pilots').catch(() => [])])
      .then(([challenges, startups, pilots]) => setData({ challenges, startups, pilots }))
  }, [open])

  const items = useMemo(() => {
    const pages = [
      ['Dashboard', '/app'], ['Challenges', '/app/challenges'], ['Innovators', '/app/startups'], ['Pilots', '/app/pilots'], ['Insights & radar', '/app/insights'],
      ...(user?.role === 'org_admin' ? [['Post a problem (Challenge Copilot)', '/app/challenges/new']] : []),
      ...(['evaluator', 'org_admin'].includes(user?.role) ? [['Evaluation queue', '/app/evaluate']] : []),
      ...(user?.role === 'innovator' ? [['My profile & passport', '/app/profile']] : []),
      ...(user?.role === 'admin' ? [['Admin & audit', '/app/admin']] : []),
    ].map(([label, to]) => ({ group: 'Go to', label, to, hint: '' }))
    const ql = q.toLowerCase().trim()
    const m = (s) => !ql || s.toLowerCase().includes(ql)
    const res = [
      ...pages.filter((p) => m(p.label)),
      ...data.challenges.filter((c) => m(`${c.title} ${c.org_name} ${c.sector}`)).slice(0, 6).map((c) => ({ group: 'Challenges', label: c.title, to: `/app/challenges/${c.id}`, hint: c.org_name })),
      ...data.startups.filter((s) => m(`${s.name} ${s.tagline} ${s.technologies.join(' ')}`)).slice(0, 5).map((s) => ({ group: 'Innovators', label: s.name, to: `/app/startups/${s.id}`, hint: s.tagline })),
      ...data.pilots.filter((p) => m(`${p.challenge_title} ${p.startup_name}`)).slice(0, 5).map((p) => ({ group: 'Pilots', label: `${p.challenge_title}`, to: `/app/pilots/${p.id}`, hint: p.startup_name })),
    ]
    return ql ? res : res.slice(0, 14)
  }, [q, data, user])

  useEffect(() => { setIdx(0) }, [q])
  if (!open) return null
  const go = (it) => { if (it) { nav(it.to); onClose() } }
  const onKey = (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setIdx((i) => Math.min(items.length - 1, i + 1)) }
    if (e.key === 'ArrowUp') { e.preventDefault(); setIdx((i) => Math.max(0, i - 1)) }
    if (e.key === 'Enter') go(items[idx])
    if (e.key === 'Escape') onClose()
  }
  let last = ''
  return (
    <div className="cmdk-bg" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="cmdk" role="dialog" aria-label="Search and jump">
        <input ref={inputRef} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={onKey} placeholder="Search challenges, innovators, pilots or jump to a page…" />
        <div className="list">
          {items.length === 0 && <div className="empty">No results for “{q}”</div>}
          {items.map((it, i) => {
            const head = it.group !== last ? <div className="grp">{it.group}</div> : null
            last = it.group
            return (
              <div key={it.group + it.to}>
                {head}
                <div className={`it ${i === idx ? 'on' : ''}`} onMouseEnter={() => setIdx(i)} onClick={() => go(it)}>
                  <span>{it.label}</span>{it.hint && <small>{it.hint.slice(0, 48)}</small>}
                </div>
              </div>
            )
          })}
        </div>
        <div className="foot"><span><span className="kbd">↑↓</span> navigate</span><span><span className="kbd">↵</span> open</span><span><span className="kbd">esc</span> close</span></div>
      </div>
    </div>
  )
}
