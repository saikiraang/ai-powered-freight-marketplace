"""
FIXED ML Training Script - All Issues Resolved
Train ML models using your actual orders + enriched SQL features
"""
import pandas as pd
import psycopg2
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from xgboost import XGBRegressor, XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, classification_report, mean_absolute_error, r2_score
import joblib
from pathlib import Path
import logging
import numpy as np
import warnings

# Suppress warnings
warnings.filterwarnings('ignore', category=FutureWarning)
warnings.filterwarnings('ignore', category=UserWarning)

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# Database connection
DB_CONFIG = {
    'host': 'localhost',
    'dbname': 'supply_chain',
    'user': 'supply_chain_user',
    'password': '123231',
    'port': 5432

}

def load_enriched_data():
    """Load orders + enrich with SQL features"""
    
    conn = psycopg2.connect(**DB_CONFIG)
    logger.info("✅ Connected to database")
    
    query = """
        SELECT 
            o.order_id,
            o.customer,
            o.plant_code,
            o.origin_port,
            o.destination_port,
            o.carrier,
            o.mode,
            o.service_level,
            o.unit_quantity,
            o.weight,
            o.tpt,
            o.ship_late_day_count,
            o.total_freight_cost,
            o.total_storage_cost,
            o.total_landed_cost,
            EXTRACT(DOW FROM o.order_date) as day_of_week,
            EXTRACT(MONTH FROM o.order_date) as month,
            COALESCE(pc.overall_utilization, 0.50) as plant_utilization,
            COALESCE(pc.capacity_status, 'AVAILABLE') as capacity_status,
            COALESCE(wc.cost_per_unit, 1.92) as plant_storage_cost,
            COALESCE(pp.on_time_rate, 0.90) as plant_on_time_rate,
            COALESCE(pp.avg_cost, 1000.0) as plant_avg_cost,
            COALESCE(pp.avg_tpt, 2.0) as plant_avg_tpt,
            COALESCE(cp.on_time_rate, 0.85) as carrier_reliability,
            COALESCE(cp.avg_tpt, 2.0) as carrier_avg_tpt,
            COALESCE(cpa.affinity_score, 0.5) as affinity_score,
            COALESCE(cpa.preferred_plant, false) as preferred_plant
        FROM orders o
        LEFT JOIN plant_capacity pc ON o.plant_code = pc.plant_code
        LEFT JOIN warehouse_costs wc ON o.plant_code = wc.plant_code
        LEFT JOIN plant_performance pp 
            ON o.plant_code = pp.plant_code 
            AND o.destination_port = pp.destination_port
            AND o.mode = pp.mode
        LEFT JOIN carrier_performance cp
            ON o.carrier = cp.carrier
            AND o.mode = cp.mode
            AND o.destination_port = cp.destination_port
        LEFT JOIN customer_plant_affinity cpa
            ON o.customer = cpa.customer
            AND o.plant_code = cpa.plant_code
        WHERE o.plant_code IS NOT NULL
          AND o.carrier IS NOT NULL
          AND o.weight > 0
    """
    
    df = pd.read_sql(query, conn)
    conn.close()
    
    logger.info(f"✅ Loaded {len(df):,} enriched orders")
    return df

def engineer_features(df):
    """Feature engineering"""
    
    features = pd.DataFrame()
    
    # Numeric features
    features['weight'] = df['weight']
    features['unit_quantity'] = df['unit_quantity']
    features['tpt'] = df['tpt'].fillna(2.0)
    features['day_of_week'] = df['day_of_week']
    features['month'] = df['month']
    features['weight_per_unit'] = df['weight'] / np.maximum(df['unit_quantity'], 1)
    features['cost_per_kg'] = df['total_freight_cost'] / np.maximum(df['weight'], 0.1)
    
    # SQL-enriched features
    features['plant_utilization'] = df['plant_utilization']
    features['plant_storage_cost'] = df['plant_storage_cost']
    features['plant_on_time_rate'] = df['plant_on_time_rate']
    features['plant_avg_cost'] = df['plant_avg_cost']
    features['plant_avg_tpt'] = df['plant_avg_tpt']
    features['carrier_reliability'] = df['carrier_reliability']
    features['carrier_avg_tpt'] = df['carrier_avg_tpt']
    features['affinity_score'] = df['affinity_score']
    
    # FIX: Proper boolean conversion
    features['preferred_plant'] = df['preferred_plant'].astype(bool).astype(int)
    
    # Categorical features
    features = pd.concat([
        features,
        pd.get_dummies(df['mode'], prefix='mode'),
        pd.get_dummies(df['service_level'], prefix='service'),
        pd.get_dummies(df['capacity_status'], prefix='capacity')
    ], axis=1)
    
    # Interaction features
    features['weight_x_utilization'] = features['weight'] * features['plant_utilization']
    features['cost_x_reliability'] = features['plant_avg_cost'] * features['carrier_reliability']
    
    logger.info(f"✅ Engineered {len(features.columns)} features")
    return features

def create_targets(df):
    """Create target variables"""
    return {
        'plant_code': df['plant_code'],
        'total_freight_cost': df['total_freight_cost'],
        'tpt': df['tpt'],
        'is_delayed': (df['ship_late_day_count'] > 0).astype(int)
    }

def train_all_models():
    """Main training pipeline"""
    
    logger.info("="*70)
    logger.info("🚀 STARTING ML MODEL TRAINING")
    logger.info("="*70)
    
    # Load data
    logger.info("\n📥 Loading data...")
    df = load_enriched_data()
    
    # Engineer features
    logger.info("\n🔧 Engineering features...")
    X = engineer_features(df)
    targets = create_targets(df)
    logger.info(f"📊 Feature matrix: {X.shape}")
    
    # Create models directory
    Path("models").mkdir(exist_ok=True)
    
    # Save feature columns and scaler
    joblib.dump(X.columns.tolist(), 'models/feature_columns_v1.pkl')
    scaler = StandardScaler()
    X_scaled = pd.DataFrame(scaler.fit_transform(X), columns=X.columns, index=X.index)
    joblib.dump(scaler, 'models/scaler_v1.pkl')
    logger.info("✅ Saved feature config and scaler")
    
    # ========== MODEL 1: PLANT SELECTION ==========
    logger.info("\n" + "="*70)
    logger.info("🏭 MODEL 1: PLANT SELECTION")
    logger.info("="*70)
    
    le_plant = LabelEncoder()
    y_plant_encoded = le_plant.fit_transform(targets['plant_code'])
    
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y_plant_encoded, test_size=0.2, random_state=42, stratify=y_plant_encoded
    )
    
    model_plant = RandomForestClassifier(
        n_estimators=200, max_depth=15, min_samples_split=20,
        class_weight='balanced', random_state=42, n_jobs=-1
    )
    
    model_plant.fit(X_train, y_train)
    y_pred = model_plant.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    logger.info(f"✅ Accuracy: {accuracy:.3f}")
    
    # FIX: Only use classes present in test set
    unique_classes = np.unique(y_test)
    target_names = le_plant.classes_[unique_classes]
    logger.info(f"\n{classification_report(y_test, y_pred, labels=unique_classes, target_names=target_names)}")
    
    # Feature importance
    feature_imp = pd.DataFrame({
        'feature': X.columns,
        'importance': model_plant.feature_importances_
    }).sort_values('importance', ascending=False).head(10)
    
    logger.info("\n🔝 Top 10 Features:")
    for _, row in feature_imp.iterrows():
        logger.info(f"   {row['feature']:30} : {row['importance']:.4f}")
    
    joblib.dump(model_plant, 'models/plant_selection_classifier_v1.pkl')
    joblib.dump(le_plant, 'models/plant_label_encoder_v1.pkl')
    
    # ========== MODEL 2: COST PREDICTION ==========
    logger.info("\n" + "="*70)
    logger.info("💰 MODEL 2: COST PREDICTION")
    logger.info("="*70)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, targets['total_freight_cost'], test_size=0.2, random_state=42
    )
    
    model_cost = XGBRegressor(
        n_estimators=300, max_depth=8, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1
    )
    
    model_cost.fit(X_train, y_train)
    y_pred = model_cost.predict(X_test)
    
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    logger.info(f"✅ MAE: ${mae:.2f}")
    logger.info(f"✅ R² Score: {r2:.3f}")
    
    joblib.dump(model_cost, 'models/cost_predictor_v1.pkl')
    
    # ========== MODEL 3: TPT PREDICTION ==========
    logger.info("\n" + "="*70)
    logger.info("⏱️ MODEL 3: TRANSIT TIME PREDICTION")
    logger.info("="*70)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, targets['tpt'], test_size=0.2, random_state=42
    )
    
    model_tpt = GradientBoostingRegressor(
        n_estimators=200, max_depth=6, learning_rate=0.1, random_state=42
    )
    
    model_tpt.fit(X_train, y_train)
    y_pred = model_tpt.predict(X_test)
    
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    logger.info(f"✅ MAE: {mae:.2f} days")
    logger.info(f"✅ R² Score: {r2:.3f}")
    
    joblib.dump(model_tpt, 'models/tpt_predictor_v1.pkl')
    
    # ========== MODEL 4: DELAY RISK ==========
    logger.info("\n" + "="*70)
    logger.info("⚠️ MODEL 4: DELAY RISK CLASSIFIER")
    logger.info("="*70)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, targets['is_delayed'], test_size=0.2, random_state=42, 
        stratify=targets['is_delayed']
    )
    
    model_delay = XGBClassifier(
        n_estimators=200, max_depth=6, learning_rate=0.1,
        scale_pos_weight=3, random_state=42, n_jobs=-1
    )
    
    model_delay.fit(X_train, y_train)
    y_pred = model_delay.predict(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    logger.info(f"✅ Accuracy: {accuracy:.3f}")
    logger.info(f"\n{classification_report(y_test, y_pred, target_names=['On-Time', 'Delayed'])}")
    
    joblib.dump(model_delay, 'models/delay_classifier_v1.pkl')
    
    # ========== SUMMARY ==========
    logger.info("\n" + "="*70)
    logger.info("🎉 ALL MODELS TRAINED SUCCESSFULLY!")
    logger.info("="*70)
    logger.info("\n📦 Saved Models:")
    logger.info("  ✅ plant_selection_classifier_v1.pkl")
    logger.info("  ✅ cost_predictor_v1.pkl")
    logger.info("  ✅ tpt_predictor_v1.pkl")
    logger.info("  ✅ delay_classifier_v1.pkl")
    logger.info("  ✅ scaler_v1.pkl")
    logger.info("  ✅ feature_columns_v1.pkl")
    logger.info("  ✅ plant_label_encoder_v1.pkl")
    logger.info("\n💡 Next: Use these models in your agents!")
    logger.info("="*70)

if __name__ == "__main__":
    train_all_models()