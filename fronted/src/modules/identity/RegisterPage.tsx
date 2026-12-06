import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../shared/api.ts';
import { AuthLayout } from '../../shared/AuthLayout.tsx';
import { useAction } from '../../shared/hooks.ts';
import { Alert, Button, ErrorAlert, Field } from '../../shared/ui.tsx';

const empty = { gym_name: '', full_name: '', email: '', phone: '', password: '' };
type Form = typeof empty;

const rules = [
  { label: 'Mínimo 8 caracteres', ok: (p: string) => p.length >= 8 },
  { label: 'Una letra mayúscula', ok: (p: string) => /[A-Z]/.test(p) },
  { label: 'Un número', ok: (p: string) => /\d/.test(p) },
];

/** Mismas reglas que valida la API: el cliente avisa antes, el servidor decide. */
export function validate(f: Form): Partial<Record<keyof Form, string>> {
  const e: Partial<Record<keyof Form, string>> = {};
  const required = 'Este campo es obligatorio.';
  if (!f.gym_name.trim()) e.gym_name = required;
  if (!f.full_name.trim()) e.full_name = required;
  if (!f.email.trim()) e.email = required;
  else if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(f.email.trim())) e.email = 'Ingresa un correo válido. Ej.: nombre@correo.com.';
  const digits = f.phone.replace(/\D/g, '');
  if (!f.phone.trim()) e.phone = required;
  else if (!/^\+?[0-9][0-9 ()-]*[0-9]$/.test(f.phone.trim()) || digits.length < 7 || digits.length > 15) e.phone = 'Teléfono inválido. Ej.: 809-555-1234.';
  if (!f.password) e.password = required;
  else if (!rules.every((r) => r.ok(f.password))) e.password = 'La contraseña no cumple los requisitos.';
  return e;
}

export function RegisterPage() {
  const [form, setForm] = useState(empty);
  const [clientErrors, setClientErrors] = useState<ReturnType<typeof validate>>({});
  const [done, setDone] = useState<string | null>(null);
  const [resent, setResent] = useState(false);

  const submit = useAction(async () => {
    await api('/auth/register', { body: form });
    setDone(form.email.trim().toLowerCase());
  });
  const resend = useAction(async () => {
    await api('/auth/resend-verification', { body: { email: done } });
    setResent(true);
  });

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    const errors = validate(form);
    setClientErrors(errors);
    if (Object.keys(errors).length === 0) void submit.run();
  };
  const set = (k: keyof Form) => (e: { target: { value: string } }) => {
    setForm({ ...form, [k]: e.target.value });
    setClientErrors({ ...clientErrors, [k]: undefined });
  };
  const err = (k: keyof Form) => clientErrors[k] ?? submit.fields[k];

  if (done) {
    return (
      <AuthLayout title="Revisa tu correo" subtitle={<>Enviamos un enlace de confirmación a <strong>{done}</strong>.</>}>
        <div className="auth-status">
          <Alert kind="success">Tu gimnasio quedó registrado. Falta confirmar el correo para activar la cuenta.</Alert>
          <p className="muted">El enlace vence en 24 horas y solo se puede usar una vez.</p>
          {resent && <Alert kind="info">Enviamos un enlace nuevo. El anterior ya no sirve.</Alert>}
          <ErrorAlert error={resend.error} />
          <div className="row">
            <Button variant="secondary" loading={resend.loading} onClick={() => void resend.run()}>
              Reenviar enlace
            </Button>
            <Link to="/login">Ir a iniciar sesión</Link>
          </div>
          {import.meta.env.DEV && (
            <small className="muted">
              Desarrollo: los correos llegan a <a href="http://localhost:8025" target="_blank" rel="noreferrer">Mailpit</a>.
            </small>
          )}
        </div>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Registra tu gimnasio"
      subtitle="Crea tu cuenta de dueño en un minuto."
      footer={
        <>
          ¿Ya tienes cuenta? <Link to="/login">Inicia sesión</Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate>
        <ErrorAlert error={submit.error} />
        <Field label="Nombre del gimnasio" name="gym_name" autoComplete="organization" value={form.gym_name} onChange={set('gym_name')} error={err('gym_name')} />
        <Field label="Tu nombre completo" name="full_name" autoComplete="name" value={form.full_name} onChange={set('full_name')} error={err('full_name')} />
        <Field label="Correo electrónico" name="email" type="email" autoComplete="email" value={form.email} onChange={set('email')} error={err('email')} />
        <Field label="Teléfono" name="phone" type="tel" autoComplete="tel" value={form.phone} onChange={set('phone')} error={err('phone')} hint="Ej.: 809-555-1234" />
        <Field label="Contraseña" name="password" type="password" autoComplete="new-password" value={form.password} onChange={set('password')} error={err('password')} />
        <ul className="checklist" aria-label="Requisitos de la contraseña">
          {rules.map((r) => (
            <li key={r.label} className={r.ok(form.password) ? 'ok' : ''}>
              {r.label}
            </li>
          ))}
        </ul>
        <Button type="submit" loading={submit.loading} style={{ width: '100%' }}>
          Crear cuenta
        </Button>
      </form>
    </AuthLayout>
  );
}