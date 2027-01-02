# Mock log

| Date | Round | Score | Minutes | Missed |
|---|---|---|---|---|
| 2026-12-31 | pseudocode/01-kv-transactions | untimed, not scored | – | get did not match on the key; no-transaction cases for set, delete, commit and rollback; delete took a value; nested commit not spelled out |
| 2027-01-01 | pseudocode/02-two-clients | borderline, spoken verdict, rubric not scored | 45 | did not trace two clients before judging the design (called write skew a weakness, but the design stops it); each client needs its own read and write tables; get did not return the transaction's own writes; commit did not say which timestamp it stores; abort did not release the commit lock; needed nudges for check-and-write as one step and for deadlock |
