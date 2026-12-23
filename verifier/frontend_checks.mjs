// OrderDesk frontend E2E checks (headless Chrome via playwright-core).
// Env: BASE_URL (default http://127.0.0.1:4173), CHROME_PATH (default Windows Chrome path).
import { chromium } from 'playwright-core'

const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
const CHROME = process.env.CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'

const results = []
function record(name, ok, detail = '') {
  results.push({ name, ok, detail })
  console.log((ok ? 'PASS  ' : 'FAIL  ') + name + (ok || !detail ? '' : ' — ' + detail))
}
function assert(cond, msg) { if (!cond) throw new Error(msg) }
async function step(name, fn) {
  try { await fn(); record(name, true) } catch (e) { record(name, false, String((e && e.message) || e).slice(0, 400)) }
}

const browser = await chromium.launch({ executablePath: CHROME, headless: true })
const page = await browser.newPage()
page.setDefaultTimeout(8000)

const rowIds = () => page.$$eval('[data-testid="order-row"]', els => els.map(e => e.getAttribute('data-order-id')))
const textOf = async (sel) => ((await page.textContent(sel)) || '').trim()

await page.goto(BASE, { waitUntil: 'domcontentloaded' })
await page.waitForSelector('[data-testid="order-row"]', { timeout: 20000 })

await step('frontend: page 1 shows 10 rows, newest first, 共 25 条, 第 1 / 3 页', async () => {
  const ids = await rowIds()
  assert(ids.length === 10, `expected 10 rows, got ${ids.length}`)
  assert(ids[0] === '25', `first row id=${ids[0]} expected 25`)
  const total = await textOf('[data-testid="total-count"]')
  assert(total.includes('25'), `total-count text="${total}"`)
  const info = await textOf('[data-testid="page-info"]')
  assert(info.includes('1') && info.includes('3'), `page-info text="${info}"`)
})

await step('frontend: next page shows page 2 (ids 15..6)', async () => {
  await page.click('[data-testid="next-page"]')
  await page.waitForFunction(() => document.querySelector('[data-testid="order-row"]')?.getAttribute('data-order-id') === '15', null, { timeout: 8000 })
  const ids = await rowIds()
  assert(ids.length === 10, `expected 10 rows on page 2, got ${ids.length}`)
  assert(ids[0] === '15' && ids[9] === '6', `page 2 ids=${ids.join(',')}`)
})

await step('frontend: last page (page 3) is reachable and shows 5 rows', async () => {
  const disabled = await page.isDisabled('[data-testid="next-page"]')
  assert(!disabled, 'next-page is disabled on page 2 — page 3 is unreachable')
  await page.click('[data-testid="next-page"]')
  await page.waitForFunction(() => document.querySelector('[data-testid="order-row"]')?.getAttribute('data-order-id') === '5', null, { timeout: 8000 })
  const ids = await rowIds()
  assert(ids.length === 5, `expected 5 rows on page 3, got ${ids.length}`)
  assert(ids[0] === '5' && ids[4] === '1', `page 3 ids=${ids.join(',')}`)
  const info = await textOf('[data-testid="page-info"]')
  assert(info.includes('3'), `page-info text="${info}"`)
})

await step('frontend: next-page is disabled on the last page', async () => {
  const disabled = await page.isDisabled('[data-testid="next-page"]')
  assert(disabled, 'next-page button should be disabled on the last page')
})

await step('frontend: status filter PAID shows 9 rows and 共 9 条', async () => {
  await page.selectOption('[data-testid="status-filter"]', 'PAID')
  await page.waitForFunction(() => (document.querySelector('[data-testid="total-count"]')?.textContent || '').includes('9'), null, { timeout: 8000 })
  const ids = await rowIds()
  assert(ids.length === 9, `expected 9 PAID rows, got ${ids.length}`)
  const badges = await page.$$eval('[data-testid="order-row"] .badge', els => els.map(e => e.textContent.trim()))
  assert(badges.every(b => b === 'PAID'), `non-PAID badge: ${badges.join(',')}`)
  const info = await textOf('[data-testid="page-info"]')
  assert(info.includes('1') && info.includes('1'), `page-info after filter="${info}"`)
})

await step('frontend: switching back to 全部 restores 25 orders', async () => {
  await page.selectOption('[data-testid="status-filter"]', '')
  await page.waitForFunction(() => (document.querySelector('[data-testid="total-count"]')?.textContent || '').includes('25'), null, { timeout: 8000 })
  const ids = await rowIds()
  assert(ids.length === 10, `expected 10 rows after reset, got ${ids.length}`)
})

await browser.close()

const failed = results.filter(r => !r.ok)
console.log(`\nfrontend: ${results.length - failed.length}/${results.length} checks passed`)
process.exit(failed.length ? 1 : 0)
