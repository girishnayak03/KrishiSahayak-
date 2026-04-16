/**
 * ImageUpload Component
 * Handles soil report image upload and OCR extraction.
 * Works with or without Gemini API key.
 */

import { useState, useRef } from 'react'
import { Upload, Loader, CheckCircle, AlertCircle, Info } from 'lucide-react'
import { predictionApi } from '../utils/api'
import { useTranslation } from 'react-i18next'

export default function ImageUpload({ onExtracted }) {
  const { t } = useTranslation()
  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState(null) // 'success' | 'manual' | 'error' | null
  const [statusMessage, setStatusMessage] = useState('')
  const [preview, setPreview] = useState(null)
  const fileRef = useRef(null)

  const handleFile = async (file) => {
    if (!file) return

    // Show preview
    const reader = new FileReader()
    reader.onload = (e) => setPreview(e.target.result)
    reader.readAsDataURL(file)

    // Call OCR API
    setLoading(true)
    setStatus(null)
    setStatusMessage('')

    try {
      const response = await predictionApi.extractSoilData(file)
      const data = response.data

      if (data.confidence > 0.3 && (data.N || data.P || data.K || data.pH)) {
        // AI successfully extracted values
        onExtracted(data)
        setStatus('success')
        setStatusMessage(t('predict.ocr_success') || 'Values extracted successfully!')
      } else if (data.extraction_notes) {
        // Offline mode or low confidence - show the message
        setStatus('manual')
        setStatusMessage(data.extraction_notes)
      } else {
        setStatus('manual')
        setStatusMessage(t('predict.ocr_manual') || 'Could not extract values. Please enter them manually.')
      }
    } catch (error) {
      setStatus('error')
      setStatusMessage(t('predict.ocr_error') || 'Upload failed. Please enter values manually.')
    } finally {
      setLoading(false)
    }
  }

  const resetUpload = () => {
    setPreview(null)
    setStatus(null)
    setStatusMessage('')
    if (fileRef.current) fileRef.current.value = ''
  }

  return (
    <div className="border-2 border-dashed border-krishi-300 rounded-xl p-4 bg-krishi-50 text-center">
      <input
        ref={fileRef}
        type="file"
        accept="image/*"
        className="hidden"
        onChange={(e) => handleFile(e.target.files[0])}
      />

      {preview ? (
        <div className="space-y-2">
          <img src={preview} alt="Soil report" className="max-h-32 mx-auto rounded" />
          {loading && (
            <div className="flex items-center justify-center gap-2 text-krishi-700">
              <Loader className="w-4 h-4 animate-spin" />
              <span className="text-sm">{t('predict.ocr_loading') || 'Analyzing soil report...'}</span>
            </div>
          )}
          {status === 'success' && (
            <div className="flex items-center justify-center gap-2 text-green-700">
              <CheckCircle className="w-4 h-4" />
              <span className="text-sm">{statusMessage}</span>
            </div>
          )}
          {status === 'manual' && (
            <div className="flex items-center justify-center gap-2 text-blue-600">
              <Info className="w-4 h-4" />
              <span className="text-sm">{statusMessage}</span>
            </div>
          )}
          {status === 'error' && (
            <div className="flex items-center justify-center gap-2 text-red-600">
              <AlertCircle className="w-4 h-4" />
              <span className="text-sm">{statusMessage}</span>
            </div>
          )}
          {!loading && (
            <button
              type="button"
              onClick={resetUpload}
              className="text-xs text-gray-500 underline hover:text-gray-700"
            >
              {t('predict.upload_another') || 'Upload another image'}
            </button>
          )}
        </div>
      ) : (
        <button
          type="button"
          onClick={() => fileRef.current?.click()}
          className="flex flex-col items-center gap-2 w-full hover:text-krishi-700"
        >
          <Upload className="w-8 h-8 text-krishi-400" />
          <span className="text-sm font-medium text-krishi-700">{t('predict.upload_soil')}</span>
          <span className="text-xs text-gray-500">{t('predict.upload_hint')}</span>
        </button>
      )}
    </div>
  )
}
