import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth'
import Layout from './components/Layout'
import { Loading } from './components/ui'

const Admin = lazy(() => import('./pages/Admin'))
const ChallengeDetail = lazy(() => import('./pages/ChallengeDetail'))
const ChallengeNew = lazy(() => import('./pages/ChallengeNew'))
const Challenges = lazy(() => import('./pages/Challenges'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const EvaluateQueue = lazy(() => import('./pages/EvaluateQueue'))
const Insights = lazy(() => import('./pages/Insights'))
const Landing = lazy(() => import('./pages/Landing'))
const Login = lazy(() => import('./pages/Login'))
const PilotDetail = lazy(() => import('./pages/PilotDetail'))
const Pilots = lazy(() => import('./pages/Pilots'))
const Profile = lazy(() => import('./pages/Profile'))
const ProposalDetail = lazy(() => import('./pages/ProposalDetail'))
const Register = lazy(() => import('./pages/Register'))
const StartupDetail = lazy(() => import('./pages/StartupDetail'))
const Startups = lazy(() => import('./pages/Startups'))

function Private({ children, roles }) {
  const { user, ready } = useAuth()
  if (!ready) return <Loading />
  if (!user) return <Navigate to="/login" replace />
  if (roles && !roles.includes(user.role) && user.role !== 'admin') return <Navigate to="/app" replace />
  return children
}

export default function App() {
  const { user } = useAuth()
  return (
    <Suspense fallback={<div style={{ minHeight: '100vh', background: 'var(--paper)' }} />}>
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={user ? <Navigate to="/app" /> : <Login />} />
      <Route path="/register" element={user ? <Navigate to="/app" /> : <Register />} />
      <Route path="/app" element={<Private><Layout /></Private>}>
        <Route index element={<Dashboard />} />
        <Route path="challenges" element={<Challenges />} />
        <Route path="challenges/new" element={<Private roles={['org_admin']}><ChallengeNew /></Private>} />
        <Route path="challenges/:id" element={<ChallengeDetail />} />
        <Route path="proposals/:id" element={<ProposalDetail />} />
        <Route path="evaluate" element={<Private roles={['evaluator', 'org_admin']}><EvaluateQueue /></Private>} />
        <Route path="startups" element={<Startups />} />
        <Route path="startups/:id" element={<StartupDetail />} />
        <Route path="pilots" element={<Pilots />} />
        <Route path="pilots/:id" element={<PilotDetail />} />
        <Route path="insights" element={<Insights />} />
        <Route path="profile" element={<Private roles={['innovator']}><Profile /></Private>} />
        <Route path="admin" element={<Private roles={['admin']}><Admin /></Private>} />
      </Route>
      <Route path="*" element={<Navigate to="/" />} />
    </Routes>
    </Suspense>
  )
}
