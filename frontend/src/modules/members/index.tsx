import type { ClientModule } from '../../shared/module.ts';
import { MemberFormPage } from './MemberFormPage.tsx';
import { MemberProfilePage } from './MemberProfilePage.tsx';
import { MembersPage } from './MembersPage.tsx';

export const membersModule: ClientModule = {
  routes: [
    { path: '/socios', element: <MembersPage /> },
    { path: '/socios/nuevo', element: <MemberFormPage /> },
    { path: '/socios/:id', element: <MemberProfilePage /> },
  ],
  nav: [{ to: '/socios', label: 'Socios', icon: 'users' }],
};