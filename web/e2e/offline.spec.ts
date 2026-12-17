import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

const data = JSON.parse(readFileSync(new URL("../src/items.json", import.meta.url), "utf8")) as { items: { prompt: string; answer: string }[] };

const answerFor = (prompt: string) => data.items.find((i) => i.prompt === prompt)!.answer;

test("a whole session with the network off, then every answer reaches the teacher once", async ({ page, context }) => {
  await page.goto("/");
  // The service worker must have cached the app before the network goes.
  await page.evaluate(() => navigator.serviceWorker.ready);
  await page.reload();
  await expect.poll(() => page.evaluate(() => !!navigator.serviceWorker.controller)).toBe(true);

  await context.setOffline(true);
  await page.reload(); // the app itself now comes from the cache
  await expect(page.locator("#net")).toHaveText("Offline");
  const name = `Akosua-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`; // one student per run
  await page.fill("#name", name);
  await page.fill("#class", "jhs2a");
  await page.click("text=Start");

  for (let n = 0; n < 6; n++) {
    await expect(page.locator("#prompt")).not.toBeEmpty(); // the item is on screen
    const prompt = (await page.locator("#prompt").textContent()) ?? "";
    // Half right, half wrong, so mastery moves both ways.
    await page.fill("#answer", n % 2 ? "999" : answerFor(prompt));
    await page.click("#check");
    await expect(page.locator("#feedback")).toHaveText(n % 2 ? /Not quite/ : "Correct!");
    await page.click("#next");
  }
  await expect(page.locator("#sync")).toHaveText("6 answers waiting to be sent.");

  // Closing and reopening while offline keeps the progress and the queue.
  await page.reload();
  await expect(page.locator("#practice")).toBeVisible();
  await expect(page.locator("#sync")).toHaveText("6 answers waiting to be sent.");

  await context.setOffline(false);
  // Sent on the "online" event, or by the 10 s retry if that first attempt fails.
  await expect(page.locator("#sync")).toHaveText("All answers sent to your teacher.", { timeout: 25_000 });

  const cls = await (await page.request.get("http://127.0.0.1:8765/api/class/JHS2A")).json();
  const answers = Object.values(cls.students[name] as Record<string, { answers: number }>).reduce((n, s) => n + s.answers, 0);
  expect(answers).toBe(6);
});
