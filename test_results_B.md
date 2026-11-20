# Day 12 – Member B: Payments and Loans

## 1. Payment Tests

| Test | Result |
|---|---|
| Payment page opens | Pass |
| Existing payment status checked | Pass |
| Invalid UTR (abc) | Not tested |
| UTR with 5 digits | Not tested |
| UTR with 13 digits | Not tested |
| Valid UTR submission | Not tested |
| Duplicate UTR prevention | Not tested |
| Admin Verify | Not tested |
| Admin Reject | Not tested |
| Receipt access validation | Not tested |

## 2. Loan Tests

| Test | Result |
|---|---|
| Loan page opens | Pass |
| Duplicate pending loan prevention | Pass |
| Admin loan rejection | Pass |
| Reapplication after rejection | Pass |
| Admin loan approval | Pass |
| Repayment of ₹500 | Pass |
| Remaining balance ₹4500 | Pass |
| Zero repayment validation | Pass |
| Negative repayment validation | Pass |
| Repayment exceeding balance | Pass |
| NaN validation in apply_loan | Pass (code verified) |
| NaN validation in loan_repay | Pass (code verified) |

## 3. Conclusion

Loan application, rejection, approval, duplicate prevention and repayment functionality were tested successfully. NaN and Infinity validation are implemented in both loan routes. Payment edge-case testing remains incomplete.