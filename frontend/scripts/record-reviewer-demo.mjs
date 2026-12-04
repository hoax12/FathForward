import { mkdir, rename } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium, expect } from '@playwright/test'

const base = 'http://127.0.0.1:18082'
const output = resolve('../docs/demo')
const verifyOnly = process.argv.includes('--verify-only')
const desktop = { width: 1440, height: 1000 }
const mobile = { width: 390, height: 844 }
const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'msedge' })

const button = (page, name) => page.getByRole('button', { name, exact: typeof name === 'string' })
const label = (page, name) => page.getByLabel(name, { exact: true })
const card = (page, title) => page.getByRole('article').filter({
  has: page.getByRole('heading', { name: title, exact: true }),
})
async function choose(page, field, answer) {
  await label(page, field).selectOption({ label: answer })
  await button(page, 'Confirm answer').click()
}
async function screen(page) {
  const response = page.waitForResponse(r => r.url().endsWith('/screen') && r.ok())
  await button(page, 'See screening results').click()
  const { decisions } = await (await response).json()
  await expect(page.getByRole('heading', { name: 'Preliminary screening results' })).toBeVisible()
  return decisions
}
async function disclose(page, decision) {
  const result = card(page, decision.title)
  const details = result.getByText('Policy details for ' + decision.title, { exact: true })
  await details.focus()
  await details.press('Enter')
  await expect(result.getByText('Policy version: ' + decision.version, { exact: true })).toBeVisible()
}
async function landing(page) {
  await page.goto(base)
  await expect(page.getByRole('heading', { name: 'Choose a fictional household' })).toBeVisible()
  await expect(button(page, 'Start blank session')).toHaveCount(0)
  await expect(page.getByRole('textbox')).toHaveCount(0)
  const health = await (await page.request.get(base + '/health')).json()
  expect(health.public_demo).toBe(true)
  expect(health.extraction_enabled).toBe(false)
}

async function alex(page, pause, capture) {
  await landing(page)
  await capture('desktop-landing.png')
  await pause(8)
  await button(page, /Alex/).click()
  await expect(label(page, 'Primary residence')).toBeVisible()
  await capture('desktop-adaptive.png')
  await pause(7)
  await choose(page, 'Primary residence', 'Yes')
  await expect(label(page, 'Household size')).toBeVisible()
  await pause(5)
  await choose(page, 'Household size', '2')
  await expect(label(page, 'Gross annual household income')).toBeVisible()
  await pause(5)
  await choose(page, 'Gross annual household income', '$32,000')
  let decisions = await screen(page)
  const title = 'Fictional electricity credit'
  const electric = card(page, title)
  await expect(electric).toContainText('Preliminary criteria met')
  await pause(8)
  await button(page, 'Edit Gross annual household income').click()
  await expect(page.getByRole('heading', { name: 'Correct gross annual household income' })).toBeVisible()
  await pause(5)
  await choose(page, 'Gross annual household income', '$70,000')
  await expect(label(page, 'Gas account')).toBeVisible()
  await pause(6)
  await button(page, 'Skip question').click()
  await expect(page.getByText('Skipped', { exact: true })).toBeVisible()
  decisions = await screen(page)
  await expect(electric).toContainText('Preliminary criteria not met')
  await expect(page.getByText('More information needed', { exact: true }).first()).toBeVisible()
  await disclose(page, decisions.find(r => r.title === title))
  await capture('desktop-results.png')
  await pause(9)
  const referral = decisions.find(r => r.disposition === 'referral' && r.sources.length)
  const referralCard = card(page, referral.title)
  await disclose(page, referral)
  await referralCard.evaluate(element => element.scrollIntoView({ behavior: 'smooth', block: 'center' }))
  await expect(referralCard).toContainText('Contact the provider')
  await expect(referralCard.getByRole('link', { name: /Official source/ }).first()).toBeVisible()
  await pause(8)
  await button(page, 'Delete this session').click()
  await expect(page.getByRole('heading', { name: 'Choose a fictional household' })).toBeVisible()
  await page.getByText('Mocked AI extraction examples', { exact: true }).click()
  await expect(page.getByText('Mocked proposals', { exact: true })).toBeVisible()
  await label(page, 'Fictional example').selectOption({ label: 'Conflicting household size' })
  await expect(page.getByText('Unknown. The fictional facts conflict.', { exact: true })).toBeVisible()
  await expect(page.getByRole('textbox')).toHaveCount(0)
  await capture('desktop-mocked.png')
  await pause(11)
  console.log('Alex: adaptive questions, correction, skip, revised screening, unknown, referral, source and version disclosures, deletion, mocked panel.')
}

async function verifyPersona(persona) {
  const context = await browser.newContext({ viewport: mobile, isMobile: true, hasTouch: true, deviceScaleFactor: 2 })
  try {
    const page = await context.newPage()
    await landing(page)
    if (!verifyOnly && persona === 'Jordan') {
      await page.screenshot({ path: resolve(output, 'mobile-landing.png'), fullPage: true })
    }
    await button(page, new RegExp(persona)).click()
    if (persona === 'Jordan') {
      await expect(label(page, 'Primary residence')).toBeVisible()
      if (!verifyOnly) await page.screenshot({ path: resolve(output, 'mobile-adaptive.png'), fullPage: true })
      while (await button(page, 'Skip question').isVisible()) {
        const response = page.waitForResponse(r => r.url().includes('/next-question') && r.ok())
        await button(page, 'Skip question').click()
        const next = await (await response).json()
        if (next.question === null) break
        await expect(label(page, 'Primary residence')).toHaveCount(0)
      }
    }
    const decisions = await screen(page)
    expect(decisions.some(d => d.disposition === 'referral')).toBe(true)
    const first = decisions.find(d => d.disposition === 'referral')
    await disclose(page, first)
    if (persona === 'Sam') {
      expect(decisions.some(d => d.disposition === 'true')).toBe(false)
    }
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', mobile.width)
    await button(page, 'Delete this session').click()
    await expect(page.getByRole('heading', { name: 'Choose a fictional household' })).toBeVisible()
    console.log(persona + ': public mobile screening, referral, pinned version and deletion passed.')
  } finally {
    await context.close()
  }
}

try {
  await mkdir(output, { recursive: true })
  await verifyPersona('Jordan')
  await verifyPersona('Sam')
  const context = await browser.newContext({
    viewport: desktop,
    ...(verifyOnly ? {} : { recordVideo: { dir: resolve(output, 'recording'), size: desktop } }),
  })
  const page = await context.newPage()
  const video = page.video()
  let recorded = false
  try {
    await alex(page, seconds => verifyOnly ? Promise.resolve() : new Promise(r => setTimeout(r, seconds * 1000)),
      name => verifyOnly ? Promise.resolve() : page.screenshot({ path: resolve(output, name) }))
    recorded = true
  } finally {
    await context.close()
  }
  if (video && recorded) await rename(await video.path(), resolve(output, 'pathforward-demo.webm'))
} finally {
  await browser.close()
}
