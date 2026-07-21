"""캐릭터 주간 영양 리포트 페이지 — DB 연동 버전"""

from datetime import date, timedelta

from flask import Blueprint, render_template, session, redirect, url_for

char_bp = Blueprint('character', __name__, template_folder='../templates/character')


def get_db():
    from app import get_db as _get_db
    return _get_db()


# ===== 상태 판별 =====

STATE_LABELS = {
    'fat': '지방과다',
    'healthy': '건강함',
    'starving': '영양부족',
    'buff': '단백질과다',
    'sleepy': '혈당스파이크',
}

STATE_MESSAGES = {
    'fat': '이번 주 기름기가 좀 많았나 봐요 🍔\n다음 주엔 가볍게 샐러드 한 끼 어때요?',
    'healthy': '완벽한 한 주! 균형 잡힌 식단 그 자체예요 🥗\n이 페이스 그대로 유지해요!',
    'starving': '이번 주 많이 못 먹었구나… 😢\n작은 간식이라도 꼬박꼬박 챙겨먹자!',
    'buff': '단백질 폭풍! 근육이 좋아하고 있어요 💪\n채소랑 과일도 조금 곁들이면 완벽!',
    'sleepy': '당류 과다! 혈당이 롤러코스터 탔어요 🎢\n다음 주엔 단 음료 한 잔만 줄여봐요~',
}


def get_state(data):
    """영양 데이터(0~100 비율)로 상태 판별"""
    if data['fat'] >= 80:
        return 'fat'
    if data['protein'] >= 85:
        return 'buff'
    if data['sugar'] >= 80:
        return 'sleepy'
    avg = round(sum(data.values()) / len(data.values()))
    if avg <= 40:
        return 'starving'
    return 'healthy'


def get_weekly_nutrition(user_id):
    """
    최근 7일 식사 기록에서 영양소 비율(0~100) 계산.
    각 항목은 "권장 대비 달성률"로 변환.
    기록 없으면 기본값 반환.
    """
    db = get_db()
    today = date.today()
    week_ago = (today - timedelta(days=7)).isoformat()

    rows = db.execute('''
        SELECT m.kcal, m.carbs, m.protein, m.fat, m.sodium, m.sugar
        FROM daily_records dr
        JOIN menus m ON dr.menu_id = m.id
        WHERE dr.user_id = ? AND dr.date >= ?
    ''', (user_id, week_ago)).fetchall()

    if not rows:
        # 기록 없으면 기본값 (healthy 상태)
        return {
            'calories': 50, 'carbs': 50, 'protein': 50,
            'fat': 50, 'sugar': 50, 'sodium': 50,
        }

    # 합산
    total_kcal = sum(r['kcal'] for r in rows)
    total_carbs = sum(r['carbs'] for r in rows)
    total_protein = sum(r['protein'] for r in rows)
    total_fat = sum(r['fat'] for r in rows)
    total_sodium = sum(r['sodium'] for r in rows)
    total_sugar = sum(r['sugar'] for r in rows)

    meals_count = len(rows)

    # 1끼 기준 권장량 (대략적 기준)
    # 열량 800kcal, 탄수화물 100g, 단백질 30g, 지방 25g, 나트륨 2000mg, 당류 15g
    cal_target = 800 * meals_count
    carb_target = 100 * meals_count
    protein_target = 30 * meals_count
    fat_target = 25 * meals_count
    sodium_target = 2000 * meals_count
    sugar_target = 15 * meals_count

    def ratio(actual, target):
        """달성률을 0~100 사이로 클램프. 100% = 50, 200% = 100, 0% = 0"""
        pct = (actual / target) * 50 if target > 0 else 50
        return max(0, min(100, round(pct)))

    return {
        'calories': ratio(total_kcal, cal_target),
        'carbs': ratio(total_carbs, carb_target),
        'protein': ratio(total_protein, protein_target),
        'fat': ratio(total_fat, fat_target),
        'sugar': ratio(total_sugar, sugar_target),
        'sodium': ratio(total_sodium, sodium_target),
    }


@char_bp.route('/')
def index():
    """주간 영양 캐릭터 리포트 페이지"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    data = get_weekly_nutrition(user_id)
    score = round(sum(data.values()) / len(data.values()))
    state = get_state(data)

    return render_template('character_index.html',
                           data=data,
                           score=score,
                           state=state,
                           state_label=STATE_LABELS[state],
                           message=STATE_MESSAGES[state],
                           state_labels=STATE_LABELS)
