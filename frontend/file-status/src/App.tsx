/**
 * The published File's page: two views behind one switch.
 *
 * This file is hand-maintained for the Files project. It is the entry the Files
 * renderer builds (`src/App.tsx` exporting `App`), it is not generated, and it is
 * not one of the copies `backend/scripts/sync_file_sources.py` writes. The board
 * is `board.tsx`; the application view is the live app's own `Root` from
 * `./root`, which is a copy of `frontend/src/root.tsx` and is kept in step by the
 * same script.
 *
 * What the application view is today: the real application screens, not a demo
 * stub. `./api/client.ts` is the real client, a copy with its base URL taken from
 * `./api/config.ts`, and that constant names an external API host. The File
 * carries no credential: whoever opens it signs in on the app's own login screen.
 *
 * ADR-001 (`docs/architecture/ADR-001-frontend-application-boundaries.md`) requires
 * the application demonstration to use synthetic data through an isolated Demo
 * Stub. This page does not meet that requirement yet: it is a documented
 * deviation from the record, and restoring the stub is deferred to FIT-1 there.
 *
 * The opening view can be picked with the route `/app` or the hash `#app`. The
 * hash is only read, never written: the platform owns the fragment on a preview
 * link.
 */
import { useState } from 'react';
import { StatusBoard } from './board';
import { Root as LiveApp } from './root';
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

export function App() {
  const [view, setView] = useState<View>(() => (opensOnApp() ? 'app' : 'board'));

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
            التطبيق (متصل بالـAPI الحقيقي)
          </button>
        </div>
      </div>
      {view === 'app' ? (
        <div className="fs-app">
          <LiveApp />
        </div>
      ) : (
        <StatusBoard />
      )}
    </div>
  );
}
