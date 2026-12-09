import type { CorePage } from '../protocol';
import type { PageId } from '../types';
import type { CoreSnapshot } from './core-client';

// Each operator destination opens the matching live console page for a signed-in owner.
export const operatorCorePage: Record<PageId, CorePage> = {
  overview: 'overview',
  agents: 'agent',
  voices: 'voices',
  calls: 'calls',
  appointments: 'appointments',
  contacts: 'contacts',
  automations: 'automations',
  knowledge: 'knowledge',
  evaluations: 'evaluations',
  integrations: 'integrations',
  usage: 'usage',
  audit: 'audit',
};

export function liveRoute(page: PageId): string {
  return `#/engine/${operatorCorePage[page]}`;
}

function tally(values: string[]): [string, number][] {
  const counts = new Map<string, number>();
  for (const value of values) counts.set(value, (counts.get(value) ?? 0) + 1);
  return [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

export function usageSummary(snapshot: Pick<CoreSnapshot, 'counts' | 'calls' | 'jobs'>) {
  return {
    records: Object.entries(snapshot.counts).sort(([a], [b]) => a.localeCompare(b)),
    callsByProvider: tally(snapshot.calls.map((call) => call.provider)),
    jobsByStatus: tally(snapshot.jobs.map((job) => job.status)),
  };
}
