---
name: erc-report
description: >-
  Generates and updates ERC English Reading Club student achievement HTML reports
  (Speed Phonics 1, 2 or Speed Phonics 3, 40-point scale) into reports/학생이름_날짜.html
  by cloning index.html and updating only student scores, star ratings, and feedback.
  Don't use for redesigning index.html, changing CSS/layout, or building unrelated web apps.
---

# ERC 성취도 분석 리포트 작성 규칙

## 0. 작업 순서 (구현계획 먼저 보고 → 승인 후 실행)
1. 파일을 만들거나 고치기 전에, **어떤 파일의 어느 부분을 어떻게 바꿀지 '구현계획'을 먼저 쉽게 설명**한다.
2. 사용자가 **"진행해"**라고 말하기 전까지는 **절대 마음대로 파일을 만들거나 고치지 않는다.**

## 1. 디자인 보호 및 원본 유지 (절대 수정 금지)
1. **디자인 수정 절대 금지**: `index.html`의 모양, 색깔, 여백, 글씨체, A4 종이 크기(`210mm × 297mm`), 차트 구조, JS 계산 엔진은 **단 한 줄도 고치지 않는다.**
2. **요청 외 수정 금지**: 사용자가 요청한 항목(교재, 학생 이름, 날짜, 영역별 점수, 별점, 총평 등) **이외에는 절대 손대지 않는다.**
3. **원본 파일 보호**: 루트 `index.html`은 절대 덮어쓰지 말고, 항상 `reports/학생이름_YYYYMMDD.html` (예: `reports/이원빈_20260619.html`) 이름으로 **복사 생성**한다.
4. **페이지별 폰트 크기 기준**:
   - **페이지 1 (대시보드 & 세부 도표)**: A4 1페이지 규격에 맞춰 콤팩트한 기본 비율(`text-xs` / `text-sm`) 유지.
   - **페이지 2 (종합 학습총평 및 피드백)**: 섹션 타이틀 `text-base`(16px), 본문 `text-[13.5px]`, 섹션 배지 및 별점 라벨 `text-xs`(12px), 별 아이콘 `text-lg` 유지.
   - 어떤 수정 시에도 전체 문서는 반드시 **A4 2페이지** 규격을 넘기지 않는다.

## 2. 점수 체계 및 등급 기준 (40점 만점)
시험지 2개(Part 1 20점 + Part 2 20점) 합산 **총 40점 만점** 기준으로 `index.html`의 `COURSE_PRESETS`와 동일하게 계산한다.
- **Part 1 (20점 만점)** = `영역 A (15점)` + `영역 B (5점)`
- **Part 2 (20점 만점)** = `영역 C (10점)` + `영역 D (10점)`
- **종합 점수 (40점 만점)** = `Part 1 + Part 2`
- **백분율(%)**: 소수점 첫째 자리에서 반올림한 정수 (예: `39/40 = 97.5%` → `98%`)
- **원형 차트 (`stroke-dashoffset`)**: `263.89 * (1 - 종합백분율/100)` (소수점 둘째 자리까지)
- **막대 게이지**: `style="width: {파트백분율}%;"`
- **등급 배지**:
  - **90% 이상**: `Excellent` (`bg-emerald-100 text-emerald-700` / 종합: `최우수 (Excellent)`)
  - **70% ~ 89%**: `Good` (`bg-amber-100 text-amber-700` / 종합: `우수 (Good)`)
  - **70% 미만**: `Developing` (`bg-rose-100 text-rose-700` / 종합: `발전 필요 (Developing)`)

## 3. 의사결정 트리 (교재 및 분기 선택)
- **교재 선택 (`#ctrl-course`)**:
  - `Speed Phonics 1, 2` → `value="sp2"` (`selected` 이동)
  - `Speed Phonics 3` → `value="sp3"` (`selected` 유지)
- **다음 단계 안내 (`#feedback-next-section`)**:
  - `sp3`는 `hidden` 유지, `sp2`는 노출하며 종합 백분율 **85% 이상**이면 `[B Level]` 진입 안내, **85% 미만**이면 현재 단계 복습 방향 작성.
- **2페이지 피드백 작성 전**: 반드시 [references/feedback-guide.md](references/feedback-guide.md)를 먼저 읽고 5단계 분류, 어조 분리, 볼드 금지, 별점 6개 연동 규칙을 그대로 따른다.

## 4. 리포트 생성 실행 절차
`index.html`을 직접 편집하지 말고, **반드시 [scripts/create_report.py](scripts/create_report.py) 스크립트를 통해 생성**한다.
1. 처음 사용할 때는 `python .agents/skills/erc-report/scripts/create_report.py --help`로 입력 스키마와 옵션을 확인한다.
2. [references/feedback-guide.md](references/feedback-guide.md) 규칙에 맞춰 2페이지 피드백(`analysis`, `comment`, `sp2`일 때 필요 시 `nextTitle`/`nextIntro`/`nextList`)을 **볼드(`<strong>`, `**`) 없이** 작성한다.
3. 임시 JSON 파일(예: `scratch/report_input.json`)에 `course`, `student`, `date`, `scores` (`A`~`D`), `stars` (6개 항목 1~5점), `feedback`을 담아 아래 명령으로 실행한다:
   ```powershell
   python .agents/skills/erc-report/scripts/create_report.py --input "<json_경로>" --open
   ```
   - `--open` 옵션은 생성된 `reports/학생이름_YYYYMMDD.html`을 기본 브라우저(Edge) 대신 **Google Chrome(`chrome.exe`)으로 직접 실행**한다.

## 5. 생성 후 검증 체크리스트
- [ ] 원본 `index.html`이 수정되지 않았는가?
- [ ] `reports/학생이름_YYYYMMDD.html` 파일명과 경로가 맞는가?
- [ ] 총점(40점 만점), Part 1/2(각 20점), 백분율, 원형 차트, 배지가 정확한가?
- [ ] 페이지 2 본문에 `<strong>`이나 `**굵은 글씨**`가 없는가?
- [ ] `영역별 성취 수준 분석`은 객관적 설명체, `선생님 총평`만 격려·다짐 어조인가?
- [ ] A4 2페이지를 넘기지 않는 분량인가?
