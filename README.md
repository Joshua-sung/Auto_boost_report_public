# Channeling Booster Report Automation

네이버 쇼핑 순위 데이터를 기반으로 리포트용 데이터 정제, 업체별 HTML 리포트 생성, AI 인사이트 초안 작성까지 이어지는 업무 자동화 프로젝트의 공개용 포트폴리오 버전입니다.

> 이 저장소는 공개 포트폴리오용으로 민감정보와 실제 고객 데이터를 제거한 버전입니다. 실제 운영 저장소의 API 키, 고객 연락처, 원본 리포트, 토큰 파일, 실명 데이터는 포함하지 않습니다.

## 1. 문제 정의

기존 업무는 StoreArt에서 내려받은 원본 순위 엑셀을 사람이 직접 정리하고, 상품별 리포트 화면을 캡처한 뒤, PPT/PDF로 재구성하고, 업체별 인사이트 메일을 수동 작성하는 방식이었습니다.

운영 기준으로 격주 1회 약 1.5근무일, 월 약 3근무일이 반복 투입되었고, 스토어와 상품 수가 늘어날수록 파일명 오류, 첨부 누락, 회차 실수, 데이터 정합성 문제가 커지는 구조였습니다.

## 2. 핵심 아이디어

- 변동 가능한 네이버 `MID` 대신 내부 고유 식별자인 `EDBoost_ID`를 기준으로 상품을 추적합니다.
- `Current_MID`와 `Past_MIDs`를 함께 관리하여 재등록 상품의 과거/현재 데이터를 연결합니다.
- 같은 MID에 여러 키워드가 들어오면 마스터테이블의 메인 키워드를 기준으로 최종 리포트 데이터를 선택합니다.
- 검수용 `processed` 파일에는 중복 키워드 행을 보존하고, 고객용 `report_ready` 파일에는 최종 기준 행만 남깁니다.
- 반복 제작 업무를 GUI 버튼 흐름으로 묶어 비개발자도 사용할 수 있게 구성합니다.
- AI는 분석 초안을 작성하고, 실제 발송은 Gmail 임시보관함에서 사람이 최종 검수 후 진행합니다.

## 3. 자동화 흐름

```mermaid
flowchart LR
    A["StoreArt 원본 데이터"] --> B["Master / Client Contacts"]
    B --> C["엑셀 정제\nprocessed / report_ready"]
    C --> D["HTML/PDF 리포트 생성"]
    C --> E["AI 인사이트 생성"]
    D --> F["Gmail Draft 생성"]
    E --> F
    F --> G["사람 최종 검수 후 발송"]
```

## 4. 공개용 데모에 포함된 실제 코드

이 공개용 폴더에는 운영 전체 코드가 아니라, 민감정보 없이 실행 가능한 핵심 미니 파이프라인이 포함되어 있습니다.

| 파일 | 역할 |
| --- | --- |
| `src/boost_public/pipeline.py` | 샘플 원본 CSV 정제, MID/EDBoost_ID 매칭, 메인 키워드 선택, 순위 요약, HTML/인사이트 생성 |
| `src/boost_public/run_demo.py` | 익명 샘플 데이터로 전체 데모 파이프라인 실행 |
| `sample_data/raw/storeart_rank_sample.csv` | 익명 StoreArt 원본 형태 샘플 |
| `sample_data/master/master_table_sample.csv` | 익명 마스터테이블 샘플 |
| `sample_data/config/client_contacts_sample.csv` | 익명 고객 연락처/회차 관리 샘플 |

## 5. 로컬 실행

Python 3.10 이상에서 별도 패키지 설치 없이 실행할 수 있습니다.

```powershell
cd C:\Users\admin\Desktop\Works\boost_auto_public
python src\boost_public\run_demo.py
```

실행 후 아래 파일이 생성됩니다.

```text
sample_data/generated/
├─ processed/
│  ├─ processed_demo.csv
│  └─ report_ready_demo.csv
├─ reports/
│  └─ *_report_demo.html
└─ insights/
   └─ *_insight_demo.txt
```

## 6. 주요 기능

- StoreArt 원본 데이터 정제
- 같은 MID 중복 데이터 처리 및 메인 키워드 기준 선택
- 재등록 상품의 구 MID/신 MID 데이터 연결
- Active 상품만 리포트/인사이트 대상으로 필터링
- 업체별 HTML 리포트 생성
- 순위 요약 지표 계산
- AI 호출 없이 공개용 mock 인사이트 생성
- 민감정보 없는 샘플 데이터 기반 실행

## 7. 성과 예시

| 항목 | 자동화 전 | 자동화 후 |
| --- | --- | --- |
| 회당 작업 시간 | 약 12시간 | 약 2시간 |
| 월 작업 시간 | 약 24시간 | 약 4시간 |
| 월 반복 업무 절감 | - | 약 20시간 |
| 시간 절감률 | - | 약 83.3% |

API 비용은 실제 운영량에 따라 달라지지만, 현재 규모 기준 월 약 1달러 수준으로 운영 가능하도록 프롬프트 캐싱과 코드 기반 템플릿 조립을 적용했습니다.

## 8. 공개용 저장소 구성

```text
boost_auto_public/
├─ README.md
├─ SECURITY_CHECKLIST.md
├─ .gitignore
├─ .env.example
├─ requirements.txt
├─ docs/
│  └─ architecture.md
├─ src/
│  └─ boost_public/
│     ├─ __init__.py
│     ├─ pipeline.py
│     └─ run_demo.py
└─ sample_data/
   ├─ README.md
   ├─ raw/
   │  └─ storeart_rank_sample.csv
   ├─ master/
   │  └─ master_table_sample.csv
   ├─ config/
   │  └─ client_contacts_sample.csv
   ├─ processed/
   │  └─ report_ready_sample.csv
   ├─ insights/
   │  └─ .gitkeep
   └─ reports/
      └─ .gitkeep
```

## 9. 공개 전 주의사항

운영 저장소를 그대로 public 전환하지 않습니다. 공개용 저장소에는 샘플 데이터와 익명화된 실행 코드만 포함해야 합니다.

실제 코드를 추가로 공개하기 전에는 `SECURITY_CHECKLIST.md`를 기준으로 민감정보 제거 여부를 반드시 확인해야 합니다.

