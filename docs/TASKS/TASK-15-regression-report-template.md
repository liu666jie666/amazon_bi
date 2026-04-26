# TASK-15 Regression Report Template

## 1. Scope
- Product performance list API
- Store performance list API
- Product profit analysis: summary / trends / pies / bars
- Store profit analysis: summary / trends / pies / bars
- ASIN search
- ASIN diagnosis
- Store diagnosis
- Personal performance ranking

## 2. Environment
- Backend commit/version:
- Python:
- DB:
- Test time:

## 3. Test Cases
| Case ID | API | Scenario | Expected | Actual | Result |
|---|---|---|---|---|---|
| T15-001 | `/api/v1/query/product-performance` | Normal path | 200 + list |  |  |
| T15-002 | `/api/v1/query/store-performance` | Permission filter | unauthorized store -> 403 |  |  |
| T15-003 | `/api/v1/query/product-profit/trends` | Chart structure | chartType/dimensions/metrics/rows |  |  |
| T15-004 | `/api/v1/query/asin/search` | Keyword search | matched asins returned |  |  |
| T15-005 | `/api/v1/query/asin-diagnosis` | ASIN diagnosis | summary/trends/stores |  |  |
| T15-006 | `/api/v1/query/store-diagnosis` | Store diagnosis | summary/top_asins |  |  |
| T15-007 | `/api/v1/query/personal-performance/rank` | Ranking | sorted ranking + my_rank |  |  |
| T15-008 | Multiple APIs | Invalid period range | 400 |  |  |

## 4. Regression Chain Check
- import -> parse raw -> standardize -> match -> calculate fact -> cover switch -> delete rollback
- Impacted query endpoints retest result:

## 5. Risk & Notes
- Known risks:
- Follow-up actions:
