/**
 * Authentication state for the whole app.
 *
 * A token in session storage is validated against `GET /auth/me` on load, so a
 * revoked or expired session lands on the login screen instead of a half-loaded
 * dashboard. Nothing renders the app shell until this resolves.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { ApiError, clearToken, getToken, login as loginRequest, me } from '../api/client';
import type { Principal } from '../api/types';

type AuthState =
  | { status: 'checking' }
  | { status: 'anonymous'; error: string | null }
  | { status: 'authenticated'; principal: Principal };

interface AuthContextValue {
  state: AuthState;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ status: 'checking' });

  useEffect(() => {
    let cancelled = false;
    const token = getToken();
    if (!token) {
      setState({ status: 'anonymous', error: null });
      return;
    }
    me()
      .then((principal) => {
        if (!cancelled) setState({ status: 'authenticated', principal });
      })
      .catch(() => {
        clearToken();
        if (!cancelled) setState({ status: 'anonymous', error: 'انتهت الجلسة. سجّل الدخول تاني.' });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const signIn = useCallback(async (email: string, password: string) => {
    setState({ status: 'checking' });
    try {
      const result = await loginRequest(email.trim(), password);
      setState({ status: 'authenticated', principal: result.principal });
    } catch (error) {
      const message =
        error instanceof ApiError
          ? error.status === 401
            ? 'الإيميل أو الباسورد غلط.'
            : error.message
          : 'حصل خطأ غير متوقع.';
      setState({ status: 'anonymous', error: message });
      throw error;
    }
  }, []);

  const signOut = useCallback(() => {
    clearToken();
    setState({ status: 'anonymous', error: null });
  }, []);

  const value = useMemo<AuthContextValue>(() => ({ state, signIn, signOut }), [state, signIn, signOut]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside AuthProvider');
  return context;
}
