import { useEffect, useState } from 'react';
import { api, ApiError } from '../../shared/api.ts';
import { useAuth } from '../../shared/auth.tsx';
import { Alert, Button, Field, Panel } from '../../shared/ui.tsx';

interface Staff { id: number; name: string; email: string; is_active: boolean }
export function StaffPage() {
  const { me } = useAuth();
  const [staff, setStaff] = useState<Staff[]>([]);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const refresh = () => api<Staff[]>('/staff').then(setStaff);
  useEffect(() => {
    if (me?.role === 'DUENO') void refresh().catch(setError);
  }, [me?.role]);
  if (me?.role !== 'DUENO') return <Alert>No tienes permiso para esta acción.</Alert>;
  const run = async (operation: () => Promise<unknown>) => {
    setBusy(true); setError(null);
    try { await operation(); await refresh(); }
    catch (e) { setError(e instanceof ApiError ? e : new ApiError(0, 'NETWORK', 'No se pudo guardar. Inténtalo de nuevo.')); }
    finally { setBusy(false); }
  };
  return <section>
    <h1>Personal de recepción</h1>
    <p>Máximo 2 recepcionistas activos.</p>
    {error && <Alert>{error.message}</Alert>}
    <Panel><form onSubmit={event => {
      event.preventDefault();
      void run(async () => {
        await api('/staff', { body: { name, email, temp_password: password } });
        setName(''); setEmail(''); setPassword('');
      });
    }}>
      <Field label="Nombre" name="name" required value={name} onChange={e => setName(e.target.value)} error={error?.fields.name} />
      <Field label="Correo" name="email" type="email" required value={email} onChange={e => setEmail(e.target.value)} error={error?.fields.email} />
      <Field label="Contraseña temporal" name="temp_password" type="password" required minLength={8} value={password} onChange={e => setPassword(e.target.value)} error={error?.fields.temp_password} hint="Mínimo 8 caracteres, una mayúscula y un número." />
      <Button loading={busy} type="submit">Crear recepcionista</Button>
    </form></Panel>
    <ul>{staff.map(person => <li key={person.id}>
      <strong>{person.name}</strong> — {person.email} — {person.is_active ? 'Activo' : 'Inactivo'}
      <Button disabled={busy} variant="secondary" onClick={() => {
        if (window.confirm(`¿Deseas ${person.is_active ? 'desactivar' : 'reactivar'} a ${person.name}?`)) {
          void run(() => api(`/staff/${person.id}/active`, {method: 'PATCH', body: {active: !person.is_active}}));
        }
      }}>{person.is_active ? 'Desactivar' : 'Reactivar'}</Button>
    </li>)}</ul>
  </section>;
}
