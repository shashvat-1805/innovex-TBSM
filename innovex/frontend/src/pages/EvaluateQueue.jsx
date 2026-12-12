import { useNavigate } from 'react-router-dom'
import { get, lakh, pct } from '../api'
import { Top } from '../components/Layout'
import { Badge, Empty, ErrorBox, Loading, useFetch } from '../components/ui'

export default function EvaluateQueue() {
  const q = useFetch(() => get('/proposals/queue'))
  const nav = useNavigate()
  return (
    <>
      <Top crumbs="Innovation" title="Evaluation queue" />
      {q.loading && <Loading />}<ErrorBox error={q.error} />
      {q.data && (q.data.length ? (
        <div className="card" style={{ padding: 0 }}>
          <table className="t"><thead><tr><th style={{ paddingLeft: 20 }}>Proposal</th><th>Challenge</th><th>Claim</th><th>Cost</th><th>AI score</th><th>Risk</th><th>Experts</th><th>You</th></tr></thead>
            <tbody>{q.data.map((p) => (
              <tr key={p.id} className="click" onClick={() => nav(`/app/proposals/${p.id}`)}>
                <td style={{ paddingLeft: 20 }}><b>{p.startup_name}</b> <Badge v={p.status} /></td>
                <td className="small">{p.challenge_title}</td><td className="num">{pct(p.claimed_improvement)}</td><td className="num">{lakh(p.cost)}</td>
                <td className="num">{p.ai_analysis?.overall_score}/10</td><td><Badge v={p.risk_report?.overall} /></td>
                <td className="num">{p.evaluation_avg ?? '—'} <span className="xs muted">({p.evaluation_count})</span></td>
                <td>{p.evaluated_by_me ? <Badge v="completed">done</Badge> : <Badge v="active">to do</Badge>}</td>
              </tr>))}</tbody></table>
        </div>) : <Empty>No proposals awaiting evaluation.</Empty>)}
    </>
  )
}
