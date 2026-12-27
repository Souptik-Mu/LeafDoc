/* eslint-disable react-refresh/only-export-components */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'

import { profileApi } from '../api/profileApi'
import { getErrorMessage } from '../api/axios'
import { useAuth } from './AuthContext'
import type { UserProfile } from '../types/profile'

type ProfileContextValue = {
  profile: UserProfile | null
  profileImageSrc: string | null
  profileLoading: boolean
  profileUploading: boolean
  profileError: string
  refreshProfile: () => Promise<void>
  uploadProfileImage: (file: File) => Promise<void>
  removeProfileImage: () => Promise<void>
  updateProfile: (data: { name?: string; bio?: string }) => Promise<void>
}

const ProfileContext = createContext<ProfileContextValue | undefined>(undefined)

export function ProfileProvider({ children }: { children: ReactNode }) {
  const { status } = useAuth()
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [profileLoading, setProfileLoading] = useState(false)
  const [profileUploading, setProfileUploading] = useState(false)
  const [profileImageVersion, setProfileImageVersion] = useState(0)
  const [profileError, setProfileError] = useState('')

  const refreshProfile = useCallback(async () => {
    if (status !== 'authenticated') {
      setProfile(null)
      setProfileError('')
      setProfileLoading(false)
      return
    }

    setProfileLoading(true)
    setProfileError('')
    try {
      const data = await profileApi.getMyProfile()
      setProfile(data)
    } catch (error) {
      const message = getErrorMessage(error, 'Unable to load your profile.')
      setProfileError(message)
      throw error
    } finally {
      setProfileLoading(false)
    }
  }, [status])

  useEffect(() => {
    if (status === 'authenticated') {
      void refreshProfile().catch(() => undefined)
    } else {
      setProfile(null)
      setProfileError('')
      setProfileLoading(false)
    }
  }, [status, refreshProfile])

  const uploadProfileImage = useCallback(async (file: File) => {
    setProfileUploading(true)
    setProfileError('')
    try {
      const updated = await profileApi.uploadProfileImage(file)
      setProfile(updated)
      setProfileImageVersion(version => version + 1)
    } catch (error) {
      const message = getErrorMessage(error, 'Unable to upload your profile picture.')
      setProfileError(message)
      throw error
    } finally {
      setProfileUploading(false)
    }
  }, [])

  const removeProfileImage = useCallback(async () => {
    setProfileError('')
    try {
      await profileApi.removeProfileImage()
      setProfile(current => current ? { ...current, profileImageUrl: null } : current)
      setProfileImageVersion(version => version + 1)
    } catch (error) {
      const message = getErrorMessage(error, 'Unable to remove your profile picture.')
      setProfileError(message)
      throw error
    }
  }, [])

  const updateProfile = useCallback(async (data: { name?: string; bio?: string }) => {
    setProfileError('')
    try {
      const updated = await profileApi.updateMyProfile(data)
      setProfile(updated)
    } catch (error) {
      const message = getErrorMessage(error, 'Unable to update your profile.')
      setProfileError(message)
      throw error
    }
  }, [])

  const profileImageSrc = profile?.profileImageUrl
    ? `${profile.profileImageUrl}${profile.profileImageUrl.includes('?') ? '&' : '?'}v=${profileImageVersion}`
    : null

  const value = useMemo(() => ({
    profile,
    profileImageSrc,
    profileLoading,
    profileUploading,
    profileError,
    refreshProfile,
    uploadProfileImage,
    removeProfileImage,
    updateProfile,
  }), [
    profile,
    profileImageSrc,
    profileLoading,
    profileUploading,
    profileError,
    refreshProfile,
    uploadProfileImage,
    removeProfileImage,
    updateProfile,
  ])

  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>
}

export function useProfile() {
  const context = useContext(ProfileContext)
  if (!context) throw new Error('useProfile must be used inside ProfileProvider')
  return context
}
