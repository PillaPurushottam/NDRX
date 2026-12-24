import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui"
import { Badge } from "@/components/ui"
import { Input } from "@/components/ui"
import Layout from "@/components/Layout"
import { api } from "@/services/api"

const OUTCOME_COLORS: Record<string, string> = {
  reattempt: "bg-success-100 text-success-700",
  address_update: "bg-success-100 text-success-700",
  prepaid: "bg-success-100 text-success-700",
  rto: "bg-danger-100 text-danger-700",
  opt_out: "bg-neutral-100 text-neutral-700",
}

const STATUS_CLASSES: Record<string, string> = {
  active: "bg-primary-100 text-primary-700",
  resolved: "bg-success-100 text-success-700",
  opted_out: "bg-neutral-100 text-neutral-700",
  closed: "bg-danger-100 text-danger-700",
}

const SENDER_CLASSES: Record<string, string> = {
  agent: "bg-primary-50 text-neutral-900 border border-primary-200",
  customer: "bg-white text-neutral-900 border border-neutral-200",
  operator: "bg-neutral-100 text-neutral-700 border border-neutral-200",
}

const SENDER_LABEL: Record<string, string> = {
  agent: "Agent",
  customer: "Customer",
  operator: "Operator",
}

export default function ConversationDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [detail, setDetail] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [manualText, setManualText] = useState("")
  const [operator, setOperator] = useState("ops-1")
  const [takeover, setTakeover] = useState(false)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!id) return
    api.getConversation(id)
      .then((value) => { setDetail(value); setError("") })
      .catch((e: any) => setError(e?.message || "Could not load conversation"))
      .finally(() => setLoading(false))
  }, [id])

  const conv = detail?.conversation
  const shipment = detail?.shipment

  async function takeOverConv() {
    await api.takeOver(id!, operator)
    setTakeover(true)
    api.getConversation(id!).then(setDetail)
  }

  async function sendManual() {
    if (!manualText.trim()) return
    await api.sendManualMessage(id!, operator, manualText)
    setManualText("")
    api.getConversation(id!).then(setDetail)
  }

  async function resolveConv(outcome: string) {
    await api.resolve(id!, operator, outcome)
    api.getConversation(id!).then(setDetail)
  }

  async function returnToAuto() {
    await api.returnToAutomation(id!, operator)
    setTakeover(false)
    api.getConversation(id!).then(setDetail)
  }

  if (loading)
    return (
      <Layout>
        <div className="text-neutral-500 text-center py-20">
          Loading conversation…
        </div>
      </Layout>
    )

  if (error || !detail) return <Layout><div className="panel empty-state" role="alert"><p>{error || "Conversation not found"}</p><Button variant="outline" onClick={() => navigate("/ndrs")}>Back to conversations</Button></div></Layout>

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <Button variant="outline" size="sm" onClick={() => navigate("/ndrs")}>
            ← Back to list
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-neutral-900">
              Conversation {id?.slice(0, 8)}…
            </h1>
            <p className="text-sm text-neutral-500">
              AWB: {shipment?.awb} • {shipment?.brand}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left: shipment info + controls */}
          <div className="lg:col-span-4 space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Shipment</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {shipment && (
                  <>
                    <div className="flex items-center justify-between py-2 border-b border-neutral-100">
                      <span className="text-xs text-neutral-500">AWB</span>
                      <span className="font-mono text-xs">{shipment.awb}</span>
                    </div>
                    <div className="flex items-center justify-between py-2 border-b border-neutral-100">
                      <span className="text-xs text-neutral-500">Brand</span>
                      <span className="text-xs">{shipment.brand}</span>
                    </div>
                    <div className="flex items-center justify-between py-2 border-b border-neutral-100">
                      <span className="text-xs text-neutral-500">Reason</span>
                      <span className="text-xs capitalize">
                        {shipment.reason_code?.replace(/_/g, " ")}
                      </span>
                    </div>
                    <div className="flex items-center justify-between py-2 border-b border-neutral-100">
                      <span className="text-xs text-neutral-500">Payment</span>
                      <span className="text-xs">{shipment.payment_mode}</span>
                    </div>
                    {shipment.cod_amount != null && (
                      <div className="flex items-center justify-between py-2">
                        <span className="text-xs text-neutral-500">COD amount</span>
                        <span className="text-xs">₹{shipment.cod_amount}</span>
                      </div>
                    )}
                  </>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Conversation state</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {conv && (
                  <>
                    <div className="flex items-center justify-between py-2 border-b border-neutral-100">
                      <span className="text-xs text-neutral-500">Status</span>
                      <Badge
                        variant="default"
                        className={
                          STATUS_CLASSES[conv.status] ||
                          "bg-neutral-100 text-neutral-800"
                        }
                      >
                        {conv.status}
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between py-2 border-b border-neutral-100">
                      <span className="text-xs text-neutral-500">Outcome</span>
                      {conv.outcome ? (
                        <Badge
                          variant="default"
                          className={OUTCOME_COLORS[conv.outcome] as any}
                        >
                          {conv.outcome}
                        </Badge>
                      ) : (
                        <span className="text-xs text-neutral-400">—</span>
                      )}
                    </div>
                    <div className="flex items-center justify-between py-2 border-b border-neutral-100">
                      <span className="text-xs text-neutral-500">Stage</span>
                      <span className="text-xs capitalize">
                        {conv.workflow_stage?.replace(/_/g, " ")}
                      </span>
                    </div>
                    <div className="flex items-center justify-between py-2 border-b border-neutral-100">
                      <span className="text-xs text-neutral-500">Language</span>
                      <span className="text-xs uppercase">{conv.language}</span>
                    </div>
                    <div className="flex items-center justify-between py-2">
                      <span className="text-xs text-neutral-500">TMS write</span>
                      <span className="text-xs">{conv.tms_write_status}</span>
                    </div>
                  </>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Operator controls</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <Label>Operator</Label>
                <Input
                  value={operator}
                  onChange={(e) => setOperator(e.target.value)}
                />
                {!takeover ? (
                  <Button
                    onClick={takeOverConv}
                    disabled={conv?.human_takeover}
                    className="w-full"
                  >
                    Take over conversation
                  </Button>
                ) : (
                  <>
                    <Button variant="outline" onClick={returnToAuto} className="w-full">
                      Return to automation
                    </Button>
                    <div className="grid grid-cols-2 gap-2">
                      <Button
                        variant="danger"
                        size="sm"
                        onClick={() => resolveConv("rto")}
                      >
                        Mark RTO
                      </Button>
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => resolveConv("resolved")}
                      >
                        Resolve
                      </Button>
                    </div>
                    <Label>Manual message</Label>
                    <Input
                      value={manualText}
                      onChange={(e) => setManualText(e.target.value)}
                      placeholder="Type a message…"
                    />
                    <Button onClick={sendManual} className="w-full">
                      Send message
                    </Button>
                  </>
                )}
                {conv?.human_takeover && (
                  <p className="text-xs text-neutral-500">
                    Taken over by {conv.taken_over_by}
                  </p>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Right: messages + timeline */}
          <div className="lg:col-span-8 space-y-6">
            <Card className="h-[520px] flex flex-col">
              <CardHeader>
                <CardTitle>Message history</CardTitle>
              </CardHeader>
              <CardContent className="flex-1 overflow-y-auto p-4 space-y-4">
                {detail?.messages?.map((m: any, i: number) => {
                  const sender = m.sender || "agent"
                  return (
                    <div
                      key={i}
                      className={`flex ${
                        sender === "agent" || sender === "operator"
                          ? "justify-start"
                          : "justify-end"
                      }`}
                    >
                      <div
                        className={`max-w-[85%] rounded-xl p-3 text-sm border ${
                          SENDER_CLASSES[sender]
                        }`}
                      >
                        <div className="text-[10px] font-bold mb-1 opacity-60 uppercase">
                          {SENDER_LABEL[sender]}
                        </div>
                        <div className="whitespace-pre-wrap">{m.message}</div>
                      </div>
                    </div>
                  )
                })}
                {detail?.messages?.length === 0 && (
                  <div className="text-neutral-400 text-sm italic">
                    No messages yet.
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Event timeline</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 max-h-[240px] overflow-y-auto">
                {detail?.timeline?.map((e: any, i: number) => (
                  <div
                    key={i}
                    className="flex gap-3 text-sm border-l-2 pl-3 py-2"
                    style={{
                      borderLeftColor:
                        e.write_status === "success"
                          ? "#10b981"
                          : e.write_status === "failed"
                          ? "#ef4444"
                          : "#94a3b8",
                    }}
                  >
                    <div className="w-8 text-neutral-400">
                      {e.created_at?.slice(11, 16)}
                    </div>
                    <div className="flex-1">
                      <div className="font-semibold text-neutral-700">
                        {e.event_type.replace(/_/g, " ")}
                      </div>
                      <div className="text-neutral-500">{e.description}</div>
                      <div className="text-[10px] text-neutral-400 mt-0.5">
                        {e.write_status}
                      </div>
                    </div>
                  </div>
                ))}
                {detail?.timeline?.length === 0 && (
                  <div className="text-neutral-400 text-sm italic">
                    No timeline events.
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </Layout>
  )
}

function Label({ children }: { children: React.ReactNode }) {
  return (
    <div className="text-xs font-semibold text-neutral-500 uppercase tracking-wider mb-1 block">
      {children}
    </div>
  )
}
