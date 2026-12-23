# 문서 스캐너 코드 완전 학습 가이드

> 목표: 이 문서 하나만 따라가도 프로젝트의 실행 흐름, 파일별 책임, 모듈 사이의 데이터 전달, 모든 Python 소스 줄의 의미를 추적할 수 있게 한다.

## 1. 가장 효율적인 공부 순서

처음부터 `cli.py` 457줄을 읽으면 분기와 옵션이 많아 핵심 알고리즘을 놓치기 쉽다. 아래 순서처럼 **작은 계약 → 영상처리 부품 → 조립 → 사용자 인터페이스 → 분석** 순으로 공부한다.

1. **개념 먼저** — `reports/concepts_guide.md`에서 픽셀, Canny, contour, homography를 훑는다.
2. **공통 계약** — `config.py`와 `models.py`로 어떤 값이 모듈 사이를 이동하는지 본다.
3. **입력 경계** — `image_io.py`, `dataset.py`로 잘못된 데이터가 안쪽으로 들어오지 못하게 하는 방법을 본다.
4. **작은 영상처리 함수** — `preprocessing.py`를 직접 REPL에서 호출해 Gray→Blur→Canny 결과를 확인한다.
5. **문서 검출과 기하** — `detection.py`, `geometry.py`, `postprocessing.py`를 순서대로 읽는다.
6. **전체 조립** — `pipeline.py`에서 앞 모듈들이 하나의 `ScanResult`로 연결되는 과정을 추적한다.
7. **사용자 진입점** — `cli.py`의 `main`에서 `--scan-image` 분기 하나만 먼저 따라간 뒤 다른 분기를 확장한다.
8. **데이터 분석** — `eda.py`와 `evaluation.py`로 연구 결과가 어떻게 CSV·JSON·그림으로 바뀌는지 본다.
9. **상태가 있는 UI** — `gui.py`, `webcam.py`에서 반복 이벤트 루프와 자원 정리를 공부한다.
10. **선택 기능** — `convolution.py`, `pdf_export.py`로 성능 비교와 문서 출력을 본다.
11. **마지막에 테스트** — 각 테스트를 대상 모듈 옆에 놓고 '어떤 계약이 깨지지 않게 보호하는가'를 확인한다.

### 추천 실습 방식

- 한 파일을 읽기 전에 아래의 역할·의존성 표를 먼저 본다.
- 함수 하나를 읽은 뒤 입력 타입, 정상 반환, 실패 반환을 말로 설명한다.
- `pipeline.py`에 중단점을 둔다고 생각하고 `preprocessed → candidate → ordered → warped → final` 값이 어떻게 변하는지 추적한다.
- 마지막에는 `python -m document_scanner --scan-image ...` 한 명령이 어느 함수들을 통과하는지 종이에 그린다.

## 2. 프로젝트의 큰 구조

```text
사용자 명령
  └─ __main__.py → cli.py
                    ├─ dataset.py → metadata 검증
                    ├─ eda.py → 통계·그래프
                    ├─ pipeline.py → 한 이미지 스캔
                    │    ├─ image_io.py
                    │    ├─ preprocessing.py
                    │    ├─ detection.py
                    │    ├─ geometry.py
                    │    └─ postprocessing.py
                    ├─ gui.py → pipeline.scan_image 반복 호출
                    ├─ webcam.py → pipeline.scan_image 프레임별 호출
                    ├─ evaluation.py → pipeline.scan_path 20회 호출
                    ├─ convolution.py → NumPy/OpenCV 비교
                    └─ pdf_export.py → 처리 이미지 PDF 출력

모든 경로가 config.py의 ScannerConfig와 models.py의 ScanResult 계약을 공유
```

## 3. 대표 실행 흐름

### 단일 이미지 headless 스캔

```text
__main__ → cli.main → ScannerConfig 생성
→ pipeline.scan_path → image_io.load_image
→ pipeline.scan_image
   → preprocessing.preprocess_image
   → detection.find_document_candidate
   → geometry.order_points / warp_document
   → postprocessing.adaptive_threshold
→ pipeline.save_scan_result → PNG 7단계 + result.json
```

### GUI 스캔

```text
cli.main → gui.run_interactive_scanner
→ 트랙바 읽기 → config_from_trackbar
→ 값 변경 시 pipeline.scan_image 재호출
→ _show_stages → 키 s면 save_unique_result → finally 창 정리
```

### 20장 평가

```text
cli.main → evaluation.run_batch_evaluation
→ dataset.validate_metadata → 사람 라벨 로드
→ 각 이미지에 pipeline.scan_path
→ 단계 저장 + 리뷰 시트 → summarize_labels
→ evaluation_results.csv/json + condition_summary.csv
```

## 4. 파일별 책임과 상호작용 요약

| 파일 | 주 책임 | 직접 연결되는 핵심 모듈 | 먼저 볼 핵심 이름 |
|---|---|---|---|
| `src/document_scanner/__init__.py` | 패키지의 공개 입구: ScannerConfig와 결과 모델을 짧은 경로로 외부에 공개 | config, models | 진입 코드 |
| `src/document_scanner/__main__.py` | `python -m document_scanner` 진입점: CLI의 main을 호출하고 종료 코드를 운영체제에 전달 | cli | 진입 코드 |
| `src/document_scanner/config.py` | 중앙 파라미터 계약: 모든 실행 방식이 같은 기본값과 검증 규칙을 공유 | preprocessing, pipeline, GUI, 평가, 웹캠 | `ScannerConfig` |
| `src/document_scanner/models.py` | 모듈 간 데이터 계약: 상태, 단계별 이미지, 최종 결과를 dataclass로 전달 | pipeline, GUI, 평가 | `ScanStatus`, `PipelineStages`, `ScanResult` |
| `src/document_scanner/image_io.py` | 이미지 입출력 경계: 한글 경로를 안전하게 읽고 쓰며 배열 형식을 검증 | 전처리, 파이프라인, EDA, GUI, 평가, PDF | `validate_image`, `load_image`, `save_image` |
| `src/document_scanner/dataset.py` | 데이터셋 계약과 무결성: 메타데이터 스키마, 20장 구성, 경로, PNG 크기, 해시 중복 검증 | CLI, EDA, 평가 | `ValidationReport`, `_ordered_counts`, `load_metadata`, `_resolve_project_path`, `_png_dimensions` |
| `src/document_scanner/preprocessing.py` | 전처리와 엣지: Gray → Gaussian blur → Canny를 순서대로 실행 | pipeline, CLI, convolution | `PreprocessingResult`, `to_grayscale`, `gaussian_blur`, `canny_edges`, `preprocess_image` |
| `src/document_scanner/detection.py` | 문서 사각형 후보 검출: Closing, contour, 면적 필터, 다각형 근사, 볼록성 검사 | pipeline | `DocumentCandidate`, `find_document_candidate`, `draw_document_overlay` |
| `src/document_scanner/geometry.py` | 네 점 기하와 투시 변환: 점 순서 정렬, 출력 크기 계산, homography warp | pipeline | `_polygon_area`, `_is_strictly_convex`, `order_points`, `compute_output_size`, `warp_document` |
| `src/document_scanner/postprocessing.py` | 최종 스캔 강화: 지역 Gaussian 임계값으로 흑백 스캔본 생성 | pipeline | `adaptive_threshold` |
| `src/document_scanner/pipeline.py` | 핵심 오케스트레이터: 입출력·전처리·검출·기하·후처리를 하나의 ScanResult로 조립 | CLI, GUI, 평가, 웹캠 | `scan_image`, `scan_path`, `save_scan_result` |
| `src/document_scanner/cli.py` | 명령행 라우터: 사용자 옵션을 파싱하고 요청한 기능 모듈로 실행을 분기 | 패키지 실행의 최상위 진입점 | `build_parser`, `check_setup`, `main` |
| `src/document_scanner/eda.py` | 탐색적 데이터 분석: 밝기 통계와 히스토그램을 계산하고 CSV/JSON/그래프 생성 | CLI | `to_grayscale`, `compute_statistics`, `analyze_record`, `aggregate_statistics`, `average_histograms` |
| `src/document_scanner/evaluation.py` | 20장 평가와 조정 실험: 사람 라벨 병합, 성공률 집계, 리뷰 시트와 전이 행렬 생성 | CLI, pipeline, dataset | `load_human_labels`, `_to_bgr`, `_panel`, `make_review_sheet`, `_relative` |
| `src/document_scanner/gui.py` | 정지 이미지 대화형 UI: 트랙바 재계산, 단계별 창, 충돌 없는 저장, 자원 정리 | CLI, pipeline | `GuiUnavailableError`, `InteractiveRunSummary`, `normalize_trackbar_values`, `config_from_trackbar`, `fit_for_display` |
| `src/document_scanner/webcam.py` | 실시간 카메라 UI: 프레임별 scan_image 호출, 미리보기, 캡처, 카메라 해제 | CLI, GUI 유틸리티, pipeline | `WebcamUnavailableError`, `WebcamRunSummary`, `run_webcam_scanner` |
| `src/document_scanner/convolution.py` | 교육용 NumPy Gaussian: 커널 생성, 이중 루프, 벡터화, OpenCV 성능 비교 | CLI, preprocessing | `default_gaussian_sigma`, `_validate_kernel_size`, `gaussian_kernel`, `_validate_gray`, `_to_uint8` |
| `src/document_scanner/pdf_export.py` | 처리 이미지 PDF 출력: A4 방향·여백·비율 보존, 다중 페이지 저장과 구조 재검증 | CLI, image_io | `_load_pillow`, `_as_rgb`, `_page_dimensions`, `inspect_generated_pdf`, `export_images_to_pdf` |

## 5. 모듈 사이에서 이동하는 핵심 데이터

### `ScannerConfig`

모든 실행 방식이 같은 기본 파라미터를 사용하게 하는 불변 dataclass다. CLI·GUI·평가·웹캠이 각자 별도 규칙을 만들지 않게 한다.

### `PreprocessingResult`

원본, grayscale, blurred, edges를 한 묶음으로 보존한다. 디버깅 이미지 저장과 다음 단계 입력에 사용한다.

### `DocumentCandidate`

선택된 원본 contour, 네 corner, 면적, 면적 비율, 둘레를 보관한다. 검출 결과와 선택 근거를 함께 전달한다.

### `PipelineStages`와 `ScanResult`

`PipelineStages`는 처리된 이미지들을, `ScanResult`는 상태·단계·꼭짓점·메시지를 담는다. 실패해도 가능한 중간 단계가 남으므로 GUI와 평가가 같은 결과 형식을 사용할 수 있다.

## 6. 모든 애플리케이션 코드 줄별 해설

> 아래 표는 원본 파일의 모든 물리적 줄을 포함한다. 여러 줄 함수 호출은 각 줄이 단독 문장이 아니라 앞뒤 줄과 합쳐진다는 점을 기억한다. 줄 번호는 현재 프로젝트 파일 기준이다.

### 1/18. `src/document_scanner/__init__.py`

- **역할:** 패키지의 공개 입구
- **왜 존재하는가:** ScannerConfig와 결과 모델을 짧은 경로로 외부에 공개
- **상호작용:** config, models
- **가져오는 모듈:** `.config`, `.models`
- **주요 정의:** 최상위 실행문만 있음
- **원본 줄 수:** 8

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Rule-based&nbsp;document&nbsp;scanner&nbsp;package.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;.models&nbsp;import&nbsp;PipelineStages,&nbsp;ScanResult,&nbsp;ScanStatus</code></td><td>`.models` 모듈에서 `PipelineStages, ScanResult, ScanStatus` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>__all__&nbsp;=&nbsp;[&quot;PipelineStages&quot;,&nbsp;&quot;ScanResult&quot;,&nbsp;&quot;ScanStatus&quot;,&nbsp;&quot;ScannerConfig&quot;]</code></td><td>오른쪽 표현을 계산해 `__all__` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>__version__&nbsp;=&nbsp;&quot;0.1.0&quot;</code></td><td>오른쪽 표현을 계산해 `__version__` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 2/18. `src/document_scanner/__main__.py`

- **역할:** `python -m document_scanner` 진입점
- **왜 존재하는가:** CLI의 main을 호출하고 종료 코드를 운영체제에 전달
- **상호작용:** cli
- **가져오는 모듈:** `.cli`
- **주요 정의:** 최상위 실행문만 있음
- **원본 줄 수:** 8

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Run&nbsp;the&nbsp;package&nbsp;as&nbsp;``python&nbsp;-m&nbsp;document_scanner``.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;.cli&nbsp;import&nbsp;main</code></td><td>`.cli` 모듈에서 `main` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;SystemExit(main())</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 3/18. `src/document_scanner/config.py`

- **역할:** 중앙 파라미터 계약
- **왜 존재하는가:** 모든 실행 방식이 같은 기본값과 검증 규칙을 공유
- **상호작용:** preprocessing, pipeline, GUI, 평가, 웹캠
- **가져오는 모듈:** `dataclasses`
- **주요 정의:** `ScannerConfig`
- **원본 줄 수:** 48

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Central&nbsp;configuration&nbsp;shared&nbsp;by&nbsp;scanner&nbsp;pipeline&nbsp;stages.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;dataclasses&nbsp;import&nbsp;dataclass</code></td><td>`dataclasses` 모듈에서 `dataclass` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>@dataclass(frozen=True)</code></td><td>아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>class&nbsp;ScannerConfig:</code></td><td>`ScannerConfig` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Default&nbsp;scanner&nbsp;parameters.</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;Values&nbsp;are&nbsp;validated&nbsp;here&nbsp;so&nbsp;GUI,&nbsp;CLI,&nbsp;and&nbsp;batch&nbsp;evaluation&nbsp;use&nbsp;the&nbsp;same</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;rules.&nbsp;Algorithm&nbsp;stages&nbsp;will&nbsp;consume&nbsp;this&nbsp;object&nbsp;in&nbsp;later&nbsp;phases.</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;blur_kernel:&nbsp;int&nbsp;=&nbsp;5</code></td><td>오른쪽 표현을 계산해 `blur_kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;canny_low:&nbsp;int&nbsp;=&nbsp;50</code></td><td>오른쪽 표현을 계산해 `canny_low` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;canny_high:&nbsp;int&nbsp;=&nbsp;150</code></td><td>오른쪽 표현을 계산해 `canny_high` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;min_contour_area_ratio:&nbsp;float&nbsp;=&nbsp;0.10</code></td><td>오른쪽 표현을 계산해 `min_contour_area_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;polygon_epsilon_ratio:&nbsp;float&nbsp;=&nbsp;0.03</code></td><td>오른쪽 표현을 계산해 `polygon_epsilon_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;adaptive_block_size:&nbsp;int&nbsp;=&nbsp;21</code></td><td>오른쪽 표현을 계산해 `adaptive_block_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;adaptive_c:&nbsp;float&nbsp;=&nbsp;10.0</code></td><td>오른쪽 표현을 계산해 `adaptive_c` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;validate(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`validate`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Raise&nbsp;``ValueError``&nbsp;when&nbsp;a&nbsp;parameter&nbsp;violates&nbsp;its&nbsp;contract.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;(</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;not&nbsp;isinstance(self.blur_kernel,&nbsp;int)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;or&nbsp;isinstance(self.blur_kernel,&nbsp;bool)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;or&nbsp;self.blur_kernel&nbsp;&lt;=&nbsp;0</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;or&nbsp;self.blur_kernel&nbsp;%&nbsp;2&nbsp;==&nbsp;0</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;):</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;blur_kernel&nbsp;must&nbsp;be&nbsp;a&nbsp;positive&nbsp;odd&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;any(</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;not&nbsp;isinstance(value,&nbsp;int)&nbsp;or&nbsp;isinstance(value,&nbsp;bool)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;value&nbsp;in&nbsp;(self.canny_low,&nbsp;self.canny_high)</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)&nbsp;or&nbsp;not&nbsp;0&nbsp;&lt;=&nbsp;self.canny_low&nbsp;&lt;&nbsp;self.canny_high&nbsp;&lt;=&nbsp;255:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;Canny&nbsp;thresholds&nbsp;must&nbsp;satisfy&nbsp;0&nbsp;&lt;=&nbsp;low&nbsp;&lt;&nbsp;high&nbsp;&lt;=&nbsp;255&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;0.0&nbsp;&lt;&nbsp;self.min_contour_area_ratio&nbsp;&lt;=&nbsp;1.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;min_contour_area_ratio&nbsp;must&nbsp;be&nbsp;in&nbsp;(0,&nbsp;1]&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;0.0&nbsp;&lt;&nbsp;self.polygon_epsilon_ratio&nbsp;&lt;&nbsp;1.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;polygon_epsilon_ratio&nbsp;must&nbsp;be&nbsp;in&nbsp;(0,&nbsp;1)&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;(</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;not&nbsp;isinstance(self.adaptive_block_size,&nbsp;int)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;or&nbsp;isinstance(self.adaptive_block_size,&nbsp;bool)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;or&nbsp;self.adaptive_block_size&nbsp;&lt;&nbsp;3</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;or&nbsp;self.adaptive_block_size&nbsp;%&nbsp;2&nbsp;==&nbsp;0</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;):</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;adaptive_block_size&nbsp;must&nbsp;be&nbsp;an&nbsp;odd&nbsp;integer&nbsp;&gt;=&nbsp;3&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 4/18. `src/document_scanner/models.py`

- **역할:** 모듈 간 데이터 계약
- **왜 존재하는가:** 상태, 단계별 이미지, 최종 결과를 dataclass로 전달
- **상호작용:** pipeline, GUI, 평가
- **가져오는 모듈:** `dataclasses`, `enum`, `pathlib`, `typing`, `numpy`
- **주요 정의:** `ScanStatus`, `PipelineStages`, `ScanResult`
- **원본 줄 수:** 46

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Data&nbsp;contracts&nbsp;exchanged&nbsp;between&nbsp;scanner&nbsp;modules.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;dataclasses&nbsp;import&nbsp;dataclass</code></td><td>`dataclasses` 모듈에서 `dataclass` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;enum&nbsp;import&nbsp;Enum</code></td><td>`enum` 모듈에서 `Enum` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Optional</code></td><td>`typing` 모듈에서 `Optional` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>class&nbsp;ScanStatus(str,&nbsp;Enum):</code></td><td>`ScanStatus` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Outcome&nbsp;of&nbsp;a&nbsp;scan&nbsp;attempt.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;SUCCESS&nbsp;=&nbsp;&quot;success&quot;</code></td><td>파일 전체에서 공유할 상수 `SUCCESS`의 값을 정의합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;DOCUMENT_NOT_FOUND&nbsp;=&nbsp;&quot;document_not_found&quot;</code></td><td>파일 전체에서 공유할 상수 `DOCUMENT_NOT_FOUND`의 값을 정의합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;INVALID_INPUT&nbsp;=&nbsp;&quot;invalid_input&quot;</code></td><td>파일 전체에서 공유할 상수 `INVALID_INPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;PROCESSING_ERROR&nbsp;=&nbsp;&quot;processing_error&quot;</code></td><td>파일 전체에서 공유할 상수 `PROCESSING_ERROR`의 값을 정의합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>@dataclass</code></td><td>아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>class&nbsp;PipelineStages:</code></td><td>`PipelineStages` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Images&nbsp;produced&nbsp;at&nbsp;each&nbsp;pipeline&nbsp;stage.</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;Each&nbsp;populated&nbsp;stage&nbsp;is&nbsp;a&nbsp;uint8&nbsp;NumPy&nbsp;image.&nbsp;Later&nbsp;stages&nbsp;remain&nbsp;``None``</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;when&nbsp;the&nbsp;document&nbsp;is&nbsp;not&nbsp;found&nbsp;or&nbsp;processing&nbsp;stops&nbsp;early.</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;original:&nbsp;Optional[np.ndarray]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;grayscale:&nbsp;Optional[np.ndarray]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `grayscale` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;blurred:&nbsp;Optional[np.ndarray]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `blurred` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;edges:&nbsp;Optional[np.ndarray]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `edges` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;contour_overlay:&nbsp;Optional[np.ndarray]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `contour_overlay` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;warped:&nbsp;Optional[np.ndarray]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `warped` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;final:&nbsp;Optional[np.ndarray]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `final` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>@dataclass</code></td><td>아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>class&nbsp;ScanResult:</code></td><td>`ScanResult` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Stable&nbsp;result&nbsp;returned&nbsp;by&nbsp;the&nbsp;complete&nbsp;pipeline.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;status:&nbsp;ScanStatus</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;stages:&nbsp;PipelineStages</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;corners:&nbsp;Optional[np.ndarray]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `corners` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_path:&nbsp;Optional[Path]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `output_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;message:&nbsp;str&nbsp;=&nbsp;&quot;&quot;</code></td><td>오른쪽 표현을 계산해 `message` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 5/18. `src/document_scanner/image_io.py`

- **역할:** 이미지 입출력 경계
- **왜 존재하는가:** 한글 경로를 안전하게 읽고 쓰며 배열 형식을 검증
- **상호작용:** 전처리, 파이프라인, EDA, GUI, 평가, PDF
- **가져오는 모듈:** `pathlib`, `cv2`, `numpy`
- **주요 정의:** `validate_image`, `load_image`, `save_image`
- **원본 줄 수:** 66

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Unicode-safe&nbsp;image&nbsp;loading,&nbsp;validation,&nbsp;and&nbsp;saving&nbsp;helpers.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>SUPPORTED_IMAGE_EXTENSIONS&nbsp;=&nbsp;{&quot;.jpg&quot;,&nbsp;&quot;.jpeg&quot;,&nbsp;&quot;.png&quot;}</code></td><td>파일 전체에서 공유할 상수 `SUPPORTED_IMAGE_EXTENSIONS`의 값을 정의합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>def&nbsp;validate_image(image:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;None:</code></td><td>`validate_image`: 이미지 배열이 지원하는 dtype과 shape인지 확인하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Validate&nbsp;the&nbsp;uint8&nbsp;image&nbsp;formats&nbsp;supported&nbsp;by&nbsp;the&nbsp;scanner.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(image,&nbsp;np.ndarray)&nbsp;or&nbsp;image.size&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;image&nbsp;must&nbsp;be&nbsp;a&nbsp;non-empty&nbsp;NumPy&nbsp;array&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.dtype&nbsp;!=&nbsp;np.uint8:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;image&nbsp;dtype&nbsp;must&nbsp;be&nbsp;uint8,&nbsp;found&nbsp;{}&quot;.format(image.dtype))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.ndim&nbsp;==&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.ndim&nbsp;==&nbsp;3&nbsp;and&nbsp;image.shape[2]&nbsp;in&nbsp;(3,&nbsp;4):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;image&nbsp;must&nbsp;be&nbsp;grayscale,&nbsp;BGR,&nbsp;or&nbsp;BGRA;&nbsp;found&nbsp;shape&nbsp;{}&quot;.format(image.shape)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>def&nbsp;load_image(path:&nbsp;Path)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`load_image`: 경로에서 이미지를 안전하게 읽는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Decode&nbsp;an&nbsp;image&nbsp;from&nbsp;a&nbsp;path,&nbsp;including&nbsp;Windows&nbsp;paths&nbsp;with&nbsp;Korean&nbsp;text.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;path&nbsp;=&nbsp;Path(path)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;path.suffix.lower()&nbsp;not&nbsp;in&nbsp;SUPPORTED_IMAGE_EXTENSIONS:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;unsupported&nbsp;image&nbsp;extension:&nbsp;{}&quot;.format(path.suffix&nbsp;or&nbsp;&quot;&lt;none&gt;&quot;))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;path.is_file():</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;image&nbsp;file&nbsp;does&nbsp;not&nbsp;exist:&nbsp;{}&quot;.format(path))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;encoded&nbsp;=&nbsp;np.fromfile(str(path),&nbsp;dtype=np.uint8)</code></td><td>오른쪽 표현을 계산해 `encoded` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;OSError&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;unable&nbsp;to&nbsp;read&nbsp;image&nbsp;{}:&nbsp;{}&quot;.format(path,&nbsp;exc))&nbsp;from&nbsp;exc</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;encoded.size&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;image&nbsp;file&nbsp;is&nbsp;empty:&nbsp;{}&quot;.format(path))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;cv2.imdecode(encoded,&nbsp;cv2.IMREAD_UNCHANGED)</code></td><td>오른쪽 표현을 계산해 `image` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image&nbsp;is&nbsp;None&nbsp;or&nbsp;image.size&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;OpenCV&nbsp;could&nbsp;not&nbsp;decode&nbsp;image:&nbsp;{}&quot;.format(path))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;image</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>def&nbsp;save_image(path:&nbsp;Path,&nbsp;image:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;Path:</code></td><td>`save_image`: 이미지를 한글 경로에도 안전하게 저장하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Encode&nbsp;and&nbsp;save&nbsp;an&nbsp;image&nbsp;without&nbsp;relying&nbsp;on&nbsp;ASCII-only&nbsp;path&nbsp;handling.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;path&nbsp;=&nbsp;Path(path)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;extension&nbsp;=&nbsp;path.suffix.lower()</code></td><td>오른쪽 표현을 계산해 `extension` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;extension&nbsp;not&nbsp;in&nbsp;SUPPORTED_IMAGE_EXTENSIONS:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;unsupported&nbsp;output&nbsp;extension:&nbsp;{}&quot;.format(extension&nbsp;or&nbsp;&quot;&lt;none&gt;&quot;))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;path.parent.mkdir(parents=True,&nbsp;exist_ok=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;success,&nbsp;encoded&nbsp;=&nbsp;cv2.imencode(extension,&nbsp;image)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;success:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;OpenCV&nbsp;could&nbsp;not&nbsp;encode&nbsp;image&nbsp;as&nbsp;{}&quot;.format(extension))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;encoded.tofile(str(path))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;OSError&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;unable&nbsp;to&nbsp;save&nbsp;image&nbsp;{}:&nbsp;{}&quot;.format(path,&nbsp;exc))&nbsp;from&nbsp;exc</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;path</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 6/18. `src/document_scanner/dataset.py`

- **역할:** 데이터셋 계약과 무결성
- **왜 존재하는가:** 메타데이터 스키마, 20장 구성, 경로, PNG 크기, 해시 중복 검증
- **상호작용:** CLI, EDA, 평가
- **가져오는 모듈:** `collections`, `dataclasses`, `hashlib`, `json`, `os`, `pathlib`, `struct`, `typing`
- **주요 정의:** `ValidationReport`, `_ordered_counts`, `load_metadata`, `_resolve_project_path`, `_png_dimensions`, `_sha256`, `validate_payload`, `validate_metadata`
- **원본 줄 수:** 327

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Dataset&nbsp;metadata&nbsp;loading&nbsp;and&nbsp;validation.</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>This&nbsp;module&nbsp;intentionally&nbsp;uses&nbsp;only&nbsp;the&nbsp;Python&nbsp;standard&nbsp;library&nbsp;so&nbsp;dataset</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>integrity&nbsp;can&nbsp;be&nbsp;checked&nbsp;before&nbsp;OpenCV&nbsp;is&nbsp;installed.</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>from&nbsp;collections&nbsp;import&nbsp;Counter</code></td><td>`collections` 모듈에서 `Counter` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>from&nbsp;dataclasses&nbsp;import&nbsp;dataclass,&nbsp;field</code></td><td>`dataclasses` 모듈에서 `dataclass, field` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>import&nbsp;hashlib</code></td><td>`hashlib` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>import&nbsp;json</code></td><td>`json` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>import&nbsp;os</code></td><td>`os` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>import&nbsp;struct</code></td><td>`struct` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Any,&nbsp;Dict,&nbsp;List,&nbsp;Mapping,&nbsp;Optional,&nbsp;Sequence,&nbsp;Set,&nbsp;Tuple</code></td><td>`typing` 모듈에서 `Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>SCHEMA_VERSION&nbsp;=&nbsp;&quot;1.0&quot;</code></td><td>파일 전체에서 공유할 상수 `SCHEMA_VERSION`의 값을 정의합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>EXPECTED_TOTAL&nbsp;=&nbsp;20</code></td><td>파일 전체에서 공유할 상수 `EXPECTED_TOTAL`의 값을 정의합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>EXPECTED_DIFFICULTY_COUNTS&nbsp;=&nbsp;{&quot;easy&quot;:&nbsp;5,&nbsp;&quot;hard&quot;:&nbsp;15}</code></td><td>파일 전체에서 공유할 상수 `EXPECTED_DIFFICULTY_COUNTS`의 값을 정의합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>EXPECTED_GROUP_COUNTS&nbsp;=&nbsp;{</code></td><td>파일 전체에서 공유할 상수 `EXPECTED_GROUP_COUNTS`의 값을 정의합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;simple&quot;:&nbsp;5,</code></td><td>딕셔너리의 &quot;simple&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;shadow&quot;:&nbsp;5,</code></td><td>딕셔너리의 &quot;shadow&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;steep_angle&quot;:&nbsp;5,</code></td><td>딕셔너리의 &quot;steep_angle&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;complex_background&quot;:&nbsp;5,</code></td><td>딕셔너리의 &quot;complex_background&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>SUPPORTED_EXTENSIONS&nbsp;=&nbsp;{&quot;.jpg&quot;,&nbsp;&quot;.jpeg&quot;,&nbsp;&quot;.png&quot;}</code></td><td>파일 전체에서 공유할 상수 `SUPPORTED_EXTENSIONS`의 값을 정의합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>REQUIRED_FIELDS&nbsp;=&nbsp;{</code></td><td>파일 전체에서 공유할 상수 `REQUIRED_FIELDS`의 값을 정의합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;id&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;path&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;source&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;difficulty&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;evaluation_group&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;lighting&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;shadow&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;angle_bin&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;background_complexity&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;tags&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;width&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;height&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;observation_method&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;notes&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>ENUM_FIELDS:&nbsp;Mapping[str,&nbsp;Set[str]]&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `ENUM_FIELDS` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;source&quot;:&nbsp;{&quot;standard_dataset&quot;,&nbsp;&quot;self_captured&quot;},</code></td><td>딕셔너리의 &quot;source&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;difficulty&quot;:&nbsp;{&quot;easy&quot;,&nbsp;&quot;hard&quot;},</code></td><td>딕셔너리의 &quot;difficulty&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;evaluation_group&quot;:&nbsp;set(EXPECTED_GROUP_COUNTS),</code></td><td>딕셔너리의 &quot;evaluation_group&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;lighting&quot;:&nbsp;{&quot;uniform&quot;,&nbsp;&quot;mixed&quot;,&nbsp;&quot;dim&quot;,&nbsp;&quot;bright&quot;},</code></td><td>딕셔너리의 &quot;lighting&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;shadow&quot;:&nbsp;{&quot;none&quot;,&nbsp;&quot;mild&quot;,&nbsp;&quot;strong&quot;},</code></td><td>딕셔너리의 &quot;shadow&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;angle_bin&quot;:&nbsp;{&quot;frontal&quot;,&nbsp;&quot;under_15&quot;,&nbsp;&quot;15_to_45&quot;,&nbsp;&quot;over_45&quot;},</code></td><td>딕셔너리의 &quot;angle_bin&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;background_complexity&quot;:&nbsp;{&quot;simple&quot;,&nbsp;&quot;moderate&quot;,&nbsp;&quot;complex&quot;},</code></td><td>딕셔너리의 &quot;background_complexity&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;observation_method&quot;:&nbsp;{&quot;visual_review&quot;,&nbsp;&quot;capture_record&quot;},</code></td><td>딕셔너리의 &quot;observation_method&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>ALLOWED_TAGS&nbsp;=&nbsp;{</code></td><td>파일 전체에서 공유할 상수 `ALLOWED_TAGS`의 값을 정의합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;shadow&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;wrinkled&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;partial_occlusion&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;reflection&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;glare&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;clutter&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;patterned_background&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cropped_document&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;collage&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;strong_perspective&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;rotated&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;uneven_lighting&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;curved_document&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>@dataclass</code></td><td>아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>class&nbsp;ValidationReport:</code></td><td>`ValidationReport` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Machine-&nbsp;and&nbsp;human-readable&nbsp;result&nbsp;of&nbsp;dataset&nbsp;validation.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;metadata_path:&nbsp;Path</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;total_records:&nbsp;int&nbsp;=&nbsp;0</code></td><td>오른쪽 표현을 계산해 `total_records` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;group_counts:&nbsp;Dict[str,&nbsp;int]&nbsp;=&nbsp;field(default_factory=dict)</code></td><td>오른쪽 표현을 계산해 `group_counts` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;difficulty_counts:&nbsp;Dict[str,&nbsp;int]&nbsp;=&nbsp;field(default_factory=dict)</code></td><td>오른쪽 표현을 계산해 `difficulty_counts` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;extension_counts:&nbsp;Dict[str,&nbsp;int]&nbsp;=&nbsp;field(default_factory=dict)</code></td><td>오른쪽 표현을 계산해 `extension_counts` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;errors:&nbsp;List[str]&nbsp;=&nbsp;field(default_factory=list)</code></td><td>오른쪽 표현을 계산해 `errors` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;warnings:&nbsp;List[str]&nbsp;=&nbsp;field(default_factory=list)</code></td><td>오른쪽 표현을 계산해 `warnings` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;@property</code></td><td>바로 아래 정의에 decorator를 적용해 동작이나 메타데이터를 추가합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;is_valid(self)&nbsp;-&gt;&nbsp;bool:</code></td><td>`is_valid`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;not&nbsp;self.errors</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;format_text(self)&nbsp;-&gt;&nbsp;str:</code></td><td>`format_text`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Render&nbsp;a&nbsp;concise&nbsp;console&nbsp;summary.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lines&nbsp;=&nbsp;[</code></td><td>오른쪽 표현을 계산해 `lines` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;Dataset&nbsp;validation:&nbsp;{}&quot;.format(&quot;PASS&quot;&nbsp;if&nbsp;self.is_valid&nbsp;else&nbsp;&quot;FAIL&quot;),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;Metadata:&nbsp;{}&quot;.format(self.metadata_path),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;Records:&nbsp;{}/{}&quot;.format(self.total_records,&nbsp;EXPECTED_TOTAL),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;Difficulty:&nbsp;{}&quot;.format(_ordered_counts(self.difficulty_counts)),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;Evaluation&nbsp;groups:&nbsp;{}&quot;.format(_ordered_counts(self.group_counts)),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;Extensions:&nbsp;{}&quot;.format(_ordered_counts(self.extension_counts)),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;self.warnings:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lines.append(&quot;Warnings:&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lines.extend(&quot;&nbsp;&nbsp;-&nbsp;{}&quot;.format(item)&nbsp;for&nbsp;item&nbsp;in&nbsp;self.warnings)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;self.errors:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lines.append(&quot;Errors:&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lines.extend(&quot;&nbsp;&nbsp;-&nbsp;{}&quot;.format(item)&nbsp;for&nbsp;item&nbsp;in&nbsp;self.errors)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;\n&quot;.join(lines)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>def&nbsp;_ordered_counts(counts:&nbsp;Mapping[str,&nbsp;int])&nbsp;-&gt;&nbsp;str:</code></td><td>`_ordered_counts`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;,&nbsp;&quot;.join(&quot;{}={}&quot;.format(key,&nbsp;counts[key])&nbsp;for&nbsp;key&nbsp;in&nbsp;sorted(counts))</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>def&nbsp;load_metadata(metadata_path:&nbsp;Path)&nbsp;-&gt;&nbsp;Dict[str,&nbsp;Any]:</code></td><td>`load_metadata`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Load&nbsp;UTF-8&nbsp;JSON&nbsp;metadata&nbsp;and&nbsp;require&nbsp;an&nbsp;object&nbsp;at&nbsp;the&nbsp;root.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;metadata_path.open(&quot;r&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;json.load(stream)</code></td><td>JSON 파일을 Python 자료구조로 읽습니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(payload,&nbsp;dict):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;metadata&nbsp;root&nbsp;must&nbsp;be&nbsp;a&nbsp;JSON&nbsp;object&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;payload</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>def&nbsp;_resolve_project_path(project_root:&nbsp;Path,&nbsp;raw_path:&nbsp;str)&nbsp;-&gt;&nbsp;Optional[Path]:</code></td><td>`_resolve_project_path`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;relative&nbsp;=&nbsp;Path(raw_path)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;relative.is_absolute()&nbsp;or&nbsp;&quot;..&quot;&nbsp;in&nbsp;relative.parts:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;None</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;root&nbsp;=&nbsp;project_root.resolve()</code></td><td>오른쪽 표현을 계산해 `root` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;candidate&nbsp;=&nbsp;(root&nbsp;/&nbsp;relative).resolve()</code></td><td>오른쪽 표현을 계산해 `candidate` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;common&nbsp;=&nbsp;Path(os.path.commonpath([str(root),&nbsp;str(candidate)]))</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">131</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;ValueError:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">132</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;None</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">133</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;candidate&nbsp;if&nbsp;common&nbsp;==&nbsp;root&nbsp;else&nbsp;None</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">134</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">135</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">136</td><td class="code"><code>def&nbsp;_png_dimensions(path:&nbsp;Path)&nbsp;-&gt;&nbsp;Optional[Tuple[int,&nbsp;int]]:</code></td><td>`_png_dimensions`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">137</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;path.open(&quot;rb&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">138</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;header&nbsp;=&nbsp;stream.read(24)</code></td><td>오른쪽 표현을 계산해 `header` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">139</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;len(header)&nbsp;&lt;&nbsp;24&nbsp;or&nbsp;header[:8]&nbsp;!=&nbsp;b&quot;\x89PNG\r\n\x1a\n&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">140</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;None</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">141</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;struct.unpack(&quot;&gt;II&quot;,&nbsp;header[16:24])</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">142</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">143</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">144</td><td class="code"><code>def&nbsp;_sha256(path:&nbsp;Path)&nbsp;-&gt;&nbsp;str:</code></td><td>`_sha256`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">145</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;digest&nbsp;=&nbsp;hashlib.sha256()</code></td><td>오른쪽 표현을 계산해 `digest` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">146</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;path.open(&quot;rb&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">147</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;chunk&nbsp;in&nbsp;iter(lambda:&nbsp;stream.read(1024&nbsp;*&nbsp;1024),&nbsp;b&quot;&quot;):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">148</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;digest.update(chunk)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">149</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;digest.hexdigest()</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">150</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">151</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">152</td><td class="code"><code>def&nbsp;validate_payload(</code></td><td>`validate_payload`: 메타데이터 객체 전체의 규칙을 검사하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">153</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;payload:&nbsp;Mapping[str,&nbsp;Any],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">154</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;project_root:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">155</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;metadata_path:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">156</td><td class="code"><code>)&nbsp;-&gt;&nbsp;ValidationReport:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">157</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Validate&nbsp;already-loaded&nbsp;metadata&nbsp;against&nbsp;files&nbsp;below&nbsp;``project_root``.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">158</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">159</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;report&nbsp;=&nbsp;ValidationReport(metadata_path=metadata_path)</code></td><td>오른쪽 표현을 계산해 `report` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">160</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;payload.get(&quot;schema_version&quot;)&nbsp;!=&nbsp;SCHEMA_VERSION:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">161</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;schema_version&nbsp;must&nbsp;be&nbsp;{!r}&quot;.format(SCHEMA_VERSION))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">162</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(payload.get(&quot;dataset_name&quot;),&nbsp;str)&nbsp;or&nbsp;not&nbsp;payload.get(&quot;dataset_name&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">163</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;dataset_name&nbsp;must&nbsp;be&nbsp;a&nbsp;non-empty&nbsp;string&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">164</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">165</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;records&nbsp;=&nbsp;payload.get(&quot;records&quot;)</code></td><td>오른쪽 표현을 계산해 `records` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">166</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(records,&nbsp;list):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">167</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;records&nbsp;must&nbsp;be&nbsp;a&nbsp;JSON&nbsp;array&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">168</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;report</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">169</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">170</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;report.total_records&nbsp;=&nbsp;len(records)</code></td><td>오른쪽 표현을 계산해 `report.total_records` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">171</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;len(records)&nbsp;!=&nbsp;EXPECTED_TOTAL:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">172</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">173</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;expected&nbsp;{}&nbsp;records,&nbsp;found&nbsp;{}&quot;.format(EXPECTED_TOTAL,&nbsp;len(records))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">174</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">175</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">176</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;seen_ids:&nbsp;Set[str]&nbsp;=&nbsp;set()</code></td><td>오른쪽 표현을 계산해 `seen_ids` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">177</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;seen_paths:&nbsp;Set[str]&nbsp;=&nbsp;set()</code></td><td>오른쪽 표현을 계산해 `seen_paths` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">178</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;hashes:&nbsp;Dict[str,&nbsp;str]&nbsp;=&nbsp;{}</code></td><td>오른쪽 표현을 계산해 `hashes` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">179</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;groups:&nbsp;Counter&nbsp;=&nbsp;Counter()</code></td><td>오른쪽 표현을 계산해 `groups` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">180</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;difficulties:&nbsp;Counter&nbsp;=&nbsp;Counter()</code></td><td>오른쪽 표현을 계산해 `difficulties` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">181</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;extensions:&nbsp;Counter&nbsp;=&nbsp;Counter()</code></td><td>오른쪽 표현을 계산해 `extensions` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">182</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">183</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;index,&nbsp;raw_record&nbsp;in&nbsp;enumerate(records,&nbsp;start=1):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">184</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;label&nbsp;=&nbsp;&quot;record[{}]&quot;.format(index&nbsp;-&nbsp;1)</code></td><td>오른쪽 표현을 계산해 `label` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">185</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(raw_record,&nbsp;dict):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">186</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}&nbsp;must&nbsp;be&nbsp;an&nbsp;object&quot;.format(label))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">187</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code></td><td>현재 반복 항목의 나머지를 건너뛰고 다음 항목으로 이동합니다.</td></tr>
<tr><td class="line">188</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;record&nbsp;=&nbsp;raw_record</code></td><td>오른쪽 표현을 계산해 `record` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">189</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;record_id&nbsp;=&nbsp;record.get(&quot;id&quot;)</code></td><td>오른쪽 표현을 계산해 `record_id` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">190</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;isinstance(record_id,&nbsp;str)&nbsp;and&nbsp;record_id:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">191</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;label&nbsp;=&nbsp;record_id</code></td><td>오른쪽 표현을 계산해 `label` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">192</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;record_id&nbsp;in&nbsp;seen_ids:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">193</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;duplicate&nbsp;id&quot;.format(label))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">194</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;seen_ids.add(record_id)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">195</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;else:</code></td><td>앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다.</td></tr>
<tr><td class="line">196</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;id&nbsp;must&nbsp;be&nbsp;a&nbsp;non-empty&nbsp;string&quot;.format(label))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">197</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">198</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;missing&nbsp;=&nbsp;REQUIRED_FIELDS&nbsp;-&nbsp;set(record)</code></td><td>오른쪽 표현을 계산해 `missing` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">199</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;unexpected&nbsp;=&nbsp;set(record)&nbsp;-&nbsp;REQUIRED_FIELDS</code></td><td>오른쪽 표현을 계산해 `unexpected` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">200</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;missing:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">201</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;missing&nbsp;fields&nbsp;{}&quot;.format(label,&nbsp;sorted(missing)))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">202</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;unexpected:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">203</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;unexpected&nbsp;fields&nbsp;{}&quot;.format(label,&nbsp;sorted(unexpected)))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">204</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">205</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;field_name,&nbsp;allowed_values&nbsp;in&nbsp;ENUM_FIELDS.items():</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">206</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;value&nbsp;=&nbsp;record.get(field_name)</code></td><td>오른쪽 표현을 계산해 `value` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">207</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;value&nbsp;not&nbsp;in&nbsp;allowed_values:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">208</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">209</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;{}:&nbsp;invalid&nbsp;{}={!r}&quot;.format(label,&nbsp;field_name,&nbsp;value)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">210</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">211</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">212</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tags&nbsp;=&nbsp;record.get(&quot;tags&quot;)</code></td><td>오른쪽 표현을 계산해 `tags` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">213</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(tags,&nbsp;list)&nbsp;or&nbsp;any(not&nbsp;isinstance(tag,&nbsp;str)&nbsp;for&nbsp;tag&nbsp;in&nbsp;tags):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">214</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;tags&nbsp;must&nbsp;be&nbsp;an&nbsp;array&nbsp;of&nbsp;strings&quot;.format(label))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">215</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;else:</code></td><td>앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다.</td></tr>
<tr><td class="line">216</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;unknown_tags&nbsp;=&nbsp;set(tags)&nbsp;-&nbsp;ALLOWED_TAGS</code></td><td>오른쪽 표현을 계산해 `unknown_tags` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">217</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;unknown_tags:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">218</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">219</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;{}:&nbsp;unsupported&nbsp;tags&nbsp;{}&quot;.format(label,&nbsp;sorted(unknown_tags))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">220</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">221</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;len(tags)&nbsp;!=&nbsp;len(set(tags)):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">222</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;tags&nbsp;must&nbsp;not&nbsp;contain&nbsp;duplicates&quot;.format(label))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">223</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">224</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;size_field&nbsp;in&nbsp;(&quot;width&quot;,&nbsp;&quot;height&quot;):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">225</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;value&nbsp;=&nbsp;record.get(size_field)</code></td><td>오른쪽 표현을 계산해 `value` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">226</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(value,&nbsp;int)&nbsp;or&nbsp;isinstance(value,&nbsp;bool)&nbsp;or&nbsp;value&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">227</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;{}&nbsp;must&nbsp;be&nbsp;a&nbsp;positive&nbsp;integer&quot;.format(label,&nbsp;size_field))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">228</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">229</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;group&nbsp;=&nbsp;record.get(&quot;evaluation_group&quot;)</code></td><td>오른쪽 표현을 계산해 `group` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">230</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;difficulty&nbsp;=&nbsp;record.get(&quot;difficulty&quot;)</code></td><td>오른쪽 표현을 계산해 `difficulty` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">231</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;group&nbsp;in&nbsp;EXPECTED_GROUP_COUNTS:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">232</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;groups[group]&nbsp;+=&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">233</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;difficulty&nbsp;in&nbsp;EXPECTED_DIFFICULTY_COUNTS:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">234</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;difficulties[difficulty]&nbsp;+=&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">235</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">236</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raw_path&nbsp;=&nbsp;record.get(&quot;path&quot;)</code></td><td>오른쪽 표현을 계산해 `raw_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">237</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(raw_path,&nbsp;str)&nbsp;or&nbsp;not&nbsp;raw_path:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">238</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;path&nbsp;must&nbsp;be&nbsp;a&nbsp;non-empty&nbsp;string&quot;.format(label))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">239</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code></td><td>현재 반복 항목의 나머지를 건너뛰고 다음 항목으로 이동합니다.</td></tr>
<tr><td class="line">240</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;normalized_path&nbsp;=&nbsp;raw_path.replace(&quot;\\&quot;,&nbsp;&quot;/&quot;).casefold()</code></td><td>오른쪽 표현을 계산해 `normalized_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">241</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;normalized_path&nbsp;in&nbsp;seen_paths:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">242</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;duplicate&nbsp;path&nbsp;{}&quot;.format(label,&nbsp;raw_path))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">243</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;seen_paths.add(normalized_path)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">244</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">245</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;candidate&nbsp;=&nbsp;_resolve_project_path(project_root,&nbsp;raw_path)</code></td><td>오른쪽 표현을 계산해 `candidate` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">246</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;candidate&nbsp;is&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">247</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;path&nbsp;must&nbsp;be&nbsp;relative&nbsp;and&nbsp;remain&nbsp;inside&nbsp;project&nbsp;root&quot;.format(label))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">248</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code></td><td>현재 반복 항목의 나머지를 건너뛰고 다음 항목으로 이동합니다.</td></tr>
<tr><td class="line">249</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;extension&nbsp;=&nbsp;candidate.suffix.lower()</code></td><td>오른쪽 표현을 계산해 `extension` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">250</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;extensions[extension&nbsp;or&nbsp;&quot;&lt;none&gt;&quot;]&nbsp;+=&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">251</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;extension&nbsp;not&nbsp;in&nbsp;SUPPORTED_EXTENSIONS:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">252</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;unsupported&nbsp;extension&nbsp;{}&quot;.format(label,&nbsp;extension))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">253</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;candidate.is_file():</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">254</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;file&nbsp;does&nbsp;not&nbsp;exist:&nbsp;{}&quot;.format(label,&nbsp;raw_path))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">255</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code></td><td>현재 반복 항목의 나머지를 건너뛰고 다음 항목으로 이동합니다.</td></tr>
<tr><td class="line">256</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">257</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">258</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;digest&nbsp;=&nbsp;_sha256(candidate)</code></td><td>오른쪽 표현을 계산해 `digest` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">259</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;digest&nbsp;in&nbsp;hashes:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">260</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">261</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;{}:&nbsp;file&nbsp;content&nbsp;duplicates&nbsp;{}&quot;.format(label,&nbsp;hashes[digest])</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">262</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">263</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;else:</code></td><td>앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다.</td></tr>
<tr><td class="line">264</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;hashes[digest]&nbsp;=&nbsp;label</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">265</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;extension&nbsp;==&nbsp;&quot;.png&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">266</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;dimensions&nbsp;=&nbsp;_png_dimensions(candidate)</code></td><td>오른쪽 표현을 계산해 `dimensions` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">267</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;dimensions&nbsp;is&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">268</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;invalid&nbsp;PNG&nbsp;signature/header&quot;.format(label))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">269</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;elif&nbsp;dimensions&nbsp;!=&nbsp;(record.get(&quot;width&quot;),&nbsp;record.get(&quot;height&quot;)):</code></td><td>앞 조건이 거짓인 경우 추가 조건을 검사합니다.</td></tr>
<tr><td class="line">270</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">271</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;{}:&nbsp;metadata&nbsp;size&nbsp;{}x{}&nbsp;!=&nbsp;file&nbsp;size&nbsp;{}x{}&quot;.format(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">272</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;label,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">273</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;record.get(&quot;width&quot;),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">274</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;record.get(&quot;height&quot;),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">275</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;dimensions[0],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">276</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;dimensions[1],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">277</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">278</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">279</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;OSError&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">280</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;{}:&nbsp;unable&nbsp;to&nbsp;read&nbsp;file:&nbsp;{}&quot;.format(label,&nbsp;exc))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">281</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">282</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;report.group_counts&nbsp;=&nbsp;dict(groups)</code></td><td>오른쪽 표현을 계산해 `report.group_counts` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">283</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;report.difficulty_counts&nbsp;=&nbsp;dict(difficulties)</code></td><td>오른쪽 표현을 계산해 `report.difficulty_counts` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">284</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;report.extension_counts&nbsp;=&nbsp;dict(extensions)</code></td><td>오른쪽 표현을 계산해 `report.extension_counts` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">285</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">286</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;group,&nbsp;expected&nbsp;in&nbsp;EXPECTED_GROUP_COUNTS.items():</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">287</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;actual&nbsp;=&nbsp;groups[group]</code></td><td>오른쪽 표현을 계산해 `actual` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">288</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;actual&nbsp;!=&nbsp;expected:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">289</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">290</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;evaluation_group&nbsp;{}:&nbsp;expected&nbsp;{},&nbsp;found&nbsp;{}&quot;.format(group,&nbsp;expected,&nbsp;actual)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">291</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">292</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;difficulty,&nbsp;expected&nbsp;in&nbsp;EXPECTED_DIFFICULTY_COUNTS.items():</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">293</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;actual&nbsp;=&nbsp;difficulties[difficulty]</code></td><td>오른쪽 표현을 계산해 `actual` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">294</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;actual&nbsp;!=&nbsp;expected:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">295</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">296</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;difficulty&nbsp;{}:&nbsp;expected&nbsp;{},&nbsp;found&nbsp;{}&quot;.format(difficulty,&nbsp;expected,&nbsp;actual)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">297</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">298</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">299</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;groups[&quot;steep_angle&quot;]:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">300</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;verified_over_45&nbsp;=&nbsp;sum(</code></td><td>오른쪽 표현을 계산해 `verified_over_45` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">301</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">302</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;record&nbsp;in&nbsp;records</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">303</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;isinstance(record,&nbsp;dict)</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">304</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;and&nbsp;record.get(&quot;evaluation_group&quot;)&nbsp;==&nbsp;&quot;steep_angle&quot;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">305</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;and&nbsp;record.get(&quot;angle_bin&quot;)&nbsp;==&nbsp;&quot;over_45&quot;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">306</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">307</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;verified_over_45&nbsp;&lt;&nbsp;groups[&quot;steep_angle&quot;]:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">308</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.warnings.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">309</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;steep_angle&nbsp;is&nbsp;an&nbsp;evaluation&nbsp;stratum:&nbsp;only&nbsp;{}/{}&nbsp;records&nbsp;are&nbsp;visually&nbsp;estimated&nbsp;over&nbsp;45&nbsp;degrees&quot;.format(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">310</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;verified_over_45,&nbsp;groups[&quot;steep_angle&quot;]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">311</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">312</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">313</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">314</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;report</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">315</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">316</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">317</td><td class="code"><code>def&nbsp;validate_metadata(metadata_path:&nbsp;Path,&nbsp;project_root:&nbsp;Path)&nbsp;-&gt;&nbsp;ValidationReport:</code></td><td>`validate_metadata`: JSON을 읽고 최종 데이터 검증 보고서를 만드는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">318</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Load&nbsp;and&nbsp;validate&nbsp;a&nbsp;dataset&nbsp;metadata&nbsp;JSON&nbsp;file.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">319</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">320</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">321</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;load_metadata(metadata_path)</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">322</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;ValueError,&nbsp;json.JSONDecodeError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">323</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report&nbsp;=&nbsp;ValidationReport(metadata_path=metadata_path)</code></td><td>오른쪽 표현을 계산해 `report` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">324</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report.errors.append(&quot;unable&nbsp;to&nbsp;load&nbsp;metadata:&nbsp;{}&quot;.format(exc))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">325</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;report</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">326</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;validate_payload(payload,&nbsp;project_root,&nbsp;metadata_path)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">327</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 7/18. `src/document_scanner/preprocessing.py`

- **역할:** 전처리와 엣지
- **왜 존재하는가:** Gray → Gaussian blur → Canny를 순서대로 실행
- **상호작용:** pipeline, CLI, convolution
- **가져오는 모듈:** `dataclasses`, `pathlib`, `typing`, `cv2`, `numpy`, `.config`, `.image_io`
- **주요 정의:** `PreprocessingResult`, `to_grayscale`, `gaussian_blur`, `canny_edges`, `preprocess_image`, `preprocess_path`, `save_debug_stages`
- **원본 줄 수:** 99

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Reusable&nbsp;grayscale,&nbsp;Gaussian&nbsp;blur,&nbsp;and&nbsp;Canny&nbsp;edge&nbsp;operations.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;dataclasses&nbsp;import&nbsp;dataclass</code></td><td>`dataclasses` 모듈에서 `dataclass` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Dict</code></td><td>`typing` 모듈에서 `Dict` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;load_image,&nbsp;save_image,&nbsp;validate_image</code></td><td>`.image_io` 모듈에서 `load_image, save_image, validate_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>@dataclass(frozen=True)</code></td><td>아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>class&nbsp;PreprocessingResult:</code></td><td>`PreprocessingResult` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Immutable&nbsp;references&nbsp;to&nbsp;each&nbsp;preprocessing&nbsp;stage&nbsp;image.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;original:&nbsp;np.ndarray</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;grayscale:&nbsp;np.ndarray</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;blurred:&nbsp;np.ndarray</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;edges:&nbsp;np.ndarray</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>def&nbsp;to_grayscale(image:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`to_grayscale`: 입력을 독립적인 1채널 밝기 이미지로 바꾸는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Convert&nbsp;grayscale/BGR/BGRA&nbsp;uint8&nbsp;input&nbsp;to&nbsp;an&nbsp;independent&nbsp;gray&nbsp;image.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.ndim&nbsp;==&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;image.copy()</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.shape[2]&nbsp;==&nbsp;3:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_BGR2GRAY)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_BGRA2GRAY)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>def&nbsp;gaussian_blur(gray:&nbsp;np.ndarray,&nbsp;kernel_size:&nbsp;int)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`gaussian_blur`: Gaussian 필터로 작은 노이즈를 줄이는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Suppress&nbsp;high-frequency&nbsp;noise&nbsp;with&nbsp;a&nbsp;square&nbsp;Gaussian&nbsp;kernel.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(gray)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;gray.ndim&nbsp;!=&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;gaussian_blur&nbsp;expects&nbsp;a&nbsp;two-dimensional&nbsp;grayscale&nbsp;image&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(kernel_size,&nbsp;int)&nbsp;or&nbsp;isinstance(kernel_size,&nbsp;bool):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;blur&nbsp;kernel&nbsp;must&nbsp;be&nbsp;an&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;kernel_size&nbsp;&lt;=&nbsp;0&nbsp;or&nbsp;kernel_size&nbsp;%&nbsp;2&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;blur&nbsp;kernel&nbsp;must&nbsp;be&nbsp;a&nbsp;positive&nbsp;odd&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.GaussianBlur(gray,&nbsp;(kernel_size,&nbsp;kernel_size),&nbsp;sigmaX=0)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>def&nbsp;canny_edges(blurred:&nbsp;np.ndarray,&nbsp;low:&nbsp;int,&nbsp;high:&nbsp;int)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`canny_edges`: 두 임계값으로 엣지를 검출하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Detect&nbsp;edges&nbsp;with&nbsp;validated&nbsp;Canny&nbsp;hysteresis&nbsp;thresholds.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(blurred)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;blurred.ndim&nbsp;!=&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;canny_edges&nbsp;expects&nbsp;a&nbsp;two-dimensional&nbsp;grayscale&nbsp;image&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;any(not&nbsp;isinstance(value,&nbsp;int)&nbsp;or&nbsp;isinstance(value,&nbsp;bool)&nbsp;for&nbsp;value&nbsp;in&nbsp;(low,&nbsp;high)):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;Canny&nbsp;thresholds&nbsp;must&nbsp;be&nbsp;integers&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;0&nbsp;&lt;=&nbsp;low&nbsp;&lt;&nbsp;high&nbsp;&lt;=&nbsp;255:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;Canny&nbsp;thresholds&nbsp;must&nbsp;satisfy&nbsp;0&nbsp;&lt;=&nbsp;low&nbsp;&lt;&nbsp;high&nbsp;&lt;=&nbsp;255&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.Canny(blurred,&nbsp;threshold1=low,&nbsp;threshold2=high)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>def&nbsp;preprocess_image(image:&nbsp;np.ndarray,&nbsp;config:&nbsp;ScannerConfig)&nbsp;-&gt;&nbsp;PreprocessingResult:</code></td><td>`preprocess_image`: 전처리 세 단계를 연결하고 모든 중간 결과를 반환하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Run&nbsp;all&nbsp;preprocessing&nbsp;stages&nbsp;without&nbsp;mutating&nbsp;the&nbsp;caller&#x27;s&nbsp;image.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;config.validate()</code></td><td>중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;original&nbsp;=&nbsp;image.copy()</code></td><td>오른쪽 표현을 계산해 `original` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;grayscale&nbsp;=&nbsp;to_grayscale(original)</code></td><td>오른쪽 표현을 계산해 `grayscale` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;blurred&nbsp;=&nbsp;gaussian_blur(grayscale,&nbsp;config.blur_kernel)</code></td><td>오른쪽 표현을 계산해 `blurred` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;edges&nbsp;=&nbsp;canny_edges(blurred,&nbsp;config.canny_low,&nbsp;config.canny_high)</code></td><td>오른쪽 표현을 계산해 `edges` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;PreprocessingResult(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;original=original,</code></td><td>오른쪽 표현을 계산해 `original` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;grayscale=grayscale,</code></td><td>오른쪽 표현을 계산해 `grayscale` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blurred=blurred,</code></td><td>오른쪽 표현을 계산해 `blurred` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;edges=edges,</code></td><td>오른쪽 표현을 계산해 `edges` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>def&nbsp;preprocess_path(path:&nbsp;Path,&nbsp;config:&nbsp;ScannerConfig)&nbsp;-&gt;&nbsp;PreprocessingResult:</code></td><td>`preprocess_path`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Load&nbsp;an&nbsp;image&nbsp;path&nbsp;and&nbsp;run&nbsp;the&nbsp;preprocessing&nbsp;pipeline.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;preprocess_image(load_image(path),&nbsp;config)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>def&nbsp;save_debug_stages(result:&nbsp;PreprocessingResult,&nbsp;output_dir:&nbsp;Path)&nbsp;-&gt;&nbsp;Dict[str,&nbsp;Path]:</code></td><td>`save_debug_stages`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Save&nbsp;all&nbsp;stages&nbsp;for&nbsp;GUI-free&nbsp;inspection&nbsp;and&nbsp;return&nbsp;their&nbsp;paths.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir&nbsp;=&nbsp;Path(output_dir)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;paths&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `paths` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;original&quot;:&nbsp;output_dir&nbsp;/&nbsp;&quot;01_original.png&quot;,</code></td><td>딕셔너리의 &quot;original&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;grayscale&quot;:&nbsp;output_dir&nbsp;/&nbsp;&quot;02_grayscale.png&quot;,</code></td><td>딕셔너리의 &quot;grayscale&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;blurred&quot;:&nbsp;output_dir&nbsp;/&nbsp;&quot;03_blurred.png&quot;,</code></td><td>딕셔너리의 &quot;blurred&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;edges&quot;:&nbsp;output_dir&nbsp;/&nbsp;&quot;04_edges.png&quot;,</code></td><td>딕셔너리의 &quot;edges&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;save_image(paths[&quot;original&quot;],&nbsp;result.original)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;save_image(paths[&quot;grayscale&quot;],&nbsp;result.grayscale)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;save_image(paths[&quot;blurred&quot;],&nbsp;result.blurred)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;save_image(paths[&quot;edges&quot;],&nbsp;result.edges)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;paths</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 8/18. `src/document_scanner/detection.py`

- **역할:** 문서 사각형 후보 검출
- **왜 존재하는가:** Closing, contour, 면적 필터, 다각형 근사, 볼록성 검사
- **상호작용:** pipeline
- **가져오는 모듈:** `dataclasses`, `typing`, `cv2`, `numpy`, `.image_io`
- **주요 정의:** `DocumentCandidate`, `find_document_candidate`, `draw_document_overlay`
- **원본 줄 수:** 101

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Contour&nbsp;extraction&nbsp;and&nbsp;four-corner&nbsp;document&nbsp;candidate&nbsp;detection.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;dataclasses&nbsp;import&nbsp;dataclass</code></td><td>`dataclasses` 모듈에서 `dataclass` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Optional</code></td><td>`typing` 모듈에서 `Optional` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;validate_image</code></td><td>`.image_io` 모듈에서 `validate_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>@dataclass(frozen=True)</code></td><td>아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>class&nbsp;DocumentCandidate:</code></td><td>`DocumentCandidate` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;A&nbsp;convex&nbsp;four-corner&nbsp;contour&nbsp;selected&nbsp;as&nbsp;the&nbsp;document&nbsp;boundary.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;contour:&nbsp;np.ndarray</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;corners:&nbsp;np.ndarray</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;area:&nbsp;float</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;area_ratio:&nbsp;float</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;perimeter:&nbsp;float</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>def&nbsp;find_document_candidate(</code></td><td>`find_document_candidate`: 가장 큰 유효 볼록 사각형을 문서 후보로 선택하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;edges:&nbsp;np.ndarray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;min_area_ratio:&nbsp;float,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;epsilon_ratio:&nbsp;float,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>)&nbsp;-&gt;&nbsp;Optional[DocumentCandidate]:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Return&nbsp;the&nbsp;largest&nbsp;qualifying&nbsp;convex&nbsp;quadrilateral&nbsp;or&nbsp;``None``.</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;Contours&nbsp;are&nbsp;considered&nbsp;in&nbsp;descending&nbsp;area&nbsp;order.&nbsp;This&nbsp;makes&nbsp;the&nbsp;selection</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;deterministic&nbsp;and&nbsp;favors&nbsp;the&nbsp;outer&nbsp;document&nbsp;boundary&nbsp;over&nbsp;text&nbsp;and&nbsp;table</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cells&nbsp;inside&nbsp;the&nbsp;document.</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(edges)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;edges.ndim&nbsp;!=&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;document&nbsp;detection&nbsp;expects&nbsp;a&nbsp;two-dimensional&nbsp;edge&nbsp;image&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;0.0&nbsp;&lt;&nbsp;min_area_ratio&nbsp;&lt;=&nbsp;1.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;min_area_ratio&nbsp;must&nbsp;be&nbsp;in&nbsp;(0,&nbsp;1]&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;0.0&nbsp;&lt;&nbsp;epsilon_ratio&nbsp;&lt;&nbsp;1.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;epsilon_ratio&nbsp;must&nbsp;be&nbsp;in&nbsp;(0,&nbsp;1)&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_area&nbsp;=&nbsp;float(edges.shape[0]&nbsp;*&nbsp;edges.shape[1])</code></td><td>오른쪽 표현을 계산해 `image_area` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;minimum_area&nbsp;=&nbsp;image_area&nbsp;*&nbsp;min_area_ratio</code></td><td>오른쪽 표현을 계산해 `minimum_area` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;closed_edges&nbsp;=&nbsp;cv2.morphologyEx(</code></td><td>오른쪽 표현을 계산해 `closed_edges` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;edges,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.MORPH_CLOSE,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.ones((3,&nbsp;3),&nbsp;dtype=np.uint8),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;contours,&nbsp;_&nbsp;=&nbsp;cv2.findContours(closed_edges,&nbsp;cv2.RETR_LIST,&nbsp;cv2.CHAIN_APPROX_SIMPLE)</code></td><td>이진 엣지에서 연결된 윤곽선 목록을 찾습니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;contour&nbsp;in&nbsp;sorted(contours,&nbsp;key=cv2.contourArea,&nbsp;reverse=True):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;area&nbsp;=&nbsp;float(cv2.contourArea(contour))</code></td><td>오른쪽 표현을 계산해 `area` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;area&nbsp;&lt;&nbsp;minimum_area:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;break</code></td><td>현재 반복문을 즉시 종료합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;perimeter&nbsp;=&nbsp;float(cv2.arcLength(contour,&nbsp;closed=True))</code></td><td>오른쪽 표현을 계산해 `perimeter` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;perimeter&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code></td><td>현재 반복 항목의 나머지를 건너뛰고 다음 항목으로 이동합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;approximation&nbsp;=&nbsp;cv2.approxPolyDP(</code></td><td>많은 윤곽점들을 지정 오차 안의 다각형 꼭짓점으로 줄입니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;contour,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;epsilon=epsilon_ratio&nbsp;*&nbsp;perimeter,</code></td><td>오른쪽 표현을 계산해 `epsilon` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;closed=True,</code></td><td>오른쪽 표현을 계산해 `closed` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;len(approximation)&nbsp;!=&nbsp;4&nbsp;or&nbsp;not&nbsp;cv2.isContourConvex(approximation):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code></td><td>현재 반복 항목의 나머지를 건너뛰고 다음 항목으로 이동합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;corners&nbsp;=&nbsp;approximation.reshape(4,&nbsp;2).astype(np.float32)</code></td><td>오른쪽 표현을 계산해 `corners` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;np.unique(corners,&nbsp;axis=0).shape[0]&nbsp;!=&nbsp;4:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code></td><td>현재 반복 항목의 나머지를 건너뛰고 다음 항목으로 이동합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;DocumentCandidate(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;contour=contour.copy(),</code></td><td>오른쪽 표현을 계산해 `contour` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;corners=corners,</code></td><td>오른쪽 표현을 계산해 `corners` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;area=area,</code></td><td>오른쪽 표현을 계산해 `area` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;area_ratio=area&nbsp;/&nbsp;image_area,</code></td><td>오른쪽 표현을 계산해 `area_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;perimeter=perimeter,</code></td><td>오른쪽 표현을 계산해 `perimeter` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;None</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>def&nbsp;draw_document_overlay(image:&nbsp;np.ndarray,&nbsp;corners:&nbsp;Optional[np.ndarray])&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`draw_document_overlay`: 선택된 네 점을 원본 복사본에 빨간 선으로 그리는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Return&nbsp;a&nbsp;BGR&nbsp;copy&nbsp;with&nbsp;the&nbsp;selected&nbsp;quadrilateral&nbsp;drawn&nbsp;in&nbsp;red.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.ndim&nbsp;==&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;overlay&nbsp;=&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_GRAY2BGR)</code></td><td>OpenCV 색 공간 변환을 수행합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;elif&nbsp;image.shape[2]&nbsp;==&nbsp;4:</code></td><td>앞 조건이 거짓인 경우 추가 조건을 검사합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;overlay&nbsp;=&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_BGRA2BGR)</code></td><td>OpenCV 색 공간 변환을 수행합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;else:</code></td><td>앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;overlay&nbsp;=&nbsp;image.copy()</code></td><td>오른쪽 표현을 계산해 `overlay` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;corners&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;points&nbsp;=&nbsp;np.asarray(corners,&nbsp;dtype=np.float32)</code></td><td>입력을 계산하기 쉬운 NumPy 배열 표현으로 통일합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;points.shape&nbsp;!=&nbsp;(4,&nbsp;2)&nbsp;or&nbsp;not&nbsp;np.isfinite(points).all():</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;corners&nbsp;must&nbsp;be&nbsp;a&nbsp;finite&nbsp;array&nbsp;with&nbsp;shape&nbsp;(4,&nbsp;2)&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.polylines(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;overlay,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[np.rint(points).astype(np.int32).reshape(-1,&nbsp;1,&nbsp;2)],</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;isClosed=True,</code></td><td>오른쪽 표현을 계산해 `isClosed` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;color=(0,&nbsp;0,&nbsp;255),</code></td><td>오른쪽 표현을 계산해 `color` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;thickness=max(2,&nbsp;round(min(image.shape[:2])&nbsp;/&nbsp;400)),</code></td><td>오른쪽 표현을 계산해 `thickness` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lineType=cv2.LINE_AA,</code></td><td>오른쪽 표현을 계산해 `lineType` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;overlay</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 9/18. `src/document_scanner/geometry.py`

- **역할:** 네 점 기하와 투시 변환
- **왜 존재하는가:** 점 순서 정렬, 출력 크기 계산, homography warp
- **상호작용:** pipeline
- **가져오는 모듈:** `typing`, `cv2`, `numpy`, `.image_io`
- **주요 정의:** `_polygon_area`, `_is_strictly_convex`, `order_points`, `compute_output_size`, `warp_document`
- **원본 줄 수:** 93

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Direct&nbsp;corner&nbsp;ordering&nbsp;and&nbsp;perspective&nbsp;transformation&nbsp;with&nbsp;NumPy/OpenCV.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Tuple</code></td><td>`typing` 모듈에서 `Tuple` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;validate_image</code></td><td>`.image_io` 모듈에서 `validate_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>def&nbsp;_polygon_area(points:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;float:</code></td><td>`_polygon_area`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;x&nbsp;=&nbsp;points[:,&nbsp;0]</code></td><td>오른쪽 표현을 계산해 `x` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;y&nbsp;=&nbsp;points[:,&nbsp;1]</code></td><td>오른쪽 표현을 계산해 `y` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0.5&nbsp;*&nbsp;abs(float(np.dot(x,&nbsp;np.roll(y,&nbsp;-1))&nbsp;-&nbsp;np.dot(y,&nbsp;np.roll(x,&nbsp;-1))))</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>def&nbsp;_is_strictly_convex(points:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;bool:</code></td><td>`_is_strictly_convex`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;crosses&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `crosses` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;index&nbsp;in&nbsp;range(4):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;first&nbsp;=&nbsp;points[(index&nbsp;+&nbsp;1)&nbsp;%&nbsp;4]&nbsp;-&nbsp;points[index]</code></td><td>오른쪽 표현을 계산해 `first` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;second&nbsp;=&nbsp;points[(index&nbsp;+&nbsp;2)&nbsp;%&nbsp;4]&nbsp;-&nbsp;points[(index&nbsp;+&nbsp;1)&nbsp;%&nbsp;4]</code></td><td>오른쪽 표현을 계산해 `second` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;crosses.append(float(first[0]&nbsp;*&nbsp;second[1]&nbsp;-&nbsp;first[1]&nbsp;*&nbsp;second[0]))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;all(value&nbsp;&gt;&nbsp;1e-5&nbsp;for&nbsp;value&nbsp;in&nbsp;crosses)&nbsp;or&nbsp;all(value&nbsp;&lt;&nbsp;-1e-5&nbsp;for&nbsp;value&nbsp;in&nbsp;crosses)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>def&nbsp;order_points(points:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`order_points`: 네 점을 좌상·우상·우하·좌하 순서로 직접 정렬하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Order&nbsp;four&nbsp;points&nbsp;as&nbsp;top-left,&nbsp;top-right,&nbsp;bottom-right,&nbsp;bottom-left.</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;The&nbsp;implementation&nbsp;is&nbsp;independent&nbsp;of&nbsp;external&nbsp;geometry&nbsp;libraries.&nbsp;Points</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;are&nbsp;sorted&nbsp;by&nbsp;their&nbsp;angle&nbsp;around&nbsp;the&nbsp;centroid&nbsp;(clockwise&nbsp;in&nbsp;image</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;coordinates),&nbsp;then&nbsp;the&nbsp;cycle&nbsp;starts&nbsp;at&nbsp;the&nbsp;smallest&nbsp;x+y&nbsp;value.&nbsp;A&nbsp;y/x</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;tie-break&nbsp;makes&nbsp;symmetric&nbsp;diamond&nbsp;cases&nbsp;deterministic.</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;values&nbsp;=&nbsp;np.asarray(points,&nbsp;dtype=np.float32)</code></td><td>입력을 계산하기 쉬운 NumPy 배열 표현으로 통일합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;values.shape&nbsp;!=&nbsp;(4,&nbsp;2):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;points&nbsp;must&nbsp;have&nbsp;shape&nbsp;(4,&nbsp;2)&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;np.isfinite(values).all():</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;points&nbsp;must&nbsp;contain&nbsp;only&nbsp;finite&nbsp;values&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;np.unique(values,&nbsp;axis=0).shape[0]&nbsp;!=&nbsp;4:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;points&nbsp;must&nbsp;contain&nbsp;four&nbsp;unique&nbsp;coordinates&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;center&nbsp;=&nbsp;values.mean(axis=0)</code></td><td>오른쪽 표현을 계산해 `center` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;angles&nbsp;=&nbsp;np.arctan2(values[:,&nbsp;1]&nbsp;-&nbsp;center[1],&nbsp;values[:,&nbsp;0]&nbsp;-&nbsp;center[0])</code></td><td>오른쪽 표현을 계산해 `angles` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cycle&nbsp;=&nbsp;values[np.argsort(angles,&nbsp;kind=&quot;stable&quot;)]</code></td><td>오른쪽 표현을 계산해 `cycle` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sums&nbsp;=&nbsp;cycle[:,&nbsp;0]&nbsp;+&nbsp;cycle[:,&nbsp;1]</code></td><td>오른쪽 표현을 계산해 `sums` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;minimum&nbsp;=&nbsp;float(sums.min())</code></td><td>오른쪽 표현을 계산해 `minimum` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;tied&nbsp;=&nbsp;np.flatnonzero(np.isclose(sums,&nbsp;minimum,&nbsp;rtol=0.0,&nbsp;atol=1e-5))</code></td><td>오른쪽 표현을 계산해 `tied` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;len(tied)&nbsp;==&nbsp;1:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;start&nbsp;=&nbsp;int(tied[0])</code></td><td>오른쪽 표현을 계산해 `start` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;else:</code></td><td>앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;start&nbsp;=&nbsp;int(min(tied,&nbsp;key=lambda&nbsp;index:&nbsp;(cycle[index,&nbsp;1],&nbsp;cycle[index,&nbsp;0])))</code></td><td>오른쪽 표현을 계산해 `start` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;ordered&nbsp;=&nbsp;np.roll(cycle,&nbsp;-start,&nbsp;axis=0).astype(np.float32)</code></td><td>오른쪽 표현을 계산해 `ordered` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;_polygon_area(ordered)&nbsp;&lt;=&nbsp;1.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;points&nbsp;form&nbsp;a&nbsp;degenerate&nbsp;quadrilateral&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;_is_strictly_convex(ordered):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;points&nbsp;must&nbsp;form&nbsp;a&nbsp;strictly&nbsp;convex&nbsp;quadrilateral&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ordered</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>def&nbsp;compute_output_size(ordered_points:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;Tuple[int,&nbsp;int]:</code></td><td>`compute_output_size`: 마주 보는 변 길이로 펼친 문서 크기를 계산하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Compute&nbsp;output&nbsp;width/height&nbsp;from&nbsp;the&nbsp;longest&nbsp;opposite&nbsp;side&nbsp;distances.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;points&nbsp;=&nbsp;order_points(ordered_points)</code></td><td>오른쪽 표현을 계산해 `points` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;top&nbsp;=&nbsp;np.linalg.norm(points[1]&nbsp;-&nbsp;points[0])</code></td><td>오른쪽 표현을 계산해 `top` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;bottom&nbsp;=&nbsp;np.linalg.norm(points[2]&nbsp;-&nbsp;points[3])</code></td><td>오른쪽 표현을 계산해 `bottom` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;right&nbsp;=&nbsp;np.linalg.norm(points[2]&nbsp;-&nbsp;points[1])</code></td><td>오른쪽 표현을 계산해 `right` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;left&nbsp;=&nbsp;np.linalg.norm(points[3]&nbsp;-&nbsp;points[0])</code></td><td>오른쪽 표현을 계산해 `left` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;width&nbsp;=&nbsp;int(round(max(top,&nbsp;bottom)))&nbsp;+&nbsp;1</code></td><td>오른쪽 표현을 계산해 `width` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;height&nbsp;=&nbsp;int(round(max(left,&nbsp;right)))&nbsp;+&nbsp;1</code></td><td>오른쪽 표현을 계산해 `height` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;width&nbsp;&lt;&nbsp;2&nbsp;or&nbsp;height&nbsp;&lt;&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;perspective&nbsp;output&nbsp;is&nbsp;too&nbsp;small:&nbsp;{}x{}&quot;.format(width,&nbsp;height))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;width,&nbsp;height</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>def&nbsp;warp_document(image:&nbsp;np.ndarray,&nbsp;points:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;Tuple[np.ndarray,&nbsp;np.ndarray]:</code></td><td>`warp_document`: 네 점의 투시 변환으로 정면 문서 이미지를 만드는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Rectify&nbsp;a&nbsp;document&nbsp;and&nbsp;return&nbsp;``(warped_image,&nbsp;ordered_points)``.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;ordered&nbsp;=&nbsp;order_points(points)</code></td><td>오른쪽 표현을 계산해 `ordered` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;width,&nbsp;height&nbsp;=&nbsp;compute_output_size(ordered)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;destination&nbsp;=&nbsp;np.array(</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[[0,&nbsp;0],&nbsp;[width&nbsp;-&nbsp;1,&nbsp;0],&nbsp;[width&nbsp;-&nbsp;1,&nbsp;height&nbsp;-&nbsp;1],&nbsp;[0,&nbsp;height&nbsp;-&nbsp;1]],</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;dtype=np.float32,</code></td><td>오른쪽 표현을 계산해 `dtype` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;matrix&nbsp;=&nbsp;cv2.getPerspectiveTransform(ordered,&nbsp;destination)</code></td><td>원본 네 점과 목적지 네 점 사이의 3×3 투시 행렬을 계산합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;np.isfinite(matrix).all():</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;perspective&nbsp;transform&nbsp;matrix&nbsp;is&nbsp;not&nbsp;finite&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;warped&nbsp;=&nbsp;cv2.warpPerspective(image,&nbsp;matrix,&nbsp;(width,&nbsp;height))</code></td><td>계산된 행렬로 실제 픽셀을 새 직사각형 좌표에 재배치합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;warped&nbsp;is&nbsp;None&nbsp;or&nbsp;warped.size&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;perspective&nbsp;transform&nbsp;produced&nbsp;an&nbsp;empty&nbsp;image&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;warped,&nbsp;ordered</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 10/18. `src/document_scanner/postprocessing.py`

- **역할:** 최종 스캔 강화
- **왜 존재하는가:** 지역 Gaussian 임계값으로 흑백 스캔본 생성
- **상호작용:** pipeline
- **가져오는 모듈:** `cv2`, `numpy`, `.image_io`, `.preprocessing`
- **주요 정의:** `adaptive_threshold`
- **원본 줄 수:** 35

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Adaptive&nbsp;thresholding&nbsp;and&nbsp;scan&nbsp;enhancement&nbsp;operations.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;validate_image</code></td><td>`.image_io` 모듈에서 `validate_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>from&nbsp;.preprocessing&nbsp;import&nbsp;to_grayscale</code></td><td>`.preprocessing` 모듈에서 `to_grayscale` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>def&nbsp;adaptive_threshold(image:&nbsp;np.ndarray,&nbsp;block_size:&nbsp;int,&nbsp;c_value:&nbsp;float)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`adaptive_threshold`: 지역 밝기에 따라 흑백 스캔본을 만드는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Create&nbsp;a&nbsp;binary&nbsp;scan&nbsp;using&nbsp;local&nbsp;Gaussian-weighted&nbsp;thresholds.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(block_size,&nbsp;int)&nbsp;or&nbsp;isinstance(block_size,&nbsp;bool):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;adaptive&nbsp;block&nbsp;size&nbsp;must&nbsp;be&nbsp;an&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;block_size&nbsp;&lt;&nbsp;3&nbsp;or&nbsp;block_size&nbsp;%&nbsp;2&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;adaptive&nbsp;block&nbsp;size&nbsp;must&nbsp;be&nbsp;an&nbsp;odd&nbsp;integer&nbsp;&gt;=&nbsp;3&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(c_value,&nbsp;(int,&nbsp;float))&nbsp;or&nbsp;isinstance(c_value,&nbsp;bool):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;adaptive&nbsp;C&nbsp;must&nbsp;be&nbsp;numeric&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;to_grayscale(image)</code></td><td>오른쪽 표현을 계산해 `gray` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;block_size&nbsp;&gt;&nbsp;min(gray.shape):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;adaptive&nbsp;block&nbsp;size&nbsp;{}&nbsp;exceeds&nbsp;the&nbsp;smaller&nbsp;image&nbsp;dimension&nbsp;{}&quot;.format(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;block_size,&nbsp;min(gray.shape)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.adaptiveThreshold(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;maxValue=255,</code></td><td>오른쪽 표현을 계산해 `maxValue` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,</code></td><td>오른쪽 표현을 계산해 `adaptiveMethod` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;thresholdType=cv2.THRESH_BINARY,</code></td><td>오른쪽 표현을 계산해 `thresholdType` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blockSize=block_size,</code></td><td>오른쪽 표현을 계산해 `blockSize` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;C=float(c_value),</code></td><td>파일 전체에서 공유할 상수 `C`의 값을 정의합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 11/18. `src/document_scanner/pipeline.py`

- **역할:** 핵심 오케스트레이터
- **왜 존재하는가:** 입출력·전처리·검출·기하·후처리를 하나의 ScanResult로 조립
- **상호작용:** CLI, GUI, 평가, 웹캠
- **가져오는 모듈:** `json`, `pathlib`, `typing`, `cv2`, `numpy`, `.config`, `.detection`, `.geometry`, `.image_io`, `.models`, `.postprocessing`, `.preprocessing`
- **주요 정의:** `scan_image`, `scan_path`, `save_scan_result`
- **원본 줄 수:** 124

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Orchestration&nbsp;for&nbsp;document&nbsp;detection,&nbsp;rectification,&nbsp;and&nbsp;enhancement.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;json</code></td><td>`json` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Dict</code></td><td>`typing` 모듈에서 `Dict` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>from&nbsp;.detection&nbsp;import&nbsp;draw_document_overlay,&nbsp;find_document_candidate</code></td><td>`.detection` 모듈에서 `draw_document_overlay, find_document_candidate` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>from&nbsp;.geometry&nbsp;import&nbsp;order_points,&nbsp;warp_document</code></td><td>`.geometry` 모듈에서 `order_points, warp_document` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;load_image,&nbsp;save_image,&nbsp;validate_image</code></td><td>`.image_io` 모듈에서 `load_image, save_image, validate_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>from&nbsp;.models&nbsp;import&nbsp;PipelineStages,&nbsp;ScanResult,&nbsp;ScanStatus</code></td><td>`.models` 모듈에서 `PipelineStages, ScanResult, ScanStatus` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>from&nbsp;.postprocessing&nbsp;import&nbsp;adaptive_threshold</code></td><td>`.postprocessing` 모듈에서 `adaptive_threshold` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>from&nbsp;.preprocessing&nbsp;import&nbsp;preprocess_image</code></td><td>`.preprocessing` 모듈에서 `preprocess_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>def&nbsp;scan_image(image:&nbsp;np.ndarray,&nbsp;config:&nbsp;ScannerConfig)&nbsp;-&gt;&nbsp;ScanResult:</code></td><td>`scan_image`: 메모리의 한 이미지를 전체 파이프라인으로 처리하는 핵심 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Run&nbsp;the&nbsp;complete&nbsp;rule-based&nbsp;scan&nbsp;pipeline&nbsp;on&nbsp;an&nbsp;in-memory&nbsp;image.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config.validate()</code></td><td>중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;preprocessed&nbsp;=&nbsp;preprocess_image(image,&nbsp;config)</code></td><td>오른쪽 표현을 계산해 `preprocessed` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;ValueError&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ScanResult(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;status=ScanStatus.INVALID_INPUT,</code></td><td>오른쪽 표현을 계산해 `status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages=PipelineStages(original=None),</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;message=str(exc),</code></td><td>오른쪽 표현을 계산해 `message` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;cv2.error&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ScanResult(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;status=ScanStatus.PROCESSING_ERROR,</code></td><td>오른쪽 표현을 계산해 `status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages=PipelineStages(original=image.copy()),</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;message=&quot;OpenCV&nbsp;preprocessing&nbsp;error:&nbsp;{}&quot;.format(exc),</code></td><td>오른쪽 표현을 계산해 `message` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;stages&nbsp;=&nbsp;PipelineStages(</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;original=preprocessed.original,</code></td><td>오른쪽 표현을 계산해 `original` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;grayscale=preprocessed.grayscale,</code></td><td>오른쪽 표현을 계산해 `grayscale` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blurred=preprocessed.blurred,</code></td><td>오른쪽 표현을 계산해 `blurred` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;edges=preprocessed.edges,</code></td><td>오른쪽 표현을 계산해 `edges` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;candidate&nbsp;=&nbsp;find_document_candidate(</code></td><td>오른쪽 표현을 계산해 `candidate` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;preprocessed.edges,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;min_area_ratio=config.min_contour_area_ratio,</code></td><td>오른쪽 표현을 계산해 `min_area_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;epsilon_ratio=config.polygon_epsilon_ratio,</code></td><td>오른쪽 표현을 계산해 `epsilon_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;candidate&nbsp;is&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages.contour_overlay&nbsp;=&nbsp;draw_document_overlay(preprocessed.original,&nbsp;None)</code></td><td>오른쪽 표현을 계산해 `stages.contour_overlay` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ScanResult(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;status=ScanStatus.DOCUMENT_NOT_FOUND,</code></td><td>오른쪽 표현을 계산해 `status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages=stages,</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;message=&quot;no&nbsp;convex&nbsp;four-corner&nbsp;contour&nbsp;passed&nbsp;the&nbsp;area&nbsp;threshold&quot;,</code></td><td>오른쪽 표현을 계산해 `message` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ordered&nbsp;=&nbsp;order_points(candidate.corners)</code></td><td>오른쪽 표현을 계산해 `ordered` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages.contour_overlay&nbsp;=&nbsp;draw_document_overlay(preprocessed.original,&nbsp;ordered)</code></td><td>오른쪽 표현을 계산해 `stages.contour_overlay` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages.warped,&nbsp;ordered&nbsp;=&nbsp;warp_document(preprocessed.original,&nbsp;ordered)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages.final&nbsp;=&nbsp;adaptive_threshold(</code></td><td>오른쪽 표현을 계산해 `stages.final` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages.warped,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;block_size=config.adaptive_block_size,</code></td><td>오른쪽 표현을 계산해 `block_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;c_value=config.adaptive_c,</code></td><td>오른쪽 표현을 계산해 `c_value` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ScanResult(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;status=ScanStatus.SUCCESS,</code></td><td>오른쪽 표현을 계산해 `status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages=stages,</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;corners=ordered,</code></td><td>오른쪽 표현을 계산해 `corners` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;message=&quot;document&nbsp;detected&nbsp;(area&nbsp;ratio&nbsp;{:.3f})&quot;.format(candidate.area_ratio),</code></td><td>오른쪽 표현을 계산해 `message` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(ValueError,&nbsp;RuntimeError,&nbsp;cv2.error)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ScanResult(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;status=ScanStatus.PROCESSING_ERROR,</code></td><td>오른쪽 표현을 계산해 `status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages=stages,</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;message=str(exc),</code></td><td>오른쪽 표현을 계산해 `message` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>def&nbsp;scan_path(path:&nbsp;Path,&nbsp;config:&nbsp;ScannerConfig)&nbsp;-&gt;&nbsp;ScanResult:</code></td><td>`scan_path`: 파일을 읽은 뒤 scan_image에 넘기는 경로용 어댑터를 정의하기 시작합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Load&nbsp;a&nbsp;path&nbsp;and&nbsp;return&nbsp;a&nbsp;structured&nbsp;result&nbsp;instead&nbsp;of&nbsp;raising.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;load_image(path)</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;ValueError&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ScanResult(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;status=ScanStatus.INVALID_INPUT,</code></td><td>오른쪽 표현을 계산해 `status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages=PipelineStages(original=None),</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;message=str(exc),</code></td><td>오른쪽 표현을 계산해 `message` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;scan_image(image,&nbsp;config)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>def&nbsp;save_scan_result(result:&nbsp;ScanResult,&nbsp;output_dir:&nbsp;Path)&nbsp;-&gt;&nbsp;Dict[str,&nbsp;Path]:</code></td><td>`save_scan_result`: 가능한 모든 단계 이미지와 상태 JSON을 저장하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Save&nbsp;every&nbsp;available&nbsp;stage&nbsp;plus&nbsp;a&nbsp;JSON&nbsp;status&nbsp;record.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir&nbsp;=&nbsp;Path(output_dir)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir.mkdir(parents=True,&nbsp;exist_ok=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;stage_values&nbsp;=&nbsp;(</code></td><td>오른쪽 표현을 계산해 `stage_values` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(&quot;original&quot;,&nbsp;&quot;01_original.png&quot;,&nbsp;result.stages.original),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(&quot;grayscale&quot;,&nbsp;&quot;02_grayscale.png&quot;,&nbsp;result.stages.grayscale),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(&quot;blurred&quot;,&nbsp;&quot;03_blurred.png&quot;,&nbsp;result.stages.blurred),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(&quot;edges&quot;,&nbsp;&quot;04_edges.png&quot;,&nbsp;result.stages.edges),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(&quot;contour_overlay&quot;,&nbsp;&quot;05_contour_overlay.png&quot;,&nbsp;result.stages.contour_overlay),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(&quot;warped&quot;,&nbsp;&quot;06_warped.png&quot;,&nbsp;result.stages.warped),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(&quot;final&quot;,&nbsp;&quot;07_final.png&quot;,&nbsp;result.stages.final),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;paths:&nbsp;Dict[str,&nbsp;Path]&nbsp;=&nbsp;{}</code></td><td>오른쪽 표현을 계산해 `paths` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;stage_name,&nbsp;filename,&nbsp;image&nbsp;in&nbsp;stage_values:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;paths[stage_name]&nbsp;=&nbsp;save_image(output_dir&nbsp;/&nbsp;filename,&nbsp;image)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;status_path&nbsp;=&nbsp;output_dir&nbsp;/&nbsp;&quot;result.json&quot;</code></td><td>오른쪽 표현을 계산해 `status_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;status&quot;:&nbsp;result.status.value,</code></td><td>딕셔너리의 &quot;status&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;message&quot;:&nbsp;result.message,</code></td><td>딕셔너리의 &quot;message&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;corners&quot;:&nbsp;result.corners.tolist()&nbsp;if&nbsp;result.corners&nbsp;is&nbsp;not&nbsp;None&nbsp;else&nbsp;None,</code></td><td>딕셔너리의 &quot;corners&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;stages&quot;:&nbsp;{name:&nbsp;str(path.name)&nbsp;for&nbsp;name,&nbsp;path&nbsp;in&nbsp;paths.items()},</code></td><td>딕셔너리의 &quot;stages&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;status_path.open(&quot;w&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;json.dump(payload,&nbsp;stream,&nbsp;ensure_ascii=False,&nbsp;indent=2)</code></td><td>Python 자료구조를 사람이 읽을 수 있는 JSON 파일로 기록합니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;paths[&quot;result&quot;]&nbsp;=&nbsp;status_path</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;paths</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 12/18. `src/document_scanner/cli.py`

- **역할:** 명령행 라우터
- **왜 존재하는가:** 사용자 옵션을 파싱하고 요청한 기능 모듈로 실행을 분기
- **상호작용:** 패키지 실행의 최상위 진입점
- **가져오는 모듈:** `argparse`, `importlib.util`, `platform`, `sys`, `pathlib`, `typing`, `.dataset`
- **주요 정의:** `build_parser`, `check_setup`, `main`
- **원본 줄 수:** 457

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Command-line&nbsp;entry&nbsp;point&nbsp;for&nbsp;setup&nbsp;inspection&nbsp;and&nbsp;future&nbsp;scanner&nbsp;commands.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;argparse</code></td><td>`argparse` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;importlib.util</code></td><td>`importlib.util` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;platform</code></td><td>`platform` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;sys</code></td><td>`sys` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Optional,&nbsp;Sequence</code></td><td>`typing` 모듈에서 `Optional, Sequence` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>from&nbsp;.&nbsp;import&nbsp;__version__</code></td><td>`.` 모듈에서 `__version__` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>from&nbsp;.dataset&nbsp;import&nbsp;validate_metadata</code></td><td>`.dataset` 모듈에서 `validate_metadata` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>PROJECT_ROOT&nbsp;=&nbsp;Path(__file__).resolve().parents[2]</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>DEFAULT_DATASET_DIR&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;cv19_test_images&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_DATASET_DIR`의 값을 정의합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>DEFAULT_METADATA_PATH&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;data&quot;&nbsp;/&nbsp;&quot;metadata&quot;&nbsp;/&nbsp;&quot;dataset.json&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_METADATA_PATH`의 값을 정의합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>DEFAULT_EDA_OUTPUT&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;outputs&quot;&nbsp;/&nbsp;&quot;eda&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_EDA_OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>DEFAULT_PREPROCESS_OUTPUT&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;outputs&quot;&nbsp;/&nbsp;&quot;preprocessing&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_PREPROCESS_OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>DEFAULT_SCAN_OUTPUT&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;outputs&quot;&nbsp;/&nbsp;&quot;scans&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_SCAN_OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>DEFAULT_GUI_OUTPUT&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;outputs&quot;&nbsp;/&nbsp;&quot;saved_scans&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_GUI_OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>DEFAULT_EVALUATION_OUTPUT&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;outputs&quot;&nbsp;/&nbsp;&quot;evaluation&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_EVALUATION_OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>DEFAULT_LABELS_PATH&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;data&quot;&nbsp;/&nbsp;&quot;metadata&quot;&nbsp;/&nbsp;&quot;evaluation_labels.json&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_LABELS_PATH`의 값을 정의합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>DEFAULT_EXPERIMENT_PATH&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;data&quot;&nbsp;/&nbsp;&quot;metadata&quot;&nbsp;/&nbsp;&quot;tuning_experiments.json&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_EXPERIMENT_PATH`의 값을 정의합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>DEFAULT_EXPERIMENT_OUTPUT&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;outputs&quot;&nbsp;/&nbsp;&quot;parameter_experiments&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_EXPERIMENT_OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>DEFAULT_BENCHMARK_OUTPUT&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;outputs&quot;&nbsp;/&nbsp;&quot;benchmarks&quot;&nbsp;/&nbsp;&quot;convolution_benchmark.json&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_BENCHMARK_OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>DEFAULT_WEBCAM_OUTPUT&nbsp;=&nbsp;PROJECT_ROOT&nbsp;/&nbsp;&quot;outputs&quot;&nbsp;/&nbsp;&quot;webcam_scans&quot;</code></td><td>파일 전체에서 공유할 상수 `DEFAULT_WEBCAM_OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>def&nbsp;build_parser()&nbsp;-&gt;&nbsp;argparse.ArgumentParser:</code></td><td>`build_parser`: CLI 옵션과 도움말을 정의하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser&nbsp;=&nbsp;argparse.ArgumentParser(</code></td><td>오른쪽 표현을 계산해 `parser` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;prog=&quot;document-scanner&quot;,</code></td><td>오른쪽 표현을 계산해 `prog` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;description=&quot;OpenCV&nbsp;document&nbsp;scanner&nbsp;with&nbsp;headless&nbsp;and&nbsp;interactive&nbsp;modes&quot;,</code></td><td>오른쪽 표현을 계산해 `description` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(&quot;--version&quot;,&nbsp;action=&quot;version&quot;,&nbsp;version=__version__)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions&nbsp;=&nbsp;parser.add_mutually_exclusive_group()</code></td><td>오른쪽 표현을 계산해 `actions` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--check-setup&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;action=&quot;store_true&quot;,</code></td><td>오른쪽 표현을 계산해 `action` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;check&nbsp;Python,&nbsp;required&nbsp;dependencies,&nbsp;and&nbsp;the&nbsp;20-image&nbsp;dataset&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--validate-dataset&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;action=&quot;store_true&quot;,</code></td><td>오른쪽 표현을 계산해 `action` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;validate&nbsp;metadata,&nbsp;files,&nbsp;counts,&nbsp;dimensions,&nbsp;and&nbsp;duplicates&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--run-eda&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;action=&quot;store_true&quot;,</code></td><td>오른쪽 표현을 계산해 `action` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;analyze&nbsp;all&nbsp;metadata&nbsp;images&nbsp;and&nbsp;write&nbsp;tables&nbsp;and&nbsp;plots&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--preprocess-image&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;metavar=&quot;PATH&quot;,</code></td><td>오른쪽 표현을 계산해 `metavar` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;run&nbsp;grayscale,&nbsp;Gaussian&nbsp;blur,&nbsp;and&nbsp;Canny&nbsp;and&nbsp;save&nbsp;all&nbsp;stages&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--scan-image&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;metavar=&quot;PATH&quot;,</code></td><td>오른쪽 표현을 계산해 `metavar` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;detect,&nbsp;rectify,&nbsp;enhance,&nbsp;and&nbsp;save&nbsp;a&nbsp;document&nbsp;plus&nbsp;all&nbsp;stages&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--gui-image&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;metavar=&quot;PATH&quot;,</code></td><td>오른쪽 표현을 계산해 `metavar` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;open&nbsp;the&nbsp;interactive&nbsp;desktop&nbsp;scanner&nbsp;for&nbsp;one&nbsp;image&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--evaluate-dataset&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;action=&quot;store_true&quot;,</code></td><td>오른쪽 표현을 계산해 `action` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;run&nbsp;all&nbsp;20&nbsp;images&nbsp;and&nbsp;merge&nbsp;human&nbsp;review&nbsp;labels&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--run-parameter-experiments&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;action=&quot;store_true&quot;,</code></td><td>오른쪽 표현을 계산해 `action` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;compare&nbsp;declared&nbsp;default/tuned&nbsp;parameter&nbsp;cases&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--benchmark-convolution&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;metavar=&quot;IMAGE&quot;,</code></td><td>오른쪽 표현을 계산해 `metavar` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;compare&nbsp;NumPy&nbsp;loop/vectorized&nbsp;Gaussian&nbsp;blur&nbsp;with&nbsp;OpenCV&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--export-pdf&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;metavar=&quot;OUTPUT.pdf&quot;,</code></td><td>오른쪽 표현을 계산해 `metavar` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;export&nbsp;--pdf-images&nbsp;to&nbsp;a&nbsp;single&nbsp;or&nbsp;multipage&nbsp;PDF&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;actions.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--webcam&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;action=&quot;store_true&quot;,</code></td><td>오른쪽 표현을 계산해 `action` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;open&nbsp;real-time&nbsp;camera&nbsp;preview;&nbsp;S&nbsp;saves&nbsp;and&nbsp;Q/ESC&nbsp;exits&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--metadata&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_METADATA_PATH,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;metadata&nbsp;JSON&nbsp;used&nbsp;with&nbsp;--validate-dataset&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--eda-output&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_EDA_OUTPUT,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;output&nbsp;directory&nbsp;used&nbsp;with&nbsp;--run-eda&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--preprocess-output&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_PREPROCESS_OUTPUT,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;base&nbsp;output&nbsp;directory&nbsp;used&nbsp;with&nbsp;--preprocess-image&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(&quot;--blur-kernel&quot;,&nbsp;type=int,&nbsp;default=5,&nbsp;help=&quot;positive&nbsp;odd&nbsp;Gaussian&nbsp;kernel&nbsp;size&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(&quot;--canny-low&quot;,&nbsp;type=int,&nbsp;default=50,&nbsp;help=&quot;Canny&nbsp;low&nbsp;threshold&nbsp;(0-254)&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(&quot;--canny-high&quot;,&nbsp;type=int,&nbsp;default=150,&nbsp;help=&quot;Canny&nbsp;high&nbsp;threshold&nbsp;(1-255)&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--scan-output&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_SCAN_OUTPUT,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;base&nbsp;output&nbsp;directory&nbsp;used&nbsp;with&nbsp;--scan-image&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--min-area-ratio&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=float,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=0.10,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;minimum&nbsp;contour&nbsp;area&nbsp;divided&nbsp;by&nbsp;image&nbsp;area&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--epsilon-ratio&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">131</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=float,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">132</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=0.03,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">133</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;approxPolyDP&nbsp;epsilon&nbsp;divided&nbsp;by&nbsp;contour&nbsp;perimeter&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">134</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">135</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">136</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--adaptive-block-size&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">137</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=int,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">138</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=21,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">139</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;odd&nbsp;local&nbsp;threshold&nbsp;block&nbsp;size&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">140</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">141</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">142</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--adaptive-c&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">143</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=float,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">144</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=10.0,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">145</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;constant&nbsp;subtracted&nbsp;from&nbsp;the&nbsp;adaptive&nbsp;local&nbsp;threshold&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">146</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">147</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">148</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--gui-output&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">149</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">150</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_GUI_OUTPUT,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">151</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;collision-free&nbsp;final&nbsp;scan&nbsp;directory&nbsp;used&nbsp;with&nbsp;--gui-image&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">152</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">153</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">154</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--evaluation-output&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">155</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">156</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_EVALUATION_OUTPUT,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">157</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;batch&nbsp;evaluation&nbsp;output&nbsp;directory&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">158</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">159</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">160</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--evaluation-labels&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">161</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">162</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_LABELS_PATH,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">163</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;human&nbsp;review&nbsp;label&nbsp;JSON;&nbsp;absent&nbsp;means&nbsp;unreviewed&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">164</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">165</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">166</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--experiment-spec&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">167</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">168</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_EXPERIMENT_PATH,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">169</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;parameter&nbsp;experiment&nbsp;specification&nbsp;JSON&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">170</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">171</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">172</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--experiment-output&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">173</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">174</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_EXPERIMENT_OUTPUT,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">175</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;parameter&nbsp;experiment&nbsp;output&nbsp;directory&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">176</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">177</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">178</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--benchmark-output&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">179</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">180</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_BENCHMARK_OUTPUT,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">181</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;JSON&nbsp;output&nbsp;used&nbsp;with&nbsp;--benchmark-convolution&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">182</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">183</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">184</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--benchmark-repeats&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">185</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=int,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">186</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=3,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">187</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;timed&nbsp;repetitions&nbsp;for&nbsp;each&nbsp;convolution&nbsp;implementation&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">188</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">189</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">190</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--benchmark-max-dimension&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">191</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=int,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">192</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=256,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">193</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;largest&nbsp;benchmark&nbsp;image&nbsp;dimension&nbsp;(loop&nbsp;implementation&nbsp;is&nbsp;intentionally&nbsp;slow)&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">194</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">195</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">196</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--pdf-images&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">197</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">198</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;nargs=&quot;+&quot;,</code></td><td>오른쪽 표현을 계산해 `nargs` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">199</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;processed&nbsp;PNG/JPG&nbsp;paths&nbsp;used&nbsp;with&nbsp;--export-pdf&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">200</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">201</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">202</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--pdf-orientation&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">203</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;choices=(&quot;auto&quot;,&nbsp;&quot;portrait&quot;,&nbsp;&quot;landscape&quot;),</code></td><td>오른쪽 표현을 계산해 `choices` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">204</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=&quot;auto&quot;,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">205</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;PDF&nbsp;page&nbsp;orientation;&nbsp;auto&nbsp;follows&nbsp;each&nbsp;image&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">206</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">207</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(&quot;--pdf-margin-mm&quot;,&nbsp;type=float,&nbsp;default=10.0,&nbsp;help=&quot;PDF&nbsp;page&nbsp;margin&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">208</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(&quot;--pdf-dpi&quot;,&nbsp;type=int,&nbsp;default=150,&nbsp;help=&quot;PDF&nbsp;raster&nbsp;page&nbsp;resolution&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">209</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(&quot;--camera-index&quot;,&nbsp;type=int,&nbsp;default=0,&nbsp;help=&quot;camera&nbsp;device&nbsp;index&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">210</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.add_argument(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">211</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;--webcam-output&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">212</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;type=Path,</code></td><td>오른쪽 표현을 계산해 `type` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">213</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default=DEFAULT_WEBCAM_OUTPUT,</code></td><td>오른쪽 표현을 계산해 `default` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">214</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help=&quot;collision-free&nbsp;scan&nbsp;directory&nbsp;used&nbsp;by&nbsp;webcam&nbsp;mode&quot;,</code></td><td>오른쪽 표현을 계산해 `help` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">215</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">216</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;parser</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">217</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">218</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">219</td><td class="code"><code>def&nbsp;check_setup(dataset_dir:&nbsp;Path&nbsp;=&nbsp;DEFAULT_DATASET_DIR)&nbsp;-&gt;&nbsp;bool:</code></td><td>`check_setup`: Python·의존성·20장 데이터 존재를 점검하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">220</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Print&nbsp;setup&nbsp;status&nbsp;and&nbsp;return&nbsp;whether&nbsp;all&nbsp;Phase&nbsp;00&nbsp;prerequisites&nbsp;exist.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">221</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">222</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;python_ok&nbsp;=&nbsp;sys.version_info&nbsp;&gt;=&nbsp;(3,&nbsp;8)</code></td><td>오른쪽 표현을 계산해 `python_ok` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">223</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;numpy_ok&nbsp;=&nbsp;importlib.util.find_spec(&quot;numpy&quot;)&nbsp;is&nbsp;not&nbsp;None</code></td><td>오른쪽 표현을 계산해 `numpy_ok` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">224</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;opencv_ok&nbsp;=&nbsp;importlib.util.find_spec(&quot;cv2&quot;)&nbsp;is&nbsp;not&nbsp;None</code></td><td>오른쪽 표현을 계산해 `opencv_ok` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">225</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_count&nbsp;=&nbsp;0</code></td><td>오른쪽 표현을 계산해 `image_count` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">226</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;dataset_dir.is_dir():</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">227</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;extensions&nbsp;=&nbsp;{&quot;.jpg&quot;,&nbsp;&quot;.jpeg&quot;,&nbsp;&quot;.png&quot;}</code></td><td>오른쪽 표현을 계산해 `extensions` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">228</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_count&nbsp;=&nbsp;sum(</code></td><td>오른쪽 표현을 계산해 `image_count` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">229</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">230</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;path&nbsp;in&nbsp;dataset_dir.iterdir()</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">231</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;path.is_file()&nbsp;and&nbsp;path.suffix.lower()&nbsp;in&nbsp;extensions</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">232</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">233</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;dataset_ok&nbsp;=&nbsp;image_count&nbsp;==&nbsp;20</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">234</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">235</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Document&nbsp;scanner&nbsp;setup&quot;)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">236</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Python&nbsp;{}:&nbsp;{}&quot;.format(platform.python_version(),&nbsp;&quot;OK&quot;&nbsp;if&nbsp;python_ok&nbsp;else&nbsp;&quot;FAIL&quot;))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">237</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;NumPy:&nbsp;{}&quot;.format(&quot;OK&quot;&nbsp;if&nbsp;numpy_ok&nbsp;else&nbsp;&quot;MISSING&quot;))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">238</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;OpenCV:&nbsp;{}&quot;.format(&quot;OK&quot;&nbsp;if&nbsp;opencv_ok&nbsp;else&nbsp;&quot;MISSING&quot;))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">239</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Dataset:&nbsp;{}&nbsp;images&nbsp;at&nbsp;{}&nbsp;({})&quot;.format(</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">240</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_count,&nbsp;dataset_dir,&nbsp;&quot;OK&quot;&nbsp;if&nbsp;dataset_ok&nbsp;else&nbsp;&quot;EXPECTED&nbsp;20&quot;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">241</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;))</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">242</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;python_ok&nbsp;and&nbsp;numpy_ok&nbsp;and&nbsp;opencv_ok&nbsp;and&nbsp;dataset_ok</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">243</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">244</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">245</td><td class="code"><code>def&nbsp;main(argv:&nbsp;Optional[Sequence[str]]&nbsp;=&nbsp;None)&nbsp;-&gt;&nbsp;int:</code></td><td>`main`: CLI 인자를 해석해 해당 기능으로 분기하는 최상위 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">246</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser&nbsp;=&nbsp;build_parser()</code></td><td>오른쪽 표현을 계산해 `parser` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">247</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;args&nbsp;=&nbsp;parser.parse_args(argv)</code></td><td>오른쪽 표현을 계산해 `args` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">248</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.check_setup:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">249</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0&nbsp;if&nbsp;check_setup()&nbsp;else&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">250</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.validate_dataset:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">251</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report&nbsp;=&nbsp;validate_metadata(args.metadata,&nbsp;PROJECT_ROOT)</code></td><td>오른쪽 표현을 계산해 `report` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">252</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(report.format_text())</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">253</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0&nbsp;if&nbsp;report.is_valid&nbsp;else&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">254</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.run_eda:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">255</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.eda&nbsp;import&nbsp;run_eda</code></td><td>`.eda` 모듈에서 `run_eda` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">256</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">257</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">258</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary&nbsp;=&nbsp;run_eda(args.metadata,&nbsp;PROJECT_ROOT,&nbsp;args.eda_output)</code></td><td>오른쪽 표현을 계산해 `summary` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">259</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;ValueError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">260</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;EDA&nbsp;failed:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">261</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">262</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;EDA&nbsp;complete:&nbsp;{}&nbsp;images&nbsp;-&gt;&nbsp;{}&quot;.format(summary[&quot;image_count&quot;],&nbsp;args.eda_output))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">263</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">264</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.preprocess_image:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">265</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">266</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.preprocessing&nbsp;import&nbsp;preprocess_path,&nbsp;save_debug_stages</code></td><td>`.preprocessing` 모듈에서 `preprocess_path, save_debug_stages` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">267</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">268</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config&nbsp;=&nbsp;ScannerConfig(</code></td><td>오른쪽 표현을 계산해 `config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">269</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blur_kernel=args.blur_kernel,</code></td><td>오른쪽 표현을 계산해 `blur_kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">270</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_low=args.canny_low,</code></td><td>오른쪽 표현을 계산해 `canny_low` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">271</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_high=args.canny_high,</code></td><td>오른쪽 표현을 계산해 `canny_high` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">272</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">273</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;run_dir&nbsp;=&nbsp;args.preprocess_output&nbsp;/&nbsp;args.preprocess_image.stem</code></td><td>오른쪽 표현을 계산해 `run_dir` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">274</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">275</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;preprocess_path(args.preprocess_image,&nbsp;config)</code></td><td>오른쪽 표현을 계산해 `result` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">276</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;paths&nbsp;=&nbsp;save_debug_stages(result,&nbsp;run_dir)</code></td><td>오른쪽 표현을 계산해 `paths` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">277</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;ValueError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">278</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Preprocessing&nbsp;failed:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">279</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">280</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Preprocessing&nbsp;complete&quot;)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">281</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Parameters:&nbsp;blur={},&nbsp;canny=({},&nbsp;{})&quot;.format(</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">282</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config.blur_kernel,&nbsp;config.canny_low,&nbsp;config.canny_high</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">283</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;))</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">284</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;stage_name,&nbsp;path&nbsp;in&nbsp;paths.items():</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">285</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;{}:&nbsp;{}&quot;.format(stage_name,&nbsp;path))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">286</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">287</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.scan_image:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">288</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">289</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.models&nbsp;import&nbsp;ScanStatus</code></td><td>`.models` 모듈에서 `ScanStatus` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">290</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.pipeline&nbsp;import&nbsp;save_scan_result,&nbsp;scan_path</code></td><td>`.pipeline` 모듈에서 `save_scan_result, scan_path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">291</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">292</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config&nbsp;=&nbsp;ScannerConfig(</code></td><td>오른쪽 표현을 계산해 `config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">293</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blur_kernel=args.blur_kernel,</code></td><td>오른쪽 표현을 계산해 `blur_kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">294</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_low=args.canny_low,</code></td><td>오른쪽 표현을 계산해 `canny_low` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">295</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_high=args.canny_high,</code></td><td>오른쪽 표현을 계산해 `canny_high` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">296</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;min_contour_area_ratio=args.min_area_ratio,</code></td><td>오른쪽 표현을 계산해 `min_contour_area_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">297</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;polygon_epsilon_ratio=args.epsilon_ratio,</code></td><td>오른쪽 표현을 계산해 `polygon_epsilon_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">298</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_block_size=args.adaptive_block_size,</code></td><td>오른쪽 표현을 계산해 `adaptive_block_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">299</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_c=args.adaptive_c,</code></td><td>오른쪽 표현을 계산해 `adaptive_c` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">300</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">301</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;run_dir&nbsp;=&nbsp;args.scan_output&nbsp;/&nbsp;args.scan_image.stem</code></td><td>오른쪽 표현을 계산해 `run_dir` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">302</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;scan_path(args.scan_image,&nbsp;config)</code></td><td>경로 입력용 공통 파이프라인을 호출합니다.</td></tr>
<tr><td class="line">303</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">304</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;paths&nbsp;=&nbsp;save_scan_result(result,&nbsp;run_dir)</code></td><td>오른쪽 표현을 계산해 `paths` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">305</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;ValueError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">306</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Unable&nbsp;to&nbsp;save&nbsp;scan&nbsp;stages:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">307</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">308</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Scan&nbsp;status:&nbsp;{}&quot;.format(result.status.value))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">309</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Message:&nbsp;{}&quot;.format(result.message))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">310</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;stage_name,&nbsp;path&nbsp;in&nbsp;paths.items():</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">311</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;{}:&nbsp;{}&quot;.format(stage_name,&nbsp;path))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">312</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0&nbsp;if&nbsp;result.status&nbsp;==&nbsp;ScanStatus.SUCCESS&nbsp;else&nbsp;2</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">313</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.gui_image:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">314</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">315</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.gui&nbsp;import&nbsp;GuiUnavailableError,&nbsp;run_interactive_scanner</code></td><td>`.gui` 모듈에서 `GuiUnavailableError, run_interactive_scanner` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">316</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">317</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config&nbsp;=&nbsp;ScannerConfig(</code></td><td>오른쪽 표현을 계산해 `config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">318</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blur_kernel=args.blur_kernel,</code></td><td>오른쪽 표현을 계산해 `blur_kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">319</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_low=args.canny_low,</code></td><td>오른쪽 표현을 계산해 `canny_low` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">320</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_high=args.canny_high,</code></td><td>오른쪽 표현을 계산해 `canny_high` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">321</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;min_contour_area_ratio=args.min_area_ratio,</code></td><td>오른쪽 표현을 계산해 `min_contour_area_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">322</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;polygon_epsilon_ratio=args.epsilon_ratio,</code></td><td>오른쪽 표현을 계산해 `polygon_epsilon_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">323</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_block_size=args.adaptive_block_size,</code></td><td>오른쪽 표현을 계산해 `adaptive_block_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">324</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_c=args.adaptive_c,</code></td><td>오른쪽 표현을 계산해 `adaptive_c` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">325</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">326</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">327</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary&nbsp;=&nbsp;run_interactive_scanner(args.gui_image,&nbsp;config,&nbsp;args.gui_output)</code></td><td>오른쪽 표현을 계산해 `summary` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">328</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(GuiUnavailableError,&nbsp;OSError,&nbsp;ValueError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">329</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Interactive&nbsp;scanner&nbsp;failed:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">330</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">331</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Interactive&nbsp;scanner&nbsp;closed&quot;)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">332</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Recalculations:&nbsp;{}&quot;.format(summary.recalculation_count))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">333</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Last&nbsp;status:&nbsp;{}&quot;.format(summary.last_status.value))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">334</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;summary.saved_path&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">335</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Last&nbsp;saved&nbsp;scan:&nbsp;{}&quot;.format(summary.saved_path))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">336</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">337</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.evaluate_dataset:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">338</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">339</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.evaluation&nbsp;import&nbsp;run_batch_evaluation</code></td><td>`.evaluation` 모듈에서 `run_batch_evaluation` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">340</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">341</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config&nbsp;=&nbsp;ScannerConfig(</code></td><td>오른쪽 표현을 계산해 `config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">342</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blur_kernel=args.blur_kernel,</code></td><td>오른쪽 표현을 계산해 `blur_kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">343</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_low=args.canny_low,</code></td><td>오른쪽 표현을 계산해 `canny_low` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">344</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_high=args.canny_high,</code></td><td>오른쪽 표현을 계산해 `canny_high` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">345</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;min_contour_area_ratio=args.min_area_ratio,</code></td><td>오른쪽 표현을 계산해 `min_contour_area_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">346</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;polygon_epsilon_ratio=args.epsilon_ratio,</code></td><td>오른쪽 표현을 계산해 `polygon_epsilon_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">347</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_block_size=args.adaptive_block_size,</code></td><td>오른쪽 표현을 계산해 `adaptive_block_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">348</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_c=args.adaptive_c,</code></td><td>오른쪽 표현을 계산해 `adaptive_c` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">349</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">350</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">351</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;run_batch_evaluation(</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">352</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.metadata,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">353</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.evaluation_labels&nbsp;if&nbsp;args.evaluation_labels.is_file()&nbsp;else&nbsp;None,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">354</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;PROJECT_ROOT,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">355</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.evaluation_output,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">356</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">357</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">358</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;ValueError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">359</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Evaluation&nbsp;failed:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">360</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">361</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Evaluation&nbsp;complete:&nbsp;{}&nbsp;records&nbsp;-&gt;&nbsp;{}&quot;.format(len(payload[&quot;records&quot;]),&nbsp;args.evaluation_output))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">362</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;summary&nbsp;in&nbsp;payload[&quot;summaries&quot;]:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">363</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;{}/{}:&nbsp;reviewed={},&nbsp;success={},&nbsp;partial={},&nbsp;failure={},&nbsp;rate={}&quot;.format(</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">364</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary[&quot;dimension&quot;],&nbsp;summary[&quot;group&quot;],&nbsp;summary[&quot;reviewed_count&quot;],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">365</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary[&quot;success&quot;],&nbsp;summary[&quot;partial&quot;],&nbsp;summary[&quot;failure&quot;],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">366</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary[&quot;success_rate_percent&quot;],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">367</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;))</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">368</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">369</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.run_parameter_experiments:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">370</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.evaluation&nbsp;import&nbsp;run_parameter_experiments</code></td><td>`.evaluation` 모듈에서 `run_parameter_experiments` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">371</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">372</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">373</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;run_parameter_experiments(</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">374</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.metadata,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">375</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.experiment_spec,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">376</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;PROJECT_ROOT,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">377</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.experiment_output,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">378</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">379</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;ValueError,&nbsp;KeyError,&nbsp;TypeError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">380</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Parameter&nbsp;experiments&nbsp;failed:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">381</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">382</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Parameter&nbsp;experiments&nbsp;complete:&nbsp;{}&nbsp;cases&nbsp;-&gt;&nbsp;{}&quot;.format(</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">383</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;len(payload[&quot;cases&quot;]),&nbsp;args.experiment_output</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">384</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;))</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">385</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">386</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.benchmark_convolution:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">387</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.convolution&nbsp;import&nbsp;benchmark_gaussian_methods,&nbsp;save_benchmark</code></td><td>`.convolution` 모듈에서 `benchmark_gaussian_methods, save_benchmark` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">388</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.image_io&nbsp;import&nbsp;load_image</code></td><td>`.image_io` 모듈에서 `load_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">389</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">390</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">391</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;benchmark_gaussian_methods(</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">392</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;load_image(args.benchmark_convolution),</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">393</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;kernel_size=args.blur_kernel,</code></td><td>오른쪽 표현을 계산해 `kernel_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">394</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;repeats=args.benchmark_repeats,</code></td><td>오른쪽 표현을 계산해 `repeats` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">395</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;max_dimension=args.benchmark_max_dimension,</code></td><td>오른쪽 표현을 계산해 `max_dimension` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">396</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">397</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output_path&nbsp;=&nbsp;save_benchmark(payload,&nbsp;args.benchmark_output)</code></td><td>오른쪽 표현을 계산해 `output_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">398</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;ValueError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">399</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Convolution&nbsp;benchmark&nbsp;failed:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">400</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">401</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Convolution&nbsp;benchmark&nbsp;complete&nbsp;-&gt;&nbsp;{}&quot;.format(output_path))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">402</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;name,&nbsp;elapsed&nbsp;in&nbsp;payload[&quot;median_ms&quot;].items():</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">403</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;{}:&nbsp;{:.3f}&nbsp;ms&quot;.format(name,&nbsp;elapsed))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">404</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;OpenCV&nbsp;max&nbsp;absolute&nbsp;error:&nbsp;{}&quot;.format(</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">405</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload[&quot;agreement&quot;][&quot;opencv_max_absolute_error&quot;]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">406</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;))</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">407</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">408</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.export_pdf:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">409</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.pdf_export&nbsp;import&nbsp;export_images_to_pdf</code></td><td>`.pdf_export` 모듈에서 `export_images_to_pdf` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">410</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">411</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;args.pdf_images:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">412</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;PDF&nbsp;export&nbsp;failed:&nbsp;--pdf-images&nbsp;requires&nbsp;at&nbsp;least&nbsp;one&nbsp;path&quot;,&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">413</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">414</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">415</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output_path&nbsp;=&nbsp;export_images_to_pdf(</code></td><td>오른쪽 표현을 계산해 `output_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">416</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.pdf_images,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">417</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.export_pdf,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">418</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;orientation=args.pdf_orientation,</code></td><td>오른쪽 표현을 계산해 `orientation` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">419</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;margin_mm=args.pdf_margin_mm,</code></td><td>오른쪽 표현을 계산해 `margin_mm` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">420</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;dpi=args.pdf_dpi,</code></td><td>오른쪽 표현을 계산해 `dpi` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">421</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">422</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;RuntimeError,&nbsp;ValueError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">423</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;PDF&nbsp;export&nbsp;failed:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">424</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">425</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;PDF&nbsp;export&nbsp;complete:&nbsp;{}&nbsp;page(s)&nbsp;-&gt;&nbsp;{}&quot;.format(</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">426</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;len(args.pdf_images),&nbsp;output_path</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">427</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;))</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">428</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">429</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;args.webcam:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">430</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">431</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;.webcam&nbsp;import&nbsp;WebcamUnavailableError,&nbsp;run_webcam_scanner</code></td><td>`.webcam` 모듈에서 `WebcamUnavailableError, run_webcam_scanner` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">432</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">433</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config&nbsp;=&nbsp;ScannerConfig(</code></td><td>오른쪽 표현을 계산해 `config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">434</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blur_kernel=args.blur_kernel,</code></td><td>오른쪽 표현을 계산해 `blur_kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">435</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_low=args.canny_low,</code></td><td>오른쪽 표현을 계산해 `canny_low` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">436</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_high=args.canny_high,</code></td><td>오른쪽 표현을 계산해 `canny_high` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">437</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;min_contour_area_ratio=args.min_area_ratio,</code></td><td>오른쪽 표현을 계산해 `min_contour_area_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">438</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;polygon_epsilon_ratio=args.epsilon_ratio,</code></td><td>오른쪽 표현을 계산해 `polygon_epsilon_ratio` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">439</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_block_size=args.adaptive_block_size,</code></td><td>오른쪽 표현을 계산해 `adaptive_block_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">440</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_c=args.adaptive_c,</code></td><td>오른쪽 표현을 계산해 `adaptive_c` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">441</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">442</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">443</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary&nbsp;=&nbsp;run_webcam_scanner(</code></td><td>오른쪽 표현을 계산해 `summary` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">444</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.camera_index,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">445</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">446</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;args.webcam_output,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">447</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">448</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;(OSError,&nbsp;ValueError,&nbsp;WebcamUnavailableError)&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">449</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Webcam&nbsp;scanner&nbsp;failed:&nbsp;{}&quot;.format(exc),&nbsp;file=sys.stderr)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">450</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;1</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">451</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Webcam&nbsp;scanner&nbsp;closed&quot;)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">452</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Frames:&nbsp;{}&quot;.format(summary.frames_processed))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">453</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;-&nbsp;Captures:&nbsp;{}&quot;.format(summary.captures_saved))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">454</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">455</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parser.print_help()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">456</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">457</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 13/18. `src/document_scanner/eda.py`

- **역할:** 탐색적 데이터 분석
- **왜 존재하는가:** 밝기 통계와 히스토그램을 계산하고 CSV/JSON/그래프 생성
- **상호작용:** CLI
- **가져오는 모듈:** `collections`, `csv`, `json`, `os`, `pathlib`, `typing`, `cv2`, `numpy`, `matplotlib`, `matplotlib`, `.dataset`, `.image_io`
- **주요 정의:** `to_grayscale`, `compute_statistics`, `analyze_record`, `aggregate_statistics`, `average_histograms`, `_write_csv`, `_plot_single_histogram`, `_plot_group_histograms`, `_plot_brightness_boxplot`, `run_eda`
- **원본 줄 수:** 280

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Reproducible&nbsp;exploratory&nbsp;analysis&nbsp;for&nbsp;the&nbsp;document&nbsp;image&nbsp;dataset.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;collections&nbsp;import&nbsp;defaultdict</code></td><td>`collections` 모듈에서 `defaultdict` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;csv</code></td><td>`csv` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;json</code></td><td>`json` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;os</code></td><td>`os` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Any,&nbsp;Dict,&nbsp;Iterable,&nbsp;List,&nbsp;Mapping,&nbsp;Sequence,&nbsp;Tuple</code></td><td>`typing` 모듈에서 `Any, Dict, Iterable, List, Mapping, Sequence, Tuple` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>os.environ.setdefault(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;MPLCONFIGDIR&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;str(Path(__file__).resolve().parents[2]&nbsp;/&nbsp;&quot;.cache&quot;&nbsp;/&nbsp;&quot;matplotlib&quot;),</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>import&nbsp;matplotlib&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`matplotlib  # noqa: E402` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>matplotlib.use(&quot;Agg&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>from&nbsp;matplotlib&nbsp;import&nbsp;pyplot&nbsp;as&nbsp;plt&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`matplotlib` 모듈에서 `pyplot as plt  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>from&nbsp;.dataset&nbsp;import&nbsp;load_metadata,&nbsp;validate_metadata</code></td><td>`.dataset` 모듈에서 `load_metadata, validate_metadata` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;load_image</code></td><td>`.image_io` 모듈에서 `load_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>DARK_THRESHOLD&nbsp;=&nbsp;64</code></td><td>파일 전체에서 공유할 상수 `DARK_THRESHOLD`의 값을 정의합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>BRIGHT_THRESHOLD&nbsp;=&nbsp;192</code></td><td>파일 전체에서 공유할 상수 `BRIGHT_THRESHOLD`의 값을 정의합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>STAT_FIELDS&nbsp;=&nbsp;(</code></td><td>파일 전체에서 공유할 상수 `STAT_FIELDS`의 값을 정의합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;min_brightness&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;max_brightness&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;mean_brightness&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;median_brightness&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;std_brightness&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;p01&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;p05&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;p25&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;p75&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;p95&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;p99&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;contrast_p95_p05&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;dark_pixel_ratio&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;bright_pixel_ratio&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>def&nbsp;to_grayscale(image:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`to_grayscale`: 입력을 독립적인 1채널 밝기 이미지로 바꾸는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Convert&nbsp;uint8&nbsp;OpenCV&nbsp;BGR/BGRA&nbsp;input&nbsp;to&nbsp;a&nbsp;2-D&nbsp;grayscale&nbsp;array.</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;OpenCV&#x27;s&nbsp;conversion&nbsp;applies&nbsp;the&nbsp;standard&nbsp;weighted&nbsp;luminance&nbsp;transform</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;approximately&nbsp;equivalent&nbsp;to&nbsp;``0.114&nbsp;B&nbsp;+&nbsp;0.587&nbsp;G&nbsp;+&nbsp;0.299&nbsp;R``.</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(image,&nbsp;np.ndarray)&nbsp;or&nbsp;image.size&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;image&nbsp;must&nbsp;be&nbsp;a&nbsp;non-empty&nbsp;NumPy&nbsp;array&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.dtype&nbsp;!=&nbsp;np.uint8:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;image&nbsp;dtype&nbsp;must&nbsp;be&nbsp;uint8,&nbsp;found&nbsp;{}&quot;.format(image.dtype))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.ndim&nbsp;==&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;image.copy()</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.ndim&nbsp;!=&nbsp;3:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;image&nbsp;must&nbsp;have&nbsp;2&nbsp;or&nbsp;3&nbsp;dimensions&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;channels&nbsp;=&nbsp;image.shape[2]</code></td><td>오른쪽 표현을 계산해 `channels` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;channels&nbsp;==&nbsp;3:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_BGR2GRAY)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;channels&nbsp;==&nbsp;4:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_BGRA2GRAY)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;unsupported&nbsp;channel&nbsp;count:&nbsp;{}&quot;.format(channels))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>def&nbsp;compute_statistics(gray:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;Tuple[Dict[str,&nbsp;Any],&nbsp;np.ndarray]:</code></td><td>`compute_statistics`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Return&nbsp;brightness&nbsp;statistics&nbsp;and&nbsp;an&nbsp;exact&nbsp;256-bin&nbsp;histogram.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(gray,&nbsp;np.ndarray)&nbsp;or&nbsp;gray.size&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;grayscale&nbsp;image&nbsp;must&nbsp;be&nbsp;a&nbsp;non-empty&nbsp;NumPy&nbsp;array&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;gray.ndim&nbsp;!=&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;grayscale&nbsp;image&nbsp;must&nbsp;be&nbsp;two-dimensional&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;gray.dtype&nbsp;!=&nbsp;np.uint8:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;grayscale&nbsp;image&nbsp;dtype&nbsp;must&nbsp;be&nbsp;uint8&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;flat&nbsp;=&nbsp;gray.reshape(-1)</code></td><td>오른쪽 표현을 계산해 `flat` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;histogram&nbsp;=&nbsp;np.bincount(flat,&nbsp;minlength=256).astype(np.int64)</code></td><td>오른쪽 표현을 계산해 `histogram` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;percentiles&nbsp;=&nbsp;np.percentile(flat,&nbsp;[1,&nbsp;5,&nbsp;25,&nbsp;50,&nbsp;75,&nbsp;95,&nbsp;99])</code></td><td>오른쪽 표현을 계산해 `percentiles` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;stats:&nbsp;Dict[str,&nbsp;Any]&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `stats` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;pixel_count&quot;:&nbsp;int(flat.size),</code></td><td>딕셔너리의 &quot;pixel_count&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;min_brightness&quot;:&nbsp;int(flat.min()),</code></td><td>딕셔너리의 &quot;min_brightness&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;max_brightness&quot;:&nbsp;int(flat.max()),</code></td><td>딕셔너리의 &quot;max_brightness&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;mean_brightness&quot;:&nbsp;float(flat.mean()),</code></td><td>딕셔너리의 &quot;mean_brightness&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;median_brightness&quot;:&nbsp;float(percentiles[3]),</code></td><td>딕셔너리의 &quot;median_brightness&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;std_brightness&quot;:&nbsp;float(flat.std()),</code></td><td>딕셔너리의 &quot;std_brightness&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;p01&quot;:&nbsp;float(percentiles[0]),</code></td><td>딕셔너리의 &quot;p01&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;p05&quot;:&nbsp;float(percentiles[1]),</code></td><td>딕셔너리의 &quot;p05&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;p25&quot;:&nbsp;float(percentiles[2]),</code></td><td>딕셔너리의 &quot;p25&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;p75&quot;:&nbsp;float(percentiles[4]),</code></td><td>딕셔너리의 &quot;p75&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;p95&quot;:&nbsp;float(percentiles[5]),</code></td><td>딕셔너리의 &quot;p95&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;p99&quot;:&nbsp;float(percentiles[6]),</code></td><td>딕셔너리의 &quot;p99&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;contrast_p95_p05&quot;:&nbsp;float(percentiles[5]&nbsp;-&nbsp;percentiles[1]),</code></td><td>딕셔너리의 &quot;contrast_p95_p05&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;dark_pixel_ratio&quot;:&nbsp;float(np.count_nonzero(flat&nbsp;&lt;&nbsp;DARK_THRESHOLD)&nbsp;/&nbsp;flat.size),</code></td><td>딕셔너리의 &quot;dark_pixel_ratio&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;bright_pixel_ratio&quot;:&nbsp;float(np.count_nonzero(flat&nbsp;&gt;&nbsp;BRIGHT_THRESHOLD)&nbsp;/&nbsp;flat.size),</code></td><td>딕셔너리의 &quot;bright_pixel_ratio&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;stats,&nbsp;histogram</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>def&nbsp;analyze_record(record:&nbsp;Mapping[str,&nbsp;Any],&nbsp;project_root:&nbsp;Path)&nbsp;-&gt;&nbsp;Tuple[Dict[str,&nbsp;Any],&nbsp;np.ndarray]:</code></td><td>`analyze_record`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Analyze&nbsp;one&nbsp;metadata&nbsp;record&nbsp;and&nbsp;preserve&nbsp;its&nbsp;grouping&nbsp;fields.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_path&nbsp;=&nbsp;project_root&nbsp;/&nbsp;Path(str(record[&quot;path&quot;]))</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;load_image(image_path)</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;to_grayscale(image)</code></td><td>오른쪽 표현을 계산해 `gray` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;stats,&nbsp;histogram&nbsp;=&nbsp;compute_statistics(gray)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;channels&nbsp;=&nbsp;1&nbsp;if&nbsp;image.ndim&nbsp;==&nbsp;2&nbsp;else&nbsp;int(image.shape[2])</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;row:&nbsp;Dict[str,&nbsp;Any]&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `row` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;id&quot;:&nbsp;record[&quot;id&quot;],</code></td><td>딕셔너리의 &quot;id&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;path&quot;:&nbsp;record[&quot;path&quot;],</code></td><td>딕셔너리의 &quot;path&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;difficulty&quot;:&nbsp;record[&quot;difficulty&quot;],</code></td><td>딕셔너리의 &quot;difficulty&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;evaluation_group&quot;:&nbsp;record[&quot;evaluation_group&quot;],</code></td><td>딕셔너리의 &quot;evaluation_group&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;width&quot;:&nbsp;int(image.shape[1]),</code></td><td>딕셔너리의 &quot;width&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;height&quot;:&nbsp;int(image.shape[0]),</code></td><td>딕셔너리의 &quot;height&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;channels&quot;:&nbsp;channels,</code></td><td>딕셔너리의 &quot;channels&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;dtype&quot;:&nbsp;str(image.dtype),</code></td><td>딕셔너리의 &quot;dtype&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;row.update(stats)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;row,&nbsp;histogram</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>def&nbsp;aggregate_statistics(rows:&nbsp;Sequence[Mapping[str,&nbsp;Any]],&nbsp;field_name:&nbsp;str)&nbsp;-&gt;&nbsp;List[Dict[str,&nbsp;Any]]:</code></td><td>`aggregate_statistics`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Average&nbsp;image-level&nbsp;statistics&nbsp;for&nbsp;each&nbsp;value&nbsp;of&nbsp;``field_name``.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;groups:&nbsp;Dict[str,&nbsp;List[Mapping[str,&nbsp;Any]]]&nbsp;=&nbsp;defaultdict(list)</code></td><td>오른쪽 표현을 계산해 `groups` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;row&nbsp;in&nbsp;rows:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;groups[str(row[field_name])].append(row)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">131</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output:&nbsp;List[Dict[str,&nbsp;Any]]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `output` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">132</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;group_name&nbsp;in&nbsp;sorted(groups):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">133</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;members&nbsp;=&nbsp;groups[group_name]</code></td><td>오른쪽 표현을 계산해 `members` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">134</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result:&nbsp;Dict[str,&nbsp;Any]&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `result` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">135</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;dimension&quot;:&nbsp;field_name,</code></td><td>딕셔너리의 &quot;dimension&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">136</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;group&quot;:&nbsp;group_name,</code></td><td>딕셔너리의 &quot;group&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">137</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;image_count&quot;:&nbsp;len(members),</code></td><td>딕셔너리의 &quot;image_count&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">138</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;total_pixels&quot;:&nbsp;sum(int(item[&quot;pixel_count&quot;])&nbsp;for&nbsp;item&nbsp;in&nbsp;members),</code></td><td>딕셔너리의 &quot;total_pixels&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">139</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">140</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;stat_name&nbsp;in&nbsp;STAT_FIELDS:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">141</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result[stat_name&nbsp;+&nbsp;&quot;_mean&quot;]&nbsp;=&nbsp;float(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">142</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.mean([float(item[stat_name])&nbsp;for&nbsp;item&nbsp;in&nbsp;members])</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">143</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">144</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output.append(result)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">145</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;output</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">146</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">147</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">148</td><td class="code"><code>def&nbsp;average_histograms(</code></td><td>`average_histograms`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">149</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;rows:&nbsp;Sequence[Mapping[str,&nbsp;Any]],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">150</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;histograms:&nbsp;Mapping[str,&nbsp;np.ndarray],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">151</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;field_name:&nbsp;str,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">152</td><td class="code"><code>)&nbsp;-&gt;&nbsp;Dict[str,&nbsp;np.ndarray]:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">153</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Average&nbsp;normalized&nbsp;histograms&nbsp;so&nbsp;image&nbsp;resolution&nbsp;does&nbsp;not&nbsp;bias&nbsp;groups.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">154</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">155</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;grouped:&nbsp;Dict[str,&nbsp;List[np.ndarray]]&nbsp;=&nbsp;defaultdict(list)</code></td><td>오른쪽 표현을 계산해 `grouped` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">156</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;row&nbsp;in&nbsp;rows:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">157</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;histogram&nbsp;=&nbsp;histograms[str(row[&quot;id&quot;])].astype(np.float64)</code></td><td>오른쪽 표현을 계산해 `histogram` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">158</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;grouped[str(row[field_name])].append(histogram&nbsp;/&nbsp;histogram.sum())</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">159</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;{</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">160</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;group_name:&nbsp;np.mean(np.stack(values),&nbsp;axis=0)</code></td><td>오른쪽 표현을 계산해 `group_name` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">161</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;group_name,&nbsp;values&nbsp;in&nbsp;sorted(grouped.items())</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">162</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">163</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">164</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">165</td><td class="code"><code>def&nbsp;_write_csv(path:&nbsp;Path,&nbsp;rows:&nbsp;Sequence[Mapping[str,&nbsp;Any]])&nbsp;-&gt;&nbsp;None:</code></td><td>`_write_csv`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">166</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;rows:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">167</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;cannot&nbsp;write&nbsp;an&nbsp;empty&nbsp;CSV&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">168</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;path.open(&quot;w&quot;,&nbsp;encoding=&quot;utf-8-sig&quot;,&nbsp;newline=&quot;&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">169</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;writer&nbsp;=&nbsp;csv.DictWriter(stream,&nbsp;fieldnames=list(rows[0].keys()))</code></td><td>오른쪽 표현을 계산해 `writer` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">170</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;writer.writeheader()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">171</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;writer.writerows(rows)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">172</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">173</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">174</td><td class="code"><code>def&nbsp;_plot_single_histogram(path:&nbsp;Path,&nbsp;image_id:&nbsp;str,&nbsp;histogram:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;None:</code></td><td>`_plot_single_histogram`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">175</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;relative&nbsp;=&nbsp;histogram&nbsp;/&nbsp;histogram.sum()</code></td><td>오른쪽 표현을 계산해 `relative` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">176</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure,&nbsp;axis&nbsp;=&nbsp;plt.subplots(figsize=(8,&nbsp;4.5))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">177</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.plot(np.arange(256),&nbsp;relative,&nbsp;color=&quot;#2457A6&quot;,&nbsp;linewidth=1.2)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">178</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.axvline(DARK_THRESHOLD,&nbsp;color=&quot;#333333&quot;,&nbsp;linestyle=&quot;--&quot;,&nbsp;linewidth=0.8)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">179</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.axvline(BRIGHT_THRESHOLD,&nbsp;color=&quot;#999999&quot;,&nbsp;linestyle=&quot;--&quot;,&nbsp;linewidth=0.8)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">180</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set(title=&quot;Brightness&nbsp;histogram:&nbsp;{}&quot;.format(image_id),&nbsp;xlabel=&quot;Brightness&nbsp;(0-255)&quot;,&nbsp;ylabel=&quot;Pixel&nbsp;ratio&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">181</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set_xlim(0,&nbsp;255)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">182</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set_ylim(bottom=0)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">183</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.grid(alpha=0.2)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">184</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure.tight_layout()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">185</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure.savefig(path,&nbsp;dpi=140)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">186</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;plt.close(figure)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">187</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">188</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">189</td><td class="code"><code>def&nbsp;_plot_group_histograms(path:&nbsp;Path,&nbsp;grouped:&nbsp;Mapping[str,&nbsp;np.ndarray],&nbsp;title:&nbsp;str)&nbsp;-&gt;&nbsp;None:</code></td><td>`_plot_group_histograms`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">190</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure,&nbsp;axis&nbsp;=&nbsp;plt.subplots(figsize=(9,&nbsp;5))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">191</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;group_name,&nbsp;histogram&nbsp;in&nbsp;grouped.items():</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">192</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;axis.plot(np.arange(256),&nbsp;histogram,&nbsp;linewidth=1.5,&nbsp;label=group_name)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">193</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.axvspan(0,&nbsp;DARK_THRESHOLD&nbsp;-&nbsp;1,&nbsp;color=&quot;black&quot;,&nbsp;alpha=0.06,&nbsp;label=&quot;dark&nbsp;pixels&nbsp;(&lt;64)&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">194</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set(title=title,&nbsp;xlabel=&quot;Brightness&nbsp;(0-255)&quot;,&nbsp;ylabel=&quot;Mean&nbsp;pixel&nbsp;ratio&nbsp;per&nbsp;image&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">195</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set_xlim(0,&nbsp;255)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">196</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set_ylim(bottom=0)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">197</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.grid(alpha=0.2)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">198</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.legend()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">199</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure.tight_layout()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">200</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure.savefig(path,&nbsp;dpi=160)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">201</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;plt.close(figure)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">202</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">203</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">204</td><td class="code"><code>def&nbsp;_plot_brightness_boxplot(path:&nbsp;Path,&nbsp;rows:&nbsp;Sequence[Mapping[str,&nbsp;Any]])&nbsp;-&gt;&nbsp;None:</code></td><td>`_plot_brightness_boxplot`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">205</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;names&nbsp;=&nbsp;sorted({str(row[&quot;evaluation_group&quot;])&nbsp;for&nbsp;row&nbsp;in&nbsp;rows})</code></td><td>오른쪽 표현을 계산해 `names` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">206</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;values&nbsp;=&nbsp;[</code></td><td>오른쪽 표현을 계산해 `values` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">207</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[float(row[&quot;mean_brightness&quot;])&nbsp;for&nbsp;row&nbsp;in&nbsp;rows&nbsp;if&nbsp;row[&quot;evaluation_group&quot;]&nbsp;==&nbsp;name]</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">208</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;name&nbsp;in&nbsp;names</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">209</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">210</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure,&nbsp;axis&nbsp;=&nbsp;plt.subplots(figsize=(9,&nbsp;5))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">211</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.boxplot(values,&nbsp;showmeans=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">212</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set_xticks(np.arange(1,&nbsp;len(names)&nbsp;+&nbsp;1))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">213</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set_xticklabels(names)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">214</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set(title=&quot;Mean&nbsp;brightness&nbsp;by&nbsp;evaluation&nbsp;group&quot;,&nbsp;ylabel=&quot;Mean&nbsp;grayscale&nbsp;brightness&nbsp;(0-255)&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">215</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.set_ylim(0,&nbsp;255)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">216</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;axis.grid(axis=&quot;y&quot;,&nbsp;alpha=0.2)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">217</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure.tight_layout()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">218</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;figure.savefig(path,&nbsp;dpi=160)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">219</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;plt.close(figure)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">220</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">221</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">222</td><td class="code"><code>def&nbsp;run_eda(metadata_path:&nbsp;Path,&nbsp;project_root:&nbsp;Path,&nbsp;output_dir:&nbsp;Path)&nbsp;-&gt;&nbsp;Dict[str,&nbsp;Any]:</code></td><td>`run_eda`: 20장 전체 EDA 산출물을 생성하는 오케스트레이터를 정의하기 시작합니다.</td></tr>
<tr><td class="line">223</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Run&nbsp;the&nbsp;complete&nbsp;EDA&nbsp;and&nbsp;write&nbsp;deterministic&nbsp;tabular/visual&nbsp;outputs.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">224</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">225</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validation&nbsp;=&nbsp;validate_metadata(metadata_path,&nbsp;project_root)</code></td><td>오른쪽 표현을 계산해 `validation` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">226</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;validation.is_valid:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">227</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(validation.format_text())</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">228</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;load_metadata(metadata_path)</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">229</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;records&nbsp;=&nbsp;payload[&quot;records&quot;]</code></td><td>오른쪽 표현을 계산해 `records` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">230</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;records:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">231</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;metadata&nbsp;contains&nbsp;no&nbsp;image&nbsp;records&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">232</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">233</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;histogram_dir&nbsp;=&nbsp;output_dir&nbsp;/&nbsp;&quot;histograms&quot;</code></td><td>오른쪽 표현을 계산해 `histogram_dir` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">234</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;histogram_dir.mkdir(parents=True,&nbsp;exist_ok=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">235</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;rows:&nbsp;List[Dict[str,&nbsp;Any]]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `rows` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">236</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;histograms:&nbsp;Dict[str,&nbsp;np.ndarray]&nbsp;=&nbsp;{}</code></td><td>오른쪽 표현을 계산해 `histograms` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">237</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;record&nbsp;in&nbsp;records:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">238</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;row,&nbsp;histogram&nbsp;=&nbsp;analyze_record(record,&nbsp;project_root)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">239</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;rows.append(row)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">240</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;histograms[str(row[&quot;id&quot;])]&nbsp;=&nbsp;histogram</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">241</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;_plot_single_histogram(histogram_dir&nbsp;/&nbsp;&quot;{}.png&quot;.format(row[&quot;id&quot;]),&nbsp;str(row[&quot;id&quot;]),&nbsp;histogram)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">242</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">243</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;group_rows&nbsp;=&nbsp;aggregate_statistics(rows,&nbsp;&quot;difficulty&quot;)</code></td><td>오른쪽 표현을 계산해 `group_rows` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">244</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;group_rows.extend(aggregate_statistics(rows,&nbsp;&quot;evaluation_group&quot;))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">245</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_write_csv(output_dir&nbsp;/&nbsp;&quot;image_statistics.csv&quot;,&nbsp;rows)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">246</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_write_csv(output_dir&nbsp;/&nbsp;&quot;group_statistics.csv&quot;,&nbsp;group_rows)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">247</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">248</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;histogram_payload&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `histogram_payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">249</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_id:&nbsp;[int(value)&nbsp;for&nbsp;value&nbsp;in&nbsp;histogram.tolist()]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">250</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;image_id,&nbsp;histogram&nbsp;in&nbsp;histograms.items()</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">251</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">252</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;(output_dir&nbsp;/&nbsp;&quot;histograms.json&quot;).open(&quot;w&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">253</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;json.dump(histogram_payload,&nbsp;stream,&nbsp;ensure_ascii=False,&nbsp;indent=2)</code></td><td>Python 자료구조를 사람이 읽을 수 있는 JSON 파일로 기록합니다.</td></tr>
<tr><td class="line">254</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">255</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;difficulty_histograms&nbsp;=&nbsp;average_histograms(rows,&nbsp;histograms,&nbsp;&quot;difficulty&quot;)</code></td><td>오른쪽 표현을 계산해 `difficulty_histograms` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">256</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;evaluation_histograms&nbsp;=&nbsp;average_histograms(rows,&nbsp;histograms,&nbsp;&quot;evaluation_group&quot;)</code></td><td>오른쪽 표현을 계산해 `evaluation_histograms` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">257</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_plot_group_histograms(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">258</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output_dir&nbsp;/&nbsp;&quot;difficulty_histograms.png&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">259</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;difficulty_histograms,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">260</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;Easy&nbsp;vs&nbsp;hard&nbsp;brightness&nbsp;distributions&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">261</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">262</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_plot_group_histograms(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">263</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output_dir&nbsp;/&nbsp;&quot;evaluation_group_histograms.png&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">264</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;evaluation_histograms,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">265</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;Brightness&nbsp;distributions&nbsp;by&nbsp;evaluation&nbsp;group&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">266</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">267</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_plot_brightness_boxplot(output_dir&nbsp;/&nbsp;&quot;brightness_by_group.png&quot;,&nbsp;rows)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">268</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">269</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;summary&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `summary` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">270</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;metadata&quot;:&nbsp;str(metadata_path.relative_to(project_root)).replace(&quot;\\&quot;,&nbsp;&quot;/&quot;),</code></td><td>딕셔너리의 &quot;metadata&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">271</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;image_count&quot;:&nbsp;len(rows),</code></td><td>딕셔너리의 &quot;image_count&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">272</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;dark_threshold&quot;:&nbsp;DARK_THRESHOLD,</code></td><td>딕셔너리의 &quot;dark_threshold&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">273</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;bright_threshold&quot;:&nbsp;BRIGHT_THRESHOLD,</code></td><td>딕셔너리의 &quot;bright_threshold&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">274</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;image_statistics&quot;:&nbsp;rows,</code></td><td>딕셔너리의 &quot;image_statistics&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">275</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;group_statistics&quot;:&nbsp;group_rows,</code></td><td>딕셔너리의 &quot;group_statistics&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">276</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">277</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;(output_dir&nbsp;/&nbsp;&quot;summary.json&quot;).open(&quot;w&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">278</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;json.dump(summary,&nbsp;stream,&nbsp;ensure_ascii=False,&nbsp;indent=2)</code></td><td>Python 자료구조를 사람이 읽을 수 있는 JSON 파일로 기록합니다.</td></tr>
<tr><td class="line">279</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;summary</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">280</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 14/18. `src/document_scanner/evaluation.py`

- **역할:** 20장 평가와 조정 실험
- **왜 존재하는가:** 사람 라벨 병합, 성공률 집계, 리뷰 시트와 전이 행렬 생성
- **상호작용:** CLI, pipeline, dataset
- **가져오는 모듈:** `collections`, `csv`, `dataclasses`, `json`, `pathlib`, `time`, `typing`, `cv2`, `numpy`, `.config`, `.dataset`, `.image_io`, `.models`, `.pipeline`
- **주요 정의:** `load_human_labels`, `_to_bgr`, `_panel`, `make_review_sheet`, `_relative`, `summarize_labels`, `_write_csv`, `run_batch_evaluation`, `make_parameter_comparison`, `run_parameter_experiments`
- **원본 줄 수:** 330

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Batch&nbsp;evaluation,&nbsp;human-label&nbsp;integration,&nbsp;and&nbsp;parameter&nbsp;experiments.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;collections&nbsp;import&nbsp;Counter</code></td><td>`collections` 모듈에서 `Counter` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;csv</code></td><td>`csv` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;dataclasses&nbsp;import&nbsp;asdict,&nbsp;replace</code></td><td>`dataclasses` 모듈에서 `asdict, replace` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;json</code></td><td>`json` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>from&nbsp;time&nbsp;import&nbsp;perf_counter</code></td><td>`time` 모듈에서 `perf_counter` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Any,&nbsp;Dict,&nbsp;List,&nbsp;Mapping,&nbsp;Optional,&nbsp;Sequence,&nbsp;Tuple</code></td><td>`typing` 모듈에서 `Any, Dict, List, Mapping, Optional, Sequence, Tuple` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>from&nbsp;.dataset&nbsp;import&nbsp;EXPECTED_GROUP_COUNTS,&nbsp;load_metadata,&nbsp;validate_metadata</code></td><td>`.dataset` 모듈에서 `EXPECTED_GROUP_COUNTS, load_metadata, validate_metadata` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;save_image,&nbsp;validate_image</code></td><td>`.image_io` 모듈에서 `save_image, validate_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>from&nbsp;.models&nbsp;import&nbsp;ScanResult</code></td><td>`.models` 모듈에서 `ScanResult` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>from&nbsp;.pipeline&nbsp;import&nbsp;save_scan_result,&nbsp;scan_path</code></td><td>`.pipeline` 모듈에서 `save_scan_result, scan_path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>HUMAN_LABELS&nbsp;=&nbsp;{&quot;success&quot;,&nbsp;&quot;partial&quot;,&nbsp;&quot;failure&quot;,&nbsp;&quot;unreviewed&quot;}</code></td><td>파일 전체에서 공유할 상수 `HUMAN_LABELS`의 값을 정의합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>def&nbsp;load_human_labels(path:&nbsp;Optional[Path],&nbsp;expected_ids:&nbsp;Sequence[str])&nbsp;-&gt;&nbsp;Dict[str,&nbsp;Dict[str,&nbsp;Any]]:</code></td><td>`load_human_labels`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Load&nbsp;labels&nbsp;and&nbsp;require&nbsp;exactly&nbsp;one&nbsp;record&nbsp;for&nbsp;every&nbsp;expected&nbsp;image.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;path&nbsp;is&nbsp;None&nbsp;or&nbsp;not&nbsp;path.is_file():</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;{</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_id:&nbsp;{&quot;label&quot;:&nbsp;&quot;unreviewed&quot;,&nbsp;&quot;failure_reasons&quot;:&nbsp;[],&nbsp;&quot;notes&quot;:&nbsp;&quot;&quot;}</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;image_id&nbsp;in&nbsp;expected_ids</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;path.open(&quot;r&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;json.load(stream)</code></td><td>JSON 파일을 Python 자료구조로 읽습니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;records&nbsp;=&nbsp;payload.get(&quot;records&quot;)&nbsp;if&nbsp;isinstance(payload,&nbsp;dict)&nbsp;else&nbsp;None</code></td><td>오른쪽 표현을 계산해 `records` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(records,&nbsp;list):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;evaluation&nbsp;labels&nbsp;must&nbsp;contain&nbsp;a&nbsp;records&nbsp;array&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;labels:&nbsp;Dict[str,&nbsp;Dict[str,&nbsp;Any]]&nbsp;=&nbsp;{}</code></td><td>오른쪽 표현을 계산해 `labels` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;record&nbsp;in&nbsp;records:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(record,&nbsp;dict):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;each&nbsp;evaluation&nbsp;label&nbsp;must&nbsp;be&nbsp;an&nbsp;object&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_id&nbsp;=&nbsp;record.get(&quot;id&quot;)</code></td><td>오른쪽 표현을 계산해 `image_id` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;label&nbsp;=&nbsp;record.get(&quot;label&quot;)</code></td><td>오른쪽 표현을 계산해 `label` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;reasons&nbsp;=&nbsp;record.get(&quot;failure_reasons&quot;,&nbsp;[])</code></td><td>오른쪽 표현을 계산해 `reasons` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;notes&nbsp;=&nbsp;record.get(&quot;notes&quot;,&nbsp;&quot;&quot;)</code></td><td>오른쪽 표현을 계산해 `notes` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image_id&nbsp;in&nbsp;labels:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;duplicate&nbsp;evaluation&nbsp;label&nbsp;id:&nbsp;{}&quot;.format(image_id))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;label&nbsp;not&nbsp;in&nbsp;HUMAN_LABELS&nbsp;-&nbsp;{&quot;unreviewed&quot;}:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;{}&nbsp;has&nbsp;invalid&nbsp;human&nbsp;label:&nbsp;{}&quot;.format(image_id,&nbsp;label))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(reasons,&nbsp;list)&nbsp;or&nbsp;any(not&nbsp;isinstance(item,&nbsp;str)&nbsp;for&nbsp;item&nbsp;in&nbsp;reasons):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;{}&nbsp;failure_reasons&nbsp;must&nbsp;be&nbsp;an&nbsp;array&nbsp;of&nbsp;strings&quot;.format(image_id))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(notes,&nbsp;str):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;{}&nbsp;notes&nbsp;must&nbsp;be&nbsp;a&nbsp;string&quot;.format(image_id))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;labels[str(image_id)]&nbsp;=&nbsp;{</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;label&quot;:&nbsp;label,</code></td><td>딕셔너리의 &quot;label&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;failure_reasons&quot;:&nbsp;reasons,</code></td><td>딕셔너리의 &quot;failure_reasons&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;notes&quot;:&nbsp;notes,</code></td><td>딕셔너리의 &quot;notes&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;missing&nbsp;=&nbsp;set(expected_ids)&nbsp;-&nbsp;set(labels)</code></td><td>오른쪽 표현을 계산해 `missing` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;extra&nbsp;=&nbsp;set(labels)&nbsp;-&nbsp;set(expected_ids)</code></td><td>오른쪽 표현을 계산해 `extra` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;missing&nbsp;or&nbsp;extra:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;evaluation&nbsp;label&nbsp;ids&nbsp;mismatch;&nbsp;missing={},&nbsp;extra={}&quot;.format(sorted(missing),&nbsp;sorted(extra))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;labels</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>def&nbsp;_to_bgr(image:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`_to_bgr`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.ndim&nbsp;==&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_GRAY2BGR)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.shape[2]&nbsp;==&nbsp;4:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_BGRA2BGR)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;image.copy()</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>def&nbsp;_panel(image:&nbsp;Optional[np.ndarray],&nbsp;title:&nbsp;str,&nbsp;width:&nbsp;int&nbsp;=&nbsp;360,&nbsp;height:&nbsp;int&nbsp;=&nbsp;300)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`_panel`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;canvas&nbsp;=&nbsp;np.full((height,&nbsp;width,&nbsp;3),&nbsp;30,&nbsp;dtype=np.uint8)</code></td><td>지정 값으로 채운 배열을 생성합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(canvas,&nbsp;title,&nbsp;(10,&nbsp;24),&nbsp;cv2.FONT_HERSHEY_SIMPLEX,&nbsp;0.6,&nbsp;(240,&nbsp;240,&nbsp;240),&nbsp;1,&nbsp;cv2.LINE_AA)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image&nbsp;is&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(canvas,&nbsp;&quot;not&nbsp;available&quot;,&nbsp;(90,&nbsp;height&nbsp;//&nbsp;2),&nbsp;cv2.FONT_HERSHEY_SIMPLEX,&nbsp;0.7,&nbsp;(0,&nbsp;180,&nbsp;255),&nbsp;2,&nbsp;cv2.LINE_AA)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;canvas</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;source&nbsp;=&nbsp;_to_bgr(image)</code></td><td>오른쪽 표현을 계산해 `source` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;available_height&nbsp;=&nbsp;height&nbsp;-&nbsp;36</code></td><td>오른쪽 표현을 계산해 `available_height` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;scale&nbsp;=&nbsp;min(width&nbsp;/&nbsp;source.shape[1],&nbsp;available_height&nbsp;/&nbsp;source.shape[0])</code></td><td>오른쪽 표현을 계산해 `scale` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;resized&nbsp;=&nbsp;cv2.resize(</code></td><td>오른쪽 표현을 계산해 `resized` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;source,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(max(1,&nbsp;int(round(source.shape[1]&nbsp;*&nbsp;scale))),&nbsp;max(1,&nbsp;int(round(source.shape[0]&nbsp;*&nbsp;scale)))),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;interpolation=cv2.INTER_AREA&nbsp;if&nbsp;scale&nbsp;&lt;&nbsp;1&nbsp;else&nbsp;cv2.INTER_LINEAR,</code></td><td>오른쪽 표현을 계산해 `interpolation` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;y&nbsp;=&nbsp;34&nbsp;+&nbsp;(available_height&nbsp;-&nbsp;resized.shape[0])&nbsp;//&nbsp;2</code></td><td>오른쪽 표현을 계산해 `y` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;x&nbsp;=&nbsp;(width&nbsp;-&nbsp;resized.shape[1])&nbsp;//&nbsp;2</code></td><td>오른쪽 표현을 계산해 `x` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;canvas[y:y&nbsp;+&nbsp;resized.shape[0],&nbsp;x:x&nbsp;+&nbsp;resized.shape[1]]&nbsp;=&nbsp;resized</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;canvas</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>def&nbsp;make_review_sheet(result:&nbsp;ScanResult,&nbsp;image_id:&nbsp;str)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`make_review_sheet`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Create&nbsp;a&nbsp;four-panel&nbsp;image&nbsp;for&nbsp;human&nbsp;success/failure&nbsp;review.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;last_stage&nbsp;=&nbsp;result.stages.final&nbsp;if&nbsp;result.stages.final&nbsp;is&nbsp;not&nbsp;None&nbsp;else&nbsp;result.stages.warped</code></td><td>오른쪽 표현을 계산해 `last_stage` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;panels&nbsp;=&nbsp;[</code></td><td>오른쪽 표현을 계산해 `panels` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;_panel(result.stages.original,&nbsp;&quot;Original&quot;),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;_panel(result.stages.edges,&nbsp;&quot;Edges&quot;),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;_panel(result.stages.contour_overlay,&nbsp;&quot;Detected&nbsp;contour&quot;),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;_panel(last_stage,&nbsp;&quot;Final&nbsp;/&nbsp;warped&quot;),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sheet&nbsp;=&nbsp;np.hstack(panels)</code></td><td>오른쪽 표현을 계산해 `sheet` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;header&nbsp;=&nbsp;np.full((58,&nbsp;sheet.shape[1],&nbsp;3),&nbsp;20,&nbsp;dtype=np.uint8)</code></td><td>지정 값으로 채운 배열을 생성합니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;text&nbsp;=&nbsp;&quot;{}&nbsp;|&nbsp;auto={}&nbsp;|&nbsp;{}&quot;.format(image_id,&nbsp;result.status.value,&nbsp;result.message)</code></td><td>오른쪽 표현을 계산해 `text` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(header,&nbsp;text[:150],&nbsp;(12,&nbsp;36),&nbsp;cv2.FONT_HERSHEY_SIMPLEX,&nbsp;0.65,&nbsp;(240,&nbsp;240,&nbsp;240),&nbsp;1,&nbsp;cv2.LINE_AA)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;np.vstack([header,&nbsp;sheet])</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>def&nbsp;_relative(path:&nbsp;Path,&nbsp;base:&nbsp;Path)&nbsp;-&gt;&nbsp;str:</code></td><td>`_relative`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;str(path.relative_to(base)).replace(&quot;\\&quot;,&nbsp;&quot;/&quot;)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>def&nbsp;summarize_labels(records:&nbsp;Sequence[Mapping[str,&nbsp;Any]])&nbsp;-&gt;&nbsp;List[Dict[str,&nbsp;Any]]:</code></td><td>`summarize_labels`: 사람 라벨을 조건별 엄격 성공률로 집계하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Summarize&nbsp;strict&nbsp;success&nbsp;rates;&nbsp;partial&nbsp;counts&nbsp;as&nbsp;official&nbsp;failure.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;dimensions:&nbsp;List[Tuple[str,&nbsp;Optional[str]]]&nbsp;=&nbsp;[(&quot;overall&quot;,&nbsp;None)]</code></td><td>오른쪽 표현을 계산해 `dimensions` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;dimensions.extend((&quot;evaluation_group&quot;,&nbsp;name)&nbsp;for&nbsp;name&nbsp;in&nbsp;EXPECTED_GROUP_COUNTS)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;summaries:&nbsp;List[Dict[str,&nbsp;Any]]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `summaries` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;dimension,&nbsp;group&nbsp;in&nbsp;dimensions:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;members&nbsp;=&nbsp;list(records)&nbsp;if&nbsp;group&nbsp;is&nbsp;None&nbsp;else&nbsp;[r&nbsp;for&nbsp;r&nbsp;in&nbsp;records&nbsp;if&nbsp;r[&quot;evaluation_group&quot;]&nbsp;==&nbsp;group]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;counts&nbsp;=&nbsp;Counter(str(record[&quot;human_label&quot;])&nbsp;for&nbsp;record&nbsp;in&nbsp;members)</code></td><td>오른쪽 표현을 계산해 `counts` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;reviewed&nbsp;=&nbsp;len(members)&nbsp;-&nbsp;counts[&quot;unreviewed&quot;]</code></td><td>오른쪽 표현을 계산해 `reviewed` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;official_successes&nbsp;=&nbsp;counts[&quot;success&quot;]</code></td><td>오른쪽 표현을 계산해 `official_successes` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;official_failures&nbsp;=&nbsp;counts[&quot;partial&quot;]&nbsp;+&nbsp;counts[&quot;failure&quot;]</code></td><td>오른쪽 표현을 계산해 `official_failures` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;rate&nbsp;=&nbsp;(100.0&nbsp;*&nbsp;official_successes&nbsp;/&nbsp;reviewed)&nbsp;if&nbsp;reviewed&nbsp;else&nbsp;None</code></td><td>오른쪽 표현을 계산해 `rate` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summaries.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">131</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">132</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;dimension&quot;:&nbsp;dimension,</code></td><td>딕셔너리의 &quot;dimension&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">133</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;group&quot;:&nbsp;group&nbsp;or&nbsp;&quot;all&quot;,</code></td><td>딕셔너리의 &quot;group&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">134</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;test_count&quot;:&nbsp;len(members),</code></td><td>딕셔너리의 &quot;test_count&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">135</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;reviewed_count&quot;:&nbsp;reviewed,</code></td><td>딕셔너리의 &quot;reviewed_count&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">136</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;success&quot;:&nbsp;counts[&quot;success&quot;],</code></td><td>딕셔너리의 &quot;success&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">137</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;partial&quot;:&nbsp;counts[&quot;partial&quot;],</code></td><td>딕셔너리의 &quot;partial&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">138</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;failure&quot;:&nbsp;counts[&quot;failure&quot;],</code></td><td>딕셔너리의 &quot;failure&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">139</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;unreviewed&quot;:&nbsp;counts[&quot;unreviewed&quot;],</code></td><td>딕셔너리의 &quot;unreviewed&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">140</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;official_failure&quot;:&nbsp;official_failures,</code></td><td>딕셔너리의 &quot;official_failure&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">141</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;success_rate_percent&quot;:&nbsp;round(rate,&nbsp;2)&nbsp;if&nbsp;rate&nbsp;is&nbsp;not&nbsp;None&nbsp;else&nbsp;None,</code></td><td>딕셔너리의 &quot;success_rate_percent&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">142</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">143</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">144</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;summaries</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">145</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">146</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">147</td><td class="code"><code>def&nbsp;_write_csv(path:&nbsp;Path,&nbsp;rows:&nbsp;Sequence[Mapping[str,&nbsp;Any]])&nbsp;-&gt;&nbsp;None:</code></td><td>`_write_csv`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">148</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;rows:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">149</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;cannot&nbsp;write&nbsp;empty&nbsp;evaluation&nbsp;CSV&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">150</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;path.open(&quot;w&quot;,&nbsp;encoding=&quot;utf-8-sig&quot;,&nbsp;newline=&quot;&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">151</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;writer&nbsp;=&nbsp;csv.DictWriter(stream,&nbsp;fieldnames=list(rows[0].keys()))</code></td><td>오른쪽 표현을 계산해 `writer` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">152</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;writer.writeheader()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">153</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;writer.writerows(rows)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">154</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">155</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">156</td><td class="code"><code>def&nbsp;run_batch_evaluation(</code></td><td>`run_batch_evaluation`: 20장 스캔과 사람 라벨 병합을 수행하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">157</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;metadata_path:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">158</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;labels_path:&nbsp;Optional[Path],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">159</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;project_root:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">160</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">161</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;config:&nbsp;ScannerConfig,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">162</td><td class="code"><code>)&nbsp;-&gt;&nbsp;Dict[str,&nbsp;Any]:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">163</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Run&nbsp;all&nbsp;20&nbsp;images&nbsp;with&nbsp;one&nbsp;config&nbsp;and&nbsp;merge&nbsp;independent&nbsp;human&nbsp;labels.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">164</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">165</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validation&nbsp;=&nbsp;validate_metadata(metadata_path,&nbsp;project_root)</code></td><td>오른쪽 표현을 계산해 `validation` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">166</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;validation.is_valid:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">167</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(validation.format_text())</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">168</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;config.validate()</code></td><td>중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.</td></tr>
<tr><td class="line">169</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;metadata&nbsp;=&nbsp;load_metadata(metadata_path)</code></td><td>오른쪽 표현을 계산해 `metadata` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">170</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;source_records&nbsp;=&nbsp;metadata[&quot;records&quot;]</code></td><td>오른쪽 표현을 계산해 `source_records` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">171</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;ids&nbsp;=&nbsp;[str(record[&quot;id&quot;])&nbsp;for&nbsp;record&nbsp;in&nbsp;source_records]</code></td><td>오른쪽 표현을 계산해 `ids` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">172</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;labels&nbsp;=&nbsp;load_human_labels(labels_path,&nbsp;ids)</code></td><td>오른쪽 표현을 계산해 `labels` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">173</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir.mkdir(parents=True,&nbsp;exist_ok=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">174</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;items_dir&nbsp;=&nbsp;output_dir&nbsp;/&nbsp;&quot;items&quot;</code></td><td>오른쪽 표현을 계산해 `items_dir` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">175</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;review_dir&nbsp;=&nbsp;output_dir&nbsp;/&nbsp;&quot;review_sheets&quot;</code></td><td>오른쪽 표현을 계산해 `review_dir` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">176</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;review_dir.mkdir(parents=True,&nbsp;exist_ok=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">177</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;rows:&nbsp;List[Dict[str,&nbsp;Any]]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `rows` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">178</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">179</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;record&nbsp;in&nbsp;source_records:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">180</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_id&nbsp;=&nbsp;str(record[&quot;id&quot;])</code></td><td>오른쪽 표현을 계산해 `image_id` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">181</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;started&nbsp;=&nbsp;perf_counter()</code></td><td>오른쪽 표현을 계산해 `started` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">182</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;scan_path(project_root&nbsp;/&nbsp;record[&quot;path&quot;],&nbsp;config)</code></td><td>경로 입력용 공통 파이프라인을 호출합니다.</td></tr>
<tr><td class="line">183</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;elapsed_ms&nbsp;=&nbsp;(perf_counter()&nbsp;-&nbsp;started)&nbsp;*&nbsp;1000.0</code></td><td>오른쪽 표현을 계산해 `elapsed_ms` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">184</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;item_dir&nbsp;=&nbsp;items_dir&nbsp;/&nbsp;image_id</code></td><td>오른쪽 표현을 계산해 `item_dir` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">185</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stage_paths&nbsp;=&nbsp;save_scan_result(result,&nbsp;item_dir)</code></td><td>오른쪽 표현을 계산해 `stage_paths` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">186</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;review_path&nbsp;=&nbsp;save_image(review_dir&nbsp;/&nbsp;&quot;{}_review.png&quot;.format(image_id),&nbsp;make_review_sheet(result,&nbsp;image_id))</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">187</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;label&nbsp;=&nbsp;labels[image_id]</code></td><td>오른쪽 표현을 계산해 `label` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">188</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;rows.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">189</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">190</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;id&quot;:&nbsp;image_id,</code></td><td>딕셔너리의 &quot;id&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">191</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;source_path&quot;:&nbsp;record[&quot;path&quot;],</code></td><td>딕셔너리의 &quot;source_path&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">192</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;difficulty&quot;:&nbsp;record[&quot;difficulty&quot;],</code></td><td>딕셔너리의 &quot;difficulty&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">193</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;evaluation_group&quot;:&nbsp;record[&quot;evaluation_group&quot;],</code></td><td>딕셔너리의 &quot;evaluation_group&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">194</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;tags&quot;:&nbsp;&quot;|&quot;.join(record[&quot;tags&quot;]),</code></td><td>딕셔너리의 &quot;tags&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">195</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;automatic_status&quot;:&nbsp;result.status.value,</code></td><td>딕셔너리의 &quot;automatic_status&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">196</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;human_label&quot;:&nbsp;label[&quot;label&quot;],</code></td><td>딕셔너리의 &quot;human_label&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">197</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;failure_reasons&quot;:&nbsp;&quot;|&quot;.join(label[&quot;failure_reasons&quot;]),</code></td><td>딕셔너리의 &quot;failure_reasons&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">198</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;reviewer_notes&quot;:&nbsp;label[&quot;notes&quot;],</code></td><td>딕셔너리의 &quot;reviewer_notes&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">199</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;elapsed_ms&quot;:&nbsp;round(elapsed_ms,&nbsp;3),</code></td><td>딕셔너리의 &quot;elapsed_ms&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">200</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;blur_kernel&quot;:&nbsp;config.blur_kernel,</code></td><td>딕셔너리의 &quot;blur_kernel&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">201</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;canny_low&quot;:&nbsp;config.canny_low,</code></td><td>딕셔너리의 &quot;canny_low&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">202</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;canny_high&quot;:&nbsp;config.canny_high,</code></td><td>딕셔너리의 &quot;canny_high&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">203</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;min_area_ratio&quot;:&nbsp;config.min_contour_area_ratio,</code></td><td>딕셔너리의 &quot;min_area_ratio&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">204</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;epsilon_ratio&quot;:&nbsp;config.polygon_epsilon_ratio,</code></td><td>딕셔너리의 &quot;epsilon_ratio&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">205</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;adaptive_block_size&quot;:&nbsp;config.adaptive_block_size,</code></td><td>딕셔너리의 &quot;adaptive_block_size&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">206</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;adaptive_c&quot;:&nbsp;config.adaptive_c,</code></td><td>딕셔너리의 &quot;adaptive_c&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">207</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;corners&quot;:&nbsp;json.dumps(result.corners.tolist())&nbsp;if&nbsp;result.corners&nbsp;is&nbsp;not&nbsp;None&nbsp;else&nbsp;&quot;&quot;,</code></td><td>딕셔너리의 &quot;corners&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">208</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;result_json&quot;:&nbsp;_relative(stage_paths[&quot;result&quot;],&nbsp;output_dir),</code></td><td>딕셔너리의 &quot;result_json&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">209</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;review_sheet&quot;:&nbsp;_relative(review_path,&nbsp;output_dir),</code></td><td>딕셔너리의 &quot;review_sheet&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">210</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">211</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">212</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">213</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;summaries&nbsp;=&nbsp;summarize_labels(rows)</code></td><td>오른쪽 표현을 계산해 `summaries` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">214</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_write_csv(output_dir&nbsp;/&nbsp;&quot;evaluation_results.csv&quot;,&nbsp;rows)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">215</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_write_csv(output_dir&nbsp;/&nbsp;&quot;condition_summary.csv&quot;,&nbsp;summaries)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">216</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">217</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;metadata&quot;:&nbsp;_relative(metadata_path,&nbsp;project_root),</code></td><td>딕셔너리의 &quot;metadata&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">218</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;labels&quot;:&nbsp;_relative(labels_path,&nbsp;project_root)&nbsp;if&nbsp;labels_path&nbsp;and&nbsp;labels_path.is_file()&nbsp;else&nbsp;None,</code></td><td>딕셔너리의 &quot;labels&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">219</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;partial_policy&quot;:&nbsp;&quot;partial&nbsp;is&nbsp;reported&nbsp;separately&nbsp;and&nbsp;counts&nbsp;as&nbsp;failure&nbsp;in&nbsp;the&nbsp;strict&nbsp;official&nbsp;success&nbsp;rate&quot;,</code></td><td>딕셔너리의 &quot;partial_policy&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">220</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;parameters&quot;:&nbsp;asdict(config),</code></td><td>딕셔너리의 &quot;parameters&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">221</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;records&quot;:&nbsp;rows,</code></td><td>딕셔너리의 &quot;records&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">222</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;summaries&quot;:&nbsp;summaries,</code></td><td>딕셔너리의 &quot;summaries&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">223</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">224</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;(output_dir&nbsp;/&nbsp;&quot;evaluation_results.json&quot;).open(&quot;w&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">225</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;json.dump(payload,&nbsp;stream,&nbsp;ensure_ascii=False,&nbsp;indent=2)</code></td><td>Python 자료구조를 사람이 읽을 수 있는 JSON 파일로 기록합니다.</td></tr>
<tr><td class="line">226</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;payload</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">227</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">228</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">229</td><td class="code"><code>def&nbsp;make_parameter_comparison(</code></td><td>`make_parameter_comparison`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">230</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;default_result:&nbsp;ScanResult,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">231</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;tuned_result:&nbsp;ScanResult,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">232</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_id:&nbsp;str,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">233</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;default_config:&nbsp;ScannerConfig,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">234</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;tuned_config:&nbsp;ScannerConfig,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">235</td><td class="code"><code>)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">236</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Create&nbsp;a&nbsp;side-by-side&nbsp;default/tuned&nbsp;overlay&nbsp;and&nbsp;final&nbsp;comparison.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">237</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">238</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;default_row&nbsp;=&nbsp;np.hstack(</code></td><td>오른쪽 표현을 계산해 `default_row` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">239</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[_panel(default_result.stages.contour_overlay,&nbsp;&quot;Default&nbsp;contour&quot;,&nbsp;480,&nbsp;360),&nbsp;_panel(default_result.stages.final,&nbsp;&quot;Default&nbsp;final&quot;,&nbsp;480,&nbsp;360)]</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">240</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">241</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;tuned_row&nbsp;=&nbsp;np.hstack(</code></td><td>오른쪽 표현을 계산해 `tuned_row` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">242</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[_panel(tuned_result.stages.contour_overlay,&nbsp;&quot;Tuned&nbsp;contour&quot;,&nbsp;480,&nbsp;360),&nbsp;_panel(tuned_result.stages.final,&nbsp;&quot;Tuned&nbsp;final&quot;,&nbsp;480,&nbsp;360)]</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">243</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">244</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;header&nbsp;=&nbsp;np.full((78,&nbsp;960,&nbsp;3),&nbsp;20,&nbsp;dtype=np.uint8)</code></td><td>지정 값으로 채운 배열을 생성합니다.</td></tr>
<tr><td class="line">245</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;lines&nbsp;=&nbsp;[</code></td><td>오른쪽 표현을 계산해 `lines` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">246</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;{}&nbsp;default:&nbsp;blur={}&nbsp;Canny=({},&nbsp;{})&nbsp;eps={:.3f}&nbsp;area={:.2f}&quot;.format(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">247</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_id,&nbsp;default_config.blur_kernel,&nbsp;default_config.canny_low,&nbsp;default_config.canny_high,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">248</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default_config.polygon_epsilon_ratio,&nbsp;default_config.min_contour_area_ratio,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">249</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;),</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">250</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;tuned:&nbsp;blur={}&nbsp;Canny=({},&nbsp;{})&nbsp;eps={:.3f}&nbsp;area={:.2f}&quot;.format(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">251</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tuned_config.blur_kernel,&nbsp;tuned_config.canny_low,&nbsp;tuned_config.canny_high,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">252</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tuned_config.polygon_epsilon_ratio,&nbsp;tuned_config.min_contour_area_ratio,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">253</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;),</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">254</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">255</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;index,&nbsp;line&nbsp;in&nbsp;enumerate(lines):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">256</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(header,&nbsp;line,&nbsp;(10,&nbsp;28&nbsp;+&nbsp;index&nbsp;*&nbsp;32),&nbsp;cv2.FONT_HERSHEY_SIMPLEX,&nbsp;0.52,&nbsp;(240,&nbsp;240,&nbsp;240),&nbsp;1,&nbsp;cv2.LINE_AA)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">257</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;np.vstack([header,&nbsp;default_row,&nbsp;tuned_row])</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">258</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">259</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">260</td><td class="code"><code>def&nbsp;run_parameter_experiments(</code></td><td>`run_parameter_experiments`: 기본/조정 설정과 이미지 간 전이를 비교하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">261</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;metadata_path:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">262</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;experiment_path:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">263</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;project_root:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">264</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">265</td><td class="code"><code>)&nbsp;-&gt;&nbsp;Dict[str,&nbsp;Any]:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">266</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Run&nbsp;declared&nbsp;default/tuned&nbsp;cases&nbsp;and&nbsp;a&nbsp;cross-image&nbsp;transfer&nbsp;matrix.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">267</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">268</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;metadata&nbsp;=&nbsp;load_metadata(metadata_path)</code></td><td>오른쪽 표현을 계산해 `metadata` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">269</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;by_id&nbsp;=&nbsp;{str(record[&quot;id&quot;]):&nbsp;record&nbsp;for&nbsp;record&nbsp;in&nbsp;metadata[&quot;records&quot;]}</code></td><td>오른쪽 표현을 계산해 `by_id` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">270</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;experiment_path.open(&quot;r&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">271</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;specification&nbsp;=&nbsp;json.load(stream)</code></td><td>JSON 파일을 Python 자료구조로 읽습니다.</td></tr>
<tr><td class="line">272</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;default_config&nbsp;=&nbsp;ScannerConfig(**specification[&quot;default_parameters&quot;])</code></td><td>오른쪽 표현을 계산해 `default_config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">273</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;default_config.validate()</code></td><td>중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.</td></tr>
<tr><td class="line">274</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir.mkdir(parents=True,&nbsp;exist_ok=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">275</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;results:&nbsp;List[Dict[str,&nbsp;Any]]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `results` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">276</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;tuned_configs:&nbsp;Dict[str,&nbsp;ScannerConfig]&nbsp;=&nbsp;{}</code></td><td>오른쪽 표현을 계산해 `tuned_configs` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">277</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">278</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;case&nbsp;in&nbsp;specification[&quot;cases&quot;]:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">279</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_id&nbsp;=&nbsp;str(case[&quot;id&quot;])</code></td><td>오른쪽 표현을 계산해 `image_id` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">280</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image_id&nbsp;not&nbsp;in&nbsp;by_id:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">281</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;unknown&nbsp;experiment&nbsp;id:&nbsp;{}&quot;.format(image_id))</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">282</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tuned&nbsp;=&nbsp;replace(default_config,&nbsp;**case[&quot;tuned_parameters&quot;])</code></td><td>오른쪽 표현을 계산해 `tuned` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">283</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tuned.validate()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">284</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tuned_configs[image_id]&nbsp;=&nbsp;tuned</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">285</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;source_path&nbsp;=&nbsp;project_root&nbsp;/&nbsp;by_id[image_id][&quot;path&quot;]</code></td><td>오른쪽 표현을 계산해 `source_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">286</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;default_result&nbsp;=&nbsp;scan_path(source_path,&nbsp;default_config)</code></td><td>경로 입력용 공통 파이프라인을 호출합니다.</td></tr>
<tr><td class="line">287</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tuned_result&nbsp;=&nbsp;scan_path(source_path,&nbsp;tuned)</code></td><td>경로 입력용 공통 파이프라인을 호출합니다.</td></tr>
<tr><td class="line">288</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;comparison_path&nbsp;=&nbsp;save_image(</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">289</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output_dir&nbsp;/&nbsp;&quot;{}_default_vs_tuned.png&quot;.format(image_id),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">290</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;make_parameter_comparison(default_result,&nbsp;tuned_result,&nbsp;image_id,&nbsp;default_config,&nbsp;tuned),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">291</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">292</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;results.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">293</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">294</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;id&quot;:&nbsp;image_id,</code></td><td>딕셔너리의 &quot;id&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">295</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;default_status&quot;:&nbsp;default_result.status.value,</code></td><td>딕셔너리의 &quot;default_status&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">296</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;tuned_status&quot;:&nbsp;tuned_result.status.value,</code></td><td>딕셔너리의 &quot;tuned_status&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">297</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;default_parameters&quot;:&nbsp;asdict(default_config),</code></td><td>딕셔너리의 &quot;default_parameters&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">298</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;tuned_parameters&quot;:&nbsp;asdict(tuned),</code></td><td>딕셔너리의 &quot;tuned_parameters&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">299</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;comparison_image&quot;:&nbsp;comparison_path.name,</code></td><td>딕셔너리의 &quot;comparison_image&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">300</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;human_observation&quot;:&nbsp;case.get(&quot;human_observation&quot;,&nbsp;&quot;pending&nbsp;review&quot;),</code></td><td>딕셔너리의 &quot;human_observation&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">301</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">302</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">303</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">304</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;transfer_rows:&nbsp;List[Dict[str,&nbsp;Any]]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `transfer_rows` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">305</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;transfer_ids&nbsp;=&nbsp;[str(value)&nbsp;for&nbsp;value&nbsp;in&nbsp;specification[&quot;transfer_image_ids&quot;]]</code></td><td>오른쪽 표현을 계산해 `transfer_ids` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">306</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parameter_sets:&nbsp;List[Tuple[str,&nbsp;ScannerConfig]]&nbsp;=&nbsp;[(&quot;default&quot;,&nbsp;default_config)]</code></td><td>오른쪽 표현을 계산해 `parameter_sets` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">307</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;parameter_sets.extend((&quot;tuned_for_{}&quot;.format(image_id),&nbsp;config)&nbsp;for&nbsp;image_id,&nbsp;config&nbsp;in&nbsp;tuned_configs.items())</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">308</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;parameter_name,&nbsp;config&nbsp;in&nbsp;parameter_sets:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">309</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;image_id&nbsp;in&nbsp;transfer_ids:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">310</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;scan_path(project_root&nbsp;/&nbsp;by_id[image_id][&quot;path&quot;],&nbsp;config)</code></td><td>경로 입력용 공통 파이프라인을 호출합니다.</td></tr>
<tr><td class="line">311</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;transfer_rows.append(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">312</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">313</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;parameter_set&quot;:&nbsp;parameter_name,</code></td><td>딕셔너리의 &quot;parameter_set&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">314</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;image_id&quot;:&nbsp;image_id,</code></td><td>딕셔너리의 &quot;image_id&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">315</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;automatic_status&quot;:&nbsp;result.status.value,</code></td><td>딕셔너리의 &quot;automatic_status&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">316</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;message&quot;:&nbsp;result.message,</code></td><td>딕셔너리의 &quot;message&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">317</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;blur_kernel&quot;:&nbsp;config.blur_kernel,</code></td><td>딕셔너리의 &quot;blur_kernel&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">318</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;canny_low&quot;:&nbsp;config.canny_low,</code></td><td>딕셔너리의 &quot;canny_low&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">319</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;canny_high&quot;:&nbsp;config.canny_high,</code></td><td>딕셔너리의 &quot;canny_high&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">320</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;epsilon_ratio&quot;:&nbsp;config.polygon_epsilon_ratio,</code></td><td>딕셔너리의 &quot;epsilon_ratio&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">321</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;min_area_ratio&quot;:&nbsp;config.min_contour_area_ratio,</code></td><td>딕셔너리의 &quot;min_area_ratio&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">322</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">323</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">324</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_write_csv(output_dir&nbsp;/&nbsp;&quot;parameter_transfer.csv&quot;,&nbsp;transfer_rows)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">325</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;{&quot;cases&quot;:&nbsp;results,&nbsp;&quot;transfer_results&quot;:&nbsp;transfer_rows}</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">326</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;(output_dir&nbsp;/&nbsp;&quot;parameter_experiments.json&quot;).open(&quot;w&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">327</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;json.dump(payload,&nbsp;stream,&nbsp;ensure_ascii=False,&nbsp;indent=2)</code></td><td>Python 자료구조를 사람이 읽을 수 있는 JSON 파일로 기록합니다.</td></tr>
<tr><td class="line">328</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;payload</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">329</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">330</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 15/18. `src/document_scanner/gui.py`

- **역할:** 정지 이미지 대화형 UI
- **왜 존재하는가:** 트랙바 재계산, 단계별 창, 충돌 없는 저장, 자원 정리
- **상호작용:** CLI, pipeline
- **가져오는 모듈:** `dataclasses`, `datetime`, `pathlib`, `re`, `typing`, `cv2`, `numpy`, `.config`, `.image_io`, `.models`, `.pipeline`
- **주요 정의:** `GuiUnavailableError`, `InteractiveRunSummary`, `normalize_trackbar_values`, `config_from_trackbar`, `fit_for_display`, `_status_panel`, `_control_panel`, `_safe_stem`, `save_unique_result`, `_noop`, `_create_windows`, `_show_stages`, `run_interactive_scanner`
- **원본 줄 수:** 289

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Interactive&nbsp;OpenCV&nbsp;desktop&nbsp;UI&nbsp;for&nbsp;tuning&nbsp;and&nbsp;saving&nbsp;document&nbsp;scans.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;dataclasses&nbsp;import&nbsp;dataclass,&nbsp;replace</code></td><td>`dataclasses` 모듈에서 `dataclass, replace` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;datetime&nbsp;import&nbsp;datetime</code></td><td>`datetime` 모듈에서 `datetime` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;re</code></td><td>`re` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Optional,&nbsp;Tuple</code></td><td>`typing` 모듈에서 `Optional, Tuple` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;load_image,&nbsp;save_image,&nbsp;validate_image</code></td><td>`.image_io` 모듈에서 `load_image, save_image, validate_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>from&nbsp;.models&nbsp;import&nbsp;ScanResult,&nbsp;ScanStatus</code></td><td>`.models` 모듈에서 `ScanResult, ScanStatus` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>from&nbsp;.pipeline&nbsp;import&nbsp;scan_image</code></td><td>`.pipeline` 모듈에서 `scan_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>WINDOW_ORIGINAL&nbsp;=&nbsp;&quot;Document&nbsp;Scanner&nbsp;-&nbsp;Original&quot;</code></td><td>파일 전체에서 공유할 상수 `WINDOW_ORIGINAL`의 값을 정의합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>WINDOW_PREPROCESSED&nbsp;=&nbsp;&quot;Document&nbsp;Scanner&nbsp;-&nbsp;Preprocessed&quot;</code></td><td>파일 전체에서 공유할 상수 `WINDOW_PREPROCESSED`의 값을 정의합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>WINDOW_EDGES&nbsp;=&nbsp;&quot;Document&nbsp;Scanner&nbsp;-&nbsp;Edges&quot;</code></td><td>파일 전체에서 공유할 상수 `WINDOW_EDGES`의 값을 정의합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>WINDOW_CONTOURS&nbsp;=&nbsp;&quot;Document&nbsp;Scanner&nbsp;-&nbsp;Contours&quot;</code></td><td>파일 전체에서 공유할 상수 `WINDOW_CONTOURS`의 값을 정의합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>WINDOW_RESULT&nbsp;=&nbsp;&quot;Document&nbsp;Scanner&nbsp;-&nbsp;Result&quot;</code></td><td>파일 전체에서 공유할 상수 `WINDOW_RESULT`의 값을 정의합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>WINDOW_CONTROLS&nbsp;=&nbsp;&quot;Document&nbsp;Scanner&nbsp;-&nbsp;Controls&quot;</code></td><td>파일 전체에서 공유할 상수 `WINDOW_CONTROLS`의 값을 정의합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>TRACKBAR_BLUR&nbsp;=&nbsp;&quot;Blur&nbsp;Kernel&quot;</code></td><td>파일 전체에서 공유할 상수 `TRACKBAR_BLUR`의 값을 정의합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>TRACKBAR_CANNY_LOW&nbsp;=&nbsp;&quot;Canny&nbsp;Low&quot;</code></td><td>파일 전체에서 공유할 상수 `TRACKBAR_CANNY_LOW`의 값을 정의합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>TRACKBAR_CANNY_HIGH&nbsp;=&nbsp;&quot;Canny&nbsp;High&quot;</code></td><td>파일 전체에서 공유할 상수 `TRACKBAR_CANNY_HIGH`의 값을 정의합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>class&nbsp;GuiUnavailableError(RuntimeError):</code></td><td>`GuiUnavailableError` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Raised&nbsp;when&nbsp;the&nbsp;current&nbsp;OpenCV&nbsp;build&nbsp;cannot&nbsp;create&nbsp;desktop&nbsp;windows.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>@dataclass(frozen=True)</code></td><td>아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>class&nbsp;InteractiveRunSummary:</code></td><td>`InteractiveRunSummary` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Summary&nbsp;returned&nbsp;after&nbsp;the&nbsp;GUI&nbsp;closes,&nbsp;useful&nbsp;for&nbsp;testing&nbsp;and&nbsp;logging.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;recalculation_count:&nbsp;int</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;last_status:&nbsp;ScanStatus</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;saved_path:&nbsp;Optional[Path]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>def&nbsp;normalize_trackbar_values(blur:&nbsp;int,&nbsp;low:&nbsp;int,&nbsp;high:&nbsp;int)&nbsp;-&gt;&nbsp;Tuple[int,&nbsp;int,&nbsp;int]:</code></td><td>`normalize_trackbar_values`: GUI의 원시 트랙바 값을 유효한 설정으로 보정하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Convert&nbsp;raw&nbsp;trackbar&nbsp;positions&nbsp;to&nbsp;a&nbsp;valid&nbsp;scanner&nbsp;parameter&nbsp;triple.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;kernel&nbsp;=&nbsp;max(1,&nbsp;min(31,&nbsp;int(blur)))</code></td><td>오른쪽 표현을 계산해 `kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;kernel&nbsp;%&nbsp;2&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;kernel&nbsp;=&nbsp;kernel&nbsp;+&nbsp;1&nbsp;if&nbsp;kernel&nbsp;&lt;&nbsp;31&nbsp;else&nbsp;kernel&nbsp;-&nbsp;1</code></td><td>오른쪽 표현을 계산해 `kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;low_value&nbsp;=&nbsp;max(0,&nbsp;min(255,&nbsp;int(low)))</code></td><td>오른쪽 표현을 계산해 `low_value` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;high_value&nbsp;=&nbsp;max(0,&nbsp;min(255,&nbsp;int(high)))</code></td><td>오른쪽 표현을 계산해 `high_value` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;low_value&nbsp;&gt;=&nbsp;high_value:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;low_value&nbsp;&lt;&nbsp;255:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;high_value&nbsp;=&nbsp;low_value&nbsp;+&nbsp;1</code></td><td>오른쪽 표현을 계산해 `high_value` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;else:</code></td><td>앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;low_value,&nbsp;high_value&nbsp;=&nbsp;254,&nbsp;255</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;kernel,&nbsp;low_value,&nbsp;high_value</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>def&nbsp;config_from_trackbar(</code></td><td>`config_from_trackbar`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;base_config:&nbsp;ScannerConfig,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;blur:&nbsp;int,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;low:&nbsp;int,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;high:&nbsp;int,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>)&nbsp;-&gt;&nbsp;ScannerConfig:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Preserve&nbsp;non-GUI&nbsp;parameters&nbsp;while&nbsp;applying&nbsp;validated&nbsp;trackbar&nbsp;values.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;kernel,&nbsp;low_value,&nbsp;high_value&nbsp;=&nbsp;normalize_trackbar_values(blur,&nbsp;low,&nbsp;high)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;config&nbsp;=&nbsp;replace(</code></td><td>오른쪽 표현을 계산해 `config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;base_config,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blur_kernel=kernel,</code></td><td>오른쪽 표현을 계산해 `blur_kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_low=low_value,</code></td><td>오른쪽 표현을 계산해 `canny_low` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_high=high_value,</code></td><td>오른쪽 표현을 계산해 `canny_high` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;config.validate()</code></td><td>중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;config</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>def&nbsp;fit_for_display(</code></td><td>`fit_for_display`: 원본을 건드리지 않고 화면 표시용 복사본만 축소하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image:&nbsp;np.ndarray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;max_width:&nbsp;int&nbsp;=&nbsp;960,</code></td><td>오른쪽 표현을 계산해 `max_width` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;max_height:&nbsp;int&nbsp;=&nbsp;720,</code></td><td>오른쪽 표현을 계산해 `max_height` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Return&nbsp;a&nbsp;display-only&nbsp;copy,&nbsp;downscaling&nbsp;with&nbsp;preserved&nbsp;aspect&nbsp;ratio.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;max_width&nbsp;&lt;=&nbsp;0&nbsp;or&nbsp;max_height&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;display&nbsp;bounds&nbsp;must&nbsp;be&nbsp;positive&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;height,&nbsp;width&nbsp;=&nbsp;image.shape[:2]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;scale&nbsp;=&nbsp;min(1.0,&nbsp;max_width&nbsp;/&nbsp;width,&nbsp;max_height&nbsp;/&nbsp;height)</code></td><td>오른쪽 표현을 계산해 `scale` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;scale&nbsp;==&nbsp;1.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;image.copy()</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;display_width&nbsp;=&nbsp;max(1,&nbsp;int(round(width&nbsp;*&nbsp;scale)))</code></td><td>오른쪽 표현을 계산해 `display_width` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;display_height&nbsp;=&nbsp;max(1,&nbsp;int(round(height&nbsp;*&nbsp;scale)))</code></td><td>오른쪽 표현을 계산해 `display_height` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.resize(image,&nbsp;(display_width,&nbsp;display_height),&nbsp;interpolation=cv2.INTER_AREA)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>def&nbsp;_status_panel(result:&nbsp;ScanResult,&nbsp;width:&nbsp;int&nbsp;=&nbsp;720,&nbsp;height:&nbsp;int&nbsp;=&nbsp;220)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`_status_panel`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;panel&nbsp;=&nbsp;np.zeros((height,&nbsp;width,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;is_error&nbsp;=&nbsp;result.status&nbsp;in&nbsp;(ScanStatus.INVALID_INPUT,&nbsp;ScanStatus.PROCESSING_ERROR)</code></td><td>오른쪽 표현을 계산해 `is_error` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;color&nbsp;=&nbsp;(40,&nbsp;40,&nbsp;230)&nbsp;if&nbsp;is_error&nbsp;else&nbsp;(0,&nbsp;190,&nbsp;255)</code></td><td>오른쪽 표현을 계산해 `color` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;panel,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;Status:&nbsp;{}&quot;.format(result.status.value),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(24,&nbsp;65),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.FONT_HERSHEY_SIMPLEX,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1.0,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;color,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;2,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.LINE_AA,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;message&nbsp;=&nbsp;result.message&nbsp;if&nbsp;len(result.message)&nbsp;&lt;=&nbsp;80&nbsp;else&nbsp;result.message[:77]&nbsp;+&nbsp;&quot;...&quot;</code></td><td>오른쪽 표현을 계산해 `message` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;panel,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;message,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(24,&nbsp;115),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.FONT_HERSHEY_SIMPLEX,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;0.55,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(230,&nbsp;230,&nbsp;230),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.LINE_AA,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;panel,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;Adjust&nbsp;trackbars,&nbsp;press&nbsp;S&nbsp;to&nbsp;save,&nbsp;Q&nbsp;or&nbsp;ESC&nbsp;to&nbsp;quit&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(24,&nbsp;175),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.FONT_HERSHEY_SIMPLEX,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;0.55,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(180,&nbsp;180,&nbsp;180),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.LINE_AA,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">131</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">132</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;panel</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">133</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">134</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">135</td><td class="code"><code>def&nbsp;_control_panel(config:&nbsp;ScannerConfig,&nbsp;result:&nbsp;ScanResult)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`_control_panel`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">136</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;panel&nbsp;=&nbsp;np.zeros((130,&nbsp;700,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">137</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">138</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;panel,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">139</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;Active:&nbsp;blur={}&nbsp;&nbsp;Canny=({},&nbsp;{})&quot;.format(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">140</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config.blur_kernel,&nbsp;config.canny_low,&nbsp;config.canny_high</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">141</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;),</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">142</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(18,&nbsp;82),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">143</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.FONT_HERSHEY_SIMPLEX,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">144</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;0.65,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">145</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(235,&nbsp;235,&nbsp;235),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">146</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">147</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.LINE_AA,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">148</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">149</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;color&nbsp;=&nbsp;(80,&nbsp;220,&nbsp;80)&nbsp;if&nbsp;result.status&nbsp;==&nbsp;ScanStatus.SUCCESS&nbsp;else&nbsp;(0,&nbsp;190,&nbsp;255)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">150</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">151</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;panel,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">152</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;Status:&nbsp;{}&quot;.format(result.status.value),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">153</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(18,&nbsp;113),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">154</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.FONT_HERSHEY_SIMPLEX,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">155</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;0.55,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">156</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;color,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">157</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">158</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.LINE_AA,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">159</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">160</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;panel</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">161</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">162</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">163</td><td class="code"><code>def&nbsp;_safe_stem(value:&nbsp;str)&nbsp;-&gt;&nbsp;str:</code></td><td>`_safe_stem`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">164</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cleaned&nbsp;=&nbsp;re.sub(r&quot;[^\w-]+&quot;,&nbsp;&quot;_&quot;,&nbsp;value,&nbsp;flags=re.UNICODE).strip(&quot;_&quot;)</code></td><td>오른쪽 표현을 계산해 `cleaned` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">165</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cleaned&nbsp;or&nbsp;&quot;scan&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">166</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">167</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">168</td><td class="code"><code>def&nbsp;save_unique_result(</code></td><td>`save_unique_result`: 기존 파일을 덮어쓰지 않는 이름으로 결과를 저장하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">169</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image:&nbsp;np.ndarray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">170</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">171</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;source_stem:&nbsp;str,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">172</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;timestamp:&nbsp;Optional[datetime]&nbsp;=&nbsp;None,</code></td><td>오른쪽 표현을 계산해 `timestamp` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">173</td><td class="code"><code>)&nbsp;-&gt;&nbsp;Path:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">174</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Save&nbsp;a&nbsp;full-resolution&nbsp;result&nbsp;to&nbsp;a&nbsp;collision-free&nbsp;PNG&nbsp;filename.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">175</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">176</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(image)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">177</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;moment&nbsp;=&nbsp;timestamp&nbsp;or&nbsp;datetime.now()</code></td><td>오른쪽 표현을 계산해 `moment` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">178</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;prefix&nbsp;=&nbsp;&quot;scanned_{}_{}&quot;.format(_safe_stem(source_stem),&nbsp;moment.strftime(&quot;%Y%m%d_%H%M%S&quot;))</code></td><td>오른쪽 표현을 계산해 `prefix` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">179</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir&nbsp;=&nbsp;Path(output_dir)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">180</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;candidate&nbsp;=&nbsp;output_dir&nbsp;/&nbsp;&quot;{}.png&quot;.format(prefix)</code></td><td>오른쪽 표현을 계산해 `candidate` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">181</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;suffix&nbsp;=&nbsp;1</code></td><td>오른쪽 표현을 계산해 `suffix` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">182</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;while&nbsp;candidate.exists():</code></td><td>종료 조건을 만날 때까지 같은 처리 흐름을 반복합니다.</td></tr>
<tr><td class="line">183</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;candidate&nbsp;=&nbsp;output_dir&nbsp;/&nbsp;&quot;{}_{:03d}.png&quot;.format(prefix,&nbsp;suffix)</code></td><td>오른쪽 표현을 계산해 `candidate` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">184</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;suffix&nbsp;+=&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">185</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;save_image(candidate,&nbsp;image)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">186</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">187</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">188</td><td class="code"><code>def&nbsp;_noop(_value:&nbsp;int)&nbsp;-&gt;&nbsp;None:</code></td><td>`_noop`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">189</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;OpenCV&nbsp;trackbar&nbsp;callback;&nbsp;polling&nbsp;performs&nbsp;the&nbsp;actual&nbsp;update.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">190</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">191</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">192</td><td class="code"><code>def&nbsp;_create_windows(config:&nbsp;ScannerConfig)&nbsp;-&gt;&nbsp;None:</code></td><td>`_create_windows`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">193</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;name&nbsp;in&nbsp;(</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">194</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;WINDOW_ORIGINAL,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">195</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;WINDOW_PREPROCESSED,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">196</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;WINDOW_EDGES,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">197</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;WINDOW_CONTOURS,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">198</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;WINDOW_RESULT,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">199</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;WINDOW_CONTROLS,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">200</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;):</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">201</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.namedWindow(name,&nbsp;cv2.WINDOW_NORMAL)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">202</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.createTrackbar(TRACKBAR_BLUR,&nbsp;WINDOW_CONTROLS,&nbsp;config.blur_kernel,&nbsp;31,&nbsp;_noop)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">203</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.createTrackbar(TRACKBAR_CANNY_LOW,&nbsp;WINDOW_CONTROLS,&nbsp;config.canny_low,&nbsp;255,&nbsp;_noop)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">204</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.createTrackbar(TRACKBAR_CANNY_HIGH,&nbsp;WINDOW_CONTROLS,&nbsp;config.canny_high,&nbsp;255,&nbsp;_noop)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">205</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">206</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">207</td><td class="code"><code>def&nbsp;_show_stages(result:&nbsp;ScanResult,&nbsp;config:&nbsp;ScannerConfig)&nbsp;-&gt;&nbsp;None:</code></td><td>`_show_stages`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">208</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;stages&nbsp;=&nbsp;result.stages</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">209</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stages.original&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">210</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.imshow(WINDOW_ORIGINAL,&nbsp;fit_for_display(stages.original))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">211</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stages.blurred&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">212</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.imshow(WINDOW_PREPROCESSED,&nbsp;fit_for_display(stages.blurred))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">213</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stages.edges&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">214</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.imshow(WINDOW_EDGES,&nbsp;fit_for_display(stages.edges))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">215</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;contour_view&nbsp;=&nbsp;stages.contour_overlay&nbsp;if&nbsp;stages.contour_overlay&nbsp;is&nbsp;not&nbsp;None&nbsp;else&nbsp;_status_panel(result)</code></td><td>오른쪽 표현을 계산해 `contour_view` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">216</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.imshow(WINDOW_CONTOURS,&nbsp;fit_for_display(contour_view))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">217</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;result_view&nbsp;=&nbsp;stages.final&nbsp;if&nbsp;stages.final&nbsp;is&nbsp;not&nbsp;None&nbsp;else&nbsp;_status_panel(result)</code></td><td>오른쪽 표현을 계산해 `result_view` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">218</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.imshow(WINDOW_RESULT,&nbsp;fit_for_display(result_view))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">219</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;cv2.imshow(WINDOW_CONTROLS,&nbsp;_control_panel(config,&nbsp;result))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">220</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">221</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">222</td><td class="code"><code>def&nbsp;run_interactive_scanner(</code></td><td>`run_interactive_scanner`: 정지 이미지 GUI 이벤트 루프를 실행하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">223</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_path:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">224</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;base_config:&nbsp;ScannerConfig,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">225</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">226</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;max_frames:&nbsp;Optional[int]&nbsp;=&nbsp;None,</code></td><td>오른쪽 표현을 계산해 `max_frames` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">227</td><td class="code"><code>)&nbsp;-&gt;&nbsp;InteractiveRunSummary:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">228</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Run&nbsp;the&nbsp;desktop&nbsp;event&nbsp;loop&nbsp;until&nbsp;Q/ESC&nbsp;and&nbsp;always&nbsp;release&nbsp;all&nbsp;windows.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">229</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">230</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_path&nbsp;=&nbsp;Path(image_path)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">231</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;max_frames&nbsp;is&nbsp;not&nbsp;None&nbsp;and&nbsp;max_frames&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">232</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;max_frames&nbsp;must&nbsp;be&nbsp;positive&nbsp;when&nbsp;provided&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">233</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;original&nbsp;=&nbsp;load_image(image_path)</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">234</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;base_config.validate()</code></td><td>중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.</td></tr>
<tr><td class="line">235</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;scan_image(original,&nbsp;base_config)</code></td><td>공통 핵심 파이프라인을 호출해 ScanResult를 받습니다.</td></tr>
<tr><td class="line">236</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;active_signature:&nbsp;Optional[Tuple[int,&nbsp;int,&nbsp;int]]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `active_signature` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">237</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;recalculation_count&nbsp;=&nbsp;0</code></td><td>오른쪽 표현을 계산해 `recalculation_count` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">238</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;frame_count&nbsp;=&nbsp;0</code></td><td>오른쪽 표현을 계산해 `frame_count` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">239</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;saved_path:&nbsp;Optional[Path]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `saved_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">240</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">241</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">242</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;_create_windows(base_config)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">243</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;cv2.error&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">244</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;GuiUnavailableError(</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">245</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;OpenCV&nbsp;GUI&nbsp;is&nbsp;unavailable;&nbsp;use&nbsp;--scan-image&nbsp;for&nbsp;headless&nbsp;processing:&nbsp;{}&quot;.format(exc)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">246</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)&nbsp;from&nbsp;exc</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">247</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">248</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;while&nbsp;True:</code></td><td>종료 조건을 만날 때까지 같은 처리 흐름을 반복합니다.</td></tr>
<tr><td class="line">249</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raw_values&nbsp;=&nbsp;(</code></td><td>오른쪽 표현을 계산해 `raw_values` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">250</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.getTrackbarPos(TRACKBAR_BLUR,&nbsp;WINDOW_CONTROLS),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">251</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.getTrackbarPos(TRACKBAR_CANNY_LOW,&nbsp;WINDOW_CONTROLS),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">252</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.getTrackbarPos(TRACKBAR_CANNY_HIGH,&nbsp;WINDOW_CONTROLS),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">253</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">254</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config&nbsp;=&nbsp;config_from_trackbar(base_config,&nbsp;*raw_values)</code></td><td>오른쪽 표현을 계산해 `config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">255</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;signature&nbsp;=&nbsp;(config.blur_kernel,&nbsp;config.canny_low,&nbsp;config.canny_high)</code></td><td>오른쪽 표현을 계산해 `signature` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">256</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;signature&nbsp;!=&nbsp;active_signature:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">257</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;scan_image(original,&nbsp;config)</code></td><td>공통 핵심 파이프라인을 호출해 ScanResult를 받습니다.</td></tr>
<tr><td class="line">258</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;active_signature&nbsp;=&nbsp;signature</code></td><td>오른쪽 표현을 계산해 `active_signature` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">259</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;recalculation_count&nbsp;+=&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">260</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;_show_stages(result,&nbsp;config)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">261</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">262</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;key&nbsp;=&nbsp;cv2.waitKey(30)&nbsp;&amp;&nbsp;0xFF</code></td><td>오른쪽 표현을 계산해 `key` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">263</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;key&nbsp;in&nbsp;(ord(&quot;q&quot;),&nbsp;ord(&quot;Q&quot;),&nbsp;27):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">264</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;break</code></td><td>현재 반복문을 즉시 종료합니다.</td></tr>
<tr><td class="line">265</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;key&nbsp;in&nbsp;(ord(&quot;s&quot;),&nbsp;ord(&quot;S&quot;)):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">266</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;result.status&nbsp;==&nbsp;ScanStatus.SUCCESS&nbsp;and&nbsp;result.stages.final&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">267</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;saved_path&nbsp;=&nbsp;save_unique_result(</code></td><td>오른쪽 표현을 계산해 `saved_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">268</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result.stages.final,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">269</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output_dir,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">270</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_path.stem,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">271</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">272</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Saved&nbsp;full-resolution&nbsp;scan:&nbsp;{}&quot;.format(saved_path))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">273</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;else:</code></td><td>앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다.</td></tr>
<tr><td class="line">274</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Nothing&nbsp;saved:&nbsp;current&nbsp;status&nbsp;is&nbsp;{}&quot;.format(result.status.value))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">275</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;frame_count&nbsp;+=&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">276</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;max_frames&nbsp;is&nbsp;not&nbsp;None&nbsp;and&nbsp;frame_count&nbsp;&gt;=&nbsp;max_frames:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">277</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;break</code></td><td>현재 반복문을 즉시 종료합니다.</td></tr>
<tr><td class="line">278</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;InteractiveRunSummary(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">279</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;recalculation_count=recalculation_count,</code></td><td>오른쪽 표현을 계산해 `recalculation_count` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">280</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;last_status=result.status,</code></td><td>오른쪽 표현을 계산해 `last_status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">281</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;saved_path=saved_path,</code></td><td>오른쪽 표현을 계산해 `saved_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">282</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">283</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;finally:</code></td><td>성공·실패 여부와 관계없이 창·카메라 같은 자원을 반드시 정리합니다.</td></tr>
<tr><td class="line">284</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">285</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.destroyAllWindows()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">286</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;cv2.error:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">287</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;#&nbsp;Headless&nbsp;OpenCV&nbsp;builds&nbsp;can&nbsp;lack&nbsp;both&nbsp;window&nbsp;creation&nbsp;and&nbsp;cleanup.</code></td><td>개발자가 의도나 이유를 남긴 주석입니다: Headless OpenCV builds can lack both window creation and cleanup.</td></tr>
<tr><td class="line">288</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;pass</code></td><td>문법상 블록을 유지하되 여기서는 추가 동작을 하지 않습니다.</td></tr>
<tr><td class="line">289</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 16/18. `src/document_scanner/webcam.py`

- **역할:** 실시간 카메라 UI
- **왜 존재하는가:** 프레임별 scan_image 호출, 미리보기, 캡처, 카메라 해제
- **상호작용:** CLI, GUI 유틸리티, pipeline
- **가져오는 모듈:** `dataclasses`, `pathlib`, `typing`, `cv2`, `.config`, `.gui`, `.models`, `.pipeline`
- **주요 정의:** `WebcamUnavailableError`, `WebcamRunSummary`, `run_webcam_scanner`
- **원본 줄 수:** 114

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Real-time&nbsp;webcam&nbsp;document&nbsp;preview&nbsp;and&nbsp;capture&nbsp;mode.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;dataclasses&nbsp;import&nbsp;dataclass</code></td><td>`dataclasses` 모듈에서 `dataclass` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Callable,&nbsp;Optional</code></td><td>`typing` 모듈에서 `Callable, Optional` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>from&nbsp;.config&nbsp;import&nbsp;ScannerConfig</code></td><td>`.config` 모듈에서 `ScannerConfig` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>from&nbsp;.gui&nbsp;import&nbsp;fit_for_display,&nbsp;save_unique_result</code></td><td>`.gui` 모듈에서 `fit_for_display, save_unique_result` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>from&nbsp;.models&nbsp;import&nbsp;ScanStatus</code></td><td>`.models` 모듈에서 `ScanStatus` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>from&nbsp;.pipeline&nbsp;import&nbsp;scan_image</code></td><td>`.pipeline` 모듈에서 `scan_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>WINDOW_WEBCAM&nbsp;=&nbsp;&quot;Document&nbsp;Scanner&nbsp;-&nbsp;Webcam&quot;</code></td><td>파일 전체에서 공유할 상수 `WINDOW_WEBCAM`의 값을 정의합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>class&nbsp;WebcamUnavailableError(RuntimeError):</code></td><td>`WebcamUnavailableError` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Raised&nbsp;when&nbsp;a&nbsp;camera&nbsp;or&nbsp;the&nbsp;OpenCV&nbsp;window&nbsp;backend&nbsp;cannot&nbsp;be&nbsp;used.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>@dataclass(frozen=True)</code></td><td>아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>class&nbsp;WebcamRunSummary:</code></td><td>`WebcamRunSummary` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;frames_processed:&nbsp;int</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;captures_saved:&nbsp;int</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;last_status:&nbsp;ScanStatus</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;last_saved_path:&nbsp;Optional[Path]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>def&nbsp;run_webcam_scanner(</code></td><td>`run_webcam_scanner`: 카메라 프레임 처리·표시·저장 이벤트 루프를 실행하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;camera_index:&nbsp;int,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;config:&nbsp;ScannerConfig,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_dir:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;max_frames:&nbsp;Optional[int]&nbsp;=&nbsp;None,</code></td><td>오른쪽 표현을 계산해 `max_frames` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;capture_factory:&nbsp;Optional[Callable[[int],&nbsp;object]]&nbsp;=&nbsp;None,</code></td><td>오른쪽 표현을 계산해 `capture_factory` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>)&nbsp;-&gt;&nbsp;WebcamRunSummary:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Preview&nbsp;detected&nbsp;contours;&nbsp;S&nbsp;saves&nbsp;a&nbsp;rectified&nbsp;scan&nbsp;and&nbsp;Q/ESC&nbsp;exits.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(camera_index,&nbsp;int)&nbsp;or&nbsp;isinstance(camera_index,&nbsp;bool)&nbsp;or&nbsp;camera_index&nbsp;&lt;&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;camera_index&nbsp;must&nbsp;be&nbsp;a&nbsp;non-negative&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;max_frames&nbsp;is&nbsp;not&nbsp;None&nbsp;and&nbsp;max_frames&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;max_frames&nbsp;must&nbsp;be&nbsp;positive&nbsp;when&nbsp;provided&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;config.validate()</code></td><td>중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;factory&nbsp;=&nbsp;capture_factory&nbsp;or&nbsp;cv2.VideoCapture</code></td><td>오른쪽 표현을 계산해 `factory` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;capture&nbsp;=&nbsp;factory(camera_index)</code></td><td>오른쪽 표현을 계산해 `capture` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;frames_processed&nbsp;=&nbsp;0</code></td><td>오른쪽 표현을 계산해 `frames_processed` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;captures_saved&nbsp;=&nbsp;0</code></td><td>오른쪽 표현을 계산해 `captures_saved` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;last_status&nbsp;=&nbsp;ScanStatus.DOCUMENT_NOT_FOUND</code></td><td>오른쪽 표현을 계산해 `last_status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;last_saved_path:&nbsp;Optional[Path]&nbsp;=&nbsp;None</code></td><td>오른쪽 표현을 계산해 `last_saved_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;capture&nbsp;is&nbsp;None&nbsp;or&nbsp;not&nbsp;capture.isOpened():</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;WebcamUnavailableError(</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;camera&nbsp;{}&nbsp;could&nbsp;not&nbsp;be&nbsp;opened;&nbsp;check&nbsp;the&nbsp;device&nbsp;index&nbsp;and&nbsp;camera&nbsp;permission&quot;.format(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;camera_index</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;while&nbsp;True:</code></td><td>종료 조건을 만날 때까지 같은 처리 흐름을 반복합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;available,&nbsp;frame&nbsp;=&nbsp;capture.read()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;available&nbsp;or&nbsp;frame&nbsp;is&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;WebcamUnavailableError(</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;camera&nbsp;{}&nbsp;opened&nbsp;but&nbsp;did&nbsp;not&nbsp;return&nbsp;a&nbsp;frame&quot;.format(camera_index)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;scan_image(frame,&nbsp;config)</code></td><td>공통 핵심 파이프라인을 호출해 ScanResult를 받습니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;last_status&nbsp;=&nbsp;result.status</code></td><td>오른쪽 표현을 계산해 `last_status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;preview&nbsp;=&nbsp;(</code></td><td>오른쪽 표현을 계산해 `preview` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result.stages.contour_overlay</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;result.stages.contour_overlay&nbsp;is&nbsp;not&nbsp;None</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;else&nbsp;frame.copy()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;color&nbsp;=&nbsp;(80,&nbsp;220,&nbsp;80)&nbsp;if&nbsp;result.status&nbsp;==&nbsp;ScanStatus.SUCCESS&nbsp;else&nbsp;(0,&nbsp;190,&nbsp;255)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;preview,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;{}&nbsp;|&nbsp;S:&nbsp;save&nbsp;&nbsp;Q/ESC:&nbsp;quit&quot;.format(result.status.value),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(16,&nbsp;32),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.FONT_HERSHEY_SIMPLEX,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;0.65,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;color,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;2,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.LINE_AA,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.imshow(WINDOW_WEBCAM,&nbsp;fit_for_display(preview))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;key&nbsp;=&nbsp;cv2.waitKey(1)&nbsp;&amp;&nbsp;0xFF</code></td><td>오른쪽 표현을 계산해 `key` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;cv2.error&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;WebcamUnavailableError(</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;OpenCV&nbsp;GUI&nbsp;is&nbsp;unavailable&nbsp;for&nbsp;webcam&nbsp;preview:&nbsp;{}&quot;.format(exc)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)&nbsp;from&nbsp;exc</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;frames_processed&nbsp;+=&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;key&nbsp;in&nbsp;(ord(&quot;s&quot;),&nbsp;ord(&quot;S&quot;)):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;result.status&nbsp;==&nbsp;ScanStatus.SUCCESS&nbsp;and&nbsp;result.stages.final&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;last_saved_path&nbsp;=&nbsp;save_unique_result(</code></td><td>오른쪽 표현을 계산해 `last_saved_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result.stages.final,&nbsp;output_dir,&nbsp;&quot;webcam&quot;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;captures_saved&nbsp;+=&nbsp;1</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Saved&nbsp;webcam&nbsp;scan:&nbsp;{}&quot;.format(last_saved_path))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;else:</code></td><td>앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Nothing&nbsp;saved:&nbsp;current&nbsp;status&nbsp;is&nbsp;{}&quot;.format(result.status.value))</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;key&nbsp;in&nbsp;(ord(&quot;q&quot;),&nbsp;ord(&quot;Q&quot;),&nbsp;27):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;break</code></td><td>현재 반복문을 즉시 종료합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;max_frames&nbsp;is&nbsp;not&nbsp;None&nbsp;and&nbsp;frames_processed&nbsp;&gt;=&nbsp;max_frames:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;break</code></td><td>현재 반복문을 즉시 종료합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;WebcamRunSummary(</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;frames_processed=frames_processed,</code></td><td>오른쪽 표현을 계산해 `frames_processed` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;captures_saved=captures_saved,</code></td><td>오른쪽 표현을 계산해 `captures_saved` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;last_status=last_status,</code></td><td>오른쪽 표현을 계산해 `last_status` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;last_saved_path=last_saved_path,</code></td><td>오른쪽 표현을 계산해 `last_saved_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;finally:</code></td><td>성공·실패 여부와 관계없이 창·카메라 같은 자원을 반드시 정리합니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;capture&nbsp;is&nbsp;not&nbsp;None:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;capture.release()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.destroyAllWindows()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;cv2.error:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;pass</code></td><td>문법상 블록을 유지하되 여기서는 추가 동작을 하지 않습니다.</td></tr>
</tbody></table>

</details>

### 17/18. `src/document_scanner/convolution.py`

- **역할:** 교육용 NumPy Gaussian
- **왜 존재하는가:** 커널 생성, 이중 루프, 벡터화, OpenCV 성능 비교
- **상호작용:** CLI, preprocessing
- **가져오는 모듈:** `json`, `pathlib`, `time`, `typing`, `cv2`, `numpy`, `.image_io`, `.preprocessing`
- **주요 정의:** `default_gaussian_sigma`, `_validate_kernel_size`, `gaussian_kernel`, `_validate_gray`, `_to_uint8`, `gaussian_blur_loop`, `gaussian_blur_vectorized`, `_median_elapsed`, `benchmark_gaussian_methods`, `save_benchmark`
- **원본 줄 수:** 171

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Educational&nbsp;NumPy&nbsp;Gaussian&nbsp;convolution&nbsp;implementations&nbsp;and&nbsp;benchmark&nbsp;helpers.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;json</code></td><td>`json` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;time&nbsp;import&nbsp;perf_counter</code></td><td>`time` 모듈에서 `perf_counter` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Any,&nbsp;Callable,&nbsp;Dict,&nbsp;List</code></td><td>`typing` 모듈에서 `Any, Callable, Dict, List` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;validate_image</code></td><td>`.image_io` 모듈에서 `validate_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>from&nbsp;.preprocessing&nbsp;import&nbsp;to_grayscale</code></td><td>`.preprocessing` 모듈에서 `to_grayscale` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>def&nbsp;default_gaussian_sigma(kernel_size:&nbsp;int)&nbsp;-&gt;&nbsp;float:</code></td><td>`default_gaussian_sigma`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Return&nbsp;OpenCV&#x27;s&nbsp;documented&nbsp;sigma&nbsp;heuristic&nbsp;for&nbsp;an&nbsp;odd&nbsp;kernel&nbsp;size.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_validate_kernel_size(kernel_size)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;0.3&nbsp;*&nbsp;((kernel_size&nbsp;-&nbsp;1)&nbsp;*&nbsp;0.5&nbsp;-&nbsp;1)&nbsp;+&nbsp;0.8</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>def&nbsp;_validate_kernel_size(kernel_size:&nbsp;int)&nbsp;-&gt;&nbsp;None:</code></td><td>`_validate_kernel_size`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(kernel_size,&nbsp;int)&nbsp;or&nbsp;isinstance(kernel_size,&nbsp;bool):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;kernel_size&nbsp;must&nbsp;be&nbsp;an&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;kernel_size&nbsp;&lt;=&nbsp;0&nbsp;or&nbsp;kernel_size&nbsp;%&nbsp;2&nbsp;==&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;kernel_size&nbsp;must&nbsp;be&nbsp;a&nbsp;positive&nbsp;odd&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>def&nbsp;gaussian_kernel(kernel_size:&nbsp;int,&nbsp;sigma:&nbsp;float&nbsp;=&nbsp;0.0)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`gaussian_kernel`: 정규화된 2차원 Gaussian 커널을 NumPy로 만드는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Generate&nbsp;a&nbsp;normalized&nbsp;square&nbsp;Gaussian&nbsp;kernel&nbsp;using&nbsp;only&nbsp;NumPy.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_validate_kernel_size(kernel_size)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;sigma&nbsp;==&nbsp;0.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;sigma&nbsp;=&nbsp;default_gaussian_sigma(kernel_size)</code></td><td>오른쪽 표현을 계산해 `sigma` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;np.isfinite(sigma)&nbsp;or&nbsp;sigma&nbsp;&lt;=&nbsp;0.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;sigma&nbsp;must&nbsp;be&nbsp;a&nbsp;positive&nbsp;finite&nbsp;number&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;radius&nbsp;=&nbsp;kernel_size&nbsp;//&nbsp;2</code></td><td>오른쪽 표현을 계산해 `radius` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;coordinates&nbsp;=&nbsp;np.arange(-radius,&nbsp;radius&nbsp;+&nbsp;1,&nbsp;dtype=np.float64)</code></td><td>오른쪽 표현을 계산해 `coordinates` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;one_dimensional&nbsp;=&nbsp;np.exp(-(coordinates&nbsp;**&nbsp;2)&nbsp;/&nbsp;(2.0&nbsp;*&nbsp;float(sigma)&nbsp;**&nbsp;2))</code></td><td>오른쪽 표현을 계산해 `one_dimensional` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;one_dimensional&nbsp;/=&nbsp;one_dimensional.sum()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;kernel&nbsp;=&nbsp;np.outer(one_dimensional,&nbsp;one_dimensional)</code></td><td>오른쪽 표현을 계산해 `kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;kernel&nbsp;/=&nbsp;kernel.sum()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;kernel</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>def&nbsp;_validate_gray(gray:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;None:</code></td><td>`_validate_gray`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;validate_image(gray)</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;gray.ndim&nbsp;!=&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;Gaussian&nbsp;convolution&nbsp;expects&nbsp;a&nbsp;two-dimensional&nbsp;grayscale&nbsp;image&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>def&nbsp;_to_uint8(values:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`_to_uint8`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;np.clip(np.rint(values),&nbsp;0,&nbsp;255).astype(np.uint8)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>def&nbsp;gaussian_blur_loop(gray:&nbsp;np.ndarray,&nbsp;kernel_size:&nbsp;int,&nbsp;sigma:&nbsp;float&nbsp;=&nbsp;0.0)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`gaussian_blur_loop`: 두 Python 반복문으로 convolution을 수행하는 교육용 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Blur&nbsp;with&nbsp;NumPy&nbsp;padding&nbsp;and&nbsp;explicit&nbsp;nested&nbsp;pixel&nbsp;loops.</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;``reflect``&nbsp;matches&nbsp;OpenCV&#x27;s&nbsp;default&nbsp;``BORDER_REFLECT_101``&nbsp;behavior.&nbsp;The</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;implementation&nbsp;is&nbsp;intentionally&nbsp;educational&nbsp;rather&nbsp;than&nbsp;performance-oriented.</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_validate_gray(gray)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;kernel&nbsp;=&nbsp;gaussian_kernel(kernel_size,&nbsp;sigma)</code></td><td>오른쪽 표현을 계산해 `kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;radius&nbsp;=&nbsp;kernel_size&nbsp;//&nbsp;2</code></td><td>오른쪽 표현을 계산해 `radius` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;padded&nbsp;=&nbsp;np.pad(gray.astype(np.float64),&nbsp;radius,&nbsp;mode=&quot;reflect&quot;)</code></td><td>오른쪽 표현을 계산해 `padded` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output&nbsp;=&nbsp;np.empty(gray.shape,&nbsp;dtype=np.float64)</code></td><td>오른쪽 표현을 계산해 `output` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;row&nbsp;in&nbsp;range(gray.shape[0]):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;column&nbsp;in&nbsp;range(gray.shape[1]):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;window&nbsp;=&nbsp;padded[row&nbsp;:&nbsp;row&nbsp;+&nbsp;kernel_size,&nbsp;column&nbsp;:&nbsp;column&nbsp;+&nbsp;kernel_size]</code></td><td>오른쪽 표현을 계산해 `window` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output[row,&nbsp;column]&nbsp;=&nbsp;float(np.sum(window&nbsp;*&nbsp;kernel))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;_to_uint8(output)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>def&nbsp;gaussian_blur_vectorized(</code></td><td>`gaussian_blur_vectorized`: sliding window와 einsum으로 blur를 벡터화한 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;gray:&nbsp;np.ndarray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;kernel_size:&nbsp;int,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sigma:&nbsp;float&nbsp;=&nbsp;0.0,</code></td><td>오른쪽 표현을 계산해 `sigma` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Blur&nbsp;with&nbsp;a&nbsp;sliding-window&nbsp;view&nbsp;and&nbsp;vectorized&nbsp;tensor&nbsp;contraction.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;_validate_gray(gray)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;kernel&nbsp;=&nbsp;gaussian_kernel(kernel_size,&nbsp;sigma)</code></td><td>오른쪽 표현을 계산해 `kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;radius&nbsp;=&nbsp;kernel_size&nbsp;//&nbsp;2</code></td><td>오른쪽 표현을 계산해 `radius` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;padded&nbsp;=&nbsp;np.pad(gray.astype(np.float64),&nbsp;radius,&nbsp;mode=&quot;reflect&quot;)</code></td><td>오른쪽 표현을 계산해 `padded` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;windows&nbsp;=&nbsp;np.lib.stride_tricks.sliding_window_view(</code></td><td>오른쪽 표현을 계산해 `windows` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;padded,&nbsp;(kernel_size,&nbsp;kernel_size)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output&nbsp;=&nbsp;np.einsum(&quot;ijkl,kl-&gt;ij&quot;,&nbsp;windows,&nbsp;kernel,&nbsp;optimize=True)</code></td><td>오른쪽 표현을 계산해 `output` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;_to_uint8(output)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>def&nbsp;_median_elapsed(operation:&nbsp;Callable[[],&nbsp;np.ndarray],&nbsp;repeats:&nbsp;int)&nbsp;-&gt;&nbsp;float:</code></td><td>`_median_elapsed`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;elapsed:&nbsp;List[float]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `elapsed` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;_&nbsp;in&nbsp;range(repeats):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;started&nbsp;=&nbsp;perf_counter()</code></td><td>오른쪽 표현을 계산해 `started` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;operation()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;elapsed.append((perf_counter()&nbsp;-&nbsp;started)&nbsp;*&nbsp;1000.0)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;float(np.median(np.asarray(elapsed,&nbsp;dtype=np.float64)))</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>def&nbsp;benchmark_gaussian_methods(</code></td><td>`benchmark_gaussian_methods`: 세 Gaussian 구현의 시간과 오차를 같은 입력에서 비교하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image:&nbsp;np.ndarray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;kernel_size:&nbsp;int&nbsp;=&nbsp;5,</code></td><td>오른쪽 표현을 계산해 `kernel_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;repeats:&nbsp;int&nbsp;=&nbsp;3,</code></td><td>오른쪽 표현을 계산해 `repeats` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;max_dimension:&nbsp;int&nbsp;=&nbsp;256,</code></td><td>오른쪽 표현을 계산해 `max_dimension` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>)&nbsp;-&gt;&nbsp;Dict[str,&nbsp;Any]:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Benchmark&nbsp;loop,&nbsp;vectorized,&nbsp;and&nbsp;OpenCV&nbsp;blur&nbsp;on&nbsp;the&nbsp;same&nbsp;grayscale&nbsp;image.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(repeats,&nbsp;int)&nbsp;or&nbsp;isinstance(repeats,&nbsp;bool)&nbsp;or&nbsp;repeats&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;repeats&nbsp;must&nbsp;be&nbsp;a&nbsp;positive&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(max_dimension,&nbsp;int)&nbsp;or&nbsp;max_dimension&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;max_dimension&nbsp;must&nbsp;be&nbsp;a&nbsp;positive&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;to_grayscale(image)</code></td><td>오른쪽 표현을 계산해 `gray` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;height,&nbsp;width&nbsp;=&nbsp;gray.shape</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;scale&nbsp;=&nbsp;min(1.0,&nbsp;max_dimension&nbsp;/&nbsp;max(height,&nbsp;width))</code></td><td>오른쪽 표현을 계산해 `scale` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;scale&nbsp;&lt;&nbsp;1.0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;cv2.resize(</code></td><td>오른쪽 표현을 계산해 `gray` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(max(1,&nbsp;int(round(width&nbsp;*&nbsp;scale))),&nbsp;max(1,&nbsp;int(round(height&nbsp;*&nbsp;scale)))),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;interpolation=cv2.INTER_AREA,</code></td><td>오른쪽 표현을 계산해 `interpolation` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sigma&nbsp;=&nbsp;default_gaussian_sigma(kernel_size)</code></td><td>오른쪽 표현을 계산해 `sigma` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;loop_result&nbsp;=&nbsp;gaussian_blur_loop(gray,&nbsp;kernel_size,&nbsp;sigma)</code></td><td>오른쪽 표현을 계산해 `loop_result` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;vector_result&nbsp;=&nbsp;gaussian_blur_vectorized(gray,&nbsp;kernel_size,&nbsp;sigma)</code></td><td>오른쪽 표현을 계산해 `vector_result` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;opencv_result&nbsp;=&nbsp;cv2.GaussianBlur(</code></td><td>OpenCV 최적화 Gaussian blur를 적용합니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(kernel_size,&nbsp;kernel_size),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;sigmaX=sigma,</code></td><td>오른쪽 표현을 계산해 `sigmaX` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;borderType=cv2.BORDER_DEFAULT,</code></td><td>오른쪽 표현을 계산해 `borderType` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">131</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">132</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;difference&nbsp;=&nbsp;np.abs(vector_result.astype(np.int16)&nbsp;-&nbsp;opencv_result.astype(np.int16))</code></td><td>오른쪽 표현을 계산해 `difference` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">133</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;{</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">134</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;input_shape&quot;:&nbsp;list(gray.shape),</code></td><td>딕셔너리의 &quot;input_shape&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">135</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;kernel_size&quot;:&nbsp;kernel_size,</code></td><td>딕셔너리의 &quot;kernel_size&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">136</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;sigma&quot;:&nbsp;sigma,</code></td><td>딕셔너리의 &quot;sigma&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">137</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;padding&quot;:&nbsp;&quot;reflect&nbsp;(OpenCV&nbsp;BORDER_REFLECT_101&nbsp;equivalent)&quot;,</code></td><td>딕셔너리의 &quot;padding&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">138</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;repeats&quot;:&nbsp;repeats,</code></td><td>딕셔너리의 &quot;repeats&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">139</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;median_ms&quot;:&nbsp;{</code></td><td>딕셔너리의 &quot;median_ms&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">140</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;numpy_loop&quot;:&nbsp;_median_elapsed(</code></td><td>딕셔너리의 &quot;numpy_loop&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">141</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lambda:&nbsp;gaussian_blur_loop(gray,&nbsp;kernel_size,&nbsp;sigma),&nbsp;repeats</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">142</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;),</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">143</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;numpy_vectorized&quot;:&nbsp;_median_elapsed(</code></td><td>딕셔너리의 &quot;numpy_vectorized&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">144</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lambda:&nbsp;gaussian_blur_vectorized(gray,&nbsp;kernel_size,&nbsp;sigma),&nbsp;repeats</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">145</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;),</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">146</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;opencv&quot;:&nbsp;_median_elapsed(</code></td><td>딕셔너리의 &quot;opencv&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">147</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lambda:&nbsp;cv2.GaussianBlur(</code></td><td>OpenCV 최적화 Gaussian blur를 적용합니다.</td></tr>
<tr><td class="line">148</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">149</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(kernel_size,&nbsp;kernel_size),</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">150</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;sigmaX=sigma,</code></td><td>오른쪽 표현을 계산해 `sigmaX` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">151</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;borderType=cv2.BORDER_DEFAULT,</code></td><td>오른쪽 표현을 계산해 `borderType` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">152</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;),</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">153</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;repeats,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">154</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;),</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">155</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;},</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">156</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;agreement&quot;:&nbsp;{</code></td><td>딕셔너리의 &quot;agreement&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">157</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;loop_equals_vectorized&quot;:&nbsp;bool(np.array_equal(loop_result,&nbsp;vector_result)),</code></td><td>딕셔너리의 &quot;loop_equals_vectorized&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">158</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;opencv_mean_absolute_error&quot;:&nbsp;float(difference.mean()),</code></td><td>딕셔너리의 &quot;opencv_mean_absolute_error&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">159</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;opencv_max_absolute_error&quot;:&nbsp;int(difference.max()),</code></td><td>딕셔너리의 &quot;opencv_max_absolute_error&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">160</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;},</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">161</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">162</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">163</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">164</td><td class="code"><code>def&nbsp;save_benchmark(payload:&nbsp;Dict[str,&nbsp;Any],&nbsp;output_path:&nbsp;Path)&nbsp;-&gt;&nbsp;Path:</code></td><td>`save_benchmark`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">165</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Write&nbsp;a&nbsp;reproducible&nbsp;benchmark&nbsp;payload&nbsp;as&nbsp;UTF-8&nbsp;JSON.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">166</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">167</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_path&nbsp;=&nbsp;Path(output_path)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">168</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_path.parent.mkdir(parents=True,&nbsp;exist_ok=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">169</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;output_path.open(&quot;w&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">170</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;json.dump(payload,&nbsp;stream,&nbsp;ensure_ascii=False,&nbsp;indent=2)</code></td><td>Python 자료구조를 사람이 읽을 수 있는 JSON 파일로 기록합니다.</td></tr>
<tr><td class="line">171</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;output_path</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
</tbody></table>

</details>

### 18/18. `src/document_scanner/pdf_export.py`

- **역할:** 처리 이미지 PDF 출력
- **왜 존재하는가:** A4 방향·여백·비율 보존, 다중 페이지 저장과 구조 재검증
- **상호작용:** CLI, image_io
- **가져오는 모듈:** `pathlib`, `re`, `typing`, `cv2`, `numpy`, `.image_io`
- **주요 정의:** `_load_pillow`, `_as_rgb`, `_page_dimensions`, `inspect_generated_pdf`, `export_images_to_pdf`
- **원본 줄 수:** 130

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Export&nbsp;one&nbsp;or&nbsp;more&nbsp;processed&nbsp;images&nbsp;to&nbsp;a&nbsp;proportion-preserving&nbsp;PDF.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;re</code></td><td>`re` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;List,&nbsp;Sequence,&nbsp;Tuple</code></td><td>`typing` 모듈에서 `List, Sequence, Tuple` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>from&nbsp;.image_io&nbsp;import&nbsp;load_image</code></td><td>`.image_io` 모듈에서 `load_image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>A4_INCHES&nbsp;=&nbsp;(8.2677165354,&nbsp;11.6929133858)</code></td><td>파일 전체에서 공유할 상수 `A4_INCHES`의 값을 정의합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>PAGE_PATTERN&nbsp;=&nbsp;re.compile(rb&quot;/Type\s*/Page(?!s)\b&quot;)</code></td><td>파일 전체에서 공유할 상수 `PAGE_PATTERN`의 값을 정의합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>MEDIA_BOX_PATTERN&nbsp;=&nbsp;re.compile(</code></td><td>파일 전체에서 공유할 상수 `MEDIA_BOX_PATTERN`의 값을 정의합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;rb&quot;/MediaBox\s*\[\s*0(?:\.0+)?\s+0(?:\.0+)?\s+([0-9.]+)\s+([0-9.]+)\s*\]&quot;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>def&nbsp;_load_pillow():</code></td><td>`_load_pillow`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;from&nbsp;PIL&nbsp;import&nbsp;Image</code></td><td>`PIL` 모듈에서 `Image` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;ImportError&nbsp;as&nbsp;exc:&nbsp;&nbsp;#&nbsp;pragma:&nbsp;no&nbsp;cover&nbsp;-&nbsp;exercised&nbsp;only&nbsp;without&nbsp;optional&nbsp;dependency</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;RuntimeError(</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;PDF&nbsp;export&nbsp;requires&nbsp;Pillow;&nbsp;install&nbsp;with:&nbsp;python&nbsp;-m&nbsp;pip&nbsp;install&nbsp;-e&nbsp;\&quot;.[pdf]\&quot;&quot;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)&nbsp;from&nbsp;exc</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;Image</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>def&nbsp;_as_rgb(image:&nbsp;np.ndarray)&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`_as_rgb`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.ndim&nbsp;==&nbsp;2:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_GRAY2RGB)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;image.shape[2]&nbsp;==&nbsp;3:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_BGR2RGB)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;cv2.cvtColor(image,&nbsp;cv2.COLOR_BGRA2RGB)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>def&nbsp;_page_dimensions(</code></td><td>`_page_dimensions`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_width:&nbsp;int,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_height:&nbsp;int,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;orientation:&nbsp;str,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;dpi:&nbsp;int,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>)&nbsp;-&gt;&nbsp;Tuple[int,&nbsp;int]:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;orientation&nbsp;not&nbsp;in&nbsp;{&quot;auto&quot;,&nbsp;&quot;portrait&quot;,&nbsp;&quot;landscape&quot;}:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;orientation&nbsp;must&nbsp;be&nbsp;auto,&nbsp;portrait,&nbsp;or&nbsp;landscape&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;landscape&nbsp;=&nbsp;orientation&nbsp;==&nbsp;&quot;landscape&quot;&nbsp;or&nbsp;(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;orientation&nbsp;==&nbsp;&quot;auto&quot;&nbsp;and&nbsp;image_width&nbsp;&gt;&nbsp;image_height</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;width_inches,&nbsp;height_inches&nbsp;=&nbsp;A4_INCHES</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;landscape:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;width_inches,&nbsp;height_inches&nbsp;=&nbsp;height_inches,&nbsp;width_inches</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;int(round(width_inches&nbsp;*&nbsp;dpi)),&nbsp;int(round(height_inches&nbsp;*&nbsp;dpi))</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>def&nbsp;inspect_generated_pdf(path:&nbsp;Path)&nbsp;-&gt;&nbsp;List[Tuple[float,&nbsp;float]]:</code></td><td>`inspect_generated_pdf`: 생성된 PDF를 다시 읽어 페이지 구조를 검사하는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Reopen&nbsp;a&nbsp;generated&nbsp;PDF&nbsp;and&nbsp;return&nbsp;page&nbsp;sizes&nbsp;from&nbsp;its&nbsp;page&nbsp;dictionaries.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;path&nbsp;=&nbsp;Path(path)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;path.read_bytes()</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;OSError&nbsp;as&nbsp;exc:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;OSError(&quot;unable&nbsp;to&nbsp;reopen&nbsp;generated&nbsp;PDF&nbsp;{}:&nbsp;{}&quot;.format(path,&nbsp;exc))&nbsp;from&nbsp;exc</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;payload.startswith(b&quot;%PDF-&quot;)&nbsp;or&nbsp;b&quot;%%EOF&quot;&nbsp;not&nbsp;in&nbsp;payload[-1024:]:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;OSError(&quot;generated&nbsp;file&nbsp;does&nbsp;not&nbsp;have&nbsp;a&nbsp;complete&nbsp;PDF&nbsp;header&nbsp;and&nbsp;trailer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;page_count&nbsp;=&nbsp;len(PAGE_PATTERN.findall(payload))</code></td><td>오른쪽 표현을 계산해 `page_count` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;media_boxes&nbsp;=&nbsp;[</code></td><td>오른쪽 표현을 계산해 `media_boxes` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;(float(match.group(1)),&nbsp;float(match.group(2)))</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;match&nbsp;in&nbsp;MEDIA_BOX_PATTERN.finditer(payload)</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;page_count&nbsp;&lt;=&nbsp;0&nbsp;or&nbsp;len(media_boxes)&nbsp;!=&nbsp;page_count:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;OSError(&quot;generated&nbsp;PDF&nbsp;page&nbsp;dictionaries&nbsp;could&nbsp;not&nbsp;be&nbsp;validated&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;media_boxes</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>def&nbsp;export_images_to_pdf(</code></td><td>`export_images_to_pdf`: 하나 이상의 이미지를 비율 보존 PDF 페이지로 내보내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_paths:&nbsp;Sequence[Path],</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_path:&nbsp;Path,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;orientation:&nbsp;str&nbsp;=&nbsp;&quot;auto&quot;,</code></td><td>오른쪽 표현을 계산해 `orientation` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;margin_mm:&nbsp;float&nbsp;=&nbsp;10.0,</code></td><td>오른쪽 표현을 계산해 `margin_mm` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;dpi:&nbsp;int&nbsp;=&nbsp;150,</code></td><td>오른쪽 표현을 계산해 `dpi` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>)&nbsp;-&gt;&nbsp;Path:</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Place&nbsp;each&nbsp;image&nbsp;on&nbsp;an&nbsp;A4&nbsp;page&nbsp;without&nbsp;cropping&nbsp;or&nbsp;aspect&nbsp;distortion.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;image_paths:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;at&nbsp;least&nbsp;one&nbsp;image&nbsp;is&nbsp;required&nbsp;for&nbsp;PDF&nbsp;export&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_path&nbsp;=&nbsp;Path(output_path)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;output_path.suffix.lower()&nbsp;!=&nbsp;&quot;.pdf&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;PDF&nbsp;output&nbsp;path&nbsp;must&nbsp;end&nbsp;with&nbsp;.pdf&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;isinstance(dpi,&nbsp;int)&nbsp;or&nbsp;isinstance(dpi,&nbsp;bool)&nbsp;or&nbsp;dpi&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;dpi&nbsp;must&nbsp;be&nbsp;a&nbsp;positive&nbsp;integer&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;np.isfinite(margin_mm)&nbsp;or&nbsp;margin_mm&nbsp;&lt;&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;margin_mm&nbsp;must&nbsp;be&nbsp;a&nbsp;finite&nbsp;non-negative&nbsp;number&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;Image&nbsp;=&nbsp;_load_pillow()</code></td><td>오른쪽 표현을 계산해 `Image` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;resampling&nbsp;=&nbsp;getattr(Image,&nbsp;&quot;Resampling&quot;,&nbsp;Image).LANCZOS</code></td><td>오른쪽 표현을 계산해 `resampling` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;pages:&nbsp;List[object]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `pages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;margin_px&nbsp;=&nbsp;int(round(float(margin_mm)&nbsp;/&nbsp;25.4&nbsp;*&nbsp;dpi))</code></td><td>오른쪽 표현을 계산해 `margin_px` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;image_path&nbsp;in&nbsp;image_paths:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;rgb&nbsp;=&nbsp;_as_rgb(load_image(Path(image_path)))</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;Image.fromarray(rgb,&nbsp;mode=&quot;RGB&quot;)</code></td><td>오른쪽 표현을 계산해 `image` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;page_width,&nbsp;page_height&nbsp;=&nbsp;_page_dimensions(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image.width,&nbsp;image.height,&nbsp;orientation,&nbsp;dpi</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;available_width&nbsp;=&nbsp;page_width&nbsp;-&nbsp;2&nbsp;*&nbsp;margin_px</code></td><td>오른쪽 표현을 계산해 `available_width` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;available_height&nbsp;=&nbsp;page_height&nbsp;-&nbsp;2&nbsp;*&nbsp;margin_px</code></td><td>오른쪽 표현을 계산해 `available_height` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;available_width&nbsp;&lt;=&nbsp;0&nbsp;or&nbsp;available_height&nbsp;&lt;=&nbsp;0:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;ValueError(&quot;margin&nbsp;leaves&nbsp;no&nbsp;printable&nbsp;area&nbsp;on&nbsp;the&nbsp;page&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;scale&nbsp;=&nbsp;min(available_width&nbsp;/&nbsp;image.width,&nbsp;available_height&nbsp;/&nbsp;image.height)</code></td><td>오른쪽 표현을 계산해 `scale` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;fitted_size&nbsp;=&nbsp;(</code></td><td>오른쪽 표현을 계산해 `fitted_size` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;max(1,&nbsp;int(round(image.width&nbsp;*&nbsp;scale))),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;max(1,&nbsp;int(round(image.height&nbsp;*&nbsp;scale))),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;fitted&nbsp;=&nbsp;image.resize(fitted_size,&nbsp;resampling)</code></td><td>오른쪽 표현을 계산해 `fitted` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;page&nbsp;=&nbsp;Image.new(&quot;RGB&quot;,&nbsp;(page_width,&nbsp;page_height),&nbsp;&quot;white&quot;)</code></td><td>오른쪽 표현을 계산해 `page` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;offset&nbsp;=&nbsp;((page_width&nbsp;-&nbsp;fitted.width)&nbsp;//&nbsp;2,&nbsp;(page_height&nbsp;-&nbsp;fitted.height)&nbsp;//&nbsp;2)</code></td><td>오른쪽 표현을 계산해 `offset` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;page.paste(fitted,&nbsp;offset)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;pages.append(page)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output_path.parent.mkdir(parents=True,&nbsp;exist_ok=True)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;first,&nbsp;remaining&nbsp;=&nbsp;pages[0],&nbsp;pages[1:]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;first.save(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;str(output_path),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;PDF&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;save_all=True,</code></td><td>오른쪽 표현을 계산해 `save_all` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;append_images=remaining,</code></td><td>오른쪽 표현을 계산해 `append_images` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;resolution=float(dpi),</code></td><td>오른쪽 표현을 계산해 `resolution` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;len(inspect_generated_pdf(output_path))&nbsp;!=&nbsp;len(pages):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise&nbsp;OSError(&quot;generated&nbsp;PDF&nbsp;page&nbsp;count&nbsp;does&nbsp;not&nbsp;match&nbsp;the&nbsp;input&nbsp;image&nbsp;count&quot;)</code></td><td>계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;output_path</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
</tbody></table>

</details>

## 7. 테스트 파일을 공부하는 순서

테스트는 구현 뒤에 별도로 읽는 파일이 아니라 각 모듈의 **실행 가능한 사용 설명서**다. 다음 짝으로 읽는다.

| 구현 | 함께 볼 테스트 | 확인할 계약 |
|---|---|---|
| `config.py`, `dataset.py` | `test_smoke.py` | 패키지 import, 기본값, 20장 구성 |
| `image_io.py`, `preprocessing.py` | `test_preprocessing.py` | dtype/shape, 한글 경로, 손상 파일, Canny 범위 |
| `detection.py`, `geometry.py`, `pipeline.py` | `test_detection_geometry.py` | 사각형, 점 순서, warp, 성공·미검출 |
| `eda.py` | `test_eda.py` | 밝기·histogram 계산 |
| `evaluation.py` | `test_evaluation.py` | strict 성공률 정책 |
| `gui.py` | `test_gui.py` | 이벤트·저장·창 정리 |
| Phase 08 모듈 | `test_optional_features.py` | 수치 오차·PDF·웹캠 자원 |

## 8. 모든 테스트 코드 줄별 해설

### 1/7. `tests/test_smoke.py`

- **역할:** 패키지와 데이터 smoke test
- **왜 존재하는가:** 기본 import, 설정, 20장 데이터 계약 보증
- **상호작용:** __init__, config, dataset
- **가져오는 모듈:** `sys`, `unittest`, `copy`, `json`, `pathlib`, `document_scanner`, `document_scanner`, `document_scanner.cli`, `document_scanner.config`
- **주요 정의:** `PackageSmokeTest`
- **원본 줄 수:** 78

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Smoke&nbsp;tests&nbsp;for&nbsp;the&nbsp;Phase&nbsp;00&nbsp;package&nbsp;contracts.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;sys</code></td><td>`sys` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;unittest</code></td><td>`unittest` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;copy</code></td><td>`copy` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;json</code></td><td>`json` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>SRC_DIR&nbsp;=&nbsp;Path(__file__).resolve().parents[1]&nbsp;/&nbsp;&quot;src&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>if&nbsp;str(SRC_DIR)&nbsp;not&nbsp;in&nbsp;sys.path:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sys.path.insert(0,&nbsp;str(SRC_DIR))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>import&nbsp;document_scanner&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner  # noqa: E402` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>from&nbsp;document_scanner&nbsp;import&nbsp;(&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner` 모듈에서 `(  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;detection,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;dataset,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;evaluation,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;geometry,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;image_io,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;pipeline,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;postprocessing,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;preprocessing,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>from&nbsp;document_scanner.cli&nbsp;import&nbsp;DEFAULT_DATASET_DIR&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.cli` 모듈에서 `DEFAULT_DATASET_DIR  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>from&nbsp;document_scanner.config&nbsp;import&nbsp;ScannerConfig&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.config` 모듈에서 `ScannerConfig  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>class&nbsp;PackageSmokeTest(unittest.TestCase):</code></td><td>`PackageSmokeTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_package_exports_version(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_package_exports_version`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(document_scanner.__version__,&nbsp;&quot;0.1.0&quot;)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_stage_modules_import(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_stage_modules_import`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;modules&nbsp;=&nbsp;(</code></td><td>오른쪽 표현을 계산해 `modules` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image_io,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;dataset,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;preprocessing,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;detection,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;geometry,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;postprocessing,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;pipeline,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;evaluation,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(all(module.__doc__&nbsp;for&nbsp;module&nbsp;in&nbsp;modules))</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_default_config_is_valid(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_default_config_is_valid`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ScannerConfig().validate()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_invalid_even_blur_kernel_is_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_invalid_even_blur_kernel_is_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ScannerConfig(blur_kernel=4).validate()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_standard_dataset_contains_twenty_png_files(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_standard_dataset_contains_twenty_png_files`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;png_files&nbsp;=&nbsp;list(DEFAULT_DATASET_DIR.glob(&quot;*.png&quot;))</code></td><td>오른쪽 표현을 계산해 `png_files` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(len(png_files),&nbsp;20)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_dataset_metadata_is_valid(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_dataset_metadata_is_valid`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;metadata_path&nbsp;=&nbsp;SRC_DIR.parents[0]&nbsp;/&nbsp;&quot;data&quot;&nbsp;/&nbsp;&quot;metadata&quot;&nbsp;/&nbsp;&quot;dataset.json&quot;</code></td><td>오른쪽 표현을 계산해 `metadata_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report&nbsp;=&nbsp;dataset.validate_metadata(metadata_path,&nbsp;SRC_DIR.parents[0])</code></td><td>오른쪽 표현을 계산해 `report` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(report.is_valid,&nbsp;report.format_text())</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(report.total_records,&nbsp;20)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(report.group_counts,&nbsp;dataset.EXPECTED_GROUP_COUNTS)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_duplicate_metadata_id_is_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_duplicate_metadata_id_is_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;project_root&nbsp;=&nbsp;SRC_DIR.parents[0]</code></td><td>오른쪽 표현을 계산해 `project_root` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;metadata_path&nbsp;=&nbsp;project_root&nbsp;/&nbsp;&quot;data&quot;&nbsp;/&nbsp;&quot;metadata&quot;&nbsp;/&nbsp;&quot;dataset.json&quot;</code></td><td>오른쪽 표현을 계산해 `metadata_path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;metadata_path.open(&quot;r&quot;,&nbsp;encoding=&quot;utf-8&quot;)&nbsp;as&nbsp;stream:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;json.load(stream)</code></td><td>JSON 파일을 Python 자료구조로 읽습니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;modified&nbsp;=&nbsp;copy.deepcopy(payload)</code></td><td>오른쪽 표현을 계산해 `modified` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;modified[&quot;records&quot;][1][&quot;id&quot;]&nbsp;=&nbsp;modified[&quot;records&quot;][0][&quot;id&quot;]</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;report&nbsp;=&nbsp;dataset.validate_payload(modified,&nbsp;project_root,&nbsp;metadata_path)</code></td><td>오른쪽 표현을 계산해 `report` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertFalse(report.is_valid)</code></td><td>테스트의 `assertFalse` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(any(&quot;duplicate&nbsp;id&quot;&nbsp;in&nbsp;error&nbsp;for&nbsp;error&nbsp;in&nbsp;report.errors))</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;unittest.main()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 2/7. `tests/test_preprocessing.py`

- **역할:** 입출력·전처리 테스트
- **왜 존재하는가:** 정상 배열, 한글 경로, 손상 파일, 파라미터 오류 보증
- **상호작용:** image_io, preprocessing
- **가져오는 모듈:** `sys`, `tempfile`, `unittest`, `pathlib`, `cv2`, `numpy`, `document_scanner.config`, `document_scanner.image_io`, `document_scanner.preprocessing`
- **주요 정의:** `PreprocessingTest`
- **원본 줄 수:** 94

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Tests&nbsp;for&nbsp;loading,&nbsp;preprocessing&nbsp;stages,&nbsp;and&nbsp;parameter&nbsp;boundaries.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;sys</code></td><td>`sys` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;tempfile</code></td><td>`tempfile` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;unittest</code></td><td>`unittest` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>SRC_DIR&nbsp;=&nbsp;Path(__file__).resolve().parents[1]&nbsp;/&nbsp;&quot;src&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>if&nbsp;str(SRC_DIR)&nbsp;not&nbsp;in&nbsp;sys.path:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sys.path.insert(0,&nbsp;str(SRC_DIR))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>from&nbsp;document_scanner.config&nbsp;import&nbsp;ScannerConfig&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.config` 모듈에서 `ScannerConfig  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>from&nbsp;document_scanner.image_io&nbsp;import&nbsp;load_image,&nbsp;save_image&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.image_io` 모듈에서 `load_image, save_image  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>from&nbsp;document_scanner.preprocessing&nbsp;import&nbsp;(&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.preprocessing` 모듈에서 `(  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;canny_edges,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;gaussian_blur,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;preprocess_image,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;to_grayscale,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>class&nbsp;PreprocessingTest(unittest.TestCase):</code></td><td>`PreprocessingTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;setUp(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`setUp`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.color&nbsp;=&nbsp;np.zeros((80,&nbsp;120,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.rectangle(self.color,&nbsp;(20,&nbsp;15),&nbsp;(100,&nbsp;65),&nbsp;(255,&nbsp;255,&nbsp;255),&nbsp;thickness=3)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_pipeline_returns_all_stages_without_mutation(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_pipeline_returns_all_stages_without_mutation`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;original&nbsp;=&nbsp;self.color.copy()</code></td><td>오른쪽 표현을 계산해 `original` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;preprocess_image(self.color,&nbsp;ScannerConfig())</code></td><td>오른쪽 표현을 계산해 `result` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(self.color,&nbsp;original)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(result.original.shape,&nbsp;(80,&nbsp;120,&nbsp;3))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;stage&nbsp;in&nbsp;(result.grayscale,&nbsp;result.blurred,&nbsp;result.edges):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(stage.shape,&nbsp;(80,&nbsp;120))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(stage.dtype,&nbsp;np.uint8)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertGreater(np.count_nonzero(result.edges),&nbsp;0)</code></td><td>테스트의 `assertGreater` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_grayscale_input_is_copied(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_grayscale_input_is_copied`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;np.zeros((4,&nbsp;5),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;converted&nbsp;=&nbsp;to_grayscale(gray)</code></td><td>오른쪽 표현을 계산해 `converted` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNot(converted,&nbsp;gray)</code></td><td>테스트의 `assertIsNot` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(converted,&nbsp;gray)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_bgra_input_is_supported(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_bgra_input_is_supported`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;bgra&nbsp;=&nbsp;np.zeros((4,&nbsp;5,&nbsp;4),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(to_grayscale(bgra).shape,&nbsp;(4,&nbsp;5))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_zero_and_even_blur_kernels_are_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_zero_and_even_blur_kernels_are_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;np.zeros((5,&nbsp;5),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;kernel&nbsp;in&nbsp;(0,&nbsp;2,&nbsp;-1):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.subTest(kernel=kernel),&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gaussian_blur(gray,&nbsp;kernel)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_reversed_or_equal_canny_thresholds_are_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_reversed_or_equal_canny_thresholds_are_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;np.zeros((5,&nbsp;5),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;low,&nbsp;high&nbsp;in&nbsp;((150,&nbsp;50),&nbsp;(50,&nbsp;50),&nbsp;(-1,&nbsp;50),&nbsp;(0,&nbsp;256)):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.subTest(low=low,&nbsp;high=high),&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;canny_edges(gray,&nbsp;low,&nbsp;high)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_empty_and_unsupported_images_are_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_empty_and_unsupported_images_are_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;image&nbsp;in&nbsp;(</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.array([],&nbsp;dtype=np.uint8),</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.zeros((2,&nbsp;2,&nbsp;2),&nbsp;dtype=np.uint8),</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.zeros((2,&nbsp;2,&nbsp;3),&nbsp;dtype=np.float32),</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;):</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.subTest(shape=image.shape,&nbsp;dtype=image.dtype),&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;preprocess_image(image,&nbsp;ScannerConfig())</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_unicode_path_round_trip(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_unicode_path_round_trip`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;tempfile.TemporaryDirectory()&nbsp;as&nbsp;directory:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;path&nbsp;=&nbsp;Path(directory)&nbsp;/&nbsp;&quot;한글&nbsp;테스트.png&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;save_image(path,&nbsp;self.color)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;loaded&nbsp;=&nbsp;load_image(path)</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(loaded,&nbsp;self.color)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_missing_and_unsupported_paths_are_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_missing_and_unsupported_paths_are_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;load_image(Path(&quot;missing.png&quot;))</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;load_image(Path(&quot;unsupported.gif&quot;))</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_corrupted_supported_image_is_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_corrupted_supported_image_is_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;tempfile.TemporaryDirectory()&nbsp;as&nbsp;directory:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;path&nbsp;=&nbsp;Path(directory)&nbsp;/&nbsp;&quot;손상&nbsp;이미지.png&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;path.write_bytes(b&quot;this&nbsp;is&nbsp;not&nbsp;a&nbsp;PNG&quot;)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaisesRegex(ValueError,&nbsp;&quot;could&nbsp;not&nbsp;decode&quot;):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;load_image(path)</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;unittest.main()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
</tbody></table>

</details>

### 3/7. `tests/test_detection_geometry.py`

- **역할:** 검출·기하·통합 테스트
- **왜 존재하는가:** 24개 점 순열, 강한 원근, 합성 문서 전체 파이프라인 보증
- **상호작용:** detection, geometry, pipeline
- **가져오는 모듈:** `itertools`, `sys`, `unittest`, `pathlib`, `cv2`, `numpy`, `document_scanner.config`, `document_scanner.detection`, `document_scanner.geometry`, `document_scanner.models`, `document_scanner.pipeline`, `document_scanner.postprocessing`, `document_scanner.preprocessing`
- **주요 정의:** `GeometryTest`, `DetectionAndPipelineTest`
- **원본 줄 수:** 124

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Tests&nbsp;for&nbsp;document&nbsp;contour&nbsp;detection&nbsp;and&nbsp;perspective&nbsp;geometry.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;itertools</code></td><td>`itertools` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;sys</code></td><td>`sys` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;unittest</code></td><td>`unittest` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>SRC_DIR&nbsp;=&nbsp;Path(__file__).resolve().parents[1]&nbsp;/&nbsp;&quot;src&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>if&nbsp;str(SRC_DIR)&nbsp;not&nbsp;in&nbsp;sys.path:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sys.path.insert(0,&nbsp;str(SRC_DIR))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>from&nbsp;document_scanner.config&nbsp;import&nbsp;ScannerConfig&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.config` 모듈에서 `ScannerConfig  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>from&nbsp;document_scanner.detection&nbsp;import&nbsp;(&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.detection` 모듈에서 `(  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;draw_document_overlay,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;find_document_candidate,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>from&nbsp;document_scanner.geometry&nbsp;import&nbsp;compute_output_size,&nbsp;order_points,&nbsp;warp_document&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.geometry` 모듈에서 `compute_output_size, order_points, warp_document  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>from&nbsp;document_scanner.models&nbsp;import&nbsp;ScanStatus&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.models` 모듈에서 `ScanStatus  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>from&nbsp;document_scanner.pipeline&nbsp;import&nbsp;scan_image&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.pipeline` 모듈에서 `scan_image  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>from&nbsp;document_scanner.postprocessing&nbsp;import&nbsp;adaptive_threshold&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.postprocessing` 모듈에서 `adaptive_threshold  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>from&nbsp;document_scanner.preprocessing&nbsp;import&nbsp;preprocess_image&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.preprocessing` 모듈에서 `preprocess_image  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>class&nbsp;GeometryTest(unittest.TestCase):</code></td><td>`GeometryTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_all_point_permutations_have_identical_order(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_all_point_permutations_have_identical_order`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;expected&nbsp;=&nbsp;np.array([[20,&nbsp;10],&nbsp;[110,&nbsp;20],&nbsp;[100,&nbsp;80],&nbsp;[10,&nbsp;70]],&nbsp;dtype=np.float32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;permutation&nbsp;in&nbsp;itertools.permutations(expected.tolist()):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.subTest(permutation=permutation):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(order_points(np.array(permutation)),&nbsp;expected)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_symmetric_diamond_uses_deterministic_tie_break(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_symmetric_diamond_uses_deterministic_tie_break`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;points&nbsp;=&nbsp;np.array([[0,&nbsp;50],&nbsp;[50,&nbsp;100],&nbsp;[100,&nbsp;50],&nbsp;[50,&nbsp;0]],&nbsp;dtype=np.float32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;expected&nbsp;=&nbsp;np.array([[50,&nbsp;0],&nbsp;[100,&nbsp;50],&nbsp;[50,&nbsp;100],&nbsp;[0,&nbsp;50]],&nbsp;dtype=np.float32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;permutation&nbsp;in&nbsp;itertools.permutations(points.tolist()):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(order_points(np.array(permutation)),&nbsp;expected)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_duplicate_and_collinear_points_are_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_duplicate_and_collinear_points_are_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;order_points(np.array([[0,&nbsp;0],&nbsp;[1,&nbsp;0],&nbsp;[1,&nbsp;0],&nbsp;[0,&nbsp;1]],&nbsp;dtype=np.float32))</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;order_points(np.array([[0,&nbsp;0],&nbsp;[1,&nbsp;0],&nbsp;[2,&nbsp;0],&nbsp;[3,&nbsp;0]],&nbsp;dtype=np.float32))</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;order_points(np.array([[0,&nbsp;0],&nbsp;[10,&nbsp;0],&nbsp;[0,&nbsp;10],&nbsp;[2,&nbsp;2]],&nbsp;dtype=np.float32))</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_output_size_preserves_pixel_endpoints(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_output_size_preserves_pixel_endpoints`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;points&nbsp;=&nbsp;np.array([[10,&nbsp;20],&nbsp;[209,&nbsp;20],&nbsp;[209,&nbsp;119],&nbsp;[10,&nbsp;119]],&nbsp;dtype=np.float32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(compute_output_size(points),&nbsp;(200,&nbsp;100))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_output_size_preserves_landscape_and_portrait_orientation(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_output_size_preserves_landscape_and_portrait_orientation`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;landscape&nbsp;=&nbsp;np.array([[20,&nbsp;30],&nbsp;[319,&nbsp;30],&nbsp;[319,&nbsp;129],&nbsp;[20,&nbsp;129]],&nbsp;dtype=np.float32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;portrait&nbsp;=&nbsp;np.array([[30,&nbsp;20],&nbsp;[129,&nbsp;20],&nbsp;[129,&nbsp;319],&nbsp;[30,&nbsp;319]],&nbsp;dtype=np.float32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(compute_output_size(landscape),&nbsp;(300,&nbsp;100))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(compute_output_size(portrait),&nbsp;(100,&nbsp;300))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_output_size_uses_longer_opposite_sides_under_strong_perspective(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_output_size_uses_longer_opposite_sides_under_strong_perspective`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;points&nbsp;=&nbsp;np.array([[100,&nbsp;20],&nbsp;[220,&nbsp;45],&nbsp;[300,&nbsp;340],&nbsp;[20,&nbsp;340]],&nbsp;dtype=np.float32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;width,&nbsp;height&nbsp;=&nbsp;compute_output_size(points)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(width,&nbsp;281)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertGreater(height,&nbsp;300)</code></td><td>테스트의 `assertGreater` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_warp_returns_ordered_points_and_expected_shape(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_warp_returns_ordered_points_and_expected_shape`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.zeros((140,&nbsp;240,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image[20:120,&nbsp;10:210]&nbsp;=&nbsp;255</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;points&nbsp;=&nbsp;np.array([[209,&nbsp;119],&nbsp;[10,&nbsp;20],&nbsp;[10,&nbsp;119],&nbsp;[209,&nbsp;20]],&nbsp;dtype=np.float32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;warped,&nbsp;ordered&nbsp;=&nbsp;warp_document(image,&nbsp;points)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(warped.shape,&nbsp;(100,&nbsp;200,&nbsp;3))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ordered,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.array([[10,&nbsp;20],&nbsp;[209,&nbsp;20],&nbsp;[209,&nbsp;119],&nbsp;[10,&nbsp;119]],&nbsp;dtype=np.float32),</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>class&nbsp;DetectionAndPipelineTest(unittest.TestCase):</code></td><td>`DetectionAndPipelineTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;@staticmethod</code></td><td>바로 아래 정의에 decorator를 적용해 동작이나 메타데이터를 추가합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;synthetic_document()&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`synthetic_document`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.zeros((400,&nbsp;500,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;corners&nbsp;=&nbsp;np.array([[80,&nbsp;60],&nbsp;[420,&nbsp;40],&nbsp;[450,&nbsp;330],&nbsp;[50,&nbsp;350]],&nbsp;dtype=np.int32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.fillConvexPoly(image,&nbsp;corners,&nbsp;(245,&nbsp;245,&nbsp;245))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.rectangle(image,&nbsp;(130,&nbsp;120),&nbsp;(370,&nbsp;280),&nbsp;(30,&nbsp;30,&nbsp;30),&nbsp;thickness=4)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.putText(image,&nbsp;&quot;TEST&quot;,&nbsp;(170,&nbsp;210),&nbsp;cv2.FONT_HERSHEY_SIMPLEX,&nbsp;1.5,&nbsp;(20,&nbsp;20,&nbsp;20),&nbsp;3)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;image</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_largest_document_quadrilateral_is_detected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_largest_document_quadrilateral_is_detected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;self.synthetic_document()</code></td><td>오른쪽 표현을 계산해 `image` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stages&nbsp;=&nbsp;preprocess_image(image,&nbsp;ScannerConfig())</code></td><td>오른쪽 표현을 계산해 `stages` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;candidate&nbsp;=&nbsp;find_document_candidate(stages.edges,&nbsp;0.10,&nbsp;0.02)</code></td><td>오른쪽 표현을 계산해 `candidate` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNotNone(candidate)</code></td><td>테스트의 `assertIsNotNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;assert&nbsp;candidate&nbsp;is&nbsp;not&nbsp;None</code></td><td>개발 중 반드시 참이어야 하는 조건을 확인합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertGreater(candidate.area_ratio,&nbsp;0.45)</code></td><td>테스트의 `assertGreater` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(candidate.corners.shape,&nbsp;(4,&nbsp;2))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;overlay&nbsp;=&nbsp;draw_document_overlay(image,&nbsp;candidate.corners)</code></td><td>오른쪽 표현을 계산해 `overlay` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(overlay.shape,&nbsp;image.shape)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertGreater(np.count_nonzero(overlay[:,&nbsp;:,&nbsp;2]&nbsp;&gt;&nbsp;overlay[:,&nbsp;:,&nbsp;1]),&nbsp;0)</code></td><td>테스트의 `assertGreater` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_complete_pipeline_succeeds_on_synthetic_document(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_complete_pipeline_succeeds_on_synthetic_document`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;scan_image(self.synthetic_document(),&nbsp;ScannerConfig())</code></td><td>공통 핵심 파이프라인을 호출해 ScanResult를 받습니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(result.status,&nbsp;ScanStatus.SUCCESS,&nbsp;result.message)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNotNone(result.corners)</code></td><td>테스트의 `assertIsNotNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNotNone(result.stages.contour_overlay)</code></td><td>테스트의 `assertIsNotNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNotNone(result.stages.warped)</code></td><td>테스트의 `assertIsNotNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNotNone(result.stages.final)</code></td><td>테스트의 `assertIsNotNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;assert&nbsp;result.stages.final&nbsp;is&nbsp;not&nbsp;None</code></td><td>개발 중 반드시 참이어야 하는 조건을 확인합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(set(np.unique(result.stages.final)).issubset({0,&nbsp;255}))</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_blank_image_returns_document_not_found(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_blank_image_returns_document_not_found`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;blank&nbsp;=&nbsp;np.zeros((200,&nbsp;300,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result&nbsp;=&nbsp;scan_image(blank,&nbsp;ScannerConfig())</code></td><td>공통 핵심 파이프라인을 호출해 ScanResult를 받습니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(result.status,&nbsp;ScanStatus.DOCUMENT_NOT_FOUND)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNone(result.stages.warped)</code></td><td>테스트의 `assertIsNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNone(result.stages.final)</code></td><td>테스트의 `assertIsNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_adaptive_threshold_validates_block_size(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_adaptive_threshold_validates_block_size`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.full((20,&nbsp;30),&nbsp;127,&nbsp;dtype=np.uint8)</code></td><td>지정 값으로 채운 배열을 생성합니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;block_size&nbsp;in&nbsp;(0,&nbsp;2,&nbsp;21):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.subTest(block_size=block_size),&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;adaptive_threshold(image,&nbsp;block_size,&nbsp;10.0)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;unittest.main()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
</tbody></table>

</details>

### 4/7. `tests/test_eda.py`

- **역할:** EDA 수치 테스트
- **왜 존재하는가:** Gray 변환, histogram, 비율과 잘못된 입력 보증
- **상호작용:** eda
- **가져오는 모듈:** `sys`, `unittest`, `pathlib`, `numpy`, `document_scanner.eda`
- **주요 정의:** `EdaCalculationTest`
- **원본 줄 수:** 57

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Unit&nbsp;tests&nbsp;for&nbsp;deterministic&nbsp;EDA&nbsp;calculations.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;sys</code></td><td>`sys` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;unittest</code></td><td>`unittest` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>SRC_DIR&nbsp;=&nbsp;Path(__file__).resolve().parents[1]&nbsp;/&nbsp;&quot;src&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>if&nbsp;str(SRC_DIR)&nbsp;not&nbsp;in&nbsp;sys.path:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sys.path.insert(0,&nbsp;str(SRC_DIR))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>from&nbsp;document_scanner.eda&nbsp;import&nbsp;compute_statistics,&nbsp;to_grayscale&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.eda` 모듈에서 `compute_statistics, to_grayscale  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>class&nbsp;EdaCalculationTest(unittest.TestCase):</code></td><td>`EdaCalculationTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_bgr_to_grayscale_uses_luminance_weights(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_bgr_to_grayscale_uses_luminance_weights`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.array([[[0,&nbsp;0,&nbsp;255],&nbsp;[0,&nbsp;255,&nbsp;0],&nbsp;[255,&nbsp;0,&nbsp;0]]],&nbsp;dtype=np.uint8)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;original&nbsp;=&nbsp;image.copy()</code></td><td>오른쪽 표현을 계산해 `original` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;to_grayscale(image)</code></td><td>오른쪽 표현을 계산해 `gray` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(gray,&nbsp;np.array([[76,&nbsp;150,&nbsp;29]],&nbsp;dtype=np.uint8))</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(image,&nbsp;original)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_grayscale_input_is_copied(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_grayscale_input_is_copied`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.array([[0,&nbsp;255]],&nbsp;dtype=np.uint8)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;to_grayscale(image)</code></td><td>오른쪽 표현을 계산해 `gray` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNot(gray,&nbsp;image)</code></td><td>테스트의 `assertIsNot` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(gray,&nbsp;image)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_histogram_and_ratios(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_histogram_and_ratios`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;np.array([[0,&nbsp;63],&nbsp;[64,&nbsp;255]],&nbsp;dtype=np.uint8)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;stats,&nbsp;histogram&nbsp;=&nbsp;compute_statistics(gray)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(int(histogram.sum()),&nbsp;4)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(int(histogram[0]),&nbsp;1)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(int(histogram[63]),&nbsp;1)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(int(histogram[64]),&nbsp;1)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(int(histogram[255]),&nbsp;1)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(stats[&quot;dark_pixel_ratio&quot;],&nbsp;0.5)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(stats[&quot;bright_pixel_ratio&quot;],&nbsp;0.25)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_empty_image_is_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_empty_image_is_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;compute_statistics(np.array([],&nbsp;dtype=np.uint8))</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_non_uint8_image_is_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_non_uint8_image_is_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;to_grayscale(np.zeros((2,&nbsp;2,&nbsp;3),&nbsp;dtype=np.float32))</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_unsupported_channel_count_is_rejected(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_unsupported_channel_count_is_rejected`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;to_grayscale(np.zeros((2,&nbsp;2,&nbsp;2),&nbsp;dtype=np.uint8))</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;unittest.main()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
</tbody></table>

</details>

### 5/7. `tests/test_evaluation.py`

- **역할:** 평가 정책 테스트
- **왜 존재하는가:** partial의 공식 실패 처리와 미검수 분모 제외 보증
- **상호작용:** evaluation
- **가져오는 모듈:** `sys`, `unittest`, `pathlib`, `document_scanner.evaluation`
- **주요 정의:** `EvaluationSummaryTest`
- **원본 줄 수:** 46

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Tests&nbsp;for&nbsp;strict&nbsp;evaluation&nbsp;labels&nbsp;and&nbsp;summaries.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>import&nbsp;sys</code></td><td>`sys` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;unittest</code></td><td>`unittest` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>SRC_DIR&nbsp;=&nbsp;Path(__file__).resolve().parents[1]&nbsp;/&nbsp;&quot;src&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>if&nbsp;str(SRC_DIR)&nbsp;not&nbsp;in&nbsp;sys.path:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sys.path.insert(0,&nbsp;str(SRC_DIR))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>from&nbsp;document_scanner.evaluation&nbsp;import&nbsp;summarize_labels&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.evaluation` 모듈에서 `summarize_labels  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>class&nbsp;EvaluationSummaryTest(unittest.TestCase):</code></td><td>`EvaluationSummaryTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_partial_counts_as_official_failure(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_partial_counts_as_official_failure`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;records&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `records` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;groups&nbsp;=&nbsp;[&quot;simple&quot;,&nbsp;&quot;shadow&quot;,&nbsp;&quot;steep_angle&quot;,&nbsp;&quot;complex_background&quot;]</code></td><td>오른쪽 표현을 계산해 `groups` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;labels&nbsp;=&nbsp;[&quot;success&quot;,&nbsp;&quot;partial&quot;,&nbsp;&quot;failure&quot;,&nbsp;&quot;success&quot;,&nbsp;&quot;failure&quot;]</code></td><td>오른쪽 표현을 계산해 `labels` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;group&nbsp;in&nbsp;groups:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;label&nbsp;in&nbsp;labels:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;records.append({&quot;evaluation_group&quot;:&nbsp;group,&nbsp;&quot;human_label&quot;:&nbsp;label})</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summaries&nbsp;=&nbsp;summarize_labels(records)</code></td><td>오른쪽 표현을 계산해 `summaries` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;overall&nbsp;=&nbsp;summaries[0]</code></td><td>오른쪽 표현을 계산해 `overall` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(overall[&quot;test_count&quot;],&nbsp;20)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(overall[&quot;success&quot;],&nbsp;8)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(overall[&quot;partial&quot;],&nbsp;4)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(overall[&quot;failure&quot;],&nbsp;8)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(overall[&quot;official_failure&quot;],&nbsp;12)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(overall[&quot;success_rate_percent&quot;],&nbsp;40.0)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;group&nbsp;in&nbsp;summaries[1:]:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(group[&quot;test_count&quot;],&nbsp;5)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(group[&quot;official_failure&quot;],&nbsp;3)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_unreviewed_records_are_excluded_from_rate_denominator(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_unreviewed_records_are_excluded_from_rate_denominator`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;records&nbsp;=&nbsp;[</code></td><td>오른쪽 표현을 계산해 `records` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{&quot;evaluation_group&quot;:&nbsp;&quot;simple&quot;,&nbsp;&quot;human_label&quot;:&nbsp;&quot;success&quot;},</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{&quot;evaluation_group&quot;:&nbsp;&quot;simple&quot;,&nbsp;&quot;human_label&quot;:&nbsp;&quot;unreviewed&quot;},</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary&nbsp;=&nbsp;summarize_labels(records)[0]</code></td><td>오른쪽 표현을 계산해 `summary` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(summary[&quot;reviewed_count&quot;],&nbsp;1)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(summary[&quot;success_rate_percent&quot;],&nbsp;100.0)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;unittest.main()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
</tbody></table>

</details>

### 6/7. `tests/test_gui.py`

- **역할:** GUI 로직 테스트
- **왜 존재하는가:** 트랙바, 표시 축소, 저장 충돌 방지, 이벤트 루프 정리 보증
- **상호작용:** gui
- **가져오는 모듈:** `datetime`, `pathlib`, `sys`, `tempfile`, `unittest`, `unittest.mock`, `cv2`, `numpy`, `document_scanner.config`, `document_scanner.gui`, `document_scanner.image_io`
- **주요 정의:** `GuiLogicTest`
- **원본 줄 수:** 106

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Headless&nbsp;tests&nbsp;for&nbsp;interactive&nbsp;scanner&nbsp;logic&nbsp;and&nbsp;lifecycle.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;datetime&nbsp;import&nbsp;datetime</code></td><td>`datetime` 모듈에서 `datetime` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;sys</code></td><td>`sys` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;tempfile</code></td><td>`tempfile` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>import&nbsp;unittest</code></td><td>`unittest` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>from&nbsp;unittest.mock&nbsp;import&nbsp;patch</code></td><td>`unittest.mock` 모듈에서 `patch` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code>SRC_DIR&nbsp;=&nbsp;Path(__file__).resolve().parents[1]&nbsp;/&nbsp;&quot;src&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>if&nbsp;str(SRC_DIR)&nbsp;not&nbsp;in&nbsp;sys.path:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sys.path.insert(0,&nbsp;str(SRC_DIR))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>from&nbsp;document_scanner.config&nbsp;import&nbsp;ScannerConfig&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.config` 모듈에서 `ScannerConfig  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>from&nbsp;document_scanner.gui&nbsp;import&nbsp;(&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.gui` 모듈에서 `(  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;TRACKBAR_BLUR,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;TRACKBAR_CANNY_HIGH,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;TRACKBAR_CANNY_LOW,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;config_from_trackbar,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;fit_for_display,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;normalize_trackbar_values,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;run_interactive_scanner,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;save_unique_result,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>from&nbsp;document_scanner.image_io&nbsp;import&nbsp;load_image,&nbsp;save_image&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.image_io` 모듈에서 `load_image, save_image  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>class&nbsp;GuiLogicTest(unittest.TestCase):</code></td><td>`GuiLogicTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_trackbar_values_are_normalized(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_trackbar_values_are_normalized`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(normalize_trackbar_values(0,&nbsp;200,&nbsp;100),&nbsp;(1,&nbsp;200,&nbsp;201))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(normalize_trackbar_values(30,&nbsp;255,&nbsp;0),&nbsp;(31,&nbsp;254,&nbsp;255))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(normalize_trackbar_values(6,&nbsp;-1,&nbsp;999),&nbsp;(7,&nbsp;0,&nbsp;255))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_trackbar_config_preserves_other_parameters(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_trackbar_config_preserves_other_parameters`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;base&nbsp;=&nbsp;ScannerConfig(min_contour_area_ratio=0.25,&nbsp;polygon_epsilon_ratio=0.04)</code></td><td>오른쪽 표현을 계산해 `base` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;config&nbsp;=&nbsp;config_from_trackbar(base,&nbsp;8,&nbsp;40,&nbsp;120)</code></td><td>오른쪽 표현을 계산해 `config` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(config.blur_kernel,&nbsp;9)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(config.canny_low,&nbsp;40)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(config.canny_high,&nbsp;120)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(config.min_contour_area_ratio,&nbsp;0.25)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(config.polygon_epsilon_ratio,&nbsp;0.04)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_display_copy_preserves_aspect_ratio_and_source(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_display_copy_preserves_aspect_ratio_and_source`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.zeros((1000,&nbsp;2000,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;display&nbsp;=&nbsp;fit_for_display(image,&nbsp;max_width=500,&nbsp;max_height=500)</code></td><td>오른쪽 표현을 계산해 `display` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(display.shape,&nbsp;(250,&nbsp;500,&nbsp;3))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(image.shape,&nbsp;(1000,&nbsp;2000,&nbsp;3))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_unique_save_avoids_overwrite_and_round_trips(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_unique_save_avoids_overwrite_and_round_trips`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.full((30,&nbsp;40),&nbsp;255,&nbsp;dtype=np.uint8)</code></td><td>지정 값으로 채운 배열을 생성합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;moment&nbsp;=&nbsp;datetime(2026,&nbsp;12,&nbsp;22,&nbsp;12,&nbsp;34,&nbsp;56)</code></td><td>오른쪽 표현을 계산해 `moment` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;tempfile.TemporaryDirectory()&nbsp;as&nbsp;directory:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;first&nbsp;=&nbsp;save_unique_result(image,&nbsp;Path(directory),&nbsp;&quot;한글&nbsp;문서&quot;,&nbsp;moment)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;second&nbsp;=&nbsp;save_unique_result(image,&nbsp;Path(directory),&nbsp;&quot;한글&nbsp;문서&quot;,&nbsp;moment)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertNotEqual(first,&nbsp;second)</code></td><td>테스트의 `assertNotEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(second.stem.endswith(&quot;_001&quot;))</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(load_image(first),&nbsp;image)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(load_image(second),&nbsp;image)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_mocked_event_loop_recalculates_and_cleans_up(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_mocked_event_loop_recalculates_and_cleans_up`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.zeros((240,&nbsp;320,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;corners&nbsp;=&nbsp;np.array([[40,&nbsp;30],&nbsp;[280,&nbsp;30],&nbsp;[280,&nbsp;210],&nbsp;[40,&nbsp;210]],&nbsp;dtype=np.int32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.fillConvexPoly(image,&nbsp;corners,&nbsp;(255,&nbsp;255,&nbsp;255))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;positions&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `positions` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;TRACKBAR_BLUR:&nbsp;5,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;TRACKBAR_CANNY_LOW:&nbsp;50,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;TRACKBAR_CANNY_HIGH:&nbsp;150,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;key_calls&nbsp;=&nbsp;0</code></td><td>오른쪽 표현을 계산해 `key_calls` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;next_key(_delay:&nbsp;int)&nbsp;-&gt;&nbsp;int:</code></td><td>`next_key`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;nonlocal&nbsp;key_calls</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;key_calls&nbsp;+=&nbsp;1</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;key_calls&nbsp;==&nbsp;1:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;positions[TRACKBAR_BLUR]&nbsp;=&nbsp;7</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;positions[TRACKBAR_CANNY_LOW]&nbsp;=&nbsp;40</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;positions[TRACKBAR_CANNY_HIGH]&nbsp;=&nbsp;120</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ord(&quot;s&quot;)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;ord(&quot;q&quot;)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;tempfile.TemporaryDirectory()&nbsp;as&nbsp;directory:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;source&nbsp;=&nbsp;Path(directory)&nbsp;/&nbsp;&quot;source.png&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;save_image(source,&nbsp;image)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;(</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.gui.cv2.namedWindow&quot;),</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.gui.cv2.createTrackbar&quot;),</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.gui.cv2.getTrackbarPos&quot;,&nbsp;side_effect=lambda&nbsp;name,&nbsp;_window:&nbsp;positions[name]),</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.gui.cv2.imshow&quot;)&nbsp;as&nbsp;show,</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.gui.cv2.waitKey&quot;,&nbsp;side_effect=next_key),</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.gui.cv2.destroyAllWindows&quot;)&nbsp;as&nbsp;destroy,</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;):</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary&nbsp;=&nbsp;run_interactive_scanner(source,&nbsp;ScannerConfig(),&nbsp;Path(directory)&nbsp;/&nbsp;&quot;saved&quot;)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(summary.recalculation_count,&nbsp;2)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertGreaterEqual(show.call_count,&nbsp;12)</code></td><td>테스트의 `assertGreaterEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNotNone(summary.saved_path)</code></td><td>테스트의 `assertIsNotNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;assert&nbsp;summary.saved_path&nbsp;is&nbsp;not&nbsp;None</code></td><td>개발 중 반드시 참이어야 하는 조건을 확인합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(summary.saved_path.is_file())</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;destroy.assert_called_once()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;unittest.main()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
</tbody></table>

</details>

### 7/7. `tests/test_optional_features.py`

- **역할:** Phase 08 테스트
- **왜 존재하는가:** NumPy blur, PDF, 모의 웹캠과 자원 해제 보증
- **상호작용:** convolution, pdf_export, webcam
- **가져오는 모듈:** `pathlib`, `sys`, `tempfile`, `unittest`, `unittest.mock`, `cv2`, `numpy`, `document_scanner.config`, `document_scanner.convolution`, `document_scanner.image_io`, `document_scanner.pdf_export`, `document_scanner.models`, `document_scanner.webcam`
- **주요 정의:** `GaussianConvolutionTest`, `PdfExportTest`, `FakeCapture`, `WebcamTest`
- **원본 줄 수:** 159

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Tests&nbsp;for&nbsp;Phase&nbsp;08&nbsp;optional&nbsp;convolution,&nbsp;PDF,&nbsp;and&nbsp;webcam&nbsp;features.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code>import&nbsp;sys</code></td><td>`sys` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;tempfile</code></td><td>`tempfile` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;unittest</code></td><td>`unittest` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>from&nbsp;unittest.mock&nbsp;import&nbsp;patch</code></td><td>`unittest.mock` 모듈에서 `patch` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>import&nbsp;cv2</code></td><td>`cv2` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code>import&nbsp;numpy&nbsp;as&nbsp;np</code></td><td>`numpy as np` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code>SRC_DIR&nbsp;=&nbsp;Path(__file__).resolve().parents[1]&nbsp;/&nbsp;&quot;src&quot;</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>if&nbsp;str(SRC_DIR)&nbsp;not&nbsp;in&nbsp;sys.path:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;sys.path.insert(0,&nbsp;str(SRC_DIR))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>from&nbsp;document_scanner.config&nbsp;import&nbsp;ScannerConfig&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.config` 모듈에서 `ScannerConfig  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>from&nbsp;document_scanner.convolution&nbsp;import&nbsp;(&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.convolution` 모듈에서 `(  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;benchmark_gaussian_methods,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;default_gaussian_sigma,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;gaussian_blur_loop,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;gaussian_blur_vectorized,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;gaussian_kernel,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>from&nbsp;document_scanner.image_io&nbsp;import&nbsp;save_image&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.image_io` 모듈에서 `save_image  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>from&nbsp;document_scanner.pdf_export&nbsp;import&nbsp;export_images_to_pdf,&nbsp;inspect_generated_pdf&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.pdf_export` 모듈에서 `export_images_to_pdf, inspect_generated_pdf  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>from&nbsp;document_scanner.models&nbsp;import&nbsp;ScanStatus&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.models` 모듈에서 `ScanStatus  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>from&nbsp;document_scanner.webcam&nbsp;import&nbsp;(&nbsp;&nbsp;#&nbsp;noqa:&nbsp;E402</code></td><td>`document_scanner.webcam` 모듈에서 `(  # noqa: E402` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;WebcamUnavailableError,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;run_webcam_scanner,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>class&nbsp;GaussianConvolutionTest(unittest.TestCase):</code></td><td>`GaussianConvolutionTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_kernel_is_normalized_and_symmetric(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_kernel_is_normalized_and_symmetric`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;kernel&nbsp;=&nbsp;gaussian_kernel(5)</code></td><td>오른쪽 표현을 계산해 `kernel` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(kernel.shape,&nbsp;(5,&nbsp;5))</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertAlmostEqual(float(kernel.sum()),&nbsp;1.0,&nbsp;places=12)</code></td><td>테스트의 `assertAlmostEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_allclose(kernel,&nbsp;np.flip(kernel),&nbsp;atol=1e-12)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gaussian_kernel(4)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_loop_and_vectorized_match_opencv_with_rounding_tolerance(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_loop_and_vectorized_match_opencv_with_rounding_tolerance`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;random&nbsp;=&nbsp;np.random.default_rng(2026)</code></td><td>오른쪽 표현을 계산해 `random` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray&nbsp;=&nbsp;random.integers(0,&nbsp;256,&nbsp;size=(23,&nbsp;31),&nbsp;dtype=np.uint8)</code></td><td>오른쪽 표현을 계산해 `gray` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;sigma&nbsp;=&nbsp;default_gaussian_sigma(5)</code></td><td>오른쪽 표현을 계산해 `sigma` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;loop&nbsp;=&nbsp;gaussian_blur_loop(gray,&nbsp;5,&nbsp;sigma)</code></td><td>오른쪽 표현을 계산해 `loop` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;vectorized&nbsp;=&nbsp;gaussian_blur_vectorized(gray,&nbsp;5,&nbsp;sigma)</code></td><td>오른쪽 표현을 계산해 `vectorized` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;opencv&nbsp;=&nbsp;cv2.GaussianBlur(</code></td><td>OpenCV 최적화 Gaussian blur를 적용합니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;gray,&nbsp;(5,&nbsp;5),&nbsp;sigmaX=sigma,&nbsp;borderType=cv2.BORDER_DEFAULT</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;np.testing.assert_array_equal(loop,&nbsp;vectorized)</code></td><td>NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertLessEqual(</code></td><td>테스트의 `assertLessEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;int(np.abs(vectorized.astype(np.int16)&nbsp;-&nbsp;opencv.astype(np.int16)).max()),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_benchmark_uses_same_input_and_reports_agreement(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_benchmark_uses_same_input_and_reports_agreement`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;image&nbsp;=&nbsp;np.tile(np.arange(64,&nbsp;dtype=np.uint8),&nbsp;(48,&nbsp;1))</code></td><td>오른쪽 표현을 계산해 `image` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;payload&nbsp;=&nbsp;benchmark_gaussian_methods(image,&nbsp;kernel_size=3,&nbsp;repeats=1,&nbsp;max_dimension=32)</code></td><td>오른쪽 표현을 계산해 `payload` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(payload[&quot;input_shape&quot;],&nbsp;[24,&nbsp;32])</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(payload[&quot;agreement&quot;][&quot;loop_equals_vectorized&quot;])</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertLessEqual(payload[&quot;agreement&quot;][&quot;opencv_max_absolute_error&quot;],&nbsp;1)</code></td><td>테스트의 `assertLessEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(set(payload[&quot;median_ms&quot;]),&nbsp;{&quot;numpy_loop&quot;,&nbsp;&quot;numpy_vectorized&quot;,&nbsp;&quot;opencv&quot;})</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>class&nbsp;PdfExportTest(unittest.TestCase):</code></td><td>`PdfExportTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_multipage_pdf_opens_and_auto_orients_each_page(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_multipage_pdf_opens_and_auto_orients_each_page`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;portrait&nbsp;=&nbsp;np.full((200,&nbsp;100,&nbsp;3),&nbsp;(20,&nbsp;80,&nbsp;220),&nbsp;dtype=np.uint8)</code></td><td>지정 값으로 채운 배열을 생성합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;landscape&nbsp;=&nbsp;np.full((100,&nbsp;200),&nbsp;230,&nbsp;dtype=np.uint8)</code></td><td>지정 값으로 채운 배열을 생성합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;tempfile.TemporaryDirectory()&nbsp;as&nbsp;directory:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;root&nbsp;=&nbsp;Path(directory)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;portrait_path&nbsp;=&nbsp;save_image(root&nbsp;/&nbsp;&quot;portrait.png&quot;,&nbsp;portrait)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;landscape_path&nbsp;=&nbsp;save_image(root&nbsp;/&nbsp;&quot;landscape.png&quot;,&nbsp;landscape)</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output&nbsp;=&nbsp;export_images_to_pdf(</code></td><td>오른쪽 표현을 계산해 `output` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[portrait_path,&nbsp;landscape_path],</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;root&nbsp;/&nbsp;&quot;scans.pdf&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;orientation=&quot;auto&quot;,</code></td><td>오른쪽 표현을 계산해 `orientation` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;margin_mm=12.0,</code></td><td>오른쪽 표현을 계산해 `margin_mm` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;dpi=72,</code></td><td>오른쪽 표현을 계산해 `dpi` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(output.is_file())</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;page_sizes&nbsp;=&nbsp;inspect_generated_pdf(output)</code></td><td>오른쪽 표현을 계산해 `page_sizes` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(len(page_sizes),&nbsp;2)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertLess(page_sizes[0][0],&nbsp;page_sizes[0][1])</code></td><td>테스트의 `assertLess` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertGreater(page_sizes[1][0],&nbsp;page_sizes[1][1])</code></td><td>테스트의 `assertGreater` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_pdf_rejects_empty_inputs_and_invalid_margin(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_pdf_rejects_empty_inputs_and_invalid_margin`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;export_images_to_pdf([],&nbsp;Path(&quot;empty.pdf&quot;))</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;tempfile.TemporaryDirectory()&nbsp;as&nbsp;directory:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;source&nbsp;=&nbsp;save_image(Path(directory)&nbsp;/&nbsp;&quot;source.png&quot;,&nbsp;np.zeros((10,&nbsp;10),&nbsp;dtype=np.uint8))</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaises(ValueError):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;export_images_to_pdf([source],&nbsp;Path(directory)&nbsp;/&nbsp;&quot;bad.pdf&quot;,&nbsp;margin_mm=500.0)</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>class&nbsp;FakeCapture:</code></td><td>`FakeCapture` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;__init__(self,&nbsp;frames,&nbsp;opened:&nbsp;bool&nbsp;=&nbsp;True)&nbsp;-&gt;&nbsp;None:</code></td><td>`__init__`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.frames&nbsp;=&nbsp;list(frames)</code></td><td>오른쪽 표현을 계산해 `self.frames` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.opened&nbsp;=&nbsp;opened</code></td><td>오른쪽 표현을 계산해 `self.opened` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.released&nbsp;=&nbsp;False</code></td><td>오른쪽 표현을 계산해 `self.released` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;isOpened(self)&nbsp;-&gt;&nbsp;bool:</code></td><td>`isOpened`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;self.opened</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;read(self):</code></td><td>`read`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;self.frames:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;False,&nbsp;None</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;True,&nbsp;self.frames.pop(0).copy()</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;release(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`release`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.released&nbsp;=&nbsp;True</code></td><td>오른쪽 표현을 계산해 `self.released` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>class&nbsp;WebcamTest(unittest.TestCase):</code></td><td>`WebcamTest` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;@staticmethod</code></td><td>바로 아래 정의에 decorator를 적용해 동작이나 메타데이터를 추가합니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;document_frame()&nbsp;-&gt;&nbsp;np.ndarray:</code></td><td>`document_frame`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;frame&nbsp;=&nbsp;np.zeros((300,&nbsp;400,&nbsp;3),&nbsp;dtype=np.uint8)</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;corners&nbsp;=&nbsp;np.array([[50,&nbsp;35],&nbsp;[350,&nbsp;35],&nbsp;[350,&nbsp;265],&nbsp;[50,&nbsp;265]],&nbsp;dtype=np.int32)</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.fillConvexPoly(frame,&nbsp;corners,&nbsp;(255,&nbsp;255,&nbsp;255))</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cv2.rectangle(frame,&nbsp;(100,&nbsp;90),&nbsp;(300,&nbsp;210),&nbsp;(20,&nbsp;20,&nbsp;20),&nbsp;4)</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;frame</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_mock_camera_saves_and_releases_resources(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_mock_camera_saves_and_releases_resources`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;fake&nbsp;=&nbsp;FakeCapture([self.document_frame(),&nbsp;self.document_frame()])</code></td><td>오른쪽 표현을 계산해 `fake` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;keys&nbsp;=&nbsp;iter((ord(&quot;s&quot;),&nbsp;ord(&quot;q&quot;)))</code></td><td>오른쪽 표현을 계산해 `keys` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;tempfile.TemporaryDirectory()&nbsp;as&nbsp;directory:</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;(</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.webcam.cv2.imshow&quot;)&nbsp;as&nbsp;show,</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.webcam.cv2.waitKey&quot;,&nbsp;side_effect=lambda&nbsp;_delay:&nbsp;next(keys)),</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;patch(&quot;document_scanner.webcam.cv2.destroyAllWindows&quot;)&nbsp;as&nbsp;destroy,</code></td><td>실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;):</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">131</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;summary&nbsp;=&nbsp;run_webcam_scanner(</code></td><td>오른쪽 표현을 계산해 `summary` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">132</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;0,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">133</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ScannerConfig(),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">134</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Path(directory),</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">135</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;capture_factory=lambda&nbsp;_index:&nbsp;fake,</code></td><td>오른쪽 표현을 계산해 `capture_factory` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">136</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">137</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(summary.frames_processed,&nbsp;2)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">138</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(summary.captures_saved,&nbsp;1)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">139</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(summary.last_status,&nbsp;ScanStatus.SUCCESS)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">140</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertIsNotNone(summary.last_saved_path)</code></td><td>테스트의 `assertIsNotNone` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">141</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertEqual(show.call_count,&nbsp;2)</code></td><td>테스트의 `assertEqual` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">142</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(fake.released)</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">143</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;destroy.assert_called_once()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">144</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">145</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;test_unavailable_camera_has_clear_error_and_releases(self)&nbsp;-&gt;&nbsp;None:</code></td><td>`test_unavailable_camera_has_clear_error_and_releases`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">146</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;fake&nbsp;=&nbsp;FakeCapture([],&nbsp;opened=False)</code></td><td>오른쪽 표현을 계산해 `fake` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">147</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;patch(&quot;document_scanner.webcam.cv2.destroyAllWindows&quot;):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">148</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;with&nbsp;self.assertRaisesRegex(WebcamUnavailableError,&nbsp;&quot;could&nbsp;not&nbsp;be&nbsp;opened&quot;):</code></td><td>파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다.</td></tr>
<tr><td class="line">149</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;run_webcam_scanner(</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
<tr><td class="line">150</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;3,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">151</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ScannerConfig(),</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">152</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Path(&quot;unused&quot;),</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">153</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;capture_factory=lambda&nbsp;_index:&nbsp;fake,</code></td><td>오른쪽 표현을 계산해 `capture_factory` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">154</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">155</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.assertTrue(fake.released)</code></td><td>테스트의 `assertTrue` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다.</td></tr>
<tr><td class="line">156</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">157</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">158</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">159</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;unittest.main()</code></td><td>이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다.</td></tr>
</tbody></table>

</details>

## 9. 문서 생성 도구 줄별 해설

이 가이드 자체를 현재 소스와 동기화하는 도구다. 애플리케이션 실행에는 참여하지 않지만 프로젝트의 Python 코드이므로 누락하지 않고 설명한다.

### 1/1. `scripts/generate_code_study_guide.py`

- **역할:** 학습 문서 생성 도구
- **왜 존재하는가:** 현재 Python 소스를 읽어 줄 번호·원본·한국어 설명 표를 다시 생성
- **상호작용:** src/document_scanner, tests, reports
- **가져오는 모듈:** `__future__`, `ast`, `html`, `re`, `pathlib`, `typing`
- **주요 정의:** `md_escape`, `defined_symbols`, `explain_line`, `imports_for`, `symbol_list`, `source_rows`, `write_header`, `append_file`, `main`
- **원본 줄 수:** 527

<details>
<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>

<table class="code-guide">
<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>
<tbody>
<tr><td class="line">1</td><td class="code"><code>&quot;&quot;&quot;Generate&nbsp;one&nbsp;exhaustive&nbsp;Korean&nbsp;study&nbsp;guide&nbsp;from&nbsp;project&nbsp;Python&nbsp;sources.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">2</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">3</td><td class="code"><code>from&nbsp;__future__&nbsp;import&nbsp;annotations</code></td><td>새 Python의 타입 힌트 문법을 더 안전하게 사용하도록 미래 동작을 활성화합니다.</td></tr>
<tr><td class="line">4</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">5</td><td class="code"><code>import&nbsp;ast</code></td><td>`ast` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">6</td><td class="code"><code>import&nbsp;html</code></td><td>`html` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">7</td><td class="code"><code>import&nbsp;re</code></td><td>`re` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다.</td></tr>
<tr><td class="line">8</td><td class="code"><code>from&nbsp;pathlib&nbsp;import&nbsp;Path</code></td><td>`pathlib` 모듈에서 `Path` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">9</td><td class="code"><code>from&nbsp;typing&nbsp;import&nbsp;Dict,&nbsp;Iterable,&nbsp;List,&nbsp;Tuple</code></td><td>`typing` 모듈에서 `Dict, Iterable, List, Tuple` 이름을 가져와 이 파일에서 사용합니다.</td></tr>
<tr><td class="line">10</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">11</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">12</td><td class="code"><code>ROOT&nbsp;=&nbsp;Path(__file__).resolve().parents[1]</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">13</td><td class="code"><code>OUTPUT&nbsp;=&nbsp;ROOT&nbsp;/&nbsp;&quot;reports&quot;&nbsp;/&nbsp;&quot;code_study_guide.md&quot;</code></td><td>파일 전체에서 공유할 상수 `OUTPUT`의 값을 정의합니다.</td></tr>
<tr><td class="line">14</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">15</td><td class="code"><code>SOURCE_ORDER&nbsp;=&nbsp;[</code></td><td>파일 전체에서 공유할 상수 `SOURCE_ORDER`의 값을 정의합니다.</td></tr>
<tr><td class="line">16</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/__init__.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">17</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/__main__.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">18</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/config.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">19</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/models.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">20</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/image_io.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">21</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/dataset.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">22</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/preprocessing.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">23</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/detection.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">24</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/geometry.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">25</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/postprocessing.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">26</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/pipeline.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">27</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/cli.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">28</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/eda.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">29</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/evaluation.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">30</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/gui.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">31</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/webcam.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">32</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/convolution.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">33</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;src/document_scanner/pdf_export.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">34</td><td class="code"><code>]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">35</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">36</td><td class="code"><code>TEST_ORDER&nbsp;=&nbsp;[</code></td><td>파일 전체에서 공유할 상수 `TEST_ORDER`의 값을 정의합니다.</td></tr>
<tr><td class="line">37</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;tests/test_smoke.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">38</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;tests/test_preprocessing.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">39</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;tests/test_detection_geometry.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">40</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;tests/test_eda.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">41</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;tests/test_evaluation.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">42</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;tests/test_gui.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">43</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;tests/test_optional_features.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">44</td><td class="code"><code>]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">45</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">46</td><td class="code"><code>TOOL_ORDER&nbsp;=&nbsp;[&quot;scripts/generate_code_study_guide.py&quot;]</code></td><td>파일 전체에서 공유할 상수 `TOOL_ORDER`의 값을 정의합니다.</td></tr>
<tr><td class="line">47</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">48</td><td class="code"><code>MODULES:&nbsp;Dict[str,&nbsp;Tuple[str,&nbsp;str,&nbsp;str]]&nbsp;=&nbsp;{</code></td><td>오른쪽 표현을 계산해 `MODULES` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">49</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;__init__.py&quot;:&nbsp;(&quot;패키지의&nbsp;공개&nbsp;입구&quot;,&nbsp;&quot;ScannerConfig와&nbsp;결과&nbsp;모델을&nbsp;짧은&nbsp;경로로&nbsp;외부에&nbsp;공개&quot;,&nbsp;&quot;config,&nbsp;models&quot;),</code></td><td>딕셔너리의 &quot;__init__.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">50</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;__main__.py&quot;:&nbsp;(&quot;`python&nbsp;-m&nbsp;document_scanner`&nbsp;진입점&quot;,&nbsp;&quot;CLI의&nbsp;main을&nbsp;호출하고&nbsp;종료&nbsp;코드를&nbsp;운영체제에&nbsp;전달&quot;,&nbsp;&quot;cli&quot;),</code></td><td>딕셔너리의 &quot;__main__.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">51</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;config.py&quot;:&nbsp;(&quot;중앙&nbsp;파라미터&nbsp;계약&quot;,&nbsp;&quot;모든&nbsp;실행&nbsp;방식이&nbsp;같은&nbsp;기본값과&nbsp;검증&nbsp;규칙을&nbsp;공유&quot;,&nbsp;&quot;preprocessing,&nbsp;pipeline,&nbsp;GUI,&nbsp;평가,&nbsp;웹캠&quot;),</code></td><td>딕셔너리의 &quot;config.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">52</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;models.py&quot;:&nbsp;(&quot;모듈&nbsp;간&nbsp;데이터&nbsp;계약&quot;,&nbsp;&quot;상태,&nbsp;단계별&nbsp;이미지,&nbsp;최종&nbsp;결과를&nbsp;dataclass로&nbsp;전달&quot;,&nbsp;&quot;pipeline,&nbsp;GUI,&nbsp;평가&quot;),</code></td><td>딕셔너리의 &quot;models.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">53</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;image_io.py&quot;:&nbsp;(&quot;이미지&nbsp;입출력&nbsp;경계&quot;,&nbsp;&quot;한글&nbsp;경로를&nbsp;안전하게&nbsp;읽고&nbsp;쓰며&nbsp;배열&nbsp;형식을&nbsp;검증&quot;,&nbsp;&quot;전처리,&nbsp;파이프라인,&nbsp;EDA,&nbsp;GUI,&nbsp;평가,&nbsp;PDF&quot;),</code></td><td>딕셔너리의 &quot;image_io.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">54</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;dataset.py&quot;:&nbsp;(&quot;데이터셋&nbsp;계약과&nbsp;무결성&quot;,&nbsp;&quot;메타데이터&nbsp;스키마,&nbsp;20장&nbsp;구성,&nbsp;경로,&nbsp;PNG&nbsp;크기,&nbsp;해시&nbsp;중복&nbsp;검증&quot;,&nbsp;&quot;CLI,&nbsp;EDA,&nbsp;평가&quot;),</code></td><td>딕셔너리의 &quot;dataset.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">55</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;preprocessing.py&quot;:&nbsp;(&quot;전처리와&nbsp;엣지&quot;,&nbsp;&quot;Gray&nbsp;→&nbsp;Gaussian&nbsp;blur&nbsp;→&nbsp;Canny를&nbsp;순서대로&nbsp;실행&quot;,&nbsp;&quot;pipeline,&nbsp;CLI,&nbsp;convolution&quot;),</code></td><td>딕셔너리의 &quot;preprocessing.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">56</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;detection.py&quot;:&nbsp;(&quot;문서&nbsp;사각형&nbsp;후보&nbsp;검출&quot;,&nbsp;&quot;Closing,&nbsp;contour,&nbsp;면적&nbsp;필터,&nbsp;다각형&nbsp;근사,&nbsp;볼록성&nbsp;검사&quot;,&nbsp;&quot;pipeline&quot;),</code></td><td>딕셔너리의 &quot;detection.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">57</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;geometry.py&quot;:&nbsp;(&quot;네&nbsp;점&nbsp;기하와&nbsp;투시&nbsp;변환&quot;,&nbsp;&quot;점&nbsp;순서&nbsp;정렬,&nbsp;출력&nbsp;크기&nbsp;계산,&nbsp;homography&nbsp;warp&quot;,&nbsp;&quot;pipeline&quot;),</code></td><td>딕셔너리의 &quot;geometry.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">58</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;postprocessing.py&quot;:&nbsp;(&quot;최종&nbsp;스캔&nbsp;강화&quot;,&nbsp;&quot;지역&nbsp;Gaussian&nbsp;임계값으로&nbsp;흑백&nbsp;스캔본&nbsp;생성&quot;,&nbsp;&quot;pipeline&quot;),</code></td><td>딕셔너리의 &quot;postprocessing.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">59</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;pipeline.py&quot;:&nbsp;(&quot;핵심&nbsp;오케스트레이터&quot;,&nbsp;&quot;입출력·전처리·검출·기하·후처리를&nbsp;하나의&nbsp;ScanResult로&nbsp;조립&quot;,&nbsp;&quot;CLI,&nbsp;GUI,&nbsp;평가,&nbsp;웹캠&quot;),</code></td><td>딕셔너리의 &quot;pipeline.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">60</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cli.py&quot;:&nbsp;(&quot;명령행&nbsp;라우터&quot;,&nbsp;&quot;사용자&nbsp;옵션을&nbsp;파싱하고&nbsp;요청한&nbsp;기능&nbsp;모듈로&nbsp;실행을&nbsp;분기&quot;,&nbsp;&quot;패키지&nbsp;실행의&nbsp;최상위&nbsp;진입점&quot;),</code></td><td>딕셔너리의 &quot;cli.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">61</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;eda.py&quot;:&nbsp;(&quot;탐색적&nbsp;데이터&nbsp;분석&quot;,&nbsp;&quot;밝기&nbsp;통계와&nbsp;히스토그램을&nbsp;계산하고&nbsp;CSV/JSON/그래프&nbsp;생성&quot;,&nbsp;&quot;CLI&quot;),</code></td><td>딕셔너리의 &quot;eda.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">62</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;evaluation.py&quot;:&nbsp;(&quot;20장&nbsp;평가와&nbsp;조정&nbsp;실험&quot;,&nbsp;&quot;사람&nbsp;라벨&nbsp;병합,&nbsp;성공률&nbsp;집계,&nbsp;리뷰&nbsp;시트와&nbsp;전이&nbsp;행렬&nbsp;생성&quot;,&nbsp;&quot;CLI,&nbsp;pipeline,&nbsp;dataset&quot;),</code></td><td>딕셔너리의 &quot;evaluation.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">63</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;gui.py&quot;:&nbsp;(&quot;정지&nbsp;이미지&nbsp;대화형&nbsp;UI&quot;,&nbsp;&quot;트랙바&nbsp;재계산,&nbsp;단계별&nbsp;창,&nbsp;충돌&nbsp;없는&nbsp;저장,&nbsp;자원&nbsp;정리&quot;,&nbsp;&quot;CLI,&nbsp;pipeline&quot;),</code></td><td>딕셔너리의 &quot;gui.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">64</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;webcam.py&quot;:&nbsp;(&quot;실시간&nbsp;카메라&nbsp;UI&quot;,&nbsp;&quot;프레임별&nbsp;scan_image&nbsp;호출,&nbsp;미리보기,&nbsp;캡처,&nbsp;카메라&nbsp;해제&quot;,&nbsp;&quot;CLI,&nbsp;GUI&nbsp;유틸리티,&nbsp;pipeline&quot;),</code></td><td>딕셔너리의 &quot;webcam.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">65</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;convolution.py&quot;:&nbsp;(&quot;교육용&nbsp;NumPy&nbsp;Gaussian&quot;,&nbsp;&quot;커널&nbsp;생성,&nbsp;이중&nbsp;루프,&nbsp;벡터화,&nbsp;OpenCV&nbsp;성능&nbsp;비교&quot;,&nbsp;&quot;CLI,&nbsp;preprocessing&quot;),</code></td><td>딕셔너리의 &quot;convolution.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">66</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;pdf_export.py&quot;:&nbsp;(&quot;처리&nbsp;이미지&nbsp;PDF&nbsp;출력&quot;,&nbsp;&quot;A4&nbsp;방향·여백·비율&nbsp;보존,&nbsp;다중&nbsp;페이지&nbsp;저장과&nbsp;구조&nbsp;재검증&quot;,&nbsp;&quot;CLI,&nbsp;image_io&quot;),</code></td><td>딕셔너리의 &quot;pdf_export.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">67</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;test_smoke.py&quot;:&nbsp;(&quot;패키지와&nbsp;데이터&nbsp;smoke&nbsp;test&quot;,&nbsp;&quot;기본&nbsp;import,&nbsp;설정,&nbsp;20장&nbsp;데이터&nbsp;계약&nbsp;보증&quot;,&nbsp;&quot;__init__,&nbsp;config,&nbsp;dataset&quot;),</code></td><td>딕셔너리의 &quot;test_smoke.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">68</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;test_preprocessing.py&quot;:&nbsp;(&quot;입출력·전처리&nbsp;테스트&quot;,&nbsp;&quot;정상&nbsp;배열,&nbsp;한글&nbsp;경로,&nbsp;손상&nbsp;파일,&nbsp;파라미터&nbsp;오류&nbsp;보증&quot;,&nbsp;&quot;image_io,&nbsp;preprocessing&quot;),</code></td><td>딕셔너리의 &quot;test_preprocessing.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">69</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;test_detection_geometry.py&quot;:&nbsp;(&quot;검출·기하·통합&nbsp;테스트&quot;,&nbsp;&quot;24개&nbsp;점&nbsp;순열,&nbsp;강한&nbsp;원근,&nbsp;합성&nbsp;문서&nbsp;전체&nbsp;파이프라인&nbsp;보증&quot;,&nbsp;&quot;detection,&nbsp;geometry,&nbsp;pipeline&quot;),</code></td><td>딕셔너리의 &quot;test_detection_geometry.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">70</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;test_eda.py&quot;:&nbsp;(&quot;EDA&nbsp;수치&nbsp;테스트&quot;,&nbsp;&quot;Gray&nbsp;변환,&nbsp;histogram,&nbsp;비율과&nbsp;잘못된&nbsp;입력&nbsp;보증&quot;,&nbsp;&quot;eda&quot;),</code></td><td>딕셔너리의 &quot;test_eda.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">71</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;test_evaluation.py&quot;:&nbsp;(&quot;평가&nbsp;정책&nbsp;테스트&quot;,&nbsp;&quot;partial의&nbsp;공식&nbsp;실패&nbsp;처리와&nbsp;미검수&nbsp;분모&nbsp;제외&nbsp;보증&quot;,&nbsp;&quot;evaluation&quot;),</code></td><td>딕셔너리의 &quot;test_evaluation.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">72</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;test_gui.py&quot;:&nbsp;(&quot;GUI&nbsp;로직&nbsp;테스트&quot;,&nbsp;&quot;트랙바,&nbsp;표시&nbsp;축소,&nbsp;저장&nbsp;충돌&nbsp;방지,&nbsp;이벤트&nbsp;루프&nbsp;정리&nbsp;보증&quot;,&nbsp;&quot;gui&quot;),</code></td><td>딕셔너리의 &quot;test_gui.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">73</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;test_optional_features.py&quot;:&nbsp;(&quot;Phase&nbsp;08&nbsp;테스트&quot;,&nbsp;&quot;NumPy&nbsp;blur,&nbsp;PDF,&nbsp;모의&nbsp;웹캠과&nbsp;자원&nbsp;해제&nbsp;보증&quot;,&nbsp;&quot;convolution,&nbsp;pdf_export,&nbsp;webcam&quot;),</code></td><td>딕셔너리의 &quot;test_optional_features.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">74</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;generate_code_study_guide.py&quot;:&nbsp;(&quot;학습&nbsp;문서&nbsp;생성&nbsp;도구&quot;,&nbsp;&quot;현재&nbsp;Python&nbsp;소스를&nbsp;읽어&nbsp;줄&nbsp;번호·원본·한국어&nbsp;설명&nbsp;표를&nbsp;다시&nbsp;생성&quot;,&nbsp;&quot;src/document_scanner,&nbsp;tests,&nbsp;reports&quot;),</code></td><td>딕셔너리의 &quot;generate_code_study_guide.py&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">75</td><td class="code"><code>}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">76</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">77</td><td class="code"><code>FUNCTION_HELP&nbsp;=&nbsp;{</code></td><td>파일 전체에서 공유할 상수 `FUNCTION_HELP`의 값을 정의합니다.</td></tr>
<tr><td class="line">78</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;validate_image&quot;:&nbsp;&quot;이미지&nbsp;배열이&nbsp;지원하는&nbsp;dtype과&nbsp;shape인지&nbsp;확인하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;validate_image&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">79</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;load_image&quot;:&nbsp;&quot;경로에서&nbsp;이미지를&nbsp;안전하게&nbsp;읽는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;load_image&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">80</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;save_image&quot;:&nbsp;&quot;이미지를&nbsp;한글&nbsp;경로에도&nbsp;안전하게&nbsp;저장하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;save_image&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">81</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;validate_payload&quot;:&nbsp;&quot;메타데이터&nbsp;객체&nbsp;전체의&nbsp;규칙을&nbsp;검사하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;validate_payload&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">82</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;validate_metadata&quot;:&nbsp;&quot;JSON을&nbsp;읽고&nbsp;최종&nbsp;데이터&nbsp;검증&nbsp;보고서를&nbsp;만드는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;validate_metadata&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">83</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;to_grayscale&quot;:&nbsp;&quot;입력을&nbsp;독립적인&nbsp;1채널&nbsp;밝기&nbsp;이미지로&nbsp;바꾸는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;to_grayscale&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">84</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;gaussian_blur&quot;:&nbsp;&quot;Gaussian&nbsp;필터로&nbsp;작은&nbsp;노이즈를&nbsp;줄이는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;gaussian_blur&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">85</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;canny_edges&quot;:&nbsp;&quot;두&nbsp;임계값으로&nbsp;엣지를&nbsp;검출하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;canny_edges&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">86</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;preprocess_image&quot;:&nbsp;&quot;전처리&nbsp;세&nbsp;단계를&nbsp;연결하고&nbsp;모든&nbsp;중간&nbsp;결과를&nbsp;반환하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;preprocess_image&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">87</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;find_document_candidate&quot;:&nbsp;&quot;가장&nbsp;큰&nbsp;유효&nbsp;볼록&nbsp;사각형을&nbsp;문서&nbsp;후보로&nbsp;선택하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;find_document_candidate&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">88</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;draw_document_overlay&quot;:&nbsp;&quot;선택된&nbsp;네&nbsp;점을&nbsp;원본&nbsp;복사본에&nbsp;빨간&nbsp;선으로&nbsp;그리는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;draw_document_overlay&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">89</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;order_points&quot;:&nbsp;&quot;네&nbsp;점을&nbsp;좌상·우상·우하·좌하&nbsp;순서로&nbsp;직접&nbsp;정렬하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;order_points&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">90</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;compute_output_size&quot;:&nbsp;&quot;마주&nbsp;보는&nbsp;변&nbsp;길이로&nbsp;펼친&nbsp;문서&nbsp;크기를&nbsp;계산하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;compute_output_size&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">91</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;warp_document&quot;:&nbsp;&quot;네&nbsp;점의&nbsp;투시&nbsp;변환으로&nbsp;정면&nbsp;문서&nbsp;이미지를&nbsp;만드는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;warp_document&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">92</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;adaptive_threshold&quot;:&nbsp;&quot;지역&nbsp;밝기에&nbsp;따라&nbsp;흑백&nbsp;스캔본을&nbsp;만드는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;adaptive_threshold&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">93</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;scan_image&quot;:&nbsp;&quot;메모리의&nbsp;한&nbsp;이미지를&nbsp;전체&nbsp;파이프라인으로&nbsp;처리하는&nbsp;핵심&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;scan_image&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">94</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;scan_path&quot;:&nbsp;&quot;파일을&nbsp;읽은&nbsp;뒤&nbsp;scan_image에&nbsp;넘기는&nbsp;경로용&nbsp;어댑터&quot;,</code></td><td>딕셔너리의 &quot;scan_path&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">95</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;save_scan_result&quot;:&nbsp;&quot;가능한&nbsp;모든&nbsp;단계&nbsp;이미지와&nbsp;상태&nbsp;JSON을&nbsp;저장하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;save_scan_result&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">96</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;build_parser&quot;:&nbsp;&quot;CLI&nbsp;옵션과&nbsp;도움말을&nbsp;정의하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;build_parser&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">97</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;check_setup&quot;:&nbsp;&quot;Python·의존성·20장&nbsp;데이터&nbsp;존재를&nbsp;점검하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;check_setup&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">98</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;main&quot;:&nbsp;&quot;CLI&nbsp;인자를&nbsp;해석해&nbsp;해당&nbsp;기능으로&nbsp;분기하는&nbsp;최상위&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;main&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">99</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;run_eda&quot;:&nbsp;&quot;20장&nbsp;전체&nbsp;EDA&nbsp;산출물을&nbsp;생성하는&nbsp;오케스트레이터&quot;,</code></td><td>딕셔너리의 &quot;run_eda&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">100</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;summarize_labels&quot;:&nbsp;&quot;사람&nbsp;라벨을&nbsp;조건별&nbsp;엄격&nbsp;성공률로&nbsp;집계하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;summarize_labels&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">101</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;run_batch_evaluation&quot;:&nbsp;&quot;20장&nbsp;스캔과&nbsp;사람&nbsp;라벨&nbsp;병합을&nbsp;수행하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;run_batch_evaluation&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">102</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;run_parameter_experiments&quot;:&nbsp;&quot;기본/조정&nbsp;설정과&nbsp;이미지&nbsp;간&nbsp;전이를&nbsp;비교하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;run_parameter_experiments&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">103</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;normalize_trackbar_values&quot;:&nbsp;&quot;GUI의&nbsp;원시&nbsp;트랙바&nbsp;값을&nbsp;유효한&nbsp;설정으로&nbsp;보정하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;normalize_trackbar_values&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">104</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;fit_for_display&quot;:&nbsp;&quot;원본을&nbsp;건드리지&nbsp;않고&nbsp;화면&nbsp;표시용&nbsp;복사본만&nbsp;축소하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;fit_for_display&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">105</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;save_unique_result&quot;:&nbsp;&quot;기존&nbsp;파일을&nbsp;덮어쓰지&nbsp;않는&nbsp;이름으로&nbsp;결과를&nbsp;저장하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;save_unique_result&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">106</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;run_interactive_scanner&quot;:&nbsp;&quot;정지&nbsp;이미지&nbsp;GUI&nbsp;이벤트&nbsp;루프를&nbsp;실행하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;run_interactive_scanner&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">107</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;run_webcam_scanner&quot;:&nbsp;&quot;카메라&nbsp;프레임&nbsp;처리·표시·저장&nbsp;이벤트&nbsp;루프를&nbsp;실행하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;run_webcam_scanner&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">108</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;gaussian_kernel&quot;:&nbsp;&quot;정규화된&nbsp;2차원&nbsp;Gaussian&nbsp;커널을&nbsp;NumPy로&nbsp;만드는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;gaussian_kernel&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">109</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;gaussian_blur_loop&quot;:&nbsp;&quot;두&nbsp;Python&nbsp;반복문으로&nbsp;convolution을&nbsp;수행하는&nbsp;교육용&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;gaussian_blur_loop&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">110</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;gaussian_blur_vectorized&quot;:&nbsp;&quot;sliding&nbsp;window와&nbsp;einsum으로&nbsp;blur를&nbsp;벡터화한&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;gaussian_blur_vectorized&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">111</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;benchmark_gaussian_methods&quot;:&nbsp;&quot;세&nbsp;Gaussian&nbsp;구현의&nbsp;시간과&nbsp;오차를&nbsp;같은&nbsp;입력에서&nbsp;비교하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;benchmark_gaussian_methods&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">112</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;export_images_to_pdf&quot;:&nbsp;&quot;하나&nbsp;이상의&nbsp;이미지를&nbsp;비율&nbsp;보존&nbsp;PDF&nbsp;페이지로&nbsp;내보내는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;export_images_to_pdf&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">113</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;inspect_generated_pdf&quot;:&nbsp;&quot;생성된&nbsp;PDF를&nbsp;다시&nbsp;읽어&nbsp;페이지&nbsp;구조를&nbsp;검사하는&nbsp;함수&quot;,</code></td><td>딕셔너리의 &quot;inspect_generated_pdf&quot; 키에 오른쪽 값을 연결합니다.</td></tr>
<tr><td class="line">114</td><td class="code"><code>}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">115</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">116</td><td class="code"><code>CALL_HELP&nbsp;=&nbsp;{</code></td><td>파일 전체에서 공유할 상수 `CALL_HELP`의 값을 정의합니다.</td></tr>
<tr><td class="line">117</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;validate_image(&quot;:&nbsp;&quot;공통&nbsp;입출력&nbsp;계약을&nbsp;사용해&nbsp;이미지가&nbsp;비어&nbsp;있지&nbsp;않은&nbsp;uint8&nbsp;Gray/BGR/BGRA인지&nbsp;확인합니다.&quot;,</code></td><td>공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.</td></tr>
<tr><td class="line">118</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;config.validate(&quot;:&nbsp;&quot;중앙&nbsp;설정&nbsp;객체의&nbsp;모든&nbsp;파라미터&nbsp;범위를&nbsp;먼저&nbsp;검증합니다.&quot;,</code></td><td>중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.</td></tr>
<tr><td class="line">119</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cv2.cvtColor(&quot;:&nbsp;&quot;OpenCV&nbsp;색&nbsp;공간&nbsp;변환을&nbsp;수행합니다.&quot;,</code></td><td>OpenCV 색 공간 변환을 수행합니다.</td></tr>
<tr><td class="line">120</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cv2.GaussianBlur(&quot;:&nbsp;&quot;OpenCV&nbsp;최적화&nbsp;Gaussian&nbsp;blur를&nbsp;적용합니다.&quot;,</code></td><td>OpenCV 최적화 Gaussian blur를 적용합니다.</td></tr>
<tr><td class="line">121</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cv2.Canny(&quot;:&nbsp;&quot;OpenCV&nbsp;Canny&nbsp;엣지&nbsp;검출을&nbsp;실행합니다.&quot;,</code></td><td>OpenCV Canny 엣지 검출을 실행합니다.</td></tr>
<tr><td class="line">122</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cv2.findContours(&quot;:&nbsp;&quot;이진&nbsp;엣지에서&nbsp;연결된&nbsp;윤곽선&nbsp;목록을&nbsp;찾습니다.&quot;,</code></td><td>이진 엣지에서 연결된 윤곽선 목록을 찾습니다.</td></tr>
<tr><td class="line">123</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cv2.approxPolyDP(&quot;:&nbsp;&quot;많은&nbsp;윤곽점들을&nbsp;지정&nbsp;오차&nbsp;안의&nbsp;다각형&nbsp;꼭짓점으로&nbsp;줄입니다.&quot;,</code></td><td>많은 윤곽점들을 지정 오차 안의 다각형 꼭짓점으로 줄입니다.</td></tr>
<tr><td class="line">124</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cv2.getPerspectiveTransform(&quot;:&nbsp;&quot;원본&nbsp;네&nbsp;점과&nbsp;목적지&nbsp;네&nbsp;점&nbsp;사이의&nbsp;3×3&nbsp;투시&nbsp;행렬을&nbsp;계산합니다.&quot;,</code></td><td>원본 네 점과 목적지 네 점 사이의 3×3 투시 행렬을 계산합니다.</td></tr>
<tr><td class="line">125</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cv2.warpPerspective(&quot;:&nbsp;&quot;계산된&nbsp;행렬로&nbsp;실제&nbsp;픽셀을&nbsp;새&nbsp;직사각형&nbsp;좌표에&nbsp;재배치합니다.&quot;,</code></td><td>계산된 행렬로 실제 픽셀을 새 직사각형 좌표에 재배치합니다.</td></tr>
<tr><td class="line">126</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;cv2.adaptiveThreshold(&quot;:&nbsp;&quot;주변&nbsp;밝기&nbsp;평균이&nbsp;위치마다&nbsp;다른&nbsp;적응형&nbsp;이진화를&nbsp;실행합니다.&quot;,</code></td><td>주변 밝기 평균이 위치마다 다른 적응형 이진화를 실행합니다.</td></tr>
<tr><td class="line">127</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;scan_image(&quot;:&nbsp;&quot;공통&nbsp;핵심&nbsp;파이프라인을&nbsp;호출해&nbsp;ScanResult를&nbsp;받습니다.&quot;,</code></td><td>공통 핵심 파이프라인을 호출해 ScanResult를 받습니다.</td></tr>
<tr><td class="line">128</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;scan_path(&quot;:&nbsp;&quot;경로&nbsp;입력용&nbsp;공통&nbsp;파이프라인을&nbsp;호출합니다.&quot;,</code></td><td>경로 입력용 공통 파이프라인을 호출합니다.</td></tr>
<tr><td class="line">129</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;save_image(&quot;:&nbsp;&quot;Unicode&nbsp;경로를&nbsp;지원하는&nbsp;공통&nbsp;저장&nbsp;함수를&nbsp;사용합니다.&quot;,</code></td><td>Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.</td></tr>
<tr><td class="line">130</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;load_image(&quot;:&nbsp;&quot;Unicode&nbsp;경로를&nbsp;지원하는&nbsp;공통&nbsp;로딩&nbsp;함수를&nbsp;사용합니다.&quot;,</code></td><td>Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.</td></tr>
<tr><td class="line">131</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;json.dump(&quot;:&nbsp;&quot;Python&nbsp;자료구조를&nbsp;사람이&nbsp;읽을&nbsp;수&nbsp;있는&nbsp;JSON&nbsp;파일로&nbsp;기록합니다.&quot;,</code></td><td>Python 자료구조를 사람이 읽을 수 있는 JSON 파일로 기록합니다.</td></tr>
<tr><td class="line">132</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;json.load(&quot;:&nbsp;&quot;JSON&nbsp;파일을&nbsp;Python&nbsp;자료구조로&nbsp;읽습니다.&quot;,</code></td><td>JSON 파일을 Python 자료구조로 읽습니다.</td></tr>
<tr><td class="line">133</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;np.asarray(&quot;:&nbsp;&quot;입력을&nbsp;계산하기&nbsp;쉬운&nbsp;NumPy&nbsp;배열&nbsp;표현으로&nbsp;통일합니다.&quot;,</code></td><td>입력을 계산하기 쉬운 NumPy 배열 표현으로 통일합니다.</td></tr>
<tr><td class="line">134</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;np.array(&quot;:&nbsp;&quot;명시한&nbsp;값들로&nbsp;새&nbsp;NumPy&nbsp;배열을&nbsp;만듭니다.&quot;,</code></td><td>명시한 값들로 새 NumPy 배열을 만듭니다.</td></tr>
<tr><td class="line">135</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;np.zeros(&quot;:&nbsp;&quot;모든&nbsp;값이&nbsp;0인&nbsp;배열을&nbsp;생성합니다.&quot;,</code></td><td>모든 값이 0인 배열을 생성합니다.</td></tr>
<tr><td class="line">136</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;np.full(&quot;:&nbsp;&quot;지정&nbsp;값으로&nbsp;채운&nbsp;배열을&nbsp;생성합니다.&quot;,</code></td><td>지정 값으로 채운 배열을 생성합니다.</td></tr>
<tr><td class="line">137</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;Path(&quot;:&nbsp;&quot;문자열&nbsp;또는&nbsp;기존&nbsp;경로를&nbsp;pathlib&nbsp;경로&nbsp;객체로&nbsp;통일합니다.&quot;,</code></td><td>문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.</td></tr>
<tr><td class="line">138</td><td class="code"><code>}</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">139</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">140</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">141</td><td class="code"><code>def&nbsp;md_escape(value:&nbsp;str)&nbsp;-&gt;&nbsp;str:</code></td><td>`md_escape`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">142</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;value.replace(&quot;|&quot;,&nbsp;&quot;\\|&quot;).replace(&quot;`&quot;,&nbsp;&quot;\\`&quot;)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">143</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">144</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">145</td><td class="code"><code>def&nbsp;defined_symbols(path:&nbsp;Path)&nbsp;-&gt;&nbsp;Dict[int,&nbsp;str]:</code></td><td>`defined_symbols`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">146</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Map&nbsp;definition&nbsp;line&nbsp;numbers&nbsp;to&nbsp;detailed&nbsp;Korean&nbsp;descriptions.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">147</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">148</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;result:&nbsp;Dict[int,&nbsp;str]&nbsp;=&nbsp;{}</code></td><td>오른쪽 표현을 계산해 `result` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">149</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">150</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tree&nbsp;=&nbsp;ast.parse(path.read_text(encoding=&quot;utf-8&quot;))</code></td><td>오른쪽 표현을 계산해 `tree` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">151</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;SyntaxError:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">152</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;result</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">153</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;node&nbsp;in&nbsp;ast.walk(tree):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">154</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;isinstance(node,&nbsp;(ast.FunctionDef,&nbsp;ast.AsyncFunctionDef)):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">155</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;help_text&nbsp;=&nbsp;FUNCTION_HELP.get(node.name,&nbsp;&quot;이름과&nbsp;타입&nbsp;힌트로&nbsp;책임을&nbsp;드러내는&nbsp;함수&quot;)</code></td><td>오른쪽 표현을 계산해 `help_text` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">156</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result[node.lineno]&nbsp;=&nbsp;f&quot;`{node.name}`:&nbsp;{help_text}를&nbsp;정의하기&nbsp;시작합니다.&quot;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">157</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;elif&nbsp;isinstance(node,&nbsp;ast.ClassDef):</code></td><td>앞 조건이 거짓인 경우 추가 조건을 검사합니다.</td></tr>
<tr><td class="line">158</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;result[node.lineno]&nbsp;=&nbsp;f&quot;`{node.name}`&nbsp;클래스라는&nbsp;관련&nbsp;데이터·동작&nbsp;묶음을&nbsp;정의하기&nbsp;시작합니다.&quot;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">159</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;result</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">160</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">161</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">162</td><td class="code"><code>def&nbsp;explain_line(line:&nbsp;str,&nbsp;number:&nbsp;int,&nbsp;definitions:&nbsp;Dict[int,&nbsp;str],&nbsp;filename:&nbsp;str)&nbsp;-&gt;&nbsp;str:</code></td><td>`explain_line`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">163</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Return&nbsp;a&nbsp;plain&nbsp;Korean&nbsp;explanation&nbsp;for&nbsp;one&nbsp;physical&nbsp;source&nbsp;line.&quot;&quot;&quot;</code></td><td>모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다.</td></tr>
<tr><td class="line">164</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">165</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;stripped&nbsp;=&nbsp;line.strip()</code></td><td>오른쪽 표현을 계산해 `stripped` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">166</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;number&nbsp;in&nbsp;definitions:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">167</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;definitions[number]</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">168</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;not&nbsp;stripped:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">169</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;논리적으로&nbsp;다른&nbsp;코드&nbsp;덩어리를&nbsp;구분해&nbsp;가독성을&nbsp;높이는&nbsp;빈&nbsp;줄입니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">170</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;#&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">171</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;개발자가&nbsp;의도나&nbsp;이유를&nbsp;남긴&nbsp;주석입니다:&nbsp;&quot;&nbsp;+&nbsp;stripped.lstrip(&quot;#&nbsp;&quot;)</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">172</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith((&#x27;&quot;&quot;&quot;&#x27;,&nbsp;&quot;&#x27;&#x27;&#x27;&quot;)):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">173</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;모듈·클래스·함수의&nbsp;목적을&nbsp;설명하는&nbsp;docstring의&nbsp;시작&nbsp;또는&nbsp;내용입니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">174</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped&nbsp;in&nbsp;{&#x27;&quot;&quot;&quot;&#x27;,&nbsp;&quot;&#x27;&#x27;&#x27;&quot;}:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">175</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;앞에서&nbsp;시작한&nbsp;docstring&nbsp;설명을&nbsp;끝냅니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">176</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;from&nbsp;__future__&nbsp;import&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">177</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;새&nbsp;Python의&nbsp;타입&nbsp;힌트&nbsp;문법을&nbsp;더&nbsp;안전하게&nbsp;사용하도록&nbsp;미래&nbsp;동작을&nbsp;활성화합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">178</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;from&nbsp;&quot;)&nbsp;and&nbsp;&quot;&nbsp;import&nbsp;&quot;&nbsp;in&nbsp;stripped:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">179</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;origin,&nbsp;names&nbsp;=&nbsp;stripped[5:].split(&quot;&nbsp;import&nbsp;&quot;,&nbsp;1)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">180</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;f&quot;`{origin}`&nbsp;모듈에서&nbsp;`{names}`&nbsp;이름을&nbsp;가져와&nbsp;이&nbsp;파일에서&nbsp;사용합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">181</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;import&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">182</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;f&quot;`{stripped[7:]}`&nbsp;모듈을&nbsp;가져와&nbsp;아래&nbsp;코드에서&nbsp;해당&nbsp;기능을&nbsp;사용합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">183</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;@dataclass&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">184</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;아래&nbsp;클래스를&nbsp;데이터&nbsp;저장에&nbsp;적합한&nbsp;dataclass로&nbsp;만들어&nbsp;생성자·표현&nbsp;등을&nbsp;자동&nbsp;생성합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">185</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;@&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">186</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;바로&nbsp;아래&nbsp;정의에&nbsp;decorator를&nbsp;적용해&nbsp;동작이나&nbsp;메타데이터를&nbsp;추가합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">187</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;class&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">188</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;서로&nbsp;관련된&nbsp;상태와&nbsp;동작을&nbsp;묶는&nbsp;클래스를&nbsp;선언합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">189</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith((&quot;def&nbsp;&quot;,&nbsp;&quot;async&nbsp;def&nbsp;&quot;)):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">190</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;재사용&nbsp;가능한&nbsp;함수의&nbsp;이름,&nbsp;입력&nbsp;타입,&nbsp;반환&nbsp;타입을&nbsp;선언합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">191</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;return&nbsp;&quot;)&nbsp;or&nbsp;stripped&nbsp;==&nbsp;&quot;return&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">192</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;현재&nbsp;함수의&nbsp;계산&nbsp;결과를&nbsp;호출한&nbsp;쪽에&nbsp;돌려주고&nbsp;함수&nbsp;실행을&nbsp;끝냅니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">193</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;raise&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">194</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;계속&nbsp;처리하면&nbsp;잘못된&nbsp;결과가&nbsp;생길&nbsp;수&nbsp;있어&nbsp;명확한&nbsp;예외를&nbsp;발생시킵니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">195</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;assert&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">196</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;개발&nbsp;중&nbsp;반드시&nbsp;참이어야&nbsp;하는&nbsp;조건을&nbsp;확인합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">197</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;if&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">198</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;조건이&nbsp;참일&nbsp;때만&nbsp;들여쓴&nbsp;코드&nbsp;블록을&nbsp;실행하도록&nbsp;분기합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">199</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;elif&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">200</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;앞&nbsp;조건이&nbsp;거짓인&nbsp;경우&nbsp;추가&nbsp;조건을&nbsp;검사합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">201</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped&nbsp;==&nbsp;&quot;else:&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">202</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;앞선&nbsp;조건들이&nbsp;모두&nbsp;거짓일&nbsp;때&nbsp;실행할&nbsp;대체&nbsp;경로입니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">203</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;for&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">204</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;여러&nbsp;항목을&nbsp;하나씩&nbsp;꺼내&nbsp;같은&nbsp;처리&nbsp;과정을&nbsp;반복합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">205</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;while&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">206</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;종료&nbsp;조건을&nbsp;만날&nbsp;때까지&nbsp;같은&nbsp;처리&nbsp;흐름을&nbsp;반복합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">207</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped&nbsp;==&nbsp;&quot;try:&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">208</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;오류&nbsp;가능성이&nbsp;있는&nbsp;작업을&nbsp;시작하고&nbsp;아래&nbsp;except/finally에서&nbsp;안전하게&nbsp;처리합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">209</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;except&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">210</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;지정한&nbsp;종류의&nbsp;예외가&nbsp;발생했을&nbsp;때&nbsp;사용자에게&nbsp;안전한&nbsp;결과나&nbsp;메시지를&nbsp;제공합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">211</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped&nbsp;==&nbsp;&quot;finally:&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">212</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;성공·실패&nbsp;여부와&nbsp;관계없이&nbsp;창·카메라&nbsp;같은&nbsp;자원을&nbsp;반드시&nbsp;정리합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">213</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;with&nbsp;&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">214</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;파일·임시&nbsp;디렉터리·mock&nbsp;같은&nbsp;자원을&nbsp;블록&nbsp;종료&nbsp;시&nbsp;자동&nbsp;정리하는&nbsp;context&nbsp;manager입니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">215</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;continue&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">216</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;현재&nbsp;반복&nbsp;항목의&nbsp;나머지를&nbsp;건너뛰고&nbsp;다음&nbsp;항목으로&nbsp;이동합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">217</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;break&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">218</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;현재&nbsp;반복문을&nbsp;즉시&nbsp;종료합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">219</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;pass&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">220</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;문법상&nbsp;블록을&nbsp;유지하되&nbsp;여기서는&nbsp;추가&nbsp;동작을&nbsp;하지&nbsp;않습니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">221</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;print(&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">222</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;현재&nbsp;진행&nbsp;상태나&nbsp;결과를&nbsp;터미널&nbsp;사용자에게&nbsp;출력합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">223</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;&quot;self.assert&quot;&nbsp;in&nbsp;stripped:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">224</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;method&nbsp;=&nbsp;re.search(r&quot;self\.(assert\w+)&quot;,&nbsp;stripped)</code></td><td>오른쪽 표현을 계산해 `method` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">225</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;name&nbsp;=&nbsp;method.group(1)&nbsp;if&nbsp;method&nbsp;else&nbsp;&quot;assert&quot;</code></td><td>오른쪽 표현을 계산해 `name` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">226</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;f&quot;테스트의&nbsp;`{name}`&nbsp;검증으로&nbsp;실제&nbsp;결과가&nbsp;기대&nbsp;조건과&nbsp;같은지&nbsp;확인합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">227</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;&quot;np.testing.&quot;&nbsp;in&nbsp;stripped:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">228</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;NumPy&nbsp;배열의&nbsp;값·형태를&nbsp;정밀&nbsp;비교해&nbsp;영상&nbsp;연산&nbsp;결과를&nbsp;검증합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">229</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;with&nbsp;(&quot;)&nbsp;or&nbsp;&quot;patch(&quot;&nbsp;in&nbsp;stripped:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">230</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;실제&nbsp;GUI나&nbsp;장치&nbsp;대신&nbsp;mock&nbsp;동작을&nbsp;연결해&nbsp;자동&nbsp;테스트&nbsp;가능한&nbsp;환경을&nbsp;만듭니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">231</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;needle,&nbsp;description&nbsp;in&nbsp;CALL_HELP.items():</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">232</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;needle&nbsp;in&nbsp;stripped:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">233</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;description</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">234</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith((&quot;[&quot;,&nbsp;&quot;(&quot;,&nbsp;&quot;{&quot;)):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">235</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;여러&nbsp;값&nbsp;또는&nbsp;함수&nbsp;인자를&nbsp;묶는&nbsp;자료구조·호출&nbsp;표현을&nbsp;이어서&nbsp;작성합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">236</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith((&quot;]&quot;,&nbsp;&quot;)&quot;,&nbsp;&quot;}&quot;))&nbsp;or&nbsp;stripped&nbsp;in&nbsp;{&quot;],&quot;,&nbsp;&quot;),&quot;,&nbsp;&quot;},&quot;}:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">237</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;앞줄에서&nbsp;시작한&nbsp;목록·함수&nbsp;호출·딕셔너리&nbsp;표현을&nbsp;닫습니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">238</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.startswith(&quot;|&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">239</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;Markdown&nbsp;표의&nbsp;한&nbsp;행을&nbsp;작성합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">240</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;re.match(r&quot;^[A-Z][A-Z0-9_]*\s*=&quot;,&nbsp;stripped):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">241</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;name&nbsp;=&nbsp;stripped.split(&quot;=&quot;,&nbsp;1)[0].strip()</code></td><td>오른쪽 표현을 계산해 `name` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">242</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;f&quot;파일&nbsp;전체에서&nbsp;공유할&nbsp;상수&nbsp;`{name}`의&nbsp;값을&nbsp;정의합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">243</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;assignment&nbsp;=&nbsp;re.match(r&quot;^([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?)\s*(?::[^=]+)?=&quot;,&nbsp;stripped)</code></td><td>오른쪽 표현을 계산해 `assignment` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">244</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;assignment&nbsp;and&nbsp;&quot;==&quot;&nbsp;not&nbsp;in&nbsp;stripped:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">245</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;name&nbsp;=&nbsp;assignment.group(1)</code></td><td>오른쪽 표현을 계산해 `name` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">246</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;f&quot;오른쪽&nbsp;표현을&nbsp;계산해&nbsp;`{name}`&nbsp;변수에&nbsp;저장하고&nbsp;다음&nbsp;줄에서&nbsp;재사용합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">247</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;re.match(r&quot;^[\&quot;&#x27;][^\&quot;&#x27;]+[\&quot;&#x27;]\s*:&quot;,&nbsp;stripped):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">248</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;key&nbsp;=&nbsp;stripped.split(&quot;:&quot;,&nbsp;1)[0]</code></td><td>오른쪽 표현을 계산해 `key` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">249</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;f&quot;딕셔너리의&nbsp;{key}&nbsp;키에&nbsp;오른쪽&nbsp;값을&nbsp;연결합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">250</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.endswith(&quot;:&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">251</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;새&nbsp;들여쓰기&nbsp;코드&nbsp;블록이&nbsp;이어지는&nbsp;제어·정의&nbsp;문장입니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">252</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped.endswith(&quot;,&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">253</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;함수&nbsp;인자나&nbsp;자료구조의&nbsp;한&nbsp;항목이며&nbsp;다음&nbsp;줄에서&nbsp;목록이&nbsp;계속됩니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">254</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;stripped&nbsp;in&nbsp;{&quot;True&quot;,&nbsp;&quot;False&quot;,&nbsp;&quot;None&quot;}:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">255</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;조건·부재&nbsp;상태를&nbsp;나타내는&nbsp;Python&nbsp;기본값입니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">256</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;filename.startswith(&quot;test_&quot;):</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">257</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;이&nbsp;테스트&nbsp;시나리오에&nbsp;필요한&nbsp;입력을&nbsp;준비하거나&nbsp;대상&nbsp;함수를&nbsp;호출하는&nbsp;줄입니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">258</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;&quot;현재&nbsp;함수&nbsp;또는&nbsp;자료구조를&nbsp;구성하는&nbsp;Python&nbsp;표현이며&nbsp;앞뒤&nbsp;줄과&nbsp;함께&nbsp;한&nbsp;동작을&nbsp;완성합니다.&quot;</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">259</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">260</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">261</td><td class="code"><code>def&nbsp;imports_for(path:&nbsp;Path)&nbsp;-&gt;&nbsp;List[str]:</code></td><td>`imports_for`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">262</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;imports:&nbsp;List[str]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `imports` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">263</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">264</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tree&nbsp;=&nbsp;ast.parse(path.read_text(encoding=&quot;utf-8&quot;))</code></td><td>오른쪽 표현을 계산해 `tree` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">265</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;SyntaxError:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">266</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;imports</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">267</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;node&nbsp;in&nbsp;tree.body:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">268</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if&nbsp;isinstance(node,&nbsp;ast.ImportFrom)&nbsp;and&nbsp;node.module:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">269</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;module&nbsp;=&nbsp;(&quot;.&quot;&nbsp;*&nbsp;node.level)&nbsp;+&nbsp;node.module</code></td><td>오른쪽 표현을 계산해 `module` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">270</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;imports.append(module)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">271</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;elif&nbsp;isinstance(node,&nbsp;ast.Import):</code></td><td>앞 조건이 거짓인 경우 추가 조건을 검사합니다.</td></tr>
<tr><td class="line">272</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;imports.extend(alias.name&nbsp;for&nbsp;alias&nbsp;in&nbsp;node.names)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">273</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;imports</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">274</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">275</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">276</td><td class="code"><code>def&nbsp;symbol_list(path:&nbsp;Path)&nbsp;-&gt;&nbsp;List[str]:</code></td><td>`symbol_list`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">277</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code></td><td>오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다.</td></tr>
<tr><td class="line">278</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;tree&nbsp;=&nbsp;ast.parse(path.read_text(encoding=&quot;utf-8&quot;))</code></td><td>오른쪽 표현을 계산해 `tree` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">279</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;except&nbsp;SyntaxError:</code></td><td>지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다.</td></tr>
<tr><td class="line">280</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;[]</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">281</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;return&nbsp;[node.name&nbsp;for&nbsp;node&nbsp;in&nbsp;tree.body&nbsp;if&nbsp;isinstance(node,&nbsp;(ast.ClassDef,&nbsp;ast.FunctionDef))]</code></td><td>현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다.</td></tr>
<tr><td class="line">282</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">283</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">284</td><td class="code"><code>def&nbsp;source_rows(path:&nbsp;Path)&nbsp;-&gt;&nbsp;Iterable[str]:</code></td><td>`source_rows`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">285</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;lines&nbsp;=&nbsp;path.read_text(encoding=&quot;utf-8&quot;).splitlines()</code></td><td>오른쪽 표현을 계산해 `lines` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">286</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;definitions&nbsp;=&nbsp;defined_symbols(path)</code></td><td>오른쪽 표현을 계산해 `definitions` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">287</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;number,&nbsp;line&nbsp;in&nbsp;enumerate(lines,&nbsp;1):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">288</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;shown&nbsp;=&nbsp;html.escape(line).replace(&quot;&nbsp;&quot;,&nbsp;&quot;&amp;nbsp;&quot;)&nbsp;if&nbsp;line&nbsp;else&nbsp;&quot;&lt;em&gt;빈&nbsp;줄&lt;/em&gt;&quot;</code></td><td>오른쪽 표현을 계산해 `shown` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">289</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;explanation&nbsp;=&nbsp;html.escape(explain_line(line,&nbsp;number,&nbsp;definitions,&nbsp;path.name))</code></td><td>오른쪽 표현을 계산해 `explanation` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">290</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;yield&nbsp;(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">291</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&#x27;&lt;tr&gt;&lt;td&nbsp;class=&quot;line&quot;&gt;{number}&lt;/td&gt;&#x27;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">292</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&#x27;&lt;td&nbsp;class=&quot;code&quot;&gt;&lt;code&gt;{shown}&lt;/code&gt;&lt;/td&gt;&#x27;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">293</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&#x27;&lt;td&gt;{explanation}&lt;/td&gt;&lt;/tr&gt;&#x27;</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">294</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">295</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">296</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">297</td><td class="code"><code>def&nbsp;write_header(output:&nbsp;List[str])&nbsp;-&gt;&nbsp;None:</code></td><td>`write_header`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">298</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output.extend(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">299</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">300</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;#&nbsp;문서&nbsp;스캐너&nbsp;코드&nbsp;완전&nbsp;학습&nbsp;가이드&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">301</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">302</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&gt;&nbsp;목표:&nbsp;이&nbsp;문서&nbsp;하나만&nbsp;따라가도&nbsp;프로젝트의&nbsp;실행&nbsp;흐름,&nbsp;파일별&nbsp;책임,&nbsp;모듈&nbsp;사이의&nbsp;데이터&nbsp;전달,&nbsp;모든&nbsp;Python&nbsp;소스&nbsp;줄의&nbsp;의미를&nbsp;추적할&nbsp;수&nbsp;있게&nbsp;한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">303</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">304</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;1.&nbsp;가장&nbsp;효율적인&nbsp;공부&nbsp;순서&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">305</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">306</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;처음부터&nbsp;`cli.py`&nbsp;457줄을&nbsp;읽으면&nbsp;분기와&nbsp;옵션이&nbsp;많아&nbsp;핵심&nbsp;알고리즘을&nbsp;놓치기&nbsp;쉽다.&nbsp;아래&nbsp;순서처럼&nbsp;**작은&nbsp;계약&nbsp;→&nbsp;영상처리&nbsp;부품&nbsp;→&nbsp;조립&nbsp;→&nbsp;사용자&nbsp;인터페이스&nbsp;→&nbsp;분석**&nbsp;순으로&nbsp;공부한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">307</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">308</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;1.&nbsp;**개념&nbsp;먼저**&nbsp;—&nbsp;`reports/concepts_guide.md`에서&nbsp;픽셀,&nbsp;Canny,&nbsp;contour,&nbsp;homography를&nbsp;훑는다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">309</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;2.&nbsp;**공통&nbsp;계약**&nbsp;—&nbsp;`config.py`와&nbsp;`models.py`로&nbsp;어떤&nbsp;값이&nbsp;모듈&nbsp;사이를&nbsp;이동하는지&nbsp;본다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">310</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;3.&nbsp;**입력&nbsp;경계**&nbsp;—&nbsp;`image_io.py`,&nbsp;`dataset.py`로&nbsp;잘못된&nbsp;데이터가&nbsp;안쪽으로&nbsp;들어오지&nbsp;못하게&nbsp;하는&nbsp;방법을&nbsp;본다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">311</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;4.&nbsp;**작은&nbsp;영상처리&nbsp;함수**&nbsp;—&nbsp;`preprocessing.py`를&nbsp;직접&nbsp;REPL에서&nbsp;호출해&nbsp;Gray→Blur→Canny&nbsp;결과를&nbsp;확인한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">312</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;5.&nbsp;**문서&nbsp;검출과&nbsp;기하**&nbsp;—&nbsp;`detection.py`,&nbsp;`geometry.py`,&nbsp;`postprocessing.py`를&nbsp;순서대로&nbsp;읽는다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">313</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;6.&nbsp;**전체&nbsp;조립**&nbsp;—&nbsp;`pipeline.py`에서&nbsp;앞&nbsp;모듈들이&nbsp;하나의&nbsp;`ScanResult`로&nbsp;연결되는&nbsp;과정을&nbsp;추적한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">314</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;7.&nbsp;**사용자&nbsp;진입점**&nbsp;—&nbsp;`cli.py`의&nbsp;`main`에서&nbsp;`--scan-image`&nbsp;분기&nbsp;하나만&nbsp;먼저&nbsp;따라간&nbsp;뒤&nbsp;다른&nbsp;분기를&nbsp;확장한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">315</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;8.&nbsp;**데이터&nbsp;분석**&nbsp;—&nbsp;`eda.py`와&nbsp;`evaluation.py`로&nbsp;연구&nbsp;결과가&nbsp;어떻게&nbsp;CSV·JSON·그림으로&nbsp;바뀌는지&nbsp;본다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">316</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;9.&nbsp;**상태가&nbsp;있는&nbsp;UI**&nbsp;—&nbsp;`gui.py`,&nbsp;`webcam.py`에서&nbsp;반복&nbsp;이벤트&nbsp;루프와&nbsp;자원&nbsp;정리를&nbsp;공부한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">317</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;10.&nbsp;**선택&nbsp;기능**&nbsp;—&nbsp;`convolution.py`,&nbsp;`pdf_export.py`로&nbsp;성능&nbsp;비교와&nbsp;문서&nbsp;출력을&nbsp;본다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">318</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;11.&nbsp;**마지막에&nbsp;테스트**&nbsp;—&nbsp;각&nbsp;테스트를&nbsp;대상&nbsp;모듈&nbsp;옆에&nbsp;놓고&nbsp;&#x27;어떤&nbsp;계약이&nbsp;깨지지&nbsp;않게&nbsp;보호하는가&#x27;를&nbsp;확인한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">319</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">320</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;###&nbsp;추천&nbsp;실습&nbsp;방식&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">321</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">322</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;한&nbsp;파일을&nbsp;읽기&nbsp;전에&nbsp;아래의&nbsp;역할·의존성&nbsp;표를&nbsp;먼저&nbsp;본다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">323</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;함수&nbsp;하나를&nbsp;읽은&nbsp;뒤&nbsp;입력&nbsp;타입,&nbsp;정상&nbsp;반환,&nbsp;실패&nbsp;반환을&nbsp;말로&nbsp;설명한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">324</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;`pipeline.py`에&nbsp;중단점을&nbsp;둔다고&nbsp;생각하고&nbsp;`preprocessed&nbsp;→&nbsp;candidate&nbsp;→&nbsp;ordered&nbsp;→&nbsp;warped&nbsp;→&nbsp;final`&nbsp;값이&nbsp;어떻게&nbsp;변하는지&nbsp;추적한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">325</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;마지막에는&nbsp;`python&nbsp;-m&nbsp;document_scanner&nbsp;--scan-image&nbsp;...`&nbsp;한&nbsp;명령이&nbsp;어느&nbsp;함수들을&nbsp;통과하는지&nbsp;종이에&nbsp;그린다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">326</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">327</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;2.&nbsp;프로젝트의&nbsp;큰&nbsp;구조&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">328</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">329</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;```text&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">330</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;사용자&nbsp;명령&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">331</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;└─&nbsp;__main__.py&nbsp;→&nbsp;cli.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">332</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;dataset.py&nbsp;→&nbsp;metadata&nbsp;검증&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">333</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;eda.py&nbsp;→&nbsp;통계·그래프&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">334</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;pipeline.py&nbsp;→&nbsp;한&nbsp;이미지&nbsp;스캔&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">335</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;image_io.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">336</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;preprocessing.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">337</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;detection.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">338</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;geometry.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">339</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│&nbsp;&nbsp;&nbsp;&nbsp;└─&nbsp;postprocessing.py&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">340</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;gui.py&nbsp;→&nbsp;pipeline.scan_image&nbsp;반복&nbsp;호출&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">341</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;webcam.py&nbsp;→&nbsp;pipeline.scan_image&nbsp;프레임별&nbsp;호출&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">342</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;evaluation.py&nbsp;→&nbsp;pipeline.scan_path&nbsp;20회&nbsp;호출&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">343</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├─&nbsp;convolution.py&nbsp;→&nbsp;NumPy/OpenCV&nbsp;비교&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">344</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;└─&nbsp;pdf_export.py&nbsp;→&nbsp;처리&nbsp;이미지&nbsp;PDF&nbsp;출력&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">345</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">346</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;모든&nbsp;경로가&nbsp;config.py의&nbsp;ScannerConfig와&nbsp;models.py의&nbsp;ScanResult&nbsp;계약을&nbsp;공유&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">347</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;```&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">348</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">349</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;3.&nbsp;대표&nbsp;실행&nbsp;흐름&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">350</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">351</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;###&nbsp;단일&nbsp;이미지&nbsp;headless&nbsp;스캔&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">352</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">353</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;```text&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">354</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;__main__&nbsp;→&nbsp;cli.main&nbsp;→&nbsp;ScannerConfig&nbsp;생성&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">355</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;pipeline.scan_path&nbsp;→&nbsp;image_io.load_image&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">356</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;pipeline.scan_image&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">357</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;→&nbsp;preprocessing.preprocess_image&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">358</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;→&nbsp;detection.find_document_candidate&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">359</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;→&nbsp;geometry.order_points&nbsp;/&nbsp;warp_document&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">360</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&nbsp;&nbsp;&nbsp;→&nbsp;postprocessing.adaptive_threshold&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">361</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;pipeline.save_scan_result&nbsp;→&nbsp;PNG&nbsp;7단계&nbsp;+&nbsp;result.json&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">362</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;```&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">363</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">364</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;###&nbsp;GUI&nbsp;스캔&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">365</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">366</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;```text&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">367</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;cli.main&nbsp;→&nbsp;gui.run_interactive_scanner&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">368</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;트랙바&nbsp;읽기&nbsp;→&nbsp;config_from_trackbar&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">369</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;값&nbsp;변경&nbsp;시&nbsp;pipeline.scan_image&nbsp;재호출&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">370</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;_show_stages&nbsp;→&nbsp;키&nbsp;s면&nbsp;save_unique_result&nbsp;→&nbsp;finally&nbsp;창&nbsp;정리&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">371</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;```&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">372</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">373</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;###&nbsp;20장&nbsp;평가&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">374</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">375</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;```text&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">376</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;cli.main&nbsp;→&nbsp;evaluation.run_batch_evaluation&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">377</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;dataset.validate_metadata&nbsp;→&nbsp;사람&nbsp;라벨&nbsp;로드&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">378</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;각&nbsp;이미지에&nbsp;pipeline.scan_path&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">379</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;단계&nbsp;저장&nbsp;+&nbsp;리뷰&nbsp;시트&nbsp;→&nbsp;summarize_labels&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">380</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;→&nbsp;evaluation_results.csv/json&nbsp;+&nbsp;condition_summary.csv&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">381</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;```&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">382</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">383</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;4.&nbsp;파일별&nbsp;책임과&nbsp;상호작용&nbsp;요약&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">384</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">385</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;파일&nbsp;|&nbsp;주&nbsp;책임&nbsp;|&nbsp;직접&nbsp;연결되는&nbsp;핵심&nbsp;모듈&nbsp;|&nbsp;먼저&nbsp;볼&nbsp;핵심&nbsp;이름&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">386</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|---|---|---|---|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">387</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">388</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">389</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;relative&nbsp;in&nbsp;SOURCE_ORDER:</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">390</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;path&nbsp;=&nbsp;ROOT&nbsp;/&nbsp;relative</code></td><td>오른쪽 표현을 계산해 `path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">391</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;role,&nbsp;purpose,&nbsp;links&nbsp;=&nbsp;MODULES[path.name]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">392</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;symbols&nbsp;=&nbsp;&quot;,&nbsp;&quot;.join(f&quot;`{name}`&quot;&nbsp;for&nbsp;name&nbsp;in&nbsp;symbol_list(path)[:5])&nbsp;or&nbsp;&quot;진입&nbsp;코드&quot;</code></td><td>오른쪽 표현을 계산해 `symbols` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">393</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;output.append(f&quot;|&nbsp;`{relative}`&nbsp;|&nbsp;{role}:&nbsp;{purpose}&nbsp;|&nbsp;{links}&nbsp;|&nbsp;{symbols}&nbsp;|&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">394</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output.extend(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">395</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">396</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">397</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;5.&nbsp;모듈&nbsp;사이에서&nbsp;이동하는&nbsp;핵심&nbsp;데이터&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">398</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">399</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;###&nbsp;`ScannerConfig`&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">400</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">401</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;모든&nbsp;실행&nbsp;방식이&nbsp;같은&nbsp;기본&nbsp;파라미터를&nbsp;사용하게&nbsp;하는&nbsp;불변&nbsp;dataclass다.&nbsp;CLI·GUI·평가·웹캠이&nbsp;각자&nbsp;별도&nbsp;규칙을&nbsp;만들지&nbsp;않게&nbsp;한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">402</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">403</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;###&nbsp;`PreprocessingResult`&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">404</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">405</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;원본,&nbsp;grayscale,&nbsp;blurred,&nbsp;edges를&nbsp;한&nbsp;묶음으로&nbsp;보존한다.&nbsp;디버깅&nbsp;이미지&nbsp;저장과&nbsp;다음&nbsp;단계&nbsp;입력에&nbsp;사용한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">406</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">407</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;###&nbsp;`DocumentCandidate`&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">408</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">409</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;선택된&nbsp;원본&nbsp;contour,&nbsp;네&nbsp;corner,&nbsp;면적,&nbsp;면적&nbsp;비율,&nbsp;둘레를&nbsp;보관한다.&nbsp;검출&nbsp;결과와&nbsp;선택&nbsp;근거를&nbsp;함께&nbsp;전달한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">410</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">411</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;###&nbsp;`PipelineStages`와&nbsp;`ScanResult`&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">412</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">413</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;`PipelineStages`는&nbsp;처리된&nbsp;이미지들을,&nbsp;`ScanResult`는&nbsp;상태·단계·꼭짓점·메시지를&nbsp;담는다.&nbsp;실패해도&nbsp;가능한&nbsp;중간&nbsp;단계가&nbsp;남으므로&nbsp;GUI와&nbsp;평가가&nbsp;같은&nbsp;결과&nbsp;형식을&nbsp;사용할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">414</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">415</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;6.&nbsp;모든&nbsp;애플리케이션&nbsp;코드&nbsp;줄별&nbsp;해설&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">416</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">417</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&gt;&nbsp;아래&nbsp;표는&nbsp;원본&nbsp;파일의&nbsp;모든&nbsp;물리적&nbsp;줄을&nbsp;포함한다.&nbsp;여러&nbsp;줄&nbsp;함수&nbsp;호출은&nbsp;각&nbsp;줄이&nbsp;단독&nbsp;문장이&nbsp;아니라&nbsp;앞뒤&nbsp;줄과&nbsp;합쳐진다는&nbsp;점을&nbsp;기억한다.&nbsp;줄&nbsp;번호는&nbsp;현재&nbsp;프로젝트&nbsp;파일&nbsp;기준이다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">418</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">419</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">420</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">421</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">422</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">423</td><td class="code"><code>def&nbsp;append_file(output:&nbsp;List[str],&nbsp;relative:&nbsp;str,&nbsp;index:&nbsp;int,&nbsp;total:&nbsp;int)&nbsp;-&gt;&nbsp;None:</code></td><td>`append_file`: 이름과 타입 힌트로 책임을 드러내는 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">424</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;path&nbsp;=&nbsp;ROOT&nbsp;/&nbsp;relative</code></td><td>오른쪽 표현을 계산해 `path` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">425</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;role,&nbsp;purpose,&nbsp;links&nbsp;=&nbsp;MODULES[path.name]</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">426</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;imports&nbsp;=&nbsp;&quot;,&nbsp;&quot;.join(f&quot;`{name}`&quot;&nbsp;for&nbsp;name&nbsp;in&nbsp;imports_for(path))&nbsp;or&nbsp;&quot;없음&quot;</code></td><td>오른쪽 표현을 계산해 `imports` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">427</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;symbols&nbsp;=&nbsp;&quot;,&nbsp;&quot;.join(f&quot;`{name}`&quot;&nbsp;for&nbsp;name&nbsp;in&nbsp;symbol_list(path))&nbsp;or&nbsp;&quot;최상위&nbsp;실행문만&nbsp;있음&quot;</code></td><td>오른쪽 표현을 계산해 `symbols` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">428</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;line_count&nbsp;=&nbsp;len(path.read_text(encoding=&quot;utf-8&quot;).splitlines())</code></td><td>오른쪽 표현을 계산해 `line_count` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">429</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output.extend(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">430</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">431</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;###&nbsp;{index}/{total}.&nbsp;`{relative}`&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">432</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">433</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;**역할:**&nbsp;{role}&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">434</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;**왜&nbsp;존재하는가:**&nbsp;{purpose}&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">435</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;**상호작용:**&nbsp;{links}&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">436</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;**가져오는&nbsp;모듈:**&nbsp;{imports}&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">437</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;**주요&nbsp;정의:**&nbsp;{symbols}&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">438</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;**원본&nbsp;줄&nbsp;수:**&nbsp;{line_count}&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">439</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">440</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&lt;details&gt;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">441</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&lt;summary&gt;&lt;strong&gt;모든&nbsp;줄의&nbsp;코드와&nbsp;한국어&nbsp;주석&nbsp;펼치기&lt;/strong&gt;&lt;/summary&gt;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">442</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">443</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&#x27;&lt;table&nbsp;class=&quot;code-guide&quot;&gt;&#x27;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">444</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&lt;thead&gt;&lt;tr&gt;&lt;th&gt;줄&lt;/th&gt;&lt;th&gt;원본&nbsp;코드&lt;/th&gt;&lt;th&gt;쉬운&nbsp;한국어&nbsp;설명&lt;/th&gt;&lt;/tr&gt;&lt;/thead&gt;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">445</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&lt;tbody&gt;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">446</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">447</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">448</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output.extend(source_rows(path))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">449</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output.extend([&quot;&lt;/tbody&gt;&lt;/table&gt;&quot;,&nbsp;&quot;&quot;,&nbsp;&quot;&lt;/details&gt;&quot;,&nbsp;&quot;&quot;])</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">450</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">451</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">452</td><td class="code"><code>def&nbsp;main()&nbsp;-&gt;&nbsp;None:</code></td><td>`main`: CLI 인자를 해석해 해당 기능으로 분기하는 최상위 함수를 정의하기 시작합니다.</td></tr>
<tr><td class="line">453</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output:&nbsp;List[str]&nbsp;=&nbsp;[]</code></td><td>오른쪽 표현을 계산해 `output` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">454</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;write_header(output)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">455</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;index,&nbsp;relative&nbsp;in&nbsp;enumerate(SOURCE_ORDER,&nbsp;1):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">456</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;append_file(output,&nbsp;relative,&nbsp;index,&nbsp;len(SOURCE_ORDER))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">457</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output.extend(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">458</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">459</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;7.&nbsp;테스트&nbsp;파일을&nbsp;공부하는&nbsp;순서&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">460</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">461</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;테스트는&nbsp;구현&nbsp;뒤에&nbsp;별도로&nbsp;읽는&nbsp;파일이&nbsp;아니라&nbsp;각&nbsp;모듈의&nbsp;**실행&nbsp;가능한&nbsp;사용&nbsp;설명서**다.&nbsp;다음&nbsp;짝으로&nbsp;읽는다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">462</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">463</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;구현&nbsp;|&nbsp;함께&nbsp;볼&nbsp;테스트&nbsp;|&nbsp;확인할&nbsp;계약&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">464</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|---|---|---|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">465</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;`config.py`,&nbsp;`dataset.py`&nbsp;|&nbsp;`test_smoke.py`&nbsp;|&nbsp;패키지&nbsp;import,&nbsp;기본값,&nbsp;20장&nbsp;구성&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">466</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;`image_io.py`,&nbsp;`preprocessing.py`&nbsp;|&nbsp;`test_preprocessing.py`&nbsp;|&nbsp;dtype/shape,&nbsp;한글&nbsp;경로,&nbsp;손상&nbsp;파일,&nbsp;Canny&nbsp;범위&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">467</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;`detection.py`,&nbsp;`geometry.py`,&nbsp;`pipeline.py`&nbsp;|&nbsp;`test_detection_geometry.py`&nbsp;|&nbsp;사각형,&nbsp;점&nbsp;순서,&nbsp;warp,&nbsp;성공·미검출&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">468</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;`eda.py`&nbsp;|&nbsp;`test_eda.py`&nbsp;|&nbsp;밝기·histogram&nbsp;계산&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">469</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;`evaluation.py`&nbsp;|&nbsp;`test_evaluation.py`&nbsp;|&nbsp;strict&nbsp;성공률&nbsp;정책&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">470</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;`gui.py`&nbsp;|&nbsp;`test_gui.py`&nbsp;|&nbsp;이벤트·저장·창&nbsp;정리&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">471</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;|&nbsp;Phase&nbsp;08&nbsp;모듈&nbsp;|&nbsp;`test_optional_features.py`&nbsp;|&nbsp;수치&nbsp;오차·PDF·웹캠&nbsp;자원&nbsp;|&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">472</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">473</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;8.&nbsp;모든&nbsp;테스트&nbsp;코드&nbsp;줄별&nbsp;해설&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">474</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">475</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">476</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">477</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;index,&nbsp;relative&nbsp;in&nbsp;enumerate(TEST_ORDER,&nbsp;1):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">478</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;append_file(output,&nbsp;relative,&nbsp;index,&nbsp;len(TEST_ORDER))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">479</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output.extend(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">480</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">481</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;9.&nbsp;문서&nbsp;생성&nbsp;도구&nbsp;줄별&nbsp;해설&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">482</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">483</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;이&nbsp;가이드&nbsp;자체를&nbsp;현재&nbsp;소스와&nbsp;동기화하는&nbsp;도구다.&nbsp;애플리케이션&nbsp;실행에는&nbsp;참여하지&nbsp;않지만&nbsp;프로젝트의&nbsp;Python&nbsp;코드이므로&nbsp;누락하지&nbsp;않고&nbsp;설명한다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">484</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">485</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">486</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">487</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;for&nbsp;index,&nbsp;relative&nbsp;in&nbsp;enumerate(TOOL_ORDER,&nbsp;1):</code></td><td>여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다.</td></tr>
<tr><td class="line">488</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;append_file(output,&nbsp;relative,&nbsp;index,&nbsp;len(TOOL_ORDER))</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">489</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;source_lines&nbsp;=&nbsp;sum(len((ROOT&nbsp;/&nbsp;p).read_text(encoding=&quot;utf-8&quot;).splitlines())&nbsp;for&nbsp;p&nbsp;in&nbsp;SOURCE_ORDER)</code></td><td>오른쪽 표현을 계산해 `source_lines` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">490</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;test_lines&nbsp;=&nbsp;sum(len((ROOT&nbsp;/&nbsp;p).read_text(encoding=&quot;utf-8&quot;).splitlines())&nbsp;for&nbsp;p&nbsp;in&nbsp;TEST_ORDER)</code></td><td>오른쪽 표현을 계산해 `test_lines` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">491</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;tool_lines&nbsp;=&nbsp;sum(len((ROOT&nbsp;/&nbsp;p).read_text(encoding=&quot;utf-8&quot;).splitlines())&nbsp;for&nbsp;p&nbsp;in&nbsp;TOOL_ORDER)</code></td><td>오른쪽 표현을 계산해 `tool_lines` 변수에 저장하고 다음 줄에서 재사용합니다.</td></tr>
<tr><td class="line">492</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;output.extend(</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">493</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[</code></td><td>여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다.</td></tr>
<tr><td class="line">494</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;10.&nbsp;학습&nbsp;완료&nbsp;체크리스트&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">495</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">496</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[&nbsp;]&nbsp;`ScannerConfig`의&nbsp;여섯&nbsp;파라미터가&nbsp;어느&nbsp;모듈에서&nbsp;소비되는지&nbsp;설명할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">497</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[&nbsp;]&nbsp;`scan_image`의&nbsp;정상·미검출·입력&nbsp;오류·처리&nbsp;오류&nbsp;경로를&nbsp;설명할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">498</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[&nbsp;]&nbsp;Canny&nbsp;결과가&nbsp;contour와&nbsp;approxPolyDP로&nbsp;이어지는&nbsp;이유를&nbsp;설명할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">499</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[&nbsp;]&nbsp;네&nbsp;점&nbsp;정렬이&nbsp;틀리면&nbsp;warp&nbsp;결과가&nbsp;왜&nbsp;꼬이는지&nbsp;설명할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">500</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[&nbsp;]&nbsp;자동&nbsp;success와&nbsp;사람&nbsp;success의&nbsp;차이를&nbsp;실제&nbsp;cv19_001&nbsp;사례로&nbsp;설명할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">501</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[&nbsp;]&nbsp;GUI와&nbsp;웹캠에서&nbsp;`finally`가&nbsp;필요한&nbsp;이유를&nbsp;설명할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">502</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[&nbsp;]&nbsp;한&nbsp;이미지&nbsp;조정값이&nbsp;다른&nbsp;이미지에서&nbsp;실패하는&nbsp;파라미터&nbsp;딜레마를&nbsp;설명할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">503</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[&nbsp;]&nbsp;테스트&nbsp;하나를&nbsp;골라&nbsp;준비·실행·검증의&nbsp;세&nbsp;부분으로&nbsp;나누어&nbsp;설명할&nbsp;수&nbsp;있다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">504</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">505</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;11.&nbsp;이&nbsp;문서의&nbsp;완전성&nbsp;정보&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">506</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">507</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;애플리케이션&nbsp;파일:&nbsp;{len(SOURCE_ORDER)}개,&nbsp;원본&nbsp;물리적&nbsp;줄:&nbsp;{source_lines}줄&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">508</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;테스트&nbsp;파일:&nbsp;{len(TEST_ORDER)}개,&nbsp;원본&nbsp;물리적&nbsp;줄:&nbsp;{test_lines}줄&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">509</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;문서&nbsp;생성&nbsp;도구:&nbsp;{len(TOOL_ORDER)}개,&nbsp;원본&nbsp;물리적&nbsp;줄:&nbsp;{tool_lines}줄&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">510</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f&quot;-&nbsp;총&nbsp;해설&nbsp;대상:&nbsp;{len(SOURCE_ORDER)&nbsp;+&nbsp;len(TEST_ORDER)&nbsp;+&nbsp;len(TOOL_ORDER)}개&nbsp;파일,&nbsp;{source_lines&nbsp;+&nbsp;test_lines&nbsp;+&nbsp;tool_lines}줄&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">511</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;빈&nbsp;줄을&nbsp;포함한&nbsp;모든&nbsp;원본&nbsp;물리적&nbsp;줄을&nbsp;표의&nbsp;한&nbsp;행으로&nbsp;생성했다.&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">512</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">513</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;##&nbsp;함께&nbsp;볼&nbsp;자료&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">514</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">515</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[핵심&nbsp;개념&nbsp;가이드](concepts_guide.md)&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">516</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[발표용&nbsp;HTML](../mission-presentation.html)&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">517</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[최종&nbsp;분석&nbsp;보고서](final_analysis_report.md)&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">518</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;-&nbsp;[최종&nbsp;QA&nbsp;보고서](final_qa_report.md)&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">519</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;,</code></td><td>함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다.</td></tr>
<tr><td class="line">520</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">521</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;)</code></td><td>앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다.</td></tr>
<tr><td class="line">522</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;OUTPUT.write_text(&quot;\n&quot;.join(output),&nbsp;encoding=&quot;utf-8&quot;)</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
<tr><td class="line">523</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;print(f&quot;Generated&nbsp;{OUTPUT}&nbsp;({source_lines&nbsp;+&nbsp;test_lines&nbsp;+&nbsp;tool_lines}&nbsp;explained&nbsp;lines)&quot;)</code></td><td>현재 진행 상태나 결과를 터미널 사용자에게 출력합니다.</td></tr>
<tr><td class="line">524</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">525</td><td class="code"><code><em>빈 줄</em></code></td><td>논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다.</td></tr>
<tr><td class="line">526</td><td class="code"><code>if&nbsp;__name__&nbsp;==&nbsp;&quot;__main__&quot;:</code></td><td>조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다.</td></tr>
<tr><td class="line">527</td><td class="code"><code>&nbsp;&nbsp;&nbsp;&nbsp;main()</code></td><td>현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다.</td></tr>
</tbody></table>

</details>

## 10. 학습 완료 체크리스트

- [ ] `ScannerConfig`의 여섯 파라미터가 어느 모듈에서 소비되는지 설명할 수 있다.
- [ ] `scan_image`의 정상·미검출·입력 오류·처리 오류 경로를 설명할 수 있다.
- [ ] Canny 결과가 contour와 approxPolyDP로 이어지는 이유를 설명할 수 있다.
- [ ] 네 점 정렬이 틀리면 warp 결과가 왜 꼬이는지 설명할 수 있다.
- [ ] 자동 success와 사람 success의 차이를 실제 cv19_001 사례로 설명할 수 있다.
- [ ] GUI와 웹캠에서 `finally`가 필요한 이유를 설명할 수 있다.
- [ ] 한 이미지 조정값이 다른 이미지에서 실패하는 파라미터 딜레마를 설명할 수 있다.
- [ ] 테스트 하나를 골라 준비·실행·검증의 세 부분으로 나누어 설명할 수 있다.

## 11. 이 문서의 완전성 정보

- 애플리케이션 파일: 18개, 원본 물리적 줄: 2726줄
- 테스트 파일: 7개, 원본 물리적 줄: 664줄
- 문서 생성 도구: 1개, 원본 물리적 줄: 527줄
- 총 해설 대상: 26개 파일, 3917줄
- 빈 줄을 포함한 모든 원본 물리적 줄을 표의 한 행으로 생성했다.

## 함께 볼 자료

- [핵심 개념 가이드](concepts_guide.md)
- [발표용 HTML](../mission-presentation.html)
- [최종 분석 보고서](final_analysis_report.md)
- [최종 QA 보고서](final_qa_report.md)
