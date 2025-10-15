"""
Script to verify C1-C2 prerequisite relationships and user data.
Checks if the query logic is correct by analyzing the data.
"""

import sys
sys.path.append('/Users/duy/Documents/Master/Data Science/FinalProject/ETL')

from sqlalchemy import text
from database import engine
import pandas as pd

def main():
    # Use the existing engine from database module
    print(f"Using database engine: {engine.url}")

    print("=" * 80)
    print("CHECKING C1-C2 PREREQUISITE DATA")
    print("=" * 80)

    # Test concepts
    test_c2_concepts = [
        'K_文件分配_计算机科学与技术',
        'K_死锁检测_计算机科学与技术',
        'K_高速缓存_计算机科学与技术'
    ]

    # Query 1: Check how many C1 prerequisites exist for each C2
    print("\n1. Checking C1 prerequisites for C2 concepts...")
    query1 = text("""
    SELECT
        p.postrequisite_concept_id AS c2_id,
        c2.name AS c2_name,
        COUNT(DISTINCT p.prerequisite_concept_id) AS c1_count,
        COUNT(DISTINCT cp.problem_id) AS total_c1_problems,
        COUNT(DISTINCT pu.user_id) AS users_on_c1_problems
    FROM prerequisites p
    INNER JOIN concepts c2 ON p.postrequisite_concept_id = c2.id
    LEFT JOIN concept_problem cp ON p.prerequisite_concept_id = cp.concept_id
    LEFT JOIN problem_user pu ON cp.problem_id = pu.problem_id
    WHERE p.postrequisite_concept_id IN :concepts
    GROUP BY p.postrequisite_concept_id, c2.name
    ORDER BY c2.name
    """)

    df1 = pd.read_sql(query1, engine, params={'concepts': tuple(test_c2_concepts)})
    print("\nC2 Concept Summary:")
    print(df1.to_string(index=False))

    # Query 2: For each C2, show sample C1 prerequisites with their problem counts
    print("\n" + "=" * 80)
    print("2. Detailed C1 prerequisite breakdown...")
    query2 = text("""
    SELECT
        c2.name AS c2_name,
        c1.id AS c1_id,
        c1.name AS c1_name,
        COUNT(DISTINCT cp.problem_id) AS c1_problem_count,
        COUNT(DISTINCT pu.user_id) AS users_on_c1
    FROM prerequisites p
    INNER JOIN concepts c2 ON p.postrequisite_concept_id = c2.id
    INNER JOIN concepts c1 ON p.prerequisite_concept_id = c1.id
    LEFT JOIN concept_problem cp ON c1.id = cp.concept_id
    LEFT JOIN problem_user pu ON cp.problem_id = pu.problem_id
    WHERE p.postrequisite_concept_id IN :concepts
    GROUP BY c2.name, c1.id, c1.name
    ORDER BY c2.name, c1_problem_count DESC
    LIMIT 20
    """)

    df2 = pd.read_sql(query2, engine, params={'concepts': tuple(test_c2_concepts)})
    print("\nC1 Prerequisites (showing top 20 by problem count):")
    print(df2.to_string(index=False))

    # Query 3: Check users working on C2 and whether they worked on C1
    print("\n" + "=" * 80)
    print("3. Sample users working on C2 (first C2 concept only)...")
    query3 = text("""
    WITH c2_users AS (
        SELECT DISTINCT
            cp.concept_id AS c2_concept_id,
            pu.user_id
        FROM concept_problem cp
        INNER JOIN problem_user pu ON cp.problem_id = pu.problem_id
        WHERE cp.concept_id = :c2_concept
        LIMIT 10
    ),
    c1_concepts AS (
        SELECT DISTINCT prerequisite_concept_id AS c1_concept_id
        FROM prerequisites
        WHERE postrequisite_concept_id = :c2_concept
    )
    SELECT
        c2u.user_id,
        COUNT(DISTINCT cp_c1.problem_id) AS c1_problems_attempted,
        CASE
            WHEN COUNT(DISTINCT cp_c1.problem_id) > 0 THEN 1
            ELSE 0
        END AS has_worked_on_c1
    FROM c2_users c2u
    LEFT JOIN c1_concepts c1 ON 1=1
    LEFT JOIN concept_problem cp_c1 ON c1.c1_concept_id = cp_c1.concept_id
    LEFT JOIN problem_user pu_c1 ON cp_c1.problem_id = pu_c1.problem_id
                                  AND pu_c1.user_id = c2u.user_id
    GROUP BY c2u.user_id
    ORDER BY has_worked_on_c1 DESC, c1_problems_attempted DESC
    """)

    df3 = pd.read_sql(query3, engine, params={'c2_concept': test_c2_concepts[0]})
    print(f"\nSample users for: {test_c2_concepts[0]}")
    print(df3.to_string(index=False))

    # Summary statistics
    print("\n" + "=" * 80)
    print("SUMMARY STATISTICS")
    print("=" * 80)

    users_with_c1 = df3[df3['has_worked_on_c1'] == 1].shape[0]
    users_without_c1 = df3[df3['has_worked_on_c1'] == 0].shape[0]
    total_users = df3.shape[0]

    print(f"\nUsers with C1 work: {users_with_c1} ({users_with_c1/total_users*100:.1f}%)")
    print(f"Users without C1 work: {users_without_c1} ({users_without_c1/total_users*100:.1f}%)")
    print(f"Total users sampled: {total_users}")

    if users_without_c1 > users_with_c1:
        print("\n⚠️  WARNING: Most users haven't worked on C1 prerequisites!")
        print("    Possible reasons:")
        print("    1. C1 concepts have few/no problems mapped")
        print("    2. Users jump directly to advanced concepts")
        print("    3. concept_problem mapping is incomplete")
    else:
        print("\n✓ Data looks normal - users are working on prerequisites")

    # Query 4: Check overall statistics
    print("\n" + "=" * 80)
    print("4. Overall dataset statistics...")
    query4 = text("""
    SELECT
        'Total Concepts' AS metric,
        COUNT(*) AS count
    FROM concepts
    UNION ALL
    SELECT
        'Total Prerequisites',
        COUNT(*)
    FROM prerequisites
    UNION ALL
    SELECT
        'Total Problems',
        COUNT(*)
    FROM problems
    UNION ALL
    SELECT
        'Problems with Concepts',
        COUNT(DISTINCT problem_id)
    FROM concept_problem
    UNION ALL
    SELECT
        'Total Users',
        COUNT(DISTINCT user_id)
    FROM problem_user
    UNION ALL
    SELECT
        'Total Problem Attempts',
        COUNT(*)
    FROM problem_user
    """)

    df4 = pd.read_sql(query4, engine)
    print("\nDataset Overview:")
    print(df4.to_string(index=False))

    print("\n" + "=" * 80)
    print("Analysis complete!")
    print("=" * 80)

if __name__ == "__main__":
    main()