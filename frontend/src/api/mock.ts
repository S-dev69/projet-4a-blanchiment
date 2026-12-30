// npm run dev:mock : réponses enregistrées, sans backend
import recorded from './mocks/responses.json';
import type { AccountSummary, SimulationRequest, SimulationResult } from './types';

const responses = recorded.get as Record<string, unknown>;
const simulations = recorded.simulate as unknown as Record<string, SimulationResult>;

const UNAVAILABLE = 'Donnée non disponible en mode démo : lancez le backend pour l’obtenir.';

const plain = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

export async function mockGet(path: string): Promise<unknown> {
  const { pathname, searchParams } = new URL(path, 'http://mock');
  if (pathname === '/accounts') {
    const text = plain(searchParams.get('search')?.trim() ?? '');
    return (responses['/accounts'] as AccountSummary[]).filter((a) => plain(`${a.id} ${a.nom}`).includes(text));
  }
  // /paths dépend des paramètres
  const key = pathname === '/paths' ? path : pathname;
  if (key in responses) return responses[key];
  throw new Error(UNAVAILABLE);
}

export async function mockSimulate({ account_ids, added_links }: SimulationRequest): Promise<SimulationResult> {
  if (added_links?.length) throw new Error('L’ajout de liens n’est pas disponible en mode démo.');
  const result = simulations[account_ids[0]];
  if (!result) throw new Error(UNAVAILABLE);
  return result;
}
