| T28 | Auth | Inactive user blocked mid-session | Admin deactivates a logged-in member | Login page with message | |
| T29 | Auth | Email in capitals | ADMIN@EXAMPLE.COM | Login works | |
| T30 | Auth | SQL injection text | `' OR 1=1 --` | "Wrong email or password" | |
| T31 | Auth | Script text in name | `<script>alert(1)</script>` | Shown as plain text | |
| T32 | Payment | 13-digit UTR | 1234567890123 | Rejected | |
| T33 | Payment | Double verify | Verify twice in two tabs | "already handled" | |
| T34 | Loan | NaN amount | `NaN` (type removed) | Valid-amount message, no crash | |
| T35 | Loan | Reject then re-apply | Reject, apply again | Allowed | |
| T36 | Loan | Decide twice | Approve an approved loan | "already decided" | |
| T37 | Report | Totals match database | Compare PDF and SQL | Same numbers | |
| T38 | Dashboard | Cards update | Verify a payment | Collected and Pending change | |
| T39 | Activity | Actions are logged | Login, approve, repay | Rows in `/admin/activity` | |
| T40 | UI | Phone width | iPhone SE | No sideways scroll | |
| T41 | Face | Dim light | Verify in a dark room | Verified or clear message | |
| T42 | Face | Camera blocked | Block permission | "Use password only" message | |
| T43 | Security | Face data stored as numbers only | Check `face_encoding` column | Numbers, no photo file | |
| T44 | Smoke | Automatic test | `python smoke_test.py` | ALL PASSED | || T28 | Auth | Inactive user blocked mid-session | Admin deactivates a logged-in member | Login page with message | |
| T29 | Auth | Email in capitals | ADMIN@EXAMPLE.COM | Login works | |
| T30 | Auth | SQL injection text | `' OR 1=1 --` | "Wrong email or password" | |
| T31 | Auth | Script text in name | `<script>alert(1)</script>` | Shown as plain text | |
| T32 | Payment | 13-digit UTR | 1234567890123 | Rejected | |
| T33 | Payment | Double verify | Verify twice in two tabs | "already handled" | |
| T34 | Loan | NaN amount | `NaN` (type removed) | Valid-amount message, no crash | |
| T35 | Loan | Reject then re-apply | Reject, apply again | Allowed | |
| T36 | Loan | Decide twice | Approve an approved loan | "already decided" | |
| T37 | Report | Totals match database | Compare PDF and SQL | Same numbers | |
| T38 | Dashboard | Cards update | Verify a payment | Collected and Pending change | |
| T39 | Activity | Actions are logged | Login, approve, repay | Rows in `/admin/activity` | |
| T40 | UI | Phone width | iPhone SE | No sideways scroll | |
| T41 | Face | Dim light | Verify in a dark room | Verified or clear message | |
| T42 | Face | Camera blocked | Block permission | "Use password only" message | |
| T43 | Security | Face data stored as numbers only | Check `face_encoding` column | Numbers, no photo file | |
| T44 | Smoke | Automatic test | `python smoke_test.py` | ALL PASSED | | s