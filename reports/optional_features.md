# Phase 08 선택 및 보너스 기능

Phase 08에서는 A~D 전체를 구현했다. 필수 스캐너 파이프라인은 변경하지 않고 독립 모듈과 CLI 진입점을 추가했다.

## A. NumPy Gaussian 컨볼루션

`src/document_scanner/convolution.py`에 다음 두 구현을 추가했다.

- 이중 `for`문: 출력 픽셀마다 커널과 윈도우의 원소별 곱을 합산
- 벡터화: `sliding_window_view`와 `einsum`으로 모든 윈도우를 일괄 계산

커널은 NumPy로 직접 생성하고 합이 1이 되도록 정규화한다. 가장자리에는 NumPy `reflect` 패딩을 사용하며 이는 OpenCV 기본 `BORDER_REFLECT_101`과 대응한다. 커널 크기 5의 sigma는 OpenCV 문서의 기본 추정식에 따라 1.1로 정했다.

실측 명령:

```powershell
.venv\Scripts\python.exe -m document_scanner `
  --benchmark-convolution "cv19_test_images\깔끔한 서비스 이용 신청서-1.png" `
  --benchmark-repeats 3 `
  --benchmark-max-dimension 256
```

| 구현 | 중앙값 실행 시간 |
|---|---:|
| NumPy 이중 루프 | 139.593 ms |
| NumPy 벡터화 | 2.138 ms |
| OpenCV | 0.057 ms |

측정 입력은 256×192 grayscale, 커널은 5×5이며 각 구현을 3회 실행한 중앙값이다. 이중 루프와 벡터화 출력은 완전히 같았고, OpenCV 출력과 평균 절대 오차는 0.0188, 최대 절대 오차는 1이었다. 실행 시간은 현재 환경의 단일 측정 세트이므로 일반적인 성능 보장값은 아니다. 원본 결과는 `outputs/benchmarks/convolution_benchmark.json`에 있다.

## B. 종횡비 자동 보정

이 기능은 Phase 04의 `geometry.compute_output_size`에 이미 구현되어 있었다. 위·아래 변 중 긴 길이를 출력 폭으로, 좌·우 변 중 긴 길이를 출력 높이로 사용하고 픽셀 양 끝점을 포함한다. 중복 구현하지 않고 다음 회귀 테스트를 보강했다.

- 300×100 가로 문서
- 100×300 세로 문서
- 위쪽 변이 짧고 아래쪽 변이 긴 강한 원근 사각형

## C. PDF 내보내기

`src/document_scanner/pdf_export.py`는 PNG/JPG 한 장 이상을 A4 단일·다중 페이지 PDF로 내보낸다. 각 이미지는 비율을 유지해 여백 안에 맞추며 `auto` 방향에서는 이미지마다 가로/세로 페이지를 선택한다. Pillow로 저장한 뒤 PDF 헤더, EOF, 페이지 객체, MediaBox를 다시 읽어 페이지 수와 구조를 검증한다.

```powershell
.venv\Scripts\python.exe -m document_scanner `
  --export-pdf outputs\pdf\scanner_samples.pdf `
  --pdf-images `
    outputs\evaluation\items\cv19_005\07_final.png `
    outputs\evaluation\items\cv19_014\07_final.png `
  --pdf-orientation auto `
  --pdf-margin-mm 10 `
  --pdf-dpi 150
```

실제 산출물 `outputs/pdf/scanner_samples.pdf`는 2페이지, 286,987바이트이며 두 페이지를 재개방해 확인했다. PDF 기능의 선택 의존성은 `Pillow>=9`이고 `requirements-optional.txt` 또는 `.[pdf]` extra로 설치할 수 있다.

## D. 웹캠 모드

`src/document_scanner/webcam.py`는 각 카메라 프레임에 기존 규칙 기반 파이프라인을 적용해 윤곽선을 표시한다.

```powershell
.venv\Scripts\python.exe -m document_scanner --webcam --camera-index 0
```

- `s`: 현재 프레임에서 검출된 전체 해상도 스캔을 `outputs/webcam_scans/`에 저장
- `q` 또는 `Esc`: 종료
- 카메라를 열 수 없거나 프레임을 받지 못하면 장치 번호와 권한을 확인하라는 오류 출력
- 정상 종료와 예외 모두에서 카메라 `release()`와 창 정리 실행

가짜 카메라 프레임 테스트로 윤곽선 처리, `s` 저장, `q` 종료, 열기 실패 오류, 카메라와 창 자원 해제를 검증했다. 이 실행 환경에서는 실제 카메라를 켜지 않았으므로 장치 드라이버, 권한, 실제 프레임 속도는 **미검증**이다.

## 검증 범위

- Phase 08 신규 테스트: 컨볼루션 3, PDF 2, 웹캠 2, 종횡비 2
- Phase 08 완료 당시 46개가 통과했고, Phase 09 손상 이미지 검증 추가 후 전체 47개가 통과했다.
- PDF에 포함된 문서 내용은 외부 배포 전 개인정보 노출 여부를 별도로 확인해야 한다.
