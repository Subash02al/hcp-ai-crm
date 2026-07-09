import { createSlice } from '@reduxjs/toolkit'

const hcpSlice = createSlice({
  name: 'hcp',
  initialState: {
    activeHcp: null,       // { id, name, specialty, location, npi, ... }
    searchResults: [],
    recentHcps: [],
    isSearching: false,
  },
  reducers: {
    setActiveHcp(state, action) {
      state.activeHcp = action.payload
      // add to recent list (max 5, no duplicates)
      const filtered = state.recentHcps.filter(h => h.id !== action.payload?.id)
      state.recentHcps = [action.payload, ...filtered].slice(0, 5)
    },
    setSearchResults(state, action) {
      state.searchResults = action.payload
    },
    setSearching(state, action) {
      state.isSearching = action.payload
    },
    clearActiveHcp(state) {
      state.activeHcp = null
    },
  },
})

export const { setActiveHcp, setSearchResults, setSearching, clearActiveHcp } = hcpSlice.actions
export default hcpSlice.reducer
