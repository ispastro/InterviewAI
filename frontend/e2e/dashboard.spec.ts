import { expect, test, type Page } from '@playwright/test';

const tokenKey = 'interviewme_token';
const plan = {
  id: 'plan-1', role_title: 'Backend Engineer', company: 'Acme',
  duration_minutes: 30, updated_at: '2026-01-01T12:00:00Z',
};
const interview = {
  ...plan, plan_id: plan.id, created_at: plan.updated_at, status: 'in_progress', id: 'open',
};

async function mockApi(page: Page) {
  const calls: string[] = [];
  await page.route('**/api/**', async route => {
    const req = route.request();
    const { pathname, search } = new URL(req.url());
    const token = req.headers().authorization;
    const returning = token === 'Bearer returning';
    const headers = { 'Access-Control-Allow-Origin': '*' };
    calls.push(pathname + search);
    const data: Record<string, unknown> = {
      '/api/auth/github/exchange': { access_token: 'returning' },
      '/api/auth/me': { id: returning ? '1' : '2', display_name: returning ? 'Alex Lee' : 'Sam Green', email: 'demo@example.com' },
      '/api/me/ai-credentials': returning ? [{ is_default: true, status: 'active' }] : [],
      '/api/me/practice-plans': returning ? [plan] : [],
      '/api/me/practice-interviews?limit=5': returning ? [interview, { ...interview, id: 'done', status: 'scored', overall_score: 3 }] : [],
    };
    const json = data[pathname + search];
    await route.fulfill({ status: json ? 200 : 404, headers, json: json ?? {} });
  });
  return calls;
}

async function session(page: Page, token: string) {
  await page.addInitScript(({ key, value }) => localStorage.setItem(key, value), { key: tokenKey, value: token });
}

test('signed-out users return to their original protected route after sign-in', async ({ page }) => {
  await page.goto('/plans/new');
  await expect(page).toHaveURL(/login\?next=%2Fplans%2Fnew/);
  await expect(page.getByRole('link', { name: 'Continue with GitHub' })).toHaveAttribute('href', /next=%2Fplans%2Fnew/);
});

test('callback exchanges once, ignores external redirects and shows recent work', async ({ page }) => {
  const calls = await mockApi(page);
  await page.goto('/auth/callback#code=sample&next=%2F%5Cexample.org');
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole('heading', { name: 'Hi, Alex' })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Resume interview' })).toHaveAttribute('href', '/interviews/open');
  await expect(page.getByText('3.0 / 4')).toBeVisible();
  await expect(page.getByRole('link', { name: 'New plan' })).toHaveAttribute('href', '/plans/new');
  expect(calls.filter(path => path === '/api/auth/me')).toHaveLength(1);
  expect(calls.filter(path => path.endsWith('/exchange'))).toHaveLength(1);
  await page.getByRole('button', { name: 'Account: Alex Lee' }).click();
  await page.getByText('Sign out').click();
  await expect(page).toHaveURL('/');
  expect(await page.evaluate(key => localStorage.getItem(key), tokenKey)).toBeNull();
});

test('switching accounts clears cached plans and interviews on mobile', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 });
  await session(page, 'returning');
  await mockApi(page);
  await page.goto('/dashboard');
  await expect(page.getByText('Practice plans', { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  await page.evaluate(key => {
    localStorage.setItem(key, 'new');
    window.dispatchEvent(new StorageEvent('storage', { key }));
  }, tokenKey);
  await expect(page.getByRole('heading', { name: 'Hi, Sam' })).toBeVisible();
  await expect(page.getByText('Your first interview')).toBeVisible();
  await expect(page.getByText(/Acme/)).toHaveCount(0);
  await expect(page.getByRole('link', { name: 'Connect AI key' })).toHaveAttribute('href', '/keys');
});

test('profile failure offers manual recovery', async ({ page }) => {
  await session(page, 'new');
  await mockApi(page);
  await page.route('**/api/auth/me', route => route.fulfill({ status: 503, json: {} }));
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { name: 'Couldn’t open your workspace' })).toBeVisible();
  await page.unroute('**/api/auth/me');
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(page.getByText('Your first interview')).toBeVisible();
});

test('expired session is cleared and returns to login', async ({ page }) => {
  await page.goto('/login');
  await page.evaluate(key => localStorage.setItem(key, 'expired'), tokenKey);
  await page.route('**/api/auth/me', route => route.fulfill({ status: 401, json: {} }));
  await page.goto('/dashboard');
  await expect(page).toHaveURL(/login\?next=%2Fdashboard/);
  expect(await page.evaluate(key => localStorage.getItem(key), tokenKey)).toBeNull();
});

test('saved work stays accessible when the default key needs attention', async ({ page }) => {
  await session(page, 'returning');
  await mockApi(page);
  await page.route('**/api/me/ai-credentials', route => route.fulfill({ json: [
    { status: 'invalid_key', is_default: true },
    { status: 'active', is_default: false },
  ] }));
  await page.goto('/dashboard');
  await expect(page.getByRole('link', { name: 'Manage keys' })).toHaveAttribute('href', '/keys');
  await expect(page.getByRole('link', { name: /Acme.*Updated/ })).toHaveAttribute('href', '/plans/plan-1');
  await expect(page.getByText('3.0 / 4')).toBeVisible();
});

test('a history outage does not hide saved plans', async ({ page }) => {
  await session(page, 'returning');
  await mockApi(page);
  await page.route('**/api/me/practice-interviews?limit=5', route => route.fulfill({ status: 503, json: {} }));
  await page.goto('/dashboard');
  await expect(page.getByText('Couldn’t load recent interviews.')).toBeVisible();
  await expect(page.getByRole('link', { name: /Acme.*Updated/ })).toBeVisible();
});

test('failed plan generation is never retried automatically', async ({ page }) => {
  await session(page, 'returning');
  await mockApi(page);
  let submissions = 0;
  await page.route('**/api/me/practice-plans', async route => {
    if (route.request().method() !== 'POST') return route.fallback();
    submissions++;
    await route.fulfill({ status: 503, json: { message: 'Service busy' } });
  });
  await page.goto('/plans/new');
  await page.locator('#job-post').fill('Build reliable backend services with Python and PostgreSQL. '.repeat(5));
  await page.getByRole('button', { name: 'Build my plan' }).click();
  await expect(page.getByText('Service busy')).toBeVisible();
  expect(submissions).toBe(1);
});

test('mobile menu stays transparent on hover and restores focus on Escape', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 720 });
  await page.goto('/');
  const toggle = page.getByRole('button', { name: 'Open menu' });
  await toggle.hover();
  await expect(toggle).toHaveCSS('background-color', 'rgba(0, 0, 0, 0)');
  await toggle.click();
  const menu = page.getByRole('navigation', { name: 'Mobile' });
  await menu.getByRole('link', { name: 'FAQ' }).focus();
  await page.keyboard.press('Escape');
  await expect(menu).toBeHidden();
  await expect(toggle).toBeFocused();
});

test('expired callback clears the code and offers sign-in again', async ({ page }) => {
  await mockApi(page);
  await page.route('**/api/auth/github/exchange', route => route.fulfill({ status: 401, json: {} }));
  await page.goto('/auth/callback#code=expired');
  await expect(page.getByText(/This sign-in link has expired/)).toBeVisible();
  await expect(page).toHaveURL(/\/auth\/callback$/);
  await expect(page.getByRole('link', { name: 'Back to sign in' })).toHaveAttribute('href', '/login');
  expect(await page.evaluate(key => localStorage.getItem(key), tokenKey)).toBeNull();
});
