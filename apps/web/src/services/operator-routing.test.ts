import { describe, expect, it } from 'vitest';
import { corePageKeys, isCorePage } from '../protocol';
import { pageIds } from '../data';
import { liveRoute, operatorCorePage, usageSummary } from './operator-routing';

describe('operator destinations map to live console pages', () => {
  it('maps every operator destination to a real console page', () => {
    for (const page of pageIds) {
      const target = operatorCorePage[page];
      expect(isCorePage(target), page).toBe(true);
      expect(liveRoute(page)).toBe(`#/engine/${target}`);
    }
    expect(new Set(Object.values(operatorCorePage)).size).toBe(pageIds.length);
    expect(corePageKeys).toEqual(expect.arrayContaining(['voices', 'usage']));
  });
  it('rejects unknown console pages', () => {
    expect(isCorePage('billing')).toBe(false);
    expect(isCorePage('')).toBe(false);
  });
  it('summarizes usage from live records without inventing values', () => {
    const summary = usageSummary({
      counts: { jobs: 3, appointments: 2 },
      calls: [
        {
          id: 'a',
          provider: 'retell',
          state: 'ended',
          date: '2026-10-25T07:07:48Z',
          transcript: [],
        },
        { id: 'b', provider: 'vapi', state: 'ended', date: '2026-10-25T07:08:48Z', transcript: [] },
        {
          id: 'c',
          provider: 'retell',
          state: 'ended',
          date: '2026-10-25T07:09:48Z',
          transcript: [],
        },
      ],
      jobs: [
        {
          id: 'j1',
          kind: 'calendar',
          status: 'completed',
          attempts: 1,
          detail: '',
          booking_id: null,
          receipt: null,
          delivery_mode: null,
        },
        {
          id: 'j2',
          kind: 'followup',
          status: 'dead',
          attempts: 5,
          detail: '',
          booking_id: null,
          receipt: null,
          delivery_mode: null,
        },
      ],
    } as never);
    expect(summary.records).toEqual([
      ['appointments', 2],
      ['jobs', 3],
    ]);
    expect(summary.callsByProvider).toEqual([
      ['retell', 2],
      ['vapi', 1],
    ]);
    expect(summary.jobsByStatus).toEqual([
      ['completed', 1],
      ['dead', 1],
    ]);
    expect(usageSummary({ counts: {}, calls: [], jobs: [] } as never)).toEqual({
      records: [],
      callsByProvider: [],
      jobsByStatus: [],
    });
  });
});
