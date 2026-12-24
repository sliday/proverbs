import { test, type Browser } from '@e2e-dev/web';
import { expect } from 'e2e';

declare const vp: () => any; // the map of the page
const SAYING = 'The blind leading the blind';
const idOf = (browser: Browser) => browser.evaluate((p: string) => (window as any).PAINTING.scenes.find((s: any) => s.p === p).id as string, SAYING);
const judge = (browser: Browser, verdict: string, hint = 'Look at the hands') => browser.route(/\/api\/judge/, async (route) => { await route.fulfill({ json: { verdict, hint } }); });

test('the saying stays hidden until it is named', async ({ app, browser }) => {
  await app.open('/en/'); const id = await idOf(browser);
  await app.open(`/en/?q=${id}`);
  await expect(browser.locator('#play')).toBeVisible();
  await expect(browser.locator('#read')).not.toBeVisible();
  await browser.locator('#g').fill('The blind leading the blnd');
  await browser.locator('#go').tap();
  await expect(browser.locator('#p')).toHaveText(SAYING);
  await expect(browser.locator('#score')).toContainText('1 of');
});

test('three wrong guesses show the answer and give no point', async ({ app, browser }) => {
  await judge(browser, 'wrong');
  await app.open('/en/'); const id = await idOf(browser);
  await app.open(`/en/?q=${id}`);
  for (const [i, guess] of ['zebra', 'yak', 'emu'].entries()) {
    await browser.locator('#g').fill(guess);
    await browser.locator('#go').tap();
    if (i < 2) { await expect(browser.locator('#left')).toContainText(String(2 - i)); await expect(browser.locator('#say')).toContainText('Look at the hands'); }
  }
  await expect(browser.locator('#p')).toHaveText(SAYING);
  await expect(browser.locator('#score')).toContainText('0 of');
});

test('a silent judge does not cost a guess', async ({ app, browser }) => {
  await browser.route(/\/api\/judge/, async (route) => { await route.fulfill({ status: 502, json: {} }); });
  await app.open('/en/'); const id = await idOf(browser);
  await app.open(`/en/?q=${id}`);
  await browser.locator('#g').fill('zebra');
  await browser.locator('#go').tap();
  await expect(browser.locator('#say')).toContainText('does not count');
  await expect(browser.locator('#left')).toContainText('3');
});

test('giving up shows all answers and a card to share', async ({ app, browser }) => {
  await app.open('/en/');
  await browser.locator('#give').tap();
  await browser.locator('#yes').tap();
  await expect(browser.locator('#end')).toBeVisible();
  await expect(browser.locator('#dare')).toBeVisible();
  await browser.locator('#shut').tap();
  await browser.locator('#list').tap();
  const [shown, all] = await browser.evaluate(() => [document.querySelectorAll('#rows button').length, (window as any).PAINTING.scenes.length]) as number[];
  expect(shown).toBe(all);
});

test('a shared link opens the scene with the score to beat', async ({ app, browser }) => {
  await app.open('/en/'); const id = await idOf(browser);
  await app.open(`/c/en/43/${id}`);
  await browser.waitForURL(/by=43/);
  await expect(browser.locator('#play')).toBeVisible();
  await expect(browser.locator('#by')).toContainText('43');
  const card = await browser.evaluate(async (q: string) => { const r = await fetch(`/api/card?c=en&n=43&q=${q}`); return `${r.status} ${r.headers.get('content-type')}`; }, id);
  expect(card).toBe('200 image/png');
});

test('closing a scene goes back out to the view from before', async ({ app, browser }) => {
  const zoom = () => browser.evaluate(() => { const v = vp(); return Math.round(10 * v.getZoom() / v.getHomeZoom()) / 10; }) as Promise<number>;
  await app.open('/en/'); const id = await idOf(browser);
  await browser.evaluate((q: string) => { (window as any).show((window as any).PAINTING.scenes.findIndex((s: any) => s.id === q)); }, id);
  await expect(browser.locator('#play')).toBeVisible();
  expect(await zoom()).toBeGreaterThan(1.5);
  await browser.locator('#close').tap();
  await expect(browser.locator('#card')).not.toBeVisible();
  await expect.poll(zoom).toBe(1);
});

for (const [land, saying] of [['cn', '守株待兔'], ['jp', '猫に小判']] as const) test(`a saying in its own script counts: ${land}`, async ({ app, browser }) => {
  await app.open(`/${land}/`);
  const id = await browser.evaluate((p: string) => (window as any).PAINTING.scenes.find((s: any) => s.p === p).id as string, saying);
  await app.open(`/${land}/?q=${id}`);
  await browser.locator('#g').fill(saying);
  await browser.locator('#go').tap();
  await expect(browser.locator('#p')).toHaveText(saying);
  const card = await browser.evaluate(async ([c, q]: string[]) => { const r = await fetch(`/api/card?c=${c}&n=7&q=${q}`); return `${r.status} ${r.headers.get('content-type')}`; }, [land, id]);
  expect(card).toBe('200 image/png');
});

if (process.env.LIVE_JUDGE) test('the live judge tells right from wrong', async ({ app, browser }) => {
  await app.open('/en/'); const id = await idOf(browser);
  const ask = (g: string) => browser.evaluate(async ([q, t]: string[]) => (await (await fetch(`/api/judge?c=en&q=${q}&g=${encodeURIComponent(t!)}`)).json()).verdict as string, [id, g]);
  expect(await ask('one sightless man leads other sightless men')).toBe('right');
  expect(await ask('a bird in the hand')).toBe('wrong');
});
