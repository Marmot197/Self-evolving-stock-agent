import { useState } from 'react'
import SkillBankView from './SkillBankView'
import HardcaseView from './HardcaseView'

type Tab = 'skills' | 'hardcases'

export default function StoragePanel() {
  const [tab, setTab] = useState<Tab>('skills')

  return (
    <div className="flex flex-col h-full bg-gray-900 rounded-xl border border-gray-700">
      {/* Header */}
      <div className="px-4 py-3 border-b border-gray-700">
        <h2 className="text-lg font-bold text-white mb-2">🗄️ 저장소</h2>
        <div className="flex gap-1">
          {(['skills', 'hardcases'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`flex-1 py-1 rounded text-xs font-semibold transition ${
                tab === t
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
              }`}
            >
              {t === 'skills' ? '🔧 Skill Bank' : '⚠️ Hardcase'}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-3">
        {tab === 'skills' ? <SkillBankView /> : <HardcaseView />}
      </div>
    </div>
  )
}
