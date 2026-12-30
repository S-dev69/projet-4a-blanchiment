import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Ban, Plus, Undo2 } from 'lucide-react';
import { errorMessage, routes, simulate } from '../api/client';
import type { Hub, NetworkState, SimulationResult } from '../api/types';
import { useApi } from '../api/useApi';
import NetworkGraph from '../components/NetworkGraph';
import PageHeader from '../components/PageHeader';
import Status from '../components/Status';
import { formatEuro, formatNumber } from '../lib/format';

const MAX_ADDED_LINKS = 20; // limite API
const ROWS: [string, keyof NetworkState, (value: number) => string][] = [
  ['Comptes dans le réseau', 'comptes', formatNumber],
  ['Morceaux séparés', 'morceaux', formatNumber],
  ['Plus grand morceau', 'plus_grand_morceau', formatNumber],
  ['Comptes isolés', 'comptes_isoles', formatNumber],
  ['Volume entre ces comptes', 'volume_eur', formatEuro],
];

type Link = { source: string; target: string };

function AddLinkForm({ result, disabled, onAdd }: { result: SimulationResult; disabled: boolean; onAdd: (link: Link) => void }) {
  const [source, setSource] = useState('');
  const [target, setTarget] = useState('');

  // morceau 1 = le plus gros
  const sizes = new Map<number, number>();
  for (const { morceau_apres: piece } of result.noeuds) {
    if (piece !== null) sizes.set(piece, (sizes.get(piece) ?? 0) + 1);
  }
  const rank = new Map([...sizes].sort((a, b) => b[1] - a[1]).map(([piece], i) => [piece, i + 1]));
  const survivors = result.noeuds
    .filter((n) => n.morceau_apres !== null)
    .map((n) => ({ id: n.id, piece: rank.get(n.morceau_apres!)! }))
    .sort((a, b) => a.piece - b.piece || a.id.localeCompare(b.id));
  if (survivors.length < 2) return null;

  const picker = (value: string, onChange: (v: string) => void, label: string) => (
    <select className="select min-w-0 flex-1" value={value} onChange={(e) => onChange(e.target.value)} aria-label={label}>
      <option value="">{label}</option>
      {survivors.map((n) => (
        <option key={n.id} value={n.id}>
          {n.id} (morceau {n.piece})
        </option>
      ))}
    </select>
  );

  return (
    <div className="mt-5">
      <h2 className="section-title">Et si les fraudeurs recréent un lien ?</h2>
      <div className="flex flex-wrap gap-2">
        {picker(source, setSource, 'De')}
        {picker(target, setTarget, 'Vers')}
        <button
          className="btn btn-primary"
          disabled={disabled || !source || !target || source === target}
          onClick={() => {
            onAdd({ source, target });
            setSource('');
            setTarget('');
          }}
        >
          <Plus size={15} /> Ajouter
        </button>
      </div>
    </div>
  );
}

function Simulation({ accountId, onSelect }: { accountId: string; onSelect: (id: string) => void }) {
  const [base, setBase] = useState<SimulationResult | null>(null); // sans ajouts, fige le layout
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [neutralised, setNeutralised] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    simulate({ account_ids: [accountId] }).then(
      (r) => {
        if (!active) return;
        setBase(r);
        setResult(r);
      },
      (e: unknown) => active && setError(errorMessage(e)),
    );
    return () => {
      active = false;
    };
  }, [accountId]);

  if (!base || !result) return <Status error={error} />;

  const added = result.ajouts.map((a) => ({ source: a.source, target: a.cible }));

  async function addLink(link: Link) {
    setPending(true);
    setError(null);
    try {
      setResult(await simulate({ account_ids: [accountId], added_links: [...added, link] }));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <button
        className="btn btn-primary mb-4"
        onClick={() => {
          setNeutralised((n) => !n);
          setResult(base);
          setError(null);
        }}
      >
        {neutralised ? <Undo2 size={15} /> : <Ban size={15} />}
        {neutralised ? 'Rétablir le compte' : 'Neutraliser le compte'}
      </button>
      <div className="grid grid-cols-1 items-start gap-4 xl:grid-cols-5">
        <section className="card min-w-0 p-5 xl:col-span-3">
          <h2 className="section-title">{neutralised ? 'Après neutralisation' : 'Réseau suspect avant neutralisation'}</h2>
          <NetworkGraph
            nodes={base.noeuds}
            links={base.liens}
            centers={base.neutralises}
            removed={neutralised ? base.neutralises : []}
            added={neutralised ? result.ajouts : []}
            onSelect={onSelect}
          />
          <p className="mt-2 text-xs text-muted">Cliquez un autre compte du graphe pour le simuler à la place.</p>
        </section>
        <section className="card min-w-0 p-5 xl:col-span-2">
          <h2 className="section-title">Avant et après</h2>
          <table className="table">
            <thead>
              <tr>
                <th />
                <th className="!text-right">Avant</th>
                <th className="!text-right">Après</th>
              </tr>
            </thead>
            <tbody>
              {ROWS.map(([label, key, format]) => (
                <tr key={key}>
                  <td>{label}</td>
                  <td className="!text-right tabular-nums">{format(result.avant[key])}</td>
                  <td className="!text-right font-semibold tabular-nums">{neutralised ? format(result.apres[key]) : '…'}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {neutralised && (
            <>
              <div className="notice mt-4" role="status">
                <strong>{result.verdict}</strong>
                {result.perte_connexion_pct >= 0 && (
                  <p className="mt-1">{formatNumber(result.perte_connexion_pct)} % des paires de comptes restants ne sont plus reliées.</p>
                )}
              </div>
              <AddLinkForm result={result} disabled={pending || added.length >= MAX_ADDED_LINKS} onAdd={addLink} />
              {added.length > 0 && (
                <p className="mt-3 break-words text-sm text-ink-2">
                  Liens ajoutés : {added.map((l) => `${l.source} → ${l.target}`).join(', ')}.{' '}
                  <button className="text-link" onClick={() => setResult(base)}>
                    Les retirer
                  </button>
                </p>
              )}
              {error && <Status error={error} />}
            </>
          )}
        </section>
      </div>
    </>
  );
}

export default function Simulator() {
  const [params, setParams] = useSearchParams();
  const { data: hubs, error } = useApi<Hub[]>(routes.suspectHubs);
  const accountId = params.get('compte') ?? hubs?.[0]?.id;
  const select = (id: string) => setParams({ compte: id });

  return (
    <div className="animate-fadeIn">
      <PageHeader title="Simulateur de neutralisation">
        Si on bloque ce compte, le réseau de fraude s’effondre-t-il ? La base n’est pas modifiée.
      </PageHeader>
      {!hubs ? (
        <Status error={error} />
      ) : !accountId ? (
        <p className="notice">Aucun compte suspect dans la base.</p>
      ) : (
        <>
          <label className="field mb-3">
            Compte à neutraliser
            <select className="select" value={accountId} onChange={(e) => select(e.target.value)}>
              {!hubs.some((h) => h.id === accountId) && <option value={accountId}>{accountId}</option>}
              {hubs.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.id}, {h.nom} (score {h.score_risque})
                </option>
              ))}
            </select>
          </label>
          <Simulation key={accountId} accountId={accountId} onSelect={select} />
        </>
      )}
    </div>
  );
}
