import type { RiskLevel } from '../api/types';
import { RISK_LEVELS } from '../lib/labels';

export default function RiskBadge({ score, level }: { score: number; level: RiskLevel }) {
  const { label, color } = RISK_LEVELS[level];
  return (
    <span className="badge" title={`Score de risque : ${score} sur 100`}>
      <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: color }} />
      <span className="tabular-nums text-ink">{score}</span>
      <span className="font-normal text-ink-2">{label}</span>
    </span>
  );
}
