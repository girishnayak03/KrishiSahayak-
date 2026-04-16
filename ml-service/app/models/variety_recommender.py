"""
KrishiSahayak - Crop Variety Recommendation Engine
Recommends best seed varieties based on environmental conditions after crop prediction.
Uses a similarity-scoring approach to match input conditions to variety suitability ranges.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class VarietyRecommender:
    """Recommends crop varieties based on environmental conditions."""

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
        self._load_variety_data()

    def _load_variety_data(self):
        """Load crop varieties dataset."""
        data_path = Path("data/crop_varieties.csv")
        if not data_path.exists():
            # Try alternate path
            data_path = Path(__file__).parent.parent.parent / "data" / "crop_varieties.csv"

        if not data_path.exists():
            logger.error(f"Variety dataset not found at {data_path}")
            self.varieties_df = pd.DataFrame()
            return

        try:
            self.varieties_df = pd.read_csv(data_path)
            # Parse suitable_districts into lists
            self.varieties_df["district_list"] = self.varieties_df["suitable_districts"].apply(
                lambda x: [d.strip() for d in str(x).split(",")]
            )
            logger.info(f"Loaded {len(self.varieties_df)} variety records for {self.varieties_df['crop'].nunique()} crops")
        except Exception as e:
            logger.error(f"Error loading variety data: {e}")
            self.varieties_df = pd.DataFrame()

    def _compute_suitability_score(
        self,
        row: pd.Series,
        temperature: float,
        rainfall: float,
        pH: float,
        N: float,
        P: float,
        K: float,
        humidity: float,
        district: str,
    ) -> float:
        """
        Compute a suitability score (0-100) for a variety given input conditions.

        Scoring approach:
        - Each parameter contributes to the score based on how well the input
          falls within the variety's optimal range.
        - In-range = full score for that parameter
        - Near-range = partial score (linear decay)
        - District match = bonus score
        """
        score = 0.0
        max_score = 0.0

        # Parameter weights (importance for variety selection)
        params = [
            ("temperature", temperature, row["min_temp"], row["max_temp"], 20),
            ("rainfall", rainfall, row["min_rainfall"], row["max_rainfall"], 18),
            ("pH", pH, row["min_ph"], row["max_ph"], 15),
            ("N", N, row["min_N"], row["max_N"], 12),
            ("P", P, row["min_P"], row["max_P"], 10),
            ("K", K, row["min_K"], row["max_K"], 10),
            ("humidity", humidity, row["min_humidity"], row["max_humidity"], 10),
        ]

        reasons = []

        for name, value, min_val, max_val, weight in params:
            max_score += weight
            range_size = max_val - min_val
            if range_size == 0:
                range_size = 1

            if min_val <= value <= max_val:
                # Perfectly in range
                score += weight
                # Track strong matches (within middle 60% of range)
                mid = (min_val + max_val) / 2
                if abs(value - mid) <= range_size * 0.3:
                    reasons.append((name, "optimal", weight))
                else:
                    reasons.append((name, "suitable", weight * 0.8))
            else:
                # How far outside the range
                if value < min_val:
                    deviation = (min_val - value) / range_size
                else:
                    deviation = (value - max_val) / range_size

                # Linear decay: up to 50% outside range still gets partial credit
                partial = max(0, 1 - deviation * 2) * weight
                score += partial
                if partial > 0:
                    reasons.append((name, "marginal", partial))

        # District bonus (5 points)
        district_weight = 5
        max_score += district_weight
        if district and district.strip().title() in row.get("district_list", []):
            score += district_weight
            reasons.append(("district", "matched", district_weight))

        # Normalize to 0-100
        final_score = (score / max_score) * 100 if max_score > 0 else 0

        return final_score, reasons

    def recommend(
        self,
        crop: str,
        temperature: float,
        rainfall: float,
        pH: float,
        N: float,
        P: float,
        K: float,
        humidity: float,
        district: str = "",
        top_k: int = 3,
    ) -> List[Dict]:
        """
        Recommend top-k varieties for a given crop based on environmental conditions.

        Returns list of dicts with variety info, suitability score, and reasoning.
        """
        if self.varieties_df.empty:
            logger.warning("No variety data loaded, returning empty recommendations")
            return []

        # Filter varieties for the predicted crop
        crop_varieties = self.varieties_df[
            self.varieties_df["crop"].str.lower() == crop.lower()
        ].copy()

        if crop_varieties.empty:
            logger.warning(f"No varieties found for crop: {crop}")
            return []

        # Score each variety
        results = []
        for _, row in crop_varieties.iterrows():
            score, reasons = self._compute_suitability_score(
                row, temperature, rainfall, pH, N, P, K, humidity, district
            )
            results.append({
                "variety": row["variety"],
                "variety_type": row["variety_type"],
                "suitability_score": round(score, 1),
                "yield_potential": row["yield_potential"],
                "notes": row["notes"],
                "reasons": reasons,
                "suitable_districts": row["suitable_districts"],
            })

        # Sort by suitability score descending
        results.sort(key=lambda x: x["suitability_score"], reverse=True)

        # Take top-k and generate human-readable reasoning
        top_results = results[:top_k]
        for result in top_results:
            reasons = result.pop("reasons", [])
            result["reason_text"] = self._generate_reason_text(
                reasons, result, temperature, rainfall, pH, N, P, K, humidity, district
            )

        return top_results

    def _generate_reason_text(
        self,
        reasons: list,
        result: Dict,
        temperature: float,
        rainfall: float,
        pH: float,
        N: float,
        P: float,
        K: float,
        humidity: float,
        district: str,
    ) -> str:
        """Generate human-readable reasoning for why a variety is recommended."""
        if not reasons:
            return result.get("notes", "")

        # Group by match quality
        optimal = [r[0] for r in reasons if r[1] == "optimal"]
        suitable = [r[0] for r in reasons if r[1] == "suitable"]
        district_match = any(r[0] == "district" for r in reasons if r[1] == "matched")

        parts = []

        # Describe matching conditions
        param_labels = {
            "temperature": f"temperature ({temperature:.0f}°C)",
            "rainfall": f"rainfall ({rainfall:.0f} mm)",
            "pH": f"soil pH ({pH:.1f})",
            "N": f"nitrogen level ({N:.0f} kg/ha)",
            "P": f"phosphorus level ({P:.0f} kg/ha)",
            "K": f"potassium level ({K:.0f} kg/ha)",
            "humidity": f"humidity ({humidity:.0f}%)",
        }

        strong_matches = optimal + suitable
        if strong_matches:
            match_labels = [param_labels.get(m, m) for m in strong_matches[:3]]
            if len(match_labels) == 1:
                parts.append(f"Well suited for your {match_labels[0]}")
            elif len(match_labels) == 2:
                parts.append(f"Well suited for your {match_labels[0]} and {match_labels[1]}")
            else:
                parts.append(f"Well suited for your {', '.join(match_labels[:-1])}, and {match_labels[-1]}")

        if district_match:
            parts.append(f"recommended for {district} district")

        # Add variety-specific notes
        notes = result.get("notes", "")
        if notes:
            parts.append(notes.lower().rstrip("."))

        if parts:
            text = ". ".join(p.capitalize() if i == 0 else p for i, p in enumerate(parts))
            return text + "."

        return result.get("notes", "")

    @property
    def available_crops(self) -> List[str]:
        """Return list of crops with variety data."""
        if self.varieties_df.empty:
            return []
        return sorted(self.varieties_df["crop"].unique().tolist())
