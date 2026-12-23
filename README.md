# OpenCV 문서 스캐너

스마트폰으로 비스듬하게 촬영한 문서를 검출하고, 투시 변환과 적응형 이진화를 거쳐 반듯한 스캔 이미지로 저장하는 프로젝트다. 현재는 **Phase 09(최종 통합 QA 및 제출 준비)**까지 완료된 상태다.

## 현재 상태

- 프로젝트 패키지와 모듈 책임 정의 완료
- 기본 파라미터 및 파이프라인 입출력 계약 정의 완료
- 요구사항 추적표 작성 완료
- 표준 데이터셋 위치 확정: `cv19_test_images/` (PNG 20장 확인)
- 20장 촬영 조건 메타데이터 및 무결성 검증 도구 완료
- 쉬운 사례 5장, 어려운 사례 15장 및 평가 그룹별 5장 구성 완료
- 이미지별 밝기 통계, 256-bin 히스토그램, 그룹 비교 EDA 완료
- 그레이스케일, 가우시안 블러, Canny 엣지 파이프라인 완료
- 사각 문서 검출, 직접 구현한 좌표 정렬, 투시 변환, 적응형 이진화 완료
- 단계별 창, 실시간 트랙바, 최종 결과 저장 GUI 완료
- 20장 사람 검수, 조건별 성공률, 실패·파라미터 전이 분석 완료
- EDA·평가 근거를 통합한 최종 분석 보고서 완료
- NumPy Gaussian 컨볼루션 비교, 종횡비 테스트 강화, PDF 내보내기, 웹캠 모드 완료
- 설치·데이터·EDA·단일 스캔·GUI·20장 평가·보고서 교차 검증 완료

세부 진행 상태는 [요구사항 추적표](reports/requirements_traceability.md)를 참고한다.
프로젝트의 영상처리 원리를 처음부터 공부하려면 [핵심 개념 가이드](reports/concepts_guide.md)를 참고한다.
코드 파일의 역할·호출 관계와 모든 Python 줄의 해설은 [코드 완전 학습 가이드](reports/code_study_guide.md)에 정리했다.
발표와 평가용으로는 브라우저에서 [미션 시각자료](mission-presentation.html)를 열어 전체 처리 과정과 결과를 확인할 수 있다.

## 환경

- Python 3.8 이상
- 필수: OpenCV 4.5 이상, NumPy 1.20 이상
- EDA 선택 의존성: Matplotlib 3.3 이상, Seaborn

딥러닝 프레임워크와 완성형 OCR 라이브러리는 사용하지 않는다.

## 설치

PowerShell 기준:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

EDA 의존성까지 설치하려면 다음을 사용한다.

```powershell
python -m pip install -e ".[eda]"
```

PDF 내보내기 선택 의존성은 다음처럼 설치한다.

```powershell
python -m pip install -e ".[pdf]"
```

의존성 파일을 직접 사용하는 방법도 지원한다.

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-eda.txt
```

## 데이터셋

이 프로젝트는 루트의 `cv19_test_images/`에 있는 표준 테스트 이미지 20장을 사용한다. 파일을 `data/raw/`로 복사하지 않으며, 중복 데이터 생성을 피하기 위해 기본 데이터 경로를 `cv19_test_images`로 유지한다.

촬영 조건과 평가 그룹 메타데이터는 Phase 01에서 `data/metadata/`에 작성한다. 원본 이미지는 수정하지 않는다.

## 현재 실행 가능한 명령

설치 전에도 소스 경로를 지정하면 패키지 smoke check를 실행할 수 있다.

```powershell
$env:PYTHONPATH = "src"
python -m document_scanner --check-setup
python -m document_scanner --validate-dataset
python -m document_scanner --run-eda
python -m unittest discover -s tests -v
```

`--check-setup`은 Python 버전, 핵심 의존성, 데이터셋 파일 수를 표시한다. 필수 의존성이 없거나 데이터가 20장이 아니면 실패 코드로 종료한다. `--validate-dataset`은 메타데이터와 실제 이미지의 경로, 개수, 크기, 중복 및 그룹 구성을 검사한다.

## 전처리 및 엣지 디버그 실행

가상환경을 활성화한 뒤 이미지 경로와 파라미터를 지정한다.

```powershell
.venv\Scripts\Activate.ps1
python -m document_scanner `
  --preprocess-image "cv19_test_images\깔끔한 서비스 이용 신청서-1.png" `
  --blur-kernel 5 `
  --canny-low 50 `
  --canny-high 150
```

기본 출력은 `outputs/preprocessing/<입력 파일명>/`에 다음 순서로 저장된다.

- `01_original.png`
- `02_grayscale.png`
- `03_blurred.png`
- `04_edges.png`

GUI가 필요하지 않으며 `--preprocess-output`으로 출력 기준 디렉터리를 변경할 수 있다. 블러 커널은 양의 홀수여야 하고 Canny 값은 `0 <= low < high <= 255`를 만족해야 한다. 상세 설명은 [전처리 설계 노트](reports/preprocessing_notes.md)에 있다.

## 단일 이미지 스캔 실행

```powershell
.venv\Scripts\Activate.ps1
python -m document_scanner `
  --scan-image "cv19_test_images\코디세이 랩 홍길동 명함-3.png"
```

기본 결과는 `outputs/scans/<입력 파일명>/`에 저장된다.

- `01_original.png`부터 `04_edges.png`: 전처리 단계
- `05_contour_overlay.png`: 검출된 사각형을 빨간색으로 표시
- `06_warped.png`: 종횡비를 반영한 투시 변환 결과
- `07_final.png`: 적응형 이진화 최종 스캔본
- `result.json`: 상태, 메시지, 정렬된 네 꼭짓점, 생성 파일 목록

문서를 찾지 못하면 비정상 종료하지 않고 `document_not_found` 상태와 가능한 중간 단계까지만 저장한다. `--min-area-ratio`, `--epsilon-ratio`, `--adaptive-block-size`, `--adaptive-c`로 핵심 파라미터를 바꿀 수 있다. 상세 구현과 현재 한계는 [Phase 04 설계 노트](reports/phase04_detection_and_geometry.md)에 있다.

Headless 명령은 같은 입력과 같은 출력 디렉터리로 다시 실행하면 해당 입력의 파생 단계 파일을 갱신한다. 원본 데이터는 수정하지 않는다. 이전 결과를 보존하려면 `--scan-output`에 새 디렉터리를 지정한다. GUI와 웹캠의 `s` 저장은 시각과 순번을 붙여 기존 파일을 덮어쓰지 않는다.

## 대화형 스캐너 GUI

Windows PowerShell에서 다음과 같이 실행한다.

```powershell
.venv\Scripts\Activate.ps1
python -m document_scanner `
  --gui-image "cv19_test_images\깔끔한 서비스 이용 신청서-1.png"
```

표시 창:

- `Original`: 원본
- `Preprocessed`: 그레이스케일 후 Gaussian blur
- `Edges`: Canny 엣지
- `Contours`: 검출 사각형 오버레이
- `Result`: 투시 변환 후 적응형 이진화 결과 또는 미검출 상태
- `Controls`: Blur Kernel, Canny Low, Canny High 트랙바와 현재 상태

조작법:

- 트랙바 변경: 전체 파이프라인을 즉시 다시 계산
- `s`: 현재 성공 결과를 원본 처리 해상도로 `outputs/saved_scans/`에 저장
- `q` 또는 `Esc`: 모든 창을 닫고 정상 종료

화면 표시용 이미지만 최대 960×720 범위로 비율 유지 축소하며 처리·저장 해상도는 바꾸지 않는다. 저장 파일은 시각과 순번을 포함해 기존 결과를 덮어쓰지 않는다. GUI를 사용할 수 없는 환경에서는 기존 `--scan-image` 또는 `--preprocess-image` 명령을 사용한다.

## 20장 정량 평가

```powershell
.venv\Scripts\Activate.ps1
python -m document_scanner --evaluate-dataset
```

사람 판정은 `data/metadata/evaluation_labels.json`에 별도로 저장된다. 자동 사각형 생성 여부와 사람이 확인한 `success`, `partial`, `failure`는 서로 다른 필드이며, 엄격한 성공률에서 `partial`은 실패로 계산한다.

| 조건 | 테스트 | 성공 | 부분 성공 | 실패 | 엄격 성공률 |
|---|---:|---:|---:|---:|---:|
| 전체 | 20 | 7 | 1 | 12 | 35% |
| simple | 5 | 4 | 0 | 1 | 80% |
| shadow | 5 | 0 | 1 | 4 | 0% |
| steep_angle | 5 | 1 | 0 | 4 | 20% |
| complex_background | 5 | 2 | 0 | 3 | 40% |

결과는 `outputs/evaluation/`의 CSV/JSON, 이미지별 처리 단계, 리뷰 시트로 생성된다. 상세 해석은 [정량 평가 보고서](reports/evaluation_report.md)에 있고, 전체 프로젝트 결론은 [최종 분석 보고서](reports/final_analysis_report.md)에 정리했다.

```powershell
python -m document_scanner --run-parameter-experiments
```

세 실패 사례의 기본값/조정값 비교 이미지와 다섯 이미지 간 파라미터 전이 결과가 `outputs/parameter_experiments/`에 생성된다.

## EDA 실행과 결과

```powershell
$env:PYTHONPATH = "src"
python -m document_scanner --run-eda
```

기본 결과 위치는 `outputs/eda/`다.

- `image_statistics.csv`: 20장 각각의 shape, dtype, 밝기 통계, 분위수, 어두운/밝은 픽셀 비율
- `group_statistics.csv`: 쉬움/어려움 및 네 평가 그룹별 평균 통계
- `histograms.json`: 이미지별 256-bin 원시 히스토그램
- `histograms/*.png`: 이미지별 정규화 히스토그램
- `difficulty_histograms.png`: 쉬운/어려운 사례를 동일 축에서 비교
- `evaluation_group_histograms.png`: 네 평가 그룹을 동일 축에서 비교
- `brightness_by_group.png`: 평가 그룹별 평균 밝기 분포
- `summary.json`: 전체 분석 결과를 담은 JSON

그레이스케일 변환은 OpenCV의 BGR→Gray 변환을 사용하며, 대략 `0.114B + 0.587G + 0.299R`의 명도 가중치를 적용한다. 어두운 픽셀은 밝기 64 미만, 밝은 픽셀은 192 초과로 정의했다. 상세 해석은 [EDA 관찰 보고서](reports/eda_observations.md)에 있다.

패키지를 설치한 뒤에는 다음처럼 실행할 수 있다.

```powershell
document-scanner --check-setup
```

## Phase 08 선택 기능

NumPy Gaussian 컨볼루션 벤치마크:

```powershell
.venv\Scripts\python.exe -m document_scanner `
  --benchmark-convolution "cv19_test_images\깔끔한 서비스 이용 신청서-1.png"
```

처리 이미지 PDF 내보내기:

```powershell
.venv\Scripts\python.exe -m document_scanner `
  --export-pdf outputs\pdf\scans.pdf `
  --pdf-images outputs\evaluation\items\cv19_005\07_final.png
```

웹캠 모드:

```powershell
.venv\Scripts\python.exe -m document_scanner --webcam --camera-index 0
```

웹캠에서 `s`는 검출 결과 저장, `q` 또는 `Esc`는 종료다. 실제 카메라 하드웨어 동작은 장치가 있는 환경에서 확인해야 한다. 구현과 실측 결과는 [Phase 08 보고서](reports/optional_features.md)에 있다.

## 최종 상태와 수동 확인 항목

필수 기능, 선택 기능, Phase 09 자동 QA가 완료됐다. 실제 Windows HighGUI 창 생성은 한 프레임 smoke check로 확인했다. 제출 전 사람이 직접 확인할 항목은 트랙바 조작감과 창 배치, 실제 카메라 장치·권한·프레임 속도, 외부 배포 이미지의 개인정보 마스킹 여부다. 전체 결과는 [최종 QA 보고서](reports/final_qa_report.md)에 있다.

구현 순서는 [phase 로드맵](phases/README.md)을 따른다.

## 프로젝트 구조

```text
.
├─ cv19_test_images/          # 사용할 표준 이미지 20장
├─ data/
│  ├─ raw/                    # 추가 원본 데이터 안내/예비 위치
│  └─ metadata/               # Phase 01 메타데이터
├─ outputs/                   # 실행 결과(중간 이미지, 스캔본, 평가 결과)
│  ├─ benchmarks/             # NumPy/OpenCV 컨볼루션 실측 JSON
│  ├─ evaluation/             # 20장 평가 CSV/JSON과 리뷰 시트
│  ├─ parameter_experiments/  # 실패 조정과 파라미터 전이 결과
│  └─ pdf/                    # 처리 이미지 PDF 예제
├─ reports/                   # 단계별 분석, 최종 보고서, QA 보고서
├─ src/document_scanner/      # 스캐너·GUI·PDF·웹캠 패키지
├─ tests/                     # 자동 테스트
└─ phases/                    # 단계별 Codex 작업 지시서
```

