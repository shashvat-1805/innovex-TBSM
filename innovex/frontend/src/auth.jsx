import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { get, getToken, post, setToken } from './api'

const AuthCtx = createContext(null)
const ToastCtx = createContext(() => {})

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)
  const [ai, setAi] = useState(null)
  const [meta, setMeta] = useState({ sectors: [], technologies: [], readiness: [], org_types: [], startup_kinds: [] })
  const [toast, setToast] = useState(null)

  const notify = useCallback((msg, kind = 'ok') => {
    setToast({ msg, kind })
    window.clearTimeout(window.__innovexToast)
    window.__innovexToast = window.setTimeout(() => setToast(null), 3200)
  }, [])

  useEffect(() => {
    get('/auth/meta').then(setMeta).catch(() => {})
    get('/ai/status').then(setAi).catch(() => {})
    if (getToken()) get('/auth/me').then(setUser).catch(() => setToken(null)).finally(() => setReady(true))
    else setReady(true)
    const out = () => setUser(null)
    window.addEventListener('innovex:logout', out)
    return () => window.removeEventListener('innovex:logout', out)
  }, [])

  const login = async (email, password) => {
    const r = await post('/auth/login', { email, password })
    setToken(r.token)
    setUser(r.user)
    return r.user
  }
  const register = async (data) => {
    const r = await post('/auth/register', data)
    setToken(r.token)
    setUser(r.user)
    return r.user
  }
  const logout = () => { setToken(null); setUser(null) }

  return (
    <AuthCtx.Provider value={{ user, ready, login, logout, register, ai, meta }}>
      <ToastCtx.Provider value={notify}>
        {children}
        {toast && <div className={`toast ${toast.kind === 'err' ? 'err' : ''}`} role="status">{toast.msg}</div>}
      </ToastCtx.Provider>
    </AuthCtx.Provider>
  )
}

export const useAuth = () => useContext(AuthCtx)
export const useToast = () => useContext(ToastCtx)
