import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { interactionApi, hcpApi } from '../../api/client'

export const fetchInteractions = createAsyncThunk(
  'interactions/fetch',
  async (hcpId) => interactionApi.list(hcpId),
)

export const fetchFollowUps = createAsyncThunk(
  'interactions/fetchFollowUps',
  async (hcpId) => hcpApi.followUps(hcpId),
)

export const updateFollowUp = createAsyncThunk(
  'interactions/updateFollowUp',
  async ({ id, changes }) => hcpApi.updateFollowUp(id, changes),
)

export const createInteraction = createAsyncThunk(
  'interactions/create',
  async (payload) => interactionApi.create(payload),
)

export const updateInteraction = createAsyncThunk(
  'interactions/update',
  async ({ id, changes }) => interactionApi.update(id, changes),
)

const interactionsSlice = createSlice({
  name: 'interactions',
  initialState: {
    items: [],
    followUps: [],
    status: 'idle',
    saving: false,
    lastSavedId: null,
    error: null,
  },
  reducers: {
    clearLastSaved(state) {
      state.lastSavedId = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.items = action.payload
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.error.message
      })
      .addCase(fetchFollowUps.fulfilled, (state, action) => {
        state.followUps = action.payload
      })
      .addCase(updateFollowUp.fulfilled, (state, action) => {
        const idx = state.followUps.findIndex((f) => f.id === action.payload.id)
        if (idx !== -1) state.followUps[idx] = action.payload
      })
      .addCase(createInteraction.pending, (state) => {
        state.saving = true
        state.error = null
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.saving = false
        state.lastSavedId = action.payload.id
        state.items.unshift(action.payload)
      })
      .addCase(createInteraction.rejected, (state, action) => {
        state.saving = false
        state.error = action.error.message
      })
      .addCase(updateInteraction.fulfilled, (state, action) => {
        const idx = state.items.findIndex((i) => i.id === action.payload.id)
        if (idx !== -1) state.items[idx] = action.payload
      })
  },
})

export const { clearLastSaved } = interactionsSlice.actions
export default interactionsSlice.reducer
