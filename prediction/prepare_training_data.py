"""
Prepare training data for C2 completion prediction based on C1 completion.

This script:
1. Fetches C1 completion percentages
2. Fetches C2 completion percentages
3. Fetches C1-C2 prerequisite relationships
4. Splits data into train/validation/test sets (70-20-10) by C2 concepts
5. Saves prepared datasets for model training
"""

import sys
sys.path.append('/Users/duy/Documents/Master/Data Science/FinalProject/ETL')

import pandas as pd
import numpy as np
from sqlalchemy import text
from database import engine
import json
from pathlib import Path

def fetch_c1_completions():
    """Fetch C1 concept completion percentages."""
    print("Fetching C1 completion data...")

    query = text("""
    WITH c2_list AS (
        SELECT
              c.id AS concept_id,
              c.name AS concept_name
        FROM concepts c
        INNER JOIN (
          SELECT DISTINCT postrequisite_concept_id AS concept_id
          FROM prerequisites
          WHERE field = 'cs'
        ) AS filtered_concepts ON c.id = filtered_concepts.concept_id
    ),
    c1_list AS (
      SELECT DISTINCT
          p.prerequisite_concept_id AS concept_id,
          c.name AS concept_name
      FROM prerequisites p
      INNER JOIN c2_list ON p.postrequisite_concept_id = c2_list.concept_id
      INNER JOIN concepts c ON p.prerequisite_concept_id = c.id
    )
    SELECT
      cp.concept_id,
      COUNT(DISTINCT pu.problem_id) AS total_problems,
      COUNT(DISTINCT pu.user_id) AS total_users,
      SUM(pn.normalized_score) AS total_max_normalized_score,
      SUM(CASE
          WHEN pu.score IS NOT NULL AND pn.original_score IS NOT NULL AND pn.original_score > 0
              THEN (pu.score / pn.original_score) * pn.normalized_score
          WHEN pu.score IS NOT NULL AND (pn.original_score IS NULL OR pn.original_score = 0)
              THEN pu.score
          WHEN pu.is_correct = 1 THEN pn.normalized_score
          ELSE 0
      END) AS total_user_normalized_score,
      (SUM(CASE
          WHEN pu.score IS NOT NULL AND pn.original_score IS NOT NULL AND pn.original_score > 0
              THEN (pu.score / pn.original_score) * pn.normalized_score
          WHEN pu.score IS NOT NULL AND (pn.original_score IS NULL OR pn.original_score = 0)
              THEN pu.score
          WHEN pu.is_correct = 1 THEN pn.normalized_score
          ELSE 0
      END) / NULLIF(SUM(pn.normalized_score), 0)) * 100 AS completion_percentage
    FROM problem_user pu
    JOIN problems p ON p.id = pu.problem_id
    JOIN concept_problem cp ON cp.problem_id = p.id
    JOIN problems_normalized pn ON pn.id = p.id
    WHERE cp.concept_id IN (select concept_id from c1_list)
    GROUP BY cp.concept_id
    ORDER BY total_max_normalized_score DESC
    """)

    df = pd.read_sql(query, engine)
    print(f"  Found {len(df)} C1 concepts with completion data")
    return df

def fetch_c2_completions():
    """Fetch C2 concept completion percentages."""
    print("Fetching C2 completion data...")

    query = text("""
    WITH c2_list AS (
        SELECT
              c.id AS concept_id,
              c.name AS concept_name
        FROM concepts c
        INNER JOIN (
          SELECT DISTINCT postrequisite_concept_id AS concept_id
          FROM prerequisites
          WHERE field = 'cs'
        ) AS filtered_concepts ON c.id = filtered_concepts.concept_id
    )
    SELECT
      cp.concept_id,
      COUNT(DISTINCT pu.problem_id) AS total_problems,
      COUNT(DISTINCT pu.user_id) AS total_users,
      SUM(pn.normalized_score) AS total_max_normalized_score,
      SUM(CASE
          WHEN pu.score IS NOT NULL AND pn.original_score IS NOT NULL AND pn.original_score > 0
              THEN (pu.score / pn.original_score) * pn.normalized_score
          WHEN pu.score IS NOT NULL AND (pn.original_score IS NULL OR pn.original_score = 0)
              THEN pu.score
          WHEN pu.is_correct = 1 THEN pn.normalized_score
          ELSE 0
      END) AS total_user_normalized_score,
      (SUM(CASE
          WHEN pu.score IS NOT NULL AND pn.original_score IS NOT NULL AND pn.original_score > 0
              THEN (pu.score / pn.original_score) * pn.normalized_score
          WHEN pu.score IS NOT NULL AND (pn.original_score IS NULL OR pn.original_score = 0)
              THEN pu.score
          WHEN pu.is_correct = 1 THEN pn.normalized_score
          ELSE 0
      END) / NULLIF(SUM(pn.normalized_score), 0)) * 100 AS completion_percentage
    FROM problem_user pu
    JOIN problems p ON p.id = pu.problem_id
    JOIN concept_problem cp ON cp.problem_id = p.id
    JOIN problems_normalized pn ON pn.id = p.id
    WHERE cp.concept_id IN (select concept_id from c2_list)
    GROUP BY cp.concept_id
    ORDER BY total_max_normalized_score DESC
    """)

    df = pd.read_sql(query, engine)
    print(f"  Found {len(df)} C2 concepts with completion data")
    return df

def fetch_prerequisite_relationships():
    """Fetch C1-C2 prerequisite relationships."""
    print("Fetching C1-C2 prerequisite relationships...")

    query = text("""
    SELECT
        p.prerequisite_concept_id AS c1_id,
        p.postrequisite_concept_id AS c2_id,
        1 AS is_prerequisite
    FROM prerequisites p
    WHERE p.field = 'cs'
    """)

    df = pd.read_sql(query, engine)
    print(f"  Found {len(df)} prerequisite relationships")
    return df

def create_feature_matrix(c1_df, c2_df, prereq_df):
    """
    Create feature matrix for training.

    For each C2 concept, create features:
    - C1 completion percentages for all C1 concepts
    - Binary flags indicating prerequisite relationships

    Returns:
    --------
    DataFrame with columns:
        - c2_id: C2 concept ID (target)
        - c1_<id>_completion: Completion percentage for C1 concept
        - c1_<id>_is_prereq: Binary flag (1 if prerequisite, 0 otherwise)
        - c2_completion: Target variable (C2 completion percentage)
    """
    print("\nCreating feature matrix...")

    # Get list of all C1 and C2 concepts
    c1_ids = c1_df['concept_id'].unique()
    c2_ids = c2_df['concept_id'].unique()

    print(f"  C1 concepts: {len(c1_ids)}")
    print(f"  C2 concepts: {len(c2_ids)}")

    # Create C1 completion lookup
    c1_completion_dict = dict(zip(c1_df['concept_id'], c1_df['completion_percentage']))

    # Create C2 completion lookup
    c2_completion_dict = dict(zip(c2_df['concept_id'], c2_df['completion_percentage']))

    # Create prerequisite lookup: {(c1_id, c2_id): 1}
    prereq_dict = {}
    for _, row in prereq_df.iterrows():
        prereq_dict[(row['c1_id'], row['c2_id'])] = 1

    # Build feature matrix
    data = []
    for c2_id in c2_ids:
        if c2_id not in c2_completion_dict:
            continue  # Skip C2 without completion data

        row = {'c2_id': c2_id}

        # Add C1 features
        for c1_id in c1_ids:
            # Completion percentage feature
            row[f'c1_{c1_id}_completion'] = c1_completion_dict.get(c1_id, 0.0)

            # Prerequisite relationship feature
            row[f'c1_{c1_id}_is_prereq'] = prereq_dict.get((c1_id, c2_id), 0)

        # Add target variable
        row['c2_completion'] = c2_completion_dict[c2_id]

        data.append(row)

    df = pd.DataFrame(data)
    print(f"  Created feature matrix with shape: {df.shape}")
    print(f"  Features: {df.shape[1] - 2} (excluding c2_id and target)")

    return df

def split_data(df, train_ratio=0.7, val_ratio=0.2, test_ratio=0.1, random_seed=42):
    """
    Split data into train/validation/test sets by C2 concepts.

    Parameters:
    -----------
    df : DataFrame
        Feature matrix with c2_id column
    train_ratio : float
        Proportion for training set (default 0.7)
    val_ratio : float
        Proportion for validation set (default 0.2)
    test_ratio : float
        Proportion for test set (default 0.1)
    random_seed : int
        Random seed for reproducibility

    Returns:
    --------
    tuple of (train_df, val_df, test_df)
    """
    print(f"\nSplitting data: {train_ratio*100:.0f}% train, {val_ratio*100:.0f}% val, {test_ratio*100:.0f}% test")

    np.random.seed(random_seed)

    # Shuffle C2 concepts
    c2_ids = df['c2_id'].unique()
    np.random.shuffle(c2_ids)

    # Calculate split points
    n = len(c2_ids)
    train_end = int(n * train_ratio)
    val_end = train_end + int(n * val_ratio)

    # Split C2 IDs
    train_c2_ids = c2_ids[:train_end]
    val_c2_ids = c2_ids[train_end:val_end]
    test_c2_ids = c2_ids[val_end:]

    # Split dataframes
    train_df = df[df['c2_id'].isin(train_c2_ids)].reset_index(drop=True)
    val_df = df[df['c2_id'].isin(val_c2_ids)].reset_index(drop=True)
    test_df = df[df['c2_id'].isin(test_c2_ids)].reset_index(drop=True)

    print(f"  Train: {len(train_df)} samples ({len(train_c2_ids)} C2 concepts)")
    print(f"  Validation: {len(val_df)} samples ({len(val_c2_ids)} C2 concepts)")
    print(f"  Test: {len(test_df)} samples ({len(test_c2_ids)} C2 concepts)")

    return train_df, val_df, test_df

def save_datasets(train_df, val_df, test_df, c1_df, c2_df, prereq_df, output_dir='prediction/data'):
    """Save datasets and metadata to files."""
    print(f"\nSaving datasets to {output_dir}...")

    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Save feature matrices
    train_df.to_csv(output_path / 'train.csv', index=False)
    val_df.to_csv(output_path / 'validation.csv', index=False)
    test_df.to_csv(output_path / 'test.csv', index=False)

    # Save raw data
    c1_df.to_csv(output_path / 'c1_completions.csv', index=False)
    c2_df.to_csv(output_path / 'c2_completions.csv', index=False)
    prereq_df.to_csv(output_path / 'prerequisites.csv', index=False)

    # Save metadata
    metadata = {
        'n_c1_concepts': len(c1_df),
        'n_c2_concepts': len(c2_df),
        'n_prerequisites': len(prereq_df),
        'n_features': train_df.shape[1] - 2,  # Excluding c2_id and target
        'train_samples': len(train_df),
        'val_samples': len(val_df),
        'test_samples': len(test_df),
        'feature_columns': [col for col in train_df.columns if col not in ['c2_id', 'c2_completion']]
    }

    with open(output_path / 'metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)

    print(f"  ✓ Saved train.csv ({len(train_df)} rows)")
    print(f"  ✓ Saved validation.csv ({len(val_df)} rows)")
    print(f"  ✓ Saved test.csv ({len(test_df)} rows)")
    print(f"  ✓ Saved c1_completions.csv")
    print(f"  ✓ Saved c2_completions.csv")
    print(f"  ✓ Saved prerequisites.csv")
    print(f"  ✓ Saved metadata.json")

def main():
    print("=" * 80)
    print("PREPARING TRAINING DATA FOR C2 COMPLETION PREDICTION")
    print("=" * 80)

    # Step 1: Fetch data
    c1_df = fetch_c1_completions()
    c2_df = fetch_c2_completions()
    prereq_df = fetch_prerequisite_relationships()

    # Step 2: Create feature matrix
    feature_df = create_feature_matrix(c1_df, c2_df, prereq_df)

    # Step 3: Split data
    train_df, val_df, test_df = split_data(feature_df)

    # Step 4: Save datasets
    save_datasets(train_df, val_df, test_df, c1_df, c2_df, prereq_df)

    print("\n" + "=" * 80)
    print("DATA PREPARATION COMPLETE!")
    print("=" * 80)
    print("\nNext steps:")
    print("  1. Review data files in prediction/data/")
    print("  2. Train model using train.csv")
    print("  3. Validate using validation.csv")
    print("  4. Test final model using test.csv")

if __name__ == "__main__":
    main()