/**
 * Application entry point for the live dashboard.
 *
 * Nothing below `AuthProvider` renders until the session is resolved, so no
 * screen can be reached without authentication.
 */
import { AuthProvider, useAuth } from './live/auth';
import { LoginScreen } from './live/login';
import { Shell } from './live/shell';
import './live/live.css';

function Gate() {
  const { state } = useAuth();
  if (state.status === 'checking') {
    return (
      <div className="lv-root lv-boot" dir="rtl" lang="ar">
        <span>بيتم التحقق من الجلسة…</span>
      </div>
    );
  }
  if (state.status === 'anonymous') return <LoginScreen />;
  return <Shell />;
}

export function Root() {
  return (
    <AuthProvider>
      <Gate />
    </AuthProvider>
  );
}
