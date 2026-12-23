# 문서 스캐너 프로젝트 실행 로드맵

이 디렉터리의 문서는 `3-1미션.pdf`의 요구사항을 실제 구현 순서로 재구성한 Codex 작업 지시서다. 번호 순서대로 진행하며, 각 phase가 끝날 때 해당 문서의 완료 조건을 확인한다.

## 사용 방법

1. 프로젝트 루트에서 Codex를 실행한다.
2. 아래 순서에 따라 한 번에 하나의 phase 문서를 요청에 첨부하거나, `phases/phase_XX_*.md를 읽고 이 단계를 수행해 줘`라고 요청한다.
3. Codex가 남긴 검증 결과와 미완료 항목을 확인한 뒤 다음 phase로 넘어간다.
4. 이전 phase의 산출물이 없거나 검증에 실패했다면 다음 단계로 넘어가지 말고 먼저 보완한다.

## 진행 순서

| 순서 | 문서 | 핵심 산출물 |
|---|---|---|
| 0 | `phase_00_requirements_and_scaffold.md` | 요구사항 추적표, 프로젝트 골격, 실행 환경 |
| 1 | `phase_01_dataset_and_metadata.md` | 20장 입력 데이터, 촬영 조건 메타데이터 |
| 2 | `phase_02_eda.md` | 히스토그램 분석 코드와 EDA 결과 |
| 3 | `phase_03_preprocessing_and_edges.md` | 그레이스케일·블러·Canny 파이프라인 |
| 4 | `phase_04_contours_and_perspective.md` | 문서 검출, 좌표 정렬, 투시 변환, 이진화 |
| 5 | `phase_05_interactive_application.md` | 경로 입력, 단계별 GUI, 트랙바, 결과 저장 |
| 6 | `phase_06_evaluation_and_tuning.md` | 20장 자동 평가, 조건별 성공률, 실패 분석 자료 |
| 7 | `phase_07_report.md` | 최종 분석 보고서 |
| 8 | `phase_08_optional_features.md` | 선택 과제 및 보너스 기능 |
| 9 | `phase_09_final_qa.md` | 전체 요구사항 검수와 재현 가능한 실행 절차 |

## 전체 제약 사항

- Python 3.8 이상을 사용한다.
- 필수 라이브러리는 OpenCV(`opencv-python>=4.5`)와 NumPy(`numpy>=1.20`)다.
- 시각화에는 Matplotlib/Seaborn을 선택적으로 사용할 수 있다.
- PyTorch, TensorFlow, Keras와 같은 딥러닝 프레임워크 및 Tesseract 같은 완성형 OCR 라이브러리는 사용하지 않는다.
- 네 점의 좌표 정렬은 `scipy.spatial`, `shapely` 같은 외부 기하 라이브러리에 맡기지 않고 Python/NumPy로 직접 구현한다.
- 사용자가 직접 만든 기존 변경사항은 보존하고, 작업 전 현재 파일을 먼저 확인한다.
- 각 phase는 코드뿐 아니라 실행 또는 테스트 결과까지 남겨야 완료로 본다.

## 권장 운영 원칙

- 필수 범위를 먼저 끝내고 `phase_08`의 선택 기능을 진행한다.
- GUI를 사용할 수 없는 환경에서는 동일 파이프라인을 CLI 인자나 설정 파일로 실행하고 중간 이미지를 파일로 저장하는 대체 경로를 제공한다.
- 실제 20장 데이터가 아직 없다면 코드는 준비할 수 있지만, 데이터 기반 phase의 완료를 임의의 성공 수치로 채우지 않는다.

