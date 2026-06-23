import { chromium } from 'playwright'

const browser = await chromium.launch({ headless: true })
const errors = []

async function verifyDesktop() {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 })
  page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()) })
  page.on('pageerror', (error) => errors.push(error.message))
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' })
  await page.locator('.paper-row').first().waitFor()
  const count = await page.locator('.paper-row').count()
  if (count !== 20) throw new Error(`Expected 20 paper rows, got ${count}`)
  await page.screenshot({ path: 'verification/desktop.png', fullPage: true })
  await page.locator('.paper-row').filter({ hasText: 'Generative Agents' }).first().click()
  await page.locator('.detail-drawer').waitFor()
  await page.screenshot({ path: 'verification/detail.png', fullPage: true })
  const tabs = await page.locator('.detail-tabs button:not(:disabled)').count()
  if (tabs < 2) throw new Error(`Expected analysis tabs, got ${tabs}`)
  await page.close()
}

async function verifyMobile() {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 })
  page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()) })
  page.on('pageerror', (error) => errors.push(error.message))
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' })
  await page.locator('.paper-row').first().waitFor()
  await page.screenshot({ path: 'verification/mobile.png', fullPage: true })
  await page.locator('.filter-button').click()
  await page.locator('.sidebar.open').waitFor()
  await page.screenshot({ path: 'verification/mobile-filter.png' })
  await page.close()
}

await verifyDesktop()
await verifyMobile()
await browser.close()
if (errors.length) throw new Error(`Browser errors:\n${errors.join('\n')}`)
console.log('UI verification passed')
