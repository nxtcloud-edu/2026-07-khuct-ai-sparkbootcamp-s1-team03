# 🍚 오밥뭐 (오늘 밥 뭐먹지?)

경희대 학생을 위한 맞춤형 식단 추천 웹앱.
매일 식사를 기록하면 영양 상태를 분석하고, 부족한 영양소를 채워주는 메뉴를 추천합니다.

## 주요 기능

| 기능 | 설명 |
|------|------|
| 📝 식사 기록 | 학식/주변 식당 메뉴를 선택해 간편 기록 |
| 💡 맞춤 추천 | 과거 2일 영양 분석 → 부족한 영양소 보완 메뉴 2개 추천 |
| 🐾 캐릭터 리포트 | 주간 영양 상태에 따라 5종 캐릭터로 시각화 |
| 📊 레이더 차트 | 6가지 영양소(열량/탄수화물/단백질/지방/당류/나트륨) 한눈에 확인 |
| 📅 달력 기록 | 월간 달력에서 기록 여부 확인, 과거 날짜도 기록 가능 |
| 📤 공유 | 주간 리포트를 친구에게 공유 |

## 기술 스택

- Python 3.12 + Flask
- SQLite (단일 파일 DB)
- React 18 (CDN, Babel)
- Jinja2 템플릿
- uv (패키지 매니저)

## 실행 방법

```bash
# 1. 클론
git clone https://github.com/nxtcloud-edu/2026-07-khuct-ai-sparkbootcamp-s1-team03.git
cd 2026-07-khuct-ai-sparkbootcamp-s1-team03

# 2. 패키지 설치
uv sync

# 3. 메뉴 데이터 초기화 (최초 1회)
uv run python seed_data.py

# 4. 서버 실행
uv run python app.py

# 5. 브라우저 접속
# http://127.0.0.1:5001
```

## 이미지 파일 세팅

드라이브에서 받은 AI_SPARK 폴더 기준:

```bash
mkdir -p static/images/restaurants static/images/school_meals
cp AI_SPARK/캐릭터\ 이미지/mascot-*.png static/images/
cp AI_SPARK/가게\ 메뉴\ 이미지/* static/images/restaurants/
cp AI_SPARK/학식\ 메뉴\ 이미지/* static/images/school_meals/
```

## 페이지 구조

```
/ ................... 랜딩 페이지 (비로그인)
/signup ............. 회원가입
/login .............. 로그인
/home/ .............. 홈 (달력 + 기록 + 추천)
/character/ ......... 캐릭터 주간 리포트
/meal/ .............. 식단 선택 (기존 UI)
/me ................. 내 정보 (BMI/체지방)
```

## 점수 계산 로직

- Mifflin-St Jeor 공식으로 개인별 TDEE 계산
- 6개 영양소별 목표 대비 비율 → 구간표 기반 100점 만점 채점
- 근거: KDRI 2020, WHO 당류 지침, HEI-2015 나트륨 밀도

## 캐릭터 상태 (5종)

| 상태 | 조건 | 이모지 |
|------|------|--------|
| 건강함 | 균형 잡힌 식단 | 😊 |
| 단백질과다 | 단백질 비율 85%+ | 💪 |
| 지방과다 | 지방 비율 80%+ | 😮‍💨 |
| 혈당스파이크 | 당류 비율 80%+ | 😴 |
| 영양부족 | 전체 평균 40 이하 | 😢 |

## 팀 구성

| 담당 | 역할 |
|------|------|
| 팀원 A | 회원 시스템, DB 설계, 추천 엔진, 홈 화면 |
| 팀원 B | 캐릭터 리포트, 레이더 차트, 공유 페이지 |
| 팀원 C | 메뉴 데이터 수집, 영양 점수 계산기 |

---

**2026 AI Spark Bootcamp S1 - Team 03**
경희대학교 | NxtCloud Edu
