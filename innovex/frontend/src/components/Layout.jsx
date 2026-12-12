import { AnimatePresence, motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { NavLink, useLocation, useNavigate, useOutlet } from 'react-router-dom'
import { ROLE_LABEL } from '../api'
import { useAuth } from '../auth'
import CommandPalette from './CommandPalette'

export const Logo = ({ size = 30 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
    <rect width="32" height="32" rx="7" fill="#13304d" />
    <path d="M9 23 L16 9 L23 23" stroke="#F5A524" strokeWidth="3.2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    <circle cx="16" cy="19" r="2.2" fill="#3ddc97" />
  </svg>
)

const I = {
  home: 'M3 11l9-8 9 8v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z',
  ch: 'M4 4h16v4H4zM4 10h16v4H4zM4 16h10v4H4z',
  new: 'M12 5v14M5 12h14',
  st: 'M12 2l3 7h7l-5.5 4 2 7L12 16l-6.5 4 2-7L2 9h7z',
  pi: 'M3 3v18h18M7 15l4-4 3 3 5-6',
  ins: 'M12 2a10 10 0 1 0 10 10M12 12l7-7M15 3h6v6',
  ev: 'M9 11l3 3 8-8M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h9',
  ad: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-2.7 1.1V21a2 2 0 1 1-4 0v-.1A1.6 1.6 0 0 0 7.4 19l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1A1.6 1.6 0 0 0 3.5 13H3a2 2 0 1 1 0-4h.1A1.6 1.6 0 0 0 5 7.4l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1A1.6 1.6 0 0 0 11 3.5V3a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 2.6 1.1',
  pr: 'M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z',
}
const Ico = ({ d }) => <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>

export default function Layout() {
  const { user, logout, ai } = useAuth()
  const nav = useNavigate()
  const loc = useLocation()
  const outlet = useOutlet()
  const [cmd, setCmd] = useState(false)
  const [menu, setMenu] = useState(false)
  const menuRef = useRef(null)
  useEffect(() => {
    const k = (e) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setCmd((v) => !v) } }
    const c = (e) => { if (menuRef.current && !menuRef.current.contains(e.target)) setMenu(false) }
    window.addEventListener('keydown', k); window.addEventListener('mousedown', c)
    return () => { window.removeEventListener('keydown', k); window.removeEventListener('mousedown', c) }
  }, [])
  useEffect(() => { setMenu(false); window.scrollTo({ top: 0 }) }, [loc.pathname])
  const initials = user.name.split(' (')[0].split(' ').filter(Boolean).slice(0, 2).map((w) => w[0]).join('').toUpperCase()
  const L = (to, label, icon) => <NavLink to={to} end={to === '/app'} className={({ isActive }) => `nav ${isActive ? 'active' : ''}`}><Ico d={I[icon]} />{label}</NavLink>
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand"><Logo /><div>INNOVEX<small>Discover · Pilot · Prove · Scale</small></div></div>
        {L('/app', 'Dashboard', 'home')}
        <div className="nav-sec">Innovation</div>
        {L('/app/challenges', 'Challenges', 'ch')}
        {user.role === 'org_admin' && L('/app/challenges/new', 'Post a problem', 'new')}
        {(user.role === 'evaluator' || user.role === 'org_admin') && L('/app/evaluate', 'Evaluation queue', 'ev')}
        {L('/app/startups', 'Innovators', 'st')}
        {L('/app/pilots', 'Pilots', 'pi')}
        <div className="nav-sec">Intelligence</div>
        {L('/app/insights', 'Insights & radar', 'ins')}
        {user.role === 'innovator' && L('/app/profile', 'My profile & passport', 'pr')}
        {user.role === 'admin' && L('/app/admin', 'Admin & audit', 'ad')}
        <div className="grow" />
        <div className="me">
          <b>{user.organization?.name || user.startup?.name || 'INNOVEX'}</b>
          <span>{ROLE_LABEL[user.role]} workspace</span>
        </div>
      </aside>
      <div className="main-col">
        <div className="appbar">
          <button className="search" onClick={() => setCmd(true)}><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7" /><path d="M21 21l-4.3-4.3" /></svg>Search or jump to…<kbd>Ctrl K</kbd></button>
          <div className="grow" />
          {ai && <span className={`ai-chip ${ai.llm_enabled ? 'llm' : ''}`} title={`Model: ${ai.model}`}><i />AI · {ai.llm_enabled ? ai.provider : 'local engine'}</span>}
          <div ref={menuRef} style={{ position: 'relative' }}>
            <button onClick={() => setMenu((v) => !v)} style={{ background: 'none', border: 0, cursor: 'pointer', padding: 0, display: 'flex', alignItems: 'center', gap: 10 }} aria-label="Account menu">
              <span className="avatar">{initials}</span>
              <span style={{ textAlign: 'left', lineHeight: 1.2 }} className="small"><b style={{ display: 'block', color: 'var(--ink)' }}>{user.name.split(' (')[0]}</b><span className="xs muted">{ROLE_LABEL[user.role]}</span></span>
            </button>
            {menu && <div className="menu">
              <div className="hd"><b>{user.name}</b><div className="xs muted">{user.email}</div></div>
              {user.role === 'innovator' && <button onClick={() => nav('/app/profile')}>My profile & passport</button>}
              <button onClick={() => nav('/')}>Public website</button>
              <a href="/docs" target="_blank" rel="noreferrer">API documentation</a>
              <button onClick={() => { logout(); nav('/') }} style={{ color: 'var(--red)' }}>Sign out</button>
            </div>}
          </div>
        </div>
        <AnimatePresence mode="wait">
          <motion.main key={loc.pathname} className="main" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}>
            {outlet}
          </motion.main>
        </AnimatePresence>
      </div>
      <CommandPalette open={cmd} onClose={() => setCmd(false)} />
    </div>
  )
}

export const Top = ({ crumbs, title, children }) => (
  <div className="topbar">
    <div>{crumbs && <div className="crumbs">{crumbs}</div>}<h1 style={{ margin: 0 }}>{title}</h1></div>
    <div className="row">{children}</div>
  </div>
)
