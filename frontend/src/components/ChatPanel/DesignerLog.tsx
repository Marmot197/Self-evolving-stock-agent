interface Props {
  data: Record<string, unknown>
}

const EVENT_META: Record<string, { icon: string; color: string; label: string }> = {
  designer_started:    { icon: '🧠', color: 'border-orange-500', label: 'Designer 시작' },
  designer_clustering: { icon: '🔵', color: 'border-yellow-500', label: '클러스터링' },
  designer_web_search: { icon: '🌐', color: 'border-cyan-500',   label: '웹 검색' },
  designer_skill_created: { icon: '✨', color: 'border-green-500', label: '스킬 생성' },
  designer_completed:  { icon: '✅', color: 'border-green-400',  label: 'Designer 완료' },
}

export default function DesignerLog({ data }: Props) {
  const evType = data.event_type as string
  const meta = EVENT_META[evType] ?? { icon: '📋', color: 'border-gray-500', label: evType }

  return (
    <div className={`bg-gray-800/70 rounded-lg p-2 text-xs border-l-2 ${meta.color}`}>
      <span className="font-bold text-orange-300">
        {meta.icon} {meta.label}
      </span>

      {evType === 'designer_clustering' && (
        <div className="mt-1 text-gray-400">
          {data.num_clusters != null && <span>클러스터 수: {data.num_clusters as number}</span>}
          {data.selected_cluster != null && (
            <span className="ml-2">선택 클러스터: #{data.selected_cluster as number}</span>
          )}
          {data.cluster_size != null && (
            <span className="ml-2">크기: {data.cluster_size as number}개</span>
          )}
        </div>
      )}

      {evType === 'designer_web_search' && (
        <div className="mt-1 text-gray-400">
          {data.query && <p className="italic">"{data.query as string}"</p>}
          {data.results_count != null && (
            <span>{data.results_count as number}개 결과 수집</span>
          )}
        </div>
      )}

      {evType === 'designer_skill_created' && (
        <div className="mt-1">
          <p className="text-green-300 font-semibold">{data.skill_name as string}</p>
          {data.purpose && <p className="text-gray-400">{data.purpose as string}</p>}
          {data.when_to_use && (
            <p className="text-gray-500 mt-1">
              <span className="text-gray-400">사용 시점:</span> {data.when_to_use as string}
            </p>
          )}
        </div>
      )}

      {evType === 'designer_completed' && (
        <div className="mt-1 text-gray-400">
          {data.skills_created != null && (
            <span>{data.skills_created as number}개 스킬 생성 완료</span>
          )}
          {data.hardcases_processed != null && (
            <span className="ml-2">{data.hardcases_processed as number}개 Hardcase 처리</span>
          )}
        </div>
      )}

      {evType === 'designer_started' && data.hardcase_count != null && (
        <span className="ml-2 text-gray-400">
          Hardcase {data.hardcase_count as number}개 분석 시작
        </span>
      )}
    </div>
  )
}
