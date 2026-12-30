import { Link } from 'react-router-dom';
import { routes } from '../api/client';
import type { Community } from '../api/types';
import { useApi } from '../api/useApi';
import PageHeader from '../components/PageHeader';
import Status from '../components/Status';
import { formatNumber } from '../lib/format';

export default function Communities() {
  const { data: communities, error } = useApi<Community[]>(routes.communities);

  return (
    <div className="animate-fadeIn">
      <PageHeader title="Communautés détectées">
        Groupes de comptes reliés par des virements ponctuels (algorithme de Louvain) et contenant au moins un suspect
      </PageHeader>
      {!communities ? (
        <Status error={error} />
      ) : (
        <section className="card overflow-x-auto p-5">
          <table className="table">
            <thead>
              <tr>
                <th>Groupe</th>
                <th className="!text-right">Taille</th>
                <th className="!text-right">Score moyen</th>
                <th className="!text-right">Suspects</th>
                <th>Comptes principaux (score)</th>
              </tr>
            </thead>
            <tbody>
              {communities.map((c) => (
                <tr key={c.id}>
                  <td>{c.id}</td>
                  <td className="!text-right tabular-nums">{formatNumber(c.taille)}</td>
                  <td className="!text-right tabular-nums">{formatNumber(c.score_moyen)}</td>
                  <td className="!text-right tabular-nums">{formatNumber(c.suspects)}</td>
                  <td>
                    <div className="flex flex-wrap gap-x-3 gap-y-1">
                      {c.principaux.map((a) => (
                        <Link key={a.id} className="account-link whitespace-nowrap" to={`/comptes/${a.id}`} title={a.nom}>
                          {a.id} ({a.score_risque})
                        </Link>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}
