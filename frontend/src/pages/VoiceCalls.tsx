import { useEffect, useState } from "react"
import { Activity, PhoneCall, ShieldCheck } from "lucide-react"
import Layout from "@/components/Layout"
import { api } from "@/services/api"

const statusClass = (value = "") => `status-pill ${value.toLowerCase().replaceAll(" ", "_")}`
const readable = (value = "") => value.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase())

export default function VoiceCalls() {
  const [calls, setCalls] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [callForm, setCallForm] = useState({ awb: "", phone: "", language: "en" })
  const [status, setStatus] = useState<any>(null)
  const [error, setError] = useState("")
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => { void fetchCalls(); void fetchStatus() }, [])
  async function fetchCalls() {
    setLoading(true); setError("")
    try { const res = await api.listCallLogs({ limit: 50 }); setCalls(res.calls || []) }
    catch (e: any) { setError(e?.message || "Could not load call history") }
    finally { setLoading(false) }
  }
  async function fetchStatus() {
    try { setStatus(await api.getCallServiceStatus()) }
    catch (e: any) { setError((current) => current || e?.message || "Could not load calling service status") }
  }
  async function initiateCall() {
    setSubmitting(true); setError("")
    try {
      await api.initiateOutboundCall(callForm)
      setCallForm({ awb: "", phone: "", language: "en" })
      await fetchCalls(); await fetchStatus()
    } catch (e: any) { setError(e?.message || "Mock call failed") }
    finally { setSubmitting(false) }
  }

  return <Layout><div className="page-stack">
    <div className="page-heading"><div><h1>Voice calls</h1><p>Review call history and run a simulated call for a test shipment.</p></div><span className="mock-label"><ShieldCheck size={15}/> Mock telephony only</span></div>
    {error && <div className="inline-error" role="alert"><span>{error}</span><button className="btn" onClick={() => { void fetchCalls(); void fetchStatus() }}>Try again</button></div>}

    <section className="call-status-grid" aria-label="Calling service status">
      <div className="metric-card"><div className="metric-label">Outbound calls</div><div className={`metric-value ${status?.outbound_calls_enabled ? "warning" : "success"}`}>{status ? (status.outbound_calls_enabled ? "Enabled" : "Disabled") : "—"}</div><div className="metric-foot">Live telephony stays off</div></div>
      <div className="metric-card"><div className="metric-label">Adapter</div><div className="metric-value compact-value">{status?.adapter || "Checking"}</div><div className="metric-foot">Simulation service</div></div>
      <div className="metric-card"><div className="metric-label">Service status</div><div className="metric-value compact-value">{status ? (status.adapter_available ? "Available" : "Unavailable") : "Checking"}</div><div className="metric-foot"><Activity size={12}/> {status?.calling_hours ? `Calling window ${status.calling_hours.start}:00–${status.calling_hours.end}:00` : "Status from backend"}</div></div>
    </section>

    <section className="panel panel-pad call-form-panel">
      <div className="panel-head"><div><h2>Run a mock call</h2><p className="panel-note">Use synthetic test details. No phone call will be placed.</p></div><span className="call-icon"><PhoneCall size={18}/></span></div>
      <div className="call-form-grid">
        <label className="form-field"><span>AWB</span><input value={callForm.awb} onChange={(e) => setCallForm({ ...callForm, awb: e.target.value })} placeholder="Test shipment ID" autoComplete="off" /></label>
        <label className="form-field"><span>Phone</span><input type="tel" value={callForm.phone} onChange={(e) => setCallForm({ ...callForm, phone: e.target.value })} placeholder="Synthetic test number" autoComplete="off" /></label>
        <label className="form-field"><span>Language</span><select value={callForm.language} onChange={(e) => setCallForm({ ...callForm, language: e.target.value })}><option value="en">English</option><option value="hi">Hindi</option><option value="ta">Tamil</option><option value="hinglish">Hinglish</option></select></label>
        <button className="btn btn-primary mock-submit" onClick={() => void initiateCall()} disabled={!callForm.awb.trim() || !callForm.phone.trim() || submitting}>{submitting ? "Starting…" : "Start mock call"}<PhoneCall size={15}/></button>
      </div>
    </section>

    <section className="panel" aria-label="Call history">
      <div className="panel-head call-history-head"><div><h2>Call history</h2><p className="panel-note">Latest simulated calls</p></div><span className="history-count">{calls.length} records</span></div>
      <div className="table-wrap"><table className="data-table"><thead><tr><th>AWB</th><th>Phone</th><th>Status</th><th>Duration</th><th>Outcome</th><th>Created</th></tr></thead><tbody>
        {loading ? <tr><td colSpan={6} className="empty-state">Loading call history…</td></tr> : calls.length === 0 ? <tr><td colSpan={6} className="empty-state">No mock calls recorded yet. Start a test call above.</td></tr> : calls.map((c) => <tr key={c.id}><td><span className="awb-link">{c.awb || "—"}</span></td><td>{c.phone_masked || "—"}</td><td><span className={statusClass(c.call_status)}>{readable(c.call_status || "Unknown")}</span></td><td>{c.duration_seconds != null ? `${c.duration_seconds}s` : "—"}</td><td>{readable(c.outcome || "—")}</td><td>{c.created_at ? new Date(c.created_at).toLocaleString() : "—"}</td></tr>)}
      </tbody></table></div>
    </section>
  </div></Layout>
}
