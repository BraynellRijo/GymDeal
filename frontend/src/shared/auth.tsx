import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { api, ApiError, tokenStore } from './api.ts';
import type { Role } from './module.ts';

export interface Me {
  id: number;
  name: string;
  email: string;
  role: Role;
  gym_id: number;
  gym_name: string;
  must_change_password: boolean;
}

interface AuthValue {
  me: Me | null;
  loading: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(Boolean(tokenStore.get()));

  const loadMe = useCallback(async () => {
    try {
      setMe(await api<Me>('/auth/me'));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) tokenStore.clear(); // sesión vencida o cuenta desactivada
      setMe(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (tokenStore.get()) void loadMe();
  }, [loadMe]);

  const value = useMemo<AuthValue>(
    () => ({
      me,
      loading,
      signIn: async (email, password) => {
        const { access_token } = await api<{ access_token: string }>('/auth/login', { body: { email, password } });
        tokenStore.set(access_token);
        await loadMe();
      },
      signOut: () => {
        tokenStore.clear();
        setMe(null);
      },
    }),
    [me, loading, loadMe],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth debe usarse dentro de <AuthProvider>');
  return ctx;
}