import { execFileSync } from 'node:child_process'
import { expect, test, type Page } from '@playwright/test'

test.skip(!process.env.TEST_DATABASE_URL, 'PostgreSQL-backed conversation requires TEST_DATABASE_URL')

async function choose(page: Page, label: string, answer: string) {
  await page.getByLabel(label, { exact: true }).selectOption({ label: answer })
  await page.getByRole('button', { name: 'Confirm answer' }).click()
}

test('complete synthetic screening, reload, correct and delete', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await page.getByRole('button', { name: /Alex/ }).click()
  await choose(page, 'Primary residence', 'Yes')
  await page.getByLabel('Household size', { exact: true }).fill('2')
  await page.getByRole('button', { name: 'Confirm answer' }).click()
  await page.getByLabel('Gross annual household income').fill('32000')
  await page.getByRole('button', { name: 'Confirm answer' }).click()
  await page.getByRole('button', { name: 'See screening results' }).click()
  const electric = page.getByRole('article').filter({ has: page.getByRole('heading', { name: 'Fictional electricity credit' }) })
  await expect(electric).toContainText('Preliminary criteria met')
  await expect(page.getByRole('link', { name: /Official source.*SCE CARE/ }).first()).toBeVisible()
  await page.reload()
  await expect(page.getByRole('button', { name: 'Edit Gross annual household income' })).toBeVisible()
  await page.getByRole('button', { name: 'Edit Gross annual household income' }).click()
  await page.getByRole('spinbutton', { name: 'Gross annual household income', exact: true }).fill('70000')
  await page.getByRole('button', { name: 'Confirm answer' }).click()
  await choose(page, 'Gas account', 'Inactive')
  await page.getByRole('button', { name: 'See screening results' }).click()
  await expect(electric).toContainText('Preliminary criteria not met')
  await page.getByRole('button', { name: 'Delete this session' }).click()
  await expect(page.getByRole('heading', { name: 'Choose a fictional household' })).toBeVisible()
})

test('ask separate providers and retain skipped answers across reload', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Start blank session' }).click()
  await choose(page, 'County', 'Los Angeles County')
  await choose(page, 'Electricity provider', 'LADWP')
  await expect(page.getByLabel('Gas provider', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Skip question' }).click()
  await page.reload()
  await expect(page.getByText('Skipped', { exact: true })).toBeVisible()
  await expect(page.getByLabel('Gas provider', { exact: true })).toHaveCount(0)
  await page.getByRole('button', { name: 'See screening results' }).click()
  await expect(page.getByText('More information needed', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Delete this session' }).click()
})

test('recover from database session expiration', async ({ page }) => {
  await page.goto('/')
  const created = page.waitForResponse(response =>
    response.url().endsWith('/api/v1/sessions') && response.request().method() === 'POST')
  await page.getByRole('button', { name: 'Start blank session' }).click()
  const { session_id } = await (await created).json()
  await expect(page.getByLabel('County', { exact: true })).toBeVisible()
  execFileSync('python', ['-B', '-c',
    "import os, sys, psycopg; url=os.environ['TEST_DATABASE_URL'].replace('postgresql+psycopg://','postgresql://',1); conn=psycopg.connect(url); conn.execute('UPDATE household_sessions SET expires_at = now() WHERE id = %s', (sys.argv[1],)); conn.commit(); conn.close()",
    session_id,
  ], { stdio: 'pipe' })
  await page.reload()
  await expect(page.getByText('This session has expired or is unavailable.', { exact: false })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Start blank session' })).toBeVisible()
})

test('mocked suggestions require explicit confirmation', async ({ page }) => {
  await page.route('**/health', async route => {
    const response = await route.fetch()
    await route.fulfill({ response, json: { ...await response.json(), extraction_enabled: true } })
  })
  await page.route('**/api/v1/sessions/*/extract', route => route.fulfill({
    json: { status: 'ready', proposals: { household_size: 2 } },
  }))
  await page.goto('/')
  await page.getByRole('button', { name: 'Start blank session' }).click()
  await page.getByText('Suggest answers from fictional text').click()
  await page.getByLabel('Fictional household description').fill('Two people live in this fictional household.')
  await page.getByRole('button', { name: 'Request suggestions' }).click()
  await expect(page.getByText('Review the suggested answers below.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Edit Household size' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Confirm Household size', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Edit Household size' })).toBeVisible()
  await page.getByRole('button', { name: 'Delete this session' }).click()
})
