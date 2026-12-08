import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, ApiError } from '../../shared/api.ts';
import { daysText, formatDate } from '../../shared/format.ts';
import { useDebounced } from '../../shared/hooks.ts';
import { Icon } from '../../shared/icons.tsx';
import { Alert, EmptyState, LightBadge, PageHeader } from '../../shared/ui.tsx';
import type { Light } from '../../shared/ui.tsx';
import type { MemberList } from './types.ts';

const FILTERS: { value: Light | ''; label: string; color?: string }[] = [
  { value: '', label: 'Todos' },
  { value: 'VERDE', label: 'Verde', color: 'var(--verde)' },
  { value: 'AMARILLO', label: 'Amarillo', color: 'var(--amarillo)' },
  { value: 'ROJO', label: 'Rojo', color: 'var(--rojo)' },
];

/** Buscador y listado de socios. Busca por nombre, documento o código; ignora mayúsculas y acentos. */
export function MembersPage() {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState<Light | ''>('');
  const [data, setData] = useState<MemberList | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const search = useDebounced(q.trim());

  useEffect(() => {
    let current = true; // descarta respuestas viejas si el usuario siguió escribiendo
    api<MemberList>('/members', { query: { q: search, status } })
      .then((d) => current && (setData(d), setError(null)))
      .catch((e: ApiError) => current && setError(e));
    return () => {
      current = false;
    };
  }, [search, status]);

  const filtering = Boolean(search || status);
  return (
    <>
      <PageHeader
        title="Socios"
        subtitle="Busca por nombre, documento o código."
        actions={
          <Link className="btn btn-primary" to="/socios/nuevo">
            <Icon name="plus" size={16} /> Nuevo socio
          </Link>
        }
      />
      <div className="toolbar">
        <label className="search">
          <span className="sr-only" hidden>Buscar socios</span>
          <Icon name="search" size={16} />
          <input type="search" placeholder="Nombre, documento o código" aria-label="Buscar socios" value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
        <div className="chips" role="group" aria-label="Filtrar por estado">
          {FILTERS.map((f) => (
            <button key={f.value} type="button" className="chip" aria-pressed={status === f.value} onClick={() => setStatus(f.value)}>
              {f.color && <i style={{ background: f.color }} />}
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {error && <Alert kind="error">{error.message}</Alert>}
      {data && data.items.length === 0 && (
        <div className="table-wrap">
          {filtering ? (
            <EmptyState
              title="No se encontraron socios"
              action={
                <Link className="btn btn-secondary" to="/socios/nuevo">
                  Registrar nuevo socio
                </Link>
              }
            >
              Revisa lo que escribiste o quita el filtro.
            </EmptyState>
          ) : (
            <EmptyState
              title="Aún no tienes socios"
              action={
                <Link className="btn btn-primary" to="/socios/nuevo">
                  Registrar el primero
                </Link>
              }
            >
              Cuando registres uno, aparecerá aquí con su código de acceso.
            </EmptyState>
          )}
        </div>
      )}
      {data && data.items.length > 0 && (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Socio</th>
                  <th>Documento</th>
                  <th>Plan</th>
                  <th>Vencimiento</th>
                  <th>Estado</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((m) => (
                  <tr key={m.id}>
                    <td>
                      <Link className="name" to={`/socios/${m.id}`}>
                        {m.full_name}
                      </Link>
                      <span className="sub">Código {m.checkin_code}</span>
                    </td>
                    <td>{m.document}</td>
                    <td>{m.plan_name ?? '—'}</td>
                    <td>
                      {formatDate(m.membership_expires_at)}
                      <span className="sub">{daysText(m.days_remaining)}</span>
                    </td>
                    <td>
                      <LightBadge status={m.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="count">
            {data.total} {data.total === 1 ? 'socio' : 'socios'}
          </p>
        </>
      )}
    </>
  );
}