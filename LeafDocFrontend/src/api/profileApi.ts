import { api } from './axios'
import type { UserProfile } from '../types/profile'

export const profileApi = {
  getMyProfile: () =>
    api.get<UserProfile>('/profile').then(response => response.data),

  updateMyProfile: (data: { name?: string; bio?: string }) =>
    api.patch<UserProfile>('/profile', data).then(response => response.data),

  uploadProfileImage: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post<UserProfile>('/profile/image', formData).then(response => response.data)
  },

  removeProfileImage: () =>
    api.delete<void>('/profile/image').then(() => undefined),
}
