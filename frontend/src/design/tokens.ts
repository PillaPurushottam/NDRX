// Design tokens for Dellivery NDR Rescue
// Professional logistics SaaS aesthetic

export const designTokens = {
  // Colors - restrained accent color (blue-600)
  colors: {
    primary: {
      50: "#eff6ff",
      100: "#dbeafe",
      500: "#3b82f6",
      600: "#2563eb",
      700: "#1d4ed8",
      900: "#1e3a8a",
    },
    secondary: {
      100: "#f1f5f9",
      500: "#64748b",
      600: "#475569",
    },
    success: {
      100: "#dcfce7",
      500: "#22c55e",
      600: "#16a34a",
    },
    warning: {
      100: "#fef3c7",
      500: "#f59e0b",
      600: "#d97706",
    },
    danger: {
      100: "#fee2e2",
      500: "#ef4444",
      600: "#dc2626",
    },
    info: {
      100: "#e0e7ff",
      500: "#6366f1",
    },
    neutral: {
      50: "#f8fafc",
      100: "#f1f5f9",
      200: "#e2e8f0",
      300: "#cbd5e1",
      400: "#94a3b8",
      500: "#64748b",
      600: "#475569",
      700: "#334155",
      800: "#1e293b",
      900: "#0f172a",
    },
  },
  // Typography
  fontFamily: {
    sans: ["Inter", "system-ui", "sans-serif"],
    mono: ["ui-monospace", "SFMono-Regular", "monospace"],
  },
  // Spacing
  spacing: {
    1: "0.25rem",
    2: "0.5rem",
    3: "0.75rem",
    4: "1rem",
    5: "1.25rem",
    6: "1.5rem",
    8: "2rem",
    10: "2.5rem",
    12: "3rem",
    16: "4rem",
    20: "5rem",
    24: "6rem",
  },
  // Border radius
  radius: {
    sm: "0.25rem",
    md: "0.375rem",
    lg: "0.5rem",
    xl: "0.75rem",
    full: "9999px",
  },
  // Shadows
  shadows: {
    sm: "0 1px 2px 0 rgb(0 0 0 / 0.05)",
    md: "0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)",
    lg: "0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)",
  },
  // Transitions
  transition: {
    default: "all 0.2s ease-in-out",
    fast: "all 0.1s ease-in-out",
  },
} as const

export const cn = (...classes: (string | boolean | undefined | null)[]): string => {
  return classes.filter(Boolean).join(" ")
}
