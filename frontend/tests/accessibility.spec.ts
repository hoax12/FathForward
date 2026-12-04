import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

test.skip(!process.env.TEST_DATABASE_URL, 'Requires local PostgreSQL')

async function check(page: Page) {
  const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
  expect(result.violations.map(({ id, nodes }) => ({ id, nodes: nodes.map(node => node.target) }))).toEqual([])
}

for (const viewport of [{ width: 390, height: 844 }, { width: 768, height: 1024 }, { width: 1440, height: 900 }]) {
  test(`accessibility and keyboard flow at ${viewport.width}px`, async ({ page }) => {
    await page.setViewportSize(viewport)
    await page.goto('/')
    await expect(page.getByRole('heading', { name: 'Choose a fictional household' })).toBeVisible()
    await check(page)
    await page.getByRole('button', { name: /Alex/ }).focus()
    await page.keyboard.press('Enter')
    const primary = page.getByLabel('Primary residence', { exact: true })
    await expect(primary).toBeFocused()
    await check(page)
    await primary.press('ArrowDown')
    await page.keyboard.press('Tab')
    await expect(page.getByRole('button', { name: 'Confirm answer' })).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.getByLabel('Household size', { exact: true })).toBeVisible()
    await page.getByRole('button', { name: 'Delete this session' }).click()
    await page.getByRole('button', { name: /Sam/ }).click()
    const screen = page.waitForResponse(response => response.url().endsWith('/screen') && response.ok())
    await page.getByRole('button', { name: 'See screening results' }).click()
    await expect(page.getByRole('heading', { name: 'Preliminary screening results' })).toBeFocused()
    await expect(page.getByText('Contact the provider', { exact: true }).first()).toBeVisible()
    await check(page)
    const { decisions } = await (await screen).json()
    const first = decisions[0]
    const card = page.getByRole('article').filter({ has: page.getByRole('heading', { name: first.title, exact: true }) })
    const disclosure = card.locator('summary')
    const version = card.getByText(`Policy version: ${first.version}`, { exact: true })
    await expect(disclosure).toHaveText(`Policy details for ${first.title}`)
    await expect(version).toBeHidden()
    await disclosure.focus()
    await expect(disclosure).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(version).toBeVisible()
    await check(page)
    await page.keyboard.press('Space')
    await expect(version).toBeHidden()
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', viewport.width)
    await page.getByRole('button', { name: 'Delete this session' }).click()
  })
}

test('accessible loading and health error', async ({ page }) => {
  let release: () => void = () => {}
  const wait = new Promise<void>(resolve => { release = resolve })
  await page.route('**/health', async route => {
    await wait
    await route.fulfill({ status: 503, json: { detail: 'Unavailable' } })
  })
  await page.goto('/')
  await expect(page.getByRole('status')).toContainText('Loading PathForward')
  release()
  await expect(page.getByRole('alert')).toContainText('temporarily unavailable')
  await expect(page.getByRole('button', { name: 'Try again' })).toBeVisible()
  await check(page)
})
