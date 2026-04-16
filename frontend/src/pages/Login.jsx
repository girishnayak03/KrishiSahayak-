import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'
import { Loader, Sprout } from 'lucide-react'

export default function Login() {
  const { t } = useTranslation()
  const { login } = useAuth()
  const navigate = useNavigate()
  const { showToast } = useToast()
  const [form, setForm] = useState({ email: '', password: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      await login(form.email, form.password)
      showToast(t('auth.login_success') || 'Login successful!', 'success')
      navigate('/dashboard')
    } catch (err) {
      const msg = err.response?.data?.error || err.response?.data?.message || 'Invalid email or password'
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-krishi-50 flex items-center justify-center px-4">
      <div className="bg-white rounded-2xl shadow-xl p-8 w-full max-w-md">
        <div className="text-center mb-6">
          <Sprout className="w-12 h-12 text-krishi-600 mx-auto mb-2" />
          <h1 className="text-2xl font-bold text-gray-800">{t('auth.login_title')}</h1>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('auth.email')}</label>
            <input type="email" value={form.email} onChange={e => setForm(p => ({ ...p, email: e.target.value }))}
              required className="w-full border rounded-lg px-3 py-2 focus:ring-2 focus:ring-krishi-500 focus:outline-none" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('auth.password')}</label>
            <input type="password" value={form.password} onChange={e => setForm(p => ({ ...p, password: e.target.value }))}
              required className="w-full border rounded-lg px-3 py-2 focus:ring-2 focus:ring-krishi-500 focus:outline-none" />
          </div>

          {error && <p className="text-red-600 text-sm bg-red-50 p-2 rounded">{error}</p>}

          <button type="submit" disabled={loading}
            className="w-full bg-krishi-600 text-white font-bold py-3 rounded-xl hover:bg-krishi-700 disabled:opacity-50 transition flex items-center justify-center gap-2">
            {loading ? <Loader className="w-4 h-4 animate-spin" /> : null}
            {t('auth.login_btn')}
          </button>
        </form>

        <p className="text-center text-sm text-gray-500 mt-4">
          {t('auth.no_account')}{' '}
          <Link to="/register" className="text-krishi-600 font-semibold hover:underline">
            {t('nav.register')}
          </Link>
        </p>
      </div>
    </div>
  )
}
