import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { TrafficLight } from './icons.tsx';

/** Marco de las pantallas de acceso: a la izquierda el semáforo (qué hace GymDeal), a la derecha el formulario. */
export function AuthLayout({ title, subtitle, children, footer }: { title: string; subtitle?: ReactNode; children: ReactNode; footer?: ReactNode }) {
  return (
    <div className="auth">
      <aside className="auth-hero">
        <Link to="/" className="brand">
          <TrafficLight size="sm" />
          GymDeal
        </Link>
        <div className="hero-main">
          <TrafficLight size="lg" animate />
          <div>
            <h2>Sabe en un segundo quién puede entrar.</h2>
            <ul className="legend">
              <li className="l-verde">
                <span>
                  <strong>Verde</strong>Al día. Puede entrar.
                </span>
              </li>
              <li className="l-amarillo">
                <span>
                  <strong>Amarillo</strong>Vence en 3 días o menos. Recuérdale renovar.
                </span>
              </li>
              <li className="l-rojo">
                <span>
                  <strong>Rojo</strong>Vencido o sin pagos. Cobra antes de dejarlo pasar.
                </span>
              </li>
            </ul>
          </div>
        </div>
        <small>Socios, cobros y accesos para tu gimnasio.</small>
      </aside>
      <main className="auth-form">
        <div className="auth-card">
          <h1>{title}</h1>
          {subtitle && <p className="muted">{subtitle}</p>}
          {children}
          {footer && <p className="auth-foot">{footer}</p>}
        </div>
      </main>
    </div>
  );
}