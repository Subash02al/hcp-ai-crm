import ReactMarkdown from 'react-markdown'
import { Bot, UserRound } from 'lucide-react'

function formatTime(iso) {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  } catch { return '' }
}

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user'
  const isError = message.isError

  if (isUser) {
    return (
      <div className="flex justify-end gap-2 animate-fade-in">
        <div className="flex flex-col items-end gap-1">
          <div className="chat-bubble-user">
            {message.content}
          </div>
          <span className="text-[10px] text-slate-600 pr-1">{formatTime(message.timestamp)}</span>
        </div>
        <div className="w-7 h-7 rounded-full bg-gradient-to-br from-slate-600 to-slate-700 flex items-center justify-center shrink-0 mt-1">
          <UserRound size={13} className="text-slate-300" />
        </div>
      </div>
    )
  }

  return (
    <div className="flex gap-2 animate-fade-in">
      <div className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 mt-1
        ${isError
          ? 'bg-red-500/20 border border-red-500/30'
          : 'bg-gradient-to-br from-brand-500 to-brand-700 shadow-[0_0_12px_rgba(59,110,240,0.3)]'}`}>
        <Bot size={13} className={isError ? 'text-red-400' : 'text-white'} />
      </div>
      <div className="flex flex-col items-start gap-1 max-w-[88%]">
        <div className={`chat-bubble-ai prose prose-invert prose-sm max-w-none
          ${isError ? 'border-red-500/30 bg-red-500/[0.06]' : ''}`}>
          <ReactMarkdown
            components={{
              // Style inline code
              code: ({ children }) => (
                <code className="bg-brand-900/60 text-brand-300 px-1.5 py-0.5 rounded text-[11px] font-mono">
                  {children}
                </code>
              ),
              // Style blockquote (used for examples)
              blockquote: ({ children }) => (
                <blockquote className="border-l-2 border-brand-500/50 pl-3 text-slate-400 italic">
                  {children}
                </blockquote>
              ),
              // Bold
              strong: ({ children }) => (
                <strong className="text-white font-semibold">{children}</strong>
              ),
              // Lists
              ul: ({ children }) => (
                <ul className="list-none space-y-1 my-1">{children}</ul>
              ),
              li: ({ children }) => (
                <li className="flex items-start gap-1.5 text-slate-300">
                  <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-brand-400 shrink-0" />
                  <span>{children}</span>
                </li>
              ),
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>
        <span className="text-[10px] text-slate-600 pl-1">{formatTime(message.timestamp)}</span>
      </div>
    </div>
  )
}
