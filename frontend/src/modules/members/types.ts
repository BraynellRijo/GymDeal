import type { Light } from '../../shared/ui.tsx';

export interface Member {
  id: number;
  full_name: string;
  document: string;
  email: string;
  phone: string;
  checkin_code: string;
  membership_expires_at: string | null;
  status: Light;
  days_remaining: number | null; // >= 0 restantes; < 0 atraso; null = sin pagos
  plan_name: string | null;
  created_at: string;
}

export interface MemberList {
  items: Member[];
  total: number;
}