import { useCallback, useEffect, useMemo, useState } from "react"
import { Cell, Pie, PieChart, Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { MetricCard } from "@/components/MetricCard"
import Layout from "@/components/Layout"
import { api } from "@/services/api"

type ReasonStat = { total: number; rescued: number }
type MetricsData = { byReason: Record<string, ReasonStat>; byBrand: Record<string, ReasonStat>; total: number }
type ConversationRow = { reason_code?: string | null; brand?: string | null; outcome?: string | null }
type ChartRow = { name: string; total: number; rescued: number; notRescued: number; rate: number; notRescuedRate: number; color?: string }
type TooltipProps = { active?: boolean; payload?: Array<{ payload?: ChartRow | { name: string; value: number; count: number; percent: number; color: string } }>; label?: string }

const OUTCOME_COLORS = { rescued: "#8B69CF", notRescued: "#E88A4C" }
const REASON_COLORS = ["#3C83E6", "#54A878", "#8B69CF", "#E0AC3D", "#E46E62", "#4F9FA1", "#AA6CA8", "#6E7EBB"]
const RESCUED_ACTIONS = new Set(["reattempt", "address_update", "prepaid"])
const number = (value: number) => value.toLocaleString()
const percent = (value: number) => `${value.toFixed(1)}%`
const rate = (rescued: number, total: number) => total ? rescued / total * 100 : 0
const titleCase = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase())

function ReasonTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.[0]?.payload) return null
  const row = payload[0].payload as ChartRow
  return <div className="analytics-tooltip"><strong>{row.name}</strong><span>{percent(row.rate)} rescued</span><small>{number(row.rescued)} of {number(row.total)} conversations</small></div>
}

function BrandTooltip({ active, payload, label }: TooltipProps) {
  if (!active || !payload?.[0]?.payload) return null
  const row = payload[0].payload as ChartRow
  return <div className="analytics-tooltip"><strong>{label || row.name}</strong><span>{percent(row.rate)} rescued</span><small>{number(row.rescued)} rescued · {number(row.notRescued)} not rescued</small><small>{number(row.total)} conversations</small></div>
}

function OutcomeTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.[0]?.payload) return null
  const row = payload[0].payload as { name: string; value: number; count: number; percent: number; color: string }
  return <div className="analytics-tooltip"><strong><i style={{ background: row.color }} />{row.name}</strong><span>{number(row.count)} conversations · {percent(row.percent)}</span></div>
}

export default function Analytics() {
  const [metrics, setMetrics] = useState<MetricsData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  const load = useCallback(async () => {
    try {
      const conversations: ConversationRow[] = []
      let offset = 0
      while (true) {
        const response = await api.listNdrs({ limit: 500, offset })
        const page = (response?.conversations || []) as ConversationRow[]
        conversations.push(...page)
        if (page.length < 500) break
        offset += page.length
      }

      const byReason: Record<string, ReasonStat> = {}
      const byBrand: Record<string, ReasonStat> = {}
      const add = (map: Record<string, ReasonStat>, key: string, rescued: boolean) => {
        map[key] ??= { total: 0, rescued: 0 }
        map[key].total += 1
        if (rescued) map[key].rescued += 1
      }
      for (const conversation of conversations) {
        const rescued = RESCUED_ACTIONS.has(conversation.outcome || "")
        add(byReason, conversation.reason_code || "unknown", rescued)
        add(byBrand, conversation.brand || "unknown", rescued)
      }
      setMetrics({ byReason, byBrand, total: conversations.length })
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load analytics")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const timer = window.setTimeout(() => { void load() }, 0)
    return () => window.clearTimeout(timer)
  }, [load])

  const totalRescued = useMemo(() => Object.values(metrics?.byReason || {}).reduce((sum, item) => sum + item.rescued, 0), [metrics])
  const total = metrics?.total || 0
  const totalNotRescued = Math.max(0, total - totalRescued)
  const rescueRate = rate(totalRescued, total)

  const reasonRows = useMemo<ChartRow[]>(() => Object.entries(metrics?.byReason || {})
    .map(([key, stat]) => ({ name: titleCase(key), total: stat.total, rescued: stat.rescued, notRescued: stat.total - stat.rescued, rate: rate(stat.rescued, stat.total), notRescuedRate: stat.total ? (stat.total - stat.rescued) / stat.total * 100 : 0 }))
    .sort((a, b) => b.rate - a.rate || a.name.localeCompare(b.name))
    .map((row, index) => ({ ...row, color: REASON_COLORS[index % REASON_COLORS.length] })), [metrics])

  const brandRows = useMemo<ChartRow[]>(() => Object.entries(metrics?.byBrand || {})
    .map(([name, stat]) => ({ name, total: stat.total, rescued: stat.rescued, notRescued: stat.total - stat.rescued, rate: rate(stat.rescued, stat.total), notRescuedRate: stat.total ? (stat.total - stat.rescued) / stat.total * 100 : 0 }))
    .sort((a, b) => b.total - a.total || a.name.localeCompare(b.name)), [metrics])

  const brandChartRows = useMemo(() => brandRows.slice(0, 8).sort((a, b) => b.rate - a.rate || a.name.localeCompare(b.name)), [brandRows])
  const outcomeRows = [
    { name: "Rescued", value: totalRescued, count: totalRescued, percent: rate(totalRescued, total), color: OUTCOME_COLORS.rescued },
    { name: "Not rescued", value: totalNotRescued, count: totalNotRescued, percent: rate(totalNotRescued, total), color: OUTCOME_COLORS.notRescued },
  ]

  if (loading) return <Layout><div className="page-stack"><div className="page-heading"><div><h1>Recovery analytics</h1><p>Conversation outcomes across the operation.</p></div></div><div className="panel panel-pad"><div className="loading-state" aria-live="polite">Loading analytics…</div></div></div></Layout>

  if (error) return <Layout><div className="page-stack"><div className="page-heading"><div><h1>Recovery analytics</h1><p>Conversation outcomes across the operation.</p></div></div><div className="panel analytics-empty" role="alert"><p>{error}</p><button className="btn" onClick={() => { setError(""); setLoading(true); void load() }}>Try again</button></div></div></Layout>

  const reasonHeight = Math.max(250, reasonRows.length * 44 + 76)
  const brandHeight = Math.max(265, brandChartRows.length * 48 + 72)

  return <Layout>
    <div className="page-stack analytics-page">
      <div className="page-heading"><div><h1>Recovery analytics</h1><p>Conversation outcomes across the selected dataset.</p></div><span className="analytics-record-count">{number(total)} conversations</span></div>

      <section className="analytics-metrics" aria-label="Conversation metrics">
        <MetricCard title="Total conversations" value={number(total)} />
        <MetricCard title="Rescue rate" value={percent(rescueRate)} variant="success" />
        <MetricCard title="Rescued shipments" value={number(totalRescued)} />
        <MetricCard title="Not rescued" value={number(totalNotRescued)} />
      </section>

      <section className="analytics-charts" aria-label="Recovery charts">
        <article className="panel analytics-chart-card">
          <header className="analytics-chart-heading"><div><h2>Outcome distribution</h2><p>Share of conversations by outcome</p></div></header>
          {total === 0 ? <div className="analytics-chart-empty">No conversations are available for this view.</div> : <div className="outcome-layout">
            <div className="outcome-donut" role="img" aria-label={`Out of ${number(total)} conversations, ${number(totalRescued)} rescued (${percent(rate(totalRescued, total))}) and ${number(totalNotRescued)} not rescued (${percent(rate(totalNotRescued, total))}).`}>
              <ResponsiveContainer width="100%" height="100%"><PieChart>
                <Pie data={outcomeRows} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius="64%" outerRadius="88%" paddingAngle={1.5} stroke="#FFFFFF" strokeWidth={3} isAnimationActive animationDuration={750}>
                  {outcomeRows.map((item) => <Cell key={item.name} fill={item.color} />)}
                </Pie>
                <Tooltip content={<OutcomeTooltip />} cursor={false} />
              </PieChart></ResponsiveContainer>
              <div className="outcome-donut-center" aria-hidden="true"><strong>{number(total)}</strong><span>conversations</span></div>
            </div>
            <div className="outcome-legend" aria-label="Outcome details">
              {outcomeRows.map((item) => <div className="outcome-legend-item" key={item.name}>
                <div className="outcome-legend-top"><span className="outcome-swatch" style={{ backgroundColor: item.color }} /><strong>{item.name}</strong><b style={{ color: item.color }}>{percent(item.percent)}</b></div>
                <div className="outcome-legend-count">{number(item.count)} conversations</div>
              </div>)}
            </div>
          </div>}
        </article>

        <article className="panel analytics-chart-card">
          <header className="analytics-chart-heading"><div><h2>Recovery rate by NDR reason</h2><p>Sorted by rescued share, highest first</p></div></header>
          {reasonRows.length === 0 ? <div className="analytics-chart-empty">No reason data is available.</div> : <div className="reason-chart" style={{ height: reasonHeight }} role="img" aria-label="Recovery rate by NDR reason, sorted highest first">
            <ResponsiveContainer width="100%" height="100%"><BarChart data={reasonRows} layout="vertical" margin={{ top: 5, right: 44, bottom: 4, left: 0 }} barCategoryGap="30%">
              <CartesianGrid horizontal={false} stroke="#E8EDF0" strokeDasharray="3 5" />
              <XAxis type="number" domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} tickFormatter={(value) => `${value}%`} axisLine={false} tickLine={false} tick={{ fill: "#60717D", fontSize: 11 }} />
              <YAxis type="category" dataKey="name" width={158} tickLine={false} axisLine={false} tick={{ fill: "#344956", fontSize: 12 }} tickMargin={8} interval={0} />
              <Tooltip content={<ReasonTooltip />} cursor={{ fill: "#F5F7F8" }} />
              <Bar dataKey="rate" name="Rescue rate" radius={[0, 6, 6, 0]} maxBarSize={22} isAnimationActive animationDuration={700}>
                {reasonRows.map((row) => <Cell key={row.name} fill={row.color} />)}
                <LabelList dataKey="rate" position="right" formatter={(value) => percent(Number(value))} fill="#253B49" fontSize={11} fontWeight={650} />
              </Bar>
            </BarChart></ResponsiveContainer>
          </div>}
        </article>
      </section>

      <section className="panel analytics-brand-panel" aria-label="Recovery rate by brand">
        <header className="analytics-chart-heading brand-chart-heading"><div><h2>Recovery rate by brand</h2><p>Eight highest-volume brands, ordered by recovery rate</p></div>
          <div className="brand-legend"><span><i style={{ backgroundColor: OUTCOME_COLORS.rescued }} />Rescued</span><span><i style={{ backgroundColor: OUTCOME_COLORS.notRescued }} />Not rescued</span></div>
        </header>
        {brandChartRows.length === 0 ? <div className="analytics-chart-empty">No brand data is available.</div> : <div className="brand-chart" style={{ height: brandHeight }} role="img" aria-label="Rescued and not rescued percentages by brand">
          <ResponsiveContainer width="100%" height="100%"><BarChart data={brandChartRows} layout="vertical" margin={{ top: 4, right: 52, bottom: 4, left: 0 }} barGap={3} barCategoryGap="22%">
            <CartesianGrid horizontal={false} stroke="#E8EDF0" strokeDasharray="3 5" />
            <XAxis type="number" domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} tickFormatter={(value) => `${value}%`} axisLine={false} tickLine={false} tick={{ fill: "#60717D", fontSize: 11 }} />
            <YAxis type="category" dataKey="name" width={150} tickLine={false} axisLine={false} tick={{ fill: "#344956", fontSize: 12 }} tickMargin={8} interval={0} />
            <Tooltip content={<BrandTooltip />} cursor={{ fill: "#F5F7F8" }} />
            <Bar dataKey="rate" name="Rescued" fill={OUTCOME_COLORS.rescued} radius={[0, 5, 5, 0]} maxBarSize={12} isAnimationActive animationDuration={750}>
              <LabelList dataKey="rate" position="right" formatter={(value) => percent(Number(value))} fill="#7656C2" fontSize={10} fontWeight={650} />
            </Bar>
            <Bar dataKey="notRescuedRate" name="Not rescued" fill={OUTCOME_COLORS.notRescued} radius={[0, 5, 5, 0]} maxBarSize={12} isAnimationActive animationDuration={750}>
              <LabelList dataKey="notRescuedRate" position="right" formatter={(value) => percent(Number(value))} fill="#B96434" fontSize={10} fontWeight={650} />
            </Bar>
          </BarChart></ResponsiveContainer>
        </div>}

        <div className="table-wrap analytics-brand-table"><table className="data-table"><thead><tr><th>Brand</th><th className="number-cell">Conversations</th><th className="number-cell">Rescued</th><th className="number-cell">Not rescued</th><th className="number-cell">Recovery rate</th></tr></thead><tbody>
          {brandRows.slice(0, 12).map((row) => <tr key={row.name}><td className="brand-name-cell">{row.name}</td><td className="number-cell">{number(row.total)}</td><td className="number-cell">{number(row.rescued)}</td><td className="number-cell">{number(row.notRescued)}</td><td className="number-cell brand-rate-cell">{percent(row.rate)}</td></tr>)}
          {brandRows.length === 0 && <tr><td colSpan={5} className="empty-state">No brand data is available.</td></tr>}
        </tbody></table></div>
      </section>

      <p className="analytics-footnote">Metrics are calculated from conversation records. Rescued means the recorded outcome is reattempt, address update or prepaid.</p>
    </div>
  </Layout>
}
