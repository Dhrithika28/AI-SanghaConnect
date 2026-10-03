from datetime import date
from db import get_connection

def generate_monthly_records():
    month = date.today().strftime("%B %Y")
    db = get_connection()
    cur = db.cursor()

    cur.execute("""
        INSERT INTO contributions (member_id, month)
        SELECT u.id, %s FROM users u
        WHERE u.status='active'
        AND NOT EXISTS (
            SELECT 1 FROM contributions c
            WHERE c.member_id=u.id AND c.month=%s)
    """, (month, month))

    db.commit()
    added = cur.rowcount
    db.close()

    return added