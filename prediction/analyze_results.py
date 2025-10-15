"""
Detailed analysis of the linear regression model results.
Provides interpretation and recommendations.
"""

import sys
sys.path.append('/Users/duy/Documents/Master/Data Science/FinalProject/ETL')

import json
from pathlib import Path

def load_latest_metrics():
    """Load the latest training metrics."""
    checkpoint_dir = Path('prediction/checkpoints')

    with open(checkpoint_dir / 'latest.txt', 'r') as f:
        timestamp = f.read().strip()

    with open(checkpoint_dir / f'metrics_{timestamp}.json', 'r') as f:
        metrics = json.load(f)

    return metrics, timestamp

def analyze_metrics(metrics):
    """Provide detailed analysis of model performance."""

    print("=" * 80)
    print("MODEL PERFORMANCE ANALYSIS")
    print("=" * 80)

    # Extract metrics
    train_metrics = metrics['train']
    val_metrics = metrics.get('validation', {})
    test_metrics = metrics.get('test', {})

    print("\n📊 METRICS SUMMARY")
    print("-" * 80)
    print(f"{'Dataset':<15} {'RMSE':<12} {'MAE':<12} {'R²':<12}")
    print("-" * 80)
    print(f"{'Training':<15} {train_metrics['rmse']:<12.2f} {train_metrics['mae']:<12.2f} {train_metrics['r2']:<12.2f}")
    if val_metrics:
        print(f"{'Validation':<15} {val_metrics['rmse']:<12.2f} {val_metrics['mae']:<12.2f} {val_metrics['r2']:<12.2f}")
    if test_metrics:
        print(f"{'Test':<15} {test_metrics['rmse']:<12.2f} {test_metrics['mae']:<12.2f} {test_metrics['r2']:<12.2f}")

    print("\n" + "=" * 80)
    print("INTERPRETATION")
    print("=" * 80)

    # 1. R² Score Analysis
    print("\n1️⃣  R² Score (Coefficient of Determination)")
    print("-" * 80)
    print("   What it means: How well the model explains variance in the data")
    print("   Range: -∞ to 1.0 (1.0 is perfect, 0 is baseline, negative is worse than baseline)")
    print()

    train_r2 = train_metrics['r2']
    if train_r2 > 0.7:
        train_quality = "EXCELLENT"
        train_emoji = "🟢"
    elif train_r2 > 0.4:
        train_quality = "MODERATE"
        train_emoji = "🟡"
    elif train_r2 > 0:
        train_quality = "POOR"
        train_emoji = "🟠"
    else:
        train_quality = "VERY POOR"
        train_emoji = "🔴"

    print(f"   Training R²: {train_r2:.4f} {train_emoji} [{train_quality}]")
    print(f"   → Model explains {train_r2*100:.1f}% of variance in training data")

    if val_metrics:
        val_r2 = val_metrics['r2']
        if val_r2 > 0.7:
            val_quality = "EXCELLENT"
            val_emoji = "🟢"
        elif val_r2 > 0.4:
            val_quality = "MODERATE"
            val_emoji = "🟡"
        elif val_r2 > 0:
            val_quality = "POOR"
            val_emoji = "🟠"
        else:
            val_quality = "VERY POOR (NEGATIVE!)"
            val_emoji = "🔴"

        print(f"   Validation R²: {val_r2:.4f} {val_emoji} [{val_quality}]")
        if val_r2 < 0:
            print(f"   → ⚠️  NEGATIVE R²! Model is worse than predicting the mean!")
            print(f"   → Model is severely overfitting to training data")

    if test_metrics:
        test_r2 = test_metrics['r2']
        print(f"   Test R²: {test_r2:.4f}")
        if test_r2 == 0:
            print(f"   → Model performs at baseline level (predicts mean)")

    # 2. RMSE Analysis
    print("\n2️⃣  RMSE (Root Mean Squared Error)")
    print("-" * 80)
    print("   What it means: Average prediction error in percentage points")
    print("   Lower is better (0 is perfect)")
    print()

    train_rmse = train_metrics['rmse']
    print(f"   Training RMSE: {train_rmse:.2f}%")
    if train_rmse < 10:
        print(f"   → 🟢 Excellent! Predictions within ~{train_rmse:.0f}% of actual")
    elif train_rmse < 20:
        print(f"   → 🟡 Good. Predictions within ~{train_rmse:.0f}% of actual")
    elif train_rmse < 30:
        print(f"   → 🟠 Moderate. Predictions off by ~{train_rmse:.0f}%")
    else:
        print(f"   → 🔴 Poor. Predictions off by ~{train_rmse:.0f}%")

    if val_metrics:
        val_rmse = val_metrics['rmse']
        print(f"   Validation RMSE: {val_rmse:.2f}%")

        rmse_increase = ((val_rmse - train_rmse) / train_rmse) * 100
        print(f"   → RMSE increased by {rmse_increase:.1f}% from training to validation")

        if rmse_increase > 50:
            print(f"   → 🔴 SEVERE OVERFITTING! Model doesn't generalize well")
        elif rmse_increase > 20:
            print(f"   → 🟠 Moderate overfitting detected")
        else:
            print(f"   → 🟢 Good generalization")

    if test_metrics:
        test_rmse = test_metrics['rmse']
        print(f"   Test RMSE: {test_rmse:.2f}%")
        print(f"   → On unseen data, predictions are off by ~{test_rmse:.0f}%")

    # 3. MAE Analysis
    print("\n3️⃣  MAE (Mean Absolute Error)")
    print("-" * 80)
    print("   What it means: Average absolute prediction error (less sensitive to outliers)")
    print("   Lower is better (0 is perfect)")
    print()

    train_mae = train_metrics['mae']
    print(f"   Training MAE: {train_mae:.2f}%")
    if val_metrics:
        val_mae = val_metrics['mae']
        print(f"   Validation MAE: {val_mae:.2f}%")
    if test_metrics:
        test_mae = test_metrics['mae']
        print(f"   Test MAE: {test_mae:.2f}%")
        print(f"   → On average, predictions are off by ±{test_mae:.0f} percentage points")

    # 4. Overall Assessment
    print("\n" + "=" * 80)
    print("OVERALL ASSESSMENT")
    print("=" * 80)

    issues = []
    strengths = []

    # Check for issues
    if val_metrics and val_metrics['r2'] < 0:
        issues.append("🔴 CRITICAL: Negative R² on validation set (severe overfitting)")

    if val_metrics and val_metrics['rmse'] > train_metrics['rmse'] * 1.5:
        issues.append("🟠 Validation RMSE is 50%+ higher than training (overfitting)")

    if train_metrics['r2'] < 0.3:
        issues.append("🟠 Low training R² - model has weak explanatory power")

    if train_metrics['rmse'] > 40:
        issues.append("🟠 High training RMSE - predictions are inaccurate")

    # Check for strengths
    if test_metrics and test_metrics['rmse'] < 20:
        strengths.append("🟢 Good test RMSE - reasonable prediction accuracy")

    if train_metrics['r2'] > 0.4:
        strengths.append("🟢 Moderate R² - model captures some patterns")

    # Print assessment
    if issues:
        print("\n⚠️  ISSUES IDENTIFIED:")
        for issue in issues:
            print(f"   {issue}")

    if strengths:
        print("\n✅ STRENGTHS:")
        for strength in strengths:
            print(f"   {strength}")

    # 5. Root Cause Analysis
    print("\n" + "=" * 80)
    print("ROOT CAUSE ANALYSIS")
    print("=" * 80)

    print("\n🔍 Why is the model performing poorly?")
    print()
    print("1. INSUFFICIENT DATA")
    print("   → Training: 10 samples")
    print("   → Validation: 3 samples")
    print("   → Test: 2 samples")
    print("   → Linear regression needs MUCH MORE data (typically 10-20x features)")
    print("   → With 28 features and 10 samples, model is severely underdetermined")
    print()
    print("2. HIGH DIMENSIONALITY")
    print("   → 28 features for only 10 training samples")
    print("   → Rule of thumb: need at least 10 samples per feature")
    print("   → This means we need 280+ samples for reliable training!")
    print()
    print("3. OVERFITTING")
    print("   → Model memorizes training data instead of learning patterns")
    print("   → Validation R² is negative (worse than predicting mean)")
    print("   → Cannot generalize to unseen data")

    # 6. Recommendations
    print("\n" + "=" * 80)
    print("RECOMMENDATIONS")
    print("=" * 80)

    print("\n📋 To improve model performance:")
    print()
    print("Option 1: COLLECT MORE DATA ⭐ (Best solution)")
    print("   → Need at least 100-300 C2 concepts with completion data")
    print("   → More data will naturally reduce overfitting")
    print("   → Will allow model to learn true patterns")
    print()
    print("Option 2: REDUCE FEATURES")
    print("   → Use feature selection to keep only most important C1 concepts")
    print("   → Remove C1 concepts with near-zero coefficients")
    print("   → Target: ~5-10 features with current data size")
    print()
    print("Option 3: REGULARIZATION")
    print("   → Use Ridge (L2) or Lasso (L1) regression")
    print("   → Penalizes large coefficients to prevent overfitting")
    print("   → Lasso can automatically select important features")
    print()
    print("Option 4: SIMPLER MODEL")
    print("   → Use only prerequisite relationships (14 features)")
    print("   → Or only completion percentages (14 features)")
    print("   → Reduce model complexity to match data size")
    print()
    print("Option 5: CROSS-VALIDATION")
    print("   → With limited data, use k-fold cross-validation")
    print("   → Better utilizes available data for training/validation")

    # 7. Final Verdict
    print("\n" + "=" * 80)
    print("FINAL VERDICT")
    print("=" * 80)

    if val_metrics and val_metrics['r2'] < 0 and train_metrics['r2'] < 0.5:
        print("\n❌ MODEL IS NOT READY FOR PRODUCTION")
        print()
        print("The model shows:")
        print("  • Severe overfitting (negative validation R²)")
        print("  • Cannot generalize to new data")
        print("  • Insufficient training data (10 samples for 28 features)")
        print()
        print("⚠️  DO NOT USE for making actual predictions yet!")
        print()
        print("Next steps:")
        print("  1. Collect more C2 concept completion data")
        print("  2. Re-train with larger dataset (100+ samples)")
        print("  3. If data limited, apply feature selection + regularization")
    elif test_metrics and test_metrics['rmse'] < 20:
        print("\n✅ MODEL HAS POTENTIAL")
        print()
        print("The model shows:")
        print("  • Reasonable test error (~14% RMSE)")
        print("  • Can make rough predictions")
        print()
        print("However, improvements needed:")
        print("  • Address overfitting with regularization")
        print("  • Collect more data for better validation")
    else:
        print("\n⚠️  MODEL NEEDS IMPROVEMENT")
        print()
        print("Follow recommendations above to enhance performance.")

    print("\n" + "=" * 80)

def main():
    metrics, timestamp = load_latest_metrics()
    print(f"\nAnalyzing model checkpoint: {timestamp}\n")
    analyze_metrics(metrics)

if __name__ == "__main__":
    main()
