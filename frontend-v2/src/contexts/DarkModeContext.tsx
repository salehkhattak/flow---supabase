/**
 * DarkModeContext - Global dark mode state management
 * 
 * This context provides persistent dark mode functionality across the entire application.
 * It stores the user's dark mode preference in localStorage and applies the appropriate
 * CSS classes to the document element for consistent theming.
 * 
 * Features:
 * - Persistent storage in localStorage
 * - Automatic CSS class application (dark/light)
 * - Global state accessible from any component
 * - Toggle and direct setter functions
 */

import { createContext, useContext, useState, useEffect, type ReactNode } from 'react'

interface DarkModeContextType {
  darkMode: boolean
  toggleDarkMode: () => void
  setDarkMode: (dark: boolean) => void
}

const DarkModeContext = createContext<DarkModeContextType | undefined>(undefined)

interface DarkModeProviderProps {
  children: ReactNode
}

export function DarkModeProvider({ children }: DarkModeProviderProps) {
  // Initialize dark mode from localStorage or default to true
  // This ensures the preference persists across browser sessions
  const [darkMode, setDarkModeState] = useState(() => {
    const saved = localStorage.getItem('darkMode')
    return saved ? JSON.parse(saved) : true
  })

  // Update localStorage whenever darkMode changes and apply CSS classes
  // This effect runs whenever the darkMode state changes
  useEffect(() => {
    localStorage.setItem('darkMode', JSON.stringify(darkMode))
    
    // Apply dark mode class to document element for global CSS theming
    // Tailwind CSS uses the 'dark' class to apply dark mode styles
    if (darkMode) {
      document.documentElement.classList.add('dark')
      document.body.classList.remove('light')
    } else {
      document.documentElement.classList.remove('dark')
      document.body.classList.add('light')
    }
  }, [darkMode])

  // Initialize dark mode class on component mount
  // This ensures the correct theme is applied immediately when the app loads
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark')
      document.body.classList.remove('light')
    } else {
      document.documentElement.classList.remove('dark')
      document.body.classList.add('light')
    }
  }, [])

  // Toggle between dark and light mode
  const toggleDarkMode = () => {
    setDarkModeState(!darkMode)
  }

  // Directly set dark mode to a specific value
  const setDarkMode = (dark: boolean) => {
    setDarkModeState(dark)
  }

  return (
    <DarkModeContext.Provider value={{ darkMode, toggleDarkMode, setDarkMode }}>
      {children}
    </DarkModeContext.Provider>
  )
}

// Custom hook to access dark mode context
// Throws an error if used outside of DarkModeProvider
export function useDarkMode() {
  const context = useContext(DarkModeContext)
  if (context === undefined) {
    throw new Error('useDarkMode must be used within a DarkModeProvider')
  }
  return context
}
