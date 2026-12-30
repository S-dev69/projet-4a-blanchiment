import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { routes } from '../api/client';
import type { AccountSummary } from '../api/types';
import { useApi } from '../api/useApi';
import AccountTable from '../components/AccountTable';
import PageHeader from '../components/PageHeader';
import Status from '../components/Status';

function SearchForm({ initial, onSearch }: { initial: string; onSearch: (text: string) => void }) {
  const [text, setText] = useState(initial);
  return (
    <form
      className="mb-4 flex flex-wrap gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        onSearch(text.trim());
      }}
    >
      <input
        className="input min-w-0 flex-1 basis-64"
        value={text}
        onChange={(e) => setText(e.target.value)}
        maxLength={100}
        placeholder="Identifiant ou nom du compte"
        aria-label="Identifiant ou nom du compte"
        autoFocus
      />
      <button className="btn btn-primary">Rechercher</button>
    </form>
  );
}

export default function Search() {
  const [params, setParams] = useSearchParams();
  const query = params.get('q') ?? '';
  const { data: accounts, error } = useApi<AccountSummary[]>(routes.search(query));

  return (
    <div>
      <PageHeader title="Recherche">Par identifiant ou nom de compte</PageHeader>
      <SearchForm key={query} initial={query} onSearch={(text) => setParams(text ? { q: text } : {})} />
      <section className="card table-edge overflow-hidden">
        {accounts ? (
          <AccountTable accounts={accounts} />
        ) : (
          <div className="px-5 pb-3">
            <Status error={error} />
          </div>
        )}
        {accounts?.length === 50 && (
          <p className="border-t border-line px-5 py-2 text-xs text-muted">Seuls les 50 comptes les plus risqués sont affichés.</p>
        )}
      </section>
    </div>
  );
}
