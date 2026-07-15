# Sample Data

모든 회사명, 이메일, 상품명, MID, 계약 회차는 공개 데모용 허구값입니다.

## Files

- `raw/vendor_rank_sample.csv`: 중복 키워드, 과거 MID, 종료 상품을 포함한 익명 원본
- `master/master_table_sample.csv`: `Client_ID`, 리포트 묶음, 회차 예외, 서비스 기간을 포함한 상품 기준표
- `config/client_contacts_sample.csv`: 고객 사용 여부와 현재 회차를 포함한 연락처 구조
- `processed/report_ready_sample.csv`: 최신 판정 규칙을 적용한 기대 결과

## Scenarios

- `EDBoost_00001`: 같은 MID의 키워드 두 개 중 메인 키워드를 선택하고 서비스 시작 전 날짜를 비웁니다.
- `EDBoost_00002`: 구 MID와 신 MID의 날짜별 순위를 하나의 연속 데이터로 병합합니다. Active이므로 종료일 이후 값도 유지합니다.
- `EDBoost_00003`: Inactive 상품이라 최종 리포트에서 제외됩니다.
- `EDBoost_00004`: 같은 고객의 별도 리포트 묶음과 회차 예외를 보여줍니다.
- `EDBoost_00005`: `Automation_Target=N`이라 최종 리포트에서 제외됩니다.
