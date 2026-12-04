import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

const publicUrl = process.env.PUBLIC_DEMO_TEST_URL
test.skip(!publicUrl, 'Requires local release containers')

test('public container confines screening to fictional presets', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(publicUrl!)
  await expect(page.getByRole('heading', { name: 'Choose a fictional household' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Start blank session' })).toHaveCount(0)
  await expect(page.getByRole('link', { name: 'Legacy fixture wizard' })).toHaveCount(0)
  await page.getByText('Mocked AI extraction examples', { exact: true }).click()
  await expect(page.getByText('Mocked proposals', { exact: true })).toBeVisible()
  await page.getByLabel('Fictional example', { exact: true }).selectOption({ label: 'Conflicting household size' })
  await expect(page.getByText('Unknown. The fictional facts conflict.', { exact: true })).toBeVisible()
  await expect(page.getByRole('textbox')).toHaveCount(0)
  await page.getByRole('button', { name: /Alex/ }).click()
  await page.getByLabel('Primary residence', { exact: true }).selectOption({ label: 'Yes' })
  await page.getByRole('button', { name: 'Confirm answer' }).click()
  await page.getByLabel('Household size', { exact: true }).selectOption({ label: '2' })
  await page.getByRole('button', { name: 'Confirm answer' }).click()
  await page.getByLabel('Gross annual household income', { exact: true }).selectOption({ label: '$32,000' })
  await page.getByRole('button', { name: 'Confirm answer' }).click()
  await page.getByRole('button', { name: 'See screening results' }).click()
  await expect(page.getByText('Fictional example rules', { exact: true }).first()).toBeVisible()
  await expect(page.getByText('Contact the provider', { exact: true }).first()).toBeVisible()
  expect((await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()).violations).toEqual([])
  await page.getByRole('button', { name: 'Delete this session' }).click()
})
