import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../shared/api.ts';
import { useAction } from '../../shared/hooks.ts';
import { Alert, Button, ErrorAlert, Field, PageHeader, Panel } from '../../shared/ui.tsx';
import type { Member } from './types.ts';

const empty = { full_name: '', document: '', email: '', phone: '' };
type Form = typeof empty;

export function validate(f: Form): Partial<Record<keyof Form, string>> {
  const e: Partial<Record<keyof Form, string>> = {};
  const required = 'Este campo es obligatorio.';
  if (!f.full_name.trim()) e.full_name = required;
  if (!f.document.trim()) e.document = required;
  if (!f.email.trim()) e.email = required;
  else if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(f.email.trim())) e.email = 'Ingresa un correo válido. Ej.: nombre@correo.com.';
  const digits = f.phone.replace(/\D/g, '');
  if (!f.phone.trim()) e.phone = required;
  else if (!/^\+?[0-9][0-9 ()-]*[0-9]$/.test(f.phone.trim()) || digits.length < 7 || digits.length > 15) e.phone = 'Teléfono inválido. Ej.: 809-555-1234.';
  return e;
}

/** Alta de socio. Si el documento ya existe, muestra el perfil existente en lugar de duplicarlo. */
export function MemberFormPage() {
  const [form, setForm] = useState(empty);
  const [clientErrors, setClientErrors] = useState<ReturnType<typeof validate>>({});
  const [created, setCreated] = useState<Member | null>(null);

  const submit = useAction(async () => {
    setCreated(await api<Member>('/members', { body: form }));
  });
  const existing = submit.error?.code === 'MEMBER_DUPLICATE' ? (submit.error.extra.existing as Member) : null;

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

  if (created) {
    return (
      <div className="form-narrow stack">
        <PageHeader title="Socio registrado" subtitle={created.full_name} />
        <div className="code-card">
          <small>Código de acceso</small>
          <output aria-label="Código de acceso">{created.checkin_code}</output>
          <small>Dáselo al socio o búscalo luego por su documento.</small>
        </div>
        <Alert kind="info">Queda en rojo (sin membresía) hasta que registres su primer pago.</Alert>
        <div className="row">
          <Link className="btn btn-primary" to={`/socios/${created.id}`}>
            Ver perfil
          </Link>
          <Button
            variant="secondary"
            onClick={() => {
              setCreated(null);
              setForm(empty);
            }}
          >
            Registrar otro
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="form-narrow">
      <Link to="/socios" className="link-back">
        ← Volver a socios
      </Link>
      <PageHeader title="Nuevo socio" subtitle="Con su documento y un correo para los comprobantes." />
      <Panel>
        <form onSubmit={onSubmit} noValidate>
          <ErrorAlert error={submit.error} />
          {existing && (
            <Alert kind="warning">
              Ya existe un socio con ese documento: <Link to={`/socios/${existing.id}`}>{existing.full_name}</Link> (código {existing.checkin_code}).
            </Alert>
          )}
          <Field label="Nombre completo" name="full_name" autoComplete="off" value={form.full_name} onChange={set('full_name')} error={err('full_name')} />
          <Field label="Documento de identidad" name="document" autoComplete="off" value={form.document} onChange={set('document')} error={existing ? undefined : err('document')} hint="Cédula o pasaporte. Con o sin guiones." />
          <Field label="Correo electrónico" name="email" type="email" autoComplete="off" value={form.email} onChange={set('email')} error={err('email')} hint="Aquí recibirá sus comprobantes de pago." />
          <Field label="Teléfono" name="phone" type="tel" autoComplete="off" value={form.phone} onChange={set('phone')} error={err('phone')} hint="Ej.: 809-555-1234" />
          <Button type="submit" loading={submit.loading}>
            Registrar socio
          </Button>
        </form>
      </Panel>
    </div>
  );
}