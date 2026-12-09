# MCSW — Mughaliya Cyber Security Wing

A runnable Flask + SQLite starter social platform with a responsive navy-and-gold interface.

## Included in this first package
- Public registration and sign-in
- User profiles and editable bio
- News feed and text posts
- Like/unlike and comments
- Starter communities and join actions
- Basic private-message inbox (username-based)
- Admin dashboard route (admin flag must be enabled manually)
- Responsive desktop/mobile styling
- SQLite database created automatically on first run

## Run on Termux (Android)
1. Extract this ZIP in Termux home.
2. Open the project folder:
   `cd MCSW`
3. Run setup once:
   `bash setup_termux.sh`
4. Start the website:
   `bash run.sh`
5. In your phone browser open:
   `http://127.0.0.1:5000`

If `bash` is unavailable, install it with `pkg install bash`.

## Run on a computer
`python -m pip install -r requirements.txt`
`python app.py`
Then open `http://127.0.0.1:5000`.

## Admin account
Register a normal account first. To promote it locally, stop the app and run:
```bash
python -c "import sqlite3; c=sqlite3.connect('mcsw.db'); c.execute(\"UPDATE users SET is_admin=1 WHERE username='YOUR_USERNAME'\"); c.commit(); c.close()"
```
Replace `YOUR_USERNAME` with your account username, then restart the app.

## Important before public launch
This is a first runnable prototype, not a production-ready Facebook replacement. Before exposing it to the public, configure a strong `MCSW_SECRET`, add CSRF protection, email verification, password reset, rate limiting, moderation/reporting, secure HTTPS hosting, backups, privacy controls, and a proper media-storage/CDN pipeline. The current post composer accepts text only; image/video uploads, real-time chat, marketplace payments, live streaming, and global integrations are future phases. Do not deploy this development server directly to the public internet.
