import React, { useEffect } from "react";

const TOAST_VARIANTS = {
  success: { accent: "var(--color-status-success)", fg: "var(--color-status-success-fg)", border: "var(--color-status-success-border)", role: "status" },
  error: { accent: "var(--color-status-critical)", fg: "var(--color-status-critical-fg)", border: "var(--color-status-critical-border)", role: "alert" },
  warning: { accent: "var(--color-status-warning)", fg: "var(--color-status-warning-fg)", border: "var(--color-status-warning-border)", role: "alert" },
  information: { accent: "var(--color-status-info)", fg: "var(--color-status-info-fg)", border: "var(--color-status-info-border)", role: "status" },
  info: { accent: "var(--color-status-info)", fg: "var(--color-status-info-fg)", border: "var(--color-status-info-border)", role: "status" },
};

export function Toast({ variant = "information", title = null, message, duration = 5000, onDismiss, className = "" }) {
  const spec = TOAST_VARIANTS[variant] || TOAST_VARIANTS.information;
  useEffect(() => {
    if (!duration || !onDismiss) return;
    const timer = window.setTimeout(onDismiss, duration);
    return () => window.clearTimeout(timer);
  }, [duration, onDismiss]);

  return (
    <div role={spec.role} className={className} style={{ display: "flex", alignItems: "flex-start", gap: "var(--space-3)", width: "100%", maxWidth: "24rem", padding: "var(--space-3) var(--space-4)", backgroundColor: "var(--color-bg-surface)", color: "var(--color-text-primary)", borderWidth: "var(--border-width-thin)", borderStyle: "solid", borderColor: spec.border, borderLeftWidth: "4px", borderLeftColor: spec.accent, borderRadius: "var(--radius-md)", boxShadow: "var(--shadow-lg)" }}>
      <div style={{ flex: "1 1 auto", minWidth: 0 }}>
        {title && <div style={{ fontFamily: "var(--font-sans)", fontSize: "var(--text-xs)", fontWeight: "var(--font-bold)", color: spec.fg }}>{title}</div>}
        {message && <div style={{ fontFamily: "var(--font-sans)", fontSize: "var(--text-xs)", color: "var(--color-text-primary)" }}>{message}</div>}
      </div>
      {onDismiss && <button type="button" aria-label="Dismiss notification" onClick={onDismiss} style={{ background: "transparent", border: "none", color: "var(--color-text-secondary)", cursor: "pointer" }}>✕</button>}
    </div>
  );
}

export function ToastContainer({ children }) {
  return (
    <div style={{ position: "fixed", right: "var(--space-4)", bottom: "var(--space-4)", zIndex: "var(--z-toast)", display: "flex", flexDirection: "column", gap: "var(--space-2)", width: "calc(100vw - 2rem)", maxWidth: "24rem", pointerEvents: "none" }}>
      {React.Children.map(children, (child) => (child ? <div style={{ pointerEvents: "auto" }}>{child}</div> : null))}
    </div>
  );
}

export default Toast;
