import { z } from '../config/schema-runtime';
import data from '../data/help.json';
import { settings } from '../config/settings';
import { CoreClient } from './core-client';

export const helpCopy = z
  .object({
    title: z.string().min(1),
    aiNotice: z.string().min(1),
    intro: z.string().min(1),
    question: z.string().min(1),
    placeholder: z.string().min(1),
    ask: z.string().min(1),
    stop: z.string().min(1),
    reset: z.string().min(1),
    asking: z.string().min(1),
    stopped: z.string().min(1),
    sources: z.string().min(1),
    contact: z.string().min(1),
    unavailable: z.string().min(1),
    workspace: z.string().min(1),
    attention: z.string().min(1),
    noAttention: z.string().min(1),
    integrations: z.string().min(1),
  })
  .strict()
  .parse(data);

// Replies are validated before rendering; anything unexpected is treated as unavailable.
export const assistantReply = z.object({
  status: z.enum(['answered', 'abstained', 'declined', 'limited']),
  reason: z.string().optional(),
  answer: z.string().min(1).max(4000),
  ai_notice: z.string().min(1),
  mode: z.enum(['retrieval', 'model']),
  sources: z.array(z.object({ id: z.string(), title: z.string() })).max(5),
  fallback: z.string().optional(),
  workspace: z
    .object({
      jobs_needing_attention: z.record(z.string(), z.number()),
      integrations: z.record(z.string(), z.string()),
    })
    .optional(),
});
export type AssistantReply = z.infer<typeof assistantReply>;
export type AskAssistant = (question: string, signal: AbortSignal) => Promise<unknown>;

export const assistantAvailable = () => Boolean(settings.coreApiUrl);

// Public help goes through the same reviewed client as every other engine request.
export const askPublic: AskAssistant = (question, signal) =>
  new CoreClient('').request(
    '/api/assistant/public',
    'POST',
    { question },
    signal,
    settings.coreRequestTimeoutMs * 4,
  );
