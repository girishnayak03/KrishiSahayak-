import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Loader, FlaskConical, CloudRain, MapPin, Locate, Cloud, Wind, Thermometer } from 'lucide-react'
import CropCard from '../components/CropCard'
import ImageUpload from '../components/ImageUpload'
import { useToast } from '../components/Toast'
import { predictionApi, weatherApi } from '../utils/api'

const InputField = ({ name, label, min, max, step = '0.1', placeholder, value, onChange, disabled }) => (
  <div>
    <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
    <input
      type="number"
      name={name}
      value={value}
      onChange={onChange}
      min={min} max={max} step={step}
      placeholder={placeholder || `${min} - ${max}`}
      required
      disabled={disabled}
      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-krishi-500 focus:border-transparent disabled:bg-gray-100 disabled:text-gray-500"
    />
  </div>
)

const MAHARASHTRA_DISTRICTS = [
  "Ahmednagar","Akola","Amravati","Aurangabad","Beed","Bhandara","Buldhana",
  "Chandrapur","Dhule","Gadchiroli","Gondia","Hingoli","Jalgaon","Jalna",
  "Kolhapur","Latur","Mumbai","Nagpur","Nanded","Nandurbar","Nashik",
  "Osmanabad","Palghar","Parbhani","Pune","Raigad","Ratnagiri","Sangli",
  "Satara","Sindhudurg","Solapur","Thane","Wardha","Washim","Yavatmal"
]

const DEFAULT_FORM = {
  N: '', P: '', K: '', pH: '', temperature: '', humidity: '', rainfall: '', district: ''
}

export default function Prediction() {
  const { t } = useTranslation()
  const [form, setForm] = useState(DEFAULT_FORM)
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)
  const [error, setError] = useState('')
  const [weatherData, setWeatherData] = useState(null)
  const [weatherLoading, setWeatherLoading] = useState(false)
  const [locationLoading, setLocationLoading] = useState(false)
  const [locationError, setLocationError] = useState('')
  const { showToast } = useToast()

  const handleChange = (e) => {
    setForm(prev => ({ ...prev, [e.target.name]: e.target.value }))
  }

  // Called when OCR extracts soil data from image
  const handleOcrExtracted = (data) => {
    setForm(prev => ({
      ...prev,
      N: data.N?.toString() || prev.N,
      P: data.P?.toString() || prev.P,
      K: data.K?.toString() || prev.K,
      pH: data.pH?.toString() || prev.pH,
    }))
  }

  // Fetch weather when district changes
  const fetchWeatherForDistrict = async (district) => {
    if (!district) return
    setWeatherLoading(true)
    try {
      const res = await weatherApi.getByDistrict(district)
      const w = res.data
      setWeatherData(w)
      setForm(prev => ({
        ...prev,
        temperature: w.temperature?.toString() || prev.temperature,
        humidity: w.humidity?.toString() || prev.humidity,
        rainfall: w.rainfall?.toString() || prev.rainfall,
      }))
    } catch {
      // Silent fail - user can enter manually
    } finally {
      setWeatherLoading(false)
    }
  }

  // Auto-fetch weather when district is selected
  useEffect(() => {
    if (form.district) {
      fetchWeatherForDistrict(form.district)
    }
  }, [form.district])

  // GPS Location Detection
  const detectLocation = () => {
    if (!navigator.geolocation) {
      setLocationError(t('predict.location_unsupported') || 'Geolocation not supported by your browser')
      return
    }

    setLocationLoading(true)
    setLocationError('')

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        try {
          const { latitude, longitude } = position.coords
          const res = await weatherApi.getByCoords(latitude, longitude)
          const w = res.data
          setWeatherData(w)
          setForm(prev => ({
            ...prev,
            district: w.district || prev.district,
            temperature: w.temperature?.toString() || prev.temperature,
            humidity: w.humidity?.toString() || prev.humidity,
            rainfall: w.rainfall?.toString() || prev.rainfall,
          }))
        } catch {
          setLocationError(t('predict.location_weather_fail') || 'Could not fetch weather for your location')
        } finally {
          setLocationLoading(false)
        }
      },
      (err) => {
        setLocationLoading(false)
        if (err.code === 1) {
          setLocationError(t('predict.location_denied') || 'Location permission denied. Please select district manually.')
        } else {
          setLocationError(t('predict.location_fail') || 'Could not detect location. Please select district manually.')
        }
      },
      { enableHighAccuracy: true, timeout: 10000 }
    )
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResults(null)

    try {
      const response = await predictionApi.predict({
        N: parseFloat(form.N),
        P: parseFloat(form.P),
        K: parseFloat(form.K),
        pH: parseFloat(form.pH),
        temperature: parseFloat(form.temperature),
        humidity: parseFloat(form.humidity),
        rainfall: parseFloat(form.rainfall),
        district: form.district,
      })
      setResults(response.data)
      showToast(t('predict.success') || 'Crop recommendations ready!', 'success')
    } catch (err) {
      const msg = err.response?.data?.error || err.response?.data?.detail || t('predict.error_generic') || 'Failed to get recommendations. Please try again.'
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-krishi-800">{t('predict.title')}</h1>
        <p className="text-gray-600 mt-2">{t('predict.subtitle')}</p>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        {/* Form */}
        <div className="bg-white rounded-2xl shadow-lg p-6">
          {/* Location Detection */}
          <div className="mb-4">
            <button
              type="button"
              onClick={detectLocation}
              disabled={locationLoading}
              className="w-full flex items-center justify-center gap-2 bg-blue-50 border border-blue-200 text-blue-700 font-medium py-2.5 rounded-xl hover:bg-blue-100 disabled:opacity-50 transition"
            >
              {locationLoading ? (
                <><Loader className="w-4 h-4 animate-spin" /> {t('predict.detecting_location') || 'Detecting location...'}</>
              ) : (
                <><Locate className="w-4 h-4" /> {t('predict.detect_location') || 'Detect My Location & Weather'}</>
              )}
            </button>
            {locationError && (
              <p className="text-xs text-red-600 mt-1 text-center">{locationError}</p>
            )}
          </div>

          {/* Weather Card */}
          {weatherData && (
            <div className="mb-4 bg-gradient-to-r from-blue-50 to-sky-50 border border-blue-200 rounded-xl p-3">
              <div className="flex items-center gap-2 mb-2">
                <Cloud className="w-4 h-4 text-blue-600" />
                <span className="text-sm font-semibold text-blue-800">
                  {t('predict.current_weather') || 'Current Weather'} — {weatherData.district}
                </span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div>
                  <Thermometer className="w-3.5 h-3.5 text-red-500 mx-auto" />
                  <p className="text-xs text-gray-500">{t('predict.temperature')}</p>
                  <p className="text-sm font-bold text-gray-800">{weatherData.temperature}°C</p>
                </div>
                <div>
                  <CloudRain className="w-3.5 h-3.5 text-blue-500 mx-auto" />
                  <p className="text-xs text-gray-500">{t('predict.humidity')}</p>
                  <p className="text-sm font-bold text-gray-800">{weatherData.humidity}%</p>
                </div>
                <div>
                  <Wind className="w-3.5 h-3.5 text-gray-500 mx-auto" />
                  <p className="text-xs text-gray-500">{t('predict.wind') || 'Wind'}</p>
                  <p className="text-sm font-bold text-gray-800">{weatherData.wind_speed} km/h</p>
                </div>
              </div>
              <p className="text-xs text-center text-blue-600 mt-1">{weatherData.weather_description}</p>
            </div>
          )}

          {/* Soil Image Upload */}
          <div className="mb-6">
            <ImageUpload onExtracted={handleOcrExtracted} />
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Soil Nutrients */}
            <div>
              <h2 className="text-lg font-semibold text-gray-700 mb-3 flex items-center gap-2">
                <FlaskConical className="w-5 h-5 text-krishi-600" />
                {t('predict.soil_section')}
              </h2>
              <div className="grid grid-cols-3 gap-3">
                <InputField name="N" label={t('predict.nitrogen')} min="0" max="300" value={form.N} onChange={handleChange} />
                <InputField name="P" label={t('predict.phosphorus')} min="0" max="200" value={form.P} onChange={handleChange} />
                <InputField name="K" label={t('predict.potassium')} min="0" max="300" value={form.K} onChange={handleChange} />
              </div>
              <div className="mt-3">
                <InputField name="pH" label={t('predict.ph')} min="3" max="10" step="0.1" value={form.pH} onChange={handleChange} />
              </div>
            </div>

            {/* Climate */}
            <div>
              <h2 className="text-lg font-semibold text-gray-700 mb-3 flex items-center gap-2">
                <CloudRain className="w-5 h-5 text-blue-500" />
                {t('predict.climate_section')}
                {weatherLoading && <Loader className="w-4 h-4 animate-spin text-blue-400" />}
              </h2>
              <div className="grid grid-cols-3 gap-3">
                <InputField name="temperature" label={t('predict.temperature')} min="5" max="50" value={form.temperature} onChange={handleChange} />
                <InputField name="humidity" label={t('predict.humidity')} min="10" max="100" value={form.humidity} onChange={handleChange} />
                <InputField name="rainfall" label={t('predict.rainfall')} min="50" max="5000" step="10" value={form.rainfall} onChange={handleChange} />
              </div>
              {weatherData && (
                <p className="text-xs text-blue-600 mt-1">
                  {t('predict.weather_auto') || 'Climate data auto-filled from current weather. You can adjust values.'}
                </p>
              )}
            </div>

            {/* District */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1 flex items-center gap-1">
                <MapPin className="w-4 h-4 text-red-500" />
                {t('predict.district')}
              </label>
              <select
                name="district"
                value={form.district}
                onChange={handleChange}
                required
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-krishi-500"
              >
                <option value="">{t('predict.district')}</option>
                {MAHARASHTRA_DISTRICTS.map(d => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-krishi-600 text-white font-bold py-3 rounded-xl hover:bg-krishi-700 disabled:opacity-50 transition flex items-center justify-center gap-2"
            >
              {loading ? (
                <><Loader className="w-5 h-5 animate-spin" /> {t('predict.loading')}</>
              ) : (
                <>{t('predict.submit')}</>
              )}
            </button>
          </form>

          {error && (
            <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
              {error}
            </div>
          )}
        </div>

        {/* Results */}
        <div>
          {results ? (
            <div className="animate-slide-up">
              <h2 className="text-xl font-bold text-gray-800 mb-4">
                {t('predict.results_title')} — {results.district}
              </h2>
              <div className="space-y-4">
                {results.predictions?.map((crop, i) => (
                  <CropCard key={crop.crop} crop={crop} rank={i + 1} />
                ))}
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-gray-400 py-20">
              <span className="text-6xl mb-4">🌿</span>
              <p className="text-lg">{t('predict.empty_title') || 'Fill the form to get crop recommendations'}</p>
              <p className="text-sm mt-2">{t('predict.empty_subtitle') || 'Enter soil data from your Soil Health Card'}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
