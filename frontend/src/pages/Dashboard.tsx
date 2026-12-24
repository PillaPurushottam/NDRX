import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { ArrowRight, RefreshCw } from "lucide-react"
import Layout from "@/components/Layout"
import { api } from "@/services/api"

const number = (v: unknown) => Number(v || 0).toLocaleString()
const statusClass = (value = "") => `status-pill ${value.toLowerCase().replaceAll(" ", "_")}`

export default function Dashboard() {
  const navigate = useNavigate()
  const [metrics, setMetrics] = useState<any>(null)
  const [list, setList] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  async function refresh() {
    setLoading(true); setError("")
    try {
      const [m, l] = await Promise.all([api.overviewMetrics(), api.listNdrs({ limit: 8 })])
      setMetrics(m); setList(l.conversations || [])
    } catch (e: any) { setError(e?.message || "Could not load operations data") }
    finally { setLoading(false) }
  }
  useEffect(() => {
    const timer = window.setTimeout(() => { void refresh() }, 0)
    return () => window.clearTimeout(timer)
  }, [])

  if (loading) return <Layout><div className="loading-state">Loading recovery overview…</div></Layout>
  if (error) return <Layout><div className="panel empty-state"><p>{error}</p><button className="btn" onClick={refresh}><RefreshCw size={15}/> Try again</button></div></Layout>

  const total = metrics?.total_ndrs ?? 0
  const rescued = metrics?.rescued ?? 0
  const pending = metrics?.pending ?? 0
  const escalated = metrics?.escalated ?? 0
  const rto = metrics?.rto_decisions ?? 0
  const distribution = [
    { label: "Rescued", value: rescued, color: "#16806B" },
    { label: "Pending", value: pending, color: "#C58A25" },
    { label: "Escalated", value: escalated, color: "#B74747" },
    { label: "RTO", value: rto, color: "#9AA8B0" },
  ]
  const max = Math.max(1, ...distribution.map((d) => d.value))

  return <Layout><div className="page-stack">
    <div className="page-heading">
      <div><h1>Recovery overview</h1><p>Delivery exceptions across all active brands · Today</p></div>
      <button className="btn btn-primary" onClick={() => navigate("/ndrs")}>View all NDRs <ArrowRight size={15}/></button>
    </div>

    <section className="metric-grid" aria-label="Recovery metrics">
      <div className="metric-card dark"><div className="metric-label">Rescue rate</div><div className="metric-value">{metrics?.rescue_percentage ?? 0}%</div><div className="metric-foot">Resolved delivery exceptions</div></div>
      <div className="metric-card"><div className="metric-label">Total NDRs</div><div className="metric-value">{number(total)}</div><div className="metric-foot">Across active shipments</div></div>
      <div className="metric-card"><div className="metric-label">Rescued shipments</div><div className="metric-value success">{number(rescued)}</div><div className="metric-foot">{metrics?.rescue_percentage ?? 0}% of all NDRs</div></div>
      <div className="metric-card"><div className="metric-label">Needs attention</div><div className="metric-value warning">{number(Number(pending) + Number(escalated))}</div><div className="metric-foot">{number(pending)} pending · {number(escalated)} escalated</div></div>
    </section>

    <section className="overview-grid">
      <div className="panel panel-pad">
        <div className="panel-head"><h2>Outcome distribution</h2><span className="panel-note">{number(total)} total</span></div>
        <div className="chart-bars">{distribution.map((item) => <div className="chart-column" key={item.label}>
          <strong>{number(item.value)}</strong><div className="chart-bar" style={{ height: `${Math.max(12, (item.value / max) * 120)}px`, backgroundColor: item.color }} /><span>{item.label}</span>
        </div>)}</div>
        <div className="insight">Largest open queue: <strong>{number(pending)} pending cases</strong> awaiting customer response</div>
      </div>
      <div className="panel panel-pad">
        <div className="panel-head"><h2>Operational pulse</h2><span className="panel-note">Live</span></div>
        <div className="pulse-row"><span>Contacted customers</span><strong>{number(metrics?.contacted)}</strong></div>
        <div className="pulse-row"><span>RTO decisions</span><strong>{number(rto)}</strong></div>
        <div className="pulse-row"><span>Median resolution</span><strong>{number(metrics?.median_resolution_minutes)} min</strong></div>
        <div className="pulse-row"><span>Escalated conversations</span><strong>{number(escalated)}</strong></div>
      </div>
    </section>

    <section className="panel" aria-label="Recent conversations">
      <div className="panel-head" style={{ padding: "17px 19px 0", marginBottom: 12 }}><h2>Recent conversations</h2><button className="btn btn-quiet" onClick={() => navigate("/ndrs")}>Open NDR workspace <ArrowRight size={14}/></button></div>
      <div className="table-wrap"><table className="data-table"><thead><tr><th>AWB</th><th>BRAND</th><th>FAILURE REASON</th><th>LANGUAGE</th><th>STATUS</th><th>OUTCOME</th></tr></thead><tbody>
        {list.map((c) => <tr key={c.conversation_id} onClick={() => navigate(`/conversation/${c.conversation_id}`)} style={{ cursor: "pointer" }}>
          <td><span className="awb-link">{c.awb}</span></td><td>{c.brand || "—"}</td><td>{String(c.reason_code || "Unknown").replaceAll("_", " ").toLowerCase()}</td><td>{c.language || "—"}</td><td><span className={statusClass(c.status)}>{c.status || "Unknown"}</span></td><td>{c.outcome || "—"}</td>
        </tr>)}
        {!list.length && <tr><td colSpan={6} className="empty-state">No conversations to show yet.</td></tr>}
      </tbody></table></div>
    </section>
  </div></Layout>
}
