import { configureStore } from '@reduxjs/toolkit'
import hcpsReducer from './slices/hcpsSlice'
import interactionsReducer from './slices/interactionsSlice'
import chatReducer from './slices/chatSlice'
import assistantReducer from './slices/assistantSlice'

// Central Redux store (Redux Toolkit) — required by the assignment.
export const store = configureStore({
  reducer: {
    hcps: hcpsReducer,
    interactions: interactionsReducer,
    chat: chatReducer,
    assistant: assistantReducer,
  },
})
