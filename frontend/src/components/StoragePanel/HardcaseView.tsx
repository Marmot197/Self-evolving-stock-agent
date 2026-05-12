import { useEffect, useState } from 'react'
import { getHardcases, type Hardcase } from '../../services/api'

export default function HardcaseView() {
  const [cases, setCases] = useState<Hardcase[]>([])
  const [loading, setLoading] = useState(true)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [showProcessed, setShowProcessed] = useState(false)

  const load = () => {
    setLoading(true)
    getHardcases(showProcessed ? undefined : false)
      .then((r) => setCases(r.hardcases))
      .catch(console.error)
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [showProcessed])

  const unprocessed = cases.filter((c) => !c.is_processed).length

  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <div className="flex gap-2 items-center">
          <span className="text-xs text-gray-400">총 {cases.length}개</span>
          {unprocessed > 0 && (
            <span className="text-xs bg-red-800 text-red-300 px-1.5 py-0.5 rounded-full">
              미처리 {unprocessed}
            </span>
          )}
        </div>
        <div className="flex gap-2">
          <label className="text-xs text-gray-400 flex items-center gap-1 cursor-pointer">
            <input
              type="checkbox"
              checked={showProcessed}
              onChange={(e) => setShowProcessed(e.target.checked)}
              className="accent-blue-500"
            />
            처리됨 포함
          </label>
          <button onClick={load} className="text-xs text-blue-400 hover:underline">새로고침</button>
        </div>
      </div>

      {loading && <p className="text-gray-500 text-sm p-2">로딩 중...</p>}
      {!loading && cases.length === 0 && (
        <p className="text-gray-500 text-sm p-2">저장된 Hardcase가 없습니다.</p>
      )}

      {cases.map((c) => (
        <div
          key={c.id}
          className={`rounded-lg p-2 text-xs border-l-2 ${
            c.is_processed ? 'bg-gray-800/50 border-gray-600' : 'bg-gray-800 border-red-600'
          }`}
        >
          <div
            className="flex items-center gap-2 cursor-pointer"
            onClick={() => setExpanded(expanded === c.id ? null : c.id)}
          >
            <span className={`font-semibold ${c.is_processed ? 'text-gray-500' : 'text-red-300'}`}>
              {c.is_processed ? '✓' : '⚠'}
            </span>
            <span className="flex-1 text-gray-300 truncate">{c.query}</span>
            <span className="text-red-400">{c.judge_score.toFixed(2)}</span>
            <span className="text-gray-500">{c.failure_type}</span>
          </div>
          {expanded === c.id && (
            <div className="mt-2 pl-4 border-l border-gray-700 space-y-1">
              <p className="text-gray-300 font-semibold">쿼리: {c.query}</p>
              <p className="text-gray-400">{c.judge_explanation}</p>
              <p className="text-gray-600">
                {new Date(c.created_at).toLocaleString('ko-KR')}
                {c.is_processed && ' · 처리됨'}
              </p>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
