import { useEffect, useRef, useState } from 'react';
import type { FormEvent, SelectHTMLAttributes } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, ApiError } from '../../shared/api.ts';
import { useAuth } from '../../shared/auth.tsx';
import { formatDate } from '../../shared/format.ts';
import { useAction, useDebounced } from '../../shared/hooks.ts';
import { Alert, Button, ErrorAlert, Field, LightBadge, PageHeader, Panel } from '../../shared/ui.tsx';
import type { Member, MemberList } from '../members/types.ts';

type Plan = { id: number; name: string; price: string; duration_days: number };
type Shift = { id: number };
type Payment = { id: number; member_id: number; valid_through: string; receipt_status: 'ENVIADO' | 'NO_ENVIADO' };
type Draft = { member_id: string; plan_id: string; method: string; reference: string };
const money = new Intl.NumberFormat('es-DO', { style: 'currency', currency: 'DOP' });

function SelectField({ name, label, error, children, ...props }: SelectHTMLAttributes<HTMLSelectElement> & {
  name: string; label: string; error?: string;
}) {
  const id = `payment-${name}`;
  return <div className={`field${error ? ' has-error' : ''}`}>
    <label htmlFor={id}>{label}</label>
    <select {...props} name={name} id={id} aria-invalid={Boolean(error)} aria-describedby={error ? `${id}-error` : undefined}>
      {children}
    </select>
    {error && <small id={`${id}-error`} className="field-error" role="alert">{error}</small>}
  </div>;
}

export function PaymentPage({ memberId, onPaid }: { memberId?: number; onPaid?: (row: Member) => void } = {}) {
  const { me } = useAuth();
  const [params] = useSearchParams();
  const selected = memberId ? String(memberId) : params.get('socio') ?? '';
  const reception = me?.role === 'RECEPCION';
  const [draft, setDraft] = useState<Draft>({ member_id: selected, plan_id: '', method: '', reference: '' });
  const [query, setQuery] = useState('');
  const search = useDebounced(query);
  const [members, setMembers] = useState<Member[]>([]);
  const [preset, setPreset] = useState<Member | null>(null);
  const [plans, setPlans] = useState<Plan[] | null>(null);
  const [shift, setShift] = useState<Shift | null | undefined>(undefined);
  const [error, setError] = useState<ApiError | null>(null);
  const [memberError, setMemberError] = useState<ApiError | null>(null);
  const [payment, setPayment] = useState<Payment | null>(null);
  const [updatedMember, setUpdatedMember] = useState<Member | null>(null);
  const [openingCash, setOpeningCash] = useState('');
  const [planName, setPlanName] = useState('');
  const [planPrice, setPlanPrice] = useState('');
  const submitting = useRef(false);
  const attempt = useRef<{ signature: string; key: string } | null>(null);

  useEffect(() => {
    let active = true;
    api<Plan[]>('/plans').then((rows) => { if (active) setPlans(rows); }).catch((e: ApiError) => { if (active) setError(e); });
    if (reception) api<Shift | null>('/shifts/current').then((row) => { if (active) setShift(row); }).catch((e: ApiError) => { if (active) setError(e); });
    if (/^\d+$/.test(selected)) api<Member>(`/members/${selected}`).then((row) => { if (active) setPreset(row); }).catch((e: ApiError) => { if (active) setMemberError(e); });
    return () => { active = false; };
  }, [reception, selected]);

  useEffect(() => {
    let active = true;
    api<MemberList>('/members', { query: { q: search } }).then(({ items }) => {
      if (active) { setMembers(items); setMemberError(null); }
    }).catch((e: ApiError) => { if (active) setMemberError(e); });
    return () => { active = false; };
  }, [search]);

  const plansAction = useAction(() => api<Plan>('/plans', { body: { name: planName, price: planPrice } }));
  const shiftAction = useAction(() => api<Shift>('/shifts', { body: { opening_cash: openingCash } }));
  const paymentAction = useAction(async (body: object, key: string) => {
    try {
      return await api<Payment>('/payments', { body, idempotencyKey: key });
    } catch (cause) {
      if (cause instanceof ApiError && cause.code === 'SHIFT_REQUIRED') setShift(null);
      throw cause;
    }
  });
  const chosenPlan = plans?.find((plan) => String(plan.id) === draft.plan_id);
  const editable = !paymentAction.loading;

  function change<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((previous) => ({ ...previous, [key]: value }));
  }

  async function submitPayment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting.current || payment || (reception && !shift)) return;
    submitting.current = true;
    try {
      const body = {
        member_id: draft.member_id ? Number(draft.member_id) : undefined,
        plan_id: draft.plan_id ? Number(draft.plan_id) : undefined,
        method: draft.method || undefined,
        reference: draft.method === 'TRANSFERENCIA' ? draft.reference.trim() || null : null,
      };
      const signature = JSON.stringify(body);
      if (attempt.current?.signature !== signature) attempt.current = { signature, key: crypto.randomUUID() };
      const result = await paymentAction.run(body, attempt.current.key);
      if (result) {
        setPayment(result);
        api<Member>(`/members/${result.member_id}`).then((row) => {
          setUpdatedMember(row);
          onPaid?.(row);
        }).catch(() => undefined);
      }
    } finally {
      submitting.current = false;
    }
  }

  if (payment) return <div className="stack">
    <PageHeader title="Pago registrado" />
    <Alert kind="success">Nueva vigencia hasta el {formatDate(`${payment.valid_through}T12:00:00Z`)}.</Alert>
    {payment.receipt_status === 'NO_ENVIADO' && <Alert kind="warning">El pago se registró. El comprobante no pudo enviarse por correo.</Alert>}
    {updatedMember && <p>Estado de acceso <LightBadge status={updatedMember.status} /></p>}
    <div className="row">
      <Link className="btn btn-secondary" to={`/socios/${payment.member_id}`}>Ver socio</Link>
      <Button onClick={() => {
        attempt.current = null;
        setPayment(null);
        setUpdatedMember(null);
        setDraft({ member_id: memberId ? String(memberId) : '', plan_id: '', method: '', reference: '' });
      }}>Nuevo pago</Button>
    </div>
  </div>;

  const options = preset && !members.some((row) => row.id === preset.id) ? [preset, ...members] : members;
  return <div className="stack">
    <PageHeader title="Registrar pago" />
    {error && <Alert>{error.message}</Alert>}
    {reception && shift === null && <Panel>
      <form className="stack" onSubmit={async (event) => {
        event.preventDefault();
        const result = await shiftAction.run();
        if (result) setShift(result);
      }}>
        <h2>Abrir turno</h2>
        <p>Declara el fondo inicial antes de registrar cobros.</p>
        <ErrorAlert error={shiftAction.error} />
        <Field label="Fondo inicial (RD$)" name="opening_cash" type="number" min="0" step="0.01" value={openingCash} error={shiftAction.fields.opening_cash} onChange={(e) => setOpeningCash(e.target.value)} required />
        <Button loading={shiftAction.loading}>Abrir turno</Button>
      </form>
    </Panel>}
    {me?.role === 'DUENO' && plans?.length === 0 && <Panel>
      <form className="stack" onSubmit={async (event) => {
        event.preventDefault();
        const result = await plansAction.run();
        if (result) { setPlans([result]); change('plan_id', String(result.id)); }
      }}>
        <h2>Crear plan de 30 días</h2>
        <ErrorAlert error={plansAction.error} />
        <Field label="Nombre del plan" name="name" value={planName} maxLength={120} error={plansAction.fields.name} onChange={(e) => setPlanName(e.target.value)} required />
        <Field label="Precio (RD$)" name="price" value={planPrice} type="number" min="0.01" step="0.01" error={plansAction.fields.price} onChange={(e) => setPlanPrice(e.target.value)} required />
        <Button loading={plansAction.loading}>Crear plan</Button>
      </form>
    </Panel>}
    <Panel>
      <form className="stack" onSubmit={submitPayment} noValidate>
        {paymentAction.error?.code !== 'SHIFT_REQUIRED' && <ErrorAlert error={paymentAction.error} />}
        {memberError && <Alert>{memberError.message}</Alert>}
        {!memberId && <Field label="Buscar socio" name="search" value={query} maxLength={100} onChange={(e) => setQuery(e.target.value)} disabled={!editable} />}
        <SelectField name="member_id" label="Socio" value={draft.member_id} disabled={!editable || Boolean(memberId)} error={paymentAction.fields.member_id} onChange={(e) => {
          setPreset(options.find((row) => String(row.id) === e.target.value) ?? null);
          change('member_id', e.target.value);
        }}>
          <option value="">Selecciona un socio</option>
          {options.map((row) => <option key={row.id} value={row.id}>{row.full_name} · {row.document}</option>)}
        </SelectField>
        <SelectField name="plan_id" label="Plan" value={draft.plan_id} disabled={!editable} error={paymentAction.fields.plan_id} onChange={(e) => change('plan_id', e.target.value)}>
          <option value="">Selecciona un plan activo</option>
          {plans?.map((plan) => <option key={plan.id} value={plan.id}>{plan.name} · {plan.duration_days} días</option>)}
        </SelectField>
        <Field label="Monto" name="amount" value={chosenPlan ? money.format(Number(chosenPlan.price)) : ''} readOnly />
        <SelectField name="method" label="Método de pago" value={draft.method} disabled={!editable} error={paymentAction.fields.method} onChange={(e) => change('method', e.target.value)}>
          <option value="">Selecciona un método</option>
          <option value="EFECTIVO">Efectivo</option>
          <option value="TRANSFERENCIA">Transferencia</option>
        </SelectField>
        {draft.method === 'TRANSFERENCIA' && <Field label="Referencia o banco" name="reference" value={draft.reference} maxLength={50} disabled={!editable} error={paymentAction.fields.reference} onChange={(e) => change('reference', e.target.value)} />}
        <Button loading={paymentAction.loading} disabled={plans === null || (reception && !shift)}>Confirmar pago</Button>
      </form>
    </Panel>
  </div>;
}
