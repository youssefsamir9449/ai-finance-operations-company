/**
 * The published File's page: the AI-COS app itself.
 *
 * This file is the entry the Files renderer builds (`src/App.tsx` exporting
 * `App`), not `main.tsx`. The app is the live app's own `Root` from
 * `frontend/src/live/`, generated into this project by
 * `backend/scripts/sync_file_sources.py`, talking to the API named in
 * `api/config.ts`. The File carries no credential: whoever opens it signs in on
 * the app's own login screen.
 *
 * The status figures are not on this page. `board.tsx` and the generated
 * `status.generated.json` stay in the project because the generator and its CI
 * check still produce and verify them, but the page shows the app only.
 */
import { Root as LiveApp } from './root';
import './style.css';
import './live/live.css';
import './demo.css';

export function App() {
  return (
    <div className="fs-root">
      <div className="fs-app">
        <LiveApp />
      </div>
    </div>
  );
}
