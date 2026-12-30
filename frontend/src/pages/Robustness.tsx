import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowDown, Ban, Route } from 'lucide-react';
import { routes } from '../api/client';
import type { Dataset, PathResult, RobustnessPoint } from '../api/types';
import { useApi } from '../api/useApi';
import PageHeader from '../components/PageHeader';
import RiskBadge from '../components/RiskBadge';
import RobustnessChart from '../components/RobustnessChart';
import Status from '../components/Status';
import { formatNumber } from '../lib/format';
import { STRATEGIES } from '../lib/labels';

const DATASETS: Record<Dataset, string> = {
  complet: 'le jeu complet (422 726 comptes)',
  extrait: 'l’extrait chargé (64 067 comptes)',
};

interface PathSearch {
  source: string;
  target: string;
  blocked: string[];
}

function AlternativePaths() {
  const [source, setSource] = useState('');
  const [target, setTarget] = useState('');
  const [search, setSearch] = useState<PathSearch | null>(null);
  const { data: result, error } = useApi<PathResult>(search && routes.path(search.source, search.target, search.blocked));
  const path = result?.comptes;

  return (
    <section className="card mt-4 p-5">
      <h2 className="section-title">Chemins alternatifs</h2>
      <p className="mb-3 text-sm text-ink-2">
        Par où l’argent peut-il aller d’un compte à un autre ? Bloquez un intermédiaire pour voir s’il existe un autre chemin.
      </p>
      <form
        className="mb-3 flex flex-wrap gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          setSearch({ source: source.trim(), target: target.trim(), blocked: [] });
        }}
      >
        <input className="input min-w-0 flex-1 basis-48" required value={source} onChange={(e) => setSource(e.target.value)}
          placeholder="Compte de départ" aria-label="Compte de départ" />
        <input className="input min-w-0 flex-1 basis-48" required value={target} onChange={(e) => setTarget(e.target.value)}
          placeholder="Compte d’arrivée" aria-label="Compte d’arrivée" />
        <button className="btn btn-primary">
          <Route size={15} /> Chercher
        </button>
      </form>

      {search && !result && <Status error={error} />}

      {search && search.blocked.length > 0 && (
        <p className="mb-3 text-sm">
          Bloqués : <span className="mono">{search.blocked.join(', ')}</span>{' '}
          <button className="text-link" onClick={() => setSearch({ ...search, blocked: [] })}>
            Tout débloquer
          </button>
        </p>
      )}

      {result && !path && (
        <p className="notice">
          <strong>Aucun chemin.</strong> L’argent ne peut pas passer entre ces deux comptes
          {result.bloques.length > 0 && ' sans les comptes bloqués'}.
        </p>
      )}

      {search && path && (
        <ol>
          {path.map((account, i) => (
            <li key={account.id}>
              {i > 0 && <ArrowDown size={14} className="my-1 ml-2 text-muted" />}
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
                <Link className="account-link" to={`/comptes/${account.id}`}>
                  {account.id}
                </Link>
                <span>{account.nom}</span>
                <RiskBadge score={account.score_risque} level={account.niveau_risque} />
                {i > 0 && i < path.length - 1 && (
                  <button className="btn btn-ghost !py-1 text-xs" onClick={() => setSearch({ ...search, blocked: [...search.blocked, account.id] })}>
                    <Ban size={13} /> Bloquer
                  </button>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

export default function Robustness() {
  const { data, error } = useApi<RobustnessPoint[]>(routes.robustness);
  const [dataset, setDataset] = useState<Dataset>('complet');
  if (!data) return <Status error={error} />;

  const available = (Object.keys(DATASETS) as Dataset[]).filter((key) => data.some((p) => p.jeu === key));
  const selected = available.includes(dataset) ? dataset : available[0];
  const points = data.filter((p) => p.jeu === selected);

  return (
    <div className="animate-fadeIn">
      <PageHeader title="Robustesse du réseau">On retire de plus en plus de comptes et on regarde si le reste tient</PageHeader>

      {!points.length ? (
        <p className="notice">
          Aucune mesure dans la base : lancez <code className="mono">python scripts/robustesse.py</code> dans le dossier bd.
        </p>
      ) : (
        <>
          <div className="mb-4 flex flex-wrap items-center gap-3">
            <label className="field">
              Mesures sur
              <select className="select" value={selected} onChange={(e) => setDataset(e.target.value as Dataset)}>
                {available.map((key) => (
                  <option key={key} value={key}>
                    {DATASETS[key]}
                  </option>
                ))}
              </select>
            </label>
            {selected === 'extrait' && (
              <span className="text-sm text-ink-2">
                L’extrait est construit autour des fraudeurs : il exagère le rôle des hubs. Ne pas citer ces chiffres.
              </span>
            )}
          </div>
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <section className="card p-5">
              <h2 className="section-title">Comptes restants encore reliés entre eux</h2>
              <RobustnessChart points={points} metric="part_connectee" max={100} unit={'\u00a0%'} />
            </section>
            <section className="card p-5">
              <h2 className="section-title">Stabilité des communautés (1 = inchangées)</h2>
              <RobustnessChart points={points} metric="stabilite_communautes" max={1} />
            </section>
          </div>
        </>
      )}

      <AlternativePaths />

      {points.length > 0 && (
        <section className="card mt-4 overflow-x-auto p-5">
          <h2 className="section-title">Toutes les mesures</h2>
          <table className="table">
            <thead>
              <tr>
                <th>Méthode</th>
                <th className="!text-right">Comptes retirés</th>
                <th className="!text-right">Encore reliés</th>
                <th className="!text-right">Morceaux</th>
                <th className="!text-right">Stabilité</th>
              </tr>
            </thead>
            <tbody>
              {points.map((p) => (
                <tr key={p.strategie + p.pourcentage}>
                  <td>{STRATEGIES[p.strategie].label}</td>
                  <td className="!text-right tabular-nums">
                    {formatNumber(p.retires)} ({formatNumber(p.pourcentage)} %)
                  </td>
                  <td className="!text-right tabular-nums">{formatNumber(p.part_connectee)} %</td>
                  <td className="!text-right tabular-nums">{formatNumber(p.morceaux)}</td>
                  <td className="!text-right tabular-nums">{formatNumber(p.stabilite_communautes)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}
