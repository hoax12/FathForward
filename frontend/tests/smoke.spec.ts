import { expect, test, type Page } from '@playwright/test'

async function completeWizard(page: Page, county: string, needs: string[]) {
  await page.goto('/legacy')
  await page.getByLabel('ZIP Code').fill(county === 'Los Angeles' ? '90011' : '92612')
  await page.getByLabel('City').fill(county === 'Los Angeles' ? 'Los Angeles' : 'Irvine')
  await page.getByLabel('County').selectOption(county)
  await page.getByRole('button', { name: '$20-35k' }).click()
  await page.getByRole('button', { name: 'Employee (W-2)' }).click()
  await page.getByRole('button', { name: 'Continue' }).click()
  for (const need of needs) {
    await page.getByRole('button', { name: need, exact: true }).click()
  }
  await page.getByRole('button', { name: 'Continue' }).click()
  const request = page.waitForRequest(req => req.url().endsWith('/api/intake') && req.method() === 'POST')
  await page.getByRole('button', { name: 'Find My Programs' }).click()
  return (await request).postDataJSON()
}

test('county is explicit and an outside profile gets no examples', async ({ page }) => {
  const body = await completeWizard(page, 'Outside Los Angeles', ['Utilities'])
  expect(body.location).toEqual({ zip_code: '92612', city: 'Irvine', county: 'Outside Los Angeles' })
  await expect(page.getByText('No synthetic examples matched')).toBeVisible()
  await expect(page.getByText('This demo covers Los Angeles County.')).toBeVisible()
})

test('keyless wizard renders synthetic results and supports owner deletion', async ({ page, browser }) => {
  const body = await completeWizard(page, 'Los Angeles', ['Utilities', 'Cash flow', 'Rent or shelter', 'Business licensing'])
  expect(body.urgent_needs).toEqual(['utilities', 'cashflow', 'housing', 'licensing'])
  expect(body).not.toHaveProperty('free_text')
  await expect(page.getByRole('heading', { name: 'Demo screening results' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Emergency Utilities Assistance' })).toBeVisible()
  await expect(page.getByText('Synthetic program data for demonstration only.', { exact: false })).toBeVisible()
  await expect(page.getByText(/Verified|211 LA/)).toHaveCount(0)
  await expect(page.getByRole('link', { name: /apply/i })).toHaveCount(0)
  const resultUrl = page.url()
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Demo screening results' })).toBeVisible()

  const other = await browser.newPage()
  try {
    await other.goto(resultUrl)
    await expect(other.getByText('Session not found or expired.')).toBeVisible()
  } finally {
    await other.close()
  }

  await page.getByRole('button', { name: 'Delete this result' }).click()
  await expect(page.getByRole('heading', { name: 'PathForward' })).toBeVisible()
  await page.goto(resultUrl)
  await expect(page.getByText('Session not found or expired.')).toBeVisible()
})
