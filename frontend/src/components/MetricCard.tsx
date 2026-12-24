import { Card } from "@/components/ui/card"
import { cn } from "@/lib/utils"

export interface MetricCardProps {
  title: string
  value: string | number
  delta?: string
  variant?: "default" | "success" | "warning" | "danger" | "info"
  trend?: "up" | "down" | "neutral"
}

const VARIANT_CLASSES: Record<string, string> = {
  default: "border-neutral-200 bg-white",
  success: "border-neutral-200 bg-white",
  warning: "border-neutral-200 bg-white",
  danger: "border-neutral-200 bg-white",
  info: "border-neutral-200 bg-white",
}

const TREND_ICON: Record<string, string> = {
  up: "↑",
  down: "↓",
  neutral: "→",
}

const TREND_COLOR: Record<string, string> = {
  up: "text-success-700",
  down: "text-danger-700",
  neutral: "text-neutral-500",
}

export function MetricCard({
  title,
  value,
  delta,
  variant = "default",
  trend,
}: MetricCardProps) {
  const trendColor = trend ? TREND_COLOR[trend] : "text-neutral-500"
  return (
    <Card className={cn("analytics-metric", VARIANT_CLASSES[variant])}>
      <div className="flex items-baseline justify-between gap-2">
        <div>
          <p className="analytics-metric-label">
            {title}
          </p>
          <div className="analytics-metric-value">
            {value}
          </div>
        </div>
        {delta && trend && (
          <div className="flex items-center gap-1 text-xs font-medium">
            <span className={cn(trendColor)}>{TREND_ICON[trend] || ""}</span>
            <span className={cn(trendColor)}>{delta}</span>
          </div>
        )}
      </div>
    </Card>
  )
}
