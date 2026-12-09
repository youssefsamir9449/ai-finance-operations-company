/**
 * The File's page: the status board, and a tab that says where the real
 * dashboard runs. The File cannot host the dashboard itself: see signpost.tsx.
 */
import { useState } from 'react';
import { StatusBoard } from './board';
import { AppSignpost } from './signpost';
import './style.css';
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
            حالة الشغل (مولّدة من التشغيل)
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={view === 'app'}
            onClick={() => setView('app')}
          >
            التطبيق (على السيرفر)
          </button>
        </div>
      </div>
      {view === 'app' ? (
        <div className="fs-app">
          <AppSignpost />
        </div>
      ) : (
        <StatusBoard />
      )}
    </div>
  );
}
