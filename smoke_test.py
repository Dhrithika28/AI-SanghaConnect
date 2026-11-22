from app import app

ADMIN_ID = 1   # must be an active admin on this laptop

ADMIN_URLS = ["/admin/dashboard", "/admin/members", "/admin/payments",
              "/admin/loans", "/admin/reports", "/admin/activity"]
USER_URLS = ["/contributions", "/payments", "/loans", "/loans/apply",
             "/meetings", "/announcements", "/change-password"]

def login_as(client, role):
    with client.session_transaction() as s:
        s["user_id"] = ADMIN_ID
        s["role"] = role
        s["name"] = "Smoke"

def check(label, ok):
    print(("PASS  " if ok else "FAIL  ") + label)
    return ok

client = app.test_client()
bad = 0

print("--- Logged out: every page must redirect to /login ---")
for u in ADMIN_URLS + USER_URLS + ["/dashboard"]:
    r = client.get(u)
    bad += not check("%s -> %s" % (u, r.status_code),
                     r.status_code == 302 and r.headers["Location"].endswith("/login"))

print("--- Member: admin pages must give 403 ---")
c = app.test_client(); login_as(c, "member")
for u in ADMIN_URLS:
    r = c.get(u)
    bad += not check("%s -> %s" % (u, r.status_code), r.status_code == 403)

print("--- Admin: every page must open (200) ---")
c = app.test_client(); login_as(c, "admin")
for u in ADMIN_URLS + USER_URLS + ["/admin/chart-data"]:
    r = c.get(u)
    bad += not check("%s -> %s" % (u, r.status_code), r.status_code == 200)

print("--- Bad URL: must give 404 ---")
r = app.test_client().get("/nothing-here")
bad += not check("/nothing-here -> %s" % r.status_code, r.status_code == 404)

print("\nALL PASSED" if bad == 0 else "\n%d CHECK(S) FAILED" % bad)