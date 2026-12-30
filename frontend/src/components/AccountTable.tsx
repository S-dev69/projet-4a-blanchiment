import { Link } from 'react-router-dom';
import type { AccountSummary } from '../api/types';
import RiskBadge from './RiskBadge';

export default function AccountTable({ accounts }: { accounts: AccountSummary[] }) {
  if (!accounts.length) return <p className="px-5 py-4 text-sm text-muted">Aucun compte trouvé.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="table">
        <thead>
          <tr>
            <th>Compte</th>
            <th className="hidden sm:table-cell">Nom</th>
            <th className="hidden md:table-cell">Type</th>
            <th className="hidden sm:table-cell">Pays</th>
            <th>Risque</th>
          </tr>
        </thead>
        <tbody>
          {accounts.map((a) => (
            <tr key={a.id}>
              <td>
                <Link className="account-link" to={`/comptes/${a.id}`}>
                  {a.id}
                </Link>
                {/* mobile : nom sous l'id */}
                <div className="text-xs text-ink-2 sm:hidden">{a.nom}</div>
              </td>
              <td className="hidden sm:table-cell">{a.nom}</td>
              <td className="hidden !text-ink-2 md:table-cell">{a.type}</td>
              <td className="hidden !text-ink-2 sm:table-cell">{a.pays ?? '?'}</td>
              <td>
                <RiskBadge score={a.score_risque} level={a.niveau_risque} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
