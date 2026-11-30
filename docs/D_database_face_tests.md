# Database, Face Verification and Testing

## 1. Database (MySQL, database name: sanghaconnect)
| Table | Columns |
|-------|---------|
| users | id, name, email (unique), password_hash, role (admin or member), status (pending, active, inactive), face_encoding, created_at |
| contributions | id, member_id, month, amount (default 400), status (Pending or Paid) |
| payments | id, contribution_id, member_id, utr (unique), status (Pending, Verified, Rejected), submitted_at |
| loans | id, member_id, amount, purpose, months, status (Pending, Approved, Rejected) |
| repayments | id, loan_id, amount, paid_on |
| announcements | id, title, message, posted_by, created_at |
| meetings | id, title, meet_date, meet_time, venue, agenda, link, minutes |
| attendance | id, meeting_id, member_id, present (unique per meeting and member) |
| activity_log | id, user_id, action, created_at |

**Relationships**
| From | To | Type |
|------|----|------|
| users | contributions | One user has many contributions |
| contributions | payments | One contribution can have many payments (rejected and resubmitted) |
| users | payments, loans, announcements, activity_log | One user has many |
| loans | repayments | One loan has many repayments |
| meetings | attendance | One meeting has many attendance rows |
| users | attendance | One user has many attendance rows |

The relationships are enforced by the application. The tables do not define foreign key constraints.

**Design notes:** passwords are stored as hashes, `utr` is unique so one transaction cannot be used twice, and `face_encoding` holds numbers only, never an image.

## 2. Face Verification
**Model:** Facenet through the DeepFace library. **Detector:** OpenCV. **Library for numbers:** NumPy.

**Registration** (`/face/register`)
1. The member ticks the consent box.
2. The browser captures one frame from the webcam.
3. The server finds exactly one face and converts it to a 128-number embedding.
4. Only the numbers are saved in `users.face_encoding`. The photo is discarded.

**Login with face** (`/face/verify`)
1. After a correct password, a user with a registered face is sent to the face check.
2. A new embedding is made from the live image.
3. The cosine distance between the new and stored embeddings is calculated.
4. A distance below 0.40 means a match, and the login is completed. Otherwise the user can try again.
5. **Use password only** completes the login without the face check, so face verification is an extra layer and never the only way in.

**Results**
| Test | Distance | Result |
|------|----------|--------|
| Same person, two photos | 0.087 | Match |
| Different person | 0.842 | No match |
| (add rows from `face_eval.py`) | | |

**Limitations:** accuracy drops in poor light, and there is no liveness detection, so a photo of a face may be accepted. This is listed as future work.

## 3. Testing
**Total tests:** __ **Passed:** __ **Failed and fixed:** __ **Open:** 0

The full table is in `test_cases.md`, the bug list in `bug_log.md`, and each member's results in `test_results_*.md`. An automatic check, `smoke_test.py`, opens every page as a logged-out user, a member and an admin, and printed ALL PASSED.