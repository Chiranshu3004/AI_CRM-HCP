import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { assistantApi } from '../../api/client'

export const fetchAssistantHistory = createAsyncThunk(
  'assistant/history',
  async () => assistantApi.history(),
)

export const sendAssistantMessage = createAsyncThunk(
  'assistant/send',
  async (message) => assistantApi.send(message),
)

export const clearAssistant = createAsyncThunk('assistant/clear', async () => {
  await assistantApi.clear()
  return true
})

const assistantSlice = createSlice({
  name: 'assistant',
  initialState: {
    messages: [], // { id, role, content, created_at }
    sending: false,
    loaded: false,
    error: null,
  },
  reducers: {
    // Optimistically show the user's message while the AI is thinking.
    pushLocalUser(state, action) {
      state.messages.push({
        id: `local-${Date.now()}`,
        role: 'user',
        content: action.payload,
        created_at: new Date().toISOString(),
      })
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchAssistantHistory.fulfilled, (state, action) => {
        state.messages = action.payload
        state.loaded = true
      })
      .addCase(sendAssistantMessage.pending, (state) => {
        state.sending = true
        state.error = null
      })
      .addCase(sendAssistantMessage.fulfilled, (state, action) => {
        state.sending = false
        // Drop the optimistic temp message, then add the persisted turns.
        state.messages = state.messages.filter(
          (m) => !String(m.id).startsWith('local-'),
        )
        state.messages.push(action.payload.user_message, action.payload.assistant_message)
      })
      .addCase(sendAssistantMessage.rejected, (state, action) => {
        state.sending = false
        state.error = action.error.message
        state.messages = state.messages.filter(
          (m) => !String(m.id).startsWith('local-'),
        )
        state.messages.push({
          id: `err-${Date.now()}`,
          role: 'assistant',
          content:
            '⚠️ Could not reach the AI service. Make sure the backend is running ' +
            'and a GROQ_API_KEY is configured.',
          created_at: new Date().toISOString(),
        })
      })
      .addCase(clearAssistant.fulfilled, (state) => {
        state.messages = []
      })
  },
})

export const { pushLocalUser } = assistantSlice.actions
export default assistantSlice.reducer
