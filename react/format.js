// Превращает данные API в надписи с макета. Положи файл в src/utils/format.js

// Дату '2027-01-12' без времени браузер считает по Гринвичу, поэтому добавляем местную полночь.
const toDate = (value) => new Date(value.length === 10 ? value + 'T00:00' : value)

/** '2027-01-12' → '12 янв 2027' (экран 04) */
export const shortDate = (value) => {
  if (!value) return 'Не указана'
  const d = toDate(value)
  const months = ['янв', 'фев', 'мар', 'апр', 'мая', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
  return `${d.getDate()} ${months[d.getMonth()]} ${d.getFullYear()}`
}

/** '2027-01-13T09:00:00Z' → '13 января' (отзывы, «Последняя правка») */
export const dayMonth = (value) => toDate(value).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })

/** '2027-01-10T09:00:00Z' → '10.01.2027' (профиль, «Дата регистрации») */
export const numericDate = (value) => toDate(value).toLocaleDateString('ru-RU')

/** '2027-01-16T18:00:00' → 'В субботу, к 18:00' */
export const dayAndTime = (value) => {
  const d = toDate(value)
  const days = ['В воскресенье', 'В понедельник', 'Во вторник', 'В среду', 'В четверг', 'В пятницу', 'В субботу']
  return `${days[d.getDay()]}, к ${d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}`
}

/** 162 → '162 мин' */
export const minutes = (value) => (value == null ? 'Не указано' : `${value} мин`)

/** 12 → '+12%', -9 → '−9%', null → '' (тогда плашку не рисуй) */
export const percent = (value) => (value == null ? '' : `${value < 0 ? '−' : '+'}${Math.abs(value)}%`)

/** plural(24, 'фильм', 'фильма', 'фильмов') → 'фильма' */
export const plural = (n, one, few, many) =>
  ({ one, few, many })[new Intl.PluralRules('ru').select(n)] ?? few
