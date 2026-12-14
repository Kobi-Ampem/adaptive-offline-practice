import "fake-indexeddb/auto";
import { describe, expect, it } from "vitest";
import type { AnswerEvent } from "../src/events";
import { IdbStore, open } from "../src/idb";

const ev = (n: number): AnswerEvent => ({
  id: `e${n}`, student: "s", classCode: "c", item: "i", skill: "k", correct: n % 2 === 0, mastery: 0.5, at: "",
});

describe("IndexedDB store", () => {
  it("returns unsent events oldest first and forgets them once sent", async () => {
    const store = new IdbStore(await open("t1"));
    for (let n = 0; n < 5; n++) await store.append(ev(n));
    expect((await store.unsent(3)).map((e) => e.id)).toEqual(["e0", "e1", "e2"]);
    await store.markSent(["e1", "e3", "unknown"]);
    expect((await store.unsent(10)).map((e) => e.id)).toEqual(["e0", "e2", "e4"]);
    expect(await store.count()).toEqual({ total: 5, unsent: 3 });
  });

  it("survives closing and reopening the database", async () => {
    let db = await open("t2");
    await new IdbStore(db).append(ev(1));
    await new IdbStore(db).set("progress", { mastery: { a: 0.7 } });
    db.close();
    db = await open("t2");
    const store = new IdbStore(db);
    expect((await store.unsent(10)).map((e) => e.id)).toEqual(["e1"]);
    expect(await store.get("progress")).toEqual({ mastery: { a: 0.7 } });
  });

  it("refuses the same event id twice", async () => {
    const store = new IdbStore(await open("t3"));
    await store.append(ev(1));
    await expect(store.append(ev(1))).rejects.toBeTruthy();
  });
});
