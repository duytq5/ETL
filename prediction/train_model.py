"""
Train linear regression model to predict C2 completion based on C1 completions.

Model: y = β0 + β1*X1 + β2*X2 + ... + βn*Xn + γ1*R1 + γ2*R2 + ... + γn*Rn
where:
- y: C2 completion percentage
- X1, X2, ..., Xn: C1 completion percentages
- R1, R2, ..., Rn: Binary prerequisite relationship flags
"""

import sys
sys.path.append('/Users/duy/Documents/Master/Data Science/FinalProject/ETL')

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import pickle
import json
from pathlib import Path
from datetime import datetime

class C2CompletionPredictor:
    """Linear regression model for predicting C2 completion from C1 data."""

    def __init__(self):
        self.model = LinearRegression()
        self.c1_ids = []
        self.feature_names = []
        self.is_trained = False
        self.training_metrics = {}

    def train(self, train_df, val_df=None):
        """
        Train the linear regression model.

        Parameters:
        -----------
        train_df : DataFrame
            Training data with features and target
        val_df : DataFrame, optional
            Validation data for evaluation
        """
        print("Training linear regression model...")

        # Prepare features and target
        X_train, y_train, feature_names = self._prepare_features(train_df)

        # Train model
        self.model.fit(X_train, y_train)
        self.feature_names = feature_names
        self.is_trained = True

        # Evaluate on training set
        train_pred = self.model.predict(X_train)
        train_metrics = self._calculate_metrics(y_train, train_pred, "Training")

        self.training_metrics['train'] = train_metrics

        # Evaluate on validation set if provided
        if val_df is not None:
            X_val, y_val, _ = self._prepare_features(val_df)
            val_pred = self.model.predict(X_val)
            val_metrics = self._calculate_metrics(y_val, val_pred, "Validation")
            self.training_metrics['validation'] = val_metrics

        # Store model coefficients
        self.training_metrics['coefficients'] = {
            'intercept': float(self.model.intercept_),
            'features': {name: float(coef) for name, coef in zip(feature_names, self.model.coef_)}
        }

        print("\n✓ Model trained successfully!")

    def test(self, test_df):
        """
        Evaluate model on test set.

        Parameters:
        -----------
        test_df : DataFrame
            Test data
        """
        if not self.is_trained:
            raise ValueError("Model must be trained before testing!")

        print("\nEvaluating on test set...")

        X_test, y_test, _ = self._prepare_features(test_df)
        test_pred = self.model.predict(X_test)
        test_metrics = self._calculate_metrics(y_test, test_pred, "Test")

        self.training_metrics['test'] = test_metrics

        return test_metrics

    def predict_c2_completion(self, c1_completions, prerequisite_relationships, c2_target=None):
        """
        Predict completion percentage of C2 based on C1 completions.

        Parameters:
        -----------
        c1_completions : dict
            Completion percentages for C1 concepts.
            Format: {'c1_id': completion_percentage, ...}
            Example: {'K_文件分配_计算机科学与技术': 85.5}

        prerequisite_relationships : dict
            Indicates which C1 courses are prerequisites for which C2 courses.
            Format: {('c1_id', 'c2_id'): is_prerequisite, ...}
            Example: {('K_文件分配_计算机科学与技术', 'K_操作系统_计算机科学与技术'): 1}

        c2_target : str, optional
            The specific C2 course to predict. If None, predicts for all C2 courses.

        Returns:
        --------
        dict or float
            Predicted completion percentage(s) for C2 course(s)
        """
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions!")

        # Get unique C2 IDs
        c2_ids = set(c2_id for _, c2_id in prerequisite_relationships.keys())

        if c2_target is not None:
            if c2_target not in c2_ids:
                raise ValueError(f"C2 target '{c2_target}' not found in prerequisite relationships")
            c2_ids = {c2_target}

        predictions = {}

        for c2_id in c2_ids:
            # Build feature vector for this C2
            features = []

            for c1_id in self.c1_ids:
                # C1 completion percentage
                features.append(c1_completions.get(c1_id, 0.0))

                # Prerequisite relationship flag
                is_prereq = prerequisite_relationships.get((c1_id, c2_id), 0)
                features.append(is_prereq)

            # Predict
            X = np.array([features])
            prediction = self.model.predict(X)[0]

            # Clip prediction to [0, 100] range
            prediction = np.clip(prediction, 0, 100)

            predictions[c2_id] = float(prediction)

        if c2_target is not None:
            return predictions[c2_target]

        return predictions

    def _prepare_features(self, df):
        """Extract features and target from DataFrame."""
        # Get all feature columns (everything except c2_id and c2_completion)
        feature_cols = [col for col in df.columns if col not in ['c2_id', 'c2_completion']]

        # Extract C1 IDs from completion columns
        completion_cols = [col for col in feature_cols if col.endswith('_completion')]
        c1_ids = []
        for col in completion_cols:
            # Remove 'c1_' prefix and '_completion' suffix
            c1_id = col[3:-11]  # c1_ is 3 chars, _completion is 11 chars
            c1_ids.append(c1_id)

        if not self.c1_ids:
            self.c1_ids = c1_ids

        X = df[feature_cols].values
        y = df['c2_completion'].values

        return X, y, feature_cols

    def _calculate_metrics(self, y_true, y_pred, dataset_name):
        """Calculate evaluation metrics."""
        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)
        mae = mean_absolute_error(y_true, y_pred)
        r2 = r2_score(y_true, y_pred)

        print(f"\n{dataset_name} Metrics:")
        print(f"  RMSE: {rmse:.4f}")
        print(f"  MAE:  {mae:.4f}")
        print(f"  R²:   {r2:.4f}")

        return {
            'mse': float(mse),
            'rmse': float(rmse),
            'mae': float(mae),
            'r2': float(r2)
        }

    def save_checkpoint(self, checkpoint_dir='prediction/checkpoints'):
        """Save model checkpoint."""
        if not self.is_trained:
            raise ValueError("Model must be trained before saving!")

        checkpoint_path = Path(checkpoint_dir)
        checkpoint_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Save model
        model_file = checkpoint_path / f'model_{timestamp}.pkl'
        with open(model_file, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'c1_ids': self.c1_ids,
                'feature_names': self.feature_names
            }, f)

        # Save metrics
        metrics_file = checkpoint_path / f'metrics_{timestamp}.json'
        with open(metrics_file, 'w') as f:
            json.dump(self.training_metrics, f, indent=2)

        # Save latest checkpoint reference
        latest_file = checkpoint_path / 'latest.txt'
        with open(latest_file, 'w') as f:
            f.write(timestamp)

        print(f"\n✓ Model checkpoint saved:")
        print(f"  {model_file}")
        print(f"  {metrics_file}")

        return timestamp

    @classmethod
    def load_checkpoint(cls, checkpoint_dir='prediction/checkpoints', timestamp=None):
        """Load model from checkpoint."""
        checkpoint_path = Path(checkpoint_dir)

        # Get timestamp
        if timestamp is None:
            latest_file = checkpoint_path / 'latest.txt'
            if not latest_file.exists():
                raise ValueError("No checkpoint found!")
            with open(latest_file, 'r') as f:
                timestamp = f.read().strip()

        # Load model
        model_file = checkpoint_path / f'model_{timestamp}.pkl'
        with open(model_file, 'rb') as f:
            checkpoint = pickle.load(f)

        # Load metrics
        metrics_file = checkpoint_path / f'metrics_{timestamp}.json'
        with open(metrics_file, 'r') as f:
            metrics = json.load(f)

        # Reconstruct predictor
        predictor = cls()
        predictor.model = checkpoint['model']
        predictor.c1_ids = checkpoint['c1_ids']
        predictor.feature_names = checkpoint['feature_names']
        predictor.is_trained = True
        predictor.training_metrics = metrics

        print(f"✓ Model loaded from checkpoint: {timestamp}")

        return predictor


def main():
    print("=" * 80)
    print("TRAINING C2 COMPLETION PREDICTION MODEL")
    print("=" * 80)

    # Load data
    print("\nLoading prepared datasets...")
    data_dir = Path('prediction/data')

    train_df = pd.read_csv(data_dir / 'train.csv')
    val_df = pd.read_csv(data_dir / 'validation.csv')
    test_df = pd.read_csv(data_dir / 'test.csv')

    print(f"  Train: {len(train_df)} samples")
    print(f"  Validation: {len(val_df)} samples")
    print(f"  Test: {len(test_df)} samples")

    # Train model
    print("\n" + "=" * 80)
    predictor = C2CompletionPredictor()
    predictor.train(train_df, val_df)

    # Test model
    print("\n" + "=" * 80)
    predictor.test(test_df)

    # Save checkpoint
    print("\n" + "=" * 80)
    print("Saving model checkpoint...")
    timestamp = predictor.save_checkpoint()

    # Display model summary
    print("\n" + "=" * 80)
    print("MODEL SUMMARY")
    print("=" * 80)

    coeffs = predictor.training_metrics['coefficients']
    print(f"\nIntercept: {coeffs['intercept']:.4f}")
    print("\nTop 10 feature coefficients (by absolute value):")

    sorted_coeffs = sorted(coeffs['features'].items(), key=lambda x: abs(x[1]), reverse=True)
    for i, (feature, coef) in enumerate(sorted_coeffs[:10], 1):
        print(f"  {i:2d}. {feature:50s} = {coef:8.4f}")

    print("\n" + "=" * 80)
    print("TRAINING COMPLETE!")
    print("=" * 80)
    print(f"\nModel checkpoint: {timestamp}")
    print("\nTo use the model:")
    print("  from prediction.train_model import C2CompletionPredictor")
    print("  predictor = C2CompletionPredictor.load_checkpoint()")
    print("  predictions = predictor.predict_c2_completion(c1_completions, prereq_relationships)")

if __name__ == "__main__":
    main()