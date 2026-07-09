import { configureStore } from '@reduxjs/toolkit'
import chatReducer from './chatSlice.js'
import interactionReducer from './interactionSlice.js'
import hcpReducer from './hcpSlice.js'

const loadState = () => {
  try {
    const serializedState = localStorage.getItem('hcp_crm_state');
    if (serializedState === null) {
      return undefined;
    }
    return JSON.parse(serializedState);
  } catch (err) {
    return undefined;
  }
};

const saveState = (state) => {
  try {
    const serializedState = JSON.stringify(state);
    localStorage.setItem('hcp_crm_state', serializedState);
  } catch {
    // ignore write errors
  }
};

const preloadedState = loadState();

export const store = configureStore({
  reducer: {
    chat: chatReducer,
    interaction: interactionReducer,
    hcp: hcpReducer,
  },
  preloadedState,
})

store.subscribe(() => {
  saveState({
    chat: store.getState().chat,
    interaction: store.getState().interaction,
    hcp: store.getState().hcp,
  });
});
