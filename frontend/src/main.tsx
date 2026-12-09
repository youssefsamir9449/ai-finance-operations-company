import { createRoot } from 'react-dom/client';
import { FileRouter } from '@instinct/files';
import { Root } from './root';
import './style.css';

createRoot(document.getElementById('root')!).render(<FileRouter><Root /></FileRouter>);
