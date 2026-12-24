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
# 평가 - 이열형
```
확인 결과, 딥러닝 프레임워크와 완성형 OCR 사용 흔적은 없습니다. 다만 좌표 정렬 금지사항은 엄격하게 해석하면 완전히 준수하지 않습니다.

딥러닝 프레임워크: 소스·스크립트와 의존성 설정에서 PyTorch, TensorFlow, Keras 등의 사용을 찾지 못했습니다. 필수 의존성은 NumPy와 OpenCV입니다. (requirements.txt:1-2, pyproject.toml:11-27)
완성형 OCR: Tesseract나 다른 OCR 라이브러리의 import·호출 흔적을 찾지 못했습니다.
좌표 정렬: order_points()가 중심점·각도 계산, 시작점 결정, 유효성 검사를 직접 수행합니다. 하지만 각도순 정렬 단계에서 np.argsort()를 사용합니다. 따라서 정렬 알고리즘 자체를 라이브러리 없이 직접 구현해야 한다는 뜻이라면 이 항목은 미준수입니다. (geometry.py:26-55) OpenCV는 정렬된 좌표를 이용해 원근 변환과 이미지 워핑을 수행하며, 이는 좌표 정렬과는 별개의 단계입니다. (geometry.py:80-89)
요약: 딥러닝·OCR 금지는 준수하는 것으로 보이고, 좌표 정렬은 자체 로직을 사용하지만 정렬에 NumPy를 호출하므로 요구사항의 엄격한 기준에 맞추려면 해당 부분을 직접 정렬하도록 바꿔야 합니다.
```

```
순환 복잡도
48
권장 10 이하
코드 중복률
11.5%
권장 5% 이하
코드 품질 점수
68
권장 80 이상
코드 스멜
15건
권장 5건 이하
```

```
평가 문항
항목 1
이미지 경로 입력 또는 웹캠 실행 시 애플리케이션이 정상적으로 시작되는가?
원본 → 전처리 → 엣지 검출 → 윤곽선 → 변환 결과가 단계별 윈도우에 표시되는가?
블러 강도와 Canny 임계값을 트랙바로 조절할 때 결과가 실시간으로 반영되는가?
비스듬한 문서가 반듯한 직사각형으로 변환되어 출력되는가?
최종 스캔 결과가 이미지 파일(jpg/png)로 저장되는가?
20장 이미지에 대한 조건별 성공률이 보고서에 표로 정리되어 있는가?
에러 상황(존재하지 않는 파일 경로, 문서가 아닌 이미지 등)에서 적절히 처리되는가?
PASS
FAIL

AI 근거 찾기
근거 찾는 중
AI가 제출물에서 근거를 찾고 있어요.

항목 2
전처리, 엣지 검출, 윤곽선 추출, 좌표 변환 등 각 단계를 왜 함수/모듈로 분리했는지 설명할 수 있는가?
4개 꼭짓점 정렬(좌상-우상-우하-좌하) 로직을 라이브러리 없이 어떤 기하학적 원리로 직접 구현했는지 설명할 수 있는가?
블러 강도, 임계값 등 파라미터를 상수나 설정으로 분리한 이유를 설명할 수 있는가?
코드의 책임 분리가 적절하며, 새로운 조건(새 이미지 유형 등)을 추가할 때 확장성을 고려한 설계인가?
PASS
FAIL

AI 근거 찾기
근거 찾는 중
항목 3
이미지가 (H, W, C) 형태의 배열이라는 것이 이번 미션에서 어떻게 활용되었는지 설명할 수 있는가?
Canny 엣지 검출에서 low/high 임계값이 각각 어떤 역할을 하며, 왜 두 개의 값이 필요한지 설명할 수 있는가?
getPerspectiveTransform과 warpPerspective가 각각 어떤 역할을 하며, 투시 변환이 어떻게 동작하는지 설명할 수 있는가?
동일한 파라미터가 어떤 이미지에서는 성공하고 어떤 이미지에서는 실패한 이유를 구체적 사례와 함께 설명할 수 있는가?
PASS
FAIL

AI 근거 찾기
근거 찾는 중
항목 4
이번 미션을 통해 '규칙 기반 접근의 한계'를 어떻게 체감했는지 본인의 경험을 근거로 답할 수 있는가?
파라미터를 아무리 조정해도 실패한 이미지가 있었는지, 왜 실패했는지 설명할 수 있는가?
PASS
FAIL

AI 근거 찾기
근거 찾는 중
항목 5
보너스 문제 해결에 따른 크레딧 부여

부여
```
```
평가 항목	제안 판정	핵심 근거
1. 애플리케이션 기능·평가 결과	부분 충족	단계별 표시, 트랙바 재계산, PNG 저장, 조건별 20장 보고서는 구현·문서화됨. 실제 웹캠 실행은 확인되지 않았고, 이 환경의 마지막 실행 기록은 종료 코드 127입니다.
2. 설계·코드 설명	PASS 권장, 단 좌표 정렬 기준 확인 필요	모듈 분리와 기하학 원리는 코드·학습 가이드에서 설명합니다. 다만 np.argsort()를 사용하므로 “라이브러리 없이”를 문자 그대로 적용하면 걸릴 수 있습니다.
3. 영상처리 개념·실패 사례	PASS 권장	배열 구조, Canny, 투시 변환 설명과 조건별 성공·실패 사례가 보고서에 있습니다.
4. 규칙 기반 한계에 대한 본인 경험	증거부족	파라미터 조정 사례는 있으나, 본인의 체감을 명시한 1인칭 회고는 확인되지 않습니다.
5. 보너스 크레딧	부여 가능성 있음	NumPy 컨볼루션, PDF 내보내기, 웹캠, 종횡비 테스트 등 선택 기능이 구현·보고되어 있습니다. 정확한 크레딧은 별도 채점 기준이 필요합니다.
항목 1 상세
PASS 근거: GUI에서 원본·전처리·엣지·윤곽선·결과 창을 띄우며, 트랙바 값이 달라지면 파이프라인을 다시 계산합니다. 관련 구현과 모의 이벤트 테스트가 있습니다. (gui.py:176-204, gui.py:218-266, test_gui.py:64-105)
단계 표시의 주의점: 결과 창은 원근 변환 직후 영상이 아니라, 변환 후 이진화까지 마친 최종 결과를 표시합니다. 각 단계를 모두 독립 창으로 보여야 한다는 뜻이라면 변환 결과 창이 부족할 수 있습니다. (pipeline.py:58-66, gui.py:207-216)
저장 및 평가표: 스캔 결과는 PNG로 저장되며, 20장 전체와 조건별 성공률 표가 보고서에 있습니다. 문항의 “jpg/png”가 둘 중 하나를 뜻하면 충족으로 볼 수 있지만, JPG와 PNG를 모두 지원하라는 뜻이면 현재 GUI 저장은 PNG만 지원합니다. (gui.py:168-184, evaluation_report.md:15-23)
정확도 한계: 전체 성공률은 35%이고, 그림자 조건은 0%, 강한 기울기 조건은 20%입니다. 기능이 구현됐다는 것과 다양한 입력에서 높은 성공률을 낸다는 것은 구분해야 합니다. (evaluation_report.md:15-23)
실행 증거: 이미지 경로 처리와 웹캠 코드는 있으나, 이번 기록에서 실제 장치 실행 성공까지 입증되지는 않습니다. 저장소에는 모의 카메라 테스트가 있고 실제 카메라 동작은 별도 확인이 필요하다고 기재돼 있습니다. (webcam.py:40-60, optional_features.md:66-76)
항목 2의 좌표 정렬 주의점
각도순 정렬과 시작점 선택 원리는 프로젝트 코드에서 직접 구성했습니다. 그러나 각도 순서 배열을 만드는 데 np.argsort()를 사용합니다. 따라서 “기하 라이브러리에 정렬을 맡기지 않았다”는 의미라면 충족, “정렬 연산도 라이브러리 없이 직접 구현했다”는 엄격한 의미라면 미충족 소지가 있습니다. (geometry.py:26-55, test_detection_geometry.py:29-47)

항목 4 보완 권장
보고서에는 낮은 Canny 임계값이 회전된 영수증은 복구했지만 다른 이미지에서는 프레임 오검출이나 미검출을 유발한 사례가 정리돼 있습니다. 이 사례를 바탕으로 직접 어떤 값을 바꿔 봤고, 결과를 보고 규칙 기반 방식의 어떤 한계를 체감했는지 본인 관점으로 설명하면 평가 근거가 더 명확해집니다. (evaluation_report.md:46-68, final_analysis_report.md:238-256)

참고로 기록된 마지막 실행은 PowerShell 형식의 명령을 macOS zsh에서 실행한 흔적이며 종료 코드가 127입니다. 이는 애플리케이션 기능 실패를 입증하지는 않지만, 성공적인 실행 증거로도 볼 수 없습니다. macOS 셸에 맞는 명령으로 이미지 스캔과 GUI를 한 번 실행해 결과를 확인하는 것이 좋습니다.
```

