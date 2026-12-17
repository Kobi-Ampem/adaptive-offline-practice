// The practice screen: join with a name and class code, answer one item at a time, see each
// skill's mastery, and sync answers to the teacher's server whenever the device is online.

import "./style.css";
import type { Params } from "./bkt";
import { type AnswerEvent, newId, SyncEngine } from "./events";
import { IdbStore, open } from "./idb";
import { type Item, isCorrect, ITEMS, SKILLS } from "./items";
import priorsData from "./priors.json";
import { freshProgress, nextItem, type Progress, record } from "./tutor";

const PRIORS = priorsData.params as Record<string, Params>;
const THRESHOLD: number = priorsData.threshold;
// Where answers go. Empty: answers stay on the device (the public demo has no server).
const SYNC_URL: string = import.meta.env.VITE_SYNC_URL ?? "";
const RETRY_MS = 10_000;

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

interface Student {
  name: string;
  classCode: string;
}

async function main() {
  const store = new IdbStore(await open());
  const engine = new SyncEngine(store, async (events) => {
    const r = await fetch(`${SYNC_URL}/api/events`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ events }),
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return (await r.json()).held as string[];
  });

  let student = await store.get<Student>("student");
  let progress = (await store.get<Progress>("progress")) ?? freshProgress(PRIORS);
  let current: Item | null = null;

  async function showSync() {
    const { unsent } = await store.count();
    $("net").textContent = navigator.onLine ? "Online" : "Offline";
    $("net").className = `pill ${navigator.onLine ? "on" : "off"}`;
    $("sync").textContent = !SYNC_URL
      ? "Saved on this device."
      : unsent === 0
        ? "All answers sent to your teacher."
        : `${unsent} answer${unsent === 1 ? "" : "s"} waiting to be sent.`;
  }

  async function sync() {
    if (SYNC_URL && navigator.onLine) await engine.sync();
    await showSync();
  }

  function showBars() {
    $("bars").replaceChildren(
      ...SKILLS.map((s) => {
        const m = progress.mastery[s.id];
        const li = document.createElement("li");
        li.innerHTML = `<span>${s.name}</span><span class="bar"><span style="width:${Math.round(m * 100)}%"></span></span>`;
        li.dataset.mastered = String(m >= THRESHOLD);
        li.title = `${Math.round(m * 100)}% likely learned`;
        return li;
      }),
    );
  }

  function showItem() {
    current = nextItem(progress, THRESHOLD);
    $("feedback").textContent = "";
    $("next").hidden = true;
    $("answer-form").hidden = current === null;
    $("done").hidden = current !== null;
    if (!current) return;
    $("skill-name").textContent = SKILLS.find((s) => s.id === current!.skill)!.name;
    $("prompt").textContent = current.prompt;
    const input = $<HTMLInputElement>("answer");
    input.value = "";
    input.disabled = false;
    $<HTMLButtonElement>("check").disabled = false;
    input.focus();
  }

  async function answer(given: string) {
    if (!current || !student) return;
    const correct = isCorrect(current, given);
    progress = record(progress, current, correct, PRIORS);
    const event: AnswerEvent = {
      id: newId(), student: student.name, classCode: student.classCode, item: current.id,
      skill: current.skill, correct, mastery: progress.mastery[current.skill], at: new Date().toISOString(),
    };
    await store.append(event);
    await store.set("progress", progress);
    $("feedback").textContent = correct ? "Correct!" : `Not quite. The answer is ${current.answer}.`;
    $("feedback").className = correct ? "good" : "bad";
    $<HTMLInputElement>("answer").disabled = true;
    $<HTMLButtonElement>("check").disabled = true;
    $("next").hidden = false;
    $("next").focus();
    showBars();
    void sync();
  }

  function start() {
    $("join").hidden = true;
    $("practice").hidden = false;
    showItem();
  }

  $("join-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    student = { name: $<HTMLInputElement>("name").value.trim(), classCode: $<HTMLInputElement>("class").value.trim().toUpperCase() };
    await store.set("student", student);
    start();
  });
  $("answer-form").addEventListener("submit", (e) => {
    e.preventDefault();
    void answer($<HTMLInputElement>("answer").value);
  });
  $("next").addEventListener("click", showItem);
  window.addEventListener("online", () => void sync());
  // The "online" event can fire before the connection really works, and one failed attempt
  // would otherwise leave answers waiting until the next answer (docs/LOG.md, 26 Nov).
  if (SYNC_URL) setInterval(() => void sync(), RETRY_MS);
  window.addEventListener("offline", () => void showSync());

  showBars();
  if (student) start();
  else $("join").hidden = false;
  await sync();

  if ("serviceWorker" in navigator && import.meta.env.PROD) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }
}

void main();
