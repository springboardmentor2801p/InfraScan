import React, { useState } from "react";

const VARIANT_STYLES = {
  primary: {
    base: {
      backgroundColor: "var(--color-accent-primary)",
      color: "#ffffff",
      borderColor: "var(--color-accent-primary)",
    },
    hover: {
      backgroundColor: "var(--color-accent-hover)",
      borderColor: "var(--color-accent-hover)",
    },
  },
  secondary: {
    base: {
      backgroundColor: "var(--color-bg-surface)",
      color: "var(--color-text-primary)",
      borderColor: "var(--color-border)",
    },
    hover: {
      backgroundColor: "var(--color-bg-elevated)",
      borderColor: "var(--color-border-strong)",
    },
  },
  ghost: {
    base: {
      backgroundColor: "transparent",
      color: "var(--color-text-primary)",
      borderColor: "transparent",
    },
    hover: {
      backgroundColor: "var(--color-accent-subtle)",
      color: "var(--color-accent-text)",
    },
  },
  danger: {
    base: {
      backgroundColor: "var(--color-danger)",
      color: "var(--color-danger-fg)",
      borderColor: "var(--color-danger)",
    },
    hover: {
      backgroundColor: "var(--color-danger-hover)",
      borderColor: "var(--color-danger-hover)",
    },
  },
};

const SIZE_STYLES = {
  sm: {
    minHeight: "2rem",
    padding: "0 var(--space-3)",
    fontSize: "var(--text-xs)",
    gap: "var(--space-1)",
  },
  md: {
    minHeight: "2.375rem",
    padding: "0 var(--space-4)",
    fontSize: "var(--text-sm)",
    gap: "var(--space-2)",
  },
  lg: {
    minHeight: "2.75rem",
    padding: "0 var(--space-5)",
    fontSize: "var(--text-base)",
    gap: "var(--space-2)",
  },
};

export function Button({
  children,
  variant = "primary",
  size = "md",
  type = "button",
  disabled = false,
  loading = false,
  fullWidth = false,
  leftIcon = null,
  rightIcon = null,
  className = "",
  style = {},
  onClick,
  ...rest
}) {
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);

  const isDisabled = disabled || loading;
  const variantSpec = VARIANT_STYLES[variant] || VARIANT_STYLES.primary;
  const sizeSpec = SIZE_STYLES[size] || SIZE_STYLES.md;

  const computedStyle = {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    width: fullWidth ? "100%" : "auto",
    fontFamily: "var(--font-sans)",
    fontWeight: "var(--font-semibold)",
    lineHeight: "var(--leading-tight)",
    letterSpacing: "0.01em",
    borderWidth: "var(--border-width-thin)",
    borderStyle: "solid",
    borderRadius: "var(--radius-md)",
    boxShadow: focused ? "var(--focus-ring-shadow)" : variant === "ghost" ? "none" : "var(--shadow-xs)",
    cursor: isDisabled ? "not-allowed" : "pointer",
    opacity: isDisabled ? 0.56 : 1,
    transition: "background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast), box-shadow var(--transition-fast)",
    outline: "none",
    textDecoration: "none",
    userSelect: "none",
    ...sizeSpec,
    ...variantSpec.base,
    ...(hovered && !isDisabled ? variantSpec.hover : {}),
    ...style,
  };

  return (
    <button
      type={type}
      disabled={isDisabled}
      aria-disabled={isDisabled}
      aria-busy={loading || undefined}
      className={className}
      style={computedStyle}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={() => setFocused(false)}
      onClick={isDisabled ? undefined : onClick}
      {...rest}
    >
      {loading && (
        <span
          aria-hidden="true"
          className="infrascan-spinner"
          style={{
            width: "0.875em",
            height: "0.875em",
            borderRadius: "var(--radius-full)",
            border: "2px solid currentColor",
            borderRightColor: "transparent",
            display: "inline-block",
            animation: "infrascan-spin 650ms linear infinite",
            flexShrink: 0,
          }}
        />
      )}
      {!loading && leftIcon ? <span style={{ display: "inline-flex", flexShrink: 0 }}>{leftIcon}</span> : null}
      <span>{children}</span>
      {!loading && rightIcon ? <span style={{ display: "inline-flex", flexShrink: 0 }}>{rightIcon}</span> : null}
    </button>
  );
}

export default Button;