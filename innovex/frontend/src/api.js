const TOKEN_KEY = 'innovex_token'

export const getToken = () => {
  try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
}
export const setToken = (t) => {
  try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY) } catch { /* storage unavailable */ }
}

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status }
}

function detailMessage(d) {
  if (!d) return 'Request failed'
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map((e) => `${(e.loc || []).slice(-1)[0] || ''}: ${e.msg}`).join('; ')
  return JSON.stringify(d)
}

export async function api(path, { method = 'GET', body, text = false } = {}) {
  const headers = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const res = await fetch(`/api${path}`, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined })
  if (res.status === 401 && token) {
    setToken(null)
    window.dispatchEvent(new Event('innovex:logout'))
  }
  if (!res.ok) {
    let msg = res.statusText
    try { msg = detailMessage((await res.json()).detail) } catch { /* not json */ }
    throw new ApiError(res.status, msg)
  }
  return text ? res.text() : res.json()
}

export const get = (p) => api(p)
export const post = (p, body = {}) => api(p, { method: 'POST', body })
export const patch = (p, body) => api(p, { method: 'PATCH', body })
export const put = (p, body) => api(p, { method: 'PUT', body })

export const lakh = (v) => (v === null || v === undefined ? '—' : `₹${Number(v).toLocaleString('en-IN', { maximumFractionDigits: 1 })}L`)
export const pct = (v, d = 1) => (v === null || v === undefined ? '—' : `${Number(v).toFixed(d).replace(/\.0$/, '')}%`)
export const ROLE_LABEL = { org_admin: 'Organization', innovator: 'Innovator', evaluator: 'Evaluator', admin: 'Platform Admin' }
