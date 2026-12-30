import type { ReactNode } from 'react';

export default function PageHeader({ title, children }: { title: ReactNode; children?: ReactNode }) {
  return (
    <header className="mb-4 border-b border-line pb-3">
      <h1 className="m-0 text-xl font-semibold text-ink">{title}</h1>
      {children && <p className="mt-0.5 text-[13px] text-muted">{children}</p>}
    </header>
  );
}
