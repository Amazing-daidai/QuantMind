import { useCallback, useEffect, useRef, useState } from 'react'
import { Button } from 'antd'
import {
  Activity, Check, CircleAlert, Database, LoaderCircle, Monitor, RefreshCw, Server,
} from 'lucide-react'

type State = 'checking' | 'ready' | 'database' | 'offline'

export async function probe(signal: AbortSignal): Promise<State> {
  try {
    const response = await fetch('/ready', { cache: 'no-store', signal })
    const body = await response.json()
    if (response.status === 200 && body.status === 'ready' && body.database === 'connected') {
      return 'ready'
    }
    if (response.status === 503 && body.database === 'unavailable') return 'database'
  } catch {
    // Never display a raw response or retain the previous success on failure.
  }
  return 'offline'
}

const copy = {
  checking: ['正在检查', '正在获取应用和数据库状态', '检查中', '检查中'],
  ready: ['系统运行正常', '应用服务可用，数据库连接正常', '运行正常', '已连接'],
  database: ['数据库不可用', '应用仍在运行，正在等待数据库恢复', '运行正常', '连接异常'],
  offline: ['服务连接异常', '无法获取服务状态，请检查应用是否运行', '无法连接', '未知'],
}

function Contours() {
  return <svg className="contours" viewBox="0 0 540 220" aria-hidden="true">
    {Array.from({ length: 39 }, (_, i) => (
      <path key={i} d={`M-10 ${163 + i * 2} C130 ${178 - i * 4},185 ${-50 + i * 6},
        306 ${67 + i * 2.6} S470 ${157 - i * 5},570 ${10 + i * 4}`} />
    ))}
  </svg>
}

export function Status({ state }: { state: State }) {
  const [heading, description, service, database] = copy[state]
  const Mark = state === 'ready' ? Check : state === 'checking' ? LoaderCircle : CircleAlert
  const rows = [
    { title: '应用服务', name: 'FastAPI', Icon: Server, label: service, ok: state === 'ready' || state === 'database' },
    { title: '数据库', name: 'PostgreSQL', Icon: Database, label: database, ok: state === 'ready' },
  ]
  return <div aria-live="polite" className={state}>
    <section className="summary">
      <Contours />
      <span className="mark"><Mark size={32} strokeWidth={2.5} /></span>
      <div><h2>{heading}</h2><p>{description}</p></div>
    </section>
    <section className="details">
      <h2><Activity size={18} />服务详情</h2>
      {rows.map(({ title, name, Icon, label, ok }) =>
        <div className="row" key={name}>
          <span className="icon"><Icon size={22} strokeWidth={1.7} /></span>
          <div><h3>{title}</h3><p>{name}</p></div>
          <span className={`badge ${ok ? 'ok' : label === '未知' ? 'unknown' : ''}`}>{label}</span>
        </div>
      )}
    </section>
  </div>
}

export function App() {
  const [state, setState] = useState<State>('checking')
  const [time, setTime] = useState('—')
  const [busy, setBusy] = useState(false)
  const current = useRef<AbortController | null>(null)

  const refresh = useCallback(async () => {
    if (current.current) return
    const controller = new AbortController()
    current.current = controller
    setBusy(true)
    const timeout = setTimeout(() => controller.abort(), 4500)
    const result = await probe(controller.signal)
    clearTimeout(timeout)
    if (current.current !== controller) return
    current.current = null
    setState(result)
    setTime(new Date().toLocaleTimeString('zh-CN', { hour12: false }))
    setBusy(false)
  }, [])

  useEffect(() => {
    refresh()
    const interval = setInterval(refresh, 5000)
    return () => {
      clearInterval(interval)
      current.current?.abort()
      current.current = null
    }
  }, [refresh])

  return <>
    <header><div className="wrap">
      <span className="logo" aria-hidden="true" />QuantMind
      <span className="local"><Monitor size={16} />本机环境</span>
    </div></header>
    <main className="wrap">
      <div className="toolbar">
        <h1>系统状态</h1>
        <Button size="large" onClick={refresh} disabled={busy} icon={<RefreshCw size={16} />}>刷新</Button>
      </div>
      <Status state={state} />
      <footer><span>上次检查 <time>{time}</time></span><span>每 5 秒自动刷新</span></footer>
    </main>
  </>
}
