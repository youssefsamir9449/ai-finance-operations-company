/**
 * The published File's page: two views behind one switch.
 *
 * This file is the entry the Files renderer builds (`src/App.tsx` exporting
 * `App`), not `main.tsx`. The board is `board.tsx`; the app view is the live
 * app's own `Root` from `frontend/src/live/`, running against the demo stub in
 * `api/client.ts` because a File cannot reach the backend.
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
            حالة الشغل (مولّدة من التشغيل)
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={view === 'app'}
            onClick={() => setView('app')}
          >
            التطبيق (بيانات ديمو)
          </button>
        </div>
        {view === 'app' && (
          <p className="fs-demo-banner" role="note">
            <strong>ديمو:</strong> الشاشة دي هي واجهة التشغيل نفسها، شغالة على بيانات مزروعة جوه
            الملف (<code>stub/seed.ts</code>) بدل الباك إند. الأرقام والعملاء والمستندات اللي بتشوفها
            كلها أمثلة مكتوبة بإيد، مش مقاسة ومش من قاعدة البيانات، وأي زرار هنا بيعمل تغيير في
            الصفحة بس وبيروح مع إعادة التحميل. مفيش أي طلب شبكة بيخرج من الصفحة دي.
          </p>
        )}
      </div>
      {view === 'app' ? <LiveApp /> : <StatusBoard />}
    </div>
  );
}
