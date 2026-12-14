// The append-only event log. Every answer becomes one event with a random id; the server keeps
// each id once, so sending an event twice is harmless and sending it zero times is the only
// failure that matters.

export interface AnswerEvent {
  id: string; // random UUID, made on the device
  student: string;
  classCode: string;
  item: string;
  skill: string;
  correct: boolean;
  mastery: number; // P(learned) for the skill after this answer
  at: string; // ISO time on the device
}

export interface EventStore {
  append(e: AnswerEvent): Promise<void>;
  /** Up to `limit` events not yet confirmed by the server, oldest first. */
  unsent(limit: number): Promise<AnswerEvent[]>;
  markSent(ids: string[]): Promise<void>;
}

export class MemoryStore implements EventStore {
  events: AnswerEvent[] = [];
  sent = new Set<string>();
  async append(e: AnswerEvent) {
    this.events.push(e);
  }
  async unsent(limit: number) {
    return this.events.filter((e) => !this.sent.has(e.id)).slice(0, limit);
  }
  async markSent(ids: string[]) {
    for (const id of ids) this.sent.add(id);
  }
}

/** Sends a batch; resolves to the ids the server now holds; rejects on any network failure. */
export type Transport = (events: AnswerEvent[]) => Promise<string[]>;

export class SyncEngine {
  private running: Promise<number> | null = null;

  constructor(private store: EventStore, private send: Transport, private batch = 50) {}

  /** Sends unsent events until none are left or the network fails. Returns how many were
   *  confirmed. A second call while one is running joins it instead of sending twice. */
  sync(): Promise<number> {
    this.running ??= this.run().finally(() => (this.running = null));
    return this.running;
  }

  private async run(): Promise<number> {
    let confirmed = 0;
    for (;;) {
      const events = await this.store.unsent(this.batch);
      if (events.length === 0) return confirmed;
      let held: string[];
      try {
        held = await this.send(events);
      } catch {
        return confirmed; // offline or the response was lost: the same events go next time
      }
      const ours = new Set(events.map((e) => e.id));
      const ids = held.filter((id) => ours.has(id));
      if (ids.length === 0) return confirmed; // the server took none: stop rather than loop
      await this.store.markSent(ids);
      confirmed += ids.length;
    }
  }
}

export function newId(): string {
  return crypto.randomUUID();
}
