import React, { useId, useState } from "react";

export function Select({ id: providedId, label = null, options = [], placeholder = null, helperText = null, error = null, required = false, disabled = false, value, onChange, children, className = "", style = {}, ...rest }) {
  const generatedId = useId();
  const selectId = providedId || generatedId;
  const helperId = `${selectId}-helper`;
  const errorId = `${selectId}-error`;
  const [focused, setFocused] = useState(false);

  const hasError = Boolean(error);
  const describedBy = [hasError ? errorId : null, helperText ? helperId : null].filter(Boolean).join(" ") || undefined;

  return (
    <div className={className} style={{ display: "flex", flexDirection: "column", gap: "var(--space-1)", width: "100%", minWidth: 0, ...style }}>
      {label && <label htmlFor={selectId} style={{ fontFamily: "var(--font-sans)", fontSize: "var(--text-xs)", fontWeight: "var(--font-semibold)", color: "var(--color-text-primary)" }}>{label}{required && <span aria-hidden="true" style={{ color: "var(--color-status-critical)", marginLeft: "2px" }}>*</span>}</label>}
      <div style={{ position: "relative", width: "100%" }}>
        <select id={selectId} value={value} disabled={disabled} required={required} aria-invalid={hasError || undefined} aria-describedby={describedBy} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)} onChange={onChange} style={{ appearance: "none", WebkitAppearance: "none", width: "100%", minHeight: "2.375rem", padding: "0 var(--space-8) 0 var(--space-3)", fontFamily: "var(--font-sans)", fontSize: "var(--text-sm)", color: "var(--color-text-primary)", backgroundColor: "var(--color-bg-input)", borderWidth: "var(--border-width-thin)", borderStyle: "solid", borderColor: hasError ? "var(--color-status-critical)" : focused ? "var(--focus-ring-color)" : "var(--color-border)", borderRadius: "var(--radius-md)", boxShadow: focused ? "var(--focus-ring-shadow)" : "var(--shadow-xs)", outline: "none", cursor: disabled ? "not-allowed" : "pointer", opacity: disabled ? 0.56 : 1 }} {...rest}>
          {placeholder && <option value="" disabled>{placeholder}</option>}
          {options.map((opt) => <option key={opt.value} value={opt.value} disabled={opt.disabled}>{opt.label}</option>)}
          {children}
        </select>
      </div>
      {hasError && <p id={errorId} role="alert" style={{ margin: 0, fontFamily: "var(--font-sans)", fontSize: "var(--text-xs)", color: "var(--color-status-critical-fg)" }}>{error}</p>}
      {helperText && <p id={helperId} style={{ margin: 0, fontFamily: "var(--font-sans)", fontSize: "var(--text-xs)", color: "var(--color-text-secondary)" }}>{helperText}</p>}
    </div>
  );
}

export default Select;
