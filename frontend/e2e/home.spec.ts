import { expect, test } from '@playwright/test'

test('B00-N01', async ({ page, request, baseURL }, info) => {
  const health = await request.get('/health')
  expect(health.status()).toBe(200)
  expect(await health.json()).toEqual({ status: 'ok' })
  const external: string[] = []
  await page.route('**/*', route => {
    const origin = new URL(route.request().url()).origin
    if (origin === baseURL) return route.continue()
    external.push(origin)
    return route.abort()
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: '系统运行正常' })).toBeVisible()
  await expect(page.getByText('已连接', { exact: true })).toBeVisible()
  await expect(page.getByText('运行正常', { exact: true })).toBeVisible()
  const check = page.waitForResponse('**/ready')
  await page.getByRole('button').click()
  expect((await check).status()).toBe(200)
  expect(await page.evaluate(() => document.body.scrollWidth <= innerWidth)).toBe(true)
  expect(external).toEqual([])
  await page.screenshot({ path: info.outputPath('home.png'), fullPage: true })
})
