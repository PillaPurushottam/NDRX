const API_BASE = (import.meta.env.VITE_API_BASE || "").replace(/\/$/, "");

export interface ConversationSummary {
  conversation_id: string;
  awb: string;
  brand: string;
  reason_code: string;
  language: string;
  status: string;
  outcome: string | null;
  workflow_stage: string;
  created_at: string;
  human_takeover: number;
  taken_over_by: string | null;
}

export interface ConversationDetail {
  conversation: any;
  messages: any[];
  shipment: any;
  timeline: any[];
}

export interface OverviewMetrics {
  total_ndrs: number;
  contacted: number;
  resolved: number;
  rescued: number;
  pending: number;
  escalated: number;
  rto_decisions: number;
  rescue_percentage: number;
  median_resolution_minutes: number;
}

async function request(path: string, opts: RequestInit = {}) {
  const apiKey = sessionStorage.getItem("ndr_api_key")
  const headers = new Headers(opts.headers)
  if (!headers.has("Content-Type") && !(opts.body instanceof FormData)) {
    headers.set("Content-Type", "application/json")
  }
  if (apiKey) headers.set("X-API-Key", apiKey)
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), 15000)
  let res: Response
  try {
    res = await fetch(`${API_BASE}${path}`, { ...opts, headers, signal: opts.signal ?? controller.signal })
  } finally {
    window.clearTimeout(timer)
  }
  if (!res.ok) {
    let message = `Request failed (${res.status})`
    try {
      const body = await res.json()
      message = body.detail || body.message || message
    } catch {}
    throw new Error(message)
  }
  if (res.status === 204) return null
  return res.json();
}

export const saveApiKey = (key: string) => {
  if (key.trim()) sessionStorage.setItem("ndr_api_key", key.trim())
  else sessionStorage.removeItem("ndr_api_key")
}
export const hasApiKey = () => Boolean(sessionStorage.getItem("ndr_api_key"))

export const api = {
  health: () => request("/health"),
  listNdrs: (params?: {
    status?: string; reason?: string; language?: string; brand?: string;
    date_from?: string; date_to?: string; limit?: number; offset?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null) qs.set(k, String(v));
      });
    }
    return request(`/api/ndrs?${qs.toString()}`);
  },
  getConversation: (id: string) => request(`/api/conversations/${id}`),
  overviewMetrics: () => request("/api/metrics/overview"),
  takeOver: (id: string, operator: string) =>
    request(`/api/conversations/${id}/takeover`, {
      method: "POST",
      body: JSON.stringify({ operator }),
    }),
  sendManualMessage: (id: string, operator: string, text: string) =>
    request(`/api/conversations/${id}/manual-message`, {
      method: "POST",
      body: JSON.stringify({ operator, text }),
    }),
  resolve: (id: string, operator: string, outcome: string) =>
    request(`/api/conversations/${id}/resolve`, {
      method: "POST",
      body: JSON.stringify({ operator, outcome }),
    }),
  returnToAutomation: (id: string, operator: string) =>
    request(`/api/conversations/${id}/return-to-automation`, {
      method: "POST",
      body: JSON.stringify({ operator }),
    }),
  startEvalConversation: (awb: string, tms_api_key: string) =>
    request("/api/eval/conversations", {
      method: "POST",
      body: JSON.stringify({ awb, tms_api_key }),
    }),
  sendEvalMessage: (id: string, text: string) =>
    request(`/api/eval/conversations/${id}/messages`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  // Gnani AI
  gnaniStatus: () => request("/api/gnani/status"),
  speechToText: (formData: FormData) =>
    request("/api/gnani/stt", {
      method: "POST",
      headers: {}, // Let browser set Content-Type for multipart
      body: formData,
    }),
  textToSpeech: (body: { text: string; language?: string; voice?: string; output_format?: string }) =>
    request("/api/gnani/tts", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  // Brands
  getBrandConfig: (brand: string) => request(`/api/brands/${brand}/config`),
  upsertBrandConfig: (body: any) =>
    request("/api/brands/config", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listBrands: (params?: { limit?: number; offset?: number }) => {
    const qs = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null) qs.set(k, String(v));
      });
    }
    return request(`/api/brands?${qs.toString()}`);
  },
  // Calls
  initiateOutboundCall: (body: {
    awb: string;
    phone: string;
    conversation_id?: string;
    language?: string;
  }) =>
    request("/api/calls/outbound", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listCallLogs: (params?: { awb?: string; status?: string; limit?: number; offset?: number }) => {
    const qs = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null) qs.set(k, String(v));
      });
    }
    return request(`/api/calls?${qs.toString()}`);
  },
  getCallServiceStatus: () => request("/api/calls/status"),
};
