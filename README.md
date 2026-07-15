# Channeling Booster Report Automation

네이버 쇼핑 순위 데이터를 고객별 리포트로 전환하는 운영 업무를 자동화한 프로젝트의 **익명 공개 데모**입니다. 외부 원본 정제, 상품 식별자 연결, 리포트 대상 판정, 업체·상품군·회차별 HTML 생성, mock 인사이트 작성까지 로컬에서 실행할 수 있습니다.

> 실제 고객명, 이메일, 상품 MID, API 키, OAuth 파일, 발송 로그는 포함하지 않습니다. Claude와 Gmail은 공개 데모에서 호출하지 않고 명시적인 mock 경계로 대체합니다.

## Problem

기존에는 외부 순위 엑셀을 사람이 직접 정리하고, 상품 화면을 캡처해 PPT/PDF로 재구성한 뒤, 업체별 인사이트와 이메일을 반복 작성했습니다. 격주 1회 약 12시간, 월 약 24시간이 필요했고 상품과 고객이 늘수록 누락·회차·첨부 오류도 함께 증가했습니다.

## Outcome

| 항목 | 자동화 전 | 자동화 후 |
| --- | ---: | ---: |
| 회당 작업 시간 | 약 12시간 | 약 2시간 |
| 월 작업 시간 | 약 24시간 | 약 4시간 |
| 월 반복 업무 절감 | - | 약 20시간 |
| 시간 절감률 | - | 약 83.3% |

운영 환경에서는 AI 프롬프트 캐싱과 코드 기반 본문 조립을 적용해 현재 규모 기준 API 비용을 월 약 1달러 수준으로 관리했습니다.

## Architecture

```mermaid
flowchart LR
    A["외부 원본 순위 데이터"] --> B["Master / Client Contacts"]
    B --> C["검수용 processed"]
    B --> D["고객용 report_ready"]
    D --> E["Client_ID + 리포트 묶음 + 회차"]
    E --> F["HTML/PDF 리포트"]
    E --> G["AI 인사이트"]
    F --> H["Gmail Draft"]
    G --> H
    H --> I["사람 최종 검수 후 발송"]
```

공개 데모는 `A~G`의 핵심 판단 로직을 익명 데이터와 mock 인사이트로 재현합니다. 실제 PDF 브라우저 자동화, Google Sheet 동기화, Claude API, Gmail OAuth 코드는 보안상 공개 범위에서 제외했습니다.

## Demo Output

아래 화면은 저장소의 익명 CSV 샘플을 로컬 파이프라인으로 처리해 생성한 HTML 리포트입니다.

![Anonymized report demo](docs/images/report-demo.png)

## Implemented Rules

- 변동 가능한 MID를 내부 고유 ID인 `EDBoost_ID`에 연결합니다.
- `Current_MID`와 `Past_MIDs`를 함께 인덱싱하고, 구 MID·신 MID의 날짜별 최적 순위를 한 행으로 병합합니다.
- 같은 MID에 여러 키워드가 있으면 마스터의 메인 키워드 행을 최종 데이터로 선택합니다.
- 검수용 `processed`에는 중복 키워드 행을 보존하고 `report_ready`에는 기준 행만 남깁니다.
- `Status=Active`이면서 `Automation_Target=Y`인 상품만 고객 리포트 대상으로 사용합니다.
- Active 상태를 운영 기준으로 우선하며, 서비스 종료일이 지났더라도 Active면 데이터를 자르지 않습니다.
- 서비스 시작일 전 날짜는 리포트 데이터에서 제외합니다.
- `Client_ID + Report_Group + Round_Override`로 한 업체의 여러 상품군과 서로 다른 회차를 분리합니다.
- 특정 `EDBoost_ID`만 선택해 리포트와 인사이트를 만들 수 있어 GUI 체크박스 동작을 CLI로 재현합니다.
- 1위·5위권·10위권 유지 기준을 코드로 계산해 AI가 임의로 수치를 만들지 않도록 합니다.

## Repository

```text
boost_auto_public/
├─ src/boost_public/
│  ├─ pipeline.py       # 정제, 대상 판정, 리포트 그룹화, HTML/mock 인사이트
│  └─ run_demo.py       # 공개 데모 CLI
├─ sample_data/
│  ├─ raw/              # 익명 외부 원본
│  ├─ master/           # 익명 상품 마스터
│  ├─ config/           # 익명 고객·회차 정보
│  └─ processed/        # 기대 report_ready 샘플
├─ tests/
│  └─ test_pipeline.py
├─ docs/
│  ├─ architecture.md
│  └─ images/report-demo.png
└─ SECURITY_CHECKLIST.md
```

## Run

Python 3.10 이상에서 외부 패키지 없이 실행됩니다.

```powershell
cd boost_auto_public
python src\boost_public\run_demo.py
```

생성 결과:

```text
sample_data/generated/
├─ processed/
│  ├─ processed_demo.csv
│  └─ report_ready_demo.csv
├─ reports/
│  ├─ Sample_Travel_A_Core_4차_report_demo.html
│  ├─ Sample_Travel_A_Expansion_2차_report_demo.html
│  └─ Sample_Golf_B_Golf_6차_report_demo.html
└─ insights/
   └─ *_insight_demo.txt
```

### Select Products

특정 상품만 생성하려면 옵션을 반복해서 전달합니다. 운영 GUI의 상품 체크박스와 같은 선택 경계입니다.

```powershell
python src\boost_public\run_demo.py `
  --select-product EDBoost_00001 `
  --select-product EDBoost_00004
```

`processed`와 `report_ready`는 전체 검수용으로 생성되고, HTML과 mock 인사이트만 선택 상품으로 제한됩니다.

## Test

```powershell
python -m unittest discover -s tests -v
```

테스트는 다음을 검증합니다.

- 중복 MID·키워드의 검수 데이터 보존
- 메인 키워드 선택 및 과거 MID 연결
- Active/Inactive, 자동화 대상, 서비스 시작일 규칙
- 업체별 리포트 묶음과 회차 예외
- 선택 상품만 생성하는 실행 경계
- 유지 일수 표현과 샘플 출력 회귀 검사

## Security Boundary

공개 저장소를 운영 환경에 직접 연결하지 않습니다. 외부 API와 Gmail을 사용하려면 별도 비공개 환경에서 `.env`, Google OAuth 파일, 실제 고객 설정을 구성해야 합니다. 공개 전 검사는 [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md)를 따릅니다.
