import { useState, useEffect } from 'react'

interface UseTypingAnimationOptions {
  text: string
  speed?: number
  showCursor?: boolean
  cursorBlinkSpeed?: number
}

export function useTypingAnimation({ 
  text, 
  speed = 30, 
  showCursor = true, 
  cursorBlinkSpeed = 500 
}: UseTypingAnimationOptions) {
  const [displayedText, setDisplayedText] = useState('')
  const [isComplete, setIsComplete] = useState(false)
  const [showCursorState, setShowCursorState] = useState(true)

  // Typing animation effect
  useEffect(() => {
    if (!text) {
      setDisplayedText('')
      setIsComplete(false)
      return
    }

    setDisplayedText('')
    setIsComplete(false)
    
    let currentIndex = 0
    const timer = setInterval(() => {
      if (currentIndex < text.length) {
        setDisplayedText(text.slice(0, currentIndex + 1))
        currentIndex++
      } else {
        setIsComplete(true)
        clearInterval(timer)
      }
    }, speed)

    return () => clearInterval(timer)
  }, [text, speed])

  // Cursor blinking effect
  useEffect(() => {
    if (!showCursor) {
      setShowCursorState(false)
      return
    }

    const cursorTimer = setInterval(() => {
      setShowCursorState(prev => !prev)
    }, cursorBlinkSpeed)

    return () => clearInterval(cursorTimer)
  }, [showCursor, cursorBlinkSpeed])

  return {
    displayedText: displayedText + (showCursor && showCursorState ? '|' : ''),
    isComplete
  }
}
