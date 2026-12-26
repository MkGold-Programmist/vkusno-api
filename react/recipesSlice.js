// Рецепты: список, просмотр, создание, изменение, удаление. Положи файл в src/store/recipesSlice.js
import { createAsyncThunk, createSlice, isAnyOf, isPending, isRejected, isFulfilled } from '@reduxjs/toolkit'
import { api, toError } from '../api/api'
import { loggedOut, login, register } from './authSlice'

const options = { serializeError: toError } // чтобы в ошибке остались status и fields

// ---------- Асинхронные запросы ----------

/** GET /recipes. Поиск, фильтр и страницу берёт из state.recipes.filters. */
export const fetchRecipes = createAsyncThunk('recipes/fetchRecipes', async (_, { getState, signal }) => {
  return await api.list(getState().recipes.filters, signal)
}, options)

/** GET /recipes/stats */
export const fetchStats = createAsyncThunk('recipes/fetchStats', async (_, { signal }) => {
  return await api.stats(signal)
}, options)

/** GET /recipes/:id */
export const fetchRecipe = createAsyncThunk('recipes/fetchRecipe', async (id, { signal }) => {
  return await api.get(id, signal)
}, options)

/** POST /recipes */
export const createRecipe = createAsyncThunk('recipes/createRecipe', async (data) => {
  return await api.create(data)
}, options)

/** PATCH /recipes/:id. В changes только изменённые поля. */
export const updateRecipe = createAsyncThunk('recipes/updateRecipe', async ({ id, changes }) => {
  return await api.update(id, changes)
}, options)

/** DELETE /recipes/:id */
export const deleteRecipe = createAsyncThunk('recipes/deleteRecipe', async (id) => {
  await api.remove(id)
  return id
}, options)

/** POST /recipes/:id/tips */
export const addTip = createAsyncThunk('recipes/addTip', async ({ id, text }) => {
  return await api.addTip(id, text)
}, options)

/** POST /upload. Возвращает адрес картинки, его кладём в поле image_url. */
export const uploadImage = createAsyncThunk('recipes/uploadImage', async (file) => {
  const { image_url } = await api.uploadImage(file)
  return image_url
}, options)

// ---------- Состояние ----------

const changes = [createRecipe, updateRecipe, deleteRecipe]

const initialState = {
  filters: { q: '', category: '', status: '', sort: 'new', page: 1 },

  list: { items: [], total: 0, page: 1, pages: 1, range_from: 0, range_to: 0 },
  listStatus: 'idle', // idle | loading | succeeded | failed
  listError: null,
  listRequest: null, // номер последнего запроса

  current: null, // открытая запись вместе с tips
  currentStatus: 'idle',
  currentError: null,

  stats: null,
  saving: false, // идёт создание, изменение или удаление: выключи кнопку
}

const slice = createSlice({
  name: 'recipes',
  initialState,
  reducers: {
    /** setFilters({ category: 'Супы' }): любая смена фильтра возвращает на 1-ю страницу. */
    setFilters: (state, action) => {
      state.filters = { ...state.filters, page: 1, ...action.payload }
    },
    resetFilters: (state) => {
      state.filters = initialState.filters
    },
  },
  extraReducers: (builder) => {
    builder
      // Список
      .addCase(fetchRecipes.pending, (state, action) => {
        state.listStatus = 'loading'
        state.listError = null
        state.listRequest = action.meta.requestId
      })
      .addCase(fetchRecipes.fulfilled, (state, action) => {
        if (state.listRequest !== action.meta.requestId) return // пришёл ответ на старый поиск
        state.listStatus = 'succeeded'
        state.list = action.payload
        state.filters.page = action.payload.page
      })
      .addCase(fetchRecipes.rejected, (state, action) => {
        if (state.listRequest !== action.meta.requestId) return
        state.listStatus = action.meta.aborted ? 'idle' : 'failed'
        state.listError = action.meta.aborted ? null : action.error
      })

      // Цифры и график
      .addCase(fetchStats.fulfilled, (state, action) => {
        state.stats = action.payload
      })

      // Одна запись
      .addCase(fetchRecipe.pending, (state, action) => {
        if (state.current?.id !== Number(action.meta.arg)) state.current = null
        state.currentStatus = 'loading'
        state.currentError = null
      })
      .addCase(fetchRecipe.fulfilled, (state, action) => {
        state.current = action.payload
        state.currentStatus = 'succeeded'
      })
      .addCase(fetchRecipe.rejected, (state, action) => {
        if (action.meta.aborted) return
        state.currentStatus = 'failed'
        state.currentError = action.error
      })
      .addCase(updateRecipe.fulfilled, (state, action) => {
        state.current = action.payload
      })
      .addCase(addTip.fulfilled, (state, action) => {
        if (state.current?.id === action.meta.arg.id) state.current.tips.push(action.payload)
      })

      // Кнопка «Сохранить» и «Удалить»
      .addMatcher(isPending(...changes), (state) => { state.saving = true })
      .addMatcher(isAnyOf(isFulfilled(...changes), isRejected(...changes)), (state) => { state.saving = false })

      // Вошёл другой человек или вышли: чужие данные убираем
      .addMatcher(isAnyOf(loggedOut, login.fulfilled, register.fulfilled), () => initialState)
  },
})

export const { setFilters, resetFilters } = slice.actions
export default slice.reducer
