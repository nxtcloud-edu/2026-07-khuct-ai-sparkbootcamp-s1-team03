"""식단 선택 / 추천 / 기록"""

from datetime import date, datetime, timedelta

from flask import Blueprint, render_template, request, redirect, url_for, session

from nutrition import (
    calc_age, calc_targets, score_nutrition,
    recommend_menus, get_today_school_menu_rotation,
)

meal_bp = Blueprint('meal', __name__, template_folder='../templates/meal')


def get_db():
    from app import get_db as _get_db
    return _get_db()


def login_required_redirect(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def get_user_profile():
    """현재 로그인 유저의 프로필 dict"""
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    age = calc_age(user['birth_date'])
    sex = 'male' if user['gender'] == 'male' else 'female'
    return {
        'sex': sex,
        'age': age,
        'height_cm': user['height_cm'],
        'weight_kg': user['weight_kg'],
        'activity': 'moderate',
    }


def get_past_2days_intakes(user_id):
    """과거 2일간 식사 기록의 영양소 리스트"""
    db = get_db()
    today = date.today()
    two_days_ago = (today - timedelta(days=2)).isoformat()

    rows = db.execute('''
        SELECT m.kcal, m.carbs, m.protein, m.fat, m.sodium, m.sugar
        FROM daily_records dr
        JOIN menus m ON dr.menu_id = m.id
        WHERE dr.user_id = ? AND dr.date >= ? AND dr.date < ?
    ''', (user_id, two_days_ago, today.isoformat())).fetchall()

    return [
        {'kcal': r['kcal'], 'carbs': r['carbs'], 'protein': r['protein'],
         'fat': r['fat'], 'sodium': r['sodium'], 'sugar': r['sugar']}
        for r in rows
    ]


def get_today_candidates():
    """오늘 선택 가능한 메뉴 목록 (학식 1개 + 식당 14개)"""
    db = get_db()
    rotation = get_today_school_menu_rotation()

    school = db.execute(
        'SELECT * FROM menus WHERE category = ? AND rotation_no = ?',
        ('school', rotation)
    ).fetchone()

    restaurants = db.execute(
        'SELECT * FROM menus WHERE category = ?', ('restaurant',)
    ).fetchall()

    candidates = []
    if school:
        candidates.append(dict(school))
    for r in restaurants:
        candidates.append(dict(r))

    return candidates


# ===== 추천 페이지 =====

@meal_bp.route('/')
@login_required_redirect
def index():
    """오늘의 추천 + 메뉴 목록"""
    profile = get_user_profile()
    past = get_past_2days_intakes(session['user_id'])
    candidates = get_today_candidates()

    recommendations = recommend_menus(profile, past, candidates)
    top3 = recommendations[:3]

    # 오늘 이미 기록한 식사
    db = get_db()
    today_records = db.execute('''
        SELECT dr.meal_type, m.name, m.restaurant_name, dr.score
        FROM daily_records dr JOIN menus m ON dr.menu_id = m.id
        WHERE dr.user_id = ? AND dr.date = ?
    ''', (session['user_id'], date.today().isoformat())).fetchall()

    # 과거 2일 부족/초과 요약
    targets = calc_targets(profile['sex'], profile['age'], profile['height_cm'], profile['weight_kg'])
    analysis = None
    if past:
        from nutrition import sum_meals
        total = sum_meals(past)
        days = 2
        avg = {k: v / days for k, v in total.items()}
        analysis = {
            'kcal_ratio': round(avg['kcal'] / targets['daily_calorie'] * 100),
            'protein_ratio': round(avg['protein'] / targets['daily_protein'] * 100),
            'sodium_over': avg['sodium'] > 2300,
            'sugar_over': avg['sugar'] > targets['daily_sugar'],
        }

    return render_template('meal_index.html',
                           top3=top3,
                           candidates=candidates,
                           today_records=today_records,
                           analysis=analysis,
                           today=date.today().isoformat())


# ===== 식사 기록 저장 =====

@meal_bp.route('/record', methods=['POST'])
@login_required_redirect
def record():
    """메뉴 선택 → 점수 계산 → DB 저장"""
    menu_id = request.form.get('menu_id', type=int)
    meal_type = request.form.get('meal_type', 'lunch')

    if not menu_id:
        return redirect(url_for('meal.index'))

    db = get_db()
    menu = db.execute('SELECT * FROM menus WHERE id = ?', (menu_id,)).fetchone()
    if not menu:
        return redirect(url_for('meal.index'))

    # 점수 계산
    profile = get_user_profile()
    intake = {
        'kcal': menu['kcal'], 'carbs': menu['carbs'],
        'protein': menu['protein'], 'fat': menu['fat'],
        'sodium': menu['sodium'], 'sugar': menu['sugar'],
    }
    result = score_nutrition(profile, intake, scope='meal')
    score = result['total']

    # daily_records 저장
    today = date.today().isoformat()
    db.execute(
        'INSERT INTO daily_records (user_id, date, meal_type, menu_id, score, created_at) VALUES (?,?,?,?,?,?)',
        (session['user_id'], today, meal_type, menu_id, score, datetime.now().isoformat())
    )

    # user_scores 업데이트
    existing = db.execute(
        'SELECT * FROM user_scores WHERE user_id = ?', (session['user_id'],)
    ).fetchone()

    if existing:
        new_total = existing['total_score'] + score
        db.execute(
            'UPDATE user_scores SET total_score = ?, updated_at = ? WHERE user_id = ?',
            (new_total, datetime.now().isoformat(), session['user_id'])
        )
    else:
        db.execute(
            'INSERT INTO user_scores (user_id, total_score, updated_at) VALUES (?,?,?)',
            (session['user_id'], score, datetime.now().isoformat())
        )

    db.commit()
    return redirect(url_for('meal.index'))
