# Architecture Draft

## 목적

운영자가 StoreArt 원본 데이터를 받은 뒤 GUI에서 버튼 순서대로 실행하면, 정제된 리포트 데이터, 업체별 PDF, AI 인사이트, Gmail Draft가 생성되도록 구성합니다.

## 주요 모듈

| 모듈 | 역할 |
| --- | --- |
| `storeart_importer.py` | 원본 엑셀 정제, MID/EDBoost_ID 매칭, `processed`와 `report_ready` 생성 |
| `report_html_generator.py` | 업체별 HTML/PDF 리포트 생성 |
| `phase4_insight_generator.py` | AI 인사이트 초안 생성 |
| `phase5_email_drafter.py` | Gmail Draft 생성 |
| `phase3_master_manager.py` | Google Sheet 기반 마스터/연락처 동기화 |
| `boost_launcher.py` | Tkinter GUI 실행 진입점 |

## 데이터 기준

- `EDBoost_ID`: 내부 고유 상품 ID
- `Current_MID`: 현재 네이버 상품 MID
- `Past_MIDs`: 재등록 전 과거 MID 목록
- `Status`: Active 상품만 리포트/인사이트 대상으로 사용
- `Keyword`: 같은 MID에 여러 키워드가 있을 때 메인 키워드 선택 기준

## 산출물

- `processed`: 검수용 중간 파일. 같은 MID의 여러 키워드 행을 보존합니다.
- `report_ready`: 리포트 생성용 최종 파일. 같은 상품 데이터는 메인 키워드 기준으로 정리합니다.
- `reports`: 업체별 PDF 리포트
- `insights`: AI 인사이트 txt
- `Gmail Draft`: 최종 발송 전 사람이 검수하는 메일 초안

## 안전 설계

- Gmail은 자동 발송하지 않고 Draft까지만 생성합니다.
- API 키와 OAuth 토큰은 `.env` 및 로컬 credential 파일로 분리합니다.
- 고객/상품 데이터는 공개 저장소에 포함하지 않습니다.

