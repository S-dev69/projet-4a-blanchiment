import type { ReactNode } from 'react';

export default function PageHeader({ title, children }: { title: ReactNode; children?: ReactNode }) {
  return (
    <header className="mb-6">
      <h1 className="m-0 text-2xl font-extrabold text-ink">{title}</h1>
      {children && <p className="mt-1 text-sm text-ink-2">{children}</p>}
    </header>
  );
}
