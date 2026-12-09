import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "mcsw.db")
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("MCSW_SECRET", "change-this-secret-before-public-launch")

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(_error):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        bio TEXT DEFAULT '',
        is_admin INTEGER DEFAULT 0,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        body TEXT NOT NULL,
        category TEXT DEFAULT 'Community',
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS likes (
        user_id INTEGER NOT NULL,
        post_id INTEGER NOT NULL,
        PRIMARY KEY(user_id, post_id),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY(post_id) REFERENCES posts(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        post_id INTEGER NOT NULL,
        body TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY(post_id) REFERENCES posts(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS memberships (
        user_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        PRIMARY KEY(user_id, group_id),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_id INTEGER NOT NULL,
        recipient_id INTEGER NOT NULL,
        body TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(sender_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY(recipient_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """)
    starter_groups = [
        ("MCSW Cyber Security", "Digital safety, privacy and responsible security learning."),
        ("Technology & AI", "Explore software, science and artificial intelligence."),
        ("World Community", "Share culture, ideas and positive global stories."),
        ("Travel the World", "Destinations, photography and travel inspiration."),
        ("Sports & Gaming", "Sports discussions, gaming and friendly competition.")
    ]
    for name, desc in starter_groups:
        conn.execute("INSERT OR IGNORE INTO groups(name, description) VALUES (?, ?)", (name, desc))
    conn.commit()
    conn.close()

def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return db().execute("SELECT id, username, email, bio, is_admin FROM users WHERE id=?", (uid,)).fetchone()

@app.context_processor
def inject_user():
    return {"current_user": current_user()}

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

@app.route("/")
def index():
    posts = db().execute("""
        SELECT p.*, u.username,
        (SELECT COUNT(*) FROM likes l WHERE l.post_id=p.id) AS like_count,
        (SELECT COUNT(*) FROM comments c WHERE c.post_id=p.id) AS comment_count,
        EXISTS(SELECT 1 FROM likes l WHERE l.post_id=p.id AND l.user_id=?) AS liked
        FROM posts p JOIN users u ON u.id=p.user_id
        ORDER BY p.id DESC LIMIT 50
    """, (session.get("user_id", -1),)).fetchall()
    groups = db().execute("SELECT * FROM groups ORDER BY name").fetchall()
    return render_template("index.html", posts=posts, groups=groups)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 8 or "@" not in email:
            flash("Use a username of 3+ characters, a valid email and password of 8+ characters.", "error")
            return render_template("auth.html", mode="register")
        try:
            db().execute("INSERT INTO users(username,email,password_hash,created_at) VALUES(?,?,?,?)",
                         (username, email, generate_password_hash(password), datetime.utcnow().isoformat(timespec="seconds")))
            db().commit()
            user = db().execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
            session["user_id"] = user["id"]
            flash("Welcome to MCSW. Your account is ready.", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("That username or email is already registered.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        user = db().execute("SELECT * FROM users WHERE username=? OR email=?", (identity, identity.lower())).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session["user_id"] = user["id"]
            flash("You are signed in.", "success")
            return redirect(url_for("index"))
        flash("Incorrect username/email or password.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("index"))

@app.route("/post", methods=["POST"])
@login_required
def create_post():
    body = request.form.get("body", "").strip()
    category = request.form.get("category", "Community").strip()[:40]
    if body:
        db().execute("INSERT INTO posts(user_id,body,category,created_at) VALUES(?,?,?,?)",
                     (current_user()["id"], body[:3000], category, datetime.utcnow().isoformat(timespec="minutes")))
        db().commit()
        flash("Your post has been published.", "success")
    return redirect(url_for("index"))

@app.route("/like/<int:post_id>", methods=["POST"])
@login_required
def like(post_id):
    conn = db()
    exists = conn.execute("SELECT 1 FROM likes WHERE user_id=? AND post_id=?", (current_user()["id"], post_id)).fetchone()
    if exists:
        conn.execute("DELETE FROM likes WHERE user_id=? AND post_id=?", (current_user()["id"], post_id))
    else:
        conn.execute("INSERT OR IGNORE INTO likes(user_id,post_id) VALUES(?,?)", (current_user()["id"], post_id))
    conn.commit()
    return redirect(request.referrer or url_for("index"))

@app.route("/comment/<int:post_id>", methods=["POST"])
@login_required
def comment(post_id):
    body = request.form.get("body", "").strip()
    if body:
        db().execute("INSERT INTO comments(user_id,post_id,body,created_at) VALUES(?,?,?,?)",
                     (current_user()["id"], post_id, body[:1000], datetime.utcnow().isoformat(timespec="minutes")))
        db().commit()
    return redirect(request.referrer or url_for("index"))

@app.route("/profile/<username>", methods=["GET", "POST"])
def profile(username):
    user = db().execute("SELECT id,username,email,bio,created_at FROM users WHERE username=?", (username,)).fetchone()
    if not user:
        abort(404)
    if request.method == "POST":
        me = current_user()
        if not me or me["id"] != user["id"]:
            abort(403)
        bio = request.form.get("bio", "").strip()[:240]
        db().execute("UPDATE users SET bio=? WHERE id=?", (bio, user["id"]))
        db().commit()
        flash("Profile updated.", "success")
        return redirect(url_for("profile", username=username))
    posts = db().execute("SELECT * FROM posts WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    return render_template("profile.html", profile_user=user, posts=posts)

@app.route("/groups")
def groups():
    items = db().execute("""
        SELECT g.*, (SELECT COUNT(*) FROM memberships m WHERE m.group_id=g.id) AS members,
        EXISTS(SELECT 1 FROM memberships m WHERE m.group_id=g.id AND m.user_id=?) AS joined
        FROM groups g ORDER BY g.name
    """, (session.get("user_id", -1),)).fetchall()
    return render_template("groups.html", groups=items)

@app.route("/groups/<int:group_id>/join", methods=["POST"])
@login_required
def join_group(group_id):
    db().execute("INSERT OR IGNORE INTO memberships(user_id,group_id) VALUES(?,?)", (current_user()["id"], group_id))
    db().commit()
    return redirect(url_for("groups"))

@app.route("/messages", methods=["GET", "POST"])
@login_required
def messages():
    me = current_user()
    if request.method == "POST":
        recipient = db().execute("SELECT id FROM users WHERE username=?", (request.form.get("recipient", "").strip(),)).fetchone()
        body = request.form.get("body", "").strip()
        if recipient and body:
            db().execute("INSERT INTO messages(sender_id,recipient_id,body,created_at) VALUES(?,?,?,?)",
                         (me["id"], recipient["id"], body[:2000], datetime.utcnow().isoformat(timespec="minutes")))
            db().commit()
            flash("Message sent.", "success")
        else:
            flash("Check the recipient username and message.", "error")
        return redirect(url_for("messages"))
    rows = db().execute("""
        SELECT m.*, s.username AS sender_name, r.username AS recipient_name
        FROM messages m JOIN users s ON s.id=m.sender_id JOIN users r ON r.id=m.recipient_id
        WHERE m.sender_id=? OR m.recipient_id=? ORDER BY m.id DESC LIMIT 100
    """, (me["id"], me["id"])).fetchall()
    return render_template("messages.html", messages=rows)

@app.route("/admin")
@login_required
def admin():
    if not current_user()["is_admin"]:
        abort(403)
    stats = {
        "users": db().execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "posts": db().execute("SELECT COUNT(*) FROM posts").fetchone()[0],
        "groups": db().execute("SELECT COUNT(*) FROM groups").fetchone()[0]
    }
    return render_template("admin.html", stats=stats)

@app.errorhandler(403)
def forbidden(_e):
    return render_template("message.html", title="Access restricted", message="You do not have permission to view this page."), 403

@app.errorhandler(404)
def not_found(_e):
    return render_template("message.html", title="Page not found", message="The page you requested could not be found."), 404

if __name__ == "__main__":
    init_db()
    print("\\nMCSW is starting at http://127.0.0.1:5000\\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
