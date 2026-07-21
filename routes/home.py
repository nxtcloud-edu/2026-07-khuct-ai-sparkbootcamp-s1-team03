"""홈 화면 + 홈 SPA 데이터 API"""

from datetime import date, timedelta

from flask import Blueprint, render_template, session, redirect, url_for, jsonify, request

home_bp = Blueprint('home', __name__, template_folder='../templates/home')


def get_db():
    from app import get_db as _get_db
    return _get_db()


@home_bp.route('/')
def index():
    """홈 SPA 진입점"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    return render_template('home.html')


@home_bp.route('/api/records/<year>/<month>')
def api_monthly_records(year, month):
    """월간 기록 날짜 목록 (달력 dot 표시용)"""
    if 'user_id' not in session:
        return jsonify([])

    db = get_db()
    start = f'{year}-{month.zfill(2)}-01'
    if int(month) == 12:
        end = f'{int(year)+1}-01-01'
    else:
        end = f'{year}-{str(int(month)+1).zfill(2)}-01'

    rows = db.execute('''
        SELECT DISTINCT date FROM daily_records
        WHERE user_id = ? AND date >= ? AND date < ?
    ''', (session['user_id'], start, end)).fetchall()

    return jsonify([r['date'] for r in rows])


@home_bp.route('/api/day/<date_str>')
def api_day_detail(date_str):
    """특정 날짜의 기록 상세"""
    if 'user_id' not in session:
        return jsonify({'records': [], 'has_data': False})

    db = get_db()
    rows = db.execute('''
        SELECT dr.meal_type, dr.score, m.name, m.restaurant_name,
               m.kcal, m.carbs, m.protein, m.fat, m.sodium, m.sugar
        FROM daily_records dr JOIN menus m ON dr.menu_id = m.id
        WHERE dr.user_id = ? AND dr.date = ?
    ''', (session['user_id'], date_str)).fetchall()

    records = [{
        'meal_type': r['meal_type'],
        'score': r['score'],
        'name': r['name'],
        'restaurant_name': r['restaurant_name'],
        'kcal': r['kcal'], 'carbs': r['carbs'], 'protein': r['protein'],
        'fat': r['fat'], 'sodium': r['sodium'], 'sugar': r['sugar'],
    } for r in rows]

    # 영양소 합산 → 비율 계산 (레이더 차트용)
    nutrition_data = None
    if records:
        total = {'kcal': 0, 'carbs': 0, 'protein': 0, 'fat': 0, 'sodium': 0, 'sugar': 0}
        for r in records:
            for k in total:
                total[k] += r[k]
        # 1끼 기준 권장량 * 끼니수
        n = len(records)
        nutrition_data = {
            'calories': min(100, round(total['kcal'] / (800 * n) * 50)),
            'carbs': min(100, round(total['carbs'] / (100 * n) * 50)),
            'protein': min(100, round(total['protein'] / (30 * n) * 50)),
            'fat': min(100, round(total['fat'] / (25 * n) * 50)),
            'sugar': min(100, round(total['sugar'] / (15 * n) * 50)),
            'sodium': min(100, round(total['sodium'] / (2000 * n) * 50)),
        }

    return jsonify({
        'records': records,
        'has_data': len(records) > 0,
        'nutrition_data': nutrition_data,
    })


@home_bp.route('/api/recommend')
def api_recommend():
    """최근 3일 기반 추천"""
    if 'user_id' not in session:
        return jsonify({'recommendations': [], 'deficiencies': []})

    db = get_db()
    today = date.today()
    three_days_ago = (today - timedelta(days=3)).isoformat()

    rows = db.execute('''
        SELECT m.kcal, m.carbs, m.protein, m.fat, m.sodium, m.sugar
        FROM daily_records dr JOIN menus m ON dr.menu_id = m.id
        WHERE dr.user_id = ? AND dr.date >= ?
    ''', (session['user_id'], three_days_ago)).fetchall()

    # 기본 목표 (1끼 기준)
    targets = {'kcal': 800, 'carbs': 100, 'protein': 30, 'fat': 25, 'sodium': 2000, 'sugar': 15}
    labels = {'kcal': '열량', 'carbs': '탄수화물', 'protein': '단백질', 'fat': '지방', 'sodium': '나트륨', 'sugar': '당류'}

    if not rows:
        # 기록 없으면 랜덤 2개 추천
        import random
        all_menus = db.execute('SELECT * FROM menus').fetchall()
        picked = random.sample([dict(m) for m in all_menus], min(2, len(all_menus)))
        for m in picked:
            m['reason'] = '아직 기록이 부족해서 랜덤 추천이에요!'
        return jsonify({
            'recommendations': picked,
            'deficiencies': [],
            'message': '기록을 2일 이상 쌓으면 맞춤 추천을 받을 수 있어요!',
        })

    # 2일 미만 기록이면 랜덤 2개
    recorded_dates = set()
    for r in rows:
        # date 계산을 위해 daily_records에서 distinct date 가져오기
        pass

    date_rows = db.execute('''
        SELECT DISTINCT date FROM daily_records
        WHERE user_id = ? AND date >= ?
    ''', (session['user_id'], three_days_ago)).fetchall()

    if len(date_rows) < 2:
        import random
        all_menus = db.execute('SELECT * FROM menus').fetchall()
        picked = random.sample([dict(m) for m in all_menus], min(2, len(all_menus)))
        for m in picked:
            m['reason'] = '기록이 아직 2일이 안 됐어요. 랜덤 추천!'
        return jsonify({
            'recommendations': picked,
            'deficiencies': [],
            'message': f'현재 {len(date_rows)}일 기록 — 2일 이상 쌓이면 맞춤 추천!',
        })

    # 평균 계산
    n = len(rows)
    avg = {k: sum(r[k] for r in rows) / n for k in targets}

    # 목표 대비 비율 계산 → 낮은 순 정렬
    ratios = {k: avg[k] / targets[k] for k in targets}
    sorted_keys = sorted(ratios, key=lambda k: ratios[k])
    deficient_keys = sorted_keys[:2]  # 가장 부족한 2개
    deficiencies = [labels[k] for k in deficient_keys]

    # 부족한 영양소가 높은 메뉴에서 2개 추천
    order_clause = ' + '.join([k for k in deficient_keys])
    menus = db.execute(f'''
        SELECT * FROM menus ORDER BY ({order_clause}) DESC LIMIT 2
    ''').fetchall()

    recommendations = []
    for m in menus:
        reason_parts = []
        for k in deficient_keys:
            reason_parts.append(f"{labels[k]} {m[k]:.0f}{'kcal' if k == 'kcal' else 'mg' if k == 'sodium' else 'g'}")
        reason = f"{', '.join(deficiencies)}이(가) 부족했던 최근 3일을 보완해줘요 ({', '.join(reason_parts)})"
        rec = dict(m)
        rec['reason'] = reason
        recommendations.append(rec)

    return jsonify({
        'recommendations': recommendations,
        'deficiencies': deficiencies,
        'message': f'최근 3일간 {", ".join(deficiencies)}이(가) 부족했어요!',
    })


@home_bp.route('/api/menus')
def api_menus():
    """전체 메뉴 목록 (기록 폼에서 사용)"""
    if 'user_id' not in session:
        return jsonify([])

    db = get_db()
    from nutrition import get_today_school_menu_rotation
    rotation = get_today_school_menu_rotation()

    school = db.execute(
        'SELECT * FROM menus WHERE category = ? AND rotation_no = ?',
        ('school', rotation)
    ).fetchone()

    restaurants = db.execute(
        'SELECT * FROM menus WHERE category = ?', ('restaurant',)
    ).fetchall()

    result = []
    if school:
        d = dict(school)
        d['is_today_school'] = True
        result.append(d)
    for r in restaurants:
        d = dict(r)
        d['is_today_school'] = False
        result.append(d)

    return jsonify(result)


@home_bp.route('/api/yesterday-mood')
def api_yesterday_mood():
    """전날 식사 기분 (점수 기반 말풍선)"""
    if 'user_id' not in session:
        return jsonify({'has_data': False})

    db = get_db()
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    rows = db.execute('''
        SELECT dr.score FROM daily_records dr
        WHERE dr.user_id = ? AND dr.date = ?
    ''', (session['user_id'], yesterday)).fetchall()

    if not rows:
        return jsonify({'has_data': False})

    avg_score = sum(r['score'] for r in rows) / len(rows)

    if avg_score >= 70:
        mood = 'great'
        emoji = '😊'
        message = '어제 정말 건강하게 먹었어요! 오늘도 이 페이스 유지!'
    elif avg_score >= 50:
        mood = 'good'
        emoji = '🙂'
        message = '어제 나쁘지 않았어요~ 오늘도 화이팅!'
    elif avg_score >= 30:
        mood = 'okay'
        emoji = '😐'
        message = '어제 좀 아쉬웠어요. 오늘은 균형 잡힌 한 끼 어때요?'
    else:
        mood = 'bad'
        emoji = '😢'
        message = '어제 영양 균형이 많이 무너졌어요. 오늘은 챙겨먹자!'

    return jsonify({
        'has_data': True,
        'mood': mood,
        'emoji': emoji,
        'message': message,
        'avg_score': round(avg_score),
    })


@home_bp.route('/api/record', methods=['POST'])
def api_record():
    """식사 기록 저장"""
    if 'user_id' not in session:
        return jsonify({'ok': False}), 401

    from datetime import datetime
    from nutrition import score_nutrition, calc_age

    data = request.get_json()
    menu_id = data.get('menu_id')
    meal_type = data.get('meal_type', 'lunch')
    record_date = data.get('date', date.today().isoformat())

    db = get_db()
    menu = db.execute('SELECT * FROM menus WHERE id = ?', (menu_id,)).fetchone()
    if not menu:
        return jsonify({'ok': False, 'error': 'menu not found'}), 400

    # 점수 계산
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    age = calc_age(user['birth_date'])
    profile = {
        'sex': 'male' if user['gender'] == 'male' else 'female',
        'age': age,
        'height_cm': user['height_cm'],
        'weight_kg': user['weight_kg'],
        'activity': 'moderate',
    }
    intake = {
        'kcal': menu['kcal'], 'carbs': menu['carbs'], 'protein': menu['protein'],
        'fat': menu['fat'], 'sodium': menu['sodium'], 'sugar': menu['sugar'],
    }
    result = score_nutrition(profile, intake, scope='meal')
    score = result['total']

    # 저장
    db.execute(
        'INSERT INTO daily_records (user_id, date, meal_type, menu_id, score, created_at) VALUES (?,?,?,?,?,?)',
        (session['user_id'], record_date, meal_type, menu_id, score, datetime.now().isoformat())
    )

    # user_scores 업데이트
    existing = db.execute('SELECT * FROM user_scores WHERE user_id = ?', (session['user_id'],)).fetchone()
    if existing:
        db.execute('UPDATE user_scores SET total_score = ?, updated_at = ? WHERE user_id = ?',
                   (existing['total_score'] + score, datetime.now().isoformat(), session['user_id']))
    else:
        db.execute('INSERT INTO user_scores (user_id, total_score, updated_at) VALUES (?,?,?)',
                   (session['user_id'], score, datetime.now().isoformat()))

    db.commit()
    return jsonify({'ok': True, 'score': score})
