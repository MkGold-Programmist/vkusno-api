// Вход, регистрация, профиль. Положи файл в src/store/authSlice.js
import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import { api, getToken, setToken, toError } from '../api/api'

const options = { serializeError: toError } // чтобы в ошибке остались status и fields

// ---------- Асинхронные запросы ----------

export const register = createAsyncThunk('auth/register', async (form) => {
  const { token, user } = await api.register(form) // { name, email, password }
  setToken(token)
  return user
}, options)

export const login = createAsyncThunk('auth/login', async (form) => {
  const { token, user } = await api.login(form) // { email, password }
  setToken(token)
  return user
}, options)

/** Кто вошёл. Вызывается один раз при запуске сайта, если токен уже есть. */
export const loadMe = createAsyncThunk('auth/loadMe', async (_, { signal }) => {
  return await api.me(signal)
}, options)

/** { name, email }  или  { current_password, new_password } */
export const updateMe = createAsyncThunk('auth/updateMe', async (data) => {
  return await api.updateMe(data)
}, options)

// Запроса «выход» у API нет: достаточно забыть токен.
export const logout = () => (dispatch) => {
  setToken(null)
  dispatch(loggedOut())
}

// ---------- Состояние ----------

const slice = createSlice({
  name: 'auth',
  initialState: {
    user: null,
    // checking: проверяем токен, user: вошёл, guest: не вошёл, offline: нет связи
    status: getToken() ? 'checking' : 'guest',
  },
  reducers: {
    loggedOut: (state) => {
      state.user = null
      state.status = 'guest'
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(loadMe.pending, (state) => { state.status = 'checking' })
      .addCase(loadMe.rejected, (state) => { state.status = 'offline' })
      .addMatcher(
        isAnyOf(register.fulfilled, login.fulfilled, loadMe.fulfilled, updateMe.fulfilled),
        (state, action) => {
          state.user = action.payload
          state.status = 'user'
        },
      )
      // Любой запрос ответил 401: сессия закончилась, показываем вход.
      .addMatcher(
        (action) => action.type.endsWith('/rejected') && action.error?.status === 401,
        (state) => {
          state.user = null
          state.status = 'guest'
        },
      )
  },
})

export const { loggedOut } = slice.actions
export default slice.reducer
