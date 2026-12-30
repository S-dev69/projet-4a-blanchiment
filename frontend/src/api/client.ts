// /api est proxifié vers le backend (vite.config.ts)
import axios from 'axios';
import type { SimulationRequest, SimulationResult } from './types';

export const IS_MOCK = import.meta.env.MODE === 'mock';

const http = axios.create({ baseURL: '/api', timeout: 60_000 });

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail: unknown = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (error.response?.status === 422) return 'Requête refusée par l’API : vérifiez les valeurs saisies.';
    return 'Le backend ne répond pas. Est-il démarré sur le port 8000 ?';
  }
  return error instanceof Error ? error.message : 'Erreur inattendue.';
}

export async function get<T>(path: string): Promise<T> {
  if (IS_MOCK) return (await import('./mock')).mockGet(path) as Promise<T>;
  return (await http.get<T>(path)).data;
}

export async function simulate(request: SimulationRequest): Promise<SimulationResult> {
  if (IS_MOCK) return (await import('./mock')).mockSimulate(request);
  return (await http.post<SimulationResult>('/simulate/remove-hub', request)).data;
}

export interface SubgraphFilters {
  depth: number;
  minAmount: number;
  unusualOnly: boolean;
}

const account = (id: string) => `/accounts/${encodeURIComponent(id)}`;

export const routes = {
  stats: '/stats',
  search: (text: string) => `/accounts?${new URLSearchParams({ search: text, limit: '50' })}`,
  account,
  subgraph: (id: string, f: SubgraphFilters) =>
    `${account(id)}/subgraph?${new URLSearchParams({
      depth: String(f.depth),
      min_amount: String(f.minAmount),
      unusual_only: String(f.unusualOnly),
    })}`,
  suspectHubs: '/hubs?suspects=true&limit=30',
  communities: '/communities?limit=15',
  robustness: '/robustness',
  path: (source: string, target: string, blocked: string[]) => {
    const params = new URLSearchParams({ source, target });
    for (const id of blocked) params.append('blocked', id);
    return `/paths?${params}`;
  },
};
