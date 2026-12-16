# Phase 8 — 사람 기록 (H1 형식 관찰 · G2 실데이터 검토)

계약: [PHASE8_CONTRACT.md](PHASE8_CONTRACT.md) §4.4, §9. 이 파일은 **사람이 PR 로만** 채운다. minegs 는 여기에
아무것도 쓰지 않고, 어떤 코드도 이 파일을 읽어 status 를 정하지 않는다.

현재 상태. 아래 두 줄은 H1·G2 기록을 더하는 PR 에서만 바뀐다 (H1.0):

```
External-tool compatibility (H1):     NOT VERIFIED (H1 not performed)
Human review (G2):                    NOT PERFORMED (real data not available; 0C G2 DEFERRED)
```

H1 도구 목록·reviewer: **PO 미지정** (계약 §13 #6). 이 줄은 기록 PR 이 아니라 PO 결정을 기록하는 PR (계약 §13 #6
개정과 ARCHITECTURE §14 기록) 에서 바뀐다 (H1.0, PO 확인 4).

"PO 확인 n" 은 계약 문구를 이 절차가 읽은 방식이다. 목록과 이유는 계약 §12.7 "PO 확인 항목" 에 있고, 바꾸려면 PO
결정이 필요하다.

## H1 — 형식 관찰 (실데이터 불필요)

형식을 보는 것이지 과학을 보는 것이 아니다. PO 가 정한 reviewer 가 기록된 export (`export_id` 와 파일 sha256
인용) 를 PO 가 정한 도구에서 연다. 기록 뒤에만 문서가 "<format> observed loading in <tool> <version>" 이라고 쓸
수 있다.

### H1.0 시작 조건과 범위

계약 §9 의 두 문장을 그대로 옮긴다:

> PO 가 정한 reviewer 가 기록된 export (export_id 와 파일 sha256 인용) 를 PO 가 정한 도구에서 연다.
>
> 상태 문구는 기록을 더하는 PR 에서만 "observed"·"validated" 로 바뀐다.

**시작 조건 (PO 확인 4).** 관찰을 시작하기 전에 계약 §13 #6 이 H1 도구 목록과 reviewer 를 지정했는지 본다. 지금은
미지정이다. 계약 §13 은 PO 결정이 "계약 개정과 ARCHITECTURE §14 기록으로만" 바뀐다고 하므로, 지정은 기록 PR 보다
먼저 merge 되는 별도 PR 이 적는다. 그 PR 은 계약 §13 #6, ARCHITECTURE §14, 이 파일 첫머리의 "H1 도구 목록·reviewer"
줄, 이 문단의 "지금은 미지정이다", ROADMAP "H1 준비" 문장의 "도구 목록·reviewer 는 PO 미지정" 을 함께 바꾼다. 지정
전에 누가 sample 을 열어 보아도 그것은 H1 기록이 아니고 아래 H1 표에 넣지 않는다. 기록 PR 은 설명에 그 지정 PR 을
인용한다.

**기록 PR 의 범위 (PO 확인 3).** 계약 §9 의 "기록을 더하는 PR 에서만" 을 아래 목록으로 읽는다. 첫머리의 H1·G2 두
줄은 이 PR 에서만 바뀌고, reviewer 나 구현 담당자가 따로 바꾸지 않는다. H1 기록 PR 은 다음을 함께 바꾼다:

1. 아래 H1 표의 줄 (H1.3).
2. 기록 뒤에 틀린 말이 되는 문장 모두. `tests/test_phase8_h1_sample.py` 의 `H1_STATUS_SENTENCES` 와 `STATUS` 가
   고정한 문장과 같은 목록이다:
   * 이 파일 첫머리 block 의 H1 줄 (첫 줄).
   * README: Phase 8 status 행 (`| 8 Viewer`), "시각화 · export (Phase 8)" 절의 문장
     "외부 도구 (SuperSplat 등) 호환은 **NOT VERIFIED** …", 같은 절 "H1 준비" 문단의 "H1 은 수행되지 않았다".
   * ROADMAP: Phase 8 status 행 (`| 8 | Viewer`), Phase 8 절의 문장
     "external-tool compatibility NOT VERIFIED (H1 not performed)", "H1 준비" 문장의 "H1 은 수행되지 않았다".
   * ARCHITECTURE §12 의 "외부 도구 호환은 H1 관찰 전까지 NOT VERIFIED".
   * `scripts/phase8_h1_sample.py` 의 `STATUS_H1`. 첫머리의 새 H1 줄과 같은 문장으로 바꾼다 (PO 확인 10).

   새 문구는 아래 "표의 한 줄과 status 문구" 를 따른다. 계약 §12 의 날짜가 붙은 기록 (§12.7 포함) 은 그 시점의
   기록이므로 고치지 않는다.
3. `tests/test_phase8_h1_sample.py` 의 두 테스트. status 테스트
   (`test_h1_preparation_keeps_the_status_and_the_contract_columns`) 와 문서 guard (`test_the_phase8_docs_claim_no_tool`)
   는 "H1 기록이 아직 없다" 를 지키므로 2 를 바꾸면 실패한다. 고치는 방법은 다음뿐이다:
   * 옛 status 문장이 있는 곳 (`STATUS`, `BUNDLE_TOOL_MENTIONS`, `H1_STATUS_SENTENCES`, status 테스트 안의 문장,
     `test_nothing_claims_compatibility` 의 생성기 줄) 을 새 문장으로 바꾼다. `STATUS_AT_PREPARATION` 은 계약 §12.7 의
     날짜가 붙은 기록이므로 그대로 둔다. status 테스트는 고정한 문장이 그 파일에 한 번만 있는지 본다. 새 문장이 한 파일에
     두 번 나오면 (예: ROADMAP 의 status 행과 Phase 8 절) 앞뒤 글자를 조금 더해 한 곳만 가리키게 한다.
   * 새 status 문장을 글자 그대로 guard 의 `ALLOWED` 에 더한다 (긴 것이 앞). 낱말 하나 같은 넓은 조각은 더하지 않는다.
   * PO 가 지정한 도구 이름이 `TOOL` 에 없으면 더한다.
   * `phase8_doc_sections()` 에서 절을 빼지 않고, 테스트를 지우거나 skip 하지 않는다. 문서 guard 가 절을 찾는 데
     쓰는 문자열 (절 제목, status 행의 첫 칸, ARCHITECTURE 의 "minegs 의 어떤 평가도 export 를 읽지 않는다") 은 status
     문장이 아니므로 그대로 둔다.
   * 정당한 문장이 영어 claim 단어 (`CLAIM_EN`) 때문에 걸리면 먼저 다른 말로 고쳐 쓴다. 꼭 그 말이어야 하면 그 구절을
     글자 그대로 `ALLOWED` 에 더하고 이유를 PR 설명에 적는다.
   * H1·G2·usability 표의 data 줄은 guard 가 읽지 않는다. 줄의 모양은 `test_acceptance_rows_are_complete` 가 본다.

   무엇을 왜 고쳤는지 PR 설명에 적는다.

G2 를 기록하는 PR 도 같은 방식이다. 바꾸는 문장은 `G2_STATUS_SENTENCES` 의 목록 (첫머리의 G2 줄, 이 파일 G2 절의
"실데이터가 있어야 하므로 막혀 있다 …", README·ROADMAP Phase 8 행의 human review·real data 문구, ROADMAP Phase 8 절의
"human review NOT PERFORMED, real data NOT USED") 과 `STATUS_G2` 이고, 같은 두 테스트를 같은 방법으로 고친다. 이
목록은 Phase 8 문서 안의 것이다. G2 기록이 다른 Phase 의 기록 (0C G2 DEFERRED 등) 까지 바꾸는지는 G2 를 시작할 수
있게 될 때 PO 가 정한다 (PO 확인 3).

* 절차 메모 (계약 문구가 아니다): 기록 PR 을 merge 할지는 다른 PR 과 같이 PO 가 정한다.
* **표의 한 줄과 status 문구 (PO 확인 5).** 표의 한 줄은 파일 하나 × 도구 version 하나다 (기록 규칙). 한 줄이 말하는
  것은 "그 파일이 그 도구 version 에서 그렇게 보였다" 뿐이다. 기록 뒤의 status 문구는 계약 §9 가 허락하는
  "<format> observed loading in <tool> <version>" 이고, 기록된 형식·도구·version 을 넘지 않는다. `<format>` 은 표의
  `format` 칸처럼 적는다 (예: `spz v4`. v4 의 기록으로 v3 를 말하지 않는다). 기록되지 않은 형식·도구·version 은
  NOT VERIFIED 로 남는다. 계약 §11 의 금지 문구는 기록 뒤에도 쓰지 않는다.
* H1 이 적는 것: 열리는지, 도구가 보이는 개수, 화면에서 위로 보이는 축, screenshot, 그리고 아래 key (H1.2) 와 다르게
  보이는 것. H1 이 판정하지 않는 것: 렌더링 품질, 측정, 과학적 타당성, G2.

### H1.1 sample 만들기 (합성, 학습 없음)

H1 에는 실데이터가 필요 없다. 저장소의 생성기 `scripts/phase8_h1_sample.py` 가 손으로 만든 Gaussian 무늬를 minegs 의
export 경로로 내보낸 sample 을 만든다. 생성기는 minegs 명령이 아니고 (계약 §6 그대로) 설치되는 패키지에도 들어가지
않는다 (PO 확인 1). 학습·gsplat·GPU·실데이터·실제 갱도는 관여하지 않는다. sample 은 reviewer 의 컴퓨터에서 만들고
commit 하지 않는다 (생성된 `.ply`·`.splat`·`.spz` 는 저장소에 넣지 않는다).

이 checkout 을 설치한 가상환경에서, checkout 디렉터리에서 실행한다:

```bash
pip install -e ".[export]"                  # 이 checkout 을 설치한다 (.spz v4 는 zstandard 가 필요하다)
python scripts/phase8_h1_sample.py "<OUT>"  # <OUT>: 새 (또는 빈) 디렉터리, checkout 밖
```

이 파일의 명령에 있는 자리 표시 (`<OUT>`, `<export_id>`, `<file>`, `{YYYYMMDD}`) 는 실행 전에 모두 실제 값으로 바꾼다.
경로에는 공백·한글이 있을 수 있으므로 bash 에서도 PowerShell 에서도 따옴표 안에 둔다.

Windows PowerShell 은 가상환경을 켠 뒤 checkout 에서 실행한다:

```powershell
python scripts\phase8_h1_sample.py "D:\검토\H1 sample"
$LASTEXITCODE                               # 0 이어야 한다
```

| exit | 뜻 |
|---|---|
| 0 | 끝까지 만들었다. `<OUT>` 에 `H1_SAMPLE.md` 가 있다 |
| 2 | 거부. 쓰기 전의 거부 (`<OUT>` 이 비어 있지 않음, checkout 안, 만들 수 없는 `<OUT>`, UTF-8 로 쓸 수 없는 경로, 이 checkout 이 아니거나 import 되지 않는 minegs, import 되지 않는 numpy) 는 아무것도 쓰지 않고 "Nothing was written" 이라고 말한다. 쓰는 중의 거부는 `<OUT>` 을 지우고 다시 실행하라고 말한다 |
| 4 | zstandard 가 없다 (`pip install -e ".[export]"`). 아무것도 쓰지 않는다 |
| 1 | 버그, 또는 파일 시스템이 쓰기를 거부했다 (동기화 폴더·백신 등). `<OUT>` 을 지우고 다시 실행한다 |

`<OUT>` 규칙:

* 새 디렉터리이거나 빈 디렉터리여야 한다.
* checkout 밖이어야 한다. `data/` 도 checkout 안이므로 거부한다. `data/` 가 다른 디스크로 가는 link·junction 이어도,
  checkout 밖의 link 가 그 안으로 이어져도 거부한다. `data/` 는 원본 실데이터의 자리이고, 손으로 만든 sample 을 거기
  두지 않는다.
* 짧은 로컬 경로를 쓴다. OneDrive·Dropbox 같은 동기화 폴더는 피한다: export 는 `.partial` 디렉터리를 rename 해서
  끝나는데, 동기화·백신 프로그램이 그 rename 을 막으면 exit 1 이 된다. 실행이 어떤 이유로든 멈추면 `<OUT>` 을 지우고
  다시 실행한다.
* POSIX 에서 Python 이 UTF-8 로 바꾸지 않는 비 UTF-8 locale (예: EUC-KR) 이면, 그 locale 로 읽을 수 없는 비 ASCII
  경로는 거부된다 (exit 2). C·POSIX locale 은 Python 3.10 이상이 UTF-8 로 다루므로 해당하지 않는다. 거부되면 ASCII
  경로를 쓰거나 terminal 의 locale 을 UTF-8 로 바꾼다.

`h1_sample.json` 과 `H1_SAMPLE.md` 는 네 export 를 모두 `verify-export` 로 다시 읽은 뒤 맨 마지막에 쓴다. 둘이 없으면
만들다 만 sample 이다. `.ply` 바이트는 pattern version 이 같으면 다시 만들어도 같다 (테스트가 두 `.ply` 의 sha256 을
고정한다). `.splat`·`.spz` 바이트는 numpy, zstandard, zlib, Python version 과 OS 에 따라 달라질 수 있다 (`.spz` v3
의 gzip header 는 OS byte 를 담고, 그 값은 Python version 에 따라 다르다. 예: 3.10 과 3.11). `export_id` 와
`export.json` 은 매번 다르다. 그래서 기록은 언제나 자기가 연 파일의 sha256 을 적는다.

`<OUT>` 의 내용:

| 경로 | 무엇 | 도구에서 여는가 |
|---|---|---|
| `H1_SAMPLE.md`, `h1_sample.json` | manifest (영어): export_id, 파일 경로·sha256·크기·개수·SH degree·spz version, 색·축 key, fixture 값 목록, 아래 H1 표에 옮길 줄의 틀, viewer 명령 | 아니오 (읽는다) |
| `export/<export_id>/` × 4 | `minegs viz export` 의 결과와 `export.json` | **예. 이 아래의 `.ply`·`.splat`·`.spz` 7 개만** |
| `runs/h1_axes_sh0`, `runs/h1_axes_sh3` | 생성기가 쓴 run 기록과 원본 model (`point_cloud/h1_axes.ply`, minegs frame comment 가 있다) | 아니오 |
| `dataset/`, `raw/` | minegs 합성 fixture (`minegs dataset synthetic` 이 부르는 함수). export 가 run 을 dataset 에 묶기 때문에만 있고, Gaussian 의 출처가 아니다 | 아니오 |

export 네 개, 파일 일곱 개, 파일마다 Gaussian 52 개:

| run | SH degree | `minegs viz export` 의 형식 인자 | 파일 |
|---|---|---|---|
| `h1_axes_sh0` | 0 | `--format ply --format splat --format spz` | `.ply`, `.splat`, `.spz` (v4) |
| `h1_axes_sh0` | 0 | `--format spz --spz-version 3` | `.spz` (v3, gzip) |
| `h1_axes_sh3` | 3 | `--format ply --format spz` | `.ply` (`f_rest` 45 개), `.spz` (v4, SH stream 있음) |
| `h1_axes_sh3` | 3 | `--format spz --spz-version 3` | `.spz` (v3, SH 있음) |

`h1_axes_sh3` 의 `.splat` 은 만들지 않는다. `.splat` 은 SH 를 담지 못하므로 (`f_rest` 를 버린다, 계약 §5.4.3)
`h1_axes_sh0.splat` 과 바이트가 같다.

**기록된 export (PO 확인 11).** 계약 §9 의 "기록된 export" 는 `export.json` 이 있고 `minegs viz verify-export` 가
exit 0 인 export 로 읽는다. 기록은 그것을 export_id 와 파일 sha256 으로 인용하고, `export.json` 을 첨부하지 않는다
(H1.3 6). commit 하지 않는 이 sample 의 export 도 이렇게 인용한다.

이 sample 이 아닌 다른 기록된 export 로 H1 을 해도 된다. 그때는
`minegs viz export RUN_DIR --dataset DS --format ply --format splat --format spz` (필요하면 `--spz-version 3`) 로 만들고
`minegs viz verify-export EXPORT_DIR` 가 exit 0 인 것을 본 뒤 H1.3 을 따른다. 그 장면에는 H1.2 key 가 없으므로
`observed up axis` 를 무엇으로 정했는지 notes 에 적는다.

**label.** run 기록은 학습이 없었다고 말한다: backend `handmade_h1_sample` (`trained: no`), runner
`handwritten_no_execution`, profile `h1_handmade_not_trained`. `command`·`runtime`·`trainer_config` 는 비어 있고, 실행
필드 (image, 시작·끝 시각, checkpoint, GPU 메모리 등) 는 모두 null 이다. `export.json` 의 `run.real_gpu_training` 은
false 다. run 의 status `succeeded` 는 export binding 의 전제 (계약 AD-3) 이고, 여기서는 "기록이 끝났고 final model 이
있다" 는 뜻일 뿐 학습했다는 뜻이 아니다 (PO 확인 2).

**fixture 값은 주장이 아니다.** bundle 안에는 출처처럼 읽힐 수 있는 값이 있다. 모두 minegs 의 기존 코드가 쓰는
값이고 (이 작업은 하나도 바꾸지 않았다), 이 sample 에 대해 아무것도 주장하지 않는다 (`H1_SAMPLE.md` 에도 같은 목록이
있다).

* `dataset/manifest.json` 의 source `tls`, pano_convention source `E57Embedded`, `capture_epoch`, scale basis 는 합성
  fixture (`core/synthetic.py`) 의 상수다. scan·카메라·측량이 아니다.
* `export.json` 의 `T_tls_from_local` 은 그 manifest 의 변환이다: `core/synthetic.py` 의 float32 시험용 offset
  (318300, 4012300, 120) 에 fixture 갱도의 중심을 더한 값이고, 위치가 아니다.
* `run.json`·`export.json` 의 `provenance.tool_versions` 는 생성한 컴퓨터에 설치된 package 의 목록이다. 무늬를 만드는
  데 쓰였다는 뜻이 아니다.
* `status: succeeded` 는 위의 AD-3 전제다.
* `export.json` 의 `notes` 는 모든 export 에 붙는 antialiased flag 의 고정 문구다. gsplat 이 이 model 을 만들었다는
  뜻이 아니다.
* `export.json` 의 `axes.reader_assumption` 은 계약이 spz reference 를 읽은 내용 (§5.4.5) 이고, 어떤 도구의 기록도
  아니다.

### H1.2 무늬 (색·축 key)

좌표는 `LOCAL_METRIC` 미터이고 그대로 저장된다 (축 변환 없음, `export.json` 의 `axes.conversion: none`). +z 는 minegs
viewer 의 가정일 뿐 frame 계약에 없다 (계약 §13 #1). 그래서 이 sample 은 도구의 축 규약을 말하지 않는다. 도구가 무엇을
위로 보이는지는 reviewer 가 적는다.

| 부분 | 위치 (저장 좌표, m) | 색 (DC) | 개수 | 모양 |
|---|---|---|---|---|
| 원점 | (0, 0, 0) | 흰색 | 1 | 둥글다 (σ 0.039 m) |
| +x 팔 | x = 0.125 … 1.0 (0.125 간격), 끝 1.125 | 빨강 | 구슬 8 + 끝 1 | 둥근 구슬 (σ 0.024 m). 끝은 팔 방향으로 길쭉하다 (σ 0.050 × 0.011 m, 약 4.5 : 1) |
| +y 팔 | y = 0.125 … 2.0 (0.125 간격), 끝 2.125 | 초록 | 구슬 16 + 끝 1 | 같다 |
| +z 팔 | z = 0.125 … 3.0 (0.125 간격), 끝 3.125 | 파랑 | 구슬 24 + 끝 1 | 같다 |

* 합계 52. 팔은 양의 방향에만 있다. 팔은 색으로, 구슬 개수로 (8·16·24, 투영과 무관), 길이 순서로 (빨강이 가장 짧고
  파랑이 가장 길다) 구별한다. 색이 key 와 다르게 보이면 개수나 길이로 팔을 정한다.
* 원점 (σ 0.039 m) 과 첫 구슬 (0.125 m) 사이는 약 3.2σ 다. 멀리서도 구슬이 원점에 붙어 보이지 않게 한 크기다. 도구가
  카메라를 멀리 두고 시작하면 확대해서 본다.
* 끝의 길쭉한 Gaussian 은 rotation 으로 팔 방향에 눕혀 두었다 (+x 는 단위 quaternion, +y 는 z 축으로 +90°, +z 는
  y 축으로 −90°). 끝이 팔과 다른 방향으로 서 있으면 notes 에 적는다.
* 도는 방향: +z 팔 끝에서 원점 쪽으로 볼 때 +x 팔 (빨강) 에서 +y 팔 (초록) 로 도는 방향을 적는다. 저장 좌표를 오른손
  좌표계로 그리면 반시계 (ccw), 왼손 좌표계로 그리면 시계 (cw) 방향이다. 어느 쪽이 맞는지는 판정하지 않는다 (계약 §13 #1).
* SH 3 변형 (`h1_axes_sh3`): 위치와 DC 색은 `h1_axes_sh0` 과 같다. `f_rest` 45 개 중 `f_rest_1` = +0.5 만 0 이 아니다.
  빨강 channel 의 degree 1 계수 셋 중, 카메라에서 Gaussian 으로 가는 방향의 z 성분에 곱해지는 계수다. 3DGS reference
  식 (색 = 0.5 + C0·dc − C1·y·sh1 + C1·z·sh2 − C1·x·sh3, (x, y, z) 는 카메라→Gaussian 단위 방향) 으로 계산하면 저장
  좌표의 −z 쪽에서 볼 때 더 빨갛고, +z 쪽에서 볼 때 덜 빨갛고, 옆에서 (z 성분 0) 볼 때 그대로다. 예: 파랑 구슬의 빨강
  값은 0.049 에서 −z 쪽 정면이면 약 0.29, +z 쪽 정면이면 0 (clip) 이 된다. 이것은 저장 값을 reference 식으로 계산한
  것이고 어느 도구에 대한 주장도 아니다. 0.5 는 `.spz` 의 degree 1 격자에 정확히 놓인다 (byte 192). `.splat` 은 SH 를
  담지 못한다.

### H1.3 절차 (도구 하나, 파일 하나마다)

1. 열기 전에 네 export 를 모두 다시 확인한다. 각각 exit 0 이어야 한다. 하나라도 아니면 그 sample 로 기록하지 않는다.
   `H1_SAMPLE.md` 의 "Re-check every export" 에 `<OUT>` 에서 실행할 명령이 있다:
   ```bash
   cd "<OUT>"
   minegs viz verify-export "export/<export_id>"
   ```
   PowerShell 은 명령마다 그 뒤에 `$LASTEXITCODE` 가 0 인지 본다.
2. 열 파일의 sha256 을 계산해 `H1_SAMPLE.md` 의 값과 같은지 본다: `sha256sum "<file>"`, PowerShell 은
   `Get-FileHash -Algorithm SHA256 "<file>"` (대문자 hex 로 나온다. 대소문자는 표기 차이다).
3. 도구를 적는다: 이름, version 또는 commit SHA, 웹 도구면 URL 과 화면에 보이는 version, 날짜, OS, browser 와 그
   version. spz reference loader 는 build 한 commit SHA 와 build·실행 옵션 (좌표계 옵션을 바꿨다면 그 값) 을 적는다.
4. 파일을 연다. 도구가 처음 보이는 화면을 screenshot 한다. "view reset"·"frame all" 같은 도구 기능을 썼으면 그 뒤의
   화면도 찍고, 무엇을 눌렀는지 notes 에 적는다. 무늬가 작게 보이면 확대한다.
5. 아래 H1 표에 한 줄을 더한다. 칸은 계약 §4.4 그대로다. `H1_SAMPLE.md` 끝의 "Rows for the H1 table" 에서 연 파일의
   줄을 복사해 `{…}` 칸을 모두 채운다. `{…}` 나 `<…>` 가 남은 줄은 기록이 아니다 (`test_acceptance_rows_are_complete`).
   칸 안에서는 `|` 를 쓰지 않는다 (칸이 나뉜다). 오류 메시지를 옮길 때는 낱말은 그대로 두고 `{`·`}`·`<`·`>` 만 `(`·`)`
   로 바꾼다 (예: `at <anonymous>:1:1` 은 `at (anonymous):1:1`).
   * `date`: `YYYY-MM-DD`. `reviewer`: PO 가 정한 사람.
   * `export_id`·`file sha256`·`format`: 줄 틀에 이미 있다. 2 에서 계산한 값과 같아야 한다.
   * `tool + version/commit/URL`: 3 의 기록.
   * `loads (Y/N)` (PO 확인 6): Y 는 오류 없이 Gaussian 이 화면에 그려진 것이다 (화면이 없는 loader 는 오류 없이 개수를
     돌려준 것). 오류 메시지·빈 화면·멈춤은 N 이고, 메시지를 notes 에 옮긴다. 도구에 그 형식을 여는 메뉴 자체가 없으면
     N 이고 notes 에 `format not offered` 라고 적는다.
   * `count shown` (PO 확인 6): 도구 자신이 보이는 개수. 보이지 않으면 `not shown`. manifest 의 52 를 옮겨 적지 않는다.
   * `observed up axis` (PO 확인 7): 화면 위쪽을 향하는 팔의 저장 축, 또는 화면 아래쪽을 향하는 팔의 음의 축이다 (예: 초록 팔이
     아래를 향하면 `-y`). 도구가 좌우로 도는 turntable 궤도를 쓰면, 좌우로 돌려도 수직으로 남는 축이다. 어느 팔도 수직에서
     약 30° 안에 없으면 `none` 이고 notes 에 모양을 적는다. 화면이 없는 loader 는 `n/a`. 도구에 up 설정이 있으면 그 값을
     notes 에 적는다.
   * `screenshots` (PO 확인 8): PR 대화에 첨부한 파일의 이름과 그 첨부 URL (계약 §4.4 의 "screenshot paths"). URL 은 GitHub 가
     첨부할 때 만드는 주소를 그대로 적고 `<…>` 로 감싸지 않는다. 예: `h1_20261220_toolname_h1_axes_sh0_spz4.png
     https://github.com/user-attachments/assets/…`. 파일 이름만으로는 commit 된 줄에서 그림을 찾을 수 없다.
   * `notes`: 줄 틀의 항목을 채운다. `colours=key` 또는 `colours=other(무엇)`, `arm order by length/beads=Y/N` (구슬
     개수나 길이 순서가 key 와 같은가. 필요하면 궤도를 돌려 본다), `xy-turn from +z tip=ccw/cw/unsure` (H1.2),
     `tips along arms=Y/N`, SH 3 파일이면 `sh: from -z side=redder/less red/same/other(…)` (−z 쪽에서 볼 때 빨강, H1.2).
     그 밖에 본 것은 `;` 로 이어 적는다.
   * 판정은 `loads`·`count shown`·`observed up axis` 칸과 notes 의 `=` 항목에만 적는다. 나머지 notes 에는 화면에 무엇이
     있었는지 (메시지, 모양, 누른 기능) 를 적고 판정하는 말을 더하지 않는다.
6. screenshot 은 PR 대화 (conversation) 에 첨부하고 commit 하지 않는다 (표에는 5 의 이름과 URL 만, PO 확인 8). 기록 PR 은 파일을
   하나도 더하지 않는다: screenshot, `<OUT>` 의 어떤 파일 (`.ply`·`.splat`·`.spz`·`export.json`·`H1_SAMPLE.md` 등)
   도 commit 하지 않는다. 기록 PR 이 고치는 문서·테스트는 H1.0 에 있다. `export.json` 은 run 디렉터리의 절대 경로
   (`run.run_dir`) 와 컴퓨터 이름 (`provenance.host`) 을 담으므로 첨부하지 않고, export_id 와 sha256 으로 인용한다.
   screenshot 에 개인 정보 (사용자 이름이 든 경로 등) 가 보이면 가린다.

| date | reviewer | export_id | file sha256 | format | tool + version/commit/URL | loads (Y/N) | count shown | observed up axis | screenshots | notes |
|---|---|---|---|---|---|---|---|---|---|---|

## G2 — 실데이터 사람 검토 (ROADMAP §2 의 G2)

실데이터가 있어야 하므로 막혀 있다 (0C G2 DEFERRED, Phase 2 real E57 G2 NOT RUN). 합성 데이터로 한 walk-through 는
"usability only" 로 적고 G2 가 아니다.

절차:
1. `minegs viz view DS --run ... [--tls | --golden-gate] [--surface] [--sections] --describe scene.json` 으로 장면
   description 을 쓰고 그 sha256 을 기록한다.
2. 같은 인자로 `minegs viz view` 를 띄워 (127.0.0.1) 두 목록을 확인한다: `docs/PHASE2_E57_G2.md` §10 체크리스트와
   0C G2 의 Viser 항목 (`docs/ROADMAP.md` Phase 0C).
3. export 하고 `verify-export` 를 돌린다.

| date | reviewer | dataset_id / dataset_hash | run_ids | SceneDescription sha256 | §10 항목별 pass/fail/notes | 0C G2 Viser 항목 pass/fail/notes | export_ids |
|---|---|---|---|---|---|---|---|

## usability only — H1 sample 로 minegs viewer 써 보기 (G2 아님)

계약 §9 그대로: "합성 데이터로 한 walk-through 는 "usability only" 로 기록하고 G2 가 아니다." 그 기록을 이 절 끝의
별도 표에 남긴다 (§4.4 의 두 표와 열이 다르다, PO 확인 9). 이 절의 기록은 H1·G2 status 를 바꾸지 않고, 위의 H1 표나
G2 표에 넣지 않는다. minegs viewer 에서 본 것은 다른 도구에 대해 아무것도 말하지
않고 (H1 아님), 갱도나 측정에 대해서도 말하지 않는다 (G2 아님).

viewer 는 `viz` extra (viser) 가 필요하다: `pip install -e ".[viz]"`. `<OUT>` 으로 옮겨 (cd) `H1_SAMPLE.md` 의
"minegs viewer" 절 명령을 실행한다. 명령은 아래와 같다. `<OUT>` 은 sample 디렉터리로, `{YYYYMMDD}` 는 날짜 (예:
`20261220`) 로 바꾼다:

```bash
cd "<OUT>"
# viser 없이 장면을 만들어 description 을 새 파일로 쓴다 (exit 0). 이미 있는 파일 이름은 거부된다 (exit 2)
minegs viz view dataset --run runs/h1_axes_sh0 --describe review/scene_{YYYYMMDD}.json
# 같은 인자로 띄운다: 127.0.0.1:8080, Ctrl-C 로 끝낸다
minegs viz view dataset --run runs/h1_axes_sh0
```

* 다른 컴퓨터에서 보려면 SSH port-forward 를 쓴다 (이 프로젝트가 시험하지 않았다). 같은 port 번호로 받는다
  (`ssh -L 8080:127.0.0.1:8080`). 다른 local port 로 받으면 page 의 Origin 이 달라 viewer 가 websocket 을 1008 로
  닫고 화면이 연결되지 않는다 (계약 §12.2). `--host` 는 없다 (계약 AD-9).
* 볼 것:
  * info 의 banner (`Display only: …`) 와 `+z up assumed (not part of the frame contract)`.
  * layers 목록: `centerline`·`holdout`·`cameras`·`init`·`runs/h1_axes_sh0`.
  * run layer 의 `52 of 52 shown`, `profile h1_handmade_not_trained`, `Gaussian splats, not a surface; view-independent
    DC colour`.
* 무늬는 `LOCAL_METRIC` 원점에 있고, 합성 갱도의 벽 (init 점) 은 원점에서 약 2.5 m 부터 있다. 그래서 +x·+y 팔은 벽
  안쪽에 있지만 +z 팔 (끝 3.125 m) 의 마지막 구슬 몇 개와 끝은 벽에 걸치거나 벽 밖에 있다.
* 원점 둘레에는 무늬가 아닌 것도 그려진다. 노란 centerline 이 원점에서 약 0.03 m 옆을 지나 +x 팔 (빨강) 과 거의
  나란히 뻗는다. 파랑 train camera frustum 둘이 원점에서 약 1.3 m 에 있다 (+z 팔의 파랑과 비슷한 색).
* 무늬만 보려면 layers 에서 `init`·`centerline`·`holdout`·`cameras` checkbox 를 모두 끈다. `--no-init` 로 띄우면 init
  만 빠지고 centerline·holdout·cameras 는 그대로 그려진다 (그때는 describe 도 같은 인자로 쓴다).
* viewer 는 DC 색만 그린다. 그래서 `h1_axes_sh3` 의 SH 계수는 여기서 보이지 않는다. `--run runs/h1_axes_sh3` 을 더하면
  같은 모양이 겹쳐 보인다.
* 표에는 자기가 쓴 describe 파일의 sha256 과 실행한 명령을 그대로 적는다.

| date | reviewer | minegs commit | describe 파일 sha256 | 실행한 명령 | 본 것 | notes |
|---|---|---|---|---|---|---|
