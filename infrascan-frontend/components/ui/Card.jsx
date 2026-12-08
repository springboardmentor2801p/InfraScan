import React from "react";

export function Card({
  children,
  title = null,
  subtitle = null,
  actions = null,
  footer = null,
  compact = false,
  elevated = false,
  className = "",
  style = {},
  ...rest
}) {
  const cardStyle = {
    backgroundColor: elevated ? "var(--color-bg-elevated)" : "var(--color-bg-surface)",
    color: "var(--color-text-primary)",
    border: "var(--border-default)",
    borderRadius: "var(--radius-lg)",
    boxShadow: "var(--shadow-sm)",
    display: "flex",
    flexDirection: "column",
    minWidth: 0,
    ...style,
  };

  return (
    <section className={className} style={cardStyle} {...rest}>
      {(title || subtitle || actions) && (
        <CardHeader compact={compact} actions={actions}>
          {title && (
            <h3
              style={{
                margin: 0,
                fontFamily: "var(--font-sans)",
                fontSize: compact ? "var(--text-sm)" : "var(--text-base)",
                fontWeight: "var(--font-semibold)",
                lineHeight: "var(--leading-snug)",
                color: "var(--color-text-primary)",
              }}
            >
              {title}
            </h3>
          )}
          {subtitle && (
            <p
              style={{
                margin: title ? "var(--space-1) 0 0 0" : 0,
                fontFamily: "var(--font-sans)",
                fontSize: "var(--text-xs)",
                lineHeight: "var(--leading-normal)",
                color: "var(--color-text-secondary)",
              }}
            >
              {subtitle}
            </p>
          )}
        </CardHeader>
      )}

      {children}

      {footer && <CardFooter compact={compact}>{footer}</CardFooter>}
    </section>
  );
}

export function CardHeader({ children, actions = null, compact = false, className = "", style = {} }) {
  return (
    <header
      className={className}
      style={{
        display: "flex",
        alignItems: "flex-start",
        justifyContent: "space-between",
        gap: "var(--space-3)",
        flexWrap: "wrap",
        padding: compact ? "var(--space-3) var(--space-4)" : "var(--space-4) var(--space-5)",
        borderBottom: "var(--border-subtle)",
        ...style,
      }}
    >
      <div style={{ minWidth: 0, flex: "1 1 auto" }}>{children}</div>
      {actions ? (
        <div style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)", flexShrink: 0 }}>
          {actions}
        </div>
      ) : null}
    </header>
  );
}

export function CardBody({ children, compact = false, className = "", style = {} }) {
  return (
    <div
      className={className}
      style={{
        padding: compact ? "var(--space-3) var(--space-4)" : "var(--space-4) var(--space-5)",
        flex: "1 1 auto",
        minWidth: 0,
        ...style,
      }}
    >
      {children}
    </div>
  );
}

export function CardFooter({ children, compact = false, className = "", style = {} }) {
  return (
    <footer
      className={className}
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "var(--space-3)",
        flexWrap: "wrap",
        padding: compact ? "var(--space-2) var(--space-4)" : "var(--space-3) var(--space-5)",
        borderTop: "var(--border-subtle)",
        backgroundColor: "var(--color-bg-elevated)",
        borderBottomLeftRadius: "var(--radius-lg)",
        borderBottomRightRadius: "var(--radius-lg)",
        ...style,
      }}
    >
      {children}
    </footer>
  );
}

Card.Header = CardHeader;
Card.Body = CardBody;
Card.Footer = CardFooter;

export default Card;