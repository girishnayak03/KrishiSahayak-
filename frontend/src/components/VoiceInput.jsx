/**
 * VoiceInput Component
 * Uses browser's Web Speech API for voice-to-text.
 * Works in Chrome, Edge, Safari (not Firefox).
 */

import { useState, useEffect, useRef, useCallback } from 'react'
import { Mic, MicOff } from 'lucide-react'
import { useTranslation } from 'react-i18next'

export default function VoiceInput({ onTranscript, language = 'en' }) {
  const { t } = useTranslation()
  const [isListening, setIsListening] = useState(false)
  const [isSupported, setIsSupported] = useState(false)
  const recognitionRef = useRef(null)
  const onTranscriptRef = useRef(onTranscript)

  // Keep callback ref up to date without triggering re-creation
  useEffect(() => {
    onTranscriptRef.current = onTranscript
  }, [onTranscript])

  const langCodes = { en: 'en-IN', hi: 'hi-IN', mr: 'mr-IN' }

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (SpeechRecognition) {
      setIsSupported(true)

      const recognition = new SpeechRecognition()
      recognition.continuous = false
      recognition.interimResults = false
      recognition.lang = langCodes[language] || 'en-IN'

      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript
        onTranscriptRef.current(transcript)
        setIsListening(false)
      }

      recognition.onerror = () => setIsListening(false)
      recognition.onend = () => setIsListening(false)

      recognitionRef.current = recognition
    }

    return () => {
      try { recognitionRef.current?.stop() } catch {}
    }
  }, [language])

  const toggleVoice = useCallback(() => {
    if (!isSupported) {
      alert('Voice input not supported in this browser. Please use Chrome.')
      return
    }

    if (isListening) {
      try { recognitionRef.current?.stop() } catch {}
      setIsListening(false)
    } else {
      recognitionRef.current.lang = langCodes[language] || 'en-IN'
      try {
        recognitionRef.current.start()
        setIsListening(true)
      } catch {
        setIsListening(false)
      }
    }
  }, [isSupported, isListening, language])

  if (!isSupported) return null

  return (
    <button
      type="button"
      onClick={toggleVoice}
      className={`flex items-center gap-1.5 px-3 py-2 rounded-xl transition-all text-sm ${
        isListening
          ? 'bg-red-500 text-white animate-pulse'
          : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
      }`}
      title={isListening ? t('chatbot.voice_stop') : t('chatbot.voice_start')}
    >
      {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
      <span className="hidden sm:inline">{isListening ? t('chatbot.voice_stop') : t('chatbot.voice_start')}</span>
    </button>
  )
}
