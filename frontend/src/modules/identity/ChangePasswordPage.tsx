import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, ApiError } from '../../shared/api.ts';
import { useAuth } from '../../shared/auth.tsx';
import { Alert, Button, Field, Panel } from '../../shared/ui.tsx';

export function ChangePasswordPage() {
  const { signOut } = useAuth();
  const navigate = useNavigate();
  const [current, setCurrent] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  return <Panel><h1>Cambia tu contraseña temporal</h1>
    <p>Debes crear una contraseña nueva antes de continuar.</p>
    {error && <Alert>{error.message}</Alert>}
    <form onSubmit={event => {
      event.preventDefault(); setBusy(true); setError(null);
      void api('/auth/change-password', {body: {current_password: current, password}})
        .then(() => { signOut(); navigate('/login', {replace: true}); })
        .catch(e => setError(e instanceof ApiError ? e : new ApiError(0, 'NETWORK', 'No se pudo guardar. Inténtalo de nuevo.')))
        .finally(() => setBusy(false));
    }}>
      <Field label="Contraseña actual" type="password" required value={current} onChange={e => setCurrent(e.target.value)} error={error?.fields.current_password} />
      <Field label="Contraseña nueva" type="password" required minLength={8} value={password} onChange={e => setPassword(e.target.value)} error={error?.fields.password} hint="Mínimo 8 caracteres, una mayúscula y un número." />
      <Button type="submit" loading={busy}>Guardar contraseña</Button>
    </form>
  </Panel>;
}
