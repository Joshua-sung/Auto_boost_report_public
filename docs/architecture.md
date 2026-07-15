# Architecture

## Data Layers

| 계층 | 역할 |
| --- | --- |
| Raw | 외부 순위 데이터. 동일 MID의 여러 키워드 행을 포함할 수 있습니다. |
| Master | `EDBoost_ID`, 현재·과거 MID, 메인 키워드, 상태, 서비스 기간, 리포트 묶음을 관리합니다. |
| Client Contacts | `Client_ID`, 메일 표기명, 사용 여부, 현재 회차를 관리합니다. |
| Processed | 사람이 예외를 검수할 수 있도록 원본 행과 중복 키워드를 보존합니다. |
| Report Ready | Active·자동화 대상 상품만 남기고 메인 키워드와 서비스 시작일 규칙을 적용합니다. |
| Report Unit | `Client_ID + Report_Group + effective round` 단위의 최종 산출물입니다. |

## Effective Round

1. 상품에 `Round_Override`가 있으면 해당 값을 사용합니다.
2. 없으면 고객의 `현재회차`에 1을 더합니다.
3. 자동 증가를 사용하지 않는 고객은 현재 회차를 그대로 사용합니다.

이 구조는 같은 고객이 여러 상품군을 서로 다른 시점에 시작해도 각각 별도 리포트로 생성할 수 있게 합니다.

## Eligibility

```text
master matched
AND Status == Active
AND Automation_Target == Y
AND enabled Client_ID exists
```

Active는 운영자의 명시적 의사를 나타내므로 서비스 종료일보다 우선합니다. 서비스 시작일은 리포트 기간 안에 있는 경우 시작 전 날짜만 비웁니다.

## Public vs Private

| 공개 데모 | 비공개 운영 환경 |
| --- | --- |
| CSV 샘플 정제 | Excel/Google Sheet 동기화 |
| 익명 HTML 리포트 | Chrome 기반 PDF 일괄 저장 |
| mock 인사이트 | Claude API + 프롬프트 캐시 |
| 로컬 파일 출력 | Gmail OAuth Draft 생성 |
| CLI 상품 선택 | Tkinter 체크박스 GUI |

Gmail은 운영 환경에서도 자동 발송하지 않고 Draft까지만 생성하며, 최종 발송은 사람이 검수합니다.
