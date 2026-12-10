import calendar
from datetime import date
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

# ---- change these two numbers to change the rules ----
RESERVE_PERCENT = Decimal("25")          # kept as it is, never lent
MONTHLY_INTEREST_PERCENT = Decimal("1.0")  # fixed interest on every installment
TENURES = [3, 6, 9, 12, 18, 24]          # repayment periods in months


def money(x):
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def add_months(d, n):
    y = d.year + (d.month - 1 + n) // 12
    m = (d.month - 1 + n) % 12 + 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day)


def get_pool(db):
    """Fund summary. All figures come from the database."""
    cur = db.cursor(buffered=True)

    def one(sql):
        cur.execute(sql)
        row = cur.fetchone()
        return Decimal(row[0]) if row and row[0] is not None else Decimal(0)

    collected = one("SELECT COALESCE(SUM(amount),0) FROM contributions WHERE status='Paid'")
    approved = one("SELECT COALESCE(SUM(amount),0) FROM loans WHERE status='Approved'")
    repaid = one("SELECT COALESCE(SUM(r.amount),0) FROM repayments r "
                 "JOIN loans l ON l.id=r.loan_id WHERE l.status='Approved'")
    interest = one("SELECT COALESCE(SUM(interest_part),0) FROM loan_installments "
                   "WHERE status='Paid'")
    cur.close()
    reserve = money(collected * RESERVE_PERCENT / 100)
    lendable = money(collected - reserve)
    outstanding = money(approved - repaid)
    available = max(money(lendable - outstanding), Decimal("0.00"))
    return {
        "collected": money(collected), "reserve": reserve, "lendable": lendable,
        "outstanding": outstanding, "available": available,
        "interest_earned": money(interest),
        "reserve_percent": RESERVE_PERCENT,
    }


def build_schedule(principal, months, rate_percent, start_date):
    """Returns a list of (no, due_date, principal_part, interest_part, amount_due)."""
    principal = money(principal)
    n = int(months)
    interest = money(principal * Decimal(rate_percent) / 100)   # same every month
    base = (principal / n).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    rows, paid = [], Decimal("0.00")
    for i in range(1, n + 1):
        p = base if i < n else principal - paid      # last one absorbs the paise
        paid += p
        rows.append((i, add_months(start_date, i), p, interest, p + interest))
    return rows