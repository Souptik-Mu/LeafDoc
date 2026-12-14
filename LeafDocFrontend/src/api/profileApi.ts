import { api } from './axios'
import type { UserProfile } from '../types/profile'

export const profileApi = {
  getMyProfile: () =>
    api.get<UserProfile>('/profile').then(response => response.data),
}
