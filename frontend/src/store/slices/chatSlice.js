import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { chatApi } from '../../api/client'

// A stable per-browser thread id gives the LangGraph agent conversation memory.
const threadId = `web-${Math.random().toString(36).slice(2, 10)}`

export const sendMessage = createAsyncThunk(
  'chat/send',
  async ({ message, hcpId }) =>
    chatApi.send({ message, thread_id: threadId, hcp_id: hcpId }),
)

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    threadId,
    messages: [
      {
        role: 'assistant',
        content:
          "Hi! I'm your CRM assistant. Tell me about a visit or call and I'll log it, " +
          'or ask me to pull history, schedule a follow-up, or suggest a next best action.',
      },
    ],
    sending: false,
    error: null,
  },
  reducers: {
    pushUserMessage(state, action) {
      state.messages.push({ role: 'user', content: action.payload })
    },
    resetChat(state) {
      state.messages = state.messages.slice(0, 1)
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.sending = true
        state.error = null
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.sending = false
        const { reply, tool_calls } = action.payload
        state.messages.push({
          role: 'assistant',
          content: reply,
          toolCalls: tool_calls || [],
        })
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.sending = false
        state.error = action.error.message
        state.messages.push({
          role: 'assistant',
          content:
            '⚠️ Could not reach the agent. Make sure the backend is running and a ' +
            'GROQ_API_KEY is configured.',
        })
      })
  },
})

export const { pushUserMessage, resetChat } = chatSlice.actions
export default chatSlice.reducer
