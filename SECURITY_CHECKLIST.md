# 민감정보 제거 체크리스트

공개 GitHub 저장소에 업로드하기 전에 아래 항목을 반드시 확인합니다.

## 절대 포함하면 안 되는 파일

- `.env`
- `gmail_credentials.json`
- `gmail_token.json`
- `credentials.json`
- `token.json`
- `client_secret*.json`
- 실제 Google Sheet 인증 파일
- 실제 Gmail OAuth 토큰
- 실제 API 키가 들어간 설정 파일
- 실제 고객 연락처 CSV
- 실제 `master_table.xlsx`
- 실제 외주업체 원본 엑셀
- 실제 `report_ready.xlsx`
- 실제 PDF/HTML 리포트
- 실제 AI 인사이트 txt
- 실제 Gmail 발송 로그

## 반드시 익명화해야 하는 정보

- 고객사명
- 담당자명
- 이메일 주소
- 전화번호
- 실제 네이버 상품명
- 실제 MID
- 실제 EDBoost_ID 매핑
- 실제 Client_ID 매핑
- 실제 키워드
- 실제 리포트 그룹, 회차 override, 계약 회차
- 매출, 판매량 등 고객 식별 가능한 운영 정보
- Google Sheet URL
- GitHub Actions Secret 이름이 아닌 실제 값

## 공개 가능 정보

- 아키텍처 설명
- 자동화 흐름
- 익명 샘플 데이터
- 컬럼 구조
- 오류 처리 방식
- 업무 개선 효과
- 실행 화면 캡처 단, 고객명/메일/API 키/파일 경로가 보이지 않아야 함

## 공개 전 점검 명령 예시

```powershell
rg -n "ANTHROPIC|GROQ|GOOGLE|gmail|token|secret|client_secret|@|eoding|naver|hanmail|nate|gmail.com" .
rg -n "MID|EDBoost|Current_MID|Past_MIDs" sample_data
git status --short
```

`rg` 결과에 실제 고객 또는 인증 정보가 보이면 공개하지 않습니다.

## 권장 공개 방식

1. 기존 운영 저장소를 그대로 public 전환하지 않습니다.
2. 새 폴더 또는 새 저장소를 만듭니다.
3. Git history 없이 깨끗하게 시작합니다.
4. 코드에서 민감정보를 환경변수와 샘플 설정으로 분리합니다.
5. 샘플 데이터는 모두 가명/허구값으로 작성합니다.
6. 최종 점검 후 새 GitHub public repository에 push합니다.
