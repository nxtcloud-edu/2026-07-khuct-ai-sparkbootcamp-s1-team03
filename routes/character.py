from flask import Blueprint, render_template
import random

character_bp = Blueprint('character', __name__, url_prefix='/character')

# ========== 영양 데이터 & 상태 판별 ==========
SAMPLE_DATA = {
    'calories': 72, 'carbs': 85, 'protein': 60,
    'fat': 45, 'sugar': 38, 'sodium': 55
}

STATE_LABELS = {
    'fat': '지방과다',
    'healthy': '건강함',
    'starving': '영양부족',
    'buff': '단백질과다',
    'sleepy': '혈당스파이크'
}

STATE_MESSAGES = {
    'fat': '이번 주 기름기가 좀 많았나 봐요 🍔\n다음 주엔 가볍게 샐러드 한 끼 어때요?',
    'healthy': '완벽한 한 주! 균형 잡힌 식단 그 자체예요 🥗\n이 페이스 그대로 유지해요!',
    'starving': '이번 주 많이 못 먹었구나… 😢\n작은 간식이라도 꼬박꼬박 챙겨먹자!',
    'buff': '단백질 폭풍! 근육이 좋아하고 있어요 💪\n채소랑 과일도 조금 곁들이면 완벽!',
    'sleepy': '당류 과다! 혈당이 롤러코스터 탔어요 🎢\n다음 주엔 단 음료 한 잔만 줄여봐요~'
}


def get_average(data):
    values = list(data.values())
    return round(sum(values) / len(values))


def get_state(data):
    if data['fat'] >= 80:
        return 'fat'
    if data['protein'] >= 85:
        return 'buff'
    if data['sugar'] >= 80:
        return 'sleepy'
    avg = get_average(data)
    if avg <= 40:
        return 'starving'
    return 'healthy'


def generate_random_data():
    return {
        'calories': random.randint(30, 95),
        'carbs': random.randint(30, 95),
        'protein': random.randint(30, 95),
        'fat': random.randint(30, 95),
        'sugar': random.randint(30, 95),
        'sodium': random.randint(30, 95)
    }


@character_bp.route('/')
def index():
    """주간 영양 캐릭터 리포트 페이지"""
    data = SAMPLE_DATA
    score = get_average(data)
    state = get_state(data)
    return render_template('character/character_index.html',
        data=data,
        score=score,
        state=state,
        state_label=STATE_LABELS[state],
        message=STATE_MESSAGES[state],
        state_labels=STATE_LABELS
    )
