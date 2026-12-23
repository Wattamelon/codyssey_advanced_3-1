"""Generate one exhaustive Korean study guide from project Python sources."""

from __future__ import annotations

import ast
import html
import re
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "code_study_guide.md"

SOURCE_ORDER = [
    "src/document_scanner/__init__.py",
    "src/document_scanner/__main__.py",
    "src/document_scanner/config.py",
    "src/document_scanner/models.py",
    "src/document_scanner/image_io.py",
    "src/document_scanner/dataset.py",
    "src/document_scanner/preprocessing.py",
    "src/document_scanner/detection.py",
    "src/document_scanner/geometry.py",
    "src/document_scanner/postprocessing.py",
    "src/document_scanner/pipeline.py",
    "src/document_scanner/cli.py",
    "src/document_scanner/eda.py",
    "src/document_scanner/evaluation.py",
    "src/document_scanner/gui.py",
    "src/document_scanner/webcam.py",
    "src/document_scanner/convolution.py",
    "src/document_scanner/pdf_export.py",
]

TEST_ORDER = [
    "tests/test_smoke.py",
    "tests/test_preprocessing.py",
    "tests/test_detection_geometry.py",
    "tests/test_eda.py",
    "tests/test_evaluation.py",
    "tests/test_gui.py",
    "tests/test_optional_features.py",
]

TOOL_ORDER = ["scripts/generate_code_study_guide.py"]

MODULES: Dict[str, Tuple[str, str, str]] = {
    "__init__.py": ("패키지의 공개 입구", "ScannerConfig와 결과 모델을 짧은 경로로 외부에 공개", "config, models"),
    "__main__.py": ("`python -m document_scanner` 진입점", "CLI의 main을 호출하고 종료 코드를 운영체제에 전달", "cli"),
    "config.py": ("중앙 파라미터 계약", "모든 실행 방식이 같은 기본값과 검증 규칙을 공유", "preprocessing, pipeline, GUI, 평가, 웹캠"),
    "models.py": ("모듈 간 데이터 계약", "상태, 단계별 이미지, 최종 결과를 dataclass로 전달", "pipeline, GUI, 평가"),
    "image_io.py": ("이미지 입출력 경계", "한글 경로를 안전하게 읽고 쓰며 배열 형식을 검증", "전처리, 파이프라인, EDA, GUI, 평가, PDF"),
    "dataset.py": ("데이터셋 계약과 무결성", "메타데이터 스키마, 20장 구성, 경로, PNG 크기, 해시 중복 검증", "CLI, EDA, 평가"),
    "preprocessing.py": ("전처리와 엣지", "Gray → Gaussian blur → Canny를 순서대로 실행", "pipeline, CLI, convolution"),
    "detection.py": ("문서 사각형 후보 검출", "Closing, contour, 면적 필터, 다각형 근사, 볼록성 검사", "pipeline"),
    "geometry.py": ("네 점 기하와 투시 변환", "점 순서 정렬, 출력 크기 계산, homography warp", "pipeline"),
    "postprocessing.py": ("최종 스캔 강화", "지역 Gaussian 임계값으로 흑백 스캔본 생성", "pipeline"),
    "pipeline.py": ("핵심 오케스트레이터", "입출력·전처리·검출·기하·후처리를 하나의 ScanResult로 조립", "CLI, GUI, 평가, 웹캠"),
    "cli.py": ("명령행 라우터", "사용자 옵션을 파싱하고 요청한 기능 모듈로 실행을 분기", "패키지 실행의 최상위 진입점"),
    "eda.py": ("탐색적 데이터 분석", "밝기 통계와 히스토그램을 계산하고 CSV/JSON/그래프 생성", "CLI"),
    "evaluation.py": ("20장 평가와 조정 실험", "사람 라벨 병합, 성공률 집계, 리뷰 시트와 전이 행렬 생성", "CLI, pipeline, dataset"),
    "gui.py": ("정지 이미지 대화형 UI", "트랙바 재계산, 단계별 창, 충돌 없는 저장, 자원 정리", "CLI, pipeline"),
    "webcam.py": ("실시간 카메라 UI", "프레임별 scan_image 호출, 미리보기, 캡처, 카메라 해제", "CLI, GUI 유틸리티, pipeline"),
    "convolution.py": ("교육용 NumPy Gaussian", "커널 생성, 이중 루프, 벡터화, OpenCV 성능 비교", "CLI, preprocessing"),
    "pdf_export.py": ("처리 이미지 PDF 출력", "A4 방향·여백·비율 보존, 다중 페이지 저장과 구조 재검증", "CLI, image_io"),
    "test_smoke.py": ("패키지와 데이터 smoke test", "기본 import, 설정, 20장 데이터 계약 보증", "__init__, config, dataset"),
    "test_preprocessing.py": ("입출력·전처리 테스트", "정상 배열, 한글 경로, 손상 파일, 파라미터 오류 보증", "image_io, preprocessing"),
    "test_detection_geometry.py": ("검출·기하·통합 테스트", "24개 점 순열, 강한 원근, 합성 문서 전체 파이프라인 보증", "detection, geometry, pipeline"),
    "test_eda.py": ("EDA 수치 테스트", "Gray 변환, histogram, 비율과 잘못된 입력 보증", "eda"),
    "test_evaluation.py": ("평가 정책 테스트", "partial의 공식 실패 처리와 미검수 분모 제외 보증", "evaluation"),
    "test_gui.py": ("GUI 로직 테스트", "트랙바, 표시 축소, 저장 충돌 방지, 이벤트 루프 정리 보증", "gui"),
    "test_optional_features.py": ("Phase 08 테스트", "NumPy blur, PDF, 모의 웹캠과 자원 해제 보증", "convolution, pdf_export, webcam"),
    "generate_code_study_guide.py": ("학습 문서 생성 도구", "현재 Python 소스를 읽어 줄 번호·원본·한국어 설명 표를 다시 생성", "src/document_scanner, tests, reports"),
}

FUNCTION_HELP = {
    "validate_image": "이미지 배열이 지원하는 dtype과 shape인지 확인하는 함수",
    "load_image": "경로에서 이미지를 안전하게 읽는 함수",
    "save_image": "이미지를 한글 경로에도 안전하게 저장하는 함수",
    "validate_payload": "메타데이터 객체 전체의 규칙을 검사하는 함수",
    "validate_metadata": "JSON을 읽고 최종 데이터 검증 보고서를 만드는 함수",
    "to_grayscale": "입력을 독립적인 1채널 밝기 이미지로 바꾸는 함수",
    "gaussian_blur": "Gaussian 필터로 작은 노이즈를 줄이는 함수",
    "canny_edges": "두 임계값으로 엣지를 검출하는 함수",
    "preprocess_image": "전처리 세 단계를 연결하고 모든 중간 결과를 반환하는 함수",
    "find_document_candidate": "가장 큰 유효 볼록 사각형을 문서 후보로 선택하는 함수",
    "draw_document_overlay": "선택된 네 점을 원본 복사본에 빨간 선으로 그리는 함수",
    "order_points": "네 점을 좌상·우상·우하·좌하 순서로 직접 정렬하는 함수",
    "compute_output_size": "마주 보는 변 길이로 펼친 문서 크기를 계산하는 함수",
    "warp_document": "네 점의 투시 변환으로 정면 문서 이미지를 만드는 함수",
    "adaptive_threshold": "지역 밝기에 따라 흑백 스캔본을 만드는 함수",
    "scan_image": "메모리의 한 이미지를 전체 파이프라인으로 처리하는 핵심 함수",
    "scan_path": "파일을 읽은 뒤 scan_image에 넘기는 경로용 어댑터",
    "save_scan_result": "가능한 모든 단계 이미지와 상태 JSON을 저장하는 함수",
    "build_parser": "CLI 옵션과 도움말을 정의하는 함수",
    "check_setup": "Python·의존성·20장 데이터 존재를 점검하는 함수",
    "main": "CLI 인자를 해석해 해당 기능으로 분기하는 최상위 함수",
    "run_eda": "20장 전체 EDA 산출물을 생성하는 오케스트레이터",
    "summarize_labels": "사람 라벨을 조건별 엄격 성공률로 집계하는 함수",
    "run_batch_evaluation": "20장 스캔과 사람 라벨 병합을 수행하는 함수",
    "run_parameter_experiments": "기본/조정 설정과 이미지 간 전이를 비교하는 함수",
    "normalize_trackbar_values": "GUI의 원시 트랙바 값을 유효한 설정으로 보정하는 함수",
    "fit_for_display": "원본을 건드리지 않고 화면 표시용 복사본만 축소하는 함수",
    "save_unique_result": "기존 파일을 덮어쓰지 않는 이름으로 결과를 저장하는 함수",
    "run_interactive_scanner": "정지 이미지 GUI 이벤트 루프를 실행하는 함수",
    "run_webcam_scanner": "카메라 프레임 처리·표시·저장 이벤트 루프를 실행하는 함수",
    "gaussian_kernel": "정규화된 2차원 Gaussian 커널을 NumPy로 만드는 함수",
    "gaussian_blur_loop": "두 Python 반복문으로 convolution을 수행하는 교육용 함수",
    "gaussian_blur_vectorized": "sliding window와 einsum으로 blur를 벡터화한 함수",
    "benchmark_gaussian_methods": "세 Gaussian 구현의 시간과 오차를 같은 입력에서 비교하는 함수",
    "export_images_to_pdf": "하나 이상의 이미지를 비율 보존 PDF 페이지로 내보내는 함수",
    "inspect_generated_pdf": "생성된 PDF를 다시 읽어 페이지 구조를 검사하는 함수",
}

CALL_HELP = {
    "validate_image(": "공통 입출력 계약을 사용해 이미지가 비어 있지 않은 uint8 Gray/BGR/BGRA인지 확인합니다.",
    "config.validate(": "중앙 설정 객체의 모든 파라미터 범위를 먼저 검증합니다.",
    "cv2.cvtColor(": "OpenCV 색 공간 변환을 수행합니다.",
    "cv2.GaussianBlur(": "OpenCV 최적화 Gaussian blur를 적용합니다.",
    "cv2.Canny(": "OpenCV Canny 엣지 검출을 실행합니다.",
    "cv2.findContours(": "이진 엣지에서 연결된 윤곽선 목록을 찾습니다.",
    "cv2.approxPolyDP(": "많은 윤곽점들을 지정 오차 안의 다각형 꼭짓점으로 줄입니다.",
    "cv2.getPerspectiveTransform(": "원본 네 점과 목적지 네 점 사이의 3×3 투시 행렬을 계산합니다.",
    "cv2.warpPerspective(": "계산된 행렬로 실제 픽셀을 새 직사각형 좌표에 재배치합니다.",
    "cv2.adaptiveThreshold(": "주변 밝기 평균이 위치마다 다른 적응형 이진화를 실행합니다.",
    "scan_image(": "공통 핵심 파이프라인을 호출해 ScanResult를 받습니다.",
    "scan_path(": "경로 입력용 공통 파이프라인을 호출합니다.",
    "save_image(": "Unicode 경로를 지원하는 공통 저장 함수를 사용합니다.",
    "load_image(": "Unicode 경로를 지원하는 공통 로딩 함수를 사용합니다.",
    "json.dump(": "Python 자료구조를 사람이 읽을 수 있는 JSON 파일로 기록합니다.",
    "json.load(": "JSON 파일을 Python 자료구조로 읽습니다.",
    "np.asarray(": "입력을 계산하기 쉬운 NumPy 배열 표현으로 통일합니다.",
    "np.array(": "명시한 값들로 새 NumPy 배열을 만듭니다.",
    "np.zeros(": "모든 값이 0인 배열을 생성합니다.",
    "np.full(": "지정 값으로 채운 배열을 생성합니다.",
    "Path(": "문자열 또는 기존 경로를 pathlib 경로 객체로 통일합니다.",
}


def md_escape(value: str) -> str:
    return value.replace("|", "\\|").replace("`", "\\`")


def defined_symbols(path: Path) -> Dict[int, str]:
    """Map definition line numbers to detailed Korean descriptions."""

    result: Dict[int, str] = {}
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return result
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            help_text = FUNCTION_HELP.get(node.name, "이름과 타입 힌트로 책임을 드러내는 함수")
            result[node.lineno] = f"`{node.name}`: {help_text}를 정의하기 시작합니다."
        elif isinstance(node, ast.ClassDef):
            result[node.lineno] = f"`{node.name}` 클래스라는 관련 데이터·동작 묶음을 정의하기 시작합니다."
    return result


def explain_line(line: str, number: int, definitions: Dict[int, str], filename: str) -> str:
    """Return a plain Korean explanation for one physical source line."""

    stripped = line.strip()
    if number in definitions:
        return definitions[number]
    if not stripped:
        return "논리적으로 다른 코드 덩어리를 구분해 가독성을 높이는 빈 줄입니다."
    if stripped.startswith("#"):
        return "개발자가 의도나 이유를 남긴 주석입니다: " + stripped.lstrip("# ")
    if stripped.startswith(('"""', "'''")):
        return "모듈·클래스·함수의 목적을 설명하는 docstring의 시작 또는 내용입니다."
    if stripped in {'"""', "'''"}:
        return "앞에서 시작한 docstring 설명을 끝냅니다."
    if stripped.startswith("from __future__ import"):
        return "새 Python의 타입 힌트 문법을 더 안전하게 사용하도록 미래 동작을 활성화합니다."
    if stripped.startswith("from ") and " import " in stripped:
        origin, names = stripped[5:].split(" import ", 1)
        return f"`{origin}` 모듈에서 `{names}` 이름을 가져와 이 파일에서 사용합니다."
    if stripped.startswith("import "):
        return f"`{stripped[7:]}` 모듈을 가져와 아래 코드에서 해당 기능을 사용합니다."
    if stripped.startswith("@dataclass"):
        return "아래 클래스를 데이터 저장에 적합한 dataclass로 만들어 생성자·표현 등을 자동 생성합니다."
    if stripped.startswith("@"):
        return "바로 아래 정의에 decorator를 적용해 동작이나 메타데이터를 추가합니다."
    if stripped.startswith("class "):
        return "서로 관련된 상태와 동작을 묶는 클래스를 선언합니다."
    if stripped.startswith(("def ", "async def ")):
        return "재사용 가능한 함수의 이름, 입력 타입, 반환 타입을 선언합니다."
    if stripped.startswith("return ") or stripped == "return":
        return "현재 함수의 계산 결과를 호출한 쪽에 돌려주고 함수 실행을 끝냅니다."
    if stripped.startswith("raise "):
        return "계속 처리하면 잘못된 결과가 생길 수 있어 명확한 예외를 발생시킵니다."
    if stripped.startswith("assert "):
        return "개발 중 반드시 참이어야 하는 조건을 확인합니다."
    if stripped.startswith("if "):
        return "조건이 참일 때만 들여쓴 코드 블록을 실행하도록 분기합니다."
    if stripped.startswith("elif "):
        return "앞 조건이 거짓인 경우 추가 조건을 검사합니다."
    if stripped == "else:":
        return "앞선 조건들이 모두 거짓일 때 실행할 대체 경로입니다."
    if stripped.startswith("for "):
        return "여러 항목을 하나씩 꺼내 같은 처리 과정을 반복합니다."
    if stripped.startswith("while "):
        return "종료 조건을 만날 때까지 같은 처리 흐름을 반복합니다."
    if stripped == "try:":
        return "오류 가능성이 있는 작업을 시작하고 아래 except/finally에서 안전하게 처리합니다."
    if stripped.startswith("except "):
        return "지정한 종류의 예외가 발생했을 때 사용자에게 안전한 결과나 메시지를 제공합니다."
    if stripped == "finally:":
        return "성공·실패 여부와 관계없이 창·카메라 같은 자원을 반드시 정리합니다."
    if stripped.startswith("with "):
        return "파일·임시 디렉터리·mock 같은 자원을 블록 종료 시 자동 정리하는 context manager입니다."
    if stripped.startswith("continue"):
        return "현재 반복 항목의 나머지를 건너뛰고 다음 항목으로 이동합니다."
    if stripped.startswith("break"):
        return "현재 반복문을 즉시 종료합니다."
    if stripped.startswith("pass"):
        return "문법상 블록을 유지하되 여기서는 추가 동작을 하지 않습니다."
    if stripped.startswith("print("):
        return "현재 진행 상태나 결과를 터미널 사용자에게 출력합니다."
    if "self.assert" in stripped:
        method = re.search(r"self\.(assert\w+)", stripped)
        name = method.group(1) if method else "assert"
        return f"테스트의 `{name}` 검증으로 실제 결과가 기대 조건과 같은지 확인합니다."
    if "np.testing." in stripped:
        return "NumPy 배열의 값·형태를 정밀 비교해 영상 연산 결과를 검증합니다."
    if stripped.startswith("with (") or "patch(" in stripped:
        return "실제 GUI나 장치 대신 mock 동작을 연결해 자동 테스트 가능한 환경을 만듭니다."
    for needle, description in CALL_HELP.items():
        if needle in stripped:
            return description
    if stripped.startswith(("[", "(", "{")):
        return "여러 값 또는 함수 인자를 묶는 자료구조·호출 표현을 이어서 작성합니다."
    if stripped.startswith(("]", ")", "}")) or stripped in {"],", "),", "},"}:
        return "앞줄에서 시작한 목록·함수 호출·딕셔너리 표현을 닫습니다."
    if stripped.startswith("|"):
        return "Markdown 표의 한 행을 작성합니다."
    if re.match(r"^[A-Z][A-Z0-9_]*\s*=", stripped):
        name = stripped.split("=", 1)[0].strip()
        return f"파일 전체에서 공유할 상수 `{name}`의 값을 정의합니다."
    assignment = re.match(r"^([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?)\s*(?::[^=]+)?=", stripped)
    if assignment and "==" not in stripped:
        name = assignment.group(1)
        return f"오른쪽 표현을 계산해 `{name}` 변수에 저장하고 다음 줄에서 재사용합니다."
    if re.match(r"^[\"'][^\"']+[\"']\s*:", stripped):
        key = stripped.split(":", 1)[0]
        return f"딕셔너리의 {key} 키에 오른쪽 값을 연결합니다."
    if stripped.endswith(":"):
        return "새 들여쓰기 코드 블록이 이어지는 제어·정의 문장입니다."
    if stripped.endswith(","):
        return "함수 인자나 자료구조의 한 항목이며 다음 줄에서 목록이 계속됩니다."
    if stripped in {"True", "False", "None"}:
        return "조건·부재 상태를 나타내는 Python 기본값입니다."
    if filename.startswith("test_"):
        return "이 테스트 시나리오에 필요한 입력을 준비하거나 대상 함수를 호출하는 줄입니다."
    return "현재 함수 또는 자료구조를 구성하는 Python 표현이며 앞뒤 줄과 함께 한 동작을 완성합니다."


def imports_for(path: Path) -> List[str]:
    imports: List[str] = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return imports
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module:
            module = ("." * node.level) + node.module
            imports.append(module)
        elif isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
    return imports


def symbol_list(path: Path) -> List[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return []
    return [node.name for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))]


def source_rows(path: Path) -> Iterable[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    definitions = defined_symbols(path)
    for number, line in enumerate(lines, 1):
        shown = html.escape(line).replace(" ", "&nbsp;") if line else "<em>빈 줄</em>"
        explanation = html.escape(explain_line(line, number, definitions, path.name))
        yield (
            f'<tr><td class="line">{number}</td>'
            f'<td class="code"><code>{shown}</code></td>'
            f'<td>{explanation}</td></tr>'
        )


def write_header(output: List[str]) -> None:
    output.extend(
        [
            "# 문서 스캐너 코드 완전 학습 가이드",
            "",
            "> 목표: 이 문서 하나만 따라가도 프로젝트의 실행 흐름, 파일별 책임, 모듈 사이의 데이터 전달, 모든 Python 소스 줄의 의미를 추적할 수 있게 한다.",
            "",
            "## 1. 가장 효율적인 공부 순서",
            "",
            "처음부터 `cli.py` 457줄을 읽으면 분기와 옵션이 많아 핵심 알고리즘을 놓치기 쉽다. 아래 순서처럼 **작은 계약 → 영상처리 부품 → 조립 → 사용자 인터페이스 → 분석** 순으로 공부한다.",
            "",
            "1. **개념 먼저** — `reports/concepts_guide.md`에서 픽셀, Canny, contour, homography를 훑는다.",
            "2. **공통 계약** — `config.py`와 `models.py`로 어떤 값이 모듈 사이를 이동하는지 본다.",
            "3. **입력 경계** — `image_io.py`, `dataset.py`로 잘못된 데이터가 안쪽으로 들어오지 못하게 하는 방법을 본다.",
            "4. **작은 영상처리 함수** — `preprocessing.py`를 직접 REPL에서 호출해 Gray→Blur→Canny 결과를 확인한다.",
            "5. **문서 검출과 기하** — `detection.py`, `geometry.py`, `postprocessing.py`를 순서대로 읽는다.",
            "6. **전체 조립** — `pipeline.py`에서 앞 모듈들이 하나의 `ScanResult`로 연결되는 과정을 추적한다.",
            "7. **사용자 진입점** — `cli.py`의 `main`에서 `--scan-image` 분기 하나만 먼저 따라간 뒤 다른 분기를 확장한다.",
            "8. **데이터 분석** — `eda.py`와 `evaluation.py`로 연구 결과가 어떻게 CSV·JSON·그림으로 바뀌는지 본다.",
            "9. **상태가 있는 UI** — `gui.py`, `webcam.py`에서 반복 이벤트 루프와 자원 정리를 공부한다.",
            "10. **선택 기능** — `convolution.py`, `pdf_export.py`로 성능 비교와 문서 출력을 본다.",
            "11. **마지막에 테스트** — 각 테스트를 대상 모듈 옆에 놓고 '어떤 계약이 깨지지 않게 보호하는가'를 확인한다.",
            "",
            "### 추천 실습 방식",
            "",
            "- 한 파일을 읽기 전에 아래의 역할·의존성 표를 먼저 본다.",
            "- 함수 하나를 읽은 뒤 입력 타입, 정상 반환, 실패 반환을 말로 설명한다.",
            "- `pipeline.py`에 중단점을 둔다고 생각하고 `preprocessed → candidate → ordered → warped → final` 값이 어떻게 변하는지 추적한다.",
            "- 마지막에는 `python -m document_scanner --scan-image ...` 한 명령이 어느 함수들을 통과하는지 종이에 그린다.",
            "",
            "## 2. 프로젝트의 큰 구조",
            "",
            "```text",
            "사용자 명령",
            "  └─ __main__.py → cli.py",
            "                    ├─ dataset.py → metadata 검증",
            "                    ├─ eda.py → 통계·그래프",
            "                    ├─ pipeline.py → 한 이미지 스캔",
            "                    │    ├─ image_io.py",
            "                    │    ├─ preprocessing.py",
            "                    │    ├─ detection.py",
            "                    │    ├─ geometry.py",
            "                    │    └─ postprocessing.py",
            "                    ├─ gui.py → pipeline.scan_image 반복 호출",
            "                    ├─ webcam.py → pipeline.scan_image 프레임별 호출",
            "                    ├─ evaluation.py → pipeline.scan_path 20회 호출",
            "                    ├─ convolution.py → NumPy/OpenCV 비교",
            "                    └─ pdf_export.py → 처리 이미지 PDF 출력",
            "",
            "모든 경로가 config.py의 ScannerConfig와 models.py의 ScanResult 계약을 공유",
            "```",
            "",
            "## 3. 대표 실행 흐름",
            "",
            "### 단일 이미지 headless 스캔",
            "",
            "```text",
            "__main__ → cli.main → ScannerConfig 생성",
            "→ pipeline.scan_path → image_io.load_image",
            "→ pipeline.scan_image",
            "   → preprocessing.preprocess_image",
            "   → detection.find_document_candidate",
            "   → geometry.order_points / warp_document",
            "   → postprocessing.adaptive_threshold",
            "→ pipeline.save_scan_result → PNG 7단계 + result.json",
            "```",
            "",
            "### GUI 스캔",
            "",
            "```text",
            "cli.main → gui.run_interactive_scanner",
            "→ 트랙바 읽기 → config_from_trackbar",
            "→ 값 변경 시 pipeline.scan_image 재호출",
            "→ _show_stages → 키 s면 save_unique_result → finally 창 정리",
            "```",
            "",
            "### 20장 평가",
            "",
            "```text",
            "cli.main → evaluation.run_batch_evaluation",
            "→ dataset.validate_metadata → 사람 라벨 로드",
            "→ 각 이미지에 pipeline.scan_path",
            "→ 단계 저장 + 리뷰 시트 → summarize_labels",
            "→ evaluation_results.csv/json + condition_summary.csv",
            "```",
            "",
            "## 4. 파일별 책임과 상호작용 요약",
            "",
            "| 파일 | 주 책임 | 직접 연결되는 핵심 모듈 | 먼저 볼 핵심 이름 |",
            "|---|---|---|---|",
        ]
    )
    for relative in SOURCE_ORDER:
        path = ROOT / relative
        role, purpose, links = MODULES[path.name]
        symbols = ", ".join(f"`{name}`" for name in symbol_list(path)[:5]) or "진입 코드"
        output.append(f"| `{relative}` | {role}: {purpose} | {links} | {symbols} |")
    output.extend(
        [
            "",
            "## 5. 모듈 사이에서 이동하는 핵심 데이터",
            "",
            "### `ScannerConfig`",
            "",
            "모든 실행 방식이 같은 기본 파라미터를 사용하게 하는 불변 dataclass다. CLI·GUI·평가·웹캠이 각자 별도 규칙을 만들지 않게 한다.",
            "",
            "### `PreprocessingResult`",
            "",
            "원본, grayscale, blurred, edges를 한 묶음으로 보존한다. 디버깅 이미지 저장과 다음 단계 입력에 사용한다.",
            "",
            "### `DocumentCandidate`",
            "",
            "선택된 원본 contour, 네 corner, 면적, 면적 비율, 둘레를 보관한다. 검출 결과와 선택 근거를 함께 전달한다.",
            "",
            "### `PipelineStages`와 `ScanResult`",
            "",
            "`PipelineStages`는 처리된 이미지들을, `ScanResult`는 상태·단계·꼭짓점·메시지를 담는다. 실패해도 가능한 중간 단계가 남으므로 GUI와 평가가 같은 결과 형식을 사용할 수 있다.",
            "",
            "## 6. 모든 애플리케이션 코드 줄별 해설",
            "",
            "> 아래 표는 원본 파일의 모든 물리적 줄을 포함한다. 여러 줄 함수 호출은 각 줄이 단독 문장이 아니라 앞뒤 줄과 합쳐진다는 점을 기억한다. 줄 번호는 현재 프로젝트 파일 기준이다.",
            "",
        ]
    )


def append_file(output: List[str], relative: str, index: int, total: int) -> None:
    path = ROOT / relative
    role, purpose, links = MODULES[path.name]
    imports = ", ".join(f"`{name}`" for name in imports_for(path)) or "없음"
    symbols = ", ".join(f"`{name}`" for name in symbol_list(path)) or "최상위 실행문만 있음"
    line_count = len(path.read_text(encoding="utf-8").splitlines())
    output.extend(
        [
            f"### {index}/{total}. `{relative}`",
            "",
            f"- **역할:** {role}",
            f"- **왜 존재하는가:** {purpose}",
            f"- **상호작용:** {links}",
            f"- **가져오는 모듈:** {imports}",
            f"- **주요 정의:** {symbols}",
            f"- **원본 줄 수:** {line_count}",
            "",
            "<details>",
            "<summary><strong>모든 줄의 코드와 한국어 주석 펼치기</strong></summary>",
            "",
            '<table class="code-guide">',
            "<thead><tr><th>줄</th><th>원본 코드</th><th>쉬운 한국어 설명</th></tr></thead>",
            "<tbody>",
        ]
    )
    output.extend(source_rows(path))
    output.extend(["</tbody></table>", "", "</details>", ""])


def main() -> None:
    output: List[str] = []
    write_header(output)
    for index, relative in enumerate(SOURCE_ORDER, 1):
        append_file(output, relative, index, len(SOURCE_ORDER))
    output.extend(
        [
            "## 7. 테스트 파일을 공부하는 순서",
            "",
            "테스트는 구현 뒤에 별도로 읽는 파일이 아니라 각 모듈의 **실행 가능한 사용 설명서**다. 다음 짝으로 읽는다.",
            "",
            "| 구현 | 함께 볼 테스트 | 확인할 계약 |",
            "|---|---|---|",
            "| `config.py`, `dataset.py` | `test_smoke.py` | 패키지 import, 기본값, 20장 구성 |",
            "| `image_io.py`, `preprocessing.py` | `test_preprocessing.py` | dtype/shape, 한글 경로, 손상 파일, Canny 범위 |",
            "| `detection.py`, `geometry.py`, `pipeline.py` | `test_detection_geometry.py` | 사각형, 점 순서, warp, 성공·미검출 |",
            "| `eda.py` | `test_eda.py` | 밝기·histogram 계산 |",
            "| `evaluation.py` | `test_evaluation.py` | strict 성공률 정책 |",
            "| `gui.py` | `test_gui.py` | 이벤트·저장·창 정리 |",
            "| Phase 08 모듈 | `test_optional_features.py` | 수치 오차·PDF·웹캠 자원 |",
            "",
            "## 8. 모든 테스트 코드 줄별 해설",
            "",
        ]
    )
    for index, relative in enumerate(TEST_ORDER, 1):
        append_file(output, relative, index, len(TEST_ORDER))
    output.extend(
        [
            "## 9. 문서 생성 도구 줄별 해설",
            "",
            "이 가이드 자체를 현재 소스와 동기화하는 도구다. 애플리케이션 실행에는 참여하지 않지만 프로젝트의 Python 코드이므로 누락하지 않고 설명한다.",
            "",
        ]
    )
    for index, relative in enumerate(TOOL_ORDER, 1):
        append_file(output, relative, index, len(TOOL_ORDER))
    source_lines = sum(len((ROOT / p).read_text(encoding="utf-8").splitlines()) for p in SOURCE_ORDER)
    test_lines = sum(len((ROOT / p).read_text(encoding="utf-8").splitlines()) for p in TEST_ORDER)
    tool_lines = sum(len((ROOT / p).read_text(encoding="utf-8").splitlines()) for p in TOOL_ORDER)
    output.extend(
        [
            "## 10. 학습 완료 체크리스트",
            "",
            "- [ ] `ScannerConfig`의 여섯 파라미터가 어느 모듈에서 소비되는지 설명할 수 있다.",
            "- [ ] `scan_image`의 정상·미검출·입력 오류·처리 오류 경로를 설명할 수 있다.",
            "- [ ] Canny 결과가 contour와 approxPolyDP로 이어지는 이유를 설명할 수 있다.",
            "- [ ] 네 점 정렬이 틀리면 warp 결과가 왜 꼬이는지 설명할 수 있다.",
            "- [ ] 자동 success와 사람 success의 차이를 실제 cv19_001 사례로 설명할 수 있다.",
            "- [ ] GUI와 웹캠에서 `finally`가 필요한 이유를 설명할 수 있다.",
            "- [ ] 한 이미지 조정값이 다른 이미지에서 실패하는 파라미터 딜레마를 설명할 수 있다.",
            "- [ ] 테스트 하나를 골라 준비·실행·검증의 세 부분으로 나누어 설명할 수 있다.",
            "",
            "## 11. 이 문서의 완전성 정보",
            "",
            f"- 애플리케이션 파일: {len(SOURCE_ORDER)}개, 원본 물리적 줄: {source_lines}줄",
            f"- 테스트 파일: {len(TEST_ORDER)}개, 원본 물리적 줄: {test_lines}줄",
            f"- 문서 생성 도구: {len(TOOL_ORDER)}개, 원본 물리적 줄: {tool_lines}줄",
            f"- 총 해설 대상: {len(SOURCE_ORDER) + len(TEST_ORDER) + len(TOOL_ORDER)}개 파일, {source_lines + test_lines + tool_lines}줄",
            "- 빈 줄을 포함한 모든 원본 물리적 줄을 표의 한 행으로 생성했다.",
            "",
            "## 함께 볼 자료",
            "",
            "- [핵심 개념 가이드](concepts_guide.md)",
            "- [발표용 HTML](../mission-presentation.html)",
            "- [최종 분석 보고서](final_analysis_report.md)",
            "- [최종 QA 보고서](final_qa_report.md)",
            "",
        ]
    )
    OUTPUT.write_text("\n".join(output), encoding="utf-8")
    print(f"Generated {OUTPUT} ({source_lines + test_lines + tool_lines} explained lines)")


if __name__ == "__main__":
    main()
