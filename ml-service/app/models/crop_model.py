"""
KrishiSahayak - Model Loader with SHAP Explainability
Loads trained model and provides prediction interface with feature explanations.
"""

import pickle
import json
import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

# Try to import SHAP
try:
    import shap
    SHAP_AVAILABLE = True
    logger.info("SHAP available for explainability")
except ImportError:
    SHAP_AVAILABLE = False
    logger.warning("SHAP not installed. Predictions will work without explanations.")

# ── Crop metadata ──────────────────────────────────────────────────
CROP_INFO: Dict[str, Dict] = {
    "Rice": {
        "emoji": "🌾", "season": "Kharif (June-November)", "duration_days": 100,
        "water_need": "High", "market_price_range": "₹1800-2200/quintal",
        "growth_stages": ["Germination (0-7d)", "Seedling (7-25d)", "Tillering (25-65d)", "Heading (65-90d)", "Maturity (90-110d)"],
        "tips": "Requires standing water. Transplant when seedlings are 25-30 days old.",
        "image_url": "/images/crops/rice.jpg",
    },
    "Wheat": {
        "emoji": "🌿", "season": "Rabi (November-March)", "duration_days": 110,
        "water_need": "Medium", "market_price_range": "₹2015-2400/quintal",
        "growth_stages": ["Germination (0-8d)", "Tillering (8-35d)", "Jointing (35-65d)", "Heading (65-90d)", "Grain Fill (90-110d)"],
        "tips": "Sow in well-drained loamy soil. Irrigate 6 times at critical stages.",
        "image_url": "/images/crops/wheat.jpg",
    },
    "Cotton": {
        "emoji": "🌼", "season": "Kharif (May-December)", "duration_days": 180,
        "water_need": "Medium", "market_price_range": "₹6000-7500/quintal",
        "growth_stages": ["Germination (0-10d)", "Vegetative (10-50d)", "Flowering (50-90d)", "Boll Formation (90-140d)", "Harvest (140-180d)"],
        "tips": "Maharashtra's most important cash crop. Spray for bollworm regularly.",
        "image_url": "/images/crops/cotton.jpg",
    },
    "Sugarcane": {
        "emoji": "🎋", "season": "Year-round (12-18 months)", "duration_days": 365,
        "water_need": "Very High", "market_price_range": "₹3000-3500/tonne",
        "growth_stages": ["Germination (0-30d)", "Tillering (30-90d)", "Grand Growth (90-270d)", "Maturation (270-365d)"],
        "tips": "Maharashtra is India's largest sugarcane producer. Drip irrigation saves 40% water.",
        "image_url": "/images/crops/sugarcane.jpg",
    },
    "Soybean": {
        "emoji": "🟡", "season": "Kharif (June-October)", "duration_days": 95,
        "water_need": "Medium", "market_price_range": "₹4000-5000/quintal",
        "growth_stages": ["Germination (0-7d)", "Vegetative (7-35d)", "Flowering (35-60d)", "Pod Fill (60-85d)", "Maturity (85-100d)"],
        "tips": "Maharashtra's most widely grown pulse. Fixes nitrogen - good for soil health.",
        "image_url": "/images/crops/soybean.jpg",
    },
    "Jowar": {
        "emoji": "🌿", "season": "Kharif & Rabi", "duration_days": 100,
        "water_need": "Low", "market_price_range": "₹2740-3000/quintal",
        "growth_stages": ["Germination (0-8d)", "Vegetative (8-40d)", "Heading (40-70d)", "Grain Fill (70-95d)"],
        "tips": "Drought tolerant. Maharashtra grows both Kharif and Rabi Jowar.",
        "image_url": "/images/crops/jowar.jpg",
    },
    "Bajra": {
        "emoji": "🌱", "season": "Kharif (June-September)", "duration_days": 85,
        "water_need": "Low", "market_price_range": "₹2350-2600/quintal",
        "growth_stages": ["Germination (0-7d)", "Vegetative (7-35d)", "Heading (35-70d)", "Maturity (70-90d)"],
        "tips": "Best for arid regions. Very drought resistant.",
        "image_url": "/images/crops/bajra.jpg",
    },
    "Maize": {
        "emoji": "🌽", "season": "Kharif (June-October)", "duration_days": 90,
        "water_need": "Medium", "market_price_range": "₹1962-2200/quintal",
        "growth_stages": ["Germination (0-7d)", "Vegetative (7-45d)", "Tasseling (45-65d)", "Grain Fill (65-85d)", "Maturity (85-100d)"],
        "tips": "High yield potential. Critical irrigation needed during tasseling.",
        "image_url": "/images/crops/maize.jpg",
    },
    "Tur": {
        "emoji": "🟤", "season": "Kharif (June-January)", "duration_days": 180,
        "water_need": "Low-Medium", "market_price_range": "₹7000-8500/quintal",
        "growth_stages": ["Germination (0-10d)", "Vegetative (10-80d)", "Flowering (80-130d)", "Pod Fill (130-160d)", "Maturity (160-180d)"],
        "tips": "Maharashtra's most important pulse. Intercrop with cotton or soybean.",
        "image_url": "/images/crops/tur.jpg",
    },
    "Gram": {
        "emoji": "🟡", "season": "Rabi (October-February)", "duration_days": 95,
        "water_need": "Low", "market_price_range": "₹5440-6500/quintal",
        "growth_stages": ["Germination (0-8d)", "Vegetative (8-35d)", "Flowering (35-60d)", "Pod Fill (60-85d)", "Maturity (85-100d)"],
        "tips": "Cool weather crop. Avoid waterlogged conditions.",
        "image_url": "/images/crops/gram.jpg",
    },
    "Onion": {
        "emoji": "🧅", "season": "Rabi & Kharif", "duration_days": 120,
        "water_need": "Medium", "market_price_range": "₹1000-3000/quintal (varies)",
        "growth_stages": ["Nursery (0-40d)", "Transplant-Bulbing (40-90d)", "Bulb Maturity (90-120d)"],
        "tips": "Nashik district produces 30% of India's onions. Stop irrigation 2 weeks before harvest.",
        "image_url": "/images/crops/onion.jpg",
    },
    "Tomato": {
        "emoji": "🍅", "season": "Year-round", "duration_days": 90,
        "water_need": "High", "market_price_range": "₹500-2000/quintal (varies)",
        "growth_stages": ["Nursery (0-30d)", "Vegetative (30-55d)", "Flowering (55-70d)", "Fruiting (70-90d)"],
        "tips": "Drip irrigation essential. Stake plants for better yield.",
        "image_url": "/images/crops/tomato.jpg",
    },
    "Mango": {
        "emoji": "🥭", "season": "Summer (March-June)", "duration_days": 120,
        "water_need": "Medium", "market_price_range": "₹4000-15000/quintal",
        "growth_stages": ["Flowering (Dec-Jan)", "Fruit Set (Jan-Feb)", "Development (Feb-May)", "Maturity (May-Jun)"],
        "tips": "Konkan region's Alphonso is world-famous. No irrigation during flowering.",
        "image_url": "/images/crops/mango.jpg",
    },
    "Grapes": {
        "emoji": "🍇", "season": "January-June", "duration_days": 180,
        "water_need": "Medium", "market_price_range": "₹3000-10000/quintal",
        "growth_stages": ["Pruning (Oct)", "Shoot Growth (Nov-Dec)", "Flowering (Dec-Jan)", "Berry Growth (Jan-Mar)", "Harvest (Feb-May)"],
        "tips": "Nashik is India's wine capital. Drip irrigation and training system are essential.",
        "image_url": "/images/crops/grapes.jpg",
    },
    "Orange": {
        "emoji": "🍊", "season": "November-January", "duration_days": 240,
        "water_need": "Medium", "market_price_range": "₹2000-5000/quintal",
        "growth_stages": ["Mrig Bahar (Jun-Jul)", "Vegetative (Jul-Oct)", "Flowering (Oct-Nov)", "Fruit Development (Nov-Jan)"],
        "tips": "Vidarbha (Nagpur) Oranges have GI Tag. Regular micronutrient spray essential.",
        "image_url": "/images/crops/orange.jpg",
    },
}

# ── Seed Variety Recommendations ──────────────────────────────────
SEED_VARIETIES: Dict[str, Dict] = {
    "Rice": {
        "hybrid": {"name": "Sahyadri-4 (KRH-4)", "yield": "50-55 q/ha", "notes": "High yield hybrid, suited for irrigated conditions"},
        "organic": {"name": "Indrayani", "yield": "30-35 q/ha", "notes": "Traditional aromatic variety, ideal for organic farming in Western Maharashtra"},
        "high_yield": {"name": "Phule Samruddhi", "yield": "55-60 q/ha", "notes": "Developed by MPKV Rahuri, blast resistant"},
        "drought_resistant": {"name": "Sahbhagi Dhan", "yield": "25-30 q/ha", "notes": "Drought tolerant, suitable for rainfed uplands"},
        "region_specific": {"name": "Ratnagiri-7", "yield": "35-40 q/ha", "notes": "Best for Konkan region, salt tolerant"},
    },
    "Wheat": {
        "hybrid": {"name": "MACS-6478", "yield": "45-50 q/ha", "notes": "High yield, rust resistant, recommended for Maharashtra"},
        "organic": {"name": "Lokwan", "yield": "25-30 q/ha", "notes": "Traditional Maharashtrian variety, excellent for chapati"},
        "high_yield": {"name": "NIAW-3170 (Phule Samadhan)", "yield": "50-55 q/ha", "notes": "Latest release from MPKV, very high yield"},
        "drought_resistant": {"name": "HD-2987", "yield": "30-35 q/ha", "notes": "Heat and drought tolerant, late sowing variety"},
        "region_specific": {"name": "NIAW-917 (Godavari)", "yield": "40-45 q/ha", "notes": "Suited for Nashik, Pune, Ahmednagar districts"},
    },
    "Cotton": {
        "hybrid": {"name": "Ajeet-155 BG-II", "yield": "20-25 q/ha", "notes": "Bollgard II hybrid, bollworm resistant"},
        "organic": {"name": "Suraj (Non-BT)", "yield": "12-15 q/ha", "notes": "Non-GMO desi cotton for organic farming"},
        "high_yield": {"name": "Rashi-773 BG-II", "yield": "25-30 q/ha", "notes": "Premium hybrid with excellent boll size"},
        "drought_resistant": {"name": "PKV Rajat (Bt)", "yield": "15-18 q/ha", "notes": "Developed for Vidarbha dryland conditions"},
        "region_specific": {"name": "NH-615 (Bt)", "yield": "18-22 q/ha", "notes": "Suited for Marathwada black cotton soil"},
    },
    "Sugarcane": {
        "hybrid": {"name": "CoM-0265", "yield": "120-140 t/ha", "notes": "Most popular variety in Maharashtra, high sugar recovery"},
        "organic": {"name": "Co-86032", "yield": "80-90 t/ha", "notes": "Suitable for organic with good ratoon performance"},
        "high_yield": {"name": "CoVSI-9805", "yield": "140-160 t/ha", "notes": "Super high yield, early maturing variety"},
        "drought_resistant": {"name": "Co-94012", "yield": "70-80 t/ha", "notes": "Drought tolerant, suitable for water-scarce areas"},
        "region_specific": {"name": "VSI-434", "yield": "100-120 t/ha", "notes": "Developed by VSI Pune for Western Maharashtra"},
    },
    "Soybean": {
        "hybrid": {"name": "MAUS-612", "yield": "25-30 q/ha", "notes": "High yield, early maturing hybrid"},
        "organic": {"name": "JS-335", "yield": "18-22 q/ha", "notes": "Most widely grown, good for organic systems"},
        "high_yield": {"name": "KDS-726 (Phule Sangam)", "yield": "30-35 q/ha", "notes": "Highest yield potential, YMV resistant"},
        "drought_resistant": {"name": "MAUS-71", "yield": "15-20 q/ha", "notes": "Drought tolerant, suitable for rainfed Marathwada"},
        "region_specific": {"name": "MAUS-158", "yield": "22-28 q/ha", "notes": "Recommended for Vidarbha and Marathwada"},
    },
    "Jowar": {
        "hybrid": {"name": "CSH-14", "yield": "40-45 q/ha", "notes": "Kharif hybrid, shoot fly tolerant"},
        "organic": {"name": "Maldandi (M-35-1)", "yield": "15-20 q/ha", "notes": "Traditional Rabi variety, excellent grain quality"},
        "high_yield": {"name": "Phule Vasudha", "yield": "35-40 q/ha", "notes": "High yield Rabi variety from MPKV"},
        "drought_resistant": {"name": "Phule Revati", "yield": "20-25 q/ha", "notes": "Extremely drought resistant, suited for scanty rainfall"},
        "region_specific": {"name": "Phule Yashoda", "yield": "30-35 q/ha", "notes": "Best for Marathwada and Solapur districts"},
    },
    "Bajra": {
        "hybrid": {"name": "Shraddha (ICTP-8203)", "yield": "25-30 q/ha", "notes": "Iron and zinc biofortified hybrid"},
        "organic": {"name": "ICMV-221", "yield": "15-18 q/ha", "notes": "Open-pollinated, good for organic low-input farming"},
        "high_yield": {"name": "86M86 (Pioneer)", "yield": "30-35 q/ha", "notes": "Highest yield commercial hybrid"},
        "drought_resistant": {"name": "Dhanshakti", "yield": "18-22 q/ha", "notes": "Highly drought tolerant, biofortified"},
        "region_specific": {"name": "Phule Mahashakti", "yield": "22-25 q/ha", "notes": "Developed for North Maharashtra dry zones"},
    },
    "Maize": {
        "hybrid": {"name": "NK-6240", "yield": "70-80 q/ha", "notes": "Single cross hybrid, very high yield potential"},
        "organic": {"name": "Rajendra Hybrid-1", "yield": "35-40 q/ha", "notes": "Suitable for organic Kharif season"},
        "high_yield": {"name": "DKC-9108", "yield": "80-90 q/ha", "notes": "Highest yield hybrid for irrigated conditions"},
        "drought_resistant": {"name": "African Tall", "yield": "25-30 q/ha", "notes": "Drought tolerant, dual purpose (grain + fodder)"},
        "region_specific": {"name": "Phule Maize-3 (HQPM-5)", "yield": "45-50 q/ha", "notes": "QPM variety for Maharashtra, high protein"},
    },
    "Tur": {
        "hybrid": {"name": "ICPH-2671", "yield": "25-30 q/ha", "notes": "World's first pigeonpea hybrid, high yield"},
        "organic": {"name": "Vipula (BDN-711)", "yield": "15-18 q/ha", "notes": "Traditional variety good for organic intercropping"},
        "high_yield": {"name": "BDN-716 (Rajeshwari)", "yield": "20-25 q/ha", "notes": "Wilt resistant, high yield"},
        "drought_resistant": {"name": "BSMR-736", "yield": "12-15 q/ha", "notes": "Short duration, escapes terminal drought"},
        "region_specific": {"name": "BDN-708 (Digvijay)", "yield": "18-22 q/ha", "notes": "Most popular in Marathwada region"},
    },
    "Gram": {
        "hybrid": {"name": "Phule Vikram", "yield": "22-25 q/ha", "notes": "Kabuli type, large grain, high market price"},
        "organic": {"name": "Vijay (Chafa)", "yield": "14-16 q/ha", "notes": "Traditional Desi variety, good for organic systems"},
        "high_yield": {"name": "JAKI-9218", "yield": "25-28 q/ha", "notes": "Very high yield, wilt resistant"},
        "drought_resistant": {"name": "Phule Vikrant", "yield": "15-18 q/ha", "notes": "Drought escaping, extra early maturity"},
        "region_specific": {"name": "Digvijay (BDNG-797)", "yield": "18-22 q/ha", "notes": "Recommended for Marathwada black soils"},
    },
    "Onion": {
        "hybrid": {"name": "Arka Kalyan", "yield": "300-350 q/ha", "notes": "High yield hybrid with good storage quality"},
        "organic": {"name": "Baswant-780", "yield": "200-250 q/ha", "notes": "Traditional Nashik variety, organic certified"},
        "high_yield": {"name": "Phule Samarth", "yield": "350-400 q/ha", "notes": "Highest yield variety from MPKV Rahuri"},
        "drought_resistant": {"name": "Agrifound Light Red", "yield": "200-250 q/ha", "notes": "Tolerant to moisture stress"},
        "region_specific": {"name": "N-2-4-1 (Nashik Red)", "yield": "250-300 q/ha", "notes": "Standard Nashik export quality onion"},
    },
    "Tomato": {
        "hybrid": {"name": "Arka Rakshak", "yield": "750-800 q/ha", "notes": "Triple disease resistant hybrid"},
        "organic": {"name": "Pusa Ruby", "yield": "300-350 q/ha", "notes": "Open-pollinated, good for organic kitchen gardens"},
        "high_yield": {"name": "Namdhari-524", "yield": "800-1000 q/ha", "notes": "Very high yield under protected cultivation"},
        "drought_resistant": {"name": "Arka Vikas", "yield": "350-400 q/ha", "notes": "Heat tolerant, suited for summer season"},
        "region_specific": {"name": "Phule Raja", "yield": "500-600 q/ha", "notes": "Developed for Maharashtra conditions"},
    },
    "Mango": {
        "hybrid": {"name": "Arka Aruna", "yield": "15-20 t/ha", "notes": "Regular bearing hybrid, good colour"},
        "organic": {"name": "Alphonso (Hapus)", "yield": "8-10 t/ha", "notes": "King of mangoes, Konkan GI tagged, premium organic"},
        "high_yield": {"name": "Kesar", "yield": "12-15 t/ha", "notes": "High yielding, excellent for processing"},
        "drought_resistant": {"name": "Totapuri", "yield": "15-20 t/ha", "notes": "Hardy variety, drought tolerant, processing grade"},
        "region_specific": {"name": "Ratna", "yield": "10-12 t/ha", "notes": "Cross of Alphonso x Neelum, suited for Konkan"},
    },
    "Grapes": {
        "hybrid": {"name": "Crimson Seedless", "yield": "25-30 t/ha", "notes": "Premium export variety, seedless red grapes"},
        "organic": {"name": "Bangalore Blue", "yield": "15-20 t/ha", "notes": "Hardy, disease resistant, organic wine grapes"},
        "high_yield": {"name": "Thompson Seedless (Tas-A-Ganesh)", "yield": "30-35 t/ha", "notes": "Highest yield, most common in Nashik"},
        "drought_resistant": {"name": "Sharad Seedless", "yield": "20-25 t/ha", "notes": "Good in water-limited conditions"},
        "region_specific": {"name": "Manjari Naveen", "yield": "25-30 t/ha", "notes": "Developed by NRCC Pune for Maharashtra climate"},
    },
    "Orange": {
        "hybrid": {"name": "Nucellar Nagpur Santra", "yield": "20-25 t/ha", "notes": "Virus-free seedlings, improved Nagpur Orange"},
        "organic": {"name": "Nagpur Santra (Local)", "yield": "12-15 t/ha", "notes": "Traditional GI tagged variety for organic"},
        "high_yield": {"name": "Mosambi (Sweet Lime)", "yield": "25-30 t/ha", "notes": "Higher yield citrus alternative"},
        "drought_resistant": {"name": "Kinnow Mandarin", "yield": "15-20 t/ha", "notes": "More drought tolerant than orange"},
        "region_specific": {"name": "Ambernath Nagpur Santra", "yield": "18-22 t/ha", "notes": "Selected for Vidarbha region specifically"},
    },
}


FEATURE_DISPLAY_NAMES = {
    "N": "Nitrogen (N)",
    "P": "Phosphorus (P)",
    "K": "Potassium (K)",
    "pH": "Soil pH",
    "temperature": "Temperature",
    "humidity": "Humidity",
    "rainfall": "Rainfall",
    "district_encoded": "District",
    "NPK_total": "NPK Total",
    "NP_ratio": "N/P Ratio",
    "NK_ratio": "N/K Ratio",
    "PK_ratio": "P/K Ratio",
    "temp_humidity": "Temp-Humidity Index",
    "rainfall_per_degree": "Rainfall per Degree",
}


class CropPredictor:
    """Singleton model loader and predictor with SHAP explainability."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._load_models()

    def _load_models(self):
        """Load all saved model files."""
        model_dir = Path("saved_models")

        if not (model_dir / "model.pkl").exists():
            logger.error("No trained model found at saved_models/model.pkl. Run training first.")
            raise FileNotFoundError(
                "Model not trained. Run: cd ml-service && python -m training.train_model"
            )

        try:
            with open(model_dir / "model.pkl", "rb") as f:
                self.model = pickle.load(f)

            with open(model_dir / "label_encoder.pkl", "rb") as f:
                self.label_encoder = pickle.load(f)

            with open(model_dir / "district_encoder.pkl", "rb") as f:
                self.district_encoder = pickle.load(f)

            with open(model_dir / "scaler.pkl", "rb") as f:
                self.scaler = pickle.load(f)

            with open(model_dir / "metadata.json", "r") as f:
                self.metadata = json.load(f)

            self.feature_cols = self.metadata["feature_columns"]
            logger.info(f"Model loaded: {self.metadata['model_name']} ({self.metadata['accuracy_pct']} accuracy)")

            # Initialize SHAP explainer
            self._shap_explainer = None
            if SHAP_AVAILABLE:
                try:
                    self._shap_explainer = shap.TreeExplainer(self.model)
                    logger.info("SHAP TreeExplainer initialized")
                except Exception as e:
                    logger.warning(f"Could not initialize SHAP explainer: {e}")

        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise

    def _engineer_features(self, N, P, K, pH, temperature, humidity, rainfall, district_encoded):
        """Apply same feature engineering as training."""
        NPK_total = N + P + K
        NP_ratio = N / (P + 1)
        NK_ratio = N / (K + 1)
        PK_ratio = P / (K + 1)
        temp_humidity = temperature * humidity / 100
        rainfall_per_degree = rainfall / (temperature + 1)

        return [
            N, P, K, pH, temperature, humidity, rainfall,
            district_encoded,
            NPK_total, NP_ratio, NK_ratio, PK_ratio,
            temp_humidity, rainfall_per_degree
        ]

    def predict(
        self,
        N: float, P: float, K: float,
        pH: float, temperature: float,
        humidity: float, rainfall: float,
        district: str,
        top_k: int = 3
    ) -> List[Dict]:
        """Predict top-k best crops with SHAP explanations."""

        # Encode district
        try:
            district_encoded = self.district_encoder.transform([district])[0]
        except ValueError:
            district_encoded = 0
            logger.warning(f"Unknown district: {district}, using default encoding")

        # Engineer features
        features = self._engineer_features(
            N, P, K, pH, temperature, humidity, rainfall, district_encoded
        )

        # Scale
        features_scaled = self.scaler.transform([features])
        features_df = pd.DataFrame(features_scaled, columns=self.feature_cols)

        # Predict probabilities
        probabilities = self.model.predict_proba(features_df)[0]

        # Compute SHAP values for explainability
        shap_explanations = {}
        if self._shap_explainer is not None:
            try:
                shap_values = self._shap_explainer.shap_values(features_df)
                # shap_values shape: (n_classes, n_samples, n_features) or (n_samples, n_features, n_classes)
                if isinstance(shap_values, list):
                    # One array per class
                    for class_idx in range(len(shap_values)):
                        crop_name = self.label_encoder.classes_[class_idx]
                        vals = shap_values[class_idx][0]
                        feature_impacts = []
                        for feat_idx in np.argsort(np.abs(vals))[::-1][:5]:
                            feature_impacts.append({
                                "feature": FEATURE_DISPLAY_NAMES.get(self.feature_cols[feat_idx], self.feature_cols[feat_idx]),
                                "impact": round(float(vals[feat_idx]), 4),
                                "direction": "positive" if vals[feat_idx] > 0 else "negative"
                            })
                        shap_explanations[crop_name] = feature_impacts
                else:
                    # ndarray: (n_samples, n_features, n_classes)
                    for class_idx in range(shap_values.shape[2] if shap_values.ndim == 3 else len(self.label_encoder.classes_)):
                        crop_name = self.label_encoder.classes_[class_idx]
                        vals = shap_values[0, :, class_idx] if shap_values.ndim == 3 else shap_values[0]
                        feature_impacts = []
                        for feat_idx in np.argsort(np.abs(vals))[::-1][:5]:
                            feature_impacts.append({
                                "feature": FEATURE_DISPLAY_NAMES.get(self.feature_cols[feat_idx], self.feature_cols[feat_idx]),
                                "impact": round(float(vals[feat_idx]), 4),
                                "direction": "positive" if vals[feat_idx] > 0 else "negative"
                            })
                        shap_explanations[crop_name] = feature_impacts
            except Exception as e:
                logger.warning(f"SHAP computation failed: {e}")

        # Build results
        top_indices = np.argsort(probabilities)[::-1][:top_k]
        results = []

        for idx in top_indices:
            crop_name = self.label_encoder.classes_[idx]
            confidence = float(probabilities[idx])
            crop_details = CROP_INFO.get(crop_name, {})

            result = {
                "crop": crop_name,
                "confidence": round(confidence * 100, 2),
                "emoji": crop_details.get("emoji", "🌱"),
                "season": crop_details.get("season", "Unknown"),
                "duration_days": crop_details.get("duration_days", 90),
                "water_need": crop_details.get("water_need", "Medium"),
                "market_price_range": crop_details.get("market_price_range", "N/A"),
                "growth_stages": crop_details.get("growth_stages", []),
                "tips": crop_details.get("tips", ""),
                "image_url": crop_details.get("image_url", "/images/crops/default.jpg"),
            }

            # Add SHAP explanations if available
            if crop_name in shap_explanations:
                result["explanations"] = shap_explanations[crop_name]

            # Add condition-based seed variety recommendations
            try:
                from app.models.variety_recommender import VarietyRecommender
                recommender = VarietyRecommender()
                variety_recs = recommender.recommend(
                    crop=crop_name,
                    temperature=temperature,
                    rainfall=rainfall,
                    pH=pH,
                    N=N, P=P, K=K,
                    humidity=humidity,
                    district=district,
                    top_k=3,
                )
                if variety_recs:
                    result["recommended_varieties"] = variety_recs
                else:
                    # Fallback to static varieties
                    if crop_name in SEED_VARIETIES:
                        result["seed_varieties"] = SEED_VARIETIES[crop_name]
            except Exception as e:
                logger.warning(f"Variety recommendation failed: {e}")
                if crop_name in SEED_VARIETIES:
                    result["seed_varieties"] = SEED_VARIETIES[crop_name]

            results.append(result)

        return results

    @property
    def supported_districts(self) -> List[str]:
        return list(self.district_encoder.classes_)

    @property
    def supported_crops(self) -> List[str]:
        return list(self.label_encoder.classes_)

    @property
    def has_shap(self) -> bool:
        return self._shap_explainer is not None
