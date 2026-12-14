import { describe, expect, it } from "vitest";
import { type AnswerEvent, MemoryStore, SyncEngine, type Transport } from "../src/events";

function rng(seed: number) {
  // mulberry32: small, seeded, good enough for a test schedule
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function event(n: number): AnswerEvent {
  return { id: `e${n}`, student: "s", classCode: "c", item: "i", skill: "k", correct: true, mastery: 0.5, at: "" };
}

/** A server that keeps each id once, and a network that can fail before the server sees the
 *  request or after it has stored it (the response is lost). */
function world(random: () => number) {
  const stored: string[] = []; // every insert the server made, to catch duplicates
  const held = new Set<string>();
  const state = { online: true };
  const send: Transport = async (events) => {
    if (!state.online || random() < 0.2) throw new Error("request lost");
    for (const e of events) {
      if (!held.has(e.id)) {
        held.add(e.id);
        stored.push(e.id);
      }
    }
    if (random() < 0.2) throw new Error("response lost");
    return events.map((e) => e.id).filter((id) => held.has(id));
  };
  return { stored, held, state, send };
}

describe("sync engine", () => {
  it("loses and duplicates nothing across 1,000 random offline and online switches", async () => {
    const random = rng(42);
    const w = world(random);
    const store = new MemoryStore();
    let engine = new SyncEngine(store, w.send, 7);
    let n = 0;
    for (let switchNo = 0; switchNo < 1000; switchNo++) {
      w.state.online = !w.state.online;
      for (let k = Math.floor(random() * 5); k > 0; k--) await store.append(event(n++));
      if (random() < 0.1) engine = new SyncEngine(store, w.send, 7); // the app reloads mid-session
      await engine.sync();
    }
    w.state.online = true;
    for (let tries = 0; (await store.unsent(1)).length > 0 && tries < 1000; tries++) await engine.sync();

    expect(n).toBeGreaterThan(1500);
    expect(await store.unsent(1)).toHaveLength(0); // everything confirmed
    expect(w.stored).toHaveLength(n); // each event stored exactly once
    expect(new Set(w.stored).size).toBe(n);
  });

  it("joins a sync that is already running instead of sending twice", async () => {
    const store = new MemoryStore();
    await store.append(event(1));
    let calls = 0;
    const engine = new SyncEngine(store, async (es) => {
      calls++;
      await new Promise((r) => setTimeout(r, 5));
      return es.map((e) => e.id);
    });
    await Promise.all([engine.sync(), engine.sync()]);
    expect(calls).toBe(1);
  });

  it("keeps events when the network is down", async () => {
    const store = new MemoryStore();
    await store.append(event(1));
    const engine = new SyncEngine(store, async () => {
      throw new Error("offline");
    });
    expect(await engine.sync()).toBe(0);
    expect(await store.unsent(10)).toHaveLength(1);
  });

  it("ignores ids the server returns that were not in the batch", async () => {
    const store = new MemoryStore();
    await store.append(event(1));
    await store.append(event(2));
    const engine = new SyncEngine(store, async () => ["e2", "zzz"], 1);
    await engine.sync();
    expect((await store.unsent(10)).map((e) => e.id)).toEqual(["e1", "e2"]);
  });
});
