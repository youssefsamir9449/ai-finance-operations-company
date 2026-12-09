/**
 * Small shared pieces for the live screens: a data hook, number and date
 * formatting, status pills and the loading/error states.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError } from '../api/client';

export interface AsyncState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
  reload: () => void;
}

export function useAsync<T>(loader: (signal: AbortSignal) => Promise<T>, deps: unknown[] = []): AsyncState<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [nonce, setNonce] = useState(0);
  const loaderRef = useRef(loader);
  loaderRef.current = loader;

  useEffect(() => {
    const controller = new AbortController();
    let cancelled = false;
    setLoading(true);
    loaderRef.current(controller.signal)
      .then((value) => {
        if (cancelled) return;
        setData(value);
        setError(null);
      })
      .catch((reason: unknown) => {
        if (cancelled) return;
        if (reason instanceof DOMException && reason.name === 'AbortError') return;
        setError(reason instanceof ApiError ? reason.message : 'تعذّر تحميل البيانات.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
      controller.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nonce, ...deps]);

  const reload = useCallback(() => setNonce((value) => value + 1), []);
  return { data, error, loading, reload };
}

export function num(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—';
  const parsed = typeof value === 'string' ? Number(value) : value;
  if (Number.isNaN(parsed)) return String(value);
  return parsed.toLocaleString('en-US');
}

export function money(amount: string | number | null | undefined, currency: string | null): string {
  if (amount === null || amount === undefined || amount === '') return '—';
  const parsed = typeof amount === 'string' ? Number(amount) : amount;
  if (Number.isNaN(parsed)) return '—';
  const shown = parsed.toLocaleString('en-US', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });
  return `${shown} ${currency ?? ''}`.trim();
}

export function when(value: string | null | undefined): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  // Latin digits in a fixed order, so the value reads the same inside RTL text.
  return date.toLocaleString('en-GB', {
    timeZone: 'Africa/Cairo',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });
}

const STATUS_LABEL: Record<string, string> = {
  proposed: 'مقترح',
  development: 'قيد التطوير',
  testing: 'اختبار',
  approved: 'معتمد',
  active: 'فعّال',
  suspended: 'موقوف',
  retired: 'متقاعد',
  prospect: 'محتمل',
  qualified: 'مؤهّل',
  proposal: 'عرض',
  onboarding: 'تأهيل',
  live: 'شغّال',
  churned: 'منسحب',
  pending: 'مستني',
  ready: 'جاهز',
  assigned: 'متسند',
  in_progress: 'قيد العمل',
  waiting_handoff: 'بانتظار تسليم',
  completed: 'خلصت',
  failed: 'فشلت',
  cancelled: 'ملغاة',
  interrupted: 'اتقطعت',
  approved_decision: 'موافَق عليه',
  rejected: 'مرفوض',
  expired: 'منتهي',
  open: 'مفتوح',
  resolved: 'محلول',
  escalated: 'مصعّد',
};

export function statusLabel(value: string | null | undefined): string {
  if (!value) return '—';
  return STATUS_LABEL[value] ?? value;
}

const TONE: Record<string, 'ok' | 'warn' | 'bad' | 'info'> = {
  active: 'ok',
  live: 'ok',
  approved: 'ok',
  completed: 'ok',
  resolved: 'ok',
  ready: 'info',
  in_progress: 'info',
  assigned: 'info',
  pending: 'warn',
  waiting_handoff: 'warn',
  interrupted: 'warn',
  proposal: 'warn',
  failed: 'bad',
  cancelled: 'bad',
  rejected: 'bad',
  suspended: 'bad',
  escalated: 'bad',
  critical: 'bad',
  high: 'warn',
  medium: 'info',
  low: 'ok',
};

export function tone(value: string | null | undefined): 'ok' | 'warn' | 'bad' | 'info' | 'mute' {
  if (!value) return 'mute';
  return TONE[value] ?? 'mute';
}

export function Pill({ value }: { value: string | null | undefined }) {
  return <span className={`lv-pill lv-pill-${tone(value)}`}>{statusLabel(value)}</span>;
}

export function Panel({
  title,
  hint,
  children,
  aside,
}: {
  title: string;
  hint?: string;
  children: React.ReactNode;
  aside?: React.ReactNode;
}) {
  return (
    <section className="lv-panel">
      <header className="lv-panel-head">
        <div>
          <h2>{title}</h2>
          {hint && <p className="lv-hint">{hint}</p>}
        </div>
        {aside}
      </header>
      {children}
    </section>
  );
}

export function Loading({ what }: { what: string }) {
  return <p className="lv-muted">بيتم تحميل {what} من الـ API…</p>;
}

export function Failure({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="lv-failure" role="alert">
      <span>{message}</span>
      <button type="button" className="lv-btn" onClick={onRetry}>
        حاول تاني
      </button>
    </div>
  );
}
