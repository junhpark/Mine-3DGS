# Phase 9 — 영상 시각용 3DGS 와 실행 런처 계약 (freeze)

| 항목 | 값 |
|---|---|
| 상태 | **frozen (C0)**. PO 결정 (2026-12-16) 을 §13 에 반영했다. 효력은 PO 가 이 PR 을 merge 한 때부터다 (§10). 그 전에는 V1–V4 의 제품 코드를 쓰지 않는다 (지시서 §1, §6 S0). 감사 probe 는 저장소 밖 scratch 에서만 했고 commit 하지 않았다 |
| branch | `claude/phase9-v0`. 이 단계의 변경은 문서뿐이다: 이 문서, `docs/ARCHITECTURE.md` §14 항목 하나, `docs/ROADMAP.md` 상태 행 하나, 개정 표시 소절 둘 (`docs/PHASE8_CONTRACT.md` §12.8, `docs/PHASE3_CONTRACT.md` §17.7, #21) |
| base | `main @ 359c388` (PR #30 "Phase 8 H1 preparation") |
| 작성일 | 2026-12-15 (초안), 2026-12-16 (PO 결정 반영, freeze) |
| 지시서 | PO 의 "Mine-3DGS Phase 9 개발 지시서 — 영상 시각용 3DGS와 실행 런처" (문서에 적힌 날짜 2026-12-16). 저장소 밖 문서다. 이 계약이 기대는 지시서 문장은 절 번호와 함께 여기 옮겨 적는다 |
| 정본 | PO 가 freeze 한 뒤에는 이 문서가 정본이다. 지시서는 순서·작업 방식·멈춤 조건·보고 형식만 정한다 (지시서 §0 "지시서와 계약의 관계") |
| freeze 범위 | §0–§11·§13–§15. §12 는 구현 기록이다 (Phase 8 선례, `docs/PHASE8_CONTRACT.md:942`) |
| 기존 계약 | Phase 3·Phase 8 을 포함한 모든 기존 계약은 frozen 이다. 이 문서는 그 본문 줄을 고치지 않는다. 바꿀 곳은 §14 "기존 계약 개정 목록" 에 적었다. 그 개정은 **PO freeze (이 PR 의 merge) 뒤에만** 효력이 있다. ARCHITECTURE §14 에 기록했고, 해당 계약의 구현 기록 절에 개정 표시 소절을 넣었다 (Phase 8 §12.8, Phase 3 §17.7) |

**인용 규칙.**
* `minegs/` 아래 코드는 패키지 기준 경로다 (`cli/ingest.py:466`). 그 밖은 repo root 기준이다 (`tests/…`,
  `docs/…`, `docker/…`, `.github/…`). 저장소의 줄 번호는 모두 base `359c388` 기준이고, freeze 뒤에도 그대로 base
  기준이다. 이 PR 이 다른 문서에 넣는 곳은 넷이다. 모두 base 의 어느 줄 **뒤**에 들어가는지로 적고, 줄 수 (= 그 뒤
  줄이 이 branch 에서 밀리는 수) 를 함께 적는다. 지우는 줄은 없다.
  * `docs/ROADMAP.md`: Phase 9 상태 행 하나 (1 줄). base 34 행 (Phase 8 행) 뒤.
  * `docs/ARCHITECTURE.md` §14: Phase 9 항목 하나 (25 줄). base 509 행 (2026-12-13 항목의 끝) 뒤.
  * `docs/PHASE8_CONTRACT.md`: §12.8 소절 (39 줄). base 1379 행 (§12.7 의 끝) 과 빈 1380 행 뒤, §13 제목 (base 1381 행)
    앞.
  * `docs/PHASE3_CONTRACT.md`: §17.7 소절 (14 줄). base 945 행 (§17.6 의 끝, 파일 끝) 뒤.

  그래서 이 PR 의 삽입만 보면 (base `359c388` 에 이 PR 의 diff) 그 뒤 줄이 밀린다 (예: ROADMAP `:466` → 467, Phase 8
  `:1387-1388` → 1426-1427). main 에는 이 PR 보다 먼저 GitHub PR #33 (`80c8013`) 이 Phase 8 §12.2 끝 (base 1089 행 뒤)
  에 40 줄을 넣었고 이 branch 는 그 main (`928a0a2`) 을 merge 했다. 그래서 이 branch 와 이 PR 의 merge 뒤 main 에서는
  Phase 8 의 base 1089 행 뒤 줄이 40 줄, base 1379 행 뒤 줄이 모두 79 줄 밀린다 (§12.8 은 1421 행부터, §13 #1·#2 는
  1466-1467). 이
  문서가 인용하는 줄 가운데 삽입 뒤에 있는 것은 ROADMAP (`:466`·`:525-529`·`:634-636`·`:1037-1040`) 과 Phase 8 §13
  (`:1387-1388`) 이다. 둘 다 base 번호로 읽는다 (`git show 359c388:<path>`). 이 문서가 인용하는 ARCHITECTURE 줄은 모두
  삽입 앞이고, README (`:383`·`:433-435`) 는 이 PR 이 바꾸지 않는다.
* upstream 은 읽기 전용 clone 을 아래 tag 에서 읽었다. 접두어로 구분한다.
  * `gsplat:` = nerfstudio-project/gsplat tag `v1.5.3` (`937e299`). `gsplat:examples/simple_trainer.py` 의 sha256
    은 저장소의 `UPSTREAM_TRAINER_SHA256` (`train/backends/gsplat.py:70`) 과 같다.
  * `pycolmap-fork:` = gsplat trainer 의 COLMAP reader `rmbrualla/pycolmap@cc7ea4b`
    (`gsplat:examples/requirements.txt:4`).
  * `colmap:` = colmap/colmap tag `4.0.0` (`8bac7b9`). base 의 `docker/Dockerfile.gpu:17` 이 고정한 버전이다. Phase 9 의
    고정 버전은 4.0.4 다 (#10, 2026-12-16). 감사의 줄 인용은 4.0.0 에서 읽은 그대로 둔다.
  * `colmap@<tag>:` = 같은 저장소의 다른 tag 다. blob 없이 scratch 에 fetch 한 사본에서 읽었다 (§2.5 C1 에서만 쓴다).
  * `torch@v2.4.1:` = pytorch/pytorch tag `v2.4.1` 의 파일 하나를 GitHub raw 에서 scratch 로 받아 읽은 것이다
    (`torch/utils/cpp_extension.py`, sha256 `d153b9e9…`). PO 의 `.venv` 에 들어갈 torch 2.4.1 cu124 의 extension
    빌드 규칙을 보려는 것이다 (§2.4 W18).
  * `theta-api-specs:` = 제조사 Ricoh 의 공식 GitHub 저장소 ricohapi/theta-api-specs, commit `15d1910`
    (https://github.com/ricohapi/theta-api-specs).
  * `viser/…` = `/root/venv-minegs` 의 viser 1.1.1 site-packages 이고, `viser/client/src/…` 는 그 client 소스다.
    CI 환경이 아니다.
  * `websockets/…` = 같은 venv 의 websockets 16.1.1 site-packages (viser 의 의존성) 다.
  * `torch@2.15.0:` = 같은 venv 에 설치된 torch `2.15.0+cu132` 의 site-packages 다 (§2.8 P2 에서만 쓴다). PO 의
    torch 2.4.1 에서 같은 줄인지는 확인하지 않았다.
  * `subprocess.py:N` = CPython 3.11 표준 라이브러리 (`/usr/lib/python3.11`).
  * `ffmpeg:` = FFmpeg `n6.1.1` 소스 (scratch 에 받은 사본).
* 짧은 인용. 접두어 없는 파일 이름 (`simple_trainer.py:80`) 은 같은 표 행이나 같은 절에서 앞서 적은 전체 경로
  (접두어가 있으면 접두어까지) 를 가리킨다. 그 범위에 같은 이름의 다른 파일이 있으면 짧게 쓰지 않는다. 파일 이름
  없는 `:N` 은 같은 행에서 바로 앞에 적은 파일이다 (표 밖에서는 같은 문단).
* URL 은 공식 문서다. 이 세션의 proxy 는 colmap.github.io·theta360.com·docs.python.org·learn.microsoft.com·
  docs.nvidia.com·download.pytorch.org 를 직접 열지 못했다 (fetch 도구로도 열리지 않았다). 그 내용은 server-side
  검색 결과로 확인했고 **[web]** 으로 표시한다. 검색 결과는 요약이라서 줄 단위 인용이 아니다. PO 결정 (2026-12-16,
  §13.3 O-17): freeze 전 링크 확인은 하지 않는다. **[web]** 표시는 그대로 남고, 실제 설치 버전은 PO 첫 실행 기록
  (§4.5) 이 확인한다.
* 감사 행 번호 (A·E·W·C·T·D·P) 는 감사 노트의 번호를 따른다. A12 (upstream preset·step·data_factor) 는 §5.7 표로
  옮겼으므로 결번이다.
* "probe" 는 repo 를 바꾸지 않은 실행이다. probe 와 감사 노트는 scratch 에 있고 commit 하지 않는다 (지시서 §1).
  이 계약은 거기서 나온 사실을 여기 옮겨 적었으므로 노트 없이도 선다.

**검증 표시** (모든 증거 행 끝에 붙인다).
* **[read]** 파일을 그 commit 이나 tag 에서 읽었다.
* **[ran]** 저장소 밖 scratch 에서 실행해 결과를 봤다.
* **[web]** 공식 문서를 server-side 검색이나 fetch 로 확인했다.
* **[inferred]** 위 증거에서 추론했다. 실행하지도 확인하지도 않았다.

**해석 표시.** 지시서가 정하지 않은 것을 이 문서가 해석한 곳에는 **PO 확인** 을 붙였다. PO 는 2026-12-16 에 번호
결정 (#1·#3·#5–#9·#12·#13·#15–#24·#26–#31) 을 "추천안대로 승인 ("PO 확인" 해석 포함)" 했다. 그래서 초안의 해석 가운데
번호 결정에 딸린 것 (#7·#16·#18·#19·#22·#28·#30·#31) 만 **PO 확인됨 (2026-12-16)** 으로 바꿨다. 번호 결정에 딸리지 않은
초안의 해석 넷 (§5.8 cwd, §9 (b) 의 exit 0 과 하한 L, §15.2 끝의 지시서 §5.3 읽기), freeze 편집에서 PO 결정을 본문
규칙으로 옮기며 새로 붙인 해석, merge 전 보정에서 생긴 해석 둘 (viewer-guard PR 의 test-support 변경, V4 runbook 의
`docs/GATES.md` §11 인용) 은 **PO 확인** 으로 남기고 §13.4 에 모았다.

## 0. 시작 기록 (2026-12-15)

| 항목 | 값 |
|---|---|
| base | `main @ 359c388` (PR #30 merge). 지시서 §2 기준 열린 PR 은 없다. V0 PR 본문에서 다시 확인한다 |
| branch | `claude/phase9-v0`, base 와 같은 commit 에서 시작했다 |
| 테스트 수 | 이 환경의 collect 결과는 1840 이다 (`-m "not viz"` 1837, `-m viz` 3; 이 환경에는 viser 가 설치돼 있다) [ran]. 실행 결과 (passed·skipped) 와 ruff 결과는 V0 PR 본문 (지시서 §7.3) 에 붙인다 |
| Python | `/root/venv-minegs`: Python 3.11, viser 1.1.1, torch `2.15.0+cu132`. GPU 가 없고 `torch.cuda.is_available()` 는 False 다 [ran] |
| ffmpeg | `/usr/bin/ffmpeg` 6.1.1 (apt `6.1.1-3ubuntu5`) 이 있다 [ran] |
| COLMAP | PATH 에 없다. apt 후보는 `3.9.1-2build2` (Ubuntu 24.04) 이고, 저장소는 이 버전을 거부한다 (`ingest/video/sfm/base.py:29,131-154`) [ran]. 감사용으로만 scratch 에 COLMAP 4.0.0 CPU 소스 빌드 (§2.5) 와 공식 pycolmap 4.0.0 wheel (§2.1) 을 따로 두었다. 둘 다 제품 환경이 아니다 |
| GPU·Windows | 둘 다 없다. 실제 GPU 학습과 Windows 동작은 이 세션에서 확인할 수 없다. 그 확인은 PO 의 첫 데스크톱 실행이 한다 (지시서 §7.2, §9) |
| network | pypi.org 에는 접속된다. 위 인용 규칙의 host 들은 직접 열지 못했다 ([web] 표시) |
| 저장소 공개 여부 | public 이다 (GitHub API `private: false`) [ran]. GitHub-hosted runner 사양이 이것에 따라 정해진다 (§2.5) |

시작 성숙도 (이 문서는 바꾸지 않는다).
* Phase 3 은 implemented and structurally tested 이고 미검증이다. 실제 COLMAP·GPU·렌더러·실측 영상은 한 번도
  실행되지 않았다 (`docs/ROADMAP.md:29`; `docs/PHASE3_CONTRACT.md` §17.3).
* Phase 8 은 implemented and structurally tested (G1) 이고 NOT VALIDATED 다 (`docs/ROADMAP.md:34`).
* Phase 9 는 없다. 이 문서 뒤의 상태는 §11 "이 문서 시점" 이다.

## 1. 목적과 non-goals

**배경.** Phase 3 은 영상·360 → `FrameSetRecord` → `SfmRecord` → `RegistrationRecord` → dataset → 학습을 구현했다
(구조 검증만). dataset 은 측정된 Sim(3) 가 있을 때만 만들어진다. 계약 문장은 "**선언 금지.** `SFM_INTERNAL →
TLS_GLOBAL` 은 언제나 측정이다" (`docs/PHASE3_CONTRACT.md:461`) 다. 실데이터를 확보하는 동안 PO 는 TLS 없이
만든 3DGS 를 보고 공유하기를 원한다 (지시서 §0). Phase 9 는 Phase 3 의 앞부분 (frameset·SfM) 을 그대로 쓰고,
측정 문 대신 **시각용 문** 을 하나 더 낸다.

**목적** (지시서 §0 PO 결정 #1–#4, §3.1).
1. **시각용 경로 (V1).** 일반 동영상, 360 영상 (Ricoh Theta 의 스티칭된 equirectangular), 사진 묶음을 입력으로
   받는다. 흐름은 Phase 3 frameset·SfM (바꾸지 않음) → 시각용 학습 문 → `visual/<visual_id>/` 이고, 거기에 모델과
   `visual.json` (`VisualRunRecord`) 을 쓴다. 결과는 `SFM_INTERNAL` (임의 축척) 에 있다. record 는
   `metric: false` 를 적고, 화면은 "NOT METRIC" 을 표시한다. 시각용 결과는 viewer 와 export 로만 쓸 수 있다.
2. **시각용 viewer·export 모드 (V2).** Gaussian·카메라 frustum·sparse 점을 그리고 "NOT METRIC — arbitrary scale"
   배너를 보인다. `.ply`·`.splat`·`.spz` export 의 record 는 `frame: SFM_INTERNAL`·`unit: arbitrary`·`metric: false`
   를 적는다.
3. **실행 런처 (V3).** `minegs gui` 를 실행하면 127.0.0.1 에 브라우저 화면 하나가 열린다. 화면은 환경 점검 →
   입력 → 단계별 실행 → 로그·취소 → 같은 화면의 결과 보기·export 로 이어진다. 런처는 CLI 의 껍데기다.
4. **실제 도구 (V1).** 이 프로젝트에서 처음으로 CI 가 실제 ffmpeg·COLMAP 을 돌린다 (CPU, 합성 영상). 시각용
   경로가 쓰는 COLMAP 명령에 대해서는 Phase 3 §16 #5 ("문자열로만 검증", `docs/PHASE3_CONTRACT.md:752-754`) 가
   이것으로 닫힌다.

**non-goals.** 아래는 이 계약 개정 없이 열지 않는다.
* 시각용 결과를 측정·평가·변화 비교에 쓰는 것, viewer 의 거리 재기 도구 (지시서 §3.2).
* 시각용 결과를 측정용으로 바꾸는 단축이나 우회 flag. 측정용으로 가는 길은 기존 `eval register` →
  `dataset from-sfm` 하나뿐이다 (지시서 §1, §3.2).
* 런처에서 E57·e2e·RunPod 을 실행하는 것. 이번에는 CLI 그대로 둔다 (지시서 §3.2).
* 새 SfM·학습 알고리즘, 분할 모델로 만든 사람·배경 mask, 영상 안정화 (지시서 §3.2).
* upstream trainer 수정 (손실 함수·densification, 지시서 §1). 따라서 trainer 가 mask 를 쓰게 하는 것도 하지
  않는다. trainer 는 비 fisheye camera 의 mask 를 읽지 않는다 (§2.1 A6).
* Theta 의 dual-fisheye 원본 (스티칭 전) 을 스티칭하는 것. THETA X 의 렌즈별 `_0`/`_1` fisheye 파일도 받지
  않는다 (지시서 §3.2).
* Windows 설치 파일 (exe)·데스크톱 앱 포장, 외부 접속 (`--host`·share URL·tunnel) (지시서 §1, §3.2).
* Phase 3 출력 형식과 동작의 변경. crop 파일 이름, `--fix-intrinsics` 기본값, component 열거, ffmpeg 버전 probe 가
  여기 들어간다. 사실은 §2 에 적었고 결정은 §13 에서 한다 (지시서 §1 "기존 경로는 그대로").
* 측정 경로의 바이트·판정 변경 (`eval register` → `dataset from-sfm`, 지시서 §1). 측정용 viewer·export 의 동작
  변경도 하지 않는다. 단 §14 개정 목록에서 PO 가 승인한 것은 예외다: raw PLY diagnostic 경로의 거부 추가 (#14 (ii'),
  §14 R15·R16), `dataset centerline-extract` 의 `SFM_INTERNAL` 거부 (#15, R9), reference 자리
  (`eval geometry --tls-ply`·`eval register --reference-ply`) 의 거부 추가 (O-18, R20). 측정용 viewer 의 share·Origin 수정
  (#25, R10) 은 Phase 9 밖의 별도 PR (`claude/viewer-guard`, GitHub PR #33, merge `80c8013`) 이 했다.
* 근거 없는 새 숫자 (threshold·허용치·하한·프로파일 값, 지시서 §1·§3.3 #4). 숫자가 필요한 곳에는 그 숫자가 어디서
  올지 (upstream 줄, 테스트가 정하는 근거) 를 적고, 해당 단계에서 정한다.
* Phase 8 후속 지시서 (축 변환·chunk set export·변화 layer·원격 접속) 와 동시에 진행하는 것. 두 작업이 같은
  파일 (`viz/scene.py`·`viz/export.py`·`viz/wording.py`) 을 건드린다 (지시서 §2).
* docker 이미지 수정. #2 는 (d) WSL2 안 native 로 정해졌으므로 (2026-12-16) `Dockerfile.gpu` 의 OpenImageIO·pip·ffmpeg
  문제 (§2.4 W13–W15) 는 Phase 9 범위 밖이다. OpenImageIO 문제 (W14) 는 GitHub issue #32 로 남겼다. `Dockerfile.gpu` 의
  `COLMAP_REF=4.0.0` 도 Phase 9 에서 바꾸지 않는다 (#10).
* **데이터 commit** (지시서 §1 "데이터를 커밋하지 않는다"). 영상·프레임·PLY·splat·spz·학습 결과·screenshot 원본은
  어느 PR 에도 들어가지 않는다. 테스트용 합성 영상은 테스트가 실행 중에 임시 디렉터리에 만든다. screenshot 은 PR 에
  첨부하거나 sha256 으로만 인용하고 저장소에 넣지 않는다. PR 마다 이것을 확인한다 (§9 (g), §10).

## 2. C0 reality audit (증거 표)

네 영역을 독립적으로 감사했다: (A) SfM 작업 디렉터리와 upstream trainer, (B) metric 경계와 기존 CLI, (C) Windows
설치 경로·CI 의 실제 COLMAP·Ricoh THETA, (D) 런처의 GUI 도구와 프로세스 제어. 지시서 §4 V0 의 감사 질문 여섯 개는
§2.1 (질문 1), §2.2 (질문 2), §2.4 (질문 3), §2.6 (질문 4), §2.7 (질문 5), §2.8 (질문 6) 에서 답한다.

이 세션에는 COLMAP CLI 가 없다. 그래서 COLMAP 4.0.0 은 두 가지로 돌렸다. (1) 공식 pycolmap 4.0.0 wheel. 그
`global_mapping` 은 CLI `global_mapper` 와 같은 `RunGlobalMapperImpl` 을 부르므로
(`colmap:src/pycolmap/pipeline/sfm.cc:105-126`, `colmap:src/colmap/exe/sfm.cc:363-384`), 모델 파일은 COLMAP 4.0.0
자신의 writer 가 쓴 것이다. (2) scratch 에서 빌드한 4.0.0 CLI (CPU). argv 대조에만 썼다 (§2.5). 둘 다 CI 증거가
아니다. CLI 로 처음부터 끝까지 돌리는 실행은 V1 의 `visual-real` job 이 한다 (§9).

### 2.1 Phase 3 SfM 작업 디렉터리를 upstream trainer 가 그대로 읽는가 (질문 1)

probe 입력: 절차 텍스처 상자 방 (12 × 4 × 3 scene unit) 을 렌더했다. equirect 12 장 (2048×1024) 을 렌더해 저장소의
`build_frameset` 으로 video360 frame set 을 만들었다 (ring 8 yaw × FOV 90° × 1200 px = CLI 기본, nadir mask −40°;
96 crop). pinhole 36 장 (960×540, f=700) 은 실제 ffmpeg 6.1.1 로 mp4 로 인코딩한 뒤 `build_frameset(kind="video",
fps=6)` 으로 다시 추출했다 (34 프레임 선택). 그다음 저장소의 `run_sfm` 을 executor 주입으로 돌렸다. executor 는
`COLMAPGlobal` 과 같은 순서 (feature_extractor → rig_configurator → sequential_matcher → global_mapper →
model_converter) 를 pycolmap 4.0.0 으로 실행했다. executor 를 주었으므로 저장소 규칙대로
`real_sfm_execution: false` 가 기록됐다 (`ingest/video/sfm/run.py:150-156`). 이 기록은 정직하다. trainer 쪽은
`gsplat:examples/datasets/colmap.py` 의 바이트 동일 사본을 고정 fork + numpy 1.26.4 venv 에서 실행했다.

| Q | 코드·문서 | 발견 | 결정 |
|---|---|---|---|
| A1 SfM 디렉터리를 그대로 `--data_dir` 로 | `ingest/video/sfm/run.py:140,145,218`; `ingest/video/sfm/models.py:71-95`; `ingest/video/build.py:6-10`; `gsplat:examples/datasets/colmap.py:71-76,183-187`; `dataset/from_sfm.py:171-174,181-197` | SfM 디렉터리에는 `sfm.json`·`database.db`·`rig_config.json`·`sparse/` 만 있고 이미지가 없다. 이미지는 frame set 의 `images/` 에 있다. `SfmRecord` 는 frame set 을 id 와 digest 로만 부르고 경로를 갖지 않는다. v1.5.3 `Parser` 는 `sparse/0` 은 찾지만 `ValueError("Image folder …/images does not exist.")` 로 멈춘다 [ran]. `dataset from-sfm` 은 이미 frame set 과 SfM 을 따로 받는다 | 그대로는 못 읽는다. 시각용 문이 자기 소유의 `trainer_input/` 을 만든다 (AD-5, §5.3). Phase 3 출력 형식은 바꾸지 않는다. 그래서 S3 조건은 성립하지 않는다 (§13.3). 학습 문은 frame set 과 SfM 을 둘 다 받는다 (#19) |
| A2 COLMAP 4.0 모델을 v1.5.3 parser 가 읽는가 | `colmap:src/colmap/scene/reconstruction.cc:965-978,1031-1037`; `colmap:src/colmap/scene/reconstruction_io_binary.cc:339-353,407-439,448-473`; `colmap:src/colmap/scene/image.h:267-270`; `colmap:src/colmap/scene/frame.h:195-202`; `pycolmap-fork:pycolmap/scene_manager.py:86-109,127-179,217-255` | 4.0 은 `rigs.bin`·`cameras.bin`·`frames.bin`·`images.bin`·`points3D.bin` 을 쓴다. `cameras/images/points3D.bin` 의 바이트 배치는 3.x 와 같다. `images.bin` 에는 등록된 이미지만 들어가고, pose 는 `sensor_from_rig · rig_from_world` 로 합성된 값이다. fork 는 `.bin` 을 `.txt` 보다 먼저 열고 `rigs.bin`·`frames.bin` 은 열지 않는다. 96 crop·8 camera 모델을 `Parser` 가 읽었고, pose 가 COLMAP 자신의 `cam_from_world()` 와 max\|dR\| 3.3e-16, max\|dt\| 1.8e-15 로 같다 [ran, Linux] | Linux 에서는 읽는다. rig 정보는 버려지지만 이미지별 pose 는 같다 |
| A3 camera model | `ingest/video/sfm/base.py:47-49`; `ingest/video/sfm/colmap_incremental.py:11-21`; `cli/ingest.py:628-634`; `ingest/video/rig.py:97-98`; `colmap:src/colmap/scene/rig.cc:363-367`; `gsplat:examples/datasets/colmap.py:111-135,143-144`; `pycolmap-fork:pycolmap/camera.py:40-65,89-131` | 제품 경로의 camera model 은 항상 `PINHOLE` 이다. `SfMOptions.camera_model` 의 기본값이고 CLI 에는 옵션이 없다. 360 은 rig_config 의 `camera_model_name: PINHOLE` 이 DB camera 를 덮는다. Parser 는 id 0–5 (`SIMPLE_PINHOLE`·`PINHOLE`·`SIMPLE_RADIAL`·`RADIAL`·`OPENCV`·`OPENCV_FISHEYE`) 만 받고, fork 는 그 밖에서 `Exception('Camera type not supported')` 를 낸다 [ran] | 읽기는 호환이다. id 0–5 밖은 시각용 문이 먼저 거부한다 (§7). 휴대폰 렌즈 왜곡은 PINHOLE 로 모델링되지 않는다. 이것은 화면 품질 문제이지 읽기 문제가 아니다 [inferred] |
| A4 360 rig crop 의 묶음 | `ingest/video/build.py:282-287`; `ingest/video/rig.py:61-107`; `ingest/video/sfm/run.py:142-145`; `colmap:src/colmap/scene/rig.cc:346-352,401-415`; `colmap:doc/rigs.rst:20-34`; `docs/ARCHITECTURE.md:459`; `docs/PHASE3_CONTRACT.md:371` | crop 은 `images/<view>/<stem>_<view>.png` 로 쓰인다. view 가 파일 이름에도 들어가는데, depth map stem 이 겹치지 않게 하려는 기록된 결정이다 (ARCHITECTURE §14, Phase 3 구현). COLMAP 4.0 은 `image_prefix` 를 뗀 나머지 이름이 같은 이미지를 한 frame 으로 묶는다. 공식 문서도 "identical filenames across all folders" 를 요구한다. probe DB 는 frame 96 개였고 모두 크기 1 이었다. 즉 rig 제약이 한 번도 걸리지 않는다. 이름을 `<view>/<stem>.png` 로 바꾼 scratch 사본은 8 × 12 로 묶였다 [ran] | trainer 가 읽는 것과는 무관하다. 그러나 Phase 3 §4.2 의 "COLMAP rig (같은 parent frame 의 crop 들이 한 rig)" (`docs/PHASE3_CONTRACT.md:371`) 가 실제 COLMAP 에서 성립하지 않는다. 이것은 S1 이다 (§13.3 O-6). 고치려면 Phase 3 crop 이름을 바꿔야 하고, 그것은 기록된 결정을 되돌리는 일이다 → #13 |
| A5 rig crop 의 내부표정 | `ingest/common/equirect.py:32-34`; `ingest/video/build.py:297-302`; `colmap:src/colmap/scene/rig.cc:312-320,363-367`; `colmap:src/colmap/controllers/global_pipeline.cc:42-64,89-118`; `colmap:src/colmap/sfm/global_mapper.cc:386-420,432`; `colmap:src/colmap/estimators/bundle_adjustment.h:170`; `cli/ingest.py:606`; `ingest/video/sfm/run.py:139-148`; `docs/PHASE3_CONTRACT.md:372`; `gsplat:examples/datasets/colmap.py:104-108` | crop K 는 합성값이다. 1200 px·90° 이면 f = c = 600 이다. rig_configurator 는 DB camera 의 model·params 만 바꾸고 prior focal 은 세우지 않는다 (DB `prior False`) [ran]. 4.0.0 global mapper 의 재삼각화 단계는 기본 생성된 `BundleAdjustmentOptions` (`refine_focal_length = true`) 로 전역 정제를 한다. 그래서 `--GlobalMapper.ba_refine_*` 가 그 단계에는 적용되지 않는다 [read]. probe 결과는 §2.1.1 이다. 확인된 유일한 K 고정 방법은 재삼각화를 끄는 것이었다 [ran]. Phase 3 §4.2 는 360 에 `SfM (fix_intrinsics: true)` 라고 적는다. 그러나 CLI 기본값은 false 이고, `run_sfm` 도 그것을 강제하지 않는다 [read] | trainer 는 `cameras.bin` 값을 그대로 쓰므로, 드리프트된 K 로 학습한다. 이것은 S1 이다 (§13.3 O-5). 시각용 SfM 설정은 #9, COLMAP 고정 버전은 #10 에서 정한다 |
| A6 mask (`--nadir-el-deg`) | `cli/ingest.py:486-488`; `ingest/video/build.py:320-366`; `ingest/video/masks.py:14-19,40-51`; `ingest/video/sfm/colmap_incremental.py:27-28`; `gsplat:examples/datasets/colmap.py:136,342,381,408-409`; `gsplat:examples/simple_trainer.py:541-542,622` | mask 는 `masks/<image>.png` 로 쓰이고, COLMAP feature extraction (`--ImageReader.mask_path`) 에만 들어간다. Parser 의 `mask_dict` 는 비 fisheye camera 에서 모두 `None` 이다. trainer 는 mask 가 있을 때만 렌더를 가린다. probe 에서 `mask_dict` 값은 `['None']` 이었다 [ran]. 그래서 촬영자·삼각대 픽셀도 학습된다. 기본 ring (pitch 0, FOV 90) 은 수평 아래 약 45° 까지만 본다. 그래서 `--nadir-el-deg` 가 −60 이나 −45 이면 가리는 픽셀이 0 이고, −40 에서 3.42% 다 [ran] | mask 는 SfM 에만 쓰인다 (AD-6). record 에 `masks_used_by_trainer: false` 를 적는다. nadir 기본값은 #8 에서 정한다 |
| A7 이미지 경로·하위 폴더 | `gsplat:examples/datasets/colmap.py:22-28,153-160,183-199`; `ingest/video/sfm/run.py:140`; `colmap:src/colmap/scene/reconstruction_io_binary.cc:429-430` | `images.bin` 의 이름은 frame set `images/` 기준 상대 경로다 (`p0y00/pano_000_p0y00.png`, `v_000001.png`). Parser 는 `data_dir/images` 를 `os.walk` 로 재귀 열거해 이름 그대로 붙이므로 하위 폴더도 된다. `images/` 와 `sparse/0` 만 있는 최소 디렉터리로 성공했다 [ran]. `_get_rel_paths` 는 이미지가 아닌 파일도 센다 [read] | `trainer_input/` 은 `images/` 와 `sparse/0` 만으로 충분하다 |
| A8 `data_factor` 와 `images_<f>/` | `gsplat:examples/datasets/colmap.py:31-53,107,135,179-199,262-273`; `train/staging.py:13-16,101-155,305-320`; `docs/PHASE4_CONTRACT.md:166-170`; `train/backends/gsplat.py:11-13` | factor 가 1 보다 크면 `images_<f>/` 가 미리 있어야 한다. 없으면 `ValueError` 다 [ran]. Parser 가 스스로 축소하는 것은 첫 파일이 `.jpg` 일 때뿐이다. `images/` 와 `images_<f>/` 는 정렬된 상대 경로 목록을 zip 해서 짝짓는다. 그래서 `images_2/p0y03/desktop.ini` 하나만 있어도 96 장 중 60 장이 다른 파일과 짝지어진 채 Parser 가 조용히 성공한다. `Thumbs.db` 가 `images/` 에 있으면 `KeyError` 가 난다 [ran]. staging 규칙 (PIL bicubic, `round(w/f)`) 으로 만든 `images_2` 는 K `[300.07, 245.77, 300, 300]`, imsize 600 으로 정상이었다 [ran]. `train/backends/gsplat.py:11-13` docstring 의 `images_<f>_png` 설명은 upstream 과 다르다 [read] | `images_<f>/` 는 record 의 이미지 목록에서 새로 쓰고, 두 폴더의 상대 경로 집합이 정확히 같은지 확인한다 (§5.3). docstring 은 범위 밖 발견이다 |
| A9 `normalize_world_space` 와 출력 frame | `gsplat:examples/simple_trainer.py:67,259,335-347`; `gsplat:examples/datasets/colmap.py:217-246`; `gsplat:gsplat/strategy/default.py:37-41,81`; `gsplat:gsplat/strategy/mcmc.py:25-26,49-50`; `train/backends/gsplat.py:17-21,75-82,357-358,428` | upstream 기본값은 `True` 이고 변환은 메모리에만 있다 (probe: 축척 약 0.30 의 non-identity) [ran]. 저장소 adapter 는 항상 `--no-normalize_world_space` 를 넣는다. 정규화하지 않아도 `default` 전략은 scene_scale 로 정규화한 임계값과 `means_lr * scene_scale` 을 쓰므로 임의 축척에 불변이다. `mcmc` 의 `noise_lr=5e5` 는 scene_scale 로 정규화되지 않는다 [read] | `--no-normalize_world_space` 와 preset `default` 를 쓴다 (AD-4). 그러면 PLY 가 SfM 의 `SFM_INTERNAL` 좌표 그대로여서 sparse 점·frustum 과 같은 장면에 그릴 수 있다 |
| A13 일반 영상의 기본 SfM | `cli/ingest.py:599-634`; `ingest/video/sfm/base.py:47-49`; `ingest/video/sfm/colmap_incremental.py:11-26`; `colmap:src/colmap/controllers/image_reader.cc:262-270`; `colmap:src/colmap/controllers/global_pipeline.cc:42-64,89-118`; `colmap:src/colmap/sfm/global_mapper.cc:17-26`; `colmap:src/colmap/exe/sfm.cc:377-380`; `ingest/video/sfm/run.py:158-183`; `ingest/video/sfm/models.py:89`; `gsplat:examples/utils.py:141-145`; `gsplat:examples/simple_trainer.py:234-244` | ffmpeg 가 추출한 PNG 에는 EXIF 가 없어서 prior focal 이 없다. 저장소 기본값 (PINHOLE, prior 없음, global mapper) 으로 34 프레임을 돌리면 34/34 장이 등록되지만 3D 점은 0 개이고 `(fx,fy)=(792, 233002)` 이다. global pipeline 은 BA 실패를 보지 않고 재구성을 내보낸다. CLI 는 재구성 수가 0 일 때만 실패한다. minegs 는 이것을 `registered_images: 34, points: 0` 인 정상 `SfmRecord` 로 썼다 [ran]. 같은 프레임에 정답 K prior 를 주면 11 328 점이지만 fy 는 3261 이다. `SIMPLE_PINHOLE` (prior 없음) 이면 9 221 점, f = 699.6 (정답 700) 이다 [ran]. 점이 0 개면 trainer 의 knn 초기화가 실패할 것이다 [inferred] | 시각용 문은 점이 0 개인 재구성을 거부한다 (§7). 등록 수만 보는 단언은 이것을 통과시킨다. 그래서 G1 은 점 수와 Sim(3) 잔차도 본다 (§9). `SIMPLE_PINHOLE` 은 `SfMOptions.camera_model` 로 Phase 3 코드 변경 없이 줄 수 있다 → #9. 지금 판단으로는 S6 위험이다 (§13.3 O-16) |

#### 2.1.1 360 SfM 변형 (probe, scene unit — 측정값이 아니다)

입력은 같은 96 crop, 같은 rig_config, sequential matcher, COLMAP 4.0.0 global mapper (pycolmap) 이다. "spread" 는 같은
pano 에서 나온 8 crop 의 중심이 공통 중심에서 떨어진 최대 거리다 (pano 간격 0.727). "잔차" 는 pano 중심을 렌더
위치에 Sim(3) 로 맞춘 뒤의 값이다. 아래 숫자는 관찰이지 계약 값이 아니다 [ran].

| 변형 | crop 이름 | 옵션 | frame 크기 | (fx, fy) | spread | 잔차 rms / max |
|---|---|---|---|---|---|---|
| 기본 | minegs | 저장소 기본 (`fix_intrinsics=false`) | 1 × 96 | (600, 491), 한 camera (646, 529) | 0.156 | 0.0150 / 0.0247 |
| fix | minegs | `--fix-intrinsics` 와 같은 `ba_refine_* = 0` | 1 × 96 | (600, 607), 한 camera (711, 720) | 0.374 | 0.0047 / 0.0081 |
| A | minegs | fix + `GlobalMapper.skip_retriangulation 1` | 1 × 96 | (600, 600), 렌더 값과 같음 | 0.0034 | 0.0005 / 0.0008 |
| B | minegs | fix + prior focal (`camera_params 600,600,600,600`) | 1 × 96 | (599, 502), 한 camera (634, 530) | 0.114 | 0.0132 / 0.0219 |
| C | `<view>/<stem>.png` 사본 | 기본 | 8 × 12 | (600, 365) | 0.0010 | 0.0431 / 0.0713 |
| D | `<view>/<stem>.png` 사본 | fix + prior | 8 × 12 | (600, 622) | 0.0053 | 0.0024 / 0.0039 |

재사용할 수 있는 기존 손잡이는 Phase 3 코드를 바꾸지 않는다. `SfMOptions.fix_intrinsics`
(`ingest/video/sfm/colmap_global.py:28-36`) 와 `SfMOptions.extra` → `--GlobalMapper.skip_retriangulation 1`
(`ingest/video/sfm/colmap_global.py:37-38`; `colmap:src/colmap/controllers/option_manager.cc:691`) 이다. 둘 다 `ingest video
sfm` CLI 에는 노출되어 있지 않다 (`cli/ingest.py:599-634`). Python 으로 `run_sfm` 을 부르면 쓸 수 있고, 값은
`SfmRecord.options` 에 기록된다 (`ingest/video/sfm/run.py:187-197`) [read]. 4.0.4 의 global mapper 는 BA 옵션을 끝까지
전달한다 (§2.5 C5). 4.0.4 에서도 `skip_retriangulation` 이 필요한지는 시험하지 않았다.

### 2.2 기존 trainer adapter 는 manifest 없이 도는가 (질문 2)

| Q | 코드 | 발견 | 결정 |
|---|---|---|---|
| A11 manifest 결속 | `train/runner/base.py:26,33-44,139-159,197-217,325-327,342,415,423-424,764,772-773,791-807`; `core/manifest.py:40-44,345-355`; `train/runner/local.py:165-166,173-178,188-197`; `train/staging.py:196,205,272-289,333-334`; `train/backends/gsplat.py:315-513,515-528,545-612`; `cli/train.py:28-83,86-184` | `GsplatBackend.build_command` (`gsplat.py:315-513`) 와 `collect_evidence` (`gsplat.py:545-612`) 는 manifest 를 읽지 않는다. 그 둘레는 모두 manifest 나 metric frame 에 묶여 있다. `Runner.prepare` 의 첫 줄이 `Manifest.load_dataset` 이고, `manifest.json` 이 없으면 `ContractError("<dir>: no manifest.json")` 다. `CoordinateFrames` 는 `training: Literal["LOCAL_METRIC"]`·`unit: Literal["m"]` 이므로 시각용 manifest 는 거짓 없이 쓸 수 없다. `stage_dataset` 은 `train_images()` 와 `LOCAL_METRIC` init 을 요구한다. `verify_postconditions` 는 `extents = {"output_span_m": …, "unit": "m"}` 를 기록하므로 시각용 숫자에 미터가 붙는다. `normalize_outputs` 는 PLY 를 `LOCAL_METRIC` 으로 다시 라벨한다. `RunRecord.frame_of_outputs` 의 기본값은 `"LOCAL_METRIC"` 이다. `train command` 는 manifest 를 읽지 않는 dry run 이고, `train run` 은 `prepare` 를 지난다 [read; `train run <visual 트리>` → exit 2 "no manifest.json", `train command <visual 트리>` → exit 0 ran] | **시각용 학습 문이 따로 필요하다** (AD-1, AD-4). 재사용은 manifest 와 무관한 부품만 한다: `build_command`, `collect_evidence`, `read_trainer_config`, `stage_downscaled`, `_link_or_copy`. `Runner`·`stage_dataset`·`verify_postconditions`·`normalize_outputs`·`RunRecord` 는 쓰지 않는다. 측정 경로의 거부를 약하게 할 필요가 없으므로 S2 는 해당하지 않는다 |

### 2.3 metric 소비자 입구 전수 (§5.1·§8 의 근거)

probe 의 시각용 트리는 손으로 만들었다: `visual.json` (frame `SFM_INTERNAL`, `metric: false`), `frameset/`, `sfm/`,
`model_sfm_internal.ply` (`comment minegs frame=SFM_INTERNAL`), `model_no_comment.ply` (comment 없음; upstream gsplat
의 `export_splats` 와 같은 header). `manifest.json` 은 없다. 아래 exit 는 E14a 말고 모두 실행해서 봤다 [ran]. E2d 는
freeze 리뷰의 probe 이고 입력이 다르다 (그 행에 적었다). "rmf" 는
`require_metric_frame` 의 문구다 (`core/frames.py:50-55`).

| # | 입구 | 시각용 입력 | 처음 맞는 거부 (file:line) | 문구 조각 | exit | rmf |
|---|---|---|---|---|---|---|
| E1 | `dataset from-sfm` | REGISTRATION 자리에 SfM 디렉터리나 시각용 트리 | `eval/register/models.py:286-289` (`dataset/from_sfm.py:185`) | `not a registration artifact (no registration.json)` | 2 | 아니오 (기존 문구) |
| E1a | 〃 | FRAMESET 자리에 시각용 트리 | `ingest/video/models.py:211-215` (`dataset/from_sfm.py:181`) | `not a frame set artifact (no frameset.json)` | 2 | 아니오 |
| E1b | 〃 | positional 3 개 | typer 사용 오류 | `Usage:` | 2 | — |
| E2 | `eval geometry` | PRED = 시각용 디렉터리 | `eval/geometry/evaluate.py:38-43,138-141` | `requires a surface artifact` / `not a surface artifact … and not a PLY file` | 2 | 아니오 |
| E2a | 〃 | PRED = `SFM_INTERNAL` 라벨 PLY, `--diagnostic` | `eval/geometry/evaluate.py:80-82` | `cannot evaluate a cloud in frame SFM_INTERNAL; adapters must export LOCAL_METRIC (§3)` | 2 | 아니오 (다른 문구) |
| E2b | 〃 | PRED = **comment 없는 PLY**, `--diagnostic` | 거부 없음: `eval/geometry/evaluate.py:76-79` 가 `UNKNOWN` 을 `LOCAL_METRIC` 으로 가정 | `PLY has no frame comment; assuming LOCAL_METRIC` | **0** | **누수** |
| E2c | 〃 | DATASET 자리에 시각용 트리 | `core/manifest.py:345-349` | `no manifest.json` | 2 | 아니오 |
| E2d | 〃 | **reference** (`--tls-ply`) = 시각용 PLY (`SFM_INTERNAL` 라벨, `opacity`·`scale_0` 있음), `--diagnostic --no-holdout-only` (PRED 는 합성 dataset 의 `init_points.ply`) | 거부 없음: `eval/geometry/evaluate.py:197-213` 은 reference frame 이 `TLS_GLOBAL` 이 아니면 `--diagnostic` 이 없을 때만 거부하고, 있으면 note 를 남기고 계속한다 (`UNKNOWN` 도 같다). 기존 테스트가 이 동작을 단언한다 (`tests/test_depth_render.py:576-583`) | `[geometry_diagnostic] acc median=1000.0mm … chamfer=1000.0mm`, `geometry.json` 에 `mean_m`·`rmse_m`·`chamfer_m` (리뷰 probe) | **0** | **누수 (reference 쪽)** |
| E3 | `eval sections` | 시각용 디렉터리 | `eval/geometry/evaluate.py:140-141` | `not a surface artifact … and not a PLY file` | 2 | 아니오 |
| E3a | 〃 | `SFM_INTERNAL` 라벨 PLY | `eval/geometry/evaluate.py:80-82` | `cannot evaluate a cloud in frame SFM_INTERNAL` | 2 | 아니오 |
| E3b | 〃 | **comment 없는 PLY** (`cli/eval_cmd.py:338` 은 raw PLY 를 항상 diagnostic 으로 받는다) | 거부 없음 | `mean A = 19.535 m²` (`cli/eval_cmd.py:358`), `SectionRecord` 기록 | **0** | **누수** |
| E4 | `eval volume` | `visual.json` 을 SECTIONS 로 | `eval/sections/models.py:196-202` | `not a section artifact (no 'section_id')` | 2 | 아니오 |
| E4a | 〃 | E3b 의 record + metric dataset, `--diagnostic` | 거부 없음 (claim 만 강등, `cli/eval_cmd.py:481-485`) | `V = 1172.09 m³` (`cli/eval_cmd.py:546`) | **0** | **누수** |
| E5 | `eval change` | `visual.json` | `eval/sections/models.py:196-202` | `not a section artifact` | 2 | 아니오 |
| E5a | 〃 | E3b 의 record 두 개 | 거부 없음 (`eval/sections/sections.py:32` 의 frame 은 자유 문자열) | `ΔV = +0.00 m³` | **0** | **누수** |
| E6 | `eval change-pair` | spec 의 `dataset_dir` = 시각용 트리 | `eval/change/pair_load.py:428-433` → `eval/change/pair.py:303-305` | `refused at check build_config_verified (U): … no manifest.json` | 2 | 아니오 |
| E7 | `e2e run` | CONFIG 자리에 시각용 디렉터리 / `visual.json` | `e2e/runner.py:496-498` / `core/config.py:124-129` | `workflow config … not found` / `validation errors for E2EConfig` | 2 | 아니오 |
| E7a | `e2e status`·`e2e report` | `-w` 시각용 트리 | `cli/e2e_cmd.py:103-105`; `e2e/report.py:670-673` | `no workflow there` | 2 | 아니오 |
| E8 | `dataset golden-gate` | 시각용 트리 | `cli/dataset.py:447` → `core/manifest.py:349` | `no manifest.json` | 2 | 아니오 |
| E9 | 측정용 `viz view` | DATASET 자리에 시각용 트리 | `viz/scene.py:403` | `no manifest.json` | 2 | 아니오 |
| E9a | 〃 | `--run` 시각용 트리 | `viz/scene.py:317-318` | `no run.json; not a run directory` | 2 | 아니오 |
| E9b | 〃 | `--tls` `SFM_INTERNAL` PLY | `viz/scene.py:633` → `:267-273` → `core/frames.py:50-55` | rmf 문구 그대로 | 2 | **예** (유일) |
| E9c | 〃 | `--tls` comment 없는 PLY | `core/frames.py:56-57` | `is in UNKNOWN, not a metric frame` | 2 | 부분 |
| E10 | 측정용 `viz export` | RUN 자리에 시각용 트리 | `viz/export.py:346-348` → `viz/scene.py:317-318` | `no run.json; not a run directory` | 2 | 아니오 |
| E10a | `viz verify-export` | `visual/<id>/` | `viz/export.py:471` | `no export.json; not an export directory` | 2 | 아니오 |
| E11 | `dataset centerline-extract` | `SFM_INTERNAL` PLY 또는 comment 없는 PLY | 거부 없음: `UNKNOWN` 은 `TLS_GLOBAL` 로 바꿔 부르고 (`cli/dataset.py:230`), `SFM_INTERNAL` 은 그대로 통과한다. CSV 에는 frame 이 없다 | `centerline length=17.7 m` | **0** | **누수 (지시서 목록 밖)** |
| E12 | `train run` | 시각용 트리 | `train/runner/base.py:327` | `no manifest.json` | 2 | 아니오 |
| E12a | `train command` | 시각용 트리 | 거부 없음 (dry run, `cli/train.py:29-83`) | 명령만 출력 | 0 | metric 소비자 아님 |
| E13 | manifest 를 읽는 그 밖의 명령: `eval protocol`·`eval render`·`eval compare-paths`·`dataset validate`·`info`·`chunk-plan`·`depth-supervision`·`sync push` | 시각용 트리 | `core/manifest.py:349`; `train/remote/bundle.py:119` | `no manifest.json` / `is not a dataset` | 2 | 아니오 |
| E13a | run.json 을 읽는 명령: `eval render-depth`·`eval surface-depth --run-dir`·`eval chunk-set --run`·`eval compare-execution` | 시각용 트리 | `eval/surface/depth.py:219`; `train/runner/base.py:1074-1078` | `no run.json` | 2 | 아니오 |
| E13b | `dataset migrate` | `visual.json` | pydantic 오류 (`cli/dataset.py:130`). 성공했다면 기본 동작이 제자리 덮어쓰기다 (`:131`) | `validation errors for Manifest` | 2 | 아니오 |
| E14 | `eval register` (측정 문) | 시각용 경로의 `sfm/` | 정상 `SfmRecord` 이므로 받아들여진다. 설계상 유일한 측정 문이다 (지시서 §3.2). 대응점 CSV 가 없으면 `FileNotFoundError` traceback | — | 1 (범위 밖 버그) | — |
| E14a | 〃 | **reference** (`--reference-ply`) = 시각용 PLY | 거부 없음: `--reference-ply` 는 frame 을 보지 않고 읽는다 (`eval/register/run.py:166-170`; `--icp-target` 은 `TLS_GLOBAL` 을 요구한다, `:128-134`). 잔차 (`rmse_m` 등) 는 그 cloud 에 대해 계산되어 quality gate 에 쓰이고, `dataset from-sfm` 이 manifest 의 `registration.rmse_m` 등으로 옮긴다 (`dataset/from_sfm.py:431-437`) | — | 실행하지 않음 [read] | **누수 (reference 쪽)** |

이 표가 말하는 것.
1. 지시서 §1 은 eval·e2e·section·volume·change-pair·golden-gate 가 "지금처럼 require_metric_frame 문구로" 거부한다고
   적는다. HEAD 에서 그것이 참인 곳은 viewer 의 `--tls` (E9b) 하나뿐이다. `require_metric_frame` 의 호출자도
   `viz/scene.py:270` 하나다 (`grep -rn require_metric_frame minegs`) [read]. 다른 입구는 모두 exit 2 이지만 처음
   맞는 것은 구조 거부다 (`no manifest.json`·`no run.json`·`not a … artifact`). 이것은 S1 이다 (§13.3 O-3, #12).
2. **comment 없는 PLY 는 측정 경로에 들어간다** (E2b·E3b·E4a·E5a). upstream gsplat PLY 는 comment 가 없다
   (`gsplat:gsplat/exporter.py:388-403`). Phase 8 `.ply` export 도 일부러 comment 를 뺀다
   (`viz/formats/ply3dgs.py:19-23`). Phase 8 export 를 `eval sections` 에 넣어 exit 0 을 봤다 [ran]. 그러므로
   `viz/formats/ply3dgs.py:7-8` 의 "a distribution file cannot re-enter evaluation as `LOCAL_METRIC`" 은 사실이 아니다.
   측정용 export 는 실제로 `LOCAL_METRIC` 좌표라서 오늘은 축척 누수가 아니다. 그러나 시각용 모델이나 시각용 `.ply`
   export 가 comment 없이 쓰이면 임의 축척 숫자가 m²·m³ 로 보고된다. 이것은 S1 이다 (§13.3 O-4, #14).
3. `dataset centerline-extract` (E11) 는 지시서 §5.1 목록에 없는 입구다. 오늘 `SFM_INTERNAL` 도 받아서 "length=… m" 을
   출력한다. 이것도 S1 이다 (§13.3 O-7, #15).
4. typer 사용 오류도 exit 2 다 (E1b; `docs/PHASE8_CONTRACT.md:656`). 그래서 §8 의 거부 테스트는 exit code 와 **문구
   조각**을 함께 단언한다. 그래야 "거부를 끄면 실패한다" (지시서 §5.5) 가 성립한다.
5. 측정 문 (E14) 은 설계상 열려 있다. 시각용 경로의 `sfm/` 은 정상 `SfmRecord` 이므로 `eval register` →
   `dataset from-sfm` 으로 측정용이 될 수 있다. 시각용 **모델**은 이 문을 쓰지 않는다 (AD-3).
6. 구조 거부는 이름이 없다는 사실에 기댄다: `manifest.json`·`run.json`·`registration.json`·`surface.json`·
   `section_id`·`export.json`. 시각용 트리는 이 이름들을 쓰지 않는다 (AD-1, §8 V-T8).
7. **reference 자리는 frame 을 강제하지 않는다** (E2d·E14a, freeze 리뷰에서 찾음). `eval geometry --diagnostic` 은
   `--tls-ply` 가 `TLS_GLOBAL` 이 아니어도 note 만 남기고 숫자 (mm·`_m` 키) 를 쓴다 [ran]. `eval register --reference-ply`
   는 frame 을 보지 않는다 [read]. 그래서 시각용 모델은 라벨이 있든 없든 reference 자리로는 측정 숫자에 들어간다.
   #14 (ii') 는 PRED 쪽 (`to_tls`) 만 바꾸므로 이것을 막지 않는다. 이것은 S1 이다 (§13.3 O-18). 첫 freeze 편집의 PO
   결정 (2026-12-16) 은 이 사실을 다루지 않았고, merge 전에 PO 가 O-18 을 추천대로 정했다 (같은 날): reference 가
   `SFM_INTERNAL` 이거나, `UNKNOWN` 이면서 3DGS property 를 가지면 `eval geometry` 는 `--diagnostic` 에서도, `eval register`
   (`--diagnostic` option 이 없다) 는 언제나 거부한다 (§5.1 2b, §14 R20, V1 의 V-T62·V-T63). 그 밖의 `read_ply`
   호출자 가운데 reference·입력 PLY 를 받는 곳 (`dataset/golden_gate_sfm.py:173-179`, `train/supervision/build.py:399-408`,
   `eval/change/pair_measure.py:504-506`, `e2e/stages.py:860-868`) 은 frame 을 확인한다 [read]. 추정 도구
   `ingest e57 pano-calibrate`·`viz overlay` (`cli/ingest.py:420`, `cli/viz.py:112`) 는 측정 숫자를 내지 않는다.

### 2.4 Windows 데스크톱의 설치 경로 (질문 3)

대상은 PO 의 데스크톱 (RTX 3080 10 GB, sm_86, `.venv` Python 3.12) 이다. Windows 실행은 이 세션에서 하지 않았다.

| Q | 코드·문서 | 발견 | 검증 |
|---|---|---|---|
| W1 gsplat 1.5.3 Windows wheel | `gsplat:.github/workflows/building.yml:31-34,46-47,54-55,62-63,70-71,78-81`; `gsplat:docs/INSTALL_WIN.md:3-14`; https://github.com/nerfstudio-project/gsplat/releases/tag/v1.5.3 | wheel matrix 의 Python 은 3.10 하나뿐이다. Windows 는 cu118·cu121 을 빼고, torch 2.0–2.3 은 cu124 를 뺀다. 그래서 Windows 바이너리 wheel 은 `gsplat-1.5.3+pt24cu124-cp310-cp310-win_amd64.whl` 하나다 (release URL 302). 같은 이름의 cp311·cp312 win_amd64 는 404 다 | [read]+[ran] |
| W1a release wheel 의 버전과 gsplat 고정 | `gsplat:.github/workflows/building.yml:33,126-134`; `gsplat:.github/workflows/publish.yml:90-116`; `gsplat:setup.py:10-11,107`; `gsplat:gsplat/version.py:1`; `gsplat:gsplat/__init__.py:32`; `train/backends/gsplat.py:67`; `gates/preflight.py:250-271`; `train/runner/base.py:583-588,592-604,1063-1065` | **release wheel 의 버전은 `1.5.3` 이 아니다.** 'Set version' 단계가 빌드 전에 `gsplat/version.py` 를 `1.5.3+pt<torch><cuda>` 로 바꾸고 (torch 2.4.0·cu124 이면 `1.5.3+pt24cu124`, W1 의 파일 이름과 같다), `setup.py` 와 `gsplat.__version__` 이 그 파일을 읽는다. PyPI 로 가는 빌드 (`publish.yml` 의 `upload_pypi`) 는 그 단계 없이 `BUILD_NO_CUDA=1 python -m build` 이므로 PyPI 의 1.5.3 은 `1.5.3` 이다 (W2). 저장소는 `PINNED_GSPLAT = "1.5.3"` 과 문자열로 정확히 비교한다: preflight 는 `importlib.metadata.version("gsplat")` 가 다르면 `missing` 이고 (`preflight.py:256,264-270`), run 은 `gsplat.__version__` 을 `runtime.gsplat` 에 적고 (`base.py:586`) `pinned_upstream` (`:602`) 과 학습 증거 검사 (`:1063-1065`, `ContractError`) 가 그 값을 비교한다. 그래서 release wheel (Windows·Linux cp310 모두) 로는 preflight 가 `missing` 이고, 그 gsplat 으로 학습한 run 은 고정 gsplat 으로 인정되지 않는다 (AD-9). 거꾸로 `gsplat==1.5.3` 지정은 local 꼬리표가 붙은 `1.5.3+pt24cu124` 도 만족한 것으로 본다 (PEP 440). 그래서 release wheel 이 이미 설치돼 있으면 `pip install gsplat==1.5.3` (preflight 의 안내 `preflight.py:269` 포함) 과 `minegs[train]` (`pyproject.toml:43`) 은 그것을 바꾸지 않는다 | 버전 규칙·비교 [read]; `SpecifierSet("==1.5.3")` 이 `1.5.3+pt24cu124` 를 포함함 [ran]; pip 의 "이미 설치됨" 판단 (`pip install --dry-run --no-deps gsplat==1.5.3` 이 `Requirement already satisfied … (1.5.3+pt24cu124)`) 은 [ran, metadata 만 있는 stand-in `gsplat-1.5.3+pt24cu124.dist-info`, pip 24.0·26.3.1]; release wheel 파일 자체의 metadata 는 [inferred] (docs.gsplat.studio 는 이 세션에서 열리지 않았다) |
| W2 PyPI gsplat 1.5.3 | https://pypi.org/project/gsplat/1.5.3/ | `gsplat-1.5.3-py3-none-any.whl` 과 sdist 뿐이다. py3-none-any 에는 CUDA 바이너리가 없고, 첫 CUDA 호출 때 JIT 컴파일한다 (`cl.exe` 가 PATH 에 있어야 함, `gsplat:docs/INSTALL_WIN.md:59-75`) | [ran]+[read] |
| W3 JIT·소스 빌드 | `gsplat:gsplat/cuda/_backend.py:162-177`; `gsplat:setup.py:15,46-48,58-59,86-87`; `gsplat:.github/workflows/building.yml:118-124` | JIT cflags 는 GCC 형식 (`-O3 -Wno-attributes`) 이다. upstream Windows CI 는 빌드 전에 torch 의 `ATen/Parallel.h` 31–38 행을 sed 로 패치한다. 패치 없이 PO 의 torch 로 빌드되는지는 확인하지 않았다 | [read]; 결과 [inferred] |
| W4 trainer 의존성 | `gsplat:examples/requirements.txt:4,8,9,11,22,23`; `gsplat:examples/simple_trainer.py:24` | `fused-ssim@328dc98`·`fused-bilagrid@90f9788` 는 git 으로만 받는 `CUDAExtension` 이다 (PyPI 에 이름 없음 [ran]). `fused_ssim` 은 `simple_trainer.py:24` 에서 **무조건 import** 된다. 그래서 gsplat 을 wheel 로 받아도 **어느 native 경로든 Visual Studio Build Tools + CUDA Toolkit 이 필요하다** | [read]+[ran] |
| W5 pip build isolation | gsplat sdist·fused-ssim·fused-bilagrid 모두 `pyproject.toml` 이 없고 `setup.py` 맨 위에서 `import torch` | stand-in probe: pip 25.3 이상 (26.3.1 포함) 은 기본 격리 빌드에서 `ModuleNotFoundError` 로 실패하고, `--no-build-isolation` 이면 성공한다. pip 24.0·25.2 는 기본으로 성공한다 | 기전 [ran]; 실제 패키지 [inferred] |
| W6 pycolmap 이름 충돌과 numpy | `pyproject.toml:24,41,60`; `gsplat:examples/requirements.txt:4,11`; `docs/PHASE4_CONTRACT.md:629-633`; `pycolmap-fork:pycolmap/scene_manager.py:22`; `core/provenance.py:151,165,178` | minegs `video` extra 는 공식 `pycolmap>=3.11` 을, trainer 는 같은 배포 이름의 fork (`version = "0.0.1"`, `SceneManager`) 를 쓴다. 한 venv 에 둘을 넣으면 나중에 설치한 쪽이 이긴다. `all` extra 도 `video` 를 담는다 (`pyproject.toml:60`). minegs 코드는 `pycolmap` 도 `cv2` 도 직접 import 하지 않는다 (provenance 의 버전 조회는 `pycolmap` 의 배포 metadata 가 없을 때만 import 를 시도하고 실패를 삼킨다, `core/provenance.py:151,165,178`). **numpy**: trainer requirements 는 `numpy<2.0.0` 이고 minegs 는 `numpy>=1.26` (상한 없음) 이다. fork 는 numpy 2.4.6 에서 import 할 때 `np.uint64(-1)` (`scene_manager.py:22`) 이 `OverflowError` 를 내고, numpy 1.26.4 에서는 import 된다. numpy 1.26.4 이 있는 venv 에서 `pip install --dry-run` 은 `[video]`·`[all]` 에 `opencv-python-headless` 5.1.0.95 (`numpy>=2` 요구) 를 골라 numpy 를 2.x 로 올렸다 (numpy 만 있을 때 2.4.6, scipy 1.14.1 (`numpy<2.3`) 도 있을 때 2.2.6). `[train,viz,export]` 에는 numpy 를 그대로 두었다 (pip 24.0, PyPI, 2026-12-16) | 충돌 [read]; numpy [ran, Linux, Python 3.11]. WSL2·Python 3.10 에서는 실행하지 않았다 |
| A10 fork 의 binary reader (native Windows) | `pycolmap-fork:pycolmap/scene_manager.py:102,105,143,231`; CPython `struct` docstring (native `'L'` = C `unsigned long`) | fork 는 `struct.unpack('L', f.read(8))` 와 `'IiLL'` (24 바이트 가정) 을 native 크기로 읽는다. native `'L'` 의 크기는 C ABI 의 `unsigned long` 이 정한다. Linux x86_64 (LP64) 에서는 `calcsize('L')=8` 이다 [ran]. Windows x64 (LLP64) 에서는 4 바이트이므로 `f.read(8)` 의 8 바이트를 `'L'` 로 풀 때 **첫 `cameras.bin` 읽기에서 반드시** `struct.error` 가 난다. 4 바이트 `'=L'` 로 같은 오류를 재현했다 [ran]. 이것은 언어 규칙이 정하는 결과다. 경로 (a)·(b) 모두 해당한다. text fallback 은 Python 3 에서 깨져 있다 (`docs/PHASE4_CONTRACT.md:160-166`). Docker Desktop·WSL2 는 Linux 라서 해당하지 않는다 | C ABI 로 정해짐 [read]+[ran]. Windows 에서는 실행하지 않았다 |
| W7 PyTorch | https://docs.pytorch.org/get-started/previous-versions/ | 2.4.1 의 CUDA 12.4 명령은 `pip install torch==2.4.1 torchvision==0.19.1 torchaudio==2.4.1 --index-url https://download.pytorch.org/whl/cu124` 다. cp312 win_amd64 wheel 이 실제로 있는지는 download.pytorch.org 가 막혀 확인하지 못했다 | [web]; cp312 [inferred] |
| W8 COLMAP Windows 바이너리 | `colmap:doc/install.rst:6-8,29-42,196-212`; `colmap:.github/workflows/build-windows.yml:22-38,49-51,144,170-196`; https://github.com/colmap/colmap/releases | COLMAP CI 는 `colmap-x64-windows-cuda.zip`·`colmap-x64-windows-nocuda.zip` 을 만든다 (CUDA 12.9.1, `all-major`, cudart 동봉). **4.0.0 release 에는 둘 다 없다** (404). 4.0.1–4.0.4·4.1.0·4.2.1 에는 둘 다 있다 (302) | [read]+[ran] |
| W9 `COLMAP.bat` 과 minegs 의 호출 | `colmap:scripts/shell/colmap.bat:32-40`; `ingest/video/sfm/base.py:85,104,115-154`; `gates/preflight.py:335-356` | `COLMAP.bat` 은 `bin` 을 PATH 앞에 넣고 `bin\colmap` 을 부를 뿐이다. minegs 는 `shutil.which("colmap")` 로 존재를 보고 shell 없이 `subprocess.run(["colmap", …])` 한다. Windows 의 `shutil.which` 는 PATHEXT 로 `COLMAP.bat` 도 찾지만, shell 없는 CreateProcess 는 확장자 없는 이름에 `.exe` 만 붙인다. 그래서 설치 폴더 루트만 PATH 에 두면 환경 점검은 통과하고 실행은 실패할 것이다. `<colmap>\bin` 이 PATH 에 있어야 한다 | 코드 [read]; Windows 동작 [inferred] |
| W10 CUDA driver | https://docs.nvidia.com/cuda/archive/12.9.0/cuda-toolkit-release-notes/index.html; https://docs.nvidia.com/cuda/archive/12.9.1/cuda-toolkit-release-notes/index.html | CUDA 12.9 GA 의 Windows 최소 driver 는 576.02 이다 (12.9.0 문서). COLMAP Windows zip 이 동봉하는 CUDA 12.9.1 (Update 1, W8) 은 576.57 이다 (12.9.1 문서) | [web]. 12.9.1 문서 URL 은 archive 경로 규칙으로 적었고 직접 열지 못했다 (O-17) |
| W11 ffmpeg | https://ffmpeg.org/download.html ("Windows EXE Files" → https://www.gyan.dev/ffmpeg/builds/, https://github.com/BtbN/FFmpeg-Builds) | ffmpeg.org 는 Windows 실행 파일을 직접 배포하지 않고 제3자 빌드 두 곳을 링크한다. minegs 는 PATH 에서 `ffmpeg` 를 찾는다 (`ingest/video/frames.py:35`) | [web]+[read] |
| W12 Docker Desktop GPU | https://docs.docker.com/desktop/features/gpu/; https://docs.nvidia.com/cuda/wsl-user-guide/index.html | GPU 는 WSL2 backend 에서만 쓸 수 있다. Windows NVIDIA driver 하나만 설치한다 (WSL 안에 Linux driver 를 설치하지 않는다) | [web] |
| W13 GPU 이미지 | `docker/Dockerfile.gpu:10,13-17,27-32,38-44,49-59,71`; `docs/GATES.md:52-62` | base `nvidia/cuda:12.4.1-devel-ubuntu22.04`, Python 3.11, torch 2.4.1 cu124, gsplat 1.5.3, COLMAP 4.0.0 을 CUDA 로 소스 빌드한다. **한 번도 빌드되지 않았다** (`docs/GATES.md:52`). apt 목록에 ffmpeg 가 없고, minegs 는 extra 없이 `pip install -e .` 이다 (viser·zstandard 없음) | [read] |
| W14 GPU 이미지의 COLMAP 의존성 | `docker/Dockerfile.gpu:27-32`; `colmap:doc/install.rst:73-104`; `colmap:cmake/FindDependencies.cmake:1-5,26`; `colmap:CHANGELOG.rst:33,89` | 4.0.0 은 FreeImage 를 OpenImageIO 로 바꿨고 `find_package(OpenImageIO REQUIRED)` 다. Dockerfile 은 `libfreeimage-dev` 를 설치하고 `libopenimageio-dev`·`openimageio-tools` 가 없다. 같은 조건의 probe (Ubuntu 24.04) 는 configure 에서 실패했다 | [read]+[ran, 24.04]; 22.04 이미지 [inferred] |
| W15 GPU 이미지의 pip 과 gsplat | `docker/Dockerfile.gpu:49,51,57-58,72`; `gsplat:gsplat/cuda/_wrapper.py:10-27` | `pip install --upgrade pip` 뒤 examples requirements 를 설치하므로 W5 의 격리 실패를 만날 것이다. 이미지의 gsplat 은 PyPI py3-none-any 이고 CUDA backend 는 첫 kernel 호출 때 lazy import 된다 (`Dockerfile.gpu:72` 의 `import gsplat` 도 컴파일하지 않는다). 그래서 gsplat 의 CUDA 코드는 이미지 빌드 중에 컴파일되지 않고 컨테이너마다 첫 학습 때 JIT 한다. fused-ssim 은 `Dockerfile.gpu:57` 에서 빌드된다 | [read]; 결과 [inferred] |
| W16 CPU 이미지 | `docker/Dockerfile.cpu:11-13`; https://anaconda.org/conda-forge/colmap/files; `ingest/video/sfm/base.py:153` | conda-forge `ffmpeg colmap` 을 **버전 없이** 설치한다. conda-forge 최신 colmap 은 4.2.1 이고 4.0.0 build 는 없다 (4.0.1–4.0.4 는 있다). 그래서 GPU 이미지의 4.0.0 과 다르다. `sfm/base.py:153` 의 "docker/Dockerfile.cpu has the version this project drives" 는 사실이 아니다 | [read]+[web] |
| W17 런처·viewer 와 container | `viz/viser_adapter.py:27,169` | `HOST="127.0.0.1"` 고정이다. container 안에서 127.0.0.1 에 bind 한 서버는 `docker run -p` 로 host 에서 닿지 않는다. 그래서 Docker 경로에서 런처를 container 안에서 띄우면 loopback 원칙과 충돌한다. 런처가 Windows host 에서 돌고 단계를 `docker run …` 으로 부르면 allowlist 가 "minegs 명령" 만이 아니게 된다 | 코드 [read]; Docker 동작 [inferred] |
| W18 native 빌드 도구의 버전 (fused-ssim·gsplat JIT) | `torch@v2.4.1:torch/utils/cpp_extension.py:46,392-414,892-895,2193`; https://docs.nvidia.com/cuda/archive/12.4.0/cuda-installation-guide-microsoft-windows/index.html; `ingest/video/frames.py:21-30` | **CUDA Toolkit**: torch 2.4.1 은 extension 을 빌드할 때 `nvcc --version` 의 버전을 torch 의 CUDA 버전과 비교한다. major 가 다르면 `RuntimeError` 이고, minor 만 다르면 경고다 (`cpp_extension.py:392-414`) [read]. 그래서 `cu124` torch 에는 CUDA Toolkit 12.x 가 필요하고, 경고 없이 맞는 것은 12.4 다. **MSVC**: torch 의 최소값은 19.0.24215 이고 (`cpp_extension.py:46`), JIT 는 `/std:c++17` 로 컴파일하며 (`cpp_extension.py:2193`), VC 개발자 환경이 켜져 있으면 `DISTUTILS_USE_SDK=1` 을 요구한다 (`cpp_extension.py:892-895`) [read]. CUDA 12.4 의 Windows 지원 host compiler 는 Visual Studio 2022 (MSVC 193x) 다 [web]. 지원되는 VS 2022 의 17.x 범위는 검색 요약에서 확인하지 못했다 (열린 항목, §4.5 기록). **ffmpeg**: minegs 가 쓰는 옵션은 전역 `-hide_banner`·`-loglevel error`·`-y` 와 `-ss`·`-i`·`-t`·`-vf fps=…[,scale=…]`·`-qscale:v` 뿐이다 (`ingest/video/frames.py:21-30`). 코드에 최소 버전은 없다. CI 는 apt 6.1.1 이다. Windows 빌드의 버전은 PO 첫 실행이 기록한다 | torch 규칙 [read]; CUDA·MSVC 대응 [web]; ffmpeg 호환 [inferred] |

**네 경로 비교** (S4: 감사로 정할 수 없다, §13.3 O-1). (d) 는 리뷰에서 더한 경로다.

| 항목 | (a) native, `.venv` Python 3.12 | (b) native, 학습만 별도 Python 3.10 venv | (c) Docker Desktop (WSL2 GPU) + `Dockerfile.gpu` | (d) WSL2 안에서 native (Linux venv, Docker 없음) |
|---|---|---|---|---|
| ffmpeg | gyan.dev·BtbN zip, `bin` 을 PATH (W11) | 같음 | 이미지에 없음. host 에서 돌리거나 이미지를 고친다 (W13) | 배포판 패키지 [inferred] |
| COLMAP | Windows CUDA zip 4.0.1 이상 (4.0.0 은 없음, W8). `<dir>\bin` 을 PATH (W9) | 같음 | 4.0.0 소스 빌드. 지금 Dockerfile 로는 configure 실패 예상 (W14) | Linux 와 같다: 소스 빌드 (C3) 또는 conda-forge (C6). apt 는 4.0 미만 (C2) |
| gsplat | 소스 빌드 또는 JIT (MSVC + CUDA Toolkit, W2·W3·W18) | release wheel `pt24cu124-cp310` (W1). 그 버전 `1.5.3+pt24cu124` 는 저장소의 고정값 검사를 통과하지 못한다 (W1a) | PyPI py3-none-any, 컨테이너마다 첫 학습 때 JIT (W15) | PyPI `gsplat==1.5.3` (py3-none-any) 을 Linux CUDA Toolkit (gcc) 으로 JIT (W2). Linux cp310 release wheel 은 버전에 `+pt…` 꼬리표가 붙어 (`1.5.3+pt24cu124` 등) 고정값 검사에서 거부된다 (W1a) [read]. JIT 실행은 [inferred] |
| fused-ssim | MSVC + CUDA Toolkit 빌드, `--no-build-isolation` (W4·W5·W18) | 같음 | 이미지 안에서 빌드. `--no-build-isolation` 필요 (W15) | gcc + Linux CUDA Toolkit 빌드, `--no-build-isolation` (W4·W5) [inferred] |
| trainer 의 COLMAP 모델 읽기 | **실패한다** (fork 의 native `'L'`, A10) | 같음 | Linux 라서 해당 없음 | Linux 라서 해당 없음 (A10 [ran, Linux]) |
| 런처 loopback | 문제 없음 | interpreter 둘을 런처가 알아야 함 | container 안이면 S8 충돌 (W17) | 런처가 WSL2 안의 127.0.0.1 에 bind 한다. Windows 브라우저에서 닿는지는 WSL 네트워크 방식에 달렸다: mirrored mode (Windows 11 22H2 이상) 에서는 host 와 WSL 이 localhost 로 서로 닿는다고 문서가 적는다 [web, https://learn.microsoft.com/en-us/windows/wsl/networking]. 기본 NAT 방식에서 127.0.0.1 bind 가 전달되는지는 [inferred] 이고 PO 가 확인한다 |
| 입력 파일 경로 | Windows 경로 | 같음 | bind mount | `D:\…` 는 `/mnt/d/…` 로 읽는다. 9P 경유라서 느릴 것이다 [inferred]. 런처의 경로 검증 (§15.2) 은 POSIX 경로가 된다 |
| 실제 동작 확인 | 없음 | 없음 | 없음 (이미지 미빌드) | 없음 |

공통 사실: **fused-ssim 은 어느 경로에서든 CUDA 컴파일러로 빌드해야 한다** (W4). native Windows ((a)·(b)) 는 Visual
Studio Build Tools + CUDA Toolkit 이 필요하고 (W18), Docker·WSL2 ((c)·(d)) 는 그 Linux 판 (gcc + CUDA Toolkit) 이 필요하다.
Docker 는 그 빌드를 이미지 안으로 옮길 뿐이다. native Windows 경로는 trainer 의 COLMAP 모델 읽기에서 **반드시** 멈춘다
(A10). 피하려면 trainer 가 쓰는 fork 를 고치거나 바꿔야 한다. 그것이 지시서 §1 의 "기존 trainer 를 그대로" 안인지는
감사 시점에 열린 질문이었다 (#2).
Docker 경로는 저장소 이미지 자체를 고쳐야 하고 (W13–W15) loopback 설계와도 충돌한다 (W17). (d) 는 A10·W17 을 피하지만
Windows 브라우저에서 런처에 닿는지와 `/mnt` 경로 속도가 확인되지 않았다.

**결정 (2026-12-16, #2): (d) WSL2 안 native.** PO 데스크톱의 실행은 WSL2 Linux 배포판 안의 Linux venv 에서 V1 의 같은
interpreter (`sys.executable`) 실행 그대로 돈다. 그래서 trainer 는 Linux 에서 COLMAP 모델을 읽고 (A10 해당 없음),
런처는 WSL2 안의 127.0.0.1 에 bind 한다 (W17 해당 없음). fork 수정·학습용 별도 venv·Docker 이미지 수정은 Phase 9 범위
밖이다. 그 venv 의 gsplat 은 PyPI `gsplat==1.5.3` 이고 release wheel 은 쓰지 않는다 (W1a). numpy 는 1.x 로 둔다 (W6).
(이 두 문장은 PO 결정의 말이 아니라 merge 전 보정이다, §10 freeze.) V4 runbook 은 WSL2 기준이다 (§10 V4). 확인이
남은 것 (Windows 브라우저에서 런처에 닿는지, WSL 네트워크 방식, `/mnt/<drive>` 경로 속도, 설치 버전) 은 PO 첫 실행이
기록한다 (§4.5). 위 표의 (a)–(c) 열과 W 행은 감사 기록으로 남는다.

### 2.5 CI 의 실제 COLMAP (S5)

| Q | 코드·문서 | 발견 | 검증 |
|---|---|---|---|
| C1 필요한 명령이 생긴 버전 | `colmap:src/colmap/exe/colmap.cc:101,133`; `colmap@3.12.0:src/colmap/exe/colmap.cc:124`; `colmap@3.12.0:src/colmap/controllers/option_manager.cc:259-265`; `colmap@3.13.0:src/colmap/controllers/option_manager.cc:262-268`; `colmap:CHANGELOG.rst:5-17,539-540,782-783` | `rig_configurator` 는 3.12.0 (`colmap@3.12.0:…/colmap.cc:124`; `CHANGELOG.rst:782-783` "Support for modeling sensor rigs"), `FeatureExtraction.*` 이름은 3.13.0 (3.12.0 은 `SiftExtraction.*`, `colmap@3.12.0:…/option_manager.cc:259-265`; 3.13.0 은 `FeatureExtraction.*`, `colmap@3.13.0:…/option_manager.cc:262-268`), `global_mapper` 는 4.0.0 (`colmap:…/colmap.cc:101`; `CHANGELOG.rst:5-17`) 에 생겼다. `CHANGELOG.rst:539-540` 은 3.13.0 에서 `rig_bundle_adjuster` 가 rig configurator 로 대체되었다는 줄이다. 이름 바꿈 자체는 changelog 에 없고 tag 별 소스 비교로만 확인했다. 3.9.1 (Ubuntu 24.04 apt) 에는 셋 다 없다. 저장소의 `MIN_COLMAP=(4,0)` (`ingest/video/sfm/base.py:29`) 과 맞다 | [ran]+[read] |
| C2 runner 의 apt | `apt-cache policy colmap` → `3.9.1-2build2`; https://packages.ubuntu.com/resolute/colmap | ubuntu-24.04 는 3.9.1 이다. ubuntu-26.04 는 3.12.x 다 (검색 결과가 서로 다름). 둘 다 `global_mapper` 가 없다 | [ran]+[web] |
| C3 CPU 소스 빌드 (측정) | `colmap:.github/workflows/build-ubuntu.yml:23-59,150-175`; `colmap:doc/install.rst:73-104`; `colmap:cmake/FindDependencies.cmake:26,39-40,42` | Ubuntu 24.04.5·4 vCPU 의 scratch 에서 4.0.0 을 빌드했다: apt 39 s, configure 5 s, compile 958 s (348 target, rc 0), build 디렉터리 238 MB, install prefix 139 MB. install.rst 의 apt 목록에서 `openimageio-tools` 를 빼거나 `libglew-dev`/GL 을 빼면 configure 가 실패한다 (`OPENGL_ENABLED=OFF` 여도 `find_package(OpenGL REQUIRED)`). 결과 바이너리는 `COLMAP 4.0.0 -- … without CUDA` 를 출력하고, `global_mapper`·`rig_configurator` 가 있으며, 저장소의 `colmap_version()`·`require_colmap_version()` 을 통과한다. 실행 파일이 apt 공유 라이브러리를 쓰므로 install prefix 를 캐시해도 apt 는 job 마다 돌아야 한다 | [ran] |
| C4 저장소 argv 대 실제 4.0.0 | `ingest/video/sfm/colmap_incremental.py:42-48`; `colmap:src/colmap/controllers/option_manager.cc:201-222,277,377,392-393,417-418,561-565,724-730`; `colmap:src/colmap/exe/database.cc:125-145`; `colmap:src/colmap/scene/rig.cc:270-315`; `ingest/video/rig.py:90-99` | 저장소가 넘기는 옵션은 실제 바이너리의 `-h` 에 모두 있다. 예외는 하나다. `sequential_matcher --VocabTreeMatching.vocab_tree_path` 는 실제 4.0.0 에서 exit 1, `unrecognised option` 이다. sequential matcher 의 이름은 `--SequentialMatching.vocab_tree_path` 다. 기본값 (`vocab_tree=None`) 에서는 닿지 않는다. `rig_config.json` 의 key 와 quaternion 순서 (w,x,y,z) 는 `ReadRigConfig` 와 같다 | [ran]+[read] |
| C5 4.0.0 global mapper 의 BA 옵션 | `colmap:src/colmap/sfm/global_mapper.cc:403-411,432`; `colmap:src/colmap/estimators/bundle_adjustment.h:170-179`; 4.0.4 changelog ("Fix piping of bundle adjustment options in global mapper", 4.0.3) | 4.0.0 의 `IterativeRetriangulateAndRefine` 은 `BundleAdjustmentOptions custom_ba_options;` 를 기본값으로 새로 만든다. 사용자 옵션은 마지막 BA 에만 쓰인다. 4.0.4 는 `= ba_options` 로 고쳤다. 저장소는 `GlobalMapper.ba_refine_sensor_from_rig` 를 넘기지 않으므로 crop 간 회전은 어느 버전에서든 정제된다 | [read]+[ran: `git diff 4.0.0 4.0.4`] |
| C6 그 밖의 설치 경로 | https://anaconda.org/conda-forge/colmap/files; https://pypi.org/project/pycolmap/; `colmap:doc/pycolmap/index.rst:11-18` | conda-forge 에는 colmap 4.0.4 linux-64 `cpu` build 가 있다 (설치해 보지 않음) [web]. PyPI pycolmap 4.0.0–4.0.4 는 manylinux·win_amd64 cp310–cp314 wheel 이지만 CPU 전용이고 **CLI 실행 파일이 없다**. Python API (`global_mapping`·`apply_rig_config`·`extract_features`·`match_sequential`) 는 있다 [ran]. pycolmap 을 쓰면 argv 대신 API 를 부르는 새 backend 가 되고, Phase 3 §16 #5 (CLI 플래그 확인) 를 닫지 못한다 | [ran]+[web] |
| C7 GitHub runner | https://docs.github.com/en/actions/reference/runners/github-hosted-runners | public 저장소의 표준 runner 는 4 vCPU·16 GB RAM·14 GB SSD 다. 감사 sandbox 와 같은 급이다 | [web] |

### 2.6 Ricoh THETA 의 스티칭 출력 (질문 4)

출처는 제조사 공식 저장소 `theta-api-specs:` 이고, 웹은 [web] 이다.

| Q | 코드·문서 | 발견 | 검증 |
|---|---|---|---|
| T1 모델별 해상도 | `theta-api-specs:theta-web-api-v2.1/options/file_format.md:17-21,28-33,40,47-48`; `theta-api-specs:core/products/theta-api.md:105-116,117-178,180-189` | THETA X: 사진 11008×5504·5504×2752. 동영상 7680×3840 (10/5/2 fps), 5760×2880 (30/15/10/5/2), 3840×1920 (60/30/15/10), 1920×960 (60/30). 2752×2752 모드는 렌즈별 fisheye 두 파일 (`_0` front, `_1` back) 이다. Z1: 사진 6720×3360, 동영상 3840×1920·1920×960. V: 사진 5376×2688, 동영상 3840×1920·1920×960. S·SC 동영상은 dual fisheye 뿐이다. A1 은 7680/5760/3840/1920 폭 H.264·H.265 다. SC2 는 Web API v2.1 문서 대상이 아니다 | [read]; SC2·A1 frame rate [web] |
| T2 스티칭 | `theta-api-specs:theta-web-api-v2.1/options/video_stitching.md:11-20` | X·Z1·V 의 `videoStitching` 은 `none` (dual-fisheye) 또는 `ondevice` ("Recorded video is saved in Equirectangular format") 다 | [read] |
| T3 상하 (zenith) 보정 | `theta-api-specs:theta-web-api-v2.1/options/_top_bottom_correction.md:5-7,13-29`; `theta-api-specs:theta-web-api-v2.1/options/_top_bottom_correction_rotation.md:14-22`; https://support.ricoh360.com/manual/z1-ricoh360-app-preview-04 | camera 의 동영상 상하 보정은 X 만 된다. V·Z1 은 사진만 되고, 동영상은 앱이 변환할 때 보정한다. RICOH360 앱은 토글을 켠 채 휴대폰 라이브러리로 저장하면 보정을 적용하지 않는다 [web]. 그래서 같은 촬영도 내보낸 경로에 따라 수평이 다르다 | [read]+[web] |
| T4 투영 판별 | `theta-api-specs:core/products/theta-api.md:148,153,162,184-186`; `theta-api-specs:ricoh-theta-plugin/camera-api.md:66,68`; `theta-api-specs:theta-bluetooth-api/shooting_control_command/file_format.md:33`; `theta-api-specs:theta-metadata/README.md:3-23,39,63-87,99-106`; `ffmpeg:libavformat/mov.c:6233-6288` | **가로세로비로는 equirect 와 dual fisheye 를 구별할 수 없다**: V/Z1 dual-fisheye 동영상도 3840×1920 (2:1) 이고 (`theta-api.md:186`; `camera-api.md:66,68`), Z1 dual-fisheye 사진도 7296×3648 (2:1) 이며 (`theta-api.md:148,153`; `shooting_control_command/file_format.md:33`), V dual-fisheye 사진은 5792×2896 (2:1) 이다 (`theta-api.md:162`). 스티칭된 equirect MP4 에만 Spherical Video RFC v1 uuid 가 video trak 에 들어간다 (`theta-metadata/README.md:76,87`). ffmpeg 6.1.1 은 그 XML 에 `StitchingSoftware` 가 있고 `Spherical`·`Stitched` 가 true 이고 `ProjectionType` 이 equirectangular 일 때만 side data 를 붙인다 (`mov.c:6233-6258`). 그래서 ffprobe 는 **긍정 증거만** 준다: uuid 가 없는 dual-fisheye MP4 와 메타데이터를 잃은 equirect MP4 는 ffprobe 에서 똑같이 "없음" 이다 [read]. 반대 증거가 있는 곳은 RICOH 의 `moov/udta/RMKN` 이다. 그 안의 RICOH THETA IFD `0x0001` Image Type 은 `1` Equirectangular, `2`·`3` DualFisheye, `4`–`6` SingleFisheye 다 (`theta-metadata/README.md:39,99-106`; 사진은 JPEG MakerNote `:3-23`). 사진 equirect JPEG 에는 GPano XMP 가 들어간다 (`:17-20`). 앱이 내보낸 파일에 uuid·RMKN·GPano 가 남는지는 실제 THETA 파일로 확인하지 않았다 | 스펙·소스 [read]; 실제 파일 [inferred] |
| T5 축 정의와 화면 중앙 | `theta-api-specs:theta-metadata/README.md:91-95` (+ `assets/img/axis.png`); https://blog.ricoh360.com/en-howto/frontback; https://developers.google.com/streetview/spherical-metadata | "The side where the shutter button is located is defined as Rear for all THETA models." 그림은 Z 위, Y = Front 다. 제조사 블로그는 front 가 향한 피사체가 "First view" 에 보인다고 한다 [web]. **"이미지 가로 중앙 = front" 라고 쓴 제조사 문장은 찾지 못했다.** GPano 의 `PoseHeadingDegrees` 는 이미지 **중앙**의 방위 (북에서 시계 방향) 다 [web] | [read]+[web] |
| T6 minegs 관례와의 대응 | `ingest/common/geometry.py:7-9,20-25,62-86`; `ingest/common/equirect.py:47,58-60`; `cli/ingest.py:479-485,518-531`; `eval/register/sim3.py:28-29`; `tests/video_survey.py:43` | 저장소 코드로 crop 픽셀 방향을 pano uv 로 바꿔 봤다. CLI 기본값 (`--pano-az-sign 1 --pano-az-offset-deg 0`) 에서는 crop 의 왼쪽이 panorama 의 오른쪽에서 샘플된다 (W=4000 에서 crop-left du=+426.5). `az_sign=-1, az_offset=180` 이면 반전이 없고 yaw 0 crop 의 중심이 u=W/2 다. 위아래는 두 경우 모두 맞다 [ran]. 해석: 표준 (안에서 보는, GPano 식) equirect 에 기본값을 쓰면 모든 crop 이 좌우 반전되고, COLMAP 은 거울상 장면을 재구성할 것이다 [inferred]. 측정 경로는 대응점이 한 평면 위에 있지 않으면 Umeyama 의 det(R)=+1 강제가 그것을 거부하겠지만, 시각용에는 정합이 없다. 위치만 보는 검사는 평면 경로에서 거울상을 놓친다 (§9 (b) 6). 기존 `tests/video_survey.py` 는 같은 관례로 렌더하고 자르므로 반전을 잡지 못한다 | [ran]+[read]; 반전 결론 [inferred] |
| T7 렌즈 시차 | `theta-api-specs:theta-lens/README.md:16,128,241,351` | 두 렌즈의 입사동은 중앙에서 X/A1 13.6 mm, Z1 12.8 mm, V 9.8 mm 떨어져 있다. 스티칭된 equirect 는 엄밀한 단일 중심 투영이 아니다. 가까운 벽의 스티치 경계에 시차가 있을 것이다 | [read]; 영향 [inferred] |
| T8 crop 해상도 대 THETA 해상도 | `cli/ingest.py:474-478`; `ingest/common/equirect.py:32-34` | 1200 px·90° crop 중심의 각해상도는 10.47 px/deg 다. equirect 는 1920 폭 5.33, 3840 폭 10.67, 5760 폭 16.0, 7680 폭 21.3 px/deg 다. 1200 crop 은 4K 와 거의 맞고 5.7K·8K 는 줄여서, 1920 폭은 늘려서 샘플한다 | 계산 [ran] |
| T9 nadir 적용 범위 | `cli/ingest.py:474-488`; `ingest/video/masks.py:14-30`; `ingest/video/build.py:320-347` | pitch 0·FOV 90 crop 의 픽셀 중심이 보는 elevation 은 −44.98°…+44.98° 다. 그래서 `--nadir-el-deg` 가 −60 이나 −45 이면 0.0% 를 가린다. −40 은 3.42%, −30 은 16.87%, −20 은 29.11%, −10 은 39.88% 를 모든 crop 에 똑같이 가린다. pitch −45 crop 을 더하면 −60 이 20.9% 가 된다 [ran]. 손에 든 THETA 아래의 촬영자는 대부분 이미 시야 밖이다. crop 에 들어오는 부분은 촬영자 쪽 방향의 아래 가장자리다 [inferred] | [ran]; 해석 [inferred] |

### 2.7 viser 1.1.x GUI 에 런처에 필요한 것이 있는가 (질문 5)

| 필요 | viser 1.1.1 함수 (module:line) | 확인 |
|---|---|---|
| 버튼 + 클릭 콜백 | `GuiApi.add_button` `viser/_gui_api.py:1831`; `GuiButtonHandle.on_click` `viser/_gui_handles.py:547` | [ran] 실제 websocket 클릭으로 콜백 실행 |
| 텍스트 입력 | `add_text(label, initial_value, multiline=, disabled=)` `viser/_gui_api.py:2048`; `on_update` `viser/_gui_handles.py:322` | [ran] |
| dropdown (옵션 교체) | `add_dropdown` `viser/_gui_api.py:2372`; `options` setter `viser/_gui_handles.py:737-753` | [ran] |
| 숫자·checkbox | `add_number` `viser/_gui_api.py:2098`; `add_checkbox` `:2002` | [ran] |
| 폴더·탭 | `add_folder` `viser/_gui_api.py:1128`; `add_tab_group` `:1290` + `add_tab` `viser/_gui_handles.py:773` | [ran] |
| 갱신되는 markdown | `add_markdown` `viser/_gui_api.py:1423`; `content` setter `viser/_gui_handles.py:1647-1650` | [ran] |
| 진행 표시 | `add_progress_bar` (0–100, `animated`) `viser/_gui_api.py:2432` | [ran] 0→100 |
| 비활성 | `disabled` prop (`viser/_messages.py:1554-1566`) | [ran] |
| background thread 에서 갱신 | `viser/infra/_infra.py:331-340`; `viser/infra/_async_message_buffer.py:46-47` | [ran] worker thread 에서 5 회 갱신, 오류 0 |
| 장면 교체 | `SceneApi.remove_by_name` `viser/_scene_api.py:3823` (자식까지 제거), `reset` `:3186` (`/WorldAxes` 유지), `SceneNodeHandle.remove` `viser/_scene_handles.py:427` | [ran] 제거·재추가·splat 재추가 |
| 표시용 up 축 | `SceneApi.set_up_direction(vector)` `viser/_scene_api.py:579` | [read] |
| frustum 클릭 (V2) | `on_click` `viser/_scene_handles.py:856`; `CameraFrustumHandle` `:992` | 등록만 [ran], 클릭은 브라우저 필요 |
| 알림·modal | `ClientHandle.add_notification` `viser/_viser.py:843`; `add_modal` `viser/_gui_api.py:1259` | [ran]. 알림은 client 별이라 새로고침하면 사라진다 [inferred] |
| share 버튼 숨김 | `configure_theme(show_share_button=False)` `viser/_gui_api.py:961-969` | [read] |

**없는 것과 1.1.x 안의 대안** (S7 해당 없음, §13.3).

| 없음 | 대안 |
|---|---|
| 서버 쪽 파일 선택 dialog. `add_upload_button` (`viser/_gui_api.py:1898`) 은 파일을 업로드할 뿐이라 큰 영상을 메모리로 보낸다 | 경로 text 입력 + "확인" 버튼. 검사 결과를 화면에 보인다 |
| 로그 view 의 자동 스크롤. Textarea 는 `maxRows=6` 이다 (`viser/client/src/components/TextInput.tsx:17-32`) | 마지막 N 줄만 값으로 보인다 (N 은 V3 §12.2) |
| 버튼 hint. 1.1.1 client 는 그리지 않는다 (`viser/client/src/components/Button.tsx:10-20`) | 꺼진 이유는 버튼 옆 한 줄로 보인다 |
| 서버가 입력 범위를 강제하지 않는다 (D4) | 런처의 순수 validator (§15.2) |
| Origin 검사·share handler 끄기 (D2·D3) | 아래 표. private API 를 쓴다 |

| Q | 코드 | 발견 | 결정 |
|---|---|---|---|
| D1 host | `viz/viser_adapter.py:27,169`; `viser/_viser.py:1127-1143` | viser 의 host 기본값은 `"0.0.0.0"` 이다. adapter 는 `HOST="127.0.0.1"` 을 넘긴다. probe: LISTEN 은 `127.0.0.1:<port>` 하나이고, 비 loopback 주소로 connect 하면 거부된다 [ran]. `_VISER_PORT_OVERRIDE` 는 port 만 바꾼다 | 런처도 같은 `HOST` 상수를 쓴다 (AD-12) |
| D2 share URL | `viser/_viser.py:1330-1348,1512-1598,1546`; `viser/_gui_api.py:961-969`; `viser/client/src/ControlPanel/GuiState.ts:231`; `viser/client/src/ControlPanel/ControlPanel.tsx:523-612` | **share 는 서버 코드만의 opt-in 이 아니다.** 서버는 `ShareUrlRequest` handler 를 무조건 등록하고, 기본 UI 의 Share 버튼이 그 메시지를 보낸다. 그러면 서버가 `share.viser.studio` 로 공개 tunnel 을 연다. probe: stub 으로 바꾼 `request_share_url` 이 websocket 요청으로 1 회 불렸고, handler 를 제거한 뒤에는 불리지 않았다 [ran]. minegs 코드는 share 를 부르지 않는다. **Phase 8 viewer 도 이 버튼을 숨기거나 끄지 않는다** | 런처와 시각용 viewer 는 server 를 `new_server` 로만 만든다: 첫 listen 부터 share 요청을 거부하고, `new_server` 가 server 를 돌려주기 전에 (`harden`) Share 버튼을 숨기고 share handler 를 제거한다 (AD-12). 측정용 viewer 도 같다: #25 결정 (2026-12-16) 으로 Phase 9 밖의 `claude/viewer-guard` PR 이 V2 전에 넣는다 (§14 R10) |
| D3 cross-origin websocket | `websockets/asyncio/server.py:705`; `websockets/server.py:300-307`; `viser/infra/_infra.py:518-522,607,617-622,639-655,839-860`; `viser/_gui_api.py:381-447` | websockets 는 기본으로 Origin 을 보지 않고, viser 는 `origins` 를 넘기지 않는다. probe: `Origin: http://evil.example` 인 client 가 받아들여졌고 클릭이 콜백을 실행했다 [ran]. camera message 를 보내지 않은 (등록 안 된) client 도 text 값을 바꿨다 (값 대입 `:416` 이 client 확인 `:440` 보다 먼저) [ran]. 127.0.0.1 bind 만으로는 사용자 브라우저의 다른 페이지를 막지 못한다 | Origin allowlist 를 infra connect 콜백에서 강제한다. probe 에서 evil·DNS rebind·Origin 없음은 1008 로 닫혔고 자기 origin 은 정상이었다 [ran]. **닫기만으로는 모자란다**: 닫힘이 닿기 전에 도착한 frame 은 viser 가 그대로 처리한다. handshake 와 GUI message 를 한 번에 보낸 `Origin: http://evil.example` client 는 1008 로 닫혔지만, 닫기만 하는 guard 변종에서는 그 client 의 버튼 클릭이 콜백을 실행했고 text 값이 바뀌었다 [ran: PR #33 (`claude/viewer-guard`, commit `88cf6f6`) 의 회귀 테스트 `test_frames_sent_before_the_close_are_not_handled` 의 입력을 닫기만 하는 변종에 보낸 probe. 그 테스트 자체는 그 변종에서 text 단언으로 실패한다]. 그래서 `new_server` 가 만든 server 는 첫 listen 부터 거부한 client 를 1008 로 닫고 그 client 의 message 는 하나도 처리하지 않는다 (AD-12). private 속성 (`_websock_server`, `_live_connections` 등) 을 쓰므로 버전 고정과 guard 테스트로 묶는다 (AD-12). 구현은 `claude/viewer-guard` PR 의 `viz/viser_guard.py` 하나다 (#25) |
| D4 서버 쪽 강제 | `viser/_gui_api.py:381-447`; `viser/_gui_handles.py:236-296` | 서버는 `disabled`·dropdown `options`·number `min/max` 를 강제하지 않는다. probe: disabled 버튼 클릭이 콜백을 실행했다. dropdown 에 `"rm -rf /"`, number 에 `-5e9` 가 들어왔다. 한 줄 text 에 `\n` 이 들어왔다 [ran] | GUI 는 표시일 뿐이다. 모든 콜백이 서버에서 다시 검증한다 (AD-13) |
| D5 콜백 동시성 | `viser/_viser.py:1175`; `viser/_gui_api.py:441-448`; `viser/_gui_handles.py:283-296` | 브라우저 경유 콜백은 32 worker thread pool 에서 돈다 [ran]. 두 번 클릭하면 동시에 돌 수 있다 [inferred]. `handle.value = True` 대입은 호출한 thread 에서 동기로 돈다 (기존 테스트 방식, `tests/test_phase8_viewer.py:643-653`) | 단일 실행 lock (AD-15) |
| D6 markdown 안전 | `viser/_gui_handles.py:1590-1625,1647-1650`; `viser/client/src/rehypeRawDom.ts:1-15`; `viz/viser_adapter.py:44-49` | markdown 은 raw HTML 을 sanitize 없이 그린다. 서버의 image regex 는 code span 안도 본다: `` `![a](/abs/dot.png)` `` 가 로컬 파일을 읽어 data URL 로 박았다 [ran] | 로그·경로·사용자 입력은 markdown 에 넣지 않는다. 로그는 `add_text(multiline=True, disabled=True)` 의 값이다. `add_html` 은 쓰지 않는다 (AD-13) |
| D7 같은 화면에 보기 | `viz/viser_adapter.py:166-170,239-277`; `cli/viz.py:83-85` | 지금 adapter 는 "server 생성 + 그리기" 가 한 함수다. `viz view-visual` 을 subprocess 로 띄우면 port 가 다른 두 번째 서버가 생기므로 "같은 화면" 이 아니다 [inferred] | adapter 를 그리기와 serve 로 나누고 런처는 in-process 로 그린다 (AD-17) |
| D8 trainer 자체의 viewer | `gsplat:examples/simple_trainer.py:72,473-474`; `train/backends/gsplat.py:429` | upstream trainer 는 `--disable_viewer` 가 없으면 `viser.ViserServer(port=8080)` 을 연다. host 기본값이라 0.0.0.0 이다. 기존 backend 는 `--disable_viewer` 를 항상 넘긴다 | 시각용 학습도 같은 builder 를 쓰고, 빠지면 실패하는 테스트를 둔다 (§8 V-T19) |

### 2.8 긴 subprocess 를 자식 트리까지 취소하기 (질문 6)

| Q | 코드·문서 | 발견 | 검증 |
|---|---|---|---|
| P1 지금의 subprocess | `ingest/video/frames.py:41`; `ingest/video/sfm/base.py:94-110`; `train/runner/local.py:327-331`; `cli/train.py:293-306`; `gates/preflight.py:192-201` | frameset 은 ffmpeg, sfm 은 colmap 명령 여러 개, 학습은 `python simple_trainer.py` 를 부른다. 어디에도 `start_new_session`·`creationflags`·`killpg` 가 없다. local 학습에는 취소 경로가 없다 (`train cancel` 은 RunPod 전용). 텍스트 subprocess 관례는 `encoding="utf-8", errors="replace"` 다 | [read] |
| P2 trainer 의 손자 | `gsplat:examples/simple_trainer.py:589-595,914-915`; `gsplat:gsplat/distributed.py:322,331-341`; `torch@2.15.0:torch/utils/data/_utils/worker.py:32-72`; `torch@2.15.0:torch/utils/data/_utils/__init__.py:19` | trainer 는 DataLoader worker 4 개 (persistent) 와 val loader 1 개를 만든다. GPU 1 개면 `torch.multiprocessing.spawn` 이 없다. CUDA 가 없으면 assert 로 바로 실패한다. worker 는 부모가 죽은 것을 다음 5 s 점검 때 안다 (venv 의 torch 2.15.0 에서 읽었다). 그래서 트리 종료는 OS 수준에서 해야 한다 | [read]; torch 2.4.1 에서 같은지는 [inferred] |
| P3 POSIX 취소 비교 | `subprocess.py:780-790,812-815,2176-2216`; probe (자식 python → 손자 python → 증손 sleep) | (A) 새 session 없이 `Popen.terminate()` 를 쓰면 손자·증손 2 개가 살아남았다. 고아가 stdout pipe 를 쥐고 있어서 부모의 `read()` 도 멈췄다. (B) `start_new_session=True` + `os.killpg(SIGINT)` 는 0.53 s 안에 트리 전체를 끝냈고, Python 의 `KeyboardInterrupt` cleanup 이 돌았다. (C) `killpg(SIGTERM)` 도 트리를 끝냈지만 cleanup 은 돌지 않았다 (SIGTERM 은 `SIG_DFL`) [ran] | [ran] |
| P4 Phase 3 의 cleanup | `ingest/video/sfm/run.py:106-126`; `ingest/video/build.py:78-112,478` | `run_sfm` 은 `except BaseException` 에서 자기가 만든 디렉터리를 지운다. 그래서 SIGINT 에서만 정리된다. frameset 은 `.partial` 없이 제자리에 쓰고 `frameset.json` 을 마지막에 쓴다. 중간에 죽으면 `frames/`·`images/` 가 남고, 다시 돌리면 `--overwrite` 없이는 거부된다 | [read]; probe 로 잔여물 확인 [ran] |
| P5 Windows: 한 프로세스만 | `subprocess.py:1653-1682`; https://docs.python.org/3/library/subprocess.html#subprocess.Popen.terminate; https://learn.microsoft.com/en-us/windows/win32/procthread/terminating-a-process | `terminate()`·`kill()` 은 `TerminateProcess` 이고 그 프로세스 하나만 끝낸다. 프로세스를 끝내도 자식은 끝나지 않는다 | [read]+[web] |
| P6 Windows: CTRL 이벤트 | https://docs.python.org/3/library/subprocess.html#subprocess.CREATE_NEW_PROCESS_GROUP; https://docs.python.org/3/library/os.html#os.kill; https://learn.microsoft.com/en-us/windows/console/generateconsolectrlevent; https://docs.python.org/3/library/signal.html | `send_signal` 은 `CTRL_C_EVENT`·`CTRL_BREAK_EVENT` 만 받는다. CTRL 이벤트는 같은 console 의 group 에만 간다. CTRL+C 는 group 으로 보낼 수 없고 새 group 에서는 꺼진다. CTRL+BREAK 는 group 으로 간다. Python 은 `SIGBREAK` 에 기본 handler 가 없으므로 자식은 cleanup 없이 끝난다 | [web]; cleanup 결론 [inferred] |
| P7 Windows: Job Object | https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects; https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information; https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-terminatejobobject; https://learn.microsoft.com/en-us/windows/win32/procthread/nested-jobs | job 에 속한 프로세스가 만든 자식은 breakaway flag 가 없으면 같은 job 에 속한다. `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` 는 마지막 handle 이 닫힐 때 모두 끝낸다. `TerminateJobObject` 는 job 의 모든 프로세스를 끝낸다 (중첩 job 포함) | [web] |
| P8 Windows: 할당 경쟁 | `subprocess.py:1538-1561`; `/usr/lib/python3.11/venv/__init__.py:254-279`; https://bugs.python.org/issue34977 (3.7.2 부터 Windows venv 는 redirector); https://bugs.python.org/issue38905 | Python 의 Windows `_execute_child` 는 CreateProcess 를 곧바로 실행 상태로 만들고 thread handle 을 닫는다. 그래서 `CREATE_SUSPENDED` 후 할당하는 방법을 쓸 수 없다 [read]. Popen 과 `AssignProcessToJobObject` 사이에 생긴 손자는 job 밖이다. 그리고 **이 경쟁은 PO 의 환경에서 실제로 열려 있다**: Windows venv (`.venv`) 의 `python.exe` 는 `venvlauncher.exe` 의 사본 (redirector) 이다 (`venv/__init__.py:254-279` [read]). redirector 는 곧바로 base interpreter 를 자기 자식으로 띄운다 [web]. 그래서 런처의 직접 자식은 redirector 이고, 진짜 minegs 프로세스는 손자다. 할당보다 손자가 먼저 생기면 minegs 와 그 아래 (ffmpeg·COLMAP·trainer·DataLoader worker) 가 모두 job 밖이고, `TerminateJobObject` 는 redirector 만 끝낸다 [inferred, Windows 에서 실행하지 않음]. 할당이 "실패" 한 것이 아니라 "늦은" 것이므로 오류로도 드러나지 않는다. 런처는 `taskkill` 을 부르지 않는다 (§15 allowlist 밖, P9) | 코드 [read]; redirector 동작 [web]; 경쟁 결과 [inferred] |
| P9 taskkill | https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/taskkill | `/T /F` 는 대상과 그것이 시작한 자식을 끝낸다. 부모 pid 연결로 찾으므로 부모가 먼저 죽은 손자를 놓칠 수 있고 pid 재사용 위험이 있다 | [web]; 한계 [inferred] |
| P10 자식 interpreter | `tests/test_text_encoding.py:206`; `pyproject.toml:10,23-31` | `minegs/__main__.py` 는 없다. `python -m minegs` 는 실패하고 `-m minegs.cli.main` 은 동작한다 [ran]. 기존 테스트도 이 형식이다. psutil 은 의존성이 아니다 | [ran]+[read] |
| P11 locale (PR #20 환경) | `tests/test_text_encoding.py:163-172,196-217`; `cli/main.py:12-32` | ASCII 환경 (`LC_ALL=C, PYTHONUTF8=0, PYTHONCOERCECLOCALE=0`) 의 자식은 한국어 출력에서 `UnicodeEncodeError` 로 죽는다. `PYTHONIOENCODING=utf-8` 만 주면 surrogate 로 디코드된 argv 경로에서 죽는다. `PYTHONUTF8=1` 이면 경로가 그대로 출력된다. 실제 minegs CLI 는 ASCII 환경에서 죽지는 않지만 경로가 `\udcXX` 로 보인다 [ran] | [ran] |
| P12 option 주입 | click `--` 처리 | SOURCE 자리에 `--overwrite` 를 주면 click 이 실제 `--overwrite` flag 로 소비했다. `-- --overwrite outB` 는 positional 로 읽혔다. 값을 받는 option 은 다음 token 을 `-` 로 시작해도 값으로 소비한다 [ran] | [ran] |

### 2.9 지시서 §2 "다시 확인할 사실" 재확인

| 확인 | 지시서 기대 | HEAD 의 사실 | 차이 |
|---|---|---|---|
| `minegs ingest video frames\|frameset\|rig\|sfm` | 있음. frameset `--kind video\|video360\|image_set`, 360 은 `--pano-source` 필수, `--nadir-el-deg` 로 아래쪽 mask | 네 명령 모두 있다 (`cli/ingest.py:430-459,462-574,579,599-657`). `--kind` 기본 `video`. 360 에서 `--pano-source` 가 없으면 exit 2 이고 `"E57Embedded"` 는 따로 거부한다 (`cli/ingest.py:518-524`; `ingest/video/build.py:399-411`). `--pano-source` 는 자유 문자열이다 [ran] | **있다.** (1) `--nadir-el-deg` 는 video·image_set 에서 조용히 무시된다 (exit 0, mask 0) [ran] → S1 (O-9). (2) `--fps` 를 안 주면 ffmpeg 는 `fps=2.0` 으로 돌지만 `ExtractionRecord.fps` 는 null 이다 (`ingest/video/frames.py:15`; `ingest/video/build.py:189`) [ran] → S1 (O-8). (3) `--max-frames` 는 앞에서부터 N 개를 남기고 나머지를 버린다. 균등 표본이 아니다 (`ingest/video/dedup_blur.py:68-69`) [read]. (4) `video rig` 의 `--n-yaw` 기본은 6 이다 (frameset 은 8). frameset 경로에는 영향 없음 |
| `SfmRecord` | 출력 `SFM_INTERNAL`, `real_sfm_execution` 필드 | `frame: Literal["SFM_INTERNAL"]`, `metric_state` 기본 `arbitrary_scale`, `real_sfm_execution: bool` 은 기본값 없는 필수 필드다 (`ingest/video/sfm/models.py:91-94`). executor 를 주입하면 false·`substituted_*` 다 (`ingest/video/sfm/run.py:150-156`) [read] | 없음. 참고: `ExtractionRecord.real_execution` 은 기본 `True` 이고 image_set 도 `method="none", real_execution=True` 다 (`ingest/video/models.py:113`; `ingest/video/build.py:419-422`). 그래서 §9 의 단언은 `method == "ffmpeg"` 도 본다. ffmpeg 버전은 `"Hyper fast Audio and Video encoder"` 로 기록된다 (`core/provenance.py:207-226`) [ran] → S1 (O-8) |
| `minegs dataset from-sfm` | RegistrationRecord 없으면 거부 | REGISTRATION 은 필수 positional 이고, `registration.json` 이 없으면 exit 2 다 (E1) [ran] | 없음 |
| `core/frames.require_metric_frame` | SFM_INTERNAL 을 전용 문구로 거부 | 문구는 `core/frames.py:51-55` 다. 호출자는 `viz/scene.py:270` 하나뿐이다 [read] | 함수는 기대대로다. 그러나 지시서 §1 의 "eval·e2e·… 가 지금처럼 이 문구로 거부" 는 HEAD 와 다르다 (§2.3 1) → S1 (O-3) |
| `train/backends/gsplat.py` | `--data_dir` 로 upstream 을 부름, runner 는 manifest 에 묶임 | 그대로다 (§2.2 A11) [read; ran] | 없음. 단 `normalize_outputs` 와 `RunRecord` 를 재사용하면 `LOCAL_METRIC` 라벨이 붙는다 (AD-4) |
| `viz/scene.py` | init·run frame 이 metric 이 아니면 거부 | `viz/scene.py:267-273,342,517,633,775` [read]. 시각용 트리는 그 전에 `no manifest.json`·`no run.json` 으로 멈춘다 (E9·E9a) [ran] | 없음 |
| `viz/viser_adapter.py` | 127.0.0.1 만, `viser >=1.1.1,<1.2`, GUI 는 dropdown·slider·markdown | `HOST` `:27`, `VISER_RANGE` `:33`, 범위 밖이면 exit 4 (`:87-104`), `pyproject.toml:47`. GUI 는 folder·markdown·checkbox·dropdown·image·slider 를 쓴다 [read] | 상위집합 (checkbox·folder·image 도 씀). 서명 차이 없음. button·text·진행 표시는 아직 쓰지 않는다 (§2.7) |
| `docker/Dockerfile.gpu`·`Dockerfile.cpu` | GPU 이미지가 COLMAP 을 소스 빌드, CPU 이미지에 ffmpeg·colmap | GPU 이미지는 COLMAP 4.0.0 을 소스 빌드한다. 그러나 OpenImageIO 가 없어 configure 가 실패할 것이고 이미지는 빌드된 적이 없다 (W13–W15). GPU 이미지에는 ffmpeg·viser 가 없다. CPU 이미지는 conda colmap 을 버전 없이 설치한다 (W16) | **차이** → S1 (O-10). Docker 경로 (#2) 와 S5 판단에 영향 |
| Phase 3 §16 #5 | COLMAP 플래그는 문자열로만 검증됨 | 여전히 COLMAP 은 CI 에서 실행된 적이 없다 (`docs/PHASE3_CONTRACT.md:752-754`; §17.3). 이번 감사에서 scratch 빌드의 `-h` 와 대조했고, sequential matcher 의 vocab tree 옵션 이름 하나가 틀렸다 (C4) [ran] | COLMAP ≥ 4.0 바이너리와의 첫 불일치 → S1 (O-13, #24). 실제 바이너리와의 첫 접촉 (3.9.1, 버전 probe·버전 게이트 두 건) 은 Phase 3 §17.5d 가 기록했다 (`docs/PHASE3_CONTRACT.md:911-932`). 실제 실행 확인은 V1 |

## 3. Architecture decisions

* **AD-1 시각용 문은 측정 경로와 따로 있다.** 시각용 경로는 Phase 3 의 frameset·SfM 을 바꾸지 않고 쓰고, 그 뒤에
  새 학습 문을 하나 둔다. 결과는 `visual/<visual_id>/` 아래에만 쓴다. dataset·`manifest.json`·`run.json`·
  `RunRecord`·`registration.json`·`surface.json`·`export.json`·`section_id` 키는 시각용 트리 어디에도 쓰지 않는다.
  metric 소비자의 구조 거부가 이 이름들이 없다는 사실에 기대기 때문이다 (§2.3 6). 근거: dataset 계약은 하나다
  (ROADMAP §5 불변식 1, `docs/ROADMAP.md:1037`). `CoordinateFrames` 는 `LOCAL_METRIC`·`m` 만 받는다
  (`core/manifest.py:40-44`).
* **AD-2 시각용 결과는 `SFM_INTERNAL`, `metric: false`, `unit: "arbitrary"` 다.** 모든 시각용 record 는 이 세
  값을 Literal 로 갖는다. 시각용 문이 쓰는 모든 PLY 에는 `comment minegs frame=SFM_INTERNAL` 이 있다. upstream
  trainer 의 PLY 에는 comment 가 없으므로 시각용 문이 라벨을 붙인다. 라벨을 붙인 뒤 upstream 의 `trainer/ply/` 는
  지운다. 시각용 트리 안에는 확장자와 상관없이 comment 없는 PLY 가 남지 않는다 (§4.2, §5.1 2). 이름만 바꾸는 것
  (`.raw`) 은 막지 못한다: metric 소비자는 확장자를 보지 않는다 (`eval/geometry/evaluate.py:140-145`).
  `GsplatBackend.normalize_outputs` 는 `LOCAL_METRIC` 으로 라벨하므로 (`train/backends/gsplat.py:526-527`) 쓰지 않는다.
  시각용 숫자에는 길이·면적·부피도, m·m²·m³ 단위도 붙지 않는다 (§5.2).
* **AD-3 측정용으로 가는 단축과 우회 flag 는 없다.** 어떤 metric 소비자에도 시각용 입력을 받는 option 을 만들지
  않는다 (지시서 §1). 측정용으로 가는 길은 기존 `eval register` → `dataset from-sfm` 하나뿐이다. 시각용 경로의
  `sfm/` 은 정상 `SfmRecord` 이므로 그 문에 들어갈 수 있다. 그 문은 바뀌지 않는다 (§2.3 E14). 시각용 **모델**과
  record 는 그 문을 쓰지 않는다. Phase 3 §7 (`docs/PHASE3_CONTRACT.md:433-489`) 과 AD-1 은 개정하지 않는다.
* **AD-4 학습은 upstream trainer 그대로다.** 기존 adapter 에서 manifest 와 무관한 부품만 재사용한다:
  `build_command`, `collect_evidence`, `read_trainer_config`, `stage_downscaled`, `_link_or_copy`. argv 는 upstream
  preset `default` + `--no-normalize_world_space --disable_viewer --save_ply --data_factor f --max_steps N` 이다.
  `--save_ply`·`ply_steps` 는 `build_command` 가 아니라 시각용 프로파일의 `backend_args` 에서 온다
  (`train/backends/gsplat.py:445-451`; 선례 `train/profiles/light.yaml:16-23`). `build_command` 의 argv[0] 은 문자
  그대로 `"python"` 이다 (`train/backends/gsplat.py:482`). 시각용 문은 그것을 같은 interpreter (`sys.executable` 의 절대
  경로, #2 (d)) 로 바꾸고, GPU 하나로 좁힌다 (§5.3 6). `--data_factor` 의 값은 입력 종류에서 온다 (#4, §5.7).
  `Runner`·`stage_dataset`·`verify_postconditions`·`normalize_outputs`·`RunRecord` 는 쓰지 않는다 (§2.2). 손실·
  densification·전략 값은 바꾸지 않는다. `mcmc` 는 쓰지 않는다. 그 `noise_lr` 는 축척에 불변하지 않고, adapter 의
  보정 (Phase 4 AD-6) 은 metric 전용이기 때문이다 (§2.1 A9).
* **AD-5 trainer 입력 디렉터리는 시각용 문이 소유한다.** `visual/<id>/trainer_input/` 에 `images/` (`FrameSetRecord.images`
  의 파일만, hardlink 또는 복사), `sparse/0/{cameras,images,points3D}.bin` (`check_sfm` 이 digest 로 확인한 TXT 모델에서
  새로 쓴 것, §5.3 4), 필요하면 `images_<f>/` 를 둔다. trainer 는 `.bin` 을 먼저 읽으므로 (§2.1 A2) trainer 가 읽는
  바이트는 언제나 record digest 가 덮는 모델에서 나온다. Phase 3 디렉터리는 읽기만 한다. 디렉터리 symlink 는 쓰지 않는다. Windows 권한
  문제가 있고, frame set 폴더의 여분 파일까지 끌고 온다 (§2.1 A7·A8, §5.3).
* **AD-6 mask 는 SfM 에만 쓰인다.** trainer 는 비 fisheye camera 의 mask 를 읽지 않는다 (§2.1 A6). record 에
  `masks_used_by_trainer: false` 를 적는다. trainer 를 바꿔 mask 를 쓰게 하지 않는다 (지시서 §1).
* **AD-7 표시용 up 축은 회전만이고 기록된다.** 카메라 up 벡터로 회전 R (det +1) 을 추정해 `visual.json` 에
  기록한다. viewer 는 기본으로 적용하고 export 는 요청할 때만 적용하며 그 사실을 기록한다. 디스크의
  `SFM_INTERNAL` 모델은 회전하지 않는다. 축척·이동은 없다 (§5.6, #3).
* **AD-8 Theta preset 은 값을 채울 뿐이다.** preset 은 `PanoConvention` 값과 출처 문자열을 채운다. 채운 값과 출처는
  `FrameSetRecord.pano_convention` 에 그대로 남는다 (schema 변경 없음). PO 가 실제 Theta 파일로 수평선과 좌우를
  확인하기 전에는 record·화면·문서에 "unverified preset" 으로 표시한다 (§5.5, #5).
* **AD-9 실행 여부를 속이지 않는다.** CI 에서 대체 (stand-in) 로 돈 단계는 record 의 `real_*_execution: false` 로
  남는다. 런처 화면에도 "대체 실행" 으로 보인다 (지시서 §1). `real_training_execution` 이 true 인 경우는 하나다:
  고정 upstream trainer (`UPSTREAM_TRAINER_SHA256`) 와 고정 gsplat (`PINNED_GSPLAT`) 이 CUDA device 에서 돌았다고 run
  자신이 기록할 때다. 이것은 기존 `real_gpu_evidence` 규칙과 같다 (`train/runner/base.py:607-618`).
* **AD-10 쓰기는 write-once 다.** `visual/<id>/` 와 시각용 export 는 `<id>.partial/` 에서 만들고, record 를 마지막에
  쓴 뒤 rename 한다 (Phase 8 export 선례, `viz/export.py:384-456`). `.partial` 은 결과가 아니고 모든 소비자가
  거부한다. `visual run` 이 쓰는 frameset·SfM 단계도 `<stage>.partial/` → rename 으로 감싼다. Phase 3 코드는
  바꾸지 않는다 (#18). 남는 규칙은 Phase 8 과 같다 (`docs/PHASE8_CONTRACT.md:213-215`): **처리된 거부·실패
  (`MinegsError`·trainer exit ≠ 0·POSIX 취소의 `KeyboardInterrupt`) 에서는 `.partial` 을 지운다.** 예외는 하나다:
  마지막 `.partial` → 최종 이름 rename 이 실패하면 `ContractError` (2) 이고 `.partial` 을 남긴다 (§4.2, §7). rename 을
  막은 열린 handle 이 지우기도 막을 수 있기 때문이다 [inferred, Windows 에서 실행하지 않음]. 그 `.partial` 은
  frameset·SfM·`visual/` 단계이면 다음 실행이 잠금을 잡은 뒤 지우고 (§4.1), export 이면 지우지 않는다 (아래). 그 밖에는
  crash·강제 종료로 남은 `.partial` 만 남고, 그것은 결과가 아니다. 이름이 최종 이름인 단계 디렉터리 (`frameset/`·
  `sfm/`·`visual/<id>/`) 는 자동으로 지우지 않는다 (§6, §7). frameset·SfM·`visual/` 단계에 쓰는 프로세스는 하나뿐이다
  (OS 잠금, §4.1). `export/` 는 잠그지 않는다: export 마다 새 `<export_id>.partial/` 에 쓰고, 남은 `export/*.partial` 은
  누구도 자동으로 지우지 않는다 (Phase 8 선례). 런처는 그것을 "미완료" 로만 보인다.
* **AD-11 런처는 CLI 의 껍데기다.** 런처가 실행하는 것은 §15 allowlist 의 minegs 명령뿐이다. 인자 목록으로 부르고
  `shell=True` 를 쓰지 않는다. 사용자가 임의 명령·인자를 넣을 입력란은 없다. 경로 입력은 존재·종류를 확인한 뒤에만
  명령에 넘긴다. 런처만 할 수 있는 처리는 없다. 모든 단계는 같은 인자의 CLI 명령으로 재현되고, 런처는 실행한 명령
  줄을 그대로 보인다 (지시서 §1). 보기 단계는 같은 화면에 그려야 하므로 in-process 로 같은 scene builder 를 부른다.
  그 CLI 동치는 `viz view-visual … --describe` 다 (AD-17).
* **AD-12 런처는 loopback 전용이다.** server 는 `viz/viser_adapter.py` 의 `HOST = "127.0.0.1"` 상수 하나로 만든다.
  `--host`·share URL·외부 tunnel 은 없다. 거기에 더해 viser 1.1.1 의 두 구멍을 막는다 (§2.7 D2·D3). (a) share: 첫
  listen 부터 share 요청을 거부하고, server 를 돌려주기 전에 (아래 (i)·(ii)) Share 버튼을 숨기고
  (`configure_theme(show_share_button=False)`) share handler (`ShareUrlRequest`·`ShareUrlDisconnect`) 를 제거한다.
  (b) websocket Origin 이 `http://127.0.0.1:<port>`·`http://localhost:<port>` 와 정확히 같을 때만 받는다. 그 밖과
  Origin 없음은 1008 로 닫고, 그 client 의 message 는 (닫힘이 닿기 전에 도착한 것도) 하나도 처리하지 않는다.
  닫기만으로는 모자란다 (§2.7 D3). 둘 다 private API 를 쓰므로 `viser>=1.1.1,<1.2` 고정과 attribute·signature
  guard 테스트로 묶는다.
  **구현은 Phase 9 밖에 하나만 있다** (#25, 2026-12-16). Phase 9 V2 보다 먼저 온 별도 PR (`claude/viewer-guard`)
  이 모듈 `minegs/viz/viser_guard.py` 를 넣었다. Phase 9 가 기대는 것은 그 모듈의 다음 면뿐이다. (i) server 는
  `new_server(viser, *, host, port, …)` 로만 만들고, 돌려받은 server 에는 (a)·(b) 가 모두 걸려 있다. 그 가운데 첫
  listen 부터 걸린 것은 share 요청 거부와 (b) 다. `viser.ViserServer(...)` 를 만든 뒤 guard 를 거는 방식은 쓰지
  않는다: viser 생성자가 이미 listen 하므로 (`viser/_viser.py:1295`) 그 사이에 붙은 client 는 guard 밖이다. Share
  버튼 숨김과 share handler 제거는 생성자가 listen 한 뒤 `harden` 에서 한다. 그 전에 붙은 자기 origin client 가
  Share 버튼을 눌러도 handler 가 부르는 `request_share_url` (`viser/_viser.py:1342-1347`) 을 class 가 거부하므로
  tunnel 은 열리지 않는다 [read, PR #33 commit `88cf6f6` 의 `viz/viser_guard.py`]. (ii) `harden` 은 `new_server` 의
  마지막 단계이고 Phase 9 코드는 부르지 않는다. (iii) guard 를 달 수 없으면 (예: viser private 속성 없음) server 를
  멈추고 `MissingDependencyError` (exit 4) 다. 런처와 시각용 viewer 는 시작하지 않는다 (fail-closed, §6).
  `new_server` 가 listen 전에 거부하는 그 밖의 입력 (`ContractError`, exit 2. PR #33 에서는 127.0.0.1 밖 host·port
  80·`share` 인자) 은 그 PR 이 정하고, Phase 9 는 그 거부를 그대로 전한다 (§6). 그 모듈의 내부 (class·hook·속성
  목록·docstring) 는 이 계약이 정하지 않는다. 그 PR 은 이 PR (#31) 보다 먼저 main 에 merge
  되었다 (squash `80c8013`, 2026-12-16). `80c8013` 의 `minegs/`·`tests/` 는 이 문서가 읽은 PR head `88cf6f6` 의 것과
  같다 [ran, `git diff 88cf6f6 80c8013 -- minegs tests` 가 비어 있음]. 이 면이 바뀌면 V2 는 그것에 기대기 전에 지시서
  §6 S1 로 보고한다. 측정용 `viz/viser_adapter.serve` 는 server 를 `new_server` 로 만든다 (§14 R10). **런처와 시각용 viewer
  (`viz view-visual`) 도 server 를 `new_server` 로 만든다.** Phase 9 는 guard 를 다시 구현하지 않는다.
* **AD-13 GUI 는 표시일 뿐이다.** viser 서버는 `disabled`·dropdown options·number 범위를 강제하지 않는다 (§2.7 D4).
  그래서 모든 콜백은 실행 직전에 서버에서 전제조건 (CUDA 등) 과 모든 입력값을 다시 검증한다 (§15.2). 사용자 문자열
  과 로그는 markdown 에 넣지 않고, `add_html` 은 쓰지 않는다 (§2.7 D6).
* **AD-14 상태는 디스크 record 에서만 읽는다.** 런처는 상태 파일을 만들지 않는다. 단계가 완료인 경우는 하나다:
  그 단계의 record 가 있고 검사기 (`check_frameset`·`check_sfm`·`check_visual`) 를 통과하고, 요청과 같은 설정일 때다
  (§6 의 비교 규칙. 학습 단계는 같은 `sfm_id`, 같은 프로파일, 같은 `data_factor`). `.partial` 은 미완료이고, frameset·SfM·학습 단계의
  것은 다음 실행이 지운다 (export 의 것은 지우지 않는다, AD-10). 최종
  이름의 디렉터리인데 record 가 없거나 잘렸거나 검사를 통과하지 못하면 **손상** 이다. 건너뛰지도, 지우지도 않고
  `ContractError` (2) 로 그 디렉터리와 사람이 할 일을 알린다 (§7). 미완료·손상 단계는 건너뛰지 않는다 (지시서 §4 V3,
  §5.3). 상태 계산은 이미지 수천 장과 원본 영상을 hash 하므로 UI thread 밖에서 한다. 다시 계산하는 때는 런처 시작,
  작업 폴더 변경, 각 단계 종료, "새로 고침" 버튼뿐이다.
* **AD-15 한 번에 한 단계만 실행한다.** 런처 안에서는 서버의 non-blocking lock 이 지킨다. 콜백은 곧 돌아오고, 자식
  프로세스는 전용 worker thread 가 소유한다 (§2.7 D5). 런처 밖의 두 번째 writer (터미널의 `visual run`, 두 번째
  `minegs gui`) 는 CLI 가 잡는 OS 잠금이 막는다 (§4.1). 잠금이 지키는 것은 frameset·SfM·학습 단계다. export 는 잠그지
  않는다 (AD-10).
* **AD-16 취소는 자식 트리 전체를 끝낸다.** POSIX 는 `start_new_session=True` 로 띄우고 `killpg(SIGINT)` → grace →
  `killpg(SIGKILL)` → 그룹이 빈 것을 확인한다. Windows 는 런처 시작 때 이름 있는 Job Object
  (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, breakaway 없음) 를 만든다. 런처의 직접 자식은 venv redirector 일 수 있으므로
  (§2.8 P8) 런처의 할당만으로는 경쟁이 닫히지 않는다. 그래서 **자식 minegs 가 스스로 job 에 들어간다**: 런처는 job 이름을
  env `MINEGS_LAUNCHER_JOB` 으로 넘기고, `cli/main.py` 는 Windows 에서 그 변수가 있으면 다른 일 (subprocess 포함) 을 하기
  전에 그 job 을 열어 자기 프로세스를 할당하고 **그 handle 을 곧바로 닫는다**. 런처의 job handle 은 상속되지 않게 만든다.
  그래야 마지막 handle 이 런처의 것이고 KILL_ON_JOB_CLOSE 가 런처의 종료에 걸린다 [inferred, Windows 에서 실행하지 않음].
  자식은 먼저 `IsProcessInJob` 으로 자기가 이미 그 job 에 있는지 본다. 있으면 성공이다 (런처가 redirector 를 먼저
  할당했다면 그 뒤에 생긴 interpreter 는 이미 들어 있다). 없을 때만 할당한다. 열거나 확인하거나 할당하지 못하면 exit 2 로
  아무것도 하지 않고 끝난다. 변수가 없으면 (터미널에서 부른 CLI) 아무 일도 하지 않는다. 런처도 Popen 직후 직접 자식을
  할당한다 (이미 들어 있으면 그대로). 자식은 `CREATE_NEW_PROCESS_GROUP` 으로 띄운다. 취소는 `CTRL_BREAK_EVENT` → grace →
  `TerminateJobObject` → **job 의 active process 수가 0 인지 확인** (`QueryInformationJobObject`) 순서다. 0 이 아니면
  남은 pid 를 화면에 보인다. 이 hook 은 cli/main.py 의 제품 코드 변경이다 (#30, **PO 확인됨 (2026-12-16)**).
  #2 가 (d) WSL2 안 native 로 정해졌으므로 PO 의 실행은 WSL2 Linux 에서 돌고 위 POSIX 경로를 탄다. Windows 분기 (Job
  Object·`MINEGS_LAUNCHER_JOB`·`CTRL_BREAK_EVENT`) 는 native Windows 에서 돌 때에만 쓰인다. #30 의 승인대로 V3 는 그
  분기를 구현하고 유지한다. 그 동작의 확인은 native Windows 실행 기록이 생길 때까지 열려 있다 (§4.5). 런처가 끝날 때는 실행 중인
  트리를 먼저 끝낸다. POSIX 의 `gui` 는 SIGTERM·SIGHUP 에서도 그렇게 한다. 런처 자신이 SIGKILL 되면 POSIX 에는 자동
  정리가 없다 (새 session 의 자식은 살아서 자기 일을 끝내거나 실패한다). 그 동안 OS 잠금 (§4.1) 이 두 번째 writer 를
  막는다. 이 한계는 기록한다. Windows 는 마지막 job handle 이 닫히면 모두 끝난다 (KILL_ON_JOB_CLOSE). grace 값은 V3 가
  근거와 함께 §12.2 에 적는다 (§2.8).
* **AD-17 결과는 같은 화면에 보인다.** V2 는 viser adapter 를 "기존 server 에 그리기" 와 "server 만들기 (serve)" 로
  나눈다. 기존 `serve` 의 서명·반환값과 측정용 장면의 내용·판정은 그대로다 (§14 "기존 제품 코드의 변경", V-T35). V2 가
  나누는 `serve` 는 `claude/viewer-guard` PR 이 이미 server 를 `new_server` 로 만들게 한 상태다 (#25, R10). 나눈 뒤에도
  server 를 만드는 쪽 (측정용 `serve`·런처·`viz view-visual`) 은 `new_server` 로 만들고, "기존 server 에 그리기" 는
  server 를 만들지 않는다. 측정용 `serve` 는 `viz/viser_adapter.py` 의 모듈 이름 `new_server` 를 같은 인자로
  (`new_server(viser, host=…, port=…)`, 다른 keyword 없이) 그대로 부른다 (기존 테스트의 recording stand-in 이 그 이름을
  그 인자만 받는 함수로 대체한다, §14 R10).
  런처는 한 root (`/visual`) 아래에 그리고, 바꿀 때는 `scene.remove_by_name("/visual")` 로 지운다. 지운
  handle 은 다시 쓰지 않는다 (§2.7). CLI 와의 동치는 같은 `visual/<id>/` 의 `--describe` 결과가 같음으로 확인한다.
* **AD-18 텍스트 I/O 는 locale 과 무관하다.** 모든 `open`·`read_text`·`write_text` 에 `encoding=` 을 준다. 사람이 쓴
  입력은 `utf-8-sig` 로 읽는다. subprocess 출력은 `encoding="utf-8", errors="replace"` 로 읽는다. 런처의 자식 env 에는
  `PYTHONUTF8=1`·`PYTHONUNBUFFERED=1` 을 더한다 (§2.8 P11, 지시서 §1).
* **AD-19 gate 는 셋이다.** G1 (CI, 합성, 구조) 은 "implemented and structurally tested" 만 준다. `visual-real` (CI,
  실제 ffmpeg·COLMAP, CPU, 합성 영상) 은 G1 의 일부다. 사람 gate 는 PO 의 첫 데스크톱 실행이고
  `docs/PHASE9_ACCEPTANCE.md` 에 PR 로 기록한다 (§9, 지시서 §7.2). 실데이터 G2 는 Phase 9 에 없다. 시각용 결과에는
  측정 claim 이 없기 때문이다.

## 4. Records

### 4.1 작업 폴더 배치

`visual run SOURCE WORKDIR` 과 런처 (`minegs gui --workdir WORKDIR`) 는 같은 배치를 쓴다. 그래서 어느 쪽에서 시작해도
다른 쪽이 이어 갈 수 있다. 작업 폴더 하나는 입력 하나다.

```
WORKDIR/
  frameset/                 Phase 3 FrameSetRecord (frameset.json) — 형식 그대로
  sfm/                      Phase 3 SfmRecord (sfm.json, sparse/…) — 형식 그대로
  visual/<visual_id>/       VisualRunRecord (visual.json) + model + trainer_input + log   (§4.2)
  export/<export_id>/       VisualExportRecord + 파일                                    (§4.3)
  frameset.partial/ · sfm.partial/ · visual/<id>.partial/ · export/<id>.partial/   쓰는 중 (결과 아님)
```

* frameset·sfm 디렉터리는 Phase 3 이 쓰는 그대로이고, Phase 3 의 검사기가 받는다. 이름이 고정이므로 같은
  작업 폴더에 다른 입력을 넣으면 거부한다 (§7).
* `visual/` 아래에는 프로파일별 run 이 여럿 있을 수 있다 (예: preview 다음 full).
* **writer 는 하나다 (OS 잠금).** 시각용 문은 `.partial` 을 만드는 디렉터리마다 빈 파일 `.minegs-write.lock` 에
  OS 의 배타 잠금 (POSIX `fcntl.flock`, Windows `msvcrt.locking`) 을 non-blocking 으로 잡는다. `visual run` 은
  `WORKDIR` 의 잠금을 실행 내내 잡고, 학습 단계는 `OUT_ROOT` (= `WORKDIR/visual`) 의 잠금도 잡는다. `visual train`
  을 따로 부를 때도 `OUT_ROOT` 의 잠금을 잡는다. 잡지 못하면 `ContractError` (2) "another minegs process is writing
  in <dir>" 이고 아무것도 쓰거나 지우지 않는다. 잠금은 프로세스가 죽으면 OS 가 푼다 (SIGKILL·crash 포함). 그래서
  잠금을 잡은 프로세스가 본 `.partial` 은 죽은 프로세스의 잔여물이고, 그때만 지운다 (§4.2). `viz export-visual` 은
  오래된 `.partial` 을 지우지 않으므로 (Phase 8 선례) 잠금이 필요 없다. 남은 `export/*.partial` 은 누구도 자동으로
  지우지 않고, 런처는 "미완료" 로만 보인다 (AD-10). 잠금 파일은 상태를 담지 않는다 (내용 없음,
  읽지 않음). 그래서 "런처는 상태 파일을 만들지 않는다" (지시서 §4 V3) 는 그대로다: 잠금은 런처가 아니라 CLI 의
  것이고, 상태는 여전히 record 에서만 읽는다 (AD-14, #31 **PO 확인됨 (2026-12-16)**).

### 4.2 `VisualRunRecord` (schema 1.0, `visual/<visual_id>/visual.json`, 새로 만든다)

`VersionedModel` (`core/config.py:79-141`; `extra="forbid"`, `validate_assignment`) 이다.
`visual_id = make_id("visual")` (`core/provenance.py:230-232`).

```
schema_version "1.0", visual_id, created_at,
purpose: "visual only; NOT METRIC (SFM_INTERNAL, arbitrary scale); never a dataset; never evaluated",
metric: false (Literal), frame: "SFM_INTERNAL" (Literal), unit: "arbitrary" (Literal),
source: {frameset_id, kind, source_name, source_sha256, images_sha256,          (FrameSetRecord 에서 복사)
         source_type: "file" | "directory",
         source_tree_sha256: <digest> | null,                                  (directory 만, §6)
         extraction: {method, real_execution, fps},                            (FrameSetRecord 에서 복사. argv 는 옮기지 않음)
         ffmpeg_version_probe: "<`ffmpeg -version` 첫 줄>" | "unknown" | null, (§5.9, #20)
         pano_convention: {az_sign, el_flip, az_offset_deg, source, vendor} | null,
         camera_preset: "theta" | null, preset_status: "unverified" | null,
         projection_evidence: "spherical_v1_equirectangular" | "ricoh_image_type_equirectangular"
                              | "gpano_equirectangular" | "absent" | null},     (§5.5, #23)
sfm: {sfm_id, backend, backend_version, mapper, model_sha256 (SfmRecord), registered_images, points,
      real_sfm_execution, options {camera_model, fix_intrinsics, extra},      (SfmRecord 에서 복사)
      rig_frames: {frame_count, max_frame_size} | null},                     (360 만, 기록뿐, #13)
trainer_input: {images: count, link_mode: "hardlink" | "copy" | "mixed", data_factor,
                downscale: {mode: "minegs_png" | "upstream_resize_from_jpg" | "none",
                            rule, folder},                                     (`stage_downscaled` 의 반환값, §5.3 5)
                sparse_source: "converted_from_txt",                           (언제나, §5.3 4)
                sparse_txt_model_sha256,                                       (= SfmRecord.model_sha256, check_sfm 통과)
                sparse_bin_sha256: {cameras.bin, images.bin, points3D.bin},
                cameras_as_read: [{camera_id, model, width, height, params}],
                crop_intrinsics_drift: [{camera_id, record_K, model_K}] | null},   (360 만, 기록뿐)
trainer: {upstream: "gsplat examples/simple_trainer.py", gsplat_version, upstream_trainer_sha256,
          preset: "default", profile: {name: "preview" | "full", max_steps,
                                       data_factor: 1 | 2 | 4,                (kind 별 허용 집합, #4, §5.7)
                                       sources: ["gsplat:examples/simple_trainer.py:80", …]},
          argv: [..] (아래 자리표시자로 바꾼 것),
          interpreter: {route: "same_interpreter" (#2 (d)), python_version},
          env: {CUDA_VISIBLE_DEVICES}, cfg_yml_sha256, config_matches_request: true,
          normalize_world_space: false, viewer_disabled: true, masks_used_by_trainer: false},
execution: {real_training_execution, runner: "native" | "substituted_<name>", gpu_model | null,
            torch_cuda_available, exit_code, started_at, finished_at},
model: {path: "model/<visual_id>.ply" (상대), sha256, size_bytes, gaussian_count, sh_degree,
        frame_comment: "SFM_INTERNAL"},
display: {up_axis_rotation: 3x3 (det +1), method, inputs {camera_count, mean_up}, applied_to_model_file: false},
claims: [],
provenance: stamp(parameters, parents=[frameset_id, sfm_id],
                  assets=[source_asset(trainer_input/sparse/0 의 .bin 셋, 이 디렉터리 기준 상대 경로)],
                  tools={"gsplat": .., "torch": .., "ffmpeg": <ffmpeg_version_probe 와 같은 값>})
```

* `visual/<visual_id>/` 안: `visual.json`, `model/<visual_id>.ply` (frame comment 있음), `trainer_input/` (§5.3),
  `trainer/` (upstream `result_dir`: `cfg.yml`, `stats/`), `log/train.log`. upstream `trainer/ply/` 의 PLY 는 comment
  가 없다. 그래서 `model/<visual_id>.ply` 를 라벨해 다시 읽은 뒤 **`trainer/ply/` 를 지운다** (§5.3 7). 이름을 바꾸어
  남기는 것 (`.raw` 등) 은 허용하지 않는다. metric 소비자는 확장자를 보지 않고 파일 내용을 PLY 로 읽기 때문이다
  (`eval/geometry/evaluate.py:140-145`; 리뷰 probe: `.ply.raw` 로 바꾼 comment 없는 PLY 를 `eval sections` 가 exit 0,
  `mean A = 2.689 m²` 로, `dataset centerline-extract` 가 exit 0, `length=17.7 m` 로 받았다 [ran]). upstream 의
  checkpoint (`trainer/ckpts/*.pt`) 는 PLY 가 아니라서 `read_ply` 가 읽지 못한다 [inferred]. 남길지는 디스크 크기의
  문제이고 V1 이 §12.2 에 적는다.
* **쓰지 않는 키.** 이름이 `_m`·`_m2`·`_m3` 로 끝나는 키, 값이 `"m"` 인 `unit`, extent·span·length·area·volume·
  distance 키는 쓰지 않는다. `trainer/stats/` 의 PSNR·SSIM·LPIPS 같은 이미지 지표는 record 에 옮기지 않는다
  (화질 수치이지 정확도가 아니다. 옮기면 claim 처럼 읽힌다).
* `trainer.profile.sources` 는 값마다 출처를 적는다 (§5.7). `data_factor` 4 는 `simple_trainer.py:57`, 2 는
  `gsplat:examples/benchmarks/basic.sh:1-12`, 1 은 축소 없음 (#4) 이다. 새 숫자는 없다.
* `trainer.interpreter.route` 의 값은 `"same_interpreter"` 하나다 (#2 (d): V1 의 같은 interpreter 실행 그대로). 다른
  경로를 더하려면 계약 개정이다 (**PO 확인**, §13.4 F6).
* `crop_intrinsics_drift` 는 360 에서 `CropRecord` 의 K 와 `cameras.bin` 의 K 를 나란히 적을 뿐이다. 임계값이
  없으므로 거부하지 않는다 (#9 (2026-12-16) 는 임계값을 정하지 않았다. 임계값은 계약 개정으로만 생긴다).
* `sfm.rig_frames` 는 360 에서 COLMAP 이 SfM `sparse/0` 에 쓴 `frames.txt` 의 frame 수와 가장 큰 frame 의 이미지 수다
  (`model_converter --output_type TXT` 가 부르는 writer 가 `frames.txt` 를 쓴다, `colmap:src/colmap/exe/model.cc:651-652`;
  `colmap:src/colmap/scene/reconstruction.cc:1022-1029` [read]). frame 수가 이미지 수와 같고 크기가 1 이면 rig 제약이
  걸리지 않은 것이다 (§2.1 A4). `check_sfm` 의 digest 밖이므로 기록만 하고 판정에 쓰지 않는다. video·image_set 이거나
  `frames.txt` 가 없으면 (대체 SfM) null 이다.
* 원본 경로: 기존 provenance 는 입력 경로를 그대로 기록한다 (`ingest/video/build.py:474`; §14 끝 범위 밖 발견).
  `VisualRunRecord` 는 작업 폴더 밖의 경로를 새로 기록하지 않는다. 입력은 id·digest 로 부르고, 자기 파일은
  `visual/<visual_id>/` 기준 상대 경로로 적는다. 한국어 Windows 경로가 record 에 새로 들어가지 않게 하려는 것이다.
  그래서:
  * `ExtractionRecord.argv` 는 옮기지 않는다. 그 argv 에는 `-i <원본 절대 경로>` 와 출력 절대 경로가 들어 있다
    (`ingest/video/frames.py:24-30`; `ingest/video/build.py:170,188`). method·real_execution·fps 만 옮긴다.
  * `trainer.argv` 는 자리표시자로 바꿔 적는다: argv[0] → `"<python>"`, trainer 파일 → `"<upstream_trainer>"`
    (sha256 은 따로), `--data_dir` 값 → `"trainer_input"`, `--result_dir` 값 → `"trainer"` (둘 다 `visual/<id>/` 기준).
  * Phase 3 record (`frameset.json` 의 `extraction.argv`, `sfm.json` 의 `commands`) 와 upstream 의 `trainer/cfg.yml` 은
    절대 경로를 그대로 담는다. 시각용 문이 만든 단계에서는 그 경로가 `.partial` 디렉터리를 가리키고, rename 뒤에는
    없는 경로다. 그 값은 실행 기록일 뿐이고 어떤 코드도 그 경로를 다시 읽지 않는다. Phase 3 형식은 바꾸지 않는다.

**write-once.** `visual/<visual_id>.partial/` 에 모든 것을 쓴다. 모델을 라벨해 다시 읽고 (§5.3) `visual.json` 을
**마지막에** 쓴 뒤 `visual/<visual_id>/` 로 rename 한다. 대상이 이미 있으면 거부한다. rename 이 실패하면 (Windows
에서 다른 프로세스가 그 아래 파일을 열고 있을 때 등) `ContractError` (2) 이고 `.partial` 은 남는다 (AD-10 의 유일한
예외. 다음 `visual run` 이 잠금을 잡은 뒤 지운다). 재시도 횟수를 만들지 않는다.

학습이 실패하면 exit 2 다. 처리된 거부·실패에서는 기존 규칙대로 `.partial` 을 지운다 (AD-10; 지시서 §4 V3 "반쯤
쓴 출력은 … 남지 않는다"). 지우기 전에 `log/train.log` 를 `visual/<visual_id>.failed.log` (파일 하나) 로 복사하고
CLI 출력에 마지막 줄들을 보인다. 이 파일은 결과가 아니다: `check_visual` 과 런처의 목록은 `visual.json` 이 있는
디렉터리만 본다 (#31 **PO 확인됨 (2026-12-16)**). crash·강제 종료로 남은 `.partial` 은 다음 `visual run` 이 잠금을 잡은 뒤 지우고
(§4.1) 그 사실을 출력한다.

**`check_visual(dir)`** (library, V1): `.partial` 거부 → `visual.json` load (strict) → `model/` 파일의 sha256·크기·frame
comment·Gaussian property (`load_gaussians`, Phase 8 §5.4.1) → `trainer_input/sparse/0/*.bin` sha256 → 트리 전체를 걸어
다니며 첫 바이트가 `ply` + 줄바꿈인 파일을 확장자와 상관없이 찾고, 그 모두가 `comment minegs frame=SFM_INTERNAL` 을
가지는지 확인한다. viewer·export·런처가 모두 이것을 부른다.

### 4.3 `VisualExportRecord` (schema 1.0, `export/<export_id>/visual_export.json`, 결정 — #17 (2026-12-16))

기존 `ExportRecord` 1.0 은 `run: ExportRun` 과 `dataset` 이 필수다 (`viz/export.py:96-97`). 그래서 run·dataset 이
없는 시각용 export 를 거짓 없이 표현할 수 없다. `frame`·`unit` 은 Literal 이 아니라 기본값이 `"LOCAL_METRIC"`·`"m"`
인 `str` 이다 (`viz/export.py:99-100`; validator 없음) [read]. 결정 (#17) 은 별도 record 다. 그러면 시각용 export 가 어떤
`export.json` 경로 (`verify_export`, Phase 8 의 소비자) 에도 들어가지 않고, `run` 을 선택 필드로 푸는 개정도 필요 없다.
`ExportRecord.frame` 이 제약 없는 문자열이라는 것은 범위 밖 발견이다 (§14 끝).

```
schema_version "1.0", export_id, created_at,
purpose: "distribution only; visual (NOT METRIC, SFM_INTERNAL, arbitrary scale); its .ply carries the
          SFM_INTERNAL frame comment, which minegs evaluation refuses",
metric: false, frame: "SFM_INTERNAL", unit: "arbitrary",              (모두 Literal)
visual: {visual_id, visual_json_sha256, model_sha256, model_size_bytes, gaussian_count, sh_degree,
         frameset_id, sfm_id},
up_axis: {applied: bool, rotation: 3x3 | null (applied 일 때 visual.json 의 값), method},
transforms_applied: [] | ["display_up_axis_rotation"],
files: [{path, format: ply|splat|spz, format_version, sha256, size_bytes, gaussian_count, encoding {...},
         losses [...], roundtrip {...}, ply_header_comment: "minegs frame=SFM_INTERNAL" | null}],
compatibility: {…: "NOT_VERIFIED"}, claims: [],
provenance: stamp(parameters, parents=[visual_id],
                  assets=[source_asset(model), source_asset(visual.json)] (`visual/<id>/` 기준 상대 경로),
                  tools={"ffmpeg": <§5.9 와 같은 `ffmpeg -version` 첫 줄>})
```

* `purpose` 는 사실만 적는다. Phase 8 의 "minegs evaluation never reads exports" 류 문장은 쓰지 않는다: Phase 8
  `.ply` export 는 `eval sections` 가 exit 0 으로 받았다 (§2.3 2).
* provenance 는 `VisualRunRecord` 와 같은 규칙이다. `source_asset(path, rel_to)` (`core/provenance.py:91-94`) 에
  `visual/<id>/` 를 넘겨 상대 경로만 적는다 (§4.2 원본 경로). `stamp()` 는 ffmpeg 를 다시 probe 하므로 (§5.9) 시각용 문의
  `ffmpeg -version` 첫 줄을 `tools` 로 넘긴다. 그 probe 가 값을 얻지 못하면 넘기지 않는다 (`_cli_version` 도 None 이라
  key 가 생기지 않는다).
* 형식별 writer·decoder·양자화는 Phase 8 §5.4 의 함수를 그대로 부른다. 그러나 그 함수가 돌려주는 파일별 dict 와 거부
  문구에는 길이 단위가 들어 있다: `roundtrip.per_attribute_max_abs_error` 의 키 `position_m` (`viz/export.py:226,243,280`),
  `.spz` 의 loss note `"position 1/4096 m, …"` (`viz/export.py:307`), `.spz` 범위 거부의 "±2048 m of the
  LOCAL_METRIC origin" (`viz/export.py:376`; `viz/formats/spz.py:119`) [read]. 그대로 옮기면 §5.2 (키 꼬리 `_m$`, 단위
  토큰 `m`) 를 어긴다. 단위만 `scene unit` 으로 바꿔 숫자를 남기는 것도 §5.2 "숫자 표시" 와 지시서 §1 ("시각용 결과에
  길이·면적·부피 숫자를 표시하지 않는다") 에 어긋난다. 그래서 시각용 wrapper 가 바꾼다. (1) 파일별 dict 를
  `VisualExportRecord.files` 에 옮길 때 길이 값인 오차 (`position_m`, `.splat` 의 `scale`) 는 옮기지 않는다. 이미 있는
  boolean (`position_and_scale_exact` `viz/export.py:243`, `position_within_quantum` `viz/export.py:310`) 과 차원 없는
  오차 (alpha·colour·rotation·SH·log scale) 만 옮긴다. `.spz` 의 quantisation note (`viz/export.py:307`) 에서는
  position 항목을 빼고 나머지 step 만 적는다. (2) `.spz` 범위는 Phase 8 과 같은 함수 (`spz.positions_out_of_range`,
  `viz/formats/spz.py:108`) 로 writer 보다 **먼저** 검사하고, 개수 말고는 숫자·단위·frame 이 없는 자기 문구
  ("<N> Gaussian(s) lie outside the .spz fixed-point position range; nothing was written …") 로 거부한다. 같은 입력이면 writer 안의
  검사 (`spz.py:119`) 에는 닿지 않는다. Phase 8 의 writer·문구와 `export.json` 바이트는 바뀌지 않는다 (V-T35). 뺀 키와 바꾼
  문구의 정확한 목록은 V2 가 §12.2 에 적는다. V-T7 이 `visual_export.json` 전체를, V-T34 가 `.spz` 범위 거부
  문구를 검사한다.
* `.ply` 의 header 에는 `comment minegs frame=SFM_INTERNAL` 을 넣는다 (#14 (i), §14 R4). 이것은 Phase 8 §5.4.2 의
  canonical header (comment 없음) 와 다르다. 이유는 comment 가 없으면 `UNKNOWN` 으로 읽혀 base 에서는 eval 에 들어가기
  때문이다 (§2.3 E3b). #14 (ii') (§14 R15·R16) 뒤에는 comment 없는 3DGS PLY 도 raw PLY diagnostic 경로가 거부하지만,
  파일에 frame 을 적는 것은 (i) 의 몫이고 둘은 서로를 대신하지 않는다. 외부 도구가 comment 를 받는지는 NOT VERIFIED
  다 (Phase 8 §2 Q15).
* `--apply-up-axis` 이면 위치·회전을 회전한다. SH band 회전은 Phase 8 §13 #1 이 미룬 일과 같은 일이므로, V2 는 SH
  degree 0 이 아닌 모델에서 `--apply-up-axis` 를 거부한다 (#29, 2026-12-16). SH 회전 구현은 따로 결정한다.
* `minegs viz verify-export DIR` 는 `visual_export.json` 도 받는다 (additive, §14 R5). 한 디렉터리에 record 파일은
  정확히 하나다. `export.json` 과 `visual_export.json` 이 둘 다 있으면 `ContractError` (2) 다. 검사는 Phase 8 과 같이
  파일 hash·크기·decode·개수다. `roundtrip` 값은 다시 계산하지 않으므로 (Phase 8 도 그렇다, `viz/export.py:460-498`)
  길이 값 오차 키를 옮기지 않아도 비교 규칙은 같다.
* 입력은 Phase 8 §5.1 로 바인딩된 run 이 아니라 `check_visual` 을 통과한 `visual/<id>/` 다 (§14 R14).

### 4.4 시각용 `SceneDescription` (`viz view-visual --describe OUT.json` 일 때만)

Phase 8 §4.2 의 양식을 따르되 두 곳이 다르다 (§14 R12). `dataset {dataset_id, dataset_hash}` 대신
`visual {visual_id, visual_json_sha256}` 를 담고, `display {frame: "SFM_INTERNAL", unit: "arbitrary", metric: false,
up_axis_rotation, applied: true}` 다. `banners ["NOT METRIC — arbitrary scale", …]`, `layers [gaussians, cameras,
sparse_points]` 를 담는다. `sparse_points` 는 SfM `points3D` 이고, Phase 8 §5.3.3 은 측정용 장면에서 그것을 그리지
않는다 (§14 R13). metric 전용 layer (centerline·scrubber·단면·히트맵·거리) 는 없다. 런처의 in-process 장면과 CLI 의
동치는 이 파일로 확인한다 (AD-17).

### 4.5 `docs/PHASE9_ACCEPTANCE.md` (V4, 사람이 PR 로 채운다)

지시서 §7.2 의 기록 양식이다. 실행 경로는 #2 (d) WSL2 안 native 다 (2026-12-16, §2.4). 날짜, 입력 파일 sha256, 카메라
기종·설정 (Theta 이면 `@mod`·`@swr`·상하 보정 여부, 모르면 "unknown"), 실행 환경 (Windows 판, WSL 버전, Linux 배포판),
환경 점검 화면의 버전, 단계별 시간, COLMAP 등록 이미지 수/전체·점 수, viewer screenshot, Theta preset 확인 (수평선,
좌우 반전), 취소 확인, trainer 가 COLMAP 모델을 읽었는지 (WSL2 는 Linux 라서 §2.4 A10 은 해당 없다. 실제로 읽었는지만
적는다) 를 적는다. 감사가 닫지 못한 것도 여기서 기록한다:
* **Windows 브라우저에서 런처에 닿았는지.** `minegs gui` 는 WSL2 안의 127.0.0.1 에 bind 한다 (AD-12). Windows
  브라우저가 `http://127.0.0.1:<port>` 나 `http://localhost:<port>` 로 런처를 열었는지와 그때의 WSL 네트워크 방식
  (mirrored·NAT) 을 적는다. mirrored mode 의 localhost 공유는 [web] 이고 NAT 기본 방식의 127.0.0.1 전달은 [inferred]
  다 (§2.4 (d)). 주소는 정확히 `http://localhost:<port>` 나 `http://127.0.0.1:<port>` 이고 port 는 런처의 port
  그대로다. 다른 port 로 옮기는 port proxy 나 다른 host 이름으로 열면 page 의 Origin 이 달라 런처가 websocket 을 1008
  로 닫는다 (AD-12 (b)). 그래서 page 가 열렸는지와, 열렸지만 websocket 이 닫혀 화면이 연결되지 않았는지를 따로 적는다.
  닿지 않으면 그 사실을 적고 멈춘다. 런처의 bind 주소는 바꾸지 않는다 (AD-12, 지시서 §6 S8).
* **설치 버전** (§13.3 O-17: [web] 사실은 이 기록이 확인한다). Windows NVIDIA driver, WSL 안의 CUDA Toolkit
  (`nvcc --version`), torch (`torch.__version__`·`torch.version.cuda`), gsplat (`importlib.metadata.version("gsplat")`.
  정확히 `1.5.3` 이어야 하고 `+pt…` 꼬리표는 release wheel 이다, W1a), fused-ssim, numpy (2 미만, W6), COLMAP
  (`colmap -h` banner, 고정 4.0.4, #10), ffmpeg (`ffmpeg -version` 첫 줄), Python. 환경 점검 화면의 값과 함께 적는다.
* 작업 폴더와 입력 파일의 위치 (WSL 파일 시스템 `~/…` 인지 `/mnt/<drive>/…` 인지) 와 단계별 시간. `/mnt` 경로의 속도는
  [inferred] 다 (§2.4 (d)).
* 로그 패널을 연 채로 단계를 취소하고, 또 끝까지 돌렸을 때 `.partial` → 최종 이름 rename 이 성공하는지 (§5.8).
  작업 폴더가 `/mnt/<drive>/…` 이면 Windows 쪽 프로그램 (백신·동기화) 이 rename 을 막았는지도 적는다 [inferred].
* 취소 뒤 자식이 남지 않았는지: WSL2 안에서 `ps` 로 python·colmap·ffmpeg 이 남지 않았는지 본다 (POSIX 경로, AD-16).
* Theta 파일에 spherical v1 uuid·`udta/RMKN`·GPano 가 남아 있는지 (§5.5 의 `projection_evidence` 값).
* 프로파일별 VRAM 최대값과 쓴 `data_factor` (§5.7, #4).
* (native Windows 에서 돈 실행이 있을 때만) `.venv` redirector 아래에서 취소했을 때 job 의 active process 가 0 인지,
  작업 관리자에 python·colmap·ffmpeg 이 남지 않는지 (§2.8 P8, AD-16), 자식의 job 자기 할당이 exit 2 로 끝난 적이 없는지
  (런처가 먼저 할당한 경우 포함, AD-16 의 `IsProcessInJob` 확인), 설치한 CUDA Toolkit·Visual Studio (MSVC) 의 버전
  (§2.4 W18). #2 (d) 의 PO 실행은 이 항목을 채우지 않는다. 채워지기 전에는 Windows 분기 (#30) 는 확인되지 않은 채다.
* screenshot 은 PR 에 첨부하거나 sha256 으로 인용한다. 원본 파일은 commit 하지 않는다 (§1).

### 4.6 쓰지 않는 것

시각용 경로는 다음을 쓰지 않는다: `manifest.json`, dataset, `run.json`·`RunRecord`, `registration.json`,
`surface.json`, `section_id` 키, `export.json`·`ExportRecord`, `phase2_report.json`, golden-gate report, 어떤 status·
validation 필드. 런처는 상태 파일을 쓰지 않는다. 쓰는 것은 자기가 부른 CLI 명령의 산출물뿐이다 (AD-14). record·모델·
trainer 입력·log 밖에 시각용 문이 더하는 파일은 내용 없는 `.minegs-write.lock` (§4.1) 과 처리된 학습 실패의
`visual/<id>.failed.log` (§4.2) 뿐이다. 둘 다 상태나 결과로 읽히지 않는다.

## 5. 규칙

### 5.1 시각용·측정용 분리 (모든 입구)

시각용 결과가 측정 경로로 새면 축척 없는 숫자가 미터로 보고된다 (지시서 §5.1). 그래서 입구마다 규칙과 테스트를 둔다.

1. **이름.** 시각용 트리에는 AD-1·§4.6 의 이름이 없다. 측정 경로의 구조 거부는 이 사실에 기댄다. V-T8 이 `visual run`
   뒤의 작업 폴더 전체를 걸어 다니며 확인한다.
2. **PLY 라벨.** 시각용 문이 쓰는 모든 PLY (`model/`·시각용 `.ply` export) 에는 `comment minegs frame=SFM_INTERNAL` 이
   있다. 그래서 eval 은 `cannot evaluate a cloud in frame SFM_INTERNAL` (E2a·E3a) 로 거부한다. comment 없는 PLY 는
   확장자와 상관없이 트리에 남기지 않는다: upstream `trainer/ply/` 는 라벨한 뒤 지우고, 이름을 바꾸어 남기지 않는다
   (§4.2). `check_visual` 이 파일 내용 (첫 바이트 `ply`) 으로 찾아 확인한다. 이 규칙 (#14 (i)) 이 막는 것은 minegs 가
   쓴 파일이다.
   * **2a. comment 없는 3DGS PLY** (#14 (ii'), 결정 2026-12-16, §14 R15·R16, V1). raw PLY 를 읽는 diagnostic 경로
     (`eval geometry --diagnostic`·`eval sections`·`dataset centerline-extract`) 는 frame 이 `UNKNOWN` (frame comment
     없음) 이면서 3DGS property `f_dc_0`·`opacity`·`scale_0`·`rot_0` 가운데 **하나라도** 가진 PLY 를 거부한다 (exit 2,
     `ContractError`). 그런 파일은 스캐너 점군이 아니라 학습된 Gaussian 이다 [inferred]. 그래서 minegs 밖에서 frame
     comment 를 잃은 시각용 모델, upstream 의 comment 없는 PLY, Phase 8 `.ply` export 의 diagnostic 입력이 여기서
     멈춘다. 3DGS property 가 없는 `UNKNOWN` PLY (스캐너 점군) 의 기존 동작 (`LOCAL_METRIC` 가정 note, centerline 의
     `TLS_GLOBAL`) 은 그대로다. 판정은 `read_ply` 가 남기는 vertex property 이름 (`PointCloud.extra` 의 key,
     `core/pointcloud.py:55`) 으로 한다. 거부 문구는 `PLY has no frame comment` 와 찾은 property 이름을 담고
     `assuming LOCAL_METRIC` 은 담지 않는다. 정확한 문장은 V1 이 §12.2 에 적는다. "하나라도" 는 이 문서의 해석이다
     (#14 는 네 이름을 적었을 뿐이고, 기존 `PointCloud.is_gaussian_cloud` 는 `opacity`·`scale_0` 둘 다를 본다,
     `core/pointcloud.py:136-137`) (**PO 확인**, §13.4 F3).
     `eval volume`·`eval change` 는 PLY 를 읽지 않는다. 그 입력은 section JSON (`SectionRecord` 나 bare `SectionSeries`,
     `eval/sections/models.py:177`) 이고 `evaluate.py` 의 `to_tls` 를 지나지 않는다 (`cli/eval_cmd.py:436-438,611-612`)
     [read]. raw PLY 를 diagnostic 으로 받아 `SectionRecord` 를 만드는 곳은 `eval sections` 하나다
     (`cli/eval_cmd.py:338-341`). 다른 생산자인 e2e 는 검증된 surface (`e2e/stages.py:847-848`, `diagnostic=False`) 와
     `TLS_GLOBAL` reference (`:860-868`) 만 받는다 [read]. `eval sections` 가 시각용 PLY 를 2 와 2a 로 거부하므로 E4a·E5a
     의 입력 (E3b 의 record) 은 V1 뒤에는 시각용 모델에서 만들어지지 않는다. 시각용 run 은 V1 부터만 있고 (ii') 도
     V1 에 들어가므로 그 전에 만들어진 시각용 record 도 없다.
   * **2b. reference 자리** (O-18, PO 결정 2026-12-16, merge 전, §14 R20, V1). 비교 기준 cloud 를 받는 두 자리,
     `eval geometry --tls-ply` (`evaluate_geometry` 의 `tls_ply`) 와 `eval register --reference-ply` (`register_sfm` 의
     `reference_ply`) 는 reference 의 frame 이 `SFM_INTERNAL` 이거나, `UNKNOWN` 이면서 3DGS property 를 가지면 (2a 와
     같은 판정: `f_dc_0`·`opacity`·`scale_0`·`rot_0` 가운데 하나라도, §13.4 F3) 거부한다 (exit 2). `eval geometry` 는
     `--diagnostic` 에서도 거부하고, `eval register` 는 `--diagnostic` option 이 없으므로 (`cli/eval_cmd.py:143-170`)
     언제나 거부한다. 문구의 바탕은 frame 마다 다르다. `SFM_INTERNAL` 은 rmf 문구 (`require_metric_frame`, `core/frames.py:50-55`,
     `FrameError`; #15·R9 와 같다) 이고, 3DGS property 를 가진 `UNKNOWN` 은 2a 의 문구 (`ContractError`,
     `PLY has no frame comment` 와 찾은 property 이름, `assuming LOCAL_METRIC` 없음) 에 reference 라는 말과 그 경로를
     더한 것이다. 둘 다 `run_guarded` 가 2 로 바꾼다 (`cli/_common.py:53-55`). 정확한 문장은 V1 이 §12.2 에 적는다.
     * `eval geometry` 에서 이 판정의 자리는 기존 `TLS_GLOBAL` 판정 (`eval/geometry/evaluate.py:198-213`) 의
       `--diagnostic` 갈래다: `:211-212` (`if not diagnostic: raise ContractError(wrong_frame)`) 뒤에서, 이 두 종류에는
       `:213` 의 `notes.append(wrong_frame)` 대신 거부한다. 그래서 판정은 PRED 쪽 검사 (`:168-196`: protocol gate,
       `resolve_prediction`, `to_tls` 와 2a) 를 지난 뒤이고, `--diagnostic` 이 없을 때의 동작과 문구는 base 그대로다
       (`wrong_frame`, `ContractError`, 2). 4 와 #12 (a) 대로 기존 문구를 바꾸지 않는다. 그 문구는 "pass --diagnostic for
       non-claim numbers" 로 끝나므로 (`:209`) 이 두 종류에는 R20 뒤에도 거부되는 `--diagnostic` 을 안내하게 된다. PRED
       쪽도 같다: `SURFACE_REQUIRED` (`:38-43`) 는 2a 로 거부될 3DGS PLY 에도 `--diagnostic` 을 안내한다.
     * `eval register` 의 판정은 `--reference-ply` 로 읽은 cloud 에, 그 `read_ply` (`eval/register/run.py:167-168`) 바로
       뒤에 한다. 진단 (`:179-185`) 과 출력 (`:211-245`) 전이다. `--reference-ply` 가 없을 때 대신 쓰는 ICP target
       (`:169-170`) 은 이미 `TLS_GLOBAL` 만 받는다 (`:128-134`).
     * 거부는 출력 전이다. `eval geometry` 는 `--out` 파일 (`cli/eval_cmd.py:271`) 을, `eval register` 는 출력
       디렉터리와 `registration.json` (`eval/register/run.py:211-245`) 을 쓰지 않는다.
     * 그 밖의 reference (`TLS_GLOBAL`, `LOCAL_METRIC`, 3DGS property 가 없는 `UNKNOWN`, 그 밖의 frame 문자열) 의 판정은
       base 그대로다. `eval geometry` 는 `TLS_GLOBAL` 이 아니면 `--diagnostic` 일 때 note 를 남기고 계속하고 아니면
       거부한다 (`eval/geometry/evaluate.py:211-213`). `eval register` 는 frame 을 보지 않는다. 그래서 `--diagnostic` 에서
       `LOCAL_METRIC` reference 를 받는 기존 테스트 (`tests/test_depth_render.py:556-583`, 특히 `:576-583`) 는 고치지
       않고 그대로 통과한다 (§14 R20). base 에서 `LOCAL_METRIC`·`SOURCE` 라벨 reference 는 `eval geometry --diagnostic`
       에서 note 와 함께 exit 0 이고, `eval register` 에서 exit 0 이며 `registration.json` 의 `diagnostics` 가 같은 좌표의
       `TLS_GLOBAL` reference 와 같다 [ran]. V-T62·V-T63 이 그것을 그대로 단언한다.
     * e2e 는 같은 함수를 부른다. phase3 의 INGEST stage 는 config 의 `tls_reference_ply` 를 `register_sfm` 의
       `reference_ply` 로 넘기므로 (`e2e/phase3.py:217-227`) 같은 거부를 받는다. 그러나 phase3 의 DATASET stage 는 같은
       파일을 golden gate 에 넘기고 (`e2e/phase3.py:362-364`) 그 gate 는 `TLS_GLOBAL` 만 받으므로
       (`dataset/golden_gate_sfm.py:173-179`), DATASET stage 까지 도는 e2e 에서는 이런 reference 가 base 에서도
       거부되었다. R20 은 그 거부를 INGEST stage, `registration.json` 을 쓰기 전으로 앞당긴다. `--through ingest`
       (`cli/e2e_cmd.py:40`) 로 INGEST 에서 멈추면 base 는 그 reference 로 `registration.json` 을 썼고, R20 뒤에는
       거부된다 (사용자 동작의 변경). 기하 stage 는 `diagnostic=False` 로 부르므로
       (`e2e/stages.py:763`) 이미 `TLS_GLOBAL` reference 만 받고, 위 첫 항목대로 그 문구도 바뀌지 않는다 [read].
     * 우회 option 은 없다 (5, AD-3). 문구의 바탕, 판정의 자리 (`eval geometry` 의 `--diagnostic` 갈래), ICP target,
       그 밖의 frame 의 읽기는 이 문서의 해석이다 (**PO 확인**, §13.4 F15).
3. **record 의 strict schema.** `visual.json`·`visual_export.json` 은 `extra="forbid"` 다. manifest·`E2EConfig`·
   `SectionSeries` 로 잘못 읽히면 pydantic 오류로 거부된다 (E7·E13b·E4). 이 성질은 우연이므로 테스트로 고정한다.
4. **기대 문구.** 지시서 §5.1 은 eval geometry·volume·sections 에 "require_metric_frame 문구" 를 기대한다. HEAD
   에서 그 문구가 나오는 곳은 E9b 하나다 (§2.3). #12 (a) (결정 2026-12-16) 에 따라 입구마다 **HEAD 의 기존 문구
   조각**을 기대값으로 쓴다. 기존 문구를 바꾸지 않는다. 새로 더하는 거부는 #15 (rmf 문구), #14 (ii') (2a), O-18 (2b)
   셋이다. 표:

| 지시서 §5.1 입구 | 시각용 입력 | 기대 (exit 2 + 문구 조각) | §2.3 |
|---|---|---|---|
| `dataset from-sfm` (RegistrationRecord 없이) | SfM 작업 디렉터리 | `not a registration artifact (no registration.json)` | E1 |
| `eval geometry` (`--diagnostic` 없음) | `visual/<id>/` 디렉터리 | `requires a surface artifact` (`SURFACE_REQUIRED`, `eval/geometry/evaluate.py:38-43,138-139`) | E2 |
| `eval geometry --diagnostic`·`eval sections` | `visual/<id>/` 디렉터리 | `not a surface artifact` (`eval/geometry/evaluate.py:140-141`; `eval sections` 는 언제나 diagnostic 으로 푼다, `cli/eval_cmd.py:338`) | E2·E3 |
| `eval geometry --diagnostic`·`eval sections` | `visual/<id>/model/<id>.ply` | `cannot evaluate a cloud in frame SFM_INTERNAL` (#12 (a)) | E2a·E3a |
| `eval geometry --diagnostic`·`eval sections` | frame comment 를 지운 시각용 모델 PLY (3DGS property 있음) | `PLY has no frame comment` + property 이름 (#14 (ii'), 2a) | E2b·E3b |
| `eval volume` | `visual.json` | `not a section artifact` | E4 |
| `eval change` | `visual.json` | `not a section artifact` | E5 |
| `eval volume --diagnostic`·`eval change` | 시각용 PLY 에서 자른 section record | 만들어지지 않는다: `eval sections` 가 위 두 행으로 거부한다 (2a 끝) | E4a·E5a |
| `eval change-pair` | spec 의 `dataset_dir` = 시각용 트리 | `build_config_verified (U)` 와 `no manifest.json` | E6 |
| `e2e run`·`e2e status`·`e2e report` | `visual/<id>/` | `not found` / `no workflow there` | E7·E7a |
| `dataset golden-gate` | `visual/<id>/` | `no manifest.json` | E8 |
| 측정용 `viz view` | DATASET 자리 / `--run` / `--tls` | `no manifest.json` / `no run.json` / rmf 문구 | E9·E9a·E9b |
| 측정용 `viz export` | RUN 자리 | `no run.json` | E10 |
| `dataset centerline-extract` (지시서 목록 밖) | 시각용 모델 PLY | rmf 문구 (#15, `require_metric_frame` 를 이 명령에 더한다) | E11 |
| `dataset centerline-extract` | frame comment 를 지운 시각용 모델 PLY (3DGS property 있음) | `PLY has no frame comment` + property 이름 (#14 (ii'), 2a) | E11 |
| `eval geometry --diagnostic --tls-ply` (reference 자리) | reference = 시각용 모델 PLY (`SFM_INTERNAL`) | rmf 문구 (O-18, 2b; V-T62) | E2d |
| `eval geometry --diagnostic --tls-ply` (reference 자리) | reference = frame comment 를 지운 시각용 모델 PLY (3DGS property 있음) | `PLY has no frame comment` + property 이름 (O-18, 2b; V-T62) | E2d |
| `eval geometry --tls-ply` (reference 자리, `--diagnostic` 없음) | reference = 위 두 행의 PLY | `not TLS_GLOBAL` (base 의 `wrong_frame`, `eval/geometry/evaluate.py:205-212`. 바뀌지 않는다, 2b; V-T62) | E2d |
| `eval register --reference-ply` (reference 자리) | reference = 시각용 모델 PLY (`SFM_INTERNAL`) | rmf 문구 (O-18, 2b; V-T63) | E14a |
| `eval register --reference-ply` (reference 자리) | reference = frame comment 를 지운 시각용 모델 PLY (3DGS property 있음) | `PLY has no frame comment` + property 이름 (O-18, 2b; V-T63) | E14a |
| 시각용 viewer 문구·export record | — | 단위·길이 숫자 없음 (§5.2) | — |

   **reference 자리** (2b). 위 표의 `--tls-ply`·`--reference-ply` 다섯 행은 PRED·입력 자리가 아니라 비교 기준 자리다.
   base 에서는 `eval geometry --diagnostic` 과 `eval register` 가 시각용 PLY 를 reference 로 거부하지 않는다 (§2.3
   E2d·E14a). `--diagnostic` 없는 `eval geometry` 는 base 에서도 `TLS_GLOBAL` 이 아닌 reference 를 거부하고 그 문구는
   바뀌지 않는다 (2b). O-18 결정 (PO, 2026-12-16, merge 전) 에 따라 V1 이 거부를 더하고 (§14 R20) V-T62·V-T63 이
   덮는다. 그 테스트가 생기기 전에는 §11 의 "refused by every metric consumer" 가 이 자리를 덮지 않는다 (§11).

5. **우회 없음.** 위 어떤 명령에도 시각용 입력을 받는 option·환경 변수·config 키를 만들지 않는다 (AD-3). 시각용
   명령도 metric 산출물을 받지 않는다. `viz view-visual` 에 dataset·run·manifest 를 주면 거부한다 (§7).

### 5.2 단위와 숫자 (시각용 문자열 guard)

* **대상.** 시각용 문자열 전부다: `VisualRunRecord`·`VisualExportRecord` 의 키와 minegs 가 만든 문자열 값, 시각용
  `SceneDescription` 의 모든 문자열, 런처 화면의 고정 문구, `visual`·`view-visual`·`export-visual`·`gui` 의
  `--help`. 입력에서 그대로 옮긴 값 (id·경로·`source_name`·`pano_convention.source`) 은 Phase 8 §5.3.4 처럼
  `verbatim` 으로 따로 담고 검사하지 않는다.
* **패턴** (대소문자 무시). 숫자 뒤의 길이·면적·부피 단위: `\d\s*(mm|cm|km|m)\b`, `\d\s*(m²|m³|m\^?[23])`,
  `\b(metre|meter)s?\b`. 단독 단위 토큰: `\bm(²|³)?\b`. 키 꼬리: `_m$`·`_m2$`·`_m3$`. 측정 어휘: `\bmetric\b`,
  `\baccurate\b`·`\baccuracy\b`, `\bvalidat(e|ed|es|ion)\b`, `\bmeasur(e|ed|es|ement|ing)\b`, 한국어 `측정됨`·
  `정확`·`검증됨`. 정확한 정규식은 V2 가 이 목록에서 시작해 §12.2 에 적는다. 목록을 줄이려면 PO 확인이 필요하다.
* **whitelist.** 고정 상수만 예외다: `NOT_METRIC_BANNER = "NOT METRIC — arbitrary scale"`, record 의 `purpose`
  상수, `metric: false` 키 이름. 상수는 `viz/wording.py` 에만 둔다 (Phase 8 §5.3.4 의 방식).
* **측정용 문자열에는 걸지 않는다.** 측정용 viewer 는 단위를 정상적으로 쓴다 (`viz/viser_adapter.py:156-162,282`;
  `cli/viz.py:31`). 이 guard 를 거기 걸면 Phase 8 T1–T45 가 깨진다 (S9).
* 시각용 문자열은 Phase 8 의 기존 guard (`viz/wording.py:16-20`, change·merge·validat* 등) 도 그대로 통과해야
  한다 (지시서 §4 V2).
* **숫자 표시.** 시각용 화면과 파일에는 길이·면적·부피 숫자가 없다. 보이는 숫자는 개수 (Gaussian·카메라·점·
  이미지), 시간, exit code, 프로파일의 step 수와 data_factor 뿐이다.

### 5.3 trainer 입력 디렉터리 (`trainer_input/`)

1. **입력은 둘 다 받는다.** frame set 디렉터리와 SfM 디렉터리를 받는다 (§2.1 A1). 결속 확인은 `dataset from-sfm` 과
   같다 (`dataset/from_sfm.py:181-197`): `check_frameset`, `check_sfm(rec_sfm, sfm_dir, images_sha256=rec_fs.images_sha256)`,
   `rec_sfm.frameset_id == rec_fs.frameset_id`.
2. **SfM 모델 검사** (학습 전, 아무것도 쓰기 전).
   * `sparse/` 아래 모델 디렉터리 (binary `cameras.bin` 이나 text `cameras.txt` 가 있는 `sparse/<i>`) 가 정확히 하나여야
     한다. 둘 이상이면 거부한다. Phase 3 의 `enumerate_components` 는 TXT 디렉터리만 세므로 실제 COLMAP 의 여러
     component 를 보지 못할 것이다 (§13.3 O-11). 시각용 문은 직접 센다. Phase 3 코드는 바꾸지 않는다.
   * `points3D` 가 0 개면 거부한다 (§2.1 A13).
   * camera model id 가 0–5 밖이면 거부한다 (§2.1 A3).
   * fx/fy·K drift 는 기록만 한다 (§4.2). 임계값을 만들지 않는다.
3. `images/` = `FrameSetRecord.images` 의 파일만이다. `_link_or_copy` (`train/staging.py:87-94`) 로 hardlink 하고, 안
   되면 복사한다. 하위 폴더 구조 (`<view>/…`) 는 그대로다. 이미지 부분집합은 만들지 않는다. 만들면 `points3D` track
   이 없는 이미지를 가리켜 Parser 가 `KeyError` 를 낸다 (`gsplat:examples/datasets/colmap.py:207-212`).
4. `sparse/0/{cameras,images,points3D}.bin` 은 **언제나 TXT 모델에서 새로 쓴다.** `check_sfm` 이 digest 로 확인하는 것은
   TXT 셋뿐이다 (`SPARSE_FILES`, `ingest/video/sfm/models.py:40,109-111,131-150`). 그런데 trainer 의 fork 는 `.bin` 이
   있으면 그것을 먼저 읽는다 (`pycolmap-fork:pycolmap/scene_manager.py:86-92,127-131,217-221`). 실제 COLMAP 의
   `sparse/0` 에는 `.bin` 이 남아 있으므로 (`ingest/video/sfm/colmap_global.py:40-51`, 삭제 코드 없음) 그것을 복사하면
   trainer 가 어떤 record digest 도 덮지 않는 바이트로 학습한다. 그래서 `check_sfm` 을 통과한 TXT 모델을
   `colmap_io.read_model` → `write_model_binary` (`ingest/common/colmap_io.py:278,392`; Phase 4 staging 과 같은 방식,
   `train/staging.py:330-331`) 로 쓰고, `read_model_binary` (`colmap_io.py:446`) 로 다시 읽어 TXT 모델과 같은지
   확인한다. COLMAP 이 쓴 `.bin` 은 복사하지 않는다. 실제 COLMAP 과 CI 의 대체 SfM (TXT 만) 이 같은 코드 경로를 지난다.
   `trainer_input.sparse_source` 는 언제나 `"converted_from_txt"` 이고, `sparse_txt_model_sha256` (=
   `SfmRecord.model_sha256`) 와 쓴 파일의 digest (`sparse_bin_sha256`) 를 남긴다. `rigs.bin`·`frames.bin`·`*.txt` 는
   넣지 않는다 (fork 가 읽지 않는다, §2.1 A2).
5. `data_factor` 는 입력 종류의 허용 집합에서 온다 (#4, §5.7): video360 은 1, video·image_set 은 4 (기본) 나 2 다.
   `data_factor > 1` 이면 `stage_downscaled` (`train/staging.py:101-155`) 를 그대로 부르고 그 반환값을
   `trainer_input.downscale` 에 적는다. 모드는 셋이다.
   * 모든 이미지가 `.png`: minegs 가 PIL bicubic 으로 `images_<f>/` 를 쓴다 (`"minegs_png"`).
   * 모든 이미지가 `.jpg` (대소문자 무시): `images_<f>/` 에는 원본을 link 하고, 축소는 upstream 이 학습 중에
     `trainer_input/images_<f>_png/` 로 쓴다 (`"upstream_resize_from_jpg"`; `train/staging.py:108-124`;
     `gsplat:examples/datasets/colmap.py:193-197`). 정렬 순서가 짝짓기와 같은지는 `stage_downscaled` 가 먼저 확인한다
     (`train/staging.py:111-116`). 학습 뒤 `images_<f>_png/` 의 상대 경로 집합도 `images/` 와 (확장자를 `.png` 로
     바꾸어) 같은지 확인하고, 다르면 결과를 쓰지 않는다.
   * 그 밖 (`.jpeg`, 섞인 확장자): `stage_downscaled` 의 `ContractError` (2) 다 (`train/staging.py:125-130`). 사진 폴더
     입력에서 생길 수 있으므로 §7 에 적는다. `data_factor` 1 (video360) 이면 이 제약이 없다. image_set 은 #4 에 따라
     언제나 2 이상이므로, `.jpeg` 나 섞인 확장자의 사진 폴더는 언제나 이 거부에 걸린다.
   쓴 뒤 `images/` 와 `images_<f>/` 의 상대 경로 집합이 정확히 같은지 확인하고, 다르면 거부한다 (§2.1 A8). 카메라
   크기가 factor 로 나누어떨어지지 않으면 거부한다 (`train/staging.py:305-320`).
6. trainer argv 는 `GsplatBackend.build_command` 로 만든다. `--data_dir` 는 언제나
   `visual/<id>.partial/trainer_input` 이다. SfM 디렉터리나 frame set 디렉터리를 `--data_dir` 로 넘기지 않는다.
   `--disable_viewer`·`--no-normalize_world_space` 는 `build_command` 가 넣고 (`train/backends/gsplat.py:428-429`),
   `--save_ply`·`ply_steps` 는 시각용 프로파일의 `backend_args` 가 넣는다 (`:445-451`). 시각용 프로파일 (`preview`·`full`)
   은 `minegs/visual/profiles/` 에 둔다. `train/profiles/` 에 두지 않으므로 측정용 `train run --profile` 이 그 이름을
   찾지 못한다. `data_factor` 는 프로파일과 상관없으므로 (#4, §5.7) 시각용 프로파일 YAML 에는 적지 않는다.
   `build_command` 는 argv 의 `--data_factor` (`train/backends/gsplat.py:424-425`) 와 `cfg.yml` 비교의 기대값 (`:490`) 을
   둘 다 `profile.data_factor` 에서 만들고, `Profile.data_factor` 의 기본값은 1 이다 (`train/profiles/__init__.py:28`).
   그래서 시각용 문은 `build_command` 를 부르기 전에 프로파일 객체의 `data_factor` 를 `--data-factor` 로 고른 값으로 둔다
   (V-T61 이 argv 와 record 를 본다). `build_command` 의 argv[0] 은 문자 그대로 `"python"` 이다
   (`train/backends/gsplat.py:482`). Windows 의 CreateProcess 는 이름을 부모 실행 파일의 디렉터리에서 먼저 찾으므로
   venv 안에서는 venv 밖 interpreter 가 잡힐 수 있다 (https://bugs.python.org/issue42041 [web]). 그래서 시각용 문은
   argv[0] 을 같은 interpreter 의 절대 경로 (`sys.executable`, #2 (d)) 로 **바꾸고**, env 에 `CUDA_VISIBLE_DEVICES` 를 GPU
   하나로 둔다. 기존
   LocalRunner 와 같은 이유다 (`train/runner/local.py:256-259`): 보이는 GPU 가 둘 이상이면 gsplat 은 rank 를 spawn 하고
   모든 interface 에 rendezvous port 를 bind 한다 (`gsplat:gsplat/distributed.py:260-266,331-336`). 바꾼 argv 와 env 는
   §4.2 의 자리표시자 규칙으로 record 에 남는다.
7. 학습 뒤 `cfg.yml` 을 `read_trainer_config` 로 읽어 요청과 비교한다. 다르면 거부한다 (Phase 4 규칙, ARCHITECTURE
   §14 2026-10). 그다음 최종 PLY 를 `load_gaussians` 로 읽고, comment 를 넣어 `model/<id>.ply` 로 다시 쓰고, 다시
   읽어 frame 이 `SFM_INTERNAL` 인지 확인한다. 그 뒤 `trainer/ply/` 를 지운다 (§4.2). 지우지 못하면 `ContractError`
   (2) 이고 결과를 쓰지 않는다.
8. trainer 의 위치: native 는 `MINEGS_GSPLAT_TRAINER` (`train/backends/gsplat.py:71`) 를 쓴다. trainer interpreter 는
   `sys.executable` 하나다 (#2 (d), 2026-12-16). 별도 venv 의 interpreter 를 지정하는 방법은 만들지 않는다 (필요하면
   계약 개정). trainer 파일 sha256 이 고정값과 다르면 거부한다. CI 의 대체 trainer 는 **Python 에서 executor 주입으로만**
   쓰고 `real_training_execution: false` 로 남는다 (AD-9). CLI 에 대체를 여는 flag·환경 변수는 없다 (Phase 3 선례,
   `docs/PHASE3_CONTRACT.md:801`).
9. CUDA 가 없으면 (`torch.cuda.is_available()` 가 False) 아무것도 쓰기 전에 `NoGpuError` (exit 2, #26) 다. 기존
   LocalRunner 와 같다 (`train/runner/local.py:173-178`). 이 확인은 native trainer 실행의 전제조건이다. 그래서 Python 에서
   trainer executor 를 주입한 실행 (§5.3 8) 에서는 하지 않는다. trainer 파일 sha256 확인을 주입에서 하지 않는 것 (§7) 과
   같은 규칙이다. CLI 에는 주입이 없으므로 CLI 는 언제나 확인한다. 주입한 실행도 `execution.torch_cuda_available` 에는
   실제로 probe 한 값을 적고, `real_training_execution` 은 false 다 (AD-9). 그래서 CPU runner 의 §9 (a)·(b)·(d) 가
   monkeypatch 없이 돈다. V-T23 은 주입 없는 경로를 시험한다.

### 5.4 시각용 SfM 설정 (#9)

* **결정 (2026-12-16, #9 추천 승인).** video·image_set 은 `SfMOptions(camera_model="SIMPLE_PINHOLE")` 다 (global
  mapper, sequential matcher 는 Phase 3 기본 그대로). 합성 영상에서 f = 699.6 (정답 700) 으로 수렴했고, PINHOLE 은
  0 점이나 fy 3261 이었다 (§2.1 A13). video360 은 `SfMOptions(fix_intrinsics=True,
  extra={"GlobalMapper.skip_retriangulation": "1"})` 다. 4.0.0 에서 확인된 유일한 crop K 고정 방법이다 (§2.1.1 A).
  고정 버전은 4.0.4 다 (#10). V1 은 4.0.4 에서 이 옵션 없이도 K 가 고정되는지 시험해 §12.2 에 적는다. 결과와 상관없이
  옵션은 그대로 쓴다 (바꾸려면 계약 개정). 어느 경우든 시각용 문의 검사 (§5.3 2) 가 점 0 개를 거부한다.
* 초안의 결정 전 기본값 (video·image_set 은 `SfMOptions()` (PINHOLE), video360 은 `SfMOptions(fix_intrinsics=True)`)
  은 쓰지 않는다.
* Phase 3 코드는 바꾸지 않는다. 값은 `run_sfm` 의 인자이고 `SfmRecord.options` 에 기록된다
  (`ingest/video/sfm/run.py:187-197`). 결과는 정상 `SfmRecord` 이므로 기존 측정 문 (`eval register`) 의 판정과
  무관하다.
* COLMAP 의 GPU 사용은 `visual run --sfm-cpu` (→ `SfMOptions.use_gpu=False`) 로 끈다. 이 option 은 COLMAP 에만
  적용되고 학습과 무관하다 (이름이 `--no-gpu` 가 아닌 이유). `use_gpu=True` 는 CPU COLMAP 에서 SIFT extractor 생성이
  실패한다 (`colmap:src/colmap/feature/sift.cc:752-757`) [read]. banner 는 CUDA 만 말하고 (`colmap:src/colmap/util/
  version.cc.in:67-72` [read]; CPU 빌드의 출력은 §2.5 C3 [ran]), GPU SIFT 는 OpenGL 로도 켜진다 (`colmap:cmake/
  FindDependencies.cmake:470-475`). 그래서 런처는 banner 가 "with CUDA" **이고** 환경 점검이 CUDA device 를 찾았을
  때만 `--sfm-cpu` 를 빼고, 그 밖에는 언제나 붙인다. CUDA 빌드를 받았지만 NVIDIA GPU 가 없는 기계 (지시서의 AMD
  노트북) 도 CPU 로 돈다. OpenGL 만으로 GPU SIFT 가 되는 기계도 CPU 로 돈다: 느리지만 실패하지 않는다.
* mapper 는 global 이다. global mapper 가 없는 COLMAP 이면 실패나 명시적 거부다. incremental 로 조용히 바꾸지
  않는다 (지시서 §5.2). vocab tree·loop detection 은 쓰지 않는다 (§2.5 C4).

### 5.5 Theta preset (#5)

* **값.** `PanoConvention(az_sign=-1, el_flip=False, az_offset_deg=180.0, source=THETA_PRESET_SOURCE,
  vendor="RICOH THETA")`. `THETA_PRESET_SOURCE` 는 고정 문자열이다. 예: `"theta preset v1 (unverified;
  docs/PHASE9_CONTRACT.md §5.5)"`. 정확한 문자열은 V1 이 §12.2 에 적고, "theta preset" 과 "unverified" 를 반드시
  담는다.
* **근거.**
  * 제조사 문서는 카메라 스티칭 동영상이 equirectangular 라고 적는다
    (`theta-api-specs:theta-web-api-v2.1/options/video_stitching.md:19-20`, §2.6 T2). 사진 equirect JPEG 에는 GPano
    XMP 가 있다 (`theta-api-specs:theta-metadata/README.md:17-20`).
  * 축 정의는 셔터 쪽이 Rear 다 (`theta-api-specs:theta-metadata/README.md:91-95`, T5).
  * GPano 의 `PoseHeadingDegrees` 는 이미지 중앙의 방위다 (T5 [web]).
  * 저장소 코드의 crop 방향 probe 에서 `az_sign=-1, az_offset=180` 이면 좌우 반전이 없고 yaw 0 crop 이 이미지
    중앙이다 (T6 [ran]).
  * **"이미지 가로 중앙 = front" 를 적은 제조사 문장은 없다.** 그래서 `az_offset_deg=180` 은 추론이고, 표시는
    "unverified" 다. 시각용 SfM 에는 heading 이 의미 없다 (임의 회전). 그러므로 이 값이 틀려도 결과는 회전만
    다르다. 좌우 반전 (`az_sign`) 은 결과를 거울상으로 만든다. 그래서 PO 의 실제 파일 확인이 필요하다 (§9).
* **record.** 채운 값과 출처 문자열은 `FrameSetRecord.pano_convention` 에 그대로 남는다 (schema 변경 없음).
  `VisualRunRecord.source` 는 `camera_preset: "theta"`, `preset_status: "unverified"`, `projection_evidence` 를 적는다.
* **"unverified preset" 표시.** record (`preset_status`), 런처 화면 (preset 선택 옆 한 줄), 시각용 viewer 배너, 문서에
  모두 표시한다. 지우는 길은 하나다: PO 의 실제 Theta 파일 기록 PR (§9 사람 gate) 이 `docs/PHASE9_ACCEPTANCE.md` 에
  들어오고, 그 PR 이 이 절을 개정할 때다. 그 전에는 "Theta supported" 라고 쓰지 않는다 (§11).
* **입력 검사** (`--camera theta`).
  * `--kind video360` 일 때만 받는다.
  * 가로세로비가 2:1 이어야 한다 (equirect 의 필요조건, T1). 그렇지 않으면 거부한다. THETA X 의 2752² `_0`/`_1`
    fisheye 파일이 여기서 걸린다.
  * 2:1 만으로는 dual fisheye 를 거를 수 없다 (V/Z1 dual-fisheye 동영상도 3840×1920, T4).
  * **ffprobe 로는 반대 증거를 얻을 수 없다.** ffmpeg 6.1.1 은 spherical v1 의 네 조건이 모두 참일 때만 side data 를
    붙이므로 (T4, `ffmpeg:libavformat/mov.c:6233-6258`) dual-fisheye MP4 와 메타데이터를 잃은 equirect MP4 가 똑같이
    "없음" 이다. 그래서 시각용 문은 ffprobe 를 쓰지 않고 (새 런타임 의존성도 만들지 않는다) MP4 box 를 직접 읽는다.
    읽기만 하는 작은 box walker 로 두 곳을 본다:
    * video `trak` 의 uuid `ffcc8263-f855-4a93-8814-587a02521fdd` (Spherical Video RFC v1 XML). `Stitched`·
      `ProjectionType=equirectangular` 이면 `"spherical_v1_equirectangular"`. 그 XML 이 있는데 stitched 가 아니거나
      equirectangular 가 아니면 거부한다.
    * `moov/udta/RMKN` 의 RICOH THETA IFD `0x0001` Image Type (T4). `1` 이면 `"ricoh_image_type_equirectangular"`.
      그 밖의 값 (`2`–`6` dual·single fisheye 와 문서에 없는 값) 이면 **거부한다**. 이것이 dual fisheye 를 거르는
      유일한 증거다.
  * 사진 폴더는 JPEG 의 GPano `ProjectionType` 과 MakerNote 의 같은 Image Type 을 본다 (`"gpano_equirectangular"`).
  * 증거가 하나도 없으면 `projection_evidence: "absent"` 로 기록하고 진행한다 (#23, 결정 2026-12-16). 이 경우 dual
    fisheye 를 거르지 못한다. 앱이 내보낸 파일에 uuid·RMKN 이 남는지는 확인하지 않았다 (T4 [inferred]). PO 첫 실행이
    기록한다 (§4.5).
  * 시험: V-T25 는 테스트가 실행 중에 만든 작은 MP4 (uuid box·`udta/RMKN` box 를 넣은 것) 로 각 값을 확인한다. 실제
    THETA 파일이 아니므로 "Theta 파일 호환" 의 근거가 아니다.
* **crop 값.** Phase 3 기본값을 그대로 쓴다: yaw 8, FOV 90°, pitch 0, size 1200 (#8, `cli/ingest.py:474-478`).

### 5.6 표시용 up 축 (#3)

* 입력은 등록된 카메라의 up 벡터다. COLMAP camera 좌표의 −y 를 world 로 돌린 값이다.
* 방법 (#3 결정): 평균 up 벡터를 정규화하고, 그것을 viewer 의 +z 로 보내는 최소 회전 R (det +1) 을 구한다. 구체 방식
  (평균·robust 추정, 360 crop 을 pano 단위로 묶을지) 은 지시서 §6 이 STOP 이 아니라고 한 항목이다. V1 이 정하고
  §12.2 에 적고 테스트한다.
* **기록.** `display.up_axis_rotation` (3×3), `method`, `inputs {camera_count, mean_up}`,
  `applied_to_model_file: false`.
* **적용.** viewer 는 기본으로 적용한다 (`set_up_direction` 이나 root transform). export 는 `--apply-up-axis` 를 줄
  때만 적용하고 `VisualExportRecord.up_axis` 에 적는다. 디스크의 모델 파일은 바뀌지 않는다.
* 측정용 `LOCAL_METRIC` 의 up 축에는 손대지 않는다 (Phase 8 §13 #1 은 그대로다).
* V/Z1 카메라 스티칭 동영상은 상하 보정이 없을 수 있다 (T3). 그러면 카메라 up 이 몸체 기준이다. 추정이 그것을
  바로잡지는 않으며, 기록만 한다.

### 5.7 학습 프로파일 (#4)

값은 upstream 줄과 PO 결정 #4 (2026-12-16) 에서 온다. 새 숫자는 없다. RTX 3080 (10 GB) 에서는 어느 값도 측정되지
않았다.

| 항목 | preview | full | 출처 |
|---|---|---|---|
| preset | `default` | `default` | `gsplat:examples/simple_trainer.py:1206-1212` |
| `max_steps` | 7 000 | 30 000 | preview: upstream 의 첫 eval/save/ply step (`simple_trainer.py:82,84,88`)·문서의 "gsplat-7k" (`gsplat:docs/source/tests/eval.rst:7-20`); full: upstream 기본 (`simple_trainer.py:80`) |
| `data_factor` | 입력 종류별 (아래, #4) | 같음 | upstream 기본 4 (`simple_trainer.py:57`); upstream 벤치마크는 Mip-NeRF 360 데이터셋 (`data/360_v2`) 의 장면별 값으로 실내 2·실외 4 를 쓴다 (`gsplat:examples/benchmarks/basic.sh:1-12`); 1 은 축소 없음 (PO 결정 #4) |
| `normalize_world_space` | false | false | 저장소 adapter 규칙 (`train/backends/gsplat.py:428`), AD-4 |
| `save_ply`·`ply_steps` | true, upstream 기본 `[7_000, 30_000]` | 같음 | `simple_trainer.py:86,88` |
| 그 밖 (`sh_degree` 3, `test_every` 8, `packed` false, `steps_scaler` 1.0) | upstream 기본 | upstream 기본 | `simple_trainer.py:61,77,99-101,118-119` |

* **`data_factor` (결정 2026-12-16, #4).** 하나의 숫자를 모든 입력에 쓰지 않고 입력 종류별로 정한다. 프로파일
  (preview·full) 과 상관없다.

  | kind | 허용 값 | 기본값 (CLI 와 런처가 미리 고르는 값) |
  |---|---|---|
  | `video360` | 1 | 1 |
  | `video` | 4, 2 | 4 |
  | `image_set` | 4, 2 | 4 |

  `visual train`·`visual run` 의 `--data-factor` 로 고르고, 주지 않으면 위 기본값이다 (§6). 허용 집합 밖이면 exit 2
  다 (§7). 런처는 학습 입력 옆에 이 값을 기본값으로 보이고 (video·image_set 은 4 를 고른 채 2 를 함께 보인다) 언제나
  명시해서 넘긴다 (§15.1 L4). 기본 4 는 upstream 기본 (`simple_trainer.py:57`) 이자 초안의 결정 전 기본값이고, 2 는
  upstream 벤치마크의 다른 값이다. 이것은 PO 의 "video·image_set 2 또는 4" 를 "허용 {2, 4}, 기본 4" 로, "video360 1" 을
  "허용 {1}" 로 읽은 것이다 (**PO 확인**, §13.4 F1). 이 기본값이면 360 crop 은 1200 px, 1080p 동영상은 480 px, 4K 동영상은
  960 px 폭에서 학습된다 (아래 표).
* upstream 의 메모리 기록 (GPU 기종 표기 없음): gsplat-7k 평균 4.3 GB, gsplat-30k 평균 5.7 GB
  (`gsplat:docs/source/tests/eval.rst:7-20`). 장면별 30k 최대는 Bicycle 10.58 GB, Garden 9.88 GB 이고 실내 장면은
  2.23–3.17 GB 다 (`eval.rst:55-67`). 그래서 실외 30k 장면은 10 GB 근처다. PO 의 첫 실행이 실제 값을 기록한다.
* **`data_factor` 가 정하는 실제 학습 해상도.** upstream 벤치마크는 Mip-NeRF 360 (`SCENE_DIR=data/360_v2`) 의 장면
  이름으로 2·4 를 고르고 이유는 적지 않는다 (`basic.sh:1-12`) [read]. 장면 종류 (실내) 때문이라기보다 그 데이터셋의
  원본 해상도와 미리 축소해 둔 폴더에 맞춘 값으로 보인다 [inferred]. 그 원본 해상도 (실내 약 3.1k px, 실외 약 4.9k px
  폭) 는 일반 지식이고 읽지 않았다 [inferred]. 그렇다면 upstream 은 대략 1.2k–1.6k px 폭에서
  학습한다 [inferred]. 같은 숫자를 다른 입력에 옮기는 것은 근거가 없으므로 입력별 학습 폭을 나란히 둔다:

  | 입력 | 원래 폭 | f = 1 | f = 2 | f = 4 |
  |---|---|---|---|---|
  | 360 crop (CLI 기본 1200 px, T8) | 1200 | 1200 | 600 | 300 |
  | 1080p 동영상 | 1920 | 1920 | 960 | 480 |
  | 4K 동영상 | 3840 | 3840 | 1920 | 960 |
  | 사진 (예: 4000 px 폭) | 4000 | 4000 | 2000 | 1000 |

  f 가 작을수록 VRAM 을 더 쓴다. 10 GB 에서 어느 칸도 측정되지 않았다. PO 의 preview 실행이 VRAM 최대값을 기록한다
  (§4.5).
* `--packed` (upstream 의 "less memory" 옵션) 와 MCMC `cap_max` 는 쓰지 않는다. upstream 기본이 아니고 새
  선택이기 때문이다. 메모리가 모자라면 그 기록을 근거로 계약을 개정한다.

### 5.8 런처

**화면 다섯 단** (지시서 §3.1, 순서대로 한 페이지).
1. **환경 점검.** ffmpeg·COLMAP·CUDA·torch·gsplat (그리고 trainer 파일 고정 여부) 의 유무와 버전을 보인다. 없는
   것은 빨간색이고 설치 안내 한 줄이 붙는다. 안내는 §2.4 의 공식 링크다. CUDA 를 쓸 수 없으면 (AMD 노트북 등)
   **학습 버튼을 끄고 이유를 보인다** ("CUDA unavailable: training disabled" 와 원인 한 줄). 1.1.1 은 버튼 hint 를
   그리지 않으므로 이유는 버튼 옆 한 줄이다. 점검은 실행 경로와 같은 방식으로 도구를 찾는다. 실행 경로는 #2 (d) WSL2
   안 native 다: 점검은 WSL2 Linux 안의 같은 interpreter (`sys.executable`) 와 그 PATH 를 보고, 화면은 그 interpreter
   경로를 한 줄로 적는다.
   * (native Windows 에서 돌 때만) COLMAP 은 `colmap.exe` 로 찾아야 통과한다. `.bat`·`.cmd` 만 찾으면 거부하고
     `<dir>\bin` 을 PATH 에 두라고 안내한다 (§2.4 W9). WSL2 (Linux) 에서는 해당하지 않는다.
   * COLMAP 은 기존 하한 (`require_colmap_version()`, 4.0, `ingest/video/sfm/base.py:29,131-154`) 을 넘고
     `global_mapper` 가 `colmap help` 에 있어야 통과한다. 버전은 화면에 보이고, 고정 버전 4.0.4 (#10) 와 다르면 그
     사실을 한 줄로 적는다. 4.0.4 가 아니라는 이유로 거부하지 않는다: 시각용 문은 실제 버전을 record
     (`sfm.backend_version`) 에 남긴다. 4.0.4 를 강제하는 곳은 CI `visual-real` job 하나다 (§5.10, §9 (b)). 이것은 #10 의
     "4.0.4 고정" 을 CI 와 runbook 의 고정으로 읽은 것이다 (**PO 확인**, §13.4 F2).
   * ffmpeg 버전은 `ffmpeg -version` 첫 줄로 읽는다 (기존 `_cli_version` 은 ffmpeg 에서 틀린 값을 준다, §5.9).
   * 점검 명령은 `minegs gate preflight --gate 9 --native --out <OS 임시 파일>` 이다 (#22, #2 (d): 학습은 docker 가
     아니라 같은 interpreter 로 돈다).
   * gate 9 에서 CUDA 없음은 `info` ("CUDA unavailable: training disabled") 다. `missing` 이 아니다. 그래서 CUDA 만
     없는 기계의 CLI 보고는 ready 다. 기존 `preflight` 의 ready 규칙은 `ok`·`info` 만 받는다
     (`gates/preflight.py:32,56-57`) [read]. torch·gsplat·trainer 고정이 없으면 `missing` 이고 보고는 ready 가 아니다
     (exit 2).
   * **버튼은 보고의 ready 가 아니라 항목으로 정한다.** 프레임 추출은 ffmpeg (입력이 동영상 파일일 때만), SfM 은
     COLMAP, 학습은 CUDA·torch·gsplat·trainer 파일 고정을 본다. 그 단계의 항목이 하나라도 `ok` 가 아니면 그 버튼만
     끄고 이유를 옆에 보인다. 그래서 CUDA·torch·gsplat 이 없는 기계 (AMD 노트북) 에서도 프레임 추출·SfM 버튼은 켜져
     있다. 클릭할 때 서버가 같은 항목을 다시 확인한다 (AD-13).
   * **색.** 화면은 지시서 §3.1 대로 `ok` 가 아닌 항목을 모두 빨간색으로 그리고 설치 안내 한 줄을 붙인다. CUDA 의
     `info` 도 화면에서는 빨간색이고 "CUDA unavailable: training disabled" 를 붙인다. `info` 는 CLI 보고의 ready
     규칙에만 쓰인다.
   * 런처의 해석: 호출 직전에 `mkstemp` 로 만든 빈 `--out` 파일이 호출 뒤 비어 있지 않고 JSON 으로 읽히면, exit 0 이든 2
     이든 그 보고를 그린다 (2 는 빨간 항목이 있다는 뜻이다. `cli/gate.py:63-67` 은 JSON 을 쓴 뒤에 거부한다). 파일이
     없거나 읽히지 않거나 exit 가 0·2 가 아니면 점검 자체의 오류로 보인다.
2. **입력.** 작업 폴더, 입력 종류 (일반 영상 / 360 영상 / 사진 폴더), 파일·폴더 경로, 카메라 preset (Theta, 360 만,
   "unverified preset" 표시), 주요 값 (fps, 최대 프레임, 학습 프로파일, `data_factor`, 360 이면 nadir 각) 이다. 서버
   쪽 파일 선택 dialog 는 없다. 경로는 text 로 받고 "확인" 버튼이 §15.2 검사 결과를 보인다. "최대 프레임" 옆에는
   "앞에서부터 N 장 (균등 표본 아님)" 을 적는다 (§2.9). fps 입력란은 입력이 파일 (동영상) 일 때만 보인다 (§6).
   `data_factor` 는 입력 종류의 허용 값만 보이고 기본값을 미리 고른다 (video360 1, video·image_set 4 와 2, §5.7, #4).
   nadir 각은 선택 입력이고 기본값이 없다. 그 옆에는 그 값이 기본 crop 에서 가리는 비율을 적는다 (#8, §2.6 T9).
3. **단계.** 프레임 추출·선별 → SfM → 학습 → 보기/export. 단계마다 상태를 보인다: 대기·실행 중·완료·실패 (exit
   code)·미완료 (잔여물)·손상 (최종 이름인데 record 가 유효하지 않음, 사람이 할 일을 함께 보인다). 실행한 명령 줄과
   걸린 시간도 보인다. 완료된 단계는 다시 돌리지 않고 이어 간다 (AD-14).
   단계의 record 가 `real_*_execution: false` 이면 "대체 실행" 으로 보인다 (AD-9).
4. **로그.** 마지막 N 줄을 실시간으로 보인다 (N 은 V3 §12.2). `add_text(multiline=True, disabled=True)` 의 값이고
   throttle 한다. 취소 버튼은 자식 트리까지 끝낸다 (AD-16).
5. **결과.** 학습이 끝나면 같은 화면에 시각용 장면 (AD-17) 과 "NOT METRIC — arbitrary scale" 배너를 올린다. export
   버튼은 `.ply`·`.splat`·`.spz` 를 만들고, 그 뒤 `verify-export` 결과를 보인다.

**실행.**
* argv 는 §15.1 의 template 그대로다. argv[0] 은 언제나 `sys.executable` (Windows 에서는 `.exe`) 이고, `.bat`·`.cmd`
  는 쓰지 않는다. 그다음 `-m minegs.cli.main` 이 온다. 모든 positional 앞에는 `--` 를 둔다 (§2.8 P12). Windows `.venv`
  에서 `sys.executable` 은 redirector 이므로 진짜 minegs 는 손자다 (§2.8 P8). 그래서 job 할당은 자식이 스스로 한다
  (AD-16).
* subprocess 설정: `shell=False`, `stdin=DEVNULL`, `stdout=PIPE`, `stderr=STDOUT`, `encoding="utf-8"`,
  `errors="replace"`. env 는 상속 + `PYTHONUTF8=1` + `PYTHONUNBUFFERED=1` (+ Windows 이면 `MINEGS_LAUNCHER_JOB`) 이다.
* **cwd.** 사용자 폴더가 cwd 이면 `-m` 이 그 폴더를 `sys.path` 앞에 넣는다 (그 폴더의 `json.py` 같은 파일이 import
  된다). 그래서 런처는 실행마다 OS 임시 디렉터리 아래에 새 빈 디렉터리를 만들어 (`tempfile.mkdtemp`) 자식의 cwd 로
  주고, 자식이 끝나면 지운다. `WORKDIR`·SOURCE 의 부모·런처 자신의 cwd 는 자식의 cwd 로 쓰지 않는다. 경로 인자는 모두
  절대 경로라서 (§15.2) cwd 와 무관하다. interpreter flag 로 막지 않는다: `-I` 는 `-E` 를 포함해 AD-18 의
  `PYTHONUTF8`·`PYTHONUNBUFFERED` 를 무시하고 (`python -h`, `sys.flags.ignore_environment` [ran]), `-P` 는 3.11 에서
  생겨 core job 의 3.10 에 없다 [inferred]. flag 가 필요해지면 `-X utf8 -u` 를 쓰고 §15.1 의 `PY` template 을 계약
  개정으로 바꾼다. V-T38 이 cwd 를, V-T39 가 그 cwd 에서의 ASCII 환경 동작을 시험한다 (**PO 확인**, §13.4 F9).
* 표시: 실행한 argv 를 JSON list 그대로, 그리고 사람이 읽는 한 줄 (Windows 는 `subprocess.list2cmdline`, POSIX 는
  `shlex.join`) 로 보인다. 표시 문자열은 절대 실행에 쓰지 않는다.
* 로그 패널은 자식의 stdout 과 그 단계가 실행 중에 쓰는 로그 파일 (`sfm.partial/sfm.log`,
  `visual/<id>.partial/log/train.log`) 의 tail 을 보인다. 읽기 전용이고 `errors="replace"` 로 읽는다. **런처는
  `.partial` 아래 파일의 handle 을 쥐고 있지 않는다**: poll 마다 열고, 끝에서 정한 바이트만 읽고, 닫는다. Windows 는
  열린 handle 이 있는 디렉터리의 rename 을 거부할 수 있기 때문이다 [inferred, Windows 에서 실행하지 않음]. 그래도
  rename 이 실패하면 (백신 검사 등) 그 단계는 `ContractError` (2) 이고 `.partial` 이 남는다 (§4.2). 재시도 횟수를
  만들지 않는다. PO 의 실행 (WSL2, `/mnt/<drive>` 작업 폴더 포함) 에서의 동작은 PO 첫 실행이 기록한다 (§4.5).

**상태와 재개.** 런처를 다시 켜고 작업 폴더만 주면 record 로 어디까지 됐는지 보인다. 런처는 상태 파일을 쓰지
않는다 (AD-14). `.partial` 은 "미완료 (잔여물)" 로 보인다. frameset·SfM·학습 단계의 것은 다음 실행이 잠금을 잡은 뒤
정리하고 (§4.2), `export/*.partial` 은 자동으로 지우지 않는다 (AD-10).

**범위** (#7 (a), 결정 2026-12-16). 시각용 경로와 작업 폴더의 기존 `visual/<id>/` 열기·export·verify 다. 측정용
run 의 view·export 는 CLI 로 둔다. E57·e2e·RunPod 탭은 없다.

### 5.9 텍스트 I/O 와 도구 버전

* AD-18 의 규칙을 새 코드 전부에 적용한다. 정적 검사 (`tests/test_text_encoding.py:30,54-92`) 는 `minegs/` 패키지 전체를
  걸어 다니므로 새 모듈에도 그대로 걸린다.
* 한국어 Windows (cp949 console) 에서 런처 로그가 깨지거나 죽지 않아야 한다. 자식은 `PYTHONUTF8=1` 로 UTF-8 을
  쓰고, 부모는 `errors="replace"` 로 읽는다 (§2.8 P11). viser 의 시작 출력은 cp949·ascii 에서 ASCII 상자로 바뀌어
  죽지 않는다 [ran]. #2 (d) 에서 런처와 자식은 WSL2 Linux 에서 돌고 Windows 브라우저가 화면을 그린다. 이 규칙은 native
  Windows 실행에도 그대로 둔다. 실제 동작은 PO 첫 실행이 기록한다.
* **ffmpeg 버전** (#20). 기존 `_cli_version("ffmpeg")` 는 `"Hyper fast Audio and Video encoder"` 를 기록한다
  (`core/provenance.py:207-226`, §2.9). 이 함수는 공유 코드라서 고치면 모든 record 의 `tool_versions` 바이트가
  바뀐다. 결정 (2026-12-16, #20 추천 승인): 시각용 문이 `ffmpeg -version` 첫 줄을 따로 읽어 `VisualRunRecord.source.ffmpeg_version_probe`
  에 적고, "학습 시점에 읽음" 이라고 표시한다. `stamp()` 는 부를 때마다 `colmap`·`ffmpeg`·`pdal`·`rclone` 을 probe 하고
  `tools` 인자로 그 값을 덮는다 (`core/provenance.py:182-187`). 그래서 `VisualRunRecord` 의 `stamp` 에는
  `tools={"ffmpeg": <같은 첫 줄>, …}` 를 넘긴다. 그러지 않으면 `provenance.tool_versions.ffmpeg` 에 다시
  `"Hyper fast Audio and Video encoder"` 가 들어간다 (이 세션에서 `_cli_version('ffmpeg')` 를 실행해 그 값을 봤다 [ran]).
  `FrameSetRecord` 는 바꾸지 않는다 (그 안의 값은 틀린 채로 남는다, 범위 밖 발견). `_cli_version` 수정은 Phase 9 밖의
  작은 PR 로 한다 (#20).
* **fps.** 입력이 동영상 파일이면 `visual run` 과 런처는 `--fps` 를 항상 명시해서 넘긴다. 기본값은 Phase 3 의 추출
  기본값 2.0 (`ingest/video/frames.py:15`) 이다. 그래서 `ExtractionRecord.fps` 가 실제 실행값과 같다 (§2.9). 입력이
  디렉터리 (사진 폴더, 360 파노라마 폴더) 이면 추출이 없고 Phase 3 은 fps 를 기록하지 않는다
  (`ingest/video/build.py:154-156,413-422`: `ExtractionRecord(method="none")`, `fps` 는 기본값 `None`,
  `ingest/video/models.py:105`). 그래서 `visual run` 은 디렉터리 입력에 `--fps` 를 받지 않고 (exit 2), 런처는 넘기지
  않는다.

### 5.10 CI

* **marker.** 새 marker `visual_real` 을 `pyproject.toml` 에 등록한다. core job 의 명령은
  `pytest -m "not viz and not visual_real"` 로, visual-real job 은 `MINEGS_REQUIRE_VISUAL_REAL=1 pytest -m visual_real`
  로 바꾼다. 지시서 §5.4 의 개발자 명령 `pytest -m "not viz"` 도 COLMAP 없는 기계에서 정직해야 한다. 그래서 conftest 는
  marker 식이 `visual_real` 을 긍정으로 부르지 않으면 `visual_real` 항목을 **deselect** 한다 (`config.hook.pytest_deselected`,
  요약에 "deselected" 로 센다). skip 이 아니다. `-m visual_real` 로 부르면 도구가 없을 때 그 테스트는 실패한다
  (`MINEGS_REQUIRE_VISUAL_REAL=1` 이면 collection 에서 먼저 실패한다). 기존 `runpod_live` 의 skip 방식
  (`tests/conftest.py:25-40`) 은 바꾸지 않는다. 테스트 수 비교는 "not viz and not visual_real" 수와 visual_real 수를
  따로 적는다.
* **core job** (기존, 3.10–3.12). 시각용 문의 단위·negative 테스트를 여기서 돌린다 (§8). trainer·SfM·추출의 대체는
  pytest 안에서 library API 에 executor 를 주입하는 것뿐이다 (`tests/fake_upstream/` 선례). 그 record 는
  `real_*_execution: false` 다. Phase 3·Phase 8 테스트는 바뀌지 않는다.
* **viz job** (기존, `MINEGS_REQUIRE_VIZ=1`, `-m viz`). 런처의 실제 viser 127.0.0.1 smoke (§8 V-T44–V-T46, V-T58) 와
  시각용 viewer smoke 를 더한다. core job 에는 viser 가 없으므로 (`.github/workflows/ci.yml:28-30`) 실제 viser handle 을
  쓰는 테스트는 모두 여기 둔다.
* **visual-real job** (새로 만든다, V1). 실제 ffmpeg 와 실제 COLMAP CLI (CPU) 로 합성 영상에 `visual run … --stop-after
  sfm` 을 CLI 로 돌리고, 같은 작업 폴더의 학습 단계는 library 로 trainer 만 대체해 잇는다 (§9 (b)). marker
  `visual_real`. conftest hook 으로 `MINEGS_REQUIRE_VISUAL_REAL=1` 인데 도구가 없거나 COLMAP 이 고정 버전 4.0.4 (#10)
  보다 낮거나 `global_mapper` 가 없으면 collection 을 실패시킨다. **skip 이 아니다** (지시서 §1, §5.2). 버전이 4.0.4 와
  같은지는 테스트가 단언한다 (§9 (b) 2).
  * ffmpeg: apt (runner 에 있으면 그대로) 이고, 버전을 log 와 record 에 남긴다.
  * COLMAP ≥ 4.0: **runner 의 apt 로는 불가능하다** (24.04 는 3.9.1, 26.04 는 3.12.x; §2.5 C1·C2). 이것은 S5 다
    (§13.3 O-2). 결정 (2026-12-16, #10·#11): COLMAP **4.0.4** 의 CPU 소스 빌드 + install prefix 캐시다. COLMAP
    install.rst 의 apt 목록 그대로 (`openimageio-tools`·`libglew-dev` 포함), `-DGUI_ENABLED=OFF
    -DCUDA_ENABLED=OFF -DOPENGL_ENABLED=OFF -DTESTS_ENABLED=OFF` 로 빌드한다. install prefix 는 버전 key (4.0.4)
    로 캐시하고, apt 는 매번 돈다. 감사가 잰 것은 4.0.0 빌드다: 4 vCPU 에서 약 17 분 (캐시 없음) 이었다 (§2.5 C3).
    4.0.4 의 빌드 시간과 apt 목록은 V1 이 처음 돌려 §12.2 에 적는다 (4.0.0 과 비슷할 것이다 [inferred]).
  * job 은 `colmap -h` banner 와 mapper 를 log 에 남긴다. record 에서도 같은 값을 단언한다 (§9).
* **dockerfiles job** (기존 hadolint) 은 바꾸지 않는다. #2 가 (d) 로 정해졌으므로 이미지 빌드는 Phase 9 범위 밖이다
  (`Dockerfile.gpu` 의 OpenImageIO 문제는 issue #32).
* 테스트 수는 줄지 않는다. Phase 9 테스트에는 skip·xfail·`importorskip` 이 없다 (지시서 §1).
* **데이터 파일 검사.** 각 PR 의 diff 에 영상·프레임·PLY·splat·spz·screenshot·COLMAP DB 확장자 (`.mp4 .mov .insv .jpg
  .jpeg .png .ply .splat .spz .e57 .db`) 의 새 파일이 없는지 확인하고 결과를 PR 본문에 적는다 (지시서 §7.1). 저장소에
  이미 있는 파일 (문서 그림 등) 은 대상이 아니다.

## 6. CLI 와 exit code

```
minegs visual train FRAMESET_DIR SFM_DIR OUT_ROOT --profile {preview,full}
    [--data-factor {1,2,4}]                                                         (V1, #19, #4)
minegs visual run SOURCE WORKDIR --kind {video,video360,image_set} [--camera theta]
    [--fps F] [--max-frames N] [--nadir-el-deg X] [--profile {preview,full}]
    [--data-factor {1,2,4}] [--sfm-cpu] [--stop-after {frameset,sfm,train}]             (V1, #18, #4)
minegs viz view-visual VISUAL_DIR [--port P] [--describe OUT.json] [--no-up-axis]       (V2)
minegs viz export-visual VISUAL_DIR --format {ply,splat,spz} [--format ...]
    [--spz-version {4,3}] [--apply-up-axis] [--out-root DIR]                            (V2, #16)
minegs viz verify-export EXPORT_DIR                                (기존, V2 에서 시각용 record 도 받음)
minegs gate preflight --gate 9 [--native] [--out FILE]                   (V3, 새 gate key 9, #22)
minegs gui [--port P] [--workdir DIR]                                                   (V3)
```

* **`visual train`.** 학습 문 하나다. `OUT_ROOT/<visual_id>/` 를 write-once 로 쓴다 (§4.2). frame set 과 SfM 을 둘 다
  받는다 (§5.3 1). 지시서의 `visual train <sfm_dir> <out>` 과 다르다. `SfmRecord` 에 frame set 경로가 없기 때문이다
  (§2.1 A1). 결정은 #19 이고 **PO 확인됨 (2026-12-16)** 이다.
* **`--data-factor`** (#4, §5.7). kind 별 허용 집합 (video360 {1}, video·image_set {4, 2}) 의 값만 받고, 주지 않으면
  kind 의 기본값 (video360 1, video·image_set 4) 이다. kind 는 `visual run` 은 `--kind`, `visual train` 은
  `FrameSetRecord.kind` 에서 온다. 허용 집합 밖이면 아무것도 쓰기 전에 exit 2 다. 쓴 값은 `trainer.profile.data_factor`·
  `trainer_input.data_factor` 에 남는다 (§4.2).
* **`visual run`.** frameset → SfM → train 을 이어서 부른다. 배치는 §4.1 이다. 실행 내내 `WORKDIR` 의 OS 잠금을 잡는다
  (§4.1). 잡지 못하면 아무것도 하지 않고 2 다.
  * **단계 판정** (AD-14). 단계마다 넷 중 하나다.
    * 완료: 최종 이름의 디렉터리가 있고, record 가 검사기를 통과하고, 아래 비교가 같다 → 건너뛴다.
    * 다름: 완료이지만 비교가 다르다 → `ContractError` (2). 다른 입력·설정은 다른 작업 폴더를 쓴다.
    * 손상: 최종 이름의 디렉터리가 있는데 record 가 없거나 잘렸거나 검사기를 통과하지 못한다 → `ContractError` (2).
      그 디렉터리 경로와 "옮기거나 지운 뒤 다시 실행" 을 출력한다. 자동으로 지우지 않는다 (Phase 3 CLI 를 이 폴더에
      직접 돌렸거나 손으로 고친 경우다).
    * 없음 또는 `.partial` 만 있음 → `.partial` 을 지우고 (잠금을 잡았으므로 주인은 죽었다) 그 단계를 돌린다.
  * **비교** (입력 종류에 따라 다르다).
    * 공통: kind, max_frames, preset 값 (`pano_convention`), nadir, SfM 옵션 가운데 결과를 바꾸는 것 (`camera_model`·
      `fix_intrinsics`·`camera_params`·`matcher`·`extra`). SfM 단계는 `frameset_id`·`images_sha256` 결속도 본다
      (§5.3 1).
    * 실행만 바꾸는 옵션은 비교하지 않는다: `use_gpu` (`--sfm-cpu`). 환경 점검이 L3 와 L4 사이에 바뀌어도 끝난 SfM 이
      거부되지 않는다. `SfmRecord.options` 에는 그대로 남는다 (`ingest/video/sfm/run.py:187-197`).
    * 동영상 파일: `FrameSetRecord.source_sha256` 와 원본 파일의 sha256, `extraction.fps` 와 `--fps`.
    * 디렉터리 (사진 폴더, 360 파노라마 폴더): Phase 3 record 에는 원본 digest 가 없다 (`source_sha256 = None`,
      `ingest/video/build.py:460-461`). 그래서 시각용 문이 **원본 tree digest** 를 정의한다: `find_images(SOURCE)`
      (`ingest/video/build.py:65`) 의 상대 경로 (POSIX 구분자) 와 각 파일 sha256 을 정렬해 hash 한 값이다. frameset 단계의
      비교는 같은 digest 를 `frameset/frames/` 에 대해 계산해 맞춘다. Phase 3 은 디렉터리 입력을 상대 경로 그대로
      `frames/` 에 바이트 복사한다 (`ingest/video/build.py:413-417`). 두 값이 다르거나 `frames/` 가 없으면 2 다.
      `VisualRunRecord.source.source_tree_sha256` 에 같은 값을 적는다. `--fps` 는 받지 않는다 (§5.9).
    * 학습 단계: 같은 `sfm_id`, 같은 프로파일 이름, 같은 `data_factor` 로 `check_visual` 을 통과한 `visual/<id>/` 가 있으면
      완료다 (여럿이면 가장 최근 `created_at`). 다시 누르면 건너뛴다. 같은 설정으로 새로 학습하려면 그 디렉터리를 옮긴다.
      `data_factor` 만 다르면 새 `visual/<id>/` 를 쓴다 (프로파일이 다를 때와 같다).
      `visual train` 을 직접 부르면 건너뛰지 않고 언제나 새 `visual_id` 를 쓴다.
  * frameset·SfM 은 Phase 3 의 `build_frameset`·`run_sfm` 을 바꾸지 않고 부른다. `<stage>.partial/` 에서 만든 뒤 rename
    한다 (AD-10). `FrameSetRecord` 의 `images_dir`·`masks_dir` 와 `SfmRecord.model_dir` 은 상대 경로라서
    (`ingest/video/models.py:163-165`; `ingest/video/sfm/models.py:84,97-102`) rename 뒤에도 맞다.
    `ExtractionRecord.argv` 와 `SfmRecord.commands` 의 절대 경로는 `.partial` 을 가리킨 채 남는다. 실행 기록일 뿐이고
    어떤 코드도 그 경로를 읽지 않는다 (§4.2).
  * `--stop-after` 는 런처가 단계별로 부르고 취소할 수 있게 한다 (§15.1).
  * `--profile` 은 train 단계까지 갈 때 필수다.
  * `--nadir-el-deg` 는 video360 에서만 받는다. Phase 3 CLI 는 다른 kind 에서 이 값을 조용히 무시하지만, 시각용
    문은 거부한다 (§2.9).
  * `--fps` 는 SOURCE 가 파일일 때만 받는다. 안 주면 Phase 3 기본값 2.0 을 **명시해서** 넘긴다 (§5.9). SOURCE 가
    디렉터리인데 `--fps` 를 주면 2 다.
  * `--sfm-cpu` 는 COLMAP 의 GPU SIFT 를 끈다. 학습과 무관하다 (§5.4).
  * SOURCE 가 디렉터리이면 SOURCE 와 `WORKDIR` 은 같지 않고 어느 쪽도 다른 쪽 안에 있지 않아야 한다 (resolve 한 값으로
    판정한다). 아니면 아무것도 쓰기 전에 2 다. `find_images` 는 하위 폴더까지 걸어 다니므로
    (`ingest/video/build.py:65-74`) SOURCE 안의 `WORKDIR` 은 두 번째 실행부터 `frameset/frames/` 까지 원본 tree digest
    에 넣어 모든 재개를 "다름" 으로 만든다.
* **`viz view-visual`.** `check_visual` 을 통과한 `visual/<id>/` 하나를 127.0.0.1 에서 보인다 (AD-12, AD-17).
  * 그리는 것: Gaussian, 카메라 frustum (클릭하면 그 프레임), sparse 점, 배너 "NOT METRIC — arbitrary scale",
    Theta 이면 "unverified preset".
  * metric 전용 layer 는 없다.
  * `--describe` 는 §4.4 를 쓰고 viser 를 import 하지 않는다 (Phase 8 AD-2 방식).
  * `--no-up-axis` 는 표시용 up 축을 끈다. 기본은 적용이다.
* **`viz export-visual`.** 형식별 파일과 `visual_export.json` 을 write-once 로 쓴다 (§4.3). 지시서는
  `viz export --visual <dir>` 라고 적었지만, 그 모양은 frozen Phase 8 §6 의 `viz export RUN_DIR --dataset DATASET_DIR`
  (둘 다 필수, `cli/viz.py:121-124`) 과 충돌한다. 그래서 별도 명령이다 (#16, **PO 확인됨 (2026-12-16)**).
* **`gate preflight --gate 9`.** 런처의 환경 점검과 같은 내용을 CLI 로 낸다 (읽기만 한다). key 9 는 기존 `GATES`
  (`gates/preflight.py:692-759`) 에 넣지 않고 따로 둔다. `preflight` 는 `--gate` 로 받은 key 를 두 곳에서 찾는다. 그래서
  바뀌지 않는 것: `GATES` 의 내용과 순서, 인자 없는 `gate preflight` 가 도는 대상 (`gates or list(GATES)`,
  `gates/preflight.py:781`), 기존 key 의 동작, 알 수 없는 key 의 거부. 기존 테스트
  (`tests/test_gate_prep.py:222-239,242-249,535-547`) 는 고치지 않고 그대로 통과해야 한다 (지시서 §6 S9). 바뀌는 것은
  `--gate 9` 를 받는 것과 `--gate` 의 help 문구 (`cli/gate.py:19`) 다. `docs/GATES.md` 에 gate 9 를 적는다 (V3). 9 는
  `GATES` 에 없으므로 그 표 행은 `tests/test_gate_prep.py:247-249` 의 비교에 들어가지 않는다 [read]. 이 구조는 해석이다
  (#22, **PO 확인됨 (2026-12-16)**). 초안이 적은 대안 (9 를 `GATES` 에 넣고 기존 테스트 두 곳을 고침) 은 쓰지 않는다.
  런처는 `--native` 를 언제나 붙인다 (#2 (d), §15.1 L1).
* **`gui`.** 127.0.0.1 만 쓴다. `--host` 는 없다. `--port` 는 Phase 8 의 `bindable_port` 규칙
  (`viz/viser_adapter.py:52-72`) 을 따른다. `--workdir` 가 없으면 화면에서 받는다. 시작할 때 `new_server` 가
  viser guard (AD-12) 를 달지 못하면 exit 4 이고, listen 전에 입력을 거부하면 (`ContractError`, PR #33 에서는
  `bindable_port` 뒤의 port 가 80 일 때, AD-12 (iii)) exit 2 다.

| exit | 경우 |
|---|---|
| 0 | 성공 (train·run·describe·export·verify·preflight, serve 와 gui 의 정상 종료) |
| 2 | `ContractError`·`FrameError`: 모든 결속·frame·schema·입력·기존 출력·설정 불일치 거부. CUDA 없음 (`NoGpuError`, #26). typer/click 사용 오류. 시각용 입력을 받은 모든 metric 소비자 (§5.1) |
| 4 | `MissingDependencyError`: ffmpeg 없음 (동영상 입력), COLMAP 없음, viser 없음·1.1.x 아님 (serve·gui), zstandard 없음 (spz v4). 런처·시각용 viewer 의 viser private-API guard 실패 (`viz/viser_guard.py` 의 `new_server`, #25). ffprobe 는 쓰지 않는다 (§5.5) |
| 3 | 쓰지 않는다. 시각용 명령은 claim 을 판정하지 않는다 |
| 1 | 버그. 모든 negative test 가 exit ≠ 1 을 단언한다 (Phase 8 선례, `docs/PHASE8_CONTRACT.md:659`) |

exit 대응은 `run_guarded` 그대로다 (`cli/_common.py:17-19,33-55`). 데이터 거부가 의존성 없음보다 먼저다 (Phase 8 AD-2 와
같은 순서). 단 도구를 실제로 불러야 하는 단계 (ffmpeg·COLMAP 실행) 는 그 단계에서 4 를 낸다. ffmpeg 가 0 이 아닌 값으로
끝나면 Phase 3 코드는 `CalledProcessError` traceback (exit 1) 을 낸다 (`ingest/video/frames.py:41` `check=True`,
`ingest/video/build.py` 에 except 없음 [read]). 시각용 문은 자기 경계에서 그것을 `ContractError` (2) 로 바꾼다. Phase 3
CLI 는 바꾸지 않는다 (범위 밖 발견).

## 7. Fail-closed 목록 (Phase 9 추가)

| 요청 | 결과 | 근거 |
|---|---|---|
| 시각용 트리·모델·record 를 §5.1 의 어떤 metric 소비자에 넣음 | exit 2, 입구별 문구 조각 | §5.1, AD-3 |
| `visual train`: frame set·SfM 의 `frameset_id` 나 `images_sha256` 불일치, `check_frameset`/`check_sfm` 실패 | `ContractError` (2) | §5.3 1 |
| SfM `sparse/` 에 모델 디렉터리가 둘 이상이거나 없음 | `ContractError` (2) | §5.3 2 |
| SfM 의 3D 점 0 개 | `ContractError` (2), 아무것도 쓰지 않음 | §2.1 A13 |
| camera model id 가 0–5 밖 | `ContractError` (2) | §2.1 A3 |
| `images_<f>/` 와 `images/` 의 상대 경로 집합이 다름, 카메라 크기가 factor 로 나누어떨어지지 않음 | `ContractError` (2) | §2.1 A8 |
| `data_factor > 1` 인데 이미지 확장자가 섞였거나 `.png`·`.jpg` 가 아님 (`.jpeg` 포함), `.jpg` 정렬 순서가 짝짓기와 다름 | `ContractError` (2), `stage_downscaled` 의 문구 (`train/staging.py:111-116,125-130`) | §5.3 5 |
| `.jpg` 모드에서 학습 뒤 upstream 이 쓴 `images_<f>_png/` 의 집합이 `images/` 와 다름 | `ContractError` (2), 결과를 쓰지 않음 | §5.3 5 |
| 쓴 `.bin` 을 다시 읽은 모델이 TXT 모델과 다름 | `ContractError` (2) | §5.3 4 |
| `trainer/ply/` 를 지우지 못함, 트리에 comment 없는 PLY (내용 기준) 가 남음 | `ContractError` (2), 결과를 쓰지 않음. `check_visual` 도 거부 | §4.2, §5.1 2 |
| trainer 파일이 고정 upstream 이 아님 (executor 주입이 아닐 때) | `ContractError` (2) | AD-9 |
| CUDA 없음 (trainer executor 주입이 아닐 때. CLI 는 언제나) | `NoGpuError` (2), 아무것도 쓰지 않음 | §5.3 9, #26 |
| trainer 실패 (exit ≠ 0), 최종 PLY 없음, `cfg.yml` 이 요청과 다름, Gaussian property 계약 위반 | `ContractError` (2). log 를 `visual/<id>.failed.log` 로 복사한 뒤 `.partial` 을 지움 | §4.2, §5.3 7 |
| `.partial` → 최종 이름 rename 실패 | `ContractError` (2), `.partial` 은 남고 결과가 아님 (AD-10 의 유일한 예외). 재시도 없음 | AD-10, §4.2, §5.8 |
| 다른 minegs 프로세스가 같은 디렉터리의 잠금을 쥐고 있음 | `ContractError` (2), 아무것도 쓰거나 지우지 않음 | §4.1 |
| 대상 `visual/<id>/` 가 이미 있음 | `ContractError` (2), 덮어쓰지 않음 | AD-10 |
| `visual run`: 작업 폴더의 frameset·SfM record 가 요청 설정과 다름 (다른 입력 포함. 디렉터리 입력은 원본 tree digest 와 `frameset/frames/` 비교) | `ContractError` (2) | §6 |
| `visual run`: 최종 이름의 단계 디렉터리 (`frameset/`·`sfm/`) 가 있는데 record 가 없거나 잘렸거나 검사를 통과하지 못함 | `ContractError` (2). 디렉터리와 사람이 할 일을 출력. 자동으로 지우지 않음 | AD-14, §6 |
| `visual run`: `.partial` 만 남은 단계 | 건너뛰지 않음. 잠금을 잡은 뒤 `.partial` 을 지우고 다시 실행 | AD-10, §4.1 |
| `visual run`: SOURCE 가 디렉터리인데 `--fps` | `ContractError` (2) | §5.9, §6 |
| `visual run`·런처: SOURCE 가 디렉터리인데 `WORKDIR` 와 같거나 둘 중 하나가 다른 쪽 안에 있음 (resolve 한 값) | `ContractError` (2), 아무것도 쓰지 않음. 런처는 실행하지 않음 | §6, §15.2 |
| `--camera theta` 인데 kind 가 video360 아님, 가로세로비가 2:1 아님, spherical v1 XML 이 stitched·equirectangular 아님, RICOH Image Type 이 1 이 아님 (dual·single fisheye), GPano `ProjectionType` 이 equirectangular 아님 | `ContractError` (2) | §5.5 |
| `--nadir-el-deg` 인데 kind 가 video360 아님 | `ContractError` (2) | §2.9 |
| ffmpeg 가 0 이 아닌 값으로 끝남 | `ContractError` (2) (Phase 3 CLI 는 exit 1) | §6 |
| COLMAP < 4.0 | `ContractError` (2) (기존, `ingest/video/sfm/base.py:131-154`) | §5.4 |
| COLMAP 에 `global_mapper` 없음 | 실패 (2). incremental 로 조용히 바꾸지 않음 | 지시서 §5.2 |
| ffmpeg·COLMAP 없음 | `MissingDependencyError` (4) | §6 |
| `viz view-visual`·`export-visual` 에 `.partial`, `visual.json` 없음, `check_visual` 실패 (모델 sha·frame comment·property) | `ContractError`/`FrameError` (2) | §4.2 |
| `viz view-visual` 에 dataset·run·export 디렉터리 | `ContractError` (2) | §5.1 5 |
| `export-visual` `--format` 없음·알 수 없음, 대상 존재, `.spz` 범위 밖 | 사용 오류·`ContractError` (2) | Phase 8 §5.4 |
| `--apply-up-axis` 인데 SH degree 0 이 아닌 모델 | `ContractError` (2) | §4.3, #29 |
| `verify-export`: `visual_export.json` sha·크기·decode 불일치, `export.json` 과 `visual_export.json` 이 둘 다 있음 | `ContractError` (2) | §4.3, §14 R5 |
| 런처: allowlist 밖 명령 | 만들 수 없다 (조립 함수에 경로가 없음). 정적 테스트 | §15.1 |
| 런처: 입력 검증 실패 (§15.2), 파생 경로 (`VISUAL_DIR`·`EXPORT_DIR`) 검증 실패 | 실행하지 않음. 이유를 화면에 | AD-13, §15.2 |
| (Windows) `MINEGS_LAUNCHER_JOB` 이 있는데 job 을 열거나 할당하지 못함 | exit 2, 아무것도 하지 않음 | AD-16 |
| 런처: CUDA 없음인데 학습 버튼 클릭 (websocket 포함) | 실행하지 않음. 이유를 화면에 | AD-13 |
| 런처: 실행 중에 다른 단계 시작 | 실행하지 않음 | AD-15 |
| 런처: 허용 Origin 밖·Origin 없음 websocket | 1008 로 닫음. 그 client 의 message 는 닫힘 전에 도착한 것도 처리하지 않음 (값·콜백 변화 없음) | AD-12, §2.7 D3 |
| 런처: `ShareUrlRequest` | 무시 (handler 없음, 첫 listen 부터 share 요청 거부, tunnel 없음), 버튼 숨김 | AD-12 |
| 런처 (`gui`)·`viz view-visual`: viser 버전이 범위 밖이거나 `new_server` (`viz/viser_guard.py`) 가 guard 를 달지 못함 (예: viser private 속성 없음) | `MissingDependencyError` (4), 시작하지 않음 (server 를 멈춘다) | AD-12, §6 |
| `dataset centerline-extract` 에 `SFM_INTERNAL` PLY | `FrameError` (2), rmf 문구 | #15, §14 R9, §2.3 E11 |
| `eval geometry --diagnostic`·`eval sections`·`dataset centerline-extract` 에 frame comment 가 없고 3DGS property (`f_dc_0`·`opacity`·`scale_0`·`rot_0` 중 하나 이상) 를 가진 PLY (comment 를 잃은 시각용 모델, upstream raw PLY, Phase 8 `.ply` export 포함) | `ContractError` (2), `PLY has no frame comment` + property 이름. 아무것도 쓰지 않음 | #14 (ii'), §5.1 2a, §14 R15·R16 |
| `eval geometry --diagnostic --tls-ply` 에 reference 가 `SFM_INTERNAL` PLY 이거나, frame comment 가 없고 3DGS property (`f_dc_0`·`opacity`·`scale_0`·`rot_0` 중 하나 이상) 를 가진 PLY | `SFM_INTERNAL` 은 `FrameError` (2) rmf 문구, 3DGS `UNKNOWN` 은 `ContractError` (2) `PLY has no frame comment` + property 이름. `--out` 파일을 쓰지 않음. `--diagnostic` 이 없으면 base 그대로 `wrong_frame` 의 `ContractError` (2) | O-18, §5.1 2b, §14 R20 |
| `eval register --reference-ply` (`--diagnostic` option 없음) 에 위와 같은 두 종류의 reference | 위와 같은 두 문구 (2). 출력 디렉터리와 `registration.json` 을 쓰지 않음 | O-18, §5.1 2b, §14 R20 |
| `visual train`·`visual run`: `--data-factor` 가 kind 의 허용 집합 밖 (video360 에 2·4, video·image_set 에 1 등) | 사용 오류 또는 `ContractError` (2), 아무것도 쓰지 않음 | #4, §5.7, §6 |

## 8. negative tests (planned)

* 모든 거부 테스트는 정확한 exit code 와 **문구 조각**을 함께 단언하고, exit 1 이 아님을 단언한다.
* "끄면" 열은 지시서 §5.5 의 확인 방법이다: 그 규칙을 지운 변종에서 테스트가 실패해야 한다. 기존 코드의 거부
  (E1–E13) 는 scratch 변종에서 그 거부 줄을 지워 확인하고 결과를 §12.5 에 적는다. 새 테스트는 부모 commit 에서
  실패함도 보인다 (ImportError 이면 그렇다고 적는다).
* V-T1–V-T11·V-T59·V-T60·V-T62·V-T63 이 지시서 §5.1 의 행을, V-T37–V-T48·V-T58 이 §5.3 을 덮는다.

| # | 테스트 | 끄면 (§5.5) | 단계 |
|---|---|---|---|
| V-T1 | `dataset from-sfm` 에 REGISTRATION = SfM 디렉터리·시각용 트리 → 2 `not a registration artifact`. FRAMESET = 시각용 트리 → 2 `not a frame set artifact` | registration load 를 지운 변종에서 진행됨 → 실패 | V1 |
| V-T2 | `eval geometry <visual/<id>/>` → 2 `requires a surface artifact`. `eval geometry --diagnostic`·`eval sections` 에 `visual/<id>/` → 2 `not a surface artifact`. 시각용 모델 PLY → 2 `cannot evaluate a cloud in frame SFM_INTERNAL` (#12 (a)). DATASET 자리 → 2 `no manifest.json` | 모델 PLY 의 frame comment 를 뺀 변종 → `eval sections` 가 #14 (ii') 문구로 거부하므로 `SFM_INTERNAL` 문구 단언이 실패한다. (ii') 까지 지운 변종 → exit 0 (m²) → 실패 | V1 |
| V-T3 | `eval volume`·`eval change` 에 `visual.json` → 2 `not a section artifact`. `eval change-pair` spec 의 `dataset_dir` = 시각용 트리 → 2 `build_config_verified` | `section_id` 키를 record 에 넣은 변종 → 실패 | V1 |
| V-T4 | `e2e run`·`status`·`report`, `dataset golden-gate` 에 시각용 트리 → 2 (각 문구) | 시각용 트리에 `manifest.json` 을 쓰는 변종 → 실패 | V1 |
| V-T5 | 측정용 `viz view` (DATASET·`--run`·`--tls`) 와 `viz export` (RUN) 에 시각용 입력 → 2 (`no manifest.json`·`no run.json`·rmf 문구) | `--tls` 경로의 `_expect_frame` 을 지운 변종 → 실패 | V2 |
| V-T6 | `dataset centerline-extract` 에 시각용 모델 PLY → 2 rmf (#15) | 새 검사를 지운 변종 → exit 0 `length=… m` → 실패 | V1 |
| V-T7 | 단위 guard (§5.2): `visual.json`·`visual_export.json`·시각용 `SceneDescription`·런처 고정 문구·네 명령 `--help` 에서 whitelist 상수 밖의 패턴이 하나도 없다. 별도로 probe 문자열 (`"1.2 m"`, `"area 3 m²"`, `"span_m"`, `"metric"`) 이 모두 걸린다 | label 에 `" m"` 를 더한 변종, record 키에 `_m` 꼬리를 붙인 변종 → 실패. (`metric: false` 생략은 패턴 검사로 잡을 수 없으므로 V-T21·V-T33·V-T34 가 키 존재로 잡는다) | V1·V2 |
| V-T8 | `visual run` 뒤 작업 폴더 전체에 `manifest.json`·`run.json`·`registration.json`·`surface.json`·`export.json` 이 없고, 어떤 JSON 에도 `section_id` 키가 없다 | 그 이름을 쓰는 변종 → 실패 | V1 |
| V-T9 | manifest 를 읽는 그 밖의 명령 (E13) 과 run.json 을 읽는 명령 (E13a) 에 시각용 트리 → 2 (parametrized) | — (기존 거부, scratch 변종으로 확인) | V1 |
| V-T10 | `dataset migrate visual.json` → 2, 파일 바이트 그대로 | — | V1 |
| V-T11 | `train command` 는 출력만 하고 (exit 0) allowlist 에 없다 (정적) | allowlist 에 넣은 변종 → 실패 | V3 |
| V-T12 | `visual train`: `frameset_id`·`images_sha256` 불일치 → 2 | 결속 검사를 지운 변종 → 실패 | V1 |
| V-T13 | trainer argv 의 `--data_dir` 가 `…/<id>.partial/trainer_input` 이고, 그 안에 `images/`·`sparse/0` 이 있다. SfM 디렉터리를 `--data_dir` 로 준 stand-in Parser 는 `images` 없음으로 실패한다 (A1 재현) | SfM 디렉터리를 넘기는 변종 → 실패 | V1 |
| V-T14 | frame set `images/` 에 `Thumbs.db`·`desktop.ini` 를 두어도 `trainer_input/images` 는 record 목록과 같다. `images_<f>/` 에 여분 파일을 주입 → 2 | 집합 비교를 지운 변종 → 실패 | V1 |
| V-T15 | 카메라 크기가 factor 로 나누어떨어지지 않음 → 2 | — | V1 |
| V-T16 | 점 0 개 binary 모델 → 2, 아무것도 쓰지 않음 | 점 검사를 지운 변종 → 실패 | V1 |
| V-T17 | `sparse/0`·`sparse/1` binary 모델 → 2 | 직접 세기를 지운 변종 (TXT 만 셈) → 실패 | V1 |
| V-T18 | camera model id 6 → 2 | — | V1 |
| V-T19 | argv 에 `default`, `--no-normalize_world_space`, `--disable_viewer`, `--save_ply` 가 있다. argv[0] 이 `"python"` 이 아니라 같은 interpreter 의 절대 경로 (`sys.executable`, #2 (d)) 다. env 의 `CUDA_VISIBLE_DEVICES` 가 GPU 하나다. record 의 argv 는 자리표시자로 바뀌어 있고 작업 폴더 밖 경로가 없다 | `--disable_viewer` 를 뺀 변종 → 실패 (upstream 이 0.0.0.0:8080 에 viewer 를 연다, §2.7 D8). argv[0] 을 바꾸지 않은 변종, `CUDA_VISIBLE_DEVICES` 를 뺀 변종 → 실패 | V1 |
| V-T20 | `model/<id>.ply` 를 `read_ply` 로 읽으면 frame 이 `SFM_INTERNAL` 이다. `visual/<id>/` 트리 전체를 걸어 다니며 첫 바이트가 `ply` + 줄바꿈인 파일을 확장자와 상관없이 찾으면, 그 모두가 `comment minegs frame=SFM_INTERNAL` 을 가진다. `trainer/ply/` 가 없다. comment 없는 PLY 를 `trainer/ply/x.ply.raw` 로 심은 트리는 `check_visual` 이 2 로 거부한다 | 라벨링을 건너뛴 변종 → `read_ply` 의 frame 단언이 실패하고, V-T2 의 `eval sections` 는 #14 (ii') 문구로 거부해 `SFM_INTERNAL` 문구 단언이 실패한다. `trainer/ply/` 를 지우지 않고 `.raw` 로 바꾸는 변종 → 실패 (`*.ply` glob 으로만 찾는 테스트는 이 변종을 못 잡으므로 내용 기준으로 찾는다) | V1 |
| V-T21 | `VisualRunRecord`: 쓴 `visual.json` 을 `json.loads` 로 읽으면 `metric` 키가 있고 값이 `False` (`is False`) 이며 `frame == "SFM_INTERNAL"`·`unit == "arbitrary"` 다. `metric=True`·`frame="LOCAL_METRIC"`·`unit="m"` 는 validation 오류다. 대체 trainer 면 `real_training_execution: false`. parents == `[frameset_id, sfm_id]`. `_m` 키 없음 | `metric` 필드를 뺀 변종 → 키 존재 단언이 실패 (`extra="forbid"` 때문에 `metric=True` 는 그 변종에서도 오류이므로, validation 단언만으로는 잡지 못한다). Literal 을 푼 변종 → 실패 | V1 |
| V-T22 | write-once: 대상 존재 → 2. `visual.json` 직전 crash 를 흉내 → `.partial` 만 남고 `check_visual` 이 2 로 거부한다 (V1). V2 는 `view-visual`·`export-visual` 이, V3 는 런처 목록이 그것을 결과로 받지 않음을 더한다 (V-T29·V-T54 와 같은 방식) | — | V1·V2·V3 |
| V-T23 | CUDA 없음 (trainer 주입 없음: CLI `visual train`·`visual run` 과 주입 없는 library 호출) → 2 `NoGpuError`, `.partial` 없음 (§5.3 9) | CUDA 확인을 지운 변종 → 실패 | V1 |
| V-T24 | 대체 trainer 가 요청과 다른 `cfg.yml` 을 씀 → 2 | 비교를 지운 변종 → 실패 | V1 |
| V-T25 | Theta: kind video + `--camera theta` → 2; 1:1 입력 → 2. 테스트가 만든 작은 MP4 로: `udta/RMKN` Image Type 2 (dual fisheye) → 2; spherical v1 XML 의 `Stitched=false` → 2; Image Type 1 → `projection_evidence == "ricoh_image_type_equirectangular"`; uuid 만 → `"spherical_v1_equirectangular"`; 둘 다 없음 → `"absent"` 로 진행. 정상 입력이면 `pano_convention` 이 §5.5 의 값이고 `source` 에 "theta preset" 과 "unverified" 가 있다. `preset_status == "unverified"` | 출처 문자열을 비운 변종 → 실패 (지시서 §5.5 "Theta preset 의 출처 기록 생략") | V1 |
| V-T26 | `visual run --kind video --nadir-el-deg -30` → 2 | — | V1 |
| V-T27 | `visual run` 재개: 유효 frameset record → ffmpeg 를 다시 부르지 않는다 (spy). `.partial` 만 남음 → 지우고 다시 돈다. 최종 이름 `frameset/` 의 잘린 `frameset.json`·record 없는 `sfm/` → 2, 그 디렉터리를 지우지 않고 경로를 출력한다. 설정이 다른 재실행 → 2. image_set 재개 (L2 → L3 → L4 처럼 `--fps` 없이 세 번) → 0 이고 frameset 을 다시 만들지 않는다. 다른 사진 폴더로 재실행 → 2 (tree digest). 디렉터리 입력 + `--fps` → 2. SOURCE 디렉터리 안의 `WORKDIR`, `WORKDIR` 안의 SOURCE 디렉터리 → 2, 아무것도 쓰지 않음. `--sfm-cpu` 만 다른 재실행 → 끝난 SfM 을 건너뛴다. 같은 프로파일로 학습 단계 재실행 → 건너뛴다. 다른 프로파일 → 새 `visual/<id>/` | 검증 없이 디렉터리 존재로 건너뛰는 변종, fps 를 kind 와 상관없이 비교하는 변종, 손상 디렉터리를 지우는 변종 → 실패 | V1 |
| V-T28 | core job 에는 ffmpeg 가 없으므로 (`.github/workflows/ci.yml:181`) 테스트가 fake `ffmpeg` 를 PATH 앞에 둔다. 실제 6.1.1 처럼 `--version` 은 0 이 아닌 값으로 끝나고, `-h` 는 stdout 첫 줄 `Hyper fast Audio and Video encoder` 로 exit 0 이고, `-version` 은 정해 둔 첫 줄 (예 `ffmpeg version 0.0-minegs-fake`) 로 exit 0 이다 (§5.9; 이 세션의 실제 ffmpeg 6.1.1 에서 확인 [ran]). 단언: `ExtractionRecord.fps` 가 넘긴 값과 같다 (기본 2.0 포함). `VisualRunRecord.source.ffmpeg_version_probe` 와 `provenance.tool_versions.ffmpeg` 가 둘 다 그 정해 둔 첫 줄이고 `"Hyper fast"` 가 아니다. `source.extraction` 에 `argv` 가 없다 | `stamp` 에 `tools["ffmpeg"]` 를 넘기지 않는 변종 → 실패 | V1 |
| V-T29 | up 축: 회전이 정규직교이고 det +1 이며 기록된다. view·export (적용 안 함) 뒤에도 모델 sha 가 그대로다. `--apply-up-axis` 이면 `up_axis.applied` 와 회전이 기록된다. SH degree 0 이 아닌 모델에 `--apply-up-axis` → 2, 아무것도 쓰지 않음 (#29) | SH 검사를 지운 변종 → SH 가 회전되지 않은 파일이 써짐 → 실패 | V1·V2 |
| V-T30 | ffmpeg 없음 (video) → 4. COLMAP 없음 → 4. fake `colmap` 3.9.1 banner → 2 | — | V1 |
| V-T31 | ffmpeg 가 1 로 끝남 (fake) → 2 이지 1 이 아니다 | 변환을 지운 변종 → exit 1 → 실패 | V1 |
| V-T32 | `view-visual` 에 dataset·run·`.partial`·sha 가 다른 모델·comment 가 `LOCAL_METRIC` 인 모델 → 2 | — | V2 |
| V-T33 | 시각용 `SceneDescription`: 배너에 `NOT_METRIC_BANNER` 가 정확히 있다. 쓴 JSON 의 `display` 에 `metric` 키가 있고 `False` 다 (`frame`·`unit` 도). layer 는 gaussians·cameras·sparse_points 뿐이다 (centerline·scrubber·sections·heatmap·distance 없음) | 배너를 지운 변종, `display.metric` 을 뺀 변종 → 실패 | V2 |
| V-T34 | `export-visual`: 쓴 `visual_export.json` 을 `json.loads` 로 읽으면 `metric` 키가 있고 `False` 이며 frame·unit·`up_axis` 가 맞다. `roundtrip` 에 `_m` 꼬리 키도, 길이 값 오차 키 (`position`·`position_m`·`.splat` 의 `scale`) 도 없고, `losses` 의 note 에 `position` step 이 없다 (§4.3). `provenance.source_assets[].path` 가 상대 경로다. V-T28 과 같은 fake `ffmpeg` 를 PATH 앞에 두면 (core job 에는 ffmpeg 가 없다) `provenance.tool_versions.ffmpeg` 가 그 fake 의 `-version` 첫 줄이고 `"Hyper fast"` 가 아니다 (§4.3). `.spz` 범위 밖 모델 → 2 이고 문구에 `m`·`LOCAL_METRIC`·`2048` 이 없다. `.ply` header 에 comment 가 있다. `verify-export` 가 통과한다. 파일 바이트 하나를 바꾸면 → 2 | `.ply` comment 를 뺀 변종 → header comment 단언이 실패 (`eval sections` 는 #14 (ii') 로 거부하므로 exit 0 이 되지 않는다). `stamp` 에 `tools["ffmpeg"]` 를 넘기지 않는 변종 → 실패. Phase 8 의 파일별 dict 를 그대로 옮기는 변종 → 실패 | V2 |
| V-T35 | Phase 8 T1–T45 는 바뀌지 않고 green 이다 | — | V2 |
| V-T36 | (viz job) `view-visual` server 의 host 는 127.0.0.1 이다. server 는 `new_server` 가 만든 것이다 (실제 `new_server` 를 감싸 호출과 돌려준 server 를 기록하는 spy 로 본다. guard 의 내부는 보지 않는다). share 버튼이 숨겨지고 handler 가 없다. guard 가 요구하는 viser private 속성 하나를 지운 stand-in 에서는 `view-visual` 이 exit 4 로 시작하지 않는다 | `new_server` 대신 `viser.ViserServer(...)` 로 server 를 만드는 변종 (뒤에 `harden` 을 부르는 것 포함) → 실패 | V2 |
| V-T37 | 런처 입력 validator 표 (viser 없음, §15.2 의 모든 규칙): NUL·CR·LF·제어문자·앞뒤 공백·상대 경로·`D:foo`·`\foo`·없는 경로·종류 불일치·dropdown 밖 값·non-finite fps·`max_frames < 1`·범위 밖 nadir·profile·kind 의 허용 집합 밖 `data_factor` (#4)·빈 format·spz version·서로 포함하는 SOURCE 디렉터리와 작업 폴더·UNC 와 연결된 네트워크 드라이브 (resolve 뒤 판정, #27)·POSIX 에서 `D:\…` 형식 (absolute 아님, 안내 문구에 `/mnt/<drive>/…`). 바깥 큰따옴표 한 쌍은 벗겨지고 벗긴 값이 화면에 보인다 (#27). `;`·`&&`·안쪽 따옴표·`R&D` 가 든 경로는 argv 원소 하나로 그대로 가고 쪼개지지 않는다 | 규칙 하나씩 지운 변종 → 실패 | V3 |
| V-T38 | Popen spy: 모든 실행이 list 이고, `shell` 이 없거나 False 이고, argv[0] == `sys.executable` 이고, positional 앞에 `--` 가 있고, (group, command) 가 allowlist 에 있다. `cwd` 는 런처가 만든 빈 임시 디렉터리이고 `WORKDIR`·SOURCE 의 부모·런처의 cwd 가 아니다 (§5.8). interpreter flag (`-I`·`-E`·`-P`) 가 없다 | `shell=True` 변종, allowlist 밖 명령을 허용한 변종, cwd 를 `WORKDIR` 로 둔 변종 → 실패 | V3 |
| V-T39 | PR #20 의 ASCII locale (`tests/test_text_encoding.py:163-172`) 자식 + 한국어·공백 경로 (`…/KIGAM자료/현장 1/theta 영상.mp4`) → 런처가 정한 cwd 에서 로그에 경로가 그대로 보인다 | env 에서 `PYTHONUTF8=1` 을 뺀 변종, `PY` 에 `-I` 를 더한 변종 → 실패 | V3 |
| V-T40 | 재개: record 가 있는 단계는 "완료", `.partial` 은 "미완료", 최종 이름인데 잘린 JSON·record 없음은 "손상" (사람이 할 일과 함께) 이다. image_set 작업 폴더에서 L3·L4 argv 에 `--fps` 가 없다. 상태 계산은 UI thread 밖에서 돈다 | — | V3 |
| V-T41 | 취소 (POSIX): 손자·증손 (sleep) 을 띄우는 가짜 자식 → 취소 뒤 그룹에 산 프로세스가 0 개다. record 가 없고, `.partial` 은 결과로 보이지 않는다 | `terminate()` 만 하는 변종 → 손자 생존 → 실패 | V3 |
| V-T42 | (core, viser 없음) CUDA 없음: recording stand-in (V-T47 과 같은 방식) 에서 학습 버튼이 disabled 이고 이유 문구가 그 옆에 있다. 학습 콜백 함수를 직접 부르면 서버 쪽 재확인으로 실행되지 않는다. torch·gsplat 이 없어도 프레임 추출·SfM 버튼은 켜져 있고, CUDA `info` 항목은 빨간색으로 그려진다 (§5.8) | 서버 쪽 재확인을 지운 변종, 보고의 ready 로 모든 버튼을 끄는 변종 → 실패 | V3 |
| V-T43 | 실행 중에 두 번째 시작 → 거부, 자식은 하나뿐이다 | lock 을 지운 변종 → 실패 | V3 |
| V-T44 | (viz job) 실제 viser: listen 주소가 `127.0.0.1:<port>` 하나다. 버튼 콜백 (`.value=True` 와 websocket 클릭) 이 단계를 시작하고 로그가 갱신된다 | `HOST` 를 바꾼 변종 → 실패 | V3 |
| V-T45 | (viz job) Origin evil·rebind·없음 → 1008, 값·콜백 변화 없음. handshake 와 함께 보낸 (닫힘 전에 도착한) GUI message 도 처리되지 않는다. 자기 origin 은 동작한다. `ShareUrlRequest` 를 보내도 tunnel 함수가 불리지 않는다 | guard 를 지운 변종, 닫기만 하는 변종, handler 를 남긴 변종 → 실패 | V3 |
| V-T46 | (viz job) 런처의 server 는 `new_server` 가 만든 것이다 (V-T36 과 같은 확인). private 속성 guard: `viz/viser_guard.py` 가 확인하는 viser private 속성 목록 (그 모듈이 정한다, `claude/viewer-guard` PR) 가운데 하나를 지운 stand-in 과 viser 버전 범위 밖에서 `gui` 가 exit 4 로 시작하지 않는다. guard 자체와 그 속성 목록의 테스트는 `claude/viewer-guard` PR 의 것이고 (#25), 이 테스트는 런처 쪽의 server 생성 방식과 exit 4 를 본다 | `new_server` 대신 `viser.ViserServer(...)` 로 server 를 만드는 변종 (뒤에 `harden` 을 부르는 것 포함) → 실패 | V3 |
| V-T47 | recording stand-in: 사용자·로그 문자열이 `add_markdown` 에 escape 없이 들어가지 않는다. `add_html` 호출이 없다 | — | V3 |
| V-T48 | 자식이 잘못된 UTF-8 바이트를 출력해도 런처가 살아 있고 로그는 대체 문자로 보인다 | — | V3 |
| V-T49 | `gate preflight --gate 9`: 각 도구의 유무·버전. CUDA 없음이면 학습 항목에 이유가 붙는다. Windows 에서 `colmap` 이 `.bat` 로만 해석되면 거부한다 (`os.name`·`which` monkeypatch) | — | V3 |
| V-T50 | (visual-real) §9 (b) 의 두 단계 실행 (CLI `--stop-after sfm` exit 0, 그 뒤 library 학습) 과 단언 전부 | 아래 §9 | V1 |
| V-T51 | 잠금: 한 `visual run` 이 `WORKDIR` 잠금을 쥔 동안 (가짜 단계에서 멈춤) 두 번째 `visual run` → 2 `another minegs process is writing`, 첫 실행의 `.partial` 은 그대로 남는다. 첫 프로세스를 SIGKILL 한 뒤 세 번째 실행은 잠금을 잡고 남은 `.partial` 을 지운다 | 잠금을 지운 변종 → 두 번째 실행이 첫 실행의 `.partial` 을 지움 → 실패 | V1 |
| V-T52 | 처리된 학습 실패 (대체 trainer 가 exit 1) → 2, `visual/<id>.partial` 이 없고 `visual/<id>.failed.log` 가 있다. 목록·`check_visual` 은 그 파일을 결과로 보지 않는다 | `.partial` 을 남기는 변종 → 실패 | V1 |
| V-T53 | `trainer_input/sparse/0/*.bin` 은 TXT 모델에서 쓴 것이다: SfM `sparse/0` 에 TXT 와 다른 `cameras.bin` 을 심어도 trainer 입력의 카메라는 TXT 와 같고 `sparse_source == "converted_from_txt"` 다 | COLMAP `.bin` 을 복사하는 변종 → 실패 | V1 |
| V-T54 | `verify-export` 에 `export.json` 과 `visual_export.json` 이 둘 다 있는 디렉터리 → 2. 런처의 `EXPORT_DIR` 은 `WORKDIR/export/` 의 직접 자식이고 `.partial` 이 아니고 `visual_export.json` 이 있는 디렉터리 목록에서만 나온다. 자식 stdout 을 파싱하지 않는다 (spy) | 둘 다 받는 변종 → 실패 | V2·V3 |
| V-T55 | 런처 로그 tail: poll 사이에 `.partial` 아래 파일 handle 을 쥐고 있지 않다 (open spy: 열면 같은 poll 안에서 닫힌다). 실행 중 SfM 로그 경로가 `sfm.partial/sfm.log` 다 | handle 을 유지하는 변종 → 실패 | V3 |
| V-T56 | gate 9: CUDA 없음은 `info` 이고 (나머지가 `ok` 이면) 보고는 ready 다. 런처는 exit 2 + 유효 JSON 을 "빨간 항목" 으로, JSON 없음·exit 1·4 를 점검 오류로 보인다. `list(GATES)` 와 인자 없는 `preflight([])` 의 gate 목록이 base 와 같다 (9 없음, §6) | 9 를 `GATES` 에 넣은 변종 → 실패 | V3 |
| V-T57 | (POSIX) `MINEGS_LAUNCHER_JOB` 이 없을 때 CLI 시작 hook 은 아무것도 하지 않는다. Windows 의 job 자기 할당 (이미 들어 있는 경우 포함) 과 취소 후 active process 0 은 PO 첫 실행이 기록한다 (§4.5) | — | V3 |
| V-T58 | (viz job) 실제 viser: CUDA 가 없는 runner 에서 학습 버튼 handle 에 `.value=True` 를 대입해도 (기존 방식, `tests/test_phase8_viewer.py:643-653`) 단계가 시작되지 않고 자식이 없다 | 서버 쪽 재확인을 지운 변종 → 실패 | V3 |
| V-T59 | #14 (ii') `eval`: 합성 metric dataset 과 함께, frame comment 가 없고 3DGS property 를 가진 PLY (시각용 모델에서 comment 줄만 지운 것, upstream 형식의 comment 없는 PLY, Phase 8 `.ply` export) 를 `eval geometry --diagnostic`·`eval sections` 에 넣으면 → 2, `PLY has no frame comment` 와 property 이름, `assuming LOCAL_METRIC` 없음, `SectionRecord`·`geometry.json` 없음. 네 property 를 하나씩만 가진 PLY 도 각각 → 2. 3DGS property 가 없는 comment 없는 PLY (xyz 만) 는 base 와 같이 exit 0 이고 `assuming LOCAL_METRIC` note 가 있다 (판정 불변) | (ii') 검사를 지운 변종 → exit 0 (m²) → 실패. property 를 넷 모두 요구하는 변종 → 하나만 가진 경우가 통과 → 실패. 모든 `UNKNOWN` 을 거부하는 변종 (#14 (ii)) → xyz 만인 PLY 의 단언이 실패 | V1 |
| V-T60 | #14 (ii') `dataset centerline-extract`: V-T59 의 3DGS PLY → 2, 같은 문구, CSV 를 쓰지 않음. 3DGS property 가 없는 comment 없는 PLY 는 base 와 같이 exit 0 이고 CSV frame 이 `TLS_GLOBAL` 이다. `SFM_INTERNAL` PLY 는 V-T6 이 rmf 문구로 덮는다 | (ii') 검사를 지운 변종 → exit 0 `length=… m` → 실패 | V1 |
| V-T61 | `--data-factor` (#4): 주지 않으면 video·image_set 은 4, video360 은 1 이 trainer argv (`--data_factor`) 와 record (`trainer.profile.data_factor`·`trainer_input.data_factor`) 에 들어간다. video·image_set 에 `--data-factor 2` → 값 2 가 들어간다. video360 에 2·4, video·image_set 에 1·3 → exit 2, 아무것도 쓰지 않음. `data_factor` 만 다른 재실행은 학습 단계를 건너뛰지 않고 새 `visual/<id>/` 를 쓴다 | kind 와 상관없이 4 를 쓰는 변종, 허용 집합 검사를 지운 변종, 재개 비교에서 `data_factor` 를 뺀 변종 → 실패 | V1 |
| V-T62 | O-18 `eval geometry` reference 자리 (§5.1 2b): 합성 metric dataset 과 유효한 PRED (그 dataset 의 `init_points.ply`, `LOCAL_METRIC`) 로 `eval geometry … --tls-ply REF --diagnostic --no-holdout-only --out OUT` (§2.3 E2d 와 같은 모양) 을 부른다. REF = 시각용 모델 PLY (`SFM_INTERNAL`, 3DGS property 있음) → 2, rmf 문구 (`is in SFM_INTERNAL`). 3DGS property 없이 `SFM_INTERNAL` 라벨만 가진 PLY (xyz 만) 도 → 2 (frame 이 정한다). REF = frame comment 가 없고 3DGS property 를 가진 PLY (V-T59 의 세 종류: 시각용 모델에서 comment 줄만 지운 것, upstream 형식의 comment 없는 PLY, Phase 8 `.ply` export) → 2, `PLY has no frame comment` 와 property 이름, `assuming LOCAL_METRIC` 없음. 네 property 를 하나씩만 가진 PLY 도 각각 → 2. 모든 거부에서 `OUT` 이 없고 출력에 `acc median` 이 없다. `--diagnostic` 없는 경우는 문구가 base 그대로임을 단언한다 (§5.1 2b, 4). raw PLY PRED 는 `--diagnostic` 이 없으면 reference 를 읽기 전에 `SURFACE_REQUIRED` 로 거부되므로 (`eval/geometry/evaluate.py:138-139`) 이 경우의 PRED 는 `tests/test_depth_render.py:558-562` 와 같이 만든 검증된 surface (`make_run` → `render_depths` (`StandInRenderer`) → `build_depth_surface`) 이고, dataset 은 protocol 이 `geometry_accuracy` 를 허용하는 합성 dataset (`synthetic` fixture, `tests/conftest.py:44-49`; `tests/test_depth_render.py:543-546`), holdout 은 기본값이다 (`tests/test_depth_render.py:564-574` 와 같은 모양). 그 PRED 로 위 두 종류의 REF 를 `--diagnostic` 없이 주면 → 2, base `wrong_frame` 문구 (`not TLS_GLOBAL`) 이고 rmf 문구와 `PLY has no frame comment` 가 없다. base 에서 이 경로는 `:198` 에 닿아 그 문구를 낸다 [ran]. 판정 불변: 3DGS property 가 없는 comment 없는 REF (`raw/tls_full.ply` 에서 comment 줄만 지운 것) 와 `SOURCE` 라벨 REF (`raw/tls_full.ply` 의 좌표에 `core/synthetic_staging.py:490-491` 이 쓰는 frame 을 단 것) 는 `--diagnostic` 에서 base 와 같이 exit 0 이고 `not TLS_GLOBAL` note 가 있다 (`SOURCE` 는 base 에서 [ran]). `TLS_GLOBAL` REF 는 exit 0 이고 그 note 가 없다. `LOCAL_METRIC` REF 는 기존 `tests/test_depth_render.py:556-583` 이 그대로 덮는다 (고치지 않는다) | 2b 의 `eval geometry` 검사를 지운 변종 → `--diagnostic` 에서 exit 0 (mm 숫자) → 실패. property 를 넷 모두 요구하는 변종 → 하나만 가진 PLY 가 통과 → 실패. 검사를 `--diagnostic` 과 상관없이 기존 `TLS_GLOBAL` 판정 앞에 두는 변종 → `--diagnostic` 없는 경우 문구가 rmf·`PLY has no frame comment` 로 바뀌어 단언이 실패. `TLS_GLOBAL` 이 아닌 reference 를 `--diagnostic` 에서 모두 거부하는 변종 → comment 없는 xyz REF·`SOURCE` REF 단언과 기존 `tests/test_depth_render.py:576-583` 이 실패. `SFM_INTERNAL` 에 쓰는 `require_metric_frame` 을 모든 frame 에 부르는 변종 (`core/frames.py:56-57` 이 metric frame 밖을 모두 거부한다) → comment 없는 xyz REF·`SOURCE` REF 단언이 실패. `SFM_INTERNAL` 을 3DGS property 가 있을 때만 거부하는 변종 → xyz 만인 `SFM_INTERNAL` REF 가 `--diagnostic` 에서 exit 0 → 실패 | V1 |
| V-T63 | O-18 `eval register` reference 자리 (§5.1 2b): stand-in SfM 과 `known_target` 대응점으로 만든 합성 장면 (기존 `tests/phase4_scene.py:69-107` 의 `video_scene` 과 같은 방식. 그 파일은 고치지 않는다) 으로 CLI `eval register SFM OUT --basis known_target --targets … --targets-tls … --reference-ply REF` 를 부른다. REF = 시각용 모델 PLY (`SFM_INTERNAL`) → 2, rmf 문구. 3DGS property 없이 `SFM_INTERNAL` 라벨만 가진 PLY (xyz 만) → 2, rmf 문구. REF = frame comment 가 없고 3DGS property 를 가진 PLY (V-T62 와 같은 종류, 네 property 각각 포함) → 2, `PLY has no frame comment` 와 property 이름. 모든 거부에서 `OUT` 디렉터리가 없다 (`registration.json` 도 없다). library `register_sfm(…, reference_ply=REF)` 도 같은 두 거부를 낸다. 판정 불변: `TLS_GLOBAL` REF 는 exit 0 이고 `registration.json` 이 써진다. 그 REF 에서 comment 줄만 지운 PLY (3DGS property 없음, `UNKNOWN`) 와, 같은 좌표에 `LOCAL_METRIC`·`SOURCE` 라벨을 단 PLY 도 base 와 같이 exit 0 이고, 기록의 `diagnostics` 가 `TLS_GLOBAL` 판과 같다 (같은 좌표이고 초기 정합의 RANSAC 은 seed 가 고정이다, `eval/register/initial_alignment.py:43,59`; `LOCAL_METRIC`·`SOURCE` 판은 base 에서 [ran]) | 2b 의 `eval register` 검사를 지운 변종 → exit 0, `registration.json` 이 써짐 → 실패. `SFM_INTERNAL` 을 3DGS property 가 있을 때만 거부하는 변종 → xyz 만인 `SFM_INTERNAL` REF 가 통과 → 실패. property 를 넷 모두 요구하는 변종 → 실패. 모든 `UNKNOWN` 이나 `TLS_GLOBAL` 이 아닌 모든 reference 를 거부하는 변종 → comment 없는 xyz REF 단언이 실패. `TLS_GLOBAL`·`UNKNOWN` 밖의 frame 을 모두 거부하는 변종 → `LOCAL_METRIC`·`SOURCE` REF 단언이 실패. `require_metric_frame` 을 모든 frame 에 부르는 변종 → comment 없는 xyz REF·`SOURCE` REF 단언이 실패 | V1 |

지시서 §5.5 최소 목록과의 대응: §5.1 의 각 거부 → V-T1–V-T6·V-T59·V-T60·V-T62·V-T63; `metric: false` 생략 → V-T21 (키
존재)·V-T33·V-T34; 시각용 문구에 단위 추가 → V-T7; allowlist 밖 명령·`shell=True` → V-T38; HOST 변경 → V-T44; 취소 시 자식
미종료 → V-T41; Theta preset 출처 생략 → V-T25.

## 9. G1 구조 gate 와 사람 gate

**G1 (CI, 합성, CPU).** 아래가 **모두** 통과할 때만 통과다.
* (a) **core job.** §8 의 V-T1–V-T35, V-T37–V-T43, V-T47–V-T49, V-T51–V-T57, V-T59–V-T63 이 정확한 exit
  code·문구로 통과한다. exit 1 은 없다. pytest 안에서 library API 에 executor 를 주입해 (추출·SfM·trainer 셋 다 대체)
  `visual run` 의 함수 (video·video360·image_set) 가 끝까지 돌고 성공한다. trainer 를 주입했으므로 CUDA 확인은 하지
  않는다 (§5.3 9). record 는 `real_sfm_execution: false`·`real_training_execution: false` 다. 추출은 입력에 따라 다르다.
  동영상 파일 입력 (video·video360) 은 주입한 추출이므로 `extraction.method == "copy"`·`real_execution: false` 다.
  디렉터리 입력 (image_set·360 파노라마 폴더) 은 대체할 추출이 없고 Phase 3 이 언제나 `method == "none"`·
  `real_execution: true` 를 쓴다 (`ingest/video/build.py:413-422`, §2.9). 그래서 그 경우는 `method == "none"` 을 단언하고
  `real_execution` 은 Phase 3 이 쓴 값 그대로 둔다. CLI 에는 대체를 여는 flag 가 없으므로 이 실행은 CLI 로 하지 않는다
  (§5.3 8). 측정 경로 테스트 (Phase 3·4·7·8) 는 바뀌지 않는다 (#14 (ii')·#15·O-18 (R20) 의 거부 추가도 기존 테스트를
  고치지 않는다. #14 근거의 scratch 변종과 R20 근거의 scratch 변종 [ran], §14 R20). `eval register` →
  `dataset from-sfm` 의 출력 바이트도 바뀌지 않는다 (지시서 §4 V1 완료 조건. R20 은 `TLS_GLOBAL` reference 의 판정을
  바꾸지 않는다). 이것은 V1 PR 이 base 와 같은 입력으로
  두 경로의 산출물 digest 를 비교해 확인한다.
* (b) **visual-real job** (지시서 §5.2, 처음으로 진짜 도구를 돌린다).
  * **합성 영상은 테스트가 실행 중에 만든다** (commit 하지 않음). 질감이 있는 방 (벽에 절차 텍스처) 을 움직이는
    pinhole 카메라로 렌더하고 ffmpeg 로 인코딩한다. 같은 방을 equirectangular 로 렌더해 360 영상도 만든다. 360
    렌더는 **`PanoConvention` 을 쓰지 않고 GPano 정의로 독립 구현**한다. 그래야 preset 의 좌우 반전이 아래 6 의 검사로 드러난다
    (§2.6 T6). 장면 텍스처·카메라 경로·프레임 수는 V1 이 처음 정하고 근거를 §12.2 에 적는다 (지시서 §6 의
    "STOP 이 아닌 것").
  * **실행.** `--kind video` 와 `--kind video360 --camera theta` 각각에 대해, pytest `visual_real` 테스트 (V-T50) 하나가
    두 단계를 같은 작업 폴더에서 차례로 한다. trainer 만 대체다.
    1. **CLI (실제 ffmpeg·COLMAP, 학습 없음).** subprocess 로 `minegs visual run --kind … --sfm-cpu --stop-after sfm
       -- CLIP WD` (§15.1 처럼 positional 은 `--` 뒤) 를 부르고 exit 0 을 단언한다. CPU runner 에서 학습 단계는
       `NoGpuError` (2) 이고 CLI 에는 대체 flag 가 없으므로 (§5.3 8·9) CLI 실행은 SfM 에서 멈춘다. 지시서 §4 V1 완료
       조건의 "합성 영상으로 visual run 이 exit 0" 은 이 실행으로 읽는다 (**PO 확인**, §13.4 F10). 이 CLI 프로세스가
       `frameset/frameset.json` (`extraction.method "ffmpeg"`, `real_execution: true`) 과 `sfm/sfm.json`
       (`real_sfm_execution: true`) 을 쓴다.
    2. **library (trainer 만 대체).** 같은 pytest 프로세스가 같은 `WD` 와 같은 설정으로 `visual run` 의 library 함수를
       부르고 trainer executor 만 주입한다. frameset·SfM 단계는 1 의 record 를 확인하고 건너뛰므로 (§6 단계 판정)
       추출·SfM 은 다시 돌지 않는다. 이 pytest 프로세스가 `visual/<id>/visual.json` 을 쓴다. 그 record 는 1 의 record
       에서 복사한 `source.extraction.real_execution: true`·`sfm.real_sfm_execution: true` 와
       `execution.real_training_execution: false` 를 담는다. 주입한 실행이므로 CUDA 확인은 하지 않는다 (§5.3 9).
  * **단언.**
    1. `extraction.method == "ffmpeg"` 이고 `extraction.real_execution` 이 true 다 (image_set 도 true 를 기록하므로
       method 까지 본다, §2.9). `SfmRecord.real_sfm_execution` 이 true 다.
    2. `SfmRecord.backend == "colmap_global"` 이고 `backend_version` 이 실제 banner 이며 버전이 고정 버전 4.0.4 (#10) 다.
       COLMAP 버전과 mapper 는 job log 에도 남는다. `VisualRunRecord.source.ffmpeg_version_probe` 가 버전 문자열이다.
    3. 등록 이미지 수가 하한 L 이상이다. **L 은 이 합성 장면에 대한 fixture 기대치이지 품질 threshold 가 아니다.**
       L 은 V1 PR 이 장면과 함께 정하고 근거와 함께 이 문서 §12.2 에 적는다. 그 기록이 지시서 §5.2 의 "계약이 정한
       하한" 이다 (**PO 확인**, §13.4 F11). V0 의 이 문서는 L 의 값을 정하지 않는다. 등록 수가 L 보다 작으면 S6 이다. L 을
       낮추지 않는다 (지시서 §6).
    4. 3D 점이 0 개보다 많다. 등록 수만 보면 "34/34 등록, 0 점" (§2.1 A13) 을 통과시키기 때문이다.
    5. 렌더에 쓴 카메라 위치와 COLMAP 카메라 중심을 Sim(3) (Umeyama, det(R) = +1) 로 맞춘 잔차가 허용치 τ 이하다.
       축척이 임의이므로 비교는 맞춘 뒤에만 한다. **τ 는 V1 의 테스트가 근거와 함께 정한다** (예: 렌더 기하·이미지
       해상도에서 유도) 그 근거를 §12.2 에 적는다. V0 의 이 문서는 τ 의 값을 정하지 않는다.
    6. **좌우 반전 검출은 위치 잔차만으로는 안 된다.** 카메라 중심이 한 직선이나 한 평면 위에 있으면 (높이가 일정한
       걷기·dolly) 평면 점 집합의 거울상은 평면 안 축에 대한 180° 회전과 같다. 그래서 det +1 정렬이 거울상을 잔차 0 으로
       맞춘다. 리뷰 probe: 거울상·축척·회전·이동을 준 중심에 Umeyama (det +1) 를 맞추면 직선 경로 (감사 probe 의 경로)
       rms 5e-15, 높이 일정한 고리 rms 1.6e-15, 높이가 변하는 경로 rms 0.705 였다 [ran]. 그래서 360 단언은 둘을 함께 쓴다.
       (i) 합성 카메라 경로는 높이가 변해 중심의 공분산이 rank 3 이다. 가장 작은 특이값의 비율 하한은 V1 이 경로와 함께
       정하고 근거를 §12.2 에 적는다. (ii) Sim(3) 을 맞춘 뒤 COLMAP 카메라의 방향 (up·forward 벡터) 을 렌더 방향과 비교해
       최대 각도가 허용치 τ_rot 이하다. 수정 probe: 높이 일정한 고리에서 거울상의 위치 잔차는 3e-15 이지만 방향 오차는
       최대 179° 였고, 정상 재구성은 0° 였다. 직선 경로에서는 정상 재구성도 3.6° 가 나왔다 (직선 둘레 회전이 위치로
       정해지지 않는다) [ran]. 그래서 (i) 이 (ii) 의 전제다. τ_rot 도 V1 의 테스트가 근거와 함께 정한다. 이 둘이 있을 때만
       이 단언을 "반전 검출기" 라고 부른다 (§2.6 T6, §5.5).
    7. 조용한 대체가 없다. global mapper 가 없는 COLMAP 이나 고정 버전 4.0.4 보다 낮은 COLMAP 이면 job 이 실패한다 (§5.10
       hook). incremental 로 바꾸지 않는다.
  * 도구가 없으면 job 실패다. skip 이 아니다 (§5.10).
* (c) **viz job.** V-T36, V-T44–V-T46, V-T58 (실제 viser 1.1.x, 127.0.0.1).
* (d) **ci.yml CLI smoke** (core job 에는 COLMAP·GPU 가 없고, CLI 에는 대체 flag 가 없다). CLI 로 할 수 있는 것만 한다:
  `minegs visual --help`; 사진 폴더 (`python -c` 로 만든 PNG) 로 `visual run --kind image_set --stop-after frameset`
  → 0; 같은 작업 폴더에서 `--stop-after sfm` → 4 (COLMAP 없음) 이고 `sfm/`·`sfm.partial/` 이 남지 않음;
  `visual run --kind video --nadir-el-deg -30` → 2; 디렉터리 입력 + `--fps 2` → 2. 시각용 디렉터리는 CLI 밖에서
  만든다: `python -c` 가 library API 에 대체 executor 를 주입해 `visual/<id>/` 를 쓴다 (Phase 3 smoke 가 `python -c` 로
  fixture 를 만드는 선례, `.github/workflows/ci.yml:186-205`). 그 디렉터리로 `viz view-visual --describe` → 0,
  `viz export-visual … --format ply --format splat --format spz` → 0, `viz verify-export` → 0, 그 모델 PLY 로
  `eval sections` → 2. CLI 에 대체 flag 를 더하지 않는다.
* (e) **skip 없음.** Phase 9 테스트에는 skip·xfail·`importorskip` 이 없다.
* (f) **EncodingWarning** (`minegs/`) 0 건이다 (지시서 §5.4).
* (g) **데이터 파일 없음.** PR 의 diff 에 영상·프레임·PLY·splat·spz·screenshot 원본이 없다 (§1, §5.10).

G1 이 주는 것은 "implemented and structurally tested" 뿐이다. 실제 GPU 학습, Windows 동작, Theta 파일 호환, 화면 품질은
G1 이 주지 않는다.

**브라우저 smoke (usability only).** headless Chromium (Playwright) 으로 런처 화면과 시각용 장면을 열어 screenshot 과
console 오류 수를 PR 에 붙인다 (지시서 §5.3). screenshot 은 PR 첨부이고 저장소에 commit 하지 않는다 (§1). 환경이 없으면
"실행하지 않음" 이다. gate 가 아니다.

**사람 gate — PO 의 첫 데스크톱 실행** (지시서 §7.2, V4 뒤).
* 환경: #2 (d) WSL2 안 native 다. V4 runbook (WSL2 기준, §10 V4) 대로 WSL2 안에 ffmpeg·COLMAP 4.0.4·CUDA Toolkit·torch·
  gsplat (PyPI `gsplat==1.5.3`, W1a) 을 설치하고, `minegs gui` 를 WSL2 안에서 띄워 Windows 브라우저로 열고, 환경
  점검이 모두 초록인지 본다.
* 촬영 (아무 실내 공간이면 된다):
  * Theta: 1–2 분, 천천히 걷기, 같은 곳을 한 번 더 지나가기, 밝은 조명. 찍은 뒤 스티칭된 equirectangular 영상으로
    내보낸다.
  * 일반 동영상 (휴대폰): 천천히, 화면이 충분히 겹치게, 노출을 고정한다.
* 실행: 런처에서 preview 프로파일로 한 번 돌리고, 되면 full 로 돌린다.
* 기록 (`docs/PHASE9_ACCEPTANCE.md`, PR 로만): §4.5 의 항목 전부. 특히 다음을 적는다.
  * Theta preset 확인: 수평선이 수평인가, 좌우가 뒤집히지 않았는가.
  * 취소 버튼이 PO 데스크톱에서 자식 프로세스까지 끝내는가 (WSL2 안의 POSIX 경로, AD-16). 지시서 §7.2 의 "취소 버튼이
    Windows 에서 자식 프로세스까지 종료하는가" 를 #2 (d) 의 PO 데스크톱 실행 (WSL2) 으로 읽은 것이다. native Windows 의
    취소 (Job Object, #30) 는 이 기록으로 확인되지 않는다 (§4.5) (**PO 확인**, §13.4 F7).
  * Windows 브라우저에서 런처에 닿았는가와 WSL 네트워크 방식.
  * trainer 가 COLMAP 모델을 읽었는가 (WSL2 는 Linux 라서 §2.4 A10 은 해당 없다).
  * WSL2 배포판과 설치 버전 (§4.5).
* 이 기록 PR 이 들어오기 전에는 문서 어디에도 "Theta supported"·"works on Windows" 를 쓰지 않는다 (지시서 §7.2).
  #2 (d) 에서 이 기록은 WSL2 경로의 기록이다. 그래서 기록 뒤에도 쓸 수 있는 것은 WSL2 경로에 한한 문구 (예:
  "runs in WSL2 on the PO desktop") 뿐이다. native Windows 는 trainer 의 COLMAP 읽기에서 멈출 것이 C ABI 로 정해져
  있으므로 (§2.4 A10, Windows 에서는 실행하지 않았다) "works on Windows" 는 native Windows 실행 기록이 생길 때까지
  쓰지 않는다 (§11) (**PO 확인**, §13.4 F8). minegs 는 pass/fail 을 쓰지 않는다. 상태 문구는 기록을 더하는 PR 에서만 바뀐다.

## 10. 문서 정합

각 PR 은 그 시점의 HEAD 에서 줄을 다시 인용한다.

**V0 (이 PR, 문서만).**
* 새 문서 `docs/PHASE9_CONTRACT.md` (이 문서).
* `docs/ARCHITECTURE.md` §14 에 Phase 9 항목 하나. 초안 단계에서는 "2026-12-15 — Phase 9 V0 계약 초안" 이었고 freeze
  때 freeze 기록으로 고쳤다 (아래).
* `docs/ROADMAP.md` §1 상태표에 Phase 9 행 하나. 초안 단계에서는 "계약 초안 (V0), NOT IMPLEMENTED" 였고 freeze 때
  "계약 frozen (C0), NOT IMPLEMENTED" 로 바꿨다.
* README 는 바꾸지 않는다. Phase 3·Phase 8 계약 파일은 초안 단계에서는 바꾸지 않았다 (개정 표시는 freeze 때, #21).

**freeze (같은 `claude/phase9-v0` PR 안에서, PO 의 merge 전).** 지시서 §2 는 단계마다 PR 하나이고 §4 V0 는 "리뷰와
PO 결정을 반영한 뒤 PO 가 freeze 를 승인하고 merge" 한다. 그래서 따로 freeze PR 을 만들지 않는다. 리뷰·PO 결정을 반영한
같은 branch 의 마지막 commit 들이 다음을 넣고, PO 가 그 PR 을 merge 하는 것이 freeze 다. 아래는 PO 결정
(2026-12-16) 의 freeze 순서이고 모두 이 PR 에 들어 있다.
* 이 문서의 상태 줄을 "frozen (C0)" 으로 바꾸고 §13 에 결정을 "결정 (2026-12-16)" 으로 반영한다. 초안의 결정 전
  기본값과 다른 결정 (#2·#4·#9·#10·#11·#14·#24·#25·#27 등, §13) 은 본문 규칙도 그 결정에 맞췄다.
* §14 의 개정 표시를 Phase 8 §12.8 과 Phase 3 §17.7 에 새 소절로 넣는다 (#21). 본문 줄은 건드리지 않는다.
* ARCHITECTURE §14 의 이 항목을 freeze 기록으로 고치고 개정 항목과 Phase 9 밖의 별도 PR 을 적는다.
* ROADMAP Phase 9 행을 "계약 frozen (C0), NOT IMPLEMENTED" 로 바꾼다.
* push 하고 CI green 을 확인한 뒤 PO 에게 보고한다. merge 는 PO 가 한다. V1 은 merge 뒤에 시작한다.
* freeze 리뷰에서 찾은 O-18 (reference 자리, §2.3 E2d·E14a) 은 PO 결정 (2026-12-16) 밖이었으므로 첫 freeze 편집은 규칙을
  만들지 않고 열린 항목으로 보고했다. 그 뒤 merge 전에 PO 가 O-18 을 추천대로 정했다 (2026-12-16, §13.3). 이 PR 이 그
  결정을 본문에 넣었다: §1 (non-goal 의 예외), §2.3 7, §5.1 2b 와 표, §7, §8 V-T62·V-T63, §9 (a), §10 V1, §11, §12.1,
  §13, §14 R20 (코드 행, 구현은 V1), Phase 8 §12.8·Phase 3 §17.7 의 참고 줄, ARCHITECTURE §14 항목, ROADMAP Phase 9 행.
  새 해석은 §13.4 F15 다.
* merge 전 보정 (2026-12-16): guard 의 문장 (§2.7 D2·D3, AD-12, AD-17, §4.5, §6, §7, V-T36·V-T45·V-T46, §14 R10) 을
  Phase 9 가 기대는 `new_server` 의 면 (AD-12 (i)–(iii)) 으로 맞췄다. `claude/viewer-guard` (PR #33, 이 PR 보다 먼저
  merge 됨, `80c8013`) 의 내부는 정하지 않는다. 그 면이 바뀌면 V2 가 그것에 기대기 전에 지시서 §6 S1 로 보고한다. gsplat release wheel 의 버전 (§2.4 W1a), 한 venv 의 numpy (W6), V4 runbook 의
  `docs/GATES.md` §11 인용 (§10 V4) 을 더했다. 새 해석은 §13.4 F13·F14 다.

**Phase 9 밖의 별도 작업 (PO 결정 2026-12-16).** Phase 9 의 V 단계가 아니고 이 계약의 G1 에 들어가지 않는다.
* `claude/viewer-guard` PR (PO 결정 #25, GitHub PR #33): 측정용 viewer 에도 AD-12 의 guard
  (`minegs/viz/viser_guard.py`) 를 적용한다: `serve` 가 server 를 `new_server` 로 만든다. Phase 8 AD-9·non-goal 을
  지키는 수정이고, 측정용 장면의 내용·판정은 바뀌지 않으며, guard 테스트 (`tests/test_viewer_guard.py`) 를 담는다.
  `viz view` 의 사용법은 둘이 바뀐다 (`bindable_port` 가 고른 port 80 의 거부, SSH port-forward 는 같은 port 번호로만,
  §14 R10). 기존 test-support 파일 `tests/phase8_scene.py` 의 recording stand-in 에 `new_server` recorder 를 더한다
  (테스트 함수·assert 는 그대로, §14 R10, **PO 확인됨 (2026-12-16, #33 merge)**, §13.4 F13). V2 전에 들어갔다: PO 가
  2026-12-16 에 merge 했다 (squash `80c8013`, AD-12, §14 R10).
* `claude/gates-wsl2` PR (GitHub PR #34, 문서만): `docs/GATES.md` 에 E57 gate 를 WSL2 안에서 native (GATES §5) 로 돌리는
  절 (§11) 을 더하고, `docs/PHASE2_E57_G2.md` §1 의 OS 행이 그 §11 을 가리키게 한다. Phase 9 의 G1 과는 무관하다. V4
  runbook 은 WSL2 공통 설치 단계를 그 §11 에서 인용한다 (§10 V4, §13.4 F14). PO 가 2026-12-16 에
  merge 했다 (squash `928a0a2`).
* GitHub issue #32: `Dockerfile.gpu` 의 COLMAP 4.0.0 소스 빌드에 OpenImageIO 가 없다 (§2.4 W14).
* PO 결정 #20 (`_cli_version` 의 ffmpeg 값) 과 #24 (sequential matcher 의 vocab tree 옵션 이름) 의 작은 수정 PR.
  freeze 시점에는 아직 없다.

**모든 PR.** diff 에 데이터 파일이 없는지 확인해 본문에 적는다 (§1, §5.10).

**V1.**
* ROADMAP §6 fail-closed 표에 시각용 → metric 소비자 거부 행과 시각용 문의 거부 행을 테스트 이름과 함께 넣는다. 여기에
  #14 (ii')·#15·O-18 (§14 R20, reference 자리) 의 행이 들어간다. ROADMAP 은 계약이 아니라서 구현 기록 절이 없다.
  그래서 §14 R17·R18 (ROADMAP §1A·§1C 의 raw PLY 문장) 의 개정 표시는 그 #14 (ii') 행이 맡는다: 그 행은
  `docs/ROADMAP.md` 의 §1A Geometry gate 표 "원시 PLY" 행과 §1C "raw PLY 워크플로는 깨지 않는다" 문장을 좁힌다는 것과
  Phase 9 §14 R17·R18 을 적는다. 그 두 본문 문장은 고치지 않는다 (**PO 확인**, §13.4 F4).
* README 의 Geometry gate 표 "원시 PLY" 행 (`README.md:383`, §14 R19) 은 V1 이 고친다: `--diagnostic` 열에 frame
  comment 가 없고 3DGS property 를 가진 PLY 는 `ContractError` (2) 라고 더한다. README 는 지금의 사용법을 적는 문서라서
  본문을 고친다. ROADMAP §1A·§1C 는 그 단계가 구현한 것의 기록이라서 고치지 않고 위 §6 행이 표시한다 (**PO 확인**,
  §13.4 F4).
* O-18 (§14 R20) 때문에 고칠 README·ROADMAP 본문은 없다. reference 의 frame 을 적은 두 문장 (`README.md:433-435`,
  `docs/ROADMAP.md:525-529`: `--tls-ply` 가 `TLS_GLOBAL` 이 아니면 claim 경로에서 거부한다) 은 claim 경로만 말하므로
  R20 뒤에도 참이다 [read]. ROADMAP 에 남는 R20 의 기록은 위 §6 행이다.
* `.github/workflows/ci.yml` 에 `visual-real` job 을 넣고 core job 의 marker 식을 `not viz and not visual_real` 로
  바꾼다. `pyproject.toml` 에 marker `visual_real` 을 등록한다 (§5.10).

**V2.**
* ARCHITECTURE §12 에 시각용 장면 한 문단을 넣는다 (`SFM_INTERNAL`, NOT METRIC, metric layer 없음). §12 의 기존
  측정용 문장은 바꾸지 않는다. `tests/test_phase8_h1_sample.py` 의 문서 guard 가 §12 를 검사한다
  (`tests/test_phase8_h1_sample.py:1235,1405-1406`). 그래서 새 문단은 그 guard 를 통과해야 하고, "minegs 의 어떤 평가도
  export 를 읽지 않는다" 문장은 남긴다.
* ROADMAP §6 에 viewer·export 행을 넣는다.

**V3.**
* `docs/GATES.md` 에 gate 9 (preflight) 를 넣는다. `tests/test_gate_prep.py:242-249` 는 `GATES` 의 목록 (`:246`) 과
  GATES.md 표의 key 가운데 `GATES` 에 있는 것 (`:247-249`) 을 비교한다. 9 는 `GATES` 밖의 registry 에 두므로 (§6) 그
  테스트와 `:222-239`·`:535-547` 은 고치지 않고 그대로 통과해야 한다. 고쳐야 한다면 지시서 §6 S9 다.

**V4.**
* ROADMAP 상태 행을 §11 의 종료 문구로 바꾸고, README 상태표에는 Phase 9 행 (`| 9 …`) 을 **추가** 한다 (V0 는 README
  를 바꾸지 않으므로 그 행이 아직 없다).
* README 에 런처 사용법을 넣는다.
* ARCHITECTURE §13 의 큰 흐름에 9 를 더하고, §2 디렉토리 목록에 `visual/`·`gui/` 를 더한다.
* `docs/PHASE9_ACCEPTANCE.md` (기록 표는 비워 둔다). **runbook 은 WSL2 기준이다** (#2 (d)).
  * **공통 설치 단계는 `docs/GATES.md` §11 을 가리키고 다시 적지 않는다** (`claude/gates-wsl2`, GitHub PR #34, merge
    `928a0a2`. GATES 의 줄 번호는 뒤의 PR 에서 바뀔 수 있으므로 줄이 아니라 절로 인용한다): Windows NVIDIA driver 하나 (WSL 안에 Linux driver 를
    설치하지 않는다, W12), WSL2 Linux 배포판, WSL 안의 CUDA Toolkit 12.4 (torch `cu124` 와 major 가 같아야 하고 12.4
    면 경고도 없다, W18), §11.4·§11.5 의 설치 순서 (CUDA Toolkit 12.4·gcc 확인 → torch `cu124` → gsplat → `pip install
    --no-build-isolation -r examples/requirements.txt` → minegs. #2 추천과 단계는 같고, §11 은 Toolkit 확인을 torch
    앞에 둔다), `MINEGS_GSPLAT_TRAINER`, gsplat CUDA kernel 의 JIT 확인.
    §11 은 E57 gate (0B·1·2) 를 위한 절이다. Phase 9 runbook 은 거기에 ffmpeg 와 COLMAP 4.0.4 (#10) 설치, minegs 의
    `[viz,export]` (아래), 작업 폴더 위치 (`~/…` 와 `/mnt/<drive>/…`), Windows 브라우저로 런처를 여는 법 (주소는 정확히
    `http://localhost:<port>` 나 `http://127.0.0.1:<port>` 이고 port 는 런처의 port 그대로다, §4.5), §4.5 의 기록 항목을
    더한다. V4 시점의 §11 이 이 문서가 읽은 `928a0a2` 와 다르면 그때의 §11 을 인용하고 다른 점을 적는다
    (**PO 확인**, §13.4 F14).
  * **`[viz,export]` 는 §11 과 일부러 다르다.** §11 (main `928a0a2` 의 §11.5·§11.7) 은 그 venv 에 `[viz]` 를
    넣지 않는다. §11.5 가 적은 이유는 trainer requirements 가 `viser` 를 버전 없이 설치하므로
    (`gsplat:examples/requirements.txt:8`) `[viz]` 의 `viser>=1.1.1,<1.2` 와 부딪칠 수 있다는 것이다. §11.7 은 Windows
    브라우저가 WSL2 안의 `127.0.0.1` 에 닿는지 확인되지 않았다는 것도 든다. Phase 9 는 그것을 §4.5 의 기록으로
    다룬다. Phase 9 는 #2 (d) 로 런처와 trainer 가 같은 interpreter 이므로 그 venv 에 `[viz]` 를 넣는다. `[export]`
    (zstandard, `pyproject.toml:50`) 는 런처의 export 단계 (§15.1 L5) 가 `.spz` 를 기본 version 4 (`cli/viz.py:127`)
    로 쓸 때 필요하다 (없으면 exit 4, §6). 둘은 trainer requirements 뒤에 설치해서 `<1.2` 가 이기게 하고, 설치 뒤
    `viser.__version__` 이 1.1.x 이고 `pip check` 가 깨끗한지 본다. 지금은 부딪치지
    않는다: PyPI 의 최신 viser 는 1.1.1 이고 [ran, `pip index versions viser`, 2026-12-16], trainer 의 nerfview
    (`gsplat:examples/requirements.txt:9`, `4538024`) 는 `viser>=0.2.1` 만 요구한다 [read, 그 commit 의
    `pyproject.toml`]. WSL2 에서는 실행하지 않았다 (NOT VERIFIED).
  * **gsplat 은 PyPI 의 `gsplat==1.5.3` 이다** (py3-none-any, 첫 CUDA 호출 때 WSL 안의 Linux CUDA Toolkit 으로 JIT, W2).
    release wheel (Linux cp310 포함) 은 버전에 `+pt…` 꼬리표가 붙어 (`1.5.3+pt24cu124` 등) preflight·run 의 고정값
    비교에서 거부되므로 쓰지 않는다 (W1a). release wheel 이 이미 설치돼 있으면 `pip install gsplat==1.5.3` 은 그것을
    바꾸지 않으므로 먼저 지운다 (`pip uninstall -y gsplat`, W1a). 설치 뒤 `importlib.metadata.version("gsplat")` 가
    정확히 `1.5.3` 인지 본다. 고정값과 그 비교는 바꾸지 않는다 (`train/backends/gsplat.py:67`).
  * **numpy 는 trainer 의 고정대로 1.x 로 둔다** (`numpy<2.0.0`, `gsplat:examples/requirements.txt:11`). 같은 venv 에
    `minegs[video]`·`minegs[all]` 을 넣지 않는다: `video` (그리고 그것을 담는 `all`) 는 공식 pycolmap 으로 fork 를 덮고,
    numpy 를 2 로 올려 fork 의 import 를 깬다 (W6 [ran, Linux]). minegs 를 설치한 뒤 numpy 가 2 미만이고 fork 가 import
    되는지 확인한다. WSL2 에서는 실행하지 않았다 (NOT VERIFIED).
  * 시각용 작업 폴더를 e2e config 와 공유하지 않는다는 주의도 적는다 (§14 끝). 정확한 버전은 runbook 에 적고 PO 첫
    실행이 기록한다 (§4.5).
* 이 문서 §12.
* 이 단계의 모든 문서 변경은 Phase 8 의 상태 문장 guard (`tests/test_phase8_h1_sample.py:1415-1451`) 가 세는 문장을
  두 번 쓰지 않는다. 그 테스트는 파일 전체에서 문장 수를 센다.

## 11. claim 경계와 종료 성숙도

**허용 (V4 뒤).** "Phase 9 visual video path (video / 360 / image set → SfM → 3DGS, NOT METRIC) and local launcher
(127.0.0.1): implemented and structurally tested (G1)". 함께 적어야 하는 것: "NOT METRIC (SFM_INTERNAL, arbitrary
scale); real GPU training of a visual run NOT RUN by CI; Theta preset unverified until the PO record; PO desktop
route (WSL2) NOT VERIFIED until the PO record; native Windows NOT VERIFIED; human review NOT PERFORMED". #2 (d) 에서 PO
기록은 WSL2 경로의 기록이므로 그 기록 뒤에도 "native Windows NOT VERIFIED" 는 남는다 (§9, **PO 확인**, §13.4 F8).

**금지.**
* 시각용 결과를 "metric"·"accurate"·"validated"·"measured" 라고 부르는 것. 단 "NOT METRIC" 표시는 필수다.
* "Theta supported" (PO 의 실제 Theta 파일 기록 전).
* "works on Windows" (native Windows 실행 기록 전. #2 (d) 의 PO 기록은 WSL2 경로만 덮는다, §9, §13.4 F8).
* 시각용 결과의 길이·면적·부피 숫자, 시각용 화면·파일의 m·m²·m³.
* 시각용 경로를 측정 경로·dataset·G2 와 엮는 모든 문구.
* 기존 금지 (Phase 8 §11): viewer·export validated, SuperSplat 등 외부 도구 호환, G2 passed, change·before/after.
* implemented 를 validated 로 쓰는 것 (ROADMAP §0).

**이 문서 시점.**

```
Phase 9 contract:                         FROZEN (C0; PO 결정 2026-12-16, 효력은 PO 의 merge 부터)
Phase 9 implementation:                   NOT STARTED
Visual path (video / 360 / image set):    NOT IMPLEMENTED
Real ffmpeg + COLMAP in CI:               NOT RUN (COLMAP 은 CI 에서 한 번도 실행되지 않았다)
Launcher:                                 NOT IMPLEMENTED
Windows desktop route:                    DECIDED: WSL2 안 native (#2 (d)); NOT RUN
Theta preset:                             DECIDED (#5), unverified
Human review:                             NOT PERFORMED
Reference inputs (O-18):                  DECIDED (§5.1 2b, R20); NOT IMPLEMENTED (V1, V-T62·V-T63)
Phase 8 / Phase 3 status:                 변경 없음
```

**V4 뒤 허용되는 종료 성숙도** (지시서 §0 의 블록 그대로).

```
Phase 9 (visual video path + launcher):  implemented and structurally tested (G1)
Visual path (video / 360 / image set):    IMPLEMENTED — NOT METRIC (SFM_INTERNAL, arbitrary scale)
Real ffmpeg + COLMAP:                     EXECUTED in CI on a synthetic clip (CPU)
Real GPU training of a visual run:        NOT RUN by CI (PO desktop run recorded separately)
Launcher (127.0.0.1):                     IMPLEMENTED (visual path stages, viewer, export)
Metric claims from visual runs:           IMPOSSIBLE BY DESIGN (refused by every metric consumer)
Human review:                             NOT PERFORMED
```

"refused by every metric consumer" 는 §5.1 의 모든 입구 (지시서 목록 밖의 `dataset centerline-extract` 포함, #15),
#14 (ii'), reference 자리 (O-18, §5.1 2b) 에 테스트 (V-T1–V-T11·V-T59·V-T60·V-T62·V-T63) 가 있을 때만 쓴다. 그 말이
덮는 것은 셋이다.
1. **minegs 가 쓴 시각용 파일.** 모두 `comment minegs frame=SFM_INTERNAL` 을 가지고 PRED·입력 자리의 metric 소비자가
   거부한다 (#14 (i), §5.1 2). reference 자리는 아래 3 이다.
2. **minegs 밖에서 frame comment 만 잃은 시각용 모델과 export** (외부 도구로 다시 저장, `.splat`·`.spz` 를 3DGS PLY 로
   되돌림). base 에서는 metric 소비자가 그런 PLY 를 `LOCAL_METRIC` (eval) 이나 `TLS_GLOBAL` (centerline) 로 받았다
   (`eval/geometry/evaluate.py:76-79`; `cli/dataset.py:230`; §2.3 E2b·E3b·E4a·E5a·E11). #14 (ii') 뒤에는 3DGS property
   를 가진 `UNKNOWN` PLY 를 raw PLY diagnostic 경로가 모두 거부한다 (§5.1 2a, §14 R15·R16). `eval volume`·`eval change`
   는 section record 만 읽고, 시각용 PLY 에서 record 를 만드는 `eval sections` 가 거부하므로 함께 덮인다 (§5.1 2a).
3. **reference 자리** (`eval geometry --tls-ply`·`eval register --reference-ply`, §2.3 E2d·E14a). base 에서는 둘 다
   시각용 PLY 를 비교 기준으로 받아, `--diagnostic` 의 mm·`_m` 숫자와 정합 잔차 (manifest 의 `registration.rmse_m` 등,
   `dataset/from_sfm.py:431-437`) 를 냈다. O-18 (§14 R20, V1) 뒤에는 1 의 파일 (`SFM_INTERNAL`) 과 2 의 파일 (3DGS
   property 를 가진 `UNKNOWN`) 을 reference 로 주면 `eval geometry` 는 `--diagnostic` 에서도, `eval register` 는 언제나
   거부한다 (§5.1 2b).

#14 가 (i)+(ii') 로, O-18 이 §5.1 2b 로 정해졌으므로 (2026-12-16) V4 는 블록 아래에 잔여 문장을 붙이지 않는다. 초안이
"(i) 만" 일 때 붙이려던 문장 (comment 를 잃은 PLY) 도, 첫 freeze 편집이 O-18 이 열린 채 V4 에 이를 때를 위해 적었던
문장 (reference cloud 를 frame 으로 거부하지 않음) 도 쓰지 않는다. 이 말이 덮지 않는 것은 둘이다.
* 3DGS property 까지 버리고 점 좌표만 남긴 PLY 는 파일로는 스캐너 점군과 구별되지 않는다. 그것은 minegs 가 쓴 시각용
  파일이 아니라 다른 도구가 만든 새 점군이고, PRED 자리에서는 raw PLY 의 기존 규칙 (diagnostic 전용, claim 없음) 을
  따른다. reference 자리에서는 3DGS property 가 없는 `UNKNOWN` reference 의 판정이 base 그대로다 (`eval geometry` 는
  `--diagnostic` 에서만 note 와 함께 받고, `eval register` 는 frame 을 보지 않는다, §5.1 2b).
* frame comment 를 metric frame (`TLS_GLOBAL`·`LOCAL_METRIC`) 으로 고쳐 쓴 시각용 파일. `read_ply` 는 frame 을 comment
  에서 읽고 (`core/pointcloud.py:218-220`) 3DGS property 판정은 `UNKNOWN` 에만 하므로 (§5.1 2a·2b) PRED·reference 자리의
  어느 frame 판정도 그것을 알아보지 못한다 [read]. 라벨을 잃은 파일이 아니라 거짓 선언을 단 파일이고, 이 계약은 그것을
  막는 규칙을 두지 않는다.

다른 Phase 의 상태 줄은 바뀌지 않는다 (지시서 §7.1).

## 12. 구현 기록 (구현 단계에서 채운다)

### 12.1 checkpoint

| checkpoint | 내용 | 테스트 | 같은 PR 의 문서 |
|---|---|---|---|
| V0 | 이 문서 초안, PO 결정과 리뷰를 반영한 뒤 freeze. **freeze 기록**: PO 결정 2026-12-16 을 §13 에 반영, 개정 표시 소절 Phase 8 §12.8·Phase 3 §17.7, ARCHITECTURE §14 freeze 기록, ROADMAP 행 "계약 frozen (C0)". 효력은 PO 의 merge 부터. O-18 은 첫 freeze 편집 뒤 merge 전에 PO 가 정했다 (2026-12-16, §5.1 2b, §14 R20, 구현은 V1). 열린 채 보고: §13.4 F1–F15 | — (문서만, CI green) | §10 V0·freeze |
| V1 | 시각용 학습 문, `visual train`·`visual run` (`--data-factor` 포함), Theta preset, up 축 추정, metric 소비자 거부 (#15·#14 (ii') 의 거부 추가와 O-18 의 reference 자리 거부 (§14 R20) 포함), `visual-real` job (COLMAP 4.0.4) | V-T1–V-T4, V-T6–V-T10, V-T12–V-T31, V-T50–V-T53, V-T59–V-T63 (V-T7·V-T22·V-T29 는 V1 부분) | §10 V1 |
| V2 | `viz view-visual`, `viz export-visual`, `VisualExportRecord`, verify-export 확장, 단위 guard | V-T5, V-T7, V-T22 (view·export 부분), V-T29, V-T32–V-T36, V-T54 (verify-export 부분) | §10 V2 |
| V3 | `minegs gui`, allowlist·validator·취소·상태, gate 9 | V-T11, V-T22 (런처 부분), V-T37–V-T49, V-T54 (런처 부분)–V-T58 | §10 V3 |
| V4 | hostile review 한 번, `PHASE9_ACCEPTANCE.md`, 문서 마감 | 전체 G1 | §10 V4 |

실제 commit: (구현 단계에서 채운다)

**V1** (branch `claude/phase9-v1`). batch 1–3 (WP1a–WP6c 와 세 batch review) 은 main `441b2f0` 위에서 만들었고, 그
뒤 main `cc1c2f0` (Phase 10 M0) 과 그 위의 `claude/phase3-crop-rig` (`3d72fd5`·`cbd1730`, PR #38, P10-14 (b)) 위로
rebase 했다 (PO 결정 2026-12-17, §12.7). 아래 hash 는 rebase 뒤의 것이고, 괄호 안은 WP 의 hand-back 과 scratch log 가
쓰는 rebase 앞의 hash 다. branch push 는 모든 job 을 돌리므로 (`ci.yml:3-6`) CI 는 push 한 commit 에서만 돌았다.

| commit | WP | 내용 | CI |
|---|---|---|---|
| `37db733` (`4b55680`) | WP1a | `VisualRunRecord`·`check_visual`, 모델 PLY 라벨, §5.2 wording guard, 첫 test fakes | push 하지 않음 |
| `c34dfc1` (`6dbf12c`) | WP1b | 쓰기 잠금, 도구 probe, 표시용 up 축, 시각용 프로파일 | push 하지 않음 |
| `7475ed6` (`5844e81`) | WP2a | `trainer_input/` builder 와 입력 쪽 대체 실행 (`StandInSfm`) | push 하지 않음 |
| `b9129e5` (`6b81c8e`) | WP2b | gsplat v1.5.3 Parser·trainer 를 흉내 내는 `StandInTrainer` | push 하지 않음 |
| `8c6581e` (`6857ebd`) | batch 1 review | strict record load, `.partial`·tree walk 수정, 한글을 아는 guard | push 하지 않음 |
| `bd267f5` (`f72b265`) | WP3a | 학습 문 library (`train_visual`) | push 하지 않음 |
| `928f119` (`db748a2`) | WP3b | `visual train` CLI, 실패 경로, write-once, CUDA 확인, native 경로 | push 하지 않음 |
| `b907faa` (`2b4fc41`) | WP4a | `visual run` 단계 실행·판정·재개 | push 하지 않음 |
| `85f0927` (`07cb1fc`) | WP4b | 도구 경계, 잠금 경합, `visual run` 의 CUDA, CLI 표면 (테스트만) | push 하지 않음 |
| `d14b5ff` (`4975003`) | batch 2 review | 잠금 아래의 stage process, 재개 고정, train 단계 거부 문구 | push 하지 않음 |
| `d1d1e6e` (`7a15eab`) | WP5 | THETA 투영 증거, 2:1, video360 의 G1 (a) | push 하지 않음 |
| `ba3c416` (`a8c989b`) | WP6a | `to_tls`·`centerline-extract` 의 2a·R9 거부 (R9·R15·R16) | push 하지 않음 |
| `7ee96f3` (`a915cfd`) | WP6b | `eval geometry --diagnostic`·`eval register` 의 R20 거부 | push 하지 않음 |
| `3c0edb9` (`683d3d2`) | WP6c | 기존 측정 경로 거부 위의 분리 테스트 (테스트만) | push 하지 않음 |
| `d891ecc` (`b2080bb`) | batch 3 review | THETA 증거 reader 가 어떤 첫 box·XML 오류에도 fail-closed | push 하지 않음 |
| `109bebb` | WP-R | P10-14 crop 이름에 V1 테스트를 맞춤 (테스트만, §12.3) | push 하지 않음 |
| `ea4204c` | WP7 | V-T50 (visual-real), conftest hook, `visual-real` job, Phase 9 CI smoke | run `50070524307`: core 3.10·3.11·3.12 red (각 17 failed, 아래), visual-real·viz·dockerfiles green |
| `0cd9be5` | WP7 CI | help·usage 를 읽기 전에 SGR 색 코드를 지움 (branch 에서 새로 만든 테스트 셋과 smoke) | run `50075817439`: 여섯 job green |
| `4234fb6` | WP8 | V-T7 (record·help·화면), `visual` group help, README:383, ROADMAP §6 행 | run `50089356084`: 여섯 job green |
| `4a4d6bc` | WP9 | 이 §12 기록, 새 테스트 docstring 하나의 정정 (§12.3) | run `50111410309`: 여섯 job green |
| `173b0cd` | batch 4 review | V-T7 literal 검사를 `minegs/visual/` 아래 전체로 (재귀), COLMAP recipe 파일과 그 hash 의 캐시 key, 매 실행의 COLMAP commit 확인, §12 정정 (§12.4) | run `50126079578`: 여섯 job green (visual-real 은 key 가 바뀌어 cold) |
| `a41402d` | final review | `visual train` 의 `.partial` 입력 거부, `check_visual`·`visual run` 의 읽기 오류를 거부 (2) 로, THETA 증거 줄을 단계 앞으로, V-T12–V-T24 여덟 행의 CLI exit code 테스트, 시각용 코드의 순위 낱말·"모든 소비자" 주장 검사, §12 정정 (§12.4) | run `50145906778`: 여섯 job green. PR #39 의 run `50155097784` 도 여섯 job green |
| `64f55ee` | main merge | PR #38 의 squash `7eb283b` 를 merge commit 으로 가져옴. 트리는 `a41402d` 와 같다 (충돌 하나: 이 문서의 §12, 이 branch 의 글로 풂) | 아래 commit 과 함께 push 했다 (CI 는 그 commit 에서) |
| 이 commit | PO 결정 기록 | PO 결정 2026-12-20 (§12.2 2, §12.5, §12.6) 과 PR #39 의 경과 | push 뒤에 확인한다 (이 표에 적지 않는다) |

`ea4204c` 의 red 는 한 원인이다: GitHub Actions 에서 typer 가 색을 강제해 (`GITHUB_ACTIONS` → `rich_utils` 의
`FORCE_TERMINAL`) help·usage 의 option 이름을 SGR 코드로 나눴고, V1 CLI 테스트 17 개가 `--kind` 같은 조각을 찾지
못했다. 같은 17 개가 로컬에서 `GITHUB_ACTIONS=true` 로 재현됐고 `0cd9be5` 가 고쳤다 (S11 에 닿지 않음).

V1 PR 은 #39 다. 2026-12-17 에 #38 위에 쌓은 draft 로 열었다 (base `claude/phase3-crop-rig`, #38 보다 먼저
merge 되지 않게). #38 은 PO 의 지시로 2026-12-20 에 squash merge 됐고 (main `7eb283b`, 트리는 `cbd1730` 과
같다), main 을 merge commit `64f55ee` 로 가져온 뒤 (rebase·force-push 없음, 트리는 `a41402d` 와 같다) PR 의 base 를
main 으로 바꿨다. PO 결정 2026-12-20 은 §12.2 2·§12.5·§12.6 에 적었다.

### 12.2 구현하며 정한 것

(구현 단계에서 채운다. 지시서 §6 의 "STOP 이 아닌 것" — 줄 번호만 밀린 인용, 내부 helper 이름, 모듈·테스트 분할, 런처
배치·문구, 로그 줄 수, 합성 장면, up 축 추정 방식 — 과 이 문서가 V 단계로 넘긴 값 (grace, L, τ, τ_rot, 합성 경로의
특이값 비율 하한, 정확한 정규식, preset 문자열, `trainer/ckpts/` 보존 여부) 을 근거와 함께 적는다.)

**V1.** WP 마다 hand-back 에 적은 결정을 모았다 (D 번호는 V1 구현 계획의 결정 번호다). 모두 fail-closed 쪽이다.
"**PO 확인**" 은 계약의 빈틈이나 충돌을 해석으로 메운 것이라 PO 가 정한다 (지시서 §7.3 "PO 결정 필요").

*1. 이 문서가 V 단계로 넘긴 값*

* **L, τ, τ_rot, 특이값 비율 하한 (D3–D6).** 공식과 배수는 실제 도구를 처음 돌리기 전 (2026-12-16) 에 정했고 관측 뒤에
  바꾸지 않았다 (지시서 §6 S6·S10). 값은 테스트가 도구를 부르기 전에 장면 정의에서 계산한다
  (`tests/visual_scene.py::thresholds`).
  * **L** = ⌈0.75 × 렌더한 view 수⌉ (pinhole 은 프레임, 360 은 파노라마 × crop 8): video 40 → **30**, video360 96 →
    **72**. 모든 view 가 이웃과 겹치게 만든 장면이고, 25 % 는 프레임 선택 (blur 60·dHash 6, `visual run` 이 바꾸지
    못함) 이 떨어뜨릴 몫이다. 이 합성 장면에 대한 fixture 기대치이지 품질 threshold 가 아니다 (§9 (b) 3, §13.4 F11).
  * **τ** = 10 · d̄ / f (render 단위, view 전체의 최댓값과 비교). d̄ 는 pinhole 에서 프레임마다 주점 광선 길이의
    중앙값, 360 에서 파노라마마다 heading 기준 8 방향 (yaw k·45°, pitch 0) 광선 길이의 중앙값이다. f 는 pinhole 500,
    360 crop 600. video **τ = 0.058772** (d̄ 2.93861), video360 **τ = 0.044904** (d̄ 2.69426). 깊이 d 에서 중심 오차
    δ 는 이미지 점을 약 f·δ/d px 옮기므로 τ 는 10 px 이동 예산이고, SIFT 와 bundle adjustment 의 약 1 px 재투영
    잡음의 10 배쯤이다 (§9 (b) 5). 360 의 8 방향을 world yaw 로 읽으면 d̄ 2.7326·τ 0.04554 (1.4 % 느슨) 이고, V1 은
    crop 광축인 heading 기준을 쓴다.
  * **τ_rot** = atan(10 / 600) = **0.95484°**: 같은 10 px 예산을 crop focal 에서 각도로 쓴 것이다. 거울상은 약 180°,
    직선 경로의 roll 모호성은 3.6° (§9 (b) 6) 라 둘 다 멀리 밖이다. 첫 scratch probe 에서 `az_sign` 을 +1 로 바꾼 거울상은
    up 이 179.8° 뒤집히고 forward 는 0.2° 였다 [ran]. forward 만 보면 거울상을 통과시키므로 V-T50 은 up 과 forward 를
    함께 본다.
  * **특이값 비율 하한**: s_k = 렌더한 파노라마 중심의 중심화 N×3 행렬의 k 번째 특이값 / √N. **s3/s1 ≥ 0.05**, 그리고
    도구를 부르기 전의 장면 자체 검사로 **s3 ≥ 4τ**. det +1 정렬은 거울상 rank-3 집합에 RMS 약 2·s3 를 남기므로
    s3 ≥ 4τ 면 거울상의 잔차는 8τ 이상이다 (§9 (b) 6 (i)). video360 경로는 s3/s1 = 0.1165, s3 = 6.51τ, 특이값
    (2.5116, 0.3230, 0.2925) 이다. pinhole 경로의 특이값 (2.6644, 0.2507, 0.2029) 은 기록만 한다. 첫 360 경로 후보는
    s3/s1 0.079·s3 4.35τ 였고, 도구를 부르기 전에 (`thresholds()` 만 보고) 지금 경로로 바꿨다. 관측 뒤의 변경이 아니다.
* **합성 장면 (D2, 지시서 §6 "STOP 이 아닌 것").** 반폭 (6, 2, 1.5) 의 상자 방, 3 octave hash 텍스처 (cell
  0.5/0.17/0.06, 가중 0.45/0.35/0.20), 픽셀마다 광선 추적. pinhole: 40 프레임 640×480, f 500, x = linspace(−4.5, 4.5),
  y = −0.8 + 0.30 sin(2πk/13), z = 0.35 sin(2πk/17 + 0.7), yaw 90 + 25 sin(k/3)°, 수평. 360: 파노라마 12 장 2048×1024,
  x = linspace(−4, 4), y = 0.45 cos(2πk/4.4), z = 0.40 cos(2πk/5.5), heading 20 sin(2πk/7)°. 둘 다 2 fps (추출 기본값,
  추출 프레임 k = 렌더 k−1) 로 libx264 crf 12 yuv420p 인코딩. 360 렌더는 `PanoConvention` 을 쓰지 않고 GPano 정의로
  따로 구현했다 (경도 = u/W·360 − 180, heading 기준 +z 에서 시계방향; 위도 = 90 − v/H·180). 클립은 테스트가
  `tmp_path` 에 만든다.
* **정확한 정규식 (D28, 이 문서는 V2 에 넘김; PO 확인).** V-T7 의 V1 부분에 필요해서 §5.2 의 목록을 그대로
  `viz/wording.py` 에 먼저 더했다. §14 의 "`viz/wording.py` (V2, §5.2)" 와 §5.2 의 "정확한 정규식은 V2 가 … §12.2 에
  적는다" 보다 앞선다. 모두 `re.IGNORECASE`: `\d\s*(mm|cm|km|m)\b`, `\d\s*(m²|m³|m\^?[23])`, `\b(metre|meter)s?\b`,
  `\bm(²|³)?\b`, `\bmetric\b`, `\baccurate\b`, `\baccuracy\b`, `\bvalidat(e|ed|es|ion)\b`,
  `\bmeasur(e|ed|es|ement|ing)\b`, `측정됨`, `정확`, `검증됨`. key 꼬리 `_m$|_m2$|_m3$` (대소문자 무시).
  * 읽는 방식 (batch 1 review 추가): 문자열 하나를 넷으로 읽는다. 쓴 그대로, `_` 를 공백으로, 그리고 둘의 NFKC. 각
    pattern 과 Phase 8 `FORBIDDEN` 은 Unicode 판과 `re.ASCII` 판으로 시도한다. `\b` 는 snake_case 를 나누지 않아
    `span_m`·`measured_count` 가 빠지고, Python 의 Unicode `\b` 는 한글을 단어 문자로 세어 `5m입니다`·`metric으로`·
    `after로` 가 빠진다. NFKC 는 `5㎡`·전각 `３ｍ` 를 일반 표기로 바꾼다. ASCII 글에서 ASCII 판은 hit 를 늘리지 않는다.
  * whitelist 는 `NOT_METRIC_BANNER` ("NOT METRIC — arbitrary scale") 와 `VISUAL_RUN_PURPOSE` 둘이고 `viz/wording.py`
    에만 있다. key 는 정확히 `metric` 하나만 면제다 (`Metric`·`is_metric` 은 걸린다). Phase 8 `WHITELIST` 는 시각용
    검사에서 아무것도 면제하지 않는다. Phase 8 의 `FORBIDDEN`·`WHITELIST`·`violations` 는 그대로다.
  * 이 목록이 잡지 못하는 것은 §12.6 에 적었다.
* **preset 문자열 (D1).** `THETA_PRESET_SOURCE = "theta preset v1 (unverified; docs/PHASE9_CONTRACT.md §5.5)"`,
  `THETA_PRESET = PanoConvention(az_sign=-1, el_flip=False, az_offset_deg=180.0, source=THETA_PRESET_SOURCE,
  vendor="RICOH THETA")`. "theta preset" 과 "unverified" 를 담고 두 guard 를 통과한다.
* **`trainer/ckpts/` 보존 (D12).** upstream 이 쓴 것 가운데 `ply/` 만 지우고 나머지 (`ckpts/`, `stats/`, `cfg.yml`,
  renders, videos, tb) 는 남긴다. 그 파일들은 `read_ply` 의 첫 줄 규칙으로 PLY 가 아니어서 트리 walk 가 PLY 로 읽지
  않고, ckpt 는 upstream 실행의 증거다. `stats/` 의 어떤 값도 record 에 들어가지 않는다.
* **grace.** 런처 취소의 grace (AD-16) 는 V3 의 값이다. V1 에는 둘이 있다: `TRAINER_STOP_GRACE` 10 s (interrupt 뒤
  trainer 자식을 SIGKILL 하기 전) 와 `STAGE_STOP_GRACE` 10 s (stage process, 아래 3).
* **로그 줄 수 (D18).** 처리된 학습 실패는 `visual/<id>.failed.log` 를 남기고 끝 20 줄을 화면에 보인다.
* **up 축 추정 (D7, `mean_camera_up_v1`, §5.6).** 등록된 이미지마다 (360 은 crop 마다) digest 가 덮는 TXT 모델에서
  `R_world_from_cam @ (0, −1, 0)` 을 구해 가중 없이 평균한다. `inputs.mean_up` 은 정규화 전 평균, `inputs.camera_count`
  는 이미지 수다. R 은 u = mean/|mean| 을 +z 로 보내는 Rodrigues 회전 (축 u×z, 각 atan2(|u×z|, u·z)) 이다. 축의
  길이 |u×z| 가 1e-9 보다 작으면 u·z > 0 에서 단위 행렬, u·z < 0 에서 x 축 반 바퀴 diag(1, −1, −1) 이다 (거울
  diag(1, 1, −1) 이 아니다). 평균의 길이가 1e-6 보다 작거나, 등록 이미지가 없거나, 회전이 유한하지 않으면 쓰기 전에
  ContractError 다. record 는 정규직교·det +1 (1e-6), 0 < |mean_up| ≤ 1 + 1e-9, R·(mean_up/|mean_up|) = +z
  (atol 1e-6) 를 검사한다. 모델 파일은 돌리지 않는다.
* **K 고정 probe (D11, §5.4).** COLMAP 4.0.4 는 `ba_refine_*` 가 0 이면 `GlobalMapper.skip_retriangulation` 없이도
  crop K 를 600 그대로 둔다 [ran, scratch probe]. 옵션은 §5.4 대로 넘긴다. visual-real 의 360 실행에서 crop camera
  8 개는 모두 600 이고 `crop_intrinsics_drift` 의 차이는 0 이다 (§12.5).

*2. 해석 (PO 확인)*

* **D21 video360 은 `--camera theta` 가 있어야 한다.** 없으면 쓰기 전에 `a 360 run needs --camera theta` 로 거부한다.
  다른 convention 이 없고, `--pano-*` 는 열지 않으며 (§15.1), `build_frameset` 은 암묵 convention 을 거부한다. 결과로
  런처에서 360 에 preset `none` 을 고르면 언제나 거부된다 (V3).
* **D27 `--stop-after` 와 Phase 8 의 `\bafter\b`.** §6 이 option 이름을 freeze 했고, §5.2 가 적용하는 Phase 8
  `FORBIDDEN` 은 `after` 를 거부한다. V1 은 Phase 8 검사에 주는 help 에서 낱말 그대로의 토큰 `--stop-after` 하나만
  뺀다. §5.2 의 모든 pattern 은 고치지 않은 help 전체 (option 이름·choice·metavar·기본값) 를 읽는다. 테스트가 면제를
  그 한 토큰으로 묶는다: `--stop-after` 는 `visual run` 의 help 에만 한 번 나오고, 거기서 Phase 8 에 걸리는 것은
  `after` 하나뿐이다. 코드의 문자열 literal 에서도 그 literal 하나만 Phase 8 단어에서 면제다 (`cli/visual.py` 에만).
* **D28** (위 1 의 정규식): V2 표시보다 먼저 V1 에 넣었고 한글·NFKC·`_` 읽기를 더했다.
* **D39 ROADMAP 의 Phase 9 상태 행 (:35).** "계약 frozen (C0), NOT IMPLEMENTED" 그대로 둔다. §10 V1 이 그 행을 나열하지
  않고 §10 V4 가 다시 쓰며, Phase 7 의 C1–C3 선례와 같다. V4 까지 그 행은 V1 의 실제 상태보다 뒤처진다.
* **D9 COLMAP 빌드 flag.** §5.10 의 넷 (`GUI_ENABLED`·`OPENGL_ENABLED`·`CUDA_ENABLED`·`TESTS_ENABLED` 를 OFF) 에
  `-DONNX_ENABLED=OFF`·`-DCCACHE_ENABLED=OFF` 를 더했다 (Release, Ninja). ONNX 는 SIFT·global 경로가 쓰지 않는
  learned-feature 지원이고, 켜 두면 configure 가 onnxruntime 을 내려받는다. 실제 도구를 처음 돌린 로컬 4.0.4 도 같은
  flag 로 빌드했다.
* **stage process (batch 2 review, 아래 3 의 "쓰기 잠금").** Phase 3 코드를 바꾸지 않고 (#18) Phase 3 이 띄우는
  ffmpeg·COLMAP 을 잠금 아래 두려고, frame·SfM 단계를 잠금을 넘겨받은 자식 interpreter 에서 돌린다. 계약에 없던
  process 구조이고 V3 런처의 취소 (AD-16) 와 이어지므로 PO 에게 보인다.
* **PO 결정 (2026-12-20, PR #39).** 위의 D21·D27·D28·D39·D9·stage process 와 §12.6 의 쓰기 잠금 한계의 기록은
  택한 대로 승인됐다. train 단계의 완료 판정이 `execution.runner`·`real_training_execution` 을 비교하지 않는 것
  (아래 3 의 `visual run`, AD-14 그대로) 도 택한 대로 둔다. PO 의 이유: 대체 trainer 로 학습한 run 은 CLI 로 만들 수
  없다 (CLI 에 대체를 여는 flag·환경 변수가 없다, §5.3 8). 완료 조건 1 은 부분 충족이다 (§12.5).

*3. 구현 결정*

**record 와 `check_visual` (WP1a, batch 1 review; §4.2, AD-2, AD-10).**
* `VisualRunRecord.from_dict` 는 최상위 key 가 하나라도 없으면 "the record does not carry <key>" 로 거부한다. 기본값은
  keyword 생성에만 쓴다. Literal·bool 필드 (metric, config_matches_request, normalize_world_space, viewer_disabled,
  masks_used_by_trainer, applied_to_model_file, exit_code, data_factor 둘, sh_degree, `real_*_execution`, el_flip,
  fix_intrinsics, torch_cuda_available) 는 JSON 타입 그대로만 받는다 (`"metric": 0` 은 거부). pydantic 2.14 는
  Literal 에 `strict` 를 걸 수 없어 (RuntimeError) 정확한 타입을 보는 `BeforeValidator` 를 썼다.
* schema 가 지키는 불변식 (손으로 고친 record 는 `check_visual` 이 거부): `model.path == model/<visual_id>.ply`;
  `parent_ids == [frameset_id, sfm_id]`; provenance asset 은 run 디렉터리 안의 상대 경로; `profile.data_factor ==
  trainer_input.data_factor ∈ DATA_FACTORS[kind]`; `downscale.mode` 가 none ⇔ data_factor 1; `sparse_txt_model_sha256
  == sfm.model_sha256`; `rig_frames`·`crop_intrinsics_drift` 는 video360 만; `camera_preset`·`preset_status` 는 함께
  있거나 함께 없음; theta 는 video360 과 `pano_convention` 이 있을 때만; `projection_evidence` 는 theta 일 때만;
  `source_tree_sha256` 은 디렉터리 SOURCE 만; `exit_code` 0; runner `^(native|substituted_<name>)$`; argv 는
  `<python>`·`<upstream_trainer>` 로 시작하고 `--data_dir trainer_input`·`--result_dir trainer` 가 한 번씩, 절대 경로
  없음; `claims == []`; 개수는 0 보다 큼.
* AD-9: `real_training_execution` 은 runner native, `torch_cuda_available` true, gsplat `PINNED_GSPLAT`, trainer sha
  `UPSTREAM_TRAINER_SHA256`, exit 0 일 때만 true 다. 대체 runner 의 record 는 언제나 false 다.
* `check_visual` 은 경로를 resolve 한 뒤 `.partial` 이름을 본다 (`.`·`<id>.partial/model/..`·symlink 로 닿아도 거부).
  트리 walk 는 목록을 읽지 못하면 거부하고 (`os.walk(onerror=…)`), 디렉터리 symlink 와 FIFO 같은 비정규 파일도
  거부한다. `trainer_input/sparse` 는 `0/` 하나, `sparse/0` 은 `.bin` 셋만 담아야 한다.
* PLY 판정 (D32): `read_ply` 의 첫 줄 규칙 그대로 (`readline().strip() == b"ply"`, 확장자 무관, 앞부분만 읽음). 계약
  문구 ("첫 바이트가 `ply` + 줄바꿈") 보다 많은 파일을 PLY 로 본다. 라벨은 header 에 `comment minegs frame=SFM_INTERNAL`
  줄이 있고 `read_ply` 의 규칙 (마지막 `comment <w> frame=`) 으로도 `SFM_INTERNAL` 일 때만 인정한다.
* `label_sfm_internal` 은 format 줄 바로 뒤에 한 줄을 넣고 나머지 바이트를 그대로 복사한다. frame comment 가 이미
  있으면 거부, 출력은 배타적 생성, header 는 줄 64 KiB·전체 1 MiB 까지.
* `VERBATIM_PATHS` (guard 가 값을 보지 않는 자리) 에 `source.pano_convention.vendor` (사용자의 `--pano-vendor` 일 수
  있음), `trainer_input.downscale.pillow` (버전), `trainer_input.sparse_bin_sha256.*` (값만; key 는 검사) 를 더했다.
* `crop_intrinsics_drift` 의 K 는 [fx, fy, cx, cy] 목록이다 (모양은 계약이 정하지 않음). 등록된 crop 만, (camera_id,
  record K) 마다 한 항목, 판정 없이 기록한다.

**쓰기 잠금 (WP1b, WP3a, batch 2 review; §4.1, D42).**
* POSIX 는 `flock(LOCK_EX|LOCK_NB)` 의 `BlockingIOError` 만 경합이다. Windows 는 `msvcrt.locking(LK_NBLCK, 1)` 을
  offset 0 에 걸고 EACCES·EDEADLK 가 경합이다. 경합은 "another minegs process is writing in <dir>; nothing was
  written or deleted", 그 밖의 OSError 는 "could not take the write lock in <dir> (<strerror>); …" 이고 둘 다
  ContractError (2) 다.
* 잠금 파일은 'ab'·buffering 0 으로 열고, 읽거나 쓰지 않으며, 해제 뒤에도 지우지 않는다 (지우면 방금 그것을 연
  process 와 경쟁한다). 디렉터리는 만들지 않는다. descriptor 는 상속되지 않는다 (PEP 446).
* 자식과 잠금 (batch 1 review finding 6 을 WP3a 가 닫음): process 가 쥔 잠금의 registry (`held_lock_fds()`,
  `holds_lock()`) 를 두고, native trainer 는 `Popen(pass_fds=held_lock_fds())` 로 잠금을 받는다. flock 은 열린 파일
  description 에 붙으므로 minegs 가 SIGKILL 되어도 trainer (와 그 자식) 가 끝날 때까지 잠금이 남는다.
  `run_prepared_training`·`clean_stale_visual_partials` 는 호출자가 그 잠금을 쥐지 않았으면 거부한다.
* stage process (batch 2 review finding 3; WP4a 가 "닫을 수 없는 한계" 로 적었던 것을 대신함): POSIX 에서 주입한
  추출기가 없는 동영상 파일의 frame 단계와 주입한 SfM executor 가 없는 SfM 단계는 `sys.executable -c <boot>` →
  `minegs.visual.stage_process.child_main` → `run.run_stage_in_child` 로 자식 interpreter 에서 돈다. 자식은
  `pass_fds = (held_lock_fds(), 결과 pipe)`, stdin DEVNULL, 상속한 환경으로 뜨고 Phase 3 의 `build_frameset`·`run_sfm`
  을 바꾸지 않고 `<stage>.partial` 에 부른다. `visual run` 은 기다렸다가 `.partial` 의 record 를 읽고 이름 바꾸기와
  지우기를 직접 한다 (AD-10 그대로). 결과는 pipe 의 JSON 한 개이고, 오류는 종류대로 다시 올린다 (minegs 오류는 가장
  가까운 class 라서 exit 2·4 가 그대로, `CalledProcessError` 는 경계에서 2, OSError, KeyboardInterrupt, 그 밖은 자식
  traceback 을 단 RuntimeError 로 exit 1 = 버그). 결과가 없으면 (죽음·crash·깨진 출력) signal 이나 exit code 를 짚는
  ContractError 다. interrupt 에는 SIGINT → `STAGE_STOP_GRACE` → SIGKILL 뒤 거둔다. 자식은 부모와 같은 `minegs`
  package 를 쓰고 다르면 거부한다. 주입한 seam, 디렉터리 SOURCE (도구 없음), native Windows (`pass_fds` 없음) 는
  process 안에서 돈다.

**도구 probe 와 프로파일 (WP1b, WP3a; §5.7, §5.9).**
* `ffmpeg_version_probe` (D14): PATH 에 ffmpeg 가 없으면 null, `-version` 이 0 이 아니거나 OSError·timeout (30 s)·빈
  stdout 이면 `"unknown"`, 아니면 stdout 의 첫 비어 있지 않은 줄 (자르지 않음). probe 가 null 이 아니면 `"unknown"`
  까지 `stamp(tools={"ffmpeg": …})` 에 넘긴다 (계획은 "줄을 읽었을 때만" 이었고 §4.2 의 "같은 값" 을 따랐다). 그래서
  `provenance.tool_versions.ffmpeg` 와 `source.ffmpeg_version_probe` 는 언제나 같고 "Hyper fast …" 가 들어가지 않는다.
* `torch_cuda_available`: torch import 실패 → null, `cuda.is_available()` 예외 → false. gsplat·torch 버전은
  `importlib.metadata` 로 읽고 gsplat 을 import 하지 않는다.
* 프로파일 `preview`·`full` 은 `minegs/visual/profiles/*.yaml` (schema_version, name, description, backend,
  max_steps 7000/30000, backend_args) 이고 `data_factor`·`requests` key 가 없다. 이름 둘만 받고 (경로는 거부) 부를
  때마다 새 Profile 이다. `trainer.profile.sources` 는 값마다 `<locator> (<key> <value>: <note>)` 이다 (예:
  `gsplat:examples/simple_trainer.py:80 (max_steps 30000: upstream default)`). 출처가 없는 값은 거부한다.
* `DATA_FACTORS = {video360: (1,), video: (4, 2), image_set: (4, 2)}` (첫 값이 기본값, 읽기 전용). 밖의 값은
  "--data-factor {v} is not allowed for kind {kind} (allowed: …)", bool·비정수는 따로 거부한다.

**trainer 입력 (WP2a; §5.3 1–5).**
* `check_sfm_model` 은 `check_sfm` 을 다시 부른 뒤 digest 가 덮는 TXT 모델을 읽는다. model 디렉터리는 binary 든 text
  든 직접 세어 정확히 하나이고 record 의 것이어야 한다 (O-11). camera model 은 id 0–5 의 이름만 받는다.
* 계약 목록 밖의 fail-closed 거부 (쓰기 전): 등록 이미지 없음; upstream 이 따라가는 참조가 풀리지 않음 (이미지 이름
  중복, 없는 camera, 없는 이미지를 가리키는 track); frame set record 에 없는 모델 이미지 이름; record digest 와 다른
  이미지; 정규형이 아닌 이름 (`./x.png`); 이미 있는 `trainer_input`; {1, 2, 4} 의 int 가 아닌 data_factor.
* 나누어떨어짐은 이미지가 쓰지 않는 camera 까지 모든 camera 에 대해 쓰기 전에 본다 (`train/staging.py:305-320` 과 같은
  규칙).
* `sparse/0` 의 `.bin` 셋은 TXT 모델의 camera·image·point 로 `write_model_binary` 가 쓰고 (rig·frame 은 넣지 않음),
  다시 읽어 필드마다 정확히 비교한다. `cameras_as_read` 는 다시 읽은 binary 에서 온다.
* 파일 셋 비교는 upstream 의 목록 규칙 (`os.walk`, 모든 파일, 상대 POSIX 경로) 을 쓴다. `stage_downscaled` 의 반환값은
  통째로 기록한다 (D19; factor 1 은 `{mode: none, rule: null, folder: null}`). `.jpg` 모드는 학습 뒤
  `images_<f>_png/` 셋을 본다. `link_mode` 는 이미지마다 `os.path.samefile` 로 다시 읽어 hardlink·copy·mixed 다. mask
  는 넣지 않는다 (AD-6).
* `rig_frames` 는 video360 이고 `<model_dir>/frames.txt` 가 있을 때만 {frame_count, max_frame_size} 다. COLMAP frame
  목록으로 읽히지 않는 줄은 null 이 아니라 거부다 (null 은 파일이 없다는 뜻이다).

**test 의 대체 실행 (WP2b, WP-R).**
* `StandInTrainer` 는 gsplat v1.5.3 의 Parser 와 trainer 를 흉내 낸다. 고정된 reader (rmbrualla/pycolmap@cc7ea4b) 를
  다시 구현해 minegs 의 writer 와 독립으로 `.bin` 을 읽는다. 그 reader 는 Python 3 에서 `images.txt`·`points3D.txt` 를
  읽지 못한다 [ran, scratch]. 그래서 §5.3 4 가 언제나 쓰는 `.bin` 은 upstream 에 필수다. tyro 의 argv 규칙, `cfg.yml`,
  출력 순서와 exit code, `ply_steps` 의 PLY (means 는 `points3D.bin` 의 xyz, D45) 를 따른다.
* `StandInSfm` (WP-R 에서 다시 씀): COLMAP 4.0.4 의 `ApplyRigConfig` 규칙 (`rig.cc:339-352`·`:423-442`,
  `util/string.cc:237-247`·`:257-260`) 으로 rig frame 을 묶는다. mode 는 'rig_config' (`run_sfm` 의 rig config, prefix
  `<view>/<view>_`) 와 'view_directory' (P10-14 앞의 `<view>/`; 크기 1 인 frame 을 시험하려고 남김) 둘이다. crop 의
  capture 는 prefix 를 뗀 frame 이름이고, frame pose 는 COLMAP 이 기록하듯 capture 의 rig_from_world 다. camera·pose·
  point 는 mode 와 무관하다 (`model_sha256` 같음). 대체 실행이 다룰 수 없는 조합은 ValueError 다.

**학습 문 (WP3a, WP3b; §5.3, AD-9, AD-10).**
* 순서: binding (`check_frameset`, `check_sfm(…, images_sha256=…)`, 같은 frameset_id) → 모델 검사 → kind 의
  data_factor → (native 만) CUDA (`NoGpuError`) → trainer 파일 sha → 쓰기. 데이터 거부가 의존성 거부보다 먼저다.
* `CUDA_VISIBLE_DEVICES` (D13): 부모 값의 첫 비어 있지 않은 항목, 없으면 "0".
* argv: `build_command` 가 준 `entrypoint "upstream"`·argv[0] "python" 을 `sys.executable` 로 바꾼다. trainer 를
  부르기 전에 `--data_dir`·`--result_dir` 가 이 run 의 `<id>.partial/trainer_input`·`trainer` 인지 본다.
* `cfg.yml` 비교 (D20 확장): `expected_config` + `disable_viewer: true`, `save_ply: true`, `ply_steps`, `data_dir`,
  `result_dir`. `cfg.yml` 이 없거나 읽히지 않으면 거부. 최종 PLY 는 `point_cloud_{max_steps-1}.ply`.
* 모델: upstream PLY 를 `load_gaussians` 로 읽어 property 계약을 보고, 라벨을 붙인 뒤 `require_sfm_internal_ply`·
  `read_ply`·`load_gaussians` 가 모두 `SFM_INTERNAL` 로 읽고 개수·SH 차수·payload sha 가 같은지 본다. 그 다음
  `rmtree(trainer/ply)` 이고 실패는 거부다.
* write-once: 처리된 실패는 MinegsError, KeyboardInterrupt, 쓰다 난 OSError 다. `log/train.log` 가 있으면
  `<id>.failed.log` 로 복사하고 끝 20 줄을 보인 뒤 `.partial` 을 지운다 (지우기 실패는 출력만 한다). rename 직전에 최종
  이름을 다시 보고, rename 실패는 `.partial` 을 남기고 재시도하지 않는다. 그 밖의 예외 (crash) 는 `.partial` 을 남긴다.
* NativeTrainer: stdin DEVNULL, stdout·stderr 는 `log/train.log` 에 binary 로 덧붙인다. interrupt 에는 grace 뒤
  SIGKILL 하고 거둔 다음 다시 올린다. Popen 의 OSError 는 "could not start the trainer" ContractError 다.
* runner 이름은 `[A-Za-z0-9_]+` 만 받는다. 주입한 실행은 `gpu_model` null, `upstream_trainer_sha256` 은 trainer 파일이
  있으면 그 sha, 없으면 null 이다 (D37).
* `sfm.mapper` 는 `SfmRecord.backend` 에서 유도하고, mapper 를 이름 짓지 않는 backend 는 거부한다.
* `visual train` 의 source 사실: `source_tree_sha256` null (D44), `camera_preset "theta"` 는 다섯 필드가 모두
  `THETA_PRESET` 과 같을 때만 (D41).
* `visual train` CLI: `--profile` 은 필수 Enum, `--data-factor` 는 Enum '1'·'2'·'4' (밖은 typer 사용 오류 2), kind 의
  집합 밖은 CUDA 거부보다 먼저 ContractError 2. 어느 option 에도 envvar 가 없다. 화면 줄은 markup·highlight·emoji
  없이 한 줄씩 쓴다. 성공하면 세 줄 (쓴 곳, `real_training_execution`·runner, profile·data_factor·개수) 뒤 마지막 줄에
  `NOT_METRIC_BANNER` 를 보인다 (D43). 거부·실패에는 배너가 없다.

**`visual run` (WP4a, batch 2 review; §6, AD-14).**
* 순서 (D24 확장): `check_run_args` (요청의 거부 전부) → THETA 검사 (WP5) → 주입 executor 이름, 또는 train 까지 가는
  native 실행이면 CUDA 와 trainer 파일 → WORKDIR 생성 (D40) 과 잠금 → 단계. CPU host 에서 CLI 재실행은 train 단계를
  건너뛸 수 있어도 `NoGpuError` 다 (§7 "CLI 는 언제나").
* 요청 (D21–D23): video·video360 은 파일 또는 디렉터리, image_set 은 디렉터리만 (D22); nadir 는 video360 만·유한;
  `--fps` 는 파일만·유한·0 보다 큼·기본 2.0 을 명시해 넘김; max_frames ≥ 1; data_factor 는 train 에 닿지 않아도 검사;
  준 profile 은 언제나 검사하고 train 까지 가면 필수; 디렉터리 SOURCE 는 resolve 한 WORKDIR 과 같거나 서로 안에
  있으면 거부; WORKDIR 이 파일이면 거부. 내부 이름은 `check_run_args` 다 (계획의 `validate_run_args` 는 V-T7 guard 의
  `validat…` 에 걸리는 literal 이다).
* 단계 판정: 손상은 최종 이름이 symlink·비디렉터리이거나, record 가 load·checker 를 통과하지 못하거나, 디렉터리 입력
  frame set 에 `frames/` 가 없는 것이다. 지우지 않는다. 다름은 비교 차이가 하나라도 있는 것이고 차이마다 "recorded X,
  requested Y" 로 이름 짓는다. `frameset/` 이 없는데 `sfm/` 이 있으면 frame 단계 전에 거부한다.
* 비교: 공통 kind, max_frames, pano_convention (video360 은 `THETA_PRESET`), nadir 값 (이미지마다 nadir_crop mask 하나·
  parameter 하나, float). 파일 SOURCE 는 source_sha256 과 fps, 디렉터리는 method none 과 tree digest. D16 의 더함:
  selection 60/6, crop_spec (video360 은 `VISUAL_RING`, 아니면 null), 파일 추출의 scale_width·start_s·duration_s null,
  pattern `v_%06d.png`. SfM 은 frameset_id·images_sha256 binding, backend 끝 `colmap_global` (`substituted_` 허용),
  options (camera_model, fix_intrinsics, camera_params, matcher, extra, vocab_tree null). `use_gpu` 는 비교하지 않는다.
* train 단계 (D25, D26): `visual/` 잠금 안에서 stale `.partial` 을 지우고, 시각용 id 이름의 symlink 나 `check_visual`
  을 통과하지 못하는 디렉터리는 손상이다. 같은 sfm_id·profile·data_factor 의 run 이 있으면 완료이고, 가장 최근
  `created_at` (UTC offset 이 없으면 손상) 을, 같으면 이름 순으로 고른다. runner 는 비교하지 않는다.
* SOURCE tree digest (D15): 실행마다 WORKDIR 잠금 아래 한 번 계산하고, `build_frameset` 뒤 rename 전에 `frames/` 의
  digest 와 비교한다 ("SOURCE was edited while it was read"). 같은 값이 `source.source_tree_sha256` 이다.
* frame·SfM 단계는 `<stage>.partial` 에 쓰고 `os.replace` 한다. 단계 중 최종 이름이 생기면 처리된 실패로 거부하고 그
  디렉터리는 둔다. stale `frameset.partial`·`sfm.partial` 은 WORKDIR 잠금 아래 지우고 출력한다. `visual/*.partial` 은
  거기서 건드리지 않는다.
* SfM 설정 (§5.4): video·image_set `SfMOptions(camera_model="SIMPLE_PINHOLE")`, video360
  `SfMOptions(fix_intrinsics=True, extra={"GlobalMapper.skip_retriangulation": "1"})`, `use_gpu = not sfm_cpu`, backend
  colmap, mapper global. 360 ring 은 Phase 3 CLI 의 기본값 (n_yaw 8, fov 90, 1200×1200, pitch 0) 이고 테스트가 CLI
  기본값과 같은지 고정한다.
* train 단계 거부 문구 (batch 2 review finding 4): train 단계에서 나온 "nothing was written[ or deleted]" 는 "… in the
  train stage; frameset/ and sfm/ in <WORKDIR> are kept as they are" 로 바꿔 올린다 (class·cause·traceback 은 그대로).
  `visual train` 의 문구는 그대로다.
* 화면: 단계마다 한 줄 (`frameset: written …` / `frameset: skipped, … is complete for this request …`, sfm·train 도
  같음), visual run 이 있으면 요약 두 줄, THETA 이면 `camera preset theta (unverified preset), projection evidence: <값>`
  한 줄 (absent 이면 무엇을 찾았는지 덧붙임), 마지막 줄 `NOT_METRIC_BANNER`. `--stop-after frameset|sfm` 의 성공에도
  배너가 나온다. THETA 줄은 final review 부터 첫 줄이다 (아래 "final review").

**도구 경계 (WP4b; §5.9, §6).** 테스트는 Phase 3 의 실제 코드 경로 (`extract_frames`, COLMAP backend 의 버전 검사) 를
PATH 를 격리한 대체 실행 파일 (`/bin/sh` 가 `sys.executable -I` 로 stdlib 스크립트를 부름) 로 돌리고 host 의 도구에
기대지 않는다. 대체 ffmpeg 6.1.1 은 `--version` 이 8 로 끝나고 `-h` 가 "Hyper fast Audio and Video encoder" 를 먼저
보이며, 대체 COLMAP 4.0.4 는 `--version` 을 모르고 (exit 1) `-h` 가 banner 를 먼저 보인다 (이 host 에서 관찰). CLI 표면
테스트는 option·choice 를 click 객체와 Enum 에서 읽고, 환경 변수 읽기를 AST 로 `CUDA_VISIBLE_DEVICES`·
`MINEGS_GSPLAT_TRAINER` 두 literal 과 `NativeTrainer.__call__` 의 dict 하나로 묶는다 (R44).

**THETA 증거 (WP5, batch 3 review; §5.5, D17).**
* SOURCE 의 증거는 `check_run_args` 바로 뒤, CUDA probe 와 WORKDIR 앞에서 읽는다 (그래서 모든 거부가 "nothing was
  written"). 재개 실행도 다시 읽어 기록한다.
* 2:1 (PIL 이 읽은 header 의 width == 2 × height): 폴더 SOURCE 는 앞에서, `frameset.partial/frames` 는 rename 전에
  (process 안·stage process 둘 다), 건너뛸 완료 video360 frame set 도 (지우지 않고 거부). 마지막 것은 계획 밖이다:
  없으면 Phase 3 CLI 가 1:1 프레임에 preset·ring 으로 써 둔 frame set 이 §6 의 비교를 모두 통과한다.
* ISO base media: 첫 8 바이트가 box header 여야 walk 한다. 알려진 첫 box (ftyp, styp, uuid, moov, mdat, free, skip,
  wide, pnot) 는 크기와 상관없이 walk 하고, 다른 type 은 인쇄 가능한 ASCII 넷이고 크기가 0·1·8–파일 크기일 때만 walk
  한다. 나머지 (AVI, Matroska, MPEG, PNG, JPEG, 대체 영상) 는 absent 다. moov 까지의 구조 오류 (부모를 넘는 크기,
  header 보다 작은 크기, 잘린 header, 0 이 아닌 8 바이트 미만의 남은 바이트, moov 없음, 12 바이트 미만 hdlr) 는 거부다.
  payload 한도: spherical XML 1 MiB, RMKN 64 MiB, hdlr 64 KiB.
* spherical v1 XML (uuid `ffcc8263-f855-4a93-8814-587a02521fdd`, trak 의 직속 자식, ElementTree, 지역 이름으로 비교):
  Stitched 가 있고 모두 true, ProjectionType 이 있고 모두 equirectangular (대소문자 무시), Spherical 은 있으면 true 일
  때만 받는다. 그 밖은 어느 trak 에서든 거부. 양성 라벨 `spherical_v1_equirectangular` 은 handler `vide` 의 trak 에서만.
* RMKN·Exif MakerNote: TIFF (II/MM) → 0x8769 → Exif IFD → 0x927C ('Ricoh\0\0\0') → 8 바이트 뒤 IFD → 0x4001 →
  RICOH THETA IFD → 0x0001 (SHORT). offset 은 모두 TIFF header 기준이다. 0x4001 에 대해서는 README 가 말하지 않는다
  [inferred]; 다르게 놓인 실제 파일은 absent 가 아니라 거부된다. 같은 tag 가 두 번이면 거부. Image Type 1 은
  `ricoh_image_type_equirectangular` (uuid 라벨보다 우선), 그 밖의 값은 README 이름과 함께 거부한다.
* JPEG: SOI 부터 SOS·EOI 까지 segment 를 걷는다. XMP 의 GPano ProjectionType 이 equirectangular 가 아니면 거부, 확장
  XMP 는 읽지 않는다. XML 파싱 실패 (`ParseError`, `LookupError`, `ValueError`) 는 모두 "is there but cannot be read"
  로 exit 2 다.
* 폴더 라벨: 모든 이미지가 양성일 때, 모두 Image Type 1 이고 모두 GPano 는 아니면 `ricoh_image_type_equirectangular`,
  그 밖은 `gpano_equirectangular` (§5.5 의 사진 폴더 라벨, 둘이 섞인 폴더 포함). 증거 없는 이미지가 하나라도 있거나
  이미지가 없으면 absent. 반대이거나 읽을 수 없는 사진 하나가 폴더 전체를 거부한다.
* D8 에 더한 거부 조각 (모두 `visual_violations` 통과, 테스트): `not 2:1`, `the RICOH Image Type in moov/udta/RMKN is
  <n> (<name>), not 1 (Equirectangular)`, `the RICOH Image Type in the Exif MakerNote is`, `spherical video XML
  (Spherical Video RFC v1 uuid box) says … not a stitched equirectangular video`, `is there but cannot be read`, `boxes
  cannot be walked through moov`, `GPano ProjectionType <v> is not equirectangular`.

**측정 경로의 거부 추가 (WP6a, WP6b; §5.1 2a·2b, §14 R9·R15·R16·R20).**
* 2a (계획 D8 그대로): "{prefix}PLY has no frame comment and carries 3D Gaussian properties ({names}): it is a trained
  Gaussian model, not a scanner point cloud, so its coordinates are not read in any frame (docs/PHASE9_CONTRACT.md §5.1
  2a)." `to_tls` 는 경로 인자가 없어 (서명 그대로) prefix 가 비고, `dataset centerline-extract` 는 `<ply>: ` 다.
  names 는 `GAUSSIAN_PROPERTIES` 순서 (f_dc_0, opacity, scale_0, rot_0).
* 2b: "<path>: the reference cloud PLY has no frame comment and carries 3D Gaussian properties (<names>): a trained
  Gaussian model cannot be the reference[, with or without --diagnostic] (docs/PHASE9_CONTRACT.md §5.1 2b)." 괄호 절은
  `eval geometry` 만 붙인다 (`eval register` 에는 `--diagnostic` 이 없다). `SFM_INTERNAL` reference 는
  `require_metric_frame(frame, f"{path}: the reference cloud")`, R9 는 `require_metric_frame(pc.frame, str(ply))` 다.
* 자리: `to_tls` 의 UNKNOWN 분기 안, "assuming LOCAL_METRIC" note 앞 (notes 를 넘기지 않는 e2e 호출 모양도 거부).
  `centerline_extract` 는 `read_ply` → R9 (`SFM_INTERNAL` 만) → 2a → 추출·CSV. `evaluate_geometry` 는
  `if not diagnostic: raise ContractError(wrong_frame)` 뒤, note 자리 (prediction 검사 뒤라서 prediction 의 2a 가
  먼저). `register_sfm` 은 `reference = read_ply(ref_path)` 바로 뒤, `diagnose()`·`out.mkdir` 앞 (ICP 단계 뒤; ICP
  target 분기는 그대로). helper import 는 바뀐 분기 안에서만 (lazy) 해서 측정 경로의 diff 가 §14 가 이름 지은 자리를
  벗어나지 않는다.
* 그대로인 것: `--diagnostic` 없는 문구, `resolve_prediction` 의 "raw PLY accepted only as diagnostic" 경고,
  `SURFACE_REQUIRED` 의 안내, TLS_GLOBAL·LOCAL_METRIC·SOURCE·BACKEND_INTERNAL·xyz 만의 UNKNOWN·frame 을 단 Gaussian
  PLY 의 판정.
* 사용자에게 보이는 변화 (#14 (ii') 가 받아들임): Phase 8 `.ply` export, upstream gsplat PLY, 네 property 가운데
  하나라도 가진 comment 없는 PLY 는 이제 `eval geometry --diagnostic`·`eval sections`·`dataset centerline-extract` 가
  거부한다.
* e2e 결과 (D38, 테스트 없음): phase3 INGEST 가 `tls_reference_ply` 를 `register_sfm` 에 넘기므로
  (`e2e/phase3.py:217-227`) 시각용 모델이나 comment 없는 Gaussian reference 는 이제 INGEST 에서 `registration.json`
  전에 거부된다 (전에는 DATASET 단계의 golden gate). `--through ingest` 에는 새 거부다. full suite 의 in-process 추적
  에서 기존 테스트의 `register_sfm` 호출 22 개는 모두 TLS_GLOBAL reference 였고, `evaluate_geometry` 호출 27 개의
  reference 는 TLS_GLOBAL 25·LOCAL_METRIC 2 였다 [ran]. §14 R20 의 [ran] 수 (20·21) 보다 큰 것은 추적기가 reference
  를 읽기 전에 멈춘 호출과 fixture 호출까지 세기 때문이다.

**분리 테스트 (WP6c; §5.1 4, §2.3).** 모든 경우의 입력은 세 kind 의 library visual run 이다. 디렉터리 자리는
`visual/<id>/` 와 WORKDIR, 파일 자리는 `visual.json`, 모델 자리는 `model/<id>.ply`, V-T1 의 REGISTRATION 은
`WORKDIR/sfm` 도 받는다. 기대 문구는 HEAD 의 문구 그대로다 (#12 (a)). 문구를 정하기 전에 base `441b2f0` 에서 명령마다
첫 거부가 exit 2 인지 확인했다 (3·4 없음). V-T8 의 금지 이름에 `phase2_report.json` (§4.6) 과 `workflow.json` (E7a 가
그 부재에 기댐) 을 더했고, `section_id` 는 JSON 으로 읽히는 모든 파일을 목록까지 재귀로 훑는다. "아무것도 쓰지 않음"
은 출력 경로의 부재, 테스트별 출력 디렉터리 불변, WORKDIR snapshot 불변 셋이다.

**visual-real (WP7; §5.10, §9 (b)).** V-T50 은 두 단계다. subprocess `python -m minegs.cli.main visual run --kind K
[--camera theta] --sfm-cpu --stop-after sfm -- CLIP WD` (exit 0, `visual/` 없음) 다음, 같은 WD 에서 trainer 만 주입한
library `visual_run` (frameset·sfm 은 record sha·파일 크기·mtime 이 그대로인 채 건너뛰고, train 은 쓴다). 360 의
Sim(3) 은 파노라마마다 crop 중심의 평균으로 맞추고, 방향은 minegs 가 샘플링한 픽셀의 장면 자체 GPano 방향과 비교한다.
`rig_frames`·`crop_intrinsics_drift` 는 있는지만 보고 값은 log 에 남긴다 (판정 없음, #13). pinhole 의 방향 각도는
기록만 한다. 수집 hook (`MINEGS_REQUIRE_VISUAL_REAL=1`): ffmpeg·colmap 없음, banner 에 버전 없음, 4.0.4 미만,
`global_mapper` 없음은 수집 실패 (exit 4) 다. 이 marker 를 이름 짓지 않는 `-m` 에서는 skip 이 아니라 deselect 한다
(Phase 8 의 viz hook 은 그대로).

**visual-real CI job (WP7, batch 4 review; §5.10).** ubuntu-24.04, 90 분. COLMAP 4.0.4 의 recipe 는 한 파일
`.github/colmap-4.0.4.sh` 다: apt 목록, tag `4.0.4` 와 그 commit `9c23f6942fe69962e06030905e77067c8673382f` (clone 뒤
`rev-parse` 로 확인), D9 의 cmake flag. apt 목록은 4.0.4 `doc/install.rst` 의 Ubuntu 목록 그대로에 ffmpeg 를 더했다:
`git cmake ninja-build build-essential libboost-program-options-dev libboost-graph-dev libboost-system-dev
libeigen3-dev libopenimageio-dev openimageio-tools libmetis-dev libgoogle-glog-dev libgtest-dev libgmock-dev
libsqlite3-dev libglew-dev qt6-base-dev libqt6opengl6-dev libqt6openglwidgets6 libcgal-dev libceres-dev
libsuitesparse-dev libcurl4-openssl-dev libssl-dev libmkl-full-dev ffmpeg` 와 `sudo mkdir -p /usr/include/opencv4`
(install.rst 의 OpenImageIO 우회). apt 는 매번 돈다 (캐시한 binary 가 그 공유 library 를 link 함). install prefix 는
`actions/cache/restore@v4`·`save@v4` 로 캐시하고, key 는 `colmap-4.0.4-cpu-<os>-<arch>-ubuntu-24.04-<recipe 파일의
hashFiles>` 다 (D10). 그래서 목록·commit·flag 를 고치면 cache miss 이고 새로 빌드한다. 캐시를 복원했든 빌드했든
매 실행에서 recipe 의 `check` 가 PATH 의 `colmap -h` banner 첫 줄이 `COLMAP 4.0.4 ` 로 시작하고, 둘째 줄의
`Commit <hash>` (7 자 이상) 가 고정 commit 의 앞부분이며, `colmap help` 에 `global_mapper` 가 있음을 단언한다.
batch 4 review 전에는 key 가 손으로 쓴 `…-ubuntu-24.04-flags-v1` 이었고 commit 은 cache miss 일 때만 확인했다
(§12.4). 4.0.4 의 첫 cold 빌드 (run `50070524307`, runner 4 core): apt 133 s, configure·build·install 649 s, 캐시
19.3 MB, job 20 분 47 초 (§12.5).

**V-T7 의 V1 범위 (WP8).** (1) `visual.json` 의 모든 깊이의 key 와 minegs 가 쓴 값 (`VERBATIM_PATHS` 의 값은 빼고, key
는 `sfm.options.extra` 의 COLMAP option 이름만 뺌). (2) `minegs visual`·`visual train`·`visual run` 의 `--help`
(`typer.rich_utils.MAX_WIDTH` 1024, SGR 코드와 상자 문자를 지우고 공백을 접음; 줄바꿈이 없음을 단언). (3) 성공한 두
명령의 화면 (배너는 정확히 그 상수인 마지막 한 줄일 때만 면제; tmp 경로와 id 는 verbatim). (4) `minegs/visual/` 아래의
모든 `.py` (하위 package `profiles/` 포함, 12 개) 와 `minegs/cli/visual.py`, 모두 13 module 의 문자열 literal
(docstring 과 pydantic `mode=` 는 뺌). 처음 검사는 `glob` 이라 `profiles/__init__.py` 의 `--data-factor`·프로파일
거부를 읽지 않았고, batch 4 review 가 재귀로 고치고 그 범위를 테스트로 고정했다 (§12.4). 시각용 명령이 부르는
Phase 3·학습 코드의 거부 문구는 그 코드의 것이라 이 검사 밖이다 (§12.6). (1)–(4) 각각 §5.2 와 Phase 8 guard 둘 다
본다. view-visual·export-visual·gui·`visual_export.json`·시각용 SceneDescription·런처 문구는 V2/V3 다. `visual` group
help 는 "visual-only 3DGS in SfM coordinates (arbitrary scale), for display: train, run" 이고, 테스트가 그 목록을
group 의 명령 순서와 같게 고정한다. README:383 의 `--diagnostic` 셀 (R19) 과 ROADMAP §6 의 7 행 (실제 test node id
56 개, R17·R18 표시 행 포함) 을 더했다. ROADMAP :1179 의 "`NoGpuError` (exit 4)" 행은 범위 밖이라 고치지 않았다
(§12.6).

**P10-14 이름 (WP-R, §12.7).** V1 의 360 테스트는 새 crop 이름 `<view>/<view>_<stem>.png` 과 prefix `<view>/<view>_`
로 돈다. 대체 SfM 은 COLMAP 과 같은 frame 묶음 규칙을 쓴다 (위 "test 의 대체 실행"). 바뀐 테스트 목록은 §12.3 에 있다.
pose 비교는 atol 1e-8 을 쓴다: `rigs.txt`·`frames.txt`·`images.txt` 가 유효숫자 10 자리로 쓰이기 때문이고
(`colmap_io._fmt`), 틀린 pose 는 O(1) 만큼 (변이에서 약 0.8) 다르다.

**final review (`a41402d`; §12.4).**
* `.partial` 입력 (AD-10, §4.1): `prepare_visual_training` 은 frame set·SfM 을 load 한 뒤 그 디렉터리를 resolve 해서
  이름이 `.partial` 로 끝나면 `ContractError` (2, "a .partial directory is an unfinished write, not a frame set / SfM
  result (AD-10); nothing was written") 로 거부한다. `check_visual` 과 같은 읽기라서 record 파일 경로, symlink,
  `<x>.partial/<하위>/..`, `.` 도 같다. 데이터 거부이므로 CUDA 확인보다 앞이다. `visual run` 은 최종 이름
  (`frameset/`·`sfm/`) 만 넘기므로 바뀌지 않는다. 고치기 전에는 `visual train` 이 crash 가 남긴 `.partial` 로 학습했고,
  그동안 같은 WORKDIR 의 `visual run` 이 WORKDIR 잠금을 잡고 그것을 "죽은 process 의 것" 으로 지웠다 (`visual train`
  은 OUT_ROOT 의 잠금만 쥔다).
* 읽지 못하는 record: `check_visual` 은 run 디렉터리·`visual.json` 의 stat·읽기의 `OSError` 와 JSON decoder 의
  `RecursionError` 를 `ContractError` (2, "`<dir>: cannot read visual.json (<종류>: …)`") 로 바꾼다
  (`VersionedModel.load` 는 parse 오류만 바꾸고, 그것은 이 branch 전부터 있는 코드라 고치지 않았다).
  `find_visual_runs` 는 그 run 을 건너뛰고, `visual run` 의 train 단계는 손상으로 이름 짓고 둔다 (D26).
* 읽지 못하는 SOURCE: `visual_run` 이 WORKDIR 잠금 아래 SOURCE tree digest 를 읽을 때의 `OSError` 와 `UnicodeError`
  (`sha256_tree_of` 가 이름을 UTF-8 로 encode 하므로 UTF-8 이 아닌 파일 이름), 재개에서 동영상 SOURCE 의 sha256 을
  읽을 때의 `OSError` 는 `ContractError` (2, "cannot read SOURCE <SOURCE> (…); no stage was written") 다. UTF-8 이 아닌
  이름이면 "a file name in it is not valid UTF-8" 을 덧붙인다. 재개에서 `frameset/frames/` 를 다시 읽지 못하면 그 frame
  set 은 손상이다 (AD-14, "move or delete it, then run again"). 고치기 전에는 넷 다 traceback 과 exit 1 이었다.
* THETA 증거 줄 (#23): `visual_run` 이 `theta_checks` 바로 뒤, CUDA 확인과 WORKDIR 생성 앞에서 echo 한다. 그래서 첫
  줄이고, 뒤 단계 (COLMAP 없음, SfM·학습 실패, CUDA 거부) 가 실패한 실행에도 보인다. CLI 의 실행 끝 줄은 지웠다
  (한 번만 보인다). library 의 `echo` 도 같은 줄을 받는다. `VisualRunResult.projection_evidence` 는 그대로다.
* 문구: `minegs/visual/tools.py` docstring 의 첫 낱말 (지시서의 금지 순위 낱말 중 영어 첫 낱말에 `-effort` 가 붙은
  것) 을 지워 "Probes that never raise" 로 시작하게 했고, `minegs/visual/__init__.py` docstring 의 "모든 평가·dataset·
  e2e 입구가 거부한다" 는 영어 문장을 "refused by the evaluation, dataset and e2e entry points that §2.3 lists (§5.1)"
  로 좁혔다 (§12.6 의 "모든 metric 소비자" 주장을 하지 않는다). 테스트의 검사 정규식과 probe 도 그 낱말을 조각으로
  써서, diff 를 글자 그대로 grep 해도 잡히지 않는다.

### 12.3 negative test 대응 (§8)

(구현 단계에서 채운다.)

**V1.** V-T 마다 그 행을 단언하는 테스트 함수다 (이름에 `vt<n>` 이 있거나 docstring 이 그 V-T 를 이름 짓는 것; 괄호는
parametrize 경우 수). 셋째 열은 §12.5 의 변이 재실행에서 처음 실패한 테스트가 그 V-T 의 테스트였던 변이다 (`-x` 로
돌려 변이마다 첫 실패 하나만 센다; 각 WP 의 원래 실행은 파일 전체를 돌려 더 많은 테스트를 잡았다). V-T 번호를 이름에도
docstring 에도 두지 않은 V1 테스트 (CLI 표면, 잠금·도구·프로파일 단위, 대체 실행의 자기 시험, 2a·2b helper 등) 는 이 표에 없다.

| V-T | 테스트 (경우 수) | sweep 에서 처음 실패한 테스트가 이 V-T 인 변이 (수: 예) |
|---|---|---|
| V-T1 | `tests/test_visual_separation.py`: `test_vt1_from_sfm_refuses_an_sfm_dir_or_a_visual_tree_as_registration` (9), `test_vt1_from_sfm_refuses_a_visual_tree_as_frame_set` (6), `test_vt1_from_sfm_refuses_a_visual_tree_as_sfm` (6) | 4: WP6c: E1-registration-refusal-deleted, WP6c: E1a-frameset-refusal-deleted, WP6c: sfm-refusal-deleted, WP6c: V8-sfm-stage-writes-registration.json |
| V-T2 | `tests/test_visual_separation.py`: `test_vt2_eval_geometry_requires_a_surface_artifact` (6), `test_vt2_diagnostic_paths_say_not_a_surface_artifact` (12), `test_vt2_the_visual_model_is_refused_by_its_frame` (6), `test_vt2_a_visual_tree_as_the_dataset_has_no_manifest` (18) | 9: WP6c: E2-surface-required-deleted, WP6c: E2-E3-not-a-surface-deleted, WP6c: E2a-E3a-frame-refusal-deleted, WP6c: E2c-E8-E13-no-manifest-deleted … |
| V-T3 | `tests/test_visual_separation.py`: `test_vt3_eval_volume_refuses_visual_json_as_sections` (6), `test_vt3_eval_change_refuses_visual_json` (3), `test_vt3_change_pair_refuses_a_visual_tree_as_an_epoch_dataset` (12) | 3: WP6c: E4-E5-not-a-section-deleted, WP6c: E6-build-config-verified-deleted, WP6c: V3-record-has-section_id |
| V-T4 | `tests/test_visual_separation.py`: `test_vt4_e2e_run_finds_no_config_in_a_visual_tree` (6), `test_vt4_e2e_run_refuses_visual_json_as_its_config` (3), `test_vt4_e2e_status_and_report_find_no_workflow` (12), `test_vt4_golden_gate_finds_no_manifest` (6) | 5: WP6c: E7-config-not-found-deleted, WP6c: E7-config-validation-refusal-deleted, WP6c: E7a-status-refusal-deleted, WP6c: E7a-report-refusal-deleted … |
| V-T6 | `tests/test_visual_refusals.py`: `test_vt6_centerline_extract_refuses_the_visual_model` (1), `test_vt6_any_cloud_labelled_sfm_internal_is_refused_by_its_frame` (1); `tests/test_visual_train.py`: `test_the_model_means_are_the_sfm_points` (1) | 3: WP6a: r9-deleted, WP6a: r9-only-with-gaussian-properties, WP6a: r9-other-wording |
| V-T7 | `tests/test_visual_run.py`: `test_the_help_of_visual_run_names_no_unit_and_no_metric` (1); `tests/test_visual_wording.py`: `test_vt7_the_contract_probes_are_all_caught` (1), `test_vt7_the_record_of_a_visual_run_passes_both_guards` (3), `test_vt7_the_help_passes_section_5_2_over_every_token` (3), `test_vt7_the_help_passes_the_phase8_words_without_only_stop_after` (3), `test_vt7_the_phase8_exemption_takes_out_exactly_the_one_option_name` (3), `test_vt7_what_visual_train_prints_passes_both_guards` (2), `test_vt7_what_visual_run_prints_passes_both_guards` (1), `test_vt7_what_a_theta_run_prints_passes_both_guards` (1), `test_vt7_the_literal_scan_reads_every_module_of_the_visual_package` (1), `test_vt7_every_message_of_the_visual_code_passes_both_guards` (13) | 16: WP8: help-unit-m, WP8: record-key-tail-m, WP8: record-key-accuracy, WP8: option-span-m …; batch 4 review 의 변이 4 개 (§12.5) |
| V-T8 | `tests/test_visual_separation.py`: `test_the_scan_finds_a_name_and_a_nested_key_by_content` (1), `test_vt8_a_visual_run_writes_none_of_the_names_the_refusals_rely_on` (3) | 4: WP6c: V8-record-has-nested-section_id, WP6c: V8-visual-dir-writes-run.json, WP6c: V8-visual-dir-writes-phase2_report.json, WP6c: V8-frameset-stage-writes-export.json |
| V-T9 | `tests/test_visual_separation.py`: `test_vt9_manifest_readers_refuse_a_visual_tree` (72), `test_vt9_sync_push_refuses_a_visual_tree` (6), `test_vt9_run_readers_refuse_a_visual_tree` (24) | 3: WP6c: E13-sync-not-a-dataset-deleted, WP6c: E13a-check_run-no-run-json-deleted, WP6c: E13a-load_record-no-run-json-deleted |
| V-T10 | `tests/test_visual_separation.py`: `test_vt10_dataset_migrate_refuses_visual_json_and_leaves_its_bytes` (6) | — (V-T10 의 변종 E13b `Manifest.load` 가 받아들임은 연쇄로 V-T2 테스트에서 먼저 실패한다; WP6c 의 원래 실행에서는 V-T10 의 6 경우 모두 실패) |
| V-T12 | `tests/test_visual_train.py`: `test_vt12_a_frame_set_of_the_same_images_is_not_the_sfm_s_frame_set` (1), `test_vt12_an_sfm_of_another_image_set_is_refused` (1), `test_vt12_a_frame_set_whose_images_were_edited_is_refused` (1); `tests/test_visual_train_failures.py`: `test_vt12_to_vt24_refusals_exit_2_through_the_command` (1, CLI) | 2: WP3a: images-binding-removed, WP3a: frameset-id-binding-removed |
| V-T13 | `tests/test_visual_fakes.py`: `test_a1_an_sfm_directory_fails_for_lack_of_images` (2); `tests/test_visual_train.py`: `test_vt13_the_trainer_reads_the_trainer_input_never_the_sfm_directory` (2) | 3: WP2b: image-folder-check-removed, WP2b: image-folders-checked-other-order, WP2b: runner-dirs-not-made |
| V-T14 | `tests/test_visual_trainer_input.py`: `test_vt14_stray_files_in_the_frame_set_never_reach_the_trainer` (1), `test_vt14_stray_files_in_a_360_view_folder_never_reach_the_trainer` (1), `test_vt14_a_file_injected_into_the_downscaled_folder_is_refused` (4), `test_vt14_a_file_missing_from_the_downscaled_folder_is_refused` (1); `tests/test_visual_train_failures.py`: `test_vt12_to_vt24_refusals_exit_2_through_the_command` (1, CLI) | 2: WP2a: set-comparison-removed, WP2a: images-dir-copied-whole |
| V-T15 | `tests/test_visual_run.py`: `test_a_train_stage_refusal_says_the_frame_and_sfm_stages_are_kept` (1); `tests/test_visual_train_failures.py`: `test_vt15_a_factor_that_does_not_divide_the_cameras_writes_nothing` (1); `tests/test_visual_trainer_input.py`: `test_vt15_a_factor_that_does_not_divide_a_camera_size_is_refused` (1) | 2: WP2a: divisibility-removed, WP3-4 review: train-refusal-not-qualified |
| V-T16 | `tests/test_visual_train_failures.py`: `test_vt16_an_sfm_without_points_writes_nothing` (1), `test_vt12_to_vt24_refusals_exit_2_through_the_command` (1, CLI); `tests/test_visual_trainer_input.py`: `test_vt16_a_model_without_3d_points_is_refused_and_nothing_is_written` (1) | 1: WP2a: points-check-removed |
| V-T17 | `tests/test_visual_trainer_input.py`: `test_vt17_a_second_model_directory_is_refused` (4); `tests/test_visual_train_failures.py`: `test_vt12_to_vt24_refusals_exit_2_through_the_command` (1, CLI) | — (WP2a `txt-only-count` 는 이름에 vt 가 없는 그 단위 테스트 `test_count_model_dirs_counts_binary_and_text_model_directories` 에서 먼저 실패) |
| V-T18 | `tests/test_visual_trainer_input.py`: `test_vt18_a_camera_model_outside_ids_zero_to_five_is_refused` (2); `tests/test_visual_train_failures.py`: `test_vt12_to_vt24_refusals_exit_2_through_the_command` (1, CLI) | 1: WP2a: id-check-removed |
| V-T19 | `tests/test_visual_fakes.py`: `test_argv_the_gate_must_not_drop_shows_in_cfg_yml` (1); `tests/test_visual_train.py`: `test_vt19_the_trainer_command_is_upstream_default_on_one_gpu` (6) | 3: WP3a: python-kept, WP3a: cuda-visible-devices-dropped, WP3a: all-visible-devices |
| V-T20 | `tests/test_visual_records.py`: `test_vt20_the_tree_walk_refuses_an_unlabelled_ply_whatever_its_name` (5), `test_vt20_the_frame_is_read_the_way_read_ply_reads_it` (1); `tests/test_visual_train.py`: `test_vt20_every_ply_of_the_run_reads_as_sfm_internal` (1); `tests/test_visual_train_failures.py`: `test_vt12_to_vt24_refusals_exit_2_through_the_command` (1, CLI) | 4: WP1a: walk-dot-ply-only, WP1a: detector-startswith-ply-newline, WP1a: frame-by-label-presence-only, WP1a: label-line-not-required |
| V-T21 | `tests/test_visual_records.py`: `test_vt21_the_saved_record_always_holds_metric_false_and_its_frame_and_unit` (1), `test_vt21_a_record_that_says_otherwise_does_not_load` (9), `test_vt21_every_nested_block_refuses_an_unknown_key` (1), `test_vt21_a_file_without_a_defaulted_key_does_not_load` (6), `test_vt21_a_constant_is_read_with_its_own_json_type` (18), `test_vt21_a_bool_of_a_360_convention_is_read_with_its_own_json_type` (1); `tests/test_visual_train.py`: `test_vt21_the_saved_record_says_metric_false_and_names_no_outside_path` (1) | 9: WP1-2 review: metric-exact-type-dropped, WP1a: claims-may-be-nonempty, WP1-2 review: load-presence-dropped, WP1-2 review: exit-code-exact-type-dropped … |
| V-T22 | `tests/test_visual_records.py`: `test_vt22_a_partial_directory_is_never_a_result` (1), `test_vt22_a_partial_directory_is_refused_by_whatever_path_reaches_it` (1); `tests/test_visual_train_failures.py`: `test_vt22_an_existing_target_is_refused_and_left_as_it_is` (4), `test_vt22_a_crash_before_visual_json_leaves_only_a_partial_no_reader_takes` (1), `test_vt22_a_final_name_that_appears_while_training_is_not_written_over` (1), `test_vt12_to_vt24_refusals_exit_2_through_the_command` (1, CLI), `test_a_partial_frame_set_or_sfm_is_refused_as_an_input` (10, library 와 CLI) | 5: WP1a: accept-partial, WP1-2 review: partial-name-unresolved, WP3b: target-exists-check-removed, WP3b: target-exists-both-checks-removed … |
| V-T23 | `tests/test_visual_run_tools.py`: `test_vt23_the_command_without_cuda_is_refused_and_writes_nothing` (6), `test_vt23_the_command_says_when_torch_does_not_import` (1), `test_vt23_the_library_without_an_injected_trainer_is_refused_without_cuda` (4); `tests/test_visual_train_failures.py`: `test_vt23_visual_train_without_cuda_is_refused_and_writes_nothing` (2) | 2: WP4b: cuda-not-checked-up-front, WP4b: cuda-check-removed-everywhere |
| V-T24 | `tests/test_visual_train.py`: `test_vt24_a_cfg_yml_other_than_the_request_is_refused` (8); `tests/test_visual_train_failures.py`: `test_vt12_to_vt24_refusals_exit_2_through_the_command` (1, CLI) | 2: WP3a: cfg-comparison-removed, WP3a: cfg-data-dir-not-compared |
| V-T25 | `tests/test_visual_theta.py`: `test_vt25_the_preset_is_the_contract_s_convention_and_says_it_is_unverified` (1), `test_vt25_ricoh_image_type_1_is_ricoh_and_comes_ahead_of_the_uuid` (4), `test_vt25_a_stitched_equirectangular_uuid_in_the_video_trak_is_spherical_v1` (1), `test_vt25_an_mp4_with_neither_box_is_absent` (3), `test_vt25_a_ricoh_image_type_other_than_1_is_refused` (8), `test_vt25_a_spherical_xml_that_is_not_stitched_equirectangular_is_refused` (7), `test_vt25_camera_theta_on_another_kind_is_refused` (1), `test_vt25_a_video_whose_frames_are_not_2_to_1_leaves_no_frame_set` (1), `test_vt25_a_folder_whose_images_are_not_2_to_1_is_refused_before_anything_is_written` (1), `test_vt25_contrary_or_unreadable_evidence_refuses_the_run_before_anything_is_written` (10), `test_vt25_a_contrary_panorama_folder_is_refused_before_anything_is_written` (4), `test_vt25_an_mp4_that_starts_with_another_box_is_refused_by_the_command` (2), `test_g1a_a_360_video_file_runs_end_to_end_and_records_its_evidence` (3) | 9: WP5: preset-source-emptied, WP5: preset-source-without-unverified, WP5: rmkn-refusal-removed, WP5: stage-two-to-one-removed … |
| V-T26 | `tests/test_visual_run.py`: `test_vt26_a_nadir_mask_is_refused_outside_video360` (2) | 1: WP4a: nadir-check-removed |
| V-T27 | `tests/test_visual_run.py`: `test_vt27_a_directory_source_takes_no_fps` (1), `test_vt27_source_and_workdir_must_not_hold_each_other` (4), `test_vt27_each_stage_is_skipped_once_it_is_complete` (2), `test_vt27_a_frame_stage_left_by_a_dead_process_is_removed_and_run_again` (1), `test_vt27_an_sfm_stage_left_by_a_dead_process_is_removed_and_run_again` (1), `test_vt27_a_damaged_stage_is_refused_named_and_kept` (9), `test_vt27_a_damaged_visual_run_is_refused_named_and_kept` (3), `test_vt27_a_visual_run_whose_time_the_gate_did_not_write_is_damaged` (2), `test_vt27_a_request_with_another_input_or_setting_is_refused` (7), `test_vt27_stages_written_with_other_phase3_settings_differ` (1), `test_vt27_a_video_frame_set_with_other_extraction_settings_differs` (5), `test_vt27_an_sfm_without_its_frame_set_is_refused_before_the_frame_stage` (1), `test_vt27_an_sfm_of_another_frame_set_differs` (1), `test_vt27_sfm_cpu_alone_is_not_compared` (1), `test_vt27_the_train_stage_is_judged_by_its_profile` (1), `test_vt27_a_visual_run_of_another_sfm_is_not_the_train_stage_of_this_one` (1), `test_vt27_a_folder_written_as_another_kind_differs` (1), `test_vt27_a_360_frame_set_of_another_convention_or_ring_differs` (2), `test_vt27_nadir_masks_on_some_images_only_differ` (1); `tests/test_visual_theta.py`: `test_g1a_a_360_panorama_folder_runs_end_to_end_and_an_edited_one_differs` (1) | 26: WP4a: fps-compared-for-directory-input, WP4a: damaged-dir-deleted, WP4a: train-skip-without-checker, WP4a: train-damaged-ignored … |
| V-T28 | `tests/test_visual_run_tools.py`: `test_vt28_the_ffmpeg_version_is_the_first_line_of_dash_version_in_both_places` (2); `tests/test_visual_tools.py`: `test_the_help_banner_is_never_the_version` (1) | 5: WP4b: stamp-without-ffmpeg-tool, WP4b: workdir-lock-removed, WP4b: default-fps-not-passed, WP4b: probe-via-cli-version … |
| V-T29 | `tests/test_visual_train.py`: `test_vt29_the_display_up_axis_is_recorded_and_the_model_is_not_turned` (1); `tests/test_visual_up_axis.py`: `test_the_mean_up_is_turned_to_plus_z_by_the_minimal_rotation` (16), `test_the_record_refuses_what_the_estimate_must_never_produce` (1) | 3: WP1b: up-identity, WP1b: up-householder-reflection, WP1b: up-antiparallel-mirror |
| V-T30 | `tests/test_visual_run_tools.py`: `test_vt30_no_ffmpeg_on_path_is_a_missing_dependency` (2), `test_vt30_no_colmap_on_path_is_a_missing_dependency` (2), `test_vt30_colmap_3_9_1_is_refused_before_any_command` (1), `test_vt30_a_colmap_without_global_mapper_fails_and_nothing_else_is_tried` (1) | 4: WP4b: missing-ffmpeg-swallowed, WP4b: missing-colmap-swallowed, WP4b: frame-stage-failure-keeps-partial, WP3-4 review: stage-error-class-lost |
| V-T31 | `tests/test_visual_run_tools.py`: `test_vt31_ffmpeg_that_exits_non_zero_is_refused_with_2_not_1` (2) | 1: WP4b: called-process-error-not-converted |
| V-T50 | `tests/test_visual_real.py`: `test_vt50_real_ffmpeg_and_colmap_then_the_library_trains_in_the_same_workdir` (2); `tests/test_visual_real_hooks.py`: `test_naming_visual_real_collects_the_vt50_items` (1) | 2: WP7: scene-planar-pano-path, WP7: theta-az-sign-plus |
| V-T51 | `tests/test_visual_lock.py`: `test_a_second_writer_is_refused_until_the_holder_is_killed` (1); `tests/test_visual_run_tools.py`: `test_vt51_a_run_is_refused_while_another_holds_workdir_and_cleans_up_after_it_dies` (1), `test_vt51_a_run_is_refused_while_visual_train_holds_the_visual_folder` (1) | 2: WP1b: lock-noop, WP4b: visual-partials-cleaned-under-workdir-lock |
| V-T52 | `tests/test_visual_train_failures.py`: `test_vt52_a_trainer_that_fails_leaves_a_failed_log_and_no_partial` (1), `test_vt52_the_command_shows_the_failed_log_s_last_lines` (1) | 2: WP3b: partial-kept-on-failure, WP3b: failed-log-not-kept |
| V-T53 | `tests/test_visual_trainer_input.py`: `test_vt53_colmaps_bin_is_never_what_the_trainer_reads` (2) | 1: WP2a: colmap-bin-used |
| V-T59 | `tests/test_visual_refusals.py`: `test_vt59_eval_geometry_diagnostic_refuses_a_gaussian_ply_without_a_frame_comment` (7), `test_vt59_the_library_refusal_is_a_contract_error_and_adds_no_note` (1), `test_vt59_a_scanner_cloud_without_a_frame_comment_is_still_assumed_local_metric` (1), `test_vt59_a_labelled_gaussian_model_keeps_its_old_reading` (1), `test_vt59_eval_sections_refuses_a_gaussian_ply_without_a_frame_comment` (7), `test_vt59_eval_sections_still_cuts_a_scanner_cloud_without_a_frame_comment` (1) | 3: WP6a: 2a-deleted-in-to_tls, WP6a: to_tls-refusal-only-with-a-notes-list, WP6a: to_tls-note-before-refusal |
| V-T60 | `tests/test_visual_refusals.py`: `test_vt60_centerline_extract_refuses_a_gaussian_ply_without_a_frame_comment` (7), `test_vt60_a_scanner_cloud_without_a_frame_comment_is_still_read_as_tls_global` (1) | 3: WP6a: r9-require-metric-frame-for-every-frame, WP6a: 2a-deleted-in-centerline, WP6a: centerline-refusal-after-the-csv |
| V-T61 | `tests/test_visual_run.py`: `test_vt61_run_a_data_factor_outside_the_kind_s_set_is_refused_before_anything` (4), `test_vt61_run_library_refuses_a_data_factor_outside_the_set` (1), `test_vt61_a_data_factor_only_rerun_writes_a_new_visual_run` (1); `tests/test_visual_train_failures.py`: `test_vt61_a_data_factor_outside_the_kind_s_set_is_refused_before_anything` (4), `test_vt61_the_data_factor_reaches_the_trainer_and_the_record` (7) | 4: WP3b: train-level-set-check-removed, WP3b: cuda-before-data, WP4a: data-factor-not-in-train-comparison, WP4a: run-level-set-check-removed |
| V-T62 | `tests/test_visual_reference.py`: `test_vt62_eval_geometry_diagnostic_refuses_a_sfm_internal_reference` (2), `test_vt62_eval_geometry_diagnostic_refuses_a_gaussian_reference_without_a_frame_comment` (7), `test_vt62_a_verified_surface_with_diagnostic_meets_the_same_refusals` (1), `test_vt62_the_prediction_is_judged_before_the_reference` (1), `test_vt62_the_library_refusals_are_a_frame_error_and_a_contract_error` (1), `test_vt62_the_surface_prediction_reaches_the_reference_judgement` (1), `test_vt62_without_diagnostic_the_refusal_is_the_base_one` (9), `test_vt62_other_references_keep_their_reading` (4), `test_vt62_a_labelled_gaussian_reference_keeps_its_old_reading` (1) | 14: WP6b: geometry-2b-deleted, WP6b: geometry-sfm-internal-check-deleted, WP6b: geometry-gaussian-check-deleted, WP6b: geometry-2b-needs-all-four … |
| V-T63 | `tests/test_visual_reference.py`: `test_vt63_eval_register_refuses_a_sfm_internal_reference` (3), `test_vt63_eval_register_refuses_a_gaussian_reference_without_a_frame_comment` (7), `test_vt63_the_library_refusals_are_a_frame_error_and_a_contract_error` (1), `test_vt63_other_references_keep_their_reading` (5), `test_vt63_a_labelled_gaussian_reference_keeps_its_old_reading` (1) | 10: WP6b: register-2b-deleted, WP6b: register-sfm-internal-check-deleted, WP6b: register-gaussian-check-deleted, WP6b: register-sfm-internal-only-with-gaussian-properties … |

V1 범위 밖: V-T5 (V2), V-T11 (V3), V-T32–V-T49·V-T54–V-T58 (V2·V3). V-T7·V-T22·V-T29 는 V1 부분만이다 (V-T7 은
`visual.json`·세 `--help`·두 명령의 화면·시각용 코드의 문자열, V-T22 는 `visual train`·`check_visual`, V-T29 는
record 와 모델 sha 불변). G1 (a) 의 library 실행 (§9 (a)) 은 다음 넷이다:
`tests/test_visual_run.py::test_g1a_a_video_file_runs_end_to_end_with_every_tool_substituted`,
`tests/test_visual_run.py::test_g1a_a_photo_folder_runs_end_to_end`,
`tests/test_visual_theta.py::test_g1a_a_360_video_file_runs_end_to_end_and_records_its_evidence` (3 경우),
`tests/test_visual_theta.py::test_g1a_a_360_panorama_folder_runs_end_to_end_and_an_edited_one_differs`.

**P10-14 이름에 맞춘 V1 테스트 (§12.7, `docs/PHASE10_CONTRACT.md` §13.3 S6; WP-R `109bebb`).** 모두 이 branch 에서
새로 만든 파일이고, 단언은 전과 같이 엄격하다. 이 branch 전부터 있던 테스트·test-support 파일은 건드리지 않았다.
* `tests/test_visual_trainer_input.py::test_rig_frames_reads_colmaps_frame_list_for_360_only`: 대체 SfM 의 frames mode
  `per_pano` → `rig_config` (여전히 frame 3 개, 가장 큰 것 8), `per_image` → `view_directory` (여전히 크기 1 인 frame
  24 개), video 의 `per_image` → `rig_config`. docstring 을 더함.
* `::test_a_frame_list_that_does_not_parse_is_refused` (4 경우): `per_pano` → `rig_config`.
* `::test_vt53_colmaps_bin_is_never_what_the_trainer_reads[video360]`: `per_pano` → `rig_config`.
* `::test_an_unregistered_view_has_no_drift_entry`: 손으로 쓴 crop 이름 `p0y03/v_00000i_p0y03.png` →
  `p0y03/p0y03_v_00000i.png`. 그 이름이 frame set record 의 이름이고 모델에 없다는 단언을 더함 (옛 이름에서는 모든 crop
  이 등록된 채로 조용히 통과했다: drift 항목 8 개).
* `tests/test_visual_train.py::test_a_360_run_records_colmap_s_frame_list`: `StandInSfm(frames="per_pano")` →
  `frames="rig_config"`, 기대 {3, 8} 그대로, docstring 은 COLMAP 의 규칙이라고 적음.
* 새 테스트: `tests/test_visual_trainer_input.py::test_stand_in_sfm_groups_rig_frames_as_colmap_does`,
  `::test_the_stand_in_frame_rule_is_colmaps` (3 경우). test-support: `tests/visual_fakes.py` 에
  `colmap_rig_frames`·`view_directory_rig_config`·`STAND_IN_FRAME_MODES` 를 더하고 `StandInSfm` 의 rig 처리를 다시 씀.
  `StandInSfm` 의 `frames` 값은 `per_pano`/`per_image` → `rig_config`/`view_directory` 로 바뀌었고 옛 값은
  ValueError 다 (부르는 곳은 같은 commit 에서 모두 바꿈).
* rebase 뒤 실패했다가 자기 변경 없이 대체 SfM 을 고쳐 다시 통과한 테스트: `test_stand_in_sfm_gives_crops_their_rig_cameras`,
  crop drift 테스트들, 같은 파일의 downscale·jpg·facts 테스트 (module 캐시의 연쇄), `tests/test_visual_train.py` 의
  theta preset·preset convention·source type 테스트 (연쇄).

**그 밖에 이 branch 의 새 테스트를 고친 기록** (모두 이 branch 에서 새로 만든 파일, 기대값은 그대로).
* batch 1 review `8c6581e`: `tests/visual_fakes.py::visual_record_dict` 의 `mean_up` [0, 0, 3] → [0, 0, 1] (tiny model 의
  +z camera up 셋의 실제 평균; 새 `DisplayBlock` 검사가 norm 3 을 거부). 나머지 batch 1 파일은 더하기만.
* WP5 `d1d1e6e`: `tests/test_visual_run.py::test_a_360_run_carries_the_theta_preset_through_every_stage` 의 기대
  `projection_evidence` None (WP4a 의 자리표시) → "absent". `::test_vt27_a_damaged_stage_is_refused_named_and_kept` 는
  CLI 를 `COLUMNS=4096` 로 불러 rich 가 오류 줄을 접지 않게 함 (긴 basetemp 에서 9 경우가 모두 실패했고, 단언은 그대로).
* batch 3 review `d891ecc`: `tests/test_visual_theta.py::test_a_folder_is_positive_only_when_every_image_says_so` (이름에서
  `_by_one_kind` 를 뺌) 의 섞인 폴더 기대 absent → `gpano_equirectangular`.
* WP7 CI `0cd9be5`: `tests/test_visual_cli_surface.py`·`tests/test_visual_run.py`·`tests/test_visual_train_failures.py`
  의 `_plain`/`_help_options` 가 SGR 코드를 지움 (`tests/test_change_pair_cli.py:210` 과 같은 정규식). help 의 option
  집합을 같음으로 비교하므로 색 코드 그대로면 빈 집합이 되어 통과할 수 없다.
* WP8 `4234fb6`: `tests/test_visual_wording.py` (WP1a) 에 WP8 의 절과 autouse fixture (`MINEGS_GSPLAT_TRAINER` 를 없는
  파일로, `CUDA_VISIBLE_DEVICES` 를 지움) 를 더하고 module docstring 을 다시 씀.
* WP9 `4a4d6bc`:
  `tests/test_visual_run_tools.py::test_phase3_tools_run_under_the_workdir_lock_and_hold_no_descriptor_of_it` 의
  docstring 과, module docstring·덧붙인 절의 주석을 stage process (batch 2 review) 에 맞춰 고쳤다. 옛 docstring 은
  SIGKILL 된 run 의 도구가 "WORKDIR 를 잠근 채 두지 않는다" 고 했지만, 지금은 그 도구를 띄운 stage process 가 잠금을 쥐고
  기다린다 (`test_a_tool_that_outlives_its_killed_visual_run_keeps_workdir_locked`). 남은 한계는 stage process 자체의
  SIGKILL 이다 (`test_a_stage_process_killed_on_its_own_is_reported_and_its_partial_removed`, §12.6). 단언은 바꾸지
  않았다 (도구 자신은 잠금 descriptor 를 쥐지 않는다).
* `173b0cd` (batch 4 review): `tests/test_visual_wording.py` (WP1a) 의 `VISUAL_CODE` 가 `glob` → `rglob` (12 → 13
  module, `visual/profiles/__init__.py` 가 더해짐). `::test_vt7_every_message_of_the_visual_code_passes_both_guards` 의
  docstring 은 "시각용 명령이 보일 수 있는 모든 것" 에서 "시각용 코드가 스스로 쓰는 문구" 로 고쳤고 (§12.6), module
  docstring 에 범위를 적었다. 새 테스트 `::test_vt7_the_literal_scan_reads_every_module_of_the_visual_package` 는 검사
  대상이 `os.walk` 로 찾은 `minegs/visual/` 의 `.py` 전체와 `minegs/cli/visual.py` 임을 단언한다.
* `a41402d` (final review): THETA 증거 줄이 첫 줄이 되어 (§12.2) 기대한 줄 순서만 바꿨다.
  `tests/test_visual_theta.py::test_the_command_says_the_preset_is_unverified_and_what_evidence_source_carries` 는
  [stage, 증거, 배너] → [증거, stage, 배너] (docstring 도),
  `tests/test_visual_wording.py::test_vt7_what_a_theta_run_prints_passes_both_guards` 는 `rest[1]` → `rest[0]`.
  `tests/test_visual_run_tools.py::test_vt30_no_ffmpeg_on_path_is_a_missing_dependency` 의 video360 경우는
  library 의 `case.lines == []` 가 증거 줄 하나가 되고, CLI 화면에도 그 줄이 있음을 더 단언한다 (docstring 도). 세
  테스트의 다른 단언은 그대로다. `tests/test_visual_wording.py`·`tests/test_visual_train_failures.py` 의 module
  docstring 에 `a41402d` 의 절을 적었다.

**final review 의 새 테스트 (`a41402d`).** 모두 이 branch 에서 새로 만든 파일에 더했다 (43 개).
* `tests/test_visual_train_failures.py::test_a_partial_frame_set_or_sfm_is_refused_as_an_input` (10: frameset·sfm ×
  이름·record 파일·symlink·`<x>.partial/<하위>/..`·`.`): library 는 `ContractError`, CLI 는 2 (`NoGpuError` 아님) 와 그
  문구, OUT_ROOT 없음, 입력 그대로 (V-T22 의 `.partial` 부분을 학습 문의 입력으로 넓힘).
* `::test_vt12_to_vt24_refusals_exit_2_through_the_command` (8, 위 표의 각 행에 1): §8 의 exit code·문구·"1 아님".
  V-T12·V-T14 (주입)·V-T16·V-T17·V-T18 은 CUDA 확인 앞의 데이터 거부라서 CUDA probe 를 False 로 두고, V-T20·V-T22
  (대상 있음)·V-T24 는 학습 중의 거부라서 이 module 의 native 경로로 돈다. 이 여덟 행은 전에 library 의 예외 class 로만
  단언했다.
* `tests/test_visual_records.py::test_a_visual_json_that_cannot_be_read_is_refused_and_skipped` (4: EACCES, EIO, 깊게
  중첩된 배열, 객체).
* `tests/test_visual_run.py`: `test_a_source_image_that_cannot_be_read_is_refused_with_no_stage_written`,
  `test_a_source_file_name_that_is_not_utf8_is_refused_with_no_stage_written`,
  `test_a_video_source_that_cannot_be_read_on_resume_is_refused_and_its_frame_set_kept`,
  `test_a_frame_set_whose_frames_cannot_be_read_on_resume_is_damaged`,
  `test_a_visual_run_whose_record_cannot_be_read_is_damaged_named_and_kept` (2: EACCES, 중첩; library 와 native 경로의
  CLI). root 에게는 `chmod 000` 이 읽기를 막지 않으므로 EACCES 는 `sha256_file`·`Path.read_text` 를 그 경로에서만
  `PermissionError` 로 바꿔 준다.
* `tests/test_visual_run_tools.py::test_a_theta_run_that_fails_at_sfm_has_said_what_evidence_source_carries` (1): 증거
  없는 파노라마 폴더, PATH 에 COLMAP 없음 → 4, 첫 줄이 absent 증거 줄 ("cannot be told").
* `tests/test_visual_wording.py::test_the_visual_code_ranks_nothing_and_claims_no_refusal_by_every_consumer` (13, V-T7 의
  literal 검사와 같은 module 목록) 와 `::test_the_ranking_and_claim_patterns_bite` (1): 시각용 코드의 전체 글 (docstring·
  주석 포함) 에 순위 낱말과 "예외 없는 거부" 주장 (영어 두 형태) 이 없다.

### 12.4 hostile review

(V4 에서 채운다. 범위: 시각용 결과가 측정 경로로 새는 길, 런처가 allowlist 밖 명령을 실행하는 길, loopback 밖 bind,
단위가 붙은 시각용 숫자, 규칙을 끄면 실패하지 않는 테스트 — 지시서 §4 V4.)

**V1 의 batch review.** V4 의 hostile review (위 범위) 는 아직이다. V1 은 batch 마다 적대적 review 를 한 번씩 했다:
구현과 다른 agent 가 읽기만 하고 (worktree 는 고치지 않음), 의심은 scratch probe 와 scratch 사본의 변이로 확인했다
(사본마다 `minegs.__file__` 가 사본 아래인지 단언). 발견은 다음 commit (batch review fix) 이 반영했다.

| batch (범위) | 발견 | 처리 |
|---|---|---|
| 1 (WP1a–WP2b; §4.1·§4.2·§4.6·§5.2·§5.3·§5.6·§5.7·§5.9, AD-2·5·7·10·15) | must 0, should 6, nit 4. (1) `check_visual` 이 `metric`·`frame`·`unit`·`purpose`·`claims` 없는 `visual.json` 과 `metric: 0` 을 받음 (기본값과 lax Literal). (2) `.partial` 거부가 경로 이름만 봄 (`.`·`<id>.partial/model/..`·symlink 로 통과). (3) tree walk 가 목록을 못 읽는 디렉터리를 조용히 건너뜀. (4) AD-9 의 runner 절을 지워도 모든 테스트 통과. (5) §5.2 정규식이 한글에 붙은 단위·낱말 (`5m입니다`·`metric으로`) 을 놓침. (6) 상속되지 않는 잠금 fd 는 부모가 SIGKILL 되고 자식 (trainer·COLMAP·ffmpeg) 이 살아 있으면 §4.1 의 전제를 깸. nit: 검증기 넷이 테스트로 고정되지 않음; 쥔 잠금 파일을 지우면 두 번째 writer 가 들어옴; `sparse/0` 의 여분 파일·`sparse/1` 통과; data_factor·`mean_up` 교차 검사 없음 (fixture 의 `mean_up` norm 3) | `8c6581e`: (1)(2)(3)(4) 와 nit 셋 반영, 테스트와 변이 20 개 (§12.5). (5) 는 ASCII·NFKC 판으로 반영 (`area m2`·camelCase 는 V2, §12.6). (6) 은 WP3a 가 `pass_fds` 로, batch 2 review 가 stage process 로 닫음. 잠금 파일 삭제 nit 은 거부: 제안된 fstat/stat 비교는 그 경우를 잡지 못함 (scratch probe: 지운 뒤 두 번째 writer 의 fd 와 경로가 같은 새 inode) — 한계로 기록 (§12.6) |
| 2 (WP3a–WP4b; 계약 동작, 잠금 묶음, 실행 record) | must 0, should 4, nit 2. (1) train 단계의 `sfm_id` 비교를 지워도 통과 (다른 SfM 의 run 을 재사용). (2) 공통 비교 kind·pano_convention·crop_spec·nadir 범위가 테스트로 고정되지 않음. (3) ffmpeg·COLMAP 의 잠금 한계를 "Phase 3 를 바꾸거나 대체해야만 닫힌다" 고 적었으나 자식 interpreter 로 닫을 수 있음 (probe); "reaps" 도 틀림. (4) train 단계 거부가 frameset/·sfm/ 을 방금 쓴 뒤에도 "nothing was written". nit: group help 가 `run` 을 나열하지 않음; rename 직전 최종 이름 재검사가 테스트로 고정되지 않음 | `d14b5ff`: (1)(2)(4) 와 rename nit 반영 (테스트·변이), (3) 은 권고안대로 stage process 구현. group help nit 은 WP8 이 반영 (`4234fb6`) |
| 3 (WP5–WP6c; §2.3·§2.6·§5.1·§5.5·§7·§8·§14 R9·R15·R16·R20) | must 0, should 2, nit 2. 측정 경로: reviewer 자신의 base-vs-head harness 35 경우에서 comment 없는 Gaussian PLY 11 경우만 바뀜 (exit 0 → 2, 출력 없음), 나머지는 exit·출력·JSON·CSV 가 같음. (1) 첫 box 7 종 목록 때문에 `uuid`·`styp`·`junk` 로 시작하는 MP4 가 absent 가 되어 RMKN Image Type 2 를 놓침 (fail-open). (2) XML 선언의 모르는 encoding 이 `LookupError` 로 새어 exit 1. nit: tag 중복 거부가 테스트로 고정되지 않음; 모두 양성이지만 종류가 섞인 폴더가 absent 이고 화면 문구가 틀림 | `d891ecc`: 넷 다 반영. (1) 은 다듬어 반영: 알려진 첫 box 는 크기와 상관없이 walk (파일이 첫 box 안에서 잘린 경우를 absent 로 만들지 않으려고), 다른 type 만 크기·인쇄 가능 검사 |
| 4 (WP-R·WP7·WP8·WP9; §5.10·§9 (b)(d)·§10 V1·§12) | must 0, should 2, nit 3. (1) V-T7 의 literal 검사가 `glob` 이라 `minegs/visual/profiles/__init__.py` 를 읽지 않음: `--data-factor` 거부에 단위를 넣은 변이 ("…, a 2 m step …") 를 CLI 가 그대로 보이고 (exit 2) V1 테스트 369 개가 통과. (2) COLMAP 캐시 key 가 flag·commit 을 담지 않는 손 token (`flags-v1`) 이고 tag 의 commit 확인은 cache miss 일 때만 돎: cmake 줄이나 고정 commit 만 고치고 `v1` 을 올리지 않은 PR 은 옛 binary 를 복원해 green. nit: §12.5 의 CI CLI 시간 범위가 셋째 실행 (22.7 s, 259.5 s) 을 빠뜨림; 4.0.4 빌드 시간이 §5.10 이 말한 §12.2 가 아니라 §12.5 에만 있음; §12.5 에 host 경로 하나. 그 밖에 §12.3 의 테스트 참조와 경우 수, §12.5 의 수와 CI 결과, diff 범위, 인용 줄 번호는 맞음 | `173b0cd`: 다섯 다 반영. (1) `rglob` (13 module) 과 그 범위를 고정하는 테스트, 변이 4 개 (§12.5). (2) recipe 를 `.github/colmap-4.0.4.sh` 한 파일로 옮기고 key 끝에 그 hashFiles 를 넣음; 매 실행 banner 의 version·commit 과 `global_mapper` 를 확인 (§12.2). nit 셋은 §12.2·§12.5 정정 |
| final (V1 전체, `cbd1730..173b0cd`; 두 reviewer 가 따로) | must 1, should 4, nit 3. (1, must) `visual train` 이 crash 가 남긴 `frameset.partial/`·`sfm.partial/` 을 입력으로 받아 학습함 (AD-10 위반); `visual train` 은 OUT_ROOT 잠금만 쥐어서 같은 WORKDIR 의 `visual run` 이 학습 중에 둘을 "죽은 process 의 것" 으로 지웠고, 그 run 의 `frameset_id`·`sfm_id` 디렉터리는 더 없었음 (scratch probe, 동시 실행 포함). (2) `check_visual` 이 읽지 못하는 `visual.json` (EACCES) 과 깊게 중첩된 JSON 에 `PermissionError`·`RecursionError` 를 흘림: `visual run` 의 train 단계가 exit 1 이고 `find_visual_runs` 가 멈춤. (3) `visual run` 이 SOURCE 를 단계 감싸개 밖에서 읽음: 읽지 못하는 이미지, 재개 때 읽지 못하는 동영상, UTF-8 이 아닌 파일 이름이 traceback 과 exit 1. (4) V-T12·V-T14 (거부)·V-T16·V-T17·V-T18·V-T20·V-T22·V-T24 의 테스트가 exit code 를 단언하지 않음 (§8; 동작은 맞음). (5) `visual/tools.py` docstring 의 첫 낱말이 지시서의 금지 순위 낱말 (영어 목록의 첫 낱말) 을 담음. nit: §12.1 의 V1–V4 공용 자리표시 줄을 바꿔 씀 (diff 의 유일한 지운 줄); `visual/__init__.py` docstring 의 "모든 평가·dataset·e2e 입구가 거부" 주장은 §2.3 밖 네 명령 (`dataset chunks`·`chunk-plan-verify`·`depth-supervision-verify`, `eval compare-runs`) 을 시험하지 않음 (probe 로는 모두 2); THETA 증거 줄이 성공한 실행 끝에만 나와 뒤 단계가 실패한 THETA 실행에서 안 보임 (#23) | `a41402d`: 여덟 다 반영 (반박·PO 보류 없음). 먼저 `173b0cd` 의 scratch 사본에서 모두 재현했다. (1) `.partial` 입력 거부 (§12.2). (2)(3) `ContractError` (2) 로 (§12.2). (4) CLI exit code 테스트 8 경우 (§12.3). (5)·docstring nit: 문구를 고치고 시각용 코드 전체 글의 순위 낱말·"예외 없는 거부" 주장 검사를 더함. 자리표시 nit: base 줄을 그대로 되돌림 (이제 `cbd1730` 대비 contract diff 에 지운 줄이 없다). 증거 줄 nit: 단계 앞에서 echo (§12.2). 테스트·변이·부모 실패는 §12.5 |

같은 날의 `claude/phase3-crop-rig` review (V1 이 아닌 Phase 3 PR) 의 F7 은 V1 의 이름 의존 자리 셋을 짚었고, WP-R 이 그
목록 (와 둘 더) 을 맞췄다 (§12.3).

### 12.5 검증

(구현 단계에서 채운다. §8 의 "끄면" 결과, 부모 commit 실패, 실제 ffmpeg·COLMAP 버전·등록 수·Sim(3) 잔차, 브라우저 smoke.)

**V1.** 따로 적지 않으면 2026-12-17 에 **[ran]**, Python 3.11 (세션의 venv: torch CPU, CUDA·gsplat 없음,
`PYTHONPATH` 로 시험하는 트리의 `minegs` 를 import 함을 `minegs.__file__` 로 먼저 단언). base 는 V1 의 base 인 main
`cc1c2f0` + `claude/phase3-crop-rig` (`cbd1730`) 의 `git archive` 이고, head 는 WP9 commit `4a4d6bc` 의 트리
(contract 문서만 다름; contract 를 읽는 테스트는 없다) 다. batch 4 review (`173b0cd`) 와 final review (`a41402d`) 가
바꾼 수는 이 절 끝의 "batch 4 review"·"final review" 에 따로 적었다.

*지시서 §4 V1 완료 조건 (PO 결정 2026-12-20).*

| 조건 | 판정 | 근거 |
|---|---|---|
| 합성 영상으로 visual run 이 exit 0 | **부분 충족** | CLI `visual run … --stop-after sfm` 이 실제 ffmpeg·COLMAP 4.0.4 로 exit 0 이다 (V-T50, 로컬·CI). 학습은 같은 작업 폴더에서 library 와 대체 trainer 로만 돌았고 (`real_training_execution: false`), 실제 학습까지 가는 CLI 실행은 없다. 그 기록은 V4 뒤 PO 데스크톱이나 RunPod 실행으로 채운다 (§9 (b) 1, §13.4 F10). RunPod 실행은 비용이 들어 PO 의 따로 승인이 있어야 한다 |
| 실제 COLMAP 이 최소 등록 이미지 수를 넘김 | 충족 | video 37 ≥ L 30, video360 96 ≥ L 72 (아래 V-T50 표, 로컬·CI) |
| 거부 테스트 전부 exit 2 | 충족 (V1 범위) | V1 의 거부 행이 CLI 에서 exit 2 이고 1 이 아님을 단언한다 (§12.3). V-T5·V-T11 은 V2·V3 이고, 도구 없음은 계약대로 exit 4 다 (V-T30) |
| 측정 경로 테스트는 바이트 그대로 | 충족 | 아래 "측정 경로의 바이트" |

*검사와 테스트 수*

| 항목 | 결과 |
|---|---|
| `ruff check .` / `ruff format --check .` | 둘 다 통과 (289 파일) |
| `-m "not viz and not visual_real"`, head | 3077 passed, 1 skipped (같은 RunPod opt-in), 28 deselected (viz 26 + visual_real 2), exit 0 (26 분 55 초, 다른 실행과 함께 돌아 느림). 경고는 base 에도 있는 torch UserWarning 하나 |
| 같은 표현식, base (`cbd1730`) | 1895 passed, 1 skipped, 26 deselected, exit 0 (20 분 14 초). skip 은 opt-in live RunPod (`tests/test_phase6_live.py:20`) |
| base 대 head (junit) | base 의 1896 id 가 모두 head 에 있고 결과가 같다 (1895 passed, 1 skipped). head − base 는 정확히 V1 의 테스트 1182 id 다 (`tests/test_visual_real.py` 밖의 V1 테스트 파일 18 개) |
| `MINEGS_REQUIRE_VIZ=1 -m viz`, head | 26 passed, 3080 deselected |
| `MINEGS_REQUIRE_VISUAL_REAL=1 -m visual_real`, head (COLMAP 4.0.4 CPU 로컬 빌드, ffmpeg 6.1.1) | 2 passed, 3104 deselected, exit 0 (13 분 34 초; 다른 실행과 함께 돌아 CI 보다 느림) |
| 테스트 수 | base 1922 collected → head 3106 (V1 이 더한 것 1184 = core 1182 + visual_real 2). 지운 테스트 없음. 처음 base `441b2f0` 은 `-m "not viz"` 1891, viz 26 |
| EncodingWarning (지시서 §5.4 의 명령, `-m "not viz and not visual_real"`) | exit 0. `grep EncodingWarning \| grep 'minegs/'` 는 0 줄이다. 경고 391 줄은 모두 이 branch 전부터 있던 test 파일 (`tests/test_cli.py`·`tests/test_e57_mapping.py` 등) 의 `open` 에서 나오고, `minegs/` 와 V1 의 test·test-support 파일에서는 0 이다 |
| CI (`4234fb6`, run `50089356084`) | 여섯 job green: core 3.10 (22 분 19 초)·3.11 (20 분 50 초)·3.12 (14 분 07 초) 각 3077 passed·1 skipped·28 deselected 와 Phase 9 smoke 두 줄 (`phase 9 visual frame set smoke ok`, `phase 9 visual smoke ok`); viz 26 passed; visual-real 2 passed (캐시 warm, 7 분 42 초); dockerfiles |
| CI (`4a4d6bc`, run `50111410309`) | 여섯 job green: core 3.10 (24 분 14 초)·3.11 (15 분 18 초)·3.12 (23 분 23 초) 각 3077 passed·1 skipped·28 deselected 와 Phase 9 smoke 두 줄; viz 26 passed; visual-real 2 passed (캐시 warm, 9 분 43 초); dockerfiles |
| CI (`173b0cd`, run `50126079578`) | 여섯 job green: core 3.10 (15 분 38 초)·3.11 (20 분 42 초)·3.12 (18 분 28 초) 각 3079 passed·1 skipped·28 deselected 와 Phase 9 smoke 두 줄; viz 26 passed; visual-real 2 passed (cold, 19 분 11 초, 아래); dockerfiles |

*부모 commit 에서 실패하는 새 테스트 (지시서 §5.5).* V1 의 테스트 파일과 test-support 파일 (`tests/test_visual_*.py`,
`tests/visual_fakes.py`, `tests/visual_scene.py`, `tests/phase9_scene.py`) 을 base 의 사본에 복사하고 base 의
`conftest.py`·`pyproject.toml`·제품 코드로 돌렸다. **k/K = 1155/1184** (core 1153/1182, visual_real 2/2).
* 879 + 2: 수집에서 ImportError (core 15 파일과 `tests/test_visual_real.py`; base 에는 `minegs.visual` 이 없다). 자명한
  경우다.
* 239: 테스트나 fixture 안의 lazy import 에서 ImportError (`tests/test_visual_separation.py` 의 222 는 module fixture
  가 시각용 run 을 만들고, `tests/test_visual_refusals.py`·`tests/test_visual_reference.py` 의 17 은 시각용 모델이나
  `minegs.core.gaussian_ply` 가 필요한 경우).
* 35: 동작으로 실패한다 (exit 2 가 나와야 할 자리에서 exit 0). V-T59 의 `eval geometry --diagnostic`·`eval sections` 는
  "raw PLY accepted only as diagnostic" 경고 뒤 계속하고, V-T60 은 `centerline length=88.7 m vertices=41`, V-T6 의 xyz
  `SFM_INTERNAL` 사본은 `centerline length=88.6 m vertices=45` 를 쓰고 exit 0, V-T62 는 숫자를 내고, V-T63 은
  `registration reg_… in …` 을 쓴다. library 경우는 `DID NOT RAISE ContractError`.
* 29 는 base 에서도 통과하고 그래야 한다: 바뀌지 않아야 할 판정을 고정하는 테스트다 (V-T59·V-T60 의 xyz 만인 scanner
  cloud, frame 을 단 Gaussian 모델, R9 의 다른 frame 넷, V-T62·V-T63 의 다른 reference 와 `--diagnostic` 없는 base
  문구, 한 전제 확인, V-T8 의 scan helper 자기 시험).
* V-T1–V-T4·V-T8–V-T10 은 이 branch 전부터 있던 거부를 고정하므로 base 에서도 동작은 맞다. WP6c 는 head 에서 만든 시각용
  트리를 base `441b2f0` 에 주고 같은 파일을 돌려 223 passed 를 보았다 [ran]. 그래서 그 거부들의 "끄면" 증거는 아래 E1–E13
  의 scratch 삭제다 (§8).

*규칙을 끈 변이 (지시서 §5.5, 계약 §8).* WP 마다 scratch 사본 (`cp -a`) 에 변이 하나를 넣고 사본의 `minegs` 를 import
함을 단언한 뒤 해당 테스트를 돌렸다 (commit 하지 않음). WP9 는 WP1a–WP8·세 batch review·WP-R 의 변이 407 개를
WP9 commit (`4a4d6bc`) 의 트리에서 한 번 더 돌렸다 (사본마다 단언, 해당 파일을 `-x` 로; want/keep 을 가진 WP8
변이는 `-x` 없이). batch 4 review 의 변이 4 개는 이 절 끝에 적었다.

| 묶음 | 변이 | 잡힘 | 통제 (변이 없음, 통과) | 옛 글자가 이 트리에 없음 | 살아남음 |
|---|---|---|---|---|---|
| WP1a | 27 | 23 | 0 | 4 | 0 |
| WP1b | 29 | 29 | 0 | 0 | 0 |
| WP2a | 26 | 26 | 0 | 0 | 0 |
| WP2b | 24 | 24 | 0 | 0 | 0 |
| WP1-2 review | 20 | 20 | 0 | 0 | 0 |
| WP3a | 26 | 26 | 0 | 0 | 0 |
| WP3b | 25 | 19 | 0 | 6 | 0 |
| WP4a | 43 | 43 | 0 | 0 | 0 |
| WP4b | 25 | 22 | 0 | 2 | 1 |
| WP3-4 review | 15 | 14 | 1 | 0 | 0 |
| WP5 | 25 | 20 | 1 | 4 | 0 |
| WP6a | 16 | 15 | 1 | 0 | 0 |
| WP6b | 25 | 24 | 1 | 0 | 0 |
| WP6c | 29 | 28 | 1 | 0 | 0 |
| WP5-6 review | 13 | 12 | 1 | 0 | 0 |
| WP-R | 12 | 12 | 0 | 0 | 0 |
| WP7 | 9 | 9 | 0 | 0 | 0 |
| WP8 | 18 | 18 | 0 | 0 | 0 |
| 합 | 407 | 384 | 6 | 16 | 1 |
| WP9: 위 17 개를 이 트리의 코드로 다시 씀 | 17 | 17 | 0 | 0 | 0 |

옛 글자가 이 트리에 없는 16 개는 batch review 나 뒤의 WP 가 그 줄을 고쳐 쓴 경우다: WP1a 4 (batch 1 review 가
`metric` 필드와 guard 의 읽기 방식을 다시 씀), WP3b 6 (CUDA·trainer 검사가 `require_cuda`·`pinned_trainer` 로 옮겨졌고,
`visual run` 이 같은 CLI 줄을 하나 더 가져 글자가 두 번 나옴), WP4b 2 (stage process 가 `run.py` 를 고침), WP5 4 (batch 3
review 가 `theta.py`·`cli/visual.py` 를 고침). WP9 는 16 개를 이 트리의 코드에서 같은 규칙을 끄도록 다시 써서 돌렸고
모두 잡혔다 [ran]. 예: `metric` 필드를 지우면 `test_vt21_the_saved_record_always_holds_metric_false_and_its_frame_and_unit`,
`visual train` 의 배너 줄을 지우면 `test_visual_train_writes_one_run_and_ends_with_the_banner`, 폴더의 "모든 이미지" 를
"어떤 이미지" 로 바꾸면 `test_a_folder_is_positive_only_when_every_image_says_so` 가 실패한다.

살아남은 하나는 WP4b 의 `phase3-ffmpeg-handed-the-lock` 이다. 그 변이는 Phase 3 의 ffmpeg 호출에
`pass_fds=held_lock_fds()` 를 넣는데, stage process (batch 2 review) 뒤로 Phase 3 는 잠금 registry 가 빈 자식
interpreter 에서 돌아 그 변이는 아무것도 넘기지 않는다. 변이가 뜻을 잃은 것이지 테스트가 무뎌진 것이 아니다. 같은
뜻 ("Phase 3 가 도구에게 잠금을 넘긴다") 을 이 트리에서 `close_fds=False` 로 다시 쓰면
`tests/test_visual_run_tools.py::test_phase3_tools_run_under_the_workdir_lock_and_hold_no_descriptor_of_it` 의 마지막
단언 (`assert not any(e["holds_lock_fd"] for e in seen)`) 이 실패한다 [ran]. WP9 (`4a4d6bc`) 가 고친 그 테스트의
docstring 이 말하는 대로다.

지시서 §5.5 의 최소 목록 (V1 에 해당하는 것):

| 지시서 §5.5 의 항목 | 이 트리에서 돌린 변이 | 처음 실패한 테스트 |
|---|---|---|
| §5.1 의 각 거부 | E1–E13 (WP6c, 아래 표) 과 시각용 쪽 변종 | 아래 표 |
| | R9 삭제 (WP6a `r9-deleted`) | `tests/test_visual_refusals.py::test_vt6_centerline_extract_refuses_the_visual_model` |
| | 2a 삭제: `to_tls` 에서·centerline 에서·helper 에서 (WP6a) | `test_vt59_eval_geometry_diagnostic_refuses_a_gaussian_ply_without_a_frame_comment`, `test_vt60_centerline_extract_refuses_a_gaussian_ply_without_a_frame_comment`, `test_the_refusal_wording_is_the_one_section_12_2_records` |
| | 2b 삭제: `eval geometry`·`eval register` (WP6b) | `tests/test_visual_reference.py::test_vt62_eval_geometry_diagnostic_refuses_a_sfm_internal_reference`, `::test_vt63_eval_register_refuses_a_sfm_internal_reference` |
| `metric: false` 기록 생략 | `metric` 필드 삭제 (WP1a, 다시 씀); 없는 key 를 기본값으로 읽음 (batch 1 review `load-presence-dropped`); `"metric": 0` 을 받음 (`metric-exact-type-dropped`) | `tests/test_visual_records.py::test_vt21_the_saved_record_always_holds_metric_false_and_its_frame_and_unit`, `::test_vt21_a_file_without_a_defaulted_key_does_not_load`, `::test_vt21_a_constant_is_read_with_its_own_json_type` |
| 시각용 문구에 단위 추가 | WP8: help 에 " m", record key 꼬리 `_m`, 화면 줄·배너 줄·거부 문구·프로파일 출처에 단위, option `--span-m`, choice `metric` (8 개, want/keep 대로); batch 4 review: `profiles/__init__.py` 의 `--data-factor` 거부에 단위 (`profiles-refusal-unit`) | `tests/test_visual_wording.py` 의 V-T7 테스트 (§12.3) |
| Theta preset 의 출처 기록 생략 | WP5 `preset-source-emptied`, `preset-source-without-unverified` | `tests/test_visual_theta.py::test_vt25_the_preset_is_the_contract_s_convention_and_says_it_is_unverified` |
| (V-T50 의 반전 검출기) | WP7 `theta-az-sign-plus` (실제 ffmpeg·COLMAP 4.0.4), `scene-planar-pano-path` | `tests/test_visual_real.py::test_vt50_real_ffmpeg_and_colmap_then_the_library_trains_in_the_same_workdir[video360]` |
| 런처 allowlist 밖 명령·`shell=True`·HOST·취소 시 자식 | V3 (V1 에는 런처가 없다) | — |

WP7 의 원래 실행에서 `az_sign` +1 (거울상) 은 실제 도구로 96/96 등록, 점 약 49 000 개였지만 Sim(3) max 0.8294 (18.5τ,
rms 0.58) 와 up 179.1° 로 실패했다. 등록 수와 점 수로는 거울상을 잡지 못하고 고정한 기하 단언만 잡는다. 평면 경로는
도구를 부르기 전의 하한 (s3/s1 = 0.0 < 0.05) 에서 0.5 초에 실패했다. sweep 에서도 둘 다 같은 테스트에서 실패했다.

*E1–E13: 기존 거부의 scratch 삭제 (WP6c, §8 의 V-T1–V-T4·V-T9·V-T10).* 거부 줄 하나를 지운 사본마다
`tests/test_visual_separation.py` 전체 (223) 를 돌렸다 [ran]. 모두 실패했고 통제 (변이 없음) 는 223 passed.

| 지운 거부 | 실패 | 그때의 결과 |
|---|---|---|
| E1 `load_registration` 의 None 검사 (`eval/register/models.py:288-289`) | 9 (V-T1 REGISTRATION) | exit 1 |
| E1a `load_frameset` (`ingest/video/models.py:214-215`) | 6 (V-T1 FRAMESET) | exit 1 |
| `load_sfm` (`ingest/video/sfm/models.py:126-127`) | 6 (V-T1 SFM 자리) | exit 1 |
| E2 `SURFACE_REQUIRED` (`eval/geometry/evaluate.py:144-145`) | 6 | "not a surface artifact" 로 바뀜 |
| E2·E3 not a surface (`evaluate.py:146-147`) | 12 | exit 1 |
| E2a·E3a `to_tls` 의 frame 거부 (`return pc`) | 6 | exit 0: `acc median=1000.0mm … chamfer=1000.0mm`, `mean A = nan m²` |
| E2c·E8·E13 `Manifest.load_dataset` (`core/manifest.py:348-349`) | 108 (V-T2 DATASET 18, V-T3 change-pair 12, V-T4 golden-gate 6, V-T9 72) | exit 1 |
| E4·E5 `load_section_input` 의 ValidationError 감싸기 (`eval/sections/models.py:196-202`) | 9 | |
| E6 `load_epoch` 의 `u_refusal` 감싸기 (`eval/change/pair_load.py:430-433`) | 12 | `build_config_verified (U)` 없이 `no manifest.json` |
| E7 config not found (`e2e/runner.py:497-498`) | 6 | exit 1 |
| E7 config ValidationError 감싸기 (`core/config.py:124-129`) | 9 | exit 1, 날 ValidationError |
| E7a status (`cli/e2e_cmd.py:104-105`) | 6 | exit 1 |
| E7a report (`e2e/report.py:672-673`) | 6 | 다른 문구 |
| E13 sync 의 not a dataset (`train/remote/bundle.py:117-119`) | 6 | exit 0, `rclone copy <visual tree> remote:visual …` |
| E13a `check_run` (`eval/surface/depth.py:218-219`) | 12 | exit 1 |
| E13a `load_record` (`train/runner/base.py:1076-1077`) | 12 | exit 1 |
| E13b `Manifest.from_dict` 가 받아들임 (V-T10 변종) | 156 (V-T10 의 6 과 그 뒤의 연쇄) | migrate 가 exit 0 으로 `visual.json` 을 덮어씀 |

시각용 쪽 변종 (같은 파일): record 에 `section_id` (12), 중첩 `section_id` (3, scan 이 재귀임을 보임), 시각용 트리에
`manifest.json` (60)·`workflow.json` (9)·`run.json` (15)·`surface.json` (12)·`phase2_report.json` (3), `sfm/` 에
`registration.json` (6), `frameset/` 에 `export.json` (3), 모델 라벨을 지움 (6, 2a 문구로 바뀜), 라벨과 2a 를 함께
지움 (6, exit 0: `mean A = nan m²`, `acc median=1000.0mm`).

*V-T6 의 변이가 실제로 exit 0 에 닿는다 (D45).* R9 를 지운 사본 (WP9 `4a4d6bc` 의 트리) 에서 시각용 모델에
`dataset centerline-extract` 는 `centerline length=10.0 m vertices=6 -> …/centerline.csv` 를 쓰고 exit 0 이다 (xyz
`SFM_INTERNAL` 사본은 `centerline length=88.6 m vertices=45`) [ran]. 대체 trainer 의 Gaussian 중심이 대체 SfM 의 점
(x 방향으로 늘어남) 이라서다.

*실제 ffmpeg·COLMAP (V-T50, §9 (b)).* L·τ·τ_rot·하한은 §12.2 1 의 값이고 도구를 부르기 전에 계산했다.

| | video | video360 (`--camera theta`) |
|---|---|---|
| 도구 | ffmpeg `6.1.1-3ubuntu5`; COLMAP `4.0.4 -- Structure-from-Motion and Multi-View Stereo` (Commit 9c23f69 on 2026-04-27 without CUDA), `global_mapper` | 같음 |
| 등록 / 렌더 view | 37 / 40 (선택이 40 중 37 을 남김), L 30 | 96 / 96, L 72 |
| 3D 점 | 9971 | 48875 |
| Sim(3) 중심 잔차 max (τ 와 비) | 0.00540 (τ 0.05877 의 0.092), rms 0.00300 | 0.00214 (τ 0.04490 의 0.048), rms 0.00106, 파노라마 12 개의 crop 중심 평균 |
| s3/s1, s3/τ | 0.0761, 3.45 (기록만) | 0.1165, 6.51 (도구 전에 단언) |
| 방향 max (τ_rot 0.95484°) | 0.200° (기록만) | 0.170° (forward 0.153°, up 0.170°) |
| `rig_frames` | null | {frame_count 12, max_frame_size 8} (판정 없음; P10-14 이름, §12.7 의 probe 와 같음. P10-14 앞의 이름으로 돌린 첫 scratch probe 는 {96, 1}) |
| `crop_intrinsics_drift` | null | 8 항목, record K 와 model K 가 같음 (fx = fy = 600) |
| CLI (`--stop-after sfm`) 시간 | 80.0 s (CI 다섯 실행 22.7–29.3 s) | 681.7 s (CI 다섯 실행 259.5–361.8 s) |

CI 의 visual-real job 은 다섯 번 모두 통과했다: run `50070524307` (`ea4204c`, cold 20 분 47 초: apt 133 s, configure·
build·install 649 s, 캐시 19.3 MB 저장), `50075817439` (`0cd9be5`, warm 9 분 49 초), `50089356084` (`4234fb6`, warm 7 분
42 초), `50111410309` (`4a4d6bc`, warm 9 분 43 초), `50126079578` (`173b0cd`, recipe 파일의 hash 로 key 가 바뀌어 cold
19 분 11 초: apt 102 s, configure·build·install 579 s, 새 key 로 저장; 테스트 7 분 00 초). 다섯 실행의 video Sim(3) max
는 0.00543–0.00546 (0.092–0.093 τ), 점
9 946–9 970 개, video360 은 0.00201–0.00365 (0.045–0.081 τ), 점 48 899–49 227 개, 방향 max 0.154–0.365°,
`rig_frames` {12, 8} 이었다. CI 의 COLMAP 은 MKL 을 BLAS 로 찾았다. 도구가 없을 때의 동작: `colmap` 이
PATH 에 없으면 `-m visual_real` 은 2 failed (CLI exit 4 "colmap is required") 이지 skip 이 아니다 [ran, WP7].

*측정 경로의 바이트 (§9 (a), 지시서 §4 V1 완료 조건; 계획의 측정 경로 동일성 검사).*
1. 정적 범위: `git diff --diff-filter=M --name-only cbd1730 -- minegs/` 는 `cli/dataset.py` (R9·R16, `centerline_extract`
   안 +10), `cli/main.py` (`visual` 등록과 group help, +6/−1), `eval/geometry/evaluate.py` (R15 는 `to_tls` 의 UNKNOWN
   분기, R20 은 `--diagnostic` 분기, +15), `eval/register/run.py` (R20, reference `read_ply` 뒤 +9), `viz/wording.py`
   (더하기만, +118/−0) 다. 각 덩어리는 `TLS_GLOBAL`·`LOCAL_METRIC`·xyz 만인 입력이 닿지 않는 분기의 거부다. `tests/`
   에서는 `tests/conftest.py` 만 바뀌었고 지운 줄이 없다.
2. 같은 통과 집합: base 와 head 에서 `-m "not viz and not visual_real"` 을 junit 으로 돌려 비교했다 (위 표).
   기존 테스트는 하나도 사라지거나 결과가 바뀌지 않았고, 늘어난 것은 V1 의 테스트뿐이다. viz 는 head 에서 26 passed 다
   (base 의 viz 도 26 개, 바뀐 viz 테스트 없음).
3. 산출물 digest: 시계 (`minegs.core.provenance.datetime`), id 난수 (`secrets.token_hex`), `git_commit` 을 고정하고 같은
   출력 경로에서 base 와 head 를 차례로 돌렸다. (i) `tests/phase4_scene.py::video_scene` 의 library 연쇄 (frame
   set → 대체 SfM → `register_sfm(reference_ply=<TLS_GLOBAL>)` → `build_dataset_from_sfm`, 파일 116 개), CLI `eval register
   --reference-ply` 를 reference 여섯 (TLS_GLOBAL, comment 없는 xyz, LOCAL_METRIC, SOURCE, BACKEND_INTERNAL, frame 을 단
   Gaussian) 으로, 그 registration 으로 CLI `dataset from-sfm` (파일 25 개), 합성 dataset 의 `eval geometry` 를 reference
   일곱 × (`--diagnostic` holdout·전체, 검증된 surface 의 claim·`--diagnostic`) 으로: 36 경우, 출력 파일 167 개, exit 0
   이 28·2 가 8 (base 에서도 거부되는 경우). (ii) 고정 입력의 `eval geometry --diagnostic`·`eval sections`·`dataset
   centerline-extract` 17 경우 (출력 파일 16 개, exit 0 이 16·2 가 1). 두 묶음 모두 exit code, 화면 출력, 모든 출력
   파일의 sha256 이 base 와 head 에서 같다 [ran]. 입력 파일의 sha256 은 실행 전후로 같았다. 바뀐 결과는 새 거부뿐이고
   그것은 V-T59–V-T63 과 V-T6 이 고정한다 (위 부모 commit 의 35).

*diff 검사 (`cbd1730` 대비, scratch script).* 데이터 파일 (영상·프레임·PLY·splat·spz·e57·db·bin·npy) 추가 없음. 바뀐 기존
`tests/` 파일은 `tests/conftest.py` 뿐이고 지운 줄 없음, 지운 테스트 파일 없음. 바뀐 기존 `minegs/` 파일은 위 다섯뿐.
`docs/PHASE9_CONTRACT.md` 의 모든 덩어리는 `## 12.` 와 `## 13.` 사이이고 §12.7 은 그대로. `docs/PHASE3_CONTRACT.md`·
`docs/PHASE8_CONTRACT.md`·`docs/PHASE10_CONTRACT.md`·`docs/ARCHITECTURE.md`·`minegs/viz/formats/ply3dgs.py` 는 그대로.
README 는 383 행 하나, ROADMAP 은 마지막 행 뒤의 더하기 하나. V1 테스트 파일에 skip·xfail·`importorskip` 없음, 테스트에
더한 host 경로 없음. 금지 표현 grep (지시서 §1·§7.2 의 Theta·Windows 표현, "모든 metric 소비자가 거부" 의 영어 문구,
§9 의 G1 성숙도 문구, §11 의 설계상 불가능 문구, G2·사람 gate 를 통과로 적는 줄) 은 WP9 commit 까지 더한 줄에서
0 건이다. 지시서 §1 이 시각용 결과에 금지한 세 영어 낱말도 문서·CI·pyproject 의 더한 줄에 없다 (§12.2 의 정규식
인용은 낱말 그대로가 아니다).

*batch 4 review (`173b0cd`).* V1 테스트가 2 개 늘었다: 새
`tests/test_visual_wording.py::test_vt7_the_literal_scan_reads_every_module_of_the_visual_package` 와 parametrize 경우
`::test_vt7_every_message_of_the_visual_code_passes_both_guards[visual/profiles/__init__.py]`. 위의 수는 WP9 트리의
것이고, `173b0cd` 의 트리에서 `-m "not viz and not visual_real"` 은 3079 passed, 1 skipped, 28 deselected, exit 0
(21 분 39 초) 이다 (V1 의 core 테스트 1184). 두 테스트는 base 에서 같은 파일의 수집 ImportError 로 실패한다
(k/K 1157/1186) [ran].
* review 의 변이 (`--data-factor` 거부에 "…, a 2 m step …") 를 고치기 전 트리 (`4a4d6bc`) 에 넣으면 CLI 는 그 문구를
  보이고 `tests/test_visual_wording.py` 는 53 passed 다 [ran].
* `173b0cd` 의 트리에서 변이 4 개 (WP8 목록에 더함) 는 모두 기대한 테스트에서 실패했다 [ran]: `profiles-refusal-unit`
  과 `profiles-refusal-phase8-word` (`--data-factor must be an integer before training`) →
  `::test_vt7_every_message_of_the_visual_code_passes_both_guards[visual/profiles/__init__.py]`; 검사를 `glob` 으로
  되돌림 → `::test_vt7_the_literal_scan_reads_every_module_of_the_visual_package`; 되돌림과 단위 변이를 함께 → 같은
  테스트 (그때 module 별 경우는 단위를 보지 못하고 통과한다).
* recipe 파일 (`.github/colmap-4.0.4.sh`): `check` 를 가짜 `colmap` 여덟으로 돌렸다 [ran]. banner 가 4.0.4·`Commit
  9c23f69` (또는 더 긴 hash) 이고 `global_mapper` 가 있으면 exit 0, 다른 commit·`Commit Unknown`·7 자보다 짧은 hash·
  4.0.3·4.0.40·`global_mapper` 없음은 exit 1 이다. 로컬 COLMAP 4.0.4 (같은 commit) 도 통과한다. `build` 는 stub
  `git`·`cmake`·`ninja` 로 돌려 cmake 인자가 이전 YAML 과 같은 flag 임을 보았고, tag 의 commit 이 다르면 exit 1 이다.
  실제 빌드는 key 가 바뀐 `173b0cd` 의 push 에서 CI 가 했다 (cold, run `50126079578`, 아래).

*final review (`a41402d`).* 발견 여덟을 먼저 `173b0cd` 의 `git archive` 사본에서 재현했다 [ran]: `.partial` 두 입력으로
학습해 `visual_…` 를 쓰고 (학습 중 동시 `visual run` 이 둘을 "no longer runs" 로 지움), EACCES (`setpriv` 로 DAC
capability 를 뺌)·중첩 200 000 의 `visual.json` 에 `PermissionError`·`RecursionError`, 읽지 못하는 SOURCE 이미지·재개의
동영상·UTF-8 이 아닌 이름에 exit 1 과 traceback, COLMAP 없는 THETA 실행 (exit 4) 에 증거 줄 0 개, 금지 낱말 grep 1 건,
contract diff 의 지운 줄 1 개, §2.3 밖 네 명령의 거부 (모두 2, 쓴 것 없음). 고친 트리의 수:
* V1 테스트가 43 개 늘었다 (§12.3 의 "final review 의 새 테스트"; V1 의 core 테스트 1227, 수집 3151). `a41402d` 의
  트리에서 `-m "not viz and not visual_real"` 은 3122 passed, 1 skipped (같은 RunPod opt-in), 28 deselected, exit 0
  (21 분 21 초, 아래 실행·변이와 함께) 다 [ran]. 경고는 base 에도 있는 torch UserWarning 하나. 그 실행 뒤에 바뀐 것은
  테스트 두 파일의 docstring·주석과 정규식을 조각으로 쓴 것뿐이고, 그 두 파일은 아래 3.10 실행과 3.11 재실행에 들었다.
* 부모 실패 (`173b0cd` 의 제품 코드에 `a41402d` 의 테스트 파일 여섯): 새 테스트 **23/43** 이 실패한다 (`.partial` 10,
  record 읽기 4, SOURCE·frames·record 6, 증거 줄 1, 순위·주장 검사 2 module) [ran]. 통과하는 20 은 셋이다:
  `test_vt12_to_vt24_refusals_exit_2_through_the_command` 8 (동작은 전부터 맞았고 빠진 것은 증거였다; 아래 변이),
  처음부터 깨끗한 11 module 의 검사, 정규식 자기 시험 1. 순서를 바꾼 세 테스트 (§12.3) 도 부모에서 실패하고, vt30 의
  video 경우는 통과한다.
* 변이 14 개 (scratch 사본마다 `minegs.__file__` 단언, 해당 테스트만) 는 모두 잡혔고 통제 14 개는 통과했다 [ran]:
  `.partial` 검사 삭제 (10 실패), resolve 하지 않음 (symlink·`..`·`.` 의 6), frame set 쪽만 삭제 (5);
  `check_visual` 감싸개 삭제 (6), `RecursionError` 빼기 (중첩 3); SOURCE digest 감싸개 삭제 (2), 그 `UnicodeError`
  빼기 (1), 재개의 동영상 sha256 감싸개 삭제 (1), `frames/` 감싸개 삭제 (1); 증거 줄을 실행 끝으로 되돌림 (2); 순위
  낱말을 되돌림·"예외 없는 거부" 문장을 되돌림 (각 그 module 1). §8 의 exit code 를 보는 변이는 둘이다: V-T16·V-T24 의
  거부 class 를 `ContractError` 이면서 `MissingDependencyError` 인 class 로 바꾸면 CLI 는 4 로 끝나고, 새 CLI 테스트의
  그 경우만 실패하며 그 행의 library 테스트 (V-T16 둘, V-T24 8 경우) 는 모두 통과한다.
* 실제 ffmpeg·COLMAP (`-m visual_real`, `MINEGS_REQUIRE_VISUAL_REAL=1`, 로컬 COLMAP 4.0.4 `9c23f69`, ffmpeg 6.1.1):
  2 passed, exit 0 (8 분 01 초, 다른 실행과 함께). video 37/37 등록 (40 중 37 선택), 점 9 954, Sim(3) max 0.00544
  (0.093 τ), rms 0.00301, 방향 max 0.200°; video360 96/96, 점 49 181, Sim(3) max 0.00420 (0.093 τ), rms 0.00210,
  방향 max 0.321°, `rig_frames` {12, 8}. THETA 증거 줄은 CLI 와 library 둘 다에서 첫 줄이었다.
* Python 3.10.20 venv: 바뀐 테스트 파일 여섯 (`tests/test_visual_records.py`·`test_visual_run.py`·
  `test_visual_run_tools.py`·`test_visual_theta.py`·`test_visual_train_failures.py`·`test_visual_wording.py`) 은 541
  passed, exit 0 (3 분 34 초) [ran]. 같은 여섯을 최종 트리에서 3.11 로 다시 돌려도 541 passed, exit 0 이다 [ran].
* EncodingWarning (지시서 §5.4 의 `-W default::EncodingWarning`, 위 여섯 파일): 경고는 한 줄이고 torch 자신의 `open`
  (`site-packages/torch/__init__.py:441`, venv 경로에 `minegs` 가 들어 있어 `grep 'minegs/'` 에 걸림) 이다.
  `minegs/` 패키지와 `a41402d` 의 테스트에서 나온 것은 0 이다 [ran].
* `ruff check .`·`ruff format --check .` 통과 (289 파일). viz 코드는 바뀌지 않아 `-m viz` 는 다시 돌리지 않았다.
* diff: `docs/PHASE9_CONTRACT.md` 의 덩어리는 모두 §12.1–§12.6 안이고 `cbd1730` 대비 지운 줄이 없다. 바뀐 제품 파일은
  `minegs/visual/{__init__,tools,train,records,run}.py` 와 `minegs/cli/visual.py` 뿐이고, 바뀐 테스트는 모두 이 branch
  에서 새로 만든 파일이다. 더한 줄에서 금지 순위 낱말·"예외 없는 거부" 영어 문장 grep 은 0 건이다.

*실행하지 않은 것.* 브라우저 smoke (V1 에는 브라우저 화면이 없다), 실제 GPU 학습, Windows·WSL2, 실데이터, 사람 gate.

### 12.6 한계와 미룬 것

(구현 단계에서 채운다.)

**V1.**
* **실제 학습은 돌리지 않았다.** 이 환경과 CI 에는 GPU 와 gsplat 이 없다. native trainer 경로는 executor 를 부르기
  직전까지 (CUDA·trainer sha 거부, argv·env, recorder) 만 시험했고, 모든 record 는 `real_training_execution: false`
  다. upstream 이 `trainer_input/` 을 읽는다는 CI 의 증거는 대체 Parser 와의 대등성뿐이고 (S3), 실제 증거는 감사의
  byte 동일 Parser 실행 (§2.1 A1·A2) 이다.
* **V-T5 (V2)·V-T11 (V3) 가 아직이다.** 측정용 viewer·export 의 시각용 거부는 V2 다. 그래서 "모든 metric 소비자가
  거부한다" 고 쓸 수 없다. V1 이 시험한 입구는 §12.3 의 V-T1–V-T4·V-T6·V-T8–V-T10·V-T59–V-T63 이다.
* **Theta 는 확인되지 않았다 (`unverified`).** 테스트가 만든 MP4·JPEG 는 README 와 RFC 의 배치를 따른 것일 뿐 실제
  THETA 파일이 아니고 호환의 증거가 아니다 (§5.5). 0x4001 의 offset 기준은 [inferred] 이고 PO 의 첫 실제 파일을
  기다린다. 증거는 실행 시작에 SOURCE 에서 읽으므로, 그 뒤 추출 전에 바뀐 동영상은 다음 실행의 `source_sha256` 비교만
  잡는다. trak 의 직속 자식이 아닌 uuid box 와 확장 XMP 는 읽지 않는다. 첫 8 바이트가 우연히 box header 처럼 보이는
  다른 형식은 walk 되어 실패하면 거부된다 (fail-closed).
* **WSL2·native Windows 에서는 돌리지 않았다.** Windows 의 잠금 분기는 Linux 에서 대체 `msvcrt` 로만 시험했고, drvfs
  (`/mnt/<drive>`) 위의 잠금 동작과 실제 `msvcrt.locking` 은 시험하지 않았다.
* **쓰기 잠금의 한계.** (a) stage process 자체가 SIGKILL 되면 그 도구 (ffmpeg·COLMAP) 는 잠금 없이 계속 돌 수 있다.
  `visual run` 은 "was ended by signal 9" 로 보고하고 `.partial` 을 지우며, 다음 잠금 보유자는 늦은 쓰기를 만날 수
  있다. interrupt 에서 Phase 3 의 `subprocess.run` 은 도구를 죽이지만 기다리지 않는다. stage process 와 도구는
  `visual run` 의 stdout·stderr 를 물려받는다. (b) 손으로 지운 `.minegs-write.lock`: writer 가 쥔 동안 지우면 두
  번째 writer 가 새 파일을 잠그고 들어온다. 감지하지 않는다 (§12.4 batch 1). (c) native Windows: `pass_fds` 가 없어
  trainer·도구가 잠금을 쥐지 않고 stage 는 process 안에서 돌며, `msvcrt` 잠금은 process 에 붙는다. PO 경로는 WSL2
  (#2 (d)) 다.
* **image_set 의 하위 폴더 `.jpg` 와 data_factor 2·4.** 고정된 Parser 는 `images_<f>_png/` 만 만들고 하위 폴더를 만들지
  않아 `FileNotFoundError` 로 실패한다 [ran, scratch, 실제 Parser]. visual 문은 이것을 쓰기 전에 거부하지 않고 처리된
  학습 실패 (exit 2, `failed.log`) 로 끝낸다. 고정하는 테스트:
  `tests/test_visual_fakes.py::test_jpg_frames_in_a_subfolder_fail_in_the_parser`,
  `tests/test_visual_train_failures.py::test_nested_jpg_photos_fail_inside_the_trainer_as_a_handled_failure`. §5.3 5 에
  없는 경우이고, 쓰기 전 거부는 계약에 없는 거부를 더하는 일이라 뒤의 개정 후보다.
* **PO 가 정할 해석 (§12.2 2).** D21 (video360 은 `--camera theta` 필수), D27 (`--stop-after` 하나만 Phase 8 검사에서
  면제), D28 (정규식과 상수를 V2 표시보다 먼저 V1 에 넣고 한글·NFKC·`_` 읽기를 더함), D39 (ROADMAP 의 Phase 9 상태 행
  :35 는 V4 까지 실제보다 뒤처짐), D9 (COLMAP 빌드 flag `ONNX_ENABLED=OFF`·`CCACHE_ENABLED=OFF`), 그리고 stage process
  설계 (frame·SfM 단계를 잠금을 넘겨받은 자식 interpreter 에서 돌림; 계약에 없던 process 구조이고 V3 의 취소와 이어짐).
* **R20 의 e2e 결과는 시험하지 않았다.** `--through ingest` 가 시각용·comment 없는 Gaussian reference 를 이제 INGEST
  에서 거부하는 것 (§12.2 3, D38) 에는 테스트가 없어서 ROADMAP 행에 적지 않았다.
* **§5.2 guard 가 잡지 못하는 것.** 숫자 없는 `area m2`, 따로 선 `m2`, camelCase key (`lengthMeters`). 목록 (§5.2) 을
  바꾸는 일이라 V2 의 정규식 작업에 남겼다. V-T7 의 literal 검사는 시각용 코드 (`minegs/visual/` 아래 전체와
  `minegs/cli/visual.py`) 의 문구만 읽는다. 시각용 명령이 부르는 Phase 3·학습 코드가 내는 거부 (예: PATH 에 COLMAP
  없음) 는 그 코드의 문구이고 이 검사 밖이다.
* **O-16 (S6 위험).** 합성 clip 에서 실제 COLMAP 4.0.4 는 video 37/40 (점 9 946–9 971 개), video360 96/96 을 등록했다 (§12.5).
  실데이터에서는 돌리지 않았다.
* **기존 테스트의 rich 줄바꿈 취약성.** `tests/test_depth_render.py::test_a_reference_cloud_in_the_wrong_frame_is_refused`
  (이 branch 전부터 있는 테스트, 고치지 않음) 는 pytest 의 tmp 경로가 길면 rich 가 `not TLS_GLOBAL` 을 줄에서 나눠
  base 에서도 실패한다. 기본 basetemp (full suite, CI) 에서는 통과한다.
* **COLMAP 빌드의 BLAS.** CI 의 CMake 는 MKL (`libmkl-full-dev`) 을 찾았고, 로컬 빌드에는 MKL 이 없었다. 둘 다 같은
  단언을 비슷한 잔차로 통과한다 (§12.5).
* **실행하지 않은 것.** 사람 gate (PO 의 첫 데스크톱 실행), 브라우저 smoke (V1 에는 화면이 없다), 실데이터, G2.
* **final review 뒤에 남은 것.** (a) `visual train` 은 OUT_ROOT 의 잠금만 쥐고 FRAMESET·SFM 의 WORKDIR 는 잠그지
  않는다. 이제 `.partial` 입력은 거부하고, 최종 이름의 단계 디렉터리는 어떤 실행도 자동으로 지우지 않으므로 (AD-10)
  남는 경합은 사람이 학습 중에 그 디렉터리를 지우거나 고치는 경우다. 학습 전의 record 검사 (`check_frameset`·
  `check_sfm`·`check_sfm_model`) 뒤의 변경은 감지하지 않는다. (b) §2.3 의 입구 목록 밖인 `dataset chunks`·
  `dataset chunk-plan-verify`·`dataset depth-supervision-verify`·`eval compare-runs` 는 review 의 scratch probe 에서
  시각용 트리·`visual.json` 을 모두 2 로 거부하고 아무것도 쓰지 않았지만, 그것을 고정하는 테스트는 없다.
  `minegs/visual/__init__.py` 는 이제 §2.3 이 적은 입구만 말한다. (c) 읽기 오류를 거부로 바꾼 자리는 §12.2 의 넷
  (`check_visual` 의 record 읽기, SOURCE tree digest, 재개의 동영상 sha256, 재개의 `frames/` digest) 이다. 시각용
  디렉터리 목록 자체를 읽지 못하는 경우 (`visual/` 의 `iterdir` 가 EACCES) 는 시험하지 않았다. (d) train 단계의
  완료 판정은 실행 종류를 보지 않는다 (PO 결정 2026-12-20, §12.2 2). 대체 trainer 의 run 은 CLI 로 만들 수 없지만,
  native 경로도 고정과 다른 gsplat 이면 `real_training_execution: false` 를 적고 (`train.py` 의 `real`), 그런 run 도
  뒤의 native 요청에서 완료로 본다. 건너뛴 줄과 요약이 `real_training_execution: false` 와 runner 를 보인다.
* **범위 밖 발견 (고치지 않음).**
  * ROADMAP :1179 의 "CUDA 없음 | `NoGpuError` (exit 4)" 는 코드 (exit 2, `docs/PHASE7_CONTRACT.md:65`) 와 다르다.
    V1 의 새 행은 exit 2 라고 적었다.
  * `viz/formats/ply3dgs.py:7-8` 의 docstring ("a distribution file cannot re-enter evaluation as `LOCAL_METRIC`") 은
    2a 덕분에 raw PLY diagnostic 경로에서도 이제 맞는 말이 되었지만 §14 대로 고치지 않았다.
  * Phase 3 의 `FrameSetRecord.extraction.tool_version` 은 여전히 `ffmpeg -h` 의 "Hyper fast Audio and Video encoder" 다
    (#20 은 따로; 시각용 record 는 `-version` 의 첫 줄만 담는다).
  * Phase 3 CLI 에서 ffmpeg 실패는 여전히 exit 1 이다 (시각용 경계만 2).
  * `stage_downscaled` 의 `.jpeg`·섞인 확장자 거부는 "Use data_factor 1." 로 끝나는데, image_set 의 허용 집합은 {4, 2}
    라서 시각용 경로가 그 조언을 거부한다 (§7 이 이 문구를 거부 문구로 지정하므로 Phase 4 코드는 그대로).

### 12.7 Phase 10 계약의 개정 표시: #13·O-6 이 P10-14 (b) 로 닫힘 (2026-12-17)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §14.1, §14.3) 이 이 계약에 대해 적은 개정이다. §0–§11·§13–§15 의 본문은
고치지 않았다 (#21 선례). 효력: Phase 10 계약 freeze (PO 결정 2026-12-17, PO 가 그 PR 을 merge 한 때) 부터다. 이 소절을
넣은 PR 은 `claude/phase3-crop-rig` 이고 V1 보다 먼저 merge 된다 (PO 결정 2026-12-17). 아래 `:N` 은 base `441b2f0` 에서
이 파일의 줄이다. 이 소절 (27 줄) 은 §12.6 의 끝 (base 1853 행) 과 빈 1854 행 뒤에 들어가므로, 이 PR 뒤에는 #13 이 1919 행,
O-6 이 1952 행이다.

* O-6 (`:1925`): 닫혔다. Phase 3 개정 P10-14 (b) 가 360 crop 이름을 `<view>/<view>_<stem>.png`, rig 의 `image_prefix`
  를 `<view>/<view>_` 로 바꿨다 (`ingest/video/build.py`, `ingest/video/rig.py`; `docs/PHASE3_CONTRACT.md` §17.8).
  COLMAP 4 는 `image_prefix` 를 뗀 나머지 이름이 같은 이미지를 한 rig frame 으로 묶으므로
  (`colmap:src/colmap/scene/rig.cc:346-352` [read]) 같은 parent 의 crop 이 한 frame 이 된다. scratch probe: COLMAP
  4.0.4 CPU, 합성 360 clip (파노라마 12 장 × crop 8), §5.4 의 video360 설정으로 `frames.txt` 는 옛 이름에서 크기 1 인
  frame 96 개, 새 이름에서 크기 8 인 frame 12 개였다 [ran] (`docs/PHASE10_CONTRACT.md` §12.5). 실데이터로는 돌리지
  않았다.
* #13 (`:1892`) 의 결정은 그대로다. Phase 9 코드는 crop 이름을 바꾸지 않고, `VisualRunRecord.sfm.rig_frames` (frame 수,
  가장 큰 frame 의 이미지 수) 를 판정 없이 기록한다 (§4.2). 이름은 Phase 3 코드가 바꿨고, 시각용 문은 Phase 3 의
  library 함수 (`build_frameset`·`run_sfm`) 를 바꾸지 않고 부르므로 (#18) 새 이름을 그대로 받는다. 그래서 V1 의
  `visual-real` job 의 360 실행은 새 이름으로 돌고, 그 `rig_frames` 는 위 probe 처럼 frame 수 = 파노라마 수, 가장 큰
  frame = n_yaw 가 될 것이다 [inferred]. 그 값은 V1 이 기록한다.
* V1 은 이 개정 뒤에 merge 된다. crop 이름이나 `image_prefix` 에 기대는 V1 의 테스트는 V1 PR 이 새 이름에 맞추고 이
  §12 에 나열한다 (`docs/PHASE10_CONTRACT.md` §13.3 S6).
* P10-14 앞에 쓴 360 frame set (옛 이름) 은 `run_sfm` 이 출력 디렉터리를 건드리기 전에 거부한다 (ContractError,
  exit 2; `docs/PHASE3_CONTRACT.md` §17.8). 그래서 이 개정 앞의 작업 폴더에서 `visual run` 이 frameset 단계를 완료로 건너뛰고
  SfM 단계를 돌리면 이 거부를 만난다 (§6 의 단계 판정) [inferred]. main 에는 V1 코드가 아직 없어서 그런 작업 폴더도
  없다.

### 12.8 Phase 10 계약의 개정 표시: 실데이터 결정 (P10-32·P10-33, 2026-12-20)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §13.6, §14.1, §14.3) 이 이 계약에 대해 적은 개정이다. §0–§11·§13–§15 의 본문은
고치지 않았다 (#21 선례). 효력: PO 결정 2026-12-20, PO 가 `claude/contract-realdata` (문서만) 를 merge 한 때부터다. 이
소절은 그 PR 이 넣었고 (이유는 Phase 10 §14.4), 구현은 Phase 10 의 V1 후속 1 (P10-33)·V1 후속 2 (P10-32) 이며 런처 줄은
V3 가 merge 순서와 무관하게 만든다 (기본값, Phase 10 Q41). 「PO 문구:」 뒤의 따옴표 안이 PO 의 결정 문구이고, 줄 번호와
함께 쓴 따옴표 안은 그 frozen 줄의 문구다. 기본값은 Phase 10 §13.6 의 PO 확인 항목 (Q 번호) 이고, RDn 은 Phase 10 §14.1
의 2026-12-20 행 번호다. 아래 `:N` 은 base `aff7e5f` 에서 이 파일의 줄이고, 다른 파일 이름 뒤의 `:N` 은 머리말의 짧은
인용 규칙을 따른다. 이 소절 (53 줄) 은 빈 2783 행 뒤에 들어가 base 2784 행 (§13) 부터 53 줄을 민다 **[ran]**.

* RD19 (P10-33). PO 문구: "영상은 일정 간격 (기본 0.5 s) 마다 가장 선명한 한 장을 고른다. Phase 3 선택 방식의 개정이고
  visual run 의 video 기본값이다." 선택 규칙은 Phase 3 §17.9 와 Phase 10 §13.6 의 P10-33 문단이다. 기본값 (Q18–Q24, Q45,
  Q48, Q50):
  * D16 (`:2105-2106`) 의 뜻은 그대로다: `visual run` 은 선택값을 정하지 않고 Phase 3 의 기본값을 받는다. 그 기본값이
    kind·SOURCE 로 갈린다 (`--kind video` 영상 파일은 창 방식, 그 밖은 blur 60·dHash 6). frozen `:2106` 의 "selection
    60/6" 은 그 kind·SOURCE 의 기본값으로 읽는다 (`--kind video` 영상 파일은 창 방식의 `interval_s`).
  * §5.9·§6 (`:1246-1251`, `:1327`, `:1347-1348`): `--kind video` 영상 파일에 `--fps` 를 주면 exit 2 다 (Q18). 그 입력의
    `ExtractionRecord.fps` 와 `source.extraction.fps` (§4.2 `:625`, `:688`) 는 null 이 참값이다. O-8 (`:2856`) 의 닫힘은
    video360 영상 파일에 그대로다. VisualRunRecord 는 P10-33 으로 바뀌지 않는다. ffmpeg 가 PATH 에 없으면 지금처럼
    exit 4 다 (`:1381`, `:1421`, V-T30 `:1480`) **[read]**. ffmpeg 가 있고 §5.9 의 `ffmpeg -version` 첫 줄의 판이 5.1
    미만이거나 그 줄에서 판을 읽지 못하면 `--kind video` 영상 파일은 exit 2 다 (Q45; 대체 추출은 제외).
  * 재개 (§6): 이 개정 앞의 `--kind video` 파일 작업 폴더는 frameset 단계가 differs (exit 2, 지우지 않음) 이고,
    video360·디렉터리 작업 폴더는 done 그대로다.
  * §12.2 (`:1887-1889`) 의 L·τ·τ_rot 은 그대로다 (L 을 낮추지 않는다, `:1561-1562`). L 의 25 % 몫의 이유 (프레임 선택이
    떨어뜨릴 몫) 를 창 방식에서 어떻게 읽는지는 V1 후속 1 이 이 §12 에 적는다. V-T50 은 창 선택 규칙을 시험하지 않으므로
    **[read]** V1 후속 1 이 새 visual_real 테스트를 더한다.
* RD20 (런처, V3). §15.1 L2 (`:3058`), §15.2 fps 행 (`:3096`), §5.8 (`:1185-1187`) 은 `--kind video` 영상 파일에 `--fps`
  를 붙이지 않고 fps 입력란을 보이지 않는다 (기본값, Q18). V1 후속 1 은 런처를 고치지 않는다 (Q41).
* RD21 (P10-32, visual run). PO 문구: "Phase 3 SfM 과 visual run 이 360 파노라마 폴더 하나와 영상 하나를 한 복원으로
  받게 한다." 기본값 (Q6–Q15):
  * `visual run SOURCE WORKDIR --kind combined --camera theta --video FILE` (SOURCE 는 360 파노라마 폴더). frozen `:588`
    의 "작업 폴더 하나는 입력 하나다" 는 combined 에서 입력 한 쌍으로 읽고, frozen `:599-600` (§4.1) 의 "다른 입력을
    넣으면 거부한다" 는 그 쌍의 어느 하나가 달라도 거부로 읽는다. video·video360·image_set 의 기존 거부 메시지 문자열은
    바이트 그대로 두고, combined 는 자기 분기와 메시지를 갖는다 (Q9). §6 의 CLI 요약 (`:1294-1296`) 에 `--kind combined`
    와 `--video FILE` 이 더해진다.
  * VisualRunRecord 1.1 은 `source.parts[2]` 를 둔다 (`:622-630`). `rig_frames`·`crop_intrinsics_drift` 는 crop 이 있는
    kind 에 기록한다 (`:633`, `:641`).
  * theta 투영 증거와 2:1 검사는 pano 폴더에만 한다 (`:1064-1065`). data_factor 는 combined {1} 이고 기본도 1 이다 (§5.3
    `:972`, §5.7 `:1115-1123`, §6 `:1308-1309`; Q9). combined 에 2·4 는 §7 (`:1439`) 대로 exit 2 다. 재개 비교는 part
    마다다 (`:1321-1333`).
  * SfM 은 combined 에만 crop K 를 카메라별로 고정하고 휴대폰 초점을 추정하는 incremental mapper 다 (Q7). §5.4 frozen
    `:1039` 의 "mapper 는 global" 은 combined 에서만 개정되고 다른 kind 에는 그대로다. V1 후속 2 가 COLMAP 4.0.4 로
    실행해 확인하기 전에는 구현하지 않고, 실패하면 Phase 10 §13.6 STOP 표의 S10 이다.
  * 초점 진단은 visual.json 과 console 에 내지 않는다 (§5.2 guard `tests/test_visual_wording.py:388`, `:661`; 순위 낱말
    guard `:694`) **[read]**.
* RD22 (#18, 인용). #18 (`:1338`, `:2826`) 은 그대로다: Phase 3 함수를 바꾸지 않고 부른다. §1 의 non-goal (`:132-134`,
  Phase 3 출력 형식·측정 경로 바이트) 은 Phase 9 의 범위다. kind video 영상 파일 (P10-33, ffmpeg 판 검사 포함) 과 kind
  combined (P10-32) 의 Phase 3 변경은 Phase 10 계약의 개정 (Phase 3 §17.9) 이 하고, Phase 9 는 그 함수를 그대로 부른다.
* RD23 (명시적 비변경). 런처는 combined 를 받지 않고 (`:3094`), 시각용 profile (§5.7 `:1101-1124`) 은 P10-35 밖이다.
* RD19–RD21 의 테스트. 새 번호는 V1 후속 1 이 V-T64 부터 매기고 (마지막 V-T63) **[read]**, V1 후속 2 는 그 다음부터
  매긴다. 이름 있는 기존 테스트 변경은 Phase 10 §13.6 STOP 표 S6 행의 V1 후속 1·2 몫이고, 각 V1 후속 PR 이 구현 사실을
  이 §12 에 적는다.

### 12.9 Phase 10 P10-33 와 video360 거부의 구현 기록 (V1 후속 1)

Phase 10 의 단계 PR V1 후속 1 (`claude/phase10-v1fu-select`) 이 §12.8 의 RD19·RD22 (P10-33) 와 Phase 10 §14.1 의 RD25 를
구현한 사실이다. 규칙은 PO 의 Q48 (b) 답 (2026-12-22, Phase 10 §13.8) 으로 읽은 Phase 10 §13.6 의 P10-33 문단이고,
설계의 읽기는 Phase 10 §12.2 의 "V1 후속 1" 이다. RD20 의 런처 줄은 V3 몫이라 이 PR 이 고치지 않았다 (Phase 10 Q41).
아래 `:N` 은 base `b8814fe` 에서 이 파일의 줄이고, 다른 파일 이름 뒤의 `:N` 은 그 파일의 base `b8814fe` 줄이며, 이 PR 이
더한 코드는 함수 이름으로 적는다. 이 소절과 그 뒤의 빈 줄 (135 줄) 은 §12.8 끝의 빈 2836 행 뒤에 들어가 base 2837 행
(§13) 부터 135 줄을 민다.

* 코드 (RD25). `minegs/visual/run.py` 의 `check_run_args` 는 디렉터리의 `--fps` 거부 ("--fps is only for a video file")
  뒤, 유한성 검사 앞에서 `--kind video` 영상 파일의 `--fps` 를 거부한다 (exit 2, "--fps is not taken for a --kind video
  file: …", WORKDIR 을 만들기 전, 도구를 찾기 전). 그 입력의 요청 fps 는 None 이다. `_phase3_frameset` 은 그 입력에
  `fps` 를 넘기지 않고, 대체 추출을 받았으면 `synthetic_fps=DEFAULT_FPS` (2.0) 를 넘긴다. video360 영상 파일은 지금처럼
  `fps=req.fps` 다. `BLUR_THRESHOLD`·`HAMMING_THRESHOLD` 는 Phase 3 의 `THRESHOLD_BLUR`·`THRESHOLD_HAMMING` (60.0·6)
  이다: `build_frameset` 의 기본이 None 이 되어 `_default` 로 읽으면 None 이기 때문이다. `INTERVAL_S` (0.5) 와
  `CANDIDATE_FPS` (10.0) 를 더했다. `DEFAULT_FPS` 는 `extract_command` 의 2.0 그대로이고, 이제 video360 영상 파일의
  추출률이자 대체 추출의 간격이다. `minegs/cli/visual.py` 는 `--fps` 의 도움말만, `minegs/visual/stage_process.py` 는
  docstring 만 바꿨다.
* D16 (`:2105-2106`). §12.8 의 읽기 (`:2797-2799`) 대로 만들었다: visual run 은 선택값을 정하지 않는다. 재개 비교의
  기대값은 Phase 3 의 resolver `resolve_selection` 을 visual run 이 넘기는 값으로 불러 얻는다 (`_requested_selection`).
  그래서 `--kind video` 영상 파일은 창 방식 (`interval_s` 0.5, 0.0/−1) 이고, 그 밖은 60/6 이다.
* `ExtractionRecord.fps` 와 `source.extraction.fps` (§4.2 `:625`, `:688`). §12.8 의 "null 이 참값이다" (`:2800-2801`) 는
  (b) 에서 맞지 않는다. 참값은 표본율이다: 실제 ffmpeg 는 10.0 이고, 대체 추출은 `synthetic_fps` (visual run 에서 2.0,
  `real_execution false`) 다. VisualRunRecord 는 그 값을 옮겨 적을 뿐이고 (`minegs/visual/train.py:523`) 스키마는 바뀌지
  않았다 (Phase 10 §13.6 의 레코드 버전 "P10-33 은 이 레코드를 바꾸지 않는다"). O-8 (base `:2909`) 의 닫힘은 video360
  영상 파일에 그대로다.
* ffmpeg 판 (`:2803-2804`) 은 PO 문구 "ffmpeg 판 요구는 두지 않는다" 로 뜻이 없다: 판을 검사하지도 그것으로 거부하지도
  않는다 (레코드의 `tool_version` 은 임계값 방식처럼 적는다). §5.9 의 `ffmpeg -version` probe 와 그 두 기록은 그대로다.
  ffmpeg 가 PATH 에 없으면 지금처럼 exit 4 이고 메시지도 같다 (V-T30, `tests/test_visual_run_tools.py:220-229` 그대로).
* 재개 (§6; §12.8 `:2805-2806`). `_frameset_diffs` 는 `selection.method` 를 먼저 비교한다. 이어 임계값을 resolver 의 값
  (0.0/−1 또는 60/6) 과, `selection.interval_s` 를 요청과, `extraction.fps` 를 ffmpeg 레코드면 10.0, 대체 추출 레코드면
  2.0 과 비교한다 (`_requested_rate`). 이 개정 앞의 `--kind video` 파일 작업 폴더 (FrameSetRecord 1.0, migration 으로
  `method "threshold"`) 는 damaged 가 아니라 differs 다 (exit 2, 지우지 않음): "differs from this request
  (selection.method: recorded 'threshold', requested 'interval_max_blur'; selection.blur_threshold: recorded 60.0,
  requested 0.0; selection.hamming_threshold: recorded 6, requested -1; selection.interval_s: recorded None, requested
  0.5)" (V-T67). video360 파일, image_set 폴더, `--kind video` 폴더의 1.0 작업 폴더는 done 이다.
* L 의 25 % (§12.2 1, `:1887-1889`; §12.8 `:2807-2809`). 그 몫의 이유는 "프레임 선택 (blur 60·dHash 6, `visual run` 이
  바꾸지 못함) 이 떨어뜨릴 몫" 이었다. 창 방식은 후보가 있는 창을 하나도 떨어뜨리지 않으므로, V-T50 `[video]` 의 40
  프레임 clip 은 40 장을 COLMAP 에 넘긴다 (임계값 방식은 37 장을 남겼다, §12.5 의 V-T50 표). 그래서 25 % 는 등록되지
  않을 몫의 여유로 남고, L = 30 (`:1561-1562`), τ, τ_rot 은 그대로다. 이 branch 의 `build_frameset` 에 V-T50 의 2 fps
  clip 을 넣으면 후보 200, 창 40, 남김 40 이고, 남긴 frame `v_k` 는 모두 render k−1 이다 (불일치 0) **[ran]** (scratch,
  COLMAP 은 돌리지 않음). CI (`86cb70d`, run `51144452507`·`51144277331`) 에서 `[video]` 는 등록 40 / 렌더 40 (L 30),
  Sim(3) 잔차 max 0.079 τ 로 통과했다 **[ran]** (Phase 10 §12.5). 넘지 못했으면 STOP 이고 L 을 낮추지 않는다.
* RD22 (#18, `:1338`). visual run 은 개정된 Phase 3 함수를 그대로 부른다. Phase 3 의 새 video360 증거 거부 (Phase 3
  §17.10) 는 visual run 에서 §5.5 의 판독 뒤에 같은 파일을 다시 읽어 같은 답을 내므로 visual run 의 동작은 바뀌지
  않는다: dual-fisheye THETA 파일은 지금처럼 Phase 9 의 메시지로 먼저 거부된다.
* 판독기의 이동 (Phase 10 §12.2 15). 영상 판독기 (TIFF·RMKN, MP4 상자 walker, Spherical v1 XML,
  `mp4_projection_evidence`) 는 `minegs/ingest/common/projection_evidence.py` 로 옮겼고 `minegs/visual/theta.py` 가 같은
  객체를 다시 내보낸다 (`__all__` 그대로). JPEG 판독기, `folder_projection_evidence`, `source_projection_evidence`,
  `describe_evidence`, preset, `check_two_to_one` 은 `theta.py` 에 남았다. Phase 9 의 메시지 12 개는 base 의 출력과
  바이트가 같다 (V-T69). §5.2 guard 와 순위 낱말 guard 를 새 모듈에도 건다 (V-T69;
  `tests/test_visual_wording.py:650-671` 은 `minegs/visual/` 와 `minegs/cli/visual.py` 만 돈다).
* 새 실제 ffmpeg 테스트의 자리 (Phase 10 §12.2 18, PO 확인). Phase 10 §13.6 (`docs/PHASE10_CONTRACT.md:3387`) 의
  `tests/test_visual_real.py` 대신 새 파일 `tests/test_visual_real_select.py` (`visual_real` marker) 다.
  `tests/test_visual_real_hooks.py:141-151` 의 개수 단언 ("2 deselected") 이 그 파일의 항목을 V-T50 둘로 묶기 때문이다.
  V-T50 과 hooks 의 테스트는 바뀌지 않았다.
* 이름 있는 기존 테스트의 변경 (Phase 10 §13.6 STOP 표 S6 행의 V1 후속 1 몫; 모두 그 범위 안, base 줄). seam 의 꼴은
  그대로라 `tests/test_visual_run_tools.py:492-516` 과 `tests/visual_fakes.py:1741-1783` 은 바꾸지 않았다.
  `tests/test_phase3_gate.py` 와 그 밖의 기존 테스트도 바꾸지 않았다. V-T28 의 kind video 몫은 V-T65 가 맡는다.

| 이름 있는 자리 | 바꾼 것 |
|---|---|
| `tests/visual_fakes.py:808-824` | `build_inputs` 가 kind video 에 `{"synthetic_fps": 2.0}`, video360 에 `{"fps": 2.0}` 을 넘긴다. docstring 은 그대로 |
| `tests/visual_fakes.py:1871-1904` | stand-in ffmpeg 가 `pipe:1` 호출 (`-vf fps=F` 가 없으면 exit 1) 에 프레임마다 PPM 을 round(F / 2) 번 쓴다 (F 10 이면 5 번: 프레임 3 장이 후보 15, 창 3). `EXIT` 이면 첫 프레임 뒤 그 값으로 끝나고, 읽는 쪽이 사라지면 exit 1 이다. 파일 pattern 의 분기는 바이트 그대로 |
| `tests/visual_fakes.py:1960-1984` | `fake_ffmpeg_script` 가 테스트 프로세스에서 만든 PPM 바이트를 base64 로 담는다 |
| `tests/visual_fakes.py:1799` | 바꾸지 않음 (판 검사가 없어 뜻이 없다) |
| `tests/visual_scene.py:21-22`, `:59` | 주석만, 두 kind 로 적음 (video360 은 2.0 추출, kind video 는 0.5 s 창마다 같은 표본 다섯 가운데 남긴 `v_%06d` (창 + 1)) |
| `tests/test_visual_run.py:373-377`, `:389-395` | `Case(tmp_path, "video360")`, 단언은 그대로 |
| `tests/test_visual_run.py:707-718` | fps 경우를 `("video360", {"fps": 3.0}, "extraction.fps: recorded 2.0, requested 3.0")` 으로 |
| `tests/test_visual_run.py:794-822` | hamming 경우를 `{"interval_s": 1.0}` 과 "selection.interval_s: recorded 1.0, requested 0.5" 로, `fps=DEFAULT_FPS` 를 `synthetic_fps=DEFAULT_FPS` 로 |
| `tests/test_visual_run.py:1332-1349` | CLI 의 `blur`·`hamming`·`interval_s` 기본은 None, `BLUR_THRESHOLD`·`HAMMING_THRESHOLD` 는 resolver 의 상수 (60.0, 6), `INTERVAL_S` 0.5, `CANDIDATE_FPS` 10.0, `DEFAULT_FPS` 2.0 |
| `tests/test_visual_run_tools.py:183-212` (V-T28) | `Case(tmp_path, "video360")` 과 docstring 한 문장. frozen V-T28 의 단언 (`-vf fps=…`, `ExtractionRecord.fps` 가 넘긴 값, 기본 2.0, 두 자리의 판 줄) 은 그대로 |
| `tests/test_visual_run_tools.py:886` | docstring 만 ("Phase 3 kills the tool it started") |
| `tests/test_visual_run.py:102-150`, `:169-190`; `tests/test_visual_run_tools.py:163`, `:381`, `:459`, `:571`, `:831`, `:922`, `:961` | 바꾸지 않음 (pipe 에 답하는 stand-in 으로 그대로 통과) |

* 테스트 (V-T64–V-T75). 번호는 §12.8 대로 V-T64 부터다 (마지막 V-T63). V-T70–V-T75 는 `visual_real` 이고 실제 ffmpeg 만
  쓴다 (COLMAP 없음).

| V-T | 테스트 | 보는 것 |
|---|---|---|
| V-T64 | `tests/test_visual_run.py::test_vt64_fps_on_a_kind_video_file_is_refused_before_workdir_exists` (fps 2, 10, 0, nan) | library 와 CLI (`--stop-after frameset`·`sfm`) 의 exit 2 와 메시지 전체, traceback·banner·WORKDIR 없음, 추출을 부르지 않음, 빈 PATH (도구 조회 전). 0 과 nan 도 같은 거부 (유한성 검사 전). `--fps` 없으면 exit 4 (대조). `--kind video` 폴더는 "--fps is only for a video file" 그대로 |
| V-T65 | `tests/test_visual_run_tools.py::test_vt65_a_kind_video_file_takes_one_frame_per_window_from_a_ten_per_second_sample` | stand-in ffmpeg 를 부르는 디코드는 `sample_command` 하나 (파일 추출 없음), 레코드 (ffmpeg, real, fps 10.0, 창 방식 0.5·0.0·−1, 후보 15, 창 3, 남김 3, 빈 창 `[]`, `max_gap_s` 0.5), `frames/` 의 `v_000001..3` 이 clip 의 프레임과 픽셀이 같음, `source.extraction` 의 fps 10.0, 판 probe 한 번. 같은 WORKDIR 의 둘째 실행은 세 단계를 건너뛰고 다시 디코드하지 않음 |
| V-T66 | `tests/test_visual_run.py::test_vt66_a_substituted_kind_video_file_is_spaced_at_synthetic_fps_2` | 대체 추출의 settings 가 `{"pattern": "v_%06d.png", "synthetic_fps": 2.0}` (`fps` 없음), 레코드 (copy, real 아님, fps 2.0, tool None, 창 방식), 행과 창, 둘째 실행은 건너뜀 |
| V-T67 | `tests/test_visual_run.py::test_vt67_a_frame_set_written_before_p10_33_differs_and_others_stay_done`, `::test_vt67_a_1_0_frame_set_of_every_other_input_stays_done` (3) | base 의 임계값 함수로 만든 1.0 kind video frame set 은 migration 으로 읽혀 `check_frameset` 을 통과하고, library·CLI 가 위 differs 문장 그대로 거부, damaged 아님, 바이트 그대로. video360 파일, image_set 폴더, `--kind video` 폴더의 1.0 은 skipped |
| V-T68 | `tests/test_visual_run_tools.py::test_vt68_a_window_frame_set_with_another_interval_differs` | Phase 3 CLI 가 기본값으로 만든 창 frame set 은 visual run 의 frame 단계로 건너뜀. `--interval-s 1` 로 만든 것은 "differs from this request (selection.interval_s: recorded 1.0, requested 0.5)" 만, 파일은 그대로 |
| V-T69 | `tests/test_visual_theta.py::test_vt69_the_moved_evidence_readers_keep_phase_9_s_words_and_pass_the_visual_guards` | Phase 9 메시지 12 개가 base 의 출력과 같음 (XML parser 의 자기 문구는 실행 때 읽음), 재수출이 같은 객체, `PHASE9_WORDING` 의 값, 새 모듈의 §5.2·순위 guard, 새 모듈이 `minegs.visual`·`minegs.ingest.video` 를 import 하지 않음 |
| V-T70 | `tests/test_visual_real_select.py::test_vt70_the_sharp_frame_of_each_window_is_kept` | 창마다 한 장만 흐리지 않은 10 fps clip 에서 그 장을 남김 (표본 1, 9, 12, 15, 23, 26), 이름 `v_00000{w+1}`, 남긴 PNG 의 재도출 |
| V-T71 | `::test_vt71_a_blurred_stretch_still_keeps_one_frame_per_window` | 흐린 구간에서도 창마다 한 장, 남긴 장 둘이 blur 60 아래 (27.11, 27.04), 빈 창 없음, `max_gap_s` 가 창에서 나온 상한 0.9 이하 (0.8; 임계값 아님) |
| V-T72 | `::test_vt72_candidates_are_the_fps_filter_s_samples` (4) | 30000/1001, `start_s 0.35`, 그에 `duration_s 1.2`, 10 bit H.264 High 10: 후보 수가 같은 trim 의 `extract_command(fps=10.0)` PNG 수와 같음 (22, 19, 12, 22), argv 가 `sample_command`, 남긴 PNG 의 blur·dHash 재도출 |
| V-T73 | `::test_vt73_a_timestamp_hole_repeats_candidates_and_leaves_no_empty_window` | 2 s 구멍을 가진 Matroska clip: 후보 40 이 파일 수와 같음, 빈 창 없음, 이웃이 같은 구간 하나 (표본 10–28), 창 3·4 의 남긴 장이 같은 sha256 |
| V-T74 | `::test_vt74_per_candidate_time_at_1080p_and_4k_is_printed` (2) | 후보당 decode·blur·dHash·build 시간을 JSON 한 줄로 낸다. 시간은 단언하지 않는다 (값은 Phase 10 §12.5) |
| V-T75 | `::test_vt75_a_ten_bit_video_is_sampled_as_eight_bit_rgb` | 10 bit 영상을 `-pix_fmt rgb24` 의 8 bit RGB 로 표본함 (후보 12, 창 3, 남김 3) |

* 변이. scratch 의 저장소 사본 하나에 변이 하나를 넣고 그 사본의 `minegs` 를 import 하는지 확인한 뒤 돌렸다 **[ran]**
  (commit 하지 않음, 사본은 지움). 표의 앞 열 행은 visual run 을 바꾼 뒤 `tests/test_visual_run.py` 와
  `tests/test_visual_run_tools.py` 의 기존 테스트로 돌렸고 ("기존"), 그 가운데 넷은 잡히지 않아 V-T64–V-T68 을 더한
  이유가 되었다. V-T 는 V-T64–V-T68 의 11 항목과 `tests/test_visual_real_select.py` 의 visual_real 10 항목으로 돌린
  결과다 (앞 열 행 가운데 일곱은 두 묶음에 따로 돌렸다). V-T69 의 행은 Phase 3 쪽과 같은 실행이다. V-T74 에는 자기
  변이가 없다 (시간만 기록). Phase 3 쪽의 변이는 Phase 3 §17.11 에 있다. 표의 끝 행은 S6 이 이름 지은 `build_inputs` 의
  변경을 되돌린 변이이고 (리뷰 1 회차 뒤), `build_inputs` 를 부르는 여섯 파일과 `tests/test_visual_records.py` 로 돌렸다
  (Phase 10 §12.5).

| 변이 | 실패한 테스트 |
|---|---|
| kind video `--fps` 거부 없음 (fps 는 조용히 버려짐) | 기존 테스트 없음; V-T64 (4) |
| 그 거부를 디렉터리 검사 앞에 둠 | `test_vt27_a_directory_source_takes_no_fps`; V-T64 (4) |
| 대체 추출에 `synthetic_fps` 를 넘기지 않음 | 기존 17 (g1a video, 재개, V-T51, V-T30 video …) |
| 대체 추출 레코드에 10.0 을 기대 | 기존 3 (재개 skip `[video]`, final-name `[sfm]`, V-T30 colmap `[video]`) |
| ffmpeg 레코드에도 2.0 을 기대 | 기존 테스트 없음; V-T65, V-T68 |
| `selection.interval_s` 비교 없음 | 이름 있는 `:794-822` 의 `[interval_s]`; 임계값만 비교하는 변종은 V-T67, V-T68 |
| `selection.method` 비교 없음 | 기존 테스트 없음; V-T67 |
| 모든 입력에 60/6 을 비교 | 기존 3 (대체 추출 레코드에 10.0 을 기대와 같은 셋) |
| kind video 파일에 rate 2.0 을 Phase 3 로 넘김 | 기존 11; `fps` 를 넘기는 변종은 V-T64 (4), V-T65, V-T66 |
| stand-in 의 pipe 가 프레임마다 한 장 | 기존 테스트 없음; V-T65, V-T68 |
| 표본은 초당 2, 창은 초당 10 으로 셈 (`build.py`) | V-T65, V-T68, V-T70, V-T71, V-T72 (4), V-T73, V-T74 (2) |
| 대체 추출에 `synthetic_fps` 10 | V-T66 |
| 1.0→1.1 migration 없음 | V-T67, V-T67 의 다른 입력 (3) |
| kind video 폴더에 창 방식을 기대 | V-T67 의 `[kind_video_folder]` |
| blur 가 가장 작은 장을 남김 | V-T68, V-T70, V-T71, V-T72 (4), V-T73, V-T74 (2) |
| 창마다 첫 후보를 남김 | 위와 같은 10 |
| 창이 Δ 의 두 배 | V-T65–V-T68, V-T70–V-T74 (13) |
| 창 방식에 blur 하한 60 | V-T71 |
| 되풀이한 후보 (같은 blur·dHash) 를 지움 | V-T65, V-T68, V-T73 |
| trim 을 표본에 넘기지 않음 | V-T72 의 `[ntsc_start]`, `[ntsc_start_duration]` |
| `-pix_fmt rgb24` 없음 | V-T65, V-T72 의 `[ten_bit]`, V-T75 |
| `fps` 필터 없이 모든 디코드 프레임이 후보 | V-T65, V-T68, V-T71, V-T72 (4), V-T73, V-T75 |
| 남긴 장을 표본 번호로 이름 지음 | V-T65, V-T70 |
| `PHASE9_WORDING` 을 바꿈; 옮긴 문자열에 Phase 8 낱말; 새 모듈이 `minegs.visual` 을 import; `theta.py` 가 재수출 대신 감쌈 | V-T69 (변이마다 1) |
| `build_inputs` 가 kind video 의 대체 추출에 `synthetic_fps` 10.0 (S6 의 이름 있는 변경을 되돌림) | S6 밖의 기존 12 (`test_visual_fakes` 2, `test_visual_train` 의 vt29, `test_visual_train_failures` 의 vt16 2, `test_visual_trainer_input` 7) |

* visual run 의 도구 실패 (§5.4, §6) 는 그대로다: ffmpeg 가 0 이 아닌 값으로 끝나면 `CalledProcessError` 를 exit 2 로
  바꾼다 (`minegs/visual/run.py:713-717`, V-T31 은 pipe 에 답하는 stand-in 으로 그대로 통과). kind video 의 표본 decoder
  는 SIGINT 에 ffmpeg 를 죽이고 기다린다. "죽이고 기다리지 않음" 은 video360 추출과 COLMAP 에만 남는다
  (`minegs/visual/stage_process.py` 의 docstring).

### 12.10 Phase 10 계약의 개정 표시: 실데이터 결정 (P10-36·P10-37·P10-38, 2026-12-25)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §13.9, §14.1, §14.3) 이 이 계약에 대해 적은 개정이다. §0–§11·§13–§15 의 본문은
고치지 않았다 (#21 선례). 효력: PO 결정 2026-12-25 와 답 2026-12-26 (Phase 10 §13.10), PO 가
`claude/contract-realdata-2` (문서만) 를 merge 한 때부터다. 이 소절은 그 PR 이 넣었다 (이유는 Phase 10 §14.5). 구현은
Phase 10 의 V1 후속 2 (`claude/phase10-v1fu-rig`) 이다. P10-37 은 시각용 경로의 동작을 바꾸지 않는다. 「PO 문구:」 뒤의
따옴표 안이 PO 의 결정 문구이고, 줄 번호와 함께 쓴 따옴표 안은 그 frozen 줄의 문구다. PO 문구와 그 답 밖의 규칙은 모두
기본값이고, 물음은 Phase 10 §13.9 의 PO 확인 표에 있다. RDn 은 Phase 10 §14.1 의 행 번호다. 아래 `:N` 은 base `13d5a63`
에서 이 파일의 줄이고, 다른 파일 이름 뒤의 `:N` 은 그 파일의 줄이다. 이 소절은 빈 `:2971` 행 뒤에 들어가 base `:2972`
(§13) 부터 42 줄을 민다.

* RD35 (P10-36; §5.4 `:1019-1026`, `:1039-1040`, §6 `:1321-1324`). PO 문구: "360 rig 관계 (crop 사이, 렌즈 사이) 를 BA
  에서 고정하고, 결과에서 바뀌지 않았는지 검사한다."
  * mapper 는 그대로 global 이고 (`:1039-1040`), video360 의 SfM 옵션도 그대로다 (`:1023-1026`).
    `GlobalMapper.skip_retriangulation` 도 계속 넘긴다. 개정은 mapper 뒤에 COLMAP 명령을 더하는 것이다. rig 관계를
    설정값으로 되돌리고, 관계와 crop K 를 고정한 BA 를 한 번 더 돌린다. 이 추가가 `:1025-1026` 의 "바꾸려면 계약 개정"
    에 해당한다. video 와 image_set 의 명령은 하나도 바뀌지 않는다.
  * `visual run` 은 Phase 3 의 `run_sfm` 을 그대로 부른다 (#18, `:1338`). 그래서 관계의 검사도 그 안에서 돈다. 검사가
    실패하면 SfM 단계가 exit 2 이고, 다른 SfM 실패처럼 `sfm.partial/` 을 남기지 않는다.
  * 재개 (§6). SfM 옵션의 비교 (`:1322-1324`) 에 `rig_relation` 이 video360 에서만 더해진다. 그래서 이 개정 앞에 만든
    video360 작업 폴더의 SfM 은 "differs" 다 (exit 2, 지우지 않음). 사용자는 `sfm/` 을 옮기고 다시 돌린다. video 와
    image_set 작업 폴더는 완료 (done) 그대로다.
  * VisualRunRecord 는 바뀌지 않고 1.0 그대로다. `sfm.options` 는 지금처럼 `camera_model`·`fix_intrinsics`·`extra` 만
    옮긴다 (`:631-632`). 관계의 값은 `sfm/sfm.json` 에만 있고 visual.json 과 console 에 내지 않는다.
  * §12.2 의 K 고정 probe (`:1941-1943`) 는 그대로다. 더해진 BA 도 K 를 고정한다.
* RD39 (P10-37, 명시적 비변경). PO 문구: "이중 어안 360 영상 입력 (렌즈별 fisheye 모델, 렌즈 rig 고정, 렌즈 마스크)." 이
  입력은 Phase 3 의 측정 경로에만 있다. VisualRunRecord 의 `source.kind` (`:622`) 는 지금의 셋이다. 코드가 그 kind 를
  Phase 3 의 목록에서 가져다 쓰므로, P10-37 의 단계 PR 이 시각용 레코드의 kind 를 그 셋으로 묶는다. §1 의 non-goal
  (`:129-130`: 스티칭 전 원본과 THETA X 의 `_0`/`_1` 파일을 받지 않음) 은 그대로다. `visual run` 은 새 kind
  `dual_fisheye` 를 받지 않고, 런처의 입력 종류 (§15.2 `:3282`) 도 셋 그대로다. §5.5 의 투영 증거 거부와 메시지도
  그대로다.
* RD43 (P10-38; §12.8 의 RD21, `:2812-2828`). PO 문구: "360+휴대폰 조합은 보류한다. 초점거리 진단만 남긴다."
  * RD21 (`--kind combined`, `--video`, VisualRunRecord 1.1, 조합만의 incremental mapper) 은 보류다. 규칙은 지우지
    않으며, PO 가 다시 열 때까지 어느 단계 PR 도 구현하지 않는다. 그동안 §5.4 의 "mapper 는 global 이다" (`:1039`) 에는
    예외가 없다.
  * RD23 의 "런처는 combined 를 받지 않고" (`:2832`) 는 그대로 참이다.
  * 초점 진단은 `sfm.json` 에 남고, visual.json 과 console 에 내지 않는다는 것 (`:2827-2828`) 도 그대로다.
* 테스트. 새 번호는 V-T75 다음부터 매긴다. V1 후속 2 가 V-T76, P10-37 의 단계 PR 이 V-T77 을 쓴다. 이름 있는 기존 테스트
  변경은 `tests/test_visual_run_tools.py` 의 명령 목록 단언, FrameSetRecord 의 판을 적은 `tests/test_visual_run.py` 의
  단언 둘, kind 목록을 적은 `tests/test_visual_profiles.py` 의 단언 하나이고, Phase 10 §13.9 의 **이름 있는 테스트
  변경** 목록에 있다. V-T50 은 바뀌지 않는다. V1 후속 2 가 구현 사실을 이 §12 에 적는다.

### 12.11 Phase 10 P10-36 의 구현 기록 (V1 후속 2)

Phase 10 의 단계 PR V1 후속 2 (`claude/phase10-v1fu-rig`) 가 §12.10 의 RD35 를 구현한 사실이다. 규칙은 Phase 10 §13.9 의
P10-36 이다. 명령과 검사와 레코드는 Phase 3 §17.14 에, 계약이 정하지 않아 고른 읽기는 Phase 10 §12.2 의 "V1 후속 2" 에
있다. 아래 `:N` 은 base `e3acd74` 에서 이 파일의 줄이고, 다른 파일 이름 뒤의 `:N` 은 그 파일의 base `e3acd74` 줄이며, 이
PR 이 더한 코드는 함수 이름으로 적는다. 이 소절과 그 뒤의 빈 줄 (62 줄) 은 §12.10 끝의 빈 3013 행 뒤에 들어가 base 3014
행 (§13) 부터 62 줄을 민다.

* 코드. `minegs/visual/run.py` 에서 바뀐 것은 재개 때 비교할 옵션을 내는 `_sfm_compared` 와 그 호출 하나다
  (`visual_sfm_options` 는 docstring 의 첫 줄만 고쳤다). `visual run` 은 Phase 3 의 `run_sfm` 을 지금처럼 부르므로
  관계를 고정하는 명령과 검사도 그 안에서 돈다. `visual_sfm_options` 와 `extra`, VisualRunRecord 1.0, visual.json 의
  내용, console 의 줄은 그대로다. 관계의 값과 초점 진단은 `sfm/sfm.json` 에만 있다.
* 재개 (§6 `:1321-1324`). video360 에서만 `options.rig_relation` 을 `"fixed"` 와 비교한다. 이 PR 앞에 만든 video360 작업
  폴더의 SfM 단계는 damaged 가 아니라 "differs" 다. exit 2 이고, 메시지의 이유는
  `options.rig_relation: recorded '(missing)', requested 'fixed'` 하나이며, 작업 폴더의 파일은 바이트 그대로다. video 와
  image_set 의 작업 폴더는 완료 (done) 그대로다.
  * 사용자가 할 일은 둘 가운데 하나다. 그 작업 폴더의 `sfm/` 을 다른 곳으로 옮기고 같은 명령을 다시 돌리거나 (frame set
    단계는 건너뛴다), 메시지가 말하는 대로 새 WORKDIR 을 준다.
* 명령 (§5.4 `:1023-1026`, `:1039-1040`). video360 이 부르는 COLMAP 명령은 다섯에서 아홉이 되었다 (Phase 3 §17.14).
  mapper 는 global 그대로고 mapper 의 옵션 넷 (K 를 고정하는 셋과 `GlobalMapper.skip_retriangulation`) 도 그대로다.
  `extra` 는 mapper 에만 간다. video 와 image_set 의 명령 넷은 바뀌지 않았다.
* 새 거부가 보이는 모양. Phase 3 §17.14 의 거부가 나면 `visual run` 의 SfM 단계가 exit 2 이고, 다른 SfM 실패처럼
  `sfm.partial/` 을 남기지 않는다. 그 메시지에 §5.2 가 막는 낱말이 없는지는 Phase 3 T60 과 T80 이 본다. 파노라마가
  하나만 등록된 실제 360 실행 (예: `--max-frames 1`) 은 이제 거부된다. 파노라마 사이의 간격이 없어서 관계를 판정할 수
  없기 때문이다 (P10-36 ⑨). 대체 SfM 으로 만든 실행은 지금처럼 지나간다. K 를 고정하지 않은 360 실행의 거부 (Phase 3
  T79) 는 `visual run` 에 닿지 않는다. `visual_sfm_options` 가 video360 에서 언제나 K 를 고정하기 때문이다. `visual run`
  의 실제 실행도 결과의 K 를 보는 검사 (T80) 를 지나야 한다.
* O-11 (`:3089`). 360 입력에서만 닫혔다. Phase 3 이 mapper 의 폴더에서 binary 모델까지 센다. video 와 image_set 의 Phase
  3 실행에는 그 구멍이 남고, `visual run` 에서는 지금처럼 시각용 문 (§5.3 2) 이 직접 센다.
* O-5 (`:3083`, `:3262`). Phase 3 의 360 실제 실행과 `--dry-run` 에서도 닫혔다: `fix_intrinsics` 가 꺼져 있으면 거부한다
  (Phase 3 T79). CLI 의 기본값 False 와 `docs/ARCHITECTURE.md:261` 은 그대로다.
* V-T50. `tests/test_visual_real.py` 는 고치지 않았다. 관계의 검사가 `run_sfm` 안에 있어서 `[video360]` 도 그 검사를
  지나야 통과한다. 이 PR 의 코드와 실제 COLMAP 4.0.4 로 이 기계에서 (2 core 로 묶음, 다른 단계와 나눔) 돌린 결과는
  아래다 **[ran]** (2026-12-27; 1 passed). CI 의 값과 시간은 Phase 10 §12.5 에 적는다.

| V-T50 `[video360]` (파노라마 12 장 × crop 8, 1200 px) | 값 |
|---|---|
| 등록 이미지 / 점 | 96 / 96, 48,904 |
| Sim(3) 중심 잔차 최대 (τ 0.0449) | 0.00029 (0.0064 τ) |
| 방향 오차 최대 (판정하지 않음; τ_rot 0.955°) | 0.0066° |
| `rig_relation` | `unchanged`, 회전 최대 2.8e-14°, 중심 최대 간격의 3.6e-15 배 |
| `free_ba` (판정하지 않음) | 0.0090°, 간격의 0.00079 배 |
| 시간 | 테스트 557 s, 그 가운데 frame set 과 SfM 의 CLI 단계 530 s |

* 테스트. 번호는 §12.10 대로 V-T76 이다.

| V-T | 테스트 (`tests/test_visual_run.py`) | 보는 것 |
|---|---|---|
| V-T76 | `test_vt76_a_360_sfm_from_before_p10_36_differs` | video360: 새로 만든 SfM 단계는 건너뛴다. `sfm.json` 을 이 PR 앞의 꼴 (1.0, 그 key 없음) 로 되돌리면 library 와 CLI 가 위 문장 그대로 거부하고 (exit 2, traceback 없음), 작업 폴더의 바이트가 그대로이며 SfM 을 다시 부르지 않는다 |
| V-T76 | `test_vt76_the_sfm_of_the_other_kinds_stays_done` (video, image_set) | 새 레코드에 그 key 가 없고, 새로 만든 것과 1.0 으로 되돌린 것 모두 건너뛴다 |

* 변이. scratch 의 저장소 사본에 하나씩 넣어 V-T76 으로 돌렸다 **[ran]** (commit 하지 않음). 넷 모두 잡혔다: 비교를 뺌,
  모든 kind 에 비교, key 가 없는 것을 받음, Phase 3 이 그 option key 를 실제 실행에만 적음.
* 이름 있는 기존 테스트 변경 (Phase 10 §13.9 의 **이름 있는 테스트 변경** 목록; 단언의 뜻은 그대로다).

| 이름 있는 자리 | 바꾼 것 |
|---|---|
| `tests/test_visual_run_tools.py:341-348` | video360 의 명령 목록에 `rig_configurator`, `bundle_adjuster`, `model_converter`, `bundle_adjuster` 를 더해 아홉으로. image_set 의 목록은 그대로 |
| `tests/test_visual_run_tools.py:356` | mapper 를 뒤에서 둘째로 집던 것을 이름 `global_mapper` 로 찾는다. 이어지는 옵션 단언은 그대로 |
| `tests/visual_fakes.py:1809-1817` | 대체 COLMAP 이 아는 명령에 `bundle_adjuster` 를 더함 |
| `tests/test_visual_run.py:1902-1906`, `:1958` | FrameSetRecord 의 판 "1.1" 대신 `FrameSetRecord.SCHEMA_VERSION`. 그래서 `:40` 의 import 에 `FrameSetRecord` 가 더해졌다. 이 import 줄은 목록에 없고 이름 있는 변경에서 따라온 것이다 |

## 13. PO 결정 (결정됨 2026-12-16)

PO 가 2026-12-16 에 #1–#31 과 O-17 을 정했다. 각 표의 오른쪽 열 "결정 (2026-12-16)" 이 계약이다. freeze 리뷰에서 찾은
O-18 (reference 자리) 은 그 결정 밖이었고, 첫 freeze 편집 뒤 merge 전에 PO 가 따로 정했다 (같은 날, §13.3). "근거"·
"추천" 열은 초안의 기록으로 남긴다. 초안의 결정 전 기본값과 다른 결정은 그 열에 적었고 본문 규칙도 그 결정에 맞췄다
(§10 freeze).
PO 의 말: #2 (d) WSL2 안 native, V1 의 같은 interpreter 실행 그대로, V4 runbook 은 WSL2 기준. #10·#11 COLMAP 4.0.4 고정,
visual-real CI 는 4.0.4 CPU 소스 빌드 + prefix 캐시. #14 (i)+(ii'), §14 에 해당 코드 행 개정 추가. #25 측정용 viewer
도 AD-12 guard 적용, V2 를 기다리지 않고 Phase 9 와 별개의 작은 PR 로 먼저 한다 (`claude/viewer-guard`, Phase 8
AD-9·non-goal 준수 수정, 측정용 장면 내용·판정 불변, guard 테스트 포함). #4 `data_factor` 는 입력별 (video360 1,
video·image_set 2 또는 4), 런처 기본값으로 표시. 나머지 #1·#3·#5–#9·#12·#13·#15–#24·#26–#31 은 추천안대로 승인 ("PO
확인" 해석 포함). O-17 freeze 전 링크 확인은 하지 않고, 실제 버전은 PO 첫 실행 기록 (§4.5) 으로 확인한다. O-18 (따로,
merge 전) 은 추천안대로: `--diagnostic` 에서도 reference 가 `SFM_INTERNAL` 이거나, `UNKNOWN` 이면서 3DGS property 를 가진
PLY 면 거부 (`eval/geometry/evaluate.py:197-213`, `eval/register/run.py:166-170`), §14 에 R 행 추가, 구현은 V1 (negative
test 번호 부여), 기존 `LOCAL_METRIC` reference 를 받는 테스트는 그대로.

### 13.1 지시서 §3.3 의 결정 #1–#8

| # | 항목 | 근거 (감사) | 추천 | 결정 (2026-12-16) |
|---|---|---|---|---|
| 1 | 시각용 결과의 위치와 record | manifest 는 거짓 없이 쓸 수 없다 (`CoordinateFrames` 는 `LOCAL_METRIC`·`m` 만, §2.2 A11). metric 소비자의 거부가 이름 부재에 기댄다 (§2.3 6). Phase 8 export 의 write-once 선례 (`viz/export.py:384-456`) | 지시서 추천 그대로이고 구체는 §4.1–§4.2 다: `WORKDIR/visual/<visual_id>/` 와 `VisualRunRecord`. frameset·SfM id, 원본 digest, trainer 설정과 upstream 출처, 실행 여부, `metric: false`, 모델 sha256, 표시 up 축을 담는다. manifest·`run.json` 은 없고, `.partial` → rename 이다 | **추천대로** (초안 기본값과 같다). §4.1–§4.2 |
| 2 | Windows 데스크톱 (RTX 3080, `.venv` Python 3.12) 의 실행 경로 | §2.4 네 경로 비교표. 공통: fused-ssim 을 CUDA 컴파일러로 빌드해야 한다 (W4). native Windows 는 VS Build Tools + CUDA Toolkit 12.x (torch `cu124` 와 major 가 같아야 하고 12.4 면 경고도 없다) + MSVC 193x (VS 2022) 이고 (W18 [read]+[web]), Docker·WSL2 는 그 Linux 판이다. (a) native 3.12: gsplat cp312 wheel 이 없어 소스·JIT 빌드가 필요하다 (W1–W3). **trainer 가 COLMAP 모델을 읽는 첫 줄에서 반드시 멈춘다** (fork 의 native `'L'`, A10: C ABI 로 정해짐). COLMAP 4.0.0 Windows 바이너리는 없다 (W8). (b) native + 학습용 3.10 venv: gsplat wheel 이 있지만 A10 은 같다. interpreter 가 둘이다. (c) Docker Desktop: 이미지가 빌드된 적 없고 OpenImageIO·pip 격리·ffmpeg·viser·JIT 문제가 있다 (W13–W16). 런처를 container 안에서 돌리면 loopback 과 충돌한다 (W17). (d) WSL2 안에서 native: Linux 라서 A10·W17 이 없고 V1 의 같은 interpreter 구현이 그대로 맞는다. 비용은 Windows 브라우저에서 127.0.0.1 런처에 닿는지 (mirrored mode 는 Windows 11 22H2 이상 [web], NAT 기본 방식은 [inferred]) 와 `/mnt/<drive>` 경로 속도다 [inferred] | **감사로 정할 수 없다** (S4, §13.3 O-1). 지시서는 native 를 추천했지만, native Windows ((a)·(b)) 는 trainer 를 바꾸지 않는 한 학습 단계에서 반드시 멈춘다 (A10). 그래서 감사가 PO 에게 내놓는 후보는 (d) 와 (c) 다. (d) 는 저장소 수정이 가장 적고, PO 가 확인할 것은 브라우저 접속 하나다. (c) 는 이미지 수정과 런처 위치 결정이 따른다. fork 를 고치는 (a) 는 지시서 §1 "기존 trainer 그대로" 안인지 PO 확인이 필요했다 (결정 (d) 로 해당 없음). 어느 경로든 설치 순서는 이렇다: torch (CUDA, `cu124`) → CUDA Toolkit·컴파일러 확인 → gsplat → `pip install --no-build-isolation -r examples/requirements.txt` → minegs extras. 학습 venv 에는 `minegs[video]` 의 공식 pycolmap 을 넣지 않는다 (W5·W6). 정확한 버전은 V4 runbook 에 적고 PO 첫 실행이 기록한다 (§4.5) | **(d) WSL2 안 native** (PO). V1 의 같은 interpreter (`sys.executable`) 실행 그대로이고, V4 runbook 은 WSL2 기준이다 (§2.4 결정, §4.5, §5.3 6·8, §5.8, §9 사람 gate, §10 V4). (a) 의 fork 수정·(b) 의 별도 venv·(c) 의 이미지 수정은 범위 밖이다. PO 기록이 덮는 범위 (WSL2 경로) 와 Windows 문구는 §9·§11 이다 (**PO 확인**, §13.4 F7·F8). 초안 기본값은 "미정, 같은 interpreter 실행만 구현" 이었다 |
| 3 | 표시용 up 축 | `set_up_direction` 은 벡터를 받는다 (`viser/_scene_api.py:579`). `SFM_INTERNAL` 은 임의 회전이다. 측정용 up 축은 계약에 없다 (Phase 8 §13 #1). V/Z1 동영상은 상하 보정이 없을 수 있다 (§2.6 T3) | 지시서 추천 그대로다 (§5.6). 카메라 up 벡터 평균에서 회전만 구해 기록한다. viewer 는 기본으로 적용하고, export 는 `--apply-up-axis` 일 때만 적용하고 기록한다. 모델 파일은 바꾸지 않는다 | **추천대로** (초안 기본값과 같다). SH 가 있는 모델의 export 적용은 #29 |
| 4 | 학습 프로파일 (10 GB VRAM) | §5.7 표 (모두 upstream 줄). 측정 메모리: gsplat-7k 평균 4.3 GB, 30k 평균 5.7 GB, 30k 장면별 최대 10.58 GB (실외), 실내 2.23–3.17 GB (`gsplat:docs/source/tests/eval.rst:7-20,55-67`). RTX 3080 에서는 측정되지 않았다. upstream 벤치마크의 `data_factor` 2·4 는 장면 이름으로 고른 값이고 이유가 적혀 있지 않다 (`gsplat:examples/benchmarks/basic.sh:1-12`). 그 값을 다른 입력에 옮길 근거는 없다 [inferred]. 입력별 실제 학습 폭은 §5.7 의 표다 (360 crop 1200 → f=4 이면 300 px) | preset `default`. preview = 7 000 step (upstream 의 첫 저장 지점), full = 30 000 step (upstream 기본). `data_factor` 는 하나의 숫자를 옮기지 않고 입력 종류별로 PO 가 §5.7 의 표에서 고른다 (값은 upstream 이 쓰는 1·2·4 중 하나). 추천: video360 은 1 (crop 이 이미 1200 px 이고, upstream 이 학습하는 폭 규모다 [inferred]). video·image_set 은 입력 해상도를 보고 PO 가 2 나 4 를 고른다. PO 의 preview 실행이 VRAM 을 기록한다. `--packed`·MCMC 는 쓰지 않는다 | **입력별** (PO): video360 1, video·image_set 2 또는 4, 런처 기본값으로 표시. 이 문서는 video360 을 허용 {1}, video·image_set 을 허용 {4, 2} 에 기본 4 로 읽는다 (CLI `--data-factor`, 런처가 미리 고름) (**PO 확인**, §5.7, §6, §13.4 F1). preset `default`, preview 7 000 / full 30 000, `--packed`·MCMC 없음은 추천대로. 초안 기본값 (모든 입력 4) 과 다르다 |
| 5 | Theta preset | 제조사 문서: 카메라 스티칭 동영상은 equirectangular 이고 (T2), equirect JPEG 에 GPano XMP 가 있고 (T4), 셔터 쪽이 Rear 다 (T5). GPano 중앙 = heading (T5 [web]). 저장소 crop 방향 probe 에서 `az_sign=-1, az_offset=180` 이면 반전이 없다 (T6 [ran]). "중앙 = front" 를 적은 제조사 문장은 없다 | §5.5 의 값 `az_sign=-1, el_flip=false, az_offset_deg=180`, vendor "RICOH THETA". 출처 문자열에 "theta preset" 과 "unverified" 를 넣는다. 입력은 2:1 과 spherical 메타데이터로 검사한다 (#23). PO 의 실제 파일 기록 전에는 "unverified preset" 으로 표시한다 | **추천대로** (초안 기본값과 같다). §5.5 |
| 6 | 런처 기술 | 필요한 GUI 기능은 viser 1.1.1 에 모두 있다 (§2.7). 빠진 것 (파일 dialog·로그 자동 스크롤·버튼 hint) 은 1.1.x 안에 대안이 있다. 보안 구멍 둘 (share·Origin) 은 private API 로 막힌다 (D2·D3 [ran]) | Viser 1.1.x (`<1.2` 고정) 와 AD-12 의 guard. 새 web framework 는 넣지 않는다 | **추천대로** (초안 기본값과 같다). guard 구현은 #25 의 별도 PR 이 넣는 모듈을 쓴다 (AD-12) |
| 7 | 런처 범위 | 지시서 추천은 "시각용 경로 + 기존 run 열기·export" 다. "기존 run" 이 시각용 run 인지 Phase 8 측정용 run 인지는 지시서가 정하지 않았다 (**PO 확인됨 (2026-12-16)**). 측정용 run 을 넣으면 한 화면에 metric 장면과 NOT METRIC 장면이 함께 오고, 측정용 viewer 를 in-process 로 그려야 한다 | (a) 시각용 경로 + 작업 폴더의 기존 `visual/<id>/` 열기·export·verify. 측정용 run 의 view·export 는 CLI 로 둔다. E57·e2e·RunPod 탭은 없다 | **(a)** (추천대로). "기존 run" 을 시각용 run 으로 읽은 해석은 **PO 확인됨 (2026-12-16)**. §5.8 범위 |
| 8 | 360 crop 기본값과 nadir | pitch 0·FOV 90 crop 은 −44.98° 까지만 본다. `--nadir-el-deg` 가 −60 이나 −45 이면 0% 를 가린다. −40 은 3.42%, −30 은 16.87% 를 모든 crop 에 똑같이 가린다 (T9 [ran]). mask 는 SfM 에만 쓰이고 trainer 는 무시한다 (A6) | crop 은 Phase 3 기본값 그대로다 (yaw 8, FOV 90°, pitch 0, size 1200). `--nadir-el-deg` 의 기본값은 없다. 런처는 360 에서만 선택 입력으로 보이고 값별 비율을 옆에 적는다. "−60 기본 적용" 은 이 crop 에서 아무것도 가리지 않는다. 촬영자 방향 mask 는 새 기능이라 non-goal 이다 | **추천대로**: crop 은 Phase 3 기본값, `--nadir-el-deg` 기본값 없음, 런처는 360 에서만 선택 입력으로 보이고 값별 비율을 옆에 적는다 (§5.8) |

### 13.2 감사와 리뷰에서 나온 추가 결정 (#9–#31)

| # | 항목 | 근거 | 추천 | 결정 (2026-12-16) |
|---|---|---|---|---|
| 9 | 시각용 SfM 설정 (§5.4) | A13 (PINHOLE 기본 → 0 점·fy 233 002, SIMPLE_PINHOLE → f 699.6), A5·§2.1.1 (360 K 드리프트, skip_retriangulation 만 고정). 모두 `SfMOptions` 인자라 Phase 3 코드는 불변이다 | video·image_set 은 `SIMPLE_PINHOLE`, 360 은 `fix_intrinsics` + `GlobalMapper.skip_retriangulation 1` | **추천대로**: video·image_set `SIMPLE_PINHOLE`, video360 `fix_intrinsics` + `GlobalMapper.skip_retriangulation 1` (§5.4). 둘 다 점 0 개 거부. 초안 기본값 (Phase 3 기본, 360 만 `fix_intrinsics`) 과 다르다 |
| 10 | COLMAP 고정 버전 | 4.0.0 global mapper 는 재삼각화에서 BA 옵션을 무시하고 4.0.3 에서 고쳤다 (C5). 4.0.0 Windows 바이너리는 없고 4.0.1+ 는 있다 (W8). conda-forge 에는 4.0.4 가 있고 4.0.0 은 없다 (W16). 지금 고정은 4.0.0 이다 (`docker/Dockerfile.gpu:17`). `MIN_COLMAP=(4,0)` 은 하한일 뿐이다 | 4.0.4. CI·Windows·Docker 를 같은 버전으로 맞출 수 있다. `Dockerfile.gpu` 의 고정은 #2 가 Docker 경로 (c) 를 고를 때만 같이 바꾼다 (§1 non-goal: 이미지 수정은 그때만 범위다. 이미지는 빌드된 적이 없다). 그 밖에는 범위 밖 후속으로 기록한다 | **4.0.4 고정** (PO). visual-real CI 와 WSL2 runbook 의 고정이다 (§5.10, §9 (b), §10 V4). #2 가 (d) 이므로 `docker/Dockerfile.gpu` 의 `COLMAP_REF=4.0.0` 은 Phase 9 에서 바꾸지 않고 이미지 문제는 GitHub issue #32 로 남겼다. 시각용 문·gate 9 는 4.0.4 미만을 새로 거부하지 않는다 (기존 하한 4.0, `ingest/video/sfm/base.py:29`). 버전은 record 와 화면에 남는다 (**PO 확인**, §5.8, §13.4 F2). 초안 기본값 (4.0.0) 과 다르다 |
| 11 | `visual-real` 의 COLMAP 설치 (S5) | runner apt 는 3.9.1·3.12.x 라서 `global_mapper` 가 없다 (C1·C2). CPU 소스 빌드는 측정됐다 (C3, 약 17 분, 캐시 가능). conda-forge cpu build 는 시험하지 않았다. pycolmap 은 CLI 가 없다 (C6) | 고정 버전의 CPU 소스 빌드 + install prefix 캐시 (§5.10). CLI argv 를 실제로 시험하는 유일한 검증된 길이다. pycolmap API backend 는 기각한다 (Phase 3 §16 #5 를 닫지 못한다) | **4.0.4 의 CPU 소스 빌드 + install prefix 캐시** (PO, §5.10). pycolmap API backend 기각은 추천대로. 초안 기본값 (4.0.0 소스 빌드) 과 버전만 다르다 |
| 12 | §5.1 의 기대 문구 | HEAD 에서 rmf 문구는 E9b 에서만 나온다 (§2.3 1) | (a) 입구별 기존 문구 조각을 기대값으로 쓴다. 측정 경로 코드는 불변이다. (b) `eval/geometry/evaluate.py` 의 `to_tls` 가 `SFM_INTERNAL` 에 `require_metric_frame` 을 먼저 부르게 한다. exit 는 2 그대로이고 문구만 바뀐다. 기존 측정용 테스트의 문구 단언을 확인해야 한다 | **(a)** (추천대로, 초안 기본값과 같다). 입구별 기존 문구, R11 은 개정 없음 |
| 13 | 360 rig 묶음 (crop 이름) | A4. crop 이름에 view 를 넣은 것은 기록된 결정이다 (`docs/ARCHITECTURE.md:459`) | Phase 9 에서는 바꾸지 않는다. rig 제약이 걸리지 않는다는 사실을 `VisualRunRecord.sfm.rig_frames` (frame 수, 가장 큰 frame 의 이미지 수) 로 기록한다 (§4.2). crop 이름 변경은 Phase 3 계약 개정으로 따로 다룬다 | **추천대로** (초안 기본값과 같다): 바꾸지 않고 `rig_frames` 로 기록한다 (§4.2) |
| 14 | comment 없는 PLY 누수와 시각용 `.ply` header | §2.3 2 (E2b·E3b·E4a·E5a). 외부 도구가 PLY comment 를 받는지는 NOT VERIFIED 다 (Phase 8 §2 Q15). (i) 만으로는 minegs 밖에서 comment 를 잃은 시각용 PLY 를 막지 못한다 (§11). 기존 테스트 영향: `tests/test_phase4_depth.py:417` 과 `tests/test_phase8_viewer.py:943` 은 `to_tls` 를 부르지 않는다 (각각 `build_tls_projection` 과 viewer `--tls` 의 거부를 이미 단언한다) [read]. `to_tls` 가 `UNKNOWN` 을 거부하게 바꾼 scratch 변종으로 `pytest -m "not viz"` 전체 (1836 passed, 1 skipped, base 와 같음) 를 돌렸고, `UNKNOWN` 분기에 닿은 in-process 호출은 0 번이었다 [ran]. subprocess 로 CLI 를 부르는 테스트는 이 변종을 거치지 않았다. "assuming LOCAL_METRIC" 문구를 단언하는 테스트도 없다 (grep) [read]. 그래서 S9 위험은 기존 테스트가 아니라 사용자 동작 쪽이다: 오늘 comment 없는 PLY (Phase 8 `.ply` export, upstream raw PLY) 를 diagnostic 으로 넣는 사용자는 거부를 받게 된다 | (i) 시각용 모델·시각용 `.ply` export 에 `comment minegs frame=SFM_INTERNAL` 을 넣고 (Phase 8 §5.4.2 와 다른 header, §14 R4), 시각용 트리에 comment 없는 PLY 를 남기지 않는다 (§4.2). (ii) `to_tls` 가 `UNKNOWN` 을 모두 거부한다: diagnostic 경로의 판정 변경이고 위 사용자 동작이 바뀐다. (ii') 더 좁게: raw PLY diagnostic 경로 (`eval geometry --diagnostic`·`eval sections`·`dataset centerline-extract`) 가 frame 이 `UNKNOWN` 이면서 3DGS property (`f_dc_0`·`opacity`·`scale_0`·`rot_0`) 를 가진 PLY 를 거부한다. 그런 파일은 스캐너 점군이 아니라 학습된 Gaussian 이다 [inferred]. 측정용 Phase 8 export 의 diagnostic 입력도 여기 걸린다. 추천은 (i) + (ii') 다. §11 의 "refused by every metric consumer" 를 잔여 문장 없이 쓸 수 있는 가장 좁은 변경이다. (ii)·(ii') 를 고르면 §14 에 그 코드 행 (`eval/geometry/evaluate.py:73-82`, `cli/dataset.py:228-231`) 을 개정으로 더한다. 결정은 PO 다 | **(i)+(ii')** (PO). (i) 은 §4.2·§4.3·§5.1 2 와 §14 R4, (ii') 는 §5.1 2a 와 §14 R15·R16 (`eval/geometry/evaluate.py:73-82`, `cli/dataset.py:228-231`) 이고, 그것이 좁히는 ROADMAP·README 문장은 R17·R18·R19 다. 초안이 "(i) 만" 일 때 붙이려던 §11 의 잔여 문장은 쓰지 않는다. 구현은 V1 (V-T59·V-T60). "3DGS property 를 가진" 을 "네 이름 중 하나라도" 로 읽은 해석은 **PO 확인** (§13.4 F3). 초안 기본값 ((i) + 잔여 문장) 과 다르다. freeze 리뷰에서 (i)+(ii') 가 덮지 않는 reference 자리 (§2.3 E2d·E14a) 를 찾았다. 그것은 O-18 이고 merge 전에 PO 가 추천대로 정했다 (§5.1 2b, §14 R20, V1). 그래서 추천의 "잔여 문장 없이" 는 V1 의 V-T62·V-T63 까지 있을 때 그 자리에서도 참이다 (§11) |
| 15 | `dataset centerline-extract` | E11: `SFM_INTERNAL` 을 받아 "length=… m" 을 출력한다 | `SFM_INTERNAL` 이면 `require_metric_frame` 으로 거부한다. 거부를 더할 뿐이므로 측정용 입력의 바이트·판정은 불변이다. `UNKNOWN` → `TLS_GLOBAL` 동작은 그대로다 (§14 R9) | **추천대로** (초안 기본값과 같다): `SFM_INTERNAL` 은 rmf 문구로 거부한다 (§14 R9). 추천의 "`UNKNOWN` → `TLS_GLOBAL` 동작은 그대로" 는 #14 (ii') 뒤에는 3DGS property 가 없는 PLY 에만 남는다 (R16) |
| 16 | 시각용 export 명령 모양 | 지시서의 `viz export --visual` 은 frozen Phase 8 §6 의 필수 인자 (`cli/viz.py:121-124`) 와 충돌한다 | `viz export-visual VISUAL_DIR`. Phase 8 §6 은 불변이다 | **추천대로** (초안 기본값과 같다): `viz export-visual`. R6 은 개정 없음 |
| 17 | 시각용 export record | `ExportRecord` 1.0 은 `run`·`dataset` 이 필수다 (`viz/export.py:96-97`). `frame`·`unit` 은 Literal 이 아니라 기본값 있는 `str` 이다 (`:99-100`) [read] | 별도 `VisualExportRecord` (§4.3). 이유: `ExportRecord` 를 쓰려면 `run` 을 선택 필드로 풀어야 하고, 시각용 export 가 모든 `export.json` 경로 (`verify_export` 등 Phase 8 소비자) 에 들어간다. 별도 record 면 둘 다 필요 없다. `ExportRecord` 1.1 은 기각한다 | **추천대로** (초안 기본값과 같다): `VisualExportRecord`. R7 은 개정 없음 |
| 18 | Phase 3 단계의 반쯤 쓴 출력 | 지시서 V3 의 "기존 규칙 (.partial, write-once)" 은 Phase 3 frameset·sfm 에 없다 (P4, S1 O-12) | `visual run` 이 frameset·SfM 단계를 `<stage>.partial/` → rename 으로 감싼다. 런처는 단계마다 `visual run … --stop-after <단계>` 를 부른다 (§15.1). Phase 3 코드는 불변이다. **PO 확인됨 (2026-12-16)**: 지시서 V1 의 "기존 ingest video frameset·ingest video sfm 을 그대로 쓰고" 를 "같은 library 함수를 바꾸지 않고 부른다" 로 해석했다. 대안: 런처가 `ingest video frameset`·`sfm` 을 직접 부르고, 잔여물은 "미완료" 로 보이며, 유효 record 가 없을 때만 `--overwrite` 로 다시 돌린다 | **추천대로** (초안 기본값과 같다). 해석은 **PO 확인됨 (2026-12-16)** |
| 19 | `visual train` 서명 | `SfmRecord` 에 frame set 경로가 없다 (A1) | `visual train FRAMESET_DIR SFM_DIR OUT_ROOT` (`dataset from-sfm` 과 같은 순서). 관례로 형제 디렉터리를 찾는 방식은 기각한다 | **추천대로** (초안 기본값과 같다). §6 의 해석은 **PO 확인됨 (2026-12-16)** |
| 20 | ffmpeg 버전 기록 | `_cli_version` 은 ffmpeg 에서 버전이 아닌 문장을 기록한다 (§2.9; 이 세션에서 실행 [ran]). 그 함수는 모든 record 의 `tool_versions` 가 쓰고, `stamp()` 가 부를 때마다 probe 한다 (`core/provenance.py:182-187`) | 시각용 문이 `ffmpeg -version` 첫 줄을 `VisualRunRecord.source.ffmpeg_version_probe` 에 적고, 같은 값을 `stamp(…, tools={"ffmpeg": …})` 로 넘겨 `provenance.tool_versions.ffmpeg` 도 덮는다 (§5.9, V-T28). `_cli_version` 수정은 Phase 9 밖의 작은 PR 로 한다 | **추천대로** (초안 기본값과 같다). `_cli_version` 수정은 Phase 9 밖의 작은 PR 이고 freeze 시점에는 없다 |
| 21 | 개정 표시 위치 | 지시서 §1 은 "§0–§11·§13 을 고치지 않는다" 와 "그 계약 문서에도 한 줄 개정 표시" 를 함께 요구한다. 선례는 본문 안 한 줄이다 (`docs/PHASE8_CONTRACT.md:424-425`). Phase 3 은 스스로 §1–§16 을 freeze 한다 (`docs/PHASE3_CONTRACT.md:760`) | Phase 8 은 §12 에 새 소절 §12.8, Phase 3 은 §17 에 새 소절 §17.7 을 둔다. 각 소절은 §14 의 해당 행을 한 줄씩 인용한다. 별도 PR 이 아니라 freeze 직전의 같은 `claude/phase9-v0` PR 에 넣는다 (§10). 본문 줄은 건드리지 않는다 | **추천대로** (초안 기본값과 같다): Phase 8 §12.8 과 Phase 3 §17.7 을 이 PR 에 넣었다 |
| 22 | 환경 점검 명령 | 점검 함수가 이미 있다 (`gates/preflight.py:228-372`; `minegs gate preflight --out`). 하나라도 ready 가 아니면 JSON 을 쓴 뒤 exit 2 다 (`cli/gate.py:63-67`) | `gate preflight --gate 9` 를 subprocess 로 부르고 `--out` 은 OS 임시 파일로 한다 (읽고 지운다). gate 9 에서 CUDA 없음은 `info` 라서 CUDA 만 없는 기계의 보고는 ready 다. 런처는 exit 2 + 유효 JSON 을 "빨간 항목" 으로 읽고, 버튼은 항목별로 정한다 (§5.8). "런처만의 처리 없음" 을 글자 그대로 지킨다. key 9 는 기존 `GATES` 밖의 registry 에 둔다. 그래서 `GATES`, 인자 없는 `gate preflight`, 기존 테스트 (`tests/test_gate_prep.py:246,545`) 는 그대로다 (§6, **PO 확인됨 (2026-12-16)**). 대안: 같은 함수를 in-process 로 부르고 재현 명령을 보인다. 또는 9 를 `GATES` 에 넣고 그 두 테스트 줄을 계약이 정한 변경으로 고친다 (인자 없는 실행이 바뀐다) | **추천대로** (초안 기본값과 같다). 해석은 **PO 확인됨 (2026-12-16)**. #2 (d) 이므로 런처는 `--native` 를 언제나 붙인다 (§15.1 L1) |
| 23 | Theta 입력의 투영 증거 | 2:1 로는 dual fisheye 를 못 거른다. 스티칭된 MP4 에만 spherical v1 uuid 가 있다 (T4). ffprobe 는 긍정 증거만 준다 (`ffmpeg:libavformat/mov.c:6233-6258`). 반대 증거는 `udta/RMKN` Image Type 뿐이다. 앱으로 내보낸 파일이 uuid·RMKN 을 지키는지는 확인하지 않았다 | 시각용 문이 MP4 box 를 직접 읽는다 (ffprobe 를 쓰지 않는다, 새 의존성 없음). RMKN Image Type 이 1 이 아니거나 spherical v1 XML 이 stitched·equirectangular 가 아니면 거부한다. 증거가 없으면 `projection_evidence: "absent"` 로 기록하고 진행한다 (이때 dual fisheye 를 못 거른다는 사실을 화면과 record 에 남긴다). 2:1 이 아니면 거부한다 (§5.5) | **추천대로** (초안 기본값과 같다). §5.5 |
| 24 | sequential + vocab tree 옵션 이름 | C4: `ingest/video/sfm/colmap_incremental.py:42-48` 은 실제 4.0.0 이 거부한다. Phase 3 §16 #5 는 "계약이 아니라 명령을 고친다" (`docs/PHASE3_CONTRACT.md:754`) 이고, 지시서 §1 은 Phase 3 동작을 바꾸지 않는다고 한다. 시각용 경로는 vocab tree 를 쓰지 않는다 | Phase 9 밖의 작은 PR 로 고친다 (Phase 3 §16 #5 근거) | **추천대로**: Phase 9 밖의 작은 PR 로 고친다 (Phase 3 §16 #5 근거). freeze 시점에는 그 PR 이 없다 (§13.3 O-13). 초안 기본값 (고치지 않음) 과 다르다 |
| 25 | 기존 Phase 8 viewer 의 share 버튼·Origin (S8) | D2·D3 [ran]. Phase 8 non-goal "share URL" (`docs/PHASE8_CONTRACT.md:59`) 과 Phase 8 AD-9 "loopback 만" (`docs/PHASE8_CONTRACT.md:138`) 에 어긋난다. V2 가 같은 파일을 고친다 | V2 에서 측정용 viewer 도 AD-12 의 같은 server 생성 함수를 쓴다. 측정용 장면의 내용·판정은 불변이다. Phase 8 계약을 지키기 위한 수정이다 | **측정용 viewer 도 AD-12 guard 를 쓴다** (PO). V2 를 기다리지 않고 Phase 9 와 별개의 작은 PR (`claude/viewer-guard`) 이 먼저 한다: Phase 8 AD-9·non-goal 을 지키는 수정이고, 측정용 장면의 내용·판정은 그대로이며, guard 테스트를 담는다. 그 PR 의 `minegs/viz/viser_guard.py` 를 Phase 9 의 런처·시각용 viewer 가 재사용한다 (AD-12, AD-17, §14 R10). 초안의 추천 (V2 에서) 과 기본값 (범위 밖 발견) 둘 다와 다르다 |
| 26 | GPU 없음의 exit | 코드는 `NoGpuError` → 2 다 (`core/errors.py:41`; `train/runner/local.py:173-178`). ROADMAP 은 4 라고 적는다 (`docs/PHASE7_CONTRACT.md:65-66` 이 기록한 불일치) | `NoGpuError` (2). 기존 LocalRunner 와 같다 | **추천대로** (초안 기본값과 같다): `NoGpuError` (2) |
| 27 | 경로 입력의 따옴표·UNC | Windows 탐색기 "경로로 복사" 는 큰따옴표를 붙인다. UNC (`\\nas\share\a.mp4`) 는 absolute 로 판정된다 [ran]. Windows 의 `Path.resolve()` 는 연결된 네트워크 드라이브 (`Z:\…`) 를 UNC 로 바꿀 것이다 [inferred, Windows 에서 실행하지 않음] | 바깥 큰따옴표 한 쌍만 벗기고 벗긴 값을 화면에 보인다. UNC 는 기록된 필요가 생길 때까지 거부한다. UNC 판정은 `resolve()` **뒤의** 값에 한다. 그래서 연결된 네트워크 드라이브도 UNC 로 거부되고, 화면은 resolve 한 값과 그 이유를 보인다 (§15.2) | **추천대로**: 바깥 큰따옴표 한 쌍만 벗기고 벗긴 값을 보인다. UNC 는 `resolve()` 뒤의 값으로 판정해 거부한다 (연결된 네트워크 드라이브 포함, §15.2). 초안 기본값 (큰따옴표도 거부) 과 다르다 |
| 28 | Windows 취소의 cleanup | CTRL_BREAK 를 받은 Python 자식은 cleanup 없이 끝난다 (P6). 처리된 거부·실패의 `.partial` 은 지운다 (AD-10, Phase 8 규칙) | CLI 에 SIGBREAK 처리를 더하지 않는다. Windows 취소로 남은 `.partial` 은 결과가 아니고, 다음 `visual run` 이 잠금을 잡은 뒤 지운다 (§4.1). 지시서 §4 V3 "반쯤 쓴 출력은 … 남지 않는다" 를 "결과로 남지 않고 다음 실행이 지운다" 로 읽은 것이다 (**PO 확인됨 (2026-12-16)**). 대안: CLI 에 SIGBREAK handler 를 더해 POSIX 와 같이 지운다 | **추천대로** (초안 기본값과 같다). 해석은 **PO 확인됨 (2026-12-16)**. #2 (d) 에서 PO 의 실행은 POSIX 취소 (SIGINT, cleanup 이 돈다) 를 탄다 |
| 29 | `--apply-up-axis` 와 SH | 축 회전에는 SH band 회전이 따른다. Phase 8 §13 #1 은 그것을 미뤘다 | V2 는 SH degree 0 이 아닌 모델에서 `--apply-up-axis` 를 거부한다. SH 회전 구현은 따로 결정한다 | **추천대로** (초안 기본값과 같다): V2 는 SH degree 0 이 아닌 모델의 `--apply-up-axis` 를 거부한다 (§4.3) |
| 30 | Windows 취소의 job 할당 경쟁 | `.venv` 의 `python.exe` 는 redirector 라서 진짜 minegs 는 런처의 손자다. 런처의 Popen 뒤 할당으로는 경쟁이 닫히지 않는다 (§2.8 P8 [read]+[web]; 결과 [inferred]) | 자식 CLI 가 시작하자마자 env `MINEGS_LAUNCHER_JOB` 의 job 에 스스로 들어간다 (`cli/main.py` 의 Windows 전용 hook, 제품 코드 변경). 취소 뒤 job 의 active process 0 을 확인한다 (AD-16). 대안: Popen 뒤 Toolhelp32 로 자손을 열거해 할당 (경쟁이 남는다), 또는 `sys._base_executable` 과 `__PYVENV_LAUNCHER__` 로 redirector 를 건너뜀 (private 동작에 기댄다) | **추천대로** (V3 에서 구현). #2 가 (d) 이므로 PO 의 실행은 POSIX 경로이고, 이 Windows 분기는 native Windows 에서 돌 때에만 쓰인다. 지우지 않는다 (AD-16). 확인은 native Windows 실행 기록이 생길 때까지 열려 있다 (§4.5) |
| 31 | CLI 의 잠금 파일과 실패 log 파일 | 지시서 §4 V3 은 "런처는 따로 상태 파일을 만들지 않는다" 와 "반쯤 쓴 출력은 기존 규칙대로 남지 않는다" 를 요구한다. 두 writer 를 막을 장치가 없었다 (리뷰). 학습 실패의 log 는 디버깅에 필요하다 | (i) `.partial` 을 만드는 디렉터리마다 내용 없는 `.minegs-write.lock` 에 OS 잠금 (§4.1). 상태가 아니라 배타 장치이고 CLI 의 것이다. (ii) 처리된 학습 실패는 `.partial` 을 지우고 `visual/<id>.failed.log` 만 남긴다 (§4.2). 둘 다 지시서 문장의 해석이다 (**PO 확인됨 (2026-12-16)**) | **추천대로** (초안 기본값과 같다). 해석은 **PO 확인됨 (2026-12-16)** |

### 13.3 지시서 §6 STOP 조건에 닿은 사실 (open items)

V0 은 문서 단계이므로 STOP 의 처리는 "근거와 제안을 적고 PO 에게 보고" 다. 어느 것도 우회 구현이나 TODO 로 넘기지 않는다.
오른쪽 열은 PO 결정 (2026-12-16) 뒤의 처리다. "닫힘" 은 처리 방법이 결정으로 정해졌다는 뜻이고, 그 구현과 실제 확인은
적은 단계 (V1 등) 가 한다. "열려 있다" 는 처리할 PR·증거가 아직 없다는 뜻이고, 그것을 닫는 단계를 함께 적었다.

| # | 조건 | 증거 | 제안 | 결정 (2026-12-16) |
|---|---|---|---|---|
| O-1 | **S4** Windows 실행 경로를 감사로 정할 수 없다 | §2.4 (W1–W18, A10). Windows·GPU 가 없어 네 경로 모두 실행하지 못했다. native Windows ((a)·(b)) 는 A10 에서 반드시 멈추고, (c) 는 이미지 수정이, (d) 는 loopback 확인이 남는다 | 네 경로를 나란히 두고 PO 가 고른다 (#2). 추측으로 정하지 않는다 | **닫힘: #2 (d)**. 남은 확인 (Windows 브라우저 접속, WSL 네트워크 방식, `/mnt` 속도, 설치 버전) 은 PO 첫 실행이 기록한다 (§4.5) |
| O-2 | **S5** CI runner 의 apt COLMAP 에 `global_mapper` 가 없다 | C1·C2 [ran] | 고정 버전의 CPU 소스 빌드 (C3, 측정됨) (#11). job 은 skip 하지 않는다 | **닫힘: #10·#11** (4.0.4 CPU 소스 빌드 + prefix 캐시). 실제 실행은 V1 의 visual-real job 이다 |
| O-3 | **S1** "require_metric_frame 문구로 거부" 가 HEAD 와 다르다 | §2.3 1; `require_metric_frame` 호출자는 `viz/scene.py:270` 하나다 | #12 (기본: 입구별 기존 문구) | **닫힘: #12 (a)**. 입구별 기존 문구 조각을 기대값으로 쓴다 (§5.1 4) |
| O-4 | **S1** comment 없는 PLY 가 eval 에 들어가 m²·m³ 를 낸다. `viz/formats/ply3dgs.py:7-8` 의 문장은 사실이 아니다 | E2b·E3b·E4a·E5a [ran] | 시각용 PLY 라벨 (AD-2) + #14 (i). 측정 경로는 불변 | **닫힘: #14 (i)+(ii')** (§5.1 2·2a, §14 R4·R15·R16). PRED 쪽이다. reference 자리는 O-18 (§5.1 2b, §14 R20) 이다. (ii') 뒤에는 `viz/formats/ply3dgs.py:7-8` 의 문장이 raw PLY diagnostic 경로에서 참이 될 것이다 [inferred, V-T59 가 확인]. 그 docstring 은 고치지 않는다 (§14 끝) |
| O-5 | **S1** Phase 3 §4.2 의 360 `fix_intrinsics: true` 가 강제되지 않는다 (`cli/ingest.py:606` 기본 false; `docs/ARCHITECTURE.md:261`). 4.0.0 global mapper 는 재삼각화에서 `ba_refine_*` 를 무시한다 | A5, C5 [ran]+[read] | #9 (시각용 SfM 설정), #10 (4.0.4). Phase 3 CLI 는 불변 | **시각용 경로에서 닫힘: #9·#10** (§5.4). Phase 3 CLI 기본값과 `docs/ARCHITECTURE.md:261` 은 그대로다 (범위 밖 발견, §14 끝) |
| O-6 | **S1** Phase 3 §4.2 "같은 parent frame 의 crop 들이 한 rig" 가 실제 COLMAP 4.0 에서 성립하지 않는다 | A4 [ran] | #13 (Phase 9 에서는 기록만) | **Phase 9 에서는 기록만: #13** (`rig_frames`, §4.2). crop 이름 변경은 Phase 3 계약 개정으로 따로 다룬다. 그때까지 열려 있다 |
| O-7 | **S1** `dataset centerline-extract` 가 `SFM_INTERNAL`·`UNKNOWN` 을 받아 미터 길이를 출력한다 (지시서 §5.1 목록 밖) | E11 [ran] | #15 (`SFM_INTERNAL` 거부 추가) | **닫힘: #15·#14 (ii')** (§14 R9·R16) |
| O-8 | **S1** `--fps` 를 안 주면 `ExtractionRecord.fps` 가 null 이다. ffmpeg 버전이 버전이 아닌 문장으로 기록된다 | §2.9 [ran] | `visual run` 이 fps 를 명시한다 (§5.9). #20 | **닫힘: §5.9 (fps 명시)·#20**. `FrameSetRecord` 의 ffmpeg 값과 `_cli_version` 은 그대로이고, 그 수정은 Phase 9 밖의 작은 PR 이다 (freeze 시점에는 없다) |
| O-9 | **S1** `--nadir-el-deg` 는 video·image_set 에서 조용히 무시된다 | §2.9 [ran] | `visual run` 이 거부한다. Phase 3 CLI 는 불변 | **닫힘**: `visual run` 이 거부한다 (§6, §7). Phase 3 CLI 는 그대로다 |
| O-10 | **S1** Docker 이미지가 지시서 §2 의 기대와 다르다 (GPU 이미지: OpenImageIO 없음·미빌드·ffmpeg·viser 없음; CPU 이미지: colmap 버전 미고정) | W13–W16 | #2 가 Docker 를 고를 때만 이미지 수정을 범위에 넣는다 | **Phase 9 범위 밖: #2 (d)**. W14 (OpenImageIO) 는 GitHub issue #32 로 남겼다. 그 밖의 이미지 문제 (W13·W15·W16) 는 Phase 9 밖에서 열려 있다 |
| O-11 | **S1** (추론) 실제 COLMAP 이 component 를 여럿 만들면 `sparse/0` 만 TXT 로 바뀌고 `enumerate_components` 는 TXT 만 세므로 0 번이 조용히 선택된다. `docs/PHASE3_CONTRACT.md:425-426` 과 다르다 | `ingest/video/sfm/colmap_global.py:40-51`; `ingest/video/sfm/run.py:45-54`; `colmap:src/colmap/scene/reconstruction_manager.cc:66-81` [read] | 시각용 문이 binary 모델 디렉터리를 직접 센다 (§5.3 2). Phase 3 수정은 범위 밖이다. V1 의 실제 COLMAP smoke 에서 확인한다 | **처리: §5.3 2** (시각용 문이 binary 모델 디렉터리를 직접 센다). 실제 COLMAP 에서의 확인은 V1 의 visual-real 이 할 때까지 열려 있다 |
| O-12 | **S1** Phase 3 frameset·sfm 에는 `.partial` 규칙이 없다. 정리는 Python 예외에서만 한다 | P4 [read]+[ran] | #18 | **닫힘: #18** |
| O-13 | **S1** sequential matcher 의 vocab tree 옵션 이름이 실제 4.0.0 과 다르다 (Phase 3 §16 #5 의 COLMAP ≥ 4.0 바이너리와의 첫 불일치. 3.9.1 과의 접촉은 Phase 3 §17.5d, `docs/PHASE3_CONTRACT.md:911-932`) | C4 [ran] | #24 | **#24: Phase 9 밖의 작은 PR 로 고친다**. freeze 시점에는 그 PR 이 없어 열려 있다. 시각용 경로는 vocab tree 를 쓰지 않는다 |
| O-14 | **S1** 지시서의 `viz export --visual` 이 frozen Phase 8 §6 과 충돌한다 | `cli/viz.py:121-124` [read] | #16 (`viz export-visual`) | **닫힘: #16** (`viz export-visual`) |
| O-15 | **S8** viser 1.1.1 의 기본 UI 가 공개 share tunnel 을 열 수 있고, 다른 origin 의 페이지가 loopback websocket 에 붙을 수 있다. Docker 경로에서 런처를 container 안에 두면 loopback 을 host 가 볼 수 없다 | D2·D3 [ran]; W17 [inferred] | 런처·시각용 viewer 는 AD-12 로 막는다 (private API, guard 테스트). 기존 viewer 는 #25. Docker 는 #2 | **닫힘**: 런처·시각용 viewer 는 AD-12, 측정용 viewer 는 #25 (`claude/viewer-guard`, §14 R10), Docker 의 loopback 충돌은 #2 (d) 로 해당 없음 |
| O-16 | **S6 위험** (V1 에서 판정) 저장소 기본 SfM 설정이 합성 일반 영상에서 0 점 재구성을 exit 0 으로 냈다 | A13 [ran, pycolmap] | #9. G1 은 점 수와 Sim(3) 잔차를 단언한다 (§9). 하한 L 을 낮추지 않는다 | **#9 로 위험을 줄였다** (`SIMPLE_PINHOLE`). 판정은 V1 의 visual-real 이 한다 (S6). 그때까지 열려 있다 |
| O-17 | 확인 필요: [web] 표시 사실 (아래는 이 문서의 [web] 표시 전부다) | §2.4 W7·W10–W12·W16 (conda-forge colmap 버전)·W18 (CUDA 12.4 의 MSVC 범위)·(d) 의 WSL 네트워크, §2.5 C2 (ubuntu-26.04 의 colmap)·C6 (conda-forge 4.0.4 cpu build)·C7 (runner 사양), §2.6 T1 (SC2·A1)·T3·T5, §2.8 P5–P9, §5.3 6 (https://bugs.python.org/issue42041). #10 의 "conda-forge 에 4.0.4 가 있고 4.0.0 은 없다" (W16) 와 #11 의 근거 (C2·C6) 도 여기 든다 | freeze 전에 PO 가 각 링크를 한 번 열어 확인한다. 정확한 설치 버전은 PO 첫 실행이 기록한다 (§4.5) | **PO 결정**: freeze 전 링크 확인은 하지 않는다. [web] 표시는 그대로 남고, 실제 설치 버전은 PO 첫 실행 기록 (§4.5) 이 확인한다. 그 기록 전까지 [web] 사실은 확인되지 않은 채다 |
| O-18 | **S1** (freeze 리뷰에서 찾음) metric 소비자의 **reference 자리**가 시각용 PLY 를 받는다. `eval geometry --diagnostic --tls-ply` 는 `TLS_GLOBAL` 이 아닌 reference (`SFM_INTERNAL`·`UNKNOWN`) 에 note 만 남기고 mm·`_m` 숫자를 쓰고, `eval register --reference-ply` 는 frame 을 보지 않고 잔차를 재어 manifest 로 넘긴다. #14 (ii') 는 PRED 쪽만 바꾸므로 이것을 막지 않고, §11 의 "refused by every metric consumer" 는 이 자리에서 참이 아니다 | §2.3 E2d [ran]·E14a [read]; `eval/geometry/evaluate.py:197-213`; `eval/register/run.py:166-170`; `dataset/from_sfm.py:431-437`; 기존 테스트 `tests/test_depth_render.py:576-583` 은 `--diagnostic` 에서 `LOCAL_METRIC` reference 를 받는 것을 단언한다 | `--diagnostic` 에서도 reference 가 `SFM_INTERNAL` 이거나, `UNKNOWN` 이면서 3DGS property 를 가지면 (#14 (ii') 와 같은 판정) 거부한다: `eval/geometry/evaluate.py:197-213` 과 `eval/register/run.py:166-170` 의 코드 행 개정 (§14 에 R 행 추가), 기존 테스트의 `LOCAL_METRIC` reference 는 그대로 받는다. 거부를 더할 뿐이고 측정용 입력의 판정은 불변이다. 구현 단계는 V1 이 알맞다 | **닫힘: O-18 결정 (PO, 2026-12-16, merge 전, 추천대로)**. 첫 freeze 편집 (PO 결정 2026-12-16) 뒤에 따로 정했다. reference 가 `SFM_INTERNAL` 이거나, `UNKNOWN` 이면서 3DGS property (#14 (ii') 와 같은 판정, §13.4 F3) 를 가지면 `eval geometry --tls-ply` 는 `--diagnostic` 에서도, `eval register --reference-ply` (`--diagnostic` option 없음) 는 언제나 거부한다 (§5.1 2b·표, §7). `--diagnostic` 없는 `eval geometry` 의 기존 거부 문구는 그대로다 (#12 (a), §5.1 4). 코드 행은 §14 R20 이고 구현은 V1 (V-T62·V-T63) 이다. 그 밖의 reference 의 판정은 그대로다. `--diagnostic` 에서 `LOCAL_METRIC` reference 를 받는 기존 테스트 (`tests/test_depth_render.py:556-583`) 는 고치지 않는다. reference 를 넘기는 다른 기존 테스트는 모두 `TLS_GLOBAL` reference 를 쓴다 (§14 R20 [read]·[ran]). 문구의 바탕·판정의 자리 (`eval geometry` 의 `--diagnostic` 갈래)·ICP target·그 밖의 frame 의 읽기는 **PO 확인** (§13.4 F15). §11 의 "refused by every metric consumer" 는 V-T62·V-T63 이 있을 때 이 자리도 덮는다 (§11 의 3). 첫 freeze 편집이 적었던 §11 잔여 문장은 쓰지 않는다 |

**해당하지 않는 STOP.**
* **S2** 측정 경로의 거부를 약하게 할 필요가 없다. 시각용 문은 manifest 와 무관한 부품만 쓴다 (§2.2 A11).
* **S3** trainer 가 Phase 3 SfM 디렉터리를 그대로 읽지는 못한다. 그러나 시각용 문 안의 `trainer_input/` 으로 충분하고
  Phase 3 출력 형식을 바꿀 필요가 없다. 이것은 바이트 동일 v1.5.3 Parser 와 고정 fork 로 실제 COLMAP 4.0.0 모델을
  읽어 확인했다 (§2.1 A1·A2).
* **S7** 필요한 GUI 기능은 모두 viser 1.1.1 에 있다 (§2.7).
* **S12** G1 에는 실제 GPU·RunPod·실데이터가 필요 없다. CPU COLMAP 은 빌드·실행이 확인됐다 (C3).

### 13.4 PO 확인이 남은 해석

F1–F8 은 PO 결정 (2026-12-16) 을 본문 규칙으로 옮기며 이 문서가 읽은 곳이다. F9–F12 는 초안의 해석 가운데 번호 결정에
딸리지 않아 PO 의 "("PO 확인" 해석 포함)" 승인이 덮는지 이 문서가 정할 수 없는 것이다. F13–F14 는 PO 결정 뒤 merge 전의
보정 (§10 freeze) 에서 생긴 해석이다. F15 는 merge 전의 O-18 결정 (§13.3) 을 본문 규칙으로 옮기며 이 문서가 읽은
곳이다. F13 의 test-support 변경은 PO 가 #33 을 merge 해 확인했다 (2026-12-16, `80c8013`). F13 에 남은 읽기는
"Phase 9 V1–V4 는 guard 때문에 기존 테스트·test-support 파일을 더 고치지 않는다" 하나다. PO 가 이 PR 을 merge 하면 아래
읽기대로 freeze 된다. 바꾸려면 merge 전에는 PO 의 지시, merge 뒤에는 계약 개정이 필요하다.

| # | 곳 | PO 결정 | 이 문서의 읽기 | 근거 |
|---|---|---|---|---|
| F1 | §5.7, §6, §15.1 L4, §15.2 | #4 "video360 1, video·image_set 2 또는 4. 런처 기본값으로 표시" | video360 은 허용 {1}. video·image_set 은 허용 {4, 2} 이고 CLI `--data-factor` 와 런처는 4 를 미리 고르고 2 를 함께 보인다. 런처는 값을 언제나 명시해서 넘긴다. 재개 비교에 `data_factor` 를 넣는다 | 4 는 upstream 기본 (`gsplat:examples/simple_trainer.py:57`) 이자 초안의 결정 전 기본값이다. 새 숫자는 없다 |
| F2 | §5.8, §5.10, §9 (b) | #10 "COLMAP 4.0.4 고정" | 4.0.4 는 CI `visual-real` 과 WSL2 runbook 의 고정이다. 시각용 문과 gate 9 는 4.0.4 미만을 새로 거부하지 않고 (기존 하한 4.0) 버전을 record 와 화면에 남긴다. `docker/Dockerfile.gpu` 의 `COLMAP_REF=4.0.0` 은 그대로다 | #10 추천의 "`Dockerfile.gpu` 의 고정은 #2 가 (c) 를 고를 때만", #2 (d), issue #32 |
| F3 | §5.1 2a·2b, §7, §8 V-T59·V-T62·V-T63 | #14 (ii') "3DGS property (`f_dc_0`·`opacity`·`scale_0`·`rot_0`) 를 가진 PLY" | 네 이름 가운데 **하나라도** 있으면 거부한다 | fail-closed 쪽 읽기다. 기존 `PointCloud.is_gaussian_cloud` 는 `opacity`·`scale_0` 둘 다를 본다 (`core/pointcloud.py:136-137`) |
| F4 | §10 V1, §14 R17·R18·R19 | #14 (ii'), #21 "개정 표시는 해당 계약의 구현 기록 절에" | ROADMAP 의 두 문장 (§1A 표, §1C) 과 README 의 같은 표 행은 (ii') 가 좁힌다. ROADMAP 은 계약이 아니라서 구현 기록 절이 없으므로, 개정 표시는 V1 이 ROADMAP §6 fail-closed 표에 넣는 (ii') 행과 ARCHITECTURE §14 freeze 기록이 맡는다. ROADMAP 의 두 본문 문장은 고치지 않는다. README 의 행 (R19) 은 V1 이 고친다 | #21 의 "본문 줄은 건드리지 않는다". ROADMAP §1A·§1C 는 그 단계가 구현한 것의 기록이고, README 는 지금의 사용법이다 |
| F5 | §15.2, V-T37 | #2 (d) 와 지시서 §4 V3 "한국어 경로 (`D:\KIGAM자료\…`) 에서 동작한다" | 런처는 WSL2 (POSIX) 에서 돈다. `D:\…` 형식은 absolute 가 아니어서 거부하고 거부 문구에 `/mnt/<drive>/…` 형식을 안내한다. 자동으로 바꾸지 않는다. 한국어·공백 경로는 `/mnt/d/KIGAM자료/현장 1/…` 형식으로 동작해야 한다 (V-T39) | 경로 변환은 새 기능이다. §2.4 (d) 의 "런처의 경로 검증은 POSIX 경로가 된다" |
| F6 | §4.2 | #2 (d) | `trainer.interpreter.route` 의 값은 `"same_interpreter"` 하나다 | 초안은 `route (#2)` 로 값을 비워 두었다 |
| F7 | §9 사람 gate, §4.5 | #2 (d) | 지시서 §7.2 의 "취소 버튼이 Windows 에서 자식 프로세스까지 종료하는가" 는 PO 데스크톱 (WSL2) 의 취소, 곧 POSIX 경로 (AD-16) 로 확인한다. native Windows 의 취소 (Job Object, #30) 는 이 기록으로 확인되지 않고, native Windows 실행 기록이 생길 때까지 열려 있다 | #2 (d) 에서 PO 의 실행은 WSL2 Linux 에서 돈다. #30 의 승인으로 Windows 분기는 남는다 |
| F8 | §9 사람 gate, §11 | #2 (d), 지시서 §1·§7.2 "works on Windows (PO 실행 기록 전)" | PO 기록은 WSL2 경로의 기록이다. 그 기록 뒤에 쓸 수 있는 것은 WSL2 경로에 한한 문구 (예: "runs in WSL2 on the PO desktop") 뿐이다. "works on Windows" 는 native Windows 실행 기록이 생길 때까지 금지이고, "native Windows NOT VERIFIED" 는 함께 적는다 | native Windows 는 trainer 의 COLMAP 읽기에서 멈출 것이 C ABI 로 정해져 있다 (§2.4 A10). 지시서 문장보다 좁은 쪽 읽기다 |
| F9 | §5.8 cwd | (번호 결정 없음. 초안의 해석) | 런처는 실행마다 만든 빈 임시 디렉터리를 자식의 cwd 로 주고, `PY` 에 interpreter flag (`-I`·`-E`·`-P`) 를 넣지 않는다. flag 가 필요하면 `PY` 를 계약 개정으로 바꾼다 | 지시서는 자식의 cwd 를 정하지 않았다. `-I` 는 AD-18 의 env 를 무시한다 [ran] |
| F10 | §9 (b) 1 | (번호 결정 없음. 초안의 해석) | 지시서 §4 V1 완료 조건의 "합성 영상으로 visual run 이 exit 0" 은 실제 ffmpeg·COLMAP 으로 CLI `visual run … --stop-after sfm` 이 exit 0 이고 같은 작업 폴더의 학습을 library (trainer 만 대체) 로 잇는 것이다 | CPU runner 의 CLI 학습은 `NoGpuError` (2) 이고 CLI 에는 대체 flag 가 없다 (§5.3 8·9) |
| F11 | §9 (b) 3 | (번호 결정 없음. 초안의 해석) | 지시서 §5.2 의 "계약이 정한 하한" 은 V1 PR 이 장면과 함께 정해 §12.2 에 적는 L 이다. V0 는 L 의 값을 정하지 않는다 | 합성 장면은 V1 이 처음 정한다 (지시서 §6 "STOP 이 아닌 것") |
| F12 | §15.2 끝 | (번호 결정 없음. 초안의 해석. #27 은 바깥 큰따옴표만 정했다) | 지시서 §5.3 의 "세미콜론·&&·따옴표·줄바꿈이 들어간 입력은 명령에 들어가지 않거나 거부된다" 는 줄바꿈·제어문자는 거부하고, 세미콜론·`&&`·따옴표는 argv 원소 하나 안에 남긴다 (shell 없음) 는 뜻이다 | `R&D` 같은 정상 폴더 이름이 있다. list argv + `shell=False` 가 해석을 막는다 (V-T37·V-T38) |
| F13 | §14 R10 과 "기존 제품 코드의 변경", §10 별도 작업 | #25 "측정용 viewer 도 AD-12 guard … guard 테스트 포함", 지시서 §6 S9 "기존 테스트 (Phase 3·Phase 8 포함) 가 깨지고 계약이 그 변경을 명시하지 않았다 → 기존 테스트를 고치지 않는다. 보고", 지시서 §6 S10 "테스트를 통과시키려면 허용치 완화·skip·fixture 우회가 필요하다 → 보고" | viewer-guard PR 이 test-support 파일 `tests/phase8_scene.py` 의 `install_recording_viser` 에 `new_server` recorder 를 더하는 것은 이 계약이 명시한 변경이므로 S9 의 멈춤에 해당하지 않는다. 그 hook 은 기존 테스트 8 개가 guard 를 거치지 않고 통과하게 하므로 S10 (fixture 우회 → 보고) 에도 걸릴 수 있다. PO 가 #33 을 merge 해 (2026-12-16, `80c8013`) 이 보고를 받았으므로 S10 도 덮인다: guard 자체는 `tests/test_viewer_guard.py` 가 실제 viser 로 시험하므로, 이 hook 은 guard 시험의 우회가 아니라 stand-in 의 생성 함수 대체다. 테스트 함수·assert·다른 테스트 파일은 바뀌지 않는다. Phase 9 V1–V4 는 guard 때문에 기존 테스트·test-support 파일을 더 고치지 않는다 | stand-in 에는 viser private API 가 없어 fail-closed guard 가 거부하고, 그대로 두면 기존 Phase 8 테스트 8 개가 실패한다 [ran]. guard 를 끄는 test 전용 flag 를 제품 코드에 두는 것보다 test-support 에서 생성 함수를 대체하는 쪽이 제품의 fail-closed 를 건드리지 않는다 |
| F14 | §10 V4 runbook | #2 (d) "V4 runbook 은 WSL2 기준" | WSL2 공통 설치 단계 (driver·배포판·CUDA Toolkit·torch·gsplat·trainer 의존성·`MINEGS_GSPLAT_TRAINER`) 는 `docs/GATES.md` §11 (`claude/gates-wsl2` PR) 을 가리키고 다시 적지 않는다. Phase 9 runbook 은 ffmpeg·COLMAP 4.0.4·`[viz,export]`·런처 접속·§4.5 기록을 더한다. `[viz]` 는 §11 (main `928a0a2` 의 §11.5·§11.7) 이 그 venv 에 넣지 않는다고 적은 것과 일부러 다르다: #2 (d) 가 런처와 trainer 에 한 interpreter 를 요구한다. 그래서 trainer requirements 뒤에 설치하고 viser 1.1.x 와 `pip check` 를 확인한다 (WSL2 에서는 NOT VERIFIED). §11 은 GitHub PR #34 로 main 에 들어갔다 (`928a0a2`). V4 시점의 §11 이 그와 다르면 그때의 §11 을 인용하고 다른 점을 적는다 | 같은 절차를 두 문서에 두면 어긋난다. §11.5 가 `[viz]` 를 빼며 적은 이유는 trainer requirements 의 버전 없는 `viser` (`gsplat:examples/requirements.txt:8`) 와 `[viz]` 의 `viser>=1.1.1,<1.2` 가 부딪칠 수 있다는 것이다 (§11.7 은 Windows 브라우저가 WSL2 안의 `127.0.0.1` 에 닿는지 확인되지 않았다는 것도 든다. Phase 9 는 그것을 §4.5 의 기록으로 다룬다). 지금은 PyPI 최신이 1.1.1 이라 부딪치지 않는다 (§10 V4). `[export]` 는 런처가 `.spz` 를 기본 version 4 로 쓸 때 필요하다 (§6 exit 4) |
| F15 | §5.1 2b, §7, §8 V-T62·V-T63, §14 R20 | O-18 "추천안대로 한다. --diagnostic 에서도 reference 가 SFM_INTERNAL 이거나, UNKNOWN 이면서 3DGS property 를 가진 PLY 면 거부한다 (eval/geometry/evaluate.py:197-213, eval/register/run.py:166-170)" | (a) 문구의 바탕: `SFM_INTERNAL` reference 는 rmf 문구 (`require_metric_frame`, `FrameError`), 3DGS property 를 가진 `UNKNOWN` reference 는 #14 (ii') 의 문구 (`ContractError`, `PLY has no frame comment` + property 이름) 에 reference 라는 말과 경로를 더한 것이다. 둘 다 exit 2. (b) 판정의 자리: `eval geometry` 에서는 기존 `TLS_GLOBAL` 판정 (`eval/geometry/evaluate.py:198-213`) 의 `--diagnostic` 갈래다. `:211-212` 뒤에서 이 두 종류에는 `:213` 의 note 대신 거부한다. 그래서 PRED 쪽 검사 (`:168-196`) 뒤이고, `--diagnostic` 이 없을 때의 동작과 문구는 base 그대로다 (`wrong_frame`, `ContractError`, 2). `eval register` 에서는 `--reference-ply` 의 `read_ply` (`eval/register/run.py:167-168`) 바로 뒤, 진단과 출력 전이다. (c) `eval register` 는 `--reference-ply` 로 읽은 cloud 를 판정한다. `--reference-ply` 없이 쓰는 ICP target 은 기존 `TLS_GLOBAL` 요구 (`eval/register/run.py:128-134`) 그대로다. (d) 그 밖의 reference (`TLS_GLOBAL`·`LOCAL_METRIC`, 3DGS property 가 없는 `UNKNOWN`, 그 밖의 frame 문자열, 예: `SOURCE`) 의 판정은 base 그대로다. V-T62·V-T63 이 `LOCAL_METRIC`·`SOURCE` 로 확인한다. (e) "3DGS property 를 가진" 은 F3 과 같이 네 이름 가운데 하나라도다 | (a) #12 (a) 는 새 거부에도 이 저장소의 기존 문구를 쓰게 한다: `SFM_INTERNAL` 에는 #15 가 고른 rmf 문구, comment 없는 3DGS PLY 에는 #14 (ii') 의 문구가 있다. PO 는 "#14 (ii') 와 같은 판정" 이라는 추천을 승인했다. (b) PO 의 말은 "--diagnostic 에서도 … 거부한다" 이고, `--diagnostic` 이 없을 때는 base 가 이미 이 두 종류를 `wrong_frame` 으로 거부한다 (`:211-212`) [read]·[ran]. 판정을 `--diagnostic` 과 상관없이 기존 판정 앞에 두면 그 거부의 문구가 바뀐다. 그것은 PO 가 PRED 쪽에서 고르지 않은 #12 (b) ("exit 는 2 그대로이고 문구만 바뀐다") 와 같은 변경이고, §5.1 4 ("기존 문구를 바꾸지 않는다") 와 R11 (개정 없음) 과 어긋난다. 그래서 `--diagnostic` 갈래에만 둔다. 남는 것: base 문구의 "pass --diagnostic for non-claim numbers" (`:209`) 는 이 두 종류에는 R20 뒤에도 거부되는 `--diagnostic` 을 안내하게 된다. PRED 쪽의 `SURFACE_REQUIRED` (`:38-43`) 도 2a 로 거부될 3DGS PLY 에 같은 안내를 하므로 같은 처리다. PRED 쪽 검사 뒤라는 것은 `--diagnostic` 에서도 PRED 가 그 검사를 지나야 reference 판정에 닿는다는 뜻이다 (그래서 V-T62 는 유효한 PRED 를 쓴다). `eval register` 의 자리는 PO 의 말이 정하지 않았다. 아무것도 쓰기 전이어야 하므로 reference 를 읽은 바로 뒤로 적었다. (c) ICP target 은 `:128-134` 를 지나야 reference 로 쓰인다. (d) PO 의 말은 두 종류만 정했고 "기존 LOCAL_METRIC reference 를 받는 테스트는 그대로" 라고 했다 |

## 14. 기존 계약 개정 목록

아래 개정은 **PO freeze (이 PR 의 merge) 부터** 효력이 있다. PO 결정 (2026-12-16) 으로 각 행의 조건이 정해졌다 (오른쪽
열. R20 은 merge 전의 O-18 결정이다). ARCHITECTURE §14 에 기록했고, 해당 계약의 구현 기록 절에 개정 표시 소절을 넣었다
(#21): Phase 8 §12.8 (R1–R5·R12–R14, 개정 없음 R6·R7, 참고로 코드 행 R10·R15·R16·R20), Phase 3 §17.7 (R8, 참고로 코드 행
R20). 코드 행 (R9·R10·R15·R16·R20) 은 계약 문장을 바꾸지 않는다. ROADMAP·README 행 (R17·R18·R19) 의 처리는 §10 V1 이
맡는다 (§13.4 F4). 계약과 ROADMAP 의 본문 줄은 고치지 않는다. 인용은 base `359c388` 의 줄이다.

| # | 대상 (file:line) | 지금 문장 (인용) | 개정 | 조건 (결정 2026-12-16) |
|---|---|---|---|---|
| R1 | Phase 8 §1 목적 1 (`docs/PHASE8_CONTRACT.md:49`) | "1. **viewer.** dataset 하나와, 그 dataset 에 **바인딩된** 산출물을 하나의 `LOCAL_METRIC` 장면에 그린다:" | 시각용 모드 (`viz view-visual`) 는 예외다. `check_visual` 을 통과한 `visual/<id>/` 하나를 `SFM_INTERNAL` 장면에 "NOT METRIC — arbitrary scale" 배너와 함께 그린다 (Phase 9 §4.4). 측정용 `viz view` 는 그대로다 | 항상 (효력: freeze 부터) |
| R2 | Phase 8 AD-5 (`docs/PHASE8_CONTRACT.md:126-127`) | "`SFM_INTERNAL` 은 `require_metric_frame` 의 문구로 거부한다." | 측정용 명령 (`viz view`·`viz export`) 에는 그대로다. 시각용 모드에서는 기대 label 이 `SFM_INTERNAL` 이고, 그 밖의 label 을 거부한다 | 항상 (효력: freeze 부터) |
| R3 | Phase 8 §5.1 frame 판정 (`docs/PHASE8_CONTRACT.md:299-300`) | "판정은 `if label != expected: require_metric_frame(label, what); raise FrameError(...)` 순서다" | 측정용 장면에는 그대로다. 시각용 장면의 `expected` 는 `"SFM_INTERNAL"` 이고 dataset 바인딩 대신 `visual.json` 바인딩이다 (§4.2 `check_visual`) | 항상 (효력: freeze 부터) |
| R4 | Phase 8 §5.4.2 `.ply` header (`docs/PHASE8_CONTRACT.md:453-454`) | "header 는 `ply` / `format binary_little_endian 1.0` / `element vertex N` / 원본 property 줄을 원본 순서대로 / `end_header`, LF 줄 끝이다. **comment 줄은 없다.**" | 시각용 `.ply` export 에는 `comment minegs frame=SFM_INTERNAL` 이 있다. 측정용 export 는 그대로다 | #14 (i) 결정됨: 항상 (효력: freeze 부터) |
| R5 | Phase 8 §4.1 `verify-export` (`docs/PHASE8_CONTRACT.md:217`) | "**`minegs viz verify-export DIR`.** export.json 을 load 하고, 모든 파일을 다시 hash 하고, decoder 로 decode" | `visual_export.json` 인 디렉터리도 같은 방식으로 검사한다 (additive). record 파일은 정확히 하나여야 한다: 둘 다 있으면 `ContractError` (2). `export.json` 만 있는 경로는 그대로다 | 항상 (효력: freeze 부터) |
| R6 | Phase 8 §6 (`docs/PHASE8_CONTRACT.md:637-638`) | "minegs viz export RUN_DIR --dataset DATASET_DIR --format {ply,splat,spz} [--format ...]" | 개정 없음 (별도 `viz export-visual`) | 개정 없음 (#16 이 `viz export-visual` 로 결정됨) |
| R7 | Phase 8 §4.1 `ExportRecord` (`docs/PHASE8_CONTRACT.md:180`) | "frame: \"LOCAL_METRIC\", unit: \"m\"," | 개정 없음 (별도 `VisualExportRecord`) | 개정 없음 (#17 이 별도 record 로 결정됨) |
| R8 | Phase 3 §1.2 non-goal (`docs/PHASE3_CONTRACT.md:45`) | "viewer/web, multi-epoch, GLUEMAP backend(§14 에서 계속 보류), 임의의 accuracy/coverage 임계값" | 개정 표시: Phase 3 자신의 범위는 그대로다. Phase 8 (viewer) 과 Phase 9 (시각용 viewer·런처) 가 Phase 3 산출물 위에 viewer/web 을 올린다. 그 계약이 각자의 규칙을 정한다 | 항상 (효력: freeze 부터) |
| R9 | 기존 명령 `dataset centerline-extract` (`cli/dataset.py:217-234`; 계약 문장 없음) | (코드) `frame=pc.frame if pc.frame != "UNKNOWN" else "TLS_GLOBAL"` | `SFM_INTERNAL` 이면 `require_metric_frame` 으로 거부한다 (`FrameError`, 2). `UNKNOWN` 은 R16 을 따른다. 그 밖은 그대로다 | #15 결정됨: 항상. V1 (V-T6) |
| R10 | 기존 Phase 8 viewer server (`viz/viser_adapter.py:166-170`; 계약 `docs/PHASE8_CONTRACT.md:59` 는 그대로). test-support `tests/phase8_scene.py:137-161` (`install_recording_viser`) | (코드) `server = viser.ViserServer(host=HOST, port=bindable_port(port))` (`viz/viser_adapter.py:169`) | `serve` 가 server 를 `minegs/viz/viser_guard.py` 의 `new_server(viser, host=HOST, port=bindable_port(port))` 로 만든다 (AD-12 (i)): 그 server 는 첫 listen 부터 share 요청을 거부하고, 허용 Origin 밖·Origin 없음은 1008 로 닫고 그 client 의 message (닫힘 전에 도착한 것 포함) 는 처리하지 않는다. `new_server` 가 server 를 돌려주기 전에 (`harden`) Share 버튼을 숨기고 share handler 를 제거한다. Phase 8 AD-9·non-goal 을 지키는 코드 수정이고 측정용 장면의 내용·판정은 그대로다. `viz view` 의 사용법은 둘이 바뀐다: `bindable_port` 가 고른 port 가 80 이면 `ContractError` (2) 이고, SSH port-forward 는 같은 port 번호로만 된다 (다른 local port 로 받으면 page 의 Origin 이 달라 1008 로 닫힌다). 그 PR 이 둘을 Phase 8 §12.2 에, port-forward 를 README·`docs/PHASE8_ACCEPTANCE.md`·`cli/viz.py` 의 `view` docstring (`viz view --help`) 에 적는다. **기존 테스트 함수·assert 는 바뀌지 않는다. 바뀌는 테스트 파일은 test-support `tests/phase8_scene.py` 하나다**: recording stand-in 에 `new_server` recorder 를 더한다 (아래 "기존 제품 코드의 변경") | #25 결정됨: 항상. **Phase 9 밖의 별도 PR `claude/viewer-guard` 가 V2 전에 했다 (PR #33, `80c8013`)** (guard 테스트 포함). Phase 9 는 그 모듈을 재사용하고 다시 구현하지 않는다 (AD-12). test-support 변경은 PO 가 #33 을 merge 해 받았다 (2026-12-16, `80c8013`, §13.4 F13) |
| R11 | `eval/geometry/evaluate.py:80-82` (측정 경로 문구) | "cannot evaluate a cloud in frame {pc.frame}; adapters must export LOCAL_METRIC (§3)" | `SFM_INTERNAL` 이면 먼저 `require_metric_frame` 문구. exit 2 그대로 | 개정 없음 (#12 가 (a) 로 결정됨) |
| R12 | Phase 8 §4.2 `SceneDescription` (`docs/PHASE8_CONTRACT.md:228-229`) | "schema_version \"1.0\", dataset {dataset_id, dataset_hash}, / display {frame: \"LOCAL_METRIC\", offset: [0,0,0], up: …" | 시각용 모드 (`viz view-visual --describe`) 에 한해 `dataset` 대신 `visual {visual_id, visual_json_sha256}` 를 담고 `display.frame` 은 `"SFM_INTERNAL"`, `unit: "arbitrary"`, `metric: false` 다 (§4.4). 측정용 `viz view --describe` 는 그대로다 | 항상 (효력: freeze 부터) |
| R13 | Phase 8 §5.3.3 그리지 않는 것 (`docs/PHASE8_CONTRACT.md:408-411`) | "… `backend_out/` PLY · `points3D` (COLMAP pose 는 `read_model` 그대로 읽는다. 더 빠른 pose 전용 parser 는 non-goal)." | 시각용 모드에 한해 SfM `points3D` 를 `sparse_points` layer 로 그린다 (지시서 §3.1 V2·§4 V2 "sparse 점"). 측정용 장면은 그대로 그리지 않는다 | 항상 (효력: freeze 부터) |
| R14 | Phase 8 §5.4 export 형식 (`docs/PHASE8_CONTRACT.md:434`) | "공통: 입력은 §5.1 로 바인딩된 run 이다." | 시각용 export (`viz export-visual`) 에 한해 입력은 `check_visual` 을 통과한 `visual/<id>/` 이고, 형식별 writer·decoder·양자화를 재사용한다 (§4.3). 측정용 `viz export` 는 그대로다 | 항상 (효력: freeze 부터) |
| R15 | `eval/geometry/evaluate.py:73-82` `to_tls` (raw PLY diagnostic 경로: `eval geometry --diagnostic` 의 `:196`, `eval sections` 의 `cli/eval_cmd.py:18-22,339`. e2e 의 `e2e/stages.py:848` 은 검증된 surface 만 넘긴다; 계약 문장 없음) | (코드) `if pc.frame in ("LOCAL_METRIC", "UNKNOWN"):` / `if pc.frame == "UNKNOWN" and notes is not None:` / `notes.append("PLY has no frame comment; assuming LOCAL_METRIC")` (`eval/geometry/evaluate.py:76-78`) | frame 이 `UNKNOWN` 이면서 3DGS property (`f_dc_0`·`opacity`·`scale_0`·`rot_0` 중 하나 이상, §13.4 F3) 를 가진 cloud 는 `ContractError` (2) 로 거부한다. 문구는 `PLY has no frame comment` 와 property 이름을 담는다 (§5.1 2a). 3DGS property 가 없는 `UNKNOWN` 은 그대로 `LOCAL_METRIC` 으로 가정하고 note 를 남긴다. 다른 frame 의 판정 (`evaluate.py:74-75,80-82`) 은 그대로다 | #14 (ii') 결정됨: 항상 (효력: freeze 부터). V1 (V-T59) |
| R16 | `dataset centerline-extract` (`cli/dataset.py:228-231`; 계약 문장 없음) | (코드) `pc = read_ply(ply)` / `cl = Centerline.extract_from_points(` / `pc.xyz, bin_m=bin_m, frame=pc.frame if pc.frame != "UNKNOWN" else "TLS_GLOBAL"` | frame 이 `UNKNOWN` 이면서 3DGS property (R15 와 같은 규칙) 를 가진 PLY 는 `ContractError` (2) 로 거부하고 CSV 를 쓰지 않는다. 3DGS property 가 없는 `UNKNOWN` → `TLS_GLOBAL` 은 그대로다. `SFM_INTERNAL` 은 R9 | #14 (ii') 결정됨: 항상. V1 (V-T60) |
| R17 | ROADMAP §Phase 1A Geometry gate 표 (`docs/ROADMAP.md:466`; ROADMAP 은 계약이 아니다) | "원시 PLY \| `ContractError` (exit 2) — "Gaussian centres are not surfaces" \| 경고 + `geometry_diagnostic`" | `--diagnostic` 열에서 frame comment 가 없고 3DGS property 를 가진 원시 PLY 는 경고가 아니라 `ContractError` (2) 다 (R15). 그 밖의 원시 PLY 는 그대로다 | #14 (ii') 결정됨. 표시는 §10 V1 (§13.4 F4) |
| R18 | ROADMAP §Phase 1C (`docs/ROADMAP.md:634-636`) | "**raw PLY 워크플로는 깨지 않는다**: `eval sections` 는 여전히 PLY 를 받고, `kind="raw_cloud"` 로 기록하고 경고한다. 금지하는 것은 임의 PLY 가 아니라 임의 PLY 가 scientific claim 으로 승격되는 경로다." | `eval sections` 는 frame comment 가 없고 3DGS property 를 가진 PLY 를 받지 않는다 (R15). 그 밖의 PLY 는 그대로 `raw_cloud` 로 기록한다 | #14 (ii') 결정됨. 표시는 §10 V1 (§13.4 F4) |
| R19 | README Geometry gate 표 (`README.md:383`; README 는 계약이 아니다) | "원시 PLY \| `ContractError` — "Gaussian centres are not surfaces" \| 경고 + `geometry_diagnostic`" | R17 과 같다: `--diagnostic` 열에서 frame comment 가 없고 3DGS property 를 가진 원시 PLY 는 `ContractError` (2) 다 (R15). 그 밖의 원시 PLY 는 그대로다 | #14 (ii') 결정됨. V1 이 README 의 그 행을 고친다 (§10 V1, §13.4 F4) |
| R20 | reference 자리 (O-18): `eval geometry --tls-ply` 의 reference frame 판정 (`eval/geometry/evaluate.py:197-213`) 과 `eval register --reference-ply` 의 reference 읽기 (`eval/register/run.py:166-170`). e2e phase3 의 `register_sfm` 호출 (`e2e/phase3.py:217-227`) 도 이 코드를 지난다; 계약 문장 없음 | (코드) `ref = read_ply(tls_ply)` / `if ref.frame != "TLS_GLOBAL":` / `if not diagnostic:` / `raise ContractError(wrong_frame)` / `notes.append(wrong_frame)` (`eval/geometry/evaluate.py:197-198,211-213`; `wrong_frame` 은 `:205-210` 이고 "pass --diagnostic for non-claim numbers." 로 끝난다). `ref_path = Path(reference_ply) if reference_ply is not None else None` / `if ref_path is not None:` / `reference = read_ply(ref_path)` / `elif icp_target_ply is not None:` / `reference, ref_path = read_ply(icp_target_ply), Path(icp_target_ply)` (`eval/register/run.py:166-170`) | reference 의 frame 이 `SFM_INTERNAL` 이면 rmf 문구 (`require_metric_frame`, `FrameError`, 2), `UNKNOWN` 이면서 3DGS property (`f_dc_0`·`opacity`·`scale_0`·`rot_0` 중 하나 이상, §13.4 F3) 를 가지면 `ContractError` (2), `PLY has no frame comment` + property 이름으로 거부한다 (§5.1 2b). `eval geometry` 는 `--diagnostic` 에서도 거부한다: 판정은 기존 `TLS_GLOBAL` 판정 (`:198-213`) 의 `--diagnostic` 갈래 (`:211-212` 뒤, 이 두 종류에는 `:213` 의 note 대신) 에 두므로 PRED 쪽 검사 (`:168-196`) 뒤이고, `--diagnostic` 이 없을 때의 동작과 문구는 base 그대로다 (`wrong_frame`, 2). `eval register` 는 `--diagnostic` option 이 없으므로 언제나 거부한다: `--reference-ply` 로 읽은 cloud 를 그 `read_ply` (`:167-168`) 바로 뒤에 판정하고, ICP target 대체 (`:169-170`) 는 이미 `:128-134` 가 `TLS_GLOBAL` 만 받는다. 출력 (`--out` 파일, 출력 디렉터리와 `registration.json`) 을 쓰기 전이다. 그 밖의 reference (`TLS_GLOBAL`, `LOCAL_METRIC`, 3DGS property 가 없는 `UNKNOWN`, 그 밖의 frame 문자열) 의 판정은 그대로다 (§13.4 F15) | O-18 결정됨 (PO, 2026-12-16, merge 전): 항상 (효력: freeze 부터). V1 (V-T62·V-T63). 기존 테스트는 고치지 않는다. 기존 테스트 영향: reference 를 넘기는 기존 테스트의 reference 는 하나 (`tests/test_depth_render.py:556-583`, `init_points.ply`, `LOCAL_METRIC`. 그대로 통과한다) 를 빼고 모두 `TLS_GLOBAL` 이다 [read]. `TLS_GLOBAL` 쪽은 `raw/tls_full.ply` (`core/synthetic.py:133-134`) 나 테스트가 `frame="TLS_GLOBAL"` 로 쓴 cloud 다 (예: `tests/test_cli.py:94,144,156,222`, `tests/test_surface.py:256-257` 의 `geometry_argv`, `tests/test_depth_render.py:648-655`, `tests/phase4_scene.py:83-107`, `tests/test_phase3_gate.py:65-69,1192-1198,1304-1310`, e2e config 의 `tls_reference_ply`). `--reference-ply` 를 주는 CLI 테스트는 없다 (CI smoke 의 `eval register` 는 대응점이 없어 먼저 거부된다, `.github/workflows/ci.yml:235`). 이 규칙을 §5.1 2b 의 자리 (`eval geometry` 는 `:211-212` 뒤의 `--diagnostic` 갈래, `eval register` 는 `--reference-ply` 의 `read_ply` 바로 뒤) 에 넣은 scratch 변종 (base 사본에 판정과 기록을 더함) 으로 `pytest -m "not viz"` 전체를 돌렸다: 1836 passed, 1 skipped (base 와 같음). reference 를 읽은 in-process 호출은 41 번이었다: `eval geometry` 20 번 (`TLS_GLOBAL` 18, 그 가운데 `--diagnostic` 8; `LOCAL_METRIC` 2, 위 테스트), `register_sfm` 의 `reference_ply` 21 번 (모두 `TLS_GLOBAL`). `SFM_INTERNAL`·`UNKNOWN`·3DGS property 를 가진 reference 는 0 번이었다 [ran]. 그래서 판정을 `--diagnostic` 과 상관없이 `:197` 바로 뒤에 두는 더 넓은 자리였어도 기존 테스트의 결과는 같다 [inferred]. S9 위험은 기존 테스트가 아니라 사용자 동작 쪽이다: 오늘 시각용·comment 없는 3DGS PLY 를 reference 로 `eval geometry --diagnostic` 이나 `eval register --reference-ply` (CLI·library) 에 넣는 사용자는 거부를 받는다. e2e phase3 를 DATASET stage 까지 돌리면 그 golden gate 가 이미 `TLS_GLOBAL` reference 만 받으므로 (`e2e/phase3.py:362-364`, `dataset/golden_gate_sfm.py:173-179`) 거부가 INGEST stage 로 앞당겨지고, `--through ingest` (`cli/e2e_cmd.py:40`) 로 멈추는 실행에서는 새 거부다 (§5.1 2b) |

**개정하지 않는다 (인용만).**
* Phase 3 §7 전체 (`docs/PHASE3_CONTRACT.md:433-489`): "**선언 금지.** `SFM_INTERNAL → TLS_GLOBAL` 은 언제나 측정이다"
  (`:461`).
* Phase 3 AD-1 (`docs/PHASE3_CONTRACT.md:166-199`) 과 §6 의 "`SfmRecord` 없이 만들어진 sparse model 은 Phase 3 의 어떤
  metric 경로에도 들어갈 수 없다." (`:427`).
* Phase 3 §1.3 "dataset 계약은 하나다." (`docs/PHASE3_CONTRACT.md:48-57`).
* ROADMAP §5 불변식 1 "dataset contract 는 하나." (`docs/ROADMAP.md:1037`), 3 "TLS_GLOBAL ↔ LOCAL_METRIC 은 metric-preserving
  transform." (`:1039`), 4 "LOCAL_METRIC 은 1 unit = 1 m." (`:1040`). 시각용 결과는 dataset 이 아니고 이 frame 들에
  들어가지 않는다.
* Phase 8 §1 non-goal "FastAPI·multi-user·인증·non-loopback bind·`--host`·share URL." (`docs/PHASE8_CONTRACT.md:59`). 런처가
  그대로 상속한다.
* Phase 8 §13 #1·#2 (`docs/PHASE8_CONTRACT.md:1387-1388`). 측정용 up 축과 loopback 은 그대로다.
* Phase 8 §5.3.4 문구 guard. 시각용 문자열도 그것을 통과해야 한다 (§5.2).
* Phase 8 T1–T45. 그대로 green 이어야 한다 (V2 완료 조건).
* Phase 8 §5.4.2 "frame 은 export.json 에 있다. minegs `read_ply` 는 이 파일을 `UNKNOWN` 으로 읽으므로
  (`core/pointcloud.py:206`), 배포 파일이 `LOCAL_METRIC` 으로 평가에 다시 들어올 수 없다" (`docs/PHASE8_CONTRACT.md:459-461`).
  base 에서는 diagnostic 경로에서 사실이 아니다 (§2.3 2). #14 (ii') (R15·R16) 는 이 문장과 어긋나지 않고, raw PLY
  diagnostic 경로에서 이 문장을 참으로 만든다 [inferred, V-T59 가 확인]. reference 자리 (`eval geometry --tls-ply`·
  `eval register --reference-ply`, §2.3 E2d·E14a) 는 base 에서 export 를 frame 판정 없이 (`eval geometry` 는
  `--diagnostic` 에서 note 만 남기고) `TLS_GLOBAL` 좌표로 그대로 쓴다 (`eval/geometry/evaluate.py:215`,
  `eval/register/run.py:182`) [read]. `LOCAL_METRIC` 으로 들어오는 것이 아니므로 이 문장의 글자는 거기서 틀리지 않지만,
  그 뜻 (배포 파일이 평가에 다시 들어오지 않는다) 은 거기서 성립하지 않았다 (O-18). R20 은 comment 가 없고 3DGS property
  를 가진 PLY 를 그 자리에서 거부하므로 그 뜻도 거기서 성립하게 한다 [inferred, V-T62·V-T63 이 확인]. 그래서 개정하지
  않는다. 그 자리에서 글자로 틀렸던 것은 ARCHITECTURE 의 "minegs 의 어떤 평가도 export 를 읽지 않는다"
  (`docs/ARCHITECTURE.md:414`) 다. 그 문장은 base 에서 raw PLY diagnostic 경로와 reference 자리 둘 다에서 참이 아니고,
  R15·R16·R20 (V1) 뒤에는 그 두 곳에서도 참이 된다.
* 계약 문서 (`docs/PHASE*_CONTRACT.md`) 가운데 raw PLY diagnostic 경로가 frame comment 없는 PLY 를 `LOCAL_METRIC`·
  `TLS_GLOBAL` 로 받는다고 적은 frozen 문장은 없다 (`grep`, base) [read]. 그 동작은 코드 (R15·R16) 와 계약이 아닌 문서의
  세 곳 (ROADMAP 의 두 문장 R17·R18, README 의 표 행 R19) 에만 있다. 학습 staging 이 `UNKNOWN` init 을 받는다는
  문장 (`docs/PHASE3_CONTRACT.md:265`, `docs/PHASE5_CONTRACT.md:269`) 은 다른 경로이고 (ii') 가 건드리지 않는다.
* reference 자리 (R20) 도 같다. `eval geometry --diagnostic` 이 `TLS_GLOBAL` 이 아닌 reference 를 note 와 함께 받는다거나
  `eval register --reference-ply` 가 frame 을 보지 않는다고 적은 frozen 계약 문장은 없다 (`grep`, base) [read]. 그 동작은
  코드 (`eval/geometry/evaluate.py:197-213`, `eval/register/run.py:166-170`) 와 그 동작을 단언하는 테스트
  (`tests/test_depth_render.py:576-583`, `LOCAL_METRIC` reference 라서 R20 뒤에도 그대로다) 에만 있다. 계약이 아닌
  문서의 reference frame 문장 (`README.md:433-435`, `docs/ROADMAP.md:525-529`) 은 claim 경로의 거부만 적으므로 R20 뒤에도
  참이다 (§10 V1). 그래서 R17–R19 와 달리 R20 이 좁히는 문서 문장은 없다. Phase 3 §7 (`docs/PHASE3_CONTRACT.md:433-489`)
  은 `RegistrationRecord` 의 필드와 규칙을 정하고 reference cloud 의 frame 은 말하지 않는다 [read]. 그래서 R20 은 그
  절을 개정하지 않는다.

**기존 제품 코드의 변경 (계약 문장은 그대로).** 아래는 기존 모듈을 고치지만 frozen 계약의 문장은 바꾸지 않는다. 기존
테스트는 고치지 않고 그대로 통과해야 한다. 고쳐야 한다면 지시서 §6 S9 로 멈춘다. 예외는 첫 항목이 적은 test-support
변경 하나이고, 이 계약이 그것을 명시한다 (**PO 확인됨 (2026-12-16, #33 merge)**, §13.4 F13). 코드 행 R9·R10·R15·R16·R20 은 표에 있다 (R11 은
개정 없음).
* **Phase 9 밖, V2 전** — `viz/viser_adapter.py`, 새 `minegs/viz/viser_guard.py`, `cli/viz.py` 의 `view` docstring
  (`claude/viewer-guard` PR, PO 결정 #25, R10): `serve` 가 server 를 `new_server` 로 만든다 (`harden` 은 그 안에서
  불린다). `serve` 의 서명·반환값과 측정용 장면의 내용·판정은 그대로다. `viz view` 의 사용법은 둘이 바뀐다:
  `bindable_port` 가 고른 port 가 80 이면 `ContractError` (2) 이고, SSH port-forward 는 같은 port 번호로만 된다
  (다른 local port 로 받으면 page 의 Origin 이 달라 1008 로 닫힌다). 그 PR 은 둘을 Phase 8 §12.2 에, port-forward 를
  README·`docs/PHASE8_ACCEPTANCE.md`·그 docstring (`viz view --help`) 에 적는다 [read, PR #33 commit `88cf6f6` 의
  diff]. guard 테스트 (`tests/test_viewer_guard.py`) 와 Phase 8 T1–T45 는 그 PR 이 지킨다. Phase 9 는 이 모듈을
  재사용하고 다시 구현하지 않는다 (AD-12).
  * **그 PR 이 고치는 기존 테스트 파일 (지시서 §6 S9: 이 계약이 그 변경을 명시한다).** test-support 파일
    `tests/phase8_scene.py` 의 `install_recording_viser` (`:137-161`) 하나다. 기존 Phase 8 테스트 8 개
    (`tests/test_phase8_viewer.py` 7 개, `tests/test_phase8_layers.py` 1 개) 가 `serve` 를 그 recording viser stand-in 으로
    돌린다. stand-in 에는 viser 의 private API 가 없으므로 fail-closed guard (`new_server`) 가 그것을
    `MissingDependencyError` 로 거부한다. 그래서 stand-in 을 설치할 때 `viz/viser_adapter.py` 의 이름 `new_server` 를
    stand-in server 를 만들고 기록만 하는 recorder (`new_server(viser, *, host, port)`) 로 바꾼다 (PR #33 에서는 기록
    목록 `hardened` 를 더하는 1 줄 수정과 10 줄 추가). 테스트 함수·assert·다른 테스트 파일은 바뀌지 않는다. guard
    자체는 `tests/test_viewer_guard.py` 가 실제 viser 로 시험한다. 확인: 이 hook 만 base 로 되돌리면 그 8 개가 실패하고
    (`test_phase8_viewer.py`·`test_phase8_layers.py`, MINEGS_REQUIRE_VIZ=1: 8 failed, 62 passed), hook 이 있으면 그 두
    파일과 `tests/test_viewer_guard.py` 가 모두 통과한다 (147 passed) [ran, PR #33 commit `88cf6f6` 의 git archive,
    hook 만 359c388 로 되돌린 사본과 그대로인 사본]. PO 는 #33 을 merge 해 이 변경을 받았다 (2026-12-16,
    `80c8013`, §13.4 F13).
  * **Phase 9 V1–V4 는 guard 때문에 기존 테스트·test-support 파일을 더 고치지 않는다.** 런처와 시각용 viewer 는 자기
    새 테스트 (V-T36·V-T42·V-T45–V-T47 등) 가 덮고, recording stand-in 이 필요하면 새 테스트 파일 안에서 `new_server` 를
    대체한다. 측정용 `serve` 는 V2 뒤에도 `viz/viser_adapter.py` 의 모듈 이름 `new_server` 를 같은 인자로
    (`new_server(viser, host=…, port=…)`, 다른 keyword 없이) 불러 server 를 만든다 (AD-17). recorder 는 그 인자만
    받으므로 이름이나 인자를 바꾸면 위 8 개가 다시 깨진다. 그때는 지시서 §6 S9 로 멈춘다.
* `viz/viser_adapter.py` (V2, AD-17): `serve` (`viz/viser_adapter.py:166`) 를 "기존 server 에 그리기" 와 "server
  만들기" 로 나눈다. `serve(scene, port, block=False)` 의 서명과 반환값 `ServedScene(server, handles, url)`
  (`docs/PHASE8_CONTRACT.md:647`), 측정용 장면의 내용·판정, viewer-guard PR 이 넣은 `new_server` 생성은 바뀌지 않는다.
  V-T35 (Phase 8 T1–T45 green) 가 지킨다.
* `eval/geometry/evaluate.py` 의 `to_tls` (V1, #14 (ii'), R15) 와 `cli/dataset.py` 의 `centerline_extract` (V1, #15·
  #14 (ii'), R9·R16): 거부를 더할 뿐이다. 3DGS property 가 없는 PLY 와 metric frame PLY 의 바이트·판정은 그대로다.
  #14 근거의 scratch 변종 (`UNKNOWN` 을 모두 거부) 에서도 `pytest -m "not viz"` 는 base 와 같았다 [ran].
* `eval/geometry/evaluate.py` 의 `evaluate_geometry` 와 `eval/register/run.py` 의 `register_sfm` (V1, O-18, R20):
  reference 에 거부를 더할 뿐이다. `TLS_GLOBAL`·`LOCAL_METRIC` reference 와 3DGS property 가 없는 `UNKNOWN` reference 의
  판정과 출력은 그대로다. 서명은 바뀌지 않는다. 기존 테스트 영향은 R20 의 조건 열에 적었다.
* `gates/preflight.py`·`cli/gate.py` (V3, #22): key 9 를 `GATES` 밖의 registry 에 두고 `--gate 9` 를 받는다. `GATES`,
  인자 없는 `gate preflight` 의 대상, 기존 key 의 동작은 그대로다 (§6, **PO 확인됨 (2026-12-16)**).
* `cli/main.py` (V3, AD-16, #30): Windows 전용 job 자기 할당 hook. env `MINEGS_LAUNCHER_JOB` 이 없으면 아무 일도 하지
  않는다 (V-T57). #2 (d) 의 PO 실행 (WSL2) 에서는 쓰이지 않는다.
* `viz/export.py` 의 `verify_export` (V2, R5): `visual_export.json` 도 받는다. `export.json` 경로는 그대로다. 형식별
  writer 와 그 문구는 고치지 않고, 시각용 키·문구는 시각용 wrapper 가 바꾼다 (§4.3).
* `viz/wording.py` (V2, §5.2): 시각용 고정 상수 (`NOT_METRIC_BANNER`, 시각용 `purpose`) 를 더한다 (additive). Phase 8 의
  상수와 guard (§5.3.4) 는 그대로다 (위 "개정하지 않는다").
* 새 명령의 등록 (`cli/main.py` 의 `visual`·`gui`, `cli/viz.py` 의 `view-visual`·`export-visual`) 은 additive 다.

**계약이 아닌 문서·코드 문장 가운데 사실과 다른 것** (범위 밖 발견, 고치지 않음).
* `viz/formats/ply3dgs.py:7-8` "so a distribution file cannot re-enter evaluation as `LOCAL_METRIC`" (§2.3 2). #14 (ii')
  뒤에는 raw PLY diagnostic 경로에서 참이 될 것이다 [inferred]. reference 자리는 그 파일을 `LOCAL_METRIC` 이 아니라
  `TLS_GLOBAL` 좌표로 그대로 썼으므로 글자로는 거기서 틀리지 않았고, R20 뒤에는 그 뜻도 거기서 성립한다 (§14 개정하지
  않는다의 Phase 8 §5.4.2 항목) [inferred]. docstring 은 고치지 않는다.
* `ExportRecord.frame`·`unit` 은 기본값 있는 `str` 이고 validator 가 없다 (`viz/export.py:99-100`). Phase 8 계약 문장
  (`docs/PHASE8_CONTRACT.md:180`) 은 값만 적고 Literal 이라고 하지 않으므로 계약 위반은 아니지만, 측정용 export record 의
  frame 이 코드로 고정되어 있지 않다 (§4.3).
* `ingest/video/sfm/base.py:153` "docker/Dockerfile.cpu has the version this project drives" (W16).
* `train/backends/gsplat.py:11-13` 의 `images_<f>_png` 설명 (A8).
* `docs/ARCHITECTURE.md:261` `fix_intrinsics: true     # 360 크롭·보정된 카메라` 와 CLI 기본값 false (O-5).
* ffmpeg 가 0 이 아닌 값으로 끝나면 `ingest video frameset` 이 exit 1 (traceback) 이다 (§6).
* `eval register` 의 대응점 CSV 가 없으면 exit 1 이다 (§2.3 E14).
* `eval sections` 의 유효 station 이 0 개이면 `mean A = nan m²` 를 출력한다.
* `dataset migrate` 의 기본 동작은 제자리 덮어쓰기다 (`cli/dataset.py:131`).
* `MaskMethod "nadir_equirect"` 와 `equirect_nadir_mask` 는 호출자가 없다 (`ingest/video/masks.py:22-30`).
* `FrameSetRecord.source_name` 은 "이름만" 이라고 적지만 `provenance.source_assets[].path` 는 경로를 기록한다
  (`ingest/video/models.py:152-155`; `ingest/video/build.py:474`).
* e2e 의 `--rebuild-from ingest` 는 config 의 frameset·sfm 디렉터리를 지우고 다시 쓴다 (`e2e/phase3.py:186-215`).
  시각용 작업 폴더를 e2e config 와 공유하지 않는다 (V4 runbook 에 적는다).
* Windows 에서 기존 `gate preflight` 의 `check_colmap` 은 `COLMAP.bat` 도 통과시킬 것이다 (W9 [inferred]). gate 9 는
  `.exe` 만 받는다 (§5.8).
* `gates/preflight.py:269` 의 안내 `pip install gsplat==1.5.3` 은 gsplat release wheel (`1.5.3+pt…`) 이 설치돼 있을 때
  그것을 바꾸지 않는다 (PEP 440, §2.4 W1a) [ran, metadata 만 있는 stand-in, §2.4 W1a]. 고정값 비교 자체는 옳다. V4
  runbook 이 먼저 지우라고 적는다 (§10 V4).

## 15. 런처 allowlist 와 입력 검증

### 15.1 allowlist (런처가 실행할 수 있는 명령 전부)

공통 앞부분은 `PY = [sys.executable, "-m", "minegs.cli.main"]` 이다. 아래 template 밖의 argv 를 만드는 코드 경로는 없다.
`( … )` 는 조건부 원소다. 대문자는 §15.2 를 통과한 값이다.

| # | 단계 | argv template | 값의 출처 |
|---|---|---|---|
| L1 | 환경 점검 (#22) | `PY + ["gate", "preflight", "--gate", "9", "--native", "--out", TMP]` | `TMP` 는 `tempfile.mkstemp` 로 OS 임시 디렉터리에 만들고, 읽은 뒤 지운다. `--native` 는 언제나 붙인다 (#2 (d): 학습은 docker 가 아니라 같은 interpreter 로 돈다). 사용자 입력은 없다. exit 0·2 + 유효 JSON 은 보고, 그 밖은 점검 오류다 (§5.8) |
| L2 | 프레임 추출·선별 | `PY + ["visual", "run", "--kind", KIND, ("--camera", "theta"), ("--fps", FPS), ("--max-frames", MAXF), ("--nadir-el-deg", NADIR), ("--sfm-cpu",), "--stop-after", "frameset", "--", SOURCE, WORKDIR]` | 입력란 (§15.2). `--fps` 는 SOURCE 가 파일일 때만, 언제나 명시해서 붙인다 (디렉터리이면 붙이지 않는다, §5.9). `--sfm-cpu` 는 COLMAP banner 가 "with CUDA" 이고 환경 점검이 CUDA device 를 찾은 경우가 **아니면** 붙인다 (§5.4) |
| L3 | SfM | L2 와 같고 `"--stop-after", "sfm"` | 같음. 이미 끝난 frameset 은 record 를 확인하고 건너뛴다 |
| L4 | 학습 | L2 와 같고 `"--profile", PROFILE, "--data-factor", DF, "--stop-after", "train"` | 같음. `DF` 는 kind 의 허용 값 가운데 고른 것이고 언제나 명시해서 붙인다 (기본값을 미리 고름, §5.7, #4). 클릭할 때 CUDA 를 서버에서 다시 확인한다 |
| L5 | export | `PY + ["viz", "export-visual", "--format", F1, ("--format", F2), ("--format", F3), ("--spz-version", SPZV), ("--apply-up-axis",), "--out-root", WORKDIR/"export", "--", VISUAL_DIR]` | `VISUAL_DIR` 은 `WORKDIR/visual/` 아래에서 `check_visual` 을 통과한 디렉터리 목록 (dropdown) 에서 고른다 |
| L6 | export 검사 | `PY + ["viz", "verify-export", "--", EXPORT_DIR]` | `EXPORT_DIR` 은 자식의 출력에서 파싱하지 않는다 (`cli/viz.py:142-144` 의 출력은 사람용 문장이고 계약이 아니다). L5 가 끝난 뒤 `WORKDIR/export/` 를 다시 열거해 고른다 (§15.2 파생 경로) |
| V | 보기 (subprocess 아님) | in-process `build_visual_scene(VISUAL_DIR)` → `draw(server, scene, "/visual")` (AD-17) | 로그에 재현 명령 `minegs viz view-visual VISUAL_DIR` 을 보인다. 이 문자열은 실행하지 않는다 |

* **금지 (만들 수 없음).** `--overwrite`, `--vocab-tree`, `--component`, `--dry-run`, `--backend`, `--mapper`, `--matcher`,
  `--blur`, `--hamming`, `--n-yaw`, `--fov-deg`, `--size`, `--pitches-deg`, `--yaw-offset-deg` (Phase 3 기본, #8),
  `--pano-*` 직접 입력 (preset 만), subprocess 의 `--port`. 위 표에 없는 명령 전부도 금지다: `ingest *` 직접 호출
  (#18 이 추천대로 정해졌으므로 쓰지 않는다), `train *` (`train command` 포함), `e2e *`, `ingest e57 *`, `sync *`, `eval *`, `dataset *`,
  측정용 `viz view`·`viz export`, `gui`, gate 9 밖의 `gate` key.
* **free text 없음.** 어떤 입력란도 그대로 argv 원소가 되지 않는다. 예외는 §15.2 를 통과한 경로와, 고정 집합에서
  고른 값을 다시 검증한 것뿐이다.
* **프로세스 설정.** `shell=False` (인자를 주지 않거나 False), `stdin=subprocess.DEVNULL`, `stdout=PIPE`,
  `stderr=STDOUT`, `encoding="utf-8"`, `errors="replace"`. env 는 상속 + `PYTHONUTF8=1` + `PYTHONUNBUFFERED=1` 이다.
  POSIX 는 `start_new_session=True`, Windows 는 `creationflags=CREATE_NEW_PROCESS_GROUP`, env `MINEGS_LAUNCHER_JOB`
  (자식의 job 자기 할당) 과 Popen 뒤 직접 자식의 Job Object 할당이다 (AD-16). cwd 는 §5.8 에 따른다.
* **표시.** argv 의 JSON list 와 `list2cmdline` (Windows)·`shlex.join` (POSIX) 한 줄을 보인다. 표시는 실행에 쓰지 않는다.
  `list2cmdline` 은 cmd.exe 의 `&|^` 를 인용하지 않는다. 그래서 "복사해 붙여 넣기" 용 표기가 따로 필요하면 V3 가
  §12.2 에 정한다.

### 15.2 입력란별 검증 (서버 쪽, 클릭할 때마다 다시)

viser 는 값·범위·disabled 를 강제하지 않는다 (§2.7 D4). 그래서 모든 규칙은 viser 없이 테스트하는 런처의 순수 함수다
(V-T37). #2 (d) 에서 런처는 WSL2 Linux 에서 돌므로 PO 의 경로는 POSIX 경로 (`/mnt/d/KIGAM자료/현장 1/theta 영상.mp4`) 다.
아래의 Windows 경로 규칙 (drive·UNC·네트워크 드라이브) 은 native Windows 에서 돌 때의 규칙으로 남는다.

| 입력 | 규칙 | 실패 시 |
|---|---|---|
| 모든 문자열 | `str` 이다. NUL (`\x00`), CR, LF, 그 밖의 제어문자 (< 0x20, 0x7f) 가 있으면 거부한다. 앞뒤 공백도 거부한다 (조용히 자르지 않는다). 바깥 큰따옴표 한 쌍만 벗기고 벗긴 값을 화면에 보인다 (#27, Windows 탐색기의 "경로로 복사" 가 붙이는 것). 그 밖의 따옴표는 값의 일부다. 세미콜론·`&`·파이프·`$`·백틱·`<`·`>`·괄호는 거부하지 않는다: argv 가 list 이고 shell 이 없어서 의미가 없고, `R&D` 같은 정상 폴더 이름이 있다. 그래서 "명령에 들어가지 않음" 은 거부가 아니라 list argv + `shell=False` + `.exe` argv[0] 로 보장한다 (V-T37·V-T38) | 실행하지 않음, 이유를 화면에 |
| 경로 공통 | 순서가 정해져 있다. (1) `Path(value).is_absolute()` 여야 한다. Windows 의 `D:foo` (drive 상대) 와 `\foo` (root 상대) 는 absolute 가 아니다 [ran]. POSIX (WSL2) 에서는 `D:\…` 형식도 absolute 가 아니어서 거부되고, 거부 문구는 `/mnt/<drive>/…` 형식을 안내한다. 자동으로 바꾸지 않는다 (**PO 확인**, §13.4 F5). (2) `.resolve()` 한다 (그래서 `-` 로 시작할 수 없다). (3) **resolve 한 값으로** 존재·종류·UNC 규칙을 판정하고, 그 값을 화면에 보이고 argv 에 쓴다. UNC 는 거부한다. 연결된 네트워크 드라이브는 resolve 뒤 UNC 가 되므로 같이 거부된다 (#27) [inferred, Windows 에서 실행하지 않음]. 한국어·공백·소문자 drive·`/` 구분자는 허용한다 (native Windows 의 `D:\KIGAM자료\현장 1\theta 영상.mp4` [ran], WSL2 의 `/mnt/d/KIGAM자료/현장 1/theta 영상.mp4`) | 같음 |
| 작업 폴더 | 있어야 하고 디렉터리여야 한다. 출력 (`frameset/`·`sfm/`·`visual/`·`export/`) 은 모두 이 아래의 고정 이름이다. 사용자는 출력 경로를 따로 입력하지 않는다 | 같음 |
| 작업 폴더와 사진 폴더 | 입력이 디렉터리이면 resolve 한 두 값이 같지 않고 어느 쪽도 다른 쪽 안에 있지 않다 (§6, CLI 도 같은 규칙으로 거부한다) | 같음 |
| 입력 영상 (video·video360) | 있어야 하고 일반 파일 (`is_file()`) 이어야 한다. 확장자는 안내용이다. 판정은 CLI·ffmpeg 가 한다 | 같음 |
| 사진 폴더 (image_set) | 있어야 하고 디렉터리여야 하며 이미지가 하나 이상이어야 한다 (`ingest/video/build.py:65` 의 `find_images` 재사용) | 같음 |
| 입력 종류 | `{"video", "video360", "image_set"}` 중 하나다. dropdown 값도 다시 확인한다 | 같음 |
| 카메라 preset | `{"none", "theta"}`. `theta` 는 `video360` 일 때만이다 | 같음 |
| fps | 입력이 파일일 때만 보이고 받는다. 유한한 float 이고 0 보다 크다. 상한은 두지 않는다 (새 숫자를 만들지 않는다). 비우면 2.0 을 명시해서 넘긴다. 디렉터리 입력이면 값이 있어도 넘기지 않고, 그 사실을 화면에 적는다 (§5.9) | 같음 |
| 최대 프레임 | 비어 있거나 1 이상의 정수다. 화면에 "앞에서부터 N 장" 을 적는다 | 같음 |
| nadir 각 | 비어 있거나 유한한 float 이고 [−90, 90] 안이다 (elevation 의 정의역). `video360` 일 때만 보인다 | 같음 |
| 학습 프로파일 | `{"preview", "full"}`. 학습 버튼 콜백은 CUDA 를 다시 확인한다 (disabled 만으로는 안 된다) | 같음 |
| `data_factor` | 입력 종류의 허용 집합 안이다: `video360` 은 `{1}`, `video`·`image_set` 은 `{4, 2}` (기본값 미리 고름, §5.7, #4). dropdown 값도 다시 확인한다 | 같음 |
| export 형식 | `{"ply", "splat", "spz"}` 의 비어 있지 않은 부분집합이다 | 같음 |
| spz version | `{4, 3}` | 같음 |
| up 축 적용 | bool. SH degree 0 이 아닌 모델이면 켤 수 없다 (#29, CLI 도 2 로 거부) | 같음 |
| 보기·export 대상 | `WORKDIR/visual/` 아래에서 `check_visual` 을 통과한 디렉터리 중 하나다. 클릭할 때 목록을 다시 만들어 확인한다 | 같음 |
| 파생 경로 (`VISUAL_DIR`·`EXPORT_DIR`) | 사용자가 입력하지 않고 런처가 디스크에서 다시 열거한다. 둘 다 (1) `WORKDIR/visual/`·`WORKDIR/export/` 의 **직접 자식** 이고 (resolve 한 값의 parent 가 같다), (2) 있고 디렉터리이며, (3) 이름이 `.partial` 로 끝나지 않고, (4) 각각 `visual.json` (그리고 `check_visual` 통과)·`visual_export.json` 을 가진다. `EXPORT_DIR` 은 `export.json` 이 함께 있으면 거부한다 (§14 R5). 자식 프로세스의 stdout 에서 경로를 파싱하지 않는다 (지시서 §1 "경로 입력은 존재·종류를 확인한 뒤에만") | 같음 |

지시서 §5.3 은 "세미콜론·&&·따옴표·줄바꿈이 들어간 입력은 명령에 들어가지 않거나 거부된다" 라고 적는다. 이 문서는 그것을
이렇게 읽는다 (**PO 확인**, §13.4 F12). 줄바꿈·제어문자는 거부한다. 세미콜론·`&&`·따옴표는 경로 이름의 일부로 argv 원소 **하나**
안에만 남고, shell 이 없으므로 명령으로 해석되지 않는다. 그런 경로가 실제로 없으면 존재 검사에서 거부된다.
