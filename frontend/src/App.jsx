import { useSelector } from 'react-redux'
import ChatPanel from './components/ChatPanel.jsx'
import LogFormPanel from './components/LogFormPanel.jsx'

export default function App() {
  return (
    <div className="flex flex-col h-screen overflow-hidden bg-[#f4f6f8] font-inter">
      {/* Top Header */}
      <header className="px-6 py-4 bg-white border-b border-gray-200 shadow-sm shrink-0">
        <h1 className="text-xl font-bold text-gray-800">Log HCP Interaction</h1>
      </header>

      <div className="flex flex-1 overflow-hidden">
        {/* Main workspace */}
        <main className="flex flex-1 overflow-hidden gap-6 p-6">
          {/* Log form panel – Left Side */}
          <section className="flex flex-col w-[65%] min-w-0">
            <LogFormPanel />
          </section>

          {/* Chat panel – Right Side */}
          <section className="flex flex-col w-[35%] min-w-0">
            <ChatPanel />
          </section>
        </main>
      </div>
    </div>
  )
}

