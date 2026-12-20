## dev set

Evaluated 30 labelled complaints in **rules** mode.

| Metric | Score |
|---|---|
| Customer name | 100% |
| Product name | 100% |
| Product strength | 100% |
| Batch number | 100% |
| Manufacturing date | 100% |
| Expiry date | 100% |
| Quantity affected | 97% |
| Complaint date | 100% |
| **All 8 fields** | **100%** |
| **Category** | **100%** |
| **Severity** | **100%** |
| **Adverse-event recall** | **100%** |
| Adverse-event false alarms | 0 |

Category confusion matrix (rows = expected, columns = predicted):

| expected \ predicted | Adverse Event | Product Quality | Packaging | Delivery | Other |
|---|---|---|---|---|---|
| Adverse Event | 6 | 0 | 0 | 0 | 0 |
| Product Quality | 0 | 14 | 0 | 0 | 0 |
| Packaging | 0 | 0 | 5 | 0 | 0 |
| Delivery | 0 | 0 | 0 | 4 | 0 |
| Other | 0 | 0 | 0 | 0 | 1 |

## holdout set

Evaluated 15 labelled complaints in **rules** mode.

| Metric | Score |
|---|---|
| Customer name | 100% |
| Product name | 87% |
| Product strength | 100% |
| Batch number | 100% |
| Manufacturing date | 100% |
| Expiry date | 100% |
| Quantity affected | 93% |
| Complaint date | 100% |
| **All 8 fields** | **98%** |
| **Category** | **80%** |
| **Severity** | **87%** |
| **Adverse-event recall** | **100%** |
| Adverse-event false alarms | 0 |

Category confusion matrix (rows = expected, columns = predicted):

| expected \ predicted | Adverse Event | Product Quality | Packaging | Delivery | Other |
|---|---|---|---|---|---|
| Adverse Event | 3 | 0 | 0 | 0 | 0 |
| Product Quality | 0 | 5 | 0 | 0 | 1 |
| Packaging | 0 | 1 | 2 | 0 | 0 |
| Delivery | 0 | 0 | 0 | 1 | 1 |
| Other | 0 | 0 | 0 | 0 | 1 |
