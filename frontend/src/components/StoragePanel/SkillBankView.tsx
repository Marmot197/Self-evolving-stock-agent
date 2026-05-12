import { useEffect, useState } from 'react'
import { getSkills, type Skill } from '../../services/api'

export default function SkillBankView() {
  const [skills, setSkills] = useState<Skill[]>([])
  const [loading, setLoading] = useState(true)
  const [expanded, setExpanded] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    getSkills()
      .then((r) => setSkills(r.skills))
      .catch(console.error)
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  if (loading) return <p className="text-gray-500 text-sm p-2">로딩 중...</p>
  if (skills.length === 0) return <p className="text-gray-500 text-sm p-2">저장된 Skill이 없습니다.</p>

  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <span className="text-xs text-gray-400">총 {skills.length}개</span>
        <button onClick={load} className="text-xs text-blue-400 hover:underline">새로고침</button>
      </div>
      {skills.map((s) => (
        <div key={s.id} className="bg-gray-800 rounded-lg p-2 text-xs">
          <div
            className="flex items-center gap-2 cursor-pointer"
            onClick={() => setExpanded(expanded === s.id ? null : s.id)}
          >
            <span className={`w-2 h-2 rounded-full flex-shrink-0 ${
              s.priority_boost > 0 ? 'bg-orange-400' : 'bg-green-500'
            }`} />
            <span className="font-semibold text-white flex-1">{s.name}</span>
            <span className="text-gray-400">{(s.accuracy * 100).toFixed(0)}%</span>
            <span className="text-gray-500">×{s.usage_count}</span>
            {s.priority_boost > 0 && (
              <span className="text-orange-400">⚡{s.boost_remaining}</span>
            )}
          </div>
          {expanded === s.id && (
            <div className="mt-2 pl-4 space-y-1 border-l border-gray-700">
              <p className="text-gray-300">{s.purpose}</p>
              {s.when_to_use && (
                <p><span className="text-gray-500">사용 시점:</span> {s.when_to_use}</p>
              )}
              {s.how_to_apply && (
                <p><span className="text-gray-500">적용 방법:</span> {s.how_to_apply}</p>
              )}
              {s.constraints && (
                <p><span className="text-gray-500">제약:</span> {s.constraints}</p>
              )}
              <p className="text-gray-600">
                생성: {s.created_by} | {new Date(s.created_at).toLocaleDateString('ko-KR')}
              </p>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
