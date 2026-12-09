/**
 * The application shell: navigation, the signed-in identity and the one place
 * that decides which screen is on. The blueprint deck stays reachable, clearly
 * labelled as reference material rather than live data.
 */
import { useEffect, useState } from 'react';
import { App as BlueprintApp } from '../deck-app';
import { useAuth } from './auth';
import { POLL_INTERVAL_MS, useLastRefreshAt } from './ui';
import {
  AgentsView,
  ApprovalsView,
  BudgetsView,
  ExceptionsView,
  OverviewView,
  SecurityView,
  TasksView,
} from './views';
import { DocumentsView, LedgerView, ReportsView } from './views-finance';
import {
  ClientsAdminView,
  OrganizationView,
  SystemHealthView,
  WorkflowMonitorView,
  WorkforceView,
} from './views-foundation';

type Tab =
  | 'overview'
  | 'approvals'
  | 'reports'
  | 'documents'
  | 'ledger'
  | 'tasks'
  | 'agents'
  | 'exceptions'
  | 'budgets'
  | 'security'
  | 'organization'
  | 'workforce'
  | 'clients'
  | 'workflows'
  | 'health'
  | 'blueprint';

const TABS: { id: Tab; label: string; hint: string }[] = [
  { id: 'overview', label: 'نظرة الشركة', hint: 'F-01' },
  { id: 'approvals', label: 'الموافقات', hint: 'F-07' },
  { id: 'reports', label: 'التقارير', hint: '21 F' },
  { id: 'documents', label: 'المستندات', hint: '6.10' },
  { id: 'ledger', label: 'المعاملات والقيود', hint: '12' },
  { id: 'tasks', label: 'المهام', hint: 'F-05' },
  { id: 'agents', label: 'الوكلاء', hint: 'F-09' },
  { id: 'organization', label: 'الهيكل', hint: 'F-02' },
  { id: 'workforce', label: 'سجل الوكلاء', hint: 'F-03' },
  { id: 'clients', label: 'العملاء', hint: 'F-04' },
  { id: 'workflows', label: 'سير العمل', hint: 'F-06' },
  { id: 'health', label: 'حالة النظام', hint: 'F-10' },
  { id: 'exceptions', label: 'الاستثناءات', hint: 'F-08' },
  { id: 'budgets', label: 'الميزانيات', hint: '16.3' },
  { id: 'security', label: 'الأمان', hint: '14.6' },
  { id: 'blueprint', label: 'البلوبرنت', hint: 'مرجع' },
];

function tabFromHash(): Tab {
  const raw = window.location.hash.replace('#', '');
  const found = TABS.find((tab) => tab.id === raw);
  return found ? found.id : 'overview';
}

export function Shell() {
  const { state, signOut } = useAuth();
  // Part 15.3: these screens poll rather than subscribe. The label states when
  // the browser last read the data, not that the data is live.
  const lastRefreshAt = useLastRefreshAt();
  const freshness = lastRefreshAt
    ? `آخر تحديث ${new Date(lastRefreshAt).toLocaleTimeString('en-GB', { hour12: false })} · تحديث تلقائي كل ${Math.round(POLL_INTERVAL_MS / 1000)} ثانية`
    : 'بيتم تحميل البيانات...';
  const [tab, setTab] = useState<Tab>(tabFromHash);

  useEffect(() => {
    const onHash = () => setTab(tabFromHash());
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  function go(next: Tab) {
    window.location.hash = next;
    setTab(next);
  }

  const principal = state.status === 'authenticated' ? state.principal : null;

  return (
    <div className="lv-root" dir="rtl" lang="ar">
      <header className="lv-topbar">
        <div className="lv-brand">
          <span className="lv-brand-mark">AI-COS</span>
          <span className="lv-brand-sub">لوحة المؤسس</span>
        </div>
        <nav className="lv-nav" aria-label="شاشات اللوحة">
          {TABS.map((item) => (
            <button
              key={item.id}
              type="button"
              data-tab={item.id}
              className={`lv-nav-item${tab === item.id ? ' is-on' : ''}${
                item.id === 'blueprint' ? ' lv-nav-ref' : ''
              }`}
              onClick={() => go(item.id)}
            >
              {item.label}
              <span className="lv-nav-hint">{item.hint}</span>
            </button>
          ))}
        </nav>
        <div className="lv-freshness" dir="rtl">
          <span data-freshness>{freshness}</span>
        </div>
        <div className="lv-user">
          <span className="lv-user-mail" dir="ltr">
            {principal?.email ?? '—'}
          </span>
          <span className="lv-user-role">{principal?.user_type === 'founder' ? 'مؤسس' : 'مستخدم'}</span>
          <button type="button" className="lv-btn lv-btn-small" onClick={signOut}>
            خروج
          </button>
        </div>
      </header>

      <main className="lv-main">
        {tab === 'overview' && <OverviewView />}
        {tab === 'approvals' && <ApprovalsView />}
        {tab === 'reports' && <ReportsView />}
        {tab === 'documents' && <DocumentsView />}
        {tab === 'ledger' && <LedgerView />}
        {tab === 'tasks' && <TasksView />}
        {tab === 'agents' && <AgentsView />}
        {tab === 'exceptions' && <ExceptionsView />}
        {tab === 'budgets' && <BudgetsView />}
        {tab === 'security' && <SecurityView />}
        {tab === 'organization' && <OrganizationView />}
        {tab === 'workforce' && <WorkforceView />}
        {tab === 'clients' && <ClientsAdminView />}
        {tab === 'workflows' && <WorkflowMonitorView />}
        {tab === 'health' && <SystemHealthView />}
        {tab === 'blueprint' && (
          <div className="lv-view">
            <p className="lv-ref-banner" role="note">
              الشاشة دي عرض البلوبرنت (بيانات نموذجية مكتوبة في الكود) للرجوع للهيكل والتصميم. مش بتقرا من الـ API ومش
              بتعرض شغل حقيقي.
            </p>
            <BlueprintApp />
          </div>
        )}
      </main>
    </div>
  );
}
