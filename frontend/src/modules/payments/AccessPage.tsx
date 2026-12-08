import { useState } from 'react';
import { api } from '../../shared/api.ts';
import { formatDate } from '../../shared/format.ts';
import { useAction } from '../../shared/hooks.ts';
import { Button, ErrorAlert, Field, LightBadge, PageHeader, Panel } from '../../shared/ui.tsx';
import type { Member } from '../members/types.ts';
import { PaymentPage } from './PaymentPage.tsx';

export function AccessPage() {
  const [code, setCode] = useState('');
  const [member, setMember] = useState<Member | null>(null);
  const [collecting, setCollecting] = useState(false);
  const lookup = useAction(() => api<Member>('/members/access', { query: { code: code.trim() } }));

  return <div className="stack">
    <PageHeader title="Vigencia para el acceso" />
    <Panel>
      <form className="stack" onSubmit={async (event) => {
        event.preventDefault();
        if (!code.trim() || lookup.loading) return;
        setCollecting(false);
        setMember((await lookup.run()) ?? null);
      }}>
        <Field label="Documento o código de acceso" name="code" value={code} maxLength={30} onChange={(event) => setCode(event.target.value)} required />
        <ErrorAlert error={lookup.error} />
        <Button loading={lookup.loading}>Consultar vigencia</Button>
      </form>
    </Panel>
    {member && <Panel>
      <h2>{member.full_name}</h2>
      <p role="status"><LightBadge status={member.status} /> · {member.membership_expires_at ? `Vence el ${formatDate(member.membership_expires_at)}` : 'Sin membresía activa'}</p>
      {!collecting && <Button onClick={() => setCollecting(true)}>Registrar pago del socio</Button>}
    </Panel>}
    {collecting && member && <PaymentPage key={member.id} memberId={member.id} onPaid={setMember} />}
  </div>;
}
