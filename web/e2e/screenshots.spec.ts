// Screenshots for the README (SHOTS=1 npx playwright test screenshots). The class data is
// synthetic: six simulated students answering through the real sync API.
import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { update } from "../src/bkt";

const SYNC = "http://127.0.0.1:8765";
test.skip(!process.env.SHOTS, "only when SHOTS=1");

test("practice screen on a phone", async ({ browser }) => {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  await page.goto("/");
  await page.fill("#name", "Akosua");
  await page.fill("#class", "jhs2a");
  await page.click("text=Start");
  await expect(page.locator("#prompt")).not.toBeEmpty();
  await page.fill("#answer", "20");
  await page.click("#check");
  await expect(page.locator("#feedback")).not.toBeEmpty();
  await page.screenshot({ path: "../docs/img/practice.png", fullPage: true });
});

test("teacher view", async ({ page, request }) => {
  // Simulated students: each has a chance of a right answer per skill, and the mastery sent is
  // computed by the app's own BKT from the app's starting parameters, as the app would.
  const priors = JSON.parse(readFileSync(new URL("../src/priors.json", import.meta.url), "utf8"));
  const skills = Object.keys(priors.params);
  const students = ["Akosua", "Kwame", "Esi", "Yaw", "Abena", "Kofi"];
  let seed = 7;
  const rand = () => ((seed = (seed * 1103515245 + 12345) % 2 ** 31) / 2 ** 31);
  const events = [];
  let n = 0;
  for (const student of students) {
    for (const skill of skills) {
      const p = priors.params[skill];
      const chance = 0.25 + rand() * 0.7;
      let m = p.prior;
      const answers = 3 + Math.floor(rand() * 5);
      for (let k = 0; k < answers; k++) {
        const correct = rand() < chance;
        m = update(m, correct, p);
        n++;
        events.push({ id: `shot-${String(n).padStart(8, "0")}`, student, classCode: "DEMO", item: `${skill}-01`,
          skill, correct, mastery: m, at: `2026-11-26T10:${String(k).padStart(2, "0")}:00Z` });
      }
    }
  }
  expect((await request.post(`${SYNC}/api/events`, { data: { events } })).ok()).toBe(true);
  await page.setViewportSize({ width: 1100, height: 560 });
  await page.goto(`${SYNC}/teacher?code=DEMO`);
  await page.screenshot({ path: "../docs/img/teacher.png", fullPage: true });
});
