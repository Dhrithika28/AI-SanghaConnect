# Authentication, Members, Announcements and Activity Log

## 1. User Authentication
**Purpose:** only registered and approved people can enter the system, and each person sees only what their role allows.

**Registration** (`/register`)
1. The user enters name, email and password.
2. The server checks: name 2 to 100 characters, a valid email up to 100 characters, password at least 6 characters.
3. The password is converted into a hash with Werkzeug before it is saved. The real password is never stored.
4. The account is saved with role `member` and status `pending`.
5. The user sees "Registered. Wait for admin approval."

**Login** (`/login`)
1. The user enters email and password. Empty fields are rejected.
2. The server finds the user by email and compares the password with the stored hash.
3. A wrong email and a wrong password give the same message, so an attacker cannot tell which one was wrong.
4. If the status is not `active`, login is refused with an approval message.
5. If the user has registered a face, the user is sent to the face check. Otherwise the login completes and the user goes to the dashboard.
6. The session stores the user id, role and name. Logout clears the session.

**Account status**
| Status | Meaning | Can log in |
|---|---|---|
| pending | Registered, waiting for approval | No |
| active | Approved by the admin | Yes |
| inactive | Deactivated by the admin | No |

A check that runs before every request signs out a user who is deactivated while logged in.

**Change password** (`/change-password`): the user enters the current password and a new one (at least 6 characters, confirmed, different from the old one).

## 2. Role-Based Access Control (RBAC)
| Role | Access |
|---|---|
| Member | Own contributions, payments, loans, receipts, announcements, meetings |
| Admin | Everything a member has, plus members, payment verification, loans, reports, activity log |

- `login_required` sends a logged-out user to the login page.
- `admin_required` shows a 403 page to a member who opens an admin URL.
- Unknown URLs show a 404 page.

## 3. Member Management (admin)
| Route | Action |
|---|---|
| `/admin/members` | Lists all users with a status badge |
| `/admin/members/<id>/approve` | Sets status to `active` |
| `/admin/members/<id>/deactivate` | Sets status to `inactive` |

An admin cannot deactivate their own account. These actions accept POST only.

## 4. Announcements
- The admin posts a title and a message at `/announcements`.
- All logged-in users can read them, newest first.
- Only the admin sees the posting form, and the server rejects posts from members.

## 5. Activity Log
- Every important action is stored in the `activity_log` table with the user id, the action text and the time.
- Logged actions: login, face login step, member approve and deactivate, payment verify and reject, loan approve and reject, repayments, password change.
- The admin reads the latest 200 entries at `/admin/activity`.
- The logging helper never stops the app if saving a log fails.

## 6. Security measures
- Hashed passwords, parameterised SQL queries (protection against SQL injection), role checks on every admin route, escaped output in templates, input length checks.

## 7. Limitations
- Passwords can be reset only by the admin through the database. There is no email reset.
- There is no account lockout after repeated wrong passwords.