import { useState, useEffect, useRef } from 'react'
import { wsClient, type WsEvent } from '../../services/websocket'
import { agentQuery } from '../../services/api'
import DetailToggle from './DetailToggle'
import DesignerLog from './DesignerLog'

type Message =
  | { kind: 'training'; data: Record<string, unknown> }
  | { kind: 'response'; data: Record<string, unknown>; detail?: Record<string, unknown> }
  | { kind: 'designer'; data: Record<string, unknown> }
  | { kind: 'mode_changed'; data: Record<string, unknown> }
  | { kind: 'error'; data: Record<string, unknown> }

interface Props {
  sessionId: string | null
}

export default function ChatPanel({ sessionId }: Props) {
  const [messages, setMessages] = useState<Message[]>([])
  const [query, setQuery] = useState('')
  const [mode, setMode] = useState<'training' | 'test' | 'idle'>('idle')
  const [streamBuffer, setStreamBuffer] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const off = wsClient.on((event: WsEvent) => {
      handleEvent(event)
    })
    return off
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamBuffer])

  const handleEvent = (event: WsEvent) => {
    const { type, data } = event
    if (type === 'training_progress') {
      setMessages((p) => [...p, { kind: 'training', data }])
    } else if (type === 'query_response_chunk') {
      setStreamBuffer((b) => b + (data.chunk as string))
    } else if (type === 'query_response_complete') {
      setStreamBuffer('')
      setMessages((p) => [...p, { kind: 'response', data }])
    } else if (type === 'judge_result') {
      setMessages((p) => {
        const last = p[p.length - 1]
        if (last?.kind === 'response') {
          return [...p.slice(0, -1), { ...last, detail: data }]
        }
        return p
      })
    } else if (['designer_started', 'designer_clustering',
                 'designer_web_search', 'designer_skill_created',
                 'designer_completed'].includes(type)) {
      setMessages((p) => [...p, { kind: 'designer', data: { ...data, event_type: type } }])
    } else if (type === 'mode_changed') {
      setMode('test')
      setMessages((p) => [...p, { kind: 'mode_changed', data }])
    } else if (type === 'error') {
      setMessages((p) => [...p, { kind: 'error', data }])
    }
  }

  const handleSend = async () => {
    if (!query.trim()) return
    const q = query.trim()
    setQuery('')
    try {
      const res = await agentQuery(q, sessionId || undefined)
      // Response will also come via WebSocket stream; REST response as fallback
      if (!sessionId) {
        setMessages((p) => [...p, { kind: 'response', data: res as Record<string, unknown> }])
      }
    } catch (e) {
      setMessages((p) => [...p, { kind: 'error', data: { message: String(e) } }])
    }
  }

  return (
    <div className="flex flex-col h-full bg-gray-900 rounded-xl border border-gray-700">
      {/* Header */}
      <div className="flex items-center gap-2 px-4 py-3 border-b border-gray-700">
        <h2 className="text-lg font-bold text-white flex-1">💬 질의 응답</h2>
        <span className={`text-xs px-2 py-1 rounded-full ${
          mode === 'training' ? 'bg-yellow-600' :
          mode === 'test' ? 'bg-green-700' : 'bg-gray-700'
        }`}>
          {mode === 'training' ? '🔄 학습 중' : mode === 'test' ? '✅ 테스트' : '⏸ 대기'}
        </span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {messages.length === 0 && (
          <p className="text-gray-500 text-sm text-center mt-8">
            학습을 시작하거나 질의를 입력하세요
          </p>
        )}
        {messages.map((msg, i) => (
          <MessageCard key={i} msg={msg} />
        ))}
        {streamBuffer && (
          <div className="bg-gray-800 rounded-lg p-3 text-sm text-gray-300">
            <span className="text-blue-400">⚡ 생성 중...</span>
            <p className="mt-1 whitespace-pre-wrap">{streamBuffer}</p>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="flex gap-2 p-3 border-t border-gray-700">
        <input
          className="flex-1 bg-gray-800 border border-gray-600 rounded-lg px-3 py-2 text-sm text-white"
          placeholder="AAPL 이번 주 전망은? / 삼성전자 분석해줘"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          disabled={mode === 'training'}
        />
        <button
          onClick={handleSend}
          disabled={mode === 'training' || !query.trim()}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-40 rounded-lg text-sm font-bold transition"
        >
          전송
        </button>
      </div>
    </div>
  )
}

function MessageCard({ msg }: { msg: Message }) {
  if (msg.kind === 'training') {
    const d = msg.data
    return (
      <div className="bg-gray-800 rounded-lg p-2 text-xs text-gray-300 border-l-2 border-blue-500">
        <span className="text-blue-400 font-bold">{d.current_date as string}</span>
        {' '}{d.ticker as string}
        {' '}→ <span className={
          d.prediction === 'UP' ? 'text-green-400' :
          d.prediction === 'DOWN' ? 'text-red-400' : 'text-yellow-400'
        }>{d.prediction as string}</span>
        {' '}실제: {d.actual as string}
        {' '}점수: {(d.judge_score as number)?.toFixed(1)}
        {' | '}정확도(10): {((d.accuracy_rolling_10 as number) * 100)?.toFixed(0)}%
        {' | '}{d.percent_complete as number}%
      </div>
    )
  }
  if (msg.kind === 'response') {
    const d = msg.data
    const dir = d.prediction as string
    return (
      <div className="bg-gray-800 rounded-lg p-3 border-l-2 border-green-500">
        <div className="flex items-center gap-2 mb-2">
          <span className="font-bold text-white">{d.ticker as string}</span>
          <span className={`font-bold text-lg ${
            dir === 'UP' ? 'text-green-400' : dir === 'DOWN' ? 'text-red-400' : 'text-yellow-400'
          }`}>
            {dir === 'UP' ? '📈 UP' : dir === 'DOWN' ? '📉 DOWN' : '↔️ SIDEWAYS'}
          </span>
          <span className="text-gray-400 text-sm">
            신뢰도 {((d.confidence as number) * 100)?.toFixed(0)}%
          </span>
        </div>
        <p className="text-sm text-gray-300 mb-2">{d.reasoning as string}</p>
        {msg.detail && <DetailToggle detail={msg.detail} />}
      </div>
    )
  }
  if (msg.kind === 'designer') {
    return <DesignerLog data={msg.data} />
  }
  if (msg.kind === 'mode_changed') {
    const stats = msg.data.final_stats as Record<string, unknown> | undefined
    return (
      <div className="bg-green-900 border border-green-600 rounded-lg p-3 text-center">
        <p className="text-green-300 font-bold text-sm">✅ 학습 완료 → 테스트 모드 전환</p>
        {stats && (
          <p className="text-xs text-green-400 mt-1">
            예측 {stats.total_predictions as number}회 | 정확도 {
              ((stats.final_accuracy as number) * 100).toFixed(1)}% |
            Skill {stats.skill_count as number}개 | Memory {stats.memory_count as number}개
          </p>
        )}
      </div>
    )
  }
  if (msg.kind === 'error') {
    return (
      <div className="bg-red-900/30 border border-red-700 rounded p-2 text-xs text-red-300">
        ⚠️ {msg.data.message as string}
      </div>
    )
  }
  return null
}
