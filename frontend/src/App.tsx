import { useState } from 'react'
import ParameterPanel from './components/ParameterPanel'
import ChatPanel from './components/ChatPanel'
import StoragePanel from './components/StoragePanel'

export default function App() {
  const [sessionId, setSessionId] = useState<string | null>(null)

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 p-4">
      <header className="mb-4">
        <h1 className="text-2xl font-bold text-white">
          📈 Self-Evolving Stock Agent
        </h1>
        <p className="text-gray-400 text-sm">
          자가 진화 주식 분석 AI Agent 대시보드
        </p>
      </header>

      <div className="grid grid-cols-12 gap-4 h-[calc(100vh-100px)]">
        {/* Left: Parameters */}
        <div className="col-span-3">
          <ParameterPanel onSessionStart={setSessionId} />
        </div>

        {/* Center: Chat */}
        <div className="col-span-6">
          <ChatPanel sessionId={sessionId} />
        </div>

        {/* Right: Storage */}
        <div className="col-span-3">
          <StoragePanel />
        </div>
      </div>
    </div>
  )
}
