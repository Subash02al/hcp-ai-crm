import { useSelector } from 'react-redux'
import { Brain, Activity } from 'lucide-react'

export default function Header() {
  const activeHcp = useSelector(s => s.hcp.activeHcp)
  const msgCount  = useSelector(s => s.chat.messages.length)

  return (
    <header className="flex items-center justify-between px-5 py-3 border-b border-white/[0.06] bg-white/[0.02] backdrop-blur-sm shrink-0">
      {/* Brand */}
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center shadow-[0_0_16px_rgba(59,110,240,0.45)]">
          <Brain size={16} className="text-white" />
        </div>
        <div>
          <h1 className="text-sm font-bold text-white leading-none tracking-tight">HCP AI CRM</h1>
          <p className="text-[10px] text-slate-500 mt-0.5 leading-none">Pharma Field Intelligence</p>
        </div>
      </div>

      {/* Active context */}
      <div className="flex items-center gap-4">
        {activeHcp && (
          <div className="flex items-center gap-2 glass-card px-3 py-1.5 text-xs">
            <div className="dot-live" />
            <span className="text-slate-300 font-medium">{activeHcp.name}</span>
            <span className="text-slate-500">·</span>
            <span className="text-slate-400">{activeHcp.specialty}</span>
          </div>
        )}
        <div className="flex items-center gap-1.5 text-xs text-slate-500">
          <Activity size={12} />
          <span>{msgCount - 1} interactions</span>
        </div>
        <div className="flex items-center gap-1.5 text-[11px] font-semibold">
          <span className="w-2 h-2 rounded-full bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.6)]" />
          <span className="text-emerald-400">Agent Online</span>
        </div>
      </div>
    </header>
  )
}
