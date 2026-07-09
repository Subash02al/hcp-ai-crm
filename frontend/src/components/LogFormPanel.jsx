import { useSelector, useDispatch } from 'react-redux'
import { updateField, resetForm } from '../store/interactionSlice.js'
import { clearChat } from '../store/chatSlice.js'

export default function LogFormPanel() {
  const dispatch = useDispatch()
  const form = useSelector(s => s.interaction.form)

  const set = (field) => (value) => dispatch(updateField({ field, value }))

  return (
    <div className="flex flex-col h-full bg-white border border-gray-200 rounded-md shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200 shrink-0 flex justify-between items-center">
        <h2 className="text-lg font-bold text-gray-800">Interaction Details</h2>
        <button 
          onClick={() => {
            dispatch(resetForm())
            dispatch(clearChat())
          }}
          className="text-sm text-red-600 hover:text-red-800 flex items-center gap-1 font-medium"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" fill="currentColor" viewBox="0 0 16 16">
            <path fillRule="evenodd" d="M8 3a5 5 0 1 1-4.546 2.914.5.5 0 0 0-.908-.417A6 6 0 1 0 8 2v1z"/>
            <path d="M8 4.466V.534a.25.25 0 0 0-.41-.192L5.23 2.308a.25.25 0 0 0 0 .384l2.36 1.966A.25.25 0 0 0 8 4.466z"/>
          </svg>
          Reset Form
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6">
        {/* Row 1: HCP Name & Interaction Type */}
        <div className="grid grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">HCP Name</label>
            <input
              type="text"
              placeholder="Search or select HCP..."
              value={form.hcp_name || ''}
              onChange={e => set('hcp_name')(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Interaction Type</label>
            <select
              value={form.interaction_type || 'Meeting'}
              onChange={e => set('interaction_type')(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            >
              <option value="Meeting">Meeting</option>
              <option value="Call">Call</option>
              <option value="Email">Email</option>
            </select>
          </div>
        </div>

        {/* Row 2: Date & Time */}
        <div className="grid grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Date</label>
            <input
              type="date"
              value={form.date || ''}
              onChange={e => set('date')(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Time</label>
            <input
              type="time"
              value={form.time || ''}
              onChange={e => set('time')(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </div>
        </div>

        {/* Attendees */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-1">Attendees</label>
          <input
            type="text"
            placeholder="Enter names or search..."
            value={form.attendees || ''}
            onChange={e => set('attendees')(e.target.value)}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
        </div>

        {/* Topics Discussed */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-1">Topics Discussed</label>
          <div className="relative">
            <textarea
              placeholder="Enter key discussion points..."
              value={form.topics_discussed || form.summary || ''}
              onChange={e => {
                set('topics_discussed')(e.target.value)
                set('summary')(e.target.value)
              }}
              rows={3}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 resize-none"
            />
            <button className="absolute bottom-2 right-2 text-gray-400 hover:text-gray-600">
              {/* Mic Icon */}
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16">
                <path d="M5 3a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0V3z"/>
                <path d="M3.5 6.5A.5.5 0 0 1 4 7v1a4 4 0 0 0 8 0V7a.5.5 0 0 1 1 0v1a5 5 0 0 1-4.5 4.975V15h3a.5.5 0 0 1 0 1h-7a.5.5 0 0 1 0-1h3v-2.025A5 5 0 0 1 3 8V7a.5.5 0 0 1 .5-.5z"/>
              </svg>
            </button>
          </div>
          <button className="mt-2 text-sm text-gray-600 bg-gray-100 hover:bg-gray-200 px-3 py-1.5 rounded-md flex items-center gap-2 border border-gray-300">
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" fill="currentColor" viewBox="0 0 16 16">
              <path fillRule="evenodd" d="M8 2a.5.5 0 0 1 .5.5v5h5a.5.5 0 0 1 0 1h-5v5a.5.5 0 0 1-1 0v-5h-5a.5.5 0 0 1 0-1h5v-5A.5.5 0 0 1 8 2Z"/>
            </svg>
            Summarize from Voice Note (Requires Consent)
          </button>
        </div>

        {/* Materials & Samples */}
        <div>
          <h3 className="text-sm font-semibold text-gray-700 mb-2">Materials Shared / Samples Distributed</h3>
          <div className="space-y-3">
            <div className="border border-gray-300 rounded-md p-3">
              <div className="flex justify-between items-center mb-1">
                <span className="text-sm font-medium text-gray-700">Materials Shared</span>
                <button className="text-sm text-gray-600 flex items-center gap-1 border border-gray-300 rounded px-2 py-1 hover:bg-gray-50">
                  <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" fill="currentColor" viewBox="0 0 16 16">
                    <path d="M11.742 10.344a6.5 6.5 0 1 0-1.397 1.398h-.001c.03.04.062.078.098.115l3.85 3.85a1 1 0 0 0 1.415-1.414l-3.85-3.85a1.007 1.007 0 0 0-.115-.1zM12 6.5a5.5 5.5 0 1 1-11 0 5.5 5.5 0 0 1 11 0z"/>
                  </svg>
                  Search/Add
                </button>
              </div>
              {form.materials_shared && form.materials_shared.length > 0 ? (
                <ul className="list-disc pl-5 text-sm text-gray-800">
                  {form.materials_shared.map((m, i) => <li key={i}>{m}</li>)}
                </ul>
              ) : (
                <p className="text-xs text-gray-400 italic">No materials added.</p>
              )}
            </div>
            
            <div className="border border-gray-300 rounded-md p-3">
              <div className="flex justify-between items-center mb-1">
                <span className="text-sm font-medium text-gray-700">Samples Distributed</span>
                <button className="text-sm text-gray-600 flex items-center gap-1 border border-gray-300 rounded px-2 py-1 hover:bg-gray-50">
                  <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" fill="currentColor" viewBox="0 0 16 16">
                    <path fillRule="evenodd" d="M8 2a.5.5 0 0 1 .5.5v5h5a.5.5 0 0 1 0 1h-5v5a.5.5 0 0 1-1 0v-5h-5a.5.5 0 0 1 0-1h5v-5A.5.5 0 0 1 8 2Z"/>
                  </svg>
                  Add Sample
                </button>
              </div>
              {form.samples_distributed && form.samples_distributed.length > 0 ? (
                <ul className="list-disc pl-5 text-sm text-gray-800">
                  {form.samples_distributed.map((s, i) => <li key={i}>{s}</li>)}
                </ul>
              ) : (
                <p className="text-xs text-gray-400 italic">No samples added.</p>
              )}
            </div>
          </div>
        </div>

        {/* Sentiment */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-2">Observed/Inferred HCP Sentiment</label>
          <div className="flex items-center gap-6">
            <label className="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
              <input type="radio" name="sentiment" value="Positive" checked={form.sentiment === 'Positive'} onChange={e => set('sentiment')(e.target.value)} className="w-4 h-4 text-blue-600 focus:ring-blue-500" />
              Positive
            </label>
            <label className="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
              <input type="radio" name="sentiment" value="Neutral" checked={form.sentiment === 'Neutral' || !form.sentiment} onChange={e => set('sentiment')(e.target.value)} className="w-4 h-4 text-blue-600 focus:ring-blue-500" />
              Neutral
            </label>
            <label className="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
              <input type="radio" name="sentiment" value="Negative" checked={form.sentiment === 'Negative'} onChange={e => set('sentiment')(e.target.value)} className="w-4 h-4 text-blue-600 focus:ring-blue-500" />
              Negative
            </label>
          </div>
        </div>

        {/* Outcomes */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-1">Outcomes</label>
          <textarea
            placeholder="Key outcomes or agreements..."
            value={form.outcomes || ''}
            onChange={e => set('outcomes')(e.target.value)}
            rows={2}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 resize-none"
          />
        </div>

        {/* Follow-up Date & Time */}
        <div className="grid grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Follow-up Date</label>
            <input
              type="date"
              value={form.follow_up_date || ''}
              onChange={e => set('follow_up_date')(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Follow-up Time</label>
            <input
              type="time"
              value={form.follow_up_time || ''}
              onChange={e => set('follow_up_time')(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </div>
        </div>

        {/* Follow-up Actions */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-1">Follow-up Actions</label>
          <textarea
            placeholder="Enter next steps or tasks..."
            value={form.follow_up_actions || form.follow_up_notes || ''}
            onChange={e => {
              set('follow_up_actions')(e.target.value)
              set('follow_up_notes')(e.target.value)
            }}
            rows={2}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 resize-none"
          />
        </div>

        {/* AI Suggested Follow-ups */}
        <div>
          <h3 className="text-sm font-semibold text-gray-700 mb-2">AI Suggested Follow-ups:</h3>
          {form.ai_suggested_followups && form.ai_suggested_followups.length > 0 ? (
            <p className="text-xs text-blue-600 italic">
              (Click the suggestion buttons above your chat input to use them!)
            </p>
          ) : (
            <p className="text-xs text-gray-400 italic">Suggestions will appear here after interaction is logged or analyzed.</p>
          )}
        </div>
      </div>
    </div>
  )
}

