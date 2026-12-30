import { LoaderCircle, TriangleAlert } from 'lucide-react';

export default function Status({ error }: { error: string | null }) {
  if (error) {
    return (
      <p className="error-box" role="alert">
        <TriangleAlert size={16} className="shrink-0" />
        {error}
      </p>
    );
  }
  return (
    <p className="flex items-center gap-2 py-4 text-sm text-muted" role="status">
      <LoaderCircle size={16} className="animate-spin" />
      Chargement…
    </p>
  );
}
