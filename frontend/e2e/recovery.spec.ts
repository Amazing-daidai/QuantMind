import { execFileSync } from 'node:child_process'
import { expect, test } from '@playwright/test'

function compose(...args: string[]) {
  return execFileSync('docker', ['compose', ...args], { cwd: '..', encoding: 'utf8' })
}

test('B00-F01', async ({ page, request }, info) => {
  test.setTimeout(90000)
  const normal = page.getByRole('heading', { name: '系统运行正常' })
  const failure = page.getByRole('heading', { name: '数据库不可用' })
  const running = () => compose('ps', '--status', 'running', '--services').trim().split(/\s+/).sort()
  const check = async (code: number) => {
    const response = await request.get('/ready')
    expect(response.status()).toBe(code)
    const body = await response.json()
    expect(body).toEqual(code === 200
      ? { status: 'ready', database: 'connected' }
      : { status: 'not_ready', database: 'unavailable' })
    console.log(code, body)
  }
  await page.goto('/')
  await expect(normal).toBeVisible()
  await check(200)
  expect(running()).toEqual(['app', 'postgres', 'worker'])
  try {
    compose('stop', 'postgres')
    console.log(compose('ps'))
    expect(running()).toEqual(['app', 'worker'])
    await check(503)
    const health = await request.get('/health')
    expect(health.status()).toBe(200)
    expect(await health.json()).toEqual({ status: 'ok' })
    await expect(failure).toBeVisible()
    await expect(normal).toHaveCount(0)
    await page.reload()
    await expect(failure).toBeVisible()
    await expect(normal).toHaveCount(0)
    await page.screenshot({ path: info.outputPath('outage.png'), fullPage: true })
    const logs = compose('logs', '--tail', '100', 'app', 'worker')
    const output = logs + await page.locator('body').innerText()
    expect(/local-development-only|postgresql:\/\/|password=|api[_-]?key=/i.test(output)).toBe(false)
  } finally {
    compose('start', 'postgres')
  }
  console.log(compose('ps'))
  await expect(normal).toBeVisible({ timeout: 30000 })
  await expect(failure).toHaveCount(0)
  await check(200)
  expect(running()).toEqual(['app', 'postgres', 'worker'])
})
