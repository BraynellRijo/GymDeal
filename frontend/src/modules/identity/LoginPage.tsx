import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { api } from '../../shared/api.ts';
import { AuthLayout } from '../../shared/AuthLayout.tsx';
import { useAuth } from '../../shared/auth.tsx';
import { useAction } from '../../shared/hooks.ts';
import { Alert, Button, ErrorAlert, Field } from '../../shared/ui.tsx';

export function LoginPage() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/';
  const [form, setForm] = useState({ email: '', password: '' });
  const [resent, setResent] = useState(false);

  const submit = useAction(async () => {
    await signIn(form.email, form.password);
    navigate(from, { replace: true });
  });
  const resend = useAction(async () => {
    await api('/auth/resend-verification', { body: { email: form.email } });
    setResent(true);
  });

  const unconfirmed = submit.error?.code === 'EMAIL_NOT_CONFIRMED';
  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    setResent(false);
    void submit.run();
  };
  const set = (k: 'email' | 'password') => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });

  return (
    <AuthLayout
      title="Inicia sesión"
      subtitle="Entra a tu gimnasio."
      footer={
        <>
          ¿Aún no tienes cuenta? <Link to="/registro">Registra tu gimnasio</Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate>
        {unconfirmed ? (
          <Alert kind="warning">
            Debes confirmar tu correo antes de entrar.{' '}
            {resent ? (
              'Te enviamos un enlace nuevo.'
            ) : (
              <Button variant="ghost" type="button" loading={resend.loading} onClick={() => void resend.run()} style={{ minHeight: 'auto', padding: 0, textDecoration: 'underline' }}>
                Reenviar enlace
              </Button>
            )}
          </Alert>
        ) : (
          <ErrorAlert error={submit.error} />
        )}
        <ErrorAlert error={resend.error} />
        <Field label="Correo electrónico" name="email" type="email" autoComplete="email" value={form.email} onChange={set('email')} error={submit.fields.email} />
        <Field label="Contraseña" name="password" type="password" autoComplete="current-password" value={form.password} onChange={set('password')} error={submit.fields.password} />
        <Button type="submit" loading={submit.loading} style={{ width: '100%' }}>
          Iniciar sesión
        </Button>
      </form>
    </AuthLayout>
  );
}