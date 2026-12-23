# Phase 09 최종 통합 QA 보고서

검수일: 2026-12-22  
환경: Windows, Python 3.12.3, 프로젝트 `.venv`

## 결론

필수 요구사항과 Phase 08 선택 기능의 자동 검증이 모두 통과했다. 데이터셋 20장, EDA, 단일 headless 스캔, 실제 HighGUI 창 생성, 20장 평가, 보고서 수치와 그림 링크를 다시 확인했다. 금지 의존성이나 소스·문서의 개인 절대 경로는 발견되지 않았다.

## 실행 명령과 결과

| 검수 항목 | 실행/검증 | 결과 |
|---|---|---|
| 의존성 | `.venv\Scripts\python.exe -m pip check` | 충돌 없음 |
| 환경 | `python -m document_scanner --check-setup` | Python, NumPy, OpenCV, 20장 모두 정상 |
| 데이터 | `python -m document_scanner --validate-dataset` | 20/20, easy 5, hard 15, 평가 그룹별 5 |
| EDA | `--run-eda --eda-output outputs\final_qa_run\eda` | 20장 완료, 공식 CSV/히스토그램 JSON 해시 일치 |
| 단일 스캔 | `--scan-image <한글 경로> --scan-output ...` | `success`, 7개 이미지 단계와 JSON 생성 |
| GUI | `run_interactive_scanner(..., max_frames=1)` | 실제 HighGUI 시작·1회 계산·자동 종료 성공 |
| 전체 테스트 | `python -m unittest discover -s tests -v` | 47개 통과 |
| 20장 평가 | `--evaluate-dataset --evaluation-output ...` | 20건, 공식 판정 핵심 필드 차이 0 |
| 보고서 링크 | 모든 Markdown 상대 링크 검사 | 14개 확인, 누락 0 |

격리 재현본은 194개 파일, 149.23MB였다. 공식 산출물과 비교 후 불필요한 중복을 남기지 않기 위해 `outputs/final_qa_run/`만 정리한다.

## 평가 수치 재계산

| 조건 | 테스트 | 성공 | 부분 성공 | 실패 | 공식 실패 | 엄격 성공률 |
|---|---:|---:|---:|---:|---:|---:|
| 전체 | 20 | 7 | 1 | 12 | 13 | 35% |
| simple | 5 | 4 | 0 | 1 | 1 | 80% |
| shadow | 5 | 0 | 1 | 4 | 5 | 0% |
| steep_angle | 5 | 1 | 0 | 4 | 4 | 20% |
| complex_background | 5 | 2 | 0 | 3 | 3 | 40% |

모든 행에서 `성공 + 공식 실패 = 검토 수`가 성립했다. 공식 평가와 재생성 평가의 `id`, 그룹, 자동 상태, 사람 라벨, 공식 성공 여부 차이는 0건이었다. 리뷰 시트는 각각 20장, 실패 파라미터 비교 그림은 3장, 전이 행렬은 20행(5개 이미지×4개 설정)이다.

## 오류 경로와 저장 정책

자동 테스트는 다음을 검증한다.

- 없는 경로, 지원하지 않는 확장자, 손상된 PNG
- 빈 배열, 잘못된 dtype·채널 수
- 0·짝수·음수 blur 커널과 역전된 Canny 임계값
- 문서 미검출 상태와 후속 단계 중단
- 퇴화·중복·오목 좌표 거부
- GUI/웹캠 종료 시 창과 카메라 자원 정리
- GUI/웹캠 저장 파일의 충돌 방지

Headless·EDA·평가 명령은 사용자가 지정한 출력 디렉터리 안의 결정적 파생 파일을 갱신한다. 원본 데이터는 수정하지 않으며, 이전 파생 결과를 보존하려면 새 출력 디렉터리를 지정해야 한다.

## 제약·경로·민감정보 검사

- PyTorch, TensorFlow, Keras, Tesseract, SciPy, Shapely import 및 의존성 없음
- 네 점 정렬은 `geometry.py`에서 NumPy로 직접 구현
- 소스·문서·설정에 개인 Windows/Linux 홈 절대 경로나 사용자명 하드코딩 없음
- 한글 파일 경로의 실제 headless 실행과 이미지 저장·재로딩 테스트 통과
- 보고서 이미지에는 이름·연락처·거래 정보처럼 보이는 문자열이 있으므로 외부 공개 전 제공 범위 확인 또는 마스킹 필요

## 남은 수동 확인

- 트랙바를 사람이 직접 움직였을 때의 조작감과 창 배치
- 실제 웹캠의 장치 인덱스, 운영체제 권한, 프레임 속도, `s` 캡처 결과
- 외부 제출본에 포함될 이미지의 개인정보·민감정보 정책
- 다양한 PDF 뷰어에서의 육안 렌더링(구조·페이지 수 자동 검증은 통과)

## 제출 기준 산출물

- 구현: `src/document_scanner/`
- 자동 테스트: `tests/`
- 메타데이터: `data/metadata/`
- 평가 결과: `outputs/evaluation/`
- 실패 분석: `outputs/parameter_experiments/`
- 최종 분석: `reports/final_analysis_report.md`
- 요구사항 추적: `reports/requirements_traceability.md`
