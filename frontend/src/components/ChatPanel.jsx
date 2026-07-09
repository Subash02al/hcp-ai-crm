import { useRef, useEffect, useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import { addMessage, setTyping } from '../store/chatSlice.js'
import { patchForm } from '../store/interactionSlice.js'
import { sendChatMessage } from '../api/apiClient.js'

export default function ChatPanel() {
  const dispatch = useDispatch()
  const messages = useSelector(s => s.chat.messages)
  const isTyping = useSelector(s => s.chat.isTyping)
  const sessionId = useSelector(s => s.chat.sessionId)
  const form = useSelector(s => s.interaction.form)

  const [input, setInput] = useState('')
  const bottomRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isTyping])

  const handleSend = async () => {
    const text = input.trim()
    if (!text || isTyping) return

    dispatch(addMessage({ role: 'user', content: text }))
    setInput('')
    dispatch(setTyping(true))

    try {
      const response = await sendChatMessage({
        message: text,
        session_id: sessionId,
        current_state: form,
      })

      if (response.state_patch) {
        const patch = response.state_patch
        // Map backend state back to simple form
        const mappedPatch = {}
        if (patch.interaction_fields) {
          if (patch.interaction_fields.summary) mappedPatch.topics_discussed = patch.interaction_fields.summary
          if (patch.interaction_fields.follow_up_notes) mappedPatch.follow_up_notes = patch.interaction_fields.follow_up_notes
          if (patch.interaction_fields.sentiment) mappedPatch.sentiment = patch.interaction_fields.sentiment
        }
        if (patch.hcp) {
          mappedPatch.hcp_name = patch.hcp.name
        }
        dispatch(patchForm({ ...patch.interaction_fields, ...mappedPatch }))
      }

      dispatch(addMessage({ role: 'ai', content: response.message }))
    } catch (err) {
      dispatch(addMessage({
        role: 'ai',
        content: `Connection error. Could not reach the backend agent.`,
        isError: true,
      }))
    } finally {
      dispatch(setTyping(false))
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="flex flex-col h-full bg-white border border-gray-200 rounded-md shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200 shrink-0">
        <h2 className="text-lg font-bold text-gray-800 flex items-center gap-2">
          <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" fill="currentColor" className="text-blue-500" viewBox="0 0 16 16">
            <path d="M6 12.5a.5.5 0 0 1 .5-.5h3a.5.5 0 0 1 0 1h-3a.5.5 0 0 1-.5-.5ZM3 8.062C3 6.76 4.235 5.765 5.53 5.882a5.002 5.002 0 0 1 4.94 0C11.765 5.765 13 6.76 13 8.062v1.156a.49.49 0 0 1-.146.35l-.854.854V13.5a1.5 1.5 0 0 1-1.5 1.5h-5A1.5 1.5 0 0 1 4 13.5v-3.078l-.854-.854A.49.49 0 0 1 3 9.219V8.062Zm4.5-4.155c-.18.028-.352.072-.515.132A3.998 3.998 0 0 0 4 8.062v1.074l-.816.816v.135l.816.816v2.597C4 14.043 4.45 14.5 5 14.5h6c.55 0 1-.457 1-1.002V10.903l.816-.816v-.135l-.816-.816v-1.074a3.998 3.998 0 0 0-3.001-3.874 3.003 3.003 0 0 0-.484-.117ZM7.5 3.5a1.5 1.5 0 1 1 3 0 1.5 1.5 0 0 1-3 0Z"/>
          </svg>
          AI Assistant
        </h2>
        <p className="text-sm text-gray-500">Log interaction via chat</p>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6 space-y-4 bg-gray-50">
        {messages.map((msg) => (
          <div key={msg.id} className="flex">
            <div className={`p-4 rounded-xl text-sm leading-relaxed max-w-[85%] border shadow-sm ${msg.role === 'ai' ? 'bg-white border-gray-200 text-gray-800 rounded-tl-none' : 'ml-auto bg-blue-50 border-blue-100 text-gray-800 rounded-tr-none'}`}>
              {msg.content}
            </div>
          </div>
        ))}
        {isTyping && (
          <div className="flex">
            <div className="bg-white border border-gray-200 text-gray-800 p-4 rounded-xl rounded-tl-none max-w-[85%] shadow-sm flex items-center gap-1.5">
              <div className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce"></div>
              <div className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
              <div className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="px-4 py-4 bg-white border-t border-gray-200 shrink-0">
        {form.ai_suggested_followups && form.ai_suggested_followups.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-3">
            {form.ai_suggested_followups.map((f, i) => (
              <button
                key={i}
                onClick={() => {
                  setInput(f + ' ')
                  setTimeout(() => inputRef.current?.focus(), 10)
                }}
                className="text-xs bg-blue-50 text-blue-700 border border-blue-200 px-3 py-1.5 rounded-full hover:bg-blue-100 transition-colors"
              >
                + {f}
              </button>
            ))}
          </div>
        )}
        <div className="flex items-center gap-2">
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Describe interaction..."
            className="flex-1 border border-gray-300 rounded-md px-4 py-2.5 text-sm text-gray-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isTyping}
            className="bg-gray-500 hover:bg-gray-600 active:bg-gray-700 text-white font-medium px-6 py-2.5 rounded-md flex items-center gap-2 transition-colors disabled:opacity-50"
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" fill="currentColor" viewBox="0 0 16 16">
              <path d="M15.854.146a.5.5 0 0 1 .11.54l-5.819 14.547a.75.75 0 0 1-1.329.124l-3.178-4.995L.643 7.184a.75.75 0 0 1 .124-1.33L15.314.037a.5.5 0 0 1 .54.11ZM6.636 10.07l2.761 4.338L14.13 2.576 6.636 10.07Zm.83-1.415L13.424 2.146 2.016 6.892l4.34 2.76Z"/>
            </svg>
            Log
          </button>
        </div>
      </div>
    </div>
  )
}

