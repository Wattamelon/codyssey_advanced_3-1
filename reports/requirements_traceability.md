# 요구사항 추적표

상태 표기: `완료`, `준수`, `수동 확인 필요`

## 필수 기능

| ID | PDF 요구사항 | 구현 위치 | 검증 방법 | 상태 |
|---|---|---|---|---|
| ENV-01 | Python 3.8 이상 | `pyproject.toml` | Python 버전 및 패키지 메타데이터 확인 | 완료 |
| ENV-02 | OpenCV 4.5+, NumPy 1.20+ | `pyproject.toml`, `requirements.txt` | `.venv`의 `--check-setup`, 패키지 설치 | 완료 |
| DATA-01 | 테스트 이미지 20장 | `cv19_test_images/` | `--validate-dataset`으로 개수/형식/중복 확인 | 완료 |
| DATA-02 | 촬영 조건 기록 | `data/metadata/dataset.json` | 스키마 및 그룹별 개수 검증 | 완료 |
| EDA-01 | 이미지별 픽셀 히스토그램/밝기 분석 | `src/document_scanner/eda.py`, `outputs/eda/` | 통계 파일과 이미지별 256-bin 그래프 확인 | 완료 |
| EDA-02 | 쉬운/어려운 사례 히스토그램 비교 | `outputs/eda/difficulty_histograms.png` | 동일 축의 정규화 분포와 그룹 통계 확인 | 완료 |
| PRE-01 | 컬러→그레이스케일 | `preprocessing.py` | BGR/BGRA/Gray 합성 및 실제 이미지 테스트 | 완료 |
| PRE-02 | 가우시안 블러 | `preprocessing.py` | 0/짝수/음수 커널 거부 및 결과 shape 테스트 | 완료 |
| EDGE-01 | Canny 엣지 검출 | `preprocessing.py` | 임계값 순서·범위와 합성 사각형 엣지 테스트 | 완료 |
| GUI-01 | 블러/Canny 트랙바 실시간 조절 | `gui.py` | 모의 이벤트 루프 및 실제 HighGUI 1프레임 smoke check | 완료 |
| CONT-01 | 닫힌 윤곽선과 면적 필터링 | `detection.py` | 합성/실제 이미지와 최소 면적 비율 확인 | 완료 |
| CONT-02 | `approxPolyDP` 사각형 검출 | `detection.py` | 볼록한 4점 후보 및 미검출 상태 검증 | 완료 |
| CONT-03 | 검출 사각형 원본 오버레이 | `detection.py`, `outputs/scans/` | 실제 결과의 빨간 사각형 확인 | 완료 |
| GEO-01 | 좌상-우상-우하-좌하 직접 정렬 | `geometry.py` | 24개 순열, 대칭 마름모, 퇴화/오목 좌표 테스트 | 완료 |
| GEO-02 | 투시 변환 | `geometry.py` | 출력 크기와 합성/실제 변환 결과 확인 | 완료 |
| POST-01 | 적응형 이진화 | `postprocessing.py` | 블록 크기 검증과 이진 출력값 확인 | 완료 |
| OUT-01 | JPG/PNG 결과 저장 | `image_io.py`, `gui.py` | 충돌 없는 저장 2회 및 재로딩 테스트 | 완료 |
| APP-01 | 이미지 경로 입력 즉시 처리 | `cli.py`, `pipeline.py`, `gui.py` | headless 및 GUI 진입점 테스트 | 완료 |
| APP-02 | 원본→전처리→엣지→윤곽선→결과 표시 | `gui.py` | 여섯 창 출력 호출과 상태 대체 화면 확인 | 완료 |
| EVAL-01 | 20장 문서 검출 성공 여부 | `evaluation.py`, `outputs/evaluation/` | 자동 상태와 사람 라벨 레코드 20개 확인 | 완료 |
| EVAL-02 | 조건별 성공률 표 | `outputs/evaluation/condition_summary.csv` | 성공+공식 실패=테스트 수 재계산 | 완료 |
| EVAL-03 | 최소 3건 실패 원인/조정 분석 | `outputs/parameter_experiments/` | cv19_003/008/018 전후 이미지와 설정 확인 | 완료 |
| REPORT-01 | 파라미터 딜레마 분석 | `reports/evaluation_report.md`, `reports/final_analysis_report.md`, 전이 행렬 | 다섯 이미지×네 설정의 결과 비교 | 완료 |
| REPORT-02 | 규칙 기반 한계와 학습 기반 필요성 | `reports/final_analysis_report.md` | 실제 실패 결과와 결론 연결 확인 | 완료 |

## 선택/보너스 기능

| ID | 요구사항 | 구현 위치 | 상태 |
|---|---|---|---|
| OPT-01 | 웹캠 실시간 검출/캡처 | `webcam.py`, 모의 카메라 테스트 | 구현·자동 검증 완료(실제 하드웨어 수동 확인 필요) |
| OPT-02 | NumPy 가우시안 컨볼루션과 속도 비교 | `convolution.py`, `outputs/benchmarks/` | 완료 |
| OPT-03 | 종횡비 자동 보정 | `geometry.py`, 가로/세로/강한 원근 테스트 | 완료 |
| OPT-04 | PDF 내보내기 | `pdf_export.py`, `outputs/pdf/scanner_samples.pdf` | 완료 |

## 제약 조건

| ID | 제약 | 확인 위치/방법 | 상태 |
|---|---|---|---|
| BAN-01 | PyTorch/TensorFlow/Keras 금지 | 의존성 파일 및 전체 소스 검색 | 준수 |
| BAN-02 | Tesseract 등 완성형 OCR 금지 | 의존성 파일 및 전체 소스 검색 | 준수 |
| BAN-03 | 좌표 정렬에 SciPy/Shapely 등 금지 | `geometry.py` 코드 리뷰 | 준수 |
| ALLOW-01 | OpenCV 기본 영상처리 함수 허용 | 구현 및 코드 리뷰 | 준수 |

