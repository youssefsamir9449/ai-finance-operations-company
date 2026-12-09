/**
 * Local stand-in for the hosting runtime's `@instinct/files` package.
 *
 * In the hosted File build, `main.tsx` wraps the app in the real `FileRouter`
 * and `App.tsx` wraps its layout in the real `FileCard` from `@instinct/files`.
 * Outside that environment the package does not exist, so Vite aliases it here
 * and these pass-through components render the app unchanged.
 *
 * Nothing in `src/` imports this file, and the hosted build never sees it.
 */
import type { ReactNode } from 'react';

type Dir = 'rtl' | 'ltr';

export function FileRouter({ children }: { children: ReactNode }) {
  return <>{children}</>;
}

export function FileCard({
  children,
  lang,
  dir,
}: {
  children: ReactNode;
  lang?: string;
  dir?: Dir;
}) {
  return (
    <div lang={lang} dir={dir}>
      {children}
    </div>
  );
}

export default { FileRouter, FileCard };
