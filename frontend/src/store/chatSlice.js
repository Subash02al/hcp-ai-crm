import { createSlice } from '@reduxjs/toolkit'

const initialState = {
  messages: [
    {
      id: 'welcome',
      role: 'ai',
      content: `Log interaction details here (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") or ask for help.`,
      timestamp: new Date().toISOString(),
    },
  ],
  isTyping: false,
  sessionId: crypto.randomUUID(),
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    addMessage(state, action) {
      state.messages.push({
        id: crypto.randomUUID(),
        timestamp: new Date().toISOString(),
        ...action.payload,
      })
    },
    setTyping(state, action) {
      state.isTyping = action.payload
    },
    clearChat(state) {
      state.messages = [state.messages[0]] // keep welcome message
      state.sessionId = crypto.randomUUID()
      state.isTyping = false // Unlock the chat input if it was stuck
    },
  },
})

export const { addMessage, setTyping, clearChat } = chatSlice.actions
export default chatSlice.reducer
