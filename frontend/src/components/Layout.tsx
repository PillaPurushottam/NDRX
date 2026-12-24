import { useEffect, useState } from "react"
import { Link, useLocation } from "react-router-dom"
import { Activity, BarChart3, ChevronRight, KeyRound, LayoutDashboard, Menu, PhoneCall, Truck, X } from "lucide-react"
import { api, hasApiKey, saveApiKey } from "@/services/api"

const NAV = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/ndrs", label: "NDRs & Conversations", icon: Truck },
  { to: "/calls", label: "Voice Calls", icon: PhoneCall },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [keyOpen, setKeyOpen] = useState(false)
  const [apiKey, setApiKey] = useState("")
  const [authRequired, setAuthRequired] = useState<boolean | null>(null)
  const [connection, setConnection] = useState("Checking service")
  const [keyError, setKeyError] = useState("")
  const active = NAV.find((item) => item.to === location.pathname) ?? NAV[0]

  useEffect(() => {
    api.health().then((state: any) => {
      setAuthRequired(Boolean(state.auth_required))
      setConnection(state.status === "ok" ? "Service online" : "Service unavailable")
    }).catch(() => setConnection("Backend unavailable"))
  }, [])

  async function connect() {
    saveApiKey(apiKey)
    try {
      if (authRequired) await api.listNdrs({ limit: 1 })
      setKeyError(""); setKeyOpen(false); setConnection("Service online")
    } catch (error: any) {
      saveApiKey(""); setKeyError(error?.message || "Could not verify API key")
    }
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <Link to="/" className="brand" onClick={() => setSidebarOpen(false)}>
          <span className="brand-mark">NDR<span>X</span></span>
          <span className="brand-caption">DELIVERY OPERATIONS</span>
        </Link>
        <nav className="side-nav" aria-label="Main navigation">
          {NAV.map(({ to, label, icon: Icon }) => {
            const selected = to === "/" ? location.pathname === "/" : location.pathname.startsWith(to)
            return <Link key={to} to={to} onClick={() => setSidebarOpen(false)} aria-current={selected ? "page" : undefined} className={`nav-link ${selected ? "active" : ""}`}>
              <Icon size={18} strokeWidth={1.8} /> <span>{label}</span>
              {selected && <ChevronRight className="nav-chevron" size={15} />}
            </Link>
          })}
        </nav>
        <div className={`sidebar-bottom ${connection === "Service online" ? "is-online" : "is-offline"}`}><span className="online-dot" /> {connection}</div>
      </aside>
      {sidebarOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setSidebarOpen(false)} />}
      <div className="workspace">
        <header className="topbar">
          <button className="mobile-menu" aria-label="Open navigation" onClick={() => setSidebarOpen(!sidebarOpen)}>{sidebarOpen ? <X size={20} /> : <Menu size={20} />}</button>
          <div className="breadcrumbs"><span>Operations</span><ChevronRight size={14} /><strong>{active.label}</strong></div>
          <div className="topbar-right"><span className="sync-state"><Activity size={15} /> {authRequired && !hasApiKey() ? "API key needed" : connection}</span>{authRequired && <button className="icon-button" aria-label="Set API key" onClick={() => setKeyOpen(true)}><KeyRound size={16} /></button>}<span className="topbar-divider" /><button className="avatar" aria-label="Account">OP</button></div>
        </header>
        <main className="main-content">{children}</main>
      </div>
      {keyOpen && <div className="dialog-backdrop" role="presentation" onClick={() => setKeyOpen(false)}><section className="key-dialog" role="dialog" aria-modal="true" aria-labelledby="api-key-title" onClick={(event) => event.stopPropagation()}><h2 id="api-key-title">Connect to NDRX</h2><p>Enter your operations API key. It stays in this browser session.</p><label className="form-field"><span>API key</span><input autoFocus type="password" value={apiKey} onChange={(event) => setApiKey(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter") void connect() }} /></label>{keyError && <p className="form-error" role="alert">{keyError}</p>}<div className="dialog-actions"><button className="btn" onClick={() => setKeyOpen(false)}>Cancel</button><button className="btn btn-primary" onClick={() => void connect()}>Connect</button></div></section></div>}
    </div>
  )
}
