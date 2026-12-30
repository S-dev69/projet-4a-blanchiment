import type { AlertType, RiskLevel, Strategy } from '../api/types';

// toujours afficher le label avec la couleur
export const RISK_LEVELS: Record<RiskLevel, { label: string; color: string }> = {
  faible: { label: 'Faible', color: '#9aa5b1' },
  moyen: { label: 'Moyen', color: '#fbb315' },
  eleve: { label: 'Élevé', color: '#f18a59' },
  critique: { label: 'Critique', color: '#dc3c3d' },
};

export const ALERT_TYPES: Record<AlertType, string> = {
  BOUCLE: 'Boucles d’argent',
  DISPERSION: 'Dispersions vers de nombreux comptes',
  RELAIS: 'Relais par des intermédiaires',
  HUB: 'Hubs du réseau suspect',
};

export const STRATEGIES: Record<Strategy, { label: string; color: string }> = {
  hubs: { label: 'Hubs retirés en premier', color: 'var(--series-2)' },
  hasard: { label: 'Comptes retirés au hasard', color: 'var(--series-1)' },
};
