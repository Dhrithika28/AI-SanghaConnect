# Day 13 – Backend Testing Results (Role B)

**Project:** AI-Powered Digital Management System for Women’s Self-Help Groups  
**Module:** Payments, Loans and Reports  
**Testing Date:** 23 November 2026

## 1. Loan Application Testing

| Test Case | Expected Result | Actual Result |
|---|---|---|
| Apply for ₹100 loan | Application submitted | Passed |
| Admin views loan request | Pending status displayed | Passed |
| Admin approves loan | Status changes to Approved | Passed |

## 2. Loan Repayment Testing

| Test Case | Expected Result | Actual Result |
|---|---|---|
| Record ₹100 repayment | Repayment recorded | Passed |
| Final repayment | Outstanding balance becomes zero | Passed |
| Automatic loan clearance | Status changes to Cleared | Passed |
| Admin loan page | Displays Cleared | Passed |
| Member loan page | Displays Cleared | Passed |
| Member outstanding balance | Displays ₹0.00 | Passed |

## 3. Bug Fixed

**Issue:** Fully repaid loans were displayed as Pending on the Member page.

**Cause:** The `my_loans.html` template did not handle the `Cleared` status.

**Fix:** Added a separate Cleared status condition and displayed a zero balance.

**Verification:** Loan ID 9 displayed Cleared on both Admin and Member pages.

## 4. Final Result

- Loan application: PASSED
- Loan approval: PASSED
- Repayment recording: PASSED
- Automatic loan clearance: PASSED
- Admin status display: PASSED
- Member status display: PASSED

**Overall Result:** Loan application, approval, repayment and automatic clearance test PASSED.