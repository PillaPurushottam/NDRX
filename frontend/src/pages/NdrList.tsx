import { useCallback, useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { ArrowLeft, ArrowUpRight, Search, SlidersHorizontal } from "lucide-react"
import Layout from "@/components/Layout"
import { api } from "@/services/api"

const REASONS = ["CUSTOMER_NOT_REACHABLE", "ADDRESS_ISSUE", "FUTURE_DELIVERY_REQUESTED", "CUSTOMER_REFUSED", "COD_NOT_READY"]
const LANGUAGES = ["en", "hi", "hinglish", "ta"]
const STATUSES = ["active", "resolved", "opted_out", "closed"]
const statusClass = (value = "") => `status-pill ${value.toLowerCase().replaceAll(" ", "_")}`
const label = (value = "") => value.replaceAll("_", " ").toLowerCase().replace(/^./, (c) => c.toUpperCase())

export default function NdrList() {
  const navigate = useNavigate()
  const [list, setList] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [filters, setFilters] = useState({ status: "", reason: "", language: "", brand: "", search: "" })

  const fetchList = useCallback(async () => {
    setLoading(true); setError("")
    try {
      const res = await api.listNdrs({ ...filters, limit: 100 })
      setList(res.conversations || [])
    } catch (e: any) { setError(e?.message || "Could not load conversations") }
    finally { setLoading(false) }
  }, [filters])

  useEffect(() => {
    const timer = window.setTimeout(() => { void fetchList() }, 0)
    return () => window.clearTimeout(timer)
  }, [fetchList])

  const filtered = list.filter((c) => {
    const query = filters.search.trim().toLowerCase()
    return !query || [c.awb, c.brand, c.reason_code].some((v) => String(v || "").toLowerCase().includes(query))
  })
  const update = (key: keyof typeof filters, value: string) => setFilters((current) => ({ ...current, [key]: value }))

  return <Layout><div className="page-stack">
    <div className="page-heading">
      <div><h1>NDRs &amp; conversations</h1><p>Review delivery exceptions and their recovery conversations.</p></div>
      <button className="btn" onClick={() => navigate("/")}><ArrowLeft size={15}/> Overview</button>
    </div>

    <section className="panel panel-pad ndr-filters" aria-label="Conversation filters">
      <div className="filter-title"><SlidersHorizontal size={16}/><strong>Filter conversations</strong><span>{filtered.length} shown</span></div>
      <div className="toolbar toolbar-clean">
        <label className="search-field"><Search size={16}/><input aria-label="Search AWB, brand, or reason" value={filters.search} onChange={(e) => update("search", e.target.value)} placeholder="Search AWB, brand, or reason" /></label>
        <select aria-label="Filter by status" value={filters.status} onChange={(e) => update("status", e.target.value)}><option value="">All statuses</option>{STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</select>
        <select aria-label="Filter by reason" value={filters.reason} onChange={(e) => update("reason", e.target.value)}><option value="">All reasons</option>{REASONS.map((r) => <option key={r} value={r}>{label(r)}</option>)}</select>
        <select aria-label="Filter by language" value={filters.language} onChange={(e) => update("language", e.target.value)}><option value="">All languages</option>{LANGUAGES.map((l) => <option key={l} value={l}>{l === "hi" ? "Hindi" : l === "ta" ? "Tamil" : label(l)}</option>)}</select>
      </div>
    </section>

    <section className="panel ndr-table-panel" aria-label="NDR conversations">
      {error && <div className="inline-error" role="alert"><span>{error}</span><button className="btn" onClick={() => void fetchList()}>Try again</button></div>}
      <div className="table-wrap"><table className="data-table ndr-table"><thead><tr><th>AWB</th><th>Brand</th><th>Failure reason</th><th>Language</th><th>Status</th><th>Outcome</th><th>Created</th><th><span className="sr-only">Open</span></th></tr></thead>
        <tbody>
          {loading ? <tr><td colSpan={8} className="empty-state">Loading conversations…</td></tr> : filtered.length === 0 ? <tr><td colSpan={8} className="empty-state">{list.length ? "No conversations match these filters." : "No conversations to show yet."}</td></tr> : filtered.map((c) => <tr key={c.conversation_id} className="clickable-row" onClick={() => navigate(`/conversation/${c.conversation_id}`)}>
            <td><span className="awb-link">{c.awb || "—"}</span></td><td>{c.brand || "—"}</td><td>{label(c.reason_code || "Unknown")}</td><td><span className="language-code">{c.language || "—"}</span></td><td><span className={statusClass(c.status)}>{label(c.status || "Unknown")}</span></td><td>{label(c.outcome || "Pending")}</td><td>{c.created_at ? new Date(c.created_at).toLocaleString() : "—"}</td><td><span className="row-open" aria-label="Open conversation"><ArrowUpRight size={16}/></span></td>
          </tr>)}
        </tbody>
      </table></div>
    </section>
  </div></Layout>
}
