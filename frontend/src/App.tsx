import { lazy, Suspense } from "react"
import {
  BrowserRouter,
  Routes,
  Route,
} from "react-router-dom"
const Dashboard = lazy(() => import("./pages/Dashboard"))
const NdrList = lazy(() => import("./pages/NdrList"))
const ConversationDetail = lazy(() => import("./pages/ConversationDetail"))
const Analytics = lazy(() => import("./pages/Analytics"))
const VoiceCalls = lazy(() => import("./pages/VoiceCalls"))

export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<div className="loading-state">Loading operations console…</div>}>
      <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/ndrs" element={<NdrList />} />
          <Route path="/conversation/:id" element={<ConversationDetail />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/calls" element={<VoiceCalls />} />
      </Routes>
      </Suspense>
    </BrowserRouter>
  )
}
