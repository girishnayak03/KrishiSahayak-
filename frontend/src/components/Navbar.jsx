import { Link, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/AuthContext'
import { Sprout, Menu, X, Globe, ChevronDown } from 'lucide-react'
import { useState, useRef, useEffect } from 'react'

const LANGUAGES = [
  { code: 'en', label: 'English', flag: 'EN' },
  { code: 'hi', label: 'हिंदी', flag: 'HI' },
  { code: 'mr', label: 'मराठी', flag: 'MR' },
]

export default function Navbar() {
  const { t, i18n } = useTranslation()
  const { user, logout } = useAuth()
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const [langOpen, setLangOpen] = useState(false)
  const langRef = useRef(null)

  const isActive = (path) => location.pathname === path

  // Get current language code (handle 'en-US' → 'en')
  const currentLang = (i18n.language || 'en').split('-')[0]

  const changeLanguage = (code) => {
    i18n.changeLanguage(code)
    localStorage.setItem('krishi_lang', code)
    setLangOpen(false)
  }

  // Close language dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (langRef.current && !langRef.current.contains(e.target)) {
        setLangOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  return (
    <nav className="bg-krishi-700 text-white shadow-lg sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 font-bold text-xl">
            <Sprout className="w-7 h-7 text-krishi-200" />
            <span>KrishiSahayak</span>
          </Link>

          {/* Desktop Navigation */}
          <div className="hidden md:flex items-center gap-6">
            <Link to="/" className={`hover:text-krishi-200 transition ${isActive('/') ? 'text-krishi-200 font-semibold' : ''}`}>
              {t('nav.home')}
            </Link>
            <Link to="/predict" className={`hover:text-krishi-200 transition ${isActive('/predict') ? 'text-krishi-200 font-semibold' : ''}`}>
              {t('nav.predict')}
            </Link>
            <Link to="/chatbot" className={`hover:text-krishi-200 transition ${isActive('/chatbot') ? 'text-krishi-200 font-semibold' : ''}`}>
              {t('nav.chatbot')}
            </Link>
            {user && (
              <Link to="/dashboard" className={`hover:text-krishi-200 transition ${isActive('/dashboard') ? 'text-krishi-200 font-semibold' : ''}`}>
                {t('nav.dashboard')}
              </Link>
            )}

            {/* Language Switcher - Click based */}
            <div className="relative" ref={langRef}>
              <button
                onClick={() => setLangOpen(!langOpen)}
                className="flex items-center gap-1 hover:text-krishi-200 bg-krishi-800 px-2.5 py-1.5 rounded-lg transition"
              >
                <Globe className="w-4 h-4" />
                <span className="text-sm font-medium">{currentLang.toUpperCase()}</span>
                <ChevronDown className={`w-3 h-3 transition-transform ${langOpen ? 'rotate-180' : ''}`} />
              </button>
              {langOpen && (
                <div className="absolute right-0 top-10 bg-white text-gray-800 rounded-lg shadow-xl py-1 min-w-32 z-50 border border-gray-100">
                  {LANGUAGES.map(lang => (
                    <button
                      key={lang.code}
                      onClick={() => changeLanguage(lang.code)}
                      className={`block w-full text-left px-4 py-2.5 hover:bg-krishi-50 text-sm transition ${
                        currentLang === lang.code ? 'text-krishi-700 font-bold bg-krishi-50' : 'text-gray-700'
                      }`}
                    >
                      <span className="mr-2">{lang.flag}</span>
                      {lang.label}
                      {currentLang === lang.code && <span className="ml-2 text-krishi-500">✓</span>}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Auth Buttons */}
            {user ? (
              <div className="flex items-center gap-3">
                <span className="text-krishi-200 text-sm">{user.name}</span>
                <button
                  onClick={logout}
                  className="bg-red-500 hover:bg-red-600 px-3 py-1.5 rounded-lg text-sm transition"
                >
                  {t('nav.logout')}
                </button>
              </div>
            ) : (
              <div className="flex gap-2">
                <Link to="/login" className="hover:text-krishi-200 text-sm">{t('nav.login')}</Link>
                <Link to="/register" className="bg-krishi-500 hover:bg-krishi-400 px-3 py-1.5 rounded-lg text-sm transition">
                  {t('nav.register')}
                </Link>
              </div>
            )}
          </div>

          {/* Mobile menu toggle */}
          <button className="md:hidden" onClick={() => setMenuOpen(!menuOpen)}>
            {menuOpen ? <X /> : <Menu />}
          </button>
        </div>

        {/* Mobile Menu */}
        {menuOpen && (
          <div className="md:hidden pb-4 space-y-2">
            <Link to="/" onClick={() => setMenuOpen(false)} className="block py-2">{t('nav.home')}</Link>
            <Link to="/predict" onClick={() => setMenuOpen(false)} className="block py-2">{t('nav.predict')}</Link>
            <Link to="/chatbot" onClick={() => setMenuOpen(false)} className="block py-2">{t('nav.chatbot')}</Link>
            {user && <Link to="/dashboard" onClick={() => setMenuOpen(false)} className="block py-2">{t('nav.dashboard')}</Link>}
            <div className="flex gap-2 pt-2">
              {LANGUAGES.map(lang => (
                <button key={lang.code} onClick={() => { changeLanguage(lang.code); setMenuOpen(false); }}
                  className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
                    currentLang === lang.code ? 'bg-krishi-500 text-white' : 'bg-krishi-800 text-krishi-200 hover:bg-krishi-600'
                  }`}>
                  {lang.label}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </nav>
  )
}
