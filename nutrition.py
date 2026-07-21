"""
오밥뭐 영양점수 계산기 — Python 포팅
원본: 오밥뭐_영양점수_계산기.js (약간엄격 semiStrict 버전)

공식 근거:
- BMR: Mifflin-St Jeor (1990)
- 단백질: KDRI 0.91g/kg/day
- 당류: WHO 유리당 5%E
- 나트륨: HEI-2015 에너지밀도 방식
- 탄수화물/지방: KDRI AMDR
"""

from datetime import date, datetime


# ===== 1. 개인 목표치 계산 =====

PAL = {
    'sedentary': 1.2,
    'light': 1.375,
    'moderate': 1.55,
    'active': 1.725,
}


def calc_age(birth_date_str):
    """생년월일 문자열 → 만 나이"""
    bd = datetime.strptime(birth_date_str, '%Y-%m-%d').date()
    today = date.today()
    return today.year - bd.year - ((today.month, today.day) < (bd.month, bd.day))


def calc_targets(sex, age, height_cm, weight_kg, activity='moderate'):
    """개인 목표치 계산 (한끼/하루)"""
    # BMR (Mifflin-St Jeor)
    if sex == 'male':
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161

    tdee = bmr * PAL.get(activity, 1.55)

    return {
        'tdee': tdee,
        'meal_calorie': tdee / 3,
        'meal_protein': (0.91 * weight_kg) / 3,
        'meal_sugar': (tdee * 0.05) / 4 / 3,
        'daily_calorie': tdee,
        'daily_protein': 0.91 * weight_kg,
        'daily_sugar': (tdee * 0.05) / 4,
    }


# ===== 2. 약간엄격 채점 구간표 =====

BANDS = {
    'calorie_ratio': [
        (85, 115, 15),
        (70, 84.9, 10),
        (116, 130, 10),
        (55, 69.9, 5),
        (131, 145, 5),
    ],
    'carb_percent_e': [
        (52.5, 67.5, 15),
        (45, 52.4, 10),
        (67.6, 75, 10),
        (37.5, 44.9, 5),
        (75.1, 82.5, 5),
    ],
    'protein_ratio': [
        (95, 270, 20),
        (75, 94.9, 15),
        (270.1, 99999, 15),
        (55, 74.9, 10),
        (35, 54.9, 5),
    ],
    'fat_percent_e': [
        (13.5, 32.5, 15),
        (9, 13.4, 10),
        (32.6, 37.5, 10),
        (37.6, 42.5, 5),
    ],
    'sugar_ratio': [
        (0, 150, 15),
        (150.1, 225, 10),
        (225.1, 300, 5),
    ],
    'sodium_density': [
        (0, 1.3, 20),
        (1.31, 1.75, 15),
        (1.76, 2.25, 10),
        (2.26, 2.75, 5),
    ],
}


def score_by_bands(value, band_set):
    """구간표에서 점수 찾기"""
    for min_val, max_val, score in band_set:
        if min_val <= value <= max_val:
            return score
    return 0


# ===== 3. 채점 함수 =====

def score_nutrition(user_profile, intake, scope='meal'):
    """
    영양 점수 계산 (100점 만점)

    user_profile: dict with sex, age, height_cm, weight_kg, activity
    intake: dict with kcal, carbs, protein, fat, sodium, sugar
    scope: 'meal' (한끼) or 'day' (하루)
    """
    targets = calc_targets(
        user_profile['sex'],
        user_profile['age'],
        user_profile['height_cm'],
        user_profile['weight_kg'],
        user_profile.get('activity', 'moderate'),
    )

    if scope == 'day':
        cal_target = targets['daily_calorie']
        protein_target = targets['daily_protein']
        sugar_target = targets['daily_sugar']
    else:
        cal_target = targets['meal_calorie']
        protein_target = targets['meal_protein']
        sugar_target = targets['meal_sugar']

    kcal = intake['kcal']
    if kcal <= 0:
        return {'scores': {}, 'total': 0, 'grade': '기록없음'}

    # 비율 계산
    calorie_ratio = (kcal / cal_target) * 100
    carb_percent_e = (intake['carbs'] * 4 / kcal) * 100
    protein_ratio = (intake['protein'] / protein_target) * 100
    fat_percent_e = (intake['fat'] * 9 / kcal) * 100
    sugar_ratio = (intake['sugar'] / sugar_target) * 100 if sugar_target > 0 else 0
    sodium_density = intake['sodium'] / kcal  # mg per kcal

    # 구간표 대입
    scores = {
        'calorie': score_by_bands(calorie_ratio, BANDS['calorie_ratio']),
        'carb': score_by_bands(carb_percent_e, BANDS['carb_percent_e']),
        'protein': score_by_bands(protein_ratio, BANDS['protein_ratio']),
        'fat': score_by_bands(fat_percent_e, BANDS['fat_percent_e']),
        'sugar': score_by_bands(sugar_ratio, BANDS['sugar_ratio']),
        'sodium': score_by_bands(sodium_density, BANDS['sodium_density']),
    }

    total = sum(scores.values())
    if total >= 70:
        grade = '우수'
    elif total >= 40:
        grade = '보통'
    else:
        grade = '주의'

    return {
        'targets': targets,
        'ratios': {
            'calorie_ratio': round(calorie_ratio, 1),
            'carb_percent_e': round(carb_percent_e, 1),
            'protein_ratio': round(protein_ratio, 1),
            'fat_percent_e': round(fat_percent_e, 1),
            'sugar_ratio': round(sugar_ratio, 1),
            'sodium_density': round(sodium_density, 2),
        },
        'scores': scores,
        'total': total,
        'grade': grade,
    }


# ===== 4. 여러 끼니 합산 헬퍼 =====

def sum_meals(meals):
    """여러 끼니 영양소를 합산"""
    result = {'kcal': 0, 'carbs': 0, 'protein': 0, 'fat': 0, 'sodium': 0, 'sugar': 0}
    for m in meals:
        result['kcal'] += m.get('kcal', 0)
        result['carbs'] += m.get('carbs', 0)
        result['protein'] += m.get('protein', 0)
        result['fat'] += m.get('fat', 0)
        result['sodium'] += m.get('sodium', 0)
        result['sugar'] += m.get('sugar', 0)
    return result


# ===== 5. 추천 엔진 =====

def get_today_school_menu_rotation(day_of_month=None):
    """오늘 날짜 기준 학식 로테이션 번호 (1~17)"""
    if day_of_month is None:
        day_of_month = date.today().day
    return ((day_of_month - 1) % 17) + 1


def recommend_menus(user_profile, past_2days_intakes, candidate_menus):
    """
    과거 2일 섭취 분석 → 오늘 메뉴 추천

    user_profile: dict (sex, age, height_cm, weight_kg, activity)
    past_2days_intakes: list of dicts (각 끼니 영양소)
    candidate_menus: list of menu dicts (오늘 선택 가능한 메뉴들)

    Returns: sorted list of (menu, complement_score, reason)
    """
    targets = calc_targets(
        user_profile['sex'],
        user_profile['age'],
        user_profile['height_cm'],
        user_profile['weight_kg'],
        user_profile.get('activity', 'moderate'),
    )

    # 과거 2일 평균 (하루 기준)
    if not past_2days_intakes:
        # 기록 없으면 모든 메뉴 동등 → 점수 높은 순
        results = []
        for menu in candidate_menus:
            intake = {
                'kcal': menu['kcal'], 'carbs': menu['carbs'],
                'protein': menu['protein'], 'fat': menu['fat'],
                'sodium': menu['sodium'], 'sugar': menu['sugar'],
            }
            s = score_nutrition(user_profile, intake, scope='meal')
            results.append((menu, s['total'], '기록 없음 — 영양점수 기준'))
        results.sort(key=lambda x: x[1], reverse=True)
        return results

    # 2일간 하루 평균 영양소
    total = sum_meals(past_2days_intakes)
    days = 2
    avg_daily = {k: v / days for k, v in total.items()}

    daily_cal_target = targets['daily_calorie']
    daily_protein_target = targets['daily_protein']
    daily_sugar_target = targets['daily_sugar']

    # 부족/초과 판단 (목표 대비 비율)
    gaps = {
        'kcal': (avg_daily['kcal'] - daily_cal_target) / daily_cal_target,        # + 초과, - 부족
        'protein': (daily_protein_target - avg_daily['protein']) / daily_protein_target,  # + 부족
        'fat': (avg_daily['fat'] * 9 / max(avg_daily['kcal'], 1) * 100 - 25) / 25,      # %E 기준 25% 초과 여부
        'sodium': (avg_daily['sodium'] - 2300) / 2300,    # 2300mg 기준 초과 여부
        'sugar': (avg_daily['sugar'] - daily_sugar_target) / max(daily_sugar_target, 1),  # + 초과
    }

    # 각 후보 메뉴에 보완 점수 매기기
    results = []
    for menu in candidate_menus:
        complement_score = 50  # 기본점

        # 칼로리 과잉이었으면 → 저칼로리 메뉴 선호
        if gaps['kcal'] > 0.1:
            if menu['kcal'] < daily_cal_target / 3:
                complement_score += 15
            elif menu['kcal'] > daily_cal_target / 3 * 1.2:
                complement_score -= 10

        # 단백질 부족이었으면 → 고단백 선호
        if gaps['protein'] > 0.1:
            complement_score += min(20, int(menu['protein'] / 2))

        # 나트륨 과잉이었으면 → 저나트륨 선호
        if gaps['sodium'] > 0:
            if menu['sodium'] < 1500:
                complement_score += 15
            elif menu['sodium'] > 2500:
                complement_score -= 15

        # 당류 과잉이었으면 → 저당 선호
        if gaps['sugar'] > 0.5:
            if menu['sugar'] < 10:
                complement_score += 10
            elif menu['sugar'] > 20:
                complement_score -= 10

        # 지방 과잉이었으면 → 저지방 선호
        if gaps['fat'] > 0.2:
            if menu['fat'] < 25:
                complement_score += 10
            elif menu['fat'] > 35:
                complement_score -= 10

        # 추천 이유 생성
        reasons = []
        if gaps['protein'] > 0.1 and menu['protein'] >= 35:
            reasons.append('단백질 보충')
        if gaps['sodium'] > 0 and menu['sodium'] < 1500:
            reasons.append('나트륨 낮음')
        if gaps['kcal'] > 0.1 and menu['kcal'] < 700:
            reasons.append('칼로리 적당')
        if gaps['sugar'] > 0.5 and menu['sugar'] < 10:
            reasons.append('당류 낮음')
        if not reasons:
            reasons.append('균형 잡힌 식단')

        results.append((menu, complement_score, ', '.join(reasons)))

    results.sort(key=lambda x: x[1], reverse=True)
    return results
