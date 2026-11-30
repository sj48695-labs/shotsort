# #11 계획 재검토 기록

## 2026-11-13 /plan 재검토 완료

- 범위: 조사·계획 재작성·plan 커밋만. 구현·push·PR 상태 변경·merge·worktree 정리 없음.
- 조사 기준 HEAD/local tracking/Draft PR #13 head: `45419136c31d87f663d05b9d1913738c32590248`.
- 최신 이슈: https://github.com/sj48695-labs/shotsort/issues/11
- 최신 지침: https://github.com/sj48695-labs/shotsort/issues/11#issuecomment-6845476497
- 이전 지침: 2026-11-04와 2026-11-11 댓글도 기존 구현 재사용과 누락 fixup을 요구한다.
- PR #13: OPEN, Draft. CI `test` SUCCESS (2026-11-10); PR 본문에 적힌 `d25ac05`는 현재 head가 아니므로 현재 검증 증거로 재사용하지 않는다.
- 현재 HEAD에서 `/Users/sujeong/personal/github/sj48695-labs/shotsort/.venv/bin/python -m unittest discover -s tests -v`: **157 tests, OK**, 1.330s. 원시 출력은 임시 `/tmp/shotsort-11-plan-tests.txt`; 보존할 결과는 이 문서에 요약했다.
- 테스트는 subprocess/SDK fake 기반이다. 실제 AI 요청, 실제 스크린샷 전송, 실계정 로그인 및 유료 API 요청은 하지 않았다. GUI 브라우저 검증도 하지 않았다.
- `/tmp/pm-meeting-ww5VhN`은 존재하지 않았다. 최신 이슈 본문과 세 댓글, 사용자 PM 지침을 입력으로 사용했다.
- 기존 plan을 최신 요구와 대조한 자체 검토 2회 완료: P1~P5 완료 이력 보존, P6~P9만 미완료, 각 phase 5개 이하 파일·단일 관심사, 동의 경계·복원·통합 검증 반영.
- 재개 입력은 옆 `.md`의 설계와 미완료 조건이다. 이 기록은 특정 증적이 필요할 때만 읽는다.

## 이전 plan에서 분리한 조사 기록 (원문)


- 기준 worktree/브랜치는 `11-ai-analysis-cli-fallback`이며, 기준 커밋은 `cebb920`이다. 작업 시작 시 추적/미추적 변경은 없다.
- 이슈 #11에는 댓글·라벨이 없으며, 현재 구현은 `providers.ProviderConfig`와 `StructuredProvider`로 Anthropic/OpenAI/xAI **API** 호출만 어댑트한다. `resolve_config()`는 원격 모델명을 필수로 하고, `codex` 별칭을 API OpenAI로 바꾼다.
- `engine.scan_images()`는 공급자를 생성한 뒤 이미지별 분류와 2차 그룹 정규화에 같은 adapter를 쓰며, 오류는 각 이미지의 오류로만 남긴다. 실행한 방식·외부 전송·fallback 사유를 반환하거나 저장하지 않는다.
- GUI [`app.py`](../app.py)는 local/API 4개 선택과 자유 모델명 입력만 제공하며, CLI [`cli.py`](../cli.py)는 API key가 있으면 Anthropic을 기본 선택한다. 어느 쪽도 사용자 동의나 모델 목록/캐시를 갖지 않는다.
- 현재 설치본에서 `codex exec --help`는 `--image`, `--output-schema`, `--sandbox`, `--ephemeral`을 제공하고 `codex login status`도 제공한다. 따라서 첫 CLI 어댑터는 Codex CLI로 한정한다. `claude -p`는 JSON schema와 인증 상태 명령은 확인됐지만, 로컬 이미지를 비대화식으로 첨부하는 안정된 인터페이스를 이 조사에서 확인하지 못했다. Claude CLI는 이름만 지원 대상으로 표시하지 않고, 추후 검증된 이미지 입력 계약이 생긴 뒤 별도 adapter로 추가한다.
- 회의록 경로 `/tmp/pm-meeting-JqcUf3`는 현재 존재하지 않아 읽을 수 없었다. 이 계획은 이슈 본문과 현 코드로 확정한다.


## 이전 완료 표시와 커밋 대조

| 완료 phase | 확인한 커밋 |
| --- | --- |
| P1 실행 정책/Codex | `64145d5` |
| P2 엔진 fallback/캐시 | `17647ec` |
| P3 UI | `fc5871f` |
| P4 CLI | `cc99029` |
| P5 Claude/PC 계정 실행 상태 | `0ba63f0`, `4541913` |

기존 phase의 `구현/검증` 목록은 실행 결과가 아닌 계획이었다. 실제 이번 실행 결과는 위 157개 테스트 통과만이며, 기존 완료 마커가 실제 CLI/브라우저 검증까지 증명하지는 않는다.

## P6 실행 검증 (2026-11-13)
- 설치 help: Codex --image/--output-schema/--output-last-message, Claude --print/--json-schema/--output-format/--tools 확인. auth status는 종료 코드 0만 기록, 인증 원문 미보존. 실제 분류 요청 없음.
- RED: 최종 출력 파일 flag 없음 및 Claude structured_output 미해제 2건 재현. GREEN: provider 28개, runtime 11개 통과. Codex 이미지 임시 파일 정리·stdin, Claude envelope/필수 키, probe 실패 조합, 실제 resolver→adapter→DB와 timeout 로컬 복구 검증.

## P7 실행 검증 (2026-11-13)
- RED: 공급자 변경/이미지 범위 확대/legacy 공급자 선택의 무동의 전송 3건과 TimeoutError 분류 누락 재현.
- GREEN: runtime 13개 및 saved_projects 회귀 통과. 실제 resolver로 저장 동의/명시 False 우선, 공급자·이미지 격리, 인증/한도/네트워크/timeout/2차 정규화 실패의 로컬 복구·추가 공급자 요청 없음 검증. 전송 시도는 fallback 이후에도 표시.

## P8 실행 검증 (2026-11-13)
- 일반 이미지 선택 및 승인된 직접 설정의 공급자/모델/이미지만 저장·복원. 화면 입력 키는 제외하고 환경변수만 재조회. 키가 없으면 재입력 안내와 resolver의 로컬 fallback 사용. 승인 취소는 기존 승인 후 대입/콜백 경계 유지.
- runtime 14개 / GUI contract 9개 통과. 파일 SQLite 연결을 닫고 새 연결에서 설정·공급자/이미지별 동의·공급자/실행별 캐시 복원 검사. 24시간 내 조회 없음, 만료 조회 실패 후 목록/시각/출처 보존 검사. README Keychain 주장을 실제 구현에 맞춤. 실제 GUI 이벤트 증거는 P9에 기록.

## P9 실행 검증 (2026-11-13)
- 엔진 resolve/adapter 초기화 후 동일 실행 결정을 on_execution으로 전달. CLI는 첫 요청 전 실제 provider/model/method/전송·fallback을 출력하고 GUI는 실행 예정/결과를 표시. 원격 시도가 없는 빈 스캔은 외부 전송 없음. 실패 후 이미 시도한 전송은 보존.
- CLI 통합: 실제 cmd_scan→engine/resolver→CLI subprocess fixture/API failure fixture→임시 파일 DB. auto Codex/Claude 텍스트, 이미지 Claude 제외, API 미동의, 동의 API 실패, local-only, 출력 순서·DB 저장·추가 공급자 요청 없음·비밀 마스킹 검사.
- GUI: Playwright + NiceGUI 3.x 임시 venv, 임시 DB `/tmp/shotsort-11-gui-state`, fake CLI capability/API adapter만 사용. 1280x900 및 390x844. URL http://127.0.0.1:8725/ (마지막 모델 확인 수정은 :8727/).
- 실제 이벤트: 빈 화면, API 동의 취소→로컬 저장, 승인, 이미지 켜기→재동의, 새 화면 이미지 복원, 직접 설정 승인 취소→초안 미적용, 승인→요약 갱신→새 화면 승인 선택 복원, 로딩 중 중복 실행 방지, timeout→로컬 복구+전송 시도 표시, 키보드 Tab 이동, 모바일 가로 overflow 없음. 초기 브라우저 스크립트의 캐시 상태 단언은 이전 상태를 읽을 수 있어 증거로 채택하지 않음. 후속 검증은 실행 예정/결과 상태 전이를 기다려 timeout·전송 표시를 재확인.
- 저장 모델 확인에서 기존 휴지통 버튼을 재사용하던 문구 발견. 확인 버튼에 작업 이름을 전달하도록 최소 수정. 최신 서버 :8727에서 missing-model 입력 유지→취소 유지→명시 승인 후 자동 추천 전환을 실제 이벤트로 검사. 추가 AST 이벤트 테스트로 승인/취소 분기 검증.
- 화면 증거: `output/playwright/11-consent-desktop.png`, `11-consent-mobile.png`, `11-direct-approved-mobile.png`, `11-loading-mobile.png`, `11-fallback-mobile.png`, `11-final-desktop.png`, `11-final-model-mobile.png`.
- 실패/대체 경로: 기본 Playwright 캐시 쓰기 EPERM→임시 daemon 경로 사용. Chrome SIGABRT→브라우저 실행 권한 확장으로 해결. 테스트 harness 업데이트 stub의 None 반환은 available=False fixture로 정정했고 제품 코드 변경 없음. password input form 관련 Chrome verbose 메시지는 오류 아님.
- 최종 검증: 기본 Python 전체 166개 통과; Pillow/ImageHash/NiceGUI 포함 임시 venv 전체 166개 통과. CI compileall 및 추가 model_settings/cli_provider compile, scan --help, git diff --check 통과. 저장소에 별도 typecheck/lint 명령은 없음. 신규 의존성 추가 없음.
- 한계: 실제 계정 분류/유료 API 요청 없음. macOS native 창은 미검증. 품질 검토/simplify와 PR 후속 작업은 요청대로 후속 파이프라인에 위임. 브랜치/worktree 정리·rebase·push·merge 수행하지 않음.
- 아래 소스 해시는 브라우저 최종 확인 및 전체 검증의 코드 식별자이며, 이 로그와 같은 P9 커밋에 보존한다.
- `app.py` SHA256 `e9a7f8c99e283d44e1a530c1b6a69d85b767ccf90b2466ef3a611a28c2e09f39`
- `cli.py` SHA256 `5d15ea6cc645fb99e329dd4f0d840ed6a85b1ea5bd63518c38b82fac84745979`
- `engine.py` SHA256 `9e530c305db4293e29e872495d7aa00d5354b0a8220421c8db1027dd46fdd48c`
- `providers.py` SHA256 `ed3eaf109d6b8d05b1b8d5bce838d23610d394e46e70a70bf8ba137ed8f925a0`
- `model_settings.py` SHA256 `7b4b357653259f3521ade51795fe83f72332a3771e4303daf7ae76146b7d939d`

- 마지막 모델 확인 스크립트는 배경 버튼과 대화상자 버튼의 동일 이름 때문에 strict locator 충돌. 트리거 first/승인 last로 범위를 나누고 취소 후 dialog hidden을 기다리는 방법으로 수정하여 성공. :8727 실제 이벤트 결과 `missing_model_cancel_and_confirm=passed`, 오류 요소 0.

## 2026-12-01 /plan 재검토 완료

- 최신 이슈 본문·전체 댓글(마지막 2026-12-01 PM 지침), PR #13 본문/상태/CI/댓글·리뷰 및 회의록 #11 지침을 조회했다. PR 댓글·리뷰 및 이슈 close/reopen 이벤트는 조회 결과 없었다.
- local HEAD와 origin 추적 ref, GitHub PR head 모두 `0a35ff9d2f9618e8cca830c1174039cdf987518b`. PR OPEN/Draft, CI test SUCCESS(2026-11-13). origin 추적 ref 조회를 원격 브랜치 신규 조회로 간주하지 않는다.
- 기존 P1~P9 구현 완료 보존. P6은 현재 P5 `56f7bbb`에 fixup됨(PR 설명과 git log 대조). 과거 계획 SHA를 현재 커밋과 연결했다.
- P9 증거 소스 해시 5개(app.py/cli.py/engine.py/providers.py/model_settings.py)를 현재 파일 SHA256과 대조하여 모두 일치 확인. 과거 브라우저 기록의 fake adapter·실계정/유료 호출·native 미검증 한계 유지.
- 이번 호출에서는 설치 CLI/auth·분류·테스트·브라우저를 새로 실행하지 않았다. 새 성공 증거로 주장하지 않는다.
- 최신 댓글의 실제 지원 증거와 수용 조건별 대조 요구를 P10/P11로 추가. 이미 해결된 코드 간극과 긴 완료 phase 작업 지시는 제거하고 이력은 기존 log 그대로 보존했다.
- ui-design match mode: 기존 app.py/model_settings.py 및 landing CSS 확인. ponytail 적용, 신규 추출·의존성·기능은 제외. 자체 검토 2회: 요구/증거 경계, 완료 번호와 커밋, 파일 5개 이내, 정확한 심볼·선례·검증 명령, 실패 시 새 phase, 권한 경계 확인.
- plan/log 문서만 커밋한다. 구현·rebase·push·Ready·merge·auto-merge·브랜치/worktree 정리는 수행하지 않는다.

## P10 설치 CLI 지원 증거 (2026-12-01)

- 검증 기준 코드: `38aaa3f` (제품 소스는 `0a35ff9`와 동일). 현재 worktree만 사용. 설치·로그인 자동화 및 분류 요청 없음.
- Codex 경로 `/Users/sujeong/.bun/bin/codex`, `codex --version`: `codex-cli 0.171.0` (exit 0). `codex exec --help` exit 0; 기존 CodexCliProvider의 `--image`, `--output-schema`, `--output-last-message`, `--sandbox`(read-only), `--ephemeral`, `--skip-git-repo-check`, `--model` 지원 확인. PC 계정 CLIProvider의 추가 `--ignore-user-config`, `--ignore-rules`, `--config`, `--disable`도 help에 있음. stdin/최종 파일 응답 동작은 아래 fake subprocess 테스트 증거로 한정.
- Claude 경로 `/Users/sujeong/.local/bin/claude`, `claude --version`: `2.1.332 (Claude Code)` (exit 0). `claude --help` exit 0; `--print`/`-p`, `--json-schema`, `--output-format`, `--tools`, `--no-session-persistence`, `--model` 지원. PC 계정의 `--safe-mode`, `--system-prompt`, `--strict-mcp-config`, `--mcp-config`, `--setting-sources`도 help에 있음. Claude 이미지는 계속 제외하며 PC 계정 연결은 두 CLI 모두 텍스트만 허용.
- 인증: 임시 cwd에서 CLIProvider의 cli_environment(API 키 override 제거)를 적용한 `codex login status`, `claude auth status --json` 모두 exit 0 / logged_in=true. 각 subprocess timeout 15초. stdout/stderr 원문·계정 식별자·환경변수 값은 출력/저장하지 않고 bool만 추출했다.
- 실제 providers.probe_cli_capabilities도 실행: 기존 timeout 5초의 help/auth 경로에서 두 CLI 모두 available/logged_in/structured_output=true, Codex images=true / Claude images=false, reason 없음. 이것은 설치 기능·인증 확인이며 공급자 분류 성공 증거가 아니다.
- targeted: `python -m unittest discover -s tests -p 'test_providers.py' -v` 28개 및 `test_cli_provider.py` 7개 통과, skip 0. timeout/미설치/auth 실패 fail-closed, Claude structured_output/result/필수 키, Codex final-output 파일·임시 이미지 정리·read-only/ephemeral, PC 계정 stdin·도구 차단·이미지 거부를 fake runner로 확인. 설치본 계약 불일치 없어 제품 코드 수정 없음.
- 한계: 실제 이미지 입력·계정 분류 성공·유료 API 호출·macOS native는 미검증. help 지원·로그인 bool·fake 응답 성공을 실제 공급자 성공으로 승격하지 않는다. 실계정 분류는 사용자 별도 실행 후 확인할 외부 검증 조건으로 유지.

## P11 수용 조건 회귀와 증거 정리 (2026-12-01)

- 기준 HEAD `38b6d10` (P10). 제품 소스는 `0a35ff9d2f9618e8cca830c1174039cdf987518b`와 동일하며 P9에 기록한 app.py/cli.py/engine.py/providers.py/model_settings.py SHA256 5개가 모두 일치한다. 이번 변경은 tests/test_ai_runtime.py 및 plan/log뿐이다. 아래 각 행의 코드 SHA는 이 제품 SHA를 공통 적용한다.
- 보강 범위/호출 관계: 실제 resolve_execution→scan_images→create_provider 경계→임시 SQLite, on_execution preflight. API SDK 대신 FakeAdapter만 사용한다. API 성공 후보에서 CLI 둘 다 불가, 저장 동의 있음/없음, 키 있음/없음의 조합을 검증한다. 새 의존성·제품 옵션·어댑터 통합 없음. 테스트용 합성 키만 사용하며 테스트에서 외부 요청을 하지 않는다.
- 신규 test_auto_without_cli_requires_consent_and_key_before_api_request: auto에서 동의+키 모두 있어야 선택한 openai API 1회, 그 외 API 0회·로컬 1개 저장. 호출 전에 실제 provider/model/method/전송 여부 통지, 다른 공급자 생성 0회, ScanResult/DB dump에 합성 키 없음.
- 신규 test_catalog_refresh_after_24_hours_preserves_timestamp_on_failure: 정확히 86400초까지 캐시 조회, 86401초에 갱신 1회 시도, 실패 후 목록·원래 fetched_at·source 유지. 기존 API 실패 통합 테스트에는 DB dump의 합성 인증정보 비노출 단언을 추가.
- targeted: providers 28 + cli_provider 7(P10), ai_runtime 최초 14/보강 후 16 + cli_ai_contract 8 + app_ai_contract 10 통과, skip 0. 최종 DB 단언도 아래 전체 실행에서 통과.

| # | 이슈 수용 조건 | 현재 증거 | 관측 및 한계 |
| --- | --- | --- | --- |
| 1 | 모델명을 몰라도 자동 추천으로 시작 | test_auto_uses_codex_default_instead_of_anthropic_default, test_auto_does_not_pass_api_model_to_codex; P9 11-consent-desktop.png | CLI 모델 None(공급자 기본값)으로 resolver/adapter 생성, UI 자동 추천 보존. 실제 공급자 모델 성공은 미검증. |
| 2 | 설치·로그인 확인된 CLI만 선택 | test_capability_probe_requires_installed_logged_in_image_and_schema, test_capability_probe_requires_print_schema_json_and_login, test_probes_fail_closed_on_missing_timeout_and_auth_failure; P10 설치 증거 | 실제 설치본 두 CLI help/auth 통과. 미설치/timeout/auth 실패는 fake fixture에서 제외. help 지원은 실제 분류 성공이 아님. |
| 3 | 실제 공급자·모델·실행 방식 표시 | test_real_scan_resolver_adapter_database_and_preflight_order, test_auto_without_cli_requires_consent_and_key_before_api_request; P9 11-final-desktop.png | 요청 전 상태와 최종 결과 출력, fallback 후 local 상태, 선택 모델 확인. GUI는 동일 소스의 P9 브라우저 증거 재사용. |
| 4 | CLI 실패 후 미동의 API 이미지 전송 금지 | test_cli_process_contract_through_real_resolver_and_database, test_api_requires_exact_scope_or_explicit_consent_with_real_resolver | Codex/Claude timeout→로컬, 추가 API 없음. 미동의/공급자 변경/이미지 확대 시 원격 0회. 실행 실패 후 유료 API 재시도하지 않음. |
| 5 | 키 없음·API 실패에도 로컬 유지 | test_auto_without_cli_requires_consent_and_key_before_api_request, test_api_failures_and_group_failure_never_try_another_provider | 키 없음→로컬, 인증/429/네트워크/timeout/그룹 실패→로컬 저장. 다른 유료 공급자 생성 없음. 실제 SDK 요청 대신 fake adapter. |
| 6 | 목록 실패 시 마지막 정상 목록 | test_catalog_refresh_after_24_hours_preserves_timestamp_on_failure, test_file_database_reopen_preserves_settings_scopes_and_catalog | 24시간 경계, 실패 시 목록/시각/source 보존, DB 재연결 후 공급자·실행별 캐시 격리 통과. 실제 모델 목록 API 미호출. |
| 7 | CLI 외부 전송 안내 | test_real_scan_resolver_adapter_database_and_preflight_order; P9 11-consent-mobile.png, 11-fallback-mobile.png | fake CLI runner 진입 전 실행 예정/external_transfer=yes 출력 확인. GUI는 동일 소스 P9 외부 전송·timeout 안내 재사용. |
| 8 | 키·인증정보 비노출 | test_mask_secret_hides_keys_authorization_and_cli_stderr, test_status_output_uses_actual_result_and_masks_secrets, test_error_output_is_not_exposed_and_images_are_rejected, test_approved_direct_settings_restore_without_screen_key; 신규/기존 runtime DB dump 단언 | 합성 Bearer/sk-key/env assignment 마스킹, 직접 설정 키 저장 제외, DB/결과/CLI 출력 비노출 통과. P10 인증 원문은 출력·보존 안 함. Keychain 미구현·직접 입력 키는 메모리 한정. |
| 9 | 기존 로컬 흐름 유지 | test_local_is_safe_default, test_parser_accepts_new_modes_and_legacy_vendor_shorthands, test_real_scan_resolver_adapter_database_and_preflight_order; 전체 171개 | local-only에서 CLI/API 요청 0회·로컬 DB 저장. 로컬/중복/미리보기/프로젝트/휴지통 회귀 전체 통과. macOS native 창은 미검증. |

- GUI 증거 재사용: P9의 http://127.0.0.1:8725/ 및 최종 모델 확인 :8727/, desktop 1280×900 / mobile 390×844. 당시 빈 상태·로딩·timeout 복구, 동의 취소/승인·이미지 재동의, 직접 설정 취소/재시작 복원, 폐기 모델 취소/승인, Tab 이동·한국어 overflow와 오류 요소 0 기록 및 PNG 7개를 보존. 제품 소스 해시 일치·UI 변경 없음으로 이번에 새 브라우저를 실행하지 않았다. 현재 설치 NiceGUI 렌더링이나 native 검증으로 주장하지 않는다.
- 최종 전체: `python -m unittest discover -s tests -v` **171개, 실패 0, skip 0**. Python 3.11.10, Pillow 12.3.0, ImageHash 4.3.2. 이 Python에는 NiceGUI/openai/anthropic 미설치; GUI 계약은 AST 실행/문자열 확인, 공급자 요청은 fake이므로 실제 GUI/SDK 실행 검증은 아님. P9 임시 venv 결과(166)와 PR 과거 결과(169)는 현재 개수에 섞지 않는다.
- CI 표준 compileall(app/cli/engine/lazy_groups/preview_layout/providers/shotsort) 및 추가 model_settings/cli_provider compile, `python cli.py scan --help`, `git diff --check` 통과. 저장소에 별도 typecheck/lint 설정·명령 없음. 전체 테스트 출력은 임시 /private/tmp/shotsort-11-tests.txt에만 두고 이 요약을 영구 증거로 보존.
- 경계: 실제 계정 분류·유료 API·macOS native는 미검증이며 이슈 전체 완료를 선언하지 않는다. rebase/push/Ready/merge/auto-merge, 브랜치/worktree 정리 없음. simplify·최종 품질 검토·원격/PR/CI SHA 대조는 후속 파이프라인 영역.
- 실행 제약: 최초 P10 git add/commit은 sandbox의 공유 Git index 쓰기 EPERM으로 실패했다. 승인된 커밋 명령만 권한 확장해 `38b6d10`으로 성공했으며 사용자 파일/브랜치를 정리하지 않았다.

## 이슈 #11 브랜치 코드 리뷰 및 수정 (2026-12-01)

- 검토 기준: 현재 브랜치와 origin/main의 변경분, 플랜의 최신 요구·최종 완료 조건, 이슈 본문. 플랜에 별도 `## Spec` 또는 S 번호가 없어 기존 P11 수용 조건 1~9를 아래 S1~S9에 대응시켰다. 개인 Mac에서 사용하는 단일 사용자 앱 기준으로 검토했다.
- P1 수정: 외부 분류 응답의 키만 검사해 `confidence="잘못된 값"`, `project=[]`, `deletable="false"`가 DB 저장 단계에서 스캔을 중단시켰다. `engine.classify_with_provider`에서 문자열·종류·불리언·확신도 자료형 및 0~1 범위를 확인해 기존 로컬 복구 경계 안에서 거부한다. NaN·불리언 확신도도 거부한다.
- P1 수정: 알려진 키 정규식과 일치하지 않는 인증값·입력 내용이 CLI 진단 원문과 SDK 예외를 통해 실행 상태에 노출될 수 있었다. `providers`의 감지·실행 실패는 고정 안내를 사용하고 `engine.provider_error_message`는 오류 종류별 한국어 안내만 전달한다. 초기화·분류·그룹 정리의 세 경로가 같은 함수를 사용한다.
- 변경 도달 범위: `classify_with_provider`의 호출자 `scan_images`, `provider_error_message`를 사용하는 세 원격 실패 경계, CLI 감지/어댑터의 공개 오류, 관련 공급자·엔진 회귀 테스트. GUI/CLI는 기존 상태 전달 경로를 유지하며 화면 구조·스타일·설정·의존성·API 요청 정책을 추가하지 않았다.
- 신규 회귀가 수정 전 실패함을 확인했다. 수정 후 providers 29 + ai_runtime 18 + cli_provider 7 + cli_ai_contract 8 + app_ai_contract 10 = **72개 통과, 건너뜀 0**. 변경 Python 파일 4개 구문 검사와 `git diff --check`도 통과했다. 전체 테스트는 재실행하지 않았다.

| 수용 조건 | 판정 및 근거 |
| --- | --- |
| S1 | 충족 — `providers.resolve_execution`의 CLI 기본 모델 선택; `test_auto_does_not_pass_api_model_to_codex`, `test_auto_uses_codex_default_instead_of_anthropic_default`. |
| S2 | 충족 — `providers.probe_codex_cli`/`probe_claude_cli`; 설치·인증·기능·시간 초과 테스트 및 기존 P10 설치본 증거. 실제 계정 분류 성공은 미검증. |
| S3 | 충족 — `engine.scan_images`의 실행 전 통지와 `cli._print_execution_status`; `test_real_scan_resolver_adapter_database_and_preflight_order`, GUI 상태 계약 테스트. |
| S4 | 충족 — `providers.resolve_execution`의 동의 확인과 `engine.scan_images`의 로컬 복구; `test_api_requires_exact_scope_or_explicit_consent_with_real_resolver`, CLI 시간 초과 통합 테스트. |
| S5 | 충족 — 키 없음·인증·한도·네트워크 실패 시 로컬 복구, 다른 공급자 재시도 없음; `test_auto_without_cli_requires_consent_and_key_before_api_request`, `test_api_failures_and_group_failure_never_try_another_provider`, 신규 잘못된 응답 복구 테스트. |
| S6 | 충족 — `engine.refresh_model_catalog`; 24시간 경계·실패 후 목록/시각 보존 및 DB 재연결 테스트. |
| S7 | 충족 — CLI의 외부 전송 여부를 요청 전 통지; CLI 실제 resolver 통합 테스트 및 기존 P9 브라우저 증거. |
| S8 | 충족 — 진단 원문 제거와 비밀 제외 설정 저장; 신규 `test_remote_diagnostics_never_expose_arbitrary_secrets`, `test_cli_diagnostics_never_expose_unrecognized_credentials_or_input` 및 기존 마스킹·키 복원 제외 테스트. |
| S9 | 충족 — 기존 local 모드와 공급자 단축값 유지; `test_local_is_safe_default`, CLI 파서·resolver 통합 테스트. |

- 디자인: ui-design 기존 디자인 유지 방식으로 기존 app.py/model_settings.py와 P9 증거를 대조했다. 비개발자가 전송 범위를 확인한 뒤 분석을 시작하는 흐름을 유지했다. 이번에는 화면 파일을 수정하지 않았고 브라우저·390px·키보드 검증을 새로 실행하지 않았다.
- 한계: 실제 계정의 Codex 이미지/Claude OCR 분류·유료 API 호출·모델 목록 API·macOS 네이티브 창은 새로 검증하지 않았다. 모의 실행과 계약 테스트 통과를 실제 공급자 성공으로 간주하지 않는다. Keychain 미구현은 기존 플랜 범위대로 유지한다. 외부 검증 완료나 이슈 전체 완료를 선언하지 않는다.
