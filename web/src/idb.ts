// IndexedDB storage: the event log (with a "sent" flag) and the student's progress, so both
// survive closing the browser with no network.

import type { AnswerEvent, EventStore } from "./events";

const DB = "oap";
const VERSION = 1;

function request<T>(r: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error);
  });
}

function done(tx: IDBTransaction): Promise<void> {
  return new Promise((resolve, reject) => {
    tx.oncomplete = () => resolve();
    // An aborted transaction can report a null error; reject with something either way.
    tx.onerror = () => reject(tx.error ?? new Error("transaction failed"));
    tx.onabort = () => reject(tx.error ?? new Error("transaction aborted"));
  });
}

export function open(name = DB): Promise<IDBDatabase> {
  const r = indexedDB.open(name, VERSION);
  r.onupgradeneeded = () => {
    const db = r.result;
    // seq gives oldest-first order; sent is 0 or 1 (booleans cannot be indexed).
    const events = db.createObjectStore("events", { keyPath: "seq", autoIncrement: true });
    events.createIndex("id", "event.id", { unique: true });
    events.createIndex("sent", "sent");
    db.createObjectStore("kv");
  };
  return request(r);
}

interface Row {
  seq?: number;
  event: AnswerEvent;
  sent: 0 | 1;
}

export class IdbStore implements EventStore {
  constructor(private db: IDBDatabase) {}

  async append(event: AnswerEvent) {
    const tx = this.db.transaction("events", "readwrite");
    tx.objectStore("events").add({ event, sent: 0 } satisfies Row);
    await done(tx);
  }

  async unsent(limit: number) {
    const tx = this.db.transaction("events");
    const rows = (await request(tx.objectStore("events").index("sent").getAll(0, limit))) as Row[];
    return rows.sort((a, b) => a.seq! - b.seq!).map((r) => r.event);
  }

  async markSent(ids: string[]) {
    const tx = this.db.transaction("events", "readwrite");
    const store = tx.objectStore("events");
    for (const id of ids) {
      const row = (await request(store.index("id").get(id))) as Row | undefined;
      if (row && row.sent === 0) store.put({ ...row, sent: 1 });
    }
    await done(tx);
  }

  async count(): Promise<{ total: number; unsent: number }> {
    const tx = this.db.transaction("events");
    const store = tx.objectStore("events");
    return { total: await request(store.count()), unsent: await request(store.index("sent").count(0)) };
  }

  async get<T>(key: string): Promise<T | undefined> {
    return request(this.db.transaction("kv").objectStore("kv").get(key));
  }

  async set(key: string, value: unknown) {
    const tx = this.db.transaction("kv", "readwrite");
    tx.objectStore("kv").put(value, key);
    await done(tx);
  }
}
