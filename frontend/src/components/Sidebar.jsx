import { useSelector, useDispatch } from 'react-redux'
import { setActiveHcp } from '../store/hcpSlice.js'
import { patchForm } from '../store/interactionSlice.js'
import {
  UserRound, MapPin, Stethoscope, Clock, ChevronRight,
  BarChart3, FileText, CalendarCheck,
} from 'lucide-react'

const SPECIALTIES_COLOR = {
  Cardiologist:     'text-red-400 bg-red-400/10',
  Oncologist:       'text-purple-400 bg-purple-400/10',
  Neurologist:      'text-blue-400 bg-blue-400/10',
  Endocrinologist:  'text-amber-400 bg-amber-400/10',
  Pulmonologist:    'text-cyan-400 bg-cyan-400/10',
  default:          'text-slate-400 bg-slate-400/10',
}

function specialtyClass(s) {
  return SPECIALTIES_COLOR[s] || SPECIALTIES_COLOR.default
}

export default function Sidebar() {
  const dispatch    = useDispatch()
  const recentHcps  = useSelector(s => s.hcp.recentHcps)
  const activeHcp   = useSelector(s => s.hcp.activeHcp)
  const interactions = useSelector(s => s.interaction.savedInteractions)

  const selectHcp = (hcp) => {
    dispatch(setActiveHcp(hcp))
    dispatch(patchForm({ hcp_id: hcp.id, hcp_name: hcp.name, specialty: hcp.specialty, location: hcp.location }))
  }

  return (
    <aside className="w-56 shrink-0 flex flex-col gap-3 p-3 border-r border-white/[0.06] overflow-y-auto">
      {/* Stats row */}
      <div className="grid grid-cols-1 gap-2">
        <StatCard icon={<FileText size={13} />}  label="Logged Today"   value={interactions.length} color="brand" />
        <StatCard icon={<CalendarCheck size={13}/>} label="Follow-ups"  value={interactions.filter(i => i.follow_up_date).length} color="emerald" />
        <StatCard icon={<BarChart3 size={13}/>}   label="HCPs Visited" value={recentHcps.length}    color="violet" />
      </div>

      {/* Divider */}
      <div className="border-t border-white/[0.06]" />

      {/* Recent HCPs */}
      <div>
        <p className="section-heading mb-2">Recent HCPs</p>
        {recentHcps.length === 0 ? (
          <p className="text-xs text-slate-600 text-center py-6 leading-relaxed">
            Start chatting to<br/>identify doctors
          </p>
        ) : (
          <ul className="space-y-1.5">
            {recentHcps.map(hcp => (
              <li key={hcp.id}>
                <button
                  onClick={() => selectHcp(hcp)}
                  className={`w-full text-left glass-card-hover px-3 py-2.5 group transition-all duration-150
                    ${activeHcp?.id === hcp.id ? 'border-brand-500/40 bg-brand-500/10' : ''}`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 min-w-0">
                      <div className="w-7 h-7 rounded-full bg-gradient-to-br from-brand-400 to-brand-700 flex items-center justify-center shrink-0 text-[10px] font-bold text-white">
                        {hcp.name?.split(' ').map(n => n[0]).join('').slice(0,2)}
                      </div>
                      <div className="min-w-0">
                        <p className="text-xs font-semibold text-white truncate">{hcp.name}</p>
                        <p className={`text-[10px] font-medium px-1.5 py-0.5 rounded-full inline-block mt-0.5 ${specialtyClass(hcp.specialty)}`}>
                          {hcp.specialty}
                        </p>
                      </div>
                    </div>
                    <ChevronRight size={12} className="text-slate-600 group-hover:text-slate-400 shrink-0" />
                  </div>
                  {hcp.location && (
                    <div className="flex items-center gap-1 mt-1.5 text-[10px] text-slate-500">
                      <MapPin size={9} /> {hcp.location}
                    </div>
                  )}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Recent saved interactions */}
      {interactions.length > 0 && (
        <>
          <div className="border-t border-white/[0.06]" />
          <div>
            <p className="section-heading mb-2">Saved Logs</p>
            <ul className="space-y-1.5">
              {interactions.slice(0, 4).map((interaction, i) => (
                <li key={interaction.id || i} className="glass-card px-3 py-2">
                  <p className="text-[11px] font-semibold text-white truncate">{interaction.hcp_name || '—'}</p>
                  <p className="text-[10px] text-slate-500 mt-0.5 truncate">{interaction.summary?.slice(0, 42) || 'No summary'}…</p>
                  {interaction.follow_up_date && (
                    <div className="flex items-center gap-1 mt-1 text-[10px] text-amber-400">
                      <Clock size={9} /> {interaction.follow_up_date}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </>
      )}
    </aside>
  )
}

function StatCard({ icon, label, value, color }) {
  const colorMap = {
    brand:   'from-brand-500/20 to-brand-700/10 text-brand-400',
    emerald: 'from-emerald-500/20 to-emerald-700/10 text-emerald-400',
    violet:  'from-violet-500/20 to-violet-700/10 text-violet-400',
  }
  return (
    <div className={`flex items-center gap-3 rounded-xl bg-gradient-to-r p-3 border border-white/[0.06] ${colorMap[color]}`}>
      <span className="opacity-80">{icon}</span>
      <div className="flex-1 min-w-0">
        <p className="text-[10px] text-slate-500 font-medium">{label}</p>
        <p className="text-lg font-bold leading-none mt-0.5">{value}</p>
      </div>
    </div>
  )
}
