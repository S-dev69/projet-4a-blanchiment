import { ArrowLeftRight, Banknote, Landmark, Siren, UserX } from 'lucide-react';
import { routes } from '../api/client';
import type { Stats } from '../api/types';
import { useApi } from '../api/useApi';
import AccountTable from '../components/AccountTable';
import PageHeader from '../components/PageHeader';
import StatCard from '../components/StatCard';
import Status from '../components/Status';
import { formatEuroCompact, formatNumber } from '../lib/format';
import { ALERT_TYPES } from '../lib/labels';

export default function Dashboard() {
  const { data: stats, error } = useApi<Stats>(routes.stats);
  if (!stats) return <Status error={error} />;
  const maxAlerts = Math.max(1, ...stats.alertes_par_type.map((a) => a.nombre));

  return (
    <div className="animate-fadeIn">
      <PageHeader title="Vue d’ensemble">Réseau bancaire du jeu IBM AML (données simulées)</PageHeader>

      <div className="mb-4 grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-5">
        <StatCard label="Comptes" value={formatNumber(stats.comptes)} icon={<Landmark size={18} />} />
        <StatCard label="Transactions" value={formatNumber(stats.transactions)} icon={<ArrowLeftRight size={18} />} />
        <StatCard label="Volume échangé" value={formatEuroCompact(stats.volume_eur)} icon={<Banknote size={18} />} />
        <StatCard
          label="Comptes suspects"
          value={formatNumber(stats.comptes_suspects)}
          sub={`Score d’au moins ${stats.seuils.suspect}/100`}
          icon={<UserX size={18} />}
        />
        <StatCard label="Alertes actives" value={formatNumber(stats.alertes_actives)} icon={<Siren size={18} />} />
      </div>

      <div className="grid grid-cols-1 items-start gap-4 xl:grid-cols-3">
        <section className="card p-5 xl:col-span-2">
          <h2 className="section-title">Comptes les plus risqués</h2>
          <AccountTable accounts={stats.top_risques} />
        </section>
        <section className="card p-5">
          <h2 className="section-title">Alertes actives par type</h2>
          <ul className="space-y-4">
            {stats.alertes_par_type.map((alert) => (
              <li key={alert.type}>
                <div className="flex justify-between gap-3 text-sm">
                  <span className="text-ink-2">{ALERT_TYPES[alert.type] ?? alert.type}</span>
                  <span className="font-semibold tabular-nums text-ink">{formatNumber(alert.nombre)}</span>
                </div>
                <div
                  className="mt-1.5 h-2.5 rounded-r"
                  style={{ width: `${(100 * alert.nombre) / maxAlerts}%`, background: 'var(--series-1)' }}
                />
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
