import { useState, useEffect } from 'react'
import { getParams, updateParams, startTraining, type AgentParams } from '../../services/api'
import { wsClient } from '../../services/websocket'

interface Props {
  onSessionStart: (sessionId: string) => void
}

export default function ParameterPanel({ onSessionStart }: Props) {
  const [tickers, setTickers] = useState('AAPL,TSLA,005930')
  const [params, setParams] = useState<AgentParams>({
    top_k_skills: 3, top_k_memories: 5, hardcase_threshold: 10,
    ppo_learning_rate: 0.0003, designer_priority_decay_steps: 3,
    judge_failure_threshold: 0.5, training_days: 30,
  })
  const [loading, setLoading] = useState(false)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    getParams().then(setParams).catch(console.error)
  }, [])

  const handleStart = async () => {
    setLoading(true)
    try {
      const tickerList = tickers.split(',').map((t) => t.trim()).filter(Boolean)
      await updateParams(params)
      const res = await startTraining({
        tickers: tickerList,
        training_days: params.training_days,
        params: { top_k_skills: params.top_k_skills, hardcase_threshold: params.hardcase_threshold },
      })
      wsClient.connect(res.session_id)
      onSessionStart(res.session_id)
    } catch (e) {
      console.error(e)
      alert('학습 시작 실패: ' + String(e))
    } finally {
      setLoading(false)
    }
  }

  const handleSaveParams = async () => {
    await updateParams(params)
    setSaved(true)
    setTimeout(() => setSaved(false), 2000)
  }

  const p = (key: keyof AgentParams) => ({
    value: params[key],
    onChange: (e: React.ChangeEvent<HTMLInputElement>) =>
      setParams((prev) => ({ ...prev, [key]: Number(e.target.value) })),
  })

  return (
    <div className="flex flex-col gap-4 p-4 bg-gray-900 rounded-xl border border-gray-700 h-full">
      <h2 className="text-lg font-bold text-white">⚙️ 파라미터 설정</h2>

      {/* Tickers */}
      <div>
        <label className="text-xs text-gray-400 mb-1 block">학습 종목 (쉼표 구분)</label>
        <input
          className="w-full bg-gray-800 border border-gray-600 rounded px-3 py-2 text-sm text-white"
          value={tickers}
          onChange={(e) => setTickers(e.target.value)}
          placeholder="AAPL, TSLA, 005930"
        />
      </div>

      {/* Training days */}
      <div>
        <label className="text-xs text-gray-400 mb-1 block">
          학습 기간 (일): <span className="text-blue-400 font-bold">{params.training_days}일</span>
        </label>
        <input type="range" min={7} max={3650} step={1} className="w-full accent-blue-500"
          {...p('training_days')} />
        <div className="flex justify-between text-xs text-gray-500 mt-1">
          <span>7일</span><span>1년(365)</span><span>10년(3650)</span>
        </div>
      </div>

      {/* Agent params */}
      <div className="grid grid-cols-2 gap-2">
        {([
          ['top_k_skills', 'Skill 선택 수 (k)', 1, 10],
          ['top_k_memories', 'Memory 검색 수', 1, 20],
          ['hardcase_threshold', 'Designer 트리거', 5, 100],
          ['designer_priority_decay_steps', 'Boost 감쇠 횟수', 1, 20],
        ] as const).map(([key, label, min, max]) => (
          <div key={key}>
            <label className="text-xs text-gray-400 block">{label}: {params[key]}</label>
            <input type="range" min={min} max={max} className="w-full accent-purple-500"
              {...p(key)} />
          </div>
        ))}
        <div>
          <label className="text-xs text-gray-400 block">
            Judge 실패 임계값: {params.judge_failure_threshold}
          </label>
          <input type="range" min={0.1} max={0.9} step={0.1} className="w-full accent-red-500"
            {...p('judge_failure_threshold')} />
        </div>
        <div>
          <label className="text-xs text-gray-400 block">
            PPO 학습률: {params.ppo_learning_rate}
          </label>
          <input type="range" min={0.00001} max={0.01} step={0.00001}
            className="w-full accent-green-500" {...p('ppo_learning_rate')} />
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-2 mt-auto">
        <button
          onClick={handleSaveParams}
          className="flex-1 py-2 rounded bg-gray-700 hover:bg-gray-600 text-sm transition"
        >
          {saved ? '✅ 저장됨' : '파라미터 저장'}
        </button>
        <button
          onClick={handleStart}
          disabled={loading}
          className="flex-1 py-2 rounded bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-sm font-bold transition"
        >
          {loading ? '⏳ 시작 중...' : '🚀 학습 시작'}
        </button>
      </div>
    </div>
  )
}
