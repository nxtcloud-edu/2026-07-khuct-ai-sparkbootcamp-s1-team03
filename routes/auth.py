"""팀원 A: 회원가입 / 로그인 / 로그아웃"""

import re
from datetime import datetime, date
from functools import wraps

from flask import Blueprint, render_template, request, redirect, url_for, session, g
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint('auth', __name__, template_folder='../templates/auth')


# ===== 헬퍼 =====

def get_db():
    from app import get_db as _get_db
    return _get_db()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# ===== 회원가입 =====

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    errors = {}
    form = {}

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')
        name = request.form.get('name', '').strip()
        gender = request.form.get('gender', '')
        birth_date = request.form.get('birth_date', '').strip()
        height_cm = request.form.get('height_cm', '').strip()
        weight_kg = request.form.get('weight_kg', '').strip()

        form = {
            'username': username,
            'name': name,
            'gender': gender,
            'birth_date': birth_date,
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

        # 생년월일
        if not birth_date:
            errors['birth_date'] = '생년월일을 입력해주세요.'
        else:
            try:
                bd = datetime.strptime(birth_date, '%Y-%m-%d').date()
                if bd >= date.today():
                    errors['birth_date'] = '올바른 생년월일을 입력해주세요.'
            except ValueError:
                errors['birth_date'] = '생년월일 형식이 올바르지 않습니다.'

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
                'INSERT INTO users (username, password_hash, name, gender, birth_date, height_cm, weight_kg, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                (username, generate_password_hash(password), name, gender, birth_date, float(height_cm), float(weight_kg), datetime.now().isoformat())
            )
            db.commit()
            return redirect(url_for('auth.login'))

    return render_template('signup.html', errors=errors, form=form)


# ===== 로그인 =====

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    error = None

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            return redirect(url_for('home.index'))
        else:
            error = '아이디 또는 비밀번호가 올바르지 않습니다.'

    return render_template('login.html', error=error)


# ===== 내 정보 =====

@auth_bp.route('/me')
@login_required
def me():
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()

    # 나이 자동 계산 (화면에 직접 표시하지 않고 체지방 계산용)
    today = date.today()
    bd = datetime.strptime(user['birth_date'], '%Y-%m-%d').date()
    age = today.year - bd.year - ((today.month, today.day) < (bd.month, bd.day))

    # BMI & 체지방률 계산
    height_m = user['height_cm'] / 100
    bmi = user['weight_kg'] / (height_m ** 2)
    gender_val = 1 if user['gender'] == 'male' else 0
    body_fat = (1.20 * bmi) + (0.23 * age) - (10.8 * gender_val) - 5.4

    return render_template('me.html', user=user, age=age, bmi=round(bmi, 1), body_fat=round(body_fat, 1))


# ===== 로그아웃 =====

@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
