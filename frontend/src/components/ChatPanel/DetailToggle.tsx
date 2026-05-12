import { useState } from 'react'

interface Props {
  detail: Record<string, unknown>
}

export default function DetailToggle({ detail }: Props) {
  const [open, setOpen] = useState(false)

  return (
    <div className="mt-2">
      <button
        onClick={() => setOpen((v) => !v)}
        className="text-xs text-gray-400 hover:text-gray-200 underline transition"
      >
        {open ? '▲ 자세히 접기' : '▼ 자세히 보기'}
      </button>
      {open && (
        <div className="mt-2 space-y-2 text-xs">
          {/* Judge result */}
          {detail.judge_score != null && (
            <div className="bg-gray-700 rounded p-2">
              <p className="text-yellow-400 font-bold mb-1">
                ⚖️ Judge 평가: {(detail.judge_score as number).toFixed(2)}
                {detail.failure_type ? ` (${detail.failure_type as string})` : ''}
              </p>
              {detail.judge_explanation && (
                <p className="text-gray-300 whitespace-pre-wrap">{detail.judge_explanation as string}</p>
              )}
            </div>
          )}

          {/* Used skills */}
          {Array.isArray(detail.skills_used) && detail.skills_used.length > 0 && (
            <div className="bg-gray-700 rounded p-2">
              <p className="text-purple-400 font-bold mb-1">🔧 사용된 Skills</p>
              {(detail.skills_used as Record<string, unknown>[]).map((s, i) => (
                <div key={i} className="mb-1 pl-2 border-l border-purple-700">
                  <span className="text-purple-300 font-semibold">{s.name as string}</span>
                  {s.accuracy != null && (
                    <span className="text-gray-400 ml-2">
                      정확도 {((s.accuracy as number) * 100).toFixed(0)}%
                    </span>
                  )}
                  {s.purpose && <p className="text-gray-400">{s.purpose as string}</p>}
                </div>
              ))}
            </div>
          )}

          {/* Used memories */}
          {Array.isArray(detail.memories_used) && detail.memories_used.length > 0 && (
            <div className="bg-gray-700 rounded p-2">
              <p className="text-blue-400 font-bold mb-1">💾 사용된 Memories</p>
              {(detail.memories_used as Record<string, unknown>[]).map((m, i) => (
                <div key={i} className="mb-1 pl-2 border-l border-blue-700">
                  <p className="text-gray-300">{m.content as string}</p>
                  {m.context_date && (
                    <span className="text-gray-500">{m.context_date as string}</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
