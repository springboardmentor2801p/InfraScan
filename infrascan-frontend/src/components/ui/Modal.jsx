import React, { useEffect, useId, useRef } from "react";

const MAX_WIDTH_MAP = { sm: "26rem", md: "34rem", lg: "48rem", xl: "64rem" };

export function Modal({ open = false, onClose, title, description = null, size = "md", closeOnBackdrop = true, footer = null, children, className = "" }) {
  const titleId = useId();
  const descriptionId = useId();
  const closeButtonRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const handleKeyDown = (e) => { if (e.key === "Escape" && onClose) onClose(); };
    document.addEventListener("keydown", handleKeyDown);
    return () => { document.removeEventListener("keydown", handleKeyDown); document.body.style.overflow = prevOverflow; };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div role="presentation" onClick={closeOnBackdrop && onClose ? onClose : undefined} style={{ position: "fixed", inset: 0, zIndex: "var(--z-modal-backdrop)", backgroundColor: "var(--color-bg-backdrop)", display: "flex", alignItems: "center", justifyContent: "center", padding: "var(--space-4)", overflowY: "auto" }}>
      <div role="dialog" aria-modal="true" aria-labelledby={title ? titleId : undefined} aria-describedby={description ? descriptionId : undefined} onClick={(e) => e.stopPropagation()} className={className} style={{ position: "relative", zIndex: "var(--z-modal)", width: "100%", maxWidth: MAX_WIDTH_MAP[size] || MAX_WIDTH_MAP.md, maxHeight: "calc(100vh - 2rem)", display: "flex", flexDirection: "column", backgroundColor: "var(--color-bg-surface)", color: "var(--color-text-primary)", border: "var(--border-default)", borderRadius: "var(--radius-xl)", boxShadow: "var(--shadow-overlay)", overflow: "hidden" }}>
        <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "var(--space-4)", padding: "var(--space-4) var(--space-5)", borderBottom: "var(--border-subtle)" }}>
          <div>
            {title && <h2 id={titleId} style={{ margin: 0, fontFamily: "var(--font-sans)", fontSize: "var(--text-lg)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>{title}</h2>}
            {description && <p id={descriptionId} style={{ margin: "var(--space-1) 0 0 0", fontFamily: "var(--font-sans)", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>{description}</p>}
          </div>
          {onClose && <button ref={closeButtonRef} type="button" aria-label="Close dialog" onClick={onClose} style={{ display: "inline-flex", alignItems: "center", justifyContent: "center", width: "2rem", height: "2rem", borderRadius: "var(--radius-md)", border: "var(--border-subtle)", backgroundColor: "var(--color-bg-elevated)", color: "var(--color-text-secondary)", cursor: "pointer" }}>✕</button>}
        </div>
        <div style={{ padding: "var(--space-5)", overflowY: "auto", flex: "1 1 auto" }}>{children}</div>
        {footer && <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: "var(--space-2)", padding: "var(--space-3) var(--space-5)", borderTop: "var(--border-subtle)", backgroundColor: "var(--color-bg-elevated)" }}>{footer}</div>}
      </div>
    </div>
  );
}

export default Modal;
