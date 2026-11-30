# #11 AI 분석 모델 선택과 CLI 우선 실행·API fallback

- 플랜식별자: `EEA656FF` (기존 계획 계승).
- 출처: [이슈 #11 본문·전체 댓글](https://github.com/sj48695-labs/shotsort/issues/11), 특히 [2026-12-01 PM 지침](https://github.com/sj48695-labs/shotsort/issues/11#issuecomment-7284915934), 사용자 PM 지침.
- 재검토 완료: **P1~P9 완료 보존 / P10~P11 완료 (실제 공급자 분류·native는 외부 검증 대기)**.
- 판단 근거: 최신 댓글은 기존 구현 재작성이 아니라 실제 CLI 지원 증거와 수용 조건 대조를 요구한다. 기존 코드와 브라우저 증거의 소스 해시가 일치하므로 완료 phase를 재개하지 않고 증거 갱신만 추가한다.
- 기준 코드: `0a35ff9d2f9618e8cca830c1174039cdf987518b`; local HEAD/origin 추적 ref/[Draft PR #13](https://github.com/sj48695-labs/shotsort/pull/13) head 일치. 원격 브랜치는 후속 단계에서 다시 조회한다.
- 기존 `11-ai-analysis-cli-fallback` 브랜치·현재 worktree만 사용한다. 실행·검증·실패 기록은 [옆 기록 파일](11-ai-analysis-cli-fallback.log.md)에 보존하며 기본 설계 입력으로 읽지 않는다.

## 최신 요구와 범위

11월 19~21일 및 12월 1일 댓글은 Codex/Claude 어댑터·동의 UI·fallback·캐시/재시작 구현을 반복하지 말고, mock과 실제 공급자 성공을 구분하라는 증거 기준을 추가했다. 12월 1일에는 폐기 모델·캐시 실패·비밀값 마스킹 및 desktop/390px 상태 검증을 다시 명시했다. 기능 추가·정책 철회는 없다.

비개발자가 모델명을 몰라도 자동 추천을 선택하고, 외부 전송 범위를 확인한 뒤 스캔하는 것이 주 흐름이다. `ui-design` match mode: `app.py`, `model_settings.py`, `docs/landing/styles.css`, `docs/landing/index.html`의 기존 한국어 안내·컴포넌트·스타일을 유지한다.

- 기존 `auto`, `local`, `cli`, `api`, `direct`를 보존한다.
- 자동 선택: 검증된 Codex CLI → Claude CLI(OCR 텍스트만) → 선택한 공급자의 동의된 API → 로컬. 이미지 분석에서는 Claude CLI를 제외한다.
- 위 순서는 **실행 전 후보 선택**이다. 이미 선택한 CLI 요청이 실패하면 바로 로컬로 복구하며 API를 새로 호출하지 않는다. API 실패도 로컬로 복구하고 다른 유료 공급자로 재시도하지 않는다.
- CLI도 외부 전송임을 첫 요청 전에 알린다. GUI API 동의는 공급자+이미지 범위로 저장하며 CLI는 매 실행 `--allow-api-transfer`가 필요하다. 거부·범위 불일치 시 API 요청은 0회다.
- 캐시는 공급자+실행 방식으로 격리하고 24시간 뒤 갱신 시도, 실패 시 마지막 목록/시각을 유지한다. 폐기된 저장 모델은 확인 전 덮어쓰지 않는다.
- 직접 입력 키는 화면 메모리에만 두며 DB·로그·오류·화면에 원문을 노출하지 않는다. 환경변수를 지원하며 Keychain은 미구현이다.
- CLI 설치/로그인 자동화, 새 공급자·보안 저장소·캐시 구조, 어댑터 통합, 리디자인, 형제 이슈 #4/#1의 구현은 제외한다. 공통 추출 P0도 필요 없다.
- 현재 /plan은 조사·문서 갱신·plan 커밋만 수행한다. rebase·브랜치/worktree 생성/전환/정리, Ready 전환·merge·auto-merge는 하지 않는다. Draft 유지.

## 현재 구조와 증거 연결

| 관심사 | 파일·심볼 | 기존 검증 선례 |
| --- | --- | --- |
| CLI 지원 감지·선택 | `providers.py`: `probe_codex_cli`, `probe_claude_cli`, `resolve_execution` | `tests/test_providers.py`: `ExecutionPolicyTest`, `test_probes_fail_closed_on_missing_timeout_and_auth_failure` |
| CLI 응답·오류 | `providers.py`: `CodexCliProvider.generate_json`, `ClaudeCliProvider.generate_json`, `mask_secret`; `cli_provider.py`: `CLIProvider.generate_json`, `check_cli_login` | `tests/test_providers.py`: `test_structured_envelopes_and_required_keys`; `tests/test_cli_provider.py`: `test_codex_uses_stdin_schema_readonly_and_final_output`, `test_claude_structured_response_and_no_tools` |
| 동의·복구·실행 안내 | `engine.py`: `scan_images`, `classify_provider_error`, `on_execution`; `cli.py`: `cmd_scan`, `_print_execution_status` | `tests/test_ai_runtime.py`: `test_api_requires_exact_scope_or_explicit_consent_with_real_resolver`, `test_api_failures_and_group_failure_never_try_another_provider`; `tests/test_cli_ai_contract.py`: `test_real_scan_resolver_adapter_database_and_preflight_order` |
| 설정·캐시 복원 | `engine.py`: `save_ai_settings`, `load_ai_settings`, `refresh_model_catalog`; `model_settings.py`: `ModelSettings.from_saved`, `saved_choices` | `tests/test_ai_runtime.py`: `test_file_database_reopen_preserves_settings_scopes_and_catalog`; `tests/test_app_ai_contract.py`: `test_approved_direct_settings_restore_without_screen_key` |
| GUI 동의·폐기 모델 | `app.py:index` 내부 `refresh_mode`, `request_api_consent`, `confirm_missing_saved_model`, `do_scan`, `show_execution` | `tests/test_app_ai_contract.py`: `test_missing_model_confirmation_keeps_input_until_approved`; P9 브라우저 기록과 `output/playwright/11-*.png` |

이전 plan의 Codex stdout 처리·Claude envelope·암묵 동의·설정 미복원·실행 전 안내 누락은 P6~P9에서 해결됐다. 현재 간극으로 다시 구현하지 않는다. P9 브라우저 증거는 fake capability/API 기반이며 실제 공급자 성공 증거가 아니다. PR의 CI 성공도 실제 계정 실행을 보장하지 않는다.

## Phase별 계획

### Phase 1 (완료) — 실행 정책·Codex CLI

- 현재 보존 커밋 `f17e233` (과거 `64145d5`). `providers.py`, `tests/test_providers.py`.

### Phase 2 (완료) — 엔진 fallback·설정·캐시

- 현재 보존 커밋 `f5155a4` (과거 `17647ec`). `engine.py`, `tests/test_ai_runtime.py`.

### Phase 3 (완료) — 분석 방식·동의 UI

- 현재 보존 커밋 `1d6a64c` (과거 `fc5871f`). `app.py`, `tests/test_app_ai_contract.py`, `README.md`.

### Phase 4 (완료) — CLI mode·전송 동의·상태

- 현재 보존 커밋 `71fe068` (과거 `cc99029`). `cli.py`, `tests/test_cli_ai_contract.py`, `README.md`.

### Phase 5 (완료) — Claude CLI fallback·PC 계정

- 현재 보존 커밋 `56f7bbb` (과거 `0ba63f0`, `4541913` 및 P6 fixup 포함). 기존 두 CLI 경로 유지.

### Phase 6 (완료) — CLI 응답 계약·timeout

- P5 `56f7bbb`에 fixup 보존. Codex 최종 출력 파일, Claude `structured_output`/`result`, 필수 키·timeout·임시 파일 정리 검증 유지.

### Phase 7 (완료) — API 동의 경계

- 현재 보존 커밋 `e48090e`. `engine.py`, `tests/test_ai_runtime.py`, `tests/test_saved_projects.py`의 범위 동의·로컬 복구 검증 유지.

### Phase 8 (완료) — 설정·캐시 재실행 복원

- 현재 보존 커밋 `93122c5`. 비밀 제외 설정·범위 동의·모델 캐시 복원 및 Keychain 문구 정정 유지.

### Phase 9 (완료) — GUI/CLI 실행 전 안내·통합 검증

- 현재 보존 커밋 `0a35ff9`. 실제 resolver/engine+fake subprocess/SDK 통합, desktop/390px 브라우저 증거 유지.
- 과거 실행 실패와 대체 검증 경로는 옆 기록에 보존한다. 새 실행 시 실패 원인을 확인해 다른 경로를 택하며, 과거 실패를 현재 불가 판정의 근거로 삼지 않는다.

### Phase 10 (완료) — 설치 CLI 지원 증거 갱신

- 관심사: 비용 없는 설치본 계약 확인. 의존: 완료 P6. 예상 4개 파일 이내.
- 기본 변경: 이 plan의 완료 마커, `plans/11-ai-analysis-cli-fallback.log.md`. 설치본 불일치가 재현될 때만 `providers.py`, `tests/test_providers.py` 최소 fixup.
- 대상/선례: 위 CLI probe/adapter 심볼 및 `cli_provider.py:CLIProvider.generate_json`, `tests/test_cli_provider.py`의 비대화식 flag 처리. 두 adapter를 통합하지 않는다.
- 현재 설치 경로·버전, `codex exec --help`, `claude --help`에서 adapter가 실제 쓰는 flag를 대조한다. Codex 이미지/schema/최종 출력/read-only/ephemeral, Claude print/schema/JSON/tools 지원을 각각 기록한다. Claude 이미지 제외와 직접 PC 계정의 텍스트 전용 제약을 유지한다.
- 인증 상태 명령은 timeout을 두고 캡처하여 성공 여부/로그인 bool만 남긴다. 계정 식별자·인증 원문·환경변수 값을 출력하거나 보존하지 않는다. 설치 없음·미로그인은 사실과 다음 확인 조건을 기록하며 로그인 자동 수행은 하지 않는다.
- 증거를 설치본 help·인증 상태 / fake subprocess 응답 계약 / 실제 공급자 분류 성공으로 나눠 기록한다. help나 인증 성공을 이미지 입력·분류 성공으로 승격하지 않는다. 실제 스크린샷·계정 분류·유료 요청은 자동 실행하지 않고 미검증으로 명시한다.
- 테스트: `python -m unittest discover -s tests -p 'test_providers.py' -v`, `python -m unittest discover -s tests -p 'test_cli_provider.py' -v`.
- 완료: 버전·지원/제외 flag·인증 판정·timeout/응답 fixture와 남은 실제 실행 한계가 근거로 연결됨. 도구 부재를 공급자 성공으로 기록하지 않음.
- 커밋: `test: [P10] #11 설치 CLI 지원 증거 갱신`.

### Phase 11 (완료) — 수용 조건 회귀와 증거 정리

- 관심사: 기존 동작의 수용 조건 대조. 의존: P10. 예상 5개 파일 이내.
- 기본 변경: 이 plan의 완료 마커, `plans/11-ai-analysis-cli-fallback.log.md`. 누락 재현 시에만 `tests/test_ai_runtime.py`, `tests/test_cli_ai_contract.py`, `tests/test_app_ai_contract.py` 보강. 제품 결함 수정으로 5개를 넘으면 새 phase를 추가하고 완료 phase는 유지한다.
- 선례: 위 표의 resolver→engine→adapter→DB 통합 테스트를 재사용한다. 엔진 전체 mock이나 소스 문자열 검사만으로 정책 성공을 판정하지 않는다.
- 대조: Codex 우선/Claude 텍스트 대체/이미지 Claude 제외, CLI 불가+동의 API 선택, 미동의·공급자 변경·이미지 확대 시 API 0회, CLI 실행 실패→로컬, 동의 API 실패→로컬, 타 유료 API 요청 0회. 각 경로의 실제 provider/model/method 및 요청 전 외부 전송 안내를 확인한다.
- 보안·복원: 합성 비밀값으로 오류/출력/DB 비노출, 폐기 모델 취소·승인, 24시간 TTL·갱신 실패 시 목록/시각 보존, 파일 DB 재연결 후 설정·이미지/공급자 동의·캐시 격리를 확인한다. 실제 키를 fixture에 넣지 않는다.
- 수용 조건 9개 각각에 테스트 이름 또는 브라우저 증거, 코드 SHA, 관측 결과, 미검증 한계를 연결한 표를 log에 남긴다. PR의 169개와 P9의 166개는 과거 결과이므로 현재 실행 개수로 덮어 주장하지 않는다.
- GUI: 기존 P9 기록·PNG와 현재 소스 해시의 일치를 근거로 재사용 가능 여부를 명시한다. UI 변경 또는 증거 누락이 있으면 browser/Playwright 스킬을 읽고 fake adapter+임시 DB로 desktop 1280×900/390×844를 재검증한다. 빈/로딩/timeout 복구, 동의 취소·승인·이미지 재동의, 직접 설정 취소·재시작 복원, 폐기 모델 확인, 키보드·보이는 포커스·긴 한국어/overflow를 확인한다. URL·viewport·행동·결과·콘솔 오류와 코드 해시를 기록하고 캡처를 보존한다. 실제 공급자 성공·macOS native 검증과 혼동하지 않는다.
- 검증: `python -m unittest discover -s tests -v`, `.github/workflows/ci.yml`의 `python -m compileall -q app.py cli.py engine.py lazy_groups.py preview_layout.py providers.py shotsort.py`, `python cli.py scan --help`, `git diff --check`. Python/의존성 및 skip 개수도 기록한다.
- 완료: 수용 조건마다 현재 증거 또는 명시적 외부 검증 한계가 있고 새 결함/미완료 작업은 plan에 남음. 실제 공급자 성공 증거가 없으면 그 조건을 미검증으로 유지하며 이슈 전체 완료를 선언하지 않는다.
- 커밋: `test: [P11] #11 잔여 수용 조건과 검증 증거 정리`.

## 최종 완료 조건·후속 경계

1. P1~P9 완료와 현재 커밋 연결을 유지하고 P10/P11만 순차 수행한다. 새 기능·설계 추출을 추가하지 않는다.
2. CLI→동의된 API→로컬의 선택 정책과 요청 실패→로컬 정책을 구분하여 검증하고, 비밀값 비노출·기존 local/vendor shorthand 회귀를 확인한다.
3. mock 성공, 설치본 기능/인증 확인, 실제 공급자 성공, macOS native 확인을 분리한다. 실제 계정/유료 호출 미검증은 숨기지 않는다.
4. phase 완료 마커와 새 필수 조건은 plan에, 실행·실패·재개 증거는 옆 log에 저장한다. 완료 시 두 파일을 `git add -f`로 함께 보존한다.
5. 후속 파이프라인이 원격 브랜치·local·PR head·CI SHA를 재조회해 대조한다. 이 /plan 호출과 후속 검증 phase에서 Ready·merge·auto-merge 및 worktree/브랜치 정리는 하지 않는다. Draft 유지.


## 남은 외부 검증 조건

- P10/P11 증거 갱신과 회귀 검증은 완료했다. 실제 계정의 Codex 이미지 분류, Claude OCR 텍스트 분류, 동의된 유료 API 분류 및 macOS native 창 검증은 미실행이다. 설치본 help·인증 확인과 fake subprocess/SDK 결과만으로 이슈 전체 완료를 선언하지 않는다.
- P11에 auto 모드의 CLI 불가→동의·키 충족 시에만 API 요청/미충족 시 로컬, 요청 전 provider/model/method/전송 안내, 24시간 TTL 경계 및 갱신 실패 시 시각 보존 회귀를 추가했다. 실행 증거와 수용 조건 표는 옆 log에 보존한다.
