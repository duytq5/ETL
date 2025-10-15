"""Quick check of C1-C2 data with optimized queries."""

import sys
sys.path.append('/Users/duy/Documents/Master/Data Science/FinalProject/ETL')

from sqlalchemy import text
from database import engine

def run_query(query_text, params=None):
    """Execute query and return results."""
    with engine.connect() as conn:
        result = conn.execute(text(query_text), params or {})
        return result.fetchall()

def main():
    print("=" * 80)
    print("QUICK C1-C2 DATA CHECK")
    print("=" * 80)

    # Test with one C2 concept
    test_c2 = 'K_文件分配_计算机科学与技术'

    # Query 1: How many C1 prerequisites does this C2 have?
    print(f"\n1. Checking C1 prerequisites for: {test_c2}")
    q1 = """
    SELECT COUNT(DISTINCT prerequisite_concept_id) as c1_count
    FROM prerequisites
    WHERE postrequisite_concept_id = :c2_id
    """
    result = run_query(q1, {'c2_id': test_c2})
    c1_count = result[0][0]
    print(f"   Number of C1 prerequisites: {c1_count}")

    # Query 2: How many problems are mapped to these C1 concepts?
    print(f"\n2. Checking problems for C1 prerequisites...")
    q2 = """
    SELECT COUNT(DISTINCT cp.problem_id) as problem_count
    FROM prerequisites p
    INNER JOIN concept_problem cp ON p.prerequisite_concept_id = cp.concept_id
    WHERE p.postrequisite_concept_id = :c2_id
    """
    result = run_query(q2, {'c2_id': test_c2})
    c1_problems = result[0][0]
    print(f"   Total C1 problems: {c1_problems}")

    # Query 3: How many users worked on C2 problems?
    print(f"\n3. Checking C2 users...")
    q3 = """
    SELECT COUNT(DISTINCT pu.user_id) as user_count
    FROM concept_problem cp
    INNER JOIN problem_user pu ON cp.problem_id = pu.problem_id
    WHERE cp.concept_id = :c2_id
    """
    result = run_query(q3, {'c2_id': test_c2})
    c2_users = result[0][0]
    print(f"   Total C2 users: {c2_users}")

    # Query 4: Sample 5 users and check if they worked on C1
    print(f"\n4. Sampling 5 C2 users and checking C1 work...")
    q4 = """
    WITH sample_users AS (
        SELECT DISTINCT pu.user_id
        FROM concept_problem cp
        INNER JOIN problem_user pu ON cp.problem_id = pu.problem_id
        WHERE cp.concept_id = :c2_id
        LIMIT 5
    )
    SELECT
        su.user_id,
        COUNT(DISTINCT pu_c1.problem_id) as c1_problems_done
    FROM sample_users su
    LEFT JOIN (
        SELECT p.prerequisite_concept_id
        FROM prerequisites p
        WHERE p.postrequisite_concept_id = :c2_id
    ) c1 ON 1=1
    LEFT JOIN concept_problem cp_c1 ON c1.prerequisite_concept_id = cp_c1.concept_id
    LEFT JOIN problem_user pu_c1 ON cp_c1.problem_id = pu_c1.problem_id
                                  AND pu_c1.user_id = su.user_id
    GROUP BY su.user_id
    ORDER BY c1_problems_done DESC
    """
    results = run_query(q4, {'c2_id': test_c2})

    print("\n   User ID                          | C1 Problems Done")
    print("   " + "-" * 50)
    users_with_c1 = 0
    for row in results:
        user_id, c1_done = row
        if c1_done > 0:
            users_with_c1 += 1
        print(f"   {user_id:<32} | {c1_done}")

    users_without_c1 = len(results) - users_with_c1

    print(f"\n   Users with C1 work: {users_with_c1}/5")
    print(f"   Users without C1 work: {users_without_c1}/5")

    # Summary
    print("\n" + "=" * 80)
    print("ANALYSIS")
    print("=" * 80)

    if c1_problems == 0:
        print("\n⚠️  ISSUE FOUND: No problems mapped to C1 concepts!")
        print("    This explains why users have has_worked_on_c1 = 0")
        print("    The concept_problem table doesn't link C1 concepts to problems.")
    elif users_without_c1 > users_with_c1:
        print(f"\n⚠️  Most sampled users ({users_without_c1}/{len(results)}) haven't worked on C1")
        print(f"    Even though {c1_problems} C1 problems exist.")
        print("    This suggests users jump directly to advanced concepts.")
    else:
        print("\n✓ Data looks reasonable - users are working on prerequisites.")

    print("\n" + "=" * 80)

if __name__ == "__main__":
    main()