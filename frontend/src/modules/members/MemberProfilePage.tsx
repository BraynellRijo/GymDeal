import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, ApiError } from '../../shared/api.ts';
import { daysText, formatDate } from '../../shared/format.ts';
import { Alert, EmptyState, LightBadge, PageHeader, Panel } from '../../shared/ui.tsx';
import type { Member } from './types.ts';

export function MemberProfilePage() {
  const { id } = useParams();
  const [member, setMember] = useState<Member | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    api<Member>(`/members/${id}`).then(setMember).catch(setError);
  }, [id]);

  if (error?.status === 404) return <EmptyState title="No encontramos a este socio" action={<Link className="btn btn-secondary" to="/socios">Volver a socios</Link>} />;
  if (error) return <Alert kind="error">{error.message}</Alert>;
  if (!member) return <p className="muted">Cargando…</p>;

  return (
    <div className="stack">
      <div>
        <Link to="/socios" className="link-back">
          ← Volver a socios
        </Link>
        <PageHeader title={member.full_name} subtitle={<LightBadge status={member.status} />} actions={
          <Link className="btn btn-primary" to={`/pagos?socio=${member.id}`}>Registrar pago</Link>
        } />
      </div>
      <div className="cards-2">
        <div className="code-card">
          <small>Código de acceso</small>
          <output aria-label="Código de acceso">{member.checkin_code}</output>
        </div>
        <Panel>
          <h3>Membresía</h3>
          <dl className="details" style={{ marginTop: '0.75rem' }}>
            <div>
              <dt>Plan</dt>
              <dd>{member.plan_name ?? 'Sin plan'}</dd>
            </div>
            <div>
              <dt>Vence</dt>
              <dd>
                {formatDate(member.membership_expires_at)} <span className="muted">· {daysText(member.days_remaining)}</span>
              </dd>
            </div>
          </dl>
        </Panel>
      </div>
      <Panel>
        <h3>Datos del socio</h3>
        <dl className="details" style={{ marginTop: '0.75rem' }}>
          <div>
            <dt>Documento</dt>
            <dd>{member.document}</dd>
          </div>
          <div>
            <dt>Correo</dt>
            <dd>{member.email}</dd>
          </div>
          <div>
            <dt>Teléfono</dt>
            <dd>{member.phone}</dd>
          </div>
          <div>
            <dt>Registrado</dt>
            <dd>{formatDate(member.created_at)}</dd>
          </div>
        </dl>
      </Panel>
    </div>
  );
}
