import { Link } from 'react-router-dom';
import { useAuth } from '../../shared/auth.tsx';
import { PageHeader, Panel, LightBadge } from '../../shared/ui.tsx';

export function HomePage() {
  const { me } = useAuth();
  const first = me?.name.split(' ')[0] ?? '';
  return (
    <>
      <PageHeader
        title={`Hola, ${first}`}
        subtitle={`Esto es lo que puedes hacer hoy en ${me?.gym_name}.`}
        actions={
          <Link className="btn btn-primary" to="/socios/nuevo">
            Registrar socio
          </Link>
        }
      />
      <div className="cards-2">
        <Panel>
          <h2>Socios</h2>
          <p className="muted" style={{ marginTop: '0.375rem' }}>
            Registra a quien se inscribe, búscalo por nombre, documento o código y mira de un vistazo quién está al día.
          </p>
          <div className="row" style={{ marginTop: '1rem' }}>
            <Link className="btn btn-secondary" to="/socios">
              Ver socios
            </Link>
          </div>
        </Panel>
        <Panel>
          <h2>Cómo se lee el semáforo</h2>
          <div className="light-list">
            <div>
              <LightBadge status="VERDE" />
              <span className="muted">Más de 3 días de vigencia.</span>
            </div>
            <div>
              <LightBadge status="AMARILLO" />
              <span className="muted">Vence en 3 días o menos, o vence hoy.</span>
            </div>
            <div>
              <LightBadge status="ROJO" />
              <span className="muted">Vencido, o todavía sin pagos.</span>
            </div>
          </div>
        </Panel>
      </div>
    </>
  );
}