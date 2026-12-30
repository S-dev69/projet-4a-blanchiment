// contrat API, cf. API.md

export type RiskLevel = 'faible' | 'moyen' | 'eleve' | 'critique';
export type AlertType = 'BOUCLE' | 'DISPERSION' | 'RELAIS' | 'HUB';

export interface AccountSummary {
  id: string;
  nom: string;
  type: string;
  pays: string | null;
  score_risque: number; // 0-100
  niveau_risque: RiskLevel;
  communaute_id: number;
}

export interface Alert {
  id: string;
  type: AlertType;
  gravite: string;
  description: string;
}

export interface Transaction {
  id: string;
  date: string; // ISO sans fuseau
  montant: number;
  devise: string; // EUR, USD, BTC...
  format: string; // moyen de paiement
  sens: 'entrant' | 'sortant';
  autre_id: string;
  autre_nom: string;
  autre_score: number;
}

export interface AccountDetail extends AccountSummary {
  banque: string | null;
  facteurs_risque: string[];
  est_hub: boolean;
  pagerank: number;
  intermediarite: number;
  volume_entrant: number; // EUR
  volume_sortant: number; // EUR
  degre_entrant: number; // nb de payeurs
  degre_sortant: number; // nb de bénéficiaires
  date_ouverture: string | null;
  alertes: Alert[]; // max 20
  transactions: Transaction[]; // 100 dernières
}

export interface GraphLink {
  source: string;
  cible: string;
  nombre: number; // nb de virements
  total_eur: number;
}

export interface Subgraph {
  centre: string;
  tronque: boolean; // true si limit atteinte
  noeuds: (AccountSummary & { distance: number })[];
  liens: GraphLink[];
}

export interface Stats {
  comptes: number;
  comptes_suspects: number;
  composantes: number;
  transactions: number;
  volume_eur: number;
  alertes_actives: number;
  alertes_par_type: { type: AlertType; nombre: number }[];
  top_risques: AccountSummary[];
  seuils: { moyen: number; suspect: number; critique: number };
}

export interface Hub {
  id: string;
  nom: string;
  type: string;
  score_risque: number;
  niveau_risque: RiskLevel;
  intermediarite: number;
  pagerank: number;
  degre: number;
}

export interface Community {
  id: number;
  taille: number;
  score_moyen: number;
  suspects: number;
  principaux: Pick<AccountSummary, 'id' | 'nom' | 'score_risque' | 'niveau_risque'>[];
}

export type Strategy = 'hubs' | 'hasard';
export type Dataset = 'extrait' | 'complet';

export interface RobustnessPoint {
  jeu: Dataset;
  strategie: Strategy;
  pourcentage: number; // % retirés
  retires: number;
  morceaux: number;
  plus_grand: number;
  part_connectee: number; // % dans le plus gros morceau
  stabilite_communautes: number; // 1 = inchangées
}

export interface PathResult {
  bloques: string[];
  comptes: AccountSummary[] | null; // null = pas de chemin
}

export interface SimulationRequest {
  account_ids: string[]; // 1 à 20
  added_links?: { source: string; target: string }[]; // max 20
  min_score?: number; // défaut : seuils.suspect
}

export interface NetworkState {
  comptes: number;
  morceaux: number;
  plus_grand_morceau: number;
  comptes_isoles: number;
  volume_eur: number;
}

export interface SimulationResult {
  neutralises: string[];
  ajouts: { source: string; cible: string }[]; // "cible" ici, "target" dans la requête
  avant: NetworkState;
  apres: NetworkState;
  perte_connexion_pct: number;
  verdict: string;
  noeuds: (AccountSummary & { morceau_apres: number | null })[]; // null = retiré
  liens: GraphLink[];
}
