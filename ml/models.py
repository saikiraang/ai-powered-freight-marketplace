"""
ML Model Service - Loads trained models and makes predictions
"""
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, Any, List, Tuple, Optional
from decimal import Decimal

from database.queries import PlantQueries
from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class MLModelService:
    """Service for loading and using ML models"""
    
    def __init__(self):
        """Load all trained ML models"""
        model_dir = Path(settings.ML_MODEL_DIR)
        
        try:
            # Load models
            self.plant_classifier = joblib.load(model_dir / 'plant_selection_classifier_v1.pkl')
            self.plant_encoder = joblib.load(model_dir / 'plant_label_encoder_v1.pkl')
            self.cost_predictor = joblib.load(model_dir / 'cost_predictor_v1.pkl')
            self.tpt_predictor = joblib.load(model_dir / 'tpt_predictor_v1.pkl')
            self.delay_classifier = joblib.load(model_dir / 'delay_classifier_v1.pkl')
            self.scaler = joblib.load(model_dir / 'scaler_v1.pkl')
            self.feature_columns = joblib.load(model_dir / 'feature_columns_v1.pkl')
            
            self.queries = PlantQueries()
            
            logger.info(f"Loaded {len(self.feature_columns)} feature ML models")
            
        except Exception as e:
            logger.error(f"Failed to load ML models: {e}")
            raise
    
    # ========================================================================
    # PLANT SELECTION METHODS
    # ========================================================================
    
    def predict_plant_scores(self, order: Dict[str, Any], 
                             candidate_plants: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
        """
        Score each candidate plant using ML model.
        
        NOTE: The original implementation used np.max(predict_proba) which suggests 
        misuse of a multi-class model as a scorer. The revised logic below assumes 
        the plant_classifier is a **binary classifier** (0=Bad Fit, 1=Good Fit) 
        and extracts the probability of class 1 as the score.
        
        Args:
            order: Order details
            candidate_plants: List of plant dictionaries
            
        Returns:
            (scores, confidences) - numpy arrays (probability of 'Good Fit')
        """
        
        # Build features for each plant
        features_list = []
        for plant in candidate_plants:
            features = self._build_features(order, plant)
            features_list.append(features)
        
        # Create DataFrame with proper column names
        features_df = pd.DataFrame(features_list)
        
        # Ensure column alignment with training
        missing_cols = set(self.feature_columns) - set(features_df.columns)
        for col in missing_cols:
            features_df[col] = 0
        
        features_df = features_df[self.feature_columns]
        
        # Scale features
        features_scaled = pd.DataFrame(
            self.scaler.transform(features_df),
            columns=self.feature_columns
        )
        
        # REVISED LOGIC: Assume binary classifier and get P(Class 1: Good Fit)
        probabilities = self.plant_classifier.predict_proba(features_scaled)
        
        # The score is the probability of the positive class (index 1)
        scores = probabilities[:, 1]
        confidences = scores
        
        # Original (MISLEADING) LOGIC:
        # scores = np.max(probabilities, axis=1)
        # confidences = scores
        
        logger.info(f"ML Plant Scores: {scores}, Avg Confidence: {np.mean(confidences):.3f}")
        
        return scores, confidences
    
    def predict_cost(self, order: Dict[str, Any], plant: Dict[str, Any]) -> float:
        """
        Predict freight cost for this order-plant combination
        
        Args:
            order: Order details
            plant: Plant details
            
        Returns:
            Predicted cost (float)
        """
        
        features = self._build_features(order, plant)
        features_df = pd.DataFrame([features])
        
        # Align features
        for col in self.feature_columns:
            if col not in features_df:
                features_df[col] = 0
        
        features_df = features_df[self.feature_columns]
        
        # Scale with column names preserved
        features_scaled = pd.DataFrame(
            self.scaler.transform(features_df),
            columns=self.feature_columns
        )
        
        cost = self.cost_predictor.predict(features_scaled)[0]
        return max(0, float(cost))
    
    def predict_tpt(self, order: Dict[str, Any], plant: Dict[str, Any]) -> float:
        """
        Predict transit time
        
        Args:
            order: Order details
            plant: Plant details
            
        Returns:
            Predicted TPT in days (float)
        """
        
        features = self._build_features(order, plant)
        features_df = pd.DataFrame([features])
        
        for col in self.feature_columns:
            if col not in features_df:
                features_df[col] = 0
        
        features_df = features_df[self.feature_columns]
        
        features_scaled = pd.DataFrame(
            self.scaler.transform(features_df),
            columns=self.feature_columns
        )
        
        tpt = self.tpt_predictor.predict(features_scaled)[0]
        return max(0.5, float(tpt))
    
    def predict_delay_risk(self, order: Dict[str, Any], plant: Dict[str, Any]) -> float:
        """
        Predict probability of delay (0-1)
        
        Args:
            order: Order details
            plant: Plant details
            
        Returns:
            Delay probability (0.0 to 1.0)
        """
        
        features = self._build_features(order, plant)
        features_df = pd.DataFrame([features])
        
        for col in self.feature_columns:
            if col not in features_df:
                features_df[col] = 0
        
        features_df = features_df[self.feature_columns]
        
        features_scaled = pd.DataFrame(
            self.scaler.transform(features_df),
            columns=self.feature_columns
        )
        
        delay_prob = self.delay_classifier.predict_proba(features_scaled)[0][1]
        return float(delay_prob)
    
    # ========================================================================
    # CARRIER SELECTION METHODS
    # ========================================================================
    
    def score_carriers(self, order: Dict[str, Any],
                       rates: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """
        Score each carrier option for this order using ML models.
        
        Args:
            order: Order details (must include plant_code, origin_port, etc.)
            rates: List of freight_rate dictionaries with carrier performance data
            
        Returns:
            Dictionary containing:
             - ml_scores: Generic fit scores (derived from plant classifier probabilities)
             - predicted_costs: Predicted freight cost per carrier
             - predicted_tpts: Predicted transit time per carrier
             - delay_risks: Predicted delay probability per carrier
        """
        
        def to_float(v, default=0.0):
            """Safe conversion to float"""
            if v is None:
                return default
            if isinstance(v, Decimal):
                return float(v)
            try:
                return float(v)
            except (TypeError, ValueError):
                return default
        
        feature_rows = []
        
        for rate_row in rates:
            # Build a pseudo-plant dict to reuse existing _build_features
            pseudo_plant = {
                "plant_code": order.get("plant_code", "PLANT16"),
                "plant_name": f"CARRIER_{rate_row.get('carrier', 'UNKNOWN')}",
                "overall_utilization": 0.5,  # Not applicable for carrier
                "capacity_status": "AVAILABLE",
                "storage_cost_per_unit": 1.0,
                "on_time_rate": to_float(rate_row.get("on_time_rate"), 0.9),
                "avg_cost": to_float(
                    rate_row.get("avg_freight_rate"), 
                    to_float(rate_row.get("rate"), 10.0)
                ),
                "avg_tpt": to_float(
                    rate_row.get("avg_tpt"), 
                    to_float(rate_row.get("tpt_day_cnt"), 2.0)
                ),
            }
            
            # Create order context for this carrier
            order_for_model = dict(order)
            order_for_model["carrier"] = rate_row.get("carrier", "UNKNOWN")
            order_for_model["mode"] = rate_row.get("mode_dsc", order.get("mode", "TRUCK"))
            order_for_model["service_level"] = rate_row.get("svc_cd", order.get("service_level", "CRF"))
            
            # Build features using existing feature engineering
            features = self._build_features(order_for_model, pseudo_plant)
            feature_rows.append(features)
        
        # Convert to DataFrame
        df = pd.DataFrame(feature_rows)
        
        # Ensure all training columns exist
        for col in self.feature_columns:
            if col not in df:
                df[col] = 0
        
        # Align column order with training
        df = df[self.feature_columns]
        
        # Scale features
        X = pd.DataFrame(
            self.scaler.transform(df), 
            columns=self.feature_columns
        )
        
        # Get predictions from all models
        
        # 1. Plant classifier (used as generic "fit" score - using REVISED logic)
        # Note: This still relies on the classifier being a binary 'Good Fit' predictor
        probs = self.plant_classifier.predict_proba(X)
        ml_scores = probs[:, 1].tolist()
        
        # Original (MISLEADING) LOGIC:
        # ml_scores = np.max(probs, axis=1).tolist()
        
        # 2. Cost prediction
        cost_preds = self.cost_predictor.predict(X).tolist()
        
        # 3. TPT prediction
        tpt_preds = self.tpt_predictor.predict(X).tolist()
        
        # 4. Delay risk prediction
        delay_probs = self.delay_classifier.predict_proba(X)[:, 1].tolist()
        
        logger.info(f"Carrier ML Scoring: {len(rates)} carriers analyzed")
        logger.info(f" Avg Predicted Cost: ${np.mean(cost_preds):.2f}")
        logger.info(f" Avg Delay Risk: {np.mean(delay_probs):.2%}")
        
        return {
            "ml_scores": [float(x) for x in ml_scores],
            "predicted_costs": [float(x) for x in cost_preds],
            "predicted_tpts": [float(max(0.5, x)) for x in tpt_preds],
            "delay_risks": [float(x) for x in delay_probs],
        }
    
    # ========================================================================
    # FEATURE ENGINEERING (SHARED BY BOTH PLANT AND CARRIER SELECTION)
    # ========================================================================
    
    def _build_features(self, order: Dict[str, Any], plant: Dict[str, Any]) -> Dict[str, Any]:
        """
        Build feature vector for ML model (MUST MATCH TRAINING)
        
        Args:
            order: Order details
            plant: Plant/carrier details
            
        Returns:
            Feature dictionary matching training schema
        """
        
        # Helper function to convert Decimal to float
        def to_float(value, default=0.0):
            """Convert Decimal/None to float"""
            if value is None:
                return default
            if isinstance(value, Decimal):
                return float(value)
            try:
                return float(value)
            except (TypeError, ValueError):
                return default
        
        # Query SQL-enriched features
        plant_perf = self.queries.get_plant_performance(
            plant.get('plant_code', 'PLANT16'), 
            order.get('destination_port', 'PORT09'),
            order.get('mode', 'TRUCK')
        ) or {}
        
        plant_cap = self.queries.get_plant_capacity(
            plant.get('plant_code', 'PLANT16')
        ) or {}
        
        carrier_perf = self.queries.get_carrier_performance(
            order.get('carrier', 'V44_3'),
            order.get('mode', 'TRUCK')
        ) or {}
        
        affinity = self.queries.get_customer_affinity(
            order.get('customer', ''),
            plant.get('plant_code', 'PLANT16')
        ) or {}
        
        # Extract base values
        weight = to_float(order.get('weight', 100))
        unit_quantity = to_float(order.get('unit_quantity', 50))
        avg_cost = to_float(plant_perf.get('avg_cost', plant.get('avg_cost', 1000)))
        avg_tpt = to_float(plant_perf.get('avg_tpt', plant.get('avg_tpt', 2.0)))
        
        # Build feature dictionary (matching training)
        features = {
            # Order features
            'weight': weight,
            'unit_quantity': unit_quantity,
            'tpt': avg_tpt,
            'day_of_week': 3,  # Default values; can be enhanced
            'month': 6,
            
            # Derived features
            'weight_per_unit': weight / max(unit_quantity, 1),
            'cost_per_kg': avg_cost / max(weight, 1),
            
            # SQL-enriched features (all converted to float)
            'plant_utilization': to_float(
                plant_cap.get('overall_utilization', 
                plant.get('overall_utilization', 0.5))
            ),
            'plant_storage_cost': to_float(
                plant.get('storage_cost_per_unit', 1.92)
            ),
            'plant_on_time_rate': to_float(
                plant_perf.get('on_time_rate', 
                plant.get('on_time_rate', 0.90))
            ),
            'plant_avg_cost': avg_cost,
            'plant_avg_tpt': avg_tpt,
            'carrier_reliability': to_float(
                carrier_perf.get('on_time_rate', 0.85)
            ),
            'carrier_avg_tpt': to_float(
                carrier_perf.get('avg_tpt', 2.0)
            ),
            'affinity_score': to_float(
                affinity.get('affinity_score', 0.5)
            ),
            'preferred_plant': int(
                affinity.get('preferred_plant', False)
            )
        }
        
        # One-hot encode mode
        for mode in ['AIR', 'TRUCK', 'RAIL', 'OCEAN']:
            features[f'mode_{mode}'] = 1 if order.get('mode') == mode else 0
        
        # One-hot encode service level
        for service in ['CRF', 'DTD', 'DTP', 'STD']:
            features[f'service_{service}'] = 1 if order.get('service_level') == service else 0
        
        # One-hot encode capacity status
        capacity_status = plant_cap.get('capacity_status', 
                                        plant.get('capacity_status', 'AVAILABLE'))
        for status in ['AVAILABLE', 'MODERATE', 'HIGH', 'OVERLOAD']:
            features[f'capacity_{status}'] = 1 if capacity_status == status else 0
        
        # Interaction features
        features['weight_x_utilization'] = features['weight'] * features['plant_utilization']
        features['cost_x_reliability'] = features['plant_avg_cost'] * features['carrier_reliability']
        
        return features


# ============================================================================
# GLOBAL ML SERVICE INSTANCE
# ============================================================================

ml_service = MLModelService()