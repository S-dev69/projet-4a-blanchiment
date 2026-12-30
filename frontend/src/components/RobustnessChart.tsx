import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { RobustnessPoint } from '../api/types';
import { formatNumber } from '../lib/format';
import { STRATEGIES } from '../lib/labels';

interface Props {
  points: RobustnessPoint[];
  metric: 'part_connectee' | 'stabilite_communautes';
  max: number;
  unit?: string;
}

export default function RobustnessChart({ points, metric, max, unit = '' }: Props) {
  // pas réguliers, sinon 0-1 % est illisible
  const rows = [...new Set(points.map((p) => p.pourcentage))]
    .sort((a, b) => a - b)
    .map((step) => ({
      step: `${formatNumber(step)} %`,
      ...Object.fromEntries(points.filter((p) => p.pourcentage === step).map((p) => [p.strategie, p[metric]])),
    }));
  const value = (v: unknown) => `${formatNumber(Number(v))}${unit}`;

  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="step" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} tickLine={false} stroke="var(--border-hover)" />
        <YAxis
          domain={[0, max]}
          ticks={[0, 0.25, 0.5, 0.75, 1].map((t) => t * max)}
          tickFormatter={value}
          tick={{ fontSize: 11, fill: 'var(--text-muted)' }}
          tickLine={false}
          axisLine={false}
          width={48}
        />
        <Tooltip
          formatter={value}
          labelFormatter={(step) => `${step} des comptes retirés`}
          contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-strong)', borderRadius: 4, fontSize: 12 }}
          labelStyle={{ color: 'var(--text-primary)' }}
          itemStyle={{ color: 'var(--text-secondary)' }}
        />
        <Legend
          verticalAlign="top"
          align="left"
          iconType="plainline"
          wrapperStyle={{ fontSize: 12, paddingBottom: 8 }}
          formatter={(label) => <span style={{ color: 'var(--text-secondary)' }}>{label}</span>}
        />
        {Object.entries(STRATEGIES).map(([key, { label, color }]) => (
          <Line
            key={key}
            dataKey={key}
            name={label}
            stroke={color}
            strokeWidth={2}
            dot={{ r: 3.5, fill: color, stroke: 'var(--bg-card)', strokeWidth: 1.5 }}
            activeDot={{ r: 6 }}
            isAnimationActive={false}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
