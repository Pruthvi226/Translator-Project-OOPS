import { test, expect } from '@playwright/test';
test.beforeEach(async ({ page }) => {
  await page.route('https://fonts.googleapis.com/**', route => route.abort());
  await page.route('**/api/v1/**', async route => {
    const url = route.request().url();
    const body = url.endsWith('/capabilities') ? {languages:{en:'English',hi:'Hindi'},providers:[{id:'gemini',tone:true}],speech:false,rag:false} : url.endsWith('/auth/signup') ? {access_token:'test-token'} : url.endsWith('/me') ? {name:'Test Learner',email:'test@example.com',preferences:{}} : url.endsWith('/translate') ? {id:'translation-1',translated_text:'नमस्ते',detected_language:'en',providers:['gemini'],warnings:[]} : {};
    await route.fulfill({json:body});
  });
});
test('sign up and translate through the workspace', async ({ page }) => {
  await page.goto('/', { waitUntil: 'domcontentloaded' });
  await expect(page.getByRole('heading', {name:'Translation studio.'})).toBeVisible();
  await page.screenshot({path:`test-results/workspace-${test.info().project.name}.png`,fullPage:true});
  await page.getByLabel('Text to translate').fill('Hello');
  await page.getByRole('button', {name:'Translate',exact:true}).click();
  await page.getByLabel('Your name').fill('Test Learner');
  await page.getByLabel('Email address').fill('test@example.com');
  await page.getByLabel('Password').fill('strong-password-123');
  await page.getByRole('button',{name:'Create your account'}).click();
  await expect(page.getByRole('dialog')).toBeHidden();
  await page.getByRole('button',{name:'Translate',exact:true}).click();
  await expect(page.getByText('नमस्ते',{exact:true})).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
});
test('renders untrusted model output as text', async ({ page }) => {
  await page.route('**/api/v1/translate', route => route.fulfill({json:{id:'unsafe',translated_text:'<img src=x onerror=alert(1)>',detected_language:'en',providers:['gemini'],warnings:[]}}));
  await page.goto('/', { waitUntil: 'domcontentloaded' });
  await page.getByLabel('Text to translate').fill('Hello');
  await page.getByRole('button',{name:'Translate',exact:true}).click();
  await page.getByLabel('Your name').fill('Test Learner');
  await page.getByLabel('Email address').fill('test@example.com');
  await page.getByLabel('Password').fill('strong-password-123');
  await page.getByRole('button',{name:'Create your account'}).click();
  await expect(page.getByRole('dialog')).toBeHidden();
  await page.getByRole('button',{name:'Translate',exact:true}).click();
  await expect(page.locator('.translated-content')).toHaveText('<img src=x onerror=alert(1)>');
  await expect(page.locator('img[src="x"]')).toHaveCount(0);
});

test('opens the Research Lab and displays the held-out comparison', async ({ page }) => {
  await page.goto('/', { waitUntil: 'domcontentloaded' });
  const menu = page.getByRole('button', { name: 'Open navigation' });
  if (await menu.isVisible()) await menu.click();
  await page.getByRole('button', { name: 'Research Lab' }).click();
  const lab = page.getByRole('region', { name: 'Research Lab' });
  await expect(lab.getByRole('heading', { name: 'Held-out comparison' })).toBeVisible();
  const historical = lab.getByRole('table', { name: 'Historical QE comparison' });
  await expect(historical.getByRole('row', { name: /Classical/ })).toContainText('0.746');
  await expect(historical.getByRole('row', { name: /XLM-R/ })).toContainText('0.615');
  await expect(lab.getByText(/Routing evaluation awaits/)).toBeVisible();
  await expect(lab.getByRole('table', { name: 'FLORES-200 baselines' })).toBeVisible();
  const routing = lab.getByRole('table', { name: 'FLORES-200 routing comparison' });
  await expect(routing.getByRole('row', { name: /Frozen cascade/ })).toContainText('40.022');
  const sandbox = lab.getByRole('region', { name: 'SARR research sandbox' });
  await sandbox.getByLabel('Risk budget').selectOption('0.2');
  await expect(sandbox.getByText('94.0%', { exact: true })).toBeVisible();
  await sandbox.getByLabel('Routing policy').selectOption('always_nllb');
  await expect(sandbox.getByText('59.77', { exact: true })).toBeVisible();
});
