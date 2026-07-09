import { createSlice } from '@reduxjs/toolkit'

const emptyForm = {
  hcp_id: '',
  hcp_name: '',
  specialty: '',
  location: '',
  interaction_type: '',
  summary: '',
  drug_mentions: [],
  trial_mentions: [],
  follow_up_date: '',
  follow_up_notes: '',
  sentiment: '',
  next_action: '',
  date: '',
  time: '',
  attendees: '',
  materials_shared: [],
  samples_distributed: [],
  outcomes: '',
  follow_up_actions: '',
  ai_suggested_followups: [],
  status: 'draft', // draft | saved | edited
}

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    form: { ...emptyForm },
    savedInteractions: [],
    lastSavedId: null,
    isDirty: false,
  },
  reducers: {
    patchForm(state, action) {
      // AI dispatches partial field updates. Merge intelligently to avoid wiping old data.
      Object.keys(action.payload).forEach(key => {
        const val = action.payload[key]
        if (val !== null && val !== undefined) {
          if (Array.isArray(val)) {
            // Only update arrays if the AI actually provided new items
            if (val.length > 0) {
              if (key === 'ai_suggested_followups') {
                // Do not merge suggestions, always replace them completely
                state.form[key] = val
              } else {
                // Merge other arrays (like materials)
                const existing = Array.isArray(state.form[key]) ? state.form[key] : []
                state.form[key] = Array.from(new Set([...existing, ...val]))
              }
            }
          } else if (typeof val === 'string') {
            // Only overwrite strings if the AI provided a non-empty string
            if (val.trim() !== '' && val.trim().toLowerCase() !== 'null') {
              const appendFields = ['summary', 'topics_discussed'] // Only append to discussion
              if (appendFields.includes(key)) {
                const currentStr = state.form[key] || ''
                if (currentStr && !currentStr.includes(val)) {
                  state.form[key] = currentStr + ', ' + val
                } else if (!currentStr) {
                  state.form[key] = val
                }
              } else {
                state.form[key] = val
              }
            }
          } else {
            state.form[key] = val
          }
        }
      })
      state.isDirty = true
    },
    setDrugMentions(state, action) {
      state.form.drug_mentions = action.payload
      state.isDirty = true
    },
    setTrialMentions(state, action) {
      state.form.trial_mentions = action.payload
      state.isDirty = true
    },
    markSaved(state, action) {
      const saved = { ...state.form, id: action.payload, status: 'saved' }
      state.savedInteractions.unshift(saved)
      state.lastSavedId = action.payload
      state.form.status = 'saved'
      state.isDirty = false
    },
    markEdited(state) {
      state.form.status = 'edited'
      state.isDirty = false
    },
    resetForm(state) {
      state.form = { ...emptyForm }
      state.isDirty = false
    },
    updateField(state, action) {
      const { field, value } = action.payload
      state.form[field] = value
      state.isDirty = true
    },
  },
})

export const {
  patchForm,
  setDrugMentions,
  setTrialMentions,
  markSaved,
  markEdited,
  resetForm,
  updateField,
} = interactionSlice.actions

export default interactionSlice.reducer
