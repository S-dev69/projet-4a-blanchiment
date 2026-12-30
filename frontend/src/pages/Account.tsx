import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { FlaskConical } from 'lucide-react';
import { routes, type SubgraphFilters } from '../api/client';
import type { AccountDetail, Subgraph } from '../api/types';
import { useApi } from '../api/useApi';
import NetworkGraph from '../components/NetworkGraph';
import RiskBadge from '../components/RiskBadge';
import Status from '../components/Status';
import { formatDateTime, formatEuro, formatMoney, formatNumber } from '../lib/format';

const DEPTHS = [1, 2, 3];
const MIN_AMOUNTS = [0, 1000, 10000, 100000];

function Neighbourhood({ id }: { id: string }) {
  const navigate = useNavigate();
  const [filters, setFilters] = useState<SubgraphFilters>({ depth: 1, minAmount: 0, unusualOnly: true });
  const { data: graph, error } = useApi<Subgraph>(routes.subgraph(id, filters));
  const set = (change: Partial<SubgraphFilters>) => setFilters((f) => ({ ...f, ...change }));

  return (
    <section className="card p-5">
      <h2 className="section-title">Réseau autour du compte</h2>
      <div className="mb-3 flex flex-wrap gap-3">
        <label className="field">
          Profondeur
          <select className="select" value={filters.depth} onChange={(e) => set({ depth: Number(e.target.value) })}>
            {DEPTHS.map((d) => (
              <option key={d}>{d}</option>
            ))}
          </select>
        </label>
        <label className="field">
          Liens
          <select className="select" value={String(filters.unusualOnly)} onChange={(e) => set({ unusualOnly: e.target.value === 'true' })}>
            <option value="true">Virements ponctuels</option>
            <option value="false">Tous les virements</option>
          </select>
        </label>
        <label className="field">
          Montant minimum
          <select className="select" value={filters.minAmount} onChange={(e) => set({ minAmount: Number(e.target.value) })}>
            {MIN_AMOUNTS.map((a) => (
              <option key={a} value={a}>
                {formatEuro(a)}
              </option>
            ))}
          </select>
        </label>
      </div>
      {graph ? (
        <NetworkGraph nodes={graph.noeuds} links={graph.liens} centers={[id]} onSelect={(other) => navigate(`/comptes/${other}`)} />
      ) : (
        <Status error={error} />
      )}
      {graph?.noeuds.length === 1 && <p className="mt-2 text-sm text-muted">Aucun lien de ce type pour ce compte.</p>}
      {graph?.tronque && <p className="mt-2 text-sm text-muted">Réseau limité à 80 comptes, les plus risqués d’abord.</p>}
    </section>
  );
}

function Details({ account }: { account: AccountDetail }) {
  const facts: [string, string | number][] = [
    ['Type', account.type],
    ['Pays', account.pays ?? 'inconnu'],
    ['Banque', account.banque ?? 'inconnue'],
    ['Argent reçu', formatEuro(account.volume_entrant)],
    ['Argent envoyé', formatEuro(account.volume_sortant)],
    ['Payeurs', formatNumber(account.degre_entrant)],
    ['Bénéficiaires', formatNumber(account.degre_sortant)],
    ['Communauté', account.communaute_id],
  ];
  if (account.date_ouverture) facts.push(['Ouvert le', account.date_ouverture]);

  return (
    <section className="card p-5">
      <h2 className="section-title">Pourquoi ce score</h2>
      {account.facteurs_risque.length ? (
        <ul className="mb-5 list-disc space-y-1 pl-5 text-sm">
          {account.facteurs_risque.map((factor) => (
            <li key={factor}>{factor}</li>
          ))}
        </ul>
      ) : (
        <p className="mb-5 text-sm text-muted">Aucun signal suspect.</p>
      )}

      <h2 className="section-title">Informations</h2>
      <dl className="mb-5 grid grid-cols-2 gap-x-4 gap-y-3">
        {facts.map(([label, value]) => (
          <div key={label}>
            <dt className="text-xs text-muted">{label}</dt>
            <dd className="break-words text-sm font-medium">{value}</dd>
          </div>
        ))}
      </dl>

      <h2 className="section-title">
        Alertes ({account.alertes.length}
        {account.alertes.length === 20 && ' premières'})
      </h2>
      {account.alertes.length ? (
        <ul className="max-h-48 list-disc space-y-1 overflow-y-auto break-words pl-5 text-sm">
          {account.alertes.map((alert) => (
            <li key={alert.id}>{alert.description}</li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-muted">Aucune alerte.</p>
      )}
    </section>
  );
}

function Transactions({ account }: { account: AccountDetail }) {
  return (
    <section className="card mt-4 p-5">
      <h2 className="section-title">Transactions récentes (100 au maximum)</h2>
      <div className="max-h-96 overflow-auto">
        <table className="table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Sens</th>
              <th>Moyen</th>
              <th>Autre compte</th>
              <th>Score</th>
              <th className="!text-right">Montant</th>
            </tr>
          </thead>
          <tbody>
            {account.transactions.map((t) => (
              <tr key={t.id}>
                <td className="whitespace-nowrap">{formatDateTime(t.date)}</td>
                <td className="whitespace-nowrap">{t.sens === 'entrant' ? 'Reçu de' : 'Envoyé à'}</td>
                <td>{t.format}</td>
                <td>
                  <Link className="account-link" to={`/comptes/${t.autre_id}`}>
                    {t.autre_id}
                  </Link>{' '}
                  <span className="text-ink-2">{t.autre_nom}</span>
                </td>
                <td className="tabular-nums">{t.autre_score}</td>
                <td className="whitespace-nowrap !text-right tabular-nums">{formatMoney(t.montant, t.devise)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function AccountView({ id }: { id: string }) {
  const { data: account, error } = useApi<AccountDetail>(routes.account(id));
  if (!account) return <Status error={error} />;

  return (
    <div className="animate-fadeIn">
      <header className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="m-0 text-2xl font-extrabold">{account.nom}</h1>
          <div className="mt-1.5 flex flex-wrap items-center gap-2">
            <span className="mono text-sm text-ink-2">{account.id}</span>
            <RiskBadge score={account.score_risque} level={account.niveau_risque} />
            {account.est_hub && <span className="badge">Compte-hub</span>}
          </div>
        </div>
        <Link className="btn btn-primary" to={`/simulateur?compte=${account.id}`}>
          <FlaskConical size={15} /> Simuler sa neutralisation
        </Link>
      </header>
      <div className="grid grid-cols-1 items-start gap-4 xl:grid-cols-3">
        <div className="min-w-0 xl:col-span-2">
          <Neighbourhood id={account.id} />
        </div>
        <Details account={account} />
      </div>
      <Transactions account={account} />
    </div>
  );
}

export default function Account() {
  const { id = '' } = useParams();
  // key : reset des filtres par compte
  return <AccountView key={id} id={id} />;
}
