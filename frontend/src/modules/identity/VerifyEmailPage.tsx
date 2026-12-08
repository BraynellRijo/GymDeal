import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, ApiError } from '../../shared/api.ts';
import { AuthLayout } from '../../shared/AuthLayout.tsx';
import { useAction } from '../../shared/hooks.ts';
import { Alert, Button, ErrorAlert } from '../../shared/ui.tsx';

type State = { kind: 'loading' } | { kind: 'ok' } | { kind: 'error'; code: string; message: string };

/** Destino del enlace del correo: /verificar?token=... */
export function VerifyEmailPage() {
  const token = useSearchParams()[0].get('token');
  const [state, setState] = useState<State>(token ? { kind: 'loading' } : { kind: 'error', code: 'VERIFICATION_INVALID', message: 'El enlace no es válido.' });
  const [resent, setResent] = useState(false);
  const asked = useRef(false); // StrictMode ejecuta los efectos dos veces: el enlace es de un solo uso

  useEffect(() => {
    if (!token || asked.current) return;
    asked.current = true;
    api('/auth/verify-email', { body: { token } })
      .then(() => setState({ kind: 'ok' }))
      .catch((e: unknown) => {
        const err = e instanceof ApiError ? e : new ApiError(0, 'UNKNOWN', 'Ocurrió un error inesperado.');
        setState({ kind: 'error', code: err.code, message: err.message });
      });
  }, [token]);

  const resend = useAction(async () => {
    await api('/auth/resend-verification', { body: { token } });
    setResent(true);
  });

  return (
    <AuthLayout title={state.kind === 'ok' ? 'Correo confirmado' : state.kind === 'loading' ? 'Confirmando tu correo…' : 'No pudimos confirmar tu correo'}>
      <div className="auth-status">
        {state.kind === 'ok' && (
          <>
            <Alert kind="success">Tu cuenta está activa. Ya puedes iniciar sesión.</Alert>
            <Link className="btn btn-primary" to="/login">
              Iniciar sesión
            </Link>
          </>
        )}
        {state.kind === 'error' && (
          <>
            <Alert kind="error">{state.message}</Alert>
            {resent && <Alert kind="info">Te enviamos un enlace nuevo. Revisa tu correo.</Alert>}
            <ErrorAlert error={resend.error} />
            <div className="row">
              {state.code === 'VERIFICATION_EXPIRED' && !resent && (
                <Button loading={resend.loading} onClick={() => void resend.run()}>
                  Reenviar enlace
                </Button>
              )}
              <Link to="/login">Ir a iniciar sesión</Link>
            </div>
          </>
        )}
      </div>
    </AuthLayout>
  );
}