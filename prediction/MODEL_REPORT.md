# C2 Concept Completion Prediction Model - Technical Report

**Date:** October 14, 2025
**Model Version:** 20251014_224640
**Author:** ETL Pipeline - Prediction Module

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Dataset Description](#dataset-description)
3. [Model Definition](#model-definition)
4. [Training Process](#training-process)
5. [Validation Results](#validation-results)
6. [Test Results](#test-results)
7. [Model Interpretation](#model-interpretation)
8. [Root Cause Analysis](#root-cause-analysis)
9. [Final Verdict](#final-verdict)
10. [Recommendations](#recommendations)
11. [Appendix](#appendix)

---

## Executive Summary

This report documents a **Linear Regression model** designed to predict C2 (advanced) concept completion percentages based on C1 (prerequisite) concept completions and prerequisite relationships.

**Key Findings:**
- ❌ Model is **NOT ready for production** use
- 🔴 Severe overfitting detected (Validation R² = -7.51)
- 🟠 Insufficient training data (10 samples for 28 features)
- 🟡 Test performance shows some promise (RMSE = 14.35%)

**Bottom Line:** Model requires significant improvement before deployment. Primary issue is data insufficiency.

---

## Dataset Description

### 1. Data Sources

The training data was extracted from the MOOCCubeX database with the following queries:

#### C1 Concepts (Prerequisites)
- **Source Table:** `concepts`, `concept_problem`, `problem_user`, `problems_normalized`
- **Filter:** Concepts that are prerequisites in the Computer Science field
- **Aggregation:** Completion percentage calculated per concept using normalized scores

#### C2 Concepts (Advanced)
- **Source Table:** `concepts`, `concept_problem`, `problem_user`, `problems_normalized`
- **Filter:** Concepts that are postrequisites in the Computer Science field
- **Aggregation:** Completion percentage calculated per concept using normalized scores

#### Prerequisite Relationships
- **Source Table:** `prerequisites`
- **Filter:** `field = 'cs'`
- **Format:** (C1_id, C2_id) → 1 (is prerequisite)

### 2. Dataset Statistics

```
Total C1 concepts:           14
Total C2 concepts:           15
Total prerequisite links:    725
Total features per sample:   28 (14 completions + 14 relationship flags)
```

### 3. Data Splits

| Split      | C2 Concepts | Samples | Percentage |
|------------|-------------|---------|------------|
| Training   | 10          | 10      | 70%        |
| Validation | 3           | 3       | 20%        |
| Test       | 2           | 2       | 10%        |

**Note:** Each sample represents one C2 concept with its feature vector.

### 4. Feature Engineering

For each C2 concept, we create a feature vector consisting of:

**Completion Features (14 features):**
```
c1_{concept_id}_completion: Float [0-100]
```
Represents the overall completion percentage of each C1 concept across all users.

**Relationship Features (14 features):**
```
c1_{concept_id}_is_prereq: Binary {0, 1}
```
Indicates whether the C1 concept is a prerequisite for the target C2 concept.

**Target Variable:**
```
c2_completion: Float [0-100]
```
The completion percentage of the C2 concept (what we're trying to predict).

### 5. Score Normalization

Completion percentages are calculated using normalized scores to ensure fair comparison across different exercises:

```python
# For each problem attempt
normalized_score = {
    if user.score IS NOT NULL and problem.original_score > 0:
        user.score * (problem.normalized_score / problem.original_score)
    elif user.is_correct == 1:
        problem.normalized_score
    else:
        0
}

completion_percentage = (sum(normalized_score) / sum(possible_scores)) * 100
```

---

## Model Definition

### 1. Model Type

**Linear Regression** (Ordinary Least Squares)

### 2. Mathematical Formulation

The model predicts C2 completion percentage as a linear combination of C1 features:

```
y = β₀ + β₁·X₁ + β₂·X₂ + ... + β₁₄·X₁₄ + γ₁·R₁ + γ₂·R₂ + ... + γ₁₄·R₁₄
```

Where:
- **y**: Predicted C2 completion percentage
- **β₀**: Intercept (baseline completion)
- **X₁...X₁₄**: C1 completion percentages
- **β₁...β₁₄**: Coefficients for C1 completions
- **R₁...R₁₄**: Prerequisite relationship flags (0 or 1)
- **γ₁...γ₁₄**: Coefficients for prerequisite relationships

### 3. Trained Model Parameters

**Intercept:**
```
β₀ = 68.16
```

**Top 10 Feature Coefficients (by absolute value):**

| Rank | Feature                                          | Coefficient | Type         |
|------|--------------------------------------------------|-------------|--------------|
| 1    | c1_K_文件分配_计算机科学与技术_is_prereq          | -68.16      | Relationship |
| 2    | c1_K_外部中断_计算机科学与技术_is_prereq          | -68.16      | Relationship |
| 3    | c1_K_用户进程_计算机科学与技术_is_prereq          | +42.86      | Relationship |
| 4    | c1_K_分区表_计算机科学与技术_is_prereq           | -9.08       | Relationship |
| 5    | c1_K_逻辑地址空间_计算机科学与技术_is_prereq      | -9.08       | Relationship |
| 6    | c1_K_调度策略_计算机科学与技术_completion         | -0.00       | Completion   |
| 7    | c1_K_目录结构_计算机科学与技术_is_prereq          | +0.00       | Relationship |
| 8    | c1_K_分区表_计算机科学与技术_completion          | -0.00       | Completion   |
| 9    | c1_K_逻辑分区_计算机科学与技术_completion         | +0.00       | Completion   |
| 10   | c1_K_逻辑分区_计算机科学与技术_is_prereq          | -0.00       | Relationship |

**Observation:** Most completion features have near-zero coefficients, suggesting they don't contribute to predictions. Relationship features dominate.

### 4. Model Implementation

```python
from sklearn.linear_model import LinearRegression

model = LinearRegression()
model.fit(X_train, y_train)
```

**Library:** scikit-learn 1.7.2
**Python Version:** 3.11

---

## Training Process

### 1. Training Configuration

```
Training samples:    10
Features:           28
Target variable:    c2_completion
Optimization:       Ordinary Least Squares (closed-form solution)
```

### 2. Training Results

| Metric | Value  | Interpretation                           |
|--------|--------|------------------------------------------|
| RMSE   | 30.89% | Predictions off by ~31 percentage points |
| MAE    | 21.81% | Average error ±22 percentage points      |
| R²     | 0.4242 | Explains 42.4% of variance               |

### 3. Training Performance Assessment

**R² Score: 0.4242** 🟡 **MODERATE**
- Model captures some patterns in training data
- Explains 42% of variance (58% unexplained)
- Falls short of "good" threshold (R² > 0.7)

**RMSE: 30.89%** 🔴 **POOR**
- High prediction error
- Predictions can be off by 30+ percentage points
- Not suitable for precise predictions

**Overall Training:** Model shows weak learning even on training data.

---

## Validation Results

### 1. Validation Performance

| Metric | Value   | Interpretation                           |
|--------|---------|------------------------------------------|
| RMSE   | 54.60%  | Predictions off by ~55 percentage points |
| MAE    | 51.89%  | Average error ±52 percentage points      |
| R²     | -7.5056 | **Negative! Worse than baseline**        |

### 2. Validation Performance Assessment

**R² Score: -7.51** 🔴 **VERY POOR**
- **NEGATIVE R²** - Critical issue!
- Model performs worse than simply predicting the mean
- Indicates severe overfitting to training data
- Model has learned noise, not patterns

**RMSE: 54.60%** 🔴 **VERY POOR**
- RMSE increased by **76.8%** from training to validation
- Severe degradation in performance
- Clear sign of overfitting

### 3. Overfitting Analysis

```
Training RMSE:   30.89%
Validation RMSE: 54.60%
Increase:        +76.8%
```

**Diagnosis:** 🔴 **SEVERE OVERFITTING**

The model memorizes training examples instead of learning generalizable patterns. When presented with validation data (unseen during training), it fails catastrophically.

---

## Test Results

### 1. Test Performance

| Metric | Value  | Interpretation                           |
|--------|--------|------------------------------------------|
| RMSE   | 14.35% | Predictions off by ~14 percentage points |
| MAE    | 13.62% | Average error ±14 percentage points      |
| R²     | 0.0000 | Predicts at baseline level (mean)        |

### 2. Test Performance Assessment

**R² Score: 0.00** 🟡 **BASELINE**
- Model performs at baseline level
- Equivalent to predicting the mean of the test set
- No predictive power beyond simple average

**RMSE: 14.35%** 🟢 **GOOD**
- Surprisingly better than validation
- Suggests test set may be easier or have different characteristics
- Errors are more tolerable but still significant

### 3. Test Set Analysis

**Why is test performance better than validation?**

Possible explanations:
1. **Small sample size** (only 2 test samples) - results not statistically reliable
2. **Test set happens to be closer to training distribution**
3. **Lucky coincidence** - predictions happened to be near the mean
4. **Validation set is particularly challenging**

**Conclusion:** Cannot rely on test results due to very small sample size (n=2).

---

## Model Interpretation

### 1. Feature Importance

Based on coefficient magnitudes:

**Most Important Features:**

1. **K_文件分配 prerequisite flag** (β = -68.16)
   - If this concept IS a prerequisite, predicted completion drops by 68%
   - Strong negative relationship

2. **K_外部中断 prerequisite flag** (β = -68.16)
   - Same strong negative effect
   - Pattern suggests prerequisite presence correlates with lower C2 completion

3. **K_用户进程 prerequisite flag** (β = +42.86)
   - Positive relationship - opposite pattern
   - If this IS a prerequisite, completion increases by 43%

**Least Important Features:**
- Most C1 **completion percentages** have near-zero coefficients
- Suggests actual C1 performance doesn't predict C2 performance
- Only prerequisite relationships matter in this model

### 2. Model Behavior

**Baseline Prediction:**
```
If no prerequisite flags active: y = 68.16%
```

**Example Prediction:**
```
If K_文件分配 is a prerequisite (R=1):
  y = 68.16 - 68.16(1) = 0%

If K_用户进程 is a prerequisite (R=1):
  y = 68.16 + 42.86(1) = 111.02% (clipped to 100%)
```

**Issue:** Model relies almost entirely on relationship flags, ignoring actual performance data.

### 3. What the Model Learned

❌ **What it SHOULD learn:** C2 completion depends on how well students did on prerequisite C1 concepts

✅ **What it ACTUALLY learned:** C2 completion depends on which concepts are prerequisites (binary flag)

**Problem:** The model found a shortcut using binary flags instead of learning from actual performance data. This is a symptom of overfitting and insufficient data.

---

## Root Cause Analysis

### Issue 1: Insufficient Training Data 🔴

**The Problem:**
- Training samples: **10**
- Features: **28**
- **Ratio: 0.36 samples per feature**

**Industry Standard:**
- Minimum: 10 samples per feature
- Recommended: 20-50 samples per feature

**For This Model:**
- Minimum needed: 280 samples
- Recommended: 560-1,400 samples
- **Current: 10 samples (3.6% of minimum!)**

**Impact:**
```
Model is trying to fit 28 parameters with only 10 equations.
This is mathematically underdetermined (infinite solutions exist).
The model picks one solution that fits training data but doesn't generalize.
```

### Issue 2: Curse of Dimensionality 🔴

**Feature-to-Sample Ratio:**
```
Features / Samples = 28 / 10 = 2.8

This means there are 2.8 features PER SAMPLE!
```

**Consequence:**
- Model has too much freedom (28 degrees of freedom)
- Can fit training data perfectly by memorizing
- Cannot learn true underlying patterns
- Overfits to noise in small training set

### Issue 3: Data Distribution 🟠

**Sample Sizes:**
- Training: 10 concepts
- Validation: 3 concepts
- Test: 2 concepts

**Problems:**
1. **Validation set too small** (3 samples) for reliable evaluation
2. **Test set too small** (2 samples) - results not statistically significant
3. **High variance** in metrics due to small samples

**Statistical Reliability:**
```
Confidence Interval Width ∝ 1/√n

For n=3: CI is ±58% of actual value
For n=2: CI is ±71% of actual value
```

Results are highly unreliable!

### Issue 4: Model Complexity 🟠

**Linear regression with 28 features is too complex for:**
- 10 training samples
- Simple prerequisite relationships
- Limited domain knowledge

**Better alternatives:**
- Simpler model (5-10 features)
- Regularized regression (Ridge/Lasso)
- Feature selection before training

---

## Final Verdict

### Overall Assessment

# ❌ MODEL IS NOT READY FOR PRODUCTION

### Performance Summary

| Aspect              | Rating | Status                  |
|---------------------|--------|-------------------------|
| Training Performance| 🟡     | Moderate (R²=0.42)      |
| Validation Performance| 🔴   | **Failed (R²=-7.51)**   |
| Test Performance    | 🟡     | Unreliable (n=2)        |
| Generalization      | 🔴     | **Severe Overfitting**  |
| Data Sufficiency    | 🔴     | **Critical Shortage**   |
| Statistical Reliability| 🔴  | **Too Small Sample**    |

### Critical Issues

1. **🔴 SEVERE OVERFITTING**
   - Validation R² is negative (-7.51)
   - Model worse than predicting mean
   - Cannot generalize to new data
   - **Impact:** Predictions will be wrong on real data

2. **🔴 INSUFFICIENT DATA**
   - Only 3.6% of required minimum data
   - Need 280+ samples, have 10
   - Mathematically underdetermined
   - **Impact:** Cannot learn true patterns

3. **🔴 UNRELIABLE VALIDATION**
   - Validation set has only 3 samples
   - Test set has only 2 samples
   - Results not statistically significant
   - **Impact:** Cannot trust evaluation metrics

### Risk Assessment

**If deployed in current state:**

| Risk | Likelihood | Impact | Severity |
|------|------------|--------|----------|
| Wrong predictions | 🔴 Very High | 🔴 High | 🔴 **CRITICAL** |
| User confusion | 🔴 Very High | 🟠 Medium | 🔴 **HIGH** |
| Wrong decisions | 🔴 Very High | 🔴 High | 🔴 **CRITICAL** |
| Loss of trust | 🟡 Medium | 🔴 High | 🔴 **HIGH** |

### Use Case Restrictions

**✅ Acceptable Uses:**
- Academic demonstration of overfitting
- Proof of concept for data collection needs
- Baseline for future model comparisons

**❌ Unacceptable Uses:**
- Making actual predictions for users
- Recommending courses based on predictions
- Any production deployment
- Decision-making without human oversight

---

## Recommendations

### Priority 1: Collect More Data ⭐⭐⭐

**Target:**
- **Minimum:** 100 C2 concepts with completion data
- **Recommended:** 300+ C2 concepts
- **Ideal:** 500+ C2 concepts

**How to Collect:**
1. Expand to more fields (math, psychology)
2. Include more courses in the database
3. Wait for more user interaction data
4. Consider synthetic data generation (with caution)

**Expected Impact:**
```
With 300 samples:
- R² should improve to 0.6-0.8
- RMSE should drop to 10-15%
- Model will generalize better
```

### Priority 2: Apply Regularization ⭐⭐

**Implementation:**

```python
from sklearn.linear_model import Ridge, Lasso

# Ridge Regression (L2 regularization)
model = Ridge(alpha=1.0)

# Lasso Regression (L1 regularization + feature selection)
model = Lasso(alpha=0.1)
```

**Benefits:**
- Penalizes large coefficients
- Reduces overfitting
- Lasso automatically selects important features

**Expected Impact:**
```
Validation R² should become positive (0.1-0.3)
RMSE gap should narrow (training vs validation)
```

### Priority 3: Feature Selection ⭐⭐

**Approach 1: Remove Low-Impact Features**
```python
# Keep only features with |coefficient| > threshold
important_features = [f for f, coef in zip(features, coefficients)
                      if abs(coef) > 5.0]
```

**Approach 2: Use Only Prerequisite Flags**
```python
# 14 features instead of 28
features = [f for f in all_features if f.endswith('_is_prereq')]
```

**Expected Impact:**
```
Reduce from 28 to 8-12 features
Better sample-to-feature ratio (10/10 = 1.0)
Less overfitting
```

### Priority 4: Cross-Validation ⭐

**Implementation:**

```python
from sklearn.model_selection import cross_val_score

# 5-fold cross-validation
scores = cross_val_score(model, X, y, cv=5,
                         scoring='neg_mean_squared_error')
```

**Benefits:**
- Better utilizes limited data
- More reliable evaluation
- Reduces impact of small sample size

### Priority 5: Alternative Models ⭐

**Consider:**

1. **Ridge Regression** (most recommended)
   ```python
   Ridge(alpha=1.0)
   ```

2. **Lasso Regression** (for feature selection)
   ```python
   Lasso(alpha=0.1)
   ```

3. **ElasticNet** (combines Ridge + Lasso)
   ```python
   ElasticNet(alpha=0.1, l1_ratio=0.5)
   ```

4. **Random Forest** (non-linear, handles small data better)
   ```python
   RandomForestRegressor(n_estimators=100, max_depth=3)
   ```

### Recommended Action Plan

**Phase 1: Immediate (1-2 weeks)**
1. ✅ Re-train with Lasso regression (α=0.1)
2. ✅ Apply 5-fold cross-validation
3. ✅ Reduce to top 10 features
4. 📊 Re-evaluate and document improvement

**Phase 2: Short-term (1-2 months)**
1. 📈 Collect data to reach 50+ C2 concepts
2. 🔄 Re-train with expanded dataset
3. 🧪 Compare multiple algorithms (Ridge, Lasso, RF)
4. 📊 Select best performing model

**Phase 3: Long-term (3-6 months)**
1. 📈 Scale to 200+ C2 concepts
2. 🎯 Achieve target performance (R² > 0.7, RMSE < 15%)
3. ✅ Deploy to production with monitoring
4. 🔄 Continuous improvement with new data

---

## Appendix

### A. Detailed Metrics

**Training Set:**
```json
{
  "mse": 954.3458,
  "rmse": 30.8891,
  "mae": 21.8081,
  "r2": 0.4242
}
```

**Validation Set:**
```json
{
  "mse": 2981.2652,
  "rmse": 54.6028,
  "mae": 51.8917,
  "r2": -7.5056
}
```

**Test Set:**
```json
{
  "mse": 206.0374,
  "rmse": 14.3540,
  "mae": 13.6174,
  "r2": 0.0000
}
```

### B. Feature List

**Completion Features:**
1. c1_K_调度策略_计算机科学与技术_completion
2. c1_K_目录结构_计算机科学与技术_completion
3. c1_K_逻辑分区_计算机科学与技术_completion
4. c1_K_分区表_计算机科学与技术_completion
5. c1_K_文件分配_计算机科学与技术_completion
6. c1_K_缺页_计算机科学与技术_completion
7. c1_K_外部中断_计算机科学与技术_completion
8. c1_K_编译系统_计算机科学与技术_completion
9. c1_K_逻辑地址空间_计算机科学与技术_completion
10. c1_K_死锁检测_计算机科学与技术_completion
11. c1_K_死锁预防_计算机科学与技术_completion
12. c1_K_用户进程_计算机科学与技术_completion
13. c1_K_高速缓存_计算机科学与技术_completion
14. c1_K_文件系统一致性_计算机科学与技术_completion

**Relationship Features:**
1. c1_K_调度策略_计算机科学与技术_is_prereq
2. c1_K_目录结构_计算机科学与技术_is_prereq
3. c1_K_逻辑分区_计算机科学与技术_is_prereq
4. c1_K_分区表_计算机科学与技术_is_prereq
5. c1_K_文件分配_计算机科学与技术_is_prereq
6. c1_K_缺页_计算机科学与技术_is_prereq
7. c1_K_外部中断_计算机科学与技术_is_prereq
8. c1_K_编译系统_计算机科学与技术_is_prereq
9. c1_K_逻辑地址空间_计算机科学与技术_is_prereq
10. c1_K_死锁检测_计算机科学与技术_is_prereq
11. c1_K_死锁预防_计算机科学与技术_is_prereq
12. c1_K_用户进程_计算机科学与技术_is_prereq
13. c1_K_高速缓存_计算机科学与技术_is_prereq
14. c1_K_文件系统一致性_计算机科学与技术_is_prereq

### C. File Locations

**Model Checkpoint:**
```
prediction/checkpoints/model_20251014_224640.pkl
```

**Metrics:**
```
prediction/checkpoints/metrics_20251014_224640.json
```

**Training Data:**
```
prediction/data/train.csv
prediction/data/validation.csv
prediction/data/test.csv
prediction/data/c1_completions.csv
prediction/data/c2_completions.csv
prediction/data/prerequisites.csv
prediction/data/metadata.json
```

### D. Code to Load Model

```python
from prediction.train_model import C2CompletionPredictor

# Load the trained model
predictor = C2CompletionPredictor.load_checkpoint()

# Make predictions
c1_completions = {
    'K_文件分配_计算机科学与技术': 85.5,
    'K_调度策略_计算机科学与技术': 92.0,
    # ... (other C1 concepts)
}

prerequisite_relationships = {
    ('K_文件分配_计算机科学与技术', 'K_操作系统_计算机科学与技术'): 1,
    # ... (other relationships)
}

# Predict for specific C2
prediction = predictor.predict_c2_completion(
    c1_completions,
    prerequisite_relationships,
    c2_target='K_操作系统_计算机科学与技术'
)

print(f"Predicted completion: {prediction:.2f}%")
```

### E. References

**Dataset:** MOOCCubeX Database (Computer Science Field)
**Algorithm:** Ordinary Least Squares Linear Regression
**Library:** scikit-learn 1.7.2
**Language:** Python 3.11
**Environment:** Virtual Environment (.venv)

---

## Conclusion

This linear regression model demonstrates a classic case of **overfitting due to insufficient data**. While the model shows promise in its approach (using both C1 completion and prerequisite relationships), it cannot learn effectively with only 10 training samples for 28 features.

**The model is NOT recommended for production use in its current state.**

The primary recommendation is to **collect significantly more data** (100-300+ C2 concepts) before considering deployment. In the interim, applying regularization and feature selection can provide incremental improvements.

**Next Steps:**
1. Implement Lasso regression with cross-validation
2. Begin data collection efforts to expand C2 concept coverage
3. Re-train and re-evaluate monthly as data grows
4. Set deployment criteria: R² > 0.7, RMSE < 15%, validation set > 50 samples

---

**Report Generated:** October 14, 2025
**Model Checkpoint:** 20251014_224640
**Status:** ❌ NOT APPROVED FOR PRODUCTION