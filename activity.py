from db import get_connection

def log_activity(user_id, action):
    try:
        db = get_connection(); cur = db.cursor()
        cur.execute("INSERT INTO activity_log (user_id, action) VALUES (%s,%s)",
                    (user_id, str(action)[:255]))
        db.commit(); db.close()
    except Exception as e:
        print("Activity log error:", e)