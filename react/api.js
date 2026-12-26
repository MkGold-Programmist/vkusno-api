// Клиент для API «Вкусно». Скопируй этот файл в src/api/ своего проекта на React (Vite).
// Адрес сервера берётся из файла .env проекта:  VITE_API_URL=http://localhost:8002

export const API_URL = (import.meta.env?.VITE_API_URL ?? 'http://localhost:8002').replace(/\/$/, '')

const TOKEN_KEY = 'vkusno-token'
export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (token) =>
  token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY)

/** Ошибка API: message показывай пользователю, fields раскладывай под полями формы. */
export class ApiError extends Error {
  constructor(status, message, fields = {}) {
    super(message)
    this.status = status // 0 = нет связи с сервером
    this.fields = fields // например { title: 'Заполните это поле' }
  }
}

async function request(path, { method = 'GET', body, signal } = {}) {
  const headers = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const isFile = body instanceof FormData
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
    if (err.name === 'AbortError') throw err
    throw new ApiError(0, 'Проверьте интернет и попробуйте ещё раз.')
  }

  if (res.status === 204) return null // после удаления ответ пустой
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    // Сессия закончилась: сообщаем об этом приложению (слушает AuthProvider)
    if (res.status === 401 && token) window.dispatchEvent(new Event('session-expired'))
    throw new ApiError(res.status, data.detail ?? 'Что-то пошло не так', data.errors)
  }
  return data
}

/** { q: 'сон', category: '', page: 1 } → '?q=...&page=1' (пустые значения не попадают в адрес) */
const query = (params) => {
  const entries = Object.entries(params).filter(([, v]) => v !== '' && v != null)
  return entries.length ? '?' + new URLSearchParams(entries) : ''
}

/** image_url приходит как /uploads/..., а картинка лежит на адресе сервера. */
export const imageSrc = (url) => (url?.startsWith('/') ? API_URL + url : url)

export const api = {
  register: (data) => request('/auth/register', { method: 'POST', body: data }), // { name, email, password }
  login: (data) => request('/auth/login', { method: 'POST', body: data }), // { email, password }
  me: () => request('/me'),
  updateMe: (data) => request('/me', { method: 'PATCH', body: data }),

  // params: { q, category, status, sort, page, limit }
  list: (params = {}, signal) => request('/recipes' + query(params), { signal }),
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
