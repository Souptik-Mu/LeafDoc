
import { Navigate, Route, Routes } from 'react-router-dom'
import { Settings, UserRound } from 'lucide-react'

import AppLayout from '../layouts/AppLayout'
import ProtectedRoute from './ProtectedRoute'

import Landing from '../pages/Landing'
import Login from '../pages/Login'
import Register from '../pages/Register'
import VerifyEmail from '../pages/VerifyEmail'
import ResetPassword from '../pages/ResetPassword'
import ForgotPassword from '../pages/ForgotPassword'
import Dashboard from '../pages/Dashboard'
import SimplePage from '../pages/SimplePage'
import Garden from '../pages/Garden'
import PlantDetails from '../pages/PlantDetails'
import Analysis from '../pages/Analysis'
import History from '../pages/History'
import ScanDetail from '../pages/ScanDetail'

import myGardenPageImage from '../assets/MY GARDEN PAGE IMAGE.jpg'
import leafAnalysisStagesImage from '../assets/LEAF ANALYSIS PAGE.jpg'
import profileImage from '../assets/PROFILE.jpeg'
import settingsImage from '../assets/SETTINGS.jpeg'

function AppRoutes() {
  return (
    <Routes>
      {/* Public routes */}
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/verify" element={<VerifyEmail />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />

      {/* Protected routes */}
      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<Dashboard />} />

        <Route
          path="/garden"
          element={
            <Garden
              bannerImage={myGardenPageImage}
            />
          }
        />

        <Route path="/garden/:plantId" element={<PlantDetails />} />

        <Route
          path="/analysis"
          element={
            <Analysis
              bannerImage={leafAnalysisStagesImage}
            />
          }
        />

        <Route path="/history" element={<History />} />
        <Route path="/history/:scanId" element={<ScanDetail />} />

        {/* Profile */}
        <Route
          path="/profile"
          element={
            <SimplePage
              title="My Profile"
              subtitle="Your personal LEAFDOC account."
              icon={<UserRound />}
              bannerImage={profileImage}
              bannerAlt="A peaceful plant-inspired profile banner"
            />
          }
        />

        {/* Settings */}
        <Route
          path="/settings"
          element={
            <SimplePage
              title="Settings"
              subtitle="Manage your account preferences."
              icon={<Settings />}
              bannerImage={settingsImage}
              bannerAlt="A plant-inspired settings page banner"
            />
          }
        />
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

export default AppRoutes
