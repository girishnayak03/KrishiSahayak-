/**
 * CropCard - Displays a single crop recommendation with SHAP explanations and seed varieties
 */
import { useTranslation } from 'react-i18next'
import { ChevronDown, ChevronUp, Droplets, Clock, TrendingUp, Brain, Leaf, Sprout, Zap, Shield, MapPin } from 'lucide-react'
import { useState } from 'react'

const VARIETY_META = {
  hybrid: { label: 'Hybrid', labelHi: 'हाइब्रिड', labelMr: 'संकरित', icon: <Zap className="w-3.5 h-3.5 text-yellow-600" />, color: 'bg-yellow-50 border-yellow-200', badge: 'text-yellow-700 bg-yellow-100' },
  organic: { label: 'Organic', labelHi: 'जैविक', labelMr: 'सेंद्रिय', icon: <Leaf className="w-3.5 h-3.5 text-green-600" />, color: 'bg-green-50 border-green-200', badge: 'text-green-700 bg-green-100' },
  high_yield: { label: 'High Yield', labelHi: 'उच्च उपज', labelMr: 'जास्त उत्पादन', icon: <TrendingUp className="w-3.5 h-3.5 text-blue-600" />, color: 'bg-blue-50 border-blue-200', badge: 'text-blue-700 bg-blue-100' },
  drought_resistant: { label: 'Drought Resistant', labelHi: 'सूखा प्रतिरोधी', labelMr: 'दुष्काळ प्रतिरोधक', icon: <Shield className="w-3.5 h-3.5 text-orange-600" />, color: 'bg-orange-50 border-orange-200', badge: 'text-orange-700 bg-orange-100' },
  region_specific: { label: 'Region Specific', labelHi: 'क्षेत्र विशिष्ट', labelMr: 'प्रदेश विशिष्ट', icon: <MapPin className="w-3.5 h-3.5 text-purple-600" />, color: 'bg-purple-50 border-purple-200', badge: 'text-purple-700 bg-purple-100' },
}

export default function CropCard({ crop, rank }) {
  const { t, i18n } = useTranslation()
  const [expanded, setExpanded] = useState(rank === 1)
  const [showVarieties, setShowVarieties] = useState(false)

  const rankColors = {
    1: 'border-yellow-400 bg-yellow-50',
    2: 'border-gray-300 bg-gray-50',
    3: 'border-amber-600 bg-amber-50',
  }

  const rankBadge = { 1: '🥇', 2: '🥈', 3: '🥉' }

  const confidenceColor = crop.confidence >= 70
    ? 'bg-krishi-500'
    : crop.confidence >= 50
      ? 'bg-yellow-500'
      : 'bg-orange-500'

  const getVarietyLabel = (key) => {
    const meta = VARIETY_META[key]
    if (!meta) return key
    if (i18n.language === 'hi') return meta.labelHi
    if (i18n.language === 'mr') return meta.labelMr
    return meta.label
  }

  return (
    <div className={`border-2 rounded-xl overflow-hidden shadow-md transition-all ${rankColors[rank] || 'border-gray-200 bg-white'}`}>
      {/* Header */}
      <div
        className="flex items-center justify-between p-4 cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3">
          <span className="text-3xl">{crop.emoji || '🌱'}</span>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg">{rankBadge[rank]}</span>
              <h3 className="text-xl font-bold text-gray-800">{crop.crop}</h3>
            </div>
            <div className="flex items-center gap-2 mt-1">
              <div className="w-32 bg-gray-200 rounded-full h-2">
                <div
                  className={`h-2 rounded-full ${confidenceColor} transition-all duration-500`}
                  style={{ width: `${crop.confidence}%` }}
                />
              </div>
              <span className="text-sm font-semibold text-gray-600">{crop.confidence}%</span>
            </div>
          </div>
        </div>
        {expanded ? <ChevronUp className="text-gray-500" /> : <ChevronDown className="text-gray-500" />}
      </div>

      {/* Expanded Details */}
      {expanded && (
        <div className="px-4 pb-4 space-y-3 animate-fade-in">
          {/* Quick info row */}
          <div className="grid grid-cols-3 gap-3">
            <div className="bg-white rounded-lg p-2 text-center shadow-sm">
              <Clock className="w-4 h-4 text-krishi-600 mx-auto mb-1" />
              <p className="text-xs text-gray-500">{t('predict.duration')}</p>
              <p className="text-sm font-semibold">{crop.duration_days} {t('predict.days') || 'days'}</p>
            </div>
            <div className="bg-white rounded-lg p-2 text-center shadow-sm">
              <Droplets className="w-4 h-4 text-blue-500 mx-auto mb-1" />
              <p className="text-xs text-gray-500">{t('predict.water_need')}</p>
              <p className="text-sm font-semibold">{crop.water_need}</p>
            </div>
            <div className="bg-white rounded-lg p-2 text-center shadow-sm">
              <TrendingUp className="w-4 h-4 text-green-600 mx-auto mb-1" />
              <p className="text-xs text-gray-500">{t('predict.price')}</p>
              <p className="text-xs font-semibold">{crop.market_price_range}</p>
            </div>
          </div>

          {/* SHAP Explanations */}
          {crop.explanations?.length > 0 && (
            <div className="bg-white rounded-lg p-3 shadow-sm">
              <p className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-1">
                <Brain className="w-4 h-4 text-purple-600" />
                {t('predict.why_crop') || 'Why this crop? (AI Explanation)'}
              </p>
              <div className="space-y-1.5">
                {crop.explanations.map((exp, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs">
                    <span className={`w-2 h-2 rounded-full ${exp.direction === 'positive' ? 'bg-green-500' : 'bg-red-400'}`} />
                    <span className="text-gray-700 font-medium">{exp.feature}</span>
                    <div className="flex-1 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full ${exp.direction === 'positive' ? 'bg-green-400' : 'bg-red-300'}`}
                        style={{ width: `${Math.min(Math.abs(exp.impact) * 200, 100)}%` }}
                      />
                    </div>
                    <span className={`font-mono ${exp.direction === 'positive' ? 'text-green-600' : 'text-red-500'}`}>
                      {exp.direction === 'positive' ? '+' : ''}{exp.impact.toFixed(3)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Season */}
          <div className="bg-white rounded-lg p-3 shadow-sm">
            <p className="text-sm font-medium text-gray-600">
              {t('predict.season') || 'Season'}: <span className="text-krishi-700 font-semibold">{crop.season}</span>
            </p>
          </div>

          {/* Growth stages */}
          {crop.growth_stages?.length > 0 && (
            <div className="bg-white rounded-lg p-3 shadow-sm">
              <p className="text-sm font-semibold text-gray-700 mb-2">{t('predict.growth_stages') || 'Growth Stages'}</p>
              <div className="flex flex-wrap gap-1">
                {crop.growth_stages.map((stage, i) => (
                  <span key={i} className="text-xs bg-krishi-100 text-krishi-800 px-2 py-1 rounded-full">
                    {i + 1}. {stage}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Condition-Based Variety Recommendations */}
          {crop.recommended_varieties?.length > 0 && (
            <div className="bg-white rounded-lg p-3 shadow-sm">
              <button
                type="button"
                onClick={() => setShowVarieties(!showVarieties)}
                className="w-full flex items-center justify-between text-sm font-semibold text-gray-700"
              >
                <span className="flex items-center gap-1.5">
                  <Sprout className="w-4 h-4 text-krishi-600" />
                  {t('predict.best_varieties') || `Best ${crop.crop} Varieties for Your Conditions`}
                </span>
                {showVarieties ? <ChevronUp className="w-4 h-4 text-gray-400" /> : <ChevronDown className="w-4 h-4 text-gray-400" />}
              </button>

              {showVarieties && (
                <div className="mt-3 space-y-2.5">
                  {crop.recommended_varieties.map((v, i) => {
                    const meta = VARIETY_META[v.variety_type] || {}
                    const scoreColor = v.suitability_score >= 80
                      ? 'text-green-700 bg-green-100'
                      : v.suitability_score >= 60
                        ? 'text-yellow-700 bg-yellow-100'
                        : 'text-orange-700 bg-orange-100'
                    return (
                      <div key={i} className={`border rounded-lg p-3 ${meta.color || 'bg-gray-50 border-gray-200'}`}>
                        <div className="flex items-center justify-between mb-1.5">
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-bold text-gray-500">#{i + 1}</span>
                            {meta.icon}
                            <span className={`text-xs font-bold px-1.5 py-0.5 rounded ${meta.badge || 'text-gray-700 bg-gray-100'}`}>
                              {getVarietyLabel(v.variety_type)}
                            </span>
                          </div>
                          <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${scoreColor}`}>
                            {v.suitability_score}% {t('predict.match') || 'match'}
                          </span>
                        </div>
                        <p className="text-sm font-semibold text-gray-800">{v.variety}</p>
                        <div className="flex items-center gap-3 mt-1">
                          <span className="text-xs text-krishi-700 font-medium">
                            {t('predict.yield') || 'Yield'}: {v.yield_potential}
                          </span>
                        </div>
                        {/* Suitability bar */}
                        <div className="w-full bg-gray-200 rounded-full h-1.5 mt-2">
                          <div
                            className={`h-1.5 rounded-full transition-all duration-500 ${
                              v.suitability_score >= 80 ? 'bg-green-500' : v.suitability_score >= 60 ? 'bg-yellow-500' : 'bg-orange-500'
                            }`}
                            style={{ width: `${v.suitability_score}%` }}
                          />
                        </div>
                        {/* Reason */}
                        {v.reason_text && (
                          <p className="text-xs text-gray-600 mt-2 italic">
                            {v.reason_text}
                          </p>
                        )}
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          )}

          {/* Fallback: Static Seed Varieties (when condition-based not available) */}
          {!crop.recommended_varieties?.length && crop.seed_varieties && (
            <div className="bg-white rounded-lg p-3 shadow-sm">
              <button
                type="button"
                onClick={() => setShowVarieties(!showVarieties)}
                className="w-full flex items-center justify-between text-sm font-semibold text-gray-700"
              >
                <span className="flex items-center gap-1.5">
                  <Sprout className="w-4 h-4 text-krishi-600" />
                  {t('predict.seed_varieties') || 'Recommended Seed Varieties'}
                </span>
                {showVarieties ? <ChevronUp className="w-4 h-4 text-gray-400" /> : <ChevronDown className="w-4 h-4 text-gray-400" />}
              </button>

              {showVarieties && (
                <div className="mt-3 space-y-2">
                  {Object.entries(crop.seed_varieties).map(([key, variety]) => {
                    const meta = VARIETY_META[key] || {}
                    return (
                      <div key={key} className={`border rounded-lg p-2.5 ${meta.color || 'bg-gray-50 border-gray-200'}`}>
                        <div className="flex items-center gap-2 mb-1">
                          {meta.icon}
                          <span className="text-xs font-bold text-gray-700 uppercase tracking-wide">
                            {getVarietyLabel(key)}
                          </span>
                        </div>
                        <p className="text-sm font-semibold text-gray-800">{variety.name}</p>
                        <div className="flex items-center gap-3 mt-1">
                          <span className="text-xs text-krishi-700 font-medium">{t('predict.yield') || 'Yield'}: {variety.yield}</span>
                        </div>
                        <p className="text-xs text-gray-600 mt-1">{variety.notes}</p>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          )}

          {/* Tips */}
          {crop.tips && (
            <div className="bg-krishi-50 border border-krishi-200 rounded-lg p-3">
              <p className="text-sm text-krishi-800">
                <span className="font-semibold">{t('predict.tip') || 'Tip'}:</span> {crop.tips}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
