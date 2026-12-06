import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from 'react';
import { ApiError } from './api.ts';
import { Icon } from './icons.tsx';
import type { IconName } from './icons.tsx';

export function Button({
  variant = 'primary',
  loading,
  icon,
  children,
  disabled,
  className = '',
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'ghost'; loading?: boolean; icon?: IconName }) {
  return (
    <button className={`btn btn-${variant} ${className}`} disabled={disabled || loading} {...rest}>
      {loading ? <span className="spinner" aria-hidden="true" /> : icon && <Icon name={icon} size={16} />}
      {loading ? 'Procesando…' : children}
    </button>
  );
}

export function Field({
  label,
  error,
  hint,
  ...rest
}: InputHTMLAttributes<HTMLInputElement> & { label: string; error?: string; hint?: ReactNode }) {
  const id = rest.id ?? `f-${rest.name ?? label}`;
  return (
    <div className={`field${error ? ' has-error' : ''}`}>
      <label htmlFor={id}>{label}</label>
      <input id={id} aria-invalid={Boolean(error)} aria-describedby={error ? `${id}-err` : hint ? `${id}-hint` : undefined} {...rest} />
      {error ? (
        <small id={`${id}-err`} className="field-error" role="alert">
          {error}
        </small>
      ) : (
        hint && (
          <small id={`${id}-hint`} className="field-hint">
            {hint}
          </small>
        )
      )}
    </div>
  );
}

export function Alert({ kind = 'error', children }: { kind?: 'error' | 'success' | 'warning' | 'info'; children: ReactNode }) {
  return (
    <div className={`alert alert-${kind}`} role={kind === 'error' ? 'alert' : 'status'}>
      {children}
    </div>
  );
}

/** Mensaje de un error de API que no pertenece a ningún campo (red, permisos, servidor). */
export function ErrorAlert({ error }: { error: ApiError | null }) {
  if (!error || Object.keys(error.fields).length > 0) return null;
  return <Alert kind="error">{error.message}</Alert>;
}

export function Panel({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>{children}</section>;
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="page-head">
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="muted">{subtitle}</p>}
      </div>
      {actions && <div className="row">{actions}</div>}
    </header>
  );
}

export function EmptyState({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="empty">
      <strong>{title}</strong>
      {children && <p className="muted">{children}</p>}
      {action}
    </div>
  );
}

export type Light = 'VERDE' | 'AMARILLO' | 'ROJO';
const lightLabel: Record<Light, string> = { VERDE: 'Verde', AMARILLO: 'Amarillo', ROJO: 'Rojo' };

export function LightBadge({ status }: { status: Light }) {
  return (
    <span className={`badge badge-${status.toLowerCase()}`}>
      <i aria-hidden="true" />
      {lightLabel[status]}
    </span>
  );
}