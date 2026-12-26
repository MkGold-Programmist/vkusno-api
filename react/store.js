// Хранилище Redux. Положи файл в src/store/store.js
import { configureStore } from '@reduxjs/toolkit'
import auth from './authSlice'
import recipes from './recipesSlice'

export const store = configureStore({ reducer: { auth, recipes } })
