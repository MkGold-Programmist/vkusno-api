// Все запросы к API «Вкусно» в одном месте. Положи файл в src/api/api.js
// Адрес API можно переопределить в файле .env:  VITE_API_URL=https://...

export const API_URL = (import.meta.env?.VITE_API_URL ?? 'https://АДРЕС-API').replace(/\/$/, '')

// ---------- Токен: пропуск, который сервер выдаёт при входе ----------
const TOKEN_KEY = 'vkusno-token'
export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (token) =>
  token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY)

// ---------- Ошибки ----------
export class ApiError extends Error {
  constructor(status, message, fields = {}) {
    super(message)
    this.status = status // 0 = нет связи
    this.fields = fields // { title: 'Заполните это поле' }
  }
}

/** Redux хранит только простые объекты, поэтому ошибку превращаем в обычный объект. */
export const toError = (err) => ({
  name: err.name,
  message: err.message ?? 'Что-то пошло не так',
  status: err.status ?? 0,
  fields: err.fields ?? {},
})

// ---------- Один общий запрос, на нём держатся все остальные ----------
async function request(path, { method = 'GET', body, signal } = {}) {
  const token = getToken()
  const isFile = body instanceof FormData
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (body && !isFile) headers['Content-Type'] = 'application/json'

  let res
  try {
    res = await fetch(API_URL + path, {
      method,
      headers,
      signal,
      body: isFile ? body : body && JSON.stringify(body),
    })
  } catch (err) {
    if (err.name === 'AbortError') throw err // запрос отменили специально
    throw new ApiError(0, 'Проверьте интернет и попробуйте ещё раз.')
  }

  if (res.status === 204) return null // после удаления ответ пустой
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    if (res.status === 401) setToken(null) // токен больше не действует
    throw new ApiError(res.status, data.detail ?? 'Что-то пошло не так', data.errors)
  }
  return data
}

/** { q: 'сон', category: '', page: 1 } → '?q=...&page=1' (пустые значения пропускаем) */
const query = (params) => {
  const entries = Object.entries(params).filter(([, v]) => v !== '' && v != null)
  return entries.length ? '?' + new URLSearchParams(entries) : ''
}

/** image_url приходит как /uploads/..., а картинка лежит на адресе API. */
export const imageSrc = (url) => (url?.startsWith('/') ? API_URL + url : url)

export const api = {
  register: (data) => request('/auth/register', { method: 'POST', body: data }), // { name, email, password }
  login: (data) => request('/auth/login', { method: 'POST', body: data }), // { email, password }
  me: (signal) => request('/me', { signal }),
  updateMe: (data) => request('/me', { method: 'PATCH', body: data }),

  list: (params = {}, signal) => request('/recipes' + query(params), { signal }), // { q, category, status, sort, page, limit }
  stats: (signal) => request('/recipes/stats', { signal }),
  get: (id, signal) => request(`/recipes/${id}`, { signal }),
  create: (data) => request('/recipes', { method: 'POST', body: data }),
  update: (id, data) => request(`/recipes/${id}`, { method: 'PATCH', body: data }),
  remove: (id) => request(`/recipes/${id}`, { method: 'DELETE' }),
  addTip: (id, text) => request(`/recipes/${id}/tips`, { method: 'POST', body: { text } }),

  uploadImage: (file) => {
    const form = new FormData()
    form.append('file', file)
    return request('/upload', { method: 'POST', body: form }) // { image_url }
  },
}
