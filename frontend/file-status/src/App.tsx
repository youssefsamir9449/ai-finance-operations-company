/**
 * The published File's page: two views behind one switch.
 *
 * This file is hand-maintained for the Files project. It is the entry the Files
 * renderer builds (`src/App.tsx` exporting `App`), it is not generated, and it is
 * not one of the copies `backend/scripts/sync_file_sources.py` writes.
 *
 * The two views, and why they are different things:
 *
 * 1. `./board` is the engineering-status board: this repository's test, migration,
 *    defect and blocker figures, generated into `status.generated.json` by a real
 *    run. Nothing on it is invented.
 * 2. `./root` is the application demonstration. Its screens are the operational
 *    app's own screens, copied from `frontend/src` by the sync script, but their
 *    data boundary is `./api/client`, a Demo Stub that answers from
 *    `./demo/fixtures` in memory. ADR-001 section 6.2 (FIT-1) requires exactly
 *    that: the demonstration must not authenticate against, read from, or write
 *    to any real backend or external API. It carries no host, no token and no
 *    network transport, so it works with no backend running at all.
 *
 * What a visitor gets in the application view: a synthetic founder identity in
 * the founder shell, a synthetic client identity in the client portal, and a
 * switch between the two. Every action is a local simulation that a reload
 * discards, which the permanent banner states and each screen repeats.
 *
 * The opening view can be picked with the route `/app` or the hash `#app`. The
 * hash is only read, never written: the platform owns the fragment on a preview
 * link.
 */
import { useState } from 'react';
import { StatusBoard } from './board';
import { Root as LiveApp } from './root';
import { AGENTS, DIVISIONS, ROLES } from './blueprint';
import { DEMO_PERSONAS, getPersona, setPersona, type DemoPersona } from './demo/session';
import './style.css';
import './live/live.css';
import './demo.css';

type View = 'board' | 'app';

type HostWindow = {
  instinctFile?: { initialRoute?: string };
  location?: { hash?: string };
};

function opensOnApp(): boolean {
  // The local renderer has no `window.location`, so every host read is guarded.
  const host = (globalThis as { window?: HostWindow }).window;
  const route = host?.instinctFile?.initialRoute;
  if (route && route.replace(/\/+$/, '') === '/app') return true;
  return (host?.location?.hash ?? '').replace('#', '') === 'app';
}

/** The one sentence the demonstration may never hide. */
const DEMO_NOTICE =
  'عرض تجريبي ببيانات اصطناعية فقط. لا يوجد اتصال بالخادم أو ببيانات العملاء الحقيقية. الإجراءات محاكاة محلية وتُمسح عند إعادة التحميل.';

export function App() {
  const [view, setView] = useState<View>(() => (opensOnApp() ? 'app' : 'board'));
  const [persona, setPersonaState] = useState<DemoPersona>(() => getPersona());

  function choosePersona(next: DemoPersona) {
    setPersona(next);
    // Remounting the demonstration re-reads the synthetic identity, so no screen
    // can keep showing the previous persona's data.
    setPersonaState(next);
  }

  return (
    <div className="fs-root">
      <div className="fs-top">
        <div className="fs-switch" role="tablist" aria-label="اختيار العرض">
          <span className="fs-switch-label">العرض:</span>
          <button
            type="button"
            role="tab"
            aria-selected={view === 'board'}
            onClick={() => setView('board')}
          >
            اللوحة (خريطة المكتب)
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={view === 'app'}
            onClick={() => setView('app')}
          >
            التطبيق (عرض تجريبي ببيانات اصطناعية)
          </button>
        </div>
        {view === 'app' ? (
          <>
            <div className="fs-switch" role="group" aria-label="شخصية العرض التجريبي" data-persona-switch>
              <span className="fs-switch-label">الشخصية:</span>
              {DEMO_PERSONAS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  data-persona={item.id}
                  title={item.description}
                  aria-pressed={persona === item.id}
                  aria-selected={persona === item.id}
                  onClick={() => choosePersona(item.id)}
                >
                  {item.label}
                </button>
              ))}
            </div>
            <p className="fs-demo-banner" role="note" data-demo-banner>
              <strong>بيانات اصطناعية.</strong> {DEMO_NOTICE}
            </p>
            <p className="fs-demo-org" data-demo-org-summary>
              الهيكل والوظايف جوّه العرض مش من عندنا: دول أرقام البلوبرنت المعتمد اللي الملف شايله —{' '}
              {DIVISIONS.length} أقسام، {ROLES.length} دور، {ROLES.filter((role) => role.active).length}{' '}
              نشط في المرحلة 1، {ROLES.filter((role) => !role.active).length} غير نشط، و
              {AGENTS.length} وكلاء.
            </p>
          </>
        ) : null}
      </div>
      {view === 'app' ? (
        <div className="fs-app">
          <LiveApp key={persona} />
        </div>
      ) : (
        <StatusBoard />
      )}
    </div>
  );
}
