# JARVIS security setup (5 minute)

## 1. Files upload karo (purani ke upar)
`main.py`, `security.py` (NAYI, main.py ke saath ek hi folder me), `admin.html`.
`index.html`, `sw.js`, `live.py` me koi badlav nahi.

## 2. Render > Environment me ye set karo
| Variable | Kya daalna hai |
|---|---|
| `ADMIN_PASSWORD` | **Kam se kam 12 characters**, random. Kamzor hoga to admin login band ho jayega. |
| `ADMIN_TOTP_SECRET` | 2FA ke liye (neeche step 3). Strongly recommended. |
| `ALLOWED_ORIGINS` | `https://tumhari-site.com,https://tumhara-admin-domain.com` (comma se alag, last me / nahi) |
| `ADMIN_SECRET` | Optional, koi lamba random text (token signing ko password se alag karta hai). |
| `TRUSTED_PROXY_HOPS` | Default 1 (Render). Cloudflare bhi aage lagaya ho to 2. |

## 3. 2FA (Google Authenticator / Authy)
Apne computer par: `python3 -c "import security; print(security.new_totp_secret())"`
Jo text aaye use `ADMIN_TOTP_SECRET` me daalo, aur Authenticator app me "Enter a setup key" se wahi text daalo (Time based).
Ab login par password + 6-digit code lagega.

## 4. Tests chalao (apne computer par)
`python3 test_security.py && python3 test_wiring.py`
