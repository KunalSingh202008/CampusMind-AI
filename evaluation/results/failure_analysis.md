# Three Worst Failures Analysis

## 1. Q07 (EASY)
- **Question:** What grade is assigned when a student fails due to shortage of attendance?
- **Expected Answer:** Grade FR is assigned for failure due to shortage of attendance, requiring the student to repeat the course.
- **Actual Answer:** The information about grades assigned when a student fails due to shortage of attendance is not explicitly mentioned in the supplied document. 

This information could not be found in the supplied document.
- **Ground-Truth Pages:** [20] | **Retrieved Pages:** [196, 20, 198, 198]
- **Failure Component:** `retrieval / chunking`
- **Why It Failed:** False refusal on an answerable question (retrieval missed or threshold too high).
- **Proposed Fix:** Lower similarity_threshold slightly (e.g., 0.30 -> 0.25) or add hybrid BM25 + dense vector re-ranking for exact course codes/tables.
- **How to Test:** Run retrieval recall@4 on the missed ground-truth pages and verify the target page appears in top-4.

## 2. Q15 (HARD)
- **Question:** What are the three mandatory industry/orientation activities specified under Section E (Mandatory Visits/Workshop/Expert Lectures)?
- **Expected Answer:** 1) One industrial visit every semester for each branch; 2) A one-week workshop during winter break after the fifth semester on professional/industry/entrepreneurial orientation; 3) At least one expert lecture per semester for each branch.
- **Actual Answer:** The three mandatory industry/orientation activities specified under Section E (Mandatory Visits/Workshop/Expert Lectures) are not explicitly listed in the retrieved document evidence.
- **Ground-Truth Pages:** [19] | **Retrieved Pages:** [189, 191, 190, 189]
- **Failure Component:** `retrieval / chunking`
- **Why It Failed:** Missing key facts ['industrial visit', 'one-week workshop'] (1/3 matched); Retrieval missed ground-truth pages [19]; got [189, 191, 190, 189]
- **Proposed Fix:** Lower similarity_threshold slightly (e.g., 0.30 -> 0.25) or add hybrid BM25 + dense vector re-ranking for exact course codes/tables.
- **How to Test:** Run retrieval recall@4 on the missed ground-truth pages and verify the target page appears in top-4.
