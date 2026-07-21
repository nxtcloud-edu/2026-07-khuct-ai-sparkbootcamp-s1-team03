import os
import re
import sqlite3
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.urandom(24)

DATABASE = os.path.join(os.path.dirname(__file__), 'users.db')


# ===== DB =====

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name TEXT NOT NULL,
            gender TEXT NOT NULL,
            height_cm REAL NOT NULL,
            weight_kg REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    ''')
    db.commit()
    db.close()


# ===== 로그인 필수 데코레이터 =====

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ===== 회원가입 =====

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    errors = {}
    form = {}

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')
        name = request.form.get('name', '').strip()
        gender = request.form.get('gender', '')
        height_cm = request.form.get('height_cm', '').strip()
        weight_kg = request.form.get('weight_kg', '').strip()

        form = {
            'username': username,
            'name': name,
            'gender': gender,
            'height_cm': height_cm,
            'weight_kg': weight_kg,
        }

        # 아이디 검증
        if not username:
            errors['username'] = '아이디를 입력해주세요.'
        elif not re.match(r'^[a-z0-9]{4,12}$', username):
            errors['username'] = '아이디는 4~12자, 영문 소문자와 숫자만 가능합니다.'
        else:
            db = get_db()
            existing = db.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
            if existing:
                errors['username'] = '이미 사용 중인 아이디입니다.'

        # 비밀번호 검증
        if not password:
            errors['password'] = '비밀번호를 입력해주세요.'
        elif len(password) < 8:
            errors['password'] = '비밀번호는 8자 이상이어야 합니다.'

        # 비밀번호 확인
        if password != password_confirm:
            errors['password_confirm'] = '비밀번호가 일치하지 않습니다.'

        # 이름
        if not name:
            errors['name'] = '이름을 입력해주세요.'

        # 성별
        if gender not in ('male', 'female', 'none'):
            errors['gender'] = '성별을 선택해주세요.'

        # 키
        try:
            h = float(height_cm)
            if h < 100 or h > 250:
                errors['height_cm'] = '키는 100~250 범위로 입력해주세요.'
        except ValueError:
            errors['height_cm'] = '키를 숫자로 입력해주세요.'

        # 몸무게
        try:
            w = float(weight_kg)
            if w < 20 or w > 300:
                errors['weight_kg'] = '몸무게는 20~300 범위로 입력해주세요.'
        except ValueError:
            errors['weight_kg'] = '몸무게를 숫자로 입력해주세요.'

        # 에러 없으면 저장
        if not errors:
            db = get_db()
            db.execute(
                'INSERT INTO users (username, password_hash, name, gender, height_cm, weight_kg, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)',
                (username, generate_password_hash(password), name, gender, float(height_cm), float(weight_kg), datetime.now().isoformat())
            )
            db.commit()
            return redirect(url_for('login'))

    return render_template('signup.html', errors=errors, form=form)


# ===== 로그인 =====

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            return redirect(url_for('me'))
        else:
            error = '아이디 또는 비밀번호가 올바르지 않습니다.'

    return render_template('login.html', error=error)


# ===== 내 정보 =====

@app.route('/me')
@login_required
def me():
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    return render_template('me.html', user=user)


# ===== 로그아웃 =====

@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('login'))


# ===== 루트 리다이렉트 =====

@app.route('/')
def index():
    return redirect(url_for('login'))


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
