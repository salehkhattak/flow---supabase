/**
 * Main App Component - Application Router and Context Providers
 * 
 * This is the root component that sets up the application structure:
 * 1. Context providers for global state management (DarkMode, Auth)
 * 2. React Router for client-side navigation
 * 3. Route definitions for all pages
 * 4. Protected routes that require authentication
 * 
 * Application Flow:
 * - Landing page (/) -> Login page (/login) -> Protected pages (/chat, /brydges)
 * - Dark mode preference persists across all pages
 * - Authentication state is managed globally
 */

import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import ChatPage from './pages/ChatPage'
import SearchPage from './pages/SearchPage'
import BrydgesPage from './pages/BrydgesPage'
import DashboardPage from './pages/DashboardPage'
import SettingsPage from './pages/SettingsPage'
import { AuthProvider } from './contexts/AuthContext'
import { DarkModeProvider } from './contexts/DarkModeContext'
import { ProtectedRoute } from './components/ProtectedRoute'

function App() {
  return (
    // DarkModeProvider: Manages global dark/light theme state with localStorage persistence
    <DarkModeProvider>
      {/* AuthProvider: Manages user authentication state and JWT tokens */}
      <AuthProvider>
        {/* React Router: Handles client-side navigation */}
        <Router>
          <Routes>
            {/* Public Routes - No authentication required */}
            
            {/* Landing page - Welcome screen with "Get Started" button */}
            <Route path="/" element={<LandingPage />} />
            {/* Redirect /home to landing page for consistency */}
            <Route path="/home" element={<Navigate to="/" replace />} />
            
            {/* Login page - Email/password authentication */}
            <Route path="/login" element={<LoginPage />} />
            
            {/* Protected Routes - Require authentication */}
            
            {/* Dashboard page - Main landing page after login */}
            <Route path="/dashboard" element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            } />
            
            {/* Chat page - Main AI chat interface with RAG functionality */}
            <Route path="/chat" element={
              <ProtectedRoute>
                <ChatPage />
              </ProtectedRoute>
            } />
            
            {/* Search page - Search interface for finding documents */}
            <Route path="/search" element={
              <ProtectedRoute>
                <SearchPage />
              </ProtectedRoute>
            } />
            
            {/* Integrations page - Slack, Jira, GitHub, Confluence */}
            <Route path="/brydges" element={
              <ProtectedRoute>
                <BrydgesPage />
              </ProtectedRoute>
            } />
            <Route path="/integrations" element={
              <ProtectedRoute>
                <BrydgesPage />
              </ProtectedRoute>
            } />
            <Route path="/agents" element={
              <ProtectedRoute>
                <ChatPage />
              </ProtectedRoute>
            } />
            
            {/* Settings page - User settings and preferences */}
            <Route path="/settings" element={
              <ProtectedRoute>
                <SettingsPage />
              </ProtectedRoute>
            } />
            
            {/* Catch-all route - Redirect unknown paths to landing page */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Router>
      </AuthProvider>
    </DarkModeProvider>
  )
}

export default App