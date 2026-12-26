# M7 AI judgment
AI (Claude) profiled the data and wrote the SQL, experiment code, dashboard and drafts, plus an "ask the data" chat (chat.py).

Checks run: Q1, Q3 and the two Q6 figures were recomputed in pandas, separately from the SQL, and matched; city from store_id was compared with the spelling map (0 mismatches); UTC rows were confirmed to be exactly the legacy_pos rows.

Where AI was wrong:
- It first read timestamps running to 23 Nov as the data exceeding 16 weeks. Splitting by status showed these were only refunds, logged 6 hours after the order.
- Its first analysis code crashed: DuckDB returned decimals that pandas could not mix with floats, and the weekly novelty test read a stale copy of the user table. Both were fixed and rerun.

My own checks: (add what you verified yourself)
