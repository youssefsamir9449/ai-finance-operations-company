/**
 * Login screen (TIS-001 Part 8.3: no screen exists without authentication).
 *
 * The only credentials the page will prefill are the development bootstrap
 * account, and only in a development build: `import.meta.env.DEV` is replaced
 * with `false` by a production build, so the hint cannot appear in one.
 */
import { useState, type FormEvent } from 'react';
import { useAuth } from './auth';
import { formFallback } from './ui';

// Adapted for the File build: it compiles these sources to a static bundle with
// no `import.meta.env` at all, so the environment is empty here and the
// development hint is always off. The live app keeps the real lookup.
const ENV: Record<string, string | boolean | undefined> = {};
const DEV_EMAIL = (ENV.VITE_DEV_LOGIN_EMAIL as string | undefined) ?? '';
const DEV_PASSWORD = (ENV.VITE_DEV_LOGIN_PASSWORD as string | undefined) ?? '';
const DEV_HINT_ENABLED = ENV.DEV === true && Boolean(DEV_EMAIL && DEV_PASSWORD);

export function LoginScreen() {
  const { state, signIn } = useAuth();
  const [email, setEmail] = useState(DEV_HINT_ENABLED ? DEV_EMAIL : '');
  const [password, setPassword] = useState(DEV_HINT_ENABLED ? DEV_PASSWORD : '');
  const [busy, setBusy] = useState(false);
  const error = state.status === 'anonymous' ? state.error : null;

  async function attempt() {
    if (busy) return;
    setBusy(true);
    try {
      await signIn(email, password);
    } catch {
      /* the provider already turned it into a message */
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void attempt();
  }

  // The embedded page cannot submit a form natively; see `formFallback`.
  const submit = formFallback(() => {
    void attempt();
  });

  return (
    <div className="lv-root lv-login-wrap" dir="rtl" lang="ar">
      <form className="lv-login" onSubmit={onSubmit} {...submit.form}>
        <div className="lv-login-mark" aria-hidden="true">
          AI-COS
        </div>
        <h1 className="lv-login-title">تسجيل الدخول</h1>
        <p className="lv-login-sub">لوحة المؤسس بقت بتقرا من الـ API الحقيقي. مفيش شاشة بتفتح من غير تسجيل دخول.</p>

        <label className="lv-field">
          <span>الإيميل</span>
          <input
            type="email"
            name="email"
            autoComplete="username"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            dir="ltr"
          />
        </label>

        <label className="lv-field">
          <span>الباسورد</span>
          <input
            type="password"
            name="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            dir="ltr"
          />
        </label>

        {error && (
          <p className="lv-error" role="alert">
            {error}
          </p>
        )}

        <button type="submit" className="lv-btn lv-btn-primary" disabled={busy} {...submit.button}>
          {busy ? 'بيدخل…' : 'دخول'}
        </button>

        {DEV_HINT_ENABLED && (
          <p className="lv-dev-hint">
            حساب تطوير محلي (Bootstrap) — بيظهر في بناء التطوير بس، ومش موجود في بناء الإنتاج.
          </p>
        )}
      </form>
    </div>
  );
}
