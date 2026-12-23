import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, expect, test, vi } from 'vitest'
import { probe, Status } from '../src/App'

afterEach(() => vi.unstubAllGlobals())

test('only a successful database check shows ready', async () => {
  const body = { status: 'ready', database: 'connected' }
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(Response.json(body))
    .mockResolvedValueOnce(Response.json(body, { status: 500 }))
    .mockResolvedValueOnce(Response.json({})))
  const { signal } = new AbortController()
  expect(await probe(signal)).toBe('ready')
  expect(await probe(signal)).toBe('offline')
  expect(await probe(signal)).toBe('offline')
})

test('database outage keeps app online and clears overall success', async () => {
  vi.stubGlobal('fetch', async () => Response.json({ database: 'unavailable' }, { status: 503 }))
  const state = await probe(new AbortController().signal)
  const html = renderToStaticMarkup(<Status state={state} />)
  expect(html).toContain('数据库不可用')
  expect(html).toContain('运行正常')
  expect(html).not.toContain('系统运行正常')
})

test('a network error leaves database status unknown', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('private')))
  const state = await probe(new AbortController().signal)
  const html = renderToStaticMarkup(<Status state={state} />)
  expect(html).toContain('服务连接异常')
  expect(html).toContain('未知')
  expect(html).not.toContain('private')
})
