/**
 * Application entry point for the live dashboard.
 *
 * Nothing below `AuthProvider` renders until the session is resolved, so no
 * screen can be reached without authentication.
 */
import { AuthProvider, useAuth } from './live/auth';
import { LoginScreen } from './live/login';
import { PortalShell } from './live/portal';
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
  // A portal identity is bound to one client: it gets the portal, never the
  // founder dashboard.
  if (!state.principal.corporate_scope) return <PortalShell />;
  return <Shell />;
}

export function Root() {
  return (
    <AuthProvider>
      <Gate />
    </AuthProvider>
  );
}
