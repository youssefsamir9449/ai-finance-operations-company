/**
 * Entry for the hosted build. The Files build requires this file; the local
 * renderer draws `src/App.tsx` directly. Both mount the same component, so the
 * two never disagree about what the page is.
 */
import { createRoot } from 'react-dom/client';
import { FileRouter } from '@instinct/files';
import { App } from './App';

createRoot(document.getElementById('root')!).render(
  <FileRouter>
    <App />
  </FileRouter>,
);
