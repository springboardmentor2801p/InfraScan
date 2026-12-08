import React, { useId, useRef, useState } from "react";

export function Input({
  id: providedId,
  label = null,
  type = "text",
  helperText = null,
  error = null,
  required = false,
  disabled = false,
  tabular = false,
  fileHint = "Accepted formats: JPG, PNG, MP4",
  value,
  onChange,
  className = "",
  style = {},
  ...rest
}) {
  const generatedId = useId();
  const inputId = providedId || generatedId;
  const helperId = `${inputId}-helper`;
  const errorId = `${inputId}-error`;
  const fileInputRef = useRef(null);

  const [focused, setFocused] = useState(false);
  const [selectedFileName, setSelectedFileName] = useState("");

  const hasError = Boolean(error);
  const describedBy = [hasError ? errorId : null, helperText ? helperId : null]
    .filter(Boolean)
    .join(" ") || undefined;

  const handleFileChange = (e) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      setSelectedFileName(
        files.length === 1 ? files[0].name : `${files.length} files selected`
      );
    } else {
      setSelectedFileName("");
    }
    if (onChange) onChange(e);
  };

  return (
    <div
      className={className}
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-1)",
        width: "100%",
        minWidth: 0,
        ...style,
      }}
    >
      {label && (
        <label
          htmlFor={inputId}
          style={{
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-xs)",
            fontWeight: "var(--font-semibold)",
            lineHeight: "var(--leading-snug)",
            color: "var(--color-text-primary)",
            letterSpacing: "0.01em",
          }}
        >
          {label}
          {required && (
            <span aria-hidden="true" style={{ color: "var(--color-status-critical)", marginLeft: "2px" }}>
              *
            </span>
          )}
        </label>
      )}

      {type === "file" ? (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "var(--space-3)",
            flexWrap: "wrap",
            minHeight: "2.625rem",
            padding: "var(--space-2) var(--space-3)",
            backgroundColor: "var(--color-bg-input)",
            borderWidth: "var(--border-width-thin)",
            borderStyle: "dashed",
            borderColor: hasError
              ? "var(--color-status-critical)"
              : focused
              ? "var(--focus-ring-color)"
              : "var(--color-border-strong)",
            borderRadius: "var(--radius-md)",
            boxShadow: focused ? "var(--focus-ring-shadow)" : "none",
            opacity: disabled ? 0.56 : 1,
            transition: "border-color var(--transition-fast), box-shadow var(--transition-fast)",
          }}
        >
          <input
            ref={fileInputRef}
            id={inputId}
            type="file"
            disabled={disabled}
            required={required}
            aria-invalid={hasError || undefined}
            aria-describedby={describedBy}
            onFocus={() => setFocused(true)}
            onBlur={() => setFocused(false)}
            onChange={handleFileChange}
            style={{
              position: "absolute",
              width: "1px",
              height: "1px",
              padding: 0,
              margin: "-1px",
              overflow: "hidden",
              clip: "rect(0, 0, 0, 0)",
              whiteSpace: "nowrap",
              border: 0,
            }}
            {...rest}
          />
          <button
            type="button"
            disabled={disabled}
            onClick={() => fileInputRef.current?.click()}
            style={{
              padding: "var(--space-1) var(--space-3)",
              fontFamily: "var(--font-sans)",
              fontSize: "var(--text-xs)",
              fontWeight: "var(--font-semibold)",
              color: "var(--color-text-primary)",
              backgroundColor: "var(--color-bg-elevated)",
              border: "var(--border-default)",
              borderRadius: "var(--radius-sm)",
              cursor: disabled ? "not-allowed" : "pointer",
              flexShrink: 0,
            }}
          >
            Choose File
          </button>
          <span
            style={{
              flex: "1 1 12rem",
              minWidth: 0,
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
              fontFamily: selectedFileName ? "var(--font-mono)" : "var(--font-sans)",
              fontSize: "var(--text-xs)",
              color: selectedFileName ? "var(--color-text-primary)" : "var(--color-text-secondary)",
            }}
          >
            {selectedFileName || fileHint}
          </span>
        </div>
      ) : (
        <input
          id={inputId}
          type={type}
          value={value}
          disabled={disabled}
          required={required}
          aria-invalid={hasError || undefined}
          aria-describedby={describedBy}
          className={tabular ? "infrascan-tabular" : undefined}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          onChange={onChange}
          style={{
            width: "100%",
            minHeight: "2.375rem",
            padding: "0 var(--space-3)",
            fontFamily: tabular ? "var(--font-mono)" : "var(--font-sans)",
            fontSize: "var(--text-sm)",
            lineHeight: "var(--leading-normal)",
            color: "var(--color-text-primary)",
            backgroundColor: "var(--color-bg-input)",
            borderWidth: "var(--border-width-thin)",
            borderStyle: "solid",
            borderColor: hasError
              ? "var(--color-status-critical)"
              : focused
              ? "var(--focus-ring-color)"
              : "var(--color-border)",
            borderRadius: "var(--radius-md)",
            boxShadow: focused ? "var(--focus-ring-shadow)" : "var(--shadow-xs)",
            outline: "none",
            opacity: disabled ? 0.56 : 1,
            transition: "border-color var(--transition-fast), box-shadow var(--transition-fast)",
          }}
          {...rest}
        />
      )}

      {hasError && (
        <p
          id={errorId}
          role="alert"
          style={{
            margin: 0,
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-xs)",
            fontWeight: "var(--font-medium)",
            color: "var(--color-status-critical-fg)",
          }}
        >
          {error}
        </p>
      )}

      {helperText && (
        <p
          id={helperId}
          style={{
            margin: 0,
            fontFamily: "var(--font-sans)",
            fontSize: "var(--text-xs)",
            color: "var(--color-text-secondary)",
          }}
        >
          {helperText}
        </p>
      )}
    </div>
  );
}

export default Input;