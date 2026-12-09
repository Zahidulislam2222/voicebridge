import { useEffect, useRef, useState } from 'react';
import { site } from '../data/site';
import { assistantReply, helpCopy as copy } from '../services/assistant-client';
import type { AskAssistant, AssistantReply } from '../services/assistant-client';

type Turn = { question: string; reply?: AssistantReply; failed?: boolean };

// One accessible help panel for the public site and the console. It never performs actions.
export function HelpAssistant({ ask }: { ask: AskAssistant }) {
  const [question, setQuestion] = useState('');
  const [turns, setTurns] = useState<Turn[]>([]);
  const [status, setStatus] = useState('');
  const [pending, setPending] = useState(false);
  const controller = useRef<AbortController | null>(null);
  useEffect(() => () => controller.current?.abort(), []);

  async function submit() {
    const text = question.trim();
    if (!text || pending) return;
    const active = new AbortController();
    controller.current = active;
    setPending(true);
    setStatus(copy.asking);
    setQuestion('');
    setTurns((previous) => [...previous, { question: text }]);
    let turn: Turn;
    try {
      const parsed = assistantReply.safeParse(await ask(text, active.signal));
      if (controller.current !== active) return; // reset or a newer question superseded this reply
      turn = parsed.success
        ? { question: text, reply: parsed.data }
        : { question: text, failed: true };
    } catch {
      if (controller.current !== active) return;
      if (active.signal.aborted) {
        setTurns((previous) => previous.slice(0, -1));
        setStatus(copy.stopped);
        controller.current = null;
        setPending(false);
        return;
      }
      turn = { question: text, failed: true };
    }
    controller.current = null;
    setPending(false);
    setTurns((previous) => [...previous.slice(0, -1), turn]);
    setStatus(turn.failed ? copy.unavailable : (turn.reply?.answer ?? ''));
  }

  return (
    <section className="help-assistant" aria-label={copy.title}>
      <p className="help-notice">{copy.aiNotice}</p>
      <ol className="help-turns">
        {turns.map((turn, index) => (
          <li key={index}>
            <p className="help-question">{turn.question}</p>
            {turn.failed && <p role="alert">{copy.unavailable}</p>}
            {turn.reply && (
              <div className={`help-reply help-${turn.reply.status}`}>
                <p>{turn.reply.answer}</p>
                {turn.reply.sources.length > 0 && (
                  <p>
                    {copy.sources}: {turn.reply.sources.map((source) => source.title).join(', ')}
                  </p>
                )}
                {turn.reply.workspace && (
                  <div>
                    <h3>{copy.workspace}</h3>
                    <p>
                      {copy.attention}:{' '}
                      {Object.keys(turn.reply.workspace.jobs_needing_attention).length === 0
                        ? copy.noAttention
                        : Object.entries(turn.reply.workspace.jobs_needing_attention)
                            .map(([state, count]) => `${state} ${count}`)
                            .join(', ')}
                    </p>
                    <p>
                      {copy.integrations}:{' '}
                      {Object.entries(turn.reply.workspace.integrations)
                        .map(([name, state]) => `${name} ${state}`)
                        .join(', ')}
                    </p>
                  </div>
                )}
              </div>
            )}
          </li>
        ))}
      </ol>
      <p className="sr-only" role="status" aria-live="polite">
        {status}
      </p>
      {pending && <p aria-hidden="true">{copy.asking}</p>}
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void submit();
        }}
      >
        <label htmlFor="help-question">{copy.question}</label>
        <textarea
          id="help-question"
          value={question}
          maxLength={500}
          rows={2}
          placeholder={copy.placeholder}
          onChange={(event) => setQuestion(event.target.value)}
        />
        <div className="help-actions">
          <button type="submit" className="button button-primary" disabled={pending}>
            {copy.ask}
          </button>
          {pending && (
            <button type="button" className="button" onClick={() => controller.current?.abort()}>
              {copy.stop}
            </button>
          )}
          <button
            type="button"
            className="button"
            onClick={() => {
              controller.current?.abort();
              controller.current = null;
              setPending(false);
              setTurns([]);
              setStatus('');
            }}
          >
            {copy.reset}
          </button>
          <a href={`mailto:${site.legal.contactEmail}`}>{copy.contact}</a>
        </div>
      </form>
    </section>
  );
}
