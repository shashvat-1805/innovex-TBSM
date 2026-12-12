import { useEffect, useState } from 'react'
import CountUp from '../reactbits/CountUp'
import SpotlightCard from '../reactbits/SpotlightCard'

export function useFetch(fn, deps = []) {
  const [state, set] = useState({ data: null, error: null, loading: true })
  const load = () => {
    set((s) => ({ ...s, loading: true }))
    return fn().then((data) => set({ data, error: null, loading: false })).catch((error) => set({ data: null, error, loading: false }))
  }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load() }, deps)
  return { ...state, reload: load, setData: (data) => set((s) => ({ ...s, data })) }
}

export const Loading = ({ label = 'Loading…' }) => (
  <div aria-busy="true" aria-label={label} style={{ display: 'grid', gap: 12, padding: '8px 0' }}>
    <div className="skel" style={{ height: 22, width: '38%' }} />
    <div className="skel" style={{ height: 90 }} />
    <div className="skel" style={{ height: 14, width: '80%' }} />
    <div className="skel" style={{ height: 14, width: '64%' }} />
  </div>
)
export const ErrorBox = ({ error }) => error ? <div className="alert err">{error.message || String(error)}</div> : null
export const Empty = ({ children }) => <div className="empty">{children}</div>

const STATUS_COLOR = {
  open: 'green', evaluating: 'blue', piloting: 'saffron', closed: 'ink', draft: '',
  submitted: 'blue', shortlisted: 'violet', selected: 'green', rejected: 'red',
  active: 'saffron', completed: 'green', failed: 'red',
  'on-track': 'green', 'target-met': 'green', 'at-risk': 'amber', 'off-track': 'red', 'awaiting-data': '',
  low: 'green', medium: 'amber', high: 'red',
  scale: 'green', extend: 'blue', modify: 'amber', stop: 'red',
  Platinum: 'ink', Gold: 'saffron', Silver: 'blue', Emerging: '',
}
export const Badge = ({ v, children }) => <span className={`badge ${STATUS_COLOR[v] || ''}`}>{children || String(v || '').replace(/[-_]/g, ' ')}</span>

export const Stat = ({ k, v, s, num, suffix = '', icon }) => (
  <SpotlightCard theme="light" className="stat2" spotlightColor="rgba(245, 165, 36, 0.35)" intensity={0.12} spotlightSize={200}>
    <div className="k">{icon && <i>{icon}</i>}{k}</div>
    <div className="v">{typeof num === 'number' ? <CountUp to={num} decimals={Number.isInteger(num) ? 0 : 1} suffix={suffix} duration={1.4} /> : v}</div>
    {s && <div className="s">{s}</div>}
  </SpotlightCard>
)

export const Skeleton = ({ h = 16, w = '100%', style }) => <div className="skel" style={{ height: h, width: w, ...style }} />

export function Bar({ value, max = 100, tone = '' }) {
  const w = Math.max(0, Math.min(100, (value / (max || 1)) * 100))
  return <div className={`bar ${tone}`}><i style={{ width: `${w}%` }} /></div>
}

export function Ring({ value, size = 64 }) {
  const r = size / 2 - 5
  const c = 2 * Math.PI * r
  const color = value >= 80 ? 'var(--green)' : value >= 60 ? 'var(--saffron-d)' : 'var(--muted)'
  return (
    <svg className="match-ring" width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${value}% match`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#eeebe4" strokeWidth="6" />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth="6" strokeLinecap="round"
        strokeDasharray={`${(c * value) / 100} ${c}`} transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      <text x="50%" y="53%" textAnchor="middle" dominantBaseline="middle" fontFamily="Space Grotesk" fontWeight="700" fontSize={size / 4} fill="var(--ink)">{value}%</text>
    </svg>
  )
}

export function Tabs({ tabs, value, onChange }) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map((t) => (
        <button key={t.key} role="tab" aria-selected={value === t.key} className={value === t.key ? 'on' : ''} onClick={() => onChange(t.key)}>
          {t.label}{t.count !== undefined && <span className="count">{t.count}</span>}
        </button>
      ))}
    </div>
  )
}

export function Modal({ title, onClose, children }) {
  useEffect(() => {
    const k = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [onClose])
  return (
    <div className="modal-bg" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title}>
        <div className="row between"><h2 style={{ margin: 0 }}>{title}</h2><button className="btn ghost sm" onClick={onClose} aria-label="Close">✕</button></div>
        <div className="hr" />
        {children}
      </div>
    </div>
  )
}

export const Field = ({ label, children, hint }) => (
  <label className="f"><span>{label}</span>{children}{hint && <div className="xs muted" style={{ fontWeight: 400, marginTop: 4 }}>{hint}</div>}</label>
)

export const AiTag = ({ engine, children = 'AI assisted' }) => (
  <div className="row between" style={{ marginBottom: 8 }}>
    <span className="ai-tag"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4"><path d="M12 2l2.4 7.2L22 12l-7.6 2.8L12 22l-2.4-7.2L2 12l7.6-2.8z" /></svg>{children}</span>
    {engine && <span className="engine" title="Which engine produced this output">{engine}</span>}
  </div>
)

export function Pipeline({ stage }) {
  const steps = ['Discover', 'Evaluate', 'Pilot', 'Prove', 'Procure', 'Scale']
  return (
    <div className="pipeline">
      {steps.map((s, i) => <div key={s} className={`st ${i < stage ? 'done' : i === stage ? 'now' : ''}`}><b>{s}</b>{['Post & match', 'Experts + AI', 'Controlled trial', 'Verified impact', 'Decision package', 'Roll out'][i]}</div>)}
    </div>
  )
}

export function TagPicker({ options, value, onChange }) {
  const toggle = (o) => onChange(value.includes(o) ? value.filter((x) => x !== o) : [...value, o])
  return (
    <div>
      {options.map((o) => (
        <button type="button" key={o} className={`badge ${value.includes(o) ? 'ink' : ''}`} style={{ margin: '0 5px 5px 0', cursor: 'pointer', border: 0, textTransform: 'none' }} onClick={() => toggle(o)}>{o}</button>
      ))}
    </div>
  )
}

export function ListEditor({ value, onChange, placeholder }) {
  const [draft, setDraft] = useState('')
  const add = () => { if (draft.trim()) { onChange([...value, draft.trim()]); setDraft('') } }
  return (
    <div>
      {value.map((v, i) => (
        <div key={i} className="row" style={{ marginBottom: 4 }}>
          <span className="chip" style={{ flex: 1 }}>{v}</span>
          <button type="button" className="btn ghost sm" onClick={() => onChange(value.filter((_, j) => j !== i))} aria-label="Remove">✕</button>
        </div>
      ))}
      <div className="row"><input value={draft} placeholder={placeholder} onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add() } }} style={{ flex: 1 }} /><button type="button" className="btn sm" onClick={add}>Add</button></div>
    </div>
  )
}

export function Markdown({ text }) {
  const inline = (s) => s
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\*(.+?)\*/g, '<i>$1</i>')
  const lines = (text || '').split('\n')
  const out = []
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i]
    if (l.startsWith('|')) {
      const rows = []
      while (i < lines.length && lines[i].startsWith('|')) { rows.push(lines[i]); i++ }
      i--
      const cells = rows.filter((r) => !/^\|[-|\s]+\|$/.test(r)).map((r) => r.split('|').slice(1, -1).map((c) => c.trim()))
      out.push(`<table><thead><tr>${cells[0].map((c) => `<th>${inline(c)}</th>`).join('')}</tr></thead><tbody>${cells.slice(1).map((r) => `<tr>${r.map((c) => `<td>${inline(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>`)
    } else if (l.startsWith('- ')) {
      const items = []
      while (i < lines.length && lines[i].startsWith('- ')) { items.push(lines[i].slice(2)); i++ }
      i--
      out.push(`<ul>${items.map((x) => `<li>${inline(x)}</li>`).join('')}</ul>`)
    } else if (/^#{1,3} /.test(l)) {
      const n = l.indexOf(' ')
      out.push(`<h${n}>${inline(l.slice(n + 1))}</h${n}>`)
    } else if (l.trim()) out.push(`<p>${inline(l)}</p>`)
  }
  return <div className="md" dangerouslySetInnerHTML={{ __html: out.join('') }} />
}
