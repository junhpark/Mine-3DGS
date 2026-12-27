# Phase 10 — 다중 센서 3DGS 비교 계약 (M0 freeze)

| 항목 | 값 |
|---|---|
| 상태 | **frozen (M0)**. PO 결정 (2026-12-17) 을 §13 에 반영했다. 효력은 PO 가 이 PR 을 merge 한 때부터다. merge 로 계약이 freeze 된다 (지시서 §3). 그 전에는 M1–M6 과 `claude/phase3-crop-rig` (P10-14) 의 제품 코드를 쓰지 않는다 (지시서 §2, §3 S0). 감사 probe 는 저장소 밖 scratch 에서만 했고 commit 하지 않았다 |
| branch | `claude/phase10-v0`. 이 단계의 변경은 문서 셋뿐이다: 이 문서, `docs/ARCHITECTURE.md` §14 항목 하나, `docs/ROADMAP.md` 상태 행 하나 (지시서 §3, §10). 코드와 테스트는 바꾸지 않는다 |
| base | `main @ 441b2f0` (GitHub PR #31 의 squash merge). 그 앞에 #33 (`80c8013`) 과 #34 (`928a0a2`) 가 PO 승인으로 이 순서로 merge 됐다 (§0) |
| 작성일 | 2026-12-16 (초안), 2026-12-17 (PO 결정 반영, freeze) |
| 지시서 | PO 의 "Phase 10 개발 지시서 — 다중 센서 3DGS 비교" (문서에 적힌 날짜 2026-12-16). 저장소 밖 문서다. 이 계약이 기대는 지시서 문장은 절 번호와 함께 여기 옮겨 적는다 |
| 정본 | PO 가 merge 한 뒤에는 이 문서가 정본이다. 지시서는 순서·작업 방식·STOP 조건·보고 형식을 정한다 (§1.6, **PO 확인**) |
| freeze 범위 | §0–§11·§13–§15. §12 는 구현 기록이다 (Phase 9 선례, `docs/PHASE9_CONTRACT.md:11`) |
| 기존 계약 | 모든 기존 계약 (`docs/PHASE2_CONTRACT.md`–`docs/PHASE9_CONTRACT.md`) 은 frozen 이다. 이 문서는 그 본문 줄을 고치지 않는다. 바꿀 곳은 §14 "기존 계약 개정 목록" 에 적었고, 그 개정은 PO 가 이 PR 을 merge 한 뒤에만 효력이 있다. 지시서 §2 는 해당 계약의 구현 기록 절에 개정 표시 소절을 넣으라고 하고, 지시서 §10 은 M0 의 변경을 세 파일로 한정한다. 그래서 이 M0 PR 은 표시 소절을 넣지 않고, 각 개정을 구현하는 PR (단계 PR, P10-14 는 `claude/phase3-crop-rig`) 이 넣는다 (§14.3, **PO 확인**) |
| 임계값 | `thresholds_id = "phase10-m0"` (§5). 값은 모두 M0 에서 정했고 (근거는 §5 의 행마다: 대부분 합성 자료, 일부는 기하 추론·기존 코드 기본값·PO 상수), 현장 자료를 본 뒤 바꾸지 않는다 (지시서 §2; 사전 약속은 §5.2) |

**인용 규칙.**
* 저장소 파일은 repo root 기준 경로로 적는다 (`minegs/cli/ingest.py:606`, `tests/test_eval.py:224-228`,
  `docs/PHASE3_CONTRACT.md:371`). Phase 9 계약과 달리 `minegs/` 를 떼지 않는다 (**PO 확인**). 줄 번호는 모두 base
  `441b2f0` 기준이고, freeze 뒤에도 그대로 base 기준이다. `minegs/` 와 `tests/` 는 `80c8013` 과 `441b2f0` 사이에
  바뀌지 않았다 (`git diff 80c8013 441b2f0 -- minegs tests` 가 비어 있다) **[ran]**. 그래서 C0 감사가 `80c8013` 에서
  읽은 코드 줄은 base 에서도 같다. 문서 줄은 `441b2f0` 에서 다시 확인했다 **[read]**.
* 이 PR 이 다른 문서에 넣는 곳은 둘이다 (내용은 §14.2). 둘 다 base 의 어느 줄 **뒤**에 들어가는지로 적고, 줄 수 (= 그 뒤
  줄이 이 branch 에서 밀리는 수) 를 함께 적는다. 지우는 줄은 없다.
  * `docs/ARCHITECTURE.md` §14: Phase 10 항목 하나 (19 줄). base 534 행 (2026-12-16 Phase 9 항목의 끝) 뒤,
    535 행 "보류 — GLUEMAP" 앞.
  * `docs/ROADMAP.md`: Phase 10 상태 행 하나 (1 줄). base 35 행 (Phase 9 행) 뒤.

  그래서 이 branch 와 이 PR 의 merge 뒤 main 에서는 ARCHITECTURE 535 행과 ROADMAP 36 행부터 줄이 밀린다. 이 문서는 그 뒤의 줄
  (예: `docs/ROADMAP.md:168-170`) 도 base 번호로 인용한다. 그 줄은 `git show 441b2f0:<path>` 로 읽는다.
* 짧은 인용. 디렉터리 없는 파일 이름 (`run.py:166-170`) 은 같은 표 행이나 같은 절에서 앞서 적은 전체 경로를 가리킨다.
  그 범위에 같은 이름의 다른 파일이 있으면 짧게 쓰지 않는다. 파일 이름 없는 `:N` 은 같은 행에서 바로 앞에 적은
  파일이다 (표 밖에서는 같은 문단).
* 저장소 밖 파일의 줄 인용은 같은 행이나 문장에 출처와 판을 적거나, 판이 정해진 접두사 (`colmap:`, `gsplat:`) 를
  붙인다. 줄 번호는 그 판 기준이다. 쓰인 출처는 `/root/venv-minegs` 의 torch `2.15.0+cu132` site-packages
  (`torch/hub.py`), 감사용 scratch venv 의 torchvision 0.29.2, lpips 0.1.4 wheel (`lpips/lpips.py`), colmap/colmap tag
  `4.0.0` (`8bac7b9`) 소스 (`colmap:` 접두사), gsplat tag `v1.5.3` 소스 (`gsplat:` 접두사;
  `gsplat/cuda/csrc/RasterizeToPixels3DGSFwd.cu`, `examples/simple_trainer.py`) 다.
* 지시서는 "지시서 §N" 으로 인용한다. 그 §N 은 지시서의 절 번호이고 이 문서의 절 번호와 다르다. C0 감사 항목 A1–A9,
  PO 결정 P10-1–P10-13, STOP 조건 S0–S8 은 지시서 §3 의 번호다. P10-14–P10-30 은 이 계약이 매긴 번호다 (§13.2).
* "probe" 는 저장소를 바꾸지 않은 실행이다. probe 와 감사 노트는 저장소 밖 scratch 에 있고 commit 하지 않는다
  (지시서 §2). 이 문서는 probe 를 기본 이름으로만 적는다 (예: `probe_triang`). 거기서 나온 사실을 여기 옮겨
  적었으므로 이 계약은 노트 없이도 선다. probe 목록은 §15 다.

**검증 표시** (모든 증거 행 끝에 붙인다).
* **[read]** 파일을 그 commit 이나 tag 에서 읽었다.
* **[ran]** 저장소 밖 scratch 에서 실행해 결과를 봤다.
* **[web]** 외부 문서 (공식 문서 또는 그 밖의 공개 페이지) 를 server-side 검색이나 fetch 로 확인했다 (지시서 §2).
  행은 어느 쪽인지 적는다.
* **[inferred]** 위 증거에서 추론했다. 실행하지도 확인하지도 않았다.

**해석 표시.** 지시서도 번호 붙은 P10 결정도 정하지 않은 것을 이 문서가 해석한 곳에는 **PO 확인** 을 붙였다. 모두 §13.5
에 모았고, PO 는 2026-12-17 에 그 해석 1–12 를 승인했다. 그래서 이 표시는 PO 가 승인한 해석의 자리를 가리킨다. 번호 결정
(§13.1 의 P10-1–P10-13, §13.2 의 P10-14–P10-30) 은 PO 가 2026-12-17 에 정했고, 각 표의 "결정 (2026-12-17)" 열이 계약이다
(§13). 번호 결정에 딸린 규칙에는 **PO 확인** 을 따로 붙이지 않는다. 그 규칙은 그 결정이 정하기 때문이다.

## 0. 시작 기록 (2026-12-16)

| 항목 | 값 |
|---|---|
| base | `main @ 441b2f0` (GitHub PR #31 "Phase 9 C0" 의 squash merge, parent `928a0a2`). 지시서 §0 의 기준 상태 (main `359c388` 과 열린 PR #31·#33·#34) 뒤에 PO 가 #33 (`80c8013`), #34 (`928a0a2`), #31 (`441b2f0`) 을 이 순서로 merge 했다 **[ran]** (`git log`) |
| branch | `claude/phase10-v0`, base 와 같은 commit 에서 시작했다 |
| 테스트 수 | base 의 collect 결과는 1917 이다 (`-m "not viz"` 1891, `-m viz` 26; `/root/venv-minegs`, viser 설치됨) **[ran]**. 이 PR 은 코드와 테스트를 바꾸지 않는다 |
| main CI | `441b2f0` 의 check run 다섯 (dockerfiles, test (3.10), test (3.11), test (3.12), viz) 이 모두 success 다 **[ran]** (GitHub check-runs API) |
| Python | `/root/venv-minegs`: Python 3.11.18, numpy 2.4.6, viser 1.1.1, torch `2.15.0+cu132`. GPU 가 없고 `torch.cuda.is_available()` 는 False 다 **[ran]** |
| OpenCV | repo venv 에 cv2 가 없다 (`ModuleNotFoundError`) **[ran]**. minegs·tests 에 cv2 import 와 AprilTag·ArUco 코드가 없다. `opencv-python-headless>=4.9` 는 `video` extra 에만 있고 (`pyproject.toml:41`), CI core job 이 설치하는 extras 는 `.[dev,e57,export]` 뿐이다 (`.github/workflows/ci.yml:30`; CPU torch 는 `:34` 에서 따로 설치) **[read]** |
| 감사용 scratch venv | 제품 환경이 아니다. opencv-python-headless 5.1.0.95 + numpy 2.4.6 (새 venv 에 `>=4.9` 를 설치하면 풀리는 판), 4.11.0.86 + numpy 1.26.4 (`numpy<2` 에서 풀리는 판), 4.9.0.80 + numpy 1.26.4 (C0 감사 A4), 4.11.0.86 + numpy 2.4.6 (M0 설계 검토의 pip dry-run 과 import·검출) **[ran]**. pupil-apriltags 1.0.4.post11 (A4, id·모서리 순서 비교만) **[ran]**. pycolmap 4.0.0·4.0.4 CPU (A3) **[ran]**. torchvision 0.29.2 와 lpips 0.1.4 (`--no-deps`, torch 는 repo venv 의 것; A9) **[ran]** |
| ffmpeg·COLMAP | `/usr/bin/ffmpeg` 6.1.1 (apt `6.1.1-3ubuntu5`) 이 있다. COLMAP 은 PATH 에 없다 **[ran]**. 실제 COLMAP 4.0.4 실행은 Phase 9 V1 이 CI 에 들인다 (§1.4) |
| GPU·Windows | 둘 다 없다. 실제 gsplat 렌더 (M4) 와 WSL2·Windows 동작은 이 세션에서 확인할 수 없다. 실행 기준은 WSL2 Ubuntu 22.04 (`docs/GATES.md` §11) 이고 native Windows 는 NOT VERIFIED 다 (§10.3) |
| network | pypi.org 에는 접속된다 (A4·A9; 2026-12-16 다시 확인) **[ran]**. A4 는 AprilRobotics 공식 태그 PNG 를 raw.githubusercontent.com 에서 받았다 **[ran]**. download.pytorch.org 와 huggingface.co 는 이 세션에서 열리지 않는다 (A9: download.pytorch.org 는 proxy 403, huggingface.co 는 이름 풀이 실패; 2026-12-16 다시 확인: 둘 다 proxy 403) **[ran]**. 그래서 LPIPS backbone 의 전체 sha256 은 **[web]** (공개 페이지, 공식 문서 아님) 뿐이다 (§2.9 #14, P10-16, §13.4) |

시작 성숙도 (이 문서는 바꾸지 않는다).
* 어느 Phase 도 실데이터로 실행된 기록이 없다 (지시서 §0).
* Phase 3 은 implemented and structurally tested 이고 미검증이다. 실제 COLMAP·GPU·렌더러·실측 영상은 한 번도 실행되지
  않았다 (`docs/ROADMAP.md:29`).
* Phase 9 는 계약 frozen (C0), NOT IMPLEMENTED 다. 코드·테스트가 없고 실제 ffmpeg·COLMAP 실행도 없다
  (`docs/ROADMAP.md:35`).
* O-18 (reference 자리) 은 Phase 9 계약 §5.1 2b 와 §14 R20 에 결정됐지만 (`docs/PHASE9_CONTRACT.md:849-886`, `:2003`)
  코드에는 없다. 그 계약의 상태 줄은 "DECIDED (§5.1 2b, R20); NOT IMPLEMENTED (V1, V-T62·V-T63)" 다 (`:1772`) **[read]**.
  `git diff 80c8013 441b2f0 -- minegs tests` 는 비어 있다 **[ran]**. C0 감사 A8 은 base 와 같은 코드에서
  `eval geometry --diagnostic` 과 `register_sfm` 이 `SFM_INTERNAL` reference 와 opacity 를 가진 `UNKNOWN` reference 를
  받는 것을 봤다 **[ran]** (§2.8).
* Phase 10 의 계약·코드·테스트는 base 에 없다. 이 PR 뒤의 상태는 ROADMAP 의 Phase 10 행 (§14.2) 이 적는다.

PO 지시 (2026-12-16): 이 M0 PR 다음 작업은 Phase 9 V1 이다. 지시서 §1 의 권장 순서는 "Phase 9 V1 → Phase 10 M0·M1"
이었고, 그 순서는 PO 가 정한다 (지시서 §1). PO 결정 (2026-12-17) 으로 그 사이에 `claude/phase3-crop-rig` (P10-14) 가
들어갔다 (§1.5, §13).

## 1. 목적·범위·비범위·선행 조건·단계

### 1.1 목적

Phase 10 은 지하연구시설 약 70 m 갱도를 Matterport Pro3 (E57), XGRIDS K2, Ricoh Theta, iPhone 네 센서로 찍어 만든
3DGS 를 **한 좌표계, 같은 구간, 같은 검사 사진**으로 비교하는 도구를 만든다. 도구는 숫자와 그 불확실성을 내고, 어느
센서가 낫다는 판정은 사람이 한다 (지시서 §0). 도구의 출력과 리포트는 판정 문구 없이 숫자, 범위, 표본 수, 영역만
쓴다 (지시서 §2). 센서 비교의 결론은 G2 에서 PO 가 낸다 (§10.1).

| 센서 | base 에 있는 경로 | Phase 10 이 더하는 것 |
|---|---|---|
| Matterport Pro3 (E57) | Phase 2: `ingest e57` → dataset → train. frame 은 0C dataset 이 선언한 `TLS_GLOBAL` 이다 | 이 site 의 기준 frame 과 조밀 reference (P10-2, P10-6: `site datum-check`, `site reference-cloud`), E57 pinhole face 에서의 태그 삼각측량 (`--e57-dataset`, P10-28), 비교 행 |
| Ricoh Theta (360 영상·스틸) | Phase 3: `ingest video frameset --kind video360` → `ingest video sfm` → `eval register` → `dataset from-sfm` → train. `video360` 은 파노라마 디렉터리도 받는다 (`minegs/cli/ingest.py:532-541`; D25) | 태그 CSV (M1a), crop 이름·rig 개정 (P10-14, `claude/phase3-crop-rig`), 360 스틸 규칙 `image360_set` (M5, P10-23) |
| iPhone (영상·사진) | Phase 3: `--kind video` 또는 `image_set`, 그 뒤 같은 경로 | 태그 CSV (M1a). 별도 카메라가 없으면 검사 사진도 iPhone 으로 따로 찍는다 (P10-8) |
| XGRIDS K2 | 없음 | 파일 감사 (A7, 자료 대기) 뒤 결정한 범위만 (M2, P10-9) |

센서 공통으로 비어 있는 곳 (지시서 §0) 과 이 계약이 채우는 자리.
* **비교 도구.** `eval compare-paths` 는 두 경로 (TLS 보조 대 영상 전용) 만 비교한다 (`minegs/cli/eval_cmd.py:919`).
  네 센서를 한 표에 놓는 명령이 없다. → `eval compare-sensors` (M3, §6.14).
* **태그 검출.** minegs·tests 에 AprilTag·ArUco 코드와 cv2 import 가 없다 **[read]**. `eval register` 는 양쪽
  `id,x,y,z` CSV 를 사람이 만들어 준다고 가정한다 (`minegs/eval/register/initial_alignment.py:17-25`). →
  `ingest tags detect`·`ingest tags triangulate` (M1a; `--e57-dataset` 은 M1b; P10-3, P10-4).
* **기준 좌표계.** `--targets-tls` 는 도움말에서 `TLS_GLOBAL` 좌표를 요구하지만 frame 을 검사하지 않는다
  (`minegs/cli/eval_cmd.py:152-153`, `minegs/eval/register/initial_alignment.py:17-25`) **[read]**. 측량 좌표를 넣을 자리가
  정해져 있지 않다. → DatumRecord (P10-2 (iii), §6.9) 와 CSV 의 frame 열 (P10-19).
* **공통 검사 사진 지표.** PSNR·SSIM·LPIPS 계산은 있다 (`minegs/eval/render/metrics.py`). 그러나 센서마다 자기 holdout
  으로만 재므로 센서끼리 비교할 수 없다. → `site check-photos`·`eval compare-views` (M4, §6.16–§6.17).
* **기준점 배치 검사.** 70 m 갱도에 태그가 거의 한 줄로 놓이면 갱도 축 둘레 회전이 정해지지 않는다. 이것을 잡는 검사가
  없다. → `site datum-check` 의 배치 규칙 (P10-5, D4).
* **열린 누수 O-18.** reference 자리가 `SFM_INTERNAL` 이나 frame 없는 3DGS PLY 를 받는다. Phase 10 은 reference 점군을
  많이 쓰므로 M3 전에 코드에서 닫혀 있어야 한다 (§1.4, §13.3 S8).

### 1.2 범위

지시서 §1 의 범위 일곱 항목이다. 이 계약이 지시서와 다르게 정한 곳은 §4 에 있다.
1. M0 계약: C0 감사 (§2), 레코드 (§6), PO 결정 (§13.1, §13.2), STOP 조건 (§13.3). 문서만.
2. M1 AprilTag: 이미지와 카메라 자세에서 태그의 3D 좌표 CSV 를 만들고 (§6.4, §6.5), 기준점 배치가 퇴화했는지 검사한다
   (`site datum-check`, §6.9). 정합·datum·검사의 점은 태그 중심 `.ctr` 이고 모서리는 진단과 PnP 에 쓴다 (P10-3, D3).
3. M2 K2: 파일 형식 감사 (A7) 뒤, 결정된 범위만 가져온다 (P10-9, §6.12).
4. M3 N-way 기하 비교: 검사 태그, 줄자 거리, 단면, 표면 편차, 커버리지 (`eval compare-sensors`, §6.14).
5. M4 공통 검사 사진 렌더 비교: 학습에 쓰지 않은 사진의 자세를 태그로 구하고, 각 센서 모델을 그 자세에서 렌더해
   비교한다 (§6.15–§6.17).
6. M5 Theta 360 스틸 입력 (`image360_set`, §6.18) 과 런처의 "현장 프로젝트" 화면.
7. M6 마감: 현장 runbook (`docs/PHASE10_ACCEPTANCE.md`), G1 기록, 성숙도 (§10.3, §10.4).

### 1.3 비범위

지시서 §1 의 비범위:
* 도구가 센서 순위나 "가장 정확한 센서" 같은 판정 문구를 내는 것. 비교 리포트 (md·csv) 는 센서를 `site.yaml` 에
  적힌 순서로 나열하고, 값으로 정렬하거나 강조하지 않는다 (지시서 §6, P10-T121). 순위 문구는 `wording.RANKING` 이
  모든 Phase 10 출력에서 막는다 (P10-22, AD-25 §3.25, §11).
* K2 제조사 독자 포맷 (`.lcc` 등) 의 역공학. 표준 형식 (LAS·LAZ·PLY·E57, 표준 3DGS PLY) 만 다룬다. 독자 포맷뿐이면
  STOP S3 이다.
* K2 원시 이미지로 우리 3DGS 를 새로 학습하는 것. 감사 결과가 쉬워 보여도 Phase 11 로 넘긴다 (P10-9 (c)).
* native Windows 실행. 실행 기준은 WSL2 Ubuntu 22.04 다 (Phase 9 #2 (d); `docs/GATES.md` §11). native Windows 는
  NOT VERIFIED 로 적는다 (§10.3).
* Phase 7 변화 탐지와의 결합, 새 학습 알고리즘, Matterport 클라우드 API.
* 토탈스테이션 측량 작업 자체. 도구는 측량 결과 CSV 를 받기만 한다 (§6.6).

지시서의 다른 절에서 오는 비범위:
* 실데이터 (E57, 이미지, 영상, 점군, K2 파일, 측량 좌표 CSV) 를 commit 하는 것. 테스트 fixture 는 합성만 쓰고, 예시에도
  실좌표를 쓰지 않는다 (지시서 §2).
* Phase 9 시각용 결과 (`visual/<id>/`) 를 비교에 넣는 것 (지시서 §2).
* 태그로 K2 의 드리프트를 보정하는 것. 드리프트는 chainage 순 잔차로 보이게만 한다 (지시서 §5).

이 계약이 바꾸지 않고 남기는 기존 동작과 약점 (§13.4, §14.1):
* `load_targets_csv` 의 약점 (중복 id 의 마지막 값, NaN 수용, 따옴표 없는 소수 쉼표 행의 조용한 열 밀림, KeyError 로
  exit 1) 은 Phase 10 밖의 `eval register` 사용자에게 남는다. Phase 10 은 그것에 기대지 않는다. PO 결정 (2026-12-17)
  으로 GitHub issue #36 을 열었다.
* 기존 `eval render --lpips` 의 가중치 pin 검사 (기존 명령의 동작 변경) 는 미룬다.
* `compare_paths` 의 경로 사이 grid 빈 곳 (다른 축 sha, 다른 reference, 밀린 station) 은 기존 Phase 3 약점이다. PO 결정
  (2026-12-17) 으로 GitHub issue #37 을 열었다.
* Phase 3 §7 의 정합 임계값 (`docs/PHASE3_CONTRACT.md:474-478`). P10-17 (a) 로 정해졌으므로 고치지 않는다 (§14.1).

### 1.4 선행 조건

지시서 §1 의 선행 조건과 2026-12-16 의 상태다. `claude/phase3-crop-rig` 행은 지시서 §1 밖이고 PO 결정 (2026-12-17) 이다.

| 선행 조건 (지시서 §1) | 지금 상태 | 막는 단계 |
|---|---|---|
| Phase 9 PR #33 → #34 → #31 순서로 merge | 끝났다: #33 `80c8013`, #34 `928a0a2`, #31 `441b2f0` **[ran]** (`git log`) | 없음 |
| Phase 9 #31 의 O-18 결정. M3 시작 전에 코드까지 닫힘 | 결정됐다 (`docs/PHASE9_CONTRACT.md:849-886` §5.1 2b, `:2003` R20). 코드에는 없다: 상태 줄은 "NOT IMPLEMENTED (V1, V-T62·V-T63)" 이고 (`:1772`), base 의 `eval geometry` 는 `--diagnostic` 에서 note 만 남기며 (`minegs/eval/geometry/evaluate.py:197-213`), `register_sfm` 은 reference 의 frame 을 보지 않는다 (`minegs/eval/register/run.py:166-170`) **[read]** | M3 (STOP S8, §13.3). P10-T81 이 CI 에서 강제한다 (§9). M0·M1 은 막지 않는다 |
| `claude/phase3-crop-rig` (P10-14) merge | 아직이다. M0 merge 뒤, Phase 9 V1 merge 전에 merge 한다 (§1.5) | M1a (G1-M1a-360-real 이 새 crop 이름을 쓴다, §10.2). Phase 9 V1 도 이것 뒤에 merge 한다 (PO 결정 2026-12-17) |
| Phase 9 V1 merge | 아직이다. V1 은 시각용 학습 문, O-18 의 reference 자리 거부 (R20), CI `visual-real` job (COLMAP 4.0.4) 을 넣는다 (`docs/PHASE9_CONTRACT.md:1825`). V1 은 `claude/phase3-crop-rig` 뒤에 merge 되고, 그 `visual-real` job 은 새 crop 이름으로 돈다 (PO 결정 2026-12-17) | M1a·M4 (그 CI 의 실제 ffmpeg·COLMAP 4.0.4 실행에 기댄다, 지시서 §1; M1a 의 G1-M1a-360-real, §10.2), M3 (O-18 코드), M5 의 `image360_set` (Phase 9 §5.5 의 JPEG 투영 증거 판독, `docs/PHASE9_CONTRACT.md:1079`; P10-23) |
| PO 가 K2 내보내기 한 벌의 파일 목록을 준다 | 아직 없다. A7 은 자료 대기다 (§2.7). STOP S3 은 열려 있다 (§13.3) | M2 |
| Phase 9 V3 (런처) merge | 아직이다 (`docs/PHASE9_CONTRACT.md:1827`) | M5 의 GUI 화면 |

PO 지시 (2026-12-16) 와 PO 결정 (2026-12-17) 에 따라 이 M0 PR 다음은 `claude/phase3-crop-rig` (P10-14) 이고, 그다음이
Phase 9 V1 이다 (§0, §1.5).

### 1.5 단계 M0–M6

브랜치는 `claude/phase10-<단계>` 이다 (M1a 는 `claude/phase10-m1a`, M1b 는 `claude/phase10-m1b`). 예외는 P10-14 의
`claude/phase3-crop-rig` 하나다 (PO 결정 2026-12-17). 구현 작업은 그 브랜치에만 push 하고, merge, main push, force push,
tag 는 하지 않는다. merge 는 PO 가 한다 (지시서 §2). 명령은 §7.1, negative test 는 §9, G1 은 §10.2 다.

| 단계 | 산출물 | 브랜치 | 선행 | negative tests | G1 (§10.2) | 이 계약의 해당 절 |
|---|---|---|---|---|---|---|
| M0 | 이 문서, `docs/ARCHITECTURE.md` §14 항목 하나, `docs/ROADMAP.md` 상태 행 하나 (§14.2). 코드 없음 | `claude/phase10-v0` | Phase 9 #33 → #34 → #31 merge (끝남) | 없음 | 없음 | 전체 |
| crop-rig (P10-14) | Phase 3 개정 P10-14 (b): 360 crop 이름 `<view>/<view>_<stem>.png` (`minegs/ingest/video/build.py:287`), rig `image_prefix` `<view>/<view>_` (`minegs/ingest/video/rig.py:90`, legacy 기본 `rig.py:34`), `minegs/ingest/common/equirect.py:1-6` docstring, 이름 있는 테스트 변경 (`tests/video_survey.py:186-188`, `tests/test_phase3_gate.py:433`; S6), Phase 3 §17 의 개정 표시 소절과 Phase 9 §12 의 #13·O-6 닫힘 표시 (§14.3). Phase 10 명령은 없다 | `claude/phase3-crop-rig` | M0 merge. Phase 9 V1 보다 먼저 merge 한다 (PO 결정 2026-12-17). 그래서 V1 의 `visual-real` job 은 새 crop 이름으로 돈다 | P10-T21 | 없음 (실제 COLMAP 에서의 rig frame 크기는 M1a 의 G1-M1a-360-real 이 본다) | §2.3, §13.2 P10-14, §14.1 의 crop-rig 행, §14.3 의 Phase 3 행과 Phase 9 #13·O-6 행 |
| M1a | 명령: `site validate`, `ingest tags detect` (Phase 3 frameset 과 0C e57_pinhole dataset), `ingest tags triangulate --sfm`, `site tag-sheet`, `site datum-check`, `eval register` 의 추가 거부 (P10-19, 아래 문단). 그 밖: `minegs/core/publish.py`, `minegs/viz/wording.py` 의 `RANKING`·`ranking_violations()` (P10-22; 단계 PR 마다 자기 명령에 P10-T120 을 건다), `tags` extra 와 CI core job, G1-M1a-360-real 의 별도 CPU job, datum 의 SE3 fit·배치·반사 검사 라이브러리, datum-check 가 소비하는 E57 쪽 TagSetRecord (frame TLS_GLOBAL) 와 ReferenceCloudRecord 의 모델과 소비 쪽 검증 (생산 명령은 M1b), `docs/PHASE10_ACCEPTANCE.md` 의 10 m 파일럿 runbook 항목 (지시서 §4 완료 조건) | `claude/phase10-m1a` | M0 merge, `claude/phase3-crop-rig` merge, Phase 9 V1 merge | P10-T1–P10-T20, P10-T22, P10-T23, P10-T26–P10-T50, P10-T52, P10-T57 | G1-M1a-geom, G1-M1a-img, G1-M1a-px, G1-M1a-datum, G1-M1a-layout, G1-M1a-360-real | §6.1–§6.7, §6.9, §6.11 의 SE3 fit (§6.4 의 TLS_GLOBAL 쪽과 §6.8 은 모델과 소비 쪽 검증), §7.1 M1a 행, §8.2 (E57 자세 출처 항목 밖), §8.3, §8.4 의 P10-19 항목, §14.1 M1a 행 |
| M1b | 명령: `ingest tags triangulate --e57-dataset`, `site reference-cloud`, `site register-check`. 그 밖: register-check 라이브러리 (M3·M4 가 부른다), `docs/PHASE10_ACCEPTANCE.md` 의 E57 자세 출처·reference cloud·정합 runbook 항목 (AC-9, AC-11) | `claude/phase10-m1b` | M1a merge. E57 경로를 고정하기 전에 PO 가 실제 Matterport E57 에 `ingest e57 inventory`·`pano-map` 을 돌린다 (§13.4, AC-9) | P10-T24, P10-T25, P10-T51, P10-T53–P10-T56, P10-T58–P10-T62 | G1-M1b-register, G1-M1b-mirror | §6.4·§6.5 의 TLS_GLOBAL 생산, §6.8, §6.10, §7.1 M1b 행, §8.2 의 E57 자세 출처 항목, §8.4 의 register-check 항목 |
| M2 | 1단계 (코드 없음): `docs/PHASE10_K2_AUDIT.md`. 2단계 (P10-9 가 정한 범위만): `ingest k2 cloud`, `ingest k2 register`, 조건부 `k2` extra (P10-12) | `claude/phase10-m2` | PO 의 K2 파일 목록 (A7), P10-9 결정 | P10-T63–P10-T68 | G1-M2 (A7·P10-9 뒤에만 씀) | §6.7, §6.11, §6.12, §7.1 M2 행, §14.1 M2 행 |
| M3 | 명령: `eval compare-sensors` (`wording.RANKING` 은 M1a 가 더한다) | `claude/phase10-m3` | M1, O-18 코드 (Phase 9 V1, S8) | P10-T69–P10-T84 | G1-M3 장면, S_scale, S_sim3_scale, S_rigid, S_local, S_noise, S_hole, 구조 | §6.13, §6.14, §7.1 M3 행 (M3 에는 §14.1 개정이 없다) |
| M4 | 명령: `site calibrate`, `site check-photos`, `eval compare-views`, `eval lpips-weights verify`. 그 밖: `views` extra, `metrics.py` 의 마스크·색 보정 함수 | `claude/phase10-m4` | M1, Phase 9 V1. LPIPS backbone 의 전체 sha256 은 M4 PR 의 merge 전에 한 번 실측하고, TH39 와 다르면 M4 는 멈추고 보고한다 (§2.9, **PO 확인**). 실측될 때까지 LPIPS 는 사유와 함께 생략된다 (P10-16) | P10-T85–P10-T107 | G1-M4 PnP, 알려진 교란, 색, 마스크, 분리, 규약, LPIPS, 렌더러 | §6.15–§6.17, §7.1 M4 행, §14.1 M4 행 |
| M5 | 명령: `ingest video frameset --kind image360_set` (FrameSetRecord 1.1), `minegs gui --site` 의 현장 프로젝트 탭 (Phase 9 §15.1 허용 목록 L7–L17) | `claude/phase10-m5` | Phase 9 V1 (JPEG 투영 증거 판독기), Phase 9 V3 (GUI 화면) | P10-T108–P10-T116 | G1-M5, G1-M5 GUI | §6.18, §7.1 M5 행, §14.1 M5 행 |
| M6 | `docs/PHASE10_ACCEPTANCE.md` 마감 (PO 현장 runbook, 성숙도 표), ROADMAP·ARCHITECTURE 기록 (지시서 §9) | `claude/phase10-m6` | M1–M5 | 없음 | 모든 G1 의 기록 | §10.1, §10.3, §10.4, §11 |

M1 은 M1a 와 M1b 로 나눈다 (PO 결정 2026-12-17, §13). 이 문서에서 접미사 없는 M1 (M1–M6, M0·M1 같은 범위 표기 포함) 은
M1a 와 M1b 둘 다를 가리킨다. 예외는 §13.1·§13.2 의 "선택지"·"추천" 열이다: 나누기 전 초안의 기록이라 그 M1 은 나누기
전의 M1 이다. P10-14 (360 crop 이름·rig) 는 M1 이 아니라 Phase 9 V1 직전의 별도 PR `claude/phase3-crop-rig` 가 구현한다.
P10-19 는 M1a 에 둔다 (S1, §13.3; PO 결정 2026-12-17). M1a 의 `--sfm` 이 `targets_SFM_INTERNAL.csv` 를 쓰고, P10-19 가
그것을 `--targets-tls` 에서 거부하기 때문이다. PO 의 첫 말은 P10-19 를 M1b 에 적었고, 이 S1 경로를 보고받은 PO 가 같은
날 P10-19 와 P10-T52 만 M1a 로 옮겼다 (§13 머리말). M1a 의 `site datum-check` 는 E57 쪽 태그 (M1b 의 `ingest tags
triangulate --e57-dataset` 이 만드는 frame TLS_GLOBAL 의 TagSetRecord, 또는 사람이 M1b 의 reference cloud 에서 찍은
picked CSV) 와 ReferenceCloudRecord (M1b) 를 소비한다. 그 레코드의 모델과 소비 쪽 검증은 M1a 에 있고, M1a 의 테스트는 그
입력을 합성 fixture 로 만든다. 생산 명령과 실데이터의 통과 경로는 M1b 다. 실데이터에서 TagSetRecord 나
ReferenceCloudRecord 를 손으로 만들어 datum-check 를 통과시키지 않는다 (지시서 §2).

공통 negative test P10-T117–P10-T124 (write-once, RANKING, 센서 순서, NaN, 레코드의 성숙도 필드, 종료 코드) 는 단계
하나에 묶이지 않는다. 각 단계 PR 이 그 단계에서 더한 명령에 대해 넣는다 (**PO 확인**). G1 의 허용 문구는 "G1: 합성
테스트 통과, 실데이터 미실행" 뿐이고, 허용치는 M0 값이며 M1–M5 PR 이 바꾸지 않는다 (§10.2).

**권장 순서.** 지시서 §1 의 순서는 "Phase 9 V1 → Phase 10 M0·M1 → 현장 파일럿 (10 m) → Phase 9 V2–V4 와 Phase 10 M3·M4 →
M2 (K2 자료 도착 후) → M5 → M6" 이다. 현장 일정이 Phase 9 V2–V4 보다 늦으면 Phase 9 를 먼저 끝내도 된다. 이 순서는 PO 가
정한다. PO 는 2026-12-16 에 M0 을 Phase 9 V1 보다 먼저 하게 했고 (§0), 2026-12-17 에 P10-14 를 V1 직전의 별도 PR 로
옮기고 M1 을 M1a·M1b 로 나눴다 (§13). 그래서 앞쪽 순서는 Phase 10 M0 → `claude/phase3-crop-rig` → Phase 9 V1 → Phase 10
M1a → 현장 파일럿 (10 m, H1) 이다. M1b 는 M1a 뒤이고, 파일럿과의 앞뒤는 정하지 않았다 (M1b 의 E57 경로는 AC-9 를
기다린다).
* 현장 파일럿 전에 M0·M1a 가 끝나야 한다. 태그 검출이 파일럿에서 실제로 되는지 확인해야 본 촬영의 태그 배치를 바꿀 수
  있기 때문이다 (지시서 §1: 파일럿의 목적은 센서별 태그 검출이다). 파일럿에는 M1a 만 필요하다 (PO 결정 2026-12-17).
* 파일럿 (H1, §10.1) 에서 센서마다 태그가 검출되는지 확인한 뒤에 본 촬영과 M3·M4 로 넘어간다 (지시서 §1). M3·M4 는 M1b
  도 필요하다 (register-check 라이브러리, reference cloud, E57 쪽 태그).
* M1a 만 있는 파일럿에서 `site datum-check` 는 통과 경로에 닿지 않는다. DatumRecord 가 E57 쪽 태그 (M1b 의
  `ingest tags triangulate --e57-dataset`, 또는 M1b 의 `site reference-cloud` 가 쓴 cloud 에 묶인 picked CSV) 와
  ReferenceCloudRecord (M1b) 를 묶기 때문이다 (§6.1 핀 순서, §6.9, §8.3). 그래서 그 파일럿의 `datum-check` H1 기록은
  빠진 핀에 대한 거부 (exit 2) 다. 통과 경로는 M1b 가 merge 된 뒤에 볼 수 있고, 그때도 태그가 9 장 이상 (통제 5, 검사 4,
  비평면) 이어야 한다 (§10.4 AC-2, §13.4).

### 1.6 지시서와 계약의 관계

* 지시서는 명령·레코드의 이름과 임계값 수치를 계약에 맡긴다: "레코드. 이름은 계약이 정한다" (지시서 §3), "명령 (이름은
  계약이 정한다)" (지시서 §4), P10-11 의 "수치는 A4 결과로 조정해 freeze" (지시서 §3). PO 가 이 PR 을 merge 하면 계약이
  freeze 된다 (지시서 §3).
* freeze 뒤에는 이 문서가 정본이고, 지시서는 순서·작업 방식·STOP 조건·보고 형식을 정한다. Phase 10 지시서는 이 관계를
  따로 적지 않았다. 이 읽기는 Phase 9 의 관계 (`docs/PHASE9_CONTRACT.md:10`) 를 잇는 해석이다 (**PO 확인**).
* 계약이 지시서와 다른 곳은 §4 의 표 (D1–D30) 와 §13.1·§13.2 의 "지시서와 다름" 열에 지시서 문장, 이 계약의 규칙,
  이유와 함께 모았다. D 행이 없는 것은 P10 결정의 그 열에 있다 (예: P10-4 의 tag36h11 하나, P10-13 의 셸 메타문자 경로
  읽기, P10-14, P10-23, P10-27). site.yaml 을 지시서 §2 의 `load_structured` 대신 전용 SafeLoader 로 읽는 것은 AD-27 이
  적는다. 지시서에 없던 결정은 §13.2 (P10-14–P10-30) 에 있다. 지시서 §10 의 "지시서의 추천과 다르면 이유를 적는다" 를
  따른 것이다. 지시서는 저장소 밖 문서라서 고치지 않는다. 다르게 정한 지시서 문장의 요약은 §14.1 의 마지막 행이다.
* 지시서의 임계값 제안과 이 계약의 값이 다른 곳은 D2, D4, D5, D19, D20 이다 (P10-11, §5). 더 엄격한 것: 교차각 5° → 20°,
  통제 ≥ 4 → ≥ 5, 배치 규칙 (s3/s1 하나 대신 셋과 덮음) (D2, D4, D5). 더 느슨한 것: 재투영 RMS 1.0 px → 4.0 mrad (f=600
  에서 2.4 px, f=2800 에서 11.2 px), PnP 태그 ≥ 4 → ≥ 3 (비평면·τ_mis 규칙과 함께), PnP RMS 2.0 px → 2.5 mrad (f=2900
  에서 7.3 px), 검사 사진의 판단 하한 사용 12 장 (지시서는 촬영 ≥ 20 만 정하고 제외 뒤 하한은 정하지 않았다; 촬영은
  여전히 ≥ 20) (D2, D19, D20). PO 는 2026-12-17 에 P10-11 을 추천대로 정했고, 더 느슨한 값 가운데 셋 (재투영 RMS 4.0
  mrad, PnP 태그 ≥ 3, 판단 하한 사용 12 장) 을 따로 짚어 승인했다. PnP RMS 2.5 mrad 는 P10-11 의 추천에 들어 있어 그
  결정으로 정해졌다. 모두 M0 에서 고정했고 근거는 §5 의 행마다다 (D20 의 "구간 ≥ 60 %" 는 합성 근거 없는 PO 상수,
  AD-31). 현장 자료를 본 뒤 바꾸지 않는다. freeze 뒤에는 지시서 §2 대로 임계값을 낮추지 않는다. 값은 새 합성 근거를 실은
  계약 개정으로만 바뀐다 (§5.2).
* 지시서의 금지는 그대로다: G2 나 사람 gate 를 PASS 로 적지 않는다. `--no-hash` 로 gate 를 돌리지 않는다. JSON 산출물을
  손으로 고쳐 gate 를 통과시키지 않는다 (지시서 §2). STOP 조건 (지시서 §3 S0–S8) 에 닿으면 멈추고 보고한다. M0 에서 닿은
  사실은 §13.3 이다.
* **도구는 순위를 매기지 않는다.** 지시서는 이것을 세 곳에서 말한다: 어느 센서가 낫다는 판정은 사람이 한다 (지시서
  §0), 비범위의 첫 항목 (지시서 §1), 도구 출력과 리포트의 순위 문구 금지 (지시서 §2). 이 계약은 그 규칙을 그대로 지키고
  구현만 바꾼다. 지시서는 순위어를 `wording.py` 의 FORBIDDEN 에 더하라고 했지만, 이 계약은 Phase 8 의 FORBIDDEN 을
  그대로 두고 별도 `RANKING` 패턴을 둔다 (D18, P10-22). 그 패턴은 지시서가 든 단어 일곱 ("best", "winner",
  "most accurate", "superior", "최고", "우수", "가장 정확") 을 모두 잡는다 (AD-25 §3.25, P10-T120) **[ran]**. 비교 리포트는
  센서를 `site.yaml` 에 적힌 순서로 나열한다 (지시서 §6, P10-T121). 센서 비교의 결론은 G2 에서 PO 가 낸다 (지시서 §9;
  이 문서 §10.1).

## 2. C0 reality audit

### 2.0 감사 방법

지시서 §3 의 C0 감사 항목 A1–A9 를 항목마다 따로 감사했다. 각 절은 지시서의 질문을 그대로 옮기고, 답, 증거 표,
결정과 STOP 에 주는 영향을 차례로 적는다. A7 (K2 파일) 은 PO 가 파일 목록을 줄 때까지 "자료 대기" 다 (지시서 §3 A7,
§10). M0 설계 검토에서 감사 주장을 다시 읽었고, 몇 개는 probe 를 더 돌려 확인했다. 그 결과도 같은 표에 넣었다. 감사
주장이 틀린 곳은 표에 고친 값으로 적고 §2.10 에 모았다.

* **기준 commit.** 이 절의 저장소 줄 번호는 모두 `441b2f0` (main, Phase 9 #33·#34·#31 merge 뒤) 기준이다. 감사는
  코드를 `80c8013` 에서 읽고 돌렸다. `git diff 80c8013 441b2f0 -- minegs tests` 가 비어 있으므로 (#34·#31 은 문서만
  바꿨다) 코드와 테스트 인용은 두 commit 에서 같다 **[ran]**. 문서 인용은 `441b2f0` 에서 다시 확인했다. 감사가 Phase 9
  계약을 `fee4846` 스냅샷의 줄로 인용한 곳은 `441b2f0` 의 줄로 바꿨다 (§2.10).
* **저장소 접근.** 저장소는 읽기 전용 checkout 으로만 읽었다. probe 는 저장소 밖 scratch 에서만 돌렸고 commit 하지
  않는다 (지시서 §10). 그 checkout 의 추적 파일은 바뀌지 않았다 (`git status` 가 비어 있다) **[ran]**. gitignore 된
  `__pycache__` 는 그 checkout 에 남아 있을 수 있다. 제품 코드는 쓰지 않았다 (S0, §13.3).
* **upstream 과 도구.** `colmap:` 은 colmap/colmap tag `4.0.0` (`8bac7b9`) 의 읽기 전용 clone 이고, `gsplat:` 은
  nerfstudio-project/gsplat tag `v1.5.3` 의 읽기 전용 clone 이다. pycolmap 4.0.0·4.0.4, opencv-python-headless
  4.9.0.80·4.11.0.86·5.1.0.95, lpips 0.1.4, torchvision 0.29.2 는 scratch venv 에 따로 설치했다. 저장소 venv
  (`/root/venv-minegs`) 의 torch 는 `2.15.0+cu132` 이고 GPU 는 없다. `torch/hub.py:N` 은 그 venv 의 site-packages 다.
  E57 표준의 필드는 공개 페이지인 libE57Format 저장소의 헤더로 읽었다 **[web]**.
* **근거 열.** 저장소 파일은 repo root 기준 `파일:줄` 로 적는다. probe 는 확장자 없는 이름을 backtick 으로 적는다 (예:
  `p5_register_e2e`). M0 설계 검토에서 돌린 probe 에는 "(M0 설계 검토)" 를 붙였다. probe 목록과 각 probe 가 잰 것은
  §15 에 있다. 표시 열은 머리말의 검증 표시 (**[read]**·**[ran]**·**[web]**·**[inferred]**) 를 따른다.
* **수치의 출처.** 모든 수치는 합성 장면에서 나왔다. 실데이터와 측량 좌표는 쓰지 않았다. 잡음 수준은 probe 마다 둔
  가정이고, 계약이 기대는 가정은 §5.2 의 envelope 에 모았다.

### 2.1 A1 기준 좌표계 (P10-1, P10-2)

> 지시서 §3: "A1 기준 좌표계: `eval register` 가 상대 좌표를 `TLS_GLOBAL` 로만 받는다 (`cli/eval_cmd.py:152-153`).
> 측량 좌표를 넣는 방법별 비용 (P10-2) 을 코드 줄로 적는다."

**답.** `eval register --basis known_target` 은 SfM 산출물 하나와 `id,x,y,z` CSV 두 개를 받는다. 두 CSV 에 공통인 id 로
RANSAC + Umeyama Sim(3) 를 맞추고, 결과를 `SFM_INTERNAL → TLS_GLOBAL` 로 고정된 `RegistrationRecord` 에 남긴다. TLS 쪽
CSV 에는 frame 표시가 없어 코드가 frame 을 확인할 수 없다. `TLS_GLOBAL` 은 help 문장에만 있다. 기록에는 그 CSV 의
이름·sha256·개수만 남고, 쓰인 id, RANSAC inlier, 타깃별 잔차, SfM 쪽 CSV 의 digest 는 남지 않는다. 검사 태그를 따로
떼어 두는 기능은 없다. 통제 CSV 에서 검사 id 를 빼는 것이 유일한 방법이고, 검사 오차는 register 밖에서 계산해야 한다.
기록된 잔차는 SfM 점과 reference 점군 사이의 거리이고, `min_correspondences` 는 타깃 수가 아니라 SfM 점 수와 비교된다.

측량 좌표를 넣는 방법은 Sim(3) 로 정합한 센서의 검사 태그 오차를 바꾸지 않는다. 같은 통제를 어떤 SE3 로 옮겨도 검사
태그 오차 차이는 9.0e-11 m 안이었다. 그래서 frame 선택은 숫자가 아니라 출처 기록과 코드 비용의 문제다. (i) 측량 좌표에
`TLS_GLOBAL` 이름만 붙이면 E57 과 2–10 cm 어긋나도 gate 를 통과하고 claim 이 허용된다. (ii) 새 frame `SITE_DATUM` 은
`Literal` 6 곳, frame 비교 18 줄 (패턴에 걸리는 22 줄 가운데), `TLS_GLOBAL` 을 쓰는 추적 minegs 파일 44 개를 건드리고, `TLS_GLOBAL` 만
받는 기존 거부를 넓혀야 하므로 S2 에 닿는다. (iii) 측량 좌표를 통제 태그로 SE3 정합해 E57 frame (= `TLS_GLOBAL`) 으로
옮기면 frame 체계와 기존 코드를 바꾸지 않고 새 레코드만 더한다. 감사는 지시서 추천 (iii) 에 동의했고, 조건으로 통제
태그만으로 맞추기, Sim(3) 스케일 기록, 측량 축 순서와 지상·투영 스케일의 선언, sha256 대조를 붙였다. P10-1 (b) 에서는
E57 에서 읽은 태그가 TLS 증거이므로 basis 가 `sim3_to_tls` 여야 한다. 지시서 §4 의 명령에는 필수 옵션 `--reference-ply`
가 빠져 있다.

**증거.**

| # | 사실 | 근거 (파일:줄 또는 probe) | 표시 |
|---|---|---|---|
| 1 | CLI 는 `eval register SFM_DIR OUT --basis known_target\|sim3_to_tls --targets <SfM frame CSV> --targets-tls <CSV>` 다. 선택 옵션은 `--target-ranges-m`, `--icp-target-ply`, `--icp-ranges-m`, `--icp-whole-reference`, `--reference-ply`, `--icp-max-dist-m`, `--icp-iters`, gate 임계값 셋, `--overwrite` 다. 어느 옵션도 CSV 의 frame 을 말하지 않고, 태그를 떼어 두는 옵션도 없다. `TLS_GLOBAL` 은 help 문장에만 있다 | `minegs/cli/eval_cmd.py:143-170`, `:152-153` | **[read]** |
| 2 | `load_targets_csv` 는 `read_user_text` (utf-8-sig, BOM 허용, cp949 는 ContractError) 뒤 `csv.DictReader` 로 소문자 머리줄 `id,x,y,z` 를 읽는다. 같은 id 는 마지막 행이 조용히 남고, `nan`·`inf` 를 받고, 추가 열 (`sigma_m`, `frame`) 은 무시한다. z 열 없음·`;` 구분자·대문자 머리줄은 KeyError, 따옴표 안의 `"1,5"` 나 빈 값은 ValueError 다. KeyError·ValueError 는 MinegsError 가 아니므로 CLI 는 traceback 과 exit 1 로 끝난다. 따옴표 없는 소수 쉼표 행 (`T1,1,5,2,3`) 은 오류 없이 열이 밀려 T1 = (1, 5, 2) 로 읽힌다. 한국어·공백 경로는 된다 | `minegs/eval/register/initial_alignment.py:17-25`; `minegs/cli/_common.py:33-55`; `p1_csv`, `p_csv`; 따옴표 없는 행은 M0 설계 검토에서 다시 실행 | **[ran]** |
| 3 | `match_by_id` 는 두 CSV 에 공통인 id 만 남기고 나머지를 말없이 버린다. 공통 id 가 3 개 미만이면 ContractError 다 | `minegs/eval/register/initial_alignment.py:28-34`; `p1_csv` | **[ran]** |
| 4 | fit 은 언제나 Sim(3) 다: `align_correspondences(with_scale=True, inlier_m=0.1)`, seed 0. inlier 거리 0.1 m 는 CLI 에 없는 상수다. 대응이 4 개 이하면 RANSAC 없이 Umeyama 하나다. inlier mask 는 버려지고 fallback 여부만 남는다. NaN 행은 outlier 로 조용히 빠진다 (inliers `[1,1,1,0,1,1,1,1]`, fallback False) | `minegs/eval/register/run.py:104-106`; `minegs/eval/register/initial_alignment.py:57-58`; `p6_nan` | **[ran]** |
| 5 | `RegistrationRecord` 는 `source_frame: Literal["SFM_INTERNAL"]`, `target_frame: Literal["TLS_GLOBAL"]` 이다. `initial_support` 는 kind, `--targets-tls` 의 파일 이름·sha256, `n_points` (= 공통 id 수, RANSAC 이 뺀 것 포함), `ranges_m`, note 만 갖는다. known_target 이면 ranges 는 None 이고 note 는 "independent survey control; not TLS geometry" 다. SfM 쪽 CSV 는 해시되지 않고, id·타깃별 잔차·inlier 는 기록되지 않는다 | `minegs/eval/register/models.py:104-116`; `minegs/eval/register/run.py:108-121`; `p5_register_e2e` | **[ran]** |
| 6 | 기록된 잔차는 SfM sparse 점 (최대 50 만 개 표본) 을 T 로 옮긴 뒤 reference 까지 잰 최근접 거리다. rmse 는 `icp_max_dist_m/5` = 0.1 m 아래의 inlier 에서만, median·p90 은 모든 점에서 잰다. `n_source` 는 SfM 점 수다. 타깃 위치에서는 아무것도 재지 않는다. `--reference-ply` (또는 ICP target) 가 없으면 ContractError 다 | `minegs/eval/register/diagnostics.py:38-62`; `minegs/eval/register/run.py:166-185` | **[read]** |
| 7 | `min_correspondences` 는 타깃 수가 아니라 `diagnostics.n_source` (SfM 점 수) 와 비교된다. 타깃 3 개, `min_correspondences=6` 에서 gate 가 통과하고 claim 이 허용됐다 (`n_source` 6000). `dataset from-sfm` 은 같은 값을 manifest 의 `registration.n_correspondences` 로 복사한다 | `minegs/eval/register/models.py:268-269`; `minegs/dataset/from_sfm.py:436`; `p5b_more` | **[ran]** |
| 8 | Phase 3 계약은 초기 support 마다 "대응 개수, inlier, residual" 을 기록하라고 적지만 코드는 개수만 기록한다. Phase 10 이전부터 있는 차이다 | `docs/PHASE3_CONTRACT.md:226-228`; `minegs/eval/register/run.py:108-121` | **[read]** |
| 9 | known_target 에는 holdout 이 없다. support 에 chainage 가 없으므로 `support_ranges_m=[]` 이고, claim gate 는 타깃이 어디 있는지 보지 않는다. 60 m 갱도의 2–10 m 에만 통제가 있는 저장소 합성 장면도 claim 이 허용됐다. 같은 CSV 를 `sim3_to_tls` 로 선언하고 구간을 주지 않으면 claim 이 거부되고, 태그 구간을 주면 그 구간이 support 로 기록된다. basis 는 CSV 출처와 대조되지 않는 CLI 선언이다 | `minegs/eval/register/models.py:178-226` (`decide_claim`: TLS 구간은 `is_tls` support 에서만 `:211`, `support = … else []` `:225`; `targets` 는 TLS 가 아님 `:76-77`), `:47-49` (basis 정의); `minegs/eval/register/run.py:108-121`; `tests/video_survey.py:128-145`; `p5c_basis` | **[ran]** |
| 10 | 검사 id 를 `--targets-tls` 에서 빼면 holdout 으로 동작한다. 8 태그 중 5 개로 정합하면 `n_points=5` 이고, 뺀 3 개의 오차 8.17·5.67·7.64 mm 는 minegs 밖에서 계산해야 했다. 두 CSV 와 라이브러리 기본값 (seed 0, inlier 0.1 m) 으로 T 를 비트 단위로 다시 얻으므로, 뒤 단계가 fit·inlier·타깃별 잔차 (probe 에서 2–7 mm) 를 다시 계산해 기록과 비교할 수 있다 | `p5_register_e2e`, `p5b_more` | **[ran]** |
| 11 | register 의 reference cloud 는 frame 검사를 받지 않는다. `SITE_DATUM`·`SOURCE`·`LOCAL_METRIC` 라벨이 모두 받아들여졌고 결과가 같았다. O-18 결정 (§2.8) 은 `SFM_INTERNAL` 과 3DGS property 를 가진 `UNKNOWN` 만 거부하므로 나머지 라벨은 결정 뒤에도 통과한다 | `minegs/eval/register/run.py:166-177`; `p5_register_e2e` | **[ran]** |
| 12 | 측량 frame 을 `TLS_GLOBAL` 로 잘못 라벨하면 작은 어긋남은 조용히 통과한다. 측량 타깃과 reference 사이 2·5·10 cm 평행이동이 모두 gate (`--max-rmse-m 0.10`, `--min-inlier-ratio 0.6`, `--min-correspondences 6`) 를 통과하고 claim 이 허용됐다 (rmse 24·46·63 mm). 큰 어긋남 (0.3 m + 0.5°, 국가 좌표 크기) 은 "diagnostics are not numbers" 로만 실패하고, 그 문장은 frame 불일치를 짚지 않는다. SfM 쪽 CSV 를 `--targets-tls` 로 넣어도 frame 때문에 거부되지 않는다 | `minegs/eval/register/run.py:189-200`; `p5b_more`, `p5_register_e2e` | **[ran]** |
| 13 | 강체 불변성. 측량 frame 의 통제에 Sim(3) 로 정합하든, 같은 통제를 아무 SE3 로 E57 frame 에 옮긴 뒤 정합하든 센서의 검사 태그 오차는 최대 9.0e-11 m 차이로 같았다 (국가 좌표 크기 약 5e5 m). 스케일과 RANSAC inlier 도 같다. 측량→E57 SE3 는 Matterport 자신의 검사 태그 오차 (9.36 mm) 만 정한다. 측량에 0.3 % 스케일 (Sim3) 을 걸면 센서 검사 RMSE 가 바뀐다 (21.624 대 21.559 mm) | `p3_frames` | **[ran]** |
| 14 | X=북·Y=동 으로 적은 측량 CSV (ENU 에 대해 왼손계) 는 SE3 로 맞지 않는다: 잔차 RMS 1245.9 mm, 최대 2058.5 mm (ENU 는 7.8 mm). 반사를 허용한 fit 은 det(R) = −1 과 RMS 7.8 mm 를 내므로 축 바뀜을 알아볼 수 있다 | `p7_handedness` | **[ran]** |
| 15 | 통제 배치와 검사 오차 (모서리 잡음 5 mm, 300 회, 통제 7 태그 × 4 모서리, 0.15 m 태그, 70 m). A 양쪽 벽 교대·높이 셋: s2/s1 0.111, s3/s1 0.029, 검사 RMS 9.0 mm. B 한쪽 벽·한 높이 (중심이 한 줄): 0.0035, 0, 41.8 mm. C 한쪽 벽·높이 셋 (한 평면): 0.0295, 0, 10.2 mm. D 교대지만 0–15 m 에만: 0.51, 0.13, 14.0 mm. register 는 어느 배치에도 표시를 내지 않았다 (fallback 0/300) | `p4_degenerate` | **[ran]** |
| 16 | 한 평면 통제 (배치 C) 는 거울상 재구성을 배제하지 못한다. 한쪽 벽 통제에 정합한 거울상 재구성은 통제 RMS 2.9 mm, inlier 28/28, fallback 없이 맞고, 반대쪽 벽 점의 오차는 10 m 다. 양쪽 벽 통제에서는 RANSAC 이 한쪽 벽의 16/28 모서리만 남기고 다른 벽 통제를 말없이 뺐다 | `p_mirror` | **[ran]** |
| 17 | 코드의 frame 정의. `Frame` 은 SOURCE·SFM_INTERNAL·TLS_GLOBAL·LOCAL_METRIC·BACKEND_INTERNAL 이고 `METRIC_FRAMES` 는 TLS_GLOBAL·LOCAL_METRIC 이다. SOURCE→TLS_GLOBAL 은 dataset build 의 선언 (`source_frame.mode` explicit_identity·explicit_transform, 강체 SE3, 자유 문자열 note) 이다. SFM_INTERNAL 은 RegistrationRecord 의 측정 Sim(3) 로만 나간다. 문서는 `TLS_GLOBAL` 을 측지 CRS 가 아닌 측정 기준 frame 으로 정의하고, Matterport E57 의 registered frame 을 명시적으로 채택할 수 있다고 적는다 | `minegs/core/frames.py:23-39`; `minegs/dataset/build_config.py:30-63`; `docs/ARCHITECTURE.md:114-122` | **[read]** |
| 18 | `eval register` 는 metric→metric SE3 (측량→E57, K2→TLS) 를 맞출 수 없다. SfmRecord 를 요구하고 `source_frame` 을 SFM_INTERNAL, `with_scale=True` 로 고정한다. `umeyama(with_scale=False)` 는 있고 ICP 가 이미 쓴다 | `minegs/eval/register/run.py:90-91`, `:104-106`; `minegs/eval/register/sim3.py:11-37`; `minegs/eval/register/rigid_icp.py:58` | **[read]** |
| 19 | 선택지 (ii) 를 평가 frame 으로 쓰는 비용. `TLS_GLOBAL` 을 담은 `Literal` 6 곳 (`minegs/core/manifest.py:41`, `:180`, `minegs/dataset/build_config.py:179`, `minegs/eval/change/pair_records.py:938`, `minegs/eval/register/models.py:114`, `minegs/eval/sections/models.py:155`; `manifest.py:180` 과 `build_config.py:179` 는 다른 값도 받고 나머지 4 곳은 그 값 하나뿐), frame 비교 18 줄 (git grep 패턴에 걸리는 22 줄 가운데; 패턴과 나머지 4 줄은 AD-33), `TLS_GLOBAL` 을 쓰는 추적 minegs 파일 44 개, tests 93 줄. `TLS_GLOBAL` 만 받는 거부 (예: `minegs/eval/geometry/evaluate.py:198-213`, `minegs/eval/register/run.py:129-134`) 를 넓혀야 하고, frame 목록을 적은 동결 문서 (ARCHITECTURE §3, Phase 3 AD-1·§7, Phase 5, Phase 7, Phase 8, ROADMAP §5) 도 고쳐야 한다 | `git grep` (`441b2f0`) | **[ran]** |
| 20 | Phase 3 §7 은 register 품질 임계값을 pilot·commissioning 자료나 pre-G2 관측으로 정하라고 한다. 임계값이 없으면 모든 정합은 claim 이 거부된다 ("no thresholds configured"). 지시서 §4 의 register 명령에는 임계값도, 필수인 `--reference-ply` 도 없다 | `docs/PHASE3_CONTRACT.md:474-478`; `minegs/eval/register/models.py:219-222`, `:247-248`, `minegs/eval/register/run.py:166-177`; 지시서 §4 | **[read]** |
| 21 | 측량이 투영 grid 좌표 (예: k0 = 0.9996) 면 grid 거리는 지상 거리와 약 100–400 ppm 다르고, 70 m 에서 약 7–28 mm 다. Sim(3) 는 이것을 센서 스케일로 흡수하고, 지상 거리인 E57 에 맞춘 SE3 에서는 끝단 잔차로 보인다. k0 값과 ppm 범위는 일반 측지 지식이고 확인하지 않았다 | 산술 (70 m × 1e-4…4e-4); `p3_frames` | **[inferred]** |

**결정과 STOP 에 주는 영향.**
* P10-2 는 (iii) 에 조건을 붙인다: `TLS_GLOBAL` 은 E57 0C dataset 이 선언한 frame 이고, SE3 는 통제 `.ctr` 로만 맞추며,
  통제 LOO 잔차 < 0.10 m, 반사 검사 음성, `|s−1| ≤ 0.01` 을 요구하고, site.yaml 이 축 순서와 좌표 종류를 기본값 없이
  선언한다 (§13.1, TH16, §6.1). #13 때문에 이 선택은 센서의 숫자를 바꾸지 않는다. (ii) 는 #19 의 비용과 S2 때문에 쓰지
  않는다.
* P10-1 (a) 는 datum 통제 CSV 에 `--basis known_target`, (b) 는 `--basis sim3_to_tls` 와 통제 chainage ±0.5 m 의
  `--target-ranges-m` 이다 (AD-8, TH18). 모든 register 에 `--reference-ply` 를 준다 (§4 D7).
* register 의 fit 과 `RegistrationRecord` 1.0 은 그대로 둔다. #5·#8 의 빈 곳은 `site register-check` 가 #10 의 재유도로
  채운다 (AD-9, TH17). register 의 추가 거부는 다섯째 열 `frame` 하나다 (P10-19, AD-10, §4 D6). 이것이 #12 의 S1 경로를
  닫는다 (§13.3 S1).
* 통제 태그는 태그 수로 세고 ≥ 5 장이다 (#4 의 n ≤ 4 에는 RANSAC 이 없다; AD-12, TH15, TH24, §4 D5). Phase 10 은
  `n_correspondences` 를 타깃 수로 읽지 않는다 (#7, AD-17).
* 감사는 s2/s1 만으로 거부하고 배치 C 를 받자고 했다. M0 설계 검토는 #16 때문에 이것을 뒤집어 비평면 통제를 요구한다
  (AD-5, TH15, §4 D4).
* Phase 10 은 정합의 claim_allowed 를 요구하지 않는다 (P10-17 (a), AD-17). Phase 3 §7 (#20) 을 고치지 않으므로 S5 에
  닿지 않는다.
* 측량·통제 CSV 의 새 로더는 #2 의 약점을 갖지 않는다 (§6.6, §8). `load_targets_csv` 자체는 고치지 않으므로 Phase 10
  밖의 `eval register` 사용자에게 그 약점이 남는다 (§13.4).
* 실데이터 E57 에서 `TLS_GLOBAL` reference PLY 를 쓰는 명령이 없으므로 `site reference-cloud` 를 더한다 (P10-6, AD-32,
  §2.8 #14). metric→metric SE3 (#18) 는 datum 과 K2 정합이 새 코드로 맞춘다 (TH16, P10-29).

### 2.2 A2 E57 sweep 을 자세 출처로 쓰기

> 지시서 §3: "A2 E57 sweep 을 자세 출처로 쓰기: `ingest e57 pano-map` 의 파노라마와 sweep 자세로 태그를 삼각측량할 수
> 있는가. 파노라마의 투영 모델, 자세의 정밀도 표기."

**답.** 삼각측량은 할 수 있다. 다만 자세 출처는 `ingest e57 pano-map` 산출물이 아니라 Phase 0C `dataset from-e57` 의
e57_pinhole dataset 이어야 한다. pano-map 과 0B staging 은 image↔scan 매핑 증거만 다룬다. 0B 는 자세 숫자를 SOURCE
frame 원값 그대로 "interpreted by none" 으로 보관하고, 자세를 해석해 `TLS_GLOBAL` 로 옮기는 사슬은 0C 에만 있다. 문서상
Matterport Pro3 E57 은 equirect 가 아니라 sweep 마다 4096² pinhole face 6 장이다. face 마다 K 는 E57 선언값, 자세는
`Image2D.pose`, 축 규약은 측정한 `R_e57cam_from_cam` 이라 무왜곡 핀홀이 이미 정해져 있다. 이 문서 주장은 실파일로
확인되지 않았다 (Phase 0C G2 는 DEFERRED 이고, 문서는 PR #3 의 one-off exporter 출력이 G2 증거가 아니라고 적는다).
spherical 경로는 전구 equirect 를 가정하고 PanoConvention 세 값만 쓰며, 선언된 각 해상도와 2:1 비율을 확인하지 않는다.
convention 을 주지 않으면 기본값이 조용히 쓰인다.

합성 probe 에서 equirect W=8192 의 3 sweep 은 모서리 오차 중앙값 1.6 mm, 1024² cube face 는 7.1 mm 였다. 같은 sweep 의
6 face 는 광학 중심이 하나라 한 sweep 만으로는 삼각측량이 안 된다. 그래서 view 수와 교차각은 이미지 수가 아니라 광학
중심 수로 센다. 위험은 셋이다. 첫째, az_offset 이 0.05° 틀리면 오차가 4 mm 인데 재투영 RMS 는 0.56 px 라 1 px gate 를
통과한다. pano-calibrate 는 1° 격자이고 측정 도구가 아니다. 둘째, E57 의 single precision 자세 노드는 4,150,000.456 m 를
4,150,000.5 m 로 읽어 44 mm 를 조용히 잃는다. 0B 는 자세 노드의 FloatNode 정밀도를 기록하지 않고 값만 읽는다. 정밀도는
E57 파일의 FloatNode 에서 읽을 수 있다. 셋째, 예전 `E57Embedded.load` 는 실제 E57 에서 TypeError 로 실패한다. 계약의 가장
큰 문제는 basis 라벨이다. E57 에서 삼각측량한 태그를 지시서 §4 처럼 `--basis known_target --targets-tls` 로 넣으면
"independent survey control; not TLS geometry" 로 기록되고 support 구간이 비워진다. P10-1 (b) 에서는 이것이 거짓 라벨이다.

**증거.**

| # | 사실 | 근거 (파일:줄 또는 probe) | 표시 |
|---|---|---|---|
| 1 | 0B 의 ImageAsset 은 `Image2D.pose` (`pose_rotation_wxyz`, `pose_translation`) 와 pinhole·spherical 필드 (focalLength, pixelWidth, pixelHeight, principalPointX/Y, radius) 를 `vendor_metadata` 에 그대로 두고 "interpreted by none" 이라 적는다. 0B 는 영상 자세를 검증하지 않는다 (inventory 는 scan 자세만 검증) | `minegs/ingest/e57/images.py:163-187` | **[read]** |
| 2 | 0B 는 자세 노드에서 값만 읽고 FloatNode 정밀도 (single·double) 를 기록하지 않는다. pye57 0.4.19 는 `FloatNode.precision()` 을 노출하지만 minegs 는 부르지 않는다 | `minegs/ingest/e57/images.py:179-186`; `minegs/ingest/e57/_nodes.py:64-72`; `probe4b_e57_embedded` | **[ran]** |
| 3 | single precision 으로 쓴 자세 노드는 큰 좌표에서 조용히 정밀도를 잃는다: (312000.123, 4150000.456) 이 (312000.12, 4150000.5) 로 읽혀 −3 mm·+44 mm 다. float32 간격은 4095.9 m 에서 0.244 mm, 4096 m 에서 0.488 mm 다 | `probe4b_e57_embedded`; `probe_drift` (M0 설계 검토) | **[ran]** |
| 4 | 0B extract 는 pinhole 영상 (Matterport cube face) 도 바이트 복사로 쓴다. ROADMAP 0B.3 의 "pinhole 은 skipped" 문장은 코드와 다르다 | `minegs/ingest/e57/extract.py:98-103`; `docs/ROADMAP.md:168-170` | **[read]** |
| 5 | 문서는 실제 Matterport Pro3 E57 을 121 scan × 6 pinhole face, 4096² 로 적는다. Phase 0C G2 는 DEFERRED / NOT VALIDATED 이고, 문서는 PR #3 의 Matterport 증거를 축 규약에 쓰며 PR #3 의 one-off exporter 출력은 G2 증거가 아니라고 적는다. 121 × 6 관찰이 그 exporter 에서 나왔다는 연결은 문서에 없다 | `docs/ROADMAP.md:220`, `:238`, `:251`, `:287`; `docs/ARCHITECTURE.md:238` | **[read]** |
| 6 | 0C 의 pinhole 사슬은 이미 있다: K 는 선언된 E57 필드에서만 (fx = focalLength/pixelWidth, fy = focalLength/pixelHeight, cx·cy = principalPoint, 하나라도 없으면 거부), 영상 자세는 `Image2D.pose` = T_source_from_e57cam, 축 규약 `R_e57cam_from_cam` 은 calibrate-camera 산출물이나 명시 설정 (기본값 없음), T_local_from_cam = T_local_from_source · T_source_from_e57cam · R_e57cam_from_cam | `minegs/dataset/cameras.py:146-184` (fx, fy `:179`), `:190-193`, `:230-234`; `minegs/dataset/build_config.py:96-131`; `minegs/dataset/materialize.py:279-306` | **[read]** |
| 7 | E57 표준의 PinholeRepresentation 에는 왜곡 필드가 없다. SphericalRepresentation 의 pixelWidth·pixelHeight 는 radian 이다. `Image2D.pose` 는 "파일 좌표계에서 카메라의 좌표계" 다. 헤더 문서는 spherical 방위의 원점, 픽셀 (0,0), principal point 의 픽셀 원점을 정하지 않는다 | 공개 페이지: libE57Format 저장소 (master) 의 `include/E57SimpleData.h` (ASTM 표준 문서 자체는 아님) | **[web]** |
| 8 | spherical 경로는 전구 equirect 를 가정하고 (u 는 W 에 걸쳐 방위 [0, 2π), v 는 H 에 걸쳐 고도 +90…−90) PanoConvention 은 az_sign·el_flip·az_offset_deg 셋뿐이다 (tilt·roll 없음). 선언된 pixelWidth·pixelHeight 는 기록만 되고 쓰이지 않으며 2:1 비율 검사가 없다. `camera.pano_convention` 이 없으면 기본값이 조용히 쓰이고 manifest 에 기록된다 | `minegs/ingest/common/geometry.py:62-86`; `minegs/dataset/materialize.py:309-312`, `:315-355` | **[read]** |
| 9 | ring crop 은 정확한 핀홀이다: K = [[f,0,W/2],[0,f,H/2]], f = 0.5W/tan(fov/2), 같은 parent 의 crop 은 광학 중심을 공유하고 픽셀 중심은 +0.5 (COLMAP 규약) 다. 4096×2048 pano 에서 1024 px·40° crop 과 같은 카메라의 직접 핀홀 렌더는 태그 중심이 0.254 crop px 차이였다 (bilinear 재표본의 경계 흐림) | `minegs/ingest/common/equirect.py:23-37`, `:62-66` (+0.5), `:82-84` (표본 위치); `probe2_crop_pinhole` | **[ran]** |
| 10 | geometry.py 의 uv↔방향 왕복은 이산 convention 8 개와 az_offset 37.25° 에서 정확하다 (2 만 방향에서 최악 1.7e-6°). W=8192 equirect 한 픽셀은 0.767 mrad, 5 m 에서 3.8 mm 다 | `probe1_equirect_rays` | **[ran]** |
| 11 | equirect 광선 삼각측량 (TLS 같은 원점 4.15e6 m, 태그는 축에서 2 m, sweep 간격 2.5 m, 0.5 px 잡음, W=8192): 3 view 중앙값 1.64 mm·p95 3.67 mm, 재투영 RMS 0.53 px. 5 view 1.29 mm, 2 view 1.65 mm | `probe1_equirect_rays` | **[ran]** |
| 12 | convention 오류는 재투영 RMS gate 로 잘 안 잡힌다: az_offset 0.05° 오류 → 중앙값 4.07 mm, RMS 0.56 px (1 px 통과). 0.5° (pano-calibrate 의 1° 격자의 절반) → 38.9 mm, RMS 2.84 px. az_sign 오류 → 약 1.9 m, RMS 2648 px | `probe1_equirect_rays`; `minegs/viz/overlay.py:78-99` (1° 격자 `:91`) | **[ran]** |
| 13 | 합성 Matterport 같은 staging tree 에서 minegs 의 `pinhole_intrinsics`·`image_pose_source_from_e57cam`·CameraConvention 이 생성기의 카메라 자세를 그대로 재현한다. 한 station 의 6 face 는 광학 중심이 하나이고, 한 station 의 관측만으로는 삼각측량이 안 된다 (cond 3e15). 4 station, 0.5 px 잡음, 1024² face (f=512) 에서 중앙값 7.10 mm·p95 14.7 mm. diag(1,−1,−1) 대신 identity 규약을 쓰면 점이 카메라 4/4 의 뒤에 놓인다 | `probe3_pinhole_cube` | **[ran]** |
| 14 | 4096² 90° face (f=2048) 의 각 픽셀은 0.49 mrad (5 m 에서 2.4 mm) 이므로 1024² 결과는 약 1.8 mm 로 줄어들 것이다 (4096 에서는 돌리지 않음) | `probe3_pinhole_cube` 의 f 비례 | **[inferred]** |
| 15 | 예전 PanoSource adapter `E57Embedded.load` 는 spherical images2D 가 있는 실제 E57 에서 `TypeError: 'pye57.libe57.Node' object is not subscriptable` 로 실패한다 (`images2D.get(i)` 가 base node 를 돌려줌). 제품 0B·0C 경로는 이 adapter 를 쓰지 않는다 | `minegs/ingest/e57/pano/e57_embedded.py:61-62`; `minegs/ingest/e57/images.py:205-210`; `probe4b_e57_embedded` | **[ran]** |
| 16 | `ingest e57 pano-calibrate`·`viz overlay` 는 scanner-frame PLY (frame 검사 없이 읽음) 의 range 영상과 pano 의 edge 상관으로 convention 을 추정한다. 이산 후보 8 개 + 1° az 정제이고, 테스트는 이산 선택만 본다. Phase 9 계약은 이 둘이 측정 숫자를 내지 않는다고 적는다 | `minegs/cli/ingest.py:402-427`; `minegs/viz/overlay.py:78-99`; `docs/PHASE9_CONTRACT.md:286` | **[read]** |
| 17 | 0C dataset 의 `sparse/0` 에는 모든 station 의 영상 (train·test) 이 `LOCAL_METRIC` 으로 있고, `manifest.coordinate_frames.T_tls_from_local` (평행이동만) 이 `TLS_GLOBAL` 로 옮긴다 | `minegs/core/manifest.py:40-57`; `minegs/dataset/frames.py:134-151` (평행이동만 검사); `minegs/dataset/materialize.py:640-659` | **[read]** |
| 18 | `eval register --basis known_target` 은 TLS 쪽 CSV 를 "independent survey control; not TLS geometry" 로, `ranges_m=None` (holdout 전체 유지) 으로 기록한다. Phase 3 AD-2 는 known_target 을 TLS 가 아닌 독립 metric 증거로 정의한다. E57 영상에서 삼각측량한 태그는 TLS 에서 온 것이다 | `minegs/eval/register/run.py:108-121`; `docs/PHASE3_CONTRACT.md:209-213` | **[read]** |
| 19 | 0B 산출물은 `TLS_GLOBAL`·`LOCAL_METRIC` 이라는 문자열을 갖지 않는다. SOURCE→TLS_GLOBAL 은 0C 의 명시 선언이다. 0C 는 `--raw`·`--no-hash` staging tree 를 거부한다 | `docs/ARCHITECTURE.md:114-119`; `docs/ROADMAP.md:225-234` | **[read]** |
| 20 | Matterport skybox face 는 아마 왜곡이 거의 없는 stitching 렌더일 것이다. 그러나 점군과의 subpixel 일치 (stitching 시차, 카메라–라이다 보정) 는 알 수 없고, minegs 에는 그것을 정량으로 재는 것이 없다 (golden gate 는 사람의 overlay 검사) | `docs/ROADMAP.md:220-224` | **[inferred]** |

**결정과 STOP 에 주는 영향.**
* E57 자세 출처는 `--e57-dataset DATASET_DIR` 하나다: Phase 0C dataset 이고 `camera.mode = e57_pinhole` 이어야 한다
  (AD-7, P10-28 (a), §4 D1). 0B staging, `--raw`·`--no-hash` tree, `e57_spherical` (#12), PanoSource adapter (#15),
  SOURCE 카메라 중심의 좌표 하나라도 |c| ≥ 4096 m (#3, TH11) 인 dataset 은 거부한다. SOURCE frame 의 태그 CSV 는 만들지
  않는다 (§4 D26).
* 실파일 좌표가 크면 대안 P10-28 (b) 가 있다: 0B 가 FloatNode 정밀도를 기록하도록 고치고 (#2) "single precision 이고
  4096 m 초과" 일 때만 거부한다.
* view 수는 서로 다른 광학 중심 (E57 은 capture group) 으로 센다 (#13, AD-3, TH2). E57 principalPoint 는 연속 규약으로
  가정하고 그 가정을 기록한다 (f=2048 에서 최대 0.25 mrad, AD-6).
* datum 의 E57 쪽 태그 변 길이는 선언 변에서 20 mm 안이어야 한다 (TH12). PO 의 E57 에 pinhole face 가 없으면 E57 쪽
  태그 좌표는 reference cloud 에서 사람이 찍은 `picked_by_human` CSV 로 받는다 (§6.7, TH14).
* P10-1 (b) 의 basis 는 `sim3_to_tls` 다 (#18, AD-8). 이것으로 S1 의 세 경로 (0B 를 직접 읽기, 추정용 convention, 기본값
  convention 의 spherical dataset) 가 닫힌다 (§13.3 S1).
* S2 에 닿지 않는다: 0C 의 `--raw`·`--no-hash` 거부와 기본값 없는 축 규약을 그대로 쓴다 (#6, #19). S5 위험 (실파일의
  자세 정밀도·stitching 일치, #2·#20) 은 §5.2 의 envelope 와 사전 약속으로 다룬다.
* PO 는 M1b 가 E57 경로를 고정하기 전에 실제 E57 에 `ingest e57 inventory`·`pano-map` 을 돌려 pinhole face 와
  `Image2D` 자세가 있는지 확인한다 (§13.4).

### 2.3 A3 Theta crop 과 rig

> 지시서 §3: "A3 Theta crop 과 rig: Phase 9 O-6 (같은 parent 의 crop 이 한 rig 가 아님) 이 태그 삼각측량과 Sim(3)
> 정합에 주는 영향."

**답.** 지금 crop 이름 규칙 (`<view>/<stem>_<view>.png`) 에서는 COLMAP 4.0 이 같은 parent 의 crop 을 한 rig frame 으로
묶지 않는다. pycolmap 4.0.0·4.0.4 의 `apply_rig_config` 에서 crop 800 장이 크기 1 인 frame 800 개가 되었다. 그래서
crop 자세는 서로 독립인 6-DOF 이고 공통 중심은 어디서도 강제되지 않는다. sequential matcher 는 이미지를 이름순, 즉
view 단위로 정렬하므로 view 사이의 짝이 거의 생기지 않고 8 개 view 흐름이 사실상 따로 재구성된다. 합성 30 m 갱도에서
COLMAP global mapper 는 옆벽을 보는 두 view 를 0/50 등록했고, 가장 큰 연결 성분 하나만 내보내므로 경고가 없었다. 같은
parent 의 crop 중심은 parent 간격의 0.16–0.49 배 (중앙값) 퍼졌고 회전 불일치는 최대 42–55° 였다.

태그 쪽에서는 crop 마다 다른 자세가 같은 태그를 서로 다른 곳으로 보낸다. 재투영 RMS 중앙값이 3–13 px 이고 48 모서리
가운데 0–1 개만 1.0 px 안이었다. Sim(3) 정합에서는 view 흐름마다 스케일이 다르고 오차가 벽에 따라 달라, 검사 태그
RMS 가 0.07–0.17 m 였다. RANSAC 은 통제 모서리 24 개 중 10 개를 조용히 뺐지만 `RegistrationRecord` 는 24 개를 support
로 적는다. Phase 9 #9 의 video360 설정 (fix_intrinsics + skip_retriangulation) 을 지금 이름에 쓰면 회전 불일치가 약 178°
인 재구성이 나오는데 SfmRecord 의 숫자는 정상처럼 보인다. rig 로 묶이는 이름에 K 고정을 더하면 검사 태그 RMS 가
8–9 mm 였다. rig 로 묶여도 K 를 고정하지 않으면 fy 가 −40 % 흘렀고, 이때 재투영은 48/48 이 1 px 안인데 검사 태그 오차는
0.555 m 였다. 그래서 M1a 는 K 일치, view 별 등록 완전성, 같은 parent 의 중심 퍼짐과 회전 불일치를 따로 검사하고, view 를
crop 이 아니라 서로 다른 parent 로 센다. 근본 해결은 Phase 3 crop 이름을 `<view>/<view>_<stem>.png` 로 바꾸는 개정이고,
이것은 M0 merge 뒤에만 할 수 있는 제품 코드다. PO 는 이것을 P10-14 (b) 로 정했고, 구현은 Phase 9 V1 merge 전의 별도 PR
`claude/phase3-crop-rig` 이다 (2026-12-17). 모든 수치는 합성 box 갱도 (30 m, 400 px crop) 에서 나왔고 실제 Theta 자료와
70 m 실행은 확인하지 않았다.

**증거.**

| # | 사실 | 근거 (파일:줄 또는 probe) | 표시 |
|---|---|---|---|
| 1 | 360 crop 의 CLI 기본값은 n_yaw 8, fov 90°, size 1200 (f = 600 px), pitch 0, yaw_offset 0 이다 (라이브러리 `RingCropSpec` 의 기본 크기는 1600). crop 파일 이름은 `{view}/{stem}_{view}.png` 이고 CropRecord 가 parent_frame·view·yaw·pitch·K·sha256 을 묶는다 | `minegs/cli/ingest.py:474-478`; `minegs/ingest/common/equirect.py:23-34`; `minegs/ingest/video/build.py:287` | **[read]** |
| 2 | rig config 는 rig 하나, `image_prefix` `<view>/`, yaw·pitch 에서 만든 cam_from_rig 회전과 0 평행이동, CropRecord K 의 PINHOLE 이다. `--fix-intrinsics` 는 `ba_refine_*=0` 만 바꾸고, CLI 기본값은 False 다. `skip_retriangulation` 으로 가는 CLI 경로는 없다 | `minegs/ingest/video/rig.py:61-100` (prefix `:90`, 평행이동 `:94-96`); `minegs/cli/ingest.py:606`; `minegs/ingest/video/sfm/colmap_global.py:28-35`, `minegs/ingest/video/sfm/colmap_incremental.py:69-76` (ba_refine) | **[read]** |
| 3 | COLMAP 은 `image_prefix` 를 뗀 나머지 이름이 같은 이미지만 한 frame 으로 묶는다. 그래서 `p0y00/v_000001_p0y00.png` 와 `p0y01/v_000001_p0y01.png` 는 다른 frame 이다 | `colmap:src/colmap/scene/rig.cc:346-352`, `:401-415` | **[read]** |
| 4 | 저장소의 `cut_ring_crops` 이름과 `rig_config_from_crops` 출력으로 pano 100 장을 만들면 pycolmap 4.0.0·4.0.4 의 `apply_rig_config` 가 크기 1 인 frame 800 개를 만든다. `<view>/<stem>.png` 로 바꾸면 크기 8 인 frame 100 개, 제안한 `<view>/<view>_<stem>.png` (image_prefix `<view>/<view>_`) 도 크기 8 인 frame 100 개이고 stem 800 개가 모두 다르다 | `make_crops`, `pairs_probe` | **[ran]** |
| 5 | sequential matcher 는 이미지를 전체 이름순으로 정렬하고 (minegs 이름에서는 view 단위), 다른 camera 에는 frame 을 거쳐서만 닿는다. minegs 이름·N=100: 짝 6977 개, parent 3 개 이내의 view 사이 짝 0 개. rig 로 묶이는 이름: 짝 61416 개, 그중 같은 parent 5600 개와 parent 3 개 이내 이웃 yaw 4752 개 (matching 비용 8.8 배) | `colmap:src/colmap/controllers/pairing.cc:532-551`; `pairs_probe`, `gap_probe` | **[ran]** |
| 6 | global mapper 는 rotation averaging 에서 가장 큰 연결 frame 성분만 남기고 재구성 하나만 내보낸다. 그래서 minegs 의 "재구성이 여럿이면 거부" 규칙은 `--mapper global` 에서 걸릴 수 없고, 끊긴 crop 은 등록되지 않을 뿐이다 | `colmap:src/colmap/estimators/rotation_averaging.cc:95-109`; `colmap:src/colmap/controllers/global_pipeline.cc:116-119`; `minegs/ingest/video/sfm/run.py:165-174`; `docs/PHASE3_CONTRACT.md:602` | **[read]** |
| 7 | 합성 30 m 텍스처 box 갱도, pano 50 장 0.6 m 간격, 저장소 `build_frameset` 의 FOV 90 crop 8 × 400 px, COLMAP 4.0.0 (pycolmap CPU), Phase 3 기본 옵션, minegs 이름: 400 장 중 300 장 등록, 옆벽 view p0y02·p0y06 은 0/50, 오류 없음. 같은 parent 중심 퍼짐 / parent 간격 중앙값: 중앙값 0.49, 최대 20.6. 회전 불일치 최대 55°. view 흐름 스케일은 전역 fit 의 0.95–0.97, fy 212–216 (참값 200) | `render_tunnel`, `sfm_probe`, `analyze` | **[ran]** |
| 8 | 같은 database 를 COLMAP 4.0.4 기본 옵션으로 mapping: 300/400 등록, 옆벽 view 0/50, 퍼짐 중앙값 0.156·최대 15.4, 회전 최대 42°, fy 204–207 | `map_only` | **[ran]** |
| 9 | minegs 이름 + Phase 9 #9 의 video360 설정 (fix_intrinsics + `GlobalMapper.skip_retriangulation`, 4.0.0): K 는 정확히 200 이지만 퍼짐 중앙값 75, 같은 parent 회전 불일치 약 178°, 흐름 스케일 0.20–0.93. 그런데 SfmRecord 의 숫자 (300 장, 점 73930 개) 는 정상처럼 보인다 | `analyze`; `docs/PHASE9_CONTRACT.md:1019-1026` | **[ran]** |
| 10 | rig 로 묶이는 이름: 4.0.0 기본은 400/400, 퍼짐 0.002, 회전 0.01° 이지만 fy 119.9 (−40 %). 4.0.0 fix + skip 은 400/400, 퍼짐 0.022, 회전 0.23°, K 정확. 4.0.4 fix 만 (재삼각화 실행) 도 K 정확, 퍼짐 0.023, 회전 0.23° | `analyze` | **[ran]** |
| 11 | 태그 시험: 가상 태그 12 × 4 모서리를 참 crop 자세와 합성 K 로 투영하고 0.5 px 잡음 (5 m 이내), 모델의 crop 별 자세·K 로 삼각측량, 통제 6 태그에 저장소 `align_correspondences` (inlier 0.1 m) 로 Sim3. minegs 4.0.0 기본: RMS 중앙값 12.9 px, 1.0 px 이내 0/48, RANSAC 이 통제 모서리 14/24 만 남김, 검사 RMS 0.174 m (최대 0.284), 한쪽 벽 0.04–0.18 m 대 다른 벽 0.15–0.26 m. minegs 4.0.4 기본: 1/48, 검사 RMS 0.068 m. rig 4.0.0 기본 (K drift): 48/48 통과 (중앙값 0.68 px) 인데 검사 RMS 0.555 m (최대 0.694), RANSAC 16/24. rig fix + skip 4.0.0: 0.0090 m (최대 0.0168). rig fix 4.0.4: 0.0083 m (최대 0.0141) | `analyze`; `minegs/eval/register/initial_alignment.py:57-58` | **[ran]** |
| 12 | 모든 태그 모서리가 같은 parent 의 crop 2 장 이상에서 보였다 (48/48). crop 관측은 중앙값 28 인데 서로 다른 parent 는 14 개뿐이다. 참 각도가 0 인 같은 parent 광선 쌍의 각도는 rig 없이 중앙값 2.4°, 최대 75.8° 였고 rig 가 있으면 0.25° 이하였다. crop 을 view 로 세면 view 수가 부풀고 교차각이 거짓으로 생긴다 | `analyze` | **[ran]** |
| 13 | `RegistrationRecord` 에는 타깃별 잔차·inlier 필드가 없다. RANSAC inlier mask 는 버려지고 `initial_support.n_points` (= 공통 id 수) 는 RANSAC 이 뺀 타깃도 센다 | `minegs/eval/register/run.py:104-106`, `:112`; `minegs/eval/register/models.py:104-116` | **[read]** |
| 14 | SfmRecord 의 digest 는 `cameras.txt`·`images.txt`·`points3D.txt` 만 덮는다. frames·rigs·`rig_config.json` 은 밖에 있고, options 는 rig_config 를 파일 이름으로만 적는다. Phase 3 계약은 "rig_config digest" 라고 적는다 | `minegs/ingest/video/sfm/models.py:40`, `:109-111`; `minegs/ingest/video/sfm/run.py:193`; `docs/PHASE3_CONTRACT.md:416` | **[read]** |
| 15 | Phase 3 계약은 같은 parent 의 crop 이 한 COLMAP rig 이고 360 SfM 이 `fix_intrinsics: true` 라고 적는다. Phase 9 는 이것이 실제 COLMAP 4.0 에서 성립하지 않음을 O-6 으로 기록했고, #13 은 Phase 9 에서 `rig_frames` 를 기록만 하기로 정했다 | `docs/PHASE3_CONTRACT.md:371-372`; `docs/PHASE9_CONTRACT.md:1925` | **[read]** |
| 16 | 테스트의 stand-in SfM 은 공통 중심 crop 자세를 정확히 쓰고 `_<view>` 접미사를 떼어 parent 를 찾는다. 그래서 기존 gate 는 O-6 을 볼 수 없고, crop 이름을 바꾸면 이 parser 가 깨진다. Phase 3 gate 의 `k.rsplit("_",1)[0]` 단언도 이름에 기댄다. crop 이름의 stem 을 해석하는 테스트는 이 둘뿐이다: `git grep -n 'rsplit("_"' 441b2f0 -- tests` 는 `tests/test_phase3_gate.py:433` 하나를 낸다. `tests/test_train_ingest_viz.py:314` 와 `tests/test_dataset_cameras.py:280` 의 `<stem>_<view>` 꼴 이름은 E57 ring 이름이라 해당이 없다 | `tests/video_survey.py:186-188`; `tests/test_phase3_gate.py:433`; `tests/test_train_ingest_viz.py:314`; `tests/test_dataset_cameras.py:280`; git grep (`441b2f0`) | **[read]**, **[ran]** |
| 17 | depth map 파일은 영상 stem 으로 이름을 짓는다. 그래서 view 가 crop 파일 이름에 들어 있다. 제안한 `<view>/<view>_<stem>.png` 는 stem 을 겹치지 않게 유지한다 | `minegs/eval/surface/depth.py:62`; `minegs/ingest/video/build.py:284-287`; `pairs_probe` | **[ran]** |
| 18 | `_check_crops` 는 parent 마다 crop 이 다 있는지, yaw·pitch·K 가 crop_spec 과 맞는지 보지 않는다. M1a 는 모든 parent 에 n_yaw crop 이 있다고 가정할 수 없다 | `minegs/ingest/video/models.py:325-358` | **[read]** |
| 19 | 프레임 선택의 중복 제거는 마지막 선택 프레임 대비 dHash 거리 `--hamming` (기본 6) 로 하고 kind 와 상관없이 쓰인다. 0.5–5 m 떨어진 스틸은 Hamming 2–6 이라 이 기본값으로는 스틸이 버려진다 | `minegs/cli/ingest.py:472`; `p_dhash` (M0 설계 검토) | **[ran]** |
| 20 | CPU 비용 (4 vCPU, 400 px crop 400 장): 추출 + matching 은 minegs 이름 95–135 s, rig 이름 595 s. global mapping 은 변형마다 190–650 s | `sfm_probe` 요약 | **[ran]** |

**결정과 STOP 에 주는 영향.**
* PO 결정 P10-14 (b) (2026-12-17): crop 이름을 `<view>/<view>_<stem>.png`, rig `image_prefix` 를 `<view>/<view>_` 로
  바꾸는 Phase 3 개정이다 (#4, #17). 구현은 M1 이 아니라 Phase 9 V1 merge 전의 별도 PR `claude/phase3-crop-rig` 이다
  (§1.5, §14). 그래서 V1 의 `visual-real` job 은 새 이름으로 돈다. M1a 의 360 전제 검사
  (`ingest tags triangulate --sfm`) 는 rig 묶음에는 두 번째 보호로 남고, K drift (#10, #11) 에는 유일한 보호다. 제품
  코드라서 M0 merge 뒤에만 한다 (S0, §13.3).
* M1a 는 360 SfM 을 구조로 검사한다: K 일치 `|K_model/K_crop − 1| ≤ 1e-6` (TH7, #10·#11 의 K drift), view 흐름 완전성
  ≥ 0.90 (TH8, #7), 같은 parent 중심 퍼짐 ≤ 0.05 (TH9), 회전 불일치 ≤ 0.5° (TH10). 좋은 구성과 나쁜 구성의 차이가 20 배를
  넘으므로 (#7–#10) 합성 근거로 고정한다 (§5.1). 판정은 digest 에 묶인 `images.txt`·`cameras.txt` 와 CropRecord 에서만
  한다 (#14, §8).
* view 는 서로 다른 parent 로 세고, 교차각은 서로 다른 중심 사이에서 잰다 (#12; AD-3, TH2, TH3). 재투영 RMS 는 K drift 를
  보지 못하므로 (#11) 구조 검사가 그 몫을 맡는다 (AD-2).
* RANSAC 이 조용히 뺀 통제 태그 (#11, #13) 는 register-check 라이브러리 하나가 P10-18 (b) 로 다룬다: 남은 유효
  support 가 모든 support 규칙을 통과하면 `excluded_by_ransac` 를 기록하고 받는다 (AD-9). 검사 태그 잔차는 벽 쪽과
  chainage 별로 기록한다.
* M5 `image360_set` 도 같은 crop 코드를 쓰므로 같은 이름 결정이 적용된다. 스틸 세트는 중복 제거를 끄고 (−1 로 기록)
  명시한 `--hamming` 은 거부한다. `--hamming` 기본값은 None 이 되고 None 은 video·video360·image_set 에서 6 이다 (#19,
  AD-24, TH40).
* S1: rig 없는 360 SfM 이나 K 가 흐른 360 SfM 도 태그로 정합하면 `TLS_GLOBAL` 라벨을 얻는다 (#9, #11). frame 라벨로는
  못 잡으므로 위의 구조 검사가 닫는다. S2 에 닿지 않는다: 제안은 거부만 더한다. Phase 3 의 다중 성분 거부는 약해지지
  않는다 (global mapper 에서는 이미 공허, #6).
* S6: 이름 변경은 `tests/video_survey.py:186-188` 의 parser 와 `tests/test_phase3_gate.py:433` 의 단언을 바꾼다. 둘 다
  이름 있는 변경이고 `claude/phase3-crop-rig` 가 바꾼다 (P10-T21, §13.3 S6, §14).
* S7 에 닿지 않는다: 실제 COLMAP G1 은 CPU 로 돈다. 다만 변형 하나에 5–11 분이라 문제는 CI 시간이다 (#20, §13.3 S7).

### 2.4 A4 검출기

> 지시서 §3: "A4 검출기: `opencv-python-headless>=4.9` 의 `cv2.aruco` AprilTag 사전 (`DICT_APRILTAG_36h11` 등), 모서리
> 순서, subpixel 보정. 합성 영상에서 검출률과 모서리 오차를 \[ran\] 으로 적는다."

**답.** `opencv-python-headless>=4.9` 는 2026-12-16 PyPI 에서 5.1.0.95 로 풀리고, 이 판은 numpy ≥ 2 를 요구한다. numpy < 2
를 함께 주면 pip 는 4.11.0.86 을 고른다. Phase 9 는 trainer venv 의 numpy 를 1.x 로 고정하므로 그 venv 에서 돌 수 있는 판은
4.11.x 까지다. `cv2.aruco` 의 AprilTag 사전은 16h5·25h9·36h10·36h11 넷뿐이다. 모서리 c0..c3 는 `generateImageMarker`
그림의 왼쪽 위에서 시작해 영상 좌표에서 시계 방향으로 돌고, 영상을 90°·180°·270° 돌려도 무늬를 따라간다. AprilRobotics
공식 PNG 는 OpenCV 그림을 180° 돌린 것이라, 공식 인쇄물을 바로 세우면 c0 가 오른쪽 아래에 온다. 합성 벤치마크
24,192 회 검출에서 틀린 id 와 모서리 순서 오류는 0 건이었다. SUBPIX 의 모서리 오차는 한 변 50 px 이상에서 평균
0.2–0.45 px, 30 px 에서 0.45–1.0 px 였고, 검출률은 30 px 이상·50° 이하에서 blur 1 px 까지 98 % 이상이었다. 4.x 는 AprilTag
사전의 `maxCorrectionBits` 기본값이 0 이라 20 px 태그를 5.1 의 절반쯤만 검출하고, 그 값을 5 로 명시하면 차이 대부분이
사라진다. OpenCV 모서리는 정수 중심 픽셀 규약이라 연속 규약 (COLMAP, gsplat) 과 약 0.5 px 다르다. 삼각측량·PnP 합성은
지시서의 교차각 5°, 재투영 RMS 1.0 px, 사진당 태그 4 장, PnP RMS 2.0 px 가 그대로는 맞지 않음을 보였다 (#19–#25). 실제
노출, 영상 압축, 움직임 blur, 광택 반사, SfM 자세 잡음, 측량 정밀도는 합성으로 정할 수 없다.

**합성 벤치마크 설정.** tag36h11 id 0–13, 영상 한 장에 태그 하나, 1200×1200 (Phase 3 video360 crop 크기, f = 600) 이다.
0.2 m 태그와 흰 여백 1 칸을 `cv2.warpPerspective` 4 배 supersampling 뒤 `INTER_AREA` 축소로 그려 매끄러운 잡음 배경 위에
놓고, Gaussian blur, 밝기 잡음 (DN, 0–255), 선택적 JPEG 를 걸었다. 정면 환산 변은 20·30·50·80 px, 입사각은
0·30·50·65° 이고 roll 과 위치는 무작위다. 같은 영상에 보정 방식 넷을 돌렸다. 칸은 "검출률 % · 모서리 오차 평균/p95
(px)" 이고, 검출이 없으면 "0 · –" 다 **[ran]** (`bench`).

표 A4-1. SUBPIX, OpenCV 5.1.0, 칸당 42 장.

| 조건 | 변 (px) | 0° | 30° | 50° | 65° |
|---|---|---|---|---|---|
| 이상적 (잡음 1 DN) | 20 | 100 · 0.42/0.77 | 100 · 0.42/0.79 | 100 · 0.55/1.02 | 74 · 0.83/1.44 |
| 이상적 (잡음 1 DN) | 30 | 100 · 0.46/0.95 | 100 · 0.43/0.84 | 100 · 0.47/0.86 | 100 · 0.63/1.55 |
| 이상적 (잡음 1 DN) | 50 | 100 · 0.24/0.36 | 100 · 0.23/0.36 | 100 · 0.24/0.35 | 100 · 0.40/0.93 |
| 이상적 (잡음 1 DN) | 80 | 100 · 0.20/0.31 | 100 · 0.18/0.29 | 100 · 0.20/0.32 | 100 · 0.27/0.49 |
| 잡음 4 DN + blur 1.0 px | 20 | 93 · 0.80/1.63 | 81 · 0.87/1.68 | 33 · 1.13/1.88 | 0 · – |
| 잡음 4 DN + blur 1.0 px | 30 | 100 · 0.84/1.63 | 100 · 0.89/1.64 | 98 · 1.03/1.94 | 57 · 1.23/2.12 |
| 잡음 4 DN + blur 1.0 px | 50 | 100 · 0.40/0.55 | 100 · 0.39/0.52 | 100 · 0.43/0.64 | 100 · 0.86/1.81 |
| 잡음 4 DN + blur 1.0 px | 80 | 100 · 0.30/0.40 | 100 · 0.30/0.41 | 100 · 0.33/0.52 | 100 · 0.50/0.75 |
| 잡음 4 DN + blur 1.5 px | 20 | 12 · 1.42/1.99 | 5 · 1.38/1.88 | 0 · – | 0 · – |
| 잡음 4 DN + blur 1.5 px | 30 | 95 · 1.38/2.27 | 88 · 1.42/2.18 | 38 · 1.58/2.31 | 0 · – |
| 잡음 4 DN + blur 1.5 px | 50 | 100 · 0.75/1.37 | 100 · 0.71/1.08 | 100 · 0.96/1.75 | 83 · 1.74/2.87 |
| 잡음 4 DN + blur 1.5 px | 80 | 100 · 0.49/0.64 | 100 · 0.50/0.69 | 100 · 0.57/0.82 | 100 · 1.00/2.41 |
| JPEG q60 + 잡음 4 + blur 0.7 | 20 | 100 · 0.60/1.12 | 98 · 0.67/1.44 | 86 · 0.88/1.48 | 5 · 1.15/1.37 |
| JPEG q60 + 잡음 4 + blur 0.7 | 30 | 100 · 0.66/1.53 | 100 · 0.71/1.34 | 100 · 0.78/1.56 | 88 · 1.11/1.93 |
| JPEG q60 + 잡음 4 + blur 0.7 | 50 | 100 · 0.32/0.47 | 100 · 0.32/0.50 | 100 · 0.34/0.52 | 100 · 0.66/1.38 |
| JPEG q60 + 잡음 4 + blur 0.7 | 80 | 100 · 0.24/0.36 | 100 · 0.25/0.38 | 100 · 0.26/0.42 | 100 · 0.40/0.75 |
| 어두운 노출 (인쇄 8/55 DN, 배경 ×0.25, 잡음 4, blur 0.7) | 20 | 93 · 1.07/2.04 | 79 · 1.01/1.95 | 29 · 1.22/2.31 | 0 · – |
| 어두운 노출 (인쇄 8/55 DN, 배경 ×0.25, 잡음 4, blur 0.7) | 30 | 100 · 0.94/1.85 | 100 · 1.03/1.96 | 98 · 1.14/2.17 | 38 · 1.47/2.58 |
| 어두운 노출 (인쇄 8/55 DN, 배경 ×0.25, 잡음 4, blur 0.7) | 50 | 100 · 0.43/0.83 | 100 · 0.47/0.84 | 100 · 0.45/0.85 | 100 · 0.95/2.27 |
| 어두운 노출 (인쇄 8/55 DN, 배경 ×0.25, 잡음 4, blur 0.7) | 80 | 100 · 0.33/0.60 | 100 · 0.32/0.61 | 100 · 0.41/0.77 | 100 · 0.58/1.41 |

표 A4-2. 같은 영상에서 OpenCV 4.11.0 대 5.1.0 (SUBPIX, 각 판의 기본 `maxCorrectionBits`: 4.11 은 0, 5.1 은 5, 칸당
28 장). 칸은 검출률 % (4.11 / 5.1) 다.

| 조건 | 변 (px) | 0° | 30° | 50° | 65° |
|---|---|---|---|---|---|
| 잡음 4 DN + blur 1.0 px | 20 | 46 / 93 | 25 / 75 | 7 / 32 | 0 / 0 |
| 잡음 4 DN + blur 1.0 px | 30 | 100 / 100 | 100 / 100 | 82 / 96 | 21 / 68 |
| JPEG q60 + 잡음 4 + blur 0.7 | 20 | 93 / 100 | 75 / 96 | 32 / 82 | 0 / 4 |
| JPEG q60 + 잡음 4 + blur 0.7 | 30 | 100 / 100 | 100 / 100 | 93 / 100 | 57 / 86 |
| 어두운 노출 | 20 | 46 / 89 | 36 / 82 | 4 / 29 | 0 / 0 |
| 어두운 노출 | 30 | 100 / 100 | 100 / 100 | 89 / 96 | 18 / 43 |

50·80 px 는 두 판 모두 모든 칸에서 100 % 였다. 모두 합쳐 SUBPIX 검출은 1344 개 중 4.11 이 1043, 5.1 이 1168 이다. 두 판
모두 틀린 id 가 없었고, 같이 검출한 태그의 모서리 오차는 거의 같다 (예: 30 px·잡음 4·blur 1.0·0° 에서 0.86/1.64 대
0.85/1.64 px) **[ran]** (`bench`, 출력 `ver_cv411`·`ver_cv51`).

표 A4-3. `Dictionary.maxCorrectionBits` 를 명시했을 때 (20 px, SUBPIX, 같은 영상 28 장, 검출 수).

| 조건 | 4.11 (0, 기본) | 4.11 (5 명시) | 5.1 (0 명시) |
|---|---|---|---|
| 잡음 4 DN + blur 1.0 px, 0° | 12 | 27 | 7 |
| 잡음 4 DN + blur 1.0 px, 30° | 5 | 23 | 3 |
| JPEG q60 + 잡음 4 + blur 0.7, 50° | 7 | 26 | 4 |
| 어두운 노출, 0° | 21 | 28 | 15 |

값을 같게 해도 20 px 에서 두 판의 검출 수가 조금 다르고 (27/28 대 24/28 등) 이유는 확인하지 않았다 **[ran]**
(`mcb_probe`).

**증거.**

| # | 사실 | 근거 (파일:줄 또는 probe) | 표시 |
|---|---|---|---|
| 1 | 새 Python 3.11.18 venv 에서 `pip install 'opencv-python-headless>=4.9' numpy` 는 opencv-python-headless 5.1.0.95 와 numpy 2.4.6 을 설치했다. `'numpy<2'` 를 함께 준 dry-run 은 numpy 1.26.4 와 4.11.0.86 을 골랐다. PyPI metadata: 4.12.0.88 은 `numpy<2.3,>=2`, 5.1.0.95 는 `numpy>=2` 를 요구하고, 4.9·4.10·4.11 은 numpy 1.x 를 받는다. M0 설계 검토에서 4.11.0.86 이 numpy 1.26.4 와 2.4.6 둘 다에서 import·검출됨을 확인했다 | pip install·dry-run, PyPI `requires_dist`; pip dry-run (M0 설계 검토) | **[ran]** |
| 2 | minegs 는 지금 cv2 도 AprilTag 코드도 import 하지 않는다. `opencv-python-headless>=4.9` 는 `video` extra 에 pycolmap 과 함께만 있고 `all` 이 `video` 를 담는다. CI core job 이 설치하는 extras 는 `.[dev,e57,export]` 뿐이므로 (CPU torch 는 따로) CI 에 cv2 가 없다. Phase 9 는 trainer venv 의 numpy 를 1.x 로 두고 그 venv 에 `minegs[video]`·`minegs[all]` 을 넣지 않는다고 정했다 | `pyproject.toml:41`, `:60`; `.github/workflows/ci.yml:30`, `:34`; `docs/PHASE9_CONTRACT.md:1734-1737` | **[read]** |
| 3 | `cv2.aruco` 의 AprilTag 사전은 넷이다: `DICT_APRILTAG_16h5` (id 30 개, 4×4 비트), `25h9` (35, 5×5), `36h10` (2320, 6×6), `36h11` (587, 6×6). AprilTag 3 family (tagStandard41h12, tagStandard52h13, tagCircle21h7, tagCircle49h12, tagCustom48h12) 는 없다. 보정 방식은 `CORNER_REFINE_NONE`·`SUBPIX`·`CONTOUR`·`APRILTAG` 다 | `corner_order` (4.9.0, 4.11.0, 5.1.0) | **[ran]** |
| 4 | `Dictionary.maxCorrectionBits` 는 판마다 다르다: 5.1 은 16h5 2, 25h9 4, 36h10 4, 36h11 5. 4.11 과 4.9 는 네 사전 모두 0. Python 에서 쓸 수 있는 속성이다. 반환 모양도 다르다: 하나를 찾으면 ids 가 4.9·4.11 에서 (N,1), 5.1 에서 (N,). 못 찾으면 4.11 은 None, 5.1 은 모양 (0,) 의 빈 배열. corners 는 세 판 모두 (1,4,2) float32 의 tuple | `corner_order`; 세 판 venv 의 반환값 출력 | **[ran]** |
| 5 | 모서리 순서는 보는 방향이 아니라 무늬를 따른다. c0..c3 는 `generateImageMarker(dict, id, side, borderBits=1)` 그림의 왼쪽 위·오른쪽 위·오른쪽 아래·왼쪽 아래이고, 영상 좌표 (y 아래) 에서 시계 방향이다. 4 family, id {0,1,5,13,마지막 ≤ 29} 를 `np.rot90` 으로 0·90·180·270° 돌려도 4.9·4.11·5.1 각각 80/80 행에서 순환 이동 0, id 정확 | `corner_order`, `p_aruco` | **[ran]** |
| 6 | AprilRobotics/apriltag-imgs 공식 PNG 는 OpenCV `generateImageMarker` 그림을 정확히 180° 돌린 것이다 (tag36h11 id 0–13, tag16h5 id 0·1·2·3·5, tag25h9 id 0·1·2·3·5). 세 판 모두 같은 id 로 읽는다. 공식 인쇄물을 바로 세우면 OpenCV 의 c0·c1·c2·c3 는 오른쪽 아래·왼쪽 아래·왼쪽 위·오른쪽 위에 있다 | `official_vs_opencv` | **[ran]** |
| 7 | pupil-apriltags 1.0.4.post11 (AprilTag C 라이브러리) 는 OpenCV 그림을 같은 id 로 읽는다 (16h5 30/30, 25h9 35/35, 36h11 587/587). 모서리는 OpenCV 번호로 p0..p3 = c1, c0, c3, c2 (영상에서 반시계) 다. 검출기를 바꾸면 모서리 번호가 바뀐다 | `corner_order` | **[ran]** |
| 8 | 픽셀 규약. 연속 모서리를 아는 area-integrated 36h11 태그 40 장 (cv2 4.11.0) 에서 참 연속 좌표 − 검출 중심 = (0.476, 0.496) ± 0.059 px, 모서리는 (0.483, 0.500) 이다. 연속 좌표 120.0 에 경계가 있는 검은 사각형의 c0 는 119.6 으로 나온다. 체커보드 모서리도 평균 +0.5 px 였다. 이 이동을 빼면 Theta 태그 중심이 평균 3.06 mm 치우치고 (잡음만의 오차 0.29 mm 의 10 배), 재투영 RMS 는 1.166 → 1.235 mrad 로만 바뀐다 | `probe_px_convention`, `probe_halfpx` (M0 설계 검토); `p_aruco`; `cv_convention2` | **[ran]** |
| 9 | 벤치마크 전체: 9 조건, 24,192 회 검출 (5.1), 틀린 id 0, 모서리 순서 오류 0 | `bench` (출력 `main_cv51`, `main_cv51_dark`) | **[ran]** |
| 10 | 보정 방식의 치우침. NONE 은 반지름 방향 안쪽 −0.5…−0.6 px (blur 에서 −1.0…−1.6 px), 이상적 조건에서도 평균 오차 0.63–0.77 px 다. 경계가 딱딱한 영상에서는 모든 모서리가 정확히 0.707 px (모서리 픽셀의 중심) 어긋난다. CONTOUR 는 모든 크기에서 약 −0.70 px 안쪽이다. APRILTAG 는 세 판 모두 일정한 (+0.43, +0.43) px 이동을 낳고 (30·80·200 px, 0·50°), 그것을 빼면 평균 0.03–0.12 px 다. 다만 6–9 배 느리고 (약 290–415 ms 대 약 45 ms) 작은 크기·급한 각·어두운 조건에서 검출이 떨어진다 (20 px·65° 이상적: 21 % 대 SUBPIX 74 %) | `bench`, `bias_probe` | **[ran]** |
| 11 | SUBPIX 는 평행 이동이 없고 (\|mean dx\|, \|mean dy\| ≤ 0.011 px) 모서리를 반지름 방향 안쪽으로 당긴다: 잡음 없이 −0.12 px (200 px), −0.14 (80 px), −0.29 (30 px); blur 1.0 px 에서 −0.29…−0.74 px; 어두운 노출 20–30 px 에서 최대 −1.1 px | `bias_probe` | **[ran]** |
| 12 | 주변이 태그의 흰색보다 밝을 때 (인쇄 10/55 DN, 배경 110 DN) 흰 여백 1 칸이면 20–30 px 검출이 0 % 다. 50–80 px 의 일부 검출은 id 는 맞지만 모서리가 7–16 px 틀렸다 (80 px·30° 에서 최대 16.23 px). 흰 여백 2 칸이면 30 px 를 100 % (0°)·95 % (30°) 검출했다 | `bench` (출력 `table_cv51`, `table_cv51_dark`) | **[ran]** |
| 13 | 데이터 비트를 뒤집으면 (정면 50 px, SUBPIX) 5.1 은 1–3 비트를 42/42 맞는 id 로 읽고 (모서리 오차 ≤ 0.50 px) 4–10 비트는 거부한다 (0/42). 4.11 (기본 0) 은 1 비트도 거부한다. 10 비트까지 두 판 모두 틀린 id 가 없다 | `bench` (extras) | **[ran]** |
| 14 | 좌우로 뒤집은 태그 (`np.fliplr`) 는 검출되지 않는다: 36h11 0/60, 36h10 0/60, 16h5 0/30 (세 판 모두). 25h9 는 4.x 에서 0/35, 5.1 에서 1/35 가 같은 id 로 읽혔다 | `corner_order` | **[ran]** |
| 15 | 거울상 여유 (cv2 4.11.0, tag36h11). 거울상 코드에서 어느 코드워드까지의 최소 Hamming 거리는 id 186·314·487·548 에서 4 (가장 가까운 것이 자기 자신) 이고, 10 개 id 에서 5 다 (55↔261, 94↔322, 115↔560, 176↔583, 212↔281). maxCorrectionBits 5 × errorCorrectionRate 0.6 = 3 비트를 고치므로, 이 네 id 의 거울상은 비트 오류 하나가 더해지면 자기 id 로 (모서리 순서는 거울상으로) 읽힌다 | `mirror_ids` (M0 설계 검토) | **[ran]** |
| 16 | 부분 가림 (50 px, 20°, SUBPIX, 각 42 장): 한 모서리를 덮은 0.5 칸 얼룩은 42/42 맞는 id 지만 모서리 오차 6.4 px (5.1)·5.0 px (4.11). 1.5 칸 얼룩은 3/42·2/42. 한 변을 따라 0.5 칸 띠는 42/42, 오차 최대 4.9 px. 1.5 칸 띠는 0/42. 가로지르는 0.3 칸 막대 (케이블) 는 23/42·21/42 (최대 3.4 px), 1 칸 막대는 1/42·0/42. 틀린 id 없음. 한 영상의 같은 id 두 장 (멀리 또는 약 100 px 간격) 은 둘 다 반환된다 (20/20, 두 판). OpenCV 는 중복을 없애지 않는다 | `bench` (extras) | **[ran]** |
| 17 | 다른 family. 36h11 태그가 있는 영상 300 장 (절반은 블록 텍스처 배경) 에서 25h9·36h10 사전은 두 판 모두 0 검출. 16h5 사전은 5.1 에서 4 개, 4.11 에서 0 개 오검출. 배경만 있는 블록 텍스처 200 장에서 5.1 의 16h5 오검출 1, 나머지 0. 16h5·25h9·36h10 태그를 36h11 사전으로 읽으면 각각 0/100 | `bench` (extras) | **[ran]** |
| 18 | 3840×2160 프레임 (f=2900, 30°, SUBPIX) 에서 기본 `minMarkerPerimeterRate` 0.03 (최소 둘레 약 115 px) 은 20 px 태그 0/20, 30 px 1/20 (5.1)·2/20 (4.11) 을 검출했다. 0.01 이면 20/20 (5.1), 19–20/20 (4.11). 40 px 는 어느 쪽이든 20/20. 4K 프레임 하나에 약 230 ms (5.1)·약 920 ms (4.11) 였다 (`cv2.setNumThreads(1)`) | `bench` (extras) | **[ran]** |
| 19 | 삼각측량 전 과정 합성: 궤적에서 2.5 m 떨어진 벽의 태그, x ∈ [−7, 7] m 를 0.25 m 마다, 8 yaw × FOV 90 × 1200 px crop (중심마다 태그가 영상 중앙에 가장 가까운 crop 하나), SUBPIX (JPEG q60 + blur 0.7 + 잡음 4), 아는 자세로 DLT + Gauss-Newton. 정면 변별 검출: < 20 px 17 %, 20–30 px 94 %, ≥ 30 px 100 %. 모든 view (태그당 중앙값 36) 를 쓰면 모서리 오차 p50 2.79 / p95 3.55 / 최대 4.31 mm, 태그 중심 p95 0.62 mm. 1 m 마다 스틸 (중앙값 9 view) 이면 모서리 p95 4.18 / 최대 5.13 mm, 중심 p95 0.98 mm | `sim_triang` | **[ran]** |
| 20 | 같은 합성의 무작위 view 부분집합, 모서리 오차 p95. 정확한 자세 k=2: < 2° 304 mm, 2–5° 159, 5–10° 62, 10–20° 37 mm. k=3: 5–10° 35, 10–20° 35, 20–40° 19, ≥ 40° 10.8 mm. 자세 잡음 1.0 mrad / 3 mm, k=3: 110 / 65 / 36 / 15.6 mm. k=2·< 5° 에서도 RMS 는 0.2–0.5 px (정확한 자세 p95 ≤ 0.49) 라서 RMS 로는 나쁜 기하를 알 수 없다 | `sim_triang` | **[ran]** |
| 21 | 재투영 RMS (k ≥ 3, f=600) 의 p50/p95/p99/p99.9: 정확한 자세 0.55/0.78/0.90/1.04 px; 0.5 mrad / 2 mm 0.79/1.06/1.23/1.52; 1.0 mrad / 3 mm 1.09/1.61/1.90/2.58; 1.5 mrad / 5 mm 1.59/2.52/2.97/3.49. 모든 view 를 쓴 중심 오차 p95 는 0.62, 2.39, 2.46, 3.44 mm | `sim_triang` | **[ran]** |
| 22 | M0 설계 검토는 같은 잡음 모형 (모서리 0.5 px/축, 자세 1 mrad / 3 mm) 을 mrad 로 다시 쟀다: 네 촬영의 k=3 부분집합 p99 2.4–3.5 mrad, p99.9 2.8–4.4 mrad, Theta 전 시야 RMS p50 2.81 mrad. 0.1 m 떨어진 두 태그를 한 id 로 합치면 7.7 mrad (iPhone)–18.9 mrad (Theta) | `probe_triang` (M0 설계 검토) | **[ran]** |
| 23 | 큰 오류 (모든 view, 정확한 자세): 0.1–2 m 떨어진 두 태그를 한 id 로 합치면 RMS 7.9–161 px (중앙값 92), 5 m 떨어지면 366–1279 px. 약 36 view 중 하나에 5 px 모서리 오류를 넣으면 태그 RMS 는 0.54–0.78 에서 0.68–0.88 px 로만 오르고, 관측별 최대 잔차는 4.3–5.1 px (깨끗한 태그 1.5–3.8 px) 다 | `sim_triang` | **[ran]** |
| 24 | 검사 사진 PnP 합성: 4032×3024, f=2900, 양쪽 벽 1.5 m 마다 태그 (3.7–9.0 m, 변 50–166 px, 사진당 중앙값 4.5 장), SUBPIX (`minMarkerPerimeterRate` 0.01), SQPNP-RANSAC + LM. 전 해상도 RMS p50/p95/최대: 기준 잡음 0 → 0.27/0.30/0.32 px; 2 mm → 1.43/2.05/2.08 px (p95 0.71 mrad); 5 mm → 4.15/6.13/7.23; 10 mm → 9.1/14.8/21.8. 반 해상도 (f=1450): 0.44/0.64/2.21; 0.85/1.06/1.75; 1.86/2.92/3.17; 4.28/7.27/21.66. 2 mm 에서 자세 오차 p95 는 회전 0.256°, 위치 23 mm. 정확한 기준에서도 `cv2.solvePnPRansac` 은 40 장 중 6 장을 풀지 못했고 (SQPNP·ITERATIVE·EPNP, float32·float64), 같은 점을 plain SQPNP·ITERATIVE 는 0.21–0.27 px 로 풀었다. 원인 (거의 한 평면에서 최소 해의 퇴화) 은 추론이다 | `sim_pnp`, `dbg_pnp3` | **[ran]** |
| 25 | 기하 가시성 모형 (폭 5 m 갱도, 12 MP f=2900, 0.2 m 태그, 변 ≥ 25 px, 촬영자는 폭 어디든, yaw ±75°): 지시서 배치 (벽 교대 6 m 마다 12 장) 는 입사각 60–70° 이하에서 사진당 태그 1–2 장이고 P(≥ 4 장) = 0 % 다. 양쪽 벽 3 m 마다 0–3.5 %, 1.5 m 마다 17 % (≤ 60°)·30 % (≤ 65°)·53 % (≤ 70°) | `vis_pnp` | **[ran]** |
| 26 | 확인하지 않은 것: 실제 렌즈 왜곡과 rolling shutter, 방향성 움직임 blur, 실제 H.264·H.265 bitrate (JPEG q60 은 대용), 인쇄물의 광택 반사, 색 입력 (회색만 시험), 조명 기울기, Python 3.10·3.12, WSL2, pupil-apriltags 의 검출 성능, APRILTAG +0.43 px 의 소스 | probe 범위 | **[inferred]** |

**결정과 STOP 에 주는 영향.**
* P10-4 는 OpenCV `cv2.aruco` 다. 새 extra `tags = ["opencv-python-headless>=4.11,<4.12"]` (#1·#2), `maxCorrectionBits`
  5 와 `errorCorrectionRate` 0.6 명시 (#4, 표 A4-3), `CORNER_REFINE_SUBPIX`, `detectInvertedMarker` false, tag36h11 만 쓴다
  (TH6, §4 D9). 반환 모양 차이 (#4) 는 adapter 하나가 맞춘다 (§6.2). APRILTAG 보정은 쓰지 않는다 (#10).
* 검출 최소 변은 20 px, `minMarkerPerimeterRate` = 80/max(W,H) 이고 ACCEPTANCE 는 30 px 이상을 권한다 (TH5; 표 A4-1, #18).
* 재투영 RMS 는 mrad 로 정의하고 ≤ 4.0 mrad 다 (AD-2, TH4, §4 D2). px 문턱은 f 가 다른 센서 사이에서 옮겨지지 않고,
  1.0 px 는 자세 잡음 1 mrad 에서 좋은 태그의 절반을 거부한다 (#21, #22). 관측별 잔차 gate 는 두지 않는다: 한 관측의
  5 px 오류는 RMS 를 0.1 px 쯤만 움직이고 (#23), 그런 상한은 효과가 작고 오거부를 낳는다 (AD-2).
* 태그는 서로 다른 광학 중심 ≥ 3 과 교차각 ≥ 20° 가 필요하다 (AD-3, TH2, TH3, §4 D2): k=3 에서 5–20° 의 오차는
  20–40° 의 약 2 배이고 RMS 는 나쁜 기하를 보지 못한다 (#20).
* 정합·datum·검사의 점은 `.ctr` 하나다 (AD-4, P10-3, §4 D3): SUBPIX 의 안쪽 치우침 (#11) 이 모서리에 남고 `.ctr` 평균에서
  지워진다 (#19). +0.5 px 변환은 검출 기록에서 한 번만 한다 (#8, AD-6, P10-T6).
* 뒤집은 영상의 검출은 `mirrored` 로 거부하고, 거울상 검출이 정상 이상이면 세트를 거부한다 (#14, AD-16). 거울상 Hamming
  거리가 4 (오류 수정 여유 1 비트) 인 id 186·314·487·548 은 인쇄 비권장이다 (#15; 거부가 아니라 ACCEPTANCE·tag-sheet
  기록의 주석).
* `site tag-sheet` 가 인쇄 원본이다: `generateImageMarker` 무늬, 흰 여백 ≥ 2 칸, 번호는 여백 밖 (#6, #12; P10-3).
  AprilRobotics PNG 는 번호 기준으로 쓰지 않는다. 한 영상의 같은 id 두 검출은 minegs 가 둘 다 버린다 (#16, §6.2, §8).
* PnP 는 SQPNP + LM, 서로 다른 태그 ≥ 3, 비평면 기준 모서리, RMS ≤ 2.5 mrad 이고 사진 태그를 쓸 수 있다 (AD-22, P10-20,
  TH33, §4 D19). 지시서 배치로는 사진당 4 장일 확률이 0 이고 (#25), RANSAC 이 정확한 기준에서도 실패하며, PnP RMS 는
  해상도와 기준 정밀도에 달려 있다 (#24).
* S4 는 PO 가 인쇄한 family 와 생성기를 확인할 때까지 열려 있다 (#3, §13.3 S4, §13.4). 16h5 는 5.1 에서 오검출이 있어
  바람직하지 않다 (#17).
* S5 는 설계로 피한다: 값은 §5.2 의 envelope 로 M0 에 고정하고 현장의 거부는 발견으로 기록한다. S7 에 닿지 않는다
  (검출·삼각측량·PnP 모두 CPU). S6: CI 설치 줄 `.github/workflows/ci.yml:30` 이 바뀐다 (이름 있는 변경, §13.3 S6, §14).

### 2.5 A5 기존 비교 코드

> 지시서 §3: "A5 기존 비교 코드: `eval compare-paths`·`eval sections`·`eval geometry` 가운데 N 센서로 일반화할 수 있는
> 부분과 공통 grid 요건."

**답.** N 센서로 그대로 일반화되는 것은 순수 함수 층이다: `compare_to_reference`, 구간 연산 (`merge_intervals`·
`subtract_intervals`·`finite_runs`), `compare_clouds`, 그리고 실행 플래그를 경로마다 따로 판정하는 방식이다. 이것들을
reduce 로 엮으면 N-way 교집합 비교가 합성 입력에서 동작한다. 반면 `compare-paths` 는 tls·image 두 자리로 고정되어 있다.
지시서가 기대는 "grid 가 다르면 거부" 규칙도 생각보다 약하다. 두 경로 사이의 `_same_grid` 는 축 이름·간격·slab·bin·
frame·station 개수만 비교한다. 그래서 축 파일 sha256 이 달라도, reference 점군이 달라도, station 이 0.5 m 밀린 같은 개수의
grid 라도 통과하고 서로 다른 구간의 부피를 뺀다. 그래서 M3 의 공통 grid 요건은 `compare-paths` 가 아니라 Phase 7 규칙
(series 에서 뽑은 station 목록이 EPS 안에서 같음, 축 digest 같음, `CenterlineRef.frame` 이 `TLS_GLOBAL`, ValidityRule 같음)
에 `compare-runs` 의 "reference 점군 digest 하나" 규칙을 더한 것이어야 한다.

새로 만들 것은 site 단위 grid 와 그 digest, dataset 이 없는 K2·reference 를 다루는 site 단위 단면 처리, 지표마다의
reference 표시, m 단위 bin 별 반경 차, 신뢰구간 모듈, 검사 태그·줄자 지표, 순위 문구 guard, 여러 파일 출력의 write-once
출판이다. 단면 편차는 m 단위 반경 차여야 한다. 면적 오차 (m²) 는 5 cm 평행이동을 보지 못한다. 신뢰구간 코드는 저장소에
없고, 검사 태그 4 장의 percentile bootstrap 은 구간이 넓지 않고 좁아서 실제 포함률이 0.78 이다 (`probe_bootstrap`;
다른 probe 는 0.76·0.77, D17). station 오차가 chainage 를 따라 자기상관이 있으면 iid bootstrap 의 포함률은 0.30 까지
떨어진다. `wording.FORBIDDEN` 은 Phase 8 viewer guard 라서
Phase 10 출력에 그대로 걸 수 없다. site.yaml 쪽에서는 `yaml.safe_load` 가 중복 키를 조용히 덮어쓰고 따옴표 없는 태그
id 를 숫자로 읽는다.

**증거.**

| # | 사실 | 근거 (파일:줄 또는 probe) | 표시 |
|---|---|---|---|
| 1 | `compare-paths` CLI 는 두 자리 (tls·image) 로 고정이다. 자리마다 예측 SectionRecord 와 같은 dataset 의 reference SectionRecord 를 받는다. 영역은 두 dataset 이 함께 선언한 holdout 이거나 명시 `--ranges` (그러면 "diagnostic" note) 다. 출력은 덮어쓰는 `dump_json` 으로 나가므로 write-once 가 아니다 | `minegs/cli/eval_cmd.py:919-1016`; `minegs/cli/_common.py:58-65`; `minegs/eval/compare/paths.py:165-188` | **[read]** |
| 2 | grid 검사는 두 층이다. 한 자리 안에서 `require_same_grid` 는 축 문자열, dataset_id·hash, frame, 간격, 두께, bin, station chainage 를 비교한다. 두 자리 사이에서 `_same_grid` 는 `reference_axis` (문자열)·`interval_m`·`thickness_m`·`angle_bins`·`frame`·`station_count` 만 비교한다. `reference_axis_sha256`, station chainage, reference 점군 digest 는 비교하지 않는다 | `minegs/eval/volume/paired.py:124-159`; `minegs/eval/compare/paths.py:223-243` | **[read]** |
| 3 | `compare_paths` 는 어긋난 세 경우를 받아들였다: (1) 같은 축 이름에 다른 `reference_axis_sha256`, (2) 두 자리의 다른 reference 점군, (3) 개수가 같고 0.5 m 밀린 station 목록 (tls 는 [1, 20], image 는 [0.5, 19.5] 를 적분하고 dV = −19.0). 100 m 밀리면 공통 영역이 비었다 (dV None). station_count 불일치만 거부됐다. 기존 테스트 T29 는 angle_bins 불일치만 본다 | `probe_grid`; `tests/test_phase3_gate.py:814-840` | **[ran]** |
| 4 | 더 엄격한 선례가 있다. `compare_runs` 는 reference 가 `raw_cloud` 이고 어느 예측 digest 와도 다르며 두 쪽에서 같은 `point_sha256` 이기를 요구한다. Phase 7 change-pair 는 series 에서 뽑은 station 목록, `reference_axis_sha256`, `CenterlineRef.frame == TLS_GLOBAL`, 기록된 ValidityRule 을 비교하고, 관측된 bin 만 쓰는 bin 별 반경 차가 있다 | `minegs/eval/compare/runs.py:425-443`; `minegs/eval/change/pair_measure.py:149-171` (간격·두께·bin·frame·station 목록); `minegs/eval/change/pair.py:690-708` (축 sha·`CenterlineRef.frame`); `minegs/eval/change/pair_eval.py:106-133` (ValidityRule) | **[read]** |
| 5 | SectionRecord 는 dataset 하나에 묶인다 (dataset_id, dataset_hash, 축과 그 sha256). frame 은 `Literal["TLS_GLOBAL"]` 이고 SectionSource 에는 잘린 cloud 의 frame 필드가 없다 | `minegs/eval/sections/models.py:138-155` (SectionRecord), `:79-94` (SectionSource) | **[read]** |
| 6 | frame comment 가 없고 3DGS property 를 가진 PLY 는 `UNKNOWN` 으로 읽히고, `to_tls` 는 그것을 `LOCAL_METRIC` 으로 가정해 옮긴다. 경고는 console 에만 나간다. `eval sections` 는 이 경로를 `diagnostic=True` 로 부르고 note 는 SectionRecord 에 남지 않는다. SFM_INTERNAL·SOURCE·BACKEND_INTERNAL 은 거부된다 | `minegs/eval/geometry/evaluate.py:73-82`; `minegs/cli/eval_cmd.py:338`; `probe_frames` | **[ran]** |
| 7 | GeometryReport 는 입력 digest, seed (`compare_clouds` 는 2M 점을 넘으면 seed 0 으로 표본), chainage 별 값을 기록하지 않는다. 영역은 holdout 구간의 (min, max) 뿐이다 | `minegs/eval/geometry/metrics.py:24-33`, `:82-112`; `minegs/eval/geometry/evaluate.py:215-226` (영역) | **[read]** |
| 8 | grid 정의: `Centerline.stations` = `arange(max(start, s_start), min(end, s_end)+1e-9, interval)`. station 유효성은 `min_points=20`, `max_missing_bins = angle_bins // 10` 이고, 두 값 모두 SectionRecord.parameters 에도 `eval sections` CLI 에도 없다 | `minegs/core/centerline.py:146-153`; `minegs/eval/sections/sections.py:84`, `:89-90` | **[read]** |
| 9 | `dataset from-sfm` 은 기본으로 자기 재구성에서 centerline 을 뽑아 쓴다. site centerline 을 주지 않으면 센서마다 축이 다르다. 같은 site 파일로 만든 두 dataset 의 `centerline.csv` 는 서로 바이트가 같지만 (8f44…) site 파일 (0acc…) 과는 다르다 | `minegs/dataset/from_sfm.py:95-97`, `:245-248`; `cl` | **[ran]** |
| 10 | 덮음: 기존 `coverage_fraction` (station ≥ 2 개의 연속 run 길이) 과 station 비율을 비교하면, 모두 유효 1.000 대 1.000, 10 m 구멍 0.859 (station) 대 0.843 (길이, 빈 곳은 29–40 m 의 11 m), 하나 건너 유효 0.507 대 0.000, 다섯째마다 유효 0.211 대 0.000 이다 | `probe_coverage`; `minegs/eval/volume/coverage.py:227-259` (`finite_runs`), `:303-340` (`coverage_fraction` `:333`) | **[ran]** |
| 11 | N-way 비교는 센서마다 `compare_to_reference` 의 적분 구간을 `_intersect` 로 reduce 한 뒤 공통 영역에서 다시 재면 된다: 공통 [(0, 29), (40, 70)], 비율 0.843, 1 % 선형 스케일은 부피 상대오차 2.01 %, reference 대 자기 자신은 0. 한 site reference series 를 여러 센서 dataset 에 쓰는 것은 `require_same_grid` 의 dataset_id 일치로 거부된다 | `probe_nway`; `minegs/eval/volume/paired.py:133-134` | **[ran]** |
| 12 | 단면 면적은 5 cm 횡·수직·축 방향 이동을 보지 못한다 (중앙 dA/A +0.002 / −0.001 / −0.002 %). bin 별 반경 \|dr\| 는 횡·수직 이동을 본다 (중앙값 34.5 / 37.0 mm, p95 50 mm). 축 방향은 못 본다 (1.5 mm). 1 % 스케일은 면적 +2.01 %, R = 2.5 m 에서 평균 반경 +25 mm 다. 40 만 점 갱도를 네 번 자르는 데 약 2 s 였다 | `probe_translation` | **[ran]** |
| 13 | minegs 에는 bootstrap 이나 신뢰구간 코드가 없다 | `minegs/` grep (`bootstrap\|confidence_interval\|resampl`) | **[ran]** |
| 14 | 검사 태그 3D RMSE (축마다 σ 1 cm) 의 95 % percentile bootstrap 포함률은 n=4/6/8/14 에서 0.781/0.828/0.854/0.895 다. n=4 의 중앙 폭은 9.8 mm 이고 참 RMSE 는 17.3 mm 라서 구간은 넓지 않고 좁다. chi² 구간 (평균 0 iid 정규 모형) 은 n=4 0.953, n=8 0.952 이고, 공통 치우침 1 cm 에서도 0.964/0.955 다 (percentile 0.762/0.865). AR(1) station 71 개의 평균 오차: iid bootstrap 0.946/0.726/0.296 (ρ 0/0.5/0.9), moving-block bootstrap (L=10) 0.885/0.842/0.605 | `probe_bootstrap`, `probe_bootstrap2` | **[ran]** |
| 15 | `wording.FORBIDDEN` 은 Phase 8 viewer guard (before\|after\|epoch\|change\|diff\|Δ\|excavat\|merge\|validat) 다. `build_scene` 의 AssertionError 와 Phase 8 테스트가 강제한다. 순위어는 들어 있지 않다 | `minegs/viz/wording.py:16-20`; `minegs/viz/scene.py:736-738` | **[read]** |
| 16 | FORBIDDEN 은 센서 비교가 자연스럽게 쓰는 말 (색 보정 'after', 'Δ', 'validation', 'changed', 'diff') 을 잡고, 시험 입력 'best'·'winner'·'most accurate'·'superior' 는 잡지 않는다. `\b` 를 쓴 한국어 패턴은 시험 입력 '최고의'·'우수한'·'가장 정확한' 을 놓친다. 부분 문자열로 잡으면 광업 용어 '우수 유입량'·'최고점' 도 걸린다. `\bmost accurate\b` 는 'most-accurate' 를 놓친다. scratch 사본에서 순위어를 FORBIDDEN 에 더해도 Phase 8 viewer·layers·h1_sample·export·viewer_guard 테스트 208 개가 통과했다 | `probe_wording`; scratch pytest | **[ran]** |
| 17 | `yaml.safe_load` 는 중복 키의 마지막 값을 조용히 쓴다 (`split.check` 가 `['T01']` 이 됨). 따옴표 없는 id 는 07 → 7, 08 → '08', 010 → 8 (8 진수), 1e3 → '1e3', no·off → False 로 읽힌다. `load_structured` 를 직접 부르면 cp949 는 UnicodeDecodeError, 대문자 `.YAML` 접미사는 JSON 으로 읽혀 JSONDecodeError 다 (`VersionedModel.load` 는 둘 다 ContractError 로 감싼다) | `probe_textio`, `p_yaml`; `minegs/core/config.py:147-152`; `minegs/core/textio.py:17-27` | **[ran]** |
| 18 | `VersionedModel` (extra=forbid) 은 NaN·inf 를 받는다. `model_dump(mode='json')` + `json.dumps` 경로는 비표준 `NaN` 을 쓰고, `'4'`·`'0.01'` 같은 문자열은 숫자로 바뀐다 | inline probe; `minegs/core/config.py:132-142` | **[ran]** |
| 19 | 덮어쓰지 않는 쓰기는 `cli/eval_cmd._write_once`·`_publish` (O_EXCL 임시 파일 + `os.link`, 안 되면 `open('xb')`) 하나뿐이다. 다른 `.partial` 도우미는 덮어쓰는 `os.replace` 나, 존재 검사 뒤 디렉터리 rename 을 쓴다. probe 에서 `os.replace` 는 덮어썼고, 비어 있는 기존 디렉터리 위로의 디렉터리 rename 은 성공했다. `VersionedModel.save` 도 덮어쓴다. `eval register` 는 `--overwrite` 없이는 비어 있지 않은 출력 디렉터리를 거부하지만 write-once 는 아니다 (§2.10) | `minegs/cli/eval_cmd.py:720-808`; `minegs/core/config.py:132-142`; `minegs/eval/register/run.py:211-213`; `wo` | **[ran]** |
| 20 | `REQUIRED_EXECUTION` 은 두 경로 이름을 키로 하고 경로마다 따로 판정한다 (합친 dict 로 판정하지 않음). 센서 종류마다로 일반화할 수 있다. K2 vendor 출력에는 minegs 실행 플래그가 없다 | `minegs/eval/compare/paths.py:47-55`, `:293-314` | **[read]** |
| 21 | holdout 은 manifest 의 GeometryHoldout 에서 온다. `compare-paths` 는 두 dataset 이 같고 비어 있지 않은 holdout 을 선언하기를 요구하고, Phase 3 AD-2 규칙 5 는 비교를 같은 grid·공통 구간으로 정의한다. 네 센서 dataset 이 holdout 하나를 공유하기는 어렵고 K2 에는 dataset 이 없다 | `minegs/core/manifest.py:84-95`; `minegs/eval/compare/paths.py:165-188`; `docs/PHASE3_CONTRACT.md:236-238` | **[read]** |

**결정과 STOP 에 주는 영향.**
* `compare-sensors` 가 모든 series 를 묶인 표면·점군에서 직접 자르고, SectionRecord·GeometryReport JSON 입력은 거부한다
  (#5, #7; AD-18, §4 D12). grid 는 site grid 하나이고 `interval_m` 1.0, `thickness_m` 0.1, `angle_bins` 180, ValidityRule
  `min_points` 20·`max_missing_bins` 18 을 M0 에 고정한다 (#8; TH21, TH22). grid 일치는 Phase 7 식 정체 규칙과 reference
  sha 하나로 판정한다 (#2–#4; §4 D13).
* 주 단면 지표는 bin 별 반경 차 `dr` (m) 이고 면적 오차는 보조다 (#12; AD-18, §4 D14).
* 공통 영역은 reference 를 포함한 모든 센서의 유효 run 교집합이고, 0.5 하한은 공통 길이 비율에 적용한다 (#10, #11;
  P10-10, TH23).
* 신뢰구간 방법은 통계마다 합성 포함률로 고정한다: 검사 태그 chi²(3n), station moving-block bootstrap, 사진 순서통계
  (#14; P10-21, TH25, TH26, TH35, §4 D17). 이것으로 S5 를 피한다.
* 순위 문구는 FORBIDDEN 에 더하지 않고 별도 `RANKING` 패턴으로 막는다 (#15, #16; P10-22, AD-25, §4 D18). FORBIDDEN 과
  Phase 8 테스트는 그대로다 (S6).
* 쓰기는 새 `minegs/core/publish.py` (O_EXCL + link, 레코드 마지막) 로 하고 `--out-root DIR` → `DIR/<id>/` 다 (#19;
  AD-14, P10-26, §4 D10·D11). `eval_cmd._write_once` 는 옮기지 않으므로 Phase 7 계약의 인용이 유효하다.
* site.yaml 로더는 어느 깊이의 중복 키도, 문자열이 아닌 id 도 거부한다 (#17; AD-27). 유한하지 않은 값은 직렬화하지 않는다
  (#18, §8).
* S2 를 피한다: site reference 하나를 여러 dataset 에 쓰려고 `require_same_grid` 의 dataset_id 일치 (#11) 를 풀지 않고,
  site 단위 새 코드가 직접 자른다. S8: O-18 은 코드에 없다 (§2.8).

### 2.6 A6 검사 사진 렌더

> 지시서 §3: "A6 검사 사진 렌더: 학습된 모델을 임의 자세·임의 intrinsics 로 렌더하는 기존 코드가 있는가. GPU 가 필요한
> 곳과 CPU 테스트에서 렌더러를 주입할 자리."

**답.** 학습된 모델을 임의 자세·임의 intrinsics 로 RGB 렌더하는 코드는 없다. 가장 가까운 것은 `eval render-depth` 의
`GsplatDepthRenderer` 다. 이 렌더러는 dataset `sparse/0` 의 자세만 돌고, 색을 0 으로 넣어 ED 깊이만 내며, alpha 는 깊이를
NaN 으로 가리는 데만 쓰고 돌려주지 않는다. 한 번도 실행된 적이 없다. `eval render` 는 밖에서 만든 PNG 로 지표만 계산한다.
GPU 가 필요한 곳은 gsplat `rasterization` 하나다. CUDA 가 없으면 `require_available` 이 NoGpuError 를 내고, gsplat 1.5.3 은
CPU 에서 rasterization 을 할 수 없다. CPU 테스트는 `DepthRenderer` ABC 를 상속한 렌더러를 `render_depths(renderer=)` 와
`Workflow.execute(renderer=)` 로 주입하고, 주입 여부를 `real_renderer_execution` 으로 기록한다. M4 도 같은 모양의
`ViewRenderer` 주입 자리를 새로 두면 된다. 입력은 검증된 Gaussian 모델, 연속 규약 pinhole K, cam_from_model SE3, 크기이고
출력은 RGB 와 alpha 다. gsplat 은 OpenCV 왜곡을 `with_ut=True` 에서만 받는데 minegs 는 `with_ut=False` 를 강제하므로 사진을
먼저 왜곡 편다. OpenCV 보정 K 는 정수 중심 규약이라 cx·cy 에 0.5 를 더해야 한다. `metrics.py` 의 PSNR·SSIM 은 마스크·
모양·dtype·범위 검사가 없고, `tests/test_eval.py` 가 `psnr(a,a) == inf` 를 단언하므로 기존 함수를 고치면 S6 이다. 마스크를
쓰는 함수를 새로 더해야 한다. 색 보정값을 주 지표로 하는 P10-7 은 Phase 4 계약과 부딪히므로 별도 이름과 별도 claim 이
필요하다. S7 은 주입으로 피할 수 있다.

**증거.**

| # | 사실 | 근거 (파일:줄 또는 probe) | 표시 |
|---|---|---|---|
| 1 | eval 의 gsplat 호출은 `GsplatDepthRenderer` 하나다 (render_mode ED, 색 0, classic, pinhole, near 0.01). alpha 는 깊이를 NaN 으로 가리는 데만 쓰이고 반환되지 않는다 | `minegs/eval/surface/render.py:87-196` (색 `:163`, alpha `:192-195`) | **[read]** |
| 2 | `render_depths` 는 dataset `sparse/0` 의 view (또는 chunk 의 run_views) 만 각 카메라 해상도로 렌더한다. `DepthRenderer.render` 자리 자체는 임의의 cameras·images dict 를 받으므로 제약은 orchestrator 에 있다 | `minegs/eval/surface/render.py:588-625` | **[read]** |
| 3 | `GsplatDepthRenderer` 는 실행된 적이 없다. CUDA 가 없으면 `require_available` 이 NoGpuError 를 내고 대체 경로가 없다 | `minegs/eval/surface/render.py:20-22`, `:112-132` | **[read]** |
| 4 | `eval render` 는 렌더하지 않는다. 미리 렌더한 PNG 를 읽고, 짝이 없는 영상을 조용히 건너뛰며, EXIF 방향을 적용하지 않고, 크기 검사와 해시 결속이 없다 | `minegs/cli/eval_cmd.py:882-916` (건너뛰기 `:904`, `Image.open(...).convert("RGB")` `:906-907`) | **[read]** |
| 5 | gsplat 1.5.3 은 CPU 경로가 없다: `import gsplat` 은 되지만 `_C` 가 None 이고 CPU tensor 의 rasterization 은 AttributeError 다. OpenCV 왜곡 (radial·tangential·thin-prism, fisheye) 은 `with_ut=True` (3DGUT, packed False) 에서만 받고, `with_ut=False` 에 radial_coeffs 를 주면 AssertionError 다 | `gsplat_cpu` | **[ran]** |
| 6 | minegs 는 모든 run 에 `with_ut=False`·pinhole 을 고정하고 (`RENDERER_ASSUMED`) 그것을 바꾸는 profile 을 거부한다. depth 렌더러는 PINHOLE·SIMPLE_PINHOLE 밖의 카메라를 거부한다 | `minegs/train/backends/gsplat.py:108-116`, `:369-375`; `minegs/eval/surface/render.py:346-348` | **[read]** |
| 7 | gsplat classic rasterizer 는 픽셀을 (j+0.5, i+0.5) 에서 잰다 (연속 규약, COLMAP·Phase 4 와 같음). OpenCV 모서리는 정수 중심 규약이다: area-integrated 체커보드에서 참 연속 좌표 − 검출 = 평균 (+0.5, +0.5) px. 그래서 OpenCV 보정 K 는 gsplat 에 주기 전에 cx·cy 에 0.5 를 더해야 한다. INTER_AREA 2 배 축소는 연속 사상 x → x/2 를 지킨다 | `gsplat:gsplat/cuda/csrc/RasterizeToPixels3DGSFwd.cu:62-63`; `cv_convention2` | **[read]**, **[ran]** |
| 8 | CPU 테스트는 `DepthRenderer` ABC 로 렌더러를 주입한다 (FakeRenderer, StandInRenderer, TunnelDepthRenderer). e2e stage 는 `real_renderer_execution = ctx.renderer is None` 을 기록한다 | `tests/test_depth_render.py:51-126`; `minegs/e2e/stages.py:609` | **[read]** |
| 9 | 모델 입력에 다시 쓸 수 있는 검사: `require_metric_outputs`, `require_reproducible_render`, `require_pinned_backend`, `check_checkpoint_blob` | `minegs/eval/surface/render.py:199-233`, `:246-269`, `:403-426`, `:475-503` | **[read]** |
| 10 | `load_gaussians` 는 엄격하다: `comment minegs frame=` 밖의 comment, float 아닌 property, 모르는 property 를 거부하고, frame comment 가 없으면 `UNKNOWN` 이다. 그래서 제3자 (K2) 3DGS PLY 는 그대로는 거부되거나 `UNKNOWN` 으로 읽힐 것이다. `PointCloud.transformed` 는 xyz·quaternion·log-scale 은 돌리지만 SH 계수 `f_rest_*` 는 돌리지 않는다 | `minegs/viz/gaussians.py:87-136` (float 아닌 property `:113-117`, 모르는 property `:134-136`); `minegs/core/pointcloud.py:78-99` | **[read]** |
| 11 | Gaussian 대신 카메라를 옮기는 것은 정확히 같다: numpy stand-in 으로 model_A 를 cam_from_A 에서, model_B = T_BA · model_A 를 cam_from_A ∘ T_BA⁻¹ 에서 렌더하면 max\|Δrgb\| = 0.0, max\|Δalpha\| = 0.0 이다 (model_B 를 옛 자세에서 렌더하면 0.64 차이) | `renderer_seam` | **[ran]** |
| 12 | 실제로 Gaussian 을 splat 하는 CPU stand-in 은 싸다: 단순 numpy classic-EWA splatter (eps2d 0.3, alpha clamp 0.99, SH 차수 0) 가 Gaussian 3000 개를 80×60 으로 0.05 s 에 렌더했다 | `renderer_seam` | **[ran]** |
| 13 | `metrics.py` 의 psnr·ssim 은 [0,1] float 나 uint8 (/255) 를 가정하고 마스크·모양·dtype·NaN 검사가 없다. SSIM 은 영상 전체의 Gaussian 창 (σ 1.5) 채널 평균이다. `lpips()` 는 부를 때마다 `lpips.LPIPS(net)` 를 새로 만든다. RenderReport 의 claim 기본값은 `render_quality` 다 | `minegs/eval/render/metrics.py:12-88` | **[read]** |
| 14 | 조용한 실패: uint16 입력은 PSNR −62.1 dB (uint8 로는 34.2 dB), 0..255 float 는 −13.9 dB. (H,W,3) 대 (H,W,1) 은 오류 없이 broadcast 되고 (9.5 dB) ssim 은 같은 쌍에서 IndexError. NaN 픽셀 하나면 PSNR·SSIM 이 NaN. 자르지 않은 > 1 렌더는 PSNR 을 11.4 → 7.2 dB 로 낮춘다. `psnr(a,a)` 의 inf 는 `dump_json` 에서 비표준 `Infinity` 로 쓰인다. 기존 테스트가 `psnr(a,a) == inf` 를 단언한다 | `metrics_probe`; `tests/test_eval.py:224-228` | **[ran]** |
| 15 | minegs ssim 은 scikit-image 의 Wang 2004 SSIM 과 0.0011 안에서 맞는다 (0.8337 대 0.8326, 0.9866 대 0.9868, 0.9935 대 0.9936). PSNR 은 같다. scipy 창은 13 px (truncate 4.0) 이고 흔한 값은 11 px 다 | `ssim_cmp_a`, `ssim_cmp_b` | **[ran]** |
| 16 | 마스크가 필요하고 그 문턱이 중요하다. 덮음 구멍이 있는 합성 모델은 마스크 없는 PSNR 이 34.6 → 14.4 dB 로 떨어졌다. 공통 마스크 alpha ≥ 0.5 만 쓰면 경계 픽셀이 검은 배경을 섞어 30.7 대 34.1 dB 가 남았고, 2 px 깎기로 사라졌다 (34.02 대 34.03). alpha ≥ 0.9 이면 차이가 1.2 dB 이고 1–2 px 에서 사라졌다. 깎기는 공통 면적을 줄인다 (2 px 에서 0.506 → 0.319, 장면이 성겨서 절대값은 대표성이 없다) | `renderer_seam` | **[ran]** |
| 17 | 아는 교란의 PSNR 은 CPU 에서 잴 수 있다: Gaussian 잡음 σ 0.02 는 34.04 dB (해석값 33.98 dB). 채널별 affine 색 보정을 render → photo 로 맞추면 순수 전역 affine 색 변화가 완전히 지워진다 (24.2 → 317.8 dB). 그래서 보정값은 노출·화이트밸런스 차이를 정의상 보지 못한다 | `metrics_probe`, `renderer_seam` | **[ran]** |
| 18 | Phase 4 계약은 upstream `cc_psnr`·`cc_ssim`·`cc_lpips` (GT 에 affine 색 보정을 맞춘 값) 를 held-out render quality 로 보고하지 말라고 적는다 | `docs/PHASE4_CONTRACT.md:133-134` | **[read]** |
| 19 | iPhone 스틸은 흔히 Display-P3 HEIC 이고 EXIF 방향 태그가 있다. PIL `Image.open` 은 EXIF 방향을 적용하지 않고, minegs venv 에는 HEIC 디코더가 없다. 실파일로 확인하지 않았다 | `minegs/cli/eval_cmd.py:906-907` | **[inferred]** |

**결정과 STOP 에 주는 영향.**
* M4 는 새 `ViewRenderer` 주입 자리를 쓰고 (#2, #8), G1 은 numpy splat stand-in (#12) 과 StandInRenderer 를 쓰며 gsplat
  rasterization 을 import 하지 않는다 (AD-22, §10.2). 그래서 S7 에 닿지 않는다 (§13.3 S7).
* 사진을 먼저 왜곡 펴고, 함수 하나 `to_continuous(K)` 가 cx·cy 에 0.5 를 더한다 (#7; AD-6, P10-8, P10-T98). 렌더러는 왜곡
  계수를 받지 않는다. `RENDERER_ASSUMED`·`RENDERABLE_CAMERA_MODELS` 를 넓히지 않으므로 S2 에 닿지 않는다 (#5, #6).
* 렌더 입력은 run 의 `point_cloud/*.ply` 이고 #9 의 검사를 그대로 쓴다 (P10-15). 가져온 K2 3DGS 는 profile 일치 규칙에서
  빠지고, #10 의 로더·SH 문제는 K2 자료가 온 뒤 정한다 (§2.7, P10-9 (b)).
* `metrics.py:12-88` 과 `eval render` 는 그대로 두고, 마스크를 쓰는 `psnr_masked`·`ssim_masked`·`lpips_masked`·
  `colour_fit` 를 끝에 더한다 (#13–#15; AD-23). 기존 테스트 (#14) 는 바뀌지 않는다 (S6).
* 마스크 상수는 합성 근거로 M0 에 고정한다: τ_alpha 0.9, 측정 해상도에서 2 px 깎기, SSIM 은 6 px 더 (TH30), 사용 비율
  하한 0.10 (TH32), 측정 해상도 s = 8 (TH29, P10-27). 렌더 q = 4 는 근거가 추론인 처리 상수로 M0 에 고정한다 (TH29,
  AD-31). 값은 현장 렌더를 본 뒤 바꾸지 않는다 (S5).
* 색 보정값은 `psnr_cc`·`ssim_cc`·`lpips_cc` 라는 별도 이름이고 `Claim.RENDER_QUALITY` 가 아니며, 원본 옆에 기록한다
  (#17, #18; P10-7, TH36, §4 D21).
* HEIC·HEIF·DNG·TIFF 는 안내와 함께 거부하고, sRGB 가 아닌 ICC 는 sRGB 로 바꾸고 기록하며, EXIF 방향을 적용한다 (#19;
  P10-24).

### 2.7 A7 K2 파일

> 지시서 §3: "A7 K2 파일: PO 가 준 파일 목록만으로 형식, 단위, 좌표계, 표준 3DGS PLY 여부, 원시 이미지·자세 유무를
> 적는다. 목록이 오기 전에는 "자료 대기"."

**자료 대기.** PO 는 아직 K2 내보내기의 파일 목록을 주지 않았다 (지시서 §1, §10). 이 항목에는 증거 표가 없다.

목록이 오면 답할 것.
* 형식: 확장자와 종류 (LAS·LAZ·PLY·E57, 표준 3DGS PLY, 독자 포맷).
* 단위와 스케일: 헤더가 단위를 확정하는가 (LAS 는 CRS 선형 단위 (WKT 또는 GeoKeys) 와 scale·offset, E57 은 표준상 m
  **[inferred]**, PLY 헤더에는 단위 필드가 없다).
* 좌표계: K2 자체 frame 인가, 표기된 CRS 인가.
* 표준 3DGS PLY 여부: `f_dc_*`·`f_rest_*`·`opacity`·`scale_*`·`rot_*` 속성을 갖는가 (지시서 §5).
* 원시 이미지·파노라마·자세 (궤적) 가 있는가. 점 속성 (색·intensity·시각) 은 무엇인가 (지시서 §5).
* 독자 포맷 (`.lcc` 등) 뿐이면 S3 이고 작업을 멈춘다 (§13.3 S3).

목록을 받은 뒤의 답은 지시서 §5 의 1 단계에 따라 `docs/PHASE10_K2_AUDIT.md` 에 쓰고, freeze 된 이 절은 바꾸지 않는다
**PO 확인**.

M2 가 기대는 것.
* P10-9 범위: A7 뒤에 정한다. 추천은 (a) 점군, 있으면 (b) 표준 3DGS PLY 이고 (c) 원시 이미지 학습은 Phase 11 이다.
* P10-12: A7 이 LAS·LAZ 를 보일 때만 `k2 = ["laspy[lazrs]"]` extra 를 더하고, 상한 버전은 numpy 1.26 에 대한 pip dry-run
  으로 정한다. 지금 `pyproject.toml` 에는 laspy 가 없다.
* K2ImportRecord (§6.12) 와 MetricRegistrationRecord (§6.11): K2 는 측정 SE3 레코드 하나로만 `TLS_GLOBAL` 에 들어가고,
  gate 는 P10-29 (b) 와 TH20 이다. `eval register` 는 metric→metric SE3 를 맞출 수 없다 (§2.1 #18).
* K2 에 파노라마·자세가 없으면 태그 좌표는 사람이 찍은 `picked_by_human` CSV 로 받는다 (§6.7, TH14).
* M3·M4 의 K2 규칙은 M2 import 레코드 스키마에 달려 있다 (§13.4). 이미 알려진 제약: `load_gaussians` 는 제3자 3DGS PLY 를
  그대로 받지 않을 것이고 SH 회전이 없다 (§2.6 #10). 지금 코드에서는 K2 frame 의 태그 CSV 와 `SOURCE` 라벨 K2 점군을
  `eval register` 에 함께 넣으면 claim 이 허용된다 (§2.8 #9). 그래서 K2 는 M2 레코드로만 받는다 (AD-26).

### 2.8 A8 Phase 9 O-18 의 상태와 Phase 10 이 reference 를 쓰는 자리

> 지시서 §3: "A8 Phase 9 O-18 의 상태와 Phase 10 에서 reference 를 쓰는 모든 자리."

**답.** O-18 은 `441b2f0` 의 Phase 9 계약에서 결정되어 있다 (§5.1 2b, §14 R20, V-T62·V-T63, 구현은 V1). 규칙은 reference
자리 둘 (`eval geometry --tls-ply`, `eval register --reference-ply`) 에서 `SFM_INTERNAL` 과, frame comment 없이 3DGS
property 를 가진 `UNKNOWN` 을 거부하는 것이다. 그러나 코드에는 아직 없다. 코드는 `80c8013` 과 `441b2f0` 에서 같고, 감사
probe 에서 `SFM_INTERNAL` reference 와 opacity 를 가진 `UNKNOWN` reference 는 `eval geometry --diagnostic` 에서 note 만
남기고 exit 0 으로 mm 숫자를 냈으며 `geometry.json` 에는 그 사실이 남지 않았다. `register_sfm --reference-ply` 는 아무 말
없이 `registration.json` 을 쓰고 claim 을 허용했다. 그래서 S8 에 닿는다. M0 은 막지 않고 M3 를 막는다.

O-18 이 덮지 않는 Phase 10 자리가 더 크다. reference 단면 (`eval sections`) 에는 reference 검사가 없고, frame 없는 xyz 는
`LOCAL_METRIC` 으로 가정되며 다른 dataset 의 `LOCAL_METRIC` 은 note 도 없이 통과한다. `compare-paths` 는 reference 가 예측
자신인지, 경로마다 같은 reference 인지, 축 sha 가 같은지 보지 않는다. `--targets-tls` CSV 와 centerline CSV 에는 frame 이
없다. O-18 이 일부러 base 동작을 남긴 `SOURCE`·`LOCAL_METRIC`·frame 없는 xyz reference 도 그대로다. 특히 K2 좌표계의 태그
CSV 와 `SOURCE` 라벨 K2 점군을 함께 넣으면 claim 이 허용되는 정합이 만들어지고, 이것은 O-18 이 구현된 뒤에도 남는다.
근본 원인은 frame 문자열이 datum 을 식별하지 못한다는 점이다: `TLS_GLOBAL` 은 어느 측량인지, `LOCAL_METRIC` 은 어느
dataset 인지 말하지 않는다. 실데이터 E57 에서 `TLS_GLOBAL` reference PLY 를 만드는 명령도 없다. 그래서 더 엄격한 거부는
기존 명령을 고치지 않고 Phase 10 의 새 명령 안에 둔다. 기존 명령을 O-18 이상으로 조이면 기존 테스트와 V-T62·V-T63 의
"판정 불변" 단언이 깨진다 (S6).

**증거.**

| # | 사실 | 근거 (파일:줄 또는 probe) | 표시 |
|---|---|---|---|
| 1 | O-18 은 PO 가 2026-12-16 에 추천대로 결정했고 Phase 9 계약에 규칙으로 들어 있다: §5.1 2b, reference 자리 표, V-T62·V-T63, 상태 "DECIDED (§5.1 2b, R20); NOT IMPLEMENTED (V1, V-T62·V-T63)", O-18 행, Phase 9 §13.4 F15 (PO 확인 남음), Phase 9 §14 R20 | `docs/PHASE9_CONTRACT.md:849-886`, `:911-915`, `:1512-1513`, `:1772`, `:1937`, `:1972`, `:2003` | **[read]** |
| 2 | 결정된 규칙: reference 가 `SFM_INTERNAL` 이거나, `UNKNOWN` 이면서 `f_dc_0`·`opacity`·`scale_0`·`rot_0` 가운데 하나라도 가지면 `eval geometry --tls-ply` 는 `--diagnostic` 에서도, `eval register --reference-ply` 는 언제나 거부한다 (exit 2, 출력 전). 나머지 reference (`TLS_GLOBAL`, `LOCAL_METRIC`, 3DGS property 없는 `UNKNOWN`, `SOURCE`, 다른 문자열) 는 base 동작 그대로다 (Phase 9 §13.4 F15 (d)). ICP target 은 기존 `TLS_GLOBAL` 요구를 지킨다 | `docs/PHASE9_CONTRACT.md:849-886` | **[read]** |
| 3 | #34·#31 은 `80c8013` 에 대해 코드도 테스트도 바꾸지 않았다. 그래서 O-18 은 코드에 없다. `eval geometry` 의 reference 판정은 `--diagnostic` 에서 note 만 남기고, `register_sfm` 은 `--reference-ply` 를 frame 검사 없이 읽는다 | `git diff --stat 80c8013 441b2f0 -- minegs tests` (빈 출력); `minegs/eval/geometry/evaluate.py:197-213`; `minegs/eval/register/run.py:166-177` | **[ran]** |
| 4 | 지금 `evaluate_geometry(diagnostic=True)` 는 `SFM_INTERNAL`, `UNKNOWN` xyz, `UNKNOWN` + opacity, `SOURCE`, `LOCAL_METRIC` 라벨 reference 를 "not TLS_GLOBAL" note 와 함께 받고 숫자를 낸다. 같은 dataset 의 진짜 `LOCAL_METRIC` reference 는 변환 없이 비교된다 (acc 중앙값 1000 mm = max_dist 상한). 5 m 어긋난 `TLS_GLOBAL` 라벨 reference 에는 note 가 없다 (482.8 mm) | `probe_ref` | **[ran]** |
| 5 | CLI `eval geometry --diagnostic --out` 에 `SFM_INTERNAL` reference 를 주면 exit 0 이고, `geometry.json` 은 `TLS_GLOBAL` reference 실행과 구별되지 않는다: 같은 키, frame 은 상수 기본값 `TLS_GLOBAL`, reference 경로·sha·frame 없음. 경고는 stdout 에만 나온다 | `probe_cli_geom`; `minegs/eval/geometry/metrics.py:24-33`; `minegs/cli/eval_cmd.py:271` | **[ran]** |
| 6 | `register_sfm` 은 `SFM_INTERNAL`·`UNKNOWN` xyz·`UNKNOWN` + opacity·`SOURCE` 라벨 reference (같은 좌표) 로 `registration.json` 을 쓰고 claim 을 허용한다 (rmse 0.0127 m, `TLS_GLOBAL` 과 같음). 7 m 어긋난 `LOCAL_METRIC` reference 도 레코드는 쓰고 claim 은 gate 가 거부한다. 레코드는 reference 의 파일 이름과 sha256 만 갖고 frame 은 갖지 않는다 | `probe_ref`; `minegs/eval/register/run.py:236-237`; `minegs/eval/register/models.py:104-116` | **[ran]** |
| 7 | ICP target 은 frame 검사를 받는다: `SFM_INTERNAL`·`UNKNOWN` `icp_target_ply` 는 reference 를 읽기 전에 거부된다. `--reference-ply` 가 없으면 `TLS_GLOBAL` ICP target 이 진단 reference 가 되므로 잔차가 support 기하 위에서 재어진다. `icp_ranges_m` 은 사용자 선언이고 target 범위와 대조되지 않는다 | `probe_ref`; `minegs/eval/register/run.py:127-134`, `:166-170` | **[ran]** |
| 8 | `eval sections` (M3 의 "reference 단면" 생산자) 에는 reference 전용 검사가 없다. cloud 를 diagnostic PRED 로 풀고, `to_tls` 는 `TLS_GLOBAL` 은 통과, `LOCAL_METRIC`·`UNKNOWN` 은 이 dataset 의 `T_tls_from_local` 로 옮기고, 나머지는 거부한다. SectionRecord.frame 은 `Literal["TLS_GLOBAL"]` 이고 raw_cloud 의 SectionSource 는 cloud 의 frame 을 기록하지 않는다. probe 에서 0.30 m 떨어진 다른 dataset 의 `LOCAL_METRIC` cloud 는 note 없이 받아졌고 (13/13 유효), `TLS_GLOBAL` 좌표의 frame 없는 xyz 는 `LOCAL_METRIC` 으로 가정되어 0/13 유효였다. `UNKNOWN` + opacity 는 지금 받아지고, Phase 9 R15 가 V1 에서 거부한다 | `minegs/cli/eval_cmd.py:338`; `minegs/eval/geometry/evaluate.py:73-82`; `minegs/eval/sections/models.py:79-94`, `:155`; `probe_ref`, `probe_ref2` | **[ran]** |
| 9 | `--targets-tls` 는 frame 없는 `id,x,y,z` CSV 다. K2 frame CSV (측량을 2 m·3° 강체로 옮긴 것) 와 `SOURCE` 라벨 (또는 `TLS_GLOBAL` 로 바꾼) K2 점군을 `--reference-ply` 로 주면 참 frame 과 같은 rmse 로 claim 이 허용된다. `SOURCE` 는 O-18 뒤에도 받아진다 (Phase 9 §13.4 F15 (d)) | `probe_ref2`; `minegs/eval/register/initial_alignment.py:17-25`; `minegs/cli/eval_cmd.py:152-153` | **[ran]** |
| 10 | `compare_paths` (라이브러리) 는 예측 자신의 cloud 에서 자른 reference (중앙 \|dA\| = 0.0), 두 경로의 다른 reference, 축이 다른 두 dataset (축 sha 는 다르고 문자열 `centerline:design:centerline.csv` 는 같음) 을 받는다. 보고서에는 reference sha 가 없다. `compare_runs` 는 앞의 둘을 거부한다 | `probe_paths`, `probe_axis`; `minegs/eval/compare/paths.py:223-243`; `minegs/eval/compare/runs.py:425-443` | **[ran]** |
| 11 | centerline CSV 에는 frame 이 없다 (`chainage_m,x,y,z`). `dataset from-sfm --centerline` 은 어느 CSV 든 `TLS_GLOBAL` 로 읽는다. `dataset centerline-extract` 는 `UNKNOWN` 을 `TLS_GLOBAL` 로 다시 라벨하고 `SOURCE` 는 그대로 넘긴다 | `minegs/dataset/from_sfm.py:245-248`; `minegs/cli/dataset.py:228-231` | **[read]** |
| 12 | `dataset from-sfm` 은 reference PLY 를 읽지 않는다. 정합의 진단값 (reference 에 대해 잰 것) 과 claim 을 manifest 에 복사하고 `registration.json` 을 `record_sha256` 으로 묶는다. reference frame 은 기록되지 않으므로 다시 검사할 수 없다 | `minegs/dataset/from_sfm.py:430-445` | **[read]** |
| 13 | `LOCAL_METRIC` 은 dataset 마다 다르다: from-sfm dataset 은 저마다 원점 (반올림한 카메라 중심 평균) 을 고르고, PLY 의 frame comment 는 dataset 을 말하지 않는다 | `minegs/dataset/from_sfm.py:221-225`; `minegs/core/pointcloud.py:184` | **[read]** |
| 14 | 실데이터 E57 에서 `TLS_GLOBAL` 전체 reference cloud 를 쓰는 minegs 명령이 없다. E57 staging scan 은 `SOURCE` 나 `SCANNER` 이고, 합성 생성기만 `raw/tls_full.ply` 를 쓴다. Phase 2 G2 문서와 e2e config 는 사용자가 그 파일을 주기를 기대한다 | `docs/PHASE2_E57_G2.md:106`; `minegs/e2e/runner.py:93-94` | **[read]** |
| 15 | 기존 테스트는 `eval geometry --diagnostic` 이 `LOCAL_METRIC` reference 를 받는다고 단언한다 (exit 0, note). Phase 9 V-T62·V-T63 은 `LOCAL_METRIC`·`SOURCE`·`UNKNOWN` xyz reference 가 두 자리에서 계속 받아진다고 단언할 것이다. 그래서 기존 명령을 O-18 이상으로 조이면 그 단언들이 깨진다 | `tests/test_depth_render.py:576-583`; `docs/PHASE9_CONTRACT.md:1512-1513` | **[read]** |
| 16 | 확인하지 않은 것: `--diagnostic` 없는 `eval geometry` 의 reference 거부 (감사의 호출은 그 전에 `SURFACE_REQUIRED` 에서 멈췄다; Phase 9 는 **[ran]** 으로 기록), `eval register`·`compare-paths` 의 CLI 형태 (라이브러리를 불렀다), e2e 경로, V1 코드 (아직 없음), 전체 pytest | probe 범위 | **[inferred]** |

**결정과 STOP 에 주는 영향.**
* S8 에 닿는다. M0 은 막지 않고 M3 를 막는다 (#3; §13.3 S8). M3 는 main 에 Phase 9 V1 (R20 과 R15·R16·R9) 이 V-T59·V-T60·
  V-T62·V-T63 green 으로 있을 때만 시작하고, P10-T81 이 CI 에서 그것을 강제한다. M1 은 reference 를 `eval register` 를
  거쳐서만 읽고, Phase 10 의 reference 결속 (datum sha) 은 O-18 에 기대지 않는다.
* O-18 너머의 거부는 Phase 10 입력 자리에만 둔다 (AD-26): 조밀 reference cloud 의 frame 은 정확히 `TLS_GLOBAL` 이고,
  3DGS 센서 기하·시점 모델은 검증된 run + dataset 결속으로만, K2 는 M2 import 레코드로만 받는다 (#9). 기존 명령은 O-18
  이상으로 조이지 않는다 (#15, S6).
* `site reference-cloud` 가 `TLS_GLOBAL` reference PLY 와 정합용 부분표본을 만들고 DatumRecord 가 sha 로 묶는다 (#14; P10-6,
  AD-32). register-check 는 `reference_sha256` 이 datum 의 정합용 reference 와 같기를 조건 없이 요구한다 (#6, #12; AD-9).
* `compare-sensors` 는 reference sha 하나와 datum 의 centerline sha 를 쓴다 (#10, #11; AD-18). 센서의 run·dataset 은 검사한
  정합에 묶이고 (AD-11), ICP 를 쓴 정합은 거부한다 (#7; P10-25).
* register 품질 임계값은 Phase 3 §7 그대로이고 Phase 10 은 claim_allowed 를 요구하지 않는다 (P10-17 (a)). 그래서 S5 에
  닿지 않는다.
* Phase 9 §13.4 F15 의 PO 확인이 아직 열려 있다 (#1). PO 가 O-18 을 모든 non-`TLS_GLOBAL` reference 거부로 넓혀도 Phase 10
  의 reference 규칙은 영향을 받지 않는다 (§13.4).

### 2.9 A9 LPIPS 가중치 출처와 sha256 고정

> 지시서 §3: "A9 LPIPS 가중치 출처 (`lpips` 패키지와 torchvision AlexNet 다운로드) 와 sha256 고정 방법."

**답.** minegs 의 LPIPS 는 `minegs/eval/render/metrics.py` 의 한 함수다. PyPI `lpips` 패키지의 `LPIPS(net="alex")` (모델
판 0.1) 를 이미지 쌍마다 새로 만들고, 가중치 출처를 기록하지 않는다. 부르는 곳은 `eval render --lpips` 뿐이다. 의존성은
`eval` extra 의 `lpips>=0.1.4` 로만 걸려 있어 판이 고정되지 않았고, torchvision 은 어느 extra 에도 없으며, CI 는 lpips 를
설치하지 않는다. 가중치는 두 곳에서 온다. 하나는 lpips 0.1.4 wheel 안의 선형층 파일 `lpips/weights/v0.1/alex.pth` (6009 B)
다. 다른 하나는 torchvision AlexNet backbone 이고, 처음 쓸 때 `download.pytorch.org` 에서 torch hub 캐시로 내려받는다.
torch.hub 는 파일 이름의 8 hex 접두사만 보고 그것도 새로 내려받을 때만 본다. 그래서 캐시에 같은 이름의 다른 파일이
있으면 경고 없이 LPIPS 값이 나오고, 그 파일은 `weights_only=False` 로 unpickle 되어 파일 안의 코드가 실행된다. lpips 는
선형층을 `strict=False` 로 읽으므로 빈 파일을 줘도 오류 없이 음수 LPIPS 가 나온다. 네트워크가 막히면 `eval render
--lpips` 는 URLError traceback 과 exit 1 로 끝나고 보고서를 쓰지 않아 PSNR·SSIM 도 잃는다. 고정 방법은 lpips 를 `==0.1.4`
로 고정하고, 선형층과 backbone 의 전체 sha256 을 계약 상수로 두어 `torch.load` 전에 파일 바이트로 검사하며, 내려받지 않는
것이다. backbone 의 전체 sha256 은 공개 페이지 (모델 카드·LFS pointer) 의 검색 결과 요약에서만 얻었다 **[web]**.
공식 문서가 아니고, 파일을 받아 잰 값 (**[ran]**) 도 아니다.

**증거.**

| # | 사실 | 근거 (파일:줄 또는 probe) | 표시 |
|---|---|---|---|
| 1 | LPIPS 는 `import lpips` + torch, `lpips.LPIPS(net=net, verbose=False)` (net 기본 alex, 모델 판 기본 0.1), 입력을 [−1, 1] 로, `spatial=False` 스칼라다. 이미지 쌍마다 새 모듈을 만든다. ImportError 는 `MissingDependencyError('lpips', 'eval')` 다. RenderReport 는 net·판·패키지 판·가중치 sha256 을 기록하지 않는다 | `minegs/eval/render/metrics.py:12-20`, `:56-66` (생성 `:62`) | **[read]** |
| 2 | 호출하는 곳은 `eval render --lpips` 하나다. `compare-runs` 는 RenderReport 값만 읽고 render 비교에서 test_groups·n_images·claim 만 대조한다 (net·가중치는 보지 않음) | `minegs/cli/eval_cmd.py:882-916` (호출 `:909`); `minegs/eval/compare/runs.py:450-452` | **[read]** |
| 3 | 의존성: `eval = ["open3d>=0.18", "scikit-image>=0.22", "lpips>=0.1.4"]`. lpips 는 고정되지 않았고 torchvision 은 어느 extra 에도 없다. CI 는 `.[dev,e57,export]` 와 CPU torch 만 설치하므로 lpips 가 없다. 테스트는 LPIPS 를 실행하지 않는다 (psnr·ssim 만 보거나 lpips None 을 단언) | `pyproject.toml:45`; `.github/workflows/ci.yml:30`; `tests/test_eval.py:224-228`; `tests/test_phase4_compare.py:353` | **[read]** |
| 4 | lpips 0.1.4 (최신, PyPI 2021-08-25) wheel `lpips-0.1.4-py3-none-any.whl` 의 sha256 은 `fd537af5828b69d2e6ffc0a397bd506dbc28ca183543617690844c08e102ec5e` (53,763 B) 다. PyPI JSON 도 같은 digest 를 준다 | pip download + sha256sum; PyPI JSON | **[ran]** |
| 5 | wheel 은 선형층 가중치를 담는다: `v0.1/alex.pth` 6009 B, sha256 `df73285e35b22355a2df87cdb6b70b343713b667eddbda73e1977e0c860835c0` (wheel RECORD 와 같음). tensor 5 개 `lin{0..4}.model.1.weight`, 모양 [1, C, 1, 1], C = 64·192·384·256·256, 값은 모두 ≥ 0 (최대 1.3236) | `probe_lpips` | **[ran]** |
| 6 | torchmetrics 1.9.0 (gsplat trainer 가 쓰는 LPIPS) 은 바이트가 같은 선형층 가중치를 담고, backbone 도 torchvision 의 IMAGENET1K_V1 에서 오며, 선형층을 `strict=False` 로 읽는다 | torchmetrics wheel 의 `.pth` sha256 | **[ran]** |
| 7 | backbone 은 lpips 가 `tv.alexnet(pretrained=...)` 로 만든다. URL 은 `https://download.pytorch.org/models/alexnet-owt-7be5be79.pth` (meta 233.087 MiB) 이고 캐시는 `$TORCH_HOME/hub/checkpoints/` (기본 `~/.cache/torch/hub/checkpoints`) 다. lpips 는 선형층을 `torch.load(model_path, map_location='cpu')` (weights_only 없음) 와 `strict=False` 로 읽는다 | lpips 0.1.4 wheel `lpips/lpips.py:84`, `:100-107`, `lpips/pretrained_networks.py`; torchvision 0.29.2 `models/alexnet.py` | **[read]** |
| 8 | torch.hub 의 check_hash 는 약하다: 파일 이름의 8 hex 접두사 (32 bit) 만 보고, 파일이 없어서 내려받을 때만 본다. 캐시에 있는 파일은 해시 검사 없이 `torch.load` 되고 `load_state_dict_from_url` 의 weights_only 기본값은 False 다 | `torch/hub.py:79`, `:888-898` (torch 2.15.0) | **[read]** |
| 9 | 무작위 초기화 AlexNet state_dict 를 기대 이름으로 scratch TORCH_HOME 에 두면 minegs 의 `lpips()` 가 오류도 네트워크도 없이 0.00250 을 냈다. 다른 무작위 backbone 은 같은 쌍에 0.00280 이다. 숫자가 검증되지 않은 바이트에 전부 달려 있다 | `probe_lpips` (P2) | **[ran]** |
| 10 | `__reduce__` 가 표시 파일을 만드는 pickle 을 캐시 backbone 으로 두면 `lpips()` 호출에서 표시 파일이 생겼다. 검증 전에 unpickle 로 코드가 실행되고, 그 뒤에야 `load_state_dict` 가 RuntimeError 를 낸다 | `probe_lpips` (P3) | **[ran]** |
| 11 | `LPIPS(net='alex', model_path=<{} 이나 키 이름을 바꾼 파일>)` 은 오류 없이 만들어지고 (strict=False) −4.83e-06 의 음수 LPIPS 를 낸다. 진짜 v0.1 선형층은 모두 ≥ 0 이고 NetLinLayer 에 bias 가 없으므로 음수는 진짜가 아닌 선형층의 표시다 | `probe_lpips` (P4) | **[ran]** |
| 12 | 빈 TORCH_HOME 에서 `download.pytorch.org` 에 닿지 못하면 `lpips()` 는 URLError (MinegsError 아님) 를 낸다. `minegs eval render RENDERS DATASET --lpips --out X` 는 traceback 과 exit 1 로 끝나고 보고서를 쓰지 않아 PSNR·SSIM 도 잃는다. 빈 `hub/checkpoints` 디렉터리가 남는다. `--lpips` 없이는 exit 0 이다. 틀린 backbone 을 미리 두면 exit 0 이고 보고서에 출처 없는 lpips 0.00133 이 들어간다 | `probe_lpips` (P1), CLI 실행; `minegs/cli/_common.py:33-55` | **[ran]** |
| 13 | 이 sandbox 에서는 `download.pytorch.org` 가 proxy 403 으로 막히고 huggingface.co 는 이름이 풀리지 않아, backbone 파일과 전체 sha256 을 여기서 잴 수 없었다 | curl, fetch | **[ran]** |
| 14 | 공개 페이지 (모델 카드와 LFS pointer 페이지) 가 적은 `alexnet-owt-7be5be79.pth` 의 전체 sha256 은 `7be5be791159472b1fbf3c69796f7cb30dca7ad8466c2df70058c37116cdee02`, 244,408,911 B 다. 파일 이름 접두사와, torchvision meta 의 233.087 MiB (244408911 / 2²⁰) 와 맞는다. 공식 문서가 아니고, 파일을 받아 재지 않았으므로 **[ran]** 이 아니다 | 공개 페이지의 검색 결과 요약 (페이지를 열지 않음) | **[web]** |
| 15 | LPIPS 는 CPU 에서 싸다. 모듈을 한 번 만들면 756×1008 에서 forward 0.111 s, 1512×2016 에서 0.553 s (4 thread), 생성 0.33 s. 지금처럼 쌍마다 만들면 64 px 호출 하나가 0.36 s 다 | 시간 probe | **[ran]** |
| 16 | `spatial=True` LPIPS 는 [1,1,H,W] map 을 돌려주고 그 평균이 스칼라와 3e-7 안에서 같다 (0.0030998 대 0.0031000). 그래서 공통 마스크 위의 평균을 쓸 수 있다. 마스크 밖 픽셀도 수용 영역을 통해 경계 근처 특징에 영향을 준다 **[inferred]** | spatial probe | **[ran]** |
| 17 | 고정된 gsplat v1.5.3 `simple_trainer.py` (sha256 = `UPSTREAM_TRAINER_SHA256`) 도 torchmetrics LPIPS (alex) 를 Runner 생성 때 만든다. 그래서 새 학습 환경은 캐시가 없으면 같은 AlexNet 파일을 내려받을 것이다. sha256 대조는 실행했고, 내려받기는 실행하지 않았다 | `minegs/train/backends/gsplat.py:70`; `gsplat:examples/simple_trainer.py` | **[ran]**, **[inferred]** |

**결정과 STOP 에 주는 영향.**
* P10-16 (b): `lpips==0.1.4` 를 새 `views` extra 로 고정하고, 미리 받은 backbone 만 쓰며, 두 파일의 전체 sha256 을
  `torch.load` 전에 파일 바이트로 검사하고, 내려받지 않는다 (#4–#13; TH39, §4 D23). `compare-views` 는 `--lpips-backbone
  PATH` 를 받고, 실행마다 모듈을 한 번 만들며, pin 이 실패하면 `lpips`·`lpips_cc` 를 사유 코드 하나로 null 로 두고
  PSNR·SSIM 은 남긴다.
* backbone 의 전체 sha256 은 **[web]** 뿐이다 (#14; 공개 페이지, 공식 문서 아님). M4 PR 이 merge 되기 전에 PO 기계나
  GitHub runner 에서 한 번 실제로 돌려 잰다. TH39 와 다르면 M4 는 멈추고 보고한다 (계약 개정이 필요하다). 잴 때까지
  LPIPS 는 `lpips_backbone_absent` 로 생략된다 (P10-16 (b); TH39, §13.4; **PO 확인**, §13.5 11).
* 기존 `eval render --lpips` 는 그대로 둔다 (S2·S6 회피, #12). 그 종료 동작을 바꿀지는 미룬다 (AD-23, §13.4).
* `lpips_masked` 는 사진으로 채운 렌더에서 공간 map 을 마스크 위에서 평균한다 (#16; AD-23). 경계 치우침은 이 세션에서
  실행해 재지 않았다 (§13.4).
* S7 에 닿지 않는다: LPIPS 는 CPU 로 돌고 (#15), G1 은 임시 경로의 합성 backbone 과 주입한 pin 표를 쓸 수 있다. S5 에도
  닿지 않는다: 남은 것은 현장 자료가 아니라 한 번 내려받을 상수다.

### 2.10 감사 주장 정정

M0 설계 검토에서 다시 확인해 틀린 것으로 나온 감사 주장과 인용이다. 위 표들은 모두 고친 값을 쓴다.

| # | 감사 주장 | 정정 | 근거 | 표시 |
|---|---|---|---|---|
| 1 | A1: 선택지 (ii) 의 비용은 등호·`METRIC_FRAMES` 검사 21 곳, `TLS_GLOBAL` 을 언급하는 minegs 파일 54 개 | `441b2f0` 의 git grep (감사가 적은 패턴 그대로, AD-33) 에 걸리는 줄은 22 이고 그 가운데 frame 비교는 18 줄, `TLS_GLOBAL` 을 쓰는 추적 minegs 파일 44 개다. `Literal` 6 곳과 tests 93 줄은 맞다 (§2.1 #19). 결론 ((ii) 는 비싸다) 은 같다 | `git grep` (`441b2f0`) | **[ran]** |
| 2 | A5: register 의 기록 writer 도 덮어쓴다 (`run.py:212, 245`) | `eval register` 는 `--overwrite` 없이는 비어 있지 않은 출력 디렉터리를 거부한다. `--overwrite` 를 주거나 디렉터리가 비어 있을 때만 `registration.json` 을 쓴다. 덮어쓰기는 과장이지만 write-once 도 아니다 (§2.5 #19) | `minegs/eval/register/run.py:211-213`, `:245`; `minegs/cli/eval_cmd.py:170` | **[read]** |
| 3 | A1: 기록된 잔차의 계산이 `diagnostics.py:149-173` | 그 파일은 62 줄이다. `diagnose` 는 `minegs/eval/register/diagnostics.py:38-62` 다 (§2.1 #6) | `minegs/eval/register/diagnostics.py:38-62` | **[read]** |
| 4 | A3: CLI 의 `fix_intrinsics` 기본값이 `cli/ingest.py:605-606` | `fix_intrinsics: bool = typer.Option(False)` 는 `minegs/cli/ingest.py:606` 한 줄이다 (§2.3 #2) | `minegs/cli/ingest.py:606` | **[read]** |
| 5 | A3: global mapper 의 재구성 출력이 `global_pipeline.cc:110-117` | 재구성 하나를 더하는 줄은 `colmap:src/colmap/controllers/global_pipeline.cc:116-119` 다 (§2.3 #6) | `colmap:src/colmap/controllers/global_pipeline.cc:116-119` | **[read]** |
| 6 | A2: ROADMAP 의 Matterport 관찰이 `docs/ROADMAP.md:237`, 0B.3 문장이 `:167-170` | `441b2f0` 에서 각각 `docs/ROADMAP.md:238` 과 `:168-170` 이다 (§2.2 #4, #5) | `docs/ROADMAP.md:168-170`, `:238` | **[read]** |
| 7 | A2·A3·A4·A8: Phase 9 계약을 `fee4846` 의 줄로 인용 (예: numpy 고정 `:1671-1674`, O-18 `:1709`·`:1861`, #9 의 video360 설정 `:967-975`, pano-calibrate `:278-279`) | `441b2f0` 에서는 파일이 98 줄 길고 O-18 이 결정되어 있다. 이 절은 `441b2f0` 의 줄로 인용한다: numpy `docs/PHASE9_CONTRACT.md:1734-1737`, O-18 상태 `:1772`·행 `:1937`, #9 `:1019-1026`, pano-calibrate `:286`, O-6 `:1925` | `docs/PHASE9_CONTRACT.md` (`441b2f0`) | **[read]** |

M0 설계 검토는 이 절이 쓰는 값 둘도 고쳤다. k=3 부분집합의 재투영 RMS 백분위는 p99 2.4–3.5 mrad, p99.9 2.8–4.4 mrad 다
(§2.4 #22). E57 자세의 정밀도는 "알 수 없다" 가 아니라 "0B 가 기록하지 않는다" 이고, E57 파일의 FloatNode 에서 읽을 수
있다 (§2.2 #2).

## 3. Architecture decisions

이 절의 설계 결정은 AD-1–AD-34 다. 각 항목은 선택지 → 결정 → 이유 → 근거 순서로 적고, 선택지가 하나뿐이었던 항목은
선택지 줄이 없다. PO 가 정한 항목은 P10 번호로 §13 에 있다 (지시서의 P10-1–P10-13 은 §13.1, 이 계약이 더한 P10-14–P10-30
은 §13.2). PO 는 2026-12-17 에 그 항목을 추천대로 정했으므로 (P10-14 의 구현 자리만 다르다, §13) 이 절의 결정은 그
결정이다. 지시서와 다른 결정은 §4 의 표 D1–D30 에 다시 모았다 (D 행이 없는 것은 §1.6). 인용과 검증 표시는 머리말의
규칙을 따른다.

### 3.1 AD-1. 번호 규칙

* 선택지: 결정·테스트·임계값 번호를 단계나 출처마다 따로 매김 / 계약 하나에서 연속으로 매김.
* 결정: 계약 하나에서 연속으로 매긴다.
  * PO 결정: 지시서의 P10-1–P10-13 은 번호와 질문을 그대로 둔다 (§13.1). 새 결정은 P10-14 부터 매긴다
    (P10-14–P10-30, §13.2). P10-14 (360 crop 이름), P10-15 (M4 렌더 입력), P10-16 (LPIPS) 은 C0 감사 A3·A6·A9 의
    제안이고, P10-17–P10-30 은 M0 설계 검토에서 생긴 결정이다.
  * negative test: P10-T1–P10-T124 (§9). 단계 순서는 M1 → M2 → M3 → M4 → M5 → 공통이고 번호에 빈 곳이 없다.
    M1 은 P10-T1–P10-T62 (M1a·M1b 와 `claude/phase3-crop-rig` 의 배정은 §1.5), M2 는 P10-T63–P10-T68, M3 는
    P10-T69–P10-T84, M4 는 P10-T85–P10-T107, M5 는 P10-T108–P10-T116, 공통은 P10-T117–P10-T124 다.
  * 임계값: TH1–TH40 이고 §5 의 표 하나에 모두 있다 (`thresholds_id = "phase10-m0"`).
  * 설계 결정은 AD-1–AD-34 (이 절), 지시서와 다른 점은 D1–D30 (§4) 다.
* 이유: 같은 id 에 다른 질문이 붙으면 PO 결정을 읽을 수 없다.
* 근거: 지시서 §3 의 PO 결정 표 (P10-1–P10-13) **[read]**.

### 3.2 AD-2. 재투영 RMS 의 정의와 값 (P10-11)

* 선택지: 지시서 1.0 px / C0 감사 A2 1.0 px + mrad 기록 / A3 모서리별 norm 1.0 px / A4 2.0 px + 관측별 4–5 px
  상한.
* 결정: 각도 단위로 정의한다 (§5 TH4). `rms_mrad = 1000·sqrt( Σ_obs |r|²/f² / N_obs )`. r 은 검출 영상 (전 해상도,
  연속 픽셀 규약, AD-6) 에서 한 모서리 관측의 2-D 잔차 (px) 이고, 각 모서리를 px 최소제곱으로 따로 삼각측량한 뒤에
  잰다. f = sqrt(fx·fy) 는 그 카메라의 값이다. N_obs 는 태그의 모든 모서리 관측 수다 (관측마다 유클리드 길이, 축별
  아님, 자유도 보정 없음). gate 는 `rms_mrad ≤ 4.0` 이다. `rms_px` 는 옆에 기록만 한다. 관측별 잔차 gate 는 없다.
  `max_obs_residual_mrad` 와 leave-one-out 비는 진단값으로 남긴다. 실패한 태그의 사유는 `reprojection_rms_exceeded`
  이고 문구는 "id 중복 또는 자세 불일치 의심" 이다.
* 이유:
  * (1) px 문턱은 f=600 Theta crop, f=2048 E57 face, f≈2800 iPhone 4K 사이에서 옮겨지지 않는다. 자세 오차는
    각도다.
  * (2) 설계 envelope (모서리 0.5 px/축, 자세 1 mrad/3 mm, §5 TH1·§5.2) 에서 k=3 부분집합의 p99 는 2.4–3.5 mrad,
    p99.9 는 2.8–4.4 mrad 다 (네 촬영). 4.0 mrad 는 p99.5–p99.9 를 통과시킨다.
  * (3) f=600 에서 1.0 px 는 1.67 mrad 이고, Theta p50 이 자세 잡음 0.5 mrad 에서 이미 1.85 mrad 다.
  * (4) 0.1 m 떨어진 중복 id 를 하나로 합치면 7.7 mrad (iPhone)–18.9 mrad (Theta) 라서 최소 1.9 배 여유로 잡힌다.
  * (5) 관측별 상한 (leave-one-out RMS 의 4 배) 은 6 px 모서리 오류를 0–14 % 만 잡고, 깨끗한 k=3 태그의 0.3–0.6 %
    를 잘못 잡는다.
  * (6) RMS 는 계통 기하 오류를 보지 못한다. C0 감사 A3 의 K drift 는 1 px 를 통과하고 검사 오차가 0.555 m 다.
    0.5 px 이동 누락은 RMS 를 1.166→1.235 mrad 로만 바꾸고 중심을 3 mm 치우게 한다. 이런 오류는 구조 검사 (K 일치,
    픽셀 규약 테스트, 변 길이) 가 맡는다.
* 근거: **[ran]** (`probe_triang`, `probe_triang_s0`, `probe_triang2`, `probe_halfpx`); **[ran]** (C0 감사 A4
  `triang_cv51`, A3 `analyze`).

### 3.3 AD-3. 최소 교차각과 view 수 (P10-11)

* 선택지: 지시서 ≥ 5° / C0 감사 A2·A3 5° (서로 다른 중심으로 셈) / A4 ≥ 20°.
* 결정: 태그는 서로 다른 광학 중심 `n_centres ≥ 3` 과, 서로 다른 중심에서 삼각측량한 `.ctr` 로 향하는 광선 사이의
  최대 각 ≥ 20° 가 필요하다 (§5 TH2, TH3). 서로 다른 중심이란 360 의 `CropRecord.parent_frame`, E57 의 capture group
  (station), video·image_set 의 영상 한 장이다. 한 중심의 crop·face 여럿은 한 번으로 세고 각도를 더하지 않는다.
* 이유: k=3 부분집합의 `.ctr` 오차 p95 (자세 1 mrad/3 mm) 는 Theta 에서 5–10° 123 mm, 10–20° 54 mm, 20–30° 37.5 mm,
  ≥45° 12.5 mm 이고, iPhone 에서 108/59/39/11.6 mm 다. 정확한 자세에서도 Theta 5–10° 는 17.6 mm, 20–30° 는 5.5 mm
  다. 5° 는 잘 놓인 태그의 약 10 배 오차를 들인다. 비용: 전 시야 합성에서 20° 는 Theta 영상·스틸·E57 에서 0 개,
  iPhone 에서 11/241 (4.6 %) 를 거부한다. 30° 면 iPhone 68/241 (28 %) 이다. 같은 중심의 crop 은 거짓 각도 (중앙값
  2.4°, rig 없는 SfM 에서 최대 75.8°) 를 만든다.
* 근거: 각도별 오차와 거부 비용 **[ran]** (`probe_triang_s0` 의 k3_by_angle, `probe_triang2`); **[ran]** (C0 감사 A3
  `analyze`, A2 `probe3_pinhole_cube`: 한 sweep 의 조건수 3e15).

### 3.4 AD-4. 정합·datum·검사의 점: `.ctr` (P10-3)

* 결정: 정합 CSV, datum fit, register 재유도, 검사 태그 지표에 들어가는 점은 `T<n>.ctr` 하나다. 영상 센서와 E57
  에서는 삼각측량한 네 모서리의 평균, 측량에서는 대각 중점 (c0+c2 또는 c1+c3, 둘 다 있으면 두 중점의 평균) 이다.
  모서리는 진단 (`corners_<FRAME>.csv`, 변 길이, 평면성) 과 M4 PnP 입력이다. 정합 CSV 에는 모서리가 들어가지 않고,
  모서리와 `.ctr` 이 함께 들어가지도 않는다.
* 이유: SUBPIX 는 모서리를 잡음 없이 0.1–0.3 px, blur·어두운 노출에서 약 1 px 안쪽으로 당긴다. f=600, 2.5–7 m 에서
  삼각측량 모서리가 약 2.8 mm 안쪽에 놓이고, 이것이 모든 영상 센서의 검사 오차에 들어간다. 이 치우침은 대칭이라
  3-D 평균에서 지워진다 (`.ctr` p95 0.62 mm 대 모서리 2.8 mm). 대각 중점은 두 대각이나 라벨이 바뀌어도 변하지
  않는다. 인접 쌍 오표기는 대각 길이 검사가 잡는다. 한 태그의 네 모서리는 서로 상관되어 있어, 4 개 대응으로 세면
  n 이 부풀려진다. 번호가 틀린 모서리는 0.106–0.15 m 어긋나는데, 이는 고정 RANSAC inlier 거리 0.1 m 의 양쪽에
  걸친다.
* 근거: 모서리 p50 2.79 mm, `.ctr` p95 0.62 mm **[ran]** (C0 감사 A4 `bias_cv51`, `sim_triang`); 번호가 틀린 모서리의
  0.106–0.15 m **[ran]** (C0 감사 A1); `minegs/eval/register/run.py:104-106` (inlier 거리 0.1 m) **[read]**.

### 3.5 AD-5. 통제 태그 배치 퇴화 규칙 (P10-5, P10-11; Phase 9 T6)

* 선택지: 지시서 s3/s1 하한 / C0 감사 A1 s2/s1 만 거부 / C0 감사의 교차 확인: 비평면성 필요.
* 결정: 통제 `.ctr` 를 중심화하고 σ1 ≥ σ2 ≥ σ3 = 특이값/√n (m) 을 쓴다 (§5 TH15). 거부 조건: `n_control < 5`;
  chainage 덮음 (통제 chainage 최대−최소)/centerline 길이 < 0.80; `s2/s1 < 0.03` (`near_collinear`);
  `s3/s1 < 0.005` 또는 `σ3 < 0.10 m` (`near_coplanar`: 거울상을 알아볼 수 없음). 같은 규칙을 센서마다 유효 support
  (그 정합이 실제로 쓴 통제 태그) 에 다시 적용한다. `near_collinear`·`near_coplanar` 거부 메시지는 반대 벽, 다른 높이,
  천장 쪽에 통제 태그를 더하라고 안내한다 (지시서 §4).
* 이유: 통제가 한 평면이면 거울상 재구성은 우연히만 잡히고 (25–50 %), 반사 검사가 맞는 모델의 20–50 % 를 잘못
  잡는다. 한 평면의 예: 한쪽 벽, 한 높이의 교대 벽, 높이가 벽 쪽과 상관된 배치. 비평면 통제에서는 거울상이 200/200
  잡히고 오경보는 0 이다. 스윕에서 태그 잡음 20 mm 까지 σ3 ≥ 0.104 m (70 m) 와 ≥ 0.073 m (10 m 파일럿) 에서 검출
  1.00, 오경보 0.000 이다. 일직선 배치 B 는 검사 RMS 3.6 m 다 (이 절과 P10-T46 의 배치 문자 A–I 는 `probe_layout` 의
  것이고 §2.1 #15 의 `p4_degenerate` 문자와 다르다). s2/s1 을 0.03 으로 둔 이유는 한쪽 벽·높이 다양 배치 (0.044) 를
  "한 평면" 으로 보고하기 위해서다. C0 감사 A1 의 배치 C 수용은 뒤집는다. C 는 거울상을 배제하지 못한다:
  통제 fit 2.9 mm 에 검사 오차 10 m 다 **[ran]** (C0 감사 `p_mirror`).
* 덧붙임: inlier 거리 0.1 m 와 σ3 ≥ 0.10 m 아래에서는, 정확한 거울상 모델이 유효 support 규칙을 통과할 수 없다.
  모든 inlier 가 거울 평면에서 0.05 m 안에 있어야 하므로 그 집합의 σ3 ≤ 0.05 m 이기 때문이다 **[inferred]** (기하).
  반사 검사는 register-check 에서는 두 번째 보호이고, datum SE3 (RANSAC 없음) 에서는 축 순서 오류를 잡는 주
  검사다. 그래서 negative test 를 규칙마다 나눈다 (P10-T56, P10-T57).
* 근거: 배치별 검출·오경보와 σ3 스윕 **[ran]** (`probe_layout`, `probe_layout_sweep`, `probe_mirror_subset`);
  `docs/PHASE9_CONTRACT.md:367` (T6) **[read]**; 거울상 배치와 퇴화 배치 **[ran]** (C0 감사 `p_mirror`, A1
  `p4_degenerate`).

### 3.6 AD-6. 0.5 px 픽셀 규약 (M1a 와 M4 공통)

* 결정: OpenCV aruco·보정 출력은 정수 중심 픽셀 좌표다. M1a 는 검출 기록을 만들 때 한 번만 `u = x_cv + 0.5`,
  `v = y_cv + 0.5` 로 바꾼다. `tag_detections.json` 에는 `corners_cv` (원값) 와 `corners_uv` (연속) 가 모두 있고
  삼각측량은 `corners_uv` 만 읽는다. 아래 K 는 모두 연속 규약이다: CropRecord K (cx = W/2, 픽셀 중심 j+0.5), COLMAP
  `cameras.txt`, E57 principalPoint (0C 가 그대로 쓰며, 연속 규약으로 가정한다. 기록된 가정이고 f=2048 에서 최대
  0.25 mrad). M4 는 렌더러 경계 앞의 모든 것을 OpenCV 정수 중심으로 두고 (보정 K, 원 사진의 검출,
  `cv2.undistortPoints`, `initUndistortRectifyMap`), 함수 하나 `to_continuous(K)` 가 cx·cy 에 0.5 를 더한 뒤
  `K_metric = diag(1/s,1/s,1)·K_cont`, `K_render = diag(q/s,q/s,1)·K_cont` 로 만든다. 렌더러는 왜곡 계수를 받지
  않는다 (`with_ut` 는 False 그대로). 이 규약은 RMS 가 아니라 구조 테스트 (P10-T6, P10-T98) 로 지킨다.
* 이유: area-integrated 로 그린 36h11 태그 40 장에서 (OpenCV 4.11) 참 연속 좌표 − 검출 중심 = (0.476, 0.496)
  ± 0.059 px 다. C0 감사 A6 는 체커보드에서 +0.5 를 쟀다. 이동을 빼면 Theta 태그 중심이 평균 3.06 mm 치우친다
  (잡음만의 오차 0.29 mm 의 10 배). RMS 는 거의 그대로다 (1.166→1.235 mrad).
* 근거: 태그 40 장의 이동과 누락 효과 **[ran]** (`probe_px_convention`, `probe_halfpx`; cv2 4.11.0); OpenCV warp 로
  그리면 −0.001…+0.004 px **[ran]** (`p_calib`); `minegs/ingest/common/equirect.py:32-34, :62-66`,
  `minegs/train/backends/gsplat.py:108-116, :369-375` **[read]**; 체커보드 +0.5 와 경계 c0=119.6 대 120.0 **[ran]**
  (C0 감사 A6 `cv_convention2`, C0 감사 `p_aruco`).

### 3.7 AD-7. M1b E57 자세 출처 (P10-28)

* 선택지: 지시서 `--e57-panos PANO_DIR` / C0 감사 A2 0C e57_pinhole dataset / A8 0B staging 을 SOURCE 표시로 허용.
* 결정 (P10-28 (a)): E57 자세 출처는 `--e57-dataset DATASET_DIR` 하나다. Phase 0C dataset 이고
  `camera.mode = e57_pinhole` 이어야 한다. 카메라 자세는 `sparse/0` (LOCAL_METRIC) 에
  `manifest.coordinate_frames.T_tls_from_local` 을 합성하므로 출력 frame 은 TLS_GLOBAL 이다. manifest·build_config·
  영상 sha256 을 검증한다. 거부 대상: 0B staging tree, `--raw`/`--no-hash` tree, `e57_spherical` dataset, PanoSource
  adapter, 그리고 SOURCE 카메라 중심의 좌표 하나라도 |c| ≥ 4096 m 인 dataset (§5 TH11). 그 크기에서 float32 간격이
  0.244 mm 를 넘는데, 노드 정밀도를 0B 가 기록하지 않는다 (정밀도는 E57 파일의 FloatNode 에서 읽을 수 있다).
  SOURCE frame 의 태그 CSV 는 만들지 않는다. PO 의 E57 에 pinhole face 가 없으면 E57 쪽 태그 좌표는 site reference
  cloud 에서 사람이 찍은 `picked_by_human` CSV 로 받는다.
* 이유: 0B 는 영상 자세를 "interpreted by none" 으로 둔다. SOURCE→TLS_GLOBAL 선언은 0C 에만 있다. SOURCE CSV 는
  frame 이 없어 TLS 로 register 에 들어갈 수 있다. e57_spherical 의 자세는 az_offset 에 달려 있다 (0.05° 가 4 mm 이고
  RMS 를 통과; pano-calibrate 는 1° 격자이고 측정 도구가 아니다). float32 자세 노드는 4.15e6 m 에서 44 mm 를 잃는다.
  4096 m 아래에서는 간격이 0.244 mm 이하다. Matterport 는 모델 학습에도 0C dataset 이 필요하므로 태그와 학습이 같은
  frame 사슬을 쓴다. `E57Embedded.load` 는 실파일에서 실패한다.
* 대안 (P10-28 (b)): 0B 가 FloatNode precision 을 기록하도록 고치고 (M1b 의 제품 코드, 0B 개정), 4096 m 일괄 거부
  대신 "single precision 이고 크기 > 4096 m" 일 때만 거부한다. 실파일 좌표가 크면 PO 가 고른다.
* 근거: `minegs/ingest/e57/images.py:163-187, :179-186`, `minegs/dataset/build_config.py:96-131`,
  `minegs/core/manifest.py:40-57` **[read]**; np.spacing float32 (4095.9 m 0.000244, 4096 m 0.000488) **[ran]**
  (`probe_drift`); 0.05° → 4.07 mm (RMS 0.56 px), 4.15e6 m 에서 44 mm, `E57Embedded` 의 TypeError **[ran]** (C0 감사
  A2 `probe1_equirect_rays`, `probe4b_e57_embedded`); pye57 FloatNode 의 precision·minimum **[ran]** (M0 설계 검토).

### 3.8 AD-8. P10-1 (b) 의 support 구간, 보류 구간, M3 영역

* 선택지: C0 감사 A1·A2 태그별 구간을 둔 sim3_to_tls / A8 표면 지표에서 support 제외 / A5 ICP support 만 제외 /
  C0 감사의 교차 확인: 세 규칙 모두 어디서나 구멍이 있음.
* 결정: (b) 에서 register 는 `--basis sim3_to_tls` 와 `--target-ranges-m` = 통제 태그마다 [ch_i−0.5, ch_i+0.5] 의
  합집합을 쓴다 (§5 TH18). `datum.json` 이 이 문자열을 쓰고, register-check 는 `initial_support.ranges_m` 이 이것과
  정확히 같아야 받는다. (a) 에서는 `--basis known_target` 과 측량에서 만든 통제 CSV 를 쓴다. Phase 10 은
  registration claim 도 dataset claim 도 쓰지 않으므로 (P10-17) 구간은 기록을 참되게 할 뿐이다. dataset geometry
  holdout 은 기존 Phase 3 규칙 (겹치면 claim 거부) 그대로다. M3 공통 영역은 태그 구간으로 줄이지 않는다: 길이의
  80 % 이상에 걸친 5 점 이상에 맞춘 7-DOF 는 국소 기하를 맞출 수 없다. Phase 10 정합은 ICP 를 거부하므로 (P10-25)
  ICP support 는 들어오지 않는다. 구간은 레코드에 남아 독자가 볼 수 있다.
* 이유: E57 에서 읽은 타깃을 known_target 으로 넣으면 "independent survey control; not TLS geometry" 와
  `support_ranges_m=[]` 가 기록되는데 이는 거짓이다. 반폭 0.5 m 는 기하로 정했다: 태그 반변 0.1 m + 0.1 m 단면
  slab 의 절반 = 0.15 m, 3 배 넘는 여유. 현장 자료가 필요 없다.
* 근거: `minegs/eval/register/run.py:108-121`, `docs/PHASE3_CONTRACT.md:211-213`,
  `minegs/eval/protocol.py:135-142, :200-216` **[read]**; **[ran]** (C0 감사 A1 `p5c_basis`).

### 3.9 AD-9. 정합 검사 라이브러리 하나: `site register-check`

* 선택지: C0 감사 A3 와 그 교차 확인: 통제 태그가 inlier 밖이면 언제나 거부 / A1: M3 에서 재유도 / 명령마다 자기
  규칙.
* 결정: 새 명령 `site register-check` 와 같은 라이브러리 (`minegs/site/regcheck.py` 가칭) 하나만 둔다. M1b 명령, M3
  `compare-sensors`, M4 `check-photos`·`compare-views` 는 이 라이브러리를 부르고 결과 구조를 그대로 레코드에
  넣는다. 자기 규칙을 더하지 않는다. 라이브러리는 register 와 똑같이 다시 맞춘다: 두 sha-결속 CSV 에
  `load_targets_csv` + `match_by_id` +
  `align_correspondences(with_scale=True, inlier_m=0.1, seed=0, ransac_iters=200)`. 기록된 `T_tls_from_sfm` 과
  비교해 모든 태그 점에서 최대 차 ≤ 1e-9 m 이어야 한다 (허용치는 이것 하나, §5 TH17). inlier mask, 통제·검사
  태그별 잔차 (chainage·벽 쪽 포함), 통제 leave-one-out 잔차를 기록한다. 거부: fallback; 유효 support < 5 장;
  유효 support 배치 실패; 반사 검사; ICP 사용; 결속 불일치 (`initial_support.sha256` ≠ datum 통제 CSV → exit 3,
  나머지 exit 2). `reference_sha256` 은 조건 없이 datum 의 정합용 reference 와 같아야 한다. RANSAC 이 뺀 통제
  태그는 P10-18 (b) 로 다룬다: 남은 support 가 모든 support 규칙을 통과하면 `excluded_by_ransac` 목록을
  기록하고 받는다. 뺀 태그는 검사 태그로 세지 않는다.
* 이유: probe 에서 0.2 m 어긋난 통제 태그는 mask False 로 빠졌는데 register 는 `n_points=7` 을 기록한다. 재유도는
  JSON 왕복과 비트 단위로 같다 (최대 3.55e-15 m). n ≤ 4 에서는 RANSAC 이 없어 0.2 m 오류가 fit 에 흡수되고 잔차는
  33–75 mm 로 모두 0.1 m 아래다. fit 안 잔차로는 0.15 m 오류를 n=4..7 에서 15–64 % 만 잡는다. 유효 support
  규칙에서는 거울상 모델이 네 비평면 배치에서 0/300 받아들여지고 맞는 모델은 300/300 받아들여진다.
* 근거: 재유도, LOO, 거울상 부분집합 **[ran]** (`probe_rederive`: 한국어 경로 '현장 1', `probe_loo`,
  `probe_mirror_subset`; 앞의 두 probe 는 M0 설계 검토에서 다시 실행해 같은 결과);
  `minegs/eval/register/initial_alignment.py:57-73`, `minegs/eval/register/run.py:104-112, :166-177` **[read]**.

### 3.10 AD-10. `eval register` 는 fit·레코드를 그대로 두고 추가 거부 하나 (P10-19)

* 선택지: C0 감사 A4·A2: register 가 출처를 검증하고 id·잔차를 기록 / A1·A5·A8: register 그대로, 결속은 바깥.
* 결정: register 의 fit, `RegistrationRecord` 1.0, 품질 gate, 출력은 그대로다. id·잔차·inlier·targets_sfm sha 를
  더하지 않는다 (register-check 가 만든다). 추가 거부 하나 (P10-19 (a)): Phase 10 의 모든 타깃 CSV 는 다섯째 열
  `frame` 을 가진다. `register_sfm` 은 frame 열이 있고 그 값이 TLS_GLOBAL 이 아닌 `--targets-tls` 와, frame 열이 있고
  SFM_INTERNAL 이 아닌 `--targets` 를 거부한다 (exit 2). 4 열 CSV 는 지금과 똑같이 동작한다.
* 이유: RegistrationRecord 를 바꾸면 dataset 이 복사하고 테스트가 읽는 `registration.json` 바이트가 바뀐다 (S6,
  Phase 3 §7 개정). 재유도로 같은 정보를 얻는다. 추가 열은 M1a 가 열 수 있는 S1 경로 (`targets_SFM_INTERNAL.csv` 를
  `--targets-tls` 로 넣기) 를 닫고 (그래서 P10-19 는 M1a 에 둔다, §1.5), sidecar 와 달리 복사돼도 따라간다.
  `csv.DictReader` 는 추가 열을 무시한다. 기존 테스트는 4 열만 쓴다.
* 근거: `minegs/eval/register/initial_alignment.py:17-25`, `tests/video_survey.py:75-82`,
  `tests/test_text_encoding.py:222-235`, `minegs/eval/register/models.py:104-137` **[read]**; 추가 열 무시 **[ran]**
  (C0 감사 A1 `p1_csv`); S1 경로 **[ran]** (C0 감사 A4); Phase 9 V-T63 은 reference 자리만 본다 **[ran]**.

### 3.11 AD-11. 센서 결속: run·dataset 이 검사한 정합에 묶인다

* 결정: M3·M4 가 센서의 3DGS 모델·표면을 쓸 때 결속 라이브러리 `bind_sensor` 가 register-check 결과에 더해 다음을
  요구한다 (모두 exit 2): `run.json` 의 dataset_id·dataset_hash 가 다시 해시한 dataset 과 같다; dataset
  `manifest.registration.record_sha256` 이 register-check 가 검증한 `registration.json` 의 sha256 과 같다;
  `manifest.registration.registration_id` 가 그 레코드의 id 와 같다; `manifest.registration.sfm_id` 가 tags.json
  `pose_source.sfm_id` 와 같다; `manifest.registration.basis` 가 P10-1 의 basis 와 같다. Matterport (E57) 센서는
  정합이 없으므로 그 dataset 의 dataset_id·manifest sha256 이 DatumRecord `tls_global_definition` 의 E57 dataset 과
  같아야 한다. K2 는 MetricRegistrationRecord (M2) 로만 묶인다.
* 이유: 이 규칙이 없으면 단면·표면·렌더가 다른 정합 (ICP 정합 포함) 의 변환을 쓰는데 검사 태그는 검증한 정합으로
  계산할 수 있다. 그러면 P10-25 의 ICP 거부를 dataset 경로로 우회할 수 있다.
* 근거: `minegs/core/manifest.py:138-160`, `minegs/dataset/from_sfm.py:430-445` **[read]**.

### 3.12 AD-12. 통제 태그 ≥ 5 (P10-5)

* 결정: 분할의 통제 ≥ 5 장, 센서마다 유효 support ≥ 5 장, 검사 ≥ 4 장 (지시서 그대로) 이다 (§5 TH15, TH24).
  ACCEPTANCE 는 검출 하나가 빠져도 5 장이 남도록 통제 6–7 장을 권한다. 이 값은 SiteRecord, 임계값 표, fail-closed,
  negative test 어디서나 같다.
* 이유: register 는 n ≥ 5 에서만 RANSAC 을 돈다. n=4 에서 0.2 m 통제 오류는 fit 에 흡수되고 (잔차
  33.1/31.7/75.1/55.4 mm, 모두 0.1 m 아래) fit 안 검출률은 0.155 다 (n=5 는 0.453).
* 근거: `minegs/eval/register/initial_alignment.py:57-58` **[read]**; n 별 흡수와 검출률 **[ran]** (`probe_rederive`,
  `probe_loo`; M0 설계 검토에서 다시 실행해 같은 결과).

### 3.13 AD-13. SiteRecord 하나와 핀 순서, 태그 id

* 결정: §6.1 의 SiteRecord 하나.
  * 태그 id 는 `T<n>` 이고 n 은 OpenCV 사전 id 다 (36h11 에서 0–586). 정규식 `^T(0|[1-9][0-9]*)$` 이고 n 이 사전
    크기보다 작아야 한다. 점 id 는 `^T(0|[1-9][0-9]*)\.(c[0-3]|ctr)$`. 0 채움·대소문자 변형·공백은 거부한다. T0 은
    허용한다 (생성기 세트가 흔히 id 0 부터 시작).
  * `split_sha256 = sha256( canonical_json({"control": [...], "check": [...], "photo": [...]}) )`. 각 목록은 n
    오름차순이고, canonical JSON 은 다음이다:
    `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")`.
  * DatumRecord 와 TagRegistrationCheckRecord 는 `split_sha256` 과 자기 입력 파일들의 sha256 에만 묶인다.
    `site.yaml` 전체의 sha 에는 묶이지 않는다. `site_yaml_sha256` 은 마지막 비교 레코드 (SensorComparisonRecord,
    CheckPhotoSetRecord, ViewComparisonRecord) 만 묶는다. 그래서 핀을 더해도 앞 레코드가 무효가 되지 않는다 (순환
    없음).
  * 핀이 생기는 순서는 §6.1 끝에 적었다.
  * 센서마다 `capture_time_min` (사용자가 적은 값, 그대로 표시), `repeat_of` (같은 kind 의 다른 sensor_id),
    `exclude {reason}` (P10-30) 를 둔다.
* 이유: split 해시 정의, 태그 id 모양, sha 결속이 레코드마다 다르면 같은 분할을 레코드끼리 맞춰 볼 수 없다.
  지시서 §9 의 촬영 시간·반복 촬영 항목도 놓일 곳이 있어야 한다.
* 근거: 지시서 §9 **[read]**; 36h11 의 id 는 587 개 (0–586) **[ran]**; `yaml.safe_load` 는 중복 키의 마지막 값을
  쓰고 07→7, 010→8, no→False 로 읽는다 **[ran]** (C0 감사 `p_yaml`).

### 3.14 AD-14. write-once 와 출력 옵션 하나 (P10-26)

* 선택지: 지시서 `.partial → rename` / `.partial/` 디렉터리 rename + O_EXCL / core `publish_once`·`publish_set` +
  `--out-root`.
* 결정: 새 core 도우미 `minegs/core/publish.py` 를 둔다. `publish_once(target, bytes)` 는
  `minegs/cli/eval_cmd.py:720-808` 의 `_publish` 와 같은 알고리즘이다 (O_EXCL 임시 파일 + `os.link`, 안 되면
  `open('xb')`). `publish_set(out_root, set_id, members, record)` 는 `<out-root>/<set_id>/` 를 `os.mkdir` 로 만들고
  (있으면 실패: 단일 작성자 잠금), 구성 파일을 하나씩 `publish_once` 로 낸 뒤, 모든 입력 sha256 을 다시 해시하고,
  마지막에 레코드 JSON 을 낸다. 레코드는 구성 파일의 이름과 sha256 을 모두 적는다. 완성된 세트 = 레코드가 있고
  구성 파일 digest 가 맞음. 레코드가 없는 디렉터리 = "미완료" (GUI 표시 미완료, 소비 금지, 자동 삭제 금지). 작성 중
  예외가 나면 자신이 낸 파일과 만든 디렉터리를 지운다. 다른 프로세스가 죽어 남긴 미완료 디렉터리는 도구가 지우지
  않고, 같은 id 의 재실행은 그 잔여물을 이름으로 짚어 거부한다. `eval_cmd._write_once` 는 옮기지 않는다.
  * 모든 Phase 10 쓰기 명령은 `--out-root DIR` 를 받고 `DIR/<prefix>_<16 hex>/` 에 쓴다. id 는
    `sha256(canonical_json({kind, 정렬된 입력 sha256, 매개변수, thresholds_id, minegs 버전, git commit}))` 의 앞
    16 hex 다. 접두사: `det_`, `tags_`, `sheet_`, `ref_`, `datum_`, `regchk_`, `k2_`, `k2reg_`, `cmp_`, `cal_`,
    `cp_`, `vcmp_`. 같은 입력을 두 번 넣으면 기존 디렉터리에 닿아 "already computed at <dir>" 로 거부된다. 분할이나
    입력이 바뀌면 새 id 가 되고 이전 결과는 남는다 (P10-5). `--overwrite` 는 어느 명령에도 없다. 레코드는
    `publish_method: link | exclusive_create` 를 적는다.
  * 기존 `eval register` 는 위치 인자 OUT 그대로다 (비어 있지 않은 디렉터리 거부,
    `minegs/eval/register/run.py:211-213`). Phase 10 runbook 과 GUI 는 새 경로
    `SITE_DIR/out/registration/<sensor_id>_<datum_id>/` 를 쓰고, 그 경로가 이미 있으면 GUI 검증기가 거부한다.
* 이유: O_EXCL+link 만 덮어쓰지 않는다. `.partial→rename` (`os.replace`) 은 파일을 덮어쓰고, 빈 디렉터리 위로의
  rename 은 성공한다. "레코드를 마지막에" 가 여러 파일 세트의 완성 표시 하나가 된다. `_write_once` 를 옮기지 않으면
  `docs/PHASE7_CONTRACT.md:884-887` 인용이 그대로 유효하다. 고정 out-root 는 GUI 템플릿을 단순하게 한다.
* 근거: `minegs/cli/eval_cmd.py:720-808`, `minegs/cli/_common.py:58-65`, `minegs/eval/register/run.py:211-213`
  **[read]** (C0 감사 A5 의 "register 가 덮어쓴다" 는 과장이었다); `os.replace` 의 덮어쓰기와 빈 디렉터리 위 rename
  성공 **[ran]** (C0 감사 A5 `wo`); WSL2 `/mnt/<drive>` drvfs 의 os.link 동작은 확인하지 않았고 `xb` 대체가 덮는다
  **[inferred]**.

### 3.15 AD-15. 종료 코드 표 하나

* 결정: §7.2 의 표 하나. 레코드를 쓴 결과 (태그 거부, 사진 제외, 상태 undecidable 포함) = 0. 누수 (검사 태그가
  support 에 들어감, 분할 불일치, 검사 사진이 학습 세트에 있음, CP 레코드의 분리 블록이 낡음) = 3
  (ProtocolViolation). 다른 모든 거부 (계약·frame·입력·결속·write-once·품질) = 2. 의존성 없음 = 4. exit 1 과
  traceback 은 버그다.
* 근거: `minegs/cli/_common.py:17-55`, `minegs/core/errors.py:6-42`, `docs/PHASE7_CONTRACT.md:1409` **[read]**.

### 3.16 AD-16. Theta 측정 경로의 PanoConvention 과 거울상

* 결정: SfM 측정 경로에는 검증된 convention 이 필요 없다. 거리에 영향을 주는 것은 손잡이 방향 (handedness) 하나이고,
  이것을 출력에서 두 번 검사한다. (1) `tags detect` 는 좌우로 뒤집은 영상에서도 검출한다. 거기서 나온 검출은
  `mirrored` 로 거부하고, 거울상 검출이 ≥ 1 이고 정상 검출 이상이면 세트를 거부한다 (`mirrored_input`, exit 2).
  (2) register-check 가 비평면 유효 support 를 요구하고 반사 검사를 한다. az_offset 오류는 rig 전체를 돌릴 뿐이라
  SfM 이 흡수한다 (cam_from_rig 는 상대 yaw 로 만든다). 이중 뒤집기 (az_sign 과 el_flip) 는 정상 180° 회전이라 해가
  없다. `pano_convention` 은 tags.json 에 그대로 복사한다. e57_spherical 은 convention 이 거리에 직접 들어가므로
  계속 거부한다.
* 여유: 36h11 의 거울상 코드에서 어느 코드워드까지의 최소 Hamming 거리는 4 이고 (id 186·314·487·548, 자기 자신),
  5 가 10 개다. 3 비트를 고치므로 (maxCorrectionBits 5 × 0.6) 이 네 id 의 거울상은 비트 오류 하나가 더해지면 자기
  id 로 읽힌다 (모서리 순서는 거울상). 깨끗한 영상에서 거울상 36h11 은 읽히지 않는다 (0/60, OpenCV 4.9·4.11·5.1).
  네 id 는 인쇄 비권장이다 (ACCEPTANCE 와 tag-sheet 기록의 메모, 거부는 아님).
* 근거: 거울상 코드의 Hamming 거리 **[ran]** (`mirror_ids`, cv2 4.11.0); 거울상의 모서리 순서 **[ran]** (C0 감사 A4
  `corner_order`); `minegs/ingest/video/rig.py:86-96`, `docs/PHASE9_CONTRACT.md:367, :1042-1058` **[read]**;
  **[ran]** (`probe_layout`).

### 3.17 AD-17. register 임계값과 claim (P10-17)

* 결정: P10-17 (a). Phase 10 정합은 `--max-rmse-m`/`--min-inlier-ratio`/`--min-correspondences` 없이 돌리므로
  claim_allowed=false ("no thresholds configured") 가 된다. claim_allowed 와 claim_refusals 는 Phase 10 레코드에
  출처로 그대로 복사한다. Phase 10 의 상태는 M0 에 고정한 자기 검사에만 기댄다. Phase 3 §7 은 고치지 않는다.
  Phase 10 은 `registration.n_correspondences` 나 `diagnostics.n_source` 를 타깃 수로 읽지 않는다.
* 이유: register gate 는 SfM 점과 reference 점군 사이의 거리로 판정하는데, 그 잡음은 합성으로 정할 수 없다 (S5).
  `min_correspondences` 는 타깃이 아니라 SfM 점 수와 비교된다.
* 근거: `docs/PHASE3_CONTRACT.md:474-478`, `minegs/eval/register/models.py:247-248, :268-270`,
  `minegs/dataset/from_sfm.py:436` **[read]**.

### 3.18 AD-18. M3 기하 입력·grid·단면 지표·공통 영역 (P10-10)

* 입력 (결정): `compare-sensors` 가 모든 것을 묶인 표면·점군에서 직접 자른다. 센서마다 기하 자료는 site.yaml 에
  적힌 것 (minegs run 의 검증된 SurfaceRecord, 또는 M2 K2 cloud 의 import·정합 레코드) 과 reference cloud 하나다.
  기존 순수 함수 `extract_sections` (`minegs/eval/sections/sections.py:75-86`) 를 site grid 하나에 쓰고,
  `compare_clouds` (`minegs/eval/geometry/metrics.py:82-112`) 를 공통 영역에 한정해 쓴다. 모든 digest 를 기록한다.
  SectionRecord·GeometryReport JSON 을 입력으로 주면 거부한다 (지시서와 다름, §4 D12).
  * 이유: SectionRecord 는 dataset 하나에 묶이고, frame 이 Literal 상수이고, 원 cloud 의 frame 을 기록하지 않는다
    (`minegs/eval/sections/models.py:79-94, :155`). `require_same_grid` 는 site reference 하나를 여러 dataset 에
    쓰는 것을 거부하고 (`minegs/eval/volume/paired.py:133-134`), 그것을 풀면 S2 다. GeometryReport 는 reference 의
    정체를 기록하지 않는다. K2 와 reference 에는 dataset 이 없다. 자르는 비용은 작다: 4 번 자르기, 400k 점, 약 2 s
    **[ran]** (C0 감사 A5).
* grid (결정): site grid 하나 (§5 TH21, TH22). centerline CSV sha = DatumRecord centerline sha, frame TLS_GLOBAL.
  interval/thickness/angle_bins/ValidityRule 은 M0 에서 고정하고 site.yaml 로 바꿀 수 없다. station 목록은 site
  centerline 에서 한 번 만든다. 모든 센서가 reference cloud sha 하나를 쓰고, 그 sha 는 어느 센서의 기하 sha 와도
  다르다. thickness ≤ interval. compare-sensors 가 모든 series 를 직접 자르므로 grid 불일치는 입력 (centerline,
  reference) 에서만 생길 수 있고, 그것은 sha 로 거부된다 (지시서의 "compare-paths 규칙" 대신 Phase 7 식 정체 규칙,
  §4 D13).
  * 근거: `minegs/eval/compare/paths.py:223-243` (축 문자열·간격·slab·bin·frame·station 개수만 비교),
    `minegs/eval/compare/runs.py:425-443`, `minegs/eval/change/pair_measure.py:149-171`,
    `minegs/eval/change/pair.py:690-708`, `minegs/eval/change/pair_eval.py:106-133` **[read]**; **[ran]** (C0 감사 A5
    `probe_grid`, A8 `probe_axis`).
* 단면 지표 (결정): 주 지표는 두 쪽 모두 관측된 angle bin 마다 `dr = r_sensor − r_ref` (보간 bin 없음) 다. station
  마다 median|dr| 와 mean signed dr. 공통 영역 요약: station median|dr| 의 중앙값, 모은 |dr| 의 p95, mean signed dr.
  면적 오차 (m²) 는 보조다.
  * 이유: 면적은 5 cm 이동을 보지 못한다 (중앙 dA/A 0.002 %, 반경 |dr| 중앙값 34.5/37.0 mm) **[ran]** (C0 감사 A5
    `probe_translation`).
* 커버리지와 공통 영역 (결정): station 비율과 길이 비율을 둘 다 적는다. 길이는 연속 유효 station ≥ 2 개의 run 으로
  잰다. 공통 영역 = reference 를 포함한 모든 센서의 유효 run 의 교집합. 0.5 하한은 공통 길이 비율에 적용한다
  (§5 TH23). 1 m grid 에서 10 m 구멍은 11 m 를 지운다.
  * 이유: 교대로 유효하면 station 비율 0.507 인데 길이 덮음은 0 이다 **[ran]** (C0 감사 A5 `probe_coverage`,
    `probe_nway`).

### 3.19 AD-19. `distances.csv` 의 뜻

* 결정: 각 쌍은 통제-통제, 통제-검사, 비 support (통제 끝점 없음: 검사·사진 태그) 중 하나다. Sim(3) 로 정합한 영상
  센서의 독립 지표는 비 support 쌍만 쓰고, datum 에 맞춘 스케일에 대한 국소 스케일·모양 오차를 잰다. 통제-통제 쌍은
  `fit_constrained` 로 적고 스케일 검사로 요약하지 않는다. 통제-검사 쌍은 따로 적는다. Sim(3) 센서의 절대 스케일은
  datum 의 것이므로 줄자는 그 센서에 대해 frame 과 무관한 검사가 아니다 (지시서와 다름, §4 D15). metric-native 센서
  (E57 선언 T, K2 SE3) 에서는 모든 쌍이 그 스캐너의 독립 스케일 검사다. P10-1 (a) 에서는 datum 행이 측량 거리와
  줄자를 비교한다 (측량과 줄자를 함께 검사). 줄자는 정규 점 id 사이의 직선 거리이고 (`.ctr` 에 십자 인쇄 권장), 쌍에
  수직인 변위를 보지 못하므로 검사 태그를 보완할 뿐 대신하지 않는다. Sim(3) 센서의 요약에는 비 support 쌍 ≥ 3 개가
  필요하고, 부족하면 `too_few_independent_pairs` 로 null 이다 (§5 TH27). ACCEPTANCE 는 검사-검사 쌍을 3 개 이상
  재라고 적는다 (인접 쌍만 재고 통제·검사를 교대로 두면 비 support 쌍이 0 개다).
* 근거: minegs `align_correspondences` 로 200 회 돌렸다 (태그 2 mm·datum 1 mm·줄자 2 mm 잡음, 쌍 20 개 = 통제-통제
  1, 통제-검사 12, 비 support 7). 비 support 쌍 평균 상대오차의 중앙값 [p2.5, p97.5]: 잡음만 Sim3 −0.000 [−0.017,
  0.016] %; 1 % 스케일 Sim3 −0.001 [−0.017, 0.014] % (흡수됨), SE3 (RANSAC) 1.000 [0.984, 1.015] %; 0→2 % 드리프트
  Sim3 −0.103 %, SE3 0.913 %; 20–50 m 국소 2 % 늘어남 Sim3 +0.190 % (보임); 30–45 m 횡 5 cm 국소 이동 Sim3 −0.003 %
  (보이지 않음; 검사 태그 RMSE 23.5 mm 로 보임); 강체 5 cm 는 둘 다 흡수 **[ran]** (`p_tape2`). `p_tape` 는
  통제-검사 쌍만 있어 이 지표의 근거가 아니다 **[ran]**.

### 3.20 AD-20. metric-native SE3 정합의 gate (P10-29)

* 선택지: (a) datum 과 같은 gate (LOO < 0.10 m, |s−1| ≤ 0.01) / (b) 측정용 gate 만: 배치 (유효 support 규칙), 반사
  검사, 단위 점검 |s_sim3 − 1| ≤ 0.10, 통제·검사 분리; 잔차·LOO·드리프트 기울기·Sim3 스케일은 기록.
* 결정 (P10-29 (b)): K2 처럼 스스로 미터인 센서의 SE3 정합 (MetricRegistrationRecord) 은 통제 `.ctr` 전부에 RANSAC
  없는 SE3 Umeyama 를 맞춘다 (§5 TH20). 거부: 통제 ≥ 5·덮음·s2/s1·s3/s1·σ3 규칙 실패, 반사 검사,
  |s_sim3 − 1| > 0.10 (단위 의심: 메시지가 mm·cm·ft·inch 를 짚음), 검사 id 가 통제에 있음 (exit 3), picked CSV 결속
  실패. LOO 잔차, chainage 순 잔차, 축 방향 드리프트 기울기와 표준오차, Sim3 스케일은 진단값으로 기록하고 gate 가
  아니다. 드리프트를 보정하지 않는다.
* 이유: 같은 70 m 장면에서 200 회 돌리면 1 % 스케일이면 통제 LOO 최대 393 [388, 398] mm, |s−1| 0.0099 이고, 0→2 %
  드리프트면 LOO 최대 443 mm, |s−1| 0.0101 이고, 횡 드리프트 5 mm/m 이면 LOO 최대 27 [21, 35] mm, 검사 RMSE 22 mm
  다 **[ran]** (`p_se3plain`). (a) 는 재려는 오차를 가진 K2 를 거부해 지시서 §5 ("드리프트가 보이게 한다") 를 막는다.
  단위 오류는 |s−1| ≥ 0.69 (ft 를 m 로 읽으면 s=0.3048; mm 0.999; cm 0.99; inch 0.975) 이므로 0.10 은 단위 오류를
  모두 잡고 10 % 까지의 실제 스케일 오차는 잰다 **[inferred]** (산술). datum (측량→E57) 은 다르다: 그쪽 잔차는 측량
  실수나 E57 결함이고 모든 센서의 기준을 흔들므로 datum gate 를 그대로 둔다.
* 근거: **[ran]** (`p_se3plain`); 지시서 §5 **[read]**.

### 3.21 AD-21. 검사 사진과 학습의 분리

* 결정:
  * 오늘의 기록: `FrameSetRecord.images[].sha256` 은 SfM 에 넘긴 바이트의 digest 다. image_set 은 원본을
    `shutil.copy2` 로 복사한다 (바이트 같음, EXIF 유지). video 프레임은 ffmpeg 추출, video360 은 crop PNG 재렌더다.
    parent 프레임에는 64-bit dHash (`FrameDecision.phash`) 만 있다. dataset 은 frame set 에서 영상을 복사하고
    `provenance/phase3/frameset.json` 을 해시에 넣는다. E57 dataset 은 staging 영상 digest 를 SourceAsset 으로만
    둔다. K2 vendor 모델에는 학습 영상이 없다. HEIC 는 `find_images` 가 조용히 건너뛴다.
  * 설계: `site check-photos` 가 센서마다 run_dir → run.json (dataset_id, dataset_hash) → dataset_dir 을
    `sha256_tree(DATASET_HASH_PATTERNS)` 로 다시 해시 → `images/**` 의 모든 파일 (train·test 모두) 과
    `provenance/phase3/frameset.json` 의 digest 를 걷는다. 다음 중 하나라도 맞으면 세트 전체를 거부한다 (exit 3): 원
    바이트 sha256 같음; 디코딩 픽셀 sha256 같음 (EXIF transpose 한 8-bit RGB); 같은 비율 (±1 %) 학습 영상과 64×48
    BOX 회색 축소판의 NCC ≥ 0.98 (§5 TH38); EXIF 촬영 정체 (Make, Model, BodySerialNumber 있으면,
    DateTimeOriginal+SubSecTimeOriginal) 같음. `FrameDecision.phash` 는 쓰지 않는다.
  * 한계 기록: crop·EXIF 밖 회전·비율 바뀐 편집은 못 잡는다. video·video360·E57·K2 학습 세트에는 이 검사가 공허하다
    (센서마다 이유와 함께 `vacuous` 기록). 가까운 자세의 다른 노출은 누수가 아니며 (사진, 센서) 마다
    `nearest_training_view {distance_m, angle_deg}` 로 적는다. 같은 기기 여부는 `same_device_as` (EXIF 또는 site.yaml
    선언) 로 적는다 (P10-8).
* 이유: 64-bit dHash 는 재인코딩 사본 (Hamming 0–3) 과 0.1–0.25 m 떨어진 다른 노출 (Hamming 0–8) 을 가르지 못한다.
  NCC 는 사본 (≥ 0.993) 과 다른 사진 (≤ 0.965) 을 가르지만 5 % crop (0.88–0.96) 은 놓친다.
* 근거: dHash·NCC 분리 **[ran]** (`p_dhash`); `minegs/ingest/video/models.py:45, :63-67, :78-90`,
  `minegs/ingest/video/build.py:282-287, :309-317, :413-418`, `minegs/dataset/from_sfm.py:227-233, :381-386`,
  `minegs/train/runner/base.py:33-44, :197-205`, `minegs/dataset/materialize.py:834-853` **[read]**.

### 3.22 AD-22. M4 자세 독립성, PnP 기준점, 오정렬 마스크

* PnP 기준점 생산자 (결정): DatumRecord 가 `pnp_points_TLS_GLOBAL.csv` (`id,x,y,z,frame`, 모서리 id 만) 를 쓴다.
  (a) 측량: 측량한 모서리만 (대각 하나면 2 개, 둘이면 4 개) datum SE3 로 TLS_GLOBAL 에 옮긴다. 측량하지 않은 모서리를
  만들어 내지 않는다. (b) E57: E57 tags.json 의 삼각측량 모서리. (c) E57 쪽이 picked_by_human 이면 (§6.7) picked CSV 의
  모서리를 TLS_GLOBAL 그대로 쓰고 `origin picked_by_human` 을 적는다 (**PO 확인**, §13.5 12). 대상 태그는 control ∪
  check ∪ photo 이고, split 의 태그가 출처에 없으면 이름을 짚어 거부한다. `.ctr` 은 PnP 에 쓰지 않는다 (대각 위의 점이라 제약을 더하지 않고 무게만
  늘린다). datum.json 은 태그마다 어느 모서리를 어디서 얻었는지 적는다. ACCEPTANCE 는 검사·사진 태그의 네 모서리를
  모두 측량하라고 권한다.
* PnP (결정): 왜곡을 편 모든 모서리로 SQPNP → `solvePnPRefineLM` → 잔차 > 3 mrad 모서리를 한 번 빼기 → 다시 풀기.
  사진마다: 제외 뒤 서로 다른 태그 ≥ 3, 기준 모서리가 한 평면이 아님 (중심화한 기준 모서리의 s3/s1 ≥ 0.05), RMS
  ≤ 2.5 mrad (§5 TH33). 그 뒤 픽셀 단위 τ_mis 마스크가 사진의 얼마를 쓸지 정한다. 제외된 사진은 사유를 남긴다.
* 자세 독립과 정합 섞임 (결정): PnP 는 datum 기준점 (TLS_GLOBAL) 만 쓴다. (a) 에서는 측량 출처, (b) 에서는 E57
  출처라 Matterport 행에 `pose_reference=true` 가 붙는다. PnP 공분산 s0²(JᵀJ)⁻¹ 를 각 센서가 렌더한 ED 깊이와 함께
  측정 해상도의 픽셀별 예측 2σ 변위로 옮기고, 센서들 중 최대가 τ_mis = 0.25 px 이하인 픽셀만 공통 마스크에 넣는다
  (§5 TH31). 센서 자신의 정합 오차는 가릴 수 없으므로 (사진, 센서) 마다 `sensor_tag_offset_px` (그 센서의 정합된
  태그 점 투영 − datum 점, 사진 안 태그) 와 위상상관 잔여 이동 (진단) 을 지표 옆에 두고, 센서 요약에 중앙 offset 과
  offset > τ_mis 인 사진 수를 적는다. 한 센서의 offset 때문에 사진을 빼지 않는다. 레코드는 렌더 값이 정합 오정렬을
  포함한다고 적는다.
* 이유: 측정 해상도에서 공통 0.5 px 오정렬은 정확한 선명 모델과 0.5 px 흐린 모델 사이의 PSNR·SSIM 순서를 뒤집는다.
  0.25 px 는 4 경우 모두 뒤집지 않았다. 태그만으로 한 PnP (양쪽 벽 4 장, 기준 2 mm) 는 1/4 해상도에서 p95 2.6 px
  오정렬이다. 공분산 예측은 사진의 93–98 % 에서 실제 오정렬을 덮고 (k ≥ 2), 예측 ≤ τ 인 점 중 τ 를 넘는 것은 2 %
  미만이다. solvePnPRansac 은 정확한 기준에서도 40 장 중 6 장을 못 풀었다. 태그 하나·한쪽 벽 PnP 는 뒤집힌다
  (116–164°). 지시서 배치로는 사진당 태그 ≥ 4 일 확률이 0 이다.
* 근거: 오정렬·PnP·마스크 합성 **[ran]** (`p_shift`, `p_pnp`, `p_pnp_mask`: OpenCV 4.11 SQPNP+LM, 셀마다 300 장);
  태그 PnP 와 배치 **[ran]** (C0 감사 A4 `dbg_pnp3`, `vis_pnp`, `sim_pnp`).

### 3.23 AD-23. `metrics.py` 와 `eval render --lpips`

* 결정: `minegs/eval/render/metrics.py:12-88` 과 `eval render` 는 Phase 10 에서 그대로다. 파일 끝에 `psnr_masked`,
  `ssim_masked` (마스크를 6 px 더 깎은 SSIM map 평균), `lpips_masked` (주입한 고정 net; 마스크 밖 렌더 픽셀은 사진으로
  채움; 공간 map 을 마스크 위에서 평균), `colour_fit` 를 더한다. 각각 shape 불일치, uint8/float 아닌 dtype, uint16,
  NaN/Inf, [0,1] 밖 값을 거부한다. C0 감사 A9 가 제안한 `eval render --lpips` 의 종료 동작 변경은 미룬다 (열린 항목,
  §13.4).
* 근거: `minegs/eval/render/metrics.py:12-88`, `tests/test_eval.py:224-228` **[read]**; **[ran]** (C0 감사 A6
  `metrics_probe`, A9 의 P1).

### 3.24 AD-24. `image360_set` (M5)

* 결정: 새 kind `image360_set` 이 `RingCropSpec`, `cut_ring_crops`, 선언된 pano_convention 요구, `_check_crops` 를
  video360 과 함께 쓴다. 스틸 전용 규칙: 원본은 디렉터리; 모든 스틸이 정확히 W == 2H; 세트 안 (W,H) 하나; 양성
  equirect 증거 (P10-23); 중복 제거 끔 (`hamming_threshold` 를 −1 로 기록), blur 점수는 유지·기록; EXIF
  DateTimeOriginal/SubSec/Offset, Make/Model, 원 크기 기록 (FrameSetRecord 1.1, §6.18; §5 TH40). video360 은
  그대로다. `dataset from-sfm` 은 image360_set 을 source `video360` 으로 옮긴다. DatasetSource 는 그대로다. e2e 와
  Phase 9 시각 경로는 image360_set 을 받지 않는다. `--hamming` 기본값은 None 이 되고 (지금 6,
  `minegs/cli/ingest.py:472`), None 은 video·video360·image_set 에서 6, image360_set 에서 명시 `--hamming` 은
  거부다. 명령은 기존 위치 인자 형식이다:
  `minegs ingest video frameset SOURCE_DIR OUT_DIR --kind image360_set --pano-source S ...` (`--pano-source` 는
  convention 출처 라벨, `minegs/cli/ingest.py:479-481`).
* 이유: video360 은 이미 파노라마 디렉터리를 받는다 (`minegs/cli/ingest.py:532-541`). 빈 곳은 입력이 아니라 스틸
  규칙이다. 새 DatasetSource 는 source 기준 거부 6 곳에 모두 더해야 하고 하나라도 빠지면 S2 다
  (`minegs/eval/protocol.py:78`, `minegs/core/manifest.py:337`, `minegs/train/supervision/depth.py:84`,
  `minegs/dataset/from_sfm.py:516`, `minegs/dataset/golden_gate_sfm.py:153`, `minegs/cli/dataset.py:448`). 마지막
  프레임 대비 중복 제거는 1–2 m 간격 스틸을 버린다 (0.5–5 m 이동에서 Hamming 2–6).
* 근거: `minegs/cli/ingest.py:462-573`, `minegs/dataset/from_sfm.py:82, :154-168, :199`,
  `minegs/ingest/video/dedup_blur.py:49-74` **[read]**; 이동별 dHash 거리 **[ran]** (`p_dhash`).

### 3.25 AD-25. 순위 문구 guard (P10-22)

* 결정: `minegs/viz/wording.py` 끝 (60 행 뒤) 에 `RANKING` 과 `ranking_violations()` 를 더한다 (16–20 행과 Phase 8
  상수는 그대로). 패턴 (IGNORECASE) 은 아래 세 줄을 줄바꿈 없이 이은 한 문자열이다.

  ```text
  (?<![a-z])best(?![a-z])|(?<![a-z])winn(?:er|ers|ing)(?![a-z])|(?<![a-z])most[\s\-_]*accurate(?![a-z])
  |(?<![a-z])superior(?:ity)?(?![a-z])|(?<![a-z])outperform[a-z]*|(?<![a-z])rank(?:ed|ing|s)?(?![a-z])
  |(?<![a-z])top[\s\-_]+performing(?![a-z])|최고|우수|가장\s*정확|승자|(?<![0-9A-Za-z_.])1\s*위(?![\w])|일위(?![\w])
  ```

  영어는 글자 경계라 `_`·`-` 도 구분자다. 한국어는 부분 문자열로 잡되 `1위` 는 앞이 숫자·글자가 아니고 뒤에 단어
  글자가 없을 때만 잡는다. 모든 Phase 10 명령에서 minegs 가 쓰는 모든 문자열 (json, csv, md, console; §6.0, §11,
  P10-T120), grid PNG 글자, M5 현장 탭, 그리고 읽을 때의 사용자 id (`sensor_id`·`site_id`) 에 적용한다. M1a PR 이
  `RANKING` 을 더하고, 각 단계 PR 이 자기 명령에 P10-T120 을 건다 (§1.5). site.yaml 자유 문장은 md/csv/console/PNG
  에 그리지 않는 verbatim 블록에만 들어간다. grid PNG 는 센서 id 와 숫자만 그린다. minegs 가 쓰는 문장에는 "rank" 를
  쓰지 않는다 (배치 퇴화는 `near_collinear`/`near_coplanar`).
* 이유: FORBIDDEN 은 Phase 8 viewer 어휘 규칙 (after/Δ/validat*/change/diff) 이고, 그 `\b` 꼴은 조사가 붙은 한국어를
  놓친다. P10-22 (b) 는 Phase 8 §5.3.4 와 Phase 9 의 `minegs/viz/wording.py:16-20` 인용을 고치지 않는다. 광업 용어
  "우수 유입"·"최고점" 은 부분 문자열로 잡히므로 minegs 가 쓰지 않는다. 사용자 id 는 `[a-z0-9_-]` 로 제한한다.
* 근거: M0 설계 검토에서 시험한 다른 패턴은 놓침 3 (`best_iphone`, `mostaccurate`, `rank 1`) 과 오탐 7 ("T1 위치 오차
  (m)", "검사 태그 c1 위쪽 모서리", "station 21 위험 구간", "T11 위", "T1 위", "21위치", "chainage 31 위") 을 냈고,
  위 패턴은 should_hit 28 개와 should_pass 24 개에서 놓침 0, 오탐 0 이다 **[ran]** (`p_rank2`);
  `minegs/viz/wording.py:16-20` **[read]**; 기존 Phase 8 테스트 208 개 **[ran]** (C0 감사 A5 `probe_wording`).

### 3.26 AD-26. O-18 너머의 Phase 10 거부 (새 코드에서만)

* 결정: Phase 10 입력 자리에서만 다음을 거부한다. 조밀 reference cloud 의 frame 은 정확히 TLS_GLOBAL 이다
  (SFM_INTERNAL, 3DGS 속성 유무와 무관한 UNKNOWN, LOCAL_METRIC, SOURCE, SCANNER, BACKEND_INTERNAL, 그 밖의 문자열 예
  SITE_DATUM 은 거부). 3DGS 센서 기하·시점 모델은 검증된 run+dataset 결속으로만 받는다 (LOCAL_METRIC + manifest
  `T_tls_from_local`, `require_metric_outputs`). K2 는 M2 import 레코드로만 받는다. 자신이나 조상 디렉터리에
  `visual.json`·`visual_export.json`·`export.json` 이 있는 입력 경로는 거부한다 (Phase 8/9 tree). 기존 명령은 O-18
  이상으로 조이지 않는다.
* 이유: O-18 뒤에도 SOURCE/LOCAL_METRIC/UNKNOWN-xyz reference 는 eval geometry/register 에서 받아진다 (Phase 9 계약
  §13.4 의 O-18 해석 행 (d), `docs/PHASE9_CONTRACT.md:1972`). K2-frame CSV + SOURCE cloud 는 claim_allowed=True 를
  준다. 기존 명령을 조이면 `tests/test_depth_render.py:576-583` 과 V-T62/V-T63 이 깨진다 (S6).
* 근거: `docs/PHASE9_CONTRACT.md:849-926` **[read]**; **[ran]** (C0 감사 A8 `probe_ref`, `probe_ref2`).

### 3.27 AD-27. site.yaml 로더 규약

* 결정: 전용 로더를 쓴다: `read_user_text` (utf-8-sig, cp949 → ContractError) → 어느 깊이에서든 중복 키를 거부하는
  PyYAML SafeLoader 하위 클래스 → `VersionedModel` extra=forbid, StrictStr id. 지시서 §2 는 `read_user_text`·
  `load_structured` 를 말하지만 site.yaml 의 YAML 해석은 `load_structured` 대신 이 SafeLoader 가 한다 (지시서와 다름,
  §1.6; utf-8-sig 읽기는 같다). 접미사는 정확히 `.yaml`/`.yml` (소문자). 경로는 site.yaml 의 디렉터리 기준 상대
  (`pair_load._resolve` 선례) 이고, 절대 POSIX 를 허용한다. Windows 드라이브 (`D:\`, `D:/`), UNC, 앞 `~`, 제어 문자,
  앞뒤 공백은 거부하고 `/mnt/<drive>/…` 를 안내한다. 모든 파일
  산출물은 site.yaml 에서 sha256 로 고정하고, 디렉터리 산출물은 그 레코드 JSON 의 sha256 로 고정한다. 태그 id 는
  AD-13 의 정규식이다. 통제·검사 id 가 들어가야 할 CSV 에 없으면 이름을 짚어 거부하고, 교집합으로 줄이지 않는다.
* 이유: `yaml.safe_load` 는 중복 키의 마지막 값을 쓰고 07→7, 010→8, no→False 로 읽는다. `load_structured` 는 `.YAML`
  을 JSON 으로 읽는다. `match_by_id` 는 공통이 아닌 id 를 조용히 버린다.
* 근거: `minegs/core/config.py:147-152`, `minegs/core/textio.py:17-27`, `minegs/eval/change/pair_load.py:109-160`,
  `minegs/eval/register/initial_alignment.py:28-34` **[read]**; YAML 읽기와 공백 든 한국어 경로의 CSV **[ran]** (C0
  감사 `p_yaml`, `p_csv`).

### 3.28 AD-28. 상태, 성숙도, native Windows

* 결정: 쓴 레코드의 `status` 는 `comparable | undecidable` (판단 불가) 와 사유 코드다. 둘 다 exit 0 이고
  undecidable 레코드의 숫자는 모두 `diagnostic` 키 아래에 있다. 주입한 렌더러로 만든 view 레코드는 `structural_only`
  로 상한이 걸린다. 레코드에는 성숙도 문구를 넣지 않는다. 고정 문구 (예: "G1: synthetic tests only; real data not
  run; G2 not performed") 는 PO 가 실데이터로 만든 레코드에서 거짓이 된다. 대신
  `contract {document: "docs/PHASE10_CONTRACT.md", thresholds_id: "phase10-m0"}` 를 적는다. 성숙도는 M6 의 성숙도
  표가 명령마다 적는다 (§10.3). 실행 기준은 WSL2 Ubuntu 22.04 이고 native Windows 는 NOT VERIFIED 다.
* 촬영 시간·반복 촬영 (결정): SiteRecord `sensors[].capture_time_min` (사용자 선언, 그대로) 은 비교 표의 열로
  나간다. 없으면 "기록 없음" 이다. `repeat_of` 가 있는 센서는 보통 센서처럼 모든 지표를 받고, 추가로 `repeat_pairs`
  블록이 생긴다: 두 정합의 검사 태그 위치 차 (태그별 |p_a − p_b| 와 RMS), 두 센서 단면 사이의 station median|dr|
  (둘의 공통 station 에서), 그리고 지표마다 두 값과 차. 해석 문구 없이 숫자만 적는다.
* 근거: 지시서 §2, §9; `docs/PHASE7_CONTRACT.md:1409` **[read]**.

### 3.29 AD-29. 검사 카메라 보정 gate (`site calibrate`)

* 결정: 보기 ≥ 15 장, 모서리 덮음 (4×4 격자, 보기들의 합집합) ≥ 12/16 칸, RMS ≤ 0.5 px (큰 오류만),
  `calibrateCameraExtended` 의 대각 `stdDeviationsIntrinsics` 로 몬테카를로한 예측 2σ 모델 변위의 p95 ≤ 0.2 px (측정
  해상도 s=8 에서; 상관은 무시, 기록) (§5 TH37). 모델은 OpenCV 표준 (k1,k2,p1,p2,k3) 이다.
* 이유: RMS 는 좋은·나쁜 보정을 가르지 못했다 (나쁜 경우 RMS 0.04–0.31 px, 실제 모델 오차 3.9–17 px). 예측 변위는
  갈랐다 (2016 px 폭에서 나쁜 경우 2.2–8.8 px, 좋은 15 장 0.68–1.06 px; gate 는 그 폭에서 1.6 px).
* 근거: **[ran]** (`p_calib`, `p_calib_ext`: OpenCV 4.11.0, numpy 1.26.4, 9×6 합성 보드).

### 3.30 AD-30. 잡음 envelope 와 사전 약속

* 결정: envelope 에 기대는 gate (T_rms, datum LOO·|s−1|, E57 변 길이, 배치 σ3, 측량·picked 대각, PnP·τ_mis, 보정) 를
  §5.2 의 표 한 곳에 모으고, 각 envelope 의 출처 (측정 또는 가정) 를 적는다. 사전 약속: 현장 잡음이 envelope 보다
  커서 생긴 거부·제외는 숫자와 함께 H1/G2 의 발견으로 기록한다. 값은 새 합성 근거를 실은 새 계약 판 (개정 PR) 으로만
  바뀌고, 현장 자료가 실패했다는 이유로는 바뀌지 않는다. 옛 값으로 만든 결과는 그대로 남는다.
* 근거: Theta 전 시야 RMS p50 2.81 mrad @1 mrad/3 mm **[ran]** (`probe_triang_s0`) 이고, 자세 잡음이 2 배면 대부분
  4.0 mrad 를 넘는다 **[inferred]** (§5.2); 20 mm 잡음 LOO 오경보 0.122 (n=4), 0.072 (n=5), 0.014 (n=7) **[ran]**
  (`probe_loo`, M0 설계 검토에서 다시 실행).

### 3.31 AD-31. 합성 근거가 없던 고정값

* 측량 대각 (§5 TH13): |d − side·√2| ≤ 15 mm, 두 대각 중점 차 ≤ 10 mm. 0.2 m 태그, 모서리 2 mm/축에서 오거부는
  대각 하나 0, 둘 2.5e-5 다. 인접 쌍 오표기는 1.00 잡힌다. 모서리 50 mm 오류는 대각 하나 0.70, 둘 1.00 잡힌다.
  모서리 20 mm 오류는 대각 하나 0.25 다 (중심 10 mm 치우침이 남을 수 있다: 한계로 적고 ACCEPTANCE 는 두 대각을
  권한다) **[ran]** (`p_diag`).
* picked_by_human 대각 (§5 TH14): |d − side·√2| ≤ 40 mm, 중점 차 ≤ 40 mm. 다른 후보 30 mm / 10 mm 는 picking 잡음
  5 mm 에서 두 대각 태그의 26 % 를 잘못 거부한다. 40/40 mm 는 잡음 ≤ 5 mm 에서 오거부 0, 10 mm 에서 0.010, 15 mm 에서 0.175
  이고, 인접 쌍 오표기는 ≥ 0.97 잡는다 **[ran]** (`p_diag`). 값은 "오표기 신호 83 mm 의 절반" 이라는 기하로 정했고,
  picking 정밀도는 현장 양이므로 S5 위험으로 표시한다 (picking 잡음 > 10 mm 이면 거부가 발견으로 기록된다).
* q=4 (렌더를 사진/2 에서 하고 사진/8 로 면적 평균, §5 TH29) 는 pass/fail 임계값이 아니라 처리 상수다. 근거는
  **[inferred]** 이고 (classic rasterizer 의 aliasing 을 줄임) GPU 가 없어 돌리지 않았다. G1 은 그 효과를 시험하지
  않는다. 바꾸려면 합성 장면의 GPU 렌더 근거를 실은 계약 개정이 필요하고, 현장 렌더를 보고 바꾸지 않는다.
* "사용한 사진이 있는 10 m chainage 구간 ≥ 60 %" (§5 TH34) 는 지시서 §7 의 "고루" 를 옮긴 PO 상수이고 합성 근거를
  주장하지 않는다 (**PO 확인**). "사용 사진 ≥ 12" 의 근거는 n=12 에서 순서통계 95 % 구간이 있고 덮음이 0.96 이라는
  것이다 **[ran]** (`p_ci_photo`).

### 3.32 AD-32. reference cloud 크기

* 결정: `site reference-cloud` 는 두 구성 파일을 쓴다: `reference_TLS_GLOBAL.ply` (모든 점, float64) 와
  `reference_TLS_GLOBAL_reg.ply` (결정적 부분표본: 점이 2,000,000 개를 넘으면
  `numpy.random.default_rng(0).choice(n, 2_000_000, replace=False)` 를 정렬해 고름). 둘 다 `reference.json` 이 sha 로
  묶는다. `eval register --reference-ply` 는 `_reg` 를 쓰고 (정합 진단은 cloud-to-cloud 통계라 부분표본으로 충분),
  register-check 는 `registration.reference_sha256` 이 그 sha 와 같기를 요구한다. M3 단면·표면은 전체 cloud 를
  쓴다. 전체 cloud 의 메모리 요구는 M1b 가 merge 된 뒤 PO 기계에서 이 명령을 처음 돌릴 때 재서 ACCEPTANCE 에 기록한다
  (AC-11; float64 xyz 는 점당 24 B, 1e8 점이면 2.4 GB 에 KD-tree 가 더해짐 **[inferred]**). 파일럿 H1 에는 M1a 만
  필요하다 (§1.5).
* 근거: `minegs/eval/register/run.py:166-170` (PLY 전체를 읽음) **[read]**; Matterport E57 은 약 1e8 점일 수 있다
  (열린 항목, §13.4).

### 3.33 AD-33. 감사 주장 두 개의 정정

* 결정: P10-2 의 선택지 (ii) 의 비용은 `441b2f0` 의 git grep 세 개로 인용한다.
  * `Literal` 6 곳: `git grep -nE 'Literal\[[^]]*TLS_GLOBAL' 441b2f0 -- minegs`.
  * frame 비교 18 줄: 아래 패턴 (C0 감사가 적은 그대로) 에 걸리는 줄은 22 이고, 그 가운데 4 줄은 비교가 아니다
    (정의 `minegs/core/frames.py:39`, 오류 문구 `:57`, docstring `minegs/eval/change/pair.py:927`, Literal 기본값
    `minegs/eval/register/models.py:114`). 이 패턴은 `in (...)` 꼴의 비교 (`minegs/train/supervision/depth.py:501`) 를
    놓친다: `git grep -nE '!= "TLS_GLOBAL"|== "TLS_GLOBAL"|Frame.TLS_GLOBAL|METRIC_FRAMES' 441b2f0 -- minegs`.
  * `TLS_GLOBAL` 을 쓰는 추적 minegs 파일 44 개: `git grep -l TLS_GLOBAL 441b2f0 -- minegs`.

  register 는 `--overwrite` 없이는 비어 있지 않은 출력 디렉터리를 거부하며 (`minegs/eval/register/run.py:211-213`),
  write-once 는 아니다. 두 정정은 §2.10 에도 적었다.
* 근거: `441b2f0` 의 위 git grep 이 6 / 22 (비교 18) / 44 를 낸다 **[ran]** (M0 설계 검토에서 다시 실행해 같은 수).

### 3.34 AD-34. 지시서 이탈은 §4 의 표 하나에 모은다

* 결정: 지시서와 다른 결정은 §4 의 표 D1–D30 에 모은다. 각 행은 지시서의 문장, 이 계약의 규칙, 이유와 해당 AD 를
  적는다. 근거는 그 AD 에 있다. P10 결정의 추천이 지시서와 다르면서 D 행이 없는 곳은 §13.1·§13.2 의 "지시서와 다름"
  열이 적고, 그 목록과 AD-27 의 로더는 §1.6 이 가리킨다.
* 이유: 표시 없는 이탈은 PO 가 볼 수 없다.

## 4. 지시서와 다른 점

이 표는 지시서와 이 계약이 다른 곳이다 (PO 결정 2026-12-17, §13). 각 행은 P10 결정 (§13.1, §13.2) 이거나 그
결정에서 나온 규칙이다. 임계값은 P10-11 (§5 의 표 전체를 M0 에 고정) 에서 나오고, 그 밖의 행의 P10 번호는 행 안이나
행이 가리키는 AD 에 있다. 예외는 둘이다. D25 는 결정이 아니라 지시서 문장의 사실 정정이다. D8 (SVG 만), D15 (줄자의
독립 쌍), D16 (G1 의 5 cm 이동 둘), D22 (검사 사진 분리 방법), D24 (M5 명령 형식), D30 (검사 사진 세트의 자리) 는 번호
결정에 딸리지 않은 이 계약의 결정이라 **PO 확인** 이다. 근거는 해당 AD 에 있다. 임계값 행 (D2, D4, D5, D19, D20) 의
이유 열은 지시서 값보다 더 엄격한지 더 느슨한지 적는다. 그 값은 모두 M0 에서 고정했고 현장 자료를 본 뒤 바꾸지 않는다
(§1.6, P10-11).

| # | 지시서 | 이 계약 | 이유 (근거는 해당 AD) |
|---|---|---|---|
| D1 | `triangulate --e57-panos PANO_DIR` | `--e57-dataset DATASET_DIR` (0C e57_pinhole 만), 0B·spherical·PanoSource·\|c\|≥4096 m 거부 (P10-28) | SOURCE→TLS 선언은 0C 에만, convention 오류는 RMS 로 안 보임 (AD-7) |
| D2 | 태그당 view ≥ 3, 교차각 ≥ 5°, RMS ≤ 1.0 px | 서로 다른 광학 중심 ≥ 3, 최대 각 ≥ 20°, RMS ≤ 4.0 mrad | 5° 는 오차 10 배, 1.0 px 는 좋은 태그의 절반 거부 (AD-2, AD-3). 더 엄격: 서로 다른 중심으로 셈, 교차각 5° → 20°. 더 느슨: RMS 1.0 px → 4.0 mrad (f=600 에서 2.4 px, f=2048 에서 8.2 px, f=2800 에서 11.2 px) |
| D3 | 측량은 모서리, 점 종류 미정 | 정합·datum·검사는 `.ctr` 만, 모서리는 진단·PnP (P10-3) | SUBPIX 안쪽 치우침 2.8 mm (AD-4) |
| D4 | datum-check: 통제 모서리의 s3/s1 하한 | `.ctr` 의 s2/s1 ≥ 0.03, s3/s1 ≥ 0.005, σ3 ≥ 0.10 m, 덮음 ≥ 0.80, 유효 support 에도 적용 | 거울상 배제에 비평면 필요 (AD-5). 더 엄격 |
| D5 | 통제 ≥ 4 | 통제 ≥ 5 (분할·유효 support) | n ≤ 4 에서 RANSAC 없음 (AD-12). 더 엄격 |
| D6 | CSV 는 `id,x,y,z` 만 | 다섯째 열 `frame`, register 가 어긋난 frame 열 거부 (P10-19) | S1 경로 차단 (AD-10) |
| D7 | 지시서 §4 register 명령 `--basis known_target` 만, `--reference-ply` 없음 | (a) known_target, (b) sim3_to_tls + `--target-ranges-m`, 언제나 `--reference-ply` (정합용 부분표본) | (b) 의 known_target 은 거짓 출처 기록, reference 는 필수 (AD-8, AD-32) |
| D8 | tag-sheet `SHEET.pdf` | SVG 만 (`--out-root`), 새 PDF 의존성 없음 | 의존성 최소 |
| D9 | 검출기는 `[video]` 의 OpenCV, 새 의존성 없음 | 새 extra `tags = ["opencv-python-headless>=4.11,<4.12"]`, maxCorrectionBits 명시 | trainer venv numpy<2, 4.x 기본 mcb 0 (P10-4) |
| D10 | `.partial → rename` write-once | O_EXCL+link, 레코드 마지막, `--out-root` + 내용 id (P10-26) | rename 은 덮어씀 (AD-14) |
| D11 | 명령마다 `--out DIR` | `--out-root DIR` → `DIR/<id>/` | 새 분할 → 새 id, GUI 고정 root (AD-14) |
| D12 | M3 입력은 기존 `eval sections`·`eval geometry` 출력 | compare-sensors 가 직접 자르고 그 JSON 은 거부 | SectionRecord 는 원 frame 을 모르고 dataset 하나에 묶임 (AD-18) |
| D13 | grid 규칙은 compare-paths 와 같다 | Phase 7 식 정체 규칙 + reference 하나 | compare-paths 는 축 sha·reference·station 이동을 못 봄 (AD-18) |
| D14 | 단면 편차 지표 미정 | bin 별 반경 dr (m) 주, 면적 보조 | 면적은 5 cm 이동을 못 봄 (AD-18) |
| D15 | 줄자는 "기준 좌표계와 무관한 스케일 검사" | Sim(3) 센서에는 비 support 쌍만 독립, 통제 쌍은 fit_constrained | Sim(3) 가 스케일을 통제 태그에 맞춤 (AD-19) |
| D16 | G1 "5 cm 평행이동" | 강체 5 cm (흡수됨을 기록) 와 30–45 m 국소 5 cm (검사 태그·단면이 잡음) 를 따로 | 강체 이동은 태그 정합이 흡수 (AD-19, §10.2) |
| D17 | CI 는 태그·station bootstrap | 태그 chi²(3n), station moving-block bootstrap, 사진 순서통계 (P10-21) | n=4 percentile bootstrap 덮음 0.76 (`p_ci`; `probe_bootstrap` 0.78, `ci_check` 0.77; 좁음) |
| D18 | 순위어를 FORBIDDEN 에 더함 | 별도 RANKING 패턴 (P10-22) | FORBIDDEN 은 Phase 8 어휘 규칙, 한국어 조사 놓침 (AD-25) |
| D19 | PnP: RANSAC 뒤 최적화, 태그 ≥ 4, RMS ≤ 2.0 px | SQPNP+LM, 태그 ≥ 3, 비평면, RMS ≤ 2.5 mrad, 픽셀 τ_mis 마스크, 사진 태그 (P10-20) | 지시서 배치로 사진당 4 장 확률 0, RANSAC 실패 6/40 (AD-22). 더 느슨: 태그 ≥ 4 → ≥ 3, RMS 2.0 px → 2.5 mrad (f=2900 에서 7.3 px). 더 엄격: 비평면 기준 모서리, 픽셀 τ_mis 마스크 |
| D20 | 검사 사진 ≥ 20 (촬영) | 촬영 ≥ 20 은 ACCEPTANCE, 판단 하한은 사용 ≥ 12 + 구간 ≥ 60 % | 순서통계 구간 (AD-31). 더 느슨: 지시서는 촬영 ≥ 20 장을 요구하고 제외 뒤 하한은 정하지 않았다; 이 계약의 판단 하한은 사용 12 장 (20 보다 낮음). 구간 ≥ 60 % 는 합성 근거 없는 PO 상수 (AD-31) |
| D21 | 색 보정값이 주 지표 | `*_cc` 이름, Claim.RENDER_QUALITY 아님, 원본 옆에 (P10-7) | `docs/PHASE4_CONTRACT.md:133-134` |
| D22 | 검사 사진 sha256 이 학습 frame set 에 있으면 거부 | 원 바이트 + 픽셀 sha + NCC + EXIF 정체, 공허한 경우 기록 | sha 만으로는 image_set 사본만 잡음 (AD-21) |
| D23 | LPIPS 는 torchvision AlexNet 다운로드 | minegs 는 내려받지 않음, 전체 sha256 검사 (P10-16) | torch.hub 는 8 hex 만 확인 |
| D24 | M5 `--kind image360_set --pano-source THETA_JPG_DIR --out FS_DIR` | 위치 인자 `SOURCE_DIR OUT_DIR`, `--pano-source` 는 라벨 | 기존 CLI 의미 (AD-24) |
| D25 | 지시서 §0 "360 스틸 입력 없음" | video360 은 이미 파노라마 디렉터리를 받음; 빈 곳은 스틸 규칙 | `minegs/cli/ingest.py:532-541` |
| D26 | M1 negative test "E57 sweep 자세 CSV 의 frame 은 TLS_GLOBAL" | 0C 선언을 적용했을 때만 TLS_GLOBAL, 0B 는 거부 (M1b, P10-T24) | AD-7 |
| D27 | K2 정합: SE3 기본, 단위 불명 거부 | SE3 에 측정용 gate 만, datum gate 는 쓰지 않음 (P10-29) | datum gate 는 드리프트 K2 를 거부 (AD-20) |
| D28 | 런처 허용 목록에 detect·triangulate·datum-check·register·compare-sensors·compare-views | 그 밖에 validate·reference-cloud·register-check·calibrate·check-photos (L7–L17) | compare-views 가 보정·검사 사진 출력을 씀 (P10-13) |
| D29 | 정합 claim (지시서는 말하지 않음, Phase 3 §7 은 현장 자료로 임계값) | claim_allowed 를 요구하지 않고 그대로 복사 (P10-17) | S5 회피 (AD-17) |
| D30 | 지시서 §3: `site.yaml` (SiteRecord) 이 검사 사진 세트를 담음 | 검사 사진 디렉터리와 보정 사진은 `site calibrate`·`site check-photos` 의 입력이다. CheckPhotoSetRecord 가 사진마다 sha256 과 `site_yaml_sha256` 을 묶고 `compare-views --check-photos` 로 넘어간다. site.yaml 에는 `check_camera.same_device_as` 만 둔다 (**PO 확인**) | 사진 세트는 CP 레코드가 사진마다 sha256 으로 묶는다 (§6.16). CP 레코드는 `site_yaml_sha256` 을 묶으므로 site.yaml 이 그것을 핀하지 않는다 (순환 없음, AD-13) |

## 5. 임계값

이 절의 값은 모두 `thresholds_id = "phase10-m0"` 하나에 속한다. 모든 값은 M0 에서 고정했다 (지시서 §2 "임계값은 M0
freeze 때 합성 근거로 정하고, 현장 데이터를 본 뒤 바꾸지 않는다", P10-11). 근거는 행마다 적었다. 대부분은 TH1 이 선언한
잡음 envelope (§5.2) 아래의 합성 자료다. TH18·TH19 는 기하 추론, TH22·TH28 은 기존 코드 기본값, TH29 의 q 는 근거가
추론인 처리 상수, TH39 는 출처 상수다. TH34 의 "구간 ≥ 60 %" 는 합성 근거를 주장하지 않는 PO 상수다 (AD-31). 어느
값도 현장 자료를 기다리지 않는다. `site.yaml` 이나 CLI 옵션으로 값을 덮어쓸 수 없다. 임계값 덮어쓰기 옵션은 어느
명령에도 없다 (§7.1). 값을 바꾸려면 새 합성 근거를 실은 새 계약 판이 필요하다. `thresholds_id` 가 바뀌면 모든 출력 id 가 바뀐다 (AD-14).

열의 뜻. "합성 근거" 는 값을 정한 합성 실행이나 읽은 코드다. probe 는 저장소 밖 scratch 에서 돌렸고 commit 하지
않았다 (§15). "현장 자료 필요" 는 값을 정하는 데 현장 자료가 필요한지 (지시서 §3 S5) 를 적는다. "없음" 은 현장 자료 없이
값을 정했다는 뜻이다.

### 5.1 임계값 표

| # | 이름 | 값 | 정의 | 합성 근거 | 현장 자료 필요 |
|---|---|---|---|---|---|
| TH1 | 설계 envelope (gate 아님, 선언한 가정) | 모서리 잡음 0.5 px/축; SfM 자세 잡음 광학 중심마다 회전 1 mrad/축, 위치 3 mm/축; 측량 모서리 2 mm/축; E57 태그 `.ctr` 3 mm/축; picking 잡음 ≤ 10 mm | 아래 합성 임계값이 모두 이 잡음 모형에서 나옴; 지시서 §4 의 "0.5 px 픽셀 잡음" 은 모서리 위치 잡음으로 정의 | 이 잡음 모형의 합성 **[ran]** (`probe_triang`, `probe_datum`); SUBPIX 모서리 오차 50 px 이상 0.2–0.45 px, C0 감사 A4 (§2.4) **[ran]** | 없음. 크면 §5.2 의 사전 약속 |
| TH2 | T_views | 서로 다른 광학 중심 ≥ 3 | 360: `CropRecord.parent_frame`; E57: 0C capture group; video/image_set: 영상 한 장 | 한 sweep 의 관측만으로는 cond(A) 3e15, C0 감사 A2 (§2.2) **[ran]** (`probe3_pinhole_cube`); crop 관측 중앙값 28 이 parent 14 개뿐, C0 감사 A3 (§2.3) **[ran]** (`analyze`) | 없음 |
| TH3 | T_angle | ≥ 20° | 서로 다른 두 중심에서 삼각측량한 `.ctr` 로 가는 광선 사이 최대 각 | k=3 `.ctr` p95 @1 mrad: 123/54/37.5/12.5 mm (Theta 5–10/10–20/20–30/≥45°) **[ran]** (`probe_triang_s0`); 20° 가 Theta·E57 0 %, iPhone 4.6 % 거부 **[ran]** (`probe_triang2`) | 없음 |
| TH4 | T_rms | ≤ 4.0 mrad | `1000·sqrt(Σ\|r\|²/f² / N_obs)`, 태그의 모든 모서리 관측; r 은 검출 영상 px (연속 규약); f = sqrt(fx·fy); `rms_px` 기록 | envelope 에서 k=3 p99 2.4–3.5, p99.9 2.8–4.4 mrad; 0.1 m 중복 id 합침 ≥ 7.7 mrad **[ran]** (`probe_triang`) | 없음 (§5.2) |
| TH5 | 검출 최소 변 | ≥ 20 px (미만 `below_min_side`); minMarkerPerimeterRate = 80/max(W,H); ACCEPTANCE 권장 ≥ 30 px | 검출 사각형의 가장 짧은 변 (px) | SUBPIX 20 px 검출 74–100 % (이상적), 오차 0.42–0.83 px; 30 px ≥ 98 %; 기본 0.03 rate 는 4K 의 20–30 px 태그를 버림, C0 감사 A4 (§2.4) **[ran]** | 없음 |
| TH6 | 검출기 상수 | tag36h11; maxCorrectionBits=5; errorCorrectionRate=0.6 (≤ 3 비트 수정); CORNER_REFINE_SUBPIX; detectInvertedMarker=false; opencv-python-headless 4.11.x | `tag_detections.json` 에 DetectorParameters 전체와 함께 기록 | 약 24k 회 틀린 id 0; mcb=5 의 4.11 이 20 px 를 5.1 수준으로 검출, C0 감사 A4 (§2.4) **[ran]** (`bench`, `mcb_probe`); 4.11.0.86 은 numpy 2.4.6 에서도 동작 **[ran]**; 거울상 여유 1 비트 (AD-16) **[ran]** (`mirror_ids`) | 없음 |
| TH7 | 360 K 일치 | fx, fy, cx, cy 각각 \|K_model/K_crop − 1\| ≤ 1e-6 | 등록된 모든 crop 의 `cameras.txt` intrinsics 대 CropRecord K | K 고정이면 정확히 같음; fy −40 % drift 는 1 px RMS 를 통과하고 검사 오차 0.555 m, C0 감사 A3 (§2.3) **[ran]** (`analyze`) | 없음 |
| TH8 | 360 view 흐름 완전성 | ≥ 0.90 | view 마다: 그 view 의 등록 crop 수 / 가장 많이 등록된 view 의 수 | rig 없는 SfM 에서 옆 view 0/50, 다른 view 50/50, C0 감사 A3 (§2.3) **[ran]** | 없음 |
| TH9 | 360 같은 parent 중심 퍼짐 | ≤ 0.05 | parent 마다 max_i \|C_i − 평균\| / 연속 parent 평균 중심 사이 거리의 중앙값, 그 최대 (SFM_INTERNAL 에서 척도 무관) | 좋은 구성 0.002–0.023, 나쁜 구성 0.156–75, C0 감사 A3 (§2.3) **[ran]** | 없음 |
| TH10 | 360 같은 parent 회전 불일치 | ≤ 0.5° | 한 parent 안에서 R_world_from_cam_i·R_cam_i_from_pano 의 불일치 | 좋은 ≤ 0.23°, 나쁜 42–178°, C0 감사 A3 (§2.3) **[ran]** | 없음 |
| TH11 | E57 SOURCE 좌표 크기 | 좌표마다 < 4096 m | SOURCE 카메라 중심 = T_source_from_tls · TLS_GLOBAL 중심 | float32 간격 4096 m 아래 0.244 mm, 4096 m 에서 0.488 mm **[ran]** (`probe_drift`); 4.15e6 m 에서 44 mm, C0 감사 A2 (§2.2) **[ran]** (`probe4b_e57_embedded`) | 없음 |
| TH12 | E57 태그 변 길이 (datum-check 에서 gate) | \|변 − 선언 변\| ≤ 20 mm | datum 의 E57 쪽 (TLS_GLOBAL) 태그의 삼각측량 변 길이만; SfM 센서는 기록만 | E57 변 오차 최대 2.5 mm (정확한 자세), 2.8 mm (1 mrad) **[ran]** | 없음 (§5.2) |
| TH13 | 측량 대각·중점 | \|d − side·√2\| ≤ 15 mm; 두 대각 중점 차 ≤ 10 mm | 태그마다 측량 CSV 에서 | 2 mm: 오거부 ≤ 2.5e-5, 인접 오표기 1.00, 모서리 50 mm 오류 0.70/1.00 (대각 1/2 개) **[ran]** (`p_diag`) | 없음 |
| TH14 | picked_by_human 대각·중점 | \|d − side·√2\| ≤ 40 mm; 중점 차 ≤ 40 mm | 태그마다 picked CSV 에서 | picking 5 mm 오거부 0, 10 mm 0.010, 15 mm 0.175; 인접 오표기 ≥ 0.97 **[ran]** (`p_diag`); 값은 오표기 신호 83 mm 의 절반 (기하) **[inferred]** | picking 정밀도는 현장 양: S5 위험으로 표시 (§5.2) |
| TH15 | 배치 규칙 | n_control ≥ 5; n_check ≥ 4; 덮음 ≥ 0.80; s2/s1 ≥ 0.03; s3/s1 ≥ 0.005; σ3 ≥ 0.10 m | 중심화한 통제 `.ctr`, σ_k = 특이값/√n; n_check ≥ 4 는 분할에만 (TH24), 나머지는 분할과 센서마다 유효 support (통제 태그만) 에 적용 | σ3 ≥ 0.104 m 에서 태그 잡음 ≤ 20 mm 까지 검출 1.00, 오경보 0 **[ran]** (`probe_layout`, `probe_layout_sweep`, `probe_mirror_subset`); n ≤ 4 는 RANSAC 없이 Umeyama `minegs/eval/register/initial_alignment.py:57-58` **[read]** | 없음 |
| TH16 | datum SE3 gate | 모든 통제 태그 LOO 잔차 < 0.10 m; 반사 fit 이 정상 fit 보다 낫지 않음; \|s_sim3 − 1\| ≤ 0.01; projected_grid 면 0.99 < k < 1.01 선언 필요 | 통제 `.ctr` 에 측량→TLS_GLOBAL SE3 (Umeyama, 스케일 없음, RANSAC 없음) | ENU 통제 잔차 최대 13.5 mm, \|s−1\| 최대 218 ppm, NEU 반사 100 %, feet 0.695 **[ran]** (`probe_datum`); 0.15 m 오류 ≥ 97 % 검출, ≤ 10 mm 잡음에서 오경보 0 **[ran]** (`probe_loo`) | 없음 (§5.2) |
| TH17 | register 재유도 허용치 | 모든 태그 점에서 최대 차 ≤ 1e-9 m (허용치는 이것 하나, AD-9; 재유도의 inlier mask 는 기록만 한다. register 는 mask 를 기록하지 않아 비교할 값이 없다, §2.1 #4) | 기록된 T_tls_from_sfm 대 두 sha-결속 CSV 로 다시 맞춘 T | 비트 단위 같음, 최대 3.55e-15 m **[ran]** (`probe_rederive`, M0 설계 검토에서 재현) | 없음 |
| TH18 | 태그 support 구간 반폭 (P10-1 (b)) | 0.5 m | `--target-ranges-m` = 통제 chainage ± 0.5 m 의 합집합 | 태그 반변 0.1 m + 0.1 m slab 의 절반 = 0.15 m, 3 배 넘는 여유 (기하) **[inferred]** | 없음 |
| TH19 | centerline 일관성 | 분할의 모든 태그 `.ctr` 가 site centerline 에서 10 m 안 | TLS_GLOBAL 에서 centerline polyline 까지의 최단 거리 | 갱도 반폭 약 2.5 m 이라 10 m 는 틀린 frame 만 잡음 (기하) **[inferred]** | 없음 |
| TH20 | metric-native (K2) SE3 gate (P10-29 (b)) | 배치 규칙 (TH15) 을 통제 전체에; 반사 검사; \|s_sim3 − 1\| ≤ 0.10 (단위 점검); LOO·잔차·드리프트 기울기는 기록만 | 통제 `.ctr` 전체에 RANSAC 없는 SE3 | 1 % 스케일: LOO 최대 393 mm, \|s−1\| 0.0099 → 측정 **[ran]** (`p_se3plain`); 단위 오류는 \|s−1\| ≥ 0.69 (산술) **[inferred]** | 없음 |
| TH21 | M3 grid | `interval_m` 1.0, `thickness_m` 0.1, `angle_bins` 180; site.yaml 로 바꿀 수 없음; 시작·끝 = site centerline 범위 | compare-sensors 가 자르는 모든 series 의 station 간격·slab 두께·각 bin (thickness ≤ interval) | 횡 5 cm 이동이 반경 median \|dr\| 34.5 mm 로 보임, C0 감사 A5 (§2.5) **[ran]** (`probe_translation`, `probe_nway`) | 없음 |
| TH22 | ValidityRule | `min_points` 20, `max_missing_bins` 18 (= angle_bins // 10) | slab 점 ≥ 20, 빈 bin ≤ 18 이면 유효 | 기존 기본값 `minegs/eval/sections/sections.py:84, :90` **[read]** | 없음 |
| TH23 | 최소 공통 길이 비율 | 0.5 | 공통 길이 (reference 포함 모든 센서가 유효한 연속 station ≥ 2 의 run) / grid 길이; 미만이면 undecidable, 숫자는 diagnostic | P10-10 (지시서 §3); 10 m 구멍 → 0.843, C0 감사 A5 (§2.5) **[ran]** (`probe_coverage`, `probe_nway`) | 없음 |
| TH24 | 최소 태그 | 통제 ≥ 5, 검사 ≥ 4 (태그 수로 셈, 모서리 아님) | 미만이면 site 로드에서 거부 (exit 2) | n ≤ 4 는 RANSAC 없음 `minegs/eval/register/initial_alignment.py:57-58` **[read]**; n=4 에서 chi² 구간 폭 15.5 mm, 참 RMSE 17.3 mm: 넓음이 보임 **[ran]** (`p_ci`) | 없음 |
| TH25 | 검사 태그 RMSE 구간 | chi²(3n), 95 % | `[sqrt(3·SS/χ²_{0.975,3n}), sqrt(3·SS/χ²_{0.025,3n})]`, SS = 오차 성분 제곱합; 태그별 값은 언제나 표시 | 덮음 정규 0.945–0.956, 1 cm 치우침 0.949–0.966, t3 꼬리 0.56–0.72 (한계로 적음) **[ran]** (`p_ci`) | 없음 (실제 꼬리는 미상, 고치지 않음) |
| TH26 | station series 구간 | moving-block bootstrap, 블록 5 station, B 2000, seed 20261216, percentile 95 %; lag-1 r > 0.5 이면 경고 | 단면 median\|dr\| 중앙값, p95 \|dr\|, mean signed dr, 표면 편차 백분위 (5 m 블록) | n=71 덮음 0.862/0.932/0.840/0.808 (ρ 0/0.5/0.8/0.9; r1 −0.03/0.19/0.54/0.72); iid bootstrap 은 0.55–0.63 **[ran]** (`p_ci`) | 실제 자기상관은 미상: 기록만, 방법을 바꾸지 않음 |
| TH27 | 줄자 통계 | Sim(3) 센서 요약에 비 support 쌍 ≥ 3; 평균 상대오차 t 구간, RMSE chi² | 3 미만이면 요약 null (`too_few_independent_pairs`), 쌍별 값은 언제나 표시 | 비 support 7 쌍: 1 % 스케일 Sim3 −0.001 [−0.017, 0.014] %, SE3 1.000 [0.984, 1.015] % **[ran]** (`p_tape2`) | 없음 |
| TH28 | 표면 편차 매개변수 | compare_clouds `max_dist_m` 1.0, `taus` (0.01, 0.02, 0.05, 0.1), `max_points` 2,000,000, `seed` 0; 공통 영역으로 한정 | accuracy (센서→reference) 와 completeness (reference→센서) p50/p90/p95 | 기존 기본값 `minegs/eval/geometry/metrics.py:82-90` **[read]** | 없음 |
| TH29 | M4 해상도 (처리 상수) | s = 8 (측정 = 사진/8, W·H 가 8 의 배수), q = 4 (사진/2 에서 렌더해 면적 평균) | 모든 센서·사진에 측정 해상도 하나; K_metric = K_cont/s | 오정렬이 1/s 로 줄어듦 **[ran]** (`p_pnp`, `p_pnp_mask`); LPIPS CPU 0.11 s @756×1008, C0 감사 A9 (§2.9) **[ran]**; q 는 추론 (AD-31) **[inferred]** | 없음 |
| TH30 | alpha 마스크와 깎기 | τ_alpha = 0.9 (면적 평균 alpha, 모든 센서), 측정 해상도에서 2 px 깎기; SSIM map 은 6 px 더 | 공통 마스크 = 모든 센서 alpha ≥ 0.9 ∧ 왜곡 펴기 유효 ∧ ¬제외 마스크 ∧ τ_mis 마스크, 그 뒤 깎기 | alpha ≥ 0.5 는 경계 3.4 dB 치우침, 2 px 깎기로 사라짐; 0.9 는 1.2 dB, 1–2 px 에서 사라짐, C0 감사 A6 (§2.6) **[ran]** (`renderer_seam`) | 없음 (A6 의 장면은 성김: G1 이 같은 값에서 다시 확인, 값은 고정) |
| TH31 | τ_mis | 0.25 px (2σ, 픽셀별, 측정 해상도, 센서들 중 최대) | PnP 공분산을 각 센서 ED 깊이로 옮긴 예측 변위가 넘는 픽셀은 공통 마스크에서 뺌 | 공통 0.5 px 는 4/4 경우 PSNR·SSIM 순서를 뒤집음, 0.25 px 는 0/4 **[ran]** (`p_shift`); 예측 ≤ 0.25 px 인 점 중 넘는 것 ≤ 1.6 %, 2 mm **[ran]** (`p_pnp_mask`) | 없음 (현장 통과율은 발견) |
| TH32 | f_min | 0.10 | 모든 마스크 뒤 측정 해상도 픽셀의 사용 비율; 미만이면 `common_view_too_small` | 2 mm, 양쪽 벽: k=6 p10/p50/p90 0.054/0.157/0.338; k=8 0.123/0.30/0.543; k=10 0.207/0.39/0.723 **[ran]** (`p_pnp_mask`) | 없음 |
| TH33 | PnP 수용 | 강건 한 번 (> 3 mrad 모서리 제거) 뒤 서로 다른 태그 ≥ 3; 기준 모서리 s3/s1 ≥ 0.05; RMS ≤ 2.5 mrad | 마스크 전 사진별 자세 수용; RMS mrad = px/f | 2 mm 기준 RMS p95 0.64–0.80 mrad, 5 mm 1.6–1.96 mrad; 태그 1 장·한쪽 벽 → 116–164° 뒤집힘 **[ran]** (`p_pnp`); 양쪽 벽 s3/s1 ≈ 0.2, 한쪽 벽 0 **[inferred]** | 측량 정밀도가 통과율을 정함 (발견), 값은 고정 |
| TH34 | 비교당 사진 (PO 상수) | 사용 사진 ≥ 12; M3 공통 영역 (없으면 centerline 범위) 의 10 m chainage 구간 중 ≥ 60 % 에 사용 사진 | 미만이면 view 비교 undecidable | ≥ 12: n=12 순서통계 구간 덮음 0.96, iid **[ran]** (`p_ci_photo`); 60 %: 지시서 §7 "고루" 의 PO 상수, 합성 근거 주장 없음 | 없음 |
| TH35 | 사진별 요약 구간 | 중앙값의 분포 무관 순서통계 95 % 구간; chainage 순 lag-1 r 기록, > 0.5 경고 | n=12 → (x(3), x(10)) | n=12 덮음 0.96/0.81/0.58 @ρ 0/0.5/0.8, bootstrap 0.93/0.76/0.51 **[ran]** (`p_ci_photo`) | 없음 |
| TH36 | 색 보정 | 채널별 gain+offset (6), 최종 마스크에서 최소제곱, [0,1] 자름; gain 범위 [0.5, 2.0] 밖은 표시 | `*_cc` 지표를 만듦; 범위 밖은 표시만 | 전역 affine 정확히 복원, C0 감사 A6 (§2.6) **[ran]** (`metrics_probe` row 11); 범위 = 정의상 ±1 EV | 없음 |
| TH37 | 보정 gate | 보기 ≥ 15; 덮음 ≥ 12/16 칸; RMS ≤ 0.5 px; 예측 2σ 모델 변위 p95 ≤ 0.2 px (측정 해상도) | `site calibrate` 는 gate 를 통과하지 못하면 거부 (exit 2, 레코드 없음); 모델 OpenCV k1,k2,p1,p2,k3 | 6 장 RMS 0.29 px 인데 모델 오차 15.8 px **[ran]** (`p_calib`); 나쁜 예측 2.2–8.8 px, 좋은 0.68–1.06 px @2016 px 폭; gate 는 그 폭에서 1.6 px **[ran]** (`p_calib_ext`) | 없음 |
| TH38 | 학습 영상과 거의 같음 | 64×48 BOX 회색 축소판 NCC ≥ 0.98, 같은 비율 ±1 % | 학습 영상의 파생물로 보고 검사 사진 세트 거부 (exit 3) | 파생물 ≥ 0.9929: JPEG 60, 크기 변경, 노출; 0.1 m 떨어진 다른 노출 ≤ 0.9653; 5 % crop 0.879–0.956 은 못 잡음, 한계로 적음 **[ran]** (`p_dhash`) | 없음 |
| TH39 | LPIPS 고정값 (출처 상수) | `lpips==0.1.4` (wheel fd537af5…ec5e); 선형층 v0.1/alex.pth df73285e…835c0 (6009 B); backbone alexnet-owt-7be5be79.pth 7be5be79…ee02 (244,408,911 B) | 다르면 LPIPS 를 사유와 함께 생략 | wheel·선형층 해시, C0 감사 A9 (§2.9) **[ran]**; backbone 은 **[web]** 만 (공개 페이지, 공식 문서 아님; **[ran]** 아님) | backbone sha256 은 M4 PR merge 전에 PO 기계나 GitHub runner 에서 한 번 실행해 잰다 (현장 자료 아님). 다르면 M4 는 멈추고 보고한다 (계약 개정 필요; **PO 확인**, §2.9) |
| TH40 | image360_set 입력 | W == 2H 정확히; 세트 안 (W,H) 하나; dedup 끔 (hamming −1); blur 60 기록 | 스틸 세트 수용 | Theta 해상도는 정확히 2:1 `docs/PHASE9_CONTRACT.md:362` **[read]**; 0.5–5 m 이동이 Hamming 2–6 이라 dedup ≤ 6 은 스틸을 버림 **[ran]** (`p_dhash`) | 없음 |

### 5.2 envelope 와 사전 약속

아래 gate 는 TH1 의 envelope 에 기댄다. 이 표는 gate 마다 envelope 가정, 그 출처 (측정 또는 가정), 현장 잡음이
envelope 보다 크면 합성에서 생기는 일을 한 곳에 모은다 (AD-30).

| gate | envelope 가정 | 출처 | 현장 잡음이 크면 생기는 일 (합성) |
|---|---|---|---|
| TH4 T_rms 4.0 mrad | SfM 자세 1 mrad/3 mm, 모서리 0.5 px | 모서리 잡음은 C0 감사 A4 측정 (0.2–0.45 px @≥50 px) **[ran]**; 자세 잡음은 가정 | 2 배 자세 잡음이면 Theta 전 시야 RMS p50 이 약 5.6 mrad 가 되어 태그 대부분이 거부됨 (p50 2.81 mrad @1 mrad 에서 추정) **[inferred]** |
| TH16 datum LOO < 0.10 m, \|s−1\| ≤ 0.01 | 측량 2 mm, E57 `.ctr` 3 mm, Matterport 의 국소 왜곡 < 0.1 m | 가정 | 20 mm 잡음 LOO 오경보 0.072 (n=5), 0.014 (n=7) **[ran]** (`probe_loo`, M0 설계 검토에서 재실행); Matterport 가 국소로 > 0.1 m 틀리면 datum 전체가 거부되어 비교가 없음 **[inferred]** |
| TH12 E57 변 ±20 mm | E57 자세 정확, `.ctr` 3 mm | 가정 | E57 쪽 태그 거부 → datum 이 그 태그를 이름으로 거부 **[inferred]** |
| TH15 σ3 ≥ 0.10 m | 태그 잡음 ≤ 20 mm | 스윕 **[ran]** (`probe_layout_sweep`) | 잡음 > 20 mm 이면 반사 검출 여유가 줄어듦 (gate 는 배치 기하라 잡음에 덜 민감) **[inferred]** |
| TH13·TH14 대각 | 측량 2 mm, picking ≤ 10 mm | 측량은 가정, picking 은 현장 양 (S5 위험) | picking 15 mm 면 두 대각 태그 17.5 % 오거부 **[ran]** (`p_diag`) |
| TH31·TH33 PnP·τ_mis | 기준 2 mm (측량) 또는 5 mm (E57) | 가정 | 5 mm 기준이면 τ_mis 통과 사진 거의 0 → undecidable (P10-20 에 이미 적음) **[ran]** (`p_pnp_mask`) |
| TH37 보정 | 보드 검출 잡음 | 합성 **[ran]** (`p_calib_ext`) | 보정 거부 → PO 가 다시 찍음 |

**사전 약속 (모든 행).** 거부·제외·undecidable 은 숫자와 함께 H1/G2 의 발견으로 기록한다. 값은 새 합성 근거를 실은 새
계약 판으로만 바뀌고, 현장 자료가 실패했다는 이유로는 바뀌지 않는다. 옛 값으로 만든 결과는 그대로 남는다.
`thresholds_id` 가 바뀌면 모든 출력 id 가 바뀐다 (AD-14).

## 6. 레코드

### 6.0 공통 필드

모든 Phase 10 레코드 JSON 은 아래 필드를 가진다. 이 절의 경로에 쓴 `<root>` 는 쓰기 명령의 `--out-root DIR` 이고,
`<id>` 는 내용에서 만든 16 hex 다 (AD-14, §7.1).

* `schema_version "1.0"`
* `<kind>_id`
* `created_at`
* `contract {document: "docs/PHASE10_CONTRACT.md", thresholds_id: "phase10-m0"}`
* `inputs [{role, path_as_given, sha256}]`. `path_as_given` 은 verbatim 이다.
* `members [{name, sha256}]` (세트일 때)
* `publish_method link|exclusive_create`
* `provenance {minegs_version, git_commit, python, numpy, cv2, platform}`. `cv2` 는 해당할 때만 있다.

모델은 `VersionedModel` 이고 extra=forbid 다. float 는 유한한 값만 받는다. 정의되지 않은 값은 null 과 사유로 적고
NaN·Infinity 는 쓰지 않는다 (`minegs/eval/change/pair_records.py:250-255` 의 패턴). 레코드에는 성숙도 문구가 없다
(AD-28). minegs 가 쓰는 모든 문자열은 RANKING (AD-25) 을 통과한다. verbatim 블록은 예외다.

### 6.1 SiteRecord

파일: `site.yaml`. 사용자가 만들고 `minegs/site/load.py` (base 에 없는 새 파일) 가 읽는다. 아래 값은 합성 예시다.

```yaml
schema_version: "1.0"
site_id: pilot_10m            # ^[a-z0-9][a-z0-9_-]{0,31}$, RANKING 검사
description: "..."            # 자유 문장 → verbatim 블록에만
thresholds_id: phase10-m0     # Literal, 임계값 덮어쓰기 없음
tags:
  family: tag36h11
  side_m: 0.2                 # 기본값
  side_m_by_id: {T7: 0.15}    # 선택
  ids: [T0, T1, ..., T13]     # 현장에 붙인 모든 태그; ^T(0|[1-9][0-9]*)$, n < 사전 크기
split:                        # 서로 겹치지 않음; control >= 5, check >= 4
  control: [T0, T2, ...]
  check:   [T1, T3, ...]
  photo:   []                 # P10-20, 선택
datum:
  basis: survey               # survey | e57 (P10-1)
  e57_dataset: {path: ..., record_sha256: ...}       # 0C e57_pinhole dataset (manifest.json sha)
  reference_cloud: {path: <REF_DIR>, record_sha256: ...}   # 핀 단계 2
  e57_tags: {path: <TAG_DIR>, record_sha256: ...}           # 핀 단계 3; 두 꼴 중 하나
  # e57_tags: {picked: {file, sha256, picked_in_sha256, tool, operator}}  # E57 face 가 없을 때
  survey:                     # basis survey 일 때만
    file: survey.csv
    sha256: ...
    axis_order: ENU           # ENU | NEU, 기본값 없음
    coordinate_kind: local_ground   # local_ground | projected_grid, 기본값 없음
    combined_scale_factor: null     # projected_grid 이면 필수
    unit: m
    frame_label: "..."        # 자유 문자열 (SITE_DATUM 등), DatumRecord 안에만
    sigma_m: 0.002
  centerline: {file: centerline.csv, sha256: ...}
  record: {path: <DATUM_DIR>, record_sha256: ...}    # 핀 단계 4
distances: {file: distances.csv, sha256: ...}
check_camera: {same_device_as: []}                   # [sensor_id] 또는 []
sensors:                       # 목록 순서 = 보고 순서
  - sensor_id: matterport      # ^[a-z0-9][a-z0-9_-]{0,31}$, RANKING 검사, 유일
    kind: matterport_e57       # matterport_e57 | xgrids_k2 | theta360 | iphone
    role: reference            # reference (정확히 하나, P10-6) | measured
    capture_time_min: 35       # 선택, 사용자 선언, 유한 ≥ 0
    repeat_of: null            # 같은 kind 의 다른 sensor_id
    exclude: null              # {reason: "..."} (P10-30), 사유 필수
    artifacts:                 # 해당하는 것만; 디렉터리는 레코드 JSON 의 sha256
      frameset: {path, record_sha256}
      sfm: {path, record_sha256}
      detections: {path, record_sha256}
      tags: {path, record_sha256}
      registration: {path, record_sha256}
      dataset: {path, record_sha256}
      run: {path, record_sha256}
      surface: {path, record_sha256}
      k2_import: {path, record_sha256}
      k2_registration: {path, record_sha256}
    geometry: minegs_surface   # minegs_surface | sensor_point_cloud | none
    view_model: minegs_run_ply # minegs_run_ply | k2_3dgs_import | none
```

규칙 (로더 규약은 AD-27).
* `read_user_text` (utf-8-sig) → 중복 키를 거부하는 SafeLoader → extra=forbid 순서로 읽는다. cp949 는 거부한다.
* 접미사는 `.yaml`/`.yml` 만 받는다.
* 경로는 site.yaml 디렉터리 기준 상대 경로이거나 절대 POSIX 경로다. Windows 드라이브·UNC·`~`·제어 문자·앞뒤 공백은
  거부한다.
* 모든 핀은 소문자 64-hex 다.
* 분할은 서로 겹치지 않고 통제 ≥ 5·검사 ≥ 4 다. 모든 split id 는 `tags.ids` 안에 있다.
* reference 센서는 정확히 하나다.
* `repeat_of` 는 같은 kind 의 다른 센서이고 사슬을 만들지 않는다.
* `exclude` 는 사유 문자열이 필수다 (verbatim).
* 어느 경로도 `visual.json`·`visual_export.json`·`export.json` 이 든 tree 안에 있지 않다.

**`split_sha256`** (AD-13). 정의는 하나다.

`split_sha256 = sha256( canonical_json({"control": [...], "check": [...], "photo": [...]}) )`

목록의 원소는 접미사 없는 태그 id (`T<n>`) 이고, 각 목록은 n 오름차순이다. canonical JSON 은
`json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")` 이다.
DatumRecord 와 TagRegistrationCheckRecord 는 `split_sha256` 과 자기 입력 파일들의 sha256 에만 묶이고, `site.yaml` 전체의
sha 에는 묶이지 않는다. `site_yaml_sha256` 은 마지막 비교 레코드 (SensorComparisonRecord, CheckPhotoSetRecord,
ViewComparisonRecord) 만 묶는다. 그래서 핀을 더해도 앞 레코드가 무효가 되지 않는다 (순환 없음).

**핀 순서.** 핀은 아래 순서로 생긴다. 각 단계는 앞 단계 레코드를 무효로 만들지 않는다.
1. PO 가 site_id, tags, split, datum 입력 (e57_dataset, survey, centerline), distances, sensors
   (kind·role·capture_time_min) 를 적는다.
2. `site reference-cloud` → `datum.reference_cloud` 핀.
3. E57 0C dataset 에 `tags detect` / `tags triangulate --e57-dataset` → `datum.e57_tags` 핀 (`{path, record_sha256}`).
   E57 face 가 없으면 `datum.e57_tags.picked` 에 picked CSV 를 핀한다 (§6.7).
4. `site datum-check --out-root` → `datum.record` 핀. DatumRecord 는 split_sha256·tag_spec_sha256·datum 입력 sha 에만
   묶인다.
5. 센서마다 frameset → sfm → detect → triangulate → `eval register` → `site register-check` → dataset → train → surface
   의 핀을 더한다. register-check 기록은 datum 레코드·tags.json·registration·SfM CSV·통제 CSV 의 sha 에만 묶인다.
6. `eval compare-sensors`·`site check-photos`·`eval compare-views` 는 `site_yaml_sha256` 를 묶는다. 이후 site.yaml 을
   고치면 새 비교 id 가 된다.

### 6.2 TagDetectionRecord

파일: `<root>/det_<id>/tag_detections.json`.

필드.
* `detection_id`
* `source {kind: frameset|e57_dataset, id, record_sha256, images_sha256}`
* `detector`: `cv2_version`, `numpy_version`, `family`, `dictionary`, `dictionary_size`, `max_correction_bits`,
  `error_correction_rate`, `corner_refinement`, `min_side_px`, `perimeter_rate_by_size`, `detect_inverted: false`,
  `params_dump`
* `pixel_convention {stored: "continuous", converted_from: "opencv_integer_centre", offset_px: 0.5}`
* `images [{name, sha256, width, height, centre_group, n_accepted, n_rejected}]`
* `detections []`, 원소마다: `image`, `tag_id`, `corners_cv[4][2]`, `corners_uv[4][2]`, `side_px_min`,
  `status accepted|rejected`, `reason`
* `reason_counts {duplicate_in_image, other_family, mirrored, below_min_side, undeclared_id, out_of_dictionary}`
* `mirrored_check {n_mirrored, n_normal, by_id}`
* §6.0 공통 필드

규칙.
* 모서리 순서는 cv2.aruco 가 돌려준 c0..c3 (무늬 기준) 이다.
* 한 영상에 같은 id 가 두 번 나오면 둘 다 버린다.
* 다른 family 와 뒤집은 영상의 검출은 기록만 하고 받지 않는다.
* 거울상 검출이 ≥ 1 이고 정상 검출 이상이면 세트를 거부한다 (출력 없음).
* `tag_id` 는 `T<OpenCV id>` 다. `--ids` 를 주면 그 밖의 id 는 `undeclared_id` 다.
* OpenCV 의 ids·corners 반환 모양 차이는 adapter 하나가 맞춘다.

### 6.3 TagSheetRecord

파일: `<root>/sheet_<id>/tag_sheet.json` 과 `page_<k>.svg`.

필드.
* `sheet_id`, `family`, `ids`, `side_mm`, `page`, `cv2_version`
* `quiet_zone_cells` (≥ 2), `labels_outside_margin true`, `scale_bar_mm 100`
* `pages [{file, sha256, ids}]`
* `notes []`. 예: "id 186·314·487·548 은 거울상 여유가 1 비트라 인쇄 비권장" (AD-16).
* §6.0 공통 필드

규칙.
* 무늬는 `generateImageMarker` 에서 만든다.
* id 가 사전 범위 밖이거나 중복이거나 쪽이 작으면 거부한다.

### 6.4 TagSetRecord

파일: `<root>/tags_<id>/tags.json`. CSV (§6.5) 를 낸 다음에 낸다.

필드.
* `tagset_id`
* `frame SFM_INTERNAL|TLS_GLOBAL`
* `pose_source`: `kind: colmap_sfm|e57_dataset`, `sfm_id`, `model_sha256`, `frameset_id | dataset_id`,
  `manifest_sha256`, `build_config_sha256`, `camera_mode`, `T_tls_from_local`
* `detection {detection_id, record_sha256}`
* `thresholds`: M0 값과 contract 참조
* `preconditions`:
  * `camera_model`, `image_size`
  * `360`: `k_check[]`, `completeness {view: [n_reg, n_max]}`, `spread {p50, p95, max, median_step}`,
    `rot_disagreement_deg {p50, p95, max}`, `pano_convention` (verbatim), `unregistered_parents []`, `verdict`
  * `e57 {max_source_abs_m, verdict}`
* `tags []`, 원소마다: `tag_id`, `status`, `reasons[]`, `n_centres`, `n_observations`, `max_angle_deg`, `rms_mrad`,
  `rms_px`, `max_obs_residual_mrad`, `loo_ratio_max`, `corners {c0..c3: xyz}`, `ctr xyz`, `side_lengths_m`,
  `ctr_sigma_pred_mm`, `elevation_range_deg` (360)
* `outputs [{file, sha256, frame, point_kind ctr|corner, n_rows}]`
* §6.0 공통 필드

규칙.
* 거부된 태그는 사유와 함께 tags.json 에 남고 어느 CSV 에도 없다.
* frame 은 `pose_source` 에서만 정하고 옵션에서 받지 않는다.
* 360 의 등록되지 않은 parent 는 `unregistered_parents` 에 이름으로 남는다 (조용히 빠지지 않는다).

### 6.5 targets / corners / pnp CSV

파일: `tags_<id>/targets_<FRAME>.csv`, `tags_<id>/corners_<FRAME>.csv`; `datum_<id>/targets_TLS_GLOBAL_control.csv`,
`targets_TLS_GLOBAL_check.csv`, `pnp_points_TLS_GLOBAL.csv`.

형식.
* 머리줄은 `id,x,y,z,frame` 이다.
* targets: `T<n>.ctr` 행만 있고, 태그 번호 순이다.
* corners·pnp_points: `T<n>.c0..c3` 이다 (진단·PnP 용, 정합 입력 아님).
* 좌표는 `repr(float(v))` (17 유효 숫자) 다. BOM 없는 utf-8, LF, 유한한 값, 중복 id 없음이다.
* frame 열은 모든 행에서 같다.

규칙.
* 따로 sidecar 파일은 없다. tags.json/datum.json 이 각 CSV 의 sha256 으로 묶는다.
* numpy-2 repr (`np.float64(...)`) 은 파일에 닿지 않는다. 그런 값은 `load_targets_csv` 가 ValueError 로 exit 1 이 된다
  **[ran]** (`probe_rederive`).
* `load_targets_csv` 왕복이 tags.json 값과 비트 단위로 같다.

### 6.6 측량 CSV (사용자가 만듦)

파일: `datum.survey.file`. sha256 로 고정한다.

형식.
* 머리줄은 `id,x,y,z` 이고 `sigma_m` 열은 선택이다.
* id 는 모서리만이다: `^T(0|[1-9][0-9]*)\.c[0-3]$`.
* 단위는 미터이고, 쉼표 구분, `.` 소수점이다. `read_user_text` (utf-8-sig) 로 읽는다.

규칙.
* 다음은 거부한다 (exit 2, exit 1 아님): 중복 id, NaN/inf, 빠지거나 낯선 열, `;` 구분자, 대문자 머리줄, `.ctr` 또는
  0 채움 id, cp949, 빈 파일.
* 분할의 태그마다 완전한 대각이 하나 이상 있어야 한다.
* 측량 `.ctr` 은 대각 중점이다 (둘이면 평균).
* NEU 는 ENU 로 바꾸고 기록한다. grid 좌표는 c + (p−c)/k 로 지상 좌표로 바꾼다.
* 예시·fixture 는 합성만 쓴다.

### 6.7 picked CSV (picked_by_human)

파일: `datum.e57_tags.picked` 또는 K2 의 picked. 형식은 측량 CSV (§6.6) 와 같다. E57 쪽은 site.yaml 의
`datum.e57_tags` 를 `{picked: {file, sha256, picked_in_sha256, tool, operator}}` 꼴로 적는다 (§6.1). K2 쪽 picked CSV 의
결속 필드 (`picked_in_sha256`, `tool`, `operator`) 를 어디에 적는지 (site.yaml 의 키 또는 `ingest k2 register --picked`
의 입력) 는 A7 뒤에 M2 가 정한다. 규칙 (`picked_in_sha256` = 묶인 K2 import cloud 의 sha256) 은 지금 고정한다.

규칙.
* `picked_in_sha256` 은 E57 쪽이면 묶인 reference cloud (`reference_TLS_GLOBAL.ply`) 의 sha256, K2 쪽이면 묶인 K2
  import cloud 의 sha256 이어야 한다.
* frame 은 그 결속에서 정한다 (TLS_GLOBAL 또는 SOURCE).
* `origin=picked_by_human` 은 좌표가 나오는 모든 곳에 기록한다.
* 대각 허용치는 TH14 다.

### 6.8 ReferenceCloudRecord

파일: `<root>/ref_<id>/reference.json` 과 두 PLY.

필드.
* `ref_id`, `dataset_id`, `manifest_sha256`, `build_config_sha256`, `staging_sha256`, `T_tls_from_source`
* `per_scan [{scan_id, n_points}]`, `n_points`, `bbox_m`
* `full {file "reference_TLS_GLOBAL.ply", sha256, n_points}`
* `reg_subsample`: `file "reference_TLS_GLOBAL_reg.ply"`, `sha256`, `n_points`,
  `method "default_rng(0).choice sorted"`, `cap 2000000` (AD-32)
* §6.0 공통 필드

규칙.
* float64 xyz 이고 `comment minegs frame=TLS_GLOBAL` 을 단다.
* 0B staging 스캔과 그 E57 의 0C 선언으로 만든다. 손으로 붙인 frame comment 는 받지 않는다.
* Phase 10 은 sha 가 datum 이 묶은 값과 같고 이 레코드가 검증될 때만 reference 를 받는다.

### 6.9 DatumRecord

파일: `<root>/datum_<id>/datum.json`. 통과할 때만 쓰고, CSV (§6.5) 다음에 낸다.

필드.
* `datum_id`, `basis survey|e57`, `frame TLS_GLOBAL`
* `split {control, check, photo}`, `split_sha256`
* `tag_spec {family, side_m by id, ids}`, `tag_spec_sha256`
* `tls_global_definition`: `e57 dataset_id`, `manifest_sha256`, `build_config_sha256`, `camera_mode e57_pinhole`,
  `source_frame_mode`, `T_tls_from_source`
* `e57_tags`: `origin triangulated|picked_by_human`, `tags_json_sha256 | picked {sha256, picked_in_sha256}`,
  `side_err_mm {id}`
* `survey` (basis survey): `file`, `sha256`, `n_rows`, `axis_order`, `coordinate_kind`, `k`, `frame_label`,
  `per_tag {diagonals_used, diag_length_err_m, midpoint_disagreement_m}`
* `fit` (basis survey): `model SE3`, `T_tls_from_survey`, `control_residual_m {id}`, `loo_residual_m {id}`, `rms_m`,
  `max_m`, `check_residual_m {id}` (= Matterport 검사 태그 오차), `sim3_diag {scale, rms_m}`,
  `reflection_test {rms_proper, rms_reflect, verdict}`
* `layout`: `n_control`, `sigma_m[3]`, `s2_s1`, `s3_s1`, `coverage`, `chainage_m {id}`, `lateral_m {id}`, `verdict`,
  `reasons`
* `target_ranges_m` (basis e57)
* `centerline {sha256}`
* `reference_cloud {reference_json_sha256, full_sha256, reg_sha256}`
* `pnp_points {per_tag {corners, origin survey|e57_triangulated|picked_by_human}}` (`picked_by_human` 은 AD-22 (c),
  **PO 확인**)
* `outputs {control_csv_sha256, check_csv_sha256, pnp_points_csv_sha256}`
* `register_command_template`, `thresholds`
* §6.0 공통 필드
* **`site_yaml_sha256` 없음.**

규칙.
* 새 Frame 값은 없다.
* SE3 는 통제만으로, RANSAC 없이 맞춘다. 모든 통제 태그가 LOO gate 를 통과해야 하고, 아무것도 조용히 빼지 않는다.
* 한쪽에 없는 split 태그는 거부하고 교집합으로 줄이지 않는다.
* E57 tags.json 과 reference cloud 는 `tls_global_definition` 의 dataset 에서 나와야 한다.

### 6.10 TagRegistrationCheckRecord

파일: `<root>/regchk_<id>/register_check.json` (선택). M3/M4 는 같은 구조를 다시 계산해 넣는다.

필드.
* `sensor_id`
* `registration`: `record_sha256`, `registration_id`, `basis`, `sfm_id`, `sfm_model_sha256`,
  `initial_support {sha256, n_points, ranges_m}`, `icp_used`, `ransac_fallback_used`, `reference_sha256`,
  `claim_allowed` (verbatim), `claim_refusals` (verbatim)
* `bindings {datum_record_sha256, split_sha256, tags_json_sha256, sfm_csv_sha256, control_csv_sha256}`
* `rederive {max_point_diff_m, inlier_mask {id}, fell_back}`
* `support`: `declared []`, `used []`, `excluded_by_ransac [{id, residual_m, chainage_m, wall_side}]`,
  `layout {sigma_m, s2_s1, s3_s1, coverage, verdict}`
* `reflection_test {rms_proper, rms_reflect, verdict}`
* `residuals`: `control [{id, residual_m, xyz, chainage_m, wall_side}]`, `control_loo_m {id}`,
  `check [{id, error_m, error_xyz_m, xyz, chainage_m, wall_side}]`
* `scale`, `status ok`
* §6.0 공통 필드

규칙.
* 재유도는 register 의 기본값을 그대로 쓴다 (AD-9).
* Phase 3 claim 을 요구하지 않는다.
* ICP 정합은 거부한다.
* 거부되면 레코드를 쓰지 않고 계산한 숫자를 모두 콘솔에 찍는다.

### 6.11 MetricRegistrationRecord

파일: `<root>/k2reg_<id>/metric_registration.json`. SE3 fit 라이브러리는 M1a 의 datum-check 와 공유하고, K2 는 M2 다.

필드.
* `sensor_id`, `source_frame SOURCE`, `target_frame TLS_GLOBAL`, `model SE3`, `T`
* control/check/LOO 잔차 (chainage 순)
* `along_axis_drift_slope_mm_per_m` 과 그 표준오차
* `sim3_diag {scale}`, `reflection_test`
* 태그 origin (`triangulated` | `picked_by_human`)
* `datum_record_sha256`, `split_sha256`
* `gates {layout, reflection, unit_sanity_abs_s_minus_1 ≤ 0.10}`
* §6.0 공통 필드

규칙.
* Sim3 스케일은 진단일 뿐이다. 드리프트는 보정하지 않는다. LOO 는 기록만 한다 (P10-29 (b), AD-20).
* K2 SOURCE cloud 에서 TLS_GLOBAL 로 가는 유일한 문이다.

### 6.12 K2ImportRecord

파일: `<root>/k2_<id>/k2_import.json` (M2, 자료 대기).

필드.
* `files [{path, sha256, format}]`, `unit_evidence {kind, value}`, `frame SOURCE`
* point attributes, `is_3dgs_standard`, `sh_degree`, `has_panoramas`, `has_trajectory`
* §6.0 공통 필드

규칙.
* A7 (§2.7) 에 달린 필드는 파일 목록이 온 뒤 정한다.

### 6.13 DistancesTable

파일: `distances.csv` (사용자가 만듦).

필드.
* 머리줄은 정확히 `id_a,id_b,d_m,sigma_m` 이다.
* id 는 split 태그의 정규 점 id (`T<n>.c0-c3` 또는 `T<n>.ctr`) 다.
* `d_m` 은 줄자 경사 거리 (m), `sigma_m` 은 1σ (m) 다.

규칙.
* `read_user_text` (utf-8-sig) 로 읽는다. 쉼표 구분, `.` 소수점이다.
* 다음은 거부한다 (exit 2 ContractError): 빠지거나 낯선·대문자 열, `;`, 순서 없는 중복 쌍, 자기 쌍, 같은 태그 양끝,
  분할에 없는 id, 유한하지 않거나 ≤ 0 인 `d_m`, 빠지거나 유한하지 않거나 ≤ 0 인 `sigma_m`, 빈 파일.
* 로드할 때 쌍을 통제-통제 / 통제-검사 / 비 support 로 나눈다 (AD-19).

### 6.14 SensorComparisonRecord

파일: `<root>/cmp_<id>/sensor_comparison.json`. `sensor_comparison.csv`·`.md` 를 먼저 낸다.

필드.
* `comparison_id`
* `site {site_id, site_yaml_sha256, split_sha256, sensor_order}`
* `datum {basis, datum_record_sha256, frame TLS_GLOBAL}`
* `thresholds`
* `grid`: `centerline_sha256`, `frame`, `interval_m`, `thickness_m`, `angle_bins`,
  `validity_rule {min_points, max_missing_bins}`, `start_m`, `end_m`, `station_count`
* `reference {sensor_id, cloud_sha256, cloud_frame, producer_record_sha256}`
* `domain`: `grid_length_m`, `common_intervals_m`, `common_length_m`, `common_length_fraction`,
  `common_station_ratio`, `min_common_fraction`, `per_sensor_valid_intervals_m`
* `status comparable|undecidable`, `status_reasons` [code + 고정 문구]
* `ci_methods`:
  * `check_tags "chi2_3n_95"`
  * `tape {mean "t_95", rmse "chi2_95"}`
  * `stations {method "moving_block_bootstrap", block_stations 5, B 2000, seed 20261216, confidence 0.95}`
  * `excludes "datum and registration common-mode error"`
* `sensors []` (site.yaml 순서), 원소마다:
  * `sensor_id`, `kind`, `capture_time_min | null`, `repeat_of`
  * `excluded {by "po", reason} | null` (`reason` 은 verbatim)
  * `role_by_metric {check_tags, tape, sections, surface, coverage: measured|reference|excluded}`
  * `geometry_source`: `kind`, `run_id`, `dataset_id`, `dataset_hash`, `surface_id`, `depth_source`, `file_sha256`,
    `frame_declared`, `T_tls_from_local`
  * `registration`: `kind sim3_tags|se3_metric|declared_e57`, `register_check` (§6.10 구조) |
    `metric_registration` (§6.11), `support_ranges_m`, `claim_allowed`, `claim_refusals` (verbatim)
  * `binding {manifest_registration_record_sha256, manifest_sfm_id, run_id, dataset_hash}`
  * `check_tags`: `n`, `point_type "ctr"`, `per_tag [{tag_id, chainage_m, wall_side, error_xyz_m, error_m}]`,
    `rmse_m`, `mean_m`, `max_m`, `ci`. 없으면 null + reason.
  * `tape`:
    * `pairs []`, 원소마다: `id_a`, `id_b`, `class`, `d_tape_m`, `sigma_m`, `d_sensor_m`, `error_m`, `rel_error`,
      `error_over_sigma`
    * `independent {classes, n, mean_rel_error, mean_ci, rmse_m, rmse_ci}`. 없으면 null + reason.
    * `fit_constrained {n, rmse_m}`
  * `sections`:
    * `common`: `n_stations`, `median_abs_dr_m`, `p95_abs_dr_m`, `mean_signed_dr_m`, `area_median_abs_err_m2`,
      `ci`, `lag1_r`, `autocorr_warning`
    * `own_domain`: `common` 과 같은 항목 + `intervals`
    * `per_station [{s_m, median_abs_dr_m, mean_dr_m, n_bins}]`
  * `surface`: `common {accuracy, completeness, ratio_within_tau, n_points, max_dist_m, seed, ci}`, `own_domain`
  * `coverage {station_ratio, length_fraction, valid_intervals_m, missing_intervals_m}`
* `repeat_pairs []`, 원소마다: `sensor_id`, `repeat_of`, `check_tag_position_diff {per_tag_m, rms_m}`,
  `sections_between {n_common_stations, median_abs_dr_m}`, `metrics {name: {a, b, diff}}`
* `datum_row` (P10-1 (a): 측량 거리 대 줄자)
* `prior_comparisons [{comparison_id, split_sha256, created_at}]` (같은 site_id 의 형제)
* `verbatim {site_description, exclusion_reasons}`
* §6.0 공통 필드

규칙.
* 센서를 값으로 정렬하거나 강조하지 않는다.
* undecidable 이면 숫자는 모두 `diagnostic` 아래에 있다.
* 라이브러리 `check_sensor_comparison` 이 숫자와 임계값에서 상태를 다시 계산한다.
* `publish_set` 로만 쓰고 json 은 마지막에 낸다 (AD-14).

### 6.15 CalibrationRecord

파일: `<root>/cal_<id>/calibration.json`.

필드.
* `calibration_id`
* `board {cols, rows, square_mm}` (`cols`·`rows` 는 OpenCV 안쪽 모서리)
* `model "opencv_k1k2p1p2k3"`, `image_size`, `convention "opencv_integer_centre"`
* `photos [{name, sha256, detected, n_corners, per_view_rms_px}]`
* `n_views_used`, `K`, `dist[5]`, `rms_px`, `std_intrinsics`
* `predicted_2sigma_displacement_p95_px_metric` (s=8), `method "monte_carlo_diagonal_std"`
* `coverage_cells` (16 칸 중)
* `exif_identity {make, model, lens, focal_mm}` (사진끼리 같거나 "unverifiable")
* `focus_fixed "not verifiable from files"`
* §6.0 공통 필드

규칙.
* gate (TH37) 를 통과하지 못하면 거부한다 (exit 2, 레코드 없음).
* EXIF 정체가 다른 사진이 섞이면 거부한다.
* `.jpg`·`.jpeg`·`.png` 만 받는다.

### 6.16 CheckPhotoSetRecord

파일: `<root>/cp_<id>/check_photos.json`.

필드.
* `cp_id`
* `site {site_id, site_yaml_sha256, split_sha256, datum_record_sha256, pnp_points_csv_sha256}`
* `calibration {record_sha256, K_cv, dist, image_size, convention}`
* `detector`: M1a TagDetection 설정
* `photos []`, 원소마다:
  * `name` (verbatim, 경로 아님), `sha256`, `pixel_sha256`, `oriented_size`
  * `exif {make, model, serial, lens, focal_mm, datetime_original, subsec, orientation}`
  * `exif_match {field: equal|differs|unverifiable}`
  * `icc {description, sha256, converted_to_srgb}`
  * `exclusion_mask {name, sha256} | null`
  * `detections [{tag_id, corners_cv_px[4][2], side_px}]`
  * `pnp`: `tag_ids_used`, `corners_rejected`, `n_corners`, `rms_px`, `rms_mrad`, `layout_s3_s1`,
    `cam_from_tls[4][4]`, `cov6[6][6]`, `s0`. 없으면 null.
  * `status used|excluded`, `exclusion_reason`
* `separation`:
  * `sensors []`, 원소마다: `sensor_id`, `run_id`, `dataset_hash`, `n_images_compared`,
    `methods [raw_sha256, pixel_sha256, ncc64x48_same_aspect, exif_identity]`, `result clear|vacuous`,
    `vacuous_reason`
  * `same_device_as`
  * `limits` [고정 목록]
* `pose_reference {basis, sensor_id}` (`sensor_id` 는 e57 일 때)
* §6.0 공통 필드

규칙.
* 허용 접미사의 모든 사진을 나열한다. Thumbs.db/.DS_Store/desktop.ini 는 무시하고 기록하며, 그 밖의 비영상은
  거부한다.
* 분리 검사에 하나라도 걸리면 전체를 거부한다 (exit 3).
* compare-views 는 분리 블록이 site 의 현재 센서·dataset hash 와 정확히 맞지 않으면 거부한다.

### 6.17 ViewComparisonRecord

파일: `<root>/vcmp_<id>/view_comparison.json`. `grid/<photo_index>.png` 를 먼저 낸다.

필드.
* `view_comparison_id`
* `site {site_id, site_yaml_sha256, split_sha256}`
* `check_photo_set_sha256`, `calibration_sha256`
* `pose_reference {basis survey|e57, sensor_id}` (`sensor_id` 는 e57 일 때)
* `settings`: `s 8`, `q 4`, `tau_alpha 0.9`, `erosion_px 2`, `ssim_extra_erosion_px 6`, `tau_mis_px 0.25`,
  `f_min 0.10`, `cc_model "gain_offset_per_channel"`, `cc_gain_band [0.5, 2.0]`
* `renderer {name, version, settings, real_renderer_execution}`
* `lpips`: `status computed|omitted`, `omitted_reason`, `package_version`, `torch_version`, `torchvision_version`,
  `net "alex"`, `model_version "0.1"`, `linear {path, sha256, expected}`,
  `backbone {resolved_path, bytes, sha256, expected}`, `mask_mode "photo_fill_spatial_mean"`
* `models []`, 원소마다: `sensor_id`, `run_id`, `file_sha256`, `payload_sha256`, `frame`, `sh_degree`, `color_model`,
  `profile`, `backend_version`, `train_data_factor`, `imported {vendor} | null`
* `photos []`, 원소마다:
  * `name` (verbatim), `sha256`, `pixel_sha256`, `chainage_m`, `pnp {...}`
  * `masks`: `undistort_valid_fraction`, `alpha_fraction`, `misalignment_pass_fraction`, `exclusion_mask_sha256`,
    `common_fraction`
  * `status used|excluded`, `exclusion_reason`
  * `per_sensor {sensor_id: {...}}`, 값마다: `psnr`, `ssim`, `lpips`, `psnr_cc`, `ssim_cc`, `lpips_cc`,
    `cc_params {gain[3], offset[3]}`, `cc_gain_out_of_band`, `own_mask_fraction`, `own {psnr_cc, ssim_cc, lpips_cc}`,
    `sensor_tag_offset_px`, `residual_shift_px`, `nearest_training_view {distance_m, angle_deg}`,
    `render {rgb_sha256, alpha_sha256}`
* `sensors []` (site.yaml 순서), 원소마다: `sensor_id`, `n_photos`, 원본·cc 지표 중앙값과 순서통계 CI, `lag1_r`,
  `median_tag_offset_px`, `n_photos_offset_gt_tau`, `same_device_as_check_camera` (CheckPhotoSetRecord 의
  `same_device_as` 에 든 센서면 true 이고 고정 주석 "검사 카메라와 같은 기기: 이 센서의 view 지표가 유리하게 치우칠 수
  있다" 를 단다. 지시서 §3 P10-8 의 "유리하다는 사실을 레코드에 적는다")
* `status comparable|undecidable|structural_only` + reasons
* §6.0 공통 필드

규칙.
* §6.14 와 같은 유한 float·RANKING·순서·출판 규칙을 따른다.
* `*_cc` 는 render_quality 나 Claim.RENDER_QUALITY 로 부르지 않는다.
* 주입 렌더러면 `real_renderer_execution false` 이고 상태 상한은 `structural_only` 다.
* grid PNG 는 사람용 (G2) 이고 숫자로 다시 읽지 않는다.
* LPIPS 원본·cc 는 사유 하나로 함께 생략한다.

### 6.18 FrameSetRecord 1.1 (개정, M5)

파일: `<frameset_dir>/frameset.json`.

필드.
* schema 1.0 → 1.1
* kind 에 `image360_set` 을 더한다.
* 새 선택 필드 `stills []` (image360_set 에만), 원소마다: `name`, `sha256`, `width`, `height`,
  `exif_datetime_original`, `exif_subsec`, `exif_offset`, `make`, `model`,
  `projection_evidence: gpano_equirectangular | ricoh_image_type_equirectangular`

규칙.
* MIGRATIONS 1.0 → 1.1 은 no-op 이다 (stills null).
* `_check_crops` 는 image360_set 을 video360 처럼 다룬다.
* stills 는 이름·sha 로 frames 와 맞아야 한다.

## 7. CLI 와 종료 코드

### 7.1 명령

모든 Phase 10 쓰기 명령은 `--out-root DIR` 를 받고 `DIR/<prefix>_<16 hex>/` 에 쓴다 (AD-14). `--overwrite`, `--no-hash`,
`--diagnostic`, 임계값 덮어쓰기 옵션은 어디에도 없다. 기존 명령 `eval register` 와 `ingest video frameset` 은 위치 인자
OUT 을 그대로 쓴다 (표의 해당 행). 종료 코드는 §7.2 다.

| 단계 | 명령 | 입출력 | 종료 |
|---|---|---|---|
| M1a | `minegs site validate SITE.yaml` | site.yaml 과 모든 핀의 digest 를 읽고 정규화한 site (해석한 경로), split_sha256, 센서별 결속 요약을 콘솔에 찍음. 쓰지 않음 | 0 유효; 2 SiteRecord 거부; 3 분할이 DatumRecord 와 다름 |
| M1a | `minegs ingest tags detect SOURCE_DIR --family tag36h11 --out-root DIR [--ids 0-13]` | SOURCE_DIR = Phase 3 frameset 또는 0C e57_pinhole dataset (레코드로 검증). `det_<id>/tag_detections.json` | 0; 2 family·입력 레코드·sha·Phase 9 visual workdir·mirrored_input·out 존재; 4 cv2 없음 또는 [4.11, 4.12) 밖 (`pip install minegs[tags]`) |
| M1a (`--sfm`), M1b (`--e57-dataset`) | `minegs ingest tags triangulate DET_DIR (--sfm SFM_DIR \| --e57-dataset DATASET_DIR) --out-root DIR` | 검출의 source 가 SFM_DIR 의 frameset 이거나 같은 0C dataset 이어야 함. `tags_<id>/targets_<FRAME>.csv`, `corners_<FRAME>.csv` (받은 태그 ≥ 1 일 때), 그다음 `tags.json` | 0 (거부 태그 기록); 2 결속, 카메라 모델 PINHOLE/SIMPLE_PINHOLE 아님, 영상 크기 ≠ 카메라 크기, 360 전제, 0B staging·spherical·크기 ≥ 4096 m, out 존재; 4 없음 (numpy 만) |
| M1a | `minegs site tag-sheet --family tag36h11 --ids 0-13 --side-mm 200 [--page A3\|A4] --out-root DIR` | 쪽마다 SVG (generateImageMarker 무늬, 흰 여백 ≥ 2 칸, 여백 밖 c0..c3·id 번호, 100 mm 축척 막대) + `tag_sheet.json` | 0; 2 사전 범위 밖 id, 중복, 쪽이 작음; 4 cv2 없음 |
| M1b | `minegs site reference-cloud DATASET_DIR --staging STAGING_DIR --out-root DIR` | 0B 스캔 + 0C `T_tls_from_source` → `ref_<id>/reference_TLS_GLOBAL.ply` (float64 전체), `reference_TLS_GLOBAL_reg.ply` (부분표본), `reference.json` | 0; 2 dataset·staging 불일치, `--raw`/`--no-hash` staging, spherical·pinhole 아닌 dataset 은 무관 (cloud 만), out 존재; 4 pye57 없음 (`minegs[e57]`) |
| M1a | `minegs site datum-check SITE.yaml [--out-root DIR]` | `--out-root` 없으면 읽기만 하고 배치·fit 보고를 찍음. 있으면 `datum_<id>/targets_TLS_GLOBAL_control.csv`, `targets_TLS_GLOBAL_check.csv`, `pnp_points_TLS_GLOBAL.csv`, 그다음 `datum.json` (통과할 때만). E57 tags.json 은 M1b 의 `ingest tags triangulate --e57-dataset` 이, ReferenceCloudRecord 는 M1b 의 `site reference-cloud` 가 만들고, picked CSV 는 사람이 그 reference cloud 에서 찍는다 (§1.5, §6.7) | 0 통과; 2 거부 (site.yaml, 측량 CSV, 대각, 축·반사, 단위, LOO, 없는 태그, 배치, 덮음, 개수, centerline, E57 변, picked 결속, out 존재), 계산한 숫자를 모두 찍음; exit 4 없음 |
| M1b | `minegs site register-check SITE.yaml --sensor ID [--out-root DIR]` | 센서의 registration, tags.json, SfM CSV, datum 을 읽어 T 를 재유도하고 결속·support·반사를 검사. 선택 `regchk_<id>/register_check.json` | 0 ok (P10-18 의 제외 기록 포함); 2 거부; 3 support sha ≠ datum 통제 CSV 또는 통제 CSV 에 검사 id; exit 4 없음 |
| 기존 + M1a | `minegs eval register SFM_DIR OUT --basis known_target\|sim3_to_tls --targets TAG_DIR/targets_SFM_INTERNAL.csv --targets-tls DATUM_DIR/targets_TLS_GLOBAL_control.csv [--target-ranges-m <datum 문자열>] --reference-ply REF_DIR/reference_TLS_GLOBAL_reg.ply` | RegistrationRecord 그대로. Phase 10 은 ICP·임계값 플래그를 넘기지 않음 (P10-17, P10-25). datum.json 이 정확한 템플릿을 가짐. OUT = `SITE_DIR/out/registration/<sensor_id>_<datum_id>/` | 기존: 2 ContractError. 새로: CSV 의 frame 열이 역할과 어긋나면 2 (P10-19) |
| M2 (A7·P10-9 대기) | `minegs ingest k2 cloud FILE --out-root DIR` | SOURCE frame cloud + K2ImportRecord, 단위는 헤더 증거로만 | 0; 2 단위 미상·m 아님, 독자 포맷만 (S3 메시지), 비표준 3DGS, out 존재; 4 laspy 없음 (`minegs[k2]`) |
| M2 (대기) | `minegs ingest k2 register K2_DIR --site SITE.yaml (--tags TAG_DIR \| --picked PICKED.csv) --out-root DIR` | 통제 `.ctr` 에 SE3, MetricRegistrationRecord 와 드리프트 보고 | 0; 2 TH20 gate (배치, 반사, \|s−1\| > 0.10), picked 결속, out 존재; 3 검사 id 가 통제에 있음 |
| M3 | `minegs eval compare-sensors SITE.yaml --out-root DIR` | site.yaml 과 그것이 핀한 모든 것. `cmp_<id>/sensor_comparison.csv`, `.md`, 그다음 `sensor_comparison.json` | 0 (comparable 또는 undecidable); 2 계약·frame·grid·결속·write-once 거부, 누수 밖의 register-check 거부 (센서를 짚음); 3 검사 태그가 support 에 (register-check 의 누수: support sha ≠ datum 통제 CSV, 통제 CSV 에 검사 id; 센서를 짚음), 분할 불일치; 4 의존성 없음 |
| M4 | `minegs site calibrate CALIB_PHOTOS_DIR --board COLSxROWS --square-mm S --out-root DIR` | 체커보드 사진 (안쪽 모서리 COLSxROWS). `cal_<id>/calibration.json` | 0; 2 gate 실패, EXIF 정체 섞임, 지원 안 되는 파일, out 존재; 4 cv2 없음 |
| M4 | `minegs site check-photos PHOTOS_DIR --calibration CAL_DIR --site SITE.yaml --out-root DIR [--exclusion-masks MASK_DIR]` | 검사 사진 (+ 선택 `<stem>.mask.png`), 보정 레코드, site (datum pnp_points, 센서 학습 사슬). 태그 검출 (M1a 검출기), PnP, 분리 검사. `cp_<id>/check_photos.json` | 0 (사진 제외는 사유와 함께); 2 형식·크기·EXIF·ICC·보정 결속·out 존재, 누수 밖의 register-check 거부 (센서를 짚음); 3 학습 세트에 든 사진, register-check 의 누수 (센서를 짚음); 4 cv2 없음 |
| M4 | `minegs eval compare-views SITE.yaml --check-photos CP_DIR --out-root DIR [--lpips-backbone PATH]` | site.yaml, 검사 사진 레코드, 센서 시점 모델. gsplat ViewRenderer (GPU) 로 렌더; CPU 테스트는 Python API 로만 렌더러 주입 (CLI 플래그 없음). `vcmp_<id>/grid/*.png`, 그다음 `view_comparison.json` | 0 (comparable, undecidable, 주입 시 structural_only); 2 모델·frame·profile·렌더 출력·out 존재, NoGpuError (기존 매핑), 누수 밖의 register-check 거부 (센서를 짚음); 3 분리 블록 낡음, 분할 불일치, register-check 의 누수 (센서를 짚음); 4 torch/gsplat·cv2 (사진 왜곡 펴기) 없음 (LPIPS 문제는 종료하지 않고 사유와 함께 생략) |
| M4 | `minegs eval lpips-weights verify [--lpips-backbone PATH]` | lpips 버전, 선형층·backbone 경로·크기·sha256 대 고정값을 찍음. 네트워크 없음, 쓰지 않음 | 0 모두 맞음; 2 불일치·없음; 4 lpips/torch 미설치 |
| M5 | `minegs ingest video frameset SOURCE_DIR OUT_DIR --kind image360_set --pano-source S [--pano-vendor V --pano-az-sign ±1 --pano-el-flip --pano-az-offset-deg A] [--blur B] [--nadir-el-deg X] [--n-yaw --fov-deg --size --pitches-deg --yaw-offset-deg]` | equirect 스틸 디렉터리 → Phase 3 frame set (FrameSetRecord 1.1). 기존 명령이라 OUT_DIR 위치 인자 그대로 | 0; 2 영상 파일 source, 2:1 아님, 해상도 섞임, 반대·없는 투영 증거, 명시 `--hamming`, `--pano-source` 없음, 지원 안 되는 파일 |
| M5 (Phase 9 V3 뒤) | `minegs gui --site SITE.yaml [--port P]` | 현장 프로젝트 탭: 레코드에서 읽은 센서 × 단계 (가져오기, SfM, 태그, 정합, 학습, 비교) 상태 표 (읽기 전용), 결과 보기 (`sensor_comparison.md` 표, 검사 태그 오차의 chainage 순 분포, 검사 사진 비교 그리드; 읽기 전용, 지시서 §8), Phase 9 §15.1 의 L7–L17 템플릿 (P10-13) 에 한정한 실행 버튼. server 는 `minegs/viz/viser_guard.py:215` 의 `new_server` 로만 (127.0.0.1, Origin guard, share 거부). 스스로 쓰지 않음 | 0 정상 종료; 2 시작 때 site.yaml 무효·경로 규칙 거부 |

### 7.2 종료 코드

| 코드 | 언제 | 예 |
|---|---|---|
| 0 | 레코드를 썼다 (안에 거부·제외·undecidable 이 있어도) | 태그 rejected, 사진 excluded, status undecidable/structural_only |
| 2 | ContractError/FrameError: 계약·입력·frame·결속·write-once·품질 거부, 레코드 없음 | 중복 키, sha 불일치, 배치 퇴화, 재유도 불일치, ICP, out 존재, mirrored_input |
| 3 | ProtocolViolation: 누수 | 검사 태그가 support 에 (support sha ≠ datum 통제 CSV, 통제 CSV 에 검사 id), split_sha256 불일치, 검사 사진이 학습 세트에, CP 분리 블록 낡음, K2 통제에 검사 id |
| 4 | MissingDependencyError | cv2 없음·버전 밖, pye57, laspy, torch/gsplat |
| 1 | 없어야 한다 (버그) | 사용자 입력에서 KeyError/ValueError traceback |

종료 코드 대응은 기존 `run_guarded` 를 그대로 쓴다 (`minegs/cli/_common.py:17-55`): `ProtocolViolation` 은 3,
`MissingDependencyError`·`NotYetImplementedError` 는 4, 그 밖의 `MinegsError` 하위 클래스 (`ContractError`, `FrameError`,
`NoGpuError`; `minegs/core/errors.py:6-42`) 는 2 이고, `MinegsError` 가 아닌 예외는 traceback 과 함께 exit 1 로 나간다
**[read]**.

## 8. Fail-closed 목록

단계별 거부와 제외 규칙이다. 종료 코드는 §7.2 를, 규칙마다의 테스트는 §9 를 따른다.

### 8.1 공통

* 어느 Phase 10 명령에도 `--overwrite`, `--no-hash`, `--diagnostic`, 임계값 덮어쓰기 옵션이 없다. 출력 디렉터리가
  (완성이든 미완료든) 있으면, 출력 id 를 정하는 데 필요한 입력 sha256 만 계산한 뒤, 입력을 해석하거나 계산하기 전에
  거부한다. 레코드는 모든 구성 파일 뒤, 모든 입력 sha256 을 다시 해시한 뒤에 낸다. 읽은 뒤 낼 때까지 입력이 바뀌면
  exit 2 이고 아무것도 내지 않는다. 소비자는 레코드 없는 디렉터리를 거부한다.
* 모든 negative 경로는 레코드에 거부·제외·undecidable 을 적는 exit 0 이거나 exit 2, 3, 4 중 하나다 (§7.2). 사용자 입력에서
  traceback 과 exit 1 은 버그이고 테스트가 막는다. `load_targets_csv` (`minegs/eval/register/initial_alignment.py:17-25`)
  는 오늘 KeyError/ValueError 를 낸다 (§2.1 A1) **[ran]**.
* 유한하지 않은 값은 직렬화하지 않는다: null + 사유 코드.
* minegs 가 쓰는 어떤 문자열에도 RANKING 이 걸리지 않는다 (걸리면 AssertionError, 버그). 복사한 입력·protocol 문장 (예: `minegs/eval/protocol.py:171`
  의 "best quality") 은 guard 밖의 verbatim 필드에만 들어가고 보고 문장에는 들어가지 않는다. 출력은 센서를 site.yaml 순서로만 나열한다.
* 실측량 좌표·영상·E57 은 fixture·예시에 없다. G2 를 PASS 로 쓰지 않는다. G1 문구는 "G1: 합성 테스트 통과, 실데이터 미실행" 뿐이다. 레코드에는 성숙도 문구가 없다.

### 8.2 M1 검출·삼각측량 (E57 자세 출처 항목은 M1b, 나머지는 M1a)

* tag36h11 밖 family 는 거부. 다른 family 사전이나 뒤집은 영상의 검출은 기록만 하고 받지 않는다. 거울상 검출이 ≥ 1 이고 정상 이상인 세트는 거부.
* 한 영상의 같은 id 두 검출은 모두 버린다. n_centres ≥ 3, 각 ≥ 20°, RMS ≤ 4.0 mrad 중 하나라도 못 넘은 태그는 사유와 함께 tags.json 에 남고 어느 CSV 에도 없다.
* OpenCV 는 `tags` extra 의 [4.11, 4.12) 로만, maxCorrectionBits·errorCorrectionRate 명시. 다른 버전은 exit 4. 모서리는 +0.5 px 를 한 번만
  바꾼다.
* 삼각측량 거부: PINHOLE·SIMPLE_PINHOLE 아닌 카메라 (왜곡을 조용히 무시하지 않음); 영상 크기 ≠ 카메라 크기; 검출과
  SfM 이 다른 frameset 에 묶임; frameset/SfM 이 `visual/<id>/visual.json` 이 있는 Phase 9 WORKDIR 안.
* 360 (video360, 나중 image360_set): K 가 CropRecord K 와 1e-6 넘게 다름, view 흐름 < 가장 많이 등록된 view 의 0.90 (TH8), 같은 parent 퍼짐 >
  0.05 step, 회전 불일치 > 0.5° 이면 거부. 판정은 `images.txt`/`cameras.txt` (model_sha256 안) 와 CropRecord 에서만 하고
  frames.txt/rigs.txt/rig_config.json 은 읽지 않는다. 등록되지 않은 parent 는 이름으로 기록.
* E57 자세 출처는 0C e57_pinhole dataset 만. 0B staging, `--raw`/`--no-hash` tree, e57_spherical, PanoSource adapter, SOURCE
  중심 ≥ 4096 m 는 거부. SOURCE frame CSV 는 만들지 않는다. tags.json 의 frame 은 자세 출처에서 오고 옵션에서 오지 않는다.
* targets CSV 는 `.ctr` 행·frame 열·유한 repr(float) 값만, 중복 없음. corners·pnp_points CSV 는 정합 입력이 아니다.

### 8.3 M1a site.yaml·측량·datum

* E57 tags.json 과 ReferenceCloudRecord 는 M1b 가 만들고, picked CSV 는 사람이 M1b 의 reference cloud 에서 찍는다. 아래
  거부는 그것을 소비하는 M1a 의 `site datum-check` 가 하고, M1a 의 테스트는 그 입력을 합성 fixture 로 만든다 (§1.5).
* site.yaml: 중복 키, 문자열 아닌 id 나 0 채움·대소문자 변형 id, 사전 범위 밖 id, 낯선 키, `.YAML` 접미사, cwd 상대·Windows 드라이브·UNC·`~`·제어 문자·앞뒤 공백
  경로, control ∩ check ≠ ∅ 또는 photo 와 겹침, 통제 < 5 또는 검사 < 4, reference 센서 0 개 또는 2 개, RANKING 에 걸리는 sensor_id/site_id,
  `repeat_of` 오류, 사유 없는 `exclude`, 산출물 sha 불일치는 계산 전에 거부.
* 측량·picked CSV 는 엄격 로더 (`read_user_text`, utf-8-sig). 중복, NaN/inf, 빠지거나 낯선·대문자 열, `;`, `.ctr`·0 채움 id, cp949 는 거부.
  axis_order·coordinate_kind 는 기본값 없음, projected_grid 는 k 필요.
* datum: 완전한 대각이 없는 태그, 대각 길이 오차 초과, 두 대각 중점 차 초과 (TH13/TH14) 는 거부. split 의 모든 태그가 양쪽에 있어야 하고 교집합으로 줄이지 않는다. picked CSV
  의 `picked_in_sha256` 이 묶인 reference cloud 와 다르면 거부.
* datum SE3: LOO 잔차 ≥ 0.10 m 인 통제 태그, 정상보다 나은 반사 fit (메시지가 X=북/Y=동 바뀜을 짚음), |s_sim3−1| > 0.01 (메시지가 단위나 grid scale 을 짚음)
  은 거부. 아무것도 조용히 빼지 않는다.
* 배치 (분할과 센서마다 유효 support): 통제 < 5, 덮음 < 0.80 은 그 사유로, s2/s1 < 0.03 은 `near_collinear`, s3/s1 <
  0.005 또는 σ3 < 0.10 m 는 `near_coplanar` 로 거부. 검사 < 4 는 분할에서만 거부한다 (site 로드, TH24). `near_collinear`·
  `near_coplanar` 메시지는 반대 벽, 다른 높이, 천장 쪽에 통제 태그를 더하라고 안내한다 (지시서 §4, AD-5).
* centerline 에서 10 m 넘게 떨어진 태그는 거부 (centerline 이 태그 frame 이 아님). frame 이 TLS_GLOBAL 이 아닌 E57 tags.json 은 datum 의 E57 쪽으로
  거부. E57 쪽 태그 변 오차 > 20 mm 거부.
* reference cloud 는 datum 에 묶인 sha 와 ReferenceCloudRecord 검증으로만 받는다.

### 8.4 M1 정합 (P10-19 는 M1a, register-check 는 M1b)

* `eval register` (P10-19): frame 열이 역할과 어긋난 CSV 거부. 4 열 CSV 는 그대로.
* register-check 거부: `initial_support.sha256` ≠ datum 통제 CSV sha (exit 3); 통제 CSV 에 검사 id (exit 3); `sfm_model_sha256` ≠
  tags.json 모델; `reference_sha256` ≠ datum 정합용 reference (조건 없음); basis 가 P10-1 과 다름 (survey 면 known_target, e57 면 정확히
  datum 구간의 sim3_to_tls); icp 사용; ransac_fallback 사용; 재유도 T 차 > 1e-9 m; 유효 support 배치 실패; 반사 검사. RANSAC 제외는 P10-18 (b)
  로만 받는다.
* Phase 10 은 `registration.n_correspondences` 나 `diagnostics.n_source` 를 타깃 수로 읽지 않고, claim_allowed 를 요구하지 않는다 (P10-17).
  claim 필드는 그대로 복사.

### 8.5 M2

* 헤더가 증명하지 않는 단위 거부; 독자 포맷만이면 S3; 비표준 3DGS 속성 거부; UNKNOWN 을 내지 않음; TLS_GLOBAL 은 MetricRegistrationRecord (SE3) 로만; 드리프트
  보정 없음; |s_sim3−1| > 0.10 거부 (단위 의심); K2 picked CSV 는 K2 import cloud sha 에 묶여야 함.

### 8.6 M3

* reference cloud frame 이 정확히 TLS_GLOBAL 이 아니면 (SFM_INTERNAL, 3DGS 속성 유무와 무관한 UNKNOWN, LOCAL_METRIC, SOURCE, SCANNER,
  BACKEND_INTERNAL, SITE_DATUM 포함) 거부, diagnostic 탈출 없음.
* `visual.json`·`visual_export.json`·`export.json` 이 든 tree 안의 입력 (Phase 8/9 출력) 거부.
* 3DGS 센서 기하·시점 모델은 검증된 run.json + dataset 으로만 (dataset_hash 재해시, `require_metric_outputs`,
  `require_reproducible_render`, `require_pinned_backend`, checkpoint 를 건드리면 `check_checkpoint_blob`). 그리고 AD-11 결속:
  manifest.registration 의 record_sha256·registration_id·sfm_id·basis 가 register-check 한 정합·tags.json 과 같아야 함; Matterport
  dataset 은 datum 의 E57 dataset 이어야 함.
* import 레코드 없는 K2 cloud·3DGS PLY (또는 SOURCE/UNKNOWN 표시) 거부.
* section·geometry JSON 입력 거부 (compare-sensors 가 직접 자름).
* centerline sha ≠ datum centerline sha, reference sha ≠ datum reference sha, reference sha 가 센서 기하 sha 와 같음 → 거부.
* register-check 가 거부한 센서는 compare-sensors 전체를 거부한다. 센서를 짚고 register-check 라이브러리의 코드로
  끝난다: 누수 (support sha ≠ datum 통제 CSV, 통제 CSV 에 검사 id) 는 exit 3, 나머지는 exit 2 (AD-9). site.yaml 의
  `exclude {reason}` 가 있으면 그 행은 "제외 (PO)" 와 사유만 보이고 숫자가 없다 (P10-30).
* DatumRecord split sha ≠ site.yaml split sha → exit 3.
* 통제·검사 id 가 센서 태그 CSV 나 datum CSV 에 없으면 이름으로 거부. 검사 태그가 모자란 센서는 check_tags null + 사유.
* 공통 길이 비율 < 0.5 → undecidable, 숫자는 diagnostic 아래.
* reference 센서는 단면·표면에서 자기 자신과 비교하지 않음 (role reference).
* S8 (§13.3): main 에 Phase 9 V1 (Phase 9 §14 의 R20, R15/R16/R9 포함) 이 있고 V-T59, V-T60, V-T62, V-T63 이 green 이 아니면 M3 코드는
  merge 되지 않는다. M3 PR 이 그 커밋을 인용한다.

### 8.7 M4

* 보정 gate (TH37) 를 통과하지 못함 → 거부, 레코드 없음, exit 2.
* check-photos·compare-views 가 부르는 register-check 라이브러리가 센서를 거부하면 그 센서를 짚어 같은 코드로 끝난다:
  누수는 exit 3, 나머지는 exit 2 (AD-9, §8.6).
* 검사 사진: HEIC/HEIF/DNG/TIFF 등 다른 영상 형식 → exit 2 (조용히 건너뛰지 않음); 16-bit/HDR → exit 2; 못 읽는 ICC → exit 2; 회전 적용한 크기 ≠ 보정 크기
  → exit 2; 두 쪽에 다 있는 EXIF 정체가 보정과 다름 → exit 2.
* 학습 분리: 원 바이트 sha256, 디코딩 픽셀 sha256, 같은 비율 축소판 NCC ≥ 0.98, EXIF 촬영 정체 중 하나라도 묶인 학습 dataset 영상과 맞으면 세트 전체 exit 3.
* compare-views: CP 레코드의 분리 블록이 site 의 센서·dataset hash 와 정확히 맞지 않으면 exit 3. CP 레코드의 datum·pnp_points sha 가 현재 datum 과
  다르면 exit 2.
* PnP: 태그 < 3, 한 평면 기준 모서리, RMS > 2.5 mrad → 사진 제외 (사유), 렌더하지 않음. PnP 기준점은 datum 의 `pnp_points_TLS_GLOBAL.csv` 에서만.
* 픽셀 마스크: alpha, 왜곡 펴기 유효, 제외 마스크, τ_mis; 사용 비율 < 0.10 → 사진 제외 `common_view_too_small`.
* 사진 W 나 H 가 s=8 로 나눠지지 않음 → exit 2.
* 렌더 출력: 모양 틀림, float 아님, NaN/Inf, [0,1] 밖, 빠지거나 중복·유령 view, backend·버전 불일치 → exit 2. 왜곡 계수나 pinhole 아닌 K 는 렌더러에 주지 않음.
* 주입 렌더러 → `real_renderer_execution false`, 상태 상한 structural_only; 어느 CLI 플래그도 렌더러를 주입하지 못함.
* minegs 로 학습한 3DGS 센서들의 profile·backend 버전이 다르면 exit 2 (P10-15). 가져온 K2 3DGS 는 면제, 출처 기록.
* LPIPS: 패키지 버전 ≠ 0.1.4, 선형층·backbone sha 불일치, backbone 없음, 음수·유한하지 않은 LPIPS → LPIPS 원본·cc 를 사유 하나로 null; sha 는
  `torch.load` 전에 계산; 네트워크 쓰지 않음.
* 사용 사진 < 12 또는 chainage 퍼짐 < 구간의 60 % → view 상태 undecidable.

### 8.8 M5

* image360_set: 영상 파일 source, 정확히 2:1 아닌 스틸, 해상도 섞임, 반대 투영 증거, 투영 증거 없음 (P10-23 (b)), 명시 `--hamming`, `--pano-source` 없음
  → exit 2.
* GUI: Phase 9 §15.1 템플릿 (L7–L17 포함) 밖 argv 없음; `--overwrite` 와 register `--icp-*`·임계값 플래그는 만들 수 없음; argv[0] =
  sys.executable, shell=False; Phase 10 레코드 상태는 디스크에서만 없음/거부/미완료/완료; GUI 는 상태를 쓰지 않음; 시각용
  항목은 NOT METRIC 표시, 비교 표에 들어가지 않음.
* GUI 상태 표의 축은 센서 × 단계 (가져오기, SfM, 태그, 정합, 학습, 비교) 이고, 결과 보기는 `sensor_comparison.md` 표,
  검사 태그 오차의 chainage 순 분포, 검사 사진 비교 그리드 셋이다. 모두 읽기 전용이고 레코드를 고치지 않는다 (지시서 §8).

## 9. negative tests (planned)

* 모든 테스트는 기대 종료 코드를 단언하고, stderr 에 Python traceback 이 없음을 단언한다 (P10-T124).
* "규칙을 끄면" 열은 그 테스트가 잡는 변이다. 그 규칙을 끈 변종에서 테스트가 실패해야 한다.
* 번호는 단계 순서 (M1 → M2 → M3 → M4 → M5 → 공통) 를 따르고 빈 곳이 없다: M1 P10-T1–P10-T62, M2 P10-T63–P10-T68,
  M3 P10-T69–P10-T84, M4 P10-T85–P10-T107, M5 P10-T108–P10-T116, 공통 P10-T117–P10-T124.
* M1 번호 행의 단계 열은 M1a, M1b, crop-rig 다 (배정은 §1.5). crop-rig 는 P10-14 의 `claude/phase3-crop-rig` 이고,
  P10-T21 은 M1 번호이지만 그 PR 이 Phase 3 코드와 함께 쓴다 (PO 결정 2026-12-17).
* 이 표는 계획이다. 테스트는 각 단계의 PR 이 그 단계의 코드와 함께 쓴다.

| id | 단계 | 테스트 | 규칙을 끄면 |
|---|---|---|---|
| P10-T1 | M1a | tag25h9·tag36h10·tag16h5 인쇄가 든 영상을 `--family tag36h11` 로: 받은 검출 0, `reason_counts.other_family ≥ 1` | 교차 사전 검사를 빼면 other_family 가 없어 실패 |
| P10-T2 | M1a | `--family tag16h5` 와 `--family tagStandard41h12` 는 exit 2; 둘째 메시지가 S4 (OpenCV 미지원) 를 짚음 | 아무 family 나 받으면 exit 0 |
| P10-T3 | M1a | 한 영상에 id 5 인쇄 둘: 둘 다 `duplicate_in_image` 로 거부, 그 영상에서 T5 관측 없음 | 첫 검출을 남기면 T5 관측이 생겨 실패 |
| P10-T4 | M1a | 모든 영상을 fliplr 한 frameset: exit 2 `mirrored_input`, tag_detections.json 없음 | 뒤집기 검사를 빼면 검출 0 으로 exit 0 |
| P10-T5 | M1a | 15 px 태그는 `below_min_side`; 3840×2160 의 22 px 태그는 perimeter rate 80/3840 로 검출 | 기본 rate 0.03 이면 22 px 태그가 없어 실패 |
| P10-T6 | M1a | 연속 모서리를 아는 area-integrated 태그 24 장: 축마다 \|mean(true − corners_uv)\| ≤ 0.1 px (바꾸기 전 `probe_px_convention` 0.476/0.496 **[ran]**) | +0.5 를 빼면 약 0.5 px 로 실패 |
| P10-T7 | M1a | tag-sheet SVG 칸을 읽으면 generateImageMarker 비트와 같음; 0/90/180/270° 로 그려 검출하면 각 번호가 자기 c_i 에 가장 가까움; 여백 ≥ 2 칸; 100 mm 막대; tag_sheet.json 의 notes 에 186·314·487·548 메모 (해당 id 를 줄 때) | AprilRobotics (180°) 방향 번호나 1 칸 여백이면 실패 |
| P10-T8 | M1a | stub 검출기가 ids 를 (N,1), (N,), None, 빈 (0,) 으로 돌려줘도 레코드가 같음 | adapter 가 없으면 충돌하거나 개수가 틀림 |
| P10-T9 | M1a | cv2 import 를 없애면 exit 4 + `minegs[tags]`; 가짜 버전 5.1.0 이면 exit 4 | 그냥 import 하면 traceback exit 1 |
| P10-T10 | M1a | 데이터 비트 2 개가 뒤집힌 50 px 태그가 고정 4.11 에서 검출되고 레코드에 `max_correction_bits=5` | 4.11 기본값 (0) 이면 검출 안 됨 |
| P10-T11 | M1a | 레코드 뒤에 고친 frameset 영상, 또는 `images/` 의 추가 파일: exit 2 | check_frameset 을 건너뛰면 exit 0 |
| P10-T12 | M1a | OpenCV id 0 은 `T0` 로 검출·기록되고 site.yaml 의 `T0` 와 맞음; `T00`·`T587` (36h11 범위 밖) 은 site.yaml 에서 exit 2; `tag-sheet --ids 0-600`, 중복 id, 너무 작은 쪽은 exit 2 | T0 를 막거나 범위를 안 보면 실패 |
| P10-T13 | M1a | 한 parent 의 crop 3 장과 다른 parent 의 crop 1 장에 보인 태그: n_centres=2, `too_few_centres` | 영상 수로 세면 받아들여져 실패 |
| P10-T14 | M1a | 넓은 각의 video 프레임 2 장에만 보인 태그: 거부 (k=2) | n_centres ≥ 2 면 받아들여져 실패 |
| P10-T15 | M1a | 중심 3 개가 15° 에 걸친 태그: `intersection_angle_below_min` | 각도 5° (지시서) 면 받아들여져 실패 |
| P10-T16 | M1a | 0.1 m 떨어진 두 태그 관측을 id 하나로 합침: rms ≥ 7.7 mrad, "id 중복 또는 자세 불일치 의심" 으로 거부 | RMS gate 가 없으면 받아들여져 실패 |
| P10-T17 | M1a | rig 가 일관된 stand-in 360 SfM 에 fy ×0.6: RMS < 1 px 인데 exit 2 `crop_intrinsics_drift` | K 검사를 빼면 exit 0 |
| P10-T18 | M1a | crop 중심이 parent step 의 0.2 만큼 따로 어긋남, 따로 crop 마다 2° 회전: 각각 exit 2 `rig_inconsistent` | 퍼짐·회전 검사를 빼면 exit 0 |
| P10-T19 | M1a | view 흐름 p0y02 전체가 등록 안 됨: exit 2 `view_stream_incomplete` | 완전성 검사를 빼면 exit 0 |
| P10-T20 | M1a | images.txt 는 그대로 두고 frames.txt/rigs.txt 만 8 장 frame 으로 고침: 판정 그대로 | frames.txt 를 읽으면 판정이 바뀌어 실패 |
| P10-T21 | crop-rig | (P10-14 b, S6 이름 있는 변경) 360 crop 은 `<view>/<view>_<stem>.png`, rig image_prefix `<view>/<view>_`; `tests/test_phase3_gate.py:433` 을 `crops[].parent_frame` 기준으로 다시 써서, 거부된 프레임의 crop 을 넣는 변이가 그 테스트를 실패시킴 | stem 을 `rsplit("_")` 로 해석하는 옛 단언은 이름 변경 뒤 공허해져 변이를 통과시킴 |
| P10-T22 | M1a | SfM 카메라 SIMPLE_RADIAL·OPENCV: exit 2 `camera_model_not_pinhole` | 왜곡을 무시하면 exit 0 |
| P10-T23 | M1a | 검출 영상 크기 ≠ cameras.txt 크기: exit 2 | require_images_match_cameras 를 건너뛰면 exit 0 |
| P10-T24 | M1b | (a) 0B staging tree 를 `--e57-dataset` 로: exit 2, CSV 없음; (b) e57_spherical 0C dataset: exit 2; (c) manifest·build_config sha 불일치: exit 2; (d) 좋은 e57_pinhole dataset 은 frame TLS_GLOBAL 의 `targets_TLS_GLOBAL.csv`, COLMAP 입력은 frame SFM_INTERNAL 의 `targets_SFM_INTERNAL.csv` | 옵션 이름에서 frame 을 정하거나 staging 을 받으면 frame·이름이 틀려 실패 |
| P10-T25 | M1b | SOURCE 중심이 4.15e6 m 인 0C dataset: exit 2 `pose_precision_unknown_at_magnitude` | 크기 검사를 빼면 exit 0 |
| P10-T26 | M1a | targets CSV 는 frame 열이 있는 `.ctr` id 만; 값은 repr(float); load_targets_csv 왕복이 tags.json 과 비트 단위로 같음; numpy float64 를 바르게 씀 | np repr 를 쓰면 ValueError (exit 1); 모서리를 넣으면 id 검사 실패 |
| P10-T27 | M1a | `visual/<id>/visual.json` 이 있는 Phase 9 WORKDIR 안의 frameset/SfM: exit 2 `phase9_visual_workdir` | 검사를 빼면 exit 0 |
| P10-T28 | M1a | `split.check` 가 두 번 나오는 site.yaml (둘째 목록이 다름): 중복 키를 짚어 exit 2, 출력 없음 | yaml.safe_load 면 마지막 목록이 조용히 이겨 exit 0 |
| P10-T29 | M1a | split.check 의 따옴표 없는 07, 010, no: exit 2 "tag id must be a quoted string" | StrictStr 이 없으면 7, 8 (8 진), False 로 읽혀 실패 |
| P10-T30 | M1a | 측량 CSV 의 `T01.c0` 대 검출기의 `T1.c0`; `t1.C0`; `T1.ctr ` (끝 공백): 각각 어긋난 id 를 짚어 exit 2 | 정규 id 규칙이 없으면 match_by_id 가 조용히 버려 비교 태그가 줄어듦 |
| P10-T31 | M1a | cp949 site.yaml 과 cp949 측량 CSV: 각각 traceback 없는 exit 2; `…/KIGAM자료/현장 1/` 아래 BOM utf-8 은 성공 (양성 대조) | 그냥 open() 이나 load_structured 직접 호출이면 UnicodeDecodeError (exit 1) |
| P10-T32 | M1a | `site.YAML`: 받는 접미사를 짚어 exit 2 | load_structured 가 JSON 으로 읽어 JSONDecodeError (exit 1) |
| P10-T33 | M1a | site.yaml 의 `D:\KIGAM자료\현장 1\ref.ply`: `/mnt/d/…` 를 안내하며 exit 2; 같은 상대 경로를 두 cwd 에서 돌려도 `site validate` 출력이 같음 | 규칙이 없으면 상대 경로로 해석되거나 결과가 cwd 에 달려 실패 |
| P10-T34 | M1a | site.yaml 이 핀한 뒤 바꾼 reference cloud: "sha256 mismatch" 로 exit 2 | 핀 검증이 없으면 다른 cloud 를 받아 exit 0 |
| P10-T35 | M1a | control ∩ check ≠ ∅; photo 태그가 check 에도; 통제 4 장; 검사 3 장: 각각 문제 id 를 짚어 exit 2 | 겹침·최소 규칙이 없으면 받아들여지고; 지시서의 통제 ≥ 4 면 4 장이 받아들여져 실패 |
| P10-T36 | M1a | sensor_id `best_iphone`, `iPhone` (대문자): exit 2 | id 검사가 없으면 순위어가 md/csv/PNG 에 닿음 |
| P10-T37 | M1a | `capture_time_min` 이 NaN·음수; `repeat_of` 가 없는 센서·다른 kind·자기 자신; reference 센서 0 개·2 개; 사유 없는 `exclude`: 각각 exit 2. 유효한 `capture_time_min: 35`·`repeat_of` 는 받아들여짐 | 필드 검사가 없으면 받아들여져 실패 |
| P10-T38 | M1a | 측량 CSV 의 중복 id, NaN, inf, z 열 없음, `;`, `ID,X,Y,Z` 머리줄, 낯선 열, `T5.ctr` id, `T05.c0`, cp949: 각각 자기 메시지로 exit 2. BOM 과 `…/현장 1/측량.csv` 는 받음 | load_targets_csv 를 쓰면 마지막 값, NaN 수용, KeyError exit 1 |
| P10-T39 | M1a | 인접 모서리를 대각으로 표기: `diagonal_length_mismatch` exit 2. 두 대각을 측량했는데 중점이 15 mm 차: exit 2 | 대각 검사를 빼면 `.ctr` 이 0.1 m 어긋난 채 받아들여짐 |
| P10-T40 | M1a | ENU 로 선언한 NEU 측량: 축 순서 메시지 (반사 검사) 로 exit 2. 같은 파일을 NEU 로 선언하면 받고 바꿈을 기록 | 반사 검사가 없으면 일반 잔차 메시지만 나와 사유 단언 실패 |
| P10-T41 | M1a | 피트·mm 단위 측량: exit 2 단위 (\|s−1\| > 0.01). coordinate_kind 없음: exit 2. k=0.9996 의 projected_grid: 변환·기록. local_ground 에 선언 안 한 k=0.9996: 받고 scale_diag 약 400 ppm 기록 (한계를 문서화) | coordinate_kind 기본값이나 Sim3 진단이 없으면 받아들여져 실패 |
| P10-T42 | M1a | 통제 태그 하나의 측량을 0.15 m 옮김 (fit 안 잔차 < 0.1 m 인 고정 seed): 그 태그를 짚어 exit 2 (LOO) | fit 안 잔차만 보면 받아들여짐 |
| P10-T43 | M1a | E57 tags.json 에서 거부된 통제 태그: 교집합으로 줄이지 않고 exit 2 | match_by_id 교집합이면 받아들여짐 |
| P10-T44 | M1a | E57 쪽으로 SFM_INTERNAL tags.json 을 준 datum-check: exit 2 | frame 검사가 없으면 받아들여짐 |
| P10-T45 | M1a | centerline 을 50 m 옮김 (틀린 frame): exit 2 `centerline_not_in_tag_frame` | 거리 검사가 없으면 터무니없는 chainage 를 받음 |
| P10-T46 | M1a | datum-check 배치 (문자는 `probe_layout` 의 것, §2.1 #15 와 다름): B 는 near_collinear; C, E, G, H 는 near_coplanar; D 는 덮음; A, F, H2, I 는 받음 (`probe_layout` 기하) **[ran]**. near_collinear·near_coplanar 메시지는 반대 벽·다른 높이·천장 쪽 통제 태그를 더하라는 안내를 담음 | C0 감사 A1 의 제안처럼 s2/s1 하한 (0.03) 만 쓰면 C, E, G, H 가 받아들여져 실패; 안내 문구를 빼면 실패 |
| P10-T47 | M1a | basis e57: target_ranges_m 이 통제 chainage ±0.5 m 와 정확히 같음; 통제·검사 CSV id 가 분할과 같음; datum.json 이 두 sha, split_sha256 (AD-13 정의로 재계산), tag_spec_sha256 를 기록하고 `site_yaml_sha256` 필드는 없음; site.yaml 의 description 을 고치고 센서 핀을 더해도 `site validate` 가 datum 을 유효로 봄 | 하나라도 어긋나거나 datum 이 site.yaml 전체 sha 에 묶이면 실패 |
| P10-T48 | M1a | picked CSV (E57 쪽) 의 `picked_in_sha256` ≠ 묶인 reference cloud sha: exit 2. 같으면 frame TLS_GLOBAL·origin picked_by_human 기록. 인접 쌍 오표기는 40 mm 허용치에서도 exit 2 | 결속이 없으면 frame 모르는 cloud 에서 찍은 좌표가 datum 에 들어감 |
| P10-T49 | M1a | E57 쪽 태그의 삼각측량 변이 선언보다 25 mm 김: datum-check 가 그 태그를 짚어 exit 2 | 변 gate 가 없으면 받아들여짐 |
| P10-T50 | M1a | (a) 측량: 대각 하나만 측량한 태그는 pnp_points 에 모서리 2 행, 네 모서리 측량 태그는 4 행, `.ctr` 행 없음, 측량 안 한 모서리를 만들지 않음; split.photo 의 태그가 측량에 없으면 이름으로 exit 2. (b) E57: E57 tags.json 모서리; datum.json 이 태그마다 corners·origin 기록 | 생산자가 없거나 모서리를 지어내면 실패 |
| P10-T51 | M1b | reference-cloud: 그 dataset 의 것이 아닌 staging tree 는 exit 2. 합성 staging 의 점이 T_tls_from_source 를 적용한 float64 값과 같고 TLS_GLOBAL comment 가 있음. 같은 입력을 두 out-root 에 돌리면 `_reg` 부분표본의 sha 가 같음 | 결속을 건너뛰거나 부분표본이 결정적이지 않으면 실패 |
| P10-T52 | M1a | frame 열이 있는 targets_SFM_INTERNAL.csv 를 `--targets-tls` 로 준 eval register: exit 2. 기존 4 열 테스트 (`tests/video_survey.py:75-82,149-150`, `tests/test_phase3_gate.py:110-111`) 는 그대로 green | P10-19 가 없으면 exit 0 |
| P10-T53 | M1b | `initial_support.sha256` 이 datum 통제 CSV 가 아닌 정합: exit 3. 검사 id 를 넣어 고친 통제 CSV: exit 3 | sha 결속이 없으면 검사 태그가 fit 에 들어가 받아들여짐 |
| P10-T54 | M1b | 정합 뒤 SfM 쪽 CSV 를 다른 삼각측량으로 바꿈: 재유도 T 차 > 1e-9 m 로 exit 2. registration.json 의 T 를 1e-3 m 바꾸고 site.yaml 핀을 다시 걸어도 같은 사유로 exit 2 | 기록된 T 를 믿으면 받아들여짐 |
| P10-T55 | M1b | (P10-18 (b)) 비평면 통제 7 장 중 하나를 0.2 m 옮김 (fixture seed 기록): 받고 `excluded_by_ransac=[T4.ctr, 0.198 m]` 기록, 그 태그는 검사 통계에 없음. 통제 5 장 (남은 4) 이거나 남은 것이 한 평면이면 exit 2. | 재유도가 없으면 제외가 기록되지 않고 유효 support 규칙이 돌지 않음 |
| P10-T56 | M1b | layout A 또는 I 의 통제에 맞춘 거울상 재구성 (y→−y), 반사 검사를 변이로 끈 상태: 유효 support 배치 규칙만으로 exit 2 (`probe_mirror_subset`: 0/300 받음 **[ran]**) | 유효 support 배치 규칙을 빼면 2–7 m 검사 오차로 받아들여짐 |
| P10-T57 | M1a | 반사 검사 함수 단위 시험: 비평면 거울상 대응에서 `mirror`, 정상 대응에서 `proper`; datum 경로는 P10-T40 이 덮음 | 반사 검사를 빼면 실패 |
| P10-T58 | M1b | basis e57 인데 known_target 정합; basis survey 인데 sim3_to_tls; e57 인데 구간이 datum 과 다름: 각각 exit 2 | basis 검사가 없으면 받아들여짐 (known_target 은 갖지 않은 독립성을 주장) |
| P10-T59 | M1b | `icp.used=true` 정합, `ransac_fallback_used=true` 정합: 각각 exit 2 | ICP·fallback 을 받으면 실패 (센서가 자신을 재는 reference 에 맞춰짐) |
| P10-T60 | M1b | `reference_sha256` ≠ datum 정합용 reference, `sfm_model_sha256` ≠ tags.json 모델: 각각 exit 2 (조건 없음) | 결속이 없거나 "있을 때만" 이면 실패 |
| P10-T61 | M1b | 한쪽 벽의 통제 태그만 검출한 센서: 유효 support near_coplanar 로 exit 2 | 분할에서만 배치를 보면 받아들여짐 |
| P10-T62 | M1b | 임계값 없는 정합 (claim 거부, "no thresholds configured") 이 register-check 를 통과하고 claim 필드가 그대로 복사됨 (P10-17 (a)) | claim_allowed 를 요구하면 거부되어 실패; 필드를 빼도 실패 |
| P10-T63 | M2 | CRS 선형 단위 없는 LAS: exit 2. US feet LAS: exit 2. 단위 없는 PLY cloud: exit 2 (P10-9 의 예외를 PO 가 정하기 전). `.lcc` 만 든 폴더: S3 메시지로 exit 2 | 미터를 가정하면 받아들여짐 |
| P10-T64 | M2 | rot_3 없는 3DGS PLY, f_rest 개수가 {0,9,24,45} 밖, 낯선 vendor 속성: 각각 exit 2 | 느슨한 로더면 받아들여짐 |
| P10-T65 | M2 | K2 import 는 SOURCE 만 씀; MetricRegistrationRecord 없이 TLS_GLOBAL 로 쓰면 거부; `resolve_tls_from_source` 를 raise 하도록 patch 해도 불리지 않음 | 선언 문을 쓰면 TLS_GLOBAL 출력으로 실패 |
| P10-T66 | M2 | K2 정합은 SE3 (s=1) 를 적용하고 Sim3 스케일을 기록. 넣은 5 mm/m 축 방향 드리프트 → 기울기 5 ± 0.5 mm/m. 검사 잔차는 보정 안 한 값과 같음 | Sim3 를 적용하거나 드리프트를 보정하면 잔차가 줄어 실패 |
| P10-T67 | M2 | (P10-29 b) 1 % 스케일 K2: 거부되지 않고 측정됨 (\|s−1\| 0.0099, LOO 최대 약 0.39 m 는 기록만); mm 를 m 로 읽은 K2 (s≈0.001): 단위 메시지로 exit 2; 한쪽 벽 통제: exit 2; 검사 id 가 통제에: exit 3 | datum gate (LOO < 0.10 m, \|s−1\| ≤ 0.01) 를 쓰면 1 % K2 가 거부되어 실패 |
| P10-T68 | M2 | K2 picked CSV 의 `picked_in_sha256` ≠ K2 import cloud sha: exit 2; 같으면 frame SOURCE 로 기록 | 결속이 없으면 frame 모르는 좌표가 K2 통제가 됨 |
| P10-T69 | M3 | 따로 만든 fixture: (a,b)+(b,a) 중복 쌍, 자기 쌍, 같은 태그 쌍, 모르는 id, d_m 0, d_m NaN, sigma_m 없음, `;`, 대문자 머리줄, 추가 열: 각각 사유와 함께 exit 2 | DictReader 로더면 KeyError exit 1, 마지막 값, NaN 전파 |
| P10-T70 | M3 | 균일 1 % 스케일의 합성 Sim(3) 센서: 통제-통제 쌍은 fit_constrained 아래, 독립 통계는 비 support 쌍만 쓰고 \|평균 상대오차\| ≤ 0.05 %; 같은 스케일의 metric-native (SE3) 센서는 모든 쌍에서 1.00 % ± 0.05 % **[ran]** (`p_tape2`, `p_se3plain`) | 분류가 없으면 Sim(3) 센서의 약 0 % 가 독립 스케일 검사로 보여 클래스 블록 단언 실패 |
| P10-T71 | M3 | 분할을 바꾸면 (새 DatumRecord) 새 comparison_id 디렉터리가 되고 prior_comparisons 에 앞 것이 나옴; 앞 세트는 그대로; 같은 입력 두 번 → 둘째는 "already computed" 로 exit 2 | 내용 id 가 없으면 둘째 분할이 덮어쓰거나 섞여 실패 |
| P10-T72 | M3 | reference 가 SFM_INTERNAL xyz, 3DGS 속성 있는 SFM_INTERNAL, f_dc_0/opacity/scale_0/rot_0 하나씩 있는 UNKNOWN: 각각 exit 2 (rmf 문구 "is in SFM_INTERNAL" 또는 "PLY has no frame comment") | Phase 10 reference 규칙이 없으면 미터 숫자가 나옴 (§2.8 A8 의 기존 동작 **[ran]**) |
| P10-T73 | M3 | LOCAL_METRIC, SOURCE, SCANNER, BACKEND_INTERNAL, SITE_DATUM 표시 reference, UNKNOWN xyz 만: 각각 exit 2 | O-18 규칙만이면 통과 |
| P10-T74 | M3 | Phase 9 `visual/<id>/` tree, `export/<id>/` tree 의 센서 기하, SFM_INTERNAL PLY, UNKNOWN 3DGS PLY, run 결속 없는 LOCAL_METRIC PLY: 각각 exit 2; section JSON 입력: exit 2 | 조상·레코드 검사가 없으면 시각용 모델이 표에 들어감 |
| P10-T75 | M3 | site centerline sha ≠ datum centerline sha; site reference sha ≠ datum reference sha; reference sha 가 한 센서의 기하 sha 와 같음: 각각 exit 2 | Phase 7 식 정체 규칙 대신 compare_paths._same_grid 식 비교면 받아들여짐 |
| P10-T76 | M3 | 두 번째 정합 (ICP 사용) 으로 만든 dataset 의 run 을 센서 모델로 쓰고 register-check 는 첫 정합 (ICP 없음) 에 맞춘 site: exit 2 (manifest.registration.record_sha256 불일치). sfm_id 불일치: exit 2. Matterport dataset 이 datum 의 E57 dataset 이 아님: exit 2 | AD-11 결속이 없으면 ICP 변환으로 만든 단면·표면이 검증한 정합의 검사 태그 옆에 나옴 |
| P10-T77 | M3 | DatumRecord 를 만든 뒤 site.yaml 분할을 고침: exit 3 | split sha 검사가 없으면 옛 통제 CSV 로 재분할 비교가 됨 |
| P10-T78 | M3 | 한 센서의 40 m 구멍 → 공통 길이 비율 < 0.5 → status undecidable, 숫자는 모두 diagnostic 아래, exit 0 | 하한이 없으면 comparable |
| P10-T79 | M3 | reference 센서의 단면·표면 역할은 "reference" 이고 숫자 없음; 자기 비교 행 없음 | 역할 규칙이 없으면 편차 0 인 reference 행이 생김 |
| P10-T80 | M3 | 검사 태그 4 장: ci.method `chi2_3n_95` 와 n 기록; station CI 가 block 5, B 2000, seed 20261216 기록; 두 번 돌리면 CI 바이트가 같음 | seed 없거나 percentile bootstrap 태그 CI 면 방법·결정성 단언 실패 |
| P10-T81 | M3 | M3 테스트보다 먼저 모음: SFM_INTERNAL reference 의 `evaluate_geometry(diagnostic=True)` 와 UNKNOWN+opacity reference 의 `register_sfm` 이 둘 다 거부 (V-T62/V-T63 동작); frame comment 가 없고 3DGS property 를 가진 PLY 를 `eval geometry --diagnostic`·`eval sections` 가 거부 (V-T59 동작) 하고 `dataset centerline-extract` 도 거부 (V-T60 동작); SFM_INTERNAL PLY 를 `dataset centerline-extract` 가 거부 (R9) | Phase 9 V1 (Phase 9 §14 의 R20·R15·R16·R9) 이 없는 main 에서 실패 = STOP S8 (§13.3) |
| P10-T82 | M3 | import 레코드 대신 K2 cloud 를 직접 줌 (SOURCE 표시 또는 표시 없음): exit 2 | 규칙이 없으면 mm-as-m 이나 틀린 frame cloud 를 비교 |
| P10-T83 | M3 | (P10-30) register-check 가 거부하는 센서가 있으면 compare-sensors 가 그 센서를 짚어 register-check 의 코드로 끝남: 재유도 불일치 같은 누수 밖의 거부는 exit 2, support sha 가 datum 통제 CSV 와 다른 정합 (누수) 은 exit 3; site.yaml 에 `exclude: {reason}` 를 적으면 그 행은 "제외 (PO)" 와 사유 (verbatim) 만 있고 숫자가 없으며 나머지 센서는 계산됨 | 도구가 조용히 빼면 (b) 가 되어 사유 단언 실패 |
| P10-T84 | M3 | `repeat_of` 센서 쌍: repeat_pairs 블록에 검사 태그 위치 차, 둘 사이 단면 median\|dr\|, 지표별 a·b·diff 가 있고; capture_time_min 이 csv/md 열에 그대로, 없으면 "기록 없음" | 필드가 없으면 실패 |
| P10-T85 | M4 | image_set 학습 dataset 안에 검사 사진 하나의 바이트 사본: site check-photos exit 3, 레코드 없음 | 원 sha 검사가 없으면 그 사진이 쓰임 |
| P10-T86 | M4 | EXIF 를 지운 픽셀 동일 사본: exit 3 (픽셀 sha); JPEG q60 재인코딩: exit 3 (NCC ≥ 0.98); 0.1 m 떨어진 다른 합성 노출: 받음 (양성 대조) | 원 sha 만이면 사본 통과; 64-bit dHash ≤ 2 면 다른 노출이 거부됨 (`p_dhash` 최소 0) **[ran]** |
| P10-T87 | M4 | 검사 사진과 Make/Model/serial/DateTimeOriginal/SubSec 가 같고 픽셀이 다른 학습 JPEG: exit 3 | EXIF 정체 검사가 없으면 편집 사본 통과 |
| P10-T88 | M4 | `.HEIC` 하나와 `.dng` 하나가 든 사진 디렉터리: 둘을 나열하며 exit 2 | find_images 가 조용히 건너뜀 (IMAGE_SUFFIXES) |
| P10-T89 | M4 | 회전 적용한 크기가 보정 크기와 다름, EXIF FocalLength 다름: exit 2; EXIF 없음: "unverifiable" 기록, exit 0 | 검사가 없으면 다른 카메라·줌을 틀린 K 로 풂 |
| P10-T90 | M4 | Display-P3 JPEG: 변환, `icc.converted_to_srgb true` 와 profile sha; 깨진 ICC: exit 2; 16-bit PNG: exit 2 | 처리가 없으면 P3 를 sRGB 로 읽거나 uint16 이 PSNR −62 dB (§2.6 A6) **[ran]** |
| P10-T91 | M4 | 예측 변위가 큰 6 장 합성 보정, 14 장 세트, 12 칸 미만을 덮는 세트: 각각 exit 2, 레코드 없음 | RMS 만 보면 6 장 (RMS 0.29 px, 모델 오차 15.8 px) 을 받아들임 |
| P10-T92 | M4 | 태그 1 장, 2 장, 한쪽 벽 한 평면 4 장, RMS 4 mrad 인 합성 사진: `too_few_tags` / `coplanar_reference` / `pnp_rms` 로 제외 | 규칙이 없으면 뒤집힌 자세 (최대 161°) 를 렌더 **[ran]** (`p_pnp`) |
| P10-T93 | M4 | 자세 공분산을 키움 (기준 잡음 10 mm) → τ_mis 마스크가 10 % 미만 → `common_view_too_small`; 2 mm·태그 8 장이면 비율 > 0 기록 | 마스크가 없으면 사진 PSNR 이 자세 오차에 흔들림 |
| P10-T94 | M4 | 사용 사진 11 장, 또는 70 m 중 20 m 안에 몰린 12 장: status undecidable, exit 0 | 규칙이 없으면 comparable |
| P10-T95 | M4 | SFM_INTERNAL 모델, UNKNOWN 3DGS PLY, visual/<id> 모델, pose_opt·antialiased run, pose_adjust 가 든 checkpoint, run 결속 없는 LOCAL_METRIC PLY: 각각 exit 2 (기존 render.py 검사 재사용) | 검사가 없으면 미터가 아닌 모델을 미터 자세에 둠 |
| P10-T96 | M4 | 크기 틀림, NaN, > 1 값, 중복 view, 빠진 view 를 돌려주는 주입 렌더러: exit 2; 바른 주입 렌더러: `real_renderer_execution false`, status structural_only | 검증이 없으면 broadcasting·NaN 이 지표로 퍼짐 (§2.6 A6) **[ran]** |
| P10-T97 | M4 | ViewRenderer.render 는 pinhole K 만 받고 왜곡 인자가 없음; radial_coeffs 를 넘기는 변이는 실패; 사진은 축소 전에 왜곡을 폄 | 왜곡을 주려면 with_ut=True 가 필요하고 RENDERER_ASSUMED 가 거부 |
| P10-T98 | M4 | s=1 에서 무늬 있는 합성 평면: stand-in 렌더러는 to_continuous 와 따로 픽셀 j 의 중심을 j+0.5 로 정의한 광선으로 그림; 사진 (OpenCV warp, 정수 중심) 과 렌더 사이 위상상관 이동 ≤ 0.05 px; to_continuous 의 +0.5 를 빼는 변이는 0.5 px 로 실패 | stand-in 이 같은 함수를 쓰면 +0.5 누락을 못 잡음 |
| P10-T99 | M4 | 4030×3024 사진 (8 의 배수 아님): exit 2 | 반올림하면 K 가 조용히 바뀜 |
| P10-T100 | M4 | (주입 pin 표, 임시 TORCH_HOME, 네트워크 없음) (1) 선형층 sha 뒤집음, (2) backbone 없음 (`urllib.request.urlopen`·`torch.hub.download_url_to_file` 을 raise 로 patch, 불리지 않음), (3) 같은 이름의 무작위 backbone, (4) pickle payload backbone (marker 가 생기지 않음), (5) lpips 버전 ≠ 0.1.4: 각각 lpips·lpips_cc 가 사유 하나로 함께 null, psnr/ssim 은 있음, exit 0. (6) 정상 경로 (합성 backbone 을 적은 pin 표) 는 LPIPS 를 계산하고 두 sha 와 resolved path 를 기록. (7) 고정 상수 (TH39) 가 그 literal 값과 같음. (8) 모듈은 실행마다 한 번 만든다. 기존 `eval render --lpips` 의 종료 동작은 시험하지 않는다 (AD-23 에서 미룸) | 지금의 metrics.lpips 면 잘못된 backbone 을 조용히 쓰고 pickle 이 실행됨 (§2.9 A9) **[ran]** |
| P10-T101 | M4 | 렌더 = 사진의 채널별 gain (0.8, 1.1, 0.9) + offset: 원본 PSNR 낮음, psnr_cc ≥ 60 dB, 계수가 넣은 값과 1e-6 안, gain 0.4 는 `cc_gain_out_of_band` | cc 만 (또는 원본만) 저장하면 존재 단언 실패 |
| P10-T102 | M4 | 크기 틀린, 이진 아닌, CP 레코드와 sha 다른 제외 마스크: exit 2 | 검사가 없으면 다른 사진의 마스크가 적용됨 |
| P10-T103 | M4 | datum.basis e57 이면 Matterport 행 `pose_reference true` 와 고정 문장; survey 면 false. `check_camera.same_device_as` 에 든 센서 행은 `same_device_as_check_camera true` 와 고정 주석, 나머지는 false (P10-8) | 표시가 없으면 실패 |
| P10-T104 | M4 | 정합 태그를 8 mm 어긋나게 한 센서: 사진마다 sensor_tag_offset_px > 0, offset > τ_mis 인 사진 수 기록; dataset 이 있는 모든 (사진, 센서) 에 nearest_training_view | 필드가 없으면 실패 |
| P10-T105 | M4 | compare-views `--help` 와 옵션 목록에 렌더러 대체 옵션이 없음 (`docs/PHASE2_CONTRACT.md:118-121` 선례) | `--fake-renderer` 를 더하면 실패 |
| P10-T106 | M4 | (P10-15) minegs 학습 3DGS 센서 둘의 profile 이 다름: exit 2; profile 이 같고 K2 3DGS (imported) 가 하나 더: 받고 models[] 에 `imported {vendor}`, `color_model vendor` 기록 | 면제가 없으면 K2 3DGS 가 언제나 거부되어 P10-9 (b) 를 막음; 일치 규칙이 없으면 profile 이 센서와 섞임 |
| P10-T107 | M4 | check-photos 는 datum 의 pnp_points CSV 만 PnP 기준으로 쓰고 그 sha 를 기록; CP 레코드를 만든 뒤 datum 을 바꾸면 compare-views exit 2; basis survey 에서 대각 하나만 측량한 태그는 모서리 2 개만 대응 | 다른 기준점을 쓰거나 결속이 없으면 실패 |
| P10-T108 | M5 | 따로 만든 fixture: 영상 파일 SOURCE, 4000×2100 스틸, 5504×2752 와 11008×5504 섞임, MakerNote ImageType 2, GPano ProjectionType 'cylindrical', 증거 전혀 없음, 명시 `--hamming 6`, `--pano-source` 없음: 각각 exit 2 | video360 으로 다루면 통과 (2:1 로는 dual-fisheye 를 못 가름) |
| P10-T109 | M5 | 같은 합성 equirect 파노라마를 `--kind video360` (디렉터리) 와 `--kind image360_set` 로: crop 이름마다 sha256 이 같음 | crop 경로를 따로 두면 어긋남 |
| P10-T110 | M5 | image360_set frame set 에 `--source video360` dataset from-sfm: 성공, 파노라마로 묶음; `--source video`: exit 2 | 고치지 않은 `minegs/dataset/from_sfm.py:199` 는 image360_set 을 'video' 로 보냄 |
| P10-T111 | M5 | 변경 전에 쓴 1.0 frameset.json 이 그대로 읽힘 (migration); 1.1 image360_set 레코드가 모든 스틸의 EXIF 시각·원 크기를 나열; 선택에서 빠진 스틸도 selection.decisions 에 있음 | MIGRATIONS 가 없으면 1.0 레코드가 거부됨 |
| P10-T112 | M5 | stand-in SfM 이 한 스틸의 crop 을 모두 등록하지 않음: 그 스틸이 상태 표와 tags.json 의 unregistered_parents 에 나옴 | 조용히 빠지면 실패 |
| P10-T113 | M5 | 순수 함수 테스트: 만든 모든 argv 가 L1–L17 (Phase 9 §15.1, P10-13) 중 하나; argv[0] == sys.executable; 위치 인자 앞에 `--`; `--overwrite` 와 register `--icp-*`·임계값 플래그가 나오지 않음; `;`·`&&`·`$(x)` 가 든 site 경로는 shell=False 의 argv 원소 하나; 목록 밖 명령 (예 `dataset from-sfm`, `train`, `site tag-sheet`, `ingest k2 cloud`) 은 생성자가 없음 | shell=True 나 문자열로 만든 명령이면 실패 |
| P10-T114 | M5 | 합성 site + 레코드: 상태 표의 행·열이 센서 × 단계 (가져오기, SfM, 태그, 정합, 학습, 비교) 이고 결과 보기가 셋 (`sensor_comparison.md` 표, 검사 태그 오차의 chainage 순 분포, 검사 사진 비교 그리드); 레코드 없음 → 없음, 무효 레코드 → 거부, 레코드 없는 디렉터리 → 미완료, 유효 → 완료; 탭을 그리기 전후 site tree 의 바이트가 같음; visual/<id> 항목은 "NOT METRIC" 이고 비교 표에 없음 | 상태를 쓰거나 낡은 캐시를 읽으면 실패 |
| P10-T115 | M5 | 현장 탭의 고정·생성 문자열이 모두 RANKING 을 통과; 시각용 탭은 Phase 9 §5.2 guard 를 그대로 통과 | Phase 9 §5.2 를 현장 탭에 걸면 단위 든 숫자가 거부되고, RANKING 을 빼면 순위어가 통과해 실패 |
| P10-T116 | M5 | `gui --site` 의 server 는 `minegs/viz/viser_guard.py:215` 의 `new_server` 로만: 127.0.0.1 바인딩, 낯선 Origin 거부, share 거부 (PR #33 테스트 재사용) | viser.ViserServer 직접 호출이면 실패 |
| P10-T117 | 공통 | Phase 10 의 모든 쓰기 접두사 (`det_`, `tags_`, `sheet_`, `ref_`, `datum_`, `regchk_`, `k2_`, `k2reg_`, `cmp_`, `cal_`, `cp_`, `vcmp_`; 각 단계 PR 이 자기 접두사를) 마다 이미 있는 (빈 것 포함) 출력 디렉터리로 다시 실행: 출력 id 를 정하는 데 필요한 입력 sha256 만 계산한 뒤, 입력을 해석하거나 계산하기 전에 exit 2; 레코드 바이트·mtime 그대로; 옵션 목록에 `--overwrite` 없음 | .partial + os.replace 면 레코드를 덮어써 바이트가 바뀜 |
| P10-T118 | 공통 | (a) md 구성 파일을 낸 뒤 예외 주입 → 레코드·구성 파일·디렉터리 모두 없음. (b) 구성 파일 뒤 자식 프로세스를 os._exit 로 죽임 → 레코드 없는 디렉터리; 소비자와 GUI 는 "미완료" 로 보고, 같은 id 재실행은 잔여물을 짚어 거부; 도구는 지우지 않음 | 레코드를 마지막에 내지 않으면 일부만 쓴 세트가 완성으로 소비됨 |
| P10-T119 | 공통 | 읽은 뒤 낼 때까지 입력 파일을 고침 (fault hook): exit 2, 아무것도 내지 않음 | 재해시가 없으면 레코드가 더는 없는 파일의 digest 에 묶임 |
| P10-T120 | 공통 | site validate (console 출력), detect, triangulate, tag-sheet, reference-cloud, datum-check, register-check, ingest k2 cloud, ingest k2 register, compare-sensors, calibrate, check-photos, compare-views, eval lpips-weights verify 의 모든 json/csv/md/console 문자열과 PNG 글자가 RANKING 에 걸리지 않음 ('최고의', '우수한', '가장정확한', 'most-accurate', 'best_iphone' 을 잡고); "T1 위치 오차 (m)", "검사 태그 c1 위쪽 모서리", "station 21 위험 구간", "T1 위" 는 통과; 고정 메모에 'best' 를 넣는 변이는 AssertionError | guard 가 없으면 순위어가 나가고, M0 설계 검토에서 버린 `1\s*위` 패턴이면 태그 위치 문자열에서 M3/M4 가 죽음 |
| P10-T121 | 공통 | site.yaml 의 센서 순서를 뒤집으면 md/csv 순서도 뒤집힘; 값으로 행 순서가 바뀌지 않음; md 에 굵게·강조 표시 없음 | 값 정렬 보고서면 순서 단언 실패 |
| P10-T122 | 공통 | 공통 집합에 검사 태그가 0 인 센서 → check_tags null + 사유; 원 JSON 문자열에 NaN/Infinity 토큰 없음 | model_dump(mode='json')+json.dumps 면 NaN 이 쓰임 (§2.5 A5) **[ran]** |
| P10-T123 | 공통 | 모든 Phase 10 레코드에 성숙도·G1/G2 판정 필드가 없고 `contract {document, thresholds_id}` 만 있음; 어떤 출력에도 "G2" 와 "PASS" 가 함께 나오지 않음 | 고정 성숙도 문구를 넣으면 실패 |
| P10-T124 | 공통 | 메타 테스트: 위의 모든 negative 경로가 exit 1 이 아니고 stderr 에 Python traceback 이 없음 (기대 코드는 §7.2 의 표대로 0·2·3·4) | 맨 KeyError/ValueError 경로가 하나라도 있으면 exit 1 로 실패 |

## 10. G1 기준·사람 gate·성숙도

### 10.1 gate 표

지시서 §9 의 gate 표를 이 계약에 맞춰 옮긴다. Phase 10 의 결과는 G1 만으로 "구조 확인" 수준이고, 센서 비교의 결론은
G2 에서 PO 가 낸다 (지시서 §9).

| gate | 누가 | 기준 | 허용 문구 |
|---|---|---|---|
| G1 구조 | CI (각 단계 PR 이 구현한다) | M1–M5 와 `claude/phase3-crop-rig` 의 negative test (§9 의 P10-T1–P10-T116 과 공통 P10-T117–P10-T124, 단계 배정은 §1.5) 와 §10.2 의 합성 gate 가 모두 통과한다. 허용치와 임계값은 M0 값 그대로다 (§5, `thresholds_id = "phase10-m0"`). GPU 를 쓰지 않는다 (S7, §13.3) | "G1: 합성 테스트 통과, 실데이터 미실행" 뿐이다 |
| H1 파일럿 | PO | 10 m 파일럿 자료로 `ingest tags detect`·`ingest tags triangulate --sfm`·`site datum-check` 를 실행하고 (지시서 §4 완료 조건; 셋 다 M1a 이고 파일럿에는 M1a 만 필요하다, §1.5), 센서별 검출 태그 수, `datum-check` 결과, 실패 사유를 `docs/PHASE10_ACCEPTANCE.md` 에 기록한다. 파일럿의 목적은 센서별 태그 검출이다 (지시서 §1). M1b 가 merge 되기 전의 `datum-check` 결과는 빠진 E57 쪽 핀 (E57 tags.json 또는 picked CSV, reference cloud) 에 대한 거부다 (§1.5). reference cloud 의 메모리 요구는 M1b 가 merge 된 뒤 PO 기계에서 `site reference-cloud` 를 처음 돌릴 때 잰다 (AD-32, AC-11) | PO 가 기록한 사실만. 도구·구현 PR·이 문서는 H1 을 PASS 로 적지 않는다 |
| G2 비교 | PO 만 | 70 m 본 촬영으로 `eval compare-sensors`·`eval compare-views` 를 돌리고, 표와 검사 사진 비교 그리드를 검토해 `docs/PHASE10_ACCEPTANCE.md` 에 기록한다 | PO 가 기록한 것만. 도구·구현 PR·이 문서는 G2 를 PASS 로 적지 않는다 (지시서 §2, §9) |

* G1 이 주지 않는 것: 실데이터에서의 태그 검출률, 실제 SfM 자세 잡음, 실제 gsplat RGB 렌더 (M4 의 G1 렌더러는 주입한
  stand-in 이다), WSL2·Windows 에서의 동작, 센서 비교의 결론. G1 을 "validated" 로 쓰지 않는다 (`docs/ROADMAP.md:13-14`).
* G1-M2 는 A7 과 P10-9 뒤에만 쓴다 (§10.2). 그 전까지 M2 의 G1 은 없다.
* H1 은 본 촬영의 태그 배치를 정하는 기록이다. 파일럿에서 센서마다 태그가 검출되는지 확인한 뒤에 본 촬영과 M3·M4 로
  넘어간다 (지시서 §1). M1b 가 merge 되기 전이거나 파일럿 태그가 9 장보다 적으면 `datum-check` 거부가 기대되는 H1
  기록이다 (§1.5, §10.4 AC-2).
* H1·G2 에서 생긴 거부·제외·`undecidable` 은 숫자와 함께 발견으로 기록한다. 그 기록을 이유로 임계값을 바꾸지 않는다
  (§5.2 사전 약속, 지시서 §2).
* 비교 그리드 PNG 는 사람이 보는 G2 자료이고 수치 판정에 쓰지 않는다 (지시서 §7). 실제 gsplat RGB 렌더는 PO 데스크톱이나
  RunPod 에서 사람이 돌리는 ACCEPTANCE 항목이고 G1 이 아니다 (지시서 §7; §10.2 G1-M4 렌더러).
* 어떤 Phase 10 출력에도 "G2" 와 "PASS" 가 함께 나오지 않는다 (P10-T123).

### 10.2 G1 기준 (합성, CPU)

허용 문구는 "G1: 합성 테스트 통과, 실데이터 미실행" 뿐이다. 아래 허용치는 M0 값이고 M1–M5 PR 이 바꾸지 않는다
(지시서 §4 G1). 모든 항목은 CPU 에서 돌고 GPU 가 필요 없다 (S7, §13.3). 근거의 probe 는 저장소 밖 scratch 에서
돌렸다 (§15).

**M1a**
* **G1-M1a-geom** (CPU, numpy 만, 장면은 계약에 고정). 갱도 70×5×4 m. 0.2 m 태그 28 장, `x = linspace(2, 68, 28)`;
  `i % 7 == 3` 은 천장, 나머지는 z ~ U(0.8, 3.0) 로 양쪽 벽 교대. 촬영 넷: Theta video (0.25 m 간격, yaw crop 8 장
  1200², f=600), Theta stills (1.0 m), iPhone 4K (f=2800, 0.25 m, 8 프레임마다 yaw ±45° 교대), E57 face (4096²,
  f=2048, station 2.5 m 마다). 가시성: 변 ≥ 20 px, 입사각 ≤ 70°. 모서리 잡음 N(0, 0.5 px)/축, 정확한 자세, gate 적용.
  통과: 받은 모든 태그의 모서리 오차 ≤ 15 mm, `.ctr` 오차 ≤ 7 mm, 받은 비율 ≥ 0.90 (Theta video·stills·E57),
  ≥ 0.70 (iPhone). 근거: 20 seed 에서 모서리 최대 8.0 mm, `.ctr` 최대 3.4 mm, 받은 비율 100/96/78/96 % (Theta video/
  Theta stills/iPhone/E57) **[ran]** (`probe_g1_register`).
  E57 face 도 정확한 합성 자세로 삼각측량 핵심만 시험한다. `--e57-dataset` 의 자세 출처와 frame 은 M1b 의 P10-T24 가
  본다.
* **G1-M1a-img** (CPU, OpenCV 4.11.0.86 고정). 10 m 구간, 태그 6 장 (양쪽 벽, 천장 하나). Theta crop 1200² 를
  `cv2.warpPerspective` (4× supersampling) 로 그리고 영상 잡음 2 DN, blur 0.7 px, SUBPIX. 정확한 자세. 통과: 같은
  허용치 (모서리 ≤ 15 mm, `.ctr` ≤ 7 mm), 틀린 id 0, 모서리 순서 맞음. 근거: 모서리 최대 4.31 mm (video) / 5.13 mm
  (stills), `.ctr` p95 0.62 / 0.98 mm **[ran]** (C0 감사 A4 `sim_triang`).
* **G1-M1a-px**. P10-T6 (바꾼 뒤 |평균 이동| ≤ 0.1 px). 근거 **[ran]** (`probe_px_convention`).
* **G1-M1a-datum**. 국가 좌표 크기의 합성 offset (~5e5 m), 무작위 방위, 모서리 2 mm/축, E57 `.ctr` 3 mm 의 측량. 통과:
  회전 ≤ 4 mrad, 통제 무게중심에서 이동 ≤ 15 mm, 모든 LOO < 0.10 m, 반사 음성. 잡음이 없으면 모든 태그 점에서 T 가
  1e-6 m 안. 강체 불변: TLS_GLOBAL 로 계산한 센서 검사 오차 = 측량 frame 으로 계산한 값 (1e-6 m 안). 근거: 회전 최대
  1.84 mrad, 무게중심 최대 6.3 mm **[ran]** (`probe_datum`); 강체 불변 9e-11 m **[ran]** (C0 감사 A1 `p3_frames`).
  E57 쪽 tags.json (frame TLS_GLOBAL) 과 ReferenceCloudRecord 는 합성 fixture 다 (생산 명령은 M1b, §1.5).
* **G1-M1a-layout**. P10-T46 의 배치가 적힌 판정을 낸다. 반사 검사 함수 (P10-T57) 는 비평면 통제의 거울상 대응을
  `mirror`, 정상 대응을 `proper` 로 낸다. 근거: 비평면 통제에서 거울상 200/200 검출, 오경보 0; 태그 잡음 20 mm 까지 σ3 ≥
  0.104 m 에서 검출 1.00, 오경보 0.000 **[ran]** (`probe_layout`, `probe_layout_sweep`).
* **G1-M1a-360-real** (Phase 9 V1 의 고정 COLMAP 4.0.4 CPU job 에 기댄다; 별도 CPU job, §14.1). `claude/phase3-crop-rig`
  의 이름 (P10-14 (b)) 으로 만든 합성 30 parent × 8 crop × 400 px 링 세트가 크기 8 의 rig frame 을 만들고, M1a 의 360
  전제가 K 정확히 같음으로 통과한다. 구조 단언이고 정확도 허용치는 없다. 근거: 이름에 따른 rig frame 크기 (1 대 8)
  **[ran]** (C0 감사 A3 `pairs_probe`); 400 crop 에 CPU 5–11 분 **[ran]** (C0 감사 A3 `sfm_probe`).

**M1b**
* **G1-M1b-register** (실제 `register_sfm`, stand-in SfM 산출물, 합성 TLS_GLOBAL reference PLY 와 정합용 부분표본).
  알려진 Sim3 (스케일 [0.2, 5], 무작위 회전, |t| ≤ 150) 로 옮긴 SfM frame 의 삼각측량 `.ctr`. 통제는 양쪽 벽 교대와
  천장이고, 배치 규칙을 통과하며, 통제 ≥ 5 다. 통과: |s/s_true − 1| ≤ 1e-4, 회전 오차 ≤ 0.5 mrad, 모든 검사 태그 오차 ≤
  7 mm, register-check 재유도 ≤ 1e-9 m 이고 모든 통제가 inlier, claim 필드를 그대로 복사. 근거: 스케일 최대 15 ppm, 회전
  최대 0.08 mrad, 검사 최대 3.45 mm, 통제 잔차 최대 1.6 mm **[ran]** (`probe_g1_register`).
* **G1-M1b-mirror**. 비평면 통제 (P10-T56 의 layout A 또는 I) 에 맞춘 거울상 재구성 (y→−y) 을 `site register-check` 가
  거부하고, 맞는 모델은 받는다. 근거: 거울상 0/300, 맞는 모델 300/300 **[ran]** (`probe_mirror_subset`).

**M2**
* **G1-M2** (A7·P10-9 뒤에만 쓴다). 알려진 SE3 의 합성 LAS/PLY 를 태그 잡음 5 mm 에서 G1-M1a-datum 허용치로 되찾는다.
  넣은 5 mm/m 드리프트를 보정 없이 ±0.5 mm/m 안에서 되찾는다. 1 % 스케일 K2 는 거부되지 않고 |s−1| 0.0099 와 함께
  측정된다 (P10-29 (b)). 단위 미상 헤더·비표준 3DGS·frame 없는 출력은 거부된다. 근거: p0.5–p99.5 기울기
  4.83–5.18 mm/m **[ran]** (`probe_drift`); 1 % 스케일의 |s−1| 0.0099 **[ran]** (`p_se3plain`).

**M3**
* **G1-M3 장면**. 합성 70 m 갱도 reference cloud (TLS_GLOBAL), 양쪽 벽·높이 교대 태그 14 장, 통제 8 / 검사 6,
  `distances.csv` 에 비 support (검사-검사) 쌍 ≥ 3, StandInRenderer 표면 (등록된 이름을 쓰는 stand-in; 선례
  `tests/test_depth_render.py:111`, `tests/video_survey.py:224-234`). GPU 없음. metric-native 센서의
  MetricRegistrationRecord 는 M1a 의 공유 SE3 라이브러리 (datum-check) 로 만든다 (M2 코드 없이).
* **G1-M3 S_scale** (metric-native SE3, RANSAC 없음, 균일 1 %). 검사 태그 RMSE 가 fixture 의 잡음 없는 SE3 fit 값의
  ±10 % 안 (probe 중앙값 182 mm, p2.5–p97.5 180–184 mm); 비 support 줄자 평균 상대오차 1.00 % ± 0.05 % (probe 1.000
  [0.991, 1.011] %); 단면 mean signed dr = 반경의 +1 % ± 5 mm. 기대값은 RANSAC 없는 SE3 fit (AD-20) 의 값이고, RANSAC
  에 달린 값은 쓰지 않는다. 같은 장면에서 RANSAC 을 쓰는 `align_correspondences(with_scale=False)` 의 중앙값은 207 mm
  로 다르다. RANSAC 이 0.1 m 안의 부분집합을 고르기 때문이다 **[ran]** (`p_tape2`). 근거: 182 mm 와 1.000 %
  **[ran]** (`p_se3plain`); R=2.5 m 에서 +25 mm **[ran]** (C0 감사 A5 `probe_translation`).
* **G1-M3 S_sim3_scale** (Sim(3), 균일 1 %). 흡수된다. 태그 잡음 2 mm 에서 검사 태그 RMSE ≤ 10 mm (probe 4.5 mm),
  기록된 정합 스케일 0.990 ± 0.001, 비 support 줄자 |평균 상대오차| ≤ 0.05 % (probe −0.001 [−0.017, 0.014] %),
  통제-통제 쌍은 `fit_constrained` 아래. 통제 위 줄자가 독립 검사가 아님을 보인다. 근거 **[ran]** (`p_tape2`).
* **G1-M3 S_rigid** (강체 5 cm, Sim(3) 와 SE3 둘 다). 태그 정합이 흡수한다. 검사 태그 RMSE ≤ 10 mm, 줄자 |평균|
  ≤ 0.05 %, 레코드가 이 흡수를 지시서 G1 항목 ("5 cm 평행이동", 지시서 §6) 의 결과로 적는다 (D16). 근거: 검사
  4.5 mm, 비 support −0.000 % **[ran]** (`p_tape2`).
* **G1-M3 S_local** (Sim(3), 30–45 m 구간만 횡 5 cm, 구간에 검사 태그 ≥ 1, 통제 없음). 구간 안 검사 태그 50 ± 5 mm,
  나머지 ≤ 10 mm; 구간 안 station median|dr| 35 ± 5 mm, p95 |dr| 50 ± 5 mm, 밖 ≤ 5 mm. 근거 **[ran]** (`p_tape`);
  횡 5 cm → median|dr| 34.5 mm, p95 50 mm **[ran]** (C0 감사 A5 `probe_translation`).
* **G1-M3 S_noise** (법선 방향 표면 잡음 σ = 1 cm). 표면 accuracy p50 = 6.7 ± 1.0 mm (반정규 중앙값 0.674σ), 단면
  |mean signed dr| ≤ 2 mm. 근거: 반정규 분포의 중앙값 (산술) **[inferred]**.
* **G1-M3 S_hole** (30–40 m 의 10 m 구멍). 그 센서의 길이 덮음 0.843 ± 0.005, 1 m grid 에서 공통 구간
  [(0,29),(40,70)]; status comparable. 40 m 구멍 변형: 공통 비율 < 0.5 → undecidable, 숫자는 `diagnostic` 아래. 근거
  **[ran]** (C0 감사 A5 `probe_nway`).
* **G1-M3 구조**. reference 행의 단면·표면 역할은 'reference'. P10-1 (a) 에서 Matterport 검사 태그 행은 measured, (b)
  에서는 reference. 센서는 site.yaml 순서. 신뢰구간 블록에 방법·B·block·seed. json/csv/md/console 에 RANKING 없음.
  `check_sensor_comparison` 로 다시 유도됨. write-once 세트 완성 (json 마지막). `repeat_pairs` 와 `capture_time_min`
  이 있음.

**M4**
* **G1-M4 PnP**. 합성 태그 사진 (`cv2.warpPerspective`, C0 감사 A4 `sim_pnp` 방식), 양쪽 벽 태그 8 장, 기준 잡음
  2 mm, 모서리 잡음 0.3 px. 사진마다 |회전 오차| ≤ 기록 공분산의 3σ, |위치 오차| ≤ 3σ. 사진 50 장에서 통과 픽셀 중
  실제 오정렬이 τ_mis 를 넘는 비율 ≤ 5 %. 태그 1 장, 2 장, 한쪽 벽만인 사진은 사유와 함께 제외. PnP 기준점은 datum 의
  `pnp_points` 에서 온다. 근거: 넘는 비율 ≤ 1.6 % **[ran]** (`p_pnp_mask`).
* **G1-M4 알려진 교란**. echo 렌더러 = 사진 + N(0, 0.02): `psnr_masked` 33.98 ± 0.2 dB. 근거: 34.04 dB 대 해석값
  33.98 dB **[ran]** (C0 감사 A6 `metrics_probe`, `renderer_seam`).
* **G1-M4 색**. 넣은 채널별 gain/offset 을 1e-6 안에서 되찾고 `psnr_cc` ≥ 60 dB. 원본과 `*_cc` 가 모두 있다. 근거:
  채널별 affine 보정이 전역 affine 을 정확히 흡수함 (24.2 → 317.8 dB) **[ran]** (C0 감사 A6 `metrics_probe`).
* **G1-M4 마스크**. 덮음 구멍이 있는 numpy classic-EWA splat stand-in. τ_alpha 0.9 와 2 px 깎기에서 구멍 모델의 마스크
  PSNR 이 전체 모델과 0.1 dB 안. 근거: alpha ≥ 0.5 에서 2 px 깎기로 34.02 대 34.03 dB, alpha ≥ 0.9 에서는 깎기 전
  차 1.2 dB 가 1–2 px 깎기에서 사라짐 **[ran]** (C0 감사 A6 `renderer_seam`).
* **G1-M4 분리**. 바이트 사본, EXIF 지운 사본, JPEG q60 사본, EXIF 정체 복제가 각각 거부된다 (exit 3). 0.1 m 떨어진
  다른 노출은 받는다. 레코드의 limits 목록이 crop·비율 변경·공허한 센서를 이름으로 적는다. 근거: 다른 노출의 NCC
  ≤ 0.965 **[ran]** (`p_dhash`).
* **G1-M4 규약**. s = 1 에서 +0.5 정렬 테스트 (P10-T98, 잔여 이동 ≤ 0.05 px); 축소 나눗셈 거부; 카메라 이동 동치
  (`cam_from_model` 로 모델 렌더 대 변환한 모델: 최대 |Δrgb| = 0). 근거: 카메라 이동 동치 **[ran]** (C0 감사 A6
  `renderer_seam`).
* **G1-M4 LPIPS**. P10-T100 의 경우를 CPU 에서 합성 backbone 과 주입 pin 표로, 네트워크 없이 돌린다. 실제 backbone 의
  sha256 측정 (M4 PR merge 전에 PO 기계나 GitHub runner 의 workflow_dispatch job 에서 한 번, §2.9) 은 G1 이 아니다.
* **G1-M4 렌더러**. 모든 G1 실행에서 `real_renderer_execution` 은 false, status 는 `structural_only` 다. 실제 gsplat
  RGB 렌더는 PO 데스크톱 또는 RunPod 의 ACCEPTANCE 항목이고 G1 이 아니다. 합성 renderer 결과를 G2 라고 부르지 않는다
  (`docs/PHASE2_CONTRACT.md:168-178`).

**M5**
* **G1-M5**. 합성 equirect 스틸 → `image360_set` crop 이 `video360` crop 과 바이트 단위로 같다. P10-T108 의 모든 거부가
  일어난다. FrameSetRecord 1.0 migration. `dataset from-sfm` 이 `video360` 으로 보낸다.
* **G1-M5 GUI**. 합성 site.yaml 과 레코드로 기대한 센서 × 단계 상태 표와 결과 보기 셋 (§8.8, P10-T114). 허용
  목록·argv·shell 테스트 (P10-T113). 탭 문자열 전체에 RANKING. server 는 `new_server`
  (`minegs/viz/viser_guard.py:215`) 로만.

**문구**
* 위 모든 항목에 "G1: 합성 테스트 통과, 실데이터 미실행" 만 쓴다. G2 를 PASS 로 쓰지 않는다.

### 10.3 성숙도 표 (M6) 와 실행 환경

* `docs/PHASE10_ACCEPTANCE.md` (M6) 의 성숙도 표는 명령마다 세 칸을 둔다: "합성에서만 확인 (G1, CI)", "실데이터에서 PO
  가 실행 (H1/G2 기록과 날짜)", "미실행". 지시서 §9 의 두 칸에 "미실행" 을 더한 것이다 (**PO 확인**). 실데이터 기록이
  없는 명령에는 "작동한다" 류의 문구를 쓰지 않는다 (지시서 §9).
* 레코드에는 성숙도를 쓰지 않는다. 레코드는 `contract {document, thresholds_id}` 참조만 둔다 (AD-28, P10-T123).
* 표의 행은 아래 명령이다. `ingest tags triangulate` 는 자세 출처 (`--sfm`, `--e57-dataset`) 마다 행을 따로 둔다.

| 성숙도 표의 행 (명령) | 단계 | 레코드 (§6) |
|---|---|---|
| `minegs site validate` | M1a | 쓰지 않음 (SiteRecord 를 읽음, §6.1) |
| `minegs ingest tags detect` | M1a | TagDetectionRecord (§6.2) |
| `minegs ingest tags triangulate --sfm` | M1a | TagSetRecord, CSV (§6.4, §6.5) |
| `minegs ingest tags triangulate --e57-dataset` | M1b | TagSetRecord, CSV (§6.4, §6.5) |
| `minegs site tag-sheet` | M1a | TagSheetRecord (§6.3) |
| `minegs site reference-cloud` | M1b | ReferenceCloudRecord (§6.8) |
| `minegs site datum-check` | M1a | DatumRecord (§6.9) |
| `minegs site register-check` | M1b | TagRegistrationCheckRecord (§6.10) |
| `minegs eval register` (P10-19 의 추가 거부) | M1a | RegistrationRecord 1.0 그대로 |
| `minegs ingest k2 cloud` | M2 | K2ImportRecord (§6.12) |
| `minegs ingest k2 register` | M2 | MetricRegistrationRecord (§6.11) |
| `minegs eval compare-sensors` | M3 | SensorComparisonRecord (§6.14) |
| `minegs site calibrate` | M4 | CalibrationRecord (§6.15) |
| `minegs site check-photos` | M4 | CheckPhotoSetRecord (§6.16) |
| `minegs eval compare-views` | M4 | ViewComparisonRecord (§6.17) |
| `minegs eval lpips-weights verify` | M4 | 쓰지 않음 |
| `minegs ingest video frameset --kind image360_set` | M5 | FrameSetRecord 1.1 (§6.18) |
| `minegs gui --site` | M5 | 쓰지 않음 |

* 실행 기준은 WSL2 Ubuntu 22.04 다 (`docs/GATES.md` §11). native Windows 는 NOT VERIFIED 다 (§11).
* WSL2 `/mnt/<drive>` (drvfs) 에서 `os.link` 의 동작은 확인하지 않았다. write-once 는 `os.link` 가 안 되면
  `open('xb')` 로 대체하고 (AD-14), 레코드의 `publish_method` (`link | exclusive_create`) 가 첫 실행에서 어느 쪽이었는지
  기록한다. 대체가 덮는다는 것은 **[inferred]** 다.

### 10.4 ACCEPTANCE 현장 항목

`docs/PHASE10_ACCEPTANCE.md` 는 M1a (10 m 파일럿 runbook, 지시서 §4 완료 조건), M1b (E57 자세 출처·reference cloud·정합
항목) 와 M6 (현장 runbook 마감, 지시서 §9) 이 쓴다. 아래는 그 문서에 들어갈 PO 용 체크리스트다. 앞은 지시서 §9 의
항목이고, 뒤는 이 계약이 더하거나 바꾸는 항목 (AC-1–AC-11) 이다.

**지시서 §9 항목.** 지시서 문장 그대로다. 이 계약이 바꾸거나 보탠 곳은 "→" 뒤에 적었다.
1. 태그 id 가 서로 다르고 family 를 확인했다 (예: tag36h11). 같은 id 를 두 장 붙이지 않았다. → M1a 는 tag36h11 만
   받는다 (P10-4; 다른 family 는 계약 개정이나 S4). 인쇄는 AC-3.
2. 태그 크기와 촬영 거리: 사진 속 테두리 한 변이 약 30 px 이상. Theta 는 20 cm 태그를 4–5 m, 15 cm 태그를 3 m 안에서
   지나간다. → 그대로다. 검출 하한은 20 px 이고 30 px 는 권장이다 (TH5).
3. 투광등이 태그에 정반사하지 않는다 (승화전사 광택판). 태그는 단단히 고정해 네 센서 촬영 내내 움직이지 않는다.
4. 70 m 에 5–8 m 간격으로 12–14 장. 양쪽 벽에 번갈아, 높이를 바꿔, 몇 장은 천장·바닥 가까이. → 통제 배치는 비평면
   규칙을 통과해야 한다 (D4, TH15). 통제 수는 AC-1, 검사 사진 구간의 사진 태그는 AC-6 이 더한다.
5. 통제·검사 태그 분할을 비교 실행 전에 `site.yaml` 에 적었다. → 통제 ≥ 5 (지시서 P10-5 의 "통제 ≥ 4" 에서 바뀜,
   D5), 검사 ≥ 4, 덮음 ≥ 0.80 (P10-5, TH15). 사진 태그는 `split.photo` 에 적는다 (P10-20).
6. 토탈스테이션으로 태그 모서리를 쟀다 (최소 대각 두 점, `tag-sheet` 번호 기준). 없으면 P10-1 (b). → 대각 하나 (두 점)
   는 최소로 남는다. 정합·datum·검사의 점은 대각 중점 `.ctr` 이고 모서리는 진단·PnP 용이다 (AD-4, D3). 두 대각을
   권한다 (AC-4). 대각 길이·중점 검사는 TH13 이다.
7. 태그 사이 줄자 거리 여러 개를 `distances.csv` 에 적었다 (예: 인접 태그쌍, 대각 쌍). → 검사-검사 쌍 ≥ 3 을 더한다
   (AC-5, D15).
8. 검사 사진 20 장 이상, 70 m 에 고루, 장마다 태그 4 장 이상. 초점·노출 고정. 같은 설정으로 체커보드 보정 사진도
   찍었다. → "장마다 태그 4 장 이상" 은 사진 태그와 사진마다 서로 다른 태그 ≥ 3·비평면 PnP 로 바뀐다 (AD-22, P10-20,
   D19, AC-6). "20 장 이상" 은 촬영 수이고 판단 하한은 사용 ≥ 12 와 10 m 구간 ≥ 60 % 다 (D20, TH34). 보정 gate 는
   TH37 (AD-29), 사진 형식은 P10-24 다.
9. 조명은 고정 투광등. 네 센서 촬영 내내 배치를 바꾸지 않았다.
10. 센서별 설정을 기록했다: Theta (영상 해상도·스틸 간격), iPhone (4K, AE/AF 고정, HDR 끔), Matterport (스캔 간격
    2–3 m), K2 (내보내기 형식). → Theta 스틸 원본 JPEG, iPhone 손떨림 보정 끔, 360 SfM 의 intrinsics 고정을 더한다
    (AC-7).
11. 촬영 시간을 센서별로 재었다 (비교 표의 실용 지표). → `site.yaml` 의 `capture_time_min` 에 적는다 (AC-8).
12. 한 센서는 반복 촬영을 한 번 더 했다 (같은 센서 안의 흔들림 추정). → `site.yaml` 의 `repeat_of` 로 적는다 (AC-8).

**지시서의 다른 절이 ACCEPTANCE 에 두라고 한 항목.**
* M1 완료 조건 (지시서 §4 의 이름): `ingest tags detect`·`ingest tags triangulate`·`site datum-check` 를 PO 가 10 m
  파일럿 자료로 실행할 runbook 항목. M1a 가 쓰고, 파일럿에는 M1a 만 필요하다 (§1.5). 파일럿의 센서별 검출 태그 수는 PO
  가 기록한다 (지시서 §4; H1, §10.1).
* Theta 360 스틸의 촬영 간격 권고 1–2 m. COLMAP 이 등록하지 못한 스틸은 기록에 남는다 (지시서 §8).
* 실제 gsplat RGB 렌더 (M4) 는 PO 데스크톱 또는 RunPod 에서 사람이 돌리는 항목이다 (지시서 §7).

**이 계약이 더하거나 바꾸는 항목** (M1a·M1b runbook 과 M6).
* **AC-1** 통제 6–7 장 (하나가 빠져도 5 장). 양쪽 벽·높이·천장을 섞는다. 검사 ≥ 4 장 (P10-5, D5).
* **AC-2** 10 m 파일럿에서 `site datum-check` 의 통과 경로를 보려면 E57 쪽 입력 (M1b 의 E57 tags.json, 또는 M1b 의
  reference cloud 에서 사람이 찍은 picked CSV) 과 ReferenceCloudRecord (M1b), 그리고 태그 9 장 이상 (통제 5, 검사 4,
  비평면) 이 필요하다. M1a 만 있는 파일럿이나 태그가 그보다 적은 파일럿에서는 `datum-check` 거부가 기대되는 H1 기록이다
  (§1.5, §13.4).
* **AC-3** 태그는 `site tag-sheet` 로 인쇄한다 (번호 기준, P10-3). AprilRobotics 공식 PNG 는 OpenCV 그림을 180° 돌린
  것이므로 번호 기준으로 쓰지 않는다 (P10-3). id 186·314·487·548 은 인쇄하지 않는다. 이 넷은 거울상 코드가 자기
  코드에서 Hamming 4 라서 오류 수정의 여유가 1 비트뿐이다 (AD-16) **[ran]** (`mirror_ids`).
* **AC-4** 측량은 태그마다 두 대각 (네 모서리) 을 권하고, 검사·사진 태그는 네 모서리를 모두 재라고 권한다 (PnP
  기준점, AD-22). 대각 하나만 재면 모서리 20 mm 오류가 중심을 10 mm 치우치게 남길 수 있다 (AD-31) **[ran]**
  (`p_diag`). 축 순서 (ENU/NEU) 와 좌표 종류 (지상 좌표, 또는 투영 grid 와 축척계수 k) 를 `site.yaml` 에 기본값 없이
  적는다 (P10-2).
* **AC-5** 줄자는 검사-검사 쌍을 3 개 이상 잰다. 인접 쌍만 재고 통제·검사를 교대로 두면 비 support 쌍이 0 개라서
  Sim(3) 센서의 독립 줄자 통계가 null 이다 (AD-19, TH27, D15). 줄자는 정규 점 id 사이의 직선 거리이고, `.ctr` 에 십자
  인쇄를 권한다 (AD-19).
* **AC-6** 검사 사진 구간의 양쪽 벽에 사진 태그를 약 1.5 m 마다 두어 사진당 양쪽 벽 6–8 장이 보이게 한다 (P10-20,
  AD-22). 검사 사진은 20 장 이상 찍는다 (판단 하한은 사용 ≥ 12, TH34). P10-1 (b) 의 E57 기준 (약 5 mm) 으로는 τ_mis 를
  통과하는 사진이 거의 없어 M4 가 `undecidable` 로 끝날 것으로 예상된다 (P10-20) **[ran]** (`p_pnp_mask`).
* **AC-7** Theta 스틸은 카메라 원본 JPEG 를 쓴다 (투영 증거, P10-23). iPhone 은 4K, AE/AF 고정, HDR 끔, 전자식 손떨림
  보정 끔. 손떨림 보정은 PINHOLE SfM 모델에서 프레임마다 기하를 바꾼다 **[inferred]** (측정하지 않았다). Theta 360 의
  SfM 은 intrinsics 를 고정해 (`--fix-intrinsics`; CLI 기본은 `False`, `minegs/cli/ingest.py:606`) M1a 의 360 전제의 K
  일치 (TH7) 를 통과하게 한다 (§14.1).
* **AC-8** 촬영 시간을 센서마다 재서 `site.yaml` 의 `sensors[].capture_time_min` 에 적는다 (없으면 비교 표에 "기록
  없음"). 한 센서는 반복 촬영해 `repeat_of` 로 적는다 (AD-28).
* **AC-9** M1b 가 E57 경로를 고정하기 전에 PO 가 실제 Matterport E57 에 `ingest e57 inventory`·`ingest e57 pano-map` 을
  돌려, sweep 마다 pinhole face 6 장과 Image2D 자세가 있는지 확인한다. 없으면 E57 쪽은 picked_by_human 이다. SOURCE
  좌표가 4096 m 를 넘으면 PO 가 P10-28 (b) 를 정한다 (§13.4).
* **AC-10** LPIPS backbone (`alexnet-owt-7be5be79.pth`) 의 전체 sha256 을 M4 PR 이 merge 되기 전에 PO 기계에서 한 번
  실행해 잰다. P10-16 은 GitHub runner 에서 재는 것도 받는다. 지금 값은 **[web]** (공개 페이지) 뿐이다 (TH39). 재기
  전에는 LPIPS 가 `lpips_backbone_absent` 로 생략되고, 잰 값이 고정값과 다르면 M4 는 멈추고 보고한다 (계약 개정 필요,
  P10-16, §2.9).
* **AC-11** reference cloud 의 메모리 요구를 M1b 가 merge 된 뒤 PO 기계에서 `site reference-cloud` 를 처음 돌릴 때 잰다
  (AD-32; 파일럿 H1 에는 M1a 만 필요하다). Matterport E57 은 약 1e8 점일 수 있고, float64 xyz 만 점당 24 B 라서 1e8
  점이면 2.4 GB 에 KD-tree 가 더해진다 **[inferred]**.

ACCEPTANCE 기록에도 지시서 §2 가 그대로 적용된다. 측량 좌표와 현장 자료는 commit 하지 않고, 예시에도 실좌표를 쓰지
않는다.

## 11. 문구와 claim 경계

도구는 숫자와 그 불확실성을 내고, 어느 센서가 낫다는 판정은 사람이 한다 (지시서 §0). 이 절은 Phase 10 의 출력·레코드·
문서가 쓸 수 있는 말의 경계를 모은다.

**쓸 수 있는 것.** 숫자 (단위 포함), 신뢰구간과 그 방법, 표본 수 n, 잰 영역 (공통 영역·센서별 영역, chainage 구간),
사유 코드, `status` (`comparable | undecidable`; 주입 렌더러의 view 레코드는 `structural_only`) 뿐이다 (지시서 §2,
AD-28). `undecidable` 레코드의 숫자는 모두 `diagnostic` 아래에 있다. 리포트 (md·csv) 는 센서를 `site.yaml` 순서로
나열하고 값으로 정렬하거나 강조하지 않는다 (지시서 §6, P10-T121). reference 로 쓴 센서의 행에는 "reference" 라고
적는다 (지시서 §6). `repeat_pairs` 는 해석 문구 없이 숫자만 적는다 (AD-28). site.yaml 의 자유 문장은
md/csv/console/PNG 에 그리지 않는 verbatim 블록에만 들어간다.

**순위 문구.** `wording.RANKING` 과 `ranking_violations()` (패턴은 AD-25 §3.25, P10-22) 가 모든 Phase 10 출력 (json,
csv, md, console, grid PNG 글자), M5 현장 탭, 사용자 id (`sensor_id`·`site_id`) 를 막는다 (P10-T120). Phase 8 의
`FORBIDDEN` (`minegs/viz/wording.py:16-20`) 은 바꾸지 않는다 (D18). 이 문서에서 순위어는 금지 문장, RANKING 패턴,
테스트 입력을 옮길 때만 나온다.

**레코드와 성숙도.** 레코드에는 성숙도 문구와 G1/G2 판정 필드가 없고 `contract {document: "docs/PHASE10_CONTRACT.md",
thresholds_id: "phase10-m0"}` 참조만 있다 (AD-28, P10-T123). 주입한 렌더러로 만든 view 레코드는 `structural_only` 로
상한이 걸린다. 성숙도는 M6 의 성숙도 표가 명령마다 적는다 (§10.3).

**claim.**
* `psnr_cc`·`ssim_cc`·`lpips_cc` 는 사진별 affine 색 보정 뒤의 값이다. render quality 가 아니고 Claim.RENDER_QUALITY
  (`minegs/eval/protocol.py:41-42`) 도 아니며, held-out 품질로 부르지 않고, 언제나 원본 옆에 둔다 (P10-7, D21;
  `docs/PHASE4_CONTRACT.md:133-134`).
* Phase 10 비교는 protocol Claim 을 내지 않는다. 정합의 claim_allowed 를 요구하지 않고, claim_allowed 와
  claim_refusals 는 출처로 그대로 복사한다 (P10-17 (a), AD-17).
* G1 의 허용 문구는 "G1: 합성 테스트 통과, 실데이터 미실행" 뿐이다 (§10.2). implemented 를 validated 로 쓰지 않는다
  (`docs/ROADMAP.md:13-14`). G2 와 사람 gate 는 PASS 로 적지 않는다 (지시서 §2, P10-T123).
* 비교 그리드 PNG 는 사람이 보는 자료이고 수치 판정에 쓰지 않는다 (지시서 §7). grid PNG 는 센서 id 와 숫자만 그린다
  (AD-25).

**입력 경계.** Phase 9 시각용 결과 (`visual/<id>/`) 는 비교에 들어가지 않는다 (지시서 §2). 자신이나 조상 디렉터리에
`visual.json`·`visual_export.json`·`export.json` 이 있는 입력 경로는 Phase 10 입력 자리에서 거부된다 (AD-26). 현장 탭은
시각용 항목에 "NOT METRIC" 표시를 단다 (지시서 §8).

**환경과 센서 이름.** native Windows 는 NOT VERIFIED 다 (§10.3). "works on Windows" 는 native Windows 실행 기록이
생길 때까지, "Theta supported" 는 PO 의 실제 Theta 파일 기록 전까지 어느 문서에도 쓰지 않는다 (Phase 9 규칙,
`docs/PHASE9_CONTRACT.md:1617`, `:1754-1755`). 이 계약에서 Theta 는 센서와 입력 경로의 이름일 뿐이다.

## 12. 구현 기록 (구현 단계에서 채운다)

이 절은 구현 기록이고 freeze 범위 밖이다. 각 단계 PR 이 자기 몫을 채운다.

### 12.1 checkpoint

(`claude/phase3-crop-rig` 와 M1–M6 의 각 PR 이 채운다. §1.5 의 단계마다 실제 commit, 테스트, 같은 PR 의 문서를 적는다.)

| checkpoint | 내용 | 테스트 | 같은 PR 의 문서 |
|---|---|---|---|
| crop-rig (`claude/phase3-crop-rig`, PO 결정 2026-12-17) | P10-14 (b). `cut_ring_crops` 의 crop 이름 `<view>/<view>_<stem>.png` (`minegs/ingest/video/build.py:287`). `rig_config_from_crops` (`minegs/ingest/video/rig.py:90`) 와 legacy `rig_config_json` 의 기본값 (`rig.py:34`) 의 `image_prefix` `<view>/<view>_`. `rig_config_from_crops` 의 옛 이름 거부와, 그 거부를 출력 디렉터리를 건드리기 전에 내는 `run_sfm` 의 호출 (`minegs/ingest/video/sfm/run.py:103` 뒤) 과 `ingest video sfm --dry-run` 의 호출 (`minegs/cli/ingest.py:635` 뒤) (§12.2 1). docstring·주석 (`build.py:269-271`, `:282-286`, `rig.py:31-32`, `:62-69`, `minegs/ingest/common/equirect.py:1-6`). 이름 있는 테스트 변경 둘 (`tests/video_survey.py:186-188`, `tests/test_phase3_gate.py:433`) | P10-T21 (§12.3): 새 `tests/test_phase3_crop_rig.py` 의 다섯과 다시 쓴 T3 | Phase 3 §17.8, Phase 9 §12.7, 이 §12 |
| V1 후속 1 (`claude/phase10-v1fu-select`, PO 결정 2026-12-20 P10-33, PO 확인 답 2026-12-22 Q48 (b)·관찰 답 2) | P10-33 을 Q48 (b) 로 (§12.2 의 "V1 후속 1"). 10 fps 표본 decoder (`minegs/ingest/video/frames.py` 의 `sample_command`·`iter_samples`·`open_samples`), 창 선택기 (`minegs/ingest/video/dedup_blur.py` 의 `select_by_interval`), FrameSetRecord 1.1 과 재도출 (`minegs/ingest/video/models.py` 의 `_check_window_choice`, MIGRATIONS 1.0→1.1), Phase 3 resolver 와 창 방식의 build (`minegs/ingest/video/build.py` 의 `resolve_selection`·`extract_select_interval`), `ingest video frameset --interval-s`, e2e 의 `Phase3Inputs.interval_s` 와 지문, visual run 의 kind video `--fps` 거부와 재개 비교 (`minegs/visual/run.py`), `--fps` 도움말 (`minegs/cli/visual.py`). video360 영상 파일의 투영 증거 거부 (`build_frameset`) 와 그 판독기의 이동 (`minegs/ingest/common/projection_evidence.py`, `minegs/visual/theta.py` 는 재수출). S6 의 이름 있는 테스트 변경 (Phase 9 §12.9) | T39–T55 (`tests/test_phase3_interval_select.py`, `tests/test_phase3_video360_evidence.py`; Phase 3 §17.10–§17.11), V-T64–V-T69 (`tests/test_visual_run.py`, `tests/test_visual_run_tools.py`, `tests/test_visual_theta.py`), V-T70–V-T75 (`tests/test_visual_real_select.py`, visual_real; Phase 9 §12.9) | Phase 3 §17.10·§17.11, Phase 9 §12.9, 이 §12 와 §13.8, `docs/ROADMAP.md:36`·`:1219`, `docs/PHASE3_ACCEPTANCE.md` 의 A1 메모 |
| M1a (`claude/phase10-m1a`, PO 결정 2026-12-17·2026-12-20, PO 확인 답 2026-12-22) | §1.5 의 M1a 행 (`:187`) 과 §13.6 단계 PR 표의 1′ (`:3538`). 명령: `minegs site validate`, `minegs ingest tags detect`, `minegs ingest tags triangulate --sfm`, `minegs site tag-sheet`, `minegs site datum-check`, `minegs eval register` 의 P10-19 거부. 새 코드: `minegs/core/publish.py` (AD-14 의 `publish_once`·`publish_set`), `minegs/site/` (`ids`·`guard`·`paths`·`records`·`csvio`·`load`·`validate`·`fit`·`consume`·`datum`), `minegs/tags/` (`cv2gate`·`idlist`·`detector`·`detect`·`sheet`·`colmap_text`·`rig360`·`triangulate`·`tagset`), `minegs/eval/register/target_frame.py`, CLI `minegs/cli/site.py`·`minegs/cli/tags.py` (`minegs/cli/main.py` 와 `minegs/cli/ingest.py` 에는 등록 줄만). 바꾼 곳: `minegs/viz/wording.py` (157 행 뒤에 `RANKING`·`ranking_violations()`, P10-22), `minegs/eval/register/run.py` (`load_targets_csv` 앞의 호출 둘), `minegs/cli/eval_cmd.py` (`--targets`·`--targets-tls` 도움말), heavy profile 넷의 `ply_steps` (RD29), `pyproject.toml` (`tags` extra, `all`, marker), `.github/workflows/ci.yml` (core job 설치 줄, 새 job `m1a-360-real`), `tests/conftest.py` (끝에 hook 추가) | §12.3 의 M1a 표: `tests/test_phase10_*.py` 열다섯 (`tests/phase10_scene.py` 는 도우미), `tests/test_phase4_trainer.py` 에 더한 P10-T129 함수 하나 | Phase 3 §17.12, Phase 8 §12.9, 이 §12, `docs/PHASE10_ACCEPTANCE.md` (새 파일), `docs/ROADMAP.md:36` 과 §6 의 행 |
| M2 (`claude/phase10-m2`, PO 결정 2026-12-25 P10-39, PO 답 2026-12-26) | §13.9 단계 PR 표의 2 (`:6040`). 감사 문서 `docs/PHASE10_K2_AUDIT.md` (A7, 첫 작업 commit). 명령: `minegs ingest k2 cloud`, `minegs ingest k2 register`. 새 코드: `minegs/site/k2_records.py` (K2ImportRecord 1.0, MetricRegistrationRecord 1.0), `minegs/site/k2_las.py` (판독), `minegs/site/k2_cloud.py` (가져오기), `minegs/site/k2_register.py` (정합), CLI `minegs/cli/k2.py` (`minegs/cli/ingest.py` 에는 등록 두 줄만). 바꾼 곳: `minegs/core/publish.py` (조각으로 쓰는 구성 파일 `MemberStream`), `minegs/site/load.py`·`minegs/site/validate.py` (SiteRecord 1.1, K2 핀), `minegs/cli/site.py` (`site validate` 도움말의 exit 3), `pyproject.toml` (`k2` extra, `all`), `.github/workflows/ci.yml` (설치 줄 둘, step 이름 하나, 주석 한 줄) | §12.3 의 M2 표: 새 `tests/test_phase10_publish_stream.py`·`tests/test_phase10_k2_cloud.py`·`tests/test_phase10_site_11.py`·`tests/test_phase10_k2_register.py` (`tests/phase10_k2.py` 는 도우미), 이름 있는 테스트 변경 하나 (`tests/test_phase10_site.py`) | `docs/PHASE10_K2_AUDIT.md` (새 파일), Phase 8 §12.10, `docs/ARCHITECTURE.md` §14, 이 §12, `docs/PHASE10_ACCEPTANCE.md` (새 §8, §2 의 AC-21, K2 의 두 줄), `docs/ROADMAP.md:36` 과 §6 의 행 |

실제 commit: crop-rig 는 commit 둘이다. "Phase 3: bind 360 crops of one panorama into one COLMAP rig frame (P10-14 b)"
(base `cc1c2f0`) 와 그 위의 리뷰 반영 "Phase 3 crop-rig review: refuse old crop names before --overwrite and in
--dry-run" 이다. 이 §12 의 줄 번호도 머리말의 인용 규칙대로 base `441b2f0` 기준이다. `minegs/` 와 `tests/` 는
`441b2f0` 과 `cc1c2f0` 사이에 바뀌지 않았다 (`git diff 441b2f0 cc1c2f0 -- minegs tests .github` 가 비어 있다) **[ran]**.
이 PR 이 더한 코드는 함수 이름으로 적는다.

**V1 후속 1.** 실제 commit: base `b8814fe` 위의 PR #41 의 commit `86cb70d` (작업 commit 여덟을 합친 것) 와 그 CI 기록
commit 이다. V1 후속 1 의 글 (이 §12 의 "V1 후속 1" 몫, §13.8, Phase 3 §17.10–§17.11, Phase 9 §12.9) 은 문서 줄을 base
`b8814fe` 로 인용하고, 이 PR 이 더한 코드는 함수 이름으로 적는다. 코드와 테스트는 `aff7e5f` 와 `b8814fe` 에서 같다
(`git diff --stat aff7e5f b8814fe -- minegs tests .github pyproject.toml` 이 비어 있다) **[ran]**.

**M1a.** 실제 commit: base `b8814fe` 위의 PR #42 의 `0b707c2` (작업 commit 열을 합친 것), `f6f1f69` (CI 의 help 테스트
고침, §12.5), `3d0fe1b` (CI 기록) 와, V1 후속 1 (#41, main `5db13e0`) 을 합친 merge commit 이다. merge 에서 충돌은 문서
셋 (이 문서, Phase 3 계약, ROADMAP) 뿐이었고 코드와 테스트에는 없었다. M1a 의 글은 문서 줄을 base `b8814fe` 로 인용하고
(§13.6 안의 `:N` 은 base `aff7e5f`, §14.1·§14.3 의 M0 행은 base `441b2f0` 이다), 이 PR 이 더한 코드는 파일과 함수
이름으로 적는다. base 의 코드 줄은 base `b8814fe` 의 줄이다.

**M2.** base 는 `e3acd74` (#43 의 merge) 다. 작업 commit 은 하나로 합쳐 올리고, 그 번호는 PR 본문에 적는다. M2 의 글 (이
§12 의 "M2" 몫, Phase 8 §12.10, ARCHITECTURE §14 의 항목, `docs/PHASE10_K2_AUDIT.md`, ACCEPTANCE 의 M2 몫) 은 문서 줄을
base `e3acd74` 로 인용한다. 그 안에서 §13.9 를 인용할 때도 `e3acd74` 의 줄이다 (§13.9 자신의 `:N` 은 base `13d5a63`
이다). 이 PR 이 더한 코드는 파일과 함수 이름으로 적는다. 코드, 테스트, `pyproject.toml`, `ci.yml` 은 `13d5a63` 과
`e3acd74` 에서 같다 (`git diff --stat 13d5a63 e3acd74 -- minegs tests .github pyproject.toml` 이 비어 있다) **[ran]**.

### 12.2 구현하며 정한 것

(각 단계 PR 이 채운다. 계약이 단계로 넘긴 것, 예: `all` extra 의 `tags` (M1a), laspy 상한과 CI job 이름 (M2).)

**crop-rig (P10-14).**
1. **옛 이름 frame set 은 SfM 때 거부한다.** P10-14 앞에 쓴 360 frame set 의 crop 은 `<view>/<stem>_<view>.png` 이고,
   새 `image_prefix` `<view>/<view>_` 는 그 이미지 어느 것에도 맞지 않는다. 그대로 COLMAP 에 넘기면 rig 의 camera 가
   이미지를 하나도 갖지 못하고, COLMAP 4.0.4 의 `rig_configurator` 가 "At least one image must exist for each camera in
   the rig" 로 abort 한다 (4.0.4 소스 `src/colmap/scene/rig.cc:384-385` **[read]**; 실행은 §12.5 **[ran]**). 그래서
   `rig_config_from_crops` 가 crop 마다 이름이 `f"{crop.view}/{crop.view}_"` 로 시작하는지 보고, 아니면 ContractError 를
   낸다. 메시지는 crop 이름, view, 기대한 prefix 를 짚고, 그래서 rig 의 prefix 가 그 crop 을 같은 파노라마의 다른 crop
   과 묶을 수 없다고 말한다. 이어서 P10-14 앞에 쓴 frame set 은 crop 을 `<view>/<stem>_<view>.png` 로 이름 지었고
   `minegs ingest video frameset` 으로 다시 만들어야 한다고 말한다. 이 frame set 이 P10-14 앞에 쓰였다고 단정하지 않는
   것은 새 이름 사이에 섞인 이름 하나도 같은 메시지로 거부하기 때문이다 (아래). 거부는 frame set 레코드만으로 정해진다.
   그래서 `run_sfm` 은 `check_frameset` 바로 뒤 (`minegs/ingest/video/sfm/run.py:103` 뒤), 출력 디렉터리를 보기 전에
   `rig_config_from_crops` 를 한 번 부른다. `--overwrite` 가 이전 재구성 (예: P10-14 앞에 옛 이름 frame set 으로 만든
   것. `dataset from-sfm` 은 그것을 아직 읽는다) 을 지운 뒤에 거부하지 않게 하려는 것이다. backend 는 돌지 않고 출력
   디렉터리는 만들어지지도 바뀌지도 않는다. rig config 파일은 그 뒤 backend 앞에서 같은 함수로 다시 만들어 쓴다
   (`run.py:142-145`). CLI `ingest video sfm` 은 exit 2 다. `--dry-run` 도 명령을 보이기 전에 같은 함수를 불러 같은
   거부를 낸다 (`minegs/cli/ingest.py:635` 뒤). 실제 실행이 거부할 frame set 에 명령을 보이지 않게 하려는 것이다.
   `check_frameset` 에는 넣지 않았다. `dataset from-sfm` 이 `check_frameset` 으로 frame set 을 읽으므로
   (`minegs/dataset/from_sfm.py:181-182`) 거기 넣으면 이미 만든 SfM 위의 dataset 빌드까지 막는다. 검사는 view 마다
   하나가 아니라 crop 마다 한다. 그래서 새 이름 사이에 섞인 옛 이름 하나도 그 이름으로 짚힌다 (P10-T21). P10-14 에서 나오는 규칙이라 해석 표시를 붙이지 않는다 (머리말의 해석 표시).
2. **legacy `rig_config_json` 의 기본 prefix 도 바꿨다.** 손으로 돌리는 COLMAP 용 `minegs ingest video rig`
   (`minegs/cli/ingest.py:576-596`) 가 쓰는 값이다. 옛 기본값 `<view>/` 로는 새 이름의 crop 이 다시 크기 1 frame 이
   된다 (나머지 이름에 view 가 남는다). `test_colmap_binds_one_frame_per_kept_panorama` 가 이것을 본다. 남긴 파노라마
   4 장 × view 4 의 새 이름에 COLMAP 규칙을 적용하면 새 prefix 는 크기 4 인 frame 4 개이고, 옛 prefix 는 크기 1 인
   frame 16 개다 (옛 이름에 옛 prefix 도 같다) **[ran]** (아래 4 의 `colmap_frames`). 기본값을 옛 값으로 되돌리는 변이는
   `test_both_rig_builders_use_the_view_prefix` 가 잡는다 (§12.3).
3. **T3 은 거부된 프레임이 있는 frame set 도 검사한다.** gate 의 선별 (blur 1.0, hamming 2) 은 파노라마 12 장을 모두
   남긴다 **[ran]** (gate fixture 의 `selection.decisions` 를 읽은 scratch 테스트). 그래서 옛 T3 의 `rsplit` 반복은 이름
   변경 전에도 한 번도 돌지 않았다. 다시 쓴 T3 은 gate frame set 에 더해, gate 의 파노라마 넷째를 한 번 되풀이한 13 장을
   gate 와 같은 설정 (`phase3_config` 의 ring·convention·nadir·blur·hamming) 으로 `build_frameset` 에 넣는다. 선별은
   되풀이한 `v_000005.png` 를 거부한다. T3 은 두 frame set 에서 이미지마다 crop 레코드가 있는지, 그 `parent_frame` 이
   거부된 프레임이 아닌지, 쓰인 parent 가 남긴 프레임과 같은지, 이미지 이름이 그 레코드의 view 와 parent 에서 나온
   이름인지를 본다. 이름 단언은 레코드와 이름의 일치를 보는 것이고, 이름에서 parent 를 해석하지 않는다.
4. **COLMAP 없는 frame 묶음 검사.** `tests/test_phase3_crop_rig.py` 의 `colmap_frames` 는 COLMAP 4 의 `ApplyRigConfig`
   (`colmap:src/colmap/scene/rig.cc:339-352`, 4.0.4 에서도 같다 **[read]**) 를 그대로 옮긴 것이다. rig config 마다 frame
   표를 따로 둔다 (`:345`). 이미지는 자기 이름을 시작하는 `image_prefix` 의 camera 마다 속하고, frame 이름은 그 prefix
   가 마지막으로 나온 곳 뒤의 나머지다. 나머지가 같은 이미지가 한 frame 이다. 빈 prefix 는 어느 이미지도 시작하지
   않는다 (`StringStartsWith`, `colmap:src/colmap/util/string.cc:239-242`; 나머지는 `StringGetAfter` 의 `rfind`,
   `:219-229`; 4.0.4 에서는 `:257-260`, `:237-247` **[read]**). 어느 camera 에도 맞지 않은 이미지는 크기 1 인 frame 이다
   (`rig.cc:423-442`). `build_frameset` 이 쓰는 이름에서는 나머지가 `<stem>.png` 이고 `/` 가 없어 prefix 가 다시 나올
   수 없으므로, 첫 commit 의 단순한 규칙 (prefix 길이만큼 떼기, rig 를 가리지 않는 frame 표, 맞지 않은 이미지는 버림)
   과 결과가 같다. 리뷰가 그 차이를 짚어 COLMAP 과 같게 고쳤다. 입력은 `run_sfm` 이 backend 에 넘기는 rig config
   파일과 이미지 목록이고, backend 자리의 executor 안에서 읽는다. 실제 COLMAP 의 frame 크기는 §12.5 의 scratch probe 와
   M1a 의 G1-M1a-360-real 이 본다.

**V1 후속 1 (P10-33, Q48 (b); video360 투영 증거).** PO 의 2026-12-22 답 (§13.8) 은 Q48 을 (b) 로 정했고, 관찰 답 3 으로
Q42 도 (b) 다. 나머지 Q1–Q51 은 기본값이다. 아래는 그 답으로 §13.6 의 P10-33 ①–⑫ 와 관찰 답 2 의 거부를 구현하며 정한
것이다. V1 후속 1 의 글은 문서 줄을 base `b8814fe` 로 인용하고 (§13.6 안의 `:N` 은 `aff7e5f`), 이 PR 이 더한 코드는 함수
이름으로 적는다. 코드와 테스트는 `aff7e5f` 와 `b8814fe` 에서 같으므로
(`git diff --stat aff7e5f b8814fe -- minegs tests .github pyproject.toml` 이 비어 있다) **[ran]** §13.6 이 인용한 코드
줄은 base 에서도 그 줄이다. "계획 단계의 scratch" 는 이 PR 의 설계 전에 base 트리의 사본에서 돌린 probe 다 (commit 하지
않음).
1. **후보는 고정 10 fps 표본이다 (Q48 (b)).** 지금의 ffmpeg `fps=` 필터 (`minegs/ingest/video/frames.py:21`) 로
   `sample_command` 가 `-vf fps=10.0[,scale=W:-2] -pix_fmt rgb24 -f image2pipe -c:v ppm pipe:1` 를 만들고,
   `iter_samples` 가 그 pipe 를 읽어 메모리에서 채점한다. 남기지 않은 후보는 디스크에 쓰지 않는다 (Q21 (a)). 모든 표본을
   PNG 로 쓰면 3 s 4K clip 에서 450 MB 대 90 MB 로 약 5 배다 **[ran]** (계획 단계의 scratch). `-fps_mode`·`-vsync` 와 판
   검사 probe 는 없다 (PO 문구 "ffmpeg 판 요구는 두지 않는다"). 레코드의 `tool_version` 은 임계값 방식처럼 읽어 적고
   (`minegs/core/provenance.py` 의 `_cli_version`), 판으로 거부하지 않는다. 10 fps (`CANDIDATE_FPS`) 는 Δ 0.5 s
   (`DEFAULT_INTERVAL_S`, ⑩) 옆의 PO 상수다. TH 행이 아니므로 `thresholds_id` 는 `phase10-m0` 그대로이고 (§13.6 STOP
   표의 S5), 둘 다 CLI 옵션이 아니다. `extract_command`·`extract_frames`·`select_frames`·`blur_score`·`dhash` 는 바이트
   그대로다.
2. **표본은 8 bit RGB 만 받는다.** `-pix_fmt rgb24` 가 없으면 10 bit 영상의 ppm 은 maxval 65535 로 나온다 **[ran]**
   (ffmpeg 6.1.1, yuv420p10le 의 H.264 High 10 과 H.265 Main10). `iter_samples` 는 P6 머리의 폭·높이·maxval 을 읽고,
   maxval ≠ 255, `#` 주석, 숫자가 아닌 칸, 크기 0 을 ContractError (exit 2) 로 거부한다. 머리를 확인하기 전에는 정해진
   바이트 수를 읽지 않는다. 깨진 머리를 ffmpeg 가 아직 도는 중에 만나면 ffmpeg 를 죽이고 기다린 뒤 거부한다 (먼저
   기다리면 가득 찬 pipe 에서 멈출 수 있다). 표본이 이미지 중간에서 끝나면 먼저 기다리고, 종료 코드가 0 이 아니면
   `CalledProcessError`, 0 이면 ContractError 다. 그래서 visual run 의 V-T31 (exit 2) 이 traceback 이 되지 않는다.
   maxval 이 255 보다 작은 머리 (254, 1) 도 거부한다 (T49). raster 는 1 MiB 씩 읽는다 (`_READ_CHUNK`): 머리의 크기는
   약속일 뿐이고, 한 번에 청하면 reader 가 그 크기를 먼저 잡으므로 메모리보다 큰 크기를 적은 머리 (16 자리의 폭·높이) 가
   짧은 표본의 ContractError 가 아니라 OverflowError·MemoryError (exit 1, traceback) 가 되었다 **[ran]** (리뷰 1 회차;
   T49).
3. **ffmpeg 는 어떻게 끝나든 죽이고 기다린다.** `iter_samples` 의 `finally` 가 살아 있는 ffmpeg 를 kill 하고 wait 한다.
   호출자는 `open_samples` (`contextlib.closing`) 로만 읽으므로, consumer 에서 난 예외 (쓰기의 OSError, 채점 중의
   KeyboardInterrupt) 도 traceback 이 풀릴 때가 아니라 블록을 나갈 때 ffmpeg 를 끝낸다. ffmpeg 는
   `stdin=subprocess.DEVNULL` 로 띄운다: 그렇지 않으면 작업자 터미널의 `q` 가 표본을 exit 0 으로 일찍 끝내고 frame set
   이 조용히 짧아진다 (T49 가 `Popen` 에 넘긴 인자로 지킨다; 리뷰 2 회차). `close_fds` 는 기본값이다
   (`tests/test_visual_run_tools.py:459` 의 잠금 전제).
4. **ffmpeg 가 없으면 지금처럼 exit 4 이고 메시지도 같다 (③).** `FFMPEG_MISSING` 은 `extract_frames`
   (`minegs/ingest/video/frames.py:36-38`) 와 같은 세 인자
   `("ffmpeg", "video", "frame extraction (system package, not pip)")` 이고 검사는 `Popen` 앞이다. V-T30
   (`tests/test_visual_run_tools.py:220-229`) 은 바뀌지 않았다.
5. **창은 정확한 유리수로 센다 (④ 를 (b) 로 읽음).** 후보 k (0 부터, decoder 순서) 의 명목 시간은 k/f 이고 (f =
   `ExtractionRecord.fps`), 창은 w(k) = ⌊k/(f·Δ)⌋ 다. f 와 Δ 는 `fractions.Fraction(str(x))` 로 읽는다
   (`exact_positive`, `window_of`). 이진 float 의 `floor(k/10/0.1)` 은 k = 3 에서 2 를 낸다 **[ran]** (계획 단계의
   scratch; T40). 창은 반열림이고 마지막 창은 짧아도 창이다. 동점은 앞 표본이다 (⑤, Q50): 선택은 엄격히 큰 점수에서만
   옮긴다. stream 의 pts·time_base 는 읽지 않는다. pipe 에는 timestamp 가 없고 `fps` 필터의 첫 출력 pts 가 0 이라는
   보장도 없다 **[inferred]**. 그래서 ⑪ 의 `FrameDecision.pts` 대신 `FrameDecision.sample` 을 두고, 그 값은 pts 가
   아니라 표본 번호다.
6. **빈 창은 기록만 하고, 번호를 구간으로 적는다 (⑦).** 유한한 Δ > 0 은 모두 받는다. f·Δ < 1 이면 후보 없는 창이 생기고,
   채우지 않고 `SelectionRecord.empty_windows` 에 포함 구간 `[first, last]` 로 적는다. `empty_window_runs` 는 이웃한
   후보의 창 번호 사이의 틈에서 O(K) 로 구하고 창마다 돌지 않는다. 그래서 레코드 크기는 창 수가 아니라 후보 수에 묶인다
   (Δ = 1e-6 s 에서도 구간 셋; T41, T48). 프로토타입의 "Δ·f 가 정수가 아니면 거부" 는 쓰지 않았다. Δ 의 하한은 두지
   않았다 (새 임계값 없음; §12.6). 다만 남길 장의 이름 (`pattern % (w + 1)`) 이 파일 시스템의 이름 길이 (`os.pathconf`
   의 `PC_NAME_MAX`, 보통 255 바이트) 보다 길어지는 Δ (기본 pattern 에서 약 1e-250 s 아래) 는 그 장을 쓰기 전에
   `--interval-s` 를 짚는 ContractError (exit 2) 다. 그대로 두면 OSError traceback (exit 1) 이었다 **[ran]** (리뷰 1
   회차, T49; 더한 거부이고 임계값이 아니다).
7. **blur 하한·dHash 없음 (⑥, Q20, Q22).** 창 방식의 레코드는 `blur_threshold 0.0`, `hamming_threshold -1`,
   `method "interval_max_blur"` 다. `phash` 는 모든 후보에 계산해 적고 선택에 쓰지 않는다 (Q21). timestamp 구멍과 멈춘
   구간은 `fps` 필터가 프레임을 되풀이해 채우므로 이웃 창이 바이트가 같은 장을 남길 수 있다 **[ran]** (계획 단계의
   scratch: 2.03 s 틈에 같은 표본 19 개; V-T73). 되풀이는 모든 후보의 `phash`·`blur` 에 보이고 지우지 않는다 (Q20 (a).
   지우면 PO 가 고르지 않은 제거 규칙이 된다). §12.6 의 PO 확인 PQ3.
8. **이름 (⑧).** 창 w 에서 남긴 장은 `pattern % (w + 1)` (기본 `v_%06d.png`) 로 `frames/` 에 쓰고 `images/` 에 복사한다.
   남기지 않은 후보의 결정 행 이름은 `sample_%06d` % (k + 1) 이고 이미지 확장자가 없다 (`_check_selection_consistency`
   가 이름 집합을 비교한다). V-T50 의 전제 "frame v_k 는 render k−1" (`tests/test_visual_real.py:118-123`) 이 이 이름에
   기댄다. 이 branch 의 `build_frameset` 에 V-T50 의 2 fps clip 을 넣으면 후보 200, 창 40, 남김 40, 불일치 0 이다
   **[ran]** (scratch, COLMAP 은 돌리지 않음). 창 방식은 `pattern` 을 스스로 형식화하므로, 창마다 이미지 파일 이름
   하나를 내지 못하는 pattern (형식 오류, 모든 창에 같은 이름, 이미지 확장자가 아님, `frames/` 밖) 을 쓰기 전에
   거부한다. 그대로 두면 `TypeError` traceback (exit 1) 이다 (더한 거부).
9. **resolver 하나 (①, ⑨).** `resolve_selection` 이 CLI, library, e2e, visual run 의 선택을 정한다. 창 방식은
   `image_dir is None and video is not None and kind == "video"` 일 때이고, 이 조건은 `build_frameset` 의 SOURCE 분기와
   같다. 영상 파일과 이미지 디렉터리를 함께 준 library 호출은 모든 kind 에서 거부한다. 창 방식의 입력에
   `fps`·`blur_threshold`·`hamming_threshold` 를 주면 준 것을 한 메시지로 모두 짚어 거부한다. `interval_s` 는 None 이면
   0.5 이고, 아니면 bool 이 아닌 유한한 양수여야 한다. 다른 입력에 준 `interval_s`·`synthetic_fps` 도 거부한다 (조용히
   무시하지 않음; 더한 거부). 요청의 거부와 video360 증거의 거부는 모두 `prepare_frameset_dir` 앞이라 `--overwrite` 도
   이미 있는 frame set 을 지우지 않는다 (crop-rig 선례, 위 crop-rig 1). 그 메시지는 "; no frame set was written" 으로
   끝난다 (`minegs/visual/run.py:704` 의 선례; Phase 3 에서도, visual run 의 `frameset.partial` 안에서도 참이다). 창
   방식의 `max_frames` 가 1 이상의 정수가 아니면 (0 은 어느 창의 장도 남기지 못해 반드시 거부되고, 음수·bool·정수가 아닌
   값) 이것도 resolver 가 요청의 거부로 거부하고, 실제 ffmpeg 가 PATH 에 없으면 (exit 4; 4) 그것도
   `prepare_frameset_dir` 앞에서 말한다 (리뷰 1 회차; 전에는 둘 다 그 뒤였다). 표본의 거부 (후보가 없는 표본, 3×3
   픽셀보다 작은 후보, 이름이 너무 긴 장 (6)) 는 추출 중이라 그 뒤이고 `frameset.json` 을 쓰지 않는다. 하나도 남기지
   못한 선택의 거부는 library 함수 `extract_select_interval` 에 남는다. 작은 후보는 Laplacian 이 비어 점수가 NaN 이 되고
   비교가 정해지지 않아서 거부한다 (더한 거부; 임계값 방식의 `select_frames` 는 그대로다).
10. **대체 추출 (③ 의 `synthetic_fps`, Q45 기본값).** seam 의 꼴은 그대로다. 대체 추출의 kind video 영상 파일은 settings
    키 `synthetic_fps` (돌려주는 프레임의 간격) 가 있어야 하고, 없으면 exit 2 다. 실제 ffmpeg 에 주어도 exit 2 다.
    settings 는 `{"pattern", "synthetic_fps"}` 와 준 trim 이고 `fps` 는 없다. 돌려준 경로가 그 순서대로 후보이고 자기
    이름으로 `frames/` 에 남는다. 레코드는 `method "copy"`, `real_execution false`, `tool_version None`, `fps` =
    `synthetic_fps` 이고, `argv` 는 실제 ffmpeg 라면 돌렸을 표본 argv (초당 10) 다 (임계값 방식의 지금 관행과 같다).
    visual run 은 대체 추출을 받은 kind video 영상 파일에 `synthetic_fps = DEFAULT_FPS` (2.0) 를 넘긴다. visual run 이
    `synthetic_fps` 를 넘기지 않으면 exit 2 다 (Phase 9 §12.9 의 변이: 기존 17). 테스트의 대체 추출
    (`tests/visual_fakes.py` 의 `build_inputs`: 프레임 3 장, `synthetic_fps` 2.0) 을 후보율인 초당 10 으로 두면 세 장이
    창 하나로 묶이고 S6 밖의 기존 테스트 12 개가 깨진다 **[ran]** (§12.5).
11. **FrameSetRecord 1.1 (⑪ 을 (b) 로 읽음).** 더한 필드는
    `SelectionRecord.method`·`interval_s`·`windows`·`empty_windows`·`max_gap_s` 와 `FrameDecision.sample`·`window` 다.
    `ExtractionRecord` 에는 새 필드가 없고 `fps` 가 표본율이다 (ffmpeg 10.0, 대체 추출 `synthetic_fps`). library 의
    `extract_select_interval` 은 실제 ffmpeg 경로에서 `CANDIDATE_FPS` 가 아닌 `rate` 를 ffmpeg 앞에서 거부한다: 표본은
    언제나 초당 10 이라, 다른 율을 적으면 레코드의 `fps` 가 돌린 값이 아니다 (Phase 9 §5.9; 리뷰 1 회차.
    `build_frameset` 은 그런 율을 넘기지 않는다). 임계값 방식은 base 처럼 넘긴 fps 만 적으므로 Phase 3 CLI 의 기본
    경로는 ffmpeg 가 2.0 으로 돌아도 null 을 적고, 그것은 video360 영상 파일에 그대로다. ⑪ 의
    `ExtractionRecord.mode`·`decoded_frames`·`time_base` 와 migration 의 "mode fixed_rate" 는 (b) 에서 뜻이 없어 두지
    않았다. 1.0→1.1 은 no-op 이고 `schema_version` 기본값도 "1.1" 이다 (§13.6 의 레코드 버전; `build_frameset` 이
    `SCHEMA_VERSION` 을 넘긴다). `check_frameset` 의 재도출 (`_check_window_choice`) 은 레코드만으로 하고 픽셀은 다시
    계산하지 않는다. 불러올 때마다 4K 장당 blur 가 약 284 ms 이기 때문이다 **[ran]** (계획 단계의 scratch). provenance
    stamp 의 params 는 `{kind, method, blur, hamming, interval_s}` 다.
12. **e2e (Q23).** `Phase3Inputs.blur_threshold`·`hamming_threshold` 의 기본은 None 이고, `interval_s` 를 더했으며,
    INGEST 지문에 `interval_s` 가 들어간다. 이 PR 앞의 workflow ledger 는 phase3 블록에 `interval_s` 키가 없고 그때의
    기본 60.0·6 을 값으로 적어 두었다. 그대로의 config 로 다시 열면 그 둘을 지금의 기본 None 으로 읽고
    (`Phase3Inputs.read_stored`), reopen 의 비교는 임계값 방식 입력의 None 임계값을 resolver 의 60·6 으로 읽는다
    (`Phase3Inputs.same_settings`; `minegs/e2e/runner.py` 의 `_stored_config`·`_same_settings`). 그래서 다른 config 로
    거부되지 않고, 마친 INGEST 가 한 번 stale 이며 `--rebuild-from ingest` 가 답이다 (Q23 (a) 의 "한 번 stale"). 이
    읽기가 없으면 임계값을 기본으로 둔 workflow 는 모두 reopen 에서 "created with a different workflow config" (exit 2)
    였다 **[ran]** (base `b8814fe` 의 트리가 쓴 ledger; 리뷰 1 회차, T50). ledger 는 config 가 준 60·6 과 그때의 기본을
    가리지 못하므로 둘을 같게 읽는다 (PO 확인). 그래서 60·6 을 직접 적은 kind video 영상 파일의 config 는 옛 ledger 에서
    다른 config 로 거부된다: 그 config 는 INGEST 에서도 거부되므로 (9) 두 값을 지운다. 이 PR 이 쓴 ledger 는
    `interval_s` 키를 가지므로 (값이 None 이어도) 그 60.0·6 을 config 가 준 값으로 그대로 읽고, 60·6 을 적은 kind video
    영상 파일의 config 는 새 workflow 에서도 INGEST 에서 frame set 을 쓰기 전에 거부된다 (리뷰 2 회차, T50). 창 방식
    입력의 None `interval_s` 는 reopen 의 비교에서 0.5 (`DEFAULT_INTERVAL_S`) 로 읽으므로, `interval_s` 를 비우고 만든
    kind video workflow 를 `interval_s: 0.5` 로 다시 열어도 (거꾸로도) 같은 설정이고 읽히는 것은 ledger 의 config 다
    (리뷰 2 회차; 전에는 다른 config 로 거부되었다 **[ran]**, T50). `fps` 는 base 처럼 적힌 대로 비교한다 (None 과 2.0
    은 다른 config). e2e 에는 `synthetic_fps` 를 넘길 길이 없어서, 대체 추출의 kind video 영상 파일은 INGEST 에서 frame
    set 을 쓰기 전에 거부된다 (fail closed; 그렇게 쓰는 기존 테스트는 없다).
13. **visual run (⑨, ⑫, RD25).** `check_run_args` 는 디렉터리의 `--fps` 거부 뒤, 유한성 검사 앞에서 kind video 영상
    파일의 `--fps` 를 거부한다. 이 순서는 `tests/test_visual_run.py:360-370` 과 CI smoke
    (`.github/workflows/ci.yml:414-417`) 가 지킨다. `BLUR_THRESHOLD`·`HAMMING_THRESHOLD` 는 `build_frameset` 의 기본
    (이제 None) 이 아니라 `THRESHOLD_BLUR`·`THRESHOLD_HAMMING` 이다. `_frameset_diffs` 는 `selection.method` 를 먼저
    비교하고, 임계값은 resolver 의 값 (0.0/−1 또는 60/6) 과, `selection.interval_s` 는 요청과, `extraction.fps` 는
    ffmpeg 레코드면 10.0, 대체 추출이면 2.0 과 비교한다 (`_requested_selection`, `_requested_rate`).
    `minegs/cli/visual.py` 는 `--fps` 도움말만 바꿨고, Phase 3 CLI 의 `--fps`·`--blur`·`--hamming` 도움말은 "not for a
    --kind video file" 을 적는다. 세부는 Phase 9 §12.9 다.
14. **video360 영상의 투영 증거 (관찰 답 2; Phase 3 §17.10).** `build_frameset` 은 kind video360 영상 파일의 Phase 9
    §5.5 증거를 resolver 뒤, `prepare_frameset_dir` 와 ffmpeg 앞에서 읽는다. 반대 증거와 읽을 수 없는 증거는 exit 2
    이고, "absent" 는 진행한다 (Phase 9 #23). 디렉터리는 읽지 않는다 (§12.6 의 PQ1). 레코드 필드는 없고 출력도 없다: CLI
    는 증거 줄을 내지 않고, visual run 의 console 단언 (`tests/test_visual_theta.py:930-951`) 은 그대로다. library 에서
    열 수 없는 video360 영상 경로는 이제 쓰기 전에 "cannot read SOURCE" ContractError 다 (전에는 ffmpeg 의
    `CalledProcessError` 였고, 프레임을 돌려주는 대체 추출에서만 추출 뒤 `sha256_file` 의 `FileNotFoundError` 였다. CLI
    는 이미 존재를 확인했다).
15. **RD27 의 상자 walker 를 앞당김.** `minegs/visual/theta.py:67` 이 `minegs.ingest.video.build` 를 import 하므로,
    Phase 3 이 `theta` 를 import 하면 순환이고 측정 경로가 시각용 경로에 기댄다. 그래서 `mp4_projection_evidence` 에
    필요한 것만 새 `minegs/ingest/common/projection_evidence.py` 로 옮겼다: base `theta.py` 의 TIFF·MakerNote 상수와
    오류 도우미 (`:86-127`, `_UnreadableError`, `_Tiff`, `ricoh_image_type`, `_not_equirectangular`, `_unreadable`),
    상자 walker (`:265-328`), Spherical v1 XML 과 MP4 함수 (`:333-440`). JPEG 판독기와 `folder_projection_evidence` 는
    `theta.py` 에 남아 공유 도우미를 import 한다. `theta.py` 는 옮긴 공개 이름을 같은 객체로 다시 내보낸다 (`__all__`
    그대로). 문구가 다른 곳은 "무엇이 stitched equirectangular 를 받는가" 와 근거 둘뿐이라 `EvidenceWording(takes, ref)`
    로 준다: `PHASE9_WORDING` (`--camera theta`, `docs/PHASE9_CONTRACT.md §5.5`, 기본값) 과 `PHASE3_WORDING`
    (`--kind video360`, `docs/PHASE3_CONTRACT.md §17.10`). Phase 9 의 메시지 12 개는 base 의 출력과 바이트가 같다
    (V-T69). 새 모듈은 표준 라이브러리와 `minegs.core.errors` 만 import 한다. RD27 의 나머지 (combined 의 코드 행) 는 V1
    후속 2 다 (§12.6).
16. **`docs/PHASE3_ACCEPTANCE.md:48`.** 그 명령은 영상 파일에서 exit 2 다. 줄은 고치지 않고 A1 블록 아래에 날짜를 단
    메모를 더했다 (runbook 이고 계약이 아니다).
17. **PO 답의 읽기 (§13.8).** Q48 = (b). Q42 = (b): 관찰 답 3 이 `docs/ROADMAP.md:36` 의 "다음 순서" 를 이 단계 PR 에서
    고치게 했다. 그 밖의 Q 는 기본값이다. Q45 의 판 부분은 PO 문구로 없어졌고, exit 4 와 `synthetic_fps` 부분은
    기본값대로다.
18. **실제 ffmpeg 테스트의 자리 (PO 확인).** §13.6 은 새 실제 ffmpeg 테스트를 `tests/test_visual_real.py` 의 새 함수로
    둔다 (`:3387`). 그 파일에 `visual_real` 함수를 하나 더하면 S6 이 이름 짓지 않은
    `tests/test_visual_real_hooks.py:141-151` 의 세 경우가 깨진다 (VT50_IDS `:35-38` 로 "2 deselected" 를 단언)
    **[ran]** (계획 단계의 scratch). 그래서 V-T70–V-T75 는 새 파일 `tests/test_visual_real_select.py`
    (`pytestmark = pytest.mark.visual_real`) 에 있다. 실제 ffmpeg 와 visual-real job 이라는 뜻은 같고 자리만 다르다.
    hooks 의 테스트는 그대로 통과하고, 새 항목은 `-m` 없이 deselect 되며 `-m visual_real` 로 돈다 **[ran]**.

**V1 후속 1: Q48 (b) 로 뜻이 없어지거나 고쳐 읽는 문장.** 줄은 고치지 않는다 (base `b8814fe`; 파일 이름이 없으면 이
문서). 번호는 위 목록이다.

| 자리 | 문장 (줄임) | (b) 에서 | 대신 |
|---|---|---|---|
| `:3199` (P10-33 의 읽기 열) | "후보는 창 안의 모든 디코드 프레임" | 뜻 없음 | 10 fps 표본 (1) |
| `:3339` ② 의 첫 문장 | "창 안의 모든 디코드 프레임이다 (fps 필터 없음, `-fps_mode passthrough`)" | 뜻 없음 | `fps=10` 표본, 0.5 s 창에 후보 5. 둘째 문장 (2 fps 에서는 창에 후보 하나) 은 그대로 참이고 10 fps 의 이유다 |
| `:3341-3344` ③ 의 사실 (W18, 5.1, apt 4.4, 6.1.1, CI 24.04) | 사실 | 참이지만 쓰이지 않음 | (b) 의 옵션은 `-vf fps`, `scale`, `-ss`, `-t`, `-pix_fmt rgb24`, `-f image2pipe`, `-c:v ppm` 뿐이고 5.1 보다 오래되었다 **[inferred]** (4.4 에서 돌리지 않음, §12.6) |
| `:3344-3346` ③ | ffmpeg 가 PATH 에 없으면 exit 4 | 그대로 묶임 | 4 |
| `:3346-3349` ③ | 판 검사, runbook 의 "WSL2 의 ffmpeg ≥ 5.1", "판 검사는 직접 부를 때만", "대체 추출에는 판 검사가 없다" | 뜻 없음 (PO 문구) | 판을 검사하지도 그것으로 거부하지도 않는다 (레코드의 `tool_version` 은 임계값 방식처럼 적는다). M1a·M6 의 runbook 은 ffmpeg 판을 적지 않는다 |
| `:3349-3351` ③ | `synthetic_fps` 간격의 "합성 pts", 없으면 exit 2 | "합성 pts" 만 뜻 없음 | 간격 1/`synthetic_fps` 의 후보 (10) |
| `:3351-3355` ③ | stand-in, visual run 의 2.0, `build_visual_run` 과 V-T51 의 자식은 그대로 | 그대로 묶임 | 그대로 구현 (Phase 9 §12.9) |
| `:3356-3357` ④ | t₀ 는 첫 디코드 프레임의 pts, time_base 의 정수 pts | 뜻 없음 | k/f 의 정확한 유리수 (5). "마지막 창은 짧아도 창이다" 는 그대로 |
| `:3358-3359` ⑤, `:3639` Q50 (a) | "같으면 이른 pts" | pts 는 표본 번호로 | 같으면 작은 k (5) |
| `:3362` ⑦ | "디코드 프레임이 없는 창" | "후보가 없는 창" 으로 읽음. Δ < 1/f 에서만 생김 | `empty_windows` 의 구간 (6). 구멍은 빈 창이 아니다 (7) |
| `:3363` ⑧, `:3373-3374` ⑪, `:3610` Q21 (a) | "모든 디코드 프레임이 결정 행", "`phash` 도 모든 디코드 프레임에" | 고쳐 읽음 | 모든 후보 (10 fps 표본) 가 결정 행 (표본·창·blur·phash·keep·사유) 이고 `phash` 를 가진다. 디스크 규칙은 그대로 (1, 8) |
| `:3370-3372` ⑪ | `FrameDecision.pts`, `ExtractionRecord.mode`·`decoded_frames`·`time_base`, migration 의 "mode fixed_rate" | 일부 뜻 없음 | 11 |
| `:3374-3376` ⑪ | "그 비용은 따로 재지 않았다" | 잰 값으로 대체 | dHash 는 1080p 31 ms·4K 156 ms, blur 는 56 ms·284 ms **[ran]** (계획 단계의 scratch); 표본당 build 시간은 §12.5 의 V-T74 |
| `:3379` 코드 | "frames: 모든 프레임 디코드를 더하고" | 고쳐 읽음 | 10 fps 표본 decoder 를 더함, `extract_command` 는 그대로 |
| `:3385-3386` 테스트 | 30000/1001 스트림의 반열림 경계, 0 이 아닌 시작, 빈 창 | 쓴 대로는 뜻 없음 | T40, T41, V-T72 (30000/1001 clip 과 0 이 아닌 `-ss`: 후보 수가 같은 필터의 파일 수와 같음) |
| `:3387` 실제 테스트 | "흐린 구간에서 빈 창 없음", "timestamp 구멍은 빈 창" | 앞은 그대로, 뒤는 뒤집힘 | V-T71, V-T73 (구멍은 되풀이한 후보이고 빈 창이 아님) |
| `:3387` 파일 | `tests/test_visual_real.py` 의 새 함수 | 자리만 다름 (PO 확인) | `tests/test_visual_real_select.py` (18) |
| `:3537` 단계 PR 표의 1 행 | "ffmpeg 판 처리 (Q45)" | 뜻 없음 | 없음 |
| `:3540` 1‴ 행 | "V1 후속 1 앞에서는 … 기본 2.0 을 넘기므로" | 이 PR 의 merge 까지 참 | 없음 (V3 의 몫) |
| `:3566-3567` 비용 | "CPU 프레임 채점 (P10-33, Q48 (a)) … 약 32 분" | 대체됨 | §12.5 의 V-T74 와 그 추정 |
| `:3580` S6 | `tests/visual_fakes.py:1799` "stand-in 의 판 줄을 5.1 이상으로" | 뜻 없음 | 그 줄은 그대로 둔다 |
| `:3580` S6 | `tests/visual_fakes.py:1871-1904` "stand-in 이 passthrough 와 pts 를 다룸" | 목적이 바뀜, 이름은 그대로 | stand-in 이 PPM pipe 호출에 답한다 (Phase 9 §12.9) |
| `:3634` Q45 (a) | 판 검사와 runbook 줄 | exit 4 와 `synthetic_fps` 밖은 뜻 없음 | 위 ③ 의 행들 |
| `:3642-3645` Q48 메모 | (b) 의 비용은 약 1/3 | 잰 값으로 대체 | §12.5 |
| `docs/PHASE3_CONTRACT.md:1005-1006` (§17.9) | "창 안의 모든 디코드 프레임 가운데 … (같으면 이른 pts) … 모든 디코드 프레임이 결정 행" | 고쳐 읽음 | Phase 3 §17.11 |
| `docs/PHASE3_CONTRACT.md:1008-1012` (§17.9) | 판 검사, "합성 pts", "이 exit 2 셋" | 판은 뜻 없음, 둘이 남음 | Phase 3 §17.11 (더한 거부 포함) |
| `docs/PHASE9_CONTRACT.md:2800-2801` (§12.8) | "`ExtractionRecord.fps` 와 `source.extraction.fps` … 는 null 이 참값이다" | (b) 에서 거짓 | 10.0 또는 `synthetic_fps` (Phase 9 §12.9) |
| `docs/PHASE9_CONTRACT.md:2803-2804` (§12.8) | 판 5.1 미만이면 exit 2 | 뜻 없음 | 없음 |
| `docs/ARCHITECTURE.md:565` (§14 의 2026-12-20 항목) | "창 안의 모든 디코드 프레임" | 뜻 없음 (계약이 아님) | 고치지 않음 (§12.6) |

이 밖의 P10-33 문장 (①, ⑤ 의 척도, ⑥, ⑨, ⑩, ⑫, frozen 줄 `:3331-3335`, S2·S5, Phase 9 §12.8 의 `:2797-2799` 와
`:2805-2809`) 은 (b) 에서도 그대로 성립한다.

**M1a.** M1a 는 PO 확인 답 (2026-12-22) 가운데 Q48 (b) 를 runbook 의 휴대폰 영상 문장에 따르고, Q1 (ii)·Q2 (a)·Q5
(b)·Q26·Q33 의 기본값을 따른다. Q42 는 관찰 답 3 에 따라 (b) 로 읽어 ROADMAP `:36` 을 고치고, 나머지 Q1–Q51 은 기본값을
따른다. 아래는 계약이 M1a 에 넘긴 것과 구현하며 정한 것이다. 계약이 정하지 않아 M1a 가 고른 읽기에는 **PO 확인** 을
붙였고, 기본값이므로 PO 가 다르게 답하면 그 답을 따르는 개정이 필요하다. 문서 줄은 base `b8814fe` 이고, M1a 가 더한
코드는 파일과 함수 이름으로 적는다.
1. **모듈 자리.** 계약이 이름을 정한 것은 `minegs/site/load.py` (`:1646`), `minegs/core/publish.py` (`:1156-1165`) 와
   M1b 의 `minegs/site/regcheck.py` 뿐이다. 나머지는 이렇게 두었다: `minegs/site/` 에 id·canonical JSON (`ids.py`), 순위
   문구 guard (`guard.py`), 경로와 트리 거부 (`paths.py`), Phase 10 레코드 모델 (`records.py`), CSV (`csvio.py`),
   site.yaml (`load.py`, `validate.py`), SE3·배치·반사 (`fit.py`), 다른 명령이 만든 입력의 소비자 검사 (`consume.py`),
   datum-check (`datum.py`). `minegs/tags/` 에 OpenCV 판 검사 (`cv2gate.py`), family·id 목록 (`idlist.py`), 검출기
   (`detector.py`, `detect.py`), 인쇄 원본 (`sheet.py`), COLMAP text 읽기 (`colmap_text.py`), 360 전제 (`rig360.py`),
   삼각측량 (`triangulate.py`, `tagset.py`). CLI 는 `minegs/cli/site.py` 와 `minegs/cli/tags.py` 이고,
   `minegs/cli/ingest.py` 에는 `ingest tags` 를 붙이는 두 줄만 더했다 (V1 후속 1 과 다른 hunk). 모든 M1a 코드는
   `minegs/visual/` 밖이고, cv2 는 모듈 머리에서 import 하지 않는다. 그래서 `import minegs.cli.main` 은 cv2 와
   `minegs.site`·`minegs.tags` 를 import 하지 않는다
   (`tests/test_phase10_site.py::test_site_group_is_listed_and_imports_no_phase10_code_at_startup`,
   `tests/test_phase10_detect.py::test_tags_group_is_listed_and_imports_no_tag_code_at_startup`).
2. **canonical JSON 은 AD-13 그대로다.** `minegs.site.ids.canonical_bytes` 는 `sort_keys=True`, `separators=(",", ":")`,
   `ensure_ascii=True` 이고 (`:1137-1139`, `:1719-1720`), 유한하지 않은 수는 `allow_nan=False` 로 거부한다 (유한한
   입력에서는 AD-13 과 같은 바이트다). `split_sha256`, `tag_spec_sha256` 과 모든 출력 id 가 이것을 쓴다. 기존
   `minegs/core/config.py` 의 `canonical_json` (`ensure_ascii=False`) 은 바꾸지 않았다.
3. **출력 id 는 해석하지 않은 파일의 sha256 으로 만든다 (AD-14, §8.1; PO 확인).** `output_id` 는
   `{kind, 정렬한 입력 sha256, parameters, thresholds_id, minegs_version, git_commit}` 의 canonical JSON 의 sha256 앞 16
   hex 이고, 판과 commit 은 레코드 자신의 provenance 에서 온다 (`git_commit` 은 `<sha>[-dirty]` 또는 `unknown` 그대로).
   §8.1 은 "출력 id 를 정하는 데 필요한 입력 sha256 만 계산한 뒤, 입력을 해석하거나 계산하기 전에 거부" 하라고 한다.
   그래서 id 의 입력은 해석 없이 읽는 레코드 파일의 바이트 sha256 이고, 그 파일들이 나머지 digest 를 이미 묶는다. `det`:
   `frameset.json` (또는 0C dataset 의 `manifest.json` 과 `build_config.json`); parameters 는 family, 선언한 id (없으면
   null), source 종류, OpenCV 에서 다시 읽은 검출기 설정 (`cv2_version` 포함), 규칙 "80/max(W,H)". `tags`:
   `tag_detections.json` 과 `sfm.json`; parameters 는 pose source `colmap_sfm`, frame `SFM_INTERNAL`, 모서리 fit 방법과
   0.5 px. `sheet`: 파일 입력이 없다; family, id, side_mm, page, 흰 여백 칸 수, 막대 길이, cv2 판. `datum`: dataset
   `manifest.json`, `reference.json`, E57 쪽 `tags.json` (또는 picked CSV), 측량 CSV (basis survey), centerline CSV;
   parameters 는 basis, split_sha256, tag_spec_sha256, E57 쪽 형식, picked_in_sha256, 측량 선언 (axis_order,
   coordinate_kind, combined_scale_factor, unit, frame_label, sigma_m). site.yaml 의 sha256 은 넣지 않는다 (§6.9
   `:1899`, P10-T47). datum 의 입력은 site.yaml 을 읽어야 알 수 있으므로 site.yaml 을 읽은 직후 거부한다. 각 명령의
   write-once 테스트는 출력 디렉터리를 먼저 만들고 id 입력이 아닌 입력 (이미지, PLY, CSV 구성 파일) 을 망가뜨린 뒤에도
   sha 나 해석 오류가 아닌 "already computed at" 이 나오는지 본다.
4. **`tag_spec_sha256` (§6.9 `:1879` 가 이름만 둠).**
   `tag_spec = {"family", "side_m": {id: 그 id 의 변 (tags.side_m 또는 side_m_by_id)}, "ids": n 오름차순}` 이고
   `tag_spec_sha256` 은 그 canonical JSON 의 sha256 이다 (`minegs.site.ids.tag_spec`). `site validate` 의 비교와
   datum-check 가 같은 함수를 쓴다.
5. **write-once (AD-14).** `minegs/core/publish.py` 는 `minegs/cli/eval_cmd.py` 의 `_write_once` 와 같은 알고리즘
   (O_EXCL 임시 파일, fsync, `os.link`, 안 되면 `open("xb")`, `finally` 에서 임시 파일 제거) 을 새로 쓴 것이고
   `_write_once` 는 그대로다 (Phase 7 의 인용 `docs/PHASE7_CONTRACT.md:884-887` 그대로). `publish_set` 은
   `os.mkdir(<prefix>_<id>)` 를 단일 writer 잠금으로 쓰고, 구성 파일을 하나씩 낸 뒤 모든 입력을 다시 해시하고 (바뀌면
   exit 2, 자기가 쓴 것만 지움), 레코드 JSON 을 마지막에 낸다. 한 집합의 모든 파일은 같은 방식으로 낸다: 디렉터리에서
   hard link 를 한 번 시험하고 그 결과 (`link` 또는 `exclusive_create`) 를 레코드의 `publish_method` 에 적는다. 이미
   있는 디렉터리 (완성, 빈 것, 레코드 없는 것) 는 "already computed at <dir>" 로 거부하고, 레코드가 없으면 "incomplete
   (미완료) … minegs 는 지우지 않는다" 를 더한다. 예외 (KeyboardInterrupt 포함) 가 나면 그 호출이 쓴 것만 지운다.
   테스트만 쓰는 키워드 전용 hook 둘 (`_after_member`, `_before_rehash`) 이 있고 CLI 에서는 닿지 않는다.
6. **레코드 공통 (§6.0).** 모든 Phase 10 레코드는 `Phase10Record` 이고 `schema_version "1.0"`,
   `contract {document: "docs/PHASE10_CONTRACT.md", thresholds_id: "phase10-m0"}`,
   `inputs [{role, path_as_given, sha256}]`, `members [{name, sha256}]`, `publish_method`, `provenance` 를 갖는다.
   `<kind>_id` 는 16 hex 이고 디렉터리 이름은 `<prefix>_<id>` 이며, 읽기는 레코드의 id 가 디렉터리 이름과 다르면
   거부한다. JSON 은 `indent=2`, `ensure_ascii=False`, LF 다. `VersionedModel.save` (덮어씀) 는 Phase 10 레코드에서
   `TypeError` 다. provenance 는 `{minegs_version, git_commit, python, numpy, platform}` 과, OpenCV 를 쓴 명령에만 `cv2`
   다 (`:1638`). 기존 `minegs/core/provenance.py` 의 도구 목록에는 cv2 를 넣지 않았다 (다른 모든 레코드의
   `tool_versions` 가 바뀌므로). 레코드 안의 임계값 블록은 M0 값에 고정했다 (`TAGSET_THRESHOLDS`, `DATUM_THRESHOLDS`).
7. **유한한 수와 null 의 사유 (§6.0, §8.1).** pydantic 의 `model_dump_json` 은 NaN 을 조용히 null 로 쓴다 **[ran]**
   (pydantic 2.14.4). 그래서 모든 float 필드 (xyz, 4×4 행렬, 백분위 포함) 를 엄격한 유한 수 (`Finite`, `NonNegative`,
   `Positive`: NaN·inf·bool·문자열 거부) 로 두고, NaN 은 테스트에서 크게 실패한다. 정의되지 않은 값의 형식은 계약이 열어
   두었으므로 이렇게 읽었다: 객체마다 `null_reasons {field: code}` 를 두고, `None` 인 필드는 거기 이름이 있어야 하며
   거기 이름이 있는 필드는 `None` 이어야 한다. `null_reasons` 는 비면 쓰지 않는다. 해당할 때만 있는 키
   (`provenance.cv2`) 는 null 이 아니라 생략한다. 받은 검출은 `reason: null` 과 `null_reasons {reason: accepted}` 다.
8. **레코드 모델이 소비자 검사를 맡는다 (fail closed).** 레코드는 통과한 판정만 담을 수 있다. 검출 레코드는 TH5·TH6 의
   상수, `corners_uv = corners_cv + 0.5` (AD-6), 거울상 규칙 (AD-16), 개수를 본다. 태그 레코드는 frame 이 `pose_source`
   에서만 오고 (`:1803`), outputs 가 받은 태그의 CSV 둘이며 (받은 태그가 없으면 없음), 받은 태그는 TH2–TH4 를 통과하고
   `.ctr` 은 모서리 평균이며 (AD-4), 거부된 태그는 실패한 gate 만 정확히 적고, 360 블록은 TH7–TH10 안이다. datum
   레코드는 split_sha256 과 tag_spec_sha256 을 다시 계산하고, basis 가 블록을 정하며, TH12–TH16·TH24 와 AD-22 (대각 하나
   또는 네 모서리) 와 `target_ranges_m` 꼴을 본다. 읽기 (`load_set`) 는 모든 거부를 ContractError (exit 2) 로 바꾼다.
   TLS_GLOBAL 태그 레코드와 ReferenceCloudRecord 는 모델과 소비자 검사만이다 (생산자는 M1b, `:187`).
9. **순위 문구와 site.yaml 의 자유 문장 (AD-25, P10-22).** `RANKING` 은 AD-25 의 세 줄 (`:1371-1375`) 을 이은 패턴에
   `re.IGNORECASE` 이고, `ranking_violations()` 와 함께 `minegs/viz/wording.py` 의 157 행 뒤와 `__all__` 에만 더했다
   (1–157 행과 Phase 8 의 `FORBIDDEN` 그대로, Phase 9 의 NFKC 정규화 없음). minegs 가 쓰는 문자열은 고정 template 과
   그대로 옮긴 값으로 만들고, template·레코드의 minegs 문자열·CSV 머리·md·console 이 `require_clean` 을 지난다 (걸리면
   AssertionError, §8.1 의 "버그"). 사용자의 말 (경로, 0C `dataset_id`, 검출 source 의 `id`, `description`,
   `exclude.reason`, `frame_label`, `tool`, `operator`, `pano_convention`) 은 그대로 옮기는 키로 두어 검사하지 않는다.
   그래서 사용자의 단어가 AD-25 guard 를 건드려 exit 1 이 되는 일이 없다. 0C `dataset_id` 는 네 모델에서 모두 그렇다:
   TagDetectionRecord 의 source `id`, TagSetRecord (TLS_GLOBAL) 의 `pose_source.dataset_id`, ReferenceCloudRecord 와
   DatumRecord 의 `dataset_id` (리뷰 1 회차에서 TagSetRecord·ReferenceCloudRecord 의 verbatim 키에 더함;
   `tests/test_phase10_records.py::test_a_users_dataset_id_with_an_ordering_word_is_published_verbatim`). site.yaml 의
   자유 문장은 어느 console 에도 찍지 않는다 (`:1380-1381`): `site validate` 는
   `<field>: verbatim text, not shown (sha256 …)` 과 "exclude: yes (reason kept verbatim, not shown)" 만 찍고,
   datum-check 와 모든 거부 메시지는 그 값을 넣지 않는다 (pydantic 의 입력 값도 메시지에 넣지 않는다). 실행 때만이
   아니라 정적으로도 본다: `tests/test_phase10_infra.py` 가 M1a 모듈의 docstring 이 아닌 모든 문자열 literal 을,
   `tests/test_phase10_exit_codes.py` 가 새 명령과 `eval register` 의 `--help` 를 `ranking_violations` 로 검사한다.
10. **Phase 8·9 트리의 거부 (AD-26, P10-T27; PQ1 은 PO 확인).** 모든 Phase 10 입력 경로 (site.yaml 의 경로, SOURCE_DIR,
    DET_DIR, SFM_DIR, 검출이 가리키는 frame set) 는 두 술어를 지난다. AD-26: 경로나 그 조상 디렉터리가
    `visual.json`·`visual_export.json`·`export.json` 을 바로 담음 (`:1396-1397`). P10-T27: 조상 A 에
    `A/visual/<id>/visual.json` 이 있음 (`:2345`) → `phase9_visual_workdir`. 기본값으로 더한 것: Phase 9 의 잠금 파일
    `.minegs-write.lock` 을 담은 조상도 `phase9_visual_workdir` 다. WORKDIR 은 3 단계부터 그 파일을 가지므로 SfM 뒤에
    멈춘 WORKDIR 도 거부된다 (§12.6 의 PQ1). 표시 파일 이름은 Phase 8·9 의 상수와 같은지 테스트가 본다.
11. **site.yaml 의 경로 (AD-27, `:1409-1412`).** 상대 경로는 site.yaml 이 있는 폴더 기준이고 현재 폴더와 무관하다. 절대
    경로는 POSIX 만이다. `D:\`·`D:/`, UNC (`\\`, `//host`), 앞의 `~`, 제어 문자, 앞뒤 공백을 `/mnt/<drive>/…` 안내와
    함께 거부하고, 기본값으로 백슬래시가 있는 모든 경로 (Windows 식 상대 경로) 도 "/ 로 적는다" 는 메시지로 거부한다.
12. **site.yaml loader (§6.1).** 순서: 접미사가 정확히 `.yaml`·`.yml` (P10-T32) → `read_user_text` (utf-8-sig, cp949
    문장) → 모든 깊이에서 같은 키 두 번을 키 이름과 줄·열로 거부하는 SafeLoader (P10-T28) → 그 밖의 YAML 오류는 위치만
    ("content not shown") → `schema_version` 은 문자열 `"1.0"` → 모든 깊이 `extra="forbid"` 의 pydantic → 거부는
    `loc: 규칙` 으로 (입력 값은 넣지 않음). `load_structured` 는 쓰지 않고 `SiteRecord.load` 는 `load_site` 를 부른다.
    YAML 이 바꾼 값 (`07`, `010`, `no`) 은 "must be a quoted string; YAML read the unquoted value as int 8" 로 거부한다
    (P10-T29; 자유 문장은 형만 적는다). 기본값으로 정한 읽기: YAML merge key `<<` 는 키를 조용히 덮으므로 거부한다 (PO
    확인). `geometry` 와 `view_model` 은 기본값 없이 필수다 (PO 확인). `combined_scale_factor` 는 `projected_grid` 에
    필수이고 `local_ground` 에서는 거부한다 (PO 확인; 0.99–1.01 구간은 datum-check 의 gate). `unit` 은 `m` 만이다.
    `description` 과 `split.photo` 와 `distances` 는 선택이다. `thresholds_id` 는 `phase10-m0` 필수다. `tags.family` 는
    `tag36h11` 만 (P10-31). `tags.side_m` 기본 0.2 m 는 그대로이고 (Q4 (a)) `side_m_by_id` 의 키는 `tags.ids` 안이다.
    분할 규칙 (P10-T35): 세 목록 (photo 포함) 이 서로 겹치지 않고, 통제 ≥ 5, 검사 ≥ 4 (TH24), 모두 `tags.ids` 안, id 는
    587 미만이고 정규형 (`T0` 은 태그, `T00` 과 `T587` 은 거부, P10-T12). 센서 규칙 (P10-T36, P10-T37):
    `site_id`·`sensor_id` 는 소문자 정규식과 RANKING, reference 는 정확히 하나, `repeat_of` 는 같은 kind 의 다른
    센서이고 그 센서는 반복이 아님 (사슬 없음), `exclude` 는 비지 않은 reason, `capture_time_min` 은 유한한 0 이상의 수
    (bool·문자열 거부), `check_camera.same_device_as` 는 서로 다른 센서 id.
13. **`combined` (D15, P10-T127 의 첫 반) 과 `artifacts.surfaces` (D16, P10-T128).** §13.6 의 키 목록에 `role` 이 없지만
    P10-T127 은 "role 이 `measured` 가 아니면" 을 말한다. 그래서 `role: Literal["measured"]` 을 선택 키로 두고,
    component 는 정확히 둘 (kind theta360 하나와 iphone 하나) 이며 둘 다 role `measured` 인 `sensors[]` 의 행이고,
    `combined_id` 는 유일하고 어느 `sensor_id` 와도 같지 않으며, `repeat_of` 키는 없다. 구조만 보고 결속은 M3-b 다
    (RD3). `surfaces` 는 없어도 되고 ("해당하는 것만", `:1688`), 있으면 키가 정확히 `"15000"`·`"30000"` (따옴표 문자열)
    이고 각각 `{path, record_sha256}` 이며, `geometry: minegs_surface` 인 센서·조합에만 있다. 단수 `surface` 는
    `surfaces` 를 가리키는 메시지로 거부한다.
14. **핀 검사.** 파일 핀은 파일의 sha256 이다. Phase 10 레코드 디렉터리 (`detections`, `tags`, `datum.e57_tags`,
    `datum.reference_cloud`, `datum.record`) 는 `load_set` 으로 읽는다 (레코드 없으면 미완료, 구성 파일 재해시, 모델
    검사, 디렉터리 이름 = id). 그 밖의 디렉터리 핀은 그 안의 레코드 JSON (`frameset.json`, `sfm.json`,
    `registration.json`, `manifest.json`, `run.json`, `surface.json`) 의 sha256 이다 (이름은 쓰는 쪽의 상수와 같은지
    테스트가 본다). 맞지 않으면 "sha256 mismatch" 이고 (P10-T34), 실패한 핀은 모두 한 exit 2 메시지에 이름이 나온다.
    `k2_import`·`k2_registration` 핀은 M2 가 레코드를 정하기 전까지 "defined by M2" 로 거부한다 (PO 확인; M2 는
    `tests/test_phase10_site.py::test_k2_pins_are_refused_until_m2` 를 이름 있는 변경으로 적어야 한다).
15. **`site validate` 의 출력과 종료 코드.** console 은 해석한 절대 경로, 분할 목록, `split_sha256`·`tag_spec_sha256`,
    모든 핀과 그 sha256 과 "verified", 센서·조합 행을 site.yaml 순서로 찍고 (P10-T121), 아무것도 쓰지 않는다. exit 3
    (ProtocolViolation) 은 핀으로 준 DatumRecord 의 `split_sha256` 이 다시 계산한 값과 다를 때뿐이다 (§7.1 이 3 으로
    적은 것은 분할뿐이다). `tag_spec_sha256`, basis, 결속된 datum 입력 (측량 CSV, centerline, `reference.json`, 0C
    `manifest.json`, E57 `tags.json` 또는 picked CSV 와 `picked_in_sha256`) 이 다르면 exit 2 다. 핀으로 준 datum 이
    결속한 입력을 site.yaml 이 더는 핀으로 주지 않아도 exit 2 다. DatumRecord 의 측량 선언 (`axis_order`,
    `coordinate_kind`, k) 이 site.yaml 의 `datum.survey` 와 달라도 그 필드마다 짚는 exit 2 다 (리뷰 1 회차). datum 은 그
    선언 아래에서 맞췄고 datum id 의 parameters 가 그것을 묶으므로 (위 3), `:1731-1732` 의 "datum 입력 sha 에만 묶인다"
    의 datum 입력에 그 선언이 든다고 읽었다 (PO 확인). `frame_label` 과 `sigma_m` 은 비교하지 않는다. console 의 "…
    basis and datum inputs agree with site.yaml" 은 이 비교까지를 뜻한다. datum-check 는 validate 가 비교하는 바로 그
    필드를 쓴다.
16. **P10-19 (`eval register`, D14).** `minegs/eval/register/target_frame.py` 의 `require_role_frame` 을 `register_sfm`
    이 `load_targets_csv` 바로 앞에서 두 역할에 부른다 (`--targets` 는 SFM_INTERNAL, `--targets-tls` 는 TLS_GLOBAL).
    머리는 `read_user_text` 뒤 `csv.reader(io.StringIO(text, newline=""))` 로 읽는다 (`load_targets_csv` 와 같은
    reader). 그래서 BOM 과 Excel 의 CRLF 가 그곳과 같게 읽힌다. `frame` 열이 없으면 아무것도 보지 않는다 (4 열 CSV
    그대로). 정확히 `frame` 만 열 이름이고, `Frame`·` frame` 은 이름을 짚어 거부하고, `frame` 두 번도 거부한다. 빈 줄이
    아닌 모든 행이 역할의 frame 을 정확히 (대소문자 포함) 적어야 한다: 빈 칸, 짧은 행, 섞인 파일, `SITE_DATUM` 은 exit 2
    다. 빈 파일은 옛 "no targets" 거부에 맡긴다. `load_targets_csv`, RegistrationRecord 1.0, gate, 출력은 그대로다.
    도움말은 `id,x,y,z[,frame]` 로 바꿨다 (고정한 테스트 없음).
17. **`ingest tags detect` 의 순서 (§8.1).** `--family`, `--ids` → OpenCV 판 검사 (exit 4) → SOURCE_DIR 이 디렉터리이고
    트리 거부를 지남 → 어느 레코드인지와 그 파일 바이트의 sha256 → 출력 id 와 이미 있는 출력의 거부 → 그 뒤에야 source
    를 해석하고 검증 → 이미지마다 한 번 읽어 그 바이트를 검증한 sha 와 맞추고 같은 바이트에서 decode → 거울상 거부 →
    `publish_set` (레코드 파일과 모든 이미지를 다시 해시, P10-T119). family 는 `tag36h11` 만 받고,
    `tagStandard*`·`tagCircle*` 의 메시지는 family 이름, "cv2.aruco 에 사전이 없음", P10-31 을 적으며 S4 가 열려 있다고
    말하지 않는다 (§13.6 의 P10-31 읽기). OpenCV 가 없어도 family 거부가 먼저다 (exit 2).
18. **검출 규칙 (§6.2, TH5, TH6, AD-16).** 검출기는 `cv2.aruco.ArucoDetector` (4.11 에는 이것뿐) 에
    `DICT_APRILTAG_36h11`, `maxCorrectionBits 5` (4.11 기본은 0), `errorCorrectionRate 0.6`, `CORNER_REFINE_SUBPIX`,
    `detectInvertedMarker False`, 이미지마다 `minMarkerPerimeterRate = 80/max(W,H)` 이다. `params_dump` 는 OpenCV
    객체에서 다시 읽은 DetectorParameters 와 Dictionary 전부이고, 이미지마다 다른 rate 는 규칙 문자열로 적는다. 입력은
    PIL 로 8 bit 회색 (`L`) 으로만 바꾼다 (16 bit·float 모드는 exit 2). 반환 꼴 (ids `(N,1)`, `(N,)`, `None`, `(0,)`;
    corners 의 `(1,4,2)` 묶음) 은 adapter 가 하나로 맞춘다 (P10-T8). `u = x_cv + 0.5` 는 한 번만 하고 `corners_cv` 와
    `corners_uv` 를 둘 다 적는다 (AD-6). 사유는 처음 맞는 하나다: `out_of_dictionary` → `undeclared_id` (`--ids`) →
    `duplicate_in_image` (같은 id 가 두 번이면 그 id 의 모든 정상 검출) → `below_min_side` (가장 짧은 변 < 20 px) →
    받음. 다른 사전 (16h5, 25h9, 36h10) 의 검출은 `other_family`, 좌우 뒤집은 이미지의 36h11 검출은 `mirrored` 로 적고
    (모서리는 x → W−1−x 로 되돌림), 둘 다 `n_normal` 에 세지 않는다. `n_mirrored ≥ 1` 이고 `≥ n_normal` 이면
    `mirrored_input` 으로 exit 2 이고 출력 디렉터리가 없다. P10-T5 의 "15 px 태그는 below_min_side" 는 TH5 의 정의 (가장
    짧은 변) 로 읽었다: 정사각 15 px 태그는 둘레 60 px 라 OpenCV 가 내지 않으므로 테스트는 30 × 15 px 로 기운 인쇄 (가장
    짧은 변 14.6 px) 를 쓴다 **[ran]**. `centre_group` 은 360 이 `CropRecord.parent_frame` (모든 이미지에 CropRecord 가
    있어야 함), video·image_set 이 이미지 자신, 0C 가 capture group 이고, 그 밖의 frame set kind 는 exit 2 다.
    `path_as_given` 은 SOURCE 인자를 글자 그대로 적는다. Python API 에만 키워드 `backend=` 가 있고 (stand-in), 그 검출의
    `cv2_version` 과 `provenance.cv2` 는 `"stub:<name>"` 이라 cv2 실행으로 보일 수 없다. CLI 는 언제나 판 검사를 지난
    OpenCV 다.
19. **0C dataset 을 source 로 (§7.1, D18).** `manifest.json` 과 `build_config.json` 을 읽고, `config_hash(config)` =
    `manifest.provenance.config_hash`, `camera.mode = e57_pinhole` (`e57_spherical` 은 이름을 짚어 거부), `images/` 에
    manifest 가 적지 않은 이미지 없음, manifest 의 모든 이미지 바이트가 `manifest.provenance.source_assets` 의 sha256
    가운데 있음을 본다 (dataset 에는 이름별 이미지 digest 가 없어 집합 소속으로 본다). `images_sha256` 은 manifest
    이미지의 `{name: sha}` 에 대한 `sha256_tree_of` 다. 0B staging (`extraction_manifest.json`) 은 이름을 짚어 거부한다.
    이 검출을 `triangulate --sfm` 에 주면 exit 2 이고 `--e57-dataset` (M1b) 를 짚는다.
20. **`site tag-sheet` (§6.3, D19; PQ2 는 PO 확인).** 쪽마다 태그 하나의 SVG (mm 단위, `viewBox` 1 단위 = 1 mm) 다. 칸은
    `generateImageMarker(dict, id, 8, borderBits=1)` 의 8 × 8 이고, 흰 여백은 사방 2 칸 (12 칸 정사각 안에는 다른 것이
    없음), `T<n>.c0..c3` 은 여백 밖에 cv2.aruco 순서로 (c0·c1 위, c3·c2 아래), id 와 100 mm 막대가 있다. AprilRobotics
    PNG 의 180° 번호는 쓰지 않는다 (P10-3). `--page A4`·`A3` (세로) 는 여백 정사각이 폭에 맞아야 하므로 검은 변의 최대는
    A4 140 mm (`:3221` 과 같음), A3 198 mm 이고, 높이도 띠 (22 + 12 + 20 mm) 를 담아야 한다. 모자라면 exit 2 이고
    메시지가 맞는 최대 변을 적는다. `--page` 를 빼면 쪽이 태그에 맞춰지고 `page: "fit"` 로 적는다. §7.1 의 예
    `--side-mm 200` 은 그 경우에만 인쇄된다. `notes[0]` 은 언제나 Q4 의 고정 문장 "인쇄한 검은 테두리 한 변과 100 mm
    막대를 자로 재서 site.yaml 에 적는다" 이고, id 186·314·487·548 이 있으면 AD-16 의 인쇄 비권장 문장이 뒤따른다. id ≥
    587, 같은 id 두 번, 모르는 page 나 소문자 `a4`, 0 이하이거나 유한하지 않은 변은 OpenCV 를 부르기 전에 exit 2 다 (id
    587 은 OpenCV 에서 `cv2.error` 다 **[ran]**).
21. **`ingest tags triangulate --sfm` 의 순서 (§8.2, Q47, Q51).** (1) DET_DIR·SFM_DIR 이 디렉터리이고 트리 거부를 지남.
    (2) DET_DIR 에 `tag_detections.json` 이 없으면 미완료로 exit 2 (P10-T118 의 소비자 반), SFM_DIR 에는 `sfm.json`. (3)
    출력 id (3 항) 와 이미 있는 출력의 거부. (4) 해석과 결속: 검출 레코드의 sha 가 해시한 값과 같음,
    `source.kind e57_dataset` 은 exit 2, frame set 은 검출 레코드의 `inputs[role=source].path_as_given` (절대 경로는
    그대로, 상대 경로는 현재 폴더 기준; PQ3), 그 frame set 도 트리 거부를 지나고 `frameset.json` 의 sha 가
    `source.record_sha256` 과 같으며 `check_frameset` 을 지남, `frameset_id`·`images_sha256` 이 검출·frame set·SfM 에서
    같음, `check_sfm(..., images_sha256=)`, 검출의 이미지가 frame set 의 이미지와 sha 까지 같음, 이미지마다
    `centre_group` 이 triangulate 의 규칙과 같음. (5) kind (Q47): `video`·`image_set` 은 이미지마다 광학 중심,
    `video360` 은 `parent_frame` 마다, `combined` 는 exit 2 ("the rules for a combined frame set … are M3-b's (P10-32,
    Q47)"), 그 밖은 Q47 을 짚는 exit 2. (6) text 모델: `images.txt` 의 모든 이름이 frame set 의 이미지이고, 모든 camera
    가 PINHOLE 이나 SIMPLE_PINHOLE 인지를 어느 K 도 읽기 전에 본다 (P10-T22; `colmap_io` 는 SIMPLE_RADIAL 을
    SIMPLE_PINHOLE 처럼 읽는다). (7) 360 이면 TH7–TH10 을 계산해 그 한 줄을 곧바로 내고, 하나라도 실패하거나 정의되지
    않으면 모든 값을 담은 한 메시지로 exit 2 다 (Q49, P10-T126). (8) 등록된 이미지마다 검출 레코드의 크기 = camera 크기
    (P10-T23). 이 검사가 360 판정 뒤의 "검출 단계 거부" 다. (9) 받은 검출 → 태그 gate → CSV (받은 태그 ≥ 1 일 때만) →
    `tags.json`. 다시 해시는 두 레코드 파일, `frameset.json`, 모델 (`model_digest`), frame set 의 모든 이미지다.
22. **0 검출과 Q51 의 "뒤에서 exit 2" (D9).** §7.1 은 CSV 를 "받은 태그 ≥ 1 일 때" 내고 거부된 태그를 기록한 exit 0
    이라고 한다 (`:2156`). 그래서 받은 태그가 0 이면 exit 0 이고 `tags.json` (모든 태그와 사유, `outputs []`,
    `members []`) 만 쓰며 CSV 는 없다. Q51 의 "0 검출 … 로 뒤에서 exit 2 가 되어도" 는 조건문으로 읽었다 (exit 2 를
    요구하지 않음). 360 한 줄은 어느 쪽이든 먼저 나온다. P10-T126 의 변이 (판정을 검출 처리 뒤로) 는 0 검출에서는 줄이
    여전히 나오므로, 두 테스트가 순서를 본다: 그 줄이 출력의 첫 줄이고, 360 판정 뒤의 검출 단계 거부 (이미지 크기
    불일치) 에서도 TH7–TH10 의 모든 값을 담은 그 줄이 거부 앞에 나온다 (§12.3).
23. **TH7–TH10 의 계산 (D12; 값 그대로).** TH7: 등록된 모든 crop 의 fx·fy·cx·cy 마다 `|K_model/K_crop − 1|` 의 최대
    (SIMPLE_PINHOLE 은 fx = fy = f). TH8: CropRecord 순서의 view 마다 등록 수를 가장 많이 등록된 view 의 수로 나눔 (0 개
    view 도 0 으로 셈). TH9: parent 를 처음 나온 순서로 두고, 등록 crop 중심의 평균 사이 거리의 중앙값 (`median_step`)
    으로 parent 안 퍼짐을 나눔. 등록 parent 가 둘 미만이거나 중앙값이 0 이면 null 과 사유
    (`fewer_than_two_registered_parents`, `zero_median_step`) 이고 `rig_inconsistent` 로 거부한다 (fail closed). TH10:
    Q3 (a). `R_cam_i_from_pano` 는 rig config 와 같은 `CropView.R_scanner_from_cam` 으로 만들고, ref 는 CropRecord
    순서의 첫 **등록** crop, p50·p95·max 는 `numpy.percentile` (linear) 이며, parent 안 쌍별 최대는
    `rot_pairwise_max_deg` 의 진단이다. 등록 crop 이 하나도 없으면 모든 값이 정의되지 않고 사유 셋이 모두 나온다.
    등록되지 않은 파노라마는 레코드와 메시지에 이름이 나오고, 그것만으로 TH8 이 실패하지는 않는다 (모든 view 가 crop
    하나씩 잃는다). 한 줄의 꼴 (한 줄을 여기서만 나눠 적음):
    `360 preconditions (TH7-TH10): TH7 max |K/K_crop - 1| … (limit 1e-06);` `TH8 min view completeness … (limit 0.9);`
    `TH9 max panorama centre spread … (limit 0.05);` `TH10 rot_disagreement_deg p50 … p95 … max … (limit 0.5);`
    `registered n/N crops, m/M panoramas; pass|refused`. 거부 메시지는 모든 값과 한계, TH7 의 가장 나쁜 crop·변수, TH8
    의 가장 나쁜 view `n_reg/n_max`, TH9 의 중앙 step, TH9·TH10 의 한계를 넘은 파노라마와 그 값 (20 개 뒤는 "+N more"),
    등록되지 않은 파노라마를 적는다. frames.txt·rigs.txt 는 읽지 않는다 (P10-T20).
24. **COLMAP text 읽기 (D11).** `minegs/tags/colmap_text.py` 는 `cameras.txt` 와 `images.txt` 만 읽는다
    (`colmap_io.read_model` 은 `rigs.txt`·`frames.txt` 를 맨 `int()` 로 읽으므로 쓰지 않는다). `images.txt` 는 COLMAP 의
    `ReadImagesText` 규칙 (머리 줄, 해석하지 않는 POINTS2D 줄, 이름은 줄의 나머지) 이고 `colmap_io` 의 `Camera`·`Image`
    를 다시 쓴다. 해석 오류는 모두 파일과 줄을 짚는 ContractError 다 (유한하지 않은 camera 값 포함).
25. **태그 gate 와 진단 (D13, AD-2–AD-4).** 모서리는 광선 최소제곱으로 시작해 px 단위 Gauss–Newton (연속 좌표, step
    halving) 으로 풀고 `.ctr` 은 네 모서리 평균이다. TH2 의 중심 위치는 이미지의 camera 중심이거나 파노라마의 등록 crop
    중심 평균이다. TH3 은 서로 다른 중심에서 `.ctr` 로 가는 광선 사이 최대 각, TH4 는 AD-2 대로다. 태그는 값이 실패한
    gate 만 실패한다. 중심이 둘 미만이면 모든 값이 null 이고 사유 `too_few_centres` 다. 중심은 둘 이상인데 점이 정해지지
    않으면 (평행 광선) null 과 `degenerate_rays` 이고 `max_angle_deg` 는 관측 광선 방향에서 온다. 진단 정의 (계약이
    정하지 않음): `loo_ratio_max` 는 중심 하나씩 빼고 다시 삼각측량한 RMS 를 전체 RMS 로 나눈 최대 (전체 RMS 가 정확히 0
    이면 1.0, 중심 셋 미만이면 null `fewer_than_three_centres`). `ctr_sigma_pred_mm` 은 모서리 fit 마다 0.5 px 를 전파해
    `Σ_ctr = ΣΣ_j/16` 의 1000·sqrt(trace). `side_lengths_m` 은 c0c1·c1c2·c2c3·c3c0. `elevation_range_deg` (§6.4 가
    이름만 둠) 는 관측한 파노라마에서 `.ctr` 로 가는 광선의 고도 (그 파노라마 frame, z 위) 의 최대 − 최소이고
    video·image_set 에서는 null `not_360` 이다. SFM_INTERNAL 레코드의 `side_lengths_m`·`ctr_sigma_pred_mm` 은 SfM
    단위이고 레코드의 `frame` 이 단위 체계를 적는다 (TH12 "SfM 센서는 기록만", `:1575`; §12.6 의 PQ4). 등록되지 않은
    이미지에만 받은 검출이 있는 태그는 `n_centres 0` 과 `too_few_centres` 로 `tags[]` 에 남는다. 거부된 태그의 console
    줄은 RMS 의 경우 "id 중복 또는 자세 불일치 의심" 을 적는다. `preconditions.360` 은 video·image_set 에서 null
    `not_360`, `e57` 은 null `pose_source_colmap_sfm` 이다.
26. **SE3·배치·반사 라이브러리 (§6.11 의 공유, `minegs/site/fit.py`).** SE3 는 모든 점의 scale 없는 Umeyama 다 (RANSAC
    없음, TH16; `align_correspondences` 는 쓰지 않는다). 점 셋 미만이거나 퇴화면 ContractError 다. `reflection_test` 의
    정상 RMS 는 SE3 fit 의 값이고 반사 RMS 는 det −1 인 직교 사상의 최소제곱 (numpy; `SE3`·`Sim3` 은 det −1 을 거부한다)
    이며, 반사 RMS 가 엄격히 작을 때만 `mirror` 다. LOO 는 점 넷 이상에서 한다. `layout` 은 중심을 뺀 점의 특이값/√n 을
    σ_k 로 쓰고 (AD-5), 실패한 모든 규칙을 적는다 (`too_few_control_tags`, `chainage_coverage_below_min`,
    `near_collinear`, `near_coplanar`; `failed_rules` 는 `n_control`, `coverage`, `s2_s1`, `s3_s1`, `sigma3`). 점이 모두
    겹치면 비율은 None 이고 모양 규칙이 모두 실패한다. `near_collinear`·`near_coplanar` 의 메시지는 맞은편 벽·다른
    높이·천장에 통제 태그를 더하라고 한다. TH15·TH16 의 값은 `DATUM_THRESHOLDS` 한 곳에서 읽는다. M1b 의 register-check
    와 M2·M3·M4 가 같은 모듈을 쓴다. P10-T46 의 글자 배치는 저장소 밖 `probe_layout` 의 기하라 (`:2364`, §15 는 이름만)
    TH15 의 규칙으로 다시 만들었다 (PO 확인; §12.6 의 PQ5): 통제 여덟을 두 대칭 ±1 무늬에 두어 σ_k 가 정확히 진폭이 되게
    하고, 글자마다 통과한 규칙은 한계에서 10 % 이상 위, 실패한 규칙은 10 % 이상 아래다. A (70 m, ±2.5 m, ±0.8 m) 통과; B
    (±0.4 m, ±0.2 m) s2/s1 = 0.0175 만 실패; C (한쪽 벽, 높이 ±1.0 m, s2/s1 0.044) s3/s1 과 σ3; D (앞 절반) 덮음 0.457
    만; E (두 벽, 높이 하나) s3/s1 과 σ3; F 통과; G (10 m 파일럿, σ3 0.05 m) σ3 만 (s3/s1 0.0156 은 통과); H (70 m 의 양
    끝, σ1 31.5 m, σ3 0.12 m) s3/s1 = 0.0038 만; H2 (σ3 0.25 m) 통과; I (10 m, σ3 0.6 m) 통과. 테스트는 글자마다
    `failed_rules` 를 정확히 단언하므로 하위 규칙 하나를 빼면 바로 그 글자의 경우만 뒤집힌다.
27. **`site datum-check` 의 순서와 읽기 (D20, D21).** site.yaml 을 읽음 → 빠진 datum 핀을 모두 한 exit 2 메시지에 짚음
    (`datum.e57_dataset`, `datum.reference_cloud`, `datum.e57_tags` 또는 picked, `datum.centerline`, basis survey 면
    `datum.survey`; M1a 만 있는 파일럿의 기대 기록, `:216-224`) → id 입력의 sha256 (3 항) → 이미 있는 출력의 거부 →
    datum 입력의 핀만 검사 (`verify_pins(only=…)`; 센서 핀은 보지 않음) → 소비자 검사 → 측량·picked CSV → E57 쪽 → fit
    (basis survey) → 배치 → centerline → 출력 → 통과하고 `--out-root` 가 있을 때만 publish. `--out-root` 가 없으면
    보고만 찍고 쓰지 않는다. 종료는 0·2 뿐이고 OpenCV 가 없어도 4 가 아니다. 계산한 모든 숫자 (E57 변, 측량 대각, fit
    잔차와 LOO, 검사 잔차, Sim(3), 반사, 통제마다 chainage·lateral 이 있는 배치, 분할 태그마다 centerline 거리, 구간,
    PnP 수, template) 를 거부 전에 찍는다. 기본값으로 정한 읽기 (PO 확인 표시는 그 항목에): 측량 CSV 의 행이 `tags.ids`
    밖 태그를 적으면 exit 2. NEU 는 x·y 를 바꿔 ENU 로 적는다. `projected_grid` 는 `c + (p − c)/k` 이고 c 는 모든 측량
    행의 평균, p 는 xyz 전체다 (PO 확인). 선언한 k 가 (0.99, 1.01) 밖이면 datum-check 가 `grid_scale_out_of_range` 로
    거부한다. 대각은 c0c2·c1c3 의 완성된 것만 쓰고 (TH13: 길이 15 mm, 두 대각 중점 10 mm; picked 는 TH14 40 mm), 대각
    짝이 없는 측량 모서리는 "not used" 로 찍고 PnP 에 넣지 않는다 (AD-22). 분할의 모든 태그는 E57 쪽에서 받아들여져
    있어야 하고 빠지거나 거부된 태그는 `missing_split_tag` 로 이름이 나오며 교집합으로 지우지 않는다 (`:1904`, P10-T43).
    TH12 의 `side_err_mm` 은 |오차| 가 가장 큰 변의 부호 있는 오차 (mm) 이고, picked 에서는 `{}` 다 (TH12 는 삼각측량한
    변에 대한 것). picked 의 `picked_in_sha256` 은 결속한 reference cloud 의 `reference_TLS_GLOBAL.ply` sha256 이어야
    하고 CSV 를 해석하기 전에 본다 (P10-T48). basis survey 의 fit 은 통제 `.ctr` 의 survey → TLS_GLOBAL SE3 이고 gate 는
    모든 통제의 LOO < 0.10 m (실패한 태그를 모두 짚음), `mirror` 면 X=북/Y=동 을 짚는 `axis_order`,
    `|s_sim3 − 1| > 0.01` 이면 단위나 grid 축척을 짚는 `unit_or_grid_scale` 이다. `check_residual_m` 은 |SE3(측량 검사
    `.ctr`) − E57 검사 `.ctr`| 다. 배치와 TH19 는 E57 쪽 `.ctr` 에서 잰다 (그 레코드로 TLS_GLOBAL 이고 fit 과 무관하며
    강체 fit 은 σ 를 바꾸지 않는다; PO 확인). chainage 와 3D 거리는 `Centerline.project` 에서 오고, `lateral_m` 은 그
    chainage 의 단면 frame y 축 방향 부호 있는 거리다 (§6.9 가 이름만 둠). `Centerline.from_csv` 의
    ValueError·IndexError·KeyError 는 exit 2 로 감싼다. 출력 CSV: basis survey 의 통제·검사 CSV 는 SE3 로 옮긴 측량
    `.ctr`, basis e57 은 E57 `.ctr` 다. PnP (AD-22): basis survey 는 완성된 대각의 측량 모서리를 SE3 로 옮긴 것
    (태그마다 2 또는 4 행, `survey`), basis e57 삼각측량은 E57 의 네 모서리 (`e57_triangulated`), basis e57 picked 는
    완성된 대각의 picked 모서리 (`picked_by_human`) 다. basis survey 에 picked E57 쪽이면 측량 모서리를 쓴다 (AD-22 (a);
    (c) 는 basis e57 에만, §13.5 12). `target_ranges_m` (D21) 은 통제 chainage 의 `[ch − 0.5, ch + 0.5]` 합집합이고
    겹치거나 맞닿은 구간을 합치며 (DatumRecord 는 오름차순, 서로소, `lo < hi`), 수는 `repr(float)`, 꼴은
    `eval register --target-ranges-m` 의 `lo:hi,…` 다. `register_command_template` 는 자리표시자만 쓰고 (사용자 경로
    없음) ICP·gate 옵션이 없다 (AD-32). `inputs[]` 의 `path_as_given` 은 site.yaml 의 문자열 그대로이고 site.yaml 자신은
    입력이 아니다. `survey.k` 는 `local_ground` 에서 null, `survey.frame_label` 은 site.yaml 에 없으면 null
    `not_declared`, 0C `dataset_id` 는 그대로 옮기는 키다.
28. **G1 장면의 읽기 (§10.2; PO 확인).** G1-M1a-geom (`:2476-2484`): 갱도 x ∈ [0, 70], y ∈ [−2.5, 2.5], z ∈ [0, 4]; 벽
    태그는 x 순서로 `y = +2.5` 와 `−2.5` 를 번갈아 (첫째가 +2.5) 서 있고, 천장 태그는 아래를 보며, z ~ U(0.8, 3.0) 은
    seed 의 생성기에서 태그 순서로 뽑는다. camera 는 모두 `y = 0`, `z = 1.5` m 에서 계약의 간격으로 x ∈ [0, 70] 을
    지난다. Theta crop 은 수평 (pitch 0) yaw `k·45°`, iPhone 은 `k // 8` 이 짝수인 프레임에서 +45°, 아니면 −45°, E57
    station 은 정육면체의 여섯 면이다. 보임은 네 모서리가 앞에 있고 이미지 안, 투영한 가장 짧은 변 ≥ 20 px, 태그 법선과
    camera 방향의 각 ≤ 70° 다. 광학 중심 (TH2) 은 Theta 파노라마, iPhone 프레임, E57 station 이다. **받은 비율은 그 run
    의 seed 를 합한 "받은 태그 / 보이는 관측이 하나 이상인 태그" 다** (계약의 근거 100/96/78/96 % 는 capture 마다 20
    seed 의 비율 하나다). seed 마다의 비율은 찍기만 하고 판정하지 않는다. 이 재구성에서 iPhone 의 seed 마다 비율은 seed
    0–19 에서 0.65–0.91 (최대는 seed 17 의 21/23, 합 0.806) 이고, seed 마다로 읽으면 seed 9·10·13 이 0.70 아래다
    **[ran]** (§12.6). CI 의 seed: Theta 영상 `(0,)`, Theta 스틸과 E57 `(0, 1, 2)`, iPhone `(0, 1, 2, 3, 4)`. 20 seed 의
    값은 §12.5 다. G1-M1a-img (`:2485-2488`): 10 m 구간, 태그 여섯 (id 0, 13, 21, 99 (천장), 300, 586; AD-16 의 넷은
    피함), 무늬를 `cv2.warpPerspective` 로 4× supersampling 한 뒤 면적 평균, σ 0.7 px 의 GaussianBlur, N(0, 2 DN),
    uint8. 검출은 M1a 의 backend 와 adapter 다. fixture 전제 (품질 임계값이 아님): 같은 보임 규칙으로 중심 셋 이상에
    보이는 모든 태그가 받아들여져야 하고, 그래서 허용치를 빈 집합에서 판정하지 않는다 (V-T50 의 "등록 ≥ L" 선례). CLI
    연결 하나: 2400 × 1200 equirect 파노라마 다섯 → `ingest video frameset --kind video360` (폴더) → 참 자세를 알려진
    Sim(3) (s 0.37) 으로 옮긴 stand-in SfM → CLI `ingest tags detect` (실제 OpenCV) → CLI
    `ingest tags triangulate --sfm` (첫 줄이 TH7–TH10, `pass`) → `load_targets_csv` 가 `targets_SFM_INTERNAL.csv` 를
    `tags.json` 과 비트까지 같게 읽음 → 5 열 CSV 둘로 CLI `eval register --basis known_target` 이 exit 0 이고 축척과
    변환을 되찾음. G1-M1a-360-real (`:2498-2501`): V-T50 의 합성 방 (`tests/visual_scene.py`, 고치지 않음) 의 파노라마
    30 장을 PNG 폴더로, Theta preset convention (V-T50 이 그 방의 GPano 파노라마가 맞는다고 보인 convention) 으로
    `ingest video frameset --kind video360 --hamming -1 --blur 0 --size 400` →
    `ingest video sfm --fix-intrinsics --no-gpu` (실제 COLMAP 4.0.4, global mapper) → `ingest tags detect` (방에 태그가
    없어 0 검출) → `ingest tags triangulate --sfm`. 단언은 구조뿐이다: COLMAP 판 정확히 4.0.4, `fix_intrinsics` true,
    파노라마 30 × crop 8, 테스트 자신이 `frames.txt` 와 `images.txt` 를 읽어 크기 8 인 rig frame 30 개 (각각 한
    파노라마의 crop) 를 찾음, TH7–TH10 줄이 triangulate 의 첫 줄, TH7 의 모든 `k_check` 값이 정확히 0, exit 0 과 `pass`,
    `rot_disagreement_deg` 는 float 으로 기록만. 하나라도 어긋나면 실패 메시지가 "STOP (… report, never a tolerance,
    never a threshold change)" 와 모든 숫자를 적는다.
29. **P10-T124 메타 테스트 (§9 머리 `:2309`, `:2442`).** `tests/test_phase10_exit_codes.py` 는 M1a 의 모든 negative
    경로가 §7.1 의 그 명령의 코드 (validate {0,2,3}, tag-sheet {0,2,4}, datum-check {0,2}, detect {0,2,4}, triangulate
    {0,2}, eval register 의 P10-19 {0,2}) 로 끝나고 exit 1 과 traceback 이 없음을 본다. CliRunner 는 traceback 을
    숨기므로 `res.exception` 이 `SystemExit` 가 아니면 실패한다. 정한 경로 49 개 (exit 3 하나, exit 4 셋, OpenCV 가
    없어도 4 가 아닌 둘 포함), 명령이 읽는 모든 파일 × 손상 여덟 가지 (비움, 반으로 자름, binary, 첫 소수 → `nan`, 첫
    소수 → 글자, 첫 줄 지움, 줄 되풀이, 지움) 를 핀을 다시 맞추어 (그렇지 않으면 핀이 먼저 멈춘다), tag-sheet 의 옵션
    값과 detect 의 `--ids` 값, 실제 자식 프로세스의 거부 여섯, 그리고 `minegs/cli/site.py`·`minegs/cli/tags.py` 의 모든
    명령 본문이 `run_guarded` 를 부르는지의 정적 검사다. 모든 M1a CLI 테스트는 자기 종료 코드와 traceback 없음을
    단언한다. 있지만 읽을 수 없는 입력 (`OSError`: `PermissionError`, EIO) 은 `tags detect`·`tags triangulate` 처럼 exit
    2 다 (리뷰 2 회차): `site validate` 에서는 `load_site` (site.yaml) 와 `verify_pins` (핀마다; `load_set` 이 읽는
    레코드와 member 포함) 가, `site datum-check` 에서는 명령 전체가 그 파일을 이름 지은 `ContractError` 로 바꾸고,
    datum-check 는 아무것도 쓰지 않는다. 테스트는 `PermissionError` 를 patch 로 내므로 root 에서도 문다 (chmod 000 은
    root 를 막지 않는다).
30. **heavy profile 의 `ply_steps` (RD29, P10-35).** `heavy.yaml`, `heavy-base.yaml`, `heavy-appearance.yaml`,
    `heavy-depth.yaml` 의 `save_ply: true` 뒤에 같은 줄 `ply_steps: [15000, 30000]` 을 더했다 (네 profile 은 여전히 두
    request 만 다르다). Phase 4 표시 소절은 없다 (Q40). `ply_steps` 는 렌더와 무관하고 목록 그대로 trainer 에 넘어간다.
31. **extra 와 CI (D23, D24).** `pyproject.toml` 에 `tags = ["opencv-python-headless>=4.11,<4.12"]` 를 더했다 (§14.1).
    `all` 에 `tags` 를 넣었다: pip 26.3 의 `--dry-run --ignore-installed` (core + 모든 extra + tags, pdal 없이,
    `--only-binary=:all:`) 가 Python 3.10 에서 opencv-python-headless 4.11.0.86·pycolmap 4.2.1·numpy 2.2.6, 3.11 에서
    4.11.0.86·4.2.1·numpy 2.4.6, 3.12 에서 4.11.0.86·4.2.1·numpy 2.5.5 로 풀었고, pdal 을 넣은 3.11 (pdal 3.5.5 sdist)
    에서도 opencv 4.11.0.86 이었다 **[ran]**. CI core job 의 설치 (core + e57 + export + dev + tags + `==4.11.0.86`) 는
    4.11.0.86·numpy 2.4.6 으로 풀었다 **[ran]**. marker 는 `m1a_360_real`, 변수는 `MINEGS_REQUIRE_M1A_360_REAL=1`, job
    은 `m1a-360-real` 이다 (`visual_real` 을 다시 쓰면 visual-real job 안에서 돌아 따로 된 job 이 아니다).
    `tests/conftest.py` 끝에 hook 둘을 더했다 (기존 hook 과 1–233 행은 바이트 그대로): `-m` 이 marker 를 긍정으로 이름
    짓지 않으면 그 항목을 deselect 하고, 변수가 있으면 colmap (판이 정확히 4.0.4, `global_mapper`) 과 `require_cv2()` 가
    안 될 때 collection 을 `pytest.UsageError` 로 실패시킨다 (skip 아님; cv2 는 변수가 있을 때만 import). 그래서 core
    job 의 `-m "not viz and not visual_real"` 과 visual-real job 의 `-m visual_real` 은 그 줄을 바꾸지 않고 360-real
    항목을 뺀다. 이 conftest 추가는 계약이 이름 짓지 않은 테스트 기반 추가다 (§12.6). job `m1a-360-real` 은 visual-real
    job 의 COLMAP 4.0.4 방법과 cache key 를 쓰고, cache 를 restore 만 하며 (miss 면 저장 없이 빌드, 두 job 이 한 key 를
    저장하려 다투지 않게), `.[dev,e57,export,tags]` + `opencv-python-headless==4.11.0.86` + CPU torch 를 설치하고,
    `MINEGS_REQUIRE_M1A_360_REAL=1 pytest -m m1a_360_real -v -s` 를 `timeout-minutes: 90` 으로 돈다 (차가운 COLMAP
    빌드는 apt 133 s + 빌드 649 s, `docs/PHASE9_CONTRACT.md:2222-2223`; crop 240 개의 SfM 은 rig 묶음으로 sequential
    match 가 4–5 배라 5–20 분으로 추정, `:2888`, `:2908`). 계획의 core job CLI smoke 줄은 더하지 않았다 (`ci.yml` 의
    변경을 작게; 같은 경로는 P10-T124 테스트가 돈다).

**M2.** M2 는 §13.9 의 "P10-39" 와 PO 답 (2026-12-26, §13.10 의 답 1) 을 구현한다. P10-40 과 P10-41 에서는 site.yaml 의
구조만 넣는다. 열린 질문 Q63, Q69, Q70, Q88, Q89 는 기본값 (a) 를 따른다. 계약이 정하지 않아 M2 가 고른 읽기에는
**PO 확인** 을 붙였고, 그 목록은 §12.6 의 "M2" 에 다시 모았다. 문서 줄은 base `e3acd74` 이고, M2 가 더한 코드는 파일과
함수 이름으로 적는다.
1. **모듈 자리.** K2 의 레코드 모델 둘은 `minegs/site/k2_records.py` 에 있고 자기 목록 `K2_RECORD_MODELS` 를 갖는다.
   `minegs/site/records.py` 의 `RECORD_MODELS` 는 M1a 의 목록이고 기존 테스트가 그것을 fixture 와 견주므로 늘리지
   않았다. 같은 까닭으로 `minegs/site/load.py` 의 `RECORD_FILES` 도 그대로 두고 `K2_RECORD_FILES` 를 따로 두었다. LAS 와
   LAZ 의 판독은 `k2_las.py`, 가져오기와 K2 점군 PLY 의 쓰기·읽기는 `k2_cloud.py`, 정합은 `k2_register.py` 다. SE3,
   배치, 반사는 M1a 의 `fit.py` 를 쓰고, 태그 대각의 검사와 centerline 투영은 `datum.py` 의 함수를 고치지 않고 불러
   쓴다. laspy 와 lazrs 는 `ingest k2 cloud` 가 돌 때 함수 안에서만 import 한다. 그래서 `minegs --help`,
   `site validate`, `ingest k2 register` 는 laspy 없이 돈다.
2. **조각으로 쓰는 구성 파일 (AD-14, RD52).** `publish_set` 의 구성 파일은 지금처럼 bytes 이거나, bytes 조각을 차례로
   내는 함수 (`MemberStream`) 다. 함수이면 조각을 집합 디렉터리의 임시 파일 `.<이름>.<hex>.partial` 에 쓰면서 sha256 을
   계산하고 fsync 한다. 그 다음 모든 입력을 다시 해시하고, 바뀐 것이 없을 때만 이름을 붙이고, 레코드를 마지막에 낸다.
   예외가 나면 임시 파일까지 모두 지운다. bytes 로 준 구성 파일의 순서는 M1a 때와 같고 기존 테스트가 그대로 통과한다.
   이름은 hard link 로 붙인다. hard link 가 없는 디스크에서는 다 쓴 임시 파일을 `open("xb")` 로 새로 만든 이름에
   복사한다. 이 읽기는 §13.9 의 순서 (`:5458-5459`) 를 그대로 지키지만, 그런 디스크에서는 쓰는 동안 자리가 두 배 든다
   (PO 확인). 쓰기의 `OSError` 는 거부로 바꾸고, 조각을 내는 쪽의 예외는 그대로 지나간다.
3. **출력 id.** M1a 3 의 `output_id` 를 쓴다. `k2_` 는 LAS 파일의 sha256 과 parameters `{unit}` (`"m"` 또는 null) 이다.
   그래서 헤더가 미터인 파일을 `--unit m` 을 적어서 한 번, 적지 않고 한 번 가져오면 내용이 같은 집합이 둘 생긴다.
   `k2reg_` 는 `k2_import.json` 과 picked CSV 의 sha256, site.yaml 이 핀한 `datum.json` 과 centerline 의 sha256, 그리고
   parameters `{sensor_id, split_sha256, tag_spec_sha256, picked_in_sha256}` 이다. site.yaml 의 sha256 은 넣지 않는다
   (AD-13).
4. **`ingest k2 cloud` 의 순서 (§8.1).** `--unit` 의 값 → 경로 (UTF-8 이 아닌 이름, 폴더, 없는 파일의 거부) → AD-26 →
   laspy (exit 4) → 파일의 sha256 과 출력 id → 이미 있는 출력의 거부 → 헤더와 형식 → LAZ 이면 lazrs (exit 4) → 단위 →
   축척, offset, 점 수 → 점을 `CHUNK_POINTS` (1,000,000) 개씩 읽어 씀 → 읽은 점 수와 헤더의 비교 → 파일을 다시 해시 →
   이름 → 레코드. 화면에는 publish 뒤에 네 줄 (점 수, 형식, 단위의 근거, 출력 자리) 이 나온다. 폴더를 주면 그 안의
   `.las`·`.laz` 이름을 적으며 파일을 지정하라고 하고, 그런 파일이 없으면 S3 을 짚으며 LAS 로 내보내라고 한다. UTF-8 이
   아닌 경로는 `ingest k2 register` 도 (K2_DIR, `--picked`, `--out-root`) 아무것도 읽기 앞에 거부하고 이름을 바꾸라고
   한다. JSON 레코드와 화면이 그런 이름을 담지 못해서, 그 거부가 없으면 점군을 다 읽고 쓴 뒤에 traceback 으로 끝난다
   **[ran]**. 한글 Windows 에서 만든 ZIP 을 Linux 에서 풀면 이런 이름이 생길 수 있다.
5. **단위의 판독 (§13.9 의 단위 표).** 유효한 GeoKeyDirectory (기록 34735) 가 하나 있으면 WKT 기록이 함께 있어도 GeoKey
   가 정한다. "읽을 수 없음" 은 이렇다: 좌표계 기록이 있는데 GeoKeyDirectory 가 없거나 (WKT 만 있는 파일이 그렇다) 둘
   이상임, 바이트 수가 8 + 8 × 키 수가 아님, 3076 이 없음, 3076 이나 4099 가 두 번 적힘, 값이 directory 밖에 저장됨,
   값이 0 이나 32767 임. 점 자료 앞의 어디든 (마지막 기록 뒤, 227 B 보다 긴 헤더 안, 다른 기록의 자료 안) 좌표계 기록의
   머리 (`LASF_Projection` 과 그 뒤의 NUL) 가 기록 목록에서 찾은 것보다 많이 있어도 읽을 수 없음이다. 기록의 수나 길이,
   헤더의 길이가 틀린 파일이 단위 기록을 숨긴 채 선언으로 들어오는 것을 막는다. 다른 기록의 글에 그 이름이 나오기만 한
   것은 세지 않는다. 미터가 아닌 단위는 GeoKey 와 그 번호를 적으며 거부하고, 9002 와 9003 에는 foot 과 US survey foot
   이라는 이름도 적는다. `las_geokey` 의 `note` 는 고정 문장 "LAS 헤더의 GeoKey 3076 이 9001 (미터)" 이다 (PO 확인).
   좌표계의 종류를 적는 GeoKey 1024 는 보지 않는다 (PO 확인).
6. **점을 읽기 앞의 검사.** 판, 점 형식, 압축 비트, 기록 길이가 다르면 찾은 값을 적으며 거부한다. PLY 는 3DGS PLY 인지
   점군 PLY 인지 짚고, 그 밖의 파일은 접미사를 적는다. 점 수가 0 인 파일은 따로 거부한다 (PO 확인). 크기 규칙만으로는 빈
   LAS 가 지나가기 때문이다. 축척과 offset 은 유한해야 하고, 그 둘로 만든 가장 큰 좌표도 유한해야 한다. `.las` 는 파일
   크기가 헤더와 정확히 맞아야 한다.
7. **LAZ (PO 확인).** 점을 읽기 앞에 laszip 기록과 압축 조각의 표를 헤더와 견준다: laszip 기록이 하나이고 그 항목이 점
   형식 3 의 셋 (종류 6, 7, 8, 크기 20, 8, 6 B) 인지, 표의 자리가 파일 안인지, 조각의 크기가 0 이나 "가변" 이 아닌지,
   조각의 수가 점 수에 맞는지, 그만큼의 조각이 파일에 들어가는지 (조각마다 첫 점 34 B 는 압축하지 않고 적는다). 항목의
   종류 한 바이트가 틀린 파일은 lazrs 가 오류 없이 다른 좌표로 읽는다. 점 수, 조각의 크기, 조각의 수가 서로는 맞고
   파일과는 맞지 않는 39 KB 파일에서는 lazrs 가 메모리 64 GB 를 달라고 하며 process 를 끝낸다 **[ran]**. 이 검사를 끄면
   표의 한 바이트가 틀린 파일 가운데 process 를 SIGABRT (exit −6) 로 끝내는 것이 있다. 검사를 두어도 여러 thread 를 쓰는
   기본 판독기는 조각 크기의 한 바이트가 틀린 파일에서 그렇게 끝났다 **[ran]** (자식 process 의 테스트). 그것은 예외가
   아니라서 exit 2 로 바꿀 수 없다. 그래서 검사를 앞에 두고 thread 하나인 판독기를 쓴다. 읽는 동안 나는 모든 예외는 "the
   file is cut or damaged" 로 시작하는 exit 2 다. lazrs 안의 panic 은 `Exception` 이 아니라서 형의 모듈 이름으로 가려
   같은 거부로 바꾼다. 표를 파일 끝에 따로 적은 LAZ 와 조각의 크기가 가변인 LAZ 는 거부된다.
8. **K2ImportRecord 의 내용.** `point_attributes` 는 점 형식 3 의 속성 이름의 고정 목록이다. 스캔 각도의 이름은
   `scan_angle` 로 적는다 (PO 확인). laspy 가 쓰는 이름에는 AD-25 의 패턴이 거부하는 낱말이 들어 있다. `sh_degree` 는
   null `not_3dgs` 이고, `has_panoramas` 와 `has_trajectory` 는 null `export_folder_not_read` 다. 두 물음의 답은
   `docs/PHASE10_K2_AUDIT.md` 에 있다. laspy 의 판은 레코드에 적지 않는다. §6.0 의 provenance 목록에 없기 때문이다.
   설치된 laspy 의 판을 검사해 거부하지도 않는다. §7.2 의 exit 4 는 판을 cv2 에만 적는다 (둘 다 PO 확인).
9. **화면과 레코드에 없는 것.** 좌표, offset, 경계 값, LAS 헤더의 글자, GPS 시각, 같은 폴더의 다른 파일은 화면에도
   레코드에도 없다. 거부 메시지도 offset 과 좌표의 값을 적지 않는다. laspy 가 손상된 파일에 대해 스스로 내는 말은 화면에
   나오지 않게 했다 (lazrs 의 panic 문장은 §12.6). `ingest k2 register` 도 태그와 점의 좌표를 찍지 않는다. 태그마다 찍는
   것은 chainage 와 잔차다. 레코드에는 §6.0 대로 준 경로가 남고, 정합 레코드의 `T` 에는 TLS_GLOBAL 의 평행이동이 들어
   있다. 그래서 실데이터의 레코드는 commit 하지 않는다.
10. **SiteRecord 1.1 (P10-39, P10-40, P10-41).** 파일은 자기가 적은 판으로 검사하고 다른 판으로 옮기지 않는다. minegs 는
    site.yaml 을 쓰지 않는다. `site validate` 의 마지막 줄이 그 판을 적으며, 받아들인 1.0 파일의 출력은 base 와
    바이트까지 같다 **[ran]**. 거부 메시지에서는 태그 핀의 자리 이름만 파일에 적힌 대로 바뀌었다 (예:
    `datum.e57_tags.sha256` 대신 `datum.e57_tags.picked.sha256`). 1.0 이라고 적은 파일에 1.1 의 key 가 있으면 그 key 를
    짚어 거부하고, 빈 목록이나 null 로 적어도 key 가 있는 것이다. `k2_import`, `k2_registration`, `tags.picked` 는
    `xgrids_k2` 센서만 가질 수 있고 `combined` 행도 가질 수 없다. `scanner_assisted[]` 의 `row_id` 는 센서와 조합의 id
    와 같은 규칙 (정규식, AD-25) 을 따르고 어느 행의 id 와도 달라야 한다. `base` 는 role 이 `measured` 인 theta360 이나
    iphone 센서, `supervised_by` 는 `xgrids_k2` 센서다. 이 행의 핀도 다른 핀처럼 검증하고, profile 과 데이터셋의 관계는
    M3-b 가 본다. `dark_masks` 의 핀은 "defined by M3-b" 로 거부한다. 파일을 읽을 때 거부하므로 `site validate` 만이
    아니라 site.yaml 을 읽는 모든 명령이 exit 2 다. null 은 받는다. K2 센서의 `view_model` 은 1.1 파일에서 `none` 만
    받는다. 1.0 파일의 `k2_3dgs_import` 는 그대로 읽는다 (PO 확인).
11. **`site validate` 의 K2 결속.** `tags.picked` 와 `k2_import` 가 함께 핀되어 있으면 `picked_in_sha256` 이 그 import
    의 `k2_SOURCE.ply` 의 sha256 이어야 한다. `k2_registration` 이 핀되어 있으면 레코드의 `split_sha256` 이 site.yaml 의
    분할과 같은지 먼저 보고, 다르면 exit 3 이다 (PO 확인). M1a 15 는 exit 3 이 DatumRecord 의 분할뿐이라고 적었으므로,
    이 읽기가 거기에 하나를 더한다. 그 밖의 차이는 모두 한 exit 2 메시지에 적는다: `sensor_id`, import 레코드의 sha256,
    옮겨 적은 `cloud_sha256`·`files`·`unit_evidence`, picked CSV, `datum.record`. 레코드가 묶은 입력을 site.yaml 이
    핀하지 않아도 exit 2 다 (PO 확인).
12. **정합의 입력 (Q70).** 센서는 `k2_import` 핀이 K2_DIR 의 레코드와 같은 `xgrids_k2` 행이고, 없거나 둘이면 거부한다
    (PO 확인). `--picked` 는 그 센서의 `artifacts.tags.picked` 가 핀한 바로 그 파일이어야 한다 (PO 확인). 그래서
    site.yaml 은 1.1 이어야 하고, 1.0 파일이면 메시지가 그렇게 말한다. 통제 태그와 검사 태그는 모두 찍혀 있어야 하고
    (대각 하나 이상), 사진 태그는 빠져도 된다 (PO 확인). 빠진 태그를 조용히 빼지 않는다 (AD-27). `datum.*` 의 핀은 모두
    검증하고 다른 센서의 핀은 보지 않는다.
13. **`ingest k2 register` 의 순서.** 경로의 이름 (4) → site.yaml → AD-26 → `k2_import.json` 과 CSV 의 sha256 → 빠진 핀
    (`datum.record`, `datum.centerline`) → 센서와 CSV 의 핀 → 출력 id 와 이미 있는 출력의 거부 → 누수 검사 → datum 의
    핀과 분할 (다르면 exit 3) → import 집합 (점군을 다시 해시) → `picked_in_sha256` → datum 의 CSV 와 picked CSV →
    `.ctr` 을 만들 수 없는 통제 태그의 거부 → TH20 → TH14, 빠진 검사 태그, TH15, 반사 → 맞춤 → 점군 → 다시 해시 → 이름 →
    레코드. 누수 검사는 datum 의 통제 CSV 어디에든 검사 태그의 id 가 있으면 (따옴표로 묶였거나 다른 열이어도) exit 3
    이고, 핀의 sha256 을 견주기 앞에 본다. 뒤에 보면 그 자리에서 고친 CSV 가 exit 2 로만 보인다. M1b 의
    `site register-check` 도 같은 규칙과 순서로 본다.
14. **거부하는 것 (AD-20, TH14, TH15, TH20).** 통제 태그로 잰 Sim3 스케일이 1 에서 0.10 넘게 벗어나면 TH14, TH15,
    반사보다 먼저 거부한다. 메시지는 스케일, |s − 1|, 한계, import 가 적은 단위의 근거, mm·cm·ft·inch 를 적고, K2 의
    축이 뒤집혔는지와 CSV 에서 태그가 뒤바뀌었는지도 묻는다. 먼 두 태그의 id 가 바뀌어도 스케일이 움직이고, 짧은
    구간에서는 거울상도 그렇기 때문이다 (폭 5 m 갱도의 10 m 구간에서 통제 태그 다섯의 거울상은 스케일이 0.852 다)
    **[ran]**. 좌표가 너무 크거나 모두 같아서 스케일을 잴 수 없을 때도 같은 거부다. TH15 는 pinned `datum.json` 의
    `layout` 을 옮기지 않고 datum 의 통제 CSV 와 centerline 에서 다시 계산한다 (PO 확인). 반사는 배치가 TH15 를 지났을
    때만 거부 사유로 센다 (PO 확인). 평평한 배치에서는 반사와 정상 맞춤이 같은 잔차를 내고, 그 배치는 TH15 가 이미
    거부한다.
15. **재기만 하는 것.** 맞춤은 모든 통제 `.ctr` 의 SE3 이고 RANSAC 이 없다. 통제와 검사의 잔차, 통제의 LOO, Sim3 스케일,
    드리프트를 적고 어느 것도 거부나 보정에 쓰지 않는다. TH16 의 LOO 0.10 m 와 스케일 0.01 은 보지 않는다 (P10-T67).
    드리프트는 통제와 검사 태그의 오차 `T·p − q` 를 그 chainage 의 centerline 접선에 투영한 값의, chainage 에 대한
    기울기다. 상수항이 있는 최소제곱이고 표준오차의 자유도는 n − 2 이며, 양수는 K2 점군이 TLS 보다 길다는 뜻이다 (PO
    확인).
16. **MetricRegistrationRecord.** 점군은 레코드의 `T` 를 한 번 적용한 것이고 색과 순서는 그대로다. `k2_import` 블록은
    import 레코드의 sha256, 점군의 sha256, 원본 파일의 sha256 과 형식, 단위의 근거를 옮겨 적는다. picked CSV 의 sha256
    은 `inputs[]` 의 role `picked` 에만 있다 (PO 확인). 읽을 때마다 `sim3_diag.scale` 로 TH20 을 다시 보고, 이어서
    `gates` 의 값이 |s − 1| 과 같은지, `T` 가 강체인지, 태그가 두 번 나오지 않는지, 통제 목록이 `gates.layout` 과
    같은지, 두 목록이 chainage 순인지, 구성 파일이 `k2_TLS_GLOBAL.ply` 하나이고 picked 입력이 하나인지 본다. TH15 와
    반사의 판정도 datum 과 같은 모델이라 읽을 때 다시 본다. 다시 해시하는 입력은 일곱이다: `k2_import.json`,
    `k2_SOURCE.ply`, picked CSV, `datum.json` 과 그 CSV 둘, centerline.
17. **laspy 의 상한, extra, CI job (`:2767` 이 M2 에 넘긴 것).** extra 는 `k2 = ["laspy[lazrs]>=2.7,<2.8"]` 이고 `all`
    에도 넣었다. 더하기 직전의 dry-run 은 §12.5 에 있다. laspy 는 `laspy.lib.open_las` 로 연다. `laspy.open` 과 같은
    함수이고, 이름이 `open` 이면 텍스트 encoding 검사 (`tests/test_text_encoding.py`) 가 텍스트 열기로 센다. CI 에서 K2
    의 테스트를 도는 것은 core job `test` (Python 3.10–3.12) 다. job `m1a-360-real` 의 설치 줄에도 `k2` 를 더했다. viz
    job 과 visual-real job 의 설치는 바꾸지 않았고, 두 job 은 laspy 없이 모든 테스트 모듈을 collect 한다. 새 job 은
    없다.

### 12.3 negative test 대응 (§9)

(각 단계 PR 과 `claude/phase3-crop-rig` (P10-T21) 가 채운다. §9 의 P10-T 번호마다 테스트 이름과 규칙을 끈 변이의 결과를
적는다.)

**P10-T21 (crop-rig).** 테스트는 `tests/test_phase3_crop_rig.py` 의 다섯과 `tests/test_phase3_gate.py` 의 T3 이다.
* `test_build_frameset_names_each_crop_view_then_panorama_stem`: `build_frameset` 이 crop 을 새 이름으로 쓴다
  (레코드, `images`, 디스크, mask). stem 은 모두 다르다 (depth map).
* `test_both_rig_builders_use_the_view_prefix`: `rig_config_from_crops`, `rig_config_json`, `minegs ingest video rig`,
  그리고 `run_sfm` 이 backend 에 넘기는 rig config 의 prefix 가 모두 `<view>/<view>_` 다.
* `test_colmap_binds_one_frame_per_kept_panorama`: COLMAP 규칙을 적용하면 남긴 파노라마마다 크기 n_yaw 인 frame 이 하나
  이고, 거부된 파노라마의 frame 은 없다. 대조: 옛 prefix `<view>/` 는 옛 이름에도 새 이름에도 크기 1 인 frame 을 crop
  수만큼 만든다 (§12.2 2).
* `test_a_frame_set_written_before_p10_14_is_refused_before_sfm`: 같은 바이트를 옛 이름으로 다시 쓴 frame set 은
  `check_frameset` 을 통과하고, `run_sfm` 이 crop 이름·`P10-14`·`minegs ingest video frameset` 을 짚는 ContractError 로
  거부한다. backend 는 불리지 않고 출력 디렉터리는 남지 않는다. `overwrite=True` 로 이전 출력 디렉터리를 줘도 그 안은
  그대로다. CLI 는 exit 2 이고 traceback 이 없으며, `--dry-run` 도 명령을 보이지 않고 exit 2 다.
* `test_one_old_name_among_new_ones_is_refused_by_name`: 마지막 crop 하나만 옛 이름이어도 그 이름으로 거부한다.
* T3 (`test_t3_a_rejected_frame_cannot_reach_the_reconstruction`): §12.2 3.

규칙을 끈 변이는 저장소 사본 (`cp -a`, scratch) 마다 하나씩 넣고 그 사본의 `minegs` 를 import 하는지 확인한 뒤 돌렸다
**[ran]**. commit 하지 않았다. 아래 표는 리뷰 반영 뒤의 트리에서 변이마다 `tests/test_phase3_crop_rig.py`,
`tests/test_phase3_gate.py` 전체 (49), `tests/test_cli.py` 를 다시 돌린 결과다. 첫 commit 의 기록은 gate 파일에서 T3 만
골랐고 제품 변이 둘에는 T3 만 돌렸다. 그래서 첫 행과 제품 변이 두 행의 실패가 그 기록보다 많다.

| 변이 | 실패한 테스트 | 비고 |
|---|---|---|
| crop 이름을 옛 규칙으로 (`build.py:287`) | `tests/test_phase3_crop_rig.py` 다섯 모두; `tests/test_phase3_gate.py` 는 gate fixture 에 기대는 테스트 40 개 (T3 포함, 31 error·9 fail) | 옛 이름 frame set 을 옛 이름 거부가 SfM 앞에서 막는다. gate 의 SfM 단계도 같은 거부로 멈춘다. gate 의 나머지 9 개는 통과 |
| `rig_config_from_crops` 의 prefix 를 `<view>/` 로 (`rig.py:90`) | `test_both_rig_builders_use_the_view_prefix`, `test_colmap_binds_one_frame_per_kept_panorama`, `test_a_frame_set_written_before_p10_14_is_refused_before_sfm` | 나머지 둘과 gate 파일 전체는 통과 (이름은 바뀌지 않았다) |
| `rig_config_json` 의 기본값을 `<view>/` 로 (`rig.py:34`) | `test_both_rig_builders_use_the_view_prefix` | `ingest video rig` 이 쓰는 기본값 |
| 옛 이름 거부를 끔 | `test_a_frame_set_written_before_p10_14_is_refused_before_sfm`, `test_one_old_name_among_new_ones_is_refused_by_name` | |
| `run_sfm` 의 이른 거부 호출을 뺌 (거부는 `_reconstruct` 의 rig config 쓰기에만 남음) | `test_a_frame_set_written_before_p10_14_is_refused_before_sfm` (`overwrite=True` 로 준 이전 출력 디렉터리가 사라짐) | 리뷰가 짚은 `--overwrite` 의 삭제. 거부는 그대로 나지만 이전 재구성은 이미 지워졌다 |
| `ingest video sfm --dry-run` 의 거부 호출을 뺌 | `test_a_frame_set_written_before_p10_14_is_refused_before_sfm` (`--dry-run` 이 exit 0 으로 명령을 보임) | |
| 제품 변이: `build_frameset` 이 거부된 프레임의 crop 도 잘라 SfM 입력에 넣고 crop 레코드는 쓰지 않음 | T3 (레코드 없는 이미지 `p0y00/p0y00_v_000005.png` 등 4 장); `test_build_frameset_names_each_crop_view_then_panorama_stem`, `test_colmap_binds_one_frame_per_kept_panorama`, `test_a_frame_set_written_before_p10_14_is_refused_before_sfm` | `check_frameset` 은 통과했다 (frame set 이 만들어졌다). 옛 T3 단언 (`k.rsplit("_", 1)[0]`) 을 같은 frame set 에 그대로 돌리면 통과한다. 새 이름에서 그 키는 `p0y00_v`–`p0y03_v` 뿐이다 |
| 제품 변이: 거부된 프레임의 crop 을 잘라 바로 앞의 남긴 프레임 (`v_000004.png`) 을 parent 로 기록 | T3 (`p0y00/p0y00_v_000005.png` 의 레코드에서 나온 이름은 `p0y00/p0y00_v_000004.png`); `test_build_frameset_names_each_crop_view_then_panorama_stem`, `test_colmap_binds_one_frame_per_kept_panorama` | `check_frameset` 은 통과했다. 옛 T3 단언은 같은 frame set 에서 통과한다 |
| stand-in parser 를 옛 규칙으로 (`tests/video_survey.py:188`) | `tests/test_phase3_gate.py` 의 gate fixture 에 기대는 테스트 40 개 (31 error·9 fail; `KeyError: 'p0y00_v_000001'`, `tests/video_survey.py:195`). crop-rig 파일과 `tests/test_cli.py` 는 통과 | 이름 있는 변경이 load-bearing 이고, 되돌리면 조용히가 아니라 크게 실패한다 |

**V1 후속 1.** 이 단계에는 P10-T 번호가 없다 (§13.6 이 더한 P10-T125–P10-T147 은 M1a·M3·M4 의 몫이고, P10-T127 의 kind
combined 반은 M1a·V1 후속 2 가운데 나중에 merge 되는 PR 의 몫이다). 테스트는 Phase 3 의 T39–T55 와 Phase 9 의
V-T64–V-T75 이고 (§13.6 의 번호 규칙), 테스트와 규칙의 대응과 규칙을 끈 변이의 결과는 Phase 3 §17.11 (T39–T55) 과 Phase
9 §12.9 (V-T64–V-T75) 의 표에 있다.

**M1a.** 테스트는 `tests/test_phase10_*.py` (도우미 `tests/phase10_scene.py`, 실데이터 없음) 와
`tests/test_phase4_trainer.py` 에 더한 함수 하나다. 모든 CLI 테스트는 기대 종료 코드와 stderr 의 traceback 없음을
단언한다 (§9 머리, P10-T124). 아래 표의 "변이" 는 규칙을 끈 사본에서 그 테스트가 실패한 것이다 **[ran]** (저장소 사본
하나에 변이 하나, 사본의 `minegs` 를 import 함을 확인, 사본은 지움, commit 하지 않음). 짧은 이름 `detect`,
`triangulate`, `rig360`, `datum`, `site`, `fit`, `infra`, `records`, `csv`, `tag_sheet`, `register_frame`, `exit_codes`,
`g1` 은 `tests/test_phase10_<이름>.py` 다.

| P10-T / gate | 테스트 | 변이 (모두 실패로 잡힘) |
|---|---|---|
| T1 | `detect::test_t1_other_family_prints_are_recorded_not_accepted` | 다른 사전 검사를 뺌 |
| T2 | `detect::test_t2_other_families_are_refused_with_the_p10_31_reading` (tag16h5, tagStandard41h12, tagCircle21h7; OpenCV 가 없어도 exit 2; "S4" 없음), `tag_sheet::test_tag_sheet_prints_tag36h11_only` | 어떤 family 든 받음 |
| T3 | `detect::test_t3_a_duplicate_id_in_one_image_drops_both` | 중복을 버리지 않음 |
| T4 | `detect::test_t4_a_mirrored_frameset_is_refused_with_no_record`, `::test_t4_mirrored_detections_are_recorded_and_the_majority_rule_holds` | 뒤집은 이미지 검사를 뺌; 규칙을 `>` 로 |
| T5 | `detect::test_t5_min_side_and_perimeter_rate` | OpenCV 기본 rate 0.03; 변 규칙을 뺌 |
| T6 = G1-M1a-px | `detect::test_t6_g1_px_continuous_corners_within_0_1_px` | 변환 방향을 거꾸로; +0.5 를 뺌 |
| T7 | `tag_sheet::test_t7_svg_cells_equal_generate_image_marker_and_corner_labels_follow_opencv`, `::test_t7_168_mm_needs_a3`, `::test_t7_notes_without_the_weak_ids_hold_only_the_ac12_sentence`, `::test_page_left_out_is_a_page_sized_to_the_tag` | AprilRobotics (180°) 번호; 한쪽 흰 여백 1 칸; 칸 반전; AD-16 문장을 뺌; Q4 문장을 뺌; 90 mm 막대; 여백을 변에 넣음; 쪽 크기 검사를 뺌 |
| T8 | `detect::test_t8_detector_return_shapes_give_the_same_record`, `::test_adapter_refuses_inconsistent_returns` | adapter 가 `None` ids 를 다루지 않음 |
| T9 | `detect::test_t9_cv2_missing_or_out_of_range_is_exit_4`, `tag_sheet::test_t9_tag_sheet_without_cv2_is_exit_4`, `infra::test_cv2_missing_and_wrong_version_exit_4` | 맨 `import cv2` (detect, tag-sheet); 판 검사를 뺌 |
| T10 | `detect::test_t10_two_flipped_bits_are_corrected` | `maxCorrectionBits` 를 두지 않음 (4.11 기본 0) |
| T11 | `detect::test_t11_edited_image_or_stowaway_file_is_exit_2` | `check_frameset` 을 건너뜀 |
| T12 | `site::test_t0_is_a_tag_and_t00_t587_are_refused`, `detect::test_t12_id_0_is_t0`, `tag_sheet::test_t12_tag_sheet_refuses_ids_0_600_duplicates_and_small_pages` | id 0 을 범위 밖으로; 범위 검사를 뺌 (OpenCV `cv2.error`, exit 1); 중복 검사를 뺌 |
| T13 | `triangulate::test_t13_three_crops_of_one_parent_and_one_of_another_is_two_centres` | 중심 대신 관측을 셈; `elevation_range_deg` 를 계산하지 않음 |
| T14 (+ D9) | `triangulate::test_t14_two_wide_video_frames_are_refused_and_no_tag_is_exit_0` | `n_centres < 2` |
| T15 | `triangulate::test_t15_three_centres_over_15_degrees` | 각 한계 5° |
| T16 | `triangulate::test_t16_two_tags_merged_into_one_id_fail_rms` (rms 8.9 mrad, "id 중복 또는 자세 불일치 의심"), `::test_th4_rms_is_recomputed_from_the_recorded_corners` (fx ≠ fy 인 camera, 잡음 있는 모서리; `rms_mrad`·`rms_px`·`max_obs_residual_mrad` 를 따로 계산해 상대 1e-12 안) | RMS gate 를 뺌; 관측 수 대신 이미지 수로 나눔; f = fx; 자유도 보정 (N − 3); 축마다 (2N 으로 나눔); `rms_px` 를 이미지 수로 나눔 |
| T17 | `rig360::test_t17_fy_drift_is_crop_intrinsics_drift` (`StandInSfm`, `crop_k_scale=(1, 0.6)`), `::test_t17_principal_point_drift_is_crop_intrinsics_drift[cx, cy]` (`PoseSfm` 의 한 camera 의 cx 또는 cy 를 1 px 옮김; 사유, 그 매개변수 이름, 잰 값 1/c) | TH7 검사를 뺌; cx·cy 를 비교하지 않음; cy 를 비교하지 않음 |
| T18 | `rig360::test_t18_centre_offset_and_crop_rotation_are_rig_inconsistent` (0.2 step 의 중심 이동 → 퍼짐 0.175; crop 마다 2° 회전) | TH9 검사를 뺌; TH10 검사를 뺌; TH9 를 중앙 step 으로 나누지 않음 |
| T19 | `rig360::test_t19_unregistered_view_stream` | TH8 검사를 뺌 |
| T20 | `rig360::test_t20_frames_txt_is_never_read` (view_directory frame, rig_config frame, 깨진 frames.txt 에서 `preconditions` 바이트가 같음) | `read_model` (rigs·frames 를 읽음) 을 먼저 부름 |
| T22 | `triangulate::test_t22_distorted_camera_models_are_refused` (SIMPLE_RADIAL, OPENCV), `::test_simple_pinhole_is_accepted` | pinhole 검사를 뺌 |
| T23 | `triangulate::test_t23_image_size_differs_from_camera` | 크기 검사를 뺌 |
| T26 | `csv::test_targets_csv_rows_round_trip_through_load_targets_csv_bit_for_bit`, `triangulate::test_t26_targets_csv_ctr_only_frame_column_repr_float` | numpy scalar 의 repr; targets 에 `.ctr` 대신 모서리 |
| T27 | `infra::test_tree_predicates`, `detect::test_t27_frameset_inside_a_phase9_workdir_is_refused`, `triangulate::test_t27_sfm_inside_a_phase9_workdir_is_refused`, `site::test_paths_inside_a_phase8_or_phase9_tree_are_refused` (완성된 `visual run` WORKDIR, 잠금 파일만 있는 WORKDIR, `export.json` 트리) | AD-26 술어를 뺌; P10-T27 술어를 뺌; 잠금 파일 규칙을 뺌 (detect, triangulate, site 마다) |
| T28 | `site::test_duplicate_split_check_key_is_refused_by_name` | `yaml.safe_load`; merge key 를 받음 |
| T29 | `site::test_unquoted_ids_are_refused` (`07`, `010`, `no`) | 따옴표 문자열 검사를 뺌 |
| T30 | `csv::test_survey_id_variants_name_the_bad_id`, `datum::test_t30_survey_id_variants_through_datum_check` (`T01.c0`, `t1.C0`, `T1.ctr `) | id 의 앞뒤 공백을 지우고 읽음 (`row[0].strip()`) |
| T31 | `site::test_cp949_site_yaml_is_refused_and_bom_utf8_in_a_korean_path_reads`, `datum::test_t31_cp949_survey_is_exit_2` | 맨 `decode('utf-8')` |
| T32 | `site::test_upper_case_suffix_is_refused` | 접미사를 대소문자 없이 (+ `.json`) |
| T33 | `site::test_windows_drive_path_is_refused_with_mnt_hint_and_output_is_cwd_independent`, `infra::test_site_paths_are_relative_to_the_site_yaml_or_absolute_posix` | 현재 폴더 기준으로 해석 |
| T34 | `site::test_reference_cloud_changed_after_pin_is_sha256_mismatch`, `::test_every_failing_pin_is_named_in_one_refusal`, `datum::test_a_datum_input_changed_after_its_pin_is_sha256_mismatch` | 핀 검사를 뺌; datum 에서 sha 비교를 뺌; datum 이 센서 핀까지 검사 |
| T35 | `site::test_split_overlap_and_minimum_counts_name_the_ids` | 겹침 규칙을 뺌; 통제 ≥ 4 |
| T36 | `site::test_…_and_upper_case_sensor_ids_are_refused` (순위어가 든 id, `iPhone`) | id 의 RANKING 검사를 뺌 |
| T37 | `site::test_sensor_field_rules` | `repeat_of` 사슬을 받음; reference 0 개를 받음; 빈 reason 을 받음 |
| T38 | `csv::test_survey_csv_refusals`, `::test_survey_csv_from_excel_in_a_korean_folder_reads` | 중복 id 를 남김 |
| T39 | `datum::test_t39_adjacent_corner_diagonal_and_midpoint_disagreement` | TH13 길이를 뺌; 중점을 뺌 |
| T40 | `datum::test_t40_neu_declared_enu_is_the_axis_message` | NEU 교환을 하지 않음; 반사 gate 를 뺌 |
| T41 | `datum::test_t41_unit_coordinate_kind_and_grid_scale` (feet, mm, coordinate_kind 없음, projected_grid k 0.9996, local_ground 의 약 400 ppm 기록, k 1.02), `datum::test_t123_datum_record_names_every_m0_threshold` (M0 값) | 축척 gate 를 뺌; `max_scale_deviation` 0.015; grid 변환을 뺌; k 구간 검사를 뺌 |
| T42 | `datum::test_t42_one_control_moved_0_15_m_fails_loo_by_name`, `fit::test_loo_names_a_moved_control_tag_the_fit_hides` | LOO gate 를 fit 안 잔차로; LOO = fit 안 잔차 |
| T43 | `datum::test_t43_rejected_e57_control_tag_is_not_intersected_away` | 빠지거나 거부된 E57 태그를 교집합으로 지움; 거부를 기록하지 않음 |
| T44 | `datum::test_t44_sfm_internal_tags_json_as_e57_side` | frame 검사를 뺌 |
| T45 | `datum::test_t45_centerline_moved_50_m`, `datum::test_t123_datum_record_names_every_m0_threshold` (M0 값) | TH19 를 뺌; TH19 한계 40 m |
| T46 = G1-M1a-layout | `fit::test_t46_g1_layout_verdicts` (A–I, H2), `::test_t46_the_s2_s1_rule_alone_accepts_c_e_g_h`, `datum::test_t46_layout_through_datum_check`, `datum::test_t123_datum_record_names_every_m0_threshold` (M0 값) | s2/s1 규칙만; σ3 규칙을 뺌; s3/s1 규칙을 뺌; 덮음을 뺌; s2/s1 한계 0.01; 안내 문장을 뺌; datum-check 가 배치 문제를 내지 않음; 덮음 한계 0.70; s2/s1 한계 0.025; `fit.MIN_COVERAGE` 를 표와 따로 0.70 |
| T47 | `datum::test_t47_basis_e57_ranges_ids_shas_and_no_site_yaml_binding`, `site::test_t47_validate_half_description_and_sensor_pins_keep_the_datum` | datum id 를 site.yaml sha 에 묶음; 반폭 0.4 m; E57 `.ctr` = c0 |
| T48 | `datum::test_t48_picked_csv_binding`, `datum::test_t123_datum_record_names_every_m0_threshold` (M0 값) | picked 결속을 뺌; picked 대각 한계 50 mm |
| T49 | `datum::test_t49_e57_side_25_mm_long` | TH12 를 뺌 |
| T50 | `datum::test_t50_pnp_points` | 측량한 모든 모서리로 PnP (대각 짝 없는 모서리 포함); E57 PnP 를 대각 하나로 |
| T52 | `register_frame::test_t52_sfm_targets_given_as_tls_targets_is_exit_2`, `::test_frame_column_must_match_on_every_row`, `::test_a_bom_crlf_five_column_csv_with_the_right_frame_registers`, `::test_four_column_csvs_behave_as_before`, `::test_cp949_and_empty_target_csvs_keep_their_old_refusals` | P10-19 호출을 뺌; 첫 행만 봄; 머리를 대소문자 없이; frame 열을 필수로; 머리를 `split("\n")` 으로 (CRLF 에서 `frame\r`) |
| T57 = G1-M1a-layout | `fit::test_t57_reflection_test_function` | verdict 가 언제나 proper; 반사 fit 을 det +1 로 |
| T117 | `infra::test_publish_once_never_overwrites`, `::test_an_existing_output_directory_is_refused_before_anything_and_kept`, 명령마다 `test_*_outputs_pass_…_and_write_once` (다시 실행, 빈 `<prefix>_<id>/`, id 입력이 아닌 입력의 손상; 바이트와 mtime 그대로), `site::test_no_overwrite_no_hash_diagnostic_or_threshold_option[site, ingest tags]` | `os.replace`; `makedirs(exist_ok=True)`; 이른 거부를 뺌 (detect, triangulate, datum-check) |
| T118 | `infra::test_publish_set_record_is_last_and_exception_leaves_nothing`, `::test_publish_set_killed_child_leaves_an_incomplete_dir_that_is_named_not_deleted`, `::test_publish_set_writes_members_first_and_the_record_last`, 명령마다 `test_t118_*`; 소비자 반: `records::test_loaders_refuse_incomplete_altered_and_foreign_sets`, `site::test_pinned_phase10_directories_without_their_record_are_incomplete`, `triangulate::test_t118_a_recordless_detection_directory_is_incomplete`, `datum::test_t118_recordless_e57_tags_and_reference_directories_are_incomplete` | 레코드를 먼저 냄; 정리를 하지 않음; 다시 실행이 잔여물을 지움; 레코드 없는 디렉터리를 읽음 (loader, validate, triangulate, datum-check) |
| T119 | `infra::test_publish_set_refuses_an_input_changed_before_publish`, 명령마다 `test_t119_an_input_changed_before_publication_is_refused` | 다시 해시하지 않음 (publish, detect, triangulate, datum-check) |
| T120 | `infra` 의 AD-25 패턴 테스트 (`test_…_pattern_is_ad25_and_bites`), `::test_require_clean_raises_assertion_error`, `::test_every_message_literal_of_the_m1a_code_passes_…`, `site::test_validate_console_passes_the_ad25_guard`, `site::test_free_text_never_reaches_the_console`, `datum::test_free_text_never_reaches_the_console`, 명령마다 `test_a_…_word_in_a_console_template_is_a_bug`, `exit_codes::test_every_m1a_help_passes_…`, `records::test_a_users_dataset_id_with_an_ordering_word_is_published_verbatim` (0C `dataset_id` 와 source `id` 는 사용자의 말이고, 역할 이름 같은 minegs 의 말에서는 guard 가 그대로 문다) | lookbehind 없는 `1\s*위`; guard 가 조용히 돌아감; `record_bytes` 의 guard 를 뺌; console template 의 guard 를 뺌 (validate, detect, triangulate, datum-check); 자유 문장을 찍음; pydantic 입력을 메시지에; SVG 의 순위어; TagSetRecord 또는 ReferenceCloudRecord 의 verbatim 키에서 `dataset_id` 를 뺌 |
| T121 | `site::test_validate_output_follows_site_order` | 센서를 id 로 정렬 |
| T122 | `records::test_records_have_no_nan_tokens_and_no_maturity_fields`, `::test_every_float_of_every_record_is_strict_and_finite`, `::test_nan_inf_and_booleans_fail_loudly`, `::test_a_null_needs_its_reason_and_a_reason_its_null`, 명령마다 write-once 테스트 (모든 null 에 사유) | float 하나를 맨 `float` 로; null 사유 검사를 끔 |
| T123 | 같은 레코드 테스트와 명령마다 write-once 테스트 (contract 블록, 성숙도 키 없음, G2 판정 문구 없음, M0 임계값: TagSetRecord 는 write-once 테스트가 전부), `datum::test_t123_datum_record_names_every_m0_threshold` (datum-check 가 쓴 DatumRecord 의 M0 값 17 개 전부와 `minegs.site.fit` 의 상수; 리뷰 1 회차) | `Phase10Provenance` 에 `real_data_run` 필드를 더함; `min_check` 3 (TH24 의 DatumRecord 사본) |
| T124 | `exit_codes` 의 217 항목 (도움말 자리표시자 넷은 아래 §7.1 행; §12.2 의 M1a 29), 그 가운데 `::test_an_unreadable_input_is_exit_2_never_a_traceback` 13 (validate: site.yaml, 핀 파일, 디렉터리 핀의 레코드, DatumRecord 와 그 member; datum-check: site.yaml, 측량 CSV 의 해시와 해석, centerline 해석, manifest, build config, reference.json, tags.json; 리뷰 2 회차) | 측량 CSV 를 `load_targets_csv` 로 읽음 (KeyError → exit 1); detect 본문을 `run_guarded` 밖으로; 레코드의 `ValidationError` 가 `load_set` 밖으로; COLMAP text 의 맨 `float()`; `load_site`·`verify_pins`·`datum_check` 의 `OSError` 변환을 하나씩 뺌 |
| T125 | `rig360::test_t125_rotation_0_45_passes_0_55_refused` | TH10 한계 0.6 |
| T126 | `rig360::test_t126_one_message_carries_th7_to_th10` (TH8 + TH10), `::test_t126_the_line_comes_first_even_with_zero_detections` (그 줄이 `lines[0]`), `::test_t126_the_line_comes_before_a_detection_stage_refusal`, `::test_the_line_is_given_to_the_caller_before_a_refusal` | 첫 사유만; TH8 에서 멈춤; 그 줄을 검출 단계 뒤에 냄 (검출 단계 거부의 변형이 잡음) |
| T127 (첫 반) | `site::test_combined_structure` | kind 검사를 뺌; id 겹침을 뺌 |
| T128 | `site::test_surfaces_need_both_steps` | `"30000"` 만 요구; 단수 `surface` 를 짚지 않음 |
| T129 | `tests/test_phase4_trainer.py::test_p10_t129_heavy_profiles_save_15000_and_30000_ply` (heavy 넷) | heavy-depth 에서 `ply_steps` 를 뺌; heavy-base 에 `[30000]` |
| Q3 (a), Q47, §8.2 | `rig360::test_th10_is_the_angle_to_the_first_registered_crop`; `triangulate::test_a_kind_not_enumerated_is_refused` (`model_construct(kind="not_a_kind")`), `detect::test_centre_groups_are_the_optical_centres`; `triangulate::test_detection_and_sfm_of_different_frame_sets_are_refused`, `::test_the_frame_set_is_checked_again_before_triangulation`, `::test_a_relative_frame_set_path_is_read_from_the_folder_detect_ran_in`, `::test_detections_of_a_0c_dataset_are_not_triangulated_with_sfm` | 쌍별 최대를 TH10 으로; 모르는 kind 가 video 규칙으로; 360 중심 = crop; SfM–frame set 결속·frameset.json sha·`check_sfm` 을 건너뜀; triangulate 의 `check_frameset` 을 뺌; frame set 경로를 DET_DIR 기준으로; 0C 검출을 거부하지 않음 |
| §7.1 validate 의 datum 핀 (§12.2 의 M1a 15) | `site::test_validate_survey_declaration_differs_from_pinned_datum_is_exit_2` (NEU; projected_grid 와 k 0.9996; 다른 필드는 짚지 않고 `frame_label` 을 찍지 않음), `::test_validate_each_bound_datum_input_differs_from_pinned_datum_is_exit_2` (측량 CSV, reference.json, E57 tags.json 을 다른 것으로 다시 핀; 핀하지 않은 reference cloud; 리뷰 2 회차), `::test_validate_picked_e57_side_differs_from_pinned_datum_is_exit_2` (picked CSV 와 `picked_in_sha256`; picked 대신 tag set 핀; 리뷰 2 회차) | `axis_order` 비교를 뺌; `coordinate_kind` 비교를 뺌; k 비교를 뺌; `datum.survey`·`datum.reference_cloud`·`datum.e57_tags`·`datum.e57_tags.picked` 결속 비교를 하나씩 뺌; `picked_in_sha256` 비교를 뺌; 핀하지 않은 결속 입력을 짚지 않음 |
| §7.1 도움말의 출력 이름 | `exit_codes::test_every_m1a_help_keeps_its_output_placeholders` (detect, triangulate, tag-sheet, datum-check; `det_<id>`, `tags_<id>`, `sheet_<id>/page_<k>.svg`, `T<n>.c0..c3`, `datum_<id>`) | 리뷰 1 회차 전의 도움말 문자열 (code span 없는 `<id>` 를 markdown 이 지움) |
| 검출 사유 순서 (§12.2 의 M1a 18) | `detect::test_reason_precedence_is_the_first_that_applies` (stand-in backend, `--ids 0-3`: 밖의 id 두 번은 `undeclared_id`, 사전 밖 id 두 번은 `out_of_dictionary`, 작은 중복은 `duplicate_in_image`, 작은 하나는 `below_min_side`; 리뷰 2 회차) | `undeclared_id` 와 `duplicate_in_image` 의 순서를 바꿈; `duplicate_in_image` 와 `below_min_side` 의 순서를 바꿈; `out_of_dictionary` 와 `undeclared_id` 의 순서를 바꿈 |
| TH9·TH10 의 p50·p95 (`numpy.percentile` linear, §12.2 의 M1a 23) | `rig360::test_th9_th10_p50_p95_are_numpy_percentile_linear` (파노라마 다섯이 서로 다른 크기로 어긋나 통과; 기록과 그 줄의 p50·p95 가 linear 값이고 p95 가 최대가 아님; 리뷰 2 회차) | `method="nearest"`; `method="higher"` |
| G1-M1a-geom | `g1::test_g1_m1a_geom[theta_video, theta_stills, iphone, e57]` | `.ctr` = c0; TH3 두 배 (M0 보다 엄격한 gate); TH4 RMS × 100 |
| G1-M1a-img | `g1::test_g1_m1a_img[theta_video, theta_stills]`, `::test_g1_m1a_img_end_to_end_through_the_cli` | detector adapter 의 모서리 순서를 하나 돌림 |
| G1-M1a-datum | `fit::test_g1_m1a_datum_noiseless_and_rigid_invariance` (20 seed), `datum::test_g1_m1a_datum[7, 8, 9]` | 점을 float32 로 읽음 (`fit._points`; 회전 4.75 mrad > 4) |
| G1-M1a-360-real | `tests/test_phase10_360_real.py::test_g1_m1a_360_real` (CI job `m1a-360-real` 만), hook 은 `tests/test_phase10_360_real_hooks.py` (17) | deselect hook 을 뺌 (core job 에서 돌게 됨); 4.0.4 가 아닌 COLMAP 을 받음; OpenCV 판 검사를 뺌; 변수 없이 cv2 를 import |

변이는 모두 **[ran]** (2026-12-22) 234 번이다: 기반·레코드·CSV 24, site.yaml·P10-19·heavy YAML 35, detect·tag-sheet 39,
triangulate·360 전제 39, 라이브러리·datum-check 46, G1·hook·P10-T124 14, 리뷰 1 회차 23 (T16 다섯, T17 둘, T30 하나,
T41·T45·T46·T48·T123 의 M0 값 일곱, T120 둘, T123 의 성숙도 필드 하나, G1-M1a-datum 하나, validate 의 측량 선언 셋,
도움말 하나), 리뷰 2 회차 14 (읽을 수 없는 입력의 변환 셋, validate 의 datum 결속 여섯, detect 사유 순서 셋, p50·p95 의
percentile 방식 둘). 하나를 빼고 모두 잡혔다. 남은 하나 (`not m1a_360_real` 을 marker 를 이름 지은 것으로 읽음) 는 동등
변이다: pytest 자신의 `-m "not m1a_360_real"` 이 그 항목을 어차피 뺀다 (visual_real 선례와 같은 설계). 돌리기 전에 뺀
후보가 하나 있다: tag-sheet 의 이른 out 거부를 빼는 변이는 해석할 입력이 없고 `publish_set` 의 `mkdir` 이 같은 문장으로
거부해 관측할 수 없다 (detect 의 같은 변이는 잡힌다). 첫 실행에서 살아남은 변이는 테스트를 좁히거나 더해 다시 돌렸고
모두 잡혔다: frame 이 `pose_source` 에서 오지 않음과 split·tag_spec 비교를 뺌 (그 경우가 다른 규칙에도 걸렸다), site
경로를 현재 폴더 기준으로 (읽기 쪽 해석에 넣어 다시), pydantic 입력을 메시지에 (자유 문장을 품은 거부를 더함),
triangulate 의 `check_frameset` (publish 의 이미지 재해시가 먼저 잡았다; stowaway 경우를 더함), 측량 모서리 전부로 PnP
(대각 짝 없는 모서리 경우를 더함), TH4 RMS × 10 (E57 의 0.24 mrad × 10 은 아직 4 mrad 아래; × 100), 값의 형을 바꾸는
손상 (숫자 → 글자 손상을 더함).

**M2.** 테스트는 새 파일 넷이다. 짧은 이름 `publish_stream`, `k2_cloud`, `site_11`, `k2_register` 는
`tests/test_phase10_<이름>.py` 이고, `site` 는 M1a 의 `tests/test_phase10_site.py` 다. 도우미 `tests/phase10_k2.py` 는
PO 가 준 특징 (`:6278-6279`) 을 모두 가진 LAS 를 laspy 도 minegs 의 판독기도 쓰지 않고 만들고, 결과도 그 두 코드 없이
읽는다. LAZ 만 테스트가 laspy 로 압축한다. 모든 CLI 테스트는 기대 종료 코드와 traceback 없음을 단언하고, 거부마다 출력
디렉터리가 없음을 본다. "변이" 의 뜻은 위 M1a 와 같다 **[ran]**.

| P10-T / gate | 테스트 | 변이 (모두 실패로 잡힘) |
|---|---|---|
| T63 (`:5512` 의 읽기) | `k2_cloud::test_t63_without_a_unit_nothing_is_imported` (단위도 `--unit` 도 없는 LAS, US survey foot, 단위 없는 PLY 점군, `.lcc` 뿐인 폴더와 S3 의 메시지) | 단위가 없으면 미터로 봄; `--unit` 의 기본값을 `m` 으로 |
| T64 | `k2_cloud::test_t64_every_3dgs_ply_is_refused` (표준, rot_3 없음, f_rest 열 개, vendor 속성, f_rest 하나뿐). 모든 3DGS PLY 의 거부이고 로더의 시험이 아니다 | PLY 를 받음 |
| T65 | `k2_register::test_t65_the_import_is_source_and_the_registration_is_measured` (`resolve_tls_from_source` 는 부르면 실패하게 바꿔 둠), `::test_t65_an_import_record_in_tls_global_is_refused`, `::test_t65_a_tls_global_cloud_without_its_record_is_never_read` | 선언의 문을 부름; 출력의 frame 을 SOURCE 로; import 레코드의 frame 을 자유롭게 |
| T66 | `k2_register::test_t66_a_drift_is_measured_and_not_corrected` (+5 와 −5 mm/m), `::test_t66_the_numbers_are_those_of_a_second_calculation` (SE3, LOO, 스케일, 반사, 드리프트와 표준오차, 배치를 테스트가 따로 계산해 견줌), `::test_t66_the_check_tags_never_touch_the_fit`, `::test_the_drift_has_its_slope_and_standard_error` (손으로 계산한 값), `::test_the_rows_follow_the_chainage_and_not_the_tag_number` (거꾸로 가는 centerline, basis e57) | Sim3 를 점군에 적용; Sim3 로 잔차를 잼; 드리프트를 보정; 부호를 바꿈; m 로 적음; 표준오차를 n 으로; 상수항 없음; 접선 대신 x 축; 행을 태그 번호순으로; 검사 태그도 맞춤에 (SE3, 스케일); LOO 가 가장 큰 통제 태그를 뺌; LOO 자리에 잔차를 적음; 드리프트를 통제 태그만으로; 표준오차, s2/s1, 반사의 rms 를 틀리게 적음 |
| T67 | `k2_register::test_t67_one_percent_is_measured_and_not_refused`, `::test_t67_millimetres_read_as_metres_name_the_unit`, `::test_t67_one_wall_control_is_refused_from_the_coordinates` (datum 의 `layout` 은 통과로 적혀 있음), `::test_t67_a_check_tag_in_the_control_csv_is_exit_3` (그 자리에서 고침, 다시 묶음; CSV 의 네 형식), `::test_t67_the_leak_check_reads_whole_tag_ids`, `::test_t67_another_split_than_the_datum_s_is_exit_3` | TH16 의 LOO gate; 더 좁은 스케일 gate; 배치를 보지 않음; 배치를 다른 점에서; 누수 검사를 뺌, 핀 뒤로 옮김, exit 2 로, 줄의 첫 칸만 봄, id 의 앞부분만 봄; `check_pinned_datum` 을 뺌; datum 핀을 검증하지 않음, 레코드와 centerline 의 핀만 검증함 |
| T68 | `k2_register::test_t68_corners_picked_in_another_cloud_are_refused` (LAS 의 sha256 도 거부), `::test_t68_the_csv_is_the_one_site_yaml_pins`, `::test_what_site_yaml_has_to_pin`, `::test_a_1_0_file_cannot_pin_the_csv` | `picked_in_sha256` 비교를 뺌; LAS 의 sha256 도 받음; CSV 의 핀 비교를 뺌; 센서 둘 가운데 첫째를 씀; 아무 K2 센서나 씀; 빠진 핀을 짚지 않음 |
| T117 | `k2_cloud::test_t117_an_existing_output_is_refused_before_the_file_is_parsed`, `k2_register::test_t117_an_existing_output_is_refused_before_the_cloud_is_read`, `::test_the_output_id_follows_every_input`, `k2_cloud::test_the_declaration_is_part_of_the_output_id`, `publish_stream::test_a_name_that_appears_while_streaming_is_never_overwritten` | 읽은 뒤에 거부 (두 명령); id 에서 CSV, 센서, datum, `unit` 을 하나씩 뺌; `os.replace` 로 이름을 붙임; `"xb"` 대신 `"wb"` |
| T118 | `publish_stream` 의 나머지 (이름의 순서, 조각을 내다 난 예외, 바뀐 입력, 가득 찬 디스크, 죽은 자식 process), `k2_cloud::test_t118_an_exception_while_publishing_leaves_nothing`, `k2_register::test_t118_an_exception_while_publishing_leaves_nothing`; 소비자 반: `site_11::test_t159_an_edited_k2_artifact_is_refused` | 다시 해시하기 앞에 이름을 붙임; 임시 파일을 남김; 쓰기 오류를 거부로 바꾸지 않음; 복사하다 만 파일을 남김; sha256 을 첫 조각으로만 계산함; 구성 파일의 순서를 바꿈 |
| T119 | `k2_cloud::test_t119_a_file_changed_after_it_was_read_is_refused`, `k2_register::test_t119_an_input_changed_after_it_was_read_is_refused` (입력 일곱) | 다시 해시하지 않음 (`cloud`); 일곱 입력을 하나씩 뺌 (`register`) |
| T120 | `k2_cloud::test_t120_t124_texts_help_and_options`, `site_11::test_free_text_of_the_new_keys_never_reaches_the_console`, `k2_register::test_t120_t122_t123_the_record_and_the_console`, `::test_t120_the_help_names_the_outputs_and_exits` | 순위어를 template 에 (`cloud`, `register`, `validate`); `tool`, `operator`, `reason` 을 찍음; 태그 좌표를 찍음 (두 자리); 준 경로를 그대로 옮기는 키에서 뺌 |
| T121 | `site_11::test_t121_scanner_assisted_rows_keep_the_order_of_the_file` | 행을 id 로 정렬 |
| T122, T123 | `k2_cloud::test_t122_t123_the_record`, `::test_the_record_refuses_what_the_command_never_writes`, `site_11::test_t122_t123_the_registration_record`, `::test_the_registration_record_refuses_what_the_command_never_writes` | 맨 `float` 필드 (두 모델); laspy 의 속성 이름; note 를 kind 와 묶지 않음; 원본의 sha256 을 입력과 묶지 않음; import 의 구성 파일을 자유롭게; 성숙도 key 를 더함; 정합 모델의 규칙을 하나씩 뺌 (gate 값, `T`, 두 번 나온 태그, 다른 태그의 배치, chainage 순 둘, 구성 파일, picked 입력, 파일의 수) |
| T124 | `k2_register::test_t124_a_damaged_input_is_exit_2`, `::test_t124_a_damaged_registration_is_refused_by_site_validate` (손상 여덟 가지), `::test_t124_an_unreadable_input_is_exit_2`, `::test_t124_a_child_process_shows_no_traceback`, `::test_coordinates_without_a_scale_are_refused`, `k2_cloud::test_a_file_that_cannot_be_read_is_exit_2`, `::test_the_commands_have_these_options_and_run_guarded`; 두 파일의 `::test_a_path_that_is_no_utf_8_is_refused_before_any_work`, `::test_a_cloud_cut_while_it_is_read_is_refused` | `OSError` 를 거부로 바꾸지 않음 (두 명령); UTF-8 이 아닌 경로를 받음 (다섯 자리); 읽는 동안 짧아진 PLY 를 보지 않음; 스케일 계산의 오류를 바꾸지 않음; 명령을 `run_guarded` 밖으로; `--tags` 옵션을 더함 |
| T151 | `k2_cloud::test_t151_the_cloud_is_the_file_bit_for_bit` (LAS 와 그 LAZ), `::test_the_cloud_is_read_again_in_blocks` (`write_ply` 가 쓴 파일과 바이트까지 같음) | float32; 축척을 0.001 로 반올림; X 를 부호 없는 수로; 시각으로 정렬; 마지막 조각을 빠뜨림; `laspy.read`; PLY 를 다시 읽을 때 크기를 보지 않음 |
| T152 | `k2_cloud::test_t152_a_damaged_las_is_refused` (18 가지), `::test_t152_a_reader_that_drops_the_last_block_is_refused`, `::test_t152_a_damaged_laz_is_refused` (열두 가지), `::test_t152_a_panic_of_the_reader_is_a_refusal`, `::test_t152_a_damaged_laz_never_ends_the_process` (자식 process), `::test_a_laz_of_one_point_many_times_is_imported`, `::test_a_laz_count_lowered_over_a_chunk_edge_is_refused` | 크기 규칙을 뺌; 점의 시작을 넘는 헤더를 받음, 점 자료로 넘어가는 기록을 받음; 점 수 비교를 뺌; 읽기 오류를 거부로 바꾸지 않음; lazrs 의 panic 을 바꾸지 않음; LAZ 의 검사를 뺌; laszip 기록의 항목을 보지 않음 (모두, 종류, 크기, 수); 조각의 수를 파일 크기와 견주지 않음, 너무 좁게 견줌; 여러 thread 판독기; 점 0 개를 받음; 축척과 offset 을 보지 않음, offset 만 보지 않음, 둘로 만든 좌표를 보지 않음 |
| T153 | `k2_cloud::test_t153_*` 다섯 (표의 여덟 칸; 미터 다섯, 미터가 아님 여섯, 읽을 수 없음 18 을 `--unit` 없이와 `--unit m` 으로), `::test_a_unit_hidden_in_a_longer_header_is_found` | 선언이 헤더를 덮음; `las_geokey` 를 선언으로 적음; 4099 를 보지 않음; 두 번 적힌 key 의 뒤의 값을 씀; 값의 자리를 보지 않음; 길이가 틀린 directory, directory 둘, 3076 없는 directory 를 받음; 숨은 기록을 찾지 않음 (기록 뒤, 긴 헤더, 다른 기록 안, 찾은 기록이 있을 때, 찾은 기록의 id 가 깨졌을 때); 글에 나온 이름을 기록으로 셈; 나눠 읽는 경계의 이름을 놓침, 두 번 셈; 정의되지 않은 값을 미터로; `--unit ft` 를 받음; user id 를 정확히만 견줌 |
| T154 | `k2_cloud::test_t154_eight_bit_colour_is_kept_and_sixteen_bit_is_refused` | 색을 8 비트 줄임; 첫 조각의 색만 봄 |
| T155 | `k2_register::test_t155_a_wrong_unit_is_found_by_the_tags` (ft, mm, cm, 12 %) | TH20 을 뺌; 선언이 있으면 TH20 을 건너뜀; TH14 를 먼저 봄; 단위의 근거를 메시지에서 뺌 |
| T156 | `k2_register::test_t156_the_cloud_is_moved_once_and_the_import_is_copied`, `::test_t156_an_edited_artifact_of_the_chain_is_refused`, `::test_t156_a_scale_edited_into_the_record_is_refused_on_read`, `site_11::test_th20_is_judged_on_every_read` | `T` 를 두 번; 역변환; float32; 색을 잃음; 단위의 근거를 바꿔 적음; import 의 sha256 을 틀리게; 점군을 한꺼번에; `read_ply`; 읽을 때 TH20 을 보지 않음, `gates` 의 값으로 봄, 한계를 0.20 이나 0.05 로; 입력의 준 경로를 파일 이름만으로, datum 의 sha256 과 센서를 틀리게 적음 |
| T157 | `k2_cloud::test_t157_another_version_or_point_format_is_refused`, `::test_t157_proprietary_files_folders_and_missing_files_are_refused` | 판, 점 형식, 기록 길이, 압축 비트의 검사를 하나씩 뺌; 폴더에서 LAS 를 고름 |
| T158 | `k2_cloud::test_t158_without_laspy_only_this_command_stops`, `::test_t158_a_laz_needs_lazrs_too`, `::test_t158_the_command_line_loads_no_reader_at_startup`, `k2_register::test_t158_the_registration_needs_no_laspy` | laspy 를 모듈 머리에서 import (`k2_las.py`, `cli/k2.py`); laspy 검사를 뺌; lazrs 검사를 뺌; `register` 가 laspy 를 import (모듈 머리, 함수 안), laspy 를 요구 |
| T159 | `site_11::test_t159_*` 여덟, `::test_the_version_refusal_names_both_versions`, `::test_the_k2_pins_of_one_sensor_belong_together`, `::test_what_a_registration_copied_from_its_import_is_compared`, `::test_a_registration_of_another_split_is_exit_3`, `::test_a_changed_scanner_assisted_artifact_is_refused`, `::test_a_refusal_names_the_key_as_the_file_writes_it`, `k2_register::test_t159_a_dark_masks_pin_is_refused_by_every_command`; 이름 있는 변경 `site::test_k2_pins_are_verified` | K2 핀을 검증하지 않음 (둘); picked CSV 를 해시하지 않음, `picked_in_sha256` 을 찍지 않음; kind 규칙을 뺌 (센서, 조합, `tags.picked`); 1.0 을 거부; 1.0 파일의 1.1 key 를 받음 (세 가지); `dark_masks` 를 받음, `site validate` 에서만 거부; 판의 문구 (둘); 1.0 파일에 행을 찍음; `view_model` 규칙 (둘); `row_id` 의 규칙 넷; `base` 와 `supervised_by` 의 규칙 넷; 행의 핀을 검증하지 않음; 거부의 자리 이름 셋; 레코드 파일 이름; `validate` 의 K2 결속을 통째로 뺌, 비교를 하나씩 빼거나 틀리게 함 (열); 분할의 차이를 exit 2 로 |
| T160 | `k2_cloud::test_t160_no_header_text_coordinate_or_sibling_file_is_carried` | offset 을 거부 메시지에, 화면에; 헤더의 글자를 레코드에; 같은 폴더의 CSV 를 읽어 레코드에 |
| AD-26 | `k2_cloud::test_ad26_a_file_inside_a_phase_8_or_9_tree_is_refused`, `k2_register::test_ad26_inputs_inside_a_phase_8_or_9_tree_are_refused` | 트리의 거부를 뺌 (`cloud`; `register` 의 K2_DIR 과 CSV) |
| TH14, AD-27 | `k2_register::test_the_picked_corners_are_complete_and_consistent`, `::test_one_diagonal_is_enough_and_photo_tags_are_optional`, `::test_the_datum_csvs_name_exactly_the_tags_of_the_split`, `::test_a_mirrored_cloud_is_refused`, `::test_a_mirrored_cloud_of_a_short_section_is_asked_about_too` | TH14 를 뺌, 측량의 한계로, 대각 중점의 한계를 10 m 로; 빠진 검사 태그를 받음; `.ctr` 없는 통제 태그를 받음, 조용히 뺌; 사진 태그도 요구; 쓰지 않은 행을 짚지 않음; datum 의 행을 분할과 견주지 않음; 반사를 뺌, 평평한 배치에서도 반사를 말함, 단위의 거부에서 거울상을 묻지 않음 |
| G1-M2 (LAS 부분, `:6710`) | `k2_register::test_g1_m2_a_known_transform_comes_back` (seed 여섯), `::test_g1_m2_without_noise_from_the_las_to_tls_global`, `::test_g1_m2_a_cloud_without_its_frame_is_refused`; 드리프트와 1 % 는 T66 과 T67, 단위 없는 헤더와 3DGS PLY 는 T63 과 T64 | import 한 PLY 의 frame 을 보지 않음; 위 T66, T67, T156 의 변이 |

T152 의 변이에 대해. 계약 (`:5805`) 은 "읽기 오류를 거부로 바꾸지 않으면 잘린 LAZ 가 traceback" 이라고 적었다.
구현에서는 잘린 LAZ 를 표 검사가 먼저 찾으므로 그 변이는 잘린 LAZ 로는 드러나지 않는다. 대신 표가 멀쩡하고 압축된 점의
한 바이트가 틀린 LAZ (`LazrsError`), laszip 기록의 번호 한 비트가 틀린 LAZ (`ValueError`) 가 그 변이를 잡는다. lazrs 의
panic 을 내는 것으로 알려진 파일 (항목의 크기가 틀린 것) 은 laszip 기록의 검사가 먼저 거부한다. 그래서 panic 을 거부로
바꾸는 코드는 그 검사를 끄고 시험한다.

이름 있는 테스트 변경은 `:6152-6154` 가 적은 하나다. `tests/test_phase10_site.py` 의 `test_k2_pins_are_refused_until_m2`
가 `test_k2_pins_are_verified` 가 되었다: K2 센서의 import 핀이 검증되고, 고친 레코드와 iPhone 센서의 같은 핀은 exit 2
다. 그 밖의 기존 테스트는 고치지 않았다. `tests/test_phase10_site.py:241-246` 의 판 거부 단언도 `:6156-6157` 이 적은
대로 그대로 통과한다.

변이는 모두 **[ran]** (2026-12-27) 247 번이다: publisher 와 가져오기 60, SiteRecord 1.1 과 레코드 58, 정합 71, 리뷰 반영
33, 마지막 확인 23, 누수 검사 2. 저장소 사본 하나에 하나씩 넣었고, 모두 잡혔다. 앞의 222 번은 리뷰를 반영한 commit 에서
돌렸고, 그 뒤에 고친 코드 (숨은 단위 기록을 세는 줄) 의 것은 다시 돌렸다. 첫 실행에서 살아남은 셋 (점 형식 검사, 모듈
머리의 laspy import, 아무 K2 센서나 쓰기) 은 경우를 더해 (34 B 기록의 점 형식 2, laspy 가 없는 새 process, 다른 import
를 핀한 K2 센서) 잡았다. 리뷰는 그 뒤에 테스트를 통과하는 변이를 더 찾았다: 검사 태그까지 맞춤에 넣기, 찍은 대각의 중점
한계, id 의 datum, `register` 안의 laspy import 들이다. 위 표의 새 테스트가 이것들을 잡는다. 마지막 확인에서 살아남은 둘
(점의 시작을 넘는 헤더를 받기, 정합 레코드의 입력 경로를 줄여 적기) 은 경우 하나와 단언 하나를 더해 잡았다. 누수 검사가
줄의 첫 칸만 보던 것은 M1b 의 리뷰가 찾았고, 올리기 전에 같은 규칙으로 고쳤다.

### 12.4 hostile review

(M6 PR 이 채운다. 지시서에는 이 항목이 없고 Phase 9 선례 `docs/PHASE9_CONTRACT.md:1842-1845` 를 따른다 (**PO 확인**).)

### 12.5 검증

(각 단계 PR 이 채운다. 그 단계의 G1 항목 (§10.2) 과 negative test 의 실행 결과, CI job, 도구 버전을 적는다.)

**crop-rig.** G1 항목은 없다 (§1.5). 모두 **[ran]** 이고 2026-12-17 에 돌렸다. 아래 다섯 항목 (ruff 부터 CI smoke
까지) 은 리뷰 반영 뒤의 트리에서 다시 돌린 값이다. 실제 COLMAP probe 는 첫 commit 의 트리에서 돌렸고 다시 돌리지
않았다. 리뷰 반영은 새 이름 frame set 이 backend 에 닿는 길을 바꾸지 않는다 (더한 호출은 같은 rig 를 한 번 더 만들어
버릴 뿐이다) **[inferred]**.
* `ruff check .` 과 `ruff format --check .`: 통과 (ruff 0.17.6).
* `pytest -m "not viz"` (Python 3.11.18, `/root/venv-minegs`, `PYTHONPATH` 로 이 branch 의 `minegs` 를 import 함을
  확인): 1895 passed, 1 skipped (`tests/test_phase6_live.py:20`, live RunPod opt-in. base 와 같은 skip 이다).
* `MINEGS_REQUIRE_VIZ=1 pytest -m viz`: 26 passed (viser 1.1.1).
* Python 3.10.20 (scratch venv, torch 없음, pye57 설치): `tests/test_phase3_crop_rig.py`, `tests/test_phase3_gate.py`,
  `tests/test_cli.py` 는 67 passed, skip 0 (첫 commit 에서는 앞의 둘만 돌려 54 passed).
* CI core job 의 Phase 3 smoke (`.github/workflows/ci.yml:181-237`) 를 이 branch 로 로컬에서 그대로 돌렸다 (`/tmp/p3`
  대신 scratch 경로). frame set smoke (crop 16, stem 16 개 모두 다름), stowaway smoke (`images/p0y00/` 디렉터리는
  그대로다), COLMAP 없는 `ingest video sfm` 의 colmap 사유 거부와 남은 디렉터리 없음, 상응점 없는 `eval register` 의
  거부가 모두 통과했다. crop 이름을 읽는 smoke 단계는 새 이름에서도 성립한다.
* 실제 COLMAP probe (scratch, commit 하지 않음). Phase 9 V1 의 V-T50 scratch 장면 (합성 상자 방, 독립 렌더러, 실제
  ffmpeg 6.1.1 로 만든 clip 두 개. clip 의 sha256 은 그 장면의 기록과 같다) 을 이 branch 의 `build_frameset`·`run_sfm` 에
  넣었다. 옵션은 그 장면과 같다: 360 은 `RingCropSpec(n_yaw=8, fov 90, 1200 px)`, Theta preset convention,
  `SfMOptions(fix_intrinsics=True, extra={"GlobalMapper.skip_retriangulation": "1"}, use_gpu=False)` (Phase 9 §5.4),
  video 는 `SIMPLE_PINHOLE`. COLMAP 4.0.4 CPU (commit `9c23f69`, CUDA 없음), 4 core. 측정은 그 장면의 `measure.py` 그대로다
  (등록 중심과 렌더 중심의 Umeyama Sim(3), crop 방향 오차). "옛 이름" 열은 그 장면의 이전 기록 (base 코드) 이다.

| 항목 (360 clip, 파노라마 12 장 × crop 8) | 옛 이름 run1 (base, 이전 기록) | 옛 이름 run2 (base, 이전 기록) | 새 이름 run1 (이 branch) | 새 이름 run2 (이 branch) |
|---|---|---|---|---|
| crop 이름 / `image_prefix` | `p0y00/v_000001_p0y00.png` / `p0y00/` | 같음 | `p0y00/p0y00_v_000001.png` / `p0y00/p0y00_` | 같음 |
| 등록 이미지 / 점 | 96 / 32 991 | 96 / 33 494 | 96 / 48 734 | 96 / 48 980 |
| rig frame (`frames.txt`): 수, 크기 | 96, 모두 1 | 96, 모두 1 | 12, 모두 8 | 12, 모두 8 |
| crop K (카메라 8 개, `cameras.txt`) | `PINHOLE 1200 1200 600.00000000000011 600.00000000000011 600 600` = CropRecord K | 같음 | 같음 (정확히 같음) | 같음 (정확히 같음) |
| Sim(3) 잔차 최대 / rms (τ = 0.0449) | 0.00084 / 0.00051 | 0.00055 / 0.00038 | 0.00443 / 0.00207 | 0.00296 / 0.00139 |
| 같은 파노라마의 crop 중심 퍼짐 최대 | 0.0102 | 0.0039 | 0.0048 | 0.0062 |
| 방향 오차 최대 forward / up (τ_rot = 0.955°) | 0.204° / 0.054° | 0.093° / 0.041° | 0.219° / 0.203° | 0.232° / 0.175° |
| 방향 오차 중앙값 forward / up | 0.027° / 0.032° | 0.019° / 0.017° | 0.105° / 0.099° | 0.096° / 0.077° |
| 시간: frame set / SfM 전체 (s) | 65.6 / 105.7 | 88.1 / 123.0 | 81.2 / 295.9 | 85.3 / 279.6 |
| 시간: extract / sequential match / global map (s) | 34.4 / 29.0 / 38.7 | 46.5 / 33.2 / 39.8 | 46.5 / 147.3 / 96.3 | 48.0 / 140.2 / 86.4 |

* video (pinhole) clip: 40 프레임 중 37 장 남김 (이전 기록과 같은 3 장 거부), 37 장 등록, 점 9 945, rig frame 37 개 크기
  1, `SIMPLE_PINHOLE` f = 499.759 (렌더 500), Sim(3) 잔차 최대 0.00545 (τ = 0.0588), SfM 39.2 s. 이전 기록은 37 장, 점
  9 964, f = 499.747, 0.00549, 25.3 s 였다. crop 이 없는 kind 는 이 변경과 무관하다.
* 옛 이름 frame set 을 새 prefix 로, 옛 이름 거부를 끈 사본에서 돌리면 feature extraction (47.0 s) 뒤 COLMAP 4.0.4 의
  `rig_configurator` 가 exit −6 (abort) 이었다. 로그: "rig.cc:384 Check failed: camera_id.has_value() At least one
  image must exist for each camera in the rig". 거부가 있으면 같은 frame set 은 extraction 전에 exit 2 다 (§12.2 1).
* 읽는 법. 새 이름에서 rig frame 은 파노라마마다 하나이고 크기는 n_yaw 다. 이 clip 에서는 옛 이름도 모든 crop 을
  등록했고 기존 측정 (Sim(3), 방향) 은 두 이름 모두 그 장면의 한계 안이다. 새 이름의 Sim(3) 잔차와 up 방향 오차는
  이전 기록보다 두 run 모두 컸다. 이 차이의 원인은 조사하지 않았다. rig frame 을 거쳐 다른 view 와도 matching
  짝이 생겨 (§2.3 #5) sequential match 시간이 4–5 배였다 (§2.3 #20 과 같은 방향). COLMAP 은 실행마다 비트 단위로 같지
  않다 (점 수).

**V1 후속 1.** 이 단계에는 §10.2 의 G1 항목이 없다. 아래는 모두 2026-12-22 에 이 branch 의 작업 commit 위에서 돌린
값이다 **[ran]**. Python 3.11.18 (작업 venv) 에서 `PYTHONPATH` 로 이 branch 의 `minegs` 를 import 함을 확인했고,
`COLUMNS=300` 과 함께 돌렸다. 이 둘이 없으면 이 환경에서는 base 에서도 13 개가 실패한다 (자식 프로세스가 다른 checkout
의 editable install 을 import 하고, console 이 긴 basetemp 경로를 80 열에서 접는다) **[ran]**.
* `ruff check .` 과 `ruff format --check .`: 통과 (ruff 0.17.6, 293 파일).
* 새 테스트: `tests/test_phase3_interval_select.py` 의 114 개, `tests/test_phase3_video360_evidence.py` 의 23 개, V-T69
  의 1 개가 모두 통과했다 (138 passed). V-T64–V-T68 은 11 passed 다.
* 위험 목록의 기존 테스트 (§13.6 의 지킴 목록과 계획의 목록): visual run 과 stand-in 을 바꾼 뒤 35 파일
  (`tests/test_visual_*.py` 가운데 `test_visual_run`·`test_visual_run_tools` 를 뺀 18 개, Phase 3 의 새 두 파일,
  `test_phase3_gate`, `test_phase3_crop_rig`, `test_e2e`, `test_e2e_gate`, `test_cli`, `test_train_ingest_viz`,
  `test_phase4_compare`, `test_phase4_depth`, `test_phase4_trainer`, `test_phase5_plan`, `test_change_pair_negative`,
  `test_text_encoding`, `test_config_manifest`, `test_frames`, `test_dataset_frames`) 의 `-m "not viz"` 는 1660 passed,
  3 deselected (visual_real), failed 0, skip 0, xfail 0 (937 s). 뺀 두 파일은 따로 돌려 170 passed 다 (168 s).
  V-T64–V-T75 를 더한 뒤 계획의 대상 목록 (Phase 3 의 새 두 파일, `test_visual_run`, `test_visual_run_tools`,
  `test_visual_theta`, `test_visual_wording`, `test_phase3_gate`, `test_phase3_crop_rig`, `test_visual_real_hooks`,
  `test_visual_real_select`, `test_e2e*`) 은 651 passed, 10 deselected, failed 0, skip 0, xfail 0 (498 s).
* hooks: `-m` 없이 `tests/test_visual_real_hooks.py tests/test_visual_real_select.py` 는 12 passed, 10 deselected 다
  (hooks 의 개수 단언은 그대로 V-T50 둘을 센다).
* 실제 ffmpeg `6.1.1-3ubuntu5` (COLMAP 없음, `MINEGS_REQUIRE_VISUAL_REAL` 없음):
  `pytest -m visual_real tests/test_visual_real_select.py` 는 10 passed (V-T70, V-T71, V-T72 넷, V-T73, V-T74 둘, V-T75;
  가장 긴 것은 V-T74 4K 의 13.9 s).
* V-T50 의 프레임 전제: §12.2 의 V1 후속 1 8 (후보 200, 창 40, 남김 40, 불일치 0).
* 변이: Phase 3 쪽 49 개 (Phase 3 §17.11) 와 Phase 9 쪽 34 번 (Phase 9 §12.9). scratch 사본 하나에 변이 하나이고, 사본의
  `minegs` 를 import 함을 확인했으며 사본은 모두 지웠다. 처음에 기존 테스트로 잡히지 않은 visual run 의 넷 (kind video
  `--fps` 거부 없음, ffmpeg 레코드에 2.0 기대, `selection.method` 비교 없음, stand-in 이 프레임마다 한 장) 은
  V-T64·V-T65·V-T67·V-T68 이 잡는다. visual run 을 바꾼 뒤 Phase 3 쪽 22 개 (선택기·표본·레코드) 와 build·증거 변이 11
  개를 다시 돌려 결과가 같았다.
* 후보당 시간 (V-T74; 1 s, 30 fps clip; 컨테이너의 CPU 4 개를 다른 단계와 나눠 써서 참고값이다).

| | 후보 | decode ms | `blur_score` ms | `dhash` ms | build 전체 ms (후보당) |
|---|---|---|---|---|---|
| 1080p | 10 | 23.7 | 38.1 | 21.1 | 143.3 |
| 4K | 10 | 63.0 | 207.3 | 124.7 | 542.6 |

* 읽는 법. 190 s 4K 30 fps 영상 (Q48 메모의 가정 길이) 은 후보 1 900 개이고, 위 build 시간이면 단일 스레드 약 17 분,
  채점 (blur·dHash) 만은 약 10.5 분이다 **[inferred]**. Q48 (a) 의 약 32 분 (§13.6 의 비용) 보다 작다. HEVC 디코드는
  재지 않았다. CI 의 visual-real job 은 `-v -s` 로 같은 JSON 줄을 낸다.
* 대체 추출의 간격을 되돌리는 변이 (D8, 리뷰 1 회차 뒤): `tests/visual_fakes.py` 의 `build_inputs` 가 kind video 영상
  파일의 대체 추출에 `synthetic_fps` 10.0 을 주면, `build_inputs` 를 부르는 여섯 파일 (`test_visual_cli_surface`,
  `test_visual_fakes`, `test_visual_train`, `test_visual_train_failures`, `test_visual_trainer_input`,
  `test_visual_wording`) 과 `test_visual_records` 에서 12 failed, 495 passed 다 **[ran]**. 깨진 12 개는 모두 S6 밖이다:
  `test_visual_fakes` 의
  `test_sorted_file_lists_are_paired_silently`·`test_calls_record_argv_env_and_what_the_data_dir_held`,
  `test_visual_train` 의 vt29, `test_visual_train_failures` 의 vt16 둘, `test_visual_trainer_input` 의 일곱
  (`test_stand_in_sfm_writes_a_model_consistent_with_the_images`, vt16, vt14,
  `test_the_trainer_gets_every_record_image_including_unregistered_ones`, `test_the_link_mode_is_read_off_the_files`,
  `test_a_record_image_name_that_is_not_canonical_is_refused`,
  `test_a_binary_model_that_reads_back_differently_is_refused[point_track_image]`). 계획의 10 은 `test_visual_fakes` 를
  넣지 않은 계획 단계의 파일 묶음에서 센 수다. 그래서 S6 이 이름 지은 `build_inputs` 의 변경이 없으면 이름 없는 기존
  테스트가 깨진다.
* 리뷰 1 회차의 고침 뒤 (2026-12-22): `tests/test_phase3_interval_select.py` 는 136 passed 다 (§12.2 의 V1 후속 1 2,
  6, 9, 11, 12 의 테스트를 더하고 T39 의 한 이름을 고침). 그 고침의 변이 열하나는 모두 잡혔다 (Phase 3 §17.11 의 표
  끝). 위 계획의 대상 목록에 `test_cli`, `test_train_ingest_viz`, `test_frames`, `test_dataset_frames`,
  `test_phase8_h1_sample`, `test_gate_prep` 를 더한 18 파일의 `-m "not viz"` 는 807 passed, 10 deselected (visual_real),
  failed 0, skip 0, xfail 0 (596 s) 이고, `-m visual_real tests/test_visual_real_select.py` 는 10 passed 다 (35 s).
* 리뷰 2 회차의 고침 뒤 (2026-12-22): `tests/test_phase3_interval_select.py` 는 143 passed 다 (T48 의 조작 `other_kind`,
  T49 의 stdin, T50 의 다섯을 더함; §12.2 의 V1 후속 1 3, 12). 그 변이 넷과 다시 센 `_check_window_choice` 없음은 모두
  잡혔다 (Phase 3 §17.11 의 표 끝). Phase 3 의 새 두 파일, `test_e2e`, `test_e2e_gate`, `test_phase3_gate`,
  `test_phase3_crop_rig`, `test_gate_prep`, `test_change_pair_g1`, `test_frames` 의 `-m "not viz"` 는 381 passed,
  deselected 0, failed 0, skip 0, xfail 0 이다.
* 최종 검증 (2026-12-22, 리뷰 2 회차의 고침 위; 위와 같은 `PYTHONPATH` 와 `COLUMNS=300`) **[ran]**.
  * 전체 `pytest -m "not viz and not visual_real"`: 3300 passed, 1 skipped (`tests/test_phase6_live.py` 의 opt-in 하나,
    base `b8814fe` 와 같음), 38 deselected (viz 26, visual_real 12), failed 0, xfail 0 (2260 s; M1a 단계와 CPU 4 개를
    나눔).
  * `MINEGS_REQUIRE_VIZ=1 pytest -m viz`: 26 passed, 3313 deselected (viser 1.1.1, 20 s).
  * Python 3.10.20 (scratch venv): 계획의 대상 목록 (Phase 3 의 새 두 파일, `test_visual_run`, `test_visual_run_tools`,
    `test_visual_theta`, `test_visual_wording`, `test_visual_real_hooks`, `test_visual_real_select`, `test_phase3_gate`,
    `test_phase3_crop_rig`, `test_e2e`, `test_e2e_gate`) 의 `-m "not viz and not visual_real"` 은 680 passed, 10
    deselected 다 (832 s).
  * 따로 돌림: `tests/test_visual_real_hooks.py` 12 passed, `tests/test_phase3_gate.py` 49 passed, `tests/test_e2e.py`
    63 passed, `tests/test_e2e_gate.py` 32 passed.
  * CI smoke 블록 (`.github/workflows/ci.yml:182-249`, `:371-432`, 그 앞의 `:46` 합성 dataset 포함) 을 scratch 경로로
    손으로 돌려 exit 0 이고 "smoke ok" 다섯 줄이 나왔다 (21 s).
  * 실제 ffmpeg `6.1.1-3ubuntu5`: `pytest -m visual_real tests/test_visual_real_select.py` 는 10 passed 다 (30 s). V-T74
    의 후보당 시간은 1080p 에서 decode 40.1, `blur_score` 56.6, `dhash` 33.2, build 전체 161.5 ms 이고, 4K 에서 90.0,
    253.9, 140.4, 686.3 ms 다. 위 표보다 큰 것은 그때 부하가 달라서다 (참고값).
  * Phase 9 THETA 메시지: base `b8814fe` 와 이 branch 의 판독기가 같은 가짜 파일 12 개에 내는 문장이 바이트까지 같다.
    V-T69 의 literal 12 개도 base 의 출력과 같다.
  * 변이 전체를 다시 돌림: G1–G4, 리뷰, 고침 1·2 회차와 D8 의 변이 121 번 (같은 변경을 다른 테스트 묶음으로 다시 돌린
    것을 빼면 110 개) 을 사본 하나에 하나씩 돌렸고 120 번이 잡혔다. 남은 하나는 minegs 가 아니라 테스트 쪽 stand-in 의
    변이다 (리뷰의 TR20: stand-in ffmpeg 의 `pipe:1` 응답이 `EXIT` 에서 첫 장 뒤에 멈추지 않고 모든 장을 쓴 뒤 같은 code
    로 끝남). 끝의 exit code 가 같아 어느 테스트도 그 차이를 보지 않는다 (`test_visual_run_tools`, `test_visual_run`,
    `test_phase3_interval_select` 의 324 개에서도 남음). 리뷰 때 남았던 TR01 (maxval 254·1) 과 TR07 (창마다 도는 빈 창
    loop) 은 이제 잡힌다. 빈 창을 창마다 만드는 변이 (G1-M05, TR07, TR08, F1-06) 는 메모리를 다 쓰지 않게 테스트
    프로세스의 주소 공간을 `6 GiB` 로 막고 돌렸다.
* CI (`86cb70d`, PR #41) **[ran]**: run `51144452507` (pull_request) 과 `51144277331` (push) 의 여섯 job 이 모두 green
  이다. PR run 에서 core 3.10 (15 분 13 초)·3.11 (14 분 08 초)·3.12 (22 분 38 초) 는 각 3300 passed·1 skipped·38
  deselected 이고, viz 는 26 passed, visual-real 은 12 passed (V-T50 둘과 V-T70–V-T75, 테스트 5 분 08 초), dockerfiles
  는 통과했다. push run 의 visual-real 도 12 passed (6 분 06 초) 다.
* V-T50 `[video]` 의 CI 숫자 (STOP-1 감시): 두 run 모두 `extraction.fps` 10.0, 남김 40 장, 등록 40 / 렌더 40 (L 30),
  점 10 545 (PR run)·10 583 (push run), Sim(3) 중심 잔차 max 0.00467 (τ 0.05877 의 0.079), rms 0.00286, 방향 max
  0.187° (기록만) 이다. 임계값 방식 (Phase 9 §12.5 의 V-T50 표: 37 / 40, 0.092 τ) 과 같은 L·τ 로 통과했고 STOP 이
  아니다. `[video360]` 은 96 / 96, 잔차 max 0.00291·0.00188 (0.065·0.042 τ), 방향 max 0.224°·0.272° 다.
* V-T74 의 CI 숫자 (runner CPU 4 개, 참고값; PR run·push run): 1080p 후보당 decode 14.5·14.0, `blur_score` 15.6·18.2,
  `dhash` 8.8·11.2, build 83.1·93.3 ms; 4K 46.4·44.7, 87.8·125.7, 46.6·74.0, 264.6·353.5 ms.

**M1a.** 모두 2026-12-22 에 이 branch 의 작업 commit 위에서 돌린 값이다 **[ran]**. Python 3.11.18 (작업 venv), numpy
2.4.6, pydantic 2.14.4, pytest 9.2.0, ruff 0.17.6 이고, `PYTHONPATH` 로 이 branch 의 `minegs` 를 import 함을 확인했으며
`COLUMNS=300` 과 함께 돌렸다 (이 환경의 다른 checkout 의 editable install 과 80 열 접기 때문이다; base 에서도 같다).
OpenCV 는 `opencv-python-headless==4.11.0.86` (`cv2.__version__` 4.11.0, `cv2.aruco` 있음) 을 작업 venv 밖의 디렉터리에
설치해 OpenCV 가 필요한 실행에만 `PYTHONPATH` 에 두었다. 이 환경에는 COLMAP 4.0.4 가 없다.
* `ruff check .` 과 `ruff format --check .`: 통과 (`ruff format` 은 Markdown 을 포함해 331 파일).
* collection (OpenCV 없이): 전체 3657/3660 (3 deselected), `-m "not viz and not visual_real"` 3631/3660,
  `-m m1a_360_real` 1/3660, `-m visual_real` 2/3660. base 는 3149 와 3123 이었다. base 의 전체는 3151 (3149 + deselected
  2) 이고, M1a 가 더한 항목은 509 이며 (`tests/test_phase10_*.py` 505 와 P10-T129 넷), core job 의 식은 360-real 항목을
  뺀다. collection 은 cv2 를 import 하지 않는다.
* `tests/test_phase10_*.py`: OpenCV 와 함께 504 passed, 1 deselected (360-real) (247 s). OpenCV 없이 425 passed, 1
  deselected, 79 errors (193 s). 79 개는 모두 OpenCV 가 필요한 테스트의 fixture 가 setup 에서 내는
  `MissingDependencyError` 다 (skip 이 아님). OpenCV 가 필요 없는 모든 테스트가 OpenCV 없이 통과하고, viz·visual-real
  job 처럼 OpenCV 없이 모든 모듈이 collect 된다.
* 위험 목록의 기존 테스트 (계획의 지킴 목록, 바뀌지 않음, `-m "not viz and not visual_real"`; 작업 commit 마다 그 commit
  이 닿는 묶음을 돌림): heavy profile 을 쓰는 열일곱 파일 (`test_cli`, `test_e2e`, `test_phase5_train`,
  `test_phase5_train_torch`, `test_phase4_trainer`, `test_phase4_trainer_torch`, `test_phase6_chunks`,
  `test_phase6_torch`, `test_phase6_sync`, `test_train_ingest_viz`, `test_phase4_compare`, `test_phase5_compose`,
  `test_phase6_runpod`, `test_depth_render`, `test_visual_profiles`, `test_visual_train`, `test_visual_fakes`) 537
  passed; P10-19 의 지킴 (`test_phase3_gate`, `test_e2e`, `test_visual_reference`, `test_text_encoding`,
  `test_eval*.py`, `test_phase4_compare`) 232 passed; 문구·CLI 표면 (`test_text_encoding`, `test_visual_wording`,
  `test_phase8_viewer`, `test_phase8_layers`, `test_phase8_h1_sample`, `test_cli`, `test_visual_cli_surface`,
  `test_change_pair_cli`, `test_visual_separation`, `test_visual_real_hooks`) 와 TH10 문단의 지킴
  (`test_phase3_crop_rig`, `test_visual_run`, `test_train_ingest_viz`, `test_phase3_gate`, `test_visual_fakes`) 은 네 번
  돌려 (묶음이 서로 겹침) 991, 667, 584, 204 passed 다. 실패·skip·xfail 은 없다. `tests/test_visual_real_hooks.py` 는
  conftest 추가 뒤에도 12 passed 이고, `tests/test_phase10_360_real_hooks.py` 와 함께 29 passed 다. `-m viz` 의
  `tests/test_phase8_viewer.py tests/test_phase8_layers.py` 는 3 passed (viser 1.1.1).
* CI 시간 (이 기계, CPU 4 개를 다른 단계와 나눔, OpenCV 와 함께): `tests/test_phase10_g1.py` 97.8 s (geom: Theta 영상 약
  35–40 s, iPhone 약 16 s, 스틸 약 12 s, E57 약 5 s; img: 영상 약 22–24 s, 스틸 약 4.5 s; CLI 연결 약 17 s),
  `tests/test_phase10_exit_codes.py` 55.8 s, `tests/test_phase10_360_real_hooks.py` 12.3 s,
  `tests/test_phase10_detect.py` 와 `tests/test_phase10_tag_sheet.py` 합 25.9 s, 나머지는 파일마다 1 분 아래다. 이 값은
  `--cov` 없이 잰 것이고, 위 파일들만 더해도 191.8 s, Phase 10 전체는 247 s (약 4.1 분) 다. core job 은 `--cov=minegs`
  로 돌며 (`ci.yml:44`), 리뷰 1 회차가 이 기계에서 잰 `--cov` 의 늦어짐은 테스트마다 다르다
  (`test_g1_m1a_geom[theta_stills]` +57–75 %, `test_g1_m1a_img_end_to_end_through_the_cli` +3–10 %). 그래서 core job 의
  Python 판마다 약 5–6 분이 더해진다고 어림한다 (timeout 60 분). 첫 CI 실행의 파일별 시간을 여기에 더한다.
* 변이: §12.3 의 M1a 문단 (234 번, 233 잡힘, 1 동등).
* 리뷰 1 회차 뒤 (2026-12-22): 테스트 항목 11 을 더했다 (records 2, triangulate 1, rig360 2, site 1, datum 1, exit_codes
  4; 모두 OpenCV 가 필요 없다). collection 은 전체 3668/3671 (3 deselected), `-m "not viz and not visual_real"`
  3642/3671, `-m m1a_360_real` 1/3671 이고, M1a 가 더한 항목은 520 (`tests/test_phase10_*.py` 516 과 P10-T129 넷) 이다.
  `tests/test_phase10_*.py` 와 문서를 읽는 `tests/test_phase8_h1_sample.py`·`tests/test_gate_prep.py` 는 OpenCV 와 함께
  594 passed, 1 deselected (258 s), `tests/test_phase10_*.py` 는 OpenCV 없이 436 passed, 1 deselected, 79 errors (172 s;
  79 개 모두 위와 같은 fixture 의 `MissingDependencyError`) 다. `ruff check .`·`ruff format --check .` 통과 (331 파일).
* 리뷰 2 회차 뒤 (2026-12-22): 테스트 항목 17 을 더했다 (exit_codes 13, site 2, detect 1, rig360 1; 모두 OpenCV 가 필요
  없다). collection 은 전체 3685/3688 (3 deselected), `-m "not viz and not visual_real"` 3659/3688, `-m m1a_360_real`
  1/3688 이고, M1a 가 더한 항목은 537 (`tests/test_phase10_*.py` 533 과 P10-T129 넷) 이다. `tests/test_phase10_*.py` 는
  OpenCV 와 함께 532 passed, 1 deselected (267 s), OpenCV 없이 453 passed, 1 deselected, 79 errors (180 s; 79 개 모두
  위와 같은 fixture 의 `MissingDependencyError`) 이고 failed 는 없다. 문서를 고친 뒤 문서를 읽는
  `tests/test_phase8_h1_sample.py`·`tests/test_gate_prep.py`·`tests/test_phase10_infra.py` 는 121 passed 다.
  `ruff check .`·`ruff format --check .` 통과 (331 파일).
* 최종 검증 (2026-12-22, 리뷰 2 회차의 commit 위; 그 뒤의 commit 은 이 기록만 더한다; 실패·xfail 없음): 전체
  `pytest -m "not viz and not visual_real"` 는 OpenCV 와 함께 3658 passed, 1 skipped, 29 deselected (1600 s), OpenCV
  없이 3579 passed, 1 skipped, 29 deselected, 79 errors (1431 s) 다. skip 하나는 base 와 같은
  `tests/test_phase6_live.py:20` (live RunPod opt-in) 이고, deselected 29 는 viz 26, visual_real 2, `m1a_360_real` 1
  이다. OpenCV 없이 난 79 개는 모두 OpenCV 가 필요한 테스트 (`detect` 17, `exit_codes` 41, `g1` 3, `tag_sheet` 18) 의
  fixture 가 setup 에서 내는 `MissingDependencyError` 다. 두 실행은 서로, 그리고 아래 변이 sweep 과 CPU 4 개를 나눠
  썼다. `MINEGS_REQUIRE_VIZ=1 pytest -m viz` 는 26 passed (viser 1.1.1, 15 s) 다. 계획의 지킴 목록 열두 파일
  (`test_phase3_gate`, `test_text_encoding`, `test_phase3_crop_rig`, `test_visual_run`, `test_train_ingest_viz`,
  `test_phase4_trainer`, `test_depth_render`, `test_visual_profiles`, `test_phase8_viewer`, `test_phase8_layers`,
  `test_visual_wording`, `test_visual_real_hooks`) 만 돌리면 544 passed, 3 deselected (271 s) 다. G1-M1a gate 항목만
  (`tests/test_phase10_g1.py` 전부와 px·datum·layout 항목, 25 개) 돌리면 79.4 s 이고 (geom Theta 영상 19.7 s, img Theta
  영상 18.4 s, CLI 연결 14.7 s, geom iPhone 7.5 s, geom 스틸 5.3 s, img 스틸 4.2 s, px 3.1 s, geom E57 2.1 s, 나머지는
  하나에 1 s 아래), 찍은 숫자는 아래 표의 CI 설정 칸과 같다. Python 3.10.20 (scratch venv, numpy 2.2.6, pydantic 2.14.4)
  에서 `tests/test_phase10_*.py`, `tests/test_phase4_trainer.py`, `tests/test_text_encoding.py` 는 OpenCV 와 함께 631
  passed, 1 deselected (253 s) 다. `-m m1a_360_real` 은 `tests/test_phase10_360_real.py::test_g1_m1a_360_real` 하나만
  모으고, 기본 실행과 `-m "not viz and not visual_real"` 은 그것을 뺀다. 이 기계에서 `MINEGS_REQUIRE_M1A_360_REAL=1` 을
  주면 collection 이 exit 4 ("colmap is not on PATH") 다. §12.3 의 변이 234 를 저장소 사본마다 하나씩 다시 돌렸고 233 이
  잡혔으며, 남은 하나는 같은 동등 변이다. 각 변이의 테스트 묶음 152 개는 변이 없는 트리에서 모두 통과했다.
  `ruff check .`·`ruff format --check .` 통과 (331 파일).

G1 (§10.2) 의 실행 값이다. 허용치는 M0 값 그대로이고 아래 표의 항목이 통과했다 (G1-M1a-360-real 은 돌지 않았다, 표 아래
문단). 계약의 근거 (`:2481-2488`) 는 geom 모서리 최대 8.0 mm, `.ctr` 최대 3.4 mm, 받은 비율 100/96/78/96 %, img 모서리
최대 4.31·5.13 mm 다.

| gate | CI 설정 | 20 seed (테스트 모듈의 장면 그대로) |
|---|---|---|
| G1-M1a-px (P10-T6) | 면적 적분한 태그 24 개, seed 20261222, 변 60–110 px, 임의 회전, ±10 % 비등방; \|mean(참 − `corners_uv`)\| = 0.0024, 0.0013 px (허용 0.1), 모든 태그가 맞는 id 로 검출 | — |
| G1-M1a-geom Theta 영상 | seed 0: 28/28 받음, 모서리 최대 1.92 mm, `.ctr` 최대 0.84 mm | 560/560 = 1.0, 모서리 최대 3.94 mm, `.ctr` 최대 1.37 mm (20 seed 에 521 s) |
| G1-M1a-geom Theta 스틸 | seed 0–2: 비율 0.929 (천장 T10·T17 은 `too_few_centres`), 모서리 ≤ 7.10 mm, `.ctr` ≤ 2.41 mm | 520/560 = 0.929, 모서리 최대 7.10 mm, `.ctr` 최대 2.81 mm |
| G1-M1a-geom iPhone | seed 0–4: 99/118 = 0.839 (28 개 전체 대비 0.707), 모서리 ≤ 7.27 mm, `.ctr` ≤ 2.83 mm; 거부는 모두 `intersection_angle_below_min` | 378/469 = 0.806 (28 개 전체 대비 0.675; seed 마다 0.65–0.91), 모서리 최대 7.79 mm, `.ctr` 최대 3.13 mm |
| G1-M1a-geom E57 | seed 0–2: 1.0, 모서리 ≤ 1.52 mm, `.ctr` ≤ 0.81 mm | 560/560 = 1.0, 모서리 최대 1.76 mm, `.ctr` 최대 0.82 mm |
| G1-M1a-img Theta 영상 | 6/6 받음; crop 328 장에 검출 295; 틀린 id 0; 모서리 순서 틀림 0; 모서리 최대 2.98 mm, `.ctr` 최대 0.22 mm; 검출 모서리와 참값의 차 ≤ 1.73 px | — |
| G1-M1a-img Theta 스틸 | 5/6 받음 (천장 T99 는 파노라마 둘에서만 보여 `too_few_centres`); crop 88 장에 검출 73; 틀린 id 0; 순서 틀림 0; 모서리 최대 2.84 mm, `.ctr` 최대 0.46 mm | — |
| G1-M1a-img CLI 연결 | 4/4 받음, 각각 중심 넷; 모서리 최대 2.45 mm, `.ctr` 최대 0.35 mm; `eval register` 가 축척과 변환을 되찾음 | — |
| G1-M1a-datum | seed 1000–1019 (라이브러리), 70 m 갱도의 태그 14, 통제 7, 측량 모서리 축마다 2 mm, E57 `.ctr` 축마다 3 mm, offset 4.5–5.5e5 m, 임의 방위: 회전 최대 1.893 mrad (≤ 4), 통제 중심의 이동 최대 3.66 mm (≤ 15), 통제 LOO 최대 0.031 m (< 0.10), 20 seed 모두 반사 음성; 잡음 없는 T 는 모든 태그 점에서 1e-6 m 안; 강체 불변성 1e-6 m 안. `site datum-check` 를 거친 seed 7·8·9 (통제 5) 도 같은 허용치 안 | (왼쪽이 20 seed 다) |
| G1-M1a-layout | P10-T46 의 열 배치 (A–I, H2; §12.2 의 M1a 26) 가 모두 그 글자의 판정이고, P10-T57 은 비평면 거울상 `mirror`, 정상 `proper` | — |

G1-M1a-360-real 은 이 기계에서 돌지 않았다 (COLMAP 4.0.4 없음). CI job `m1a-360-real` 에서만 돈다. 이 기계의 증거는
COLMAP 대신 stand-in SfM 을 넣은 scratch harness 다 **[ran]**: `StandInSfm(frames="rig_config")` 에서 구조 검사가 모두
성립했고 (크기 8 인 frame 30 개, 각각 한 파노라마, 그 줄이 첫 줄, `pass`), COLMAP 에만 있는 검사 (4.0.4 판, 실제 실행)
만 실패했으며, TH7 은 1.1e-16 이었다 (stand-in 의 text 모델이 K 를 반올림한다; 고정 intrinsics 에서 실제 COLMAP 의 crop
K 차이는 0 이었다, `docs/PHASE9_CONTRACT.md:1941-1943`). `frames="view_directory"` 에서는 rig 검사가 실패했고 (크기 1 인
frame 240 개), fy 를 1e-5 흘리면 triangulate 가 거부해 (exit 2, 첫 줄 `refused`) 테스트가 실패했다. 시간: 렌더 약 45 s,
frame set 약 35 s, detect 약 7 s, triangulate 1 s 미만 (stand-in harness).

CI (PR #42) **[ran]**. 첫 commit `0b707c2` (run `51169722024` push, `51169862934` pull_request) 에서 core 3.10·3.11·3.12
는 모두 1 failed·3657 passed 였다. 실패는 `tests/test_phase10_datum.py::test_datum_check_cli_surface_and_help` 하나다.
CI 는 `GITHUB_ACTIONS` 를 두어 Typer 가 색 터미널로 help 를 내고, SGR 색 코드가 `--out-root` 를 갈라 문자열 비교가
깨졌다 (이 기계에서는 `GITHUB_ACTIONS=true` 로 재현). `f6f1f69` 가 그 테스트만 help 를 읽기 전에 SGR 을 지우게 했고
(Phase 9 의 CLI 테스트와 같은 방식; 단언은 그대로), 같은 환경에서 Phase 10 테스트 전부가 통과했다. 제품 코드는 바뀌지
않았다. `f6f1f69` 의 run `51174300709` (pull_request) 와 `51174290802` (push) 는 일곱 job 이 모두 green 이다.
pull_request run 에서 core 3.10 (20 분 20 초)·3.11 (16 분 13 초)·3.12 (16 분 35 초) 는 각 3658 passed·1 skipped·29
deselected 이고, viz 26 passed, visual-real 2 passed (V-T50 둘), `m1a-360-real` 1 passed (6 분 21 초), dockerfiles 는
통과했다. Python 3.12 는 CI 에서만 돌았다.
`m1a-360-real` (실제 COLMAP 4.0.4, CPU) 의 네 실행 (위 네 run) 은 모두 통과했다. 모두 rig frame 30 개가 크기 8 이고 각각
한 파노라마이며, crop 240/240·파노라마 30/30 이 등록됐고 TH7 은 0 (K 가 정확히 같음), TH8 은 1 이다. TH9 (한계 0.05) 는
0.0114–0.0151, TH10 의 `rot_disagreement_deg` (한계 0.5°) 는 0.076–0.202° 다 (기록만, 새 허용치로 판정하지 않음). SfM
단계는 230–329 s 였다. 그래서 §12.6 의 멈춤 조건은 일어나지 않았다.

V1 후속 1 (#41, main `5db13e0`) 을 합친 뒤 (2026-12-25, 이 기계) **[ran]**. `ruff check`·`ruff format --check` 통과 (335
파일). OpenCV 가 있는 전체 `-m "not viz and not visual_real"` 는 3835 passed·1 skipped·39 deselected 와 1 failed 다 (41
분 03 초; 다른 작업과 CPU 를 나눔). 실패는
`tests/test_visual_train.py::test_stale_visual_partials_are_removed_by_the_lock_holder_and_printed` 하나이고 원인은
실행의 임시 디렉터리 이름이다: 그 테스트는 minegs 가 찍은 문장 (경로가 들어 있다) 을 `visual_violations` 로 검사하는데,
이름 `merge-full` 의 `merge` 가 Phase 8 금지어다. 그 낱말이 없는 이름에서 그 파일은 세 번 모두 62 passed 다. 그 테스트는
M1a 앞의 것이라 고치지 않고 보고한다 (S6). viz 26 passed, 실제 ffmpeg 의 `tests/test_visual_real_select.py` 10 passed.
두 단계가 맞물리는 곳은 scratch 에서 봤다: 창 방식의 FrameSetRecord 1.1 과 schema 1.0 으로 되돌린 레코드를 `ingest tags
detect` 가 모두 읽고 태그를 찾았으며, triangulate 의 레코드 읽기도 1.0 을 1.1 로 옮긴다. merge commit 의 CI 결과는 PR
#42 본문에 적는다.

**M2.** 모두 2026-12-26 과 27 (UTC) 에 이 branch 의 작업 commit 위에서 돌린 값이다 **[ran]**. 아래의 개수와 시간은
마지막 코드의 것이고, dry-run, G1-M2 의 표, 시간과 메모리의 표 (52,356,958 점의 두 줄은 빼고) 는 그 앞의 commit 에서
돌렸다. Python 3.11.18 (작업 venv), numpy 2.4.6, pydantic 2.14.4, pytest 9.2.0, ruff 0.17.6 이다. OpenCV 4.11.0.86,
laspy 2.7.0, lazrs 0.8.2 는 작업 venv 밖의 디렉터리에 설치해 `PYTHONPATH` 로만 주었다. 이 branch 의 `minegs` 를 import
함을 확인했다. CPU 4 개를 다른 두 단계와 나눴고 이 단계의 테스트 process 는 전체 suite 의 두 반을 빼면 한 번에 하나였다.
**G1 (M2): 합성 테스트 통과, 실데이터 미실행.** AC-19 는 대기다.
* `ruff check .` 과 `ruff format --check .`: 통과 (346 파일).
* collection: 전체 4216/4229 (13 deselected), `-m "not viz and not visual_real"` 4190/4229, `-m viz` 26,
  `-m visual_real` 12, `-m m1a_360_real` 1. M2 가 더한 항목은 353 이다: 새 파일 넷의 349 와, `minegs/site/` 의 모듈마다
  하나씩 도는 `tests/test_phase10_infra.py` 의 문자열 검사 넷.
* `tests/test_phase10_*.py` 전부 (OpenCV, laspy 와 함께): 885 passed, 1 deselected (360-real) (198 s). 그 가운데 새 파일
  넷은 349 개다 (`publish_stream` 17, `k2_cloud` 143, `site_11` 54, `k2_register` 135).
* 저장소 전체를 훑는 검사와 문서를 읽는 테스트 (`test_text_encoding`, `test_visual_wording`, `test_phase8_export`,
  `test_phase8_viewer`, `test_phase3_gate`, `test_phase8_h1_sample`, `test_gate_prep`) 와 CLI 표면 (`test_cli`,
  `test_visual_cli_surface`): 354 passed (130 s).
* CI 의 console 처럼 (80 열, 색; `env -u COLUMNS GITHUB_ACTIONS=true`) 새 파일 넷과 `tests/test_phase10_site.py`: 384
  passed (38 s).
* Python 3.10.20, numpy 1.26.4, OpenCV 없음: 새 파일 넷 342 passed (누수 검사의 경우 일곱을 더하기 전).
* laspy 와 OpenCV 없이: `-m viz` 가 26/4229 로, 새 파일 넷이 349 로 오류 없이 collect 되고, `tests/test_phase10_site.py`
  와 `site_11` 은 89 passed 다.
* 핀이 든 1.0 site.yaml 하나의 `site validate` 출력을 base `e3acd74` 의 사본과 이 트리에서 내어 견줬다: 3,033 바이트가
  모두 같다.
* 전체 suite (core job 의 식 `-m "not viz and not visual_real"`, 테스트 파일을 둘로 나눠 나란히): 4181 passed, 1 skipped
  (사람이 켜야 도는 RunPod 테스트), 실패 없음 (915 s 와 1,155 s). 그 뒤에 더한 경우 여덟은 위의 885 에 들어 있다.
  `-m viz` 는 26 passed 다. `-m visual_real` 과 `-m m1a_360_real` 은 돌리지 않았다. CI 의 결과는 PR 본문에 적는다.

`k2` extra 의 dry-run (`:5444-5450`, P10-12). 더하기 직전인 2026-12-26 23:30–23:35 UTC 에 고친 `pyproject.toml` 로
돌렸다: `pip install --dry-run --ignore-installed --prefer-binary "./proj[<extras>]" "numpy<2"`. 여섯 번 모두 exit 0
이다.

| extras | Python 3.10.20 (pip 23.0.1) | Python 3.12.3 (pip 24.0) |
|---|---|---|
| `k2` | laspy 2.7.0, lazrs 0.8.2, numpy 1.26.4 | 같음 |
| `dev,e57,export,tags,k2` | 같은 셋, opencv-python-headless 4.11.0.86, pye57 0.4.19 | 같은 셋, 4.11.0.86, pye57 0.6.0 |
| `e57,video,tags,k2,eval,viz,export,runpod,dev` (`all` 에서 pdal 을 뺀 것; 계약의 조건이 아니라 기록) | 같은 셋, open3d 0.20.0, pycolmap 4.2.1, viser 1.1.1 | 같음 |

G1-M2 (LAS 부분) 의 값이다. 허용치는 M0 값 그대로다. 태그 아홉 (통제 다섯) 의 70 m 합성 장면에서 datum 의 잡음은 끄고,
찍은 모서리에 축마다 5 mm 의 잡음을 넣어 명령을 seed 100 개로 돌렸다. CI 의 테스트는 seed 여섯과 잡음 없는 경우를 돈다.

| 경우 | 결과 (100 seed) | 허용치 |
|---|---|---|
| 알려진 SE3 | 회전 최대 1.02 mrad, 통제 무게중심 최대 4.1 mm, 통제 LOO 최대 0.0153 m, 반사 음성 | 4 mrad, 15 mm, 0.10 m |
| 잡음 없음 | 모든 태그 점과 LAS 의 모든 점에서 T 가 1e-6 m 안 | 1e-6 m |
| 드리프트 5 mm/m | 기울기 4.91–5.08 mm/m, 표준오차 약 0.036; LOO 최대 0.213 m 이고 거부되지 않음 | ± 0.5 mm/m |
| 1 % 스케일 | \|s − 1\| 0.00982–0.01000, LOO 최대 0.410–0.420 m, 거부되지 않음 | 0.0099; 계약 (`:2385`) 의 "약 0.39 m" 는 저장소 밖 probe 의 장면에서 온 값이라 테스트는 0.35–0.45 m 를 본다 |

시간과 메모리 최대 (합성 자료, 명령마다 새 process, `ru_maxrss`. 52,356,958 은 PO 가 적은 큰 파일의 점 수이고, 그 두
줄은 LAS 와 정합의 출력을 tmpfs 에 두고 쟀다. 계약의 값 (`:5455-5456`) 은 M2 앞의 probe 다).

| 명령 | 점 수 | 시간 | 메모리 최대 |
|---|---|---|---|
| `ingest k2 cloud` (LAS 340 MB) | 10,000,000 | 2.4 s | 0.279 GB |
| `ingest k2 cloud` (LAS 1.78 GB) | 52,356,958 | 11.3 s | 0.293 GB |
| `ingest k2 cloud` (LAZ 159 MB) | 10,000,000 | 7.1 s | 0.282 GB |
| `ingest k2 register` | 1,500,000 | 1.2 s | 0.218 GB |
| `ingest k2 register` | 5,000,000 | 1.7 s | 0.294 GB |
| `ingest k2 register` | 12,000,000 | 3.1 s | 0.294 GB |
| `ingest k2 register` | 52,356,958 | 9.8 s | 0.293 GB |

1천만 점과 52,356,958 점의 LAS 에서 PLY 의 xyz 와 색은 따로 둔 판독기의 값과 같았다 (xyz 는 비트까지). 명령을 저마다 새
process 로 이어 돌린 것: `site datum-check` 0 → 핀 → `ingest k2 cloud --unit m` 0 → import 와 picked CSV 의 핀 →
`site validate` 0 → `ingest k2 register` 0 → 핀 → `site validate` 0 → `ingest k2 register` 를 다시 2 ("already computed
at").

### 12.6 한계와 미룬 것

(각 단계 PR 이 채운다. §13.4 의 열린 항목 가운데 그 단계에서 닫히지 않은 것을 포함한다.)

**crop-rig.**
* crop-rig 에는 G1 이 없다 (§1.5). 실제 COLMAP 의 rig frame 크기는 scratch probe 의 합성 clip 하나에서만 봤고, CI 에는
  없다. CI 의 실제 COLMAP 실행은 Phase 9 V1 의 `visual-real` 과 M1a 의 G1-M1a-360-real 이다. 실제 Theta 자료와 70 m
  실행은 하지 않았다.
* 옛 이름 거부는 접두사 검사다. 같은 parent 의 crop 이 실제 재구성에서 한 frame 으로 남고 K 가 고정되는지 (view 별
  등록 완전성, 중심 퍼짐, 회전 불일치, K 일치) 는 M1a 의 360 전제 (TH7–TH10) 가 본다.
* 기존 빈 곳 (고치지 않음): `check_frameset` 은 360 frame set 의 이미지마다 crop 레코드가 있는지 보지 않는다.
  `_check_crops` 는 레코드를 돌고 `_check_selection_consistency` 는 crop 의 parent 만 본다
  (`minegs/ingest/video/models.py:281-358`). 그래서 거부된 프레임의 crop 을 레코드 없이 SfM 입력에 넣는 제품 변이는
  `check_frameset` 을 통과했고, 테스트에서는 T3 과 거부된 프레임이 있는 `tests/test_phase3_crop_rig.py` 의 fixture 를
  쓰는 셋만 잡았다 (§12.3) **[ran]**. 이 검사를 더하는 것은 P10-14 밖의 새 거부라서 이 PR 은 하지 않았다. PO 에게
  보고한다.
* rig 로 묶이는 이름은 sequential matching 짝을 늘린다 (§2.3 #5, #20; §12.5 의 match 시간). Phase 9 V1 의
  `visual-real` 360 clip 크기와 M1a 의 G1-M1a-360-real job 시간에 닿는다.
* crop 이름이나 `image_prefix` 에 기대는 Phase 9 V1 의 테스트는 V1 PR 이 맞추고 Phase 9 §12 에 나열한다 (§13.3 S6).
  리뷰와 그 반영이 V1 branch `claude/phase9-v1` 의 `b2080bb` 에서 찾은 자리는 이렇다 **[read]** (줄은 그 commit 기준).
  `tests/visual_fakes.py:509` 는 stand-in SfM 의 rig 를 `image_prefix` 로 열쇠 삼고, `:544`·`:557`·`:566` 은 그 rig 를
  `f"{folder}/"` 로 찾는다. `:557` 은 같은 파노라마의 crop 을 view 접미사를 떼어 한 capture 로 묶는다.
  `tests/test_visual_trainer_input.py:836` 은 옛 이름을 손으로 적는다. 새 prefix `<view>/<view>_` 에서는
  `f"{folder}/" in rig` 가 거짓이 되어 오류 없이 다른 분기로 간다 (crop 마다 capture 하나, 기본 K, `cam_from_ref` 없음)
  **[inferred]**. V1 의 rebase 가 이 자리를 새 prefix 로 열쇠 삼고 접미사 대신 접두사를 떼게 맞춘다.
* §13.4 의 열린 항목 가운데 crop-rig 가 닫은 것은 없다. 자료를 기다리는 넷 (태그 family, E57 inventory, 측량 좌표계,
  K2 파일 목록) 과 LPIPS backbone sha256 의 실측은 그대로 대기다. §13.4 의 "P10-19 의 단계" 는 열린 항목이 아니다
  (아래 정정).

**정정 (§13.4, frozen).** §13.4 의 항목 "P10-19 의 단계 (PO 답 대기). PO 의 말은 P10-19 를 M1b 에 적었고, 이 계약은
S1 때문에 M1a 에 두자고 제안한다 (§13 머리말)." 는 merge 전에 이미 닫혀 있었다. PO 의 답 (나) (2026-12-17) 가 P10-19
와 그 테스트 P10-T52 를 M1a 로 정했고, §13 머리말과 §1.5 가 그 답을 적었다. M0 실행자가 merge 전에 PO 의 답을 계약에
옮기며 이 항목을 놓쳤다. §13.4 는 frozen 이라 merge 된 글을 그대로 두고 여기 적는다. 단계 PR 은 이 항목을 §12.6 의
대기 항목으로 세지 않는다.

**V1 후속 1.**
* PO 확인 (2026-12-22 의 답 뒤에 남은 물음; 막지 않고 기본값으로 진행한다).
  * PQ1. Phase 3 이 `--kind video360` **디렉터리** (JPEG 파노라마) 의 투영 증거도 읽는가. 기본값: 아니오. PO 는 "이중
    어안 영상" 이라 썼지만 "V1 의 THETA 투영 증거 판독" 은 폴더도 읽는다 (`minegs/visual/theta.py` 의
    `folder_projection_evidence`). AC-15·H1 경로가 실제 Z1 JPEG 폴더를 이 명령으로 돌리고 (Q51), MakerNote 의 offset
    기준은 확인하지 않은 가정이라 다르게 놓인 실제 파일을 읽을 수 없음으로 거부해 AC-15 를 막을 수 있다.
  * PQ2. "absent" 증거의 `--kind video360` 영상 파일을 Phase 3 에서 거부하는가 (P10-23 (b) 같은 긍정 증거). 기본값:
    아니오. "같은 거부" 는 V1 의 규칙이고 거기서 absent 는 진행한다 (Phase 9 #23). RMKN 을 잃은 재인코딩 dual-fisheye
    파일은 지나가고, 알려진 구멍으로 남는다.
  * PQ3 (관찰만, 바꿀 제안 없음). (b) 에서 timestamp 구멍이나 멈춘 구간은 이웃 창에 바이트가 같은 장을 남긴다 (§12.2 의
    V1 후속 1 7). Q20 (a) 가 아무것도 지우지 않게 정한다. 잘리거나 멈춘 휴대폰 clip 이 이것을 보일 수 있어 3차 촬영 전에
    알린다. Δ 의 하한이 없다는 것도 같은 관찰이다 (아래).
  * PQ4. 영상의 RMKN 판독은 폴더와 같은 확인하지 않은 offset 기준의 가정이고, 실제 stitched THETA MP4 로 돌려 본 적이
    없다 **[inferred]**. 다르게 놓인 실제 파일은 Theta 영상 센서 경로에서 exit 2 로 막힌다 (fail closed). PO 에게 3차
    자료 처리 전에 아래 명령을 실제 stitched THETA MP4 하나와 1차 촬영의 Z1 dual-fisheye MP4 하나를 SOURCE 로 한 번씩
    돌려 exit code 와 메시지만 적어 달라고 묻는다. OUT 은 저장소 밖의 새 빈 디렉터리이고 끝나면 지운다 (자료와 결과는
    저장소에 넣지 않는다). `--pano-*` 는 Phase 9 §5.5 의 Theta preset 값이다. `--pano-source` 가 없으면 증거를 읽기 전에
    그 옵션의 exit 2 로 끝나 두 파일이 같은 답을 내므로 물음에 답하지 못한다 **[ran]** (리뷰 1 회차, 가짜 MP4).

    ```text
    minegs ingest video frameset SOURCE OUT --kind video360 --duration-s 2 \
      --pano-source "theta preset v1 (unverified; docs/PHASE9_CONTRACT.md §5.5)" \
      --pano-vendor "RICOH THETA" --pano-az-sign -1 --pano-az-offset-deg 180
    ```

    읽는 법. stitched 파일에서 exit 0 이거나 증거와 무관한 실패 (예: ffmpeg 의 exit 1) 면 판독이 맞다. 그 파일에서
    "moov/udta/RMKN is there but cannot be read" 나 "the RICOH Image Type in moov/udta/RMKN is" (1 이 아닌 값) 가 나오면
    offset 가정이나 그 파일이 생각과 다르다: 보고하고 규칙을 풀지 않는다. Z1 파일은 "the RICOH Image Type in
    moov/udta/RMKN is 2 (DualFisheye)" 의 exit 2 가 기대값이다. 거기서 exit 0 이면 그 파일의 dual-fisheye 증거를 읽지
    못한 것이다 (RMKN 이 없음, 곧 PQ2 의 구멍, 또는 판독이 다른 값을 읽음). "cannot be read" 면 위와 같다. 어느 쪽이든
    보고한다 (가짜 파일로는 RMKN 2 가 exit 2, 읽을 수 없는 RMKN 이 exit 2, RMKN 1 이 증거를 지나 ffmpeg 의 exit 1 이다
    **[ran]**).
* 구멍과 멈춘 구간은 되풀이로만 보인다 (§12.2 의 V1 후속 1 7, V-T73). 테스트 clip 은 Matroska 다. MP4 의 기본 (CFR) mux
  는 구멍을 프레임 120 개로 채워 구멍이 없어지기 때문이다 **[ran]**. 실제 VFR MP4·MOV 도 `fps` 필터에서 같게 될 것이다
  **[inferred]**. 실제 iPhone clip 으로는 돌리지 않았다.
* Δ 의 하한이 없다. 빈 창은 구간으로 적어 레코드가 창 수로 커지지 않는다 (§12.2 의 V1 후속 1 6). 새 임계값은 없다. 남길
  장의 이름이 파일 시스템의 이름 길이를 넘을 만큼 짧은 Δ (기본 pattern 에서 약 1e-250 s 아래) 는 exit 2 다 (§12.2 의 V1
  후속 1 6). 그 전에 쓴 장은 `frames/` 에 남고 `frameset.json` 은 없다 (추출 중의 다른 실패와 같다).
* ffmpeg 4.4 (WSL2 Ubuntu 22.04 의 apt) 와 native Windows 는 NOT VERIFIED 다. 쓰는 옵션은 §12.2 의 표 (`:3341-3344` 행)
  뿐이고, 판을 검사하지 않는다. §5.9 의 `ffmpeg -version` probe 는 그대로다.
* 10 bit 영상은 `-pix_fmt rgb24` 로 8 bit RGB 가 된 뒤 채점되고 쓰인다. video360 의 임계값 방식 (PNG 추출) 은 바뀌지
  않았다.
* 대체 추출은 자기 파일과 이름을 쓴다 (`pattern % (w + 1)` 이 아니다). e2e 에서 대체 추출의 kind video 영상 파일은
  거부된다 (§12.2 의 V1 후속 1 12).
* e2e 의 옛 ledger 읽기 (§12.2 의 V1 후속 1 12) 는 PO 확인이다. ledger 가 config 가 준 60·6 과 그때의 기본을 가리지 못해
  둘을 기본으로 읽는다. 그래서 60·6 을 직접 적은 kind video 영상 파일의 config 는 이 PR 앞의 ledger 에서 다른 config 로
  거부된다 (exit 2; 두 값을 지우면 열리고 INGEST 가 stale 이다).
* 고치지 않은 기존 순서와 동작. ring·convention 의 거부는 여전히 `prepare_frameset_dir` 뒤다
  (`minegs/ingest/video/build.py:402-416`). 임계값 방식에서는 ffmpeg 가 PATH 에 없음 (exit 4) 과 `max_frames 0` (하나도
  남기지 못함) 도 `prepare_frameset_dir` 뒤라, `--overwrite` 와 함께면 이미 있는 frame set 을 지운 뒤 끝난다 **[ran]**
  (리뷰 1 회차; base `b8814fe` 에서도 같다). 창 방식은 둘을 그 앞에서 말한다 (§12.2 의 V1 후속 1 9). Phase 3 CLI 는
  ffmpeg 의 `CalledProcessError` 에 traceback 과 exit 1 이다 (`run_guarded` 는 `MinegsError` 만 바꾼다,
  `minegs/cli/_common.py:33-55`). visual run 의 exit 2 (`minegs/visual/run.py:713-717`) 가 그 예외에 기대므로 바꾸지
  않았고, T49 는 library 의 예외만 단언한다.
* `visual run --camera theta` 는 영상의 증거를 두 번 읽는다 (Phase 9 가 먼저, frame 단계에서 Phase 3; 1 ms 이하
  **[inferred]**).
* stage process 의 한계: kind video 의 표본 decoder 는 ffmpeg 를 죽이고 기다린다. "죽이고 기다리지 않음" 은 video360
  추출과 COLMAP 에만 남는다 (`minegs/visual/stage_process.py` 의 docstring).
* `docs/ARCHITECTURE.md:565` (§14 의 2026-12-20 항목) 는 (a) 의 문구 "창 안의 모든 디코드 프레임" 그대로다. ARCHITECTURE
  는 고치지 않았고, 이 §12.2 와 §13.8 이 기록이다. `configs/dataset/video.yaml` 의 `frames` (fps 2.0, blur 60, dedup 6)
  는 어느 코드도 읽지 않아 고치지 않았다 **[ran]** (계획 단계의 grep).
* runbook (M1a·M6). ffmpeg 판 줄을 적지 않는다. kind video 영상 파일에 `--fps`·`--blur`·`--hamming` 을 붙이지 않고 (exit
  2), 0.5 s 는 `--interval-s` 없이 기본이다 (Q24). Theta 360 영상은 stitched equirectangular export 여야 한다. 이 PR
  뒤에는 자기 메타데이터 (RMKN 의 RICOH Image Type, Spherical v1 XML) 가 stitched equirectangular 가 아니라고 하거나
  그것을 읽을 수 없는 영상 파일이 exit 2 다. 그런 증거가 없는 dual-fisheye 파일 (예: RMKN 을 잃은 재인코딩) 은
  지나가므로 (PQ2) export 설정은 PO 가 확인한다. 파노라마 스틸 폴더는 영향이 없다.
* V1 후속 2 에게. `minegs/ingest/common/projection_evidence.py` 가 이미 있다 (RD27 의 상자 walker, TIFF·MakerNote
  판독기, MP4 함수; JPEG 와 폴더 판독은 `minegs/visual/theta.py` 에 남음). §13.6 은 V1 후속 2 의 새 실제 테스트도
  `tests/test_visual_real.py` 에 두는데 (`:3321`), 그러면 같은 hooks 의 개수 단언
  (`tests/test_visual_real_hooks.py:141-151`) 에 걸린다. 이 PR 의 실제 ffmpeg 테스트는 그래서
  `tests/test_visual_real_select.py` 에 있다 (§12.2 의 V1 후속 1 18, PO 확인).
* V-T50 `[video]` 의 등록과 Sim(3) 은 창 방식으로 로컬에서 돌리지 않았다 (COLMAP 없음). CI 의 visual-real job 이 본다. L
  30, τ 0.0588 은 그대로이고, 넘지 못하면 STOP 이며 L 을 낮추지 않는다.
* `docs/ROADMAP.md:35` (Phase 9 행의 "NOT IMPLEMENTED") 는 Phase 9 V1 의 merge 뒤 맞지 않지만, 이 PR 이 맡은 줄이 아니라
  고치지 않았다.
* M1a 와의 병행 (§13.8). `docs/ROADMAP.md:36`, Phase 3 §17 의 새 번호, 이 §12.1–§12.7 의 행과 문단은 나중에 merge 되는
  PR 이 합친다. 이 PR 이 Phase 3 §17.10–§17.11 의 번호를 바꾸게 되면 `grep -rn '§17\.1[01]' docs minegs tests` 의 모든
  자리를 함께 바꾼다. 실행 중 문구인 `PHASE3_WORDING.ref` (`docs/PHASE3_CONTRACT.md §17.10`) 와 T51–T55 의 `PHASE3_REF`,
  코드와 테스트의 주석·docstring, `docs/PHASE3_ACCEPTANCE.md` 의 메모, Phase 3 §17.10–§17.11 안의 서로 가리킴, Phase 9
  §12.9, 이 §12 와 §13.8 이 그 자리다.
* §12.4 (hostile review) 에는 이 PR 이 적지 않았다.

**M1a.**
* G1 은 합성 자료뿐이다 ("G1: 합성 테스트 통과, 실데이터 미실행"). H1 (10 m 파일럿, `:2454`) 과 AC-15 의 TH10 재측정은
  실행하지 않았고 PO 가 `docs/PHASE10_ACCEPTANCE.md` 에 적는다. 실제 태그 인쇄·실제 Theta·iPhone·Matterport 자료는 쓰지
  않았다. native Windows 는 NOT VERIFIED 이고, WSL2 `/mnt/<drive>` 에서의 `os.link` 도 확인하지 않았다 (§10.3;
  `publish_method` 가 실제 방식을 적는다).
* G1-M1a-360-real 은 CI job `m1a-360-real` 에서만 돈다 (이 기계에 COLMAP 4.0.4 가 없음). 단언은 크기 8 인 rig frame,
  정확히 같은 K, TH8–TH10 통과이고, 어긋나면 허용치나 임계값을 바꾸지 않고 멈춰 PO 에게 보고한다. CI 실행의 결과와
  시간은 §12.5 에 있다.
* datum-check 의 통과 경로는 실데이터에서 M1b 전에는 닿지 않는다 (`:216-224`). E57 쪽 TagSetRecord (TLS_GLOBAL) 와
  ReferenceCloudRecord 는 M1a 의 모델과 `publish_set` 으로 0C 합성 dataset 위에 만든 stand-in 이고 M1b 의 생산 명령
  출력이 아니다. M1b 의 `site reference-cloud` 는 `minegs/site/consume.py` 가 읽는 PLY 머리
  (`comment minegs frame=TLS_GLOBAL` 하나, `element vertex N`, x y z `double`) 를 써야 하고, `triangulate --e57-dataset`
  은 detect 와 같은 0C `images_sha256` 꼴을 써야 한다.
* §13.4 의 열린 항목 가운데 M1a 가 닫은 것은 없다: E57 inventory (AC-9), 측량 좌표계, K2 파일 목록, LPIPS backbone
  sha256 은 그대로 대기다. 태그 family 는 S4 가 닫혔고 (§13.6 의 "S4 닫힘"), "P10-19 의 단계" 는 열린 항목이 아니다 (위
  "정정 (§13.4, frozen)"). 그래서 둘 다 대기로 세지 않는다.
* P10-T127 의 kind combined 반은 더하지 않았다. V1 후속 2 가 아직 merge 되지 않아 kind `combined` 의 frame set 이 load
  되지 않는다. 그래서 triangulate 의 `combined` 분기 (exit 2, M3-b 를 짚음) 는 테스트가 없고, 그 반은 M1a 와 V1 후속 2
  가운데 나중에 merge 되는 PR 이 더한다 (`:3312-3313`, `:3473`). `ingest tags detect` 도 kind `combined` 를 거부한다
  (`centre_groups` 는 video360·video·image_set 만 안다, §12.2 의 M1a 18). combined 의 TH2 중심 정체 (360 crop 은 그
  `parent_frame`, 휴대폰 영상 부분의 이미지는 그 자신) 는 M3-b 가 정하는 part 별 규칙 (`:3308`, P10-T143 `:3489`) 이고,
  triangulate 는 각 검출의 `centre_group` 을 자기 규칙과 비교하므로, detect 가 combined 를 거부하는 동안에는 combined
  frame set 의 det_ 레코드가 없다. 그래서 M3-b (P10-T143) 가 triangulate 의 거부를 바꿀 때 detect 의 거부도 같이 푼다.
  kind combined 테스트를 더하는 PR (M1a 와 V1 후속 2 가운데 나중) 은 두 거부를 함께 단언한다. Q47 (`:3310-3313`) 과
  §13.6 의 M3-b 행 (`:3544`) 은 triangulate 의 combined 규칙만 이름 짓는다. M1a 의 kind 테스트는 어느 단계도 더하지 않을
  kind 문자열 (`not_a_kind`) 을 쓰므로 M3-b·M5 가 M1a 의 테스트를 바꾸지 않아도 된다.
* runbook 의 휴대폰 영상 단계와 Theta 360 영상 파일의 투영 증거 거부 (스티칭되지 않았다는 증거나 읽을 수 없는 증거는
  exit 2, 증거가 없으면 통과; PO 관찰 답 2) 는 V1 후속 1 (#41) 에 기댄다. 이 PR 은 #41 뒤에 merge 되므로 둘 다 이 main
  에 있다. #41 앞의 main 에서 만든 휴대폰 frame set 은 옛 선별이라 runbook 은 그것을 Phase 10 자료로 쓰지 말라고 적는다.
* runbook 의 읽기 셋 (PO 확인). (1) Theta 360 영상의 `--fps <F>` 는 PO 에게 맡긴다: 계약이 값을 정하지 않고 runbook 도
  기본값을 두지 않으며, PO 가 쓴 값을 H1 표에 적는다. (2) 휴대폰 영상은 V1 후속 1 (#41) 의 창 방식으로만 돈다 (Q24 (a)·
  Q48 (b); 위 항목). (3) Matterport 의 검출 경로는 `dataset calibrate-camera` 뒤 `dataset from-e57`
  (`camera.mode: e57_pinhole`) 이다. §7.1 의 detect source 가 0C e57_pinhole dataset 이고 그것을 만드는 0C 명령은
  이것뿐이다. build config 는 `minegs dataset build-config-example` 에서 시작한다 (`dataset_id`, `source_frame`,
  `camera` 가 필수).
* `tests/conftest.py` 끝의 hook 추가는 계약 (§13.3 S6, §13.6 S6 행, §14.1 의 `ci.yml:30` 행) 이 이름 짓지 않은 테스트
  기반 추가다. 기존 hook 은 바이트 그대로이고 `tests/test_visual_real_hooks.py` 는 그대로 통과한다 (§12.5). PO 확인.
* `k2_import`·`k2_registration` 핀의 거부는 임시다 (§12.2 의 M1a 14). M2 는
  `tests/test_phase10_site.py::test_k2_pins_are_refused_until_m2` 를 이름 있는 변경으로 적는다. PO 확인.
* P10-T124 의 손상 탐색이 찾은 것 (고치지 않음, exit 1 이 아님): 같은 키를 두 번 적은 JSON 레코드
  (`tag_detections.json`, `sfm.json`, `tags.json`, `reference.json`, `datum.json`) 는 `json.loads` 대로 뒤의 값으로 읽혀
  받아들여진다. 등록 이미지가 없는 모델 (빈 `images.txt` 를 `sfm.json` 에 다시 묶은 것) 에서 triangulate 는 모든 태그를
  `too_few_centres` 로 적고 exit 0 이다.
* G1-M1a-geom 의 iPhone 비율은 seed 를 합한 값이다 (§12.2 의 M1a 28). seed 마다로 읽으면 이 재구성에서 seed 9·10·13 이
  0.70 아래다. 계약의 근거가 seed 마다의 값인지 PO 가 확인한다 (PO 확인).
* AC-12 의 "붙인 방향" 을 무늬 번호로 바꾸는 것 (§13.6 의 P10-31 문단: "측량은 붙인 방향과 물리 위치로 모서리를 적고,
  M1a 가 무늬 번호로 바꾼다") 은 코드가 아니다. 측량 CSV 의 id 는 무늬 번호 (`T<n>.c0`–`c3`) 만 받고, runbook 이 바로
  세워 붙인 AprilRobotics PNG 의 번호 대응 (오른쪽 아래·왼쪽 아래·왼쪽 위·오른쪽 위가 c0·c1·c2·c3) 을 적어 PO 가 무늬
  번호로 적게 한다 (PO 확인).
* 계획한 core job 의 CLI smoke 줄 (`minegs site --help`, tag-sheet 한 번, `--family tagStandard41h12` 의 exit 2) 은
  더하지 않았다 (`ci.yml` 을 작게 바꿈; 같은 경로는 `tests/test_phase10_exit_codes.py` 가 돈다).
* `docs/ROADMAP.md:35` (Phase 9 행) 는 아직 "계약 frozen (C0), NOT IMPLEMENTED" 라고 하지만 Phase 9 V1 은 merge 되었다
  (#39). 이 PR 은 그 줄을 고치지 않고 보고한다.
* PO 확인 질문 (기본값으로 구현했고 막지 않는다): PQ1 (§12.2 의 M1a 10) Phase 9 의 잠금 파일을 담은 조상도
  `phase9_visual_workdir` 로 거부하는가 (기본: 거부; P10-T27 은 `visual/<id>/visual.json` 만 적는다). PQ2 (M1a 20)
  `--page` 를 빼면 태그에 맞춘 쪽인가 (기본: 그렇다; 흰 여백 2 칸이면 200 mm 태그는 A4 (≤ 140 mm) 에도 A3 (≤ 198 mm)
  에도 맞지 않는데 §7.1 의 예는 `--side-mm 200` 이다). PQ3 (M1a 21) triangulate 가 frame set 을 검출 레코드의
  `path_as_given` 으로 찾는가 (기본: 그렇다; 상대 경로면 현재 폴더에 기대므로 runbook 은 절대 경로를 권한다; 계약은
  frame set 경로를 어느 레코드에도 두지 않는다). PQ4 (M1a 25) SFM_INTERNAL 태그 레코드의
  `side_lengths_m`·`ctr_sigma_pred_mm` 은 frozen 이름이 `_m`·`_mm` 이지만 SfM 단위다 (기본: 기록하고 `frame` 이 단위
  체계를 적는다; metric 이 아니다). PQ5 (M1a 26) P10-T46 의 글자 배치를 TH15 규칙으로 다시 만들었다 (보고만).

**PO 답 (2026-12-25, 2026-12-26).** 위 "V1 후속 1" 의 PQ1–PQ4 와 "M1a" 의 PQ1–PQ5 에 PO 가 답했다. 답과 읽기는 §13.10
이다. #41 PQ4 의 결과도 왔다: 실제 THETA Z1 원본 MP4 셋이 모두 exit 2, Image Type 2 (DualFisheye) 다. 합친 MP4 의 확인만
대기로 남는다. 위 글의 "3차 촬영" 과 "3차 자료" 는 4차로 읽는다 (§13.9 의 "촬영 번호"). 이 개정의 결정 가운데 둘이 이
절의 미룬 항목을 바꾼다 (§13.9). P10-38 은 kind `combined` 를 구현하는 일을 보류했다. P10-39 는 K2 핀의 거부를 푸는 M2
를 M3 앞으로 당겼다.

**M2.**
* **AC-19 는 대기이고 merge 를 막는다 (`:5881-5888`, `:6040`).** PO 가 실제 K2 파일 둘로 `ingest k2 cloud … --unit m` 을
  한 번씩 돌려 exit code 와 점 수를 준다. 기대는 둘 다 exit 0 과 52,356,958, 48,051,576 이다. 실제 파일은 이 저장소와 이
  기계에 없고 minegs 는 아직 하나도 열지 않았다. 다르면 판독기를 말없이 넓히지 않고 까닭을 찾아 보고한다 (S3). 돌리는
  법은 `docs/PHASE10_ACCEPTANCE.md` §8 이다.
* G1 은 합성 자료뿐이다 ("G1 (M2): 합성 테스트 통과, 실데이터 미실행"). `ingest k2 register` 는 DatumRecord 와 tag36h11
  태그가 있어야 하므로 실데이터에서는 4차 촬영과 M1b 뒤에만 돌 수 있다. 3차 촬영의 K2 는 가져오기까지만 된다. native
  Windows 는 NOT VERIFIED 이고, WSL2 `/mnt/<drive>` 에서의 hard link 도 확인하지 않았다 (`publish_method` 가 실제 방식을
  적는다).
* §13.4 의 열린 항목 가운데 K2 파일 목록 (`:4100-4101`, `:4144`) 은 PO 답과 `docs/PHASE10_K2_AUDIT.md` 로 닫혔고, laspy
  의 dry-run (`:4143`) 은 §12.5 의 "M2" 가 닫는다. 측량 좌표계와 E57 inventory 는 M2 의 몫이 아니고 그대로 대기다.
* TH20 은 틀린 단위를 찾는 검사다. 야드 (|s − 1| 0.086) 나 9 % 틀린 점군은 지나간다 (`:5502-5505`). 그 값은 레코드에
  남는다. CSV 에서 태그 둘이 뒤바뀐 경우도 언제나 거부되지는 않는다. 태그 아홉의 합성 장면에서 통제 태그 둘을 바꾼 열
  경우는 모두 거부됐고 (TH20 아홉, 반사 하나), 검사 태그 둘을 바꾼 경우는 거부되지 않고 검사 잔차 약 17 m 로 드러났다
  **[ran]**.
* LAZ 의 한계. 헤더의 점 수를 한 압축 조각 안에서 줄인 파일은 찾지 못한다 (`:5473`). 테스트에서 60,000 점의 수를 59,999
  로 고친 파일은 가져와지고 화면이 59,999 를 적는다. LAZ 에는 점의 checksum 이 없다. 압축된 점의 한 바이트를 뒤집은 400
  번 가운데 9 번은 점 수가 맞고 좌표가 다르게 읽혔다 **[ran]** (계획 단계의 probe). 표를 파일 끝에 적은 LAZ 와 조각의
  크기가 가변인 LAZ 는 거부된다 (§12.2 의 M2 7). PO 의 두 파일은 LAS 라 여기에 닿지 않는다.
* 헤더에 남는 한계. foot 이라고 적은 합성 LAS 의 헤더와 기록 387 바이트에서 비트를 하나씩 뒤집어 `--unit m` 으로
  판독했다. 3,096 가지 가운데 120 가지가 들어왔고, 모두 user id `LASF_Projection` 의 글자 자체가 깨진 것이다 **[ran]**.
  그런 파일에는 좌표계 기록이라고 알아볼 것이 없다. 축척이나 offset 이 다른 유한한 값으로 바뀐 파일도 판독만으로는 찾지
  못한다. 1 에서 0.10 넘게 벗어난 축척은 정합의 TH20 이 거부하고, 그보다 작은 차이는 레코드에 남는다.
* lazrs 가 panic 을 내는 손상된 LAZ 에서는 거부 메시지 앞에 라이브러리 자신의 문장이 stderr 에 찍힌다. exit 2 이고
  Python traceback 과 남은 파일은 없다. process 의 stderr 를 돌려 그 문장을 감추지는 않았다. 알려진 경우 (laszip 기록의
  항목 크기) 는 읽기 앞의 검사가 거부한다. 바이트 하나에서 셋을 아무렇게나 바꾼 LAZ 1,500 개에서는 panic 도 process 의
  죽음도 없었다 **[ran]**.
* hard link 가 없는 디스크에서는 쓰는 동안 자리가 두 배 든다 (§12.2 의 M2 2). 실제 K2 한 스캔의 점군은 약 1.4 GB 다.
  정합을 하면 TLS_GLOBAL 로 옮긴 점군이 같은 크기로 하나 더 생긴다.
* `scanner_assisted` 와 `dark_masks` 는 구조뿐이다. `scanner_assisted` 를 읽어 비교하는 명령은 없고, `dark_masks` 의
  핀은 M3-b 까지 거부한다. 그 거부를 단언하는 `site_11::test_t159_a_dark_masks_pin_is_refused_until_m3b` 와
  `k2_register::test_t159_a_dark_masks_pin_is_refused_by_every_command` 는 M3-b 가 핀 검증의 단언으로 바꾼다
  (`:6158-6159`).
* 하지 않은 것: `ingest k2 register --tags`, 실측 거리의 진단 명령 (Q88), 3DGS PLY 로더, 단위의 환산, `poses.csv` 와
  사진의 판독, centerline 투영을 나누는 일 (M3-a, RD52).
* M1b 와의 병행. 누수 검사 (통제 CSV 의 검사 태그 id) 는 나란히 진행하는 M1b 의 `minegs/site/regcheck.py` 에도 같은
  뜻으로 들어간다. 두 단계가 모두 merge 된 뒤 하나로 줄일 수 있다. 나중에 merge 되는 PR 은 합친 트리에서 자기 정합
  테스트를 돌린다.
* 다른 단계의 항목. K2 점군의 깊이 감사와 감사 기준의 검사 (P10-T165) 는 M3-a, 감독 스캔의 자격 (TH16 을 더 봄) 은 M3-s
  가 한다.
* PO 확인 (기본값으로 구현했고 막지 않는다; 괄호는 §12.2 의 M2 번호).
  * publisher: hard link 가 없는 디스크에서 다 쓴 파일을 복사한다 (2).
  * 단위: `las_geokey` 의 note 문장, GeoKey 1024 를 보지 않음 (5). WKT 가 함께 있어도 유효한 GeoKey 가 정하는 것은
    계약의 단위 표 그대로라 질문이 아니다.
  * 판독: 점 0 개인 파일의 거부 (6), 거부하는 LAZ 의 꼴과 thread 하나인 판독기 (7), 속성 이름 `scan_angle`, laspy 의
    판을 적지도 검사하지도 않음 (8).
  * site.yaml: K2 센서의 `view_model` 은 1.1 파일에서만 `none` 으로 제한 (10).
  * 결속: 정합 레코드의 분할이 다르면 exit 3, 레코드가 묶은 입력이 핀되어 있지 않으면 exit 2 (11). 센서는 import 의
    핀으로 찾고, `--picked` 는 핀한 CSV 와 같아야 하며, 통제와 검사 태그는 모두 찍어야 하고 사진 태그는 빠져도 됨 (12).
    picked CSV 의 sha256 은 `inputs[]` 에만 적음 (16).
  * 정합: TH15 를 datum 의 CSV 에서 다시 계산하고, 평평한 배치에서는 반사를 사유로 세지 않음 (14), 드리프트의 정의와
    부호 (15).

### 12.7 개정 표시 (§14.3)

(각 개정을 구현하는 PR (단계 PR 과 `claude/phase3-crop-rig`) 이 채운다. 해당 계약의 구현 기록 절에 넣은 개정 표시 소절을
§14.1 의 행과 함께 적는다.)

| PR | 넣은 개정 표시 소절 | §14.1 의 행 | §14.3 의 행 |
|---|---|---|---|
| `claude/phase3-crop-rig` | `docs/PHASE3_CONTRACT.md` §17.8 "Phase 10 계약의 개정 표시: 360 crop 이름과 rig (P10-14, 2026-12-17)" (base 959 행 뒤, 파일 끝) | `docs/PHASE3_CONTRACT.md:371-372` 행; `minegs/ingest/video/build.py:287` … `tests/test_phase3_gate.py:433` 행 | Phase 3 의 P10-14 행 |
| `claude/phase3-crop-rig` | `docs/PHASE9_CONTRACT.md` §12.7 "Phase 10 계약의 개정 표시: #13·O-6 이 P10-14 (b) 로 닫힘 (2026-12-17)" (base 1854 행 뒤, §13 앞) | `docs/PHASE9_CONTRACT.md:1892` (#13) 과 `:1925` (O-6) 행 | Phase 9 의 #13·O-6 행 |
| `claude/contract-realdata` | `docs/PHASE3_CONTRACT.md` §17.9 "Phase 10 계약의 개정 표시: 실데이터 결정 (P10-32·P10-33, 2026-12-20)" (base `aff7e5f` 992 행 뒤, 파일 끝) | 2026-12-20 의 RD15–RD18 행 | Phase 3 의 2026-12-20 행 |
| `claude/contract-realdata` | `docs/PHASE9_CONTRACT.md` §12.8 "Phase 10 계약의 개정 표시: 실데이터 결정 (P10-32·P10-33, 2026-12-20)" (base `aff7e5f` 2783 행 뒤, §13 앞) | 2026-12-20 의 RD19–RD23 행 | Phase 9 의 2026-12-20 행 |
| V1 후속 1 `claude/phase10-v1fu-select` | `docs/PHASE3_CONTRACT.md` §17.10 "Phase 10 계약의 개정 표시: video360 영상의 투영 증거 거부 (PO 2026-12-22)" (base `b8814fe` 1038 행 뒤, 파일 끝) | 없음 (PO 확인 답 2026-12-22 의 관찰 답 2, §13.8) | 없음 |
| M1a `claude/phase10-m1a` | `docs/PHASE3_CONTRACT.md` §17.12 "Phase 10 계약의 개정 표시: eval register 의 target CSV frame 열 거부 (P10-19, M1a)" (main `5db13e0` 1276 행 뒤, 파일 끝) | `minegs/eval/register/run.py:101-102` 와 `docs/PHASE3_CONTRACT.md` §7 규칙 (`:461-478`) 행 (P10-19) | Phase 3 의 P10-19 행 |
| M1a `claude/phase10-m1a` | `docs/PHASE8_CONTRACT.md` §12.9 "Phase 10 계약의 개정 표시: CI core job 의 tags extra (M1a)" (base `b8814fe` 1459 행 뒤, §13 앞) | `.github/workflows/ci.yml:30` 과 `docs/PHASE8_CONTRACT.md:612` 행 | Phase 8 의 core job 행 |
| `claude/contract-realdata-2` | `docs/PHASE3_CONTRACT.md` §17.13 "Phase 10 계약의 개정 표시: 실데이터 결정 (P10-36·P10-37·P10-38, 2026-12-25)" (base `13d5a63` 1303 행 뒤, 파일 끝) | 2026-12-25 의 RD34, RD38, RD42 행 | Phase 3 의 2026-12-25 행 |
| `claude/contract-realdata-2` | `docs/PHASE4_CONTRACT.md` §14.6 "Phase 10 계약의 개정 표시: 스캐너 보조 깊이 감독 (P10-40, 2026-12-25)" (base `13d5a63` 754 행 뒤, 파일 끝) | 2026-12-25 의 RD54 행 | Phase 4 의 2026-12-25 행 |
| `claude/contract-realdata-2` | `docs/PHASE9_CONTRACT.md` §12.10 "Phase 10 계약의 개정 표시: 실데이터 결정 (P10-36·P10-37·P10-38, 2026-12-25)" (base `13d5a63` 2971 행 뒤, §13 앞) | 2026-12-25 의 RD35, RD39, RD43 행 | Phase 9 의 2026-12-25 행 |
| M2 `claude/phase10-m2` | `docs/PHASE8_CONTRACT.md` §12.10 "Phase 10 계약의 개정 표시: CI core job 의 k2 extra (M2)" (base `e3acd74` 1480 행 뒤, §13 앞) | 2026-12-25 의 RD48 행 | 목록 "표시 소절이 없는 2026-12-25 행" 의 RD48 항목 (`:6797-6798`) |
| M2 `claude/phase10-m2` | `docs/ARCHITECTURE.md` §14 의 2026-12-27 항목 (base `e3acd74` 593 행 뒤; 계약이 아니라 표시 소절 대신 항목이다) | `docs/ARCHITECTURE.md:105-119` 행 (`:6654`) | ARCHITECTURE 행 (`:6763`) |

Phase 9 §12.7 이 §13 앞에 27 줄을 넣으므로, 이 PR 뒤에는 Phase 9 의 base 1855 행부터 27 줄 밀린다 (#13 은 1919 행,
O-6 은 1952 행). 이 문서는 머리말의 인용 규칙대로 그 줄도 base 번호로 인용한다. Phase 3 §17.8 은 파일 끝에 붙어 밀리는
줄이 없다.

`claude/contract-realdata` 의 Phase 9 §12.8 (53 줄) 은 Phase 9 의 §13 앞 (base `aff7e5f` 2783 행 뒤) 에 들어가므로, 그 PR
뒤에는 Phase 9 의 base 2784 행부터 53 줄 밀린다 **[ran]** (`git diff -U0 aff7e5f -- docs`). 이 문서의 2026-12-20 글 (§13.6,
§13.7, §14 의 2026-12-20 행, §14.4) 은 그 줄도 base `aff7e5f` 번호로 인용한다. Phase 3 §17.9 는 파일 끝에 붙어 밀리는 줄이
없다 **[ran]**. 이 PR 은 개정을 구현하는 PR 이 아니지만 두 표시 소절을 넣는다. 그 이유는 §14.4 에 있다.

**V1 후속 1.** P10-33 의 구현 사실 (Phase 3 §17.11, Phase 9 §12.9) 은 개정 표시가 아니라 구현 기록이라 위 표에 넣지
않았다 (P10-33 의 표시는 #40 의 Phase 3 §17.9·Phase 9 §12.8 이다). 관찰 답 2 의 거부는 §14.1 에 행이 없는 새 개정이라
Phase 3 §17.10 이 표시하고, 근거는 §13.8 이다. 줄 밀림은 이렇다 (모두 base `b8814fe` 의 줄; V1 후속 1 의 글은 그 뒤의
줄도 base 번호로 인용한다). Phase 3 §17.10–§17.11 은 파일 끝에 붙어 밀리는 줄이 없다. Phase 9 §12.9 (135 줄) 는 빈 2836
행 뒤에 들어가 Phase 9 의 2837 행 (§13) 부터 135 줄을 민다. 이 문서에서는 §12.1 의 행 (2744 행 뒤, 1 줄) 과 문단 (2750
행 뒤, 5 줄), §12.2 의 블록 (2798 행 뒤, 191 줄), §12.3 (2835 행 뒤, 5 줄), §12.5 (2889 행 뒤, 96 줄), §12.6 (2924 행
뒤, 82 줄), §12.7 의 행 (2936 행 뒤, 1 줄) 과 이 문단 (2945 행 뒤, 9 줄), §13.8 (3722 행 뒤, 45 줄) 이 들어간다. 그래서
§13 (2947 행) 은 390 줄, §14 (3724 행) 와 §15 (3921 행) 는 435 줄 밀린다.

**M1a.** §14.1 의 M1a 행 가운데 코드·설정 행 (`pyproject.toml` 의 `tags`, `minegs/viz/wording.py`,
`minegs/core/publish.py`, RD29 의 heavy YAML) 은 표시 소절이 없고 §12.2 가 적는다 (아래 §14.3 의 "표시 소절이 없는 §14.1
행"). RD1–RD4 는 이 문서의 절이라 다른 계약의 표시 소절이 없다. M1a 의 줄 밀림은 이렇다. V1 후속 1 (#41, main `5db13e0`)
이 먼저 merge 되어, 이 문단은 그 뒤의 자리와 두 PR 을 합친 밀림을 적는다. M1a 의 글은 밀린 줄도 base `b8814fe` 번호로
인용한다. Phase 3 §17.12 는 파일 끝에 붙어 밀리는 줄이 없다 (V1 후속 1 이 §17.10·§17.11 을 써서 §17.10 에서 다시
매겼다). Phase 8 §12.9 (21 줄) 는 1459 행 (빈 줄) 뒤에 들어가 1460 행 (§13) 부터 21 줄을 민다 (§13 은 1481 행으로). 이
문서에서 M1a 가 넣은 것은 main `5db13e0` 의 줄로 §12.1 의 행 (2745 행 뒤, 1 줄) 과 문단 (2757 행 뒤, 6 줄), §12.2 의
블록 (2996 행 뒤, 343 줄), §12.3 (3038 행 뒤, 95 줄), §12.5 (3188 행 뒤, 119 줄), §12.6 (3305 행 뒤, 62 줄), §12.7 의 행
(3317 행 뒤, 2 줄) 과 이 문단 (3336 행 뒤, 12 줄) 이고 (`git diff -U0 5db13e0 -- docs` 의 hunk 자리) 모두 640 줄이다. V1
후속 1 의 몫 (§13 까지 390 줄, §14 부터 435 줄) 과 합치면 base `b8814fe` 의 §13 은 2947 행에서 3977 행으로, §14 는 3724
행에서 4799 행으로, §15 는 3921 행에서 4996 행으로 밀린다.

**`claude/contract-realdata-2`.** 이 PR 은 문서만 고치고 개정을 구현하지 않지만, 위 표의 표시 소절 셋을 넣는다. 이유와
넣은 자리의 표는 §14.5 에 있다. 줄 밀림은 base `13d5a63` 의 줄로 적는다 (`git diff -U0 13d5a63 -- docs` 의 hunk 자리)
**[ran]**. Phase 3 §17.13 과 Phase 4 §14.6 은 파일 끝에 붙어 밀리는 줄이 없다. Phase 9 §12.10 (42 줄) 은 빈 2971 행 뒤에
들어가 2972 행 (§13) 부터 민다. 이 문서에서는 §12.6 의 문단 (3931 행 뒤, 6 줄), 이 절의 행 (3945 행 뒤, 3 줄) 과 이 문단
(3976 행 뒤, 8 줄) 이 들어가 §13 (3977 행) 부터 17 줄 밀린다. 그 뒤의 밀림은 §14.5 에 있다. `docs/PHASE10_ACCEPTANCE.md`
에는 머리말 끝의 빈 21 행 뒤에 문단 하나 (5 줄) 가 들어가 22 행부터 민다. 2026-12-25 의 글은 밀린 줄도 base 번호로
인용한다.

**M2.** §14.1 의 2026-12-25 행 가운데 M2 의 코드 행 (RD50, RD52 의 M2 몫, RD48 의 `pyproject.toml` 과 `ci.yml`, RD58 과
RD63 의 구조) 은 표시 소절이 없고 §12.2 의 "M2" 가 적는다. 이 문서의 절인 RD46, RD47, RD49, RD51 도 다른 계약의 표시
소절이 없다. `docs/PHASE10_ACCEPTANCE.md` 에서는 §7 의 번호를 나란히 진행하는 M1b 에 남기고 §8 을 썼다. 줄 밀림은 base
`e3acd74` 의 줄로 적는다 (`git diff -U0 e3acd74 -- docs` 의 hunk 자리) **[ran]**. Phase 8 §12.10 (17 줄) 은 빈 1480 행
뒤에 들어가 1481 행 (§13) 부터 민다. ARCHITECTURE 의 항목 (10 줄) 은 593 행 뒤에 들어가 마지막 594 행만 민다. 이
문서에서는 §12.1 의 행 (2746 행 뒤, 1 줄) 과 문단 (2764 행 뒤, 6 줄), §12.2 의 블록 (3346 행 뒤, 120 줄), §12.3 (3483 행
뒤, 55 줄), §12.5 (3752 행 뒤, 64 줄), §12.6 (3937 행 뒤, 53 줄), 이 절의 행 (3954 행 뒤, 2 줄) 과 이 문단 (3993 행 뒤,
10 줄) 이 들어간다. 그래서 §13 (3994 행) 부터 끝까지 311 줄 밀린다. M2 의 글은 밀린 줄도 base 번호로 인용한다. 나란히
진행하는 V1 후속 2 나 M1b 가 먼저 merge 되면 이 자리는 merge commit 에서 다시 맞춘다.

## 13. PO 결정과 STOP

PO 가 2026-12-17 에 P10-1–P10-30 을 정했다. §13.1·§13.2 표의 오른쪽 열 "결정 (2026-12-17)" 이 계약이다.
"선택지"·"추천"·"근거" 열은 초안의 기록으로 남긴다 (그 열의 M1 은 나누기 전의 M1 이다). 추천과 다른 결정은 P10-14 의
구현 자리 하나다: M1 이 아니라 Phase 9 V1 merge 전의 별도 PR `claude/phase3-crop-rig` 가 구현한다. 추천이 조건이나 PO 의
선택을 남긴 행 (P10-9, P10-12, P10-13, P10-15, P10-16, P10-20, P10-28) 은 "결정 (2026-12-17)" 열이 그 조건과 선택을
적는다. PO 는 그 밖에 M1 을 M1a·M1b 로 나눴다 (§1.5). 본문 규칙도 이 결정에 맞췄다. PO 는 같은 날 P10-19 의 자리를 M1a
로 옮겼다 (PO 의 말 다음 문단). "지시서와 다름" 열은 지시서의 추천과 다른 곳과 그 이유를 적는다 (지시서 §10 "지시서의
추천과 다르면 이유를 적는다"). 다른 곳은 §4 (D1–D30) 와 이 절의 "지시서와 다름" 열에 있다 (§1.6). 근거 열의 probe 는 §15
에 있다.

PO 의 말 (2026-12-17, 요지). (1) P10-1–P10-30 은 추천대로 한다. 단 둘을 바꾼다. P10-14 (360 crop 이름 개정) 는 M1 이
아니라 Phase 9 V1 직전의 작은 별도 PR (`claude/phase3-crop-rig`) 로 한다. Phase 3 계약 개정 표시와 이름 있는 테스트 변경
(`tests/video_survey.py:186-188`, `tests/test_phase3_gate.py:433`) 을 포함하고, V1 의 `visual-real` CI 가 새 이름으로
돌게 한다. M1 을 M1a (site validate, ingest tags detect, ingest tags triangulate --sfm, site tag-sheet, site
datum-check, tags extra, RANKING) 와 M1b (triangulate --e57-dataset, site reference-cloud, site register-check, eval
register 추가 거부 P10-19) 로 나눈다. 파일럿에는 M1a 만 필요하다. (2) §13.5 해석 1–12 와 느슨해진 임계값 셋 (4.0 mrad,
PnP 태그 ≥ 3, 사용 검사 사진 ≥ 12) 은 승인한다. (3) §13.4 의 질문 (태그 family, E57 inventory, 측량 좌표계, K2 목록) 은
자료가 오는 대로 따로 답한다. 그 전에는 대기로 둔다. (4) 계약 밖 약점 둘 (`load_targets_csv` 의 중복·NaN 처리,
`compare_paths` 의 grid 동일성 검사) 은 GitHub issue 로 연다. 다음 순서는 이 PR 의 merge → `claude/phase3-crop-rig` →
Phase 9 V1 이다.

PO 의 답 (2026-12-17, 위 결정을 계약에 옮기며 실행자가 물은 셋). (가) `site datum-check` 는 M1a 에 그대로 둔다. M1a 만
쓰는 파일럿에서 datum-check 의 H1 기록은 E57 쪽 입력이 없어서 생기는 거부이고, 통과 경로는 M1b 뒤에 확인한다 (§1.5).
(나) P10-19 와 그 테스트 P10-T52 만 M1a 로 옮기고 register-check 는 M1b 에 둔다 (S1, §13.3). M1a 의 `--sfm` 이
`targets_SFM_INTERNAL.csv` 를 쓰고, P10-19 가 그것을 `--targets-tls` 에서 거부하기 때문이다. P10-19 가 M1b 에 있으면 M1a
merge 뒤 M1b merge 전의 main 에 그 S1 경로가 열린다. (다) PnP RMS 2.0 px → 2.5 mrad (D19) 는 PO 가 짚은 셋에 들지 않고,
P10-11 을 추천대로 한 결정으로 정해졌다 (§1.6). (4) 의 issue 는 #36 (`load_targets_csv`) 과 #37 (`compare_paths`) 로
열었다.

### 13.1 지시서의 결정 P10-1–P10-13

지시서 §3 의 PO 결정 표에 있는 열셋이다. "추천" 은 이 계약의 추천이다.

| # | 항목 | 선택지 | 추천 | 지시서와 다름 | 근거 | 결정 (2026-12-17) |
|---|---|---|---|---|---|---|
| P10-1 | 기준 방식 | (a) 토탈스테이션 측량 (b) Matterport E57 좌표 | 둘 다 지원, 측량이 있으면 (a). (a): 측량을 SE3 하나로 TLS_GLOBAL 에 옮김 (P10-2); 센서는 datum 통제 CSV 에 `--basis known_target`; Matterport 는 datum SE3 잔차로 검사 태그에서 잰다 (SE3 주, Sim3 진단). (b): 센서는 `--basis sim3_to_tls` + 통제 chainage ±0.5 m `--target-ranges-m`; Matterport 행은 검사 태그·단면·표면에서 "reference", 줄자는 모든 센서. 모든 register 에 `--reference-ply` (정합용 부분표본) | 예: 지시서 §4 는 언제나 known_target 이고 `--reference-ply` 가 없다 | `minegs/eval/register/run.py:108-121`, `:166-177`, `docs/PHASE3_CONTRACT.md:211-213` **[read]**; C0 감사 A1 **[ran]** (`p5c_basis`) | 추천대로 |
| P10-2 | 측량 좌표의 frame 이름 | (i) TLS_GLOBAL 그대로 (ii) 새 frame SITE_DATUM (iii) SE3 로 E57 에 옮겨 TLS_GLOBAL, 출처·잔차 기록 | (iii) + 조건: TLS_GLOBAL 은 E57 0C dataset 이 선언한 frame; SE3 는 통제 `.ctr` 로만; 통제 LOO 잔차 < 0.10 m; 반사 검사 음성; Sim3 스케일 기록, \|s−1\| ≤ 0.01; site.yaml 이 axis_order (ENU\|NEU) 와 coordinate_kind (local_ground\|projected_grid + combined_scale_factor) 를 기본값 없이 선언. 새 Frame 값 없음, 측량 frame 이름은 DatumRecord 안의 자유 문자열 | 같은 선택, 조건 추가 | C0 감사 A1 (`p3_frames`: 강체 불변 9e-11 m; `p5b_more`) **[ran]**; `probe_datum` (NEU 반사 100 %, feet \|s−1\| 0.695, 선언 안 한 k=0.9996 은 약 400 ppm 이고 거부할 수 없음) **[ran]**; `git grep` (`441b2f0`): (ii) 는 Literal 6 / 검사 22 / 파일 44 **[ran]** | 추천대로 |
| P10-3 | 태그 id 와 모서리 | 모서리만 / 중심만 / 둘 다 | id `T<n>.c0`–`.c3` 와 계산한 `T<n>.ctr`, n = OpenCV id (0 허용, 0 채움 없음). 모서리 번호는 cv2.aruco 무늬 기준. `.ctr` 가 정합·datum·검사의 유일한 점, 모서리는 진단과 PnP. 측량은 태그마다 대각 하나 이상 (검사·사진 태그는 네 모서리 권장). `site tag-sheet` 가 인쇄 원본: 흰 여백 ≥ 2 칸, 번호는 여백 밖, 100 mm 축척 막대 | 예: `.ctr` 가 주 점 (SUBPIX 의 안쪽 치우침이 `.ctr` 평균에서 지워짐, D3); AprilRobotics 공식 PNG (OpenCV 그림을 180° 돌린 것) 를 번호 기준으로 쓰지 않음 (바로 세우면 모서리 번호가 OpenCV 그림과 다름, §2.4 #6) | C0 감사 A4 (`bias_probe` 의 출력 `bias_cv51`, `official_vs_opencv`, `sim_triang`: 밝은 배경 여백 1 칸은 20–30 px 에서 0 %, 2 칸은 95–100 %) **[ran]** | 추천대로 |
| P10-4 | 검출기 | OpenCV cv2.aruco / pupil-apriltags | OpenCV cv2.aruco, 새 extra `tags = ["opencv-python-headless>=4.11,<4.12"]` (numpy 1.26 과 2.4 에서 4.11.0.86 로 풀림). maxCorrectionBits=5, errorCorrectionRate=0.6 명시, CORNER_REFINE_SUBPIX. M1 은 tag36h11 만; 다른 OpenCV family 는 같은 합성 근거를 붙인 계약 개정, OpenCV 밖 family 는 S4 | 예: `[video]` 가 아닌 별도 extra·버전 고정 (trainer venv 의 numpy<2 에서 풀리는 판), maxCorrectionBits 명시 (4.x 기본 0 이면 20 px 검출이 절반), family 하나 (tag36h11 만 합성 근거가 있음) (D9) | M0 설계의 pip dry-run 과 numpy 2.4.6 에서의 import·검출 (scratch venv, cv2 4.11.0.86) **[ran]**; C0 감사 A4 (`mcb_probe`: 4.11 기본 0 이면 20 px 검출 절반; `bench` extras: 5.1 의 16h5 오검출; `corner_order`: pupil-apriltags 의 모서리 순서가 다름) **[ran]**; `docs/PHASE9_CONTRACT.md:1734-1737` **[read]** | 추천대로. 구현은 M1a |
| P10-5 | 통제·검사 분할 | 결과 뒤 / 평가 전 고정 | 첫 비교 전에 site.yaml 에 고정. 통제 ≥ 5, 검사 ≥ 4, 사진 태그 (P10-20) 선택, 덮음 ≥ 0.80, 배치 규칙 (s2/s1 ≥ 0.03, s3/s1 ≥ 0.005, σ3 ≥ 0.10 m). 분할을 바꾸면 split_sha256 이 바뀌고 새 datum id·새 출력 디렉터리가 되며 이전 결과는 남는다 | 예: 통제 ≥ 5 (n ≤ 4 에서 RANSAC 없음, D5), 비평면 규칙 (한 평면 통제는 거울상을 배제하지 못함, D4), 사진 태그 (지시서 배치로 사진당 태그 4 장 확률 0, P10-20) | `minegs/eval/register/initial_alignment.py:57-58` **[read]**; `probe_rederive`, `probe_loo`, `probe_layout_sweep` **[ran]** | 추천대로 |
| P10-6 | 조밀 기하 reference | Matterport E57 점군 / K2 점군 / 측량만 | Matterport E57 점군. 새 명령 `site reference-cloud` 가 0B staging 스캔 + 0C `T_tls_from_source` 로 float64 TLS_GLOBAL PLY 와 정합용 부분표본을 만들고 DatumRecord 가 sha 로 묶는다. 모든 센서가 reference sha 하나를 쓴다. 검사 태그·줄자는 Matterport 를 포함한 모든 센서에 (검사 태그는 (a) 에서만 Matterport 를 잼) | 지시서와 같은 선택. 추가: 실데이터 E57 에서 TLS_GLOBAL reference PLY 를 만드는 명령이 지금 없어 생산자를 더함; 정합용 부분표본 | C0 감사 A8 (생산자 없음), A5 (reference sha 하나), `minegs/eval/compare/runs.py:425-443` **[read]** | 추천대로 |
| P10-7 | 렌더 지표의 색 처리 | 원본만 / affine 보정만 / 둘 다 | 둘 다, 주 지표는 보정값이되 이름은 `psnr_cc`·`ssim_cc`·`lpips_cc` 이고 Claim.RENDER_QUALITY (`minegs/eval/protocol.py:41-42`) 가 아니며 held-out 품질로 부르지 않음. 모델: 채널별 gain+offset (6 매개변수), 최종 공통 마스크에서 render→photo 최소제곱, [0,1] 로 자름, (사진, 센서) 마다 계수 기록, gain 이 [0.5, 2.0] 밖이면 `cc_gain_out_of_band` 표시 (값은 남김) | 이름·claim 분리와 fit 모델 추가 | `docs/PHASE4_CONTRACT.md:133-134` **[read]**; C0 감사 A6 (`metrics_probe`: 전역 affine 을 정확히 흡수 24.2→317.8 dB, 그래서 원본을 옆에 둠) **[ran]** | 추천대로 |
| P10-8 | 검사 사진 카메라 | 별도 카메라 / iPhone 별도 촬영 | 학습에 쓰지 않는 별도 카메라. 없으면 iPhone 별도 촬영으로 하고 CheckPhotoSetRecord 의 `same_device_as: [iphone 센서]` 와 비교 표의 주석에 같은 기기임을 적는다. 어느 쪽이든 `site calibrate` 로 왜곡까지 보정하고 렌더 전에 사진을 편다. EXIF 정체가 보정과 다르면 거부, HEIC/DNG 거부 (P10-24) | 추가: 보정·왜곡 펴기 필수, iPhone video 학습 세트에 대해서는 바이트·픽셀 분리 검사가 공허하므로 EXIF 정체와 `nearest_training_view` 를 기록 | C0 감사 A6 (gsplat 은 `with_ut=True` 에서만 왜곡을 받음) **[read]**; `p_dhash` **[ran]**; `minegs/ingest/video/models.py:45` **[read]** | 추천대로 |
| P10-9 | K2 범위 | (a) 점군 (b) 표준 3DGS PLY (c) 원시 이미지로 학습 | A7 뒤에 결정. 추천은 (a), 있으면 (b); (c) 는 Phase 11. 단위는 헤더 증거로만: E57 은 표준상 m **[inferred]**, LAS 는 CRS 선형 단위 (WKT 또는 GeoKeys). 단위 없는 PLY cloud 는 거부 (PO 가 태그 스케일 증거 \|s_sim3−1\| ≤ 0.10 을 받아들이기로 정하면 예외). TLS_GLOBAL 로 가는 문은 측정 SE3 레코드 (MetricRegistrationRecord) 하나이고 `resolve_tls_from_source` 는 쓰지 않음. (b) 의 모델은 P10-15 의 profile 일치 규칙에서 빠짐 | PLY 단위 결과와 측정 SE3 문 추가 (`docs/ARCHITECTURE.md:105-119` 개정, M2, §14.1) | 지시서 §5; C0 감사 A8 (K2 문), A6 (`load_gaussians` 가 낯선 속성 거부, SH 회전 없음) **[read]** | 추천대로, 조건 그대로: 범위는 A7 (K2 파일 목록, §13.4 대기) 뒤에 정하고, 그 전에는 M2 코드가 없다 |
| P10-10 | 공통 영역 | 교집합 / 센서별 | reference 를 포함한 모든 센서의 유효 run 교집합이 주 영역, 센서별 자기 영역 값은 따로 표시. 커버리지는 station 비율과 길이 비율 둘 다. 0.5 하한은 공통 길이 비율 (연속 유효 station ≥ 2 의 run) 에 | 정의 (길이 기준) 를 정함 | C0 감사 A5 (`probe_coverage`: station 0.507 대 길이 0.0; `probe_nway`: 10 m 구멍 → 11 m) **[ran]** | 추천대로 |
| P10-11 | 임계값 | 현장 후 / M0 | M0 에서 §5 의 표 전체를 고정 (근거는 행마다: 대부분 합성, TH34 의 60 % 는 PO 상수, §5 머리말). 지시서 값과 다른 것: 교차각 20° (5° 대신), RMS 4.0 mrad (1.0 px 대신), PnP 2.5 mrad + 태그 ≥ 3 + 비평면 + τ_mis (2.0 px·태그 ≥ 4 대신), 배치 하한 셋 (s3/s1 하나 대신), 통제 ≥ 5 | 예 (값과 단위). 더 엄격: 교차각 5° → 20° (5° 는 잘 놓인 태그의 약 10 배 오차, D2), 통제 ≥ 4 → ≥ 5 (n ≤ 4 에서 RANSAC 없음, D5), 배치 규칙 (한 평면 통제는 거울상을 배제하지 못함, D4). 더 느슨: 재투영 RMS 1.0 px → 4.0 mrad (f=600 에서 2.4 px, f=2800 에서 11.2 px; px 문턱은 센서 사이에서 옮겨지지 않고 1.0 px 는 좋은 태그의 절반을 거부, D2), PnP 태그 ≥ 4 → ≥ 3 (비평면·τ_mis 규칙과 함께; 지시서 배치로 사진당 4 장 확률 0, D19), PnP RMS 2.0 px → 2.5 mrad (f=2900 에서 7.3 px, D19), 검사 사진의 판단 하한 사용 12 (지시서는 촬영 ≥ 20 만 정하고 제외 뒤 하한은 정하지 않음; 촬영은 여전히 ≥ 20; n=12 에서 순서통계 구간, D20). 모두 M0 에서 고정하고 현장 자료를 본 뒤 바꾸지 않는다 (근거는 §5 의 행마다; D20 의 구간 60 % 는 PO 상수) | §5 의 각 행 | 추천대로. 지시서보다 느슨한 값 가운데 재투영 RMS 4.0 mrad, PnP 태그 ≥ 3, 판단 하한 사용 ≥ 12 는 PO 가 따로 짚어 승인했다 (§1.6). PnP RMS 2.5 mrad 는 이 추천으로 정해졌다 |
| P10-12 | K2 의존성 | laspy extra / 없음 | A7 이 LAS/LAZ 를 보일 때만 `k2 = ["laspy[lazrs]"]`, 상한 버전은 M2 freeze 전에 numpy 1.26 에 대해 실제로 돌린 pip dry-run 으로 정하고, CI job 이름은 M2 PR 이 적음 | numpy<2 dry-run 조건 추가 | `docs/PHASE9_CONTRACT.md:1734-1737` (trainer venv 의 numpy<2) **[read]**; C0 감사에서 laspy[lazrs] 와 numpy<2 의 공존·CI 설치는 확인되지 않았다 | 추천대로, 조건 그대로: A7 이 LAS·LAZ 를 보일 때만 `k2` extra 를 더한다. 그 전에는 더하지 않는다 |
| P10-13 | GUI 범위 | 읽기 전용 / 실행 포함 | 상태 표·결과는 읽기 전용, 실행은 Phase 9 §15.1 에 고정 argv 템플릿 L7–L17 을 더해서만: L7 site validate, L8 tags detect, L9 tags triangulate (--sfm·--e57-dataset), L10 site reference-cloud, L11 site datum-check, L12 eval register, L13 site register-check, L14 eval compare-sensors, L15 site calibrate, L16 site check-photos, L17 eval compare-views. 값은 검증한 SiteRecord 에서 (L15·L16 의 보정·검사 사진 디렉터리와 L15 의 보드 인자는 SiteRecord 에 없는 사용자 입력이고, 디렉터리는 Phase 9 §15.2 행으로 검증한다, D30), 출력은 `SITE_DIR/out/<고정>/` (`--out-root`). Phase 9 §15.1·§15.2·§5.8·§5.2·§6 개정 | 예: 목록에 validate·reference-cloud·register-check·calibrate·check-photos 추가; tag-sheet·k2·lpips-weights·image360_set frameset 은 CLI 만. Phase 9 §15.2 의 읽기 (Phase 9 §13.4 F12, PO 확인이 남은 해석) 에 따라 `;`·`&&`·`$` 가 든 경로는 거부하지 않고 shell=False 의 argv 원소 하나로 넘김 | `docs/PHASE9_CONTRACT.md:2119-2180`, `:1226`, `:927-945` **[read]** | 추천대로, Phase 9 V3 merge 뒤 (M5) |

### 13.2 추가 결정 P10-14–P10-30

C0 감사와 M0 설계에서 나온 결정이다. P10-14 (360 crop 이름), P10-15 (M4 렌더 입력), P10-16 (LPIPS) 은 C0 감사 A3·A6·A9
의 제안이고, P10-17–P10-30 은 M0 설계에서 나왔다. 지시서에 없는 결정이므로 번호는 이 계약이 매겼다.

| # | 항목 | 선택지 | 추천 | 지시서와 다름 | 근거 | 결정 (2026-12-17) |
|---|---|---|---|---|---|---|
| P10-14 | 360 crop rig 묶음과 이름 | (a) `<view>/<stem>_<view>.png` 유지, M1 이 rig 없는 360 SfM 거부 (b) `<view>/<view>_<stem>.png`, image_prefix `<view>/<view>_` (c) `<view>/<stem>.png` | (b), M1 PR 에서 Phase 3 개정으로 구현, M1 360 전제 검사는 두 번째 보호로 유지 | 예: 지시서는 COLMAP crop 자세를 그대로 쓸 수 있다고 가정 | C0 감사 A3 (지금 이름: 크기 1 frame 800 개, 옆 view 0/50; (b): 400/400, 퍼짐 0.002–0.023, 검사 RMS 8–9 mm) **[ran]** (`make_crops`, `sfm_probe`, `analyze`); `minegs/ingest/video/build.py:287`, `minegs/ingest/video/rig.py:90` **[read]** | (b). 추천과 다른 곳은 구현 자리다: M1 이 아니라 M0 merge 뒤, Phase 9 V1 merge 전의 별도 PR `claude/phase3-crop-rig` 가 구현하고, V1 의 `visual-real` job 은 새 이름으로 돈다 (§1.5, §14.1). M1a 의 360 전제 검사는 그대로다 |
| P10-15 | M4 렌더 입력과 학습 profile 일치 | (a) run 의 `point_cloud/*.ply` (b) checkpoint; profile 다름 허용 / 같아야 함 | (a) 모든 minegs run 에, 기존 엄격 로더·검사 (`require_metric_outputs`, `require_reproducible_render`, `require_pinned_backend`) 그대로, `color_model` (sh \| app_opt_baked_ply) 기록. minegs 로 학습한 3DGS 센서들은 profile 이름과 backend 버전이 같아야 하고 다르면 compare-views exit 2. 가져온 K2 표준 3DGS (P10-9 (b)) 는 이 규칙에서 빠지고 출처 (vendor, sh_degree, `color_model: vendor`) 를 기록. app_opt 모델을 주석과 함께 받을지 거부할지는 PO | 지시서에 없음 | `minegs/eval/surface/render.py:246-269`, `:403-426`, `:475-503`, `docs/PHASE4_CONTRACT.md:121-128`, `:143-144` **[read]** | 추천대로: (a) + 일치 요구, K2 면제. 추천이 PO 에게 남긴 app_opt 모델의 처리는 PO 가 따로 정하지 않았고, 초안의 결정 전 기본 (주석과 함께 받음) 을 그대로 쓴다 |
| P10-16 | LPIPS 의존성·가중치 | (a) eval extra + 자동 다운로드 (b) `lpips==0.1.4` 를 새 `views` extra 로 고정, 미리 받은 backbone 만, 두 파일 전체 sha256 을 `torch.load` 전에 검사, 다운로드 안 함 (c) forward 를 vendoring | (b). compare-views 는 `--lpips-backbone PATH` (없으면 torch.hub 디렉터리), 네트워크를 쓰지 않음, 실행마다 모듈 한 번 생성, pin 실패 시 lpips·lpips_cc 를 사유 코드 하나로 null, PSNR·SSIM 은 남김. backbone 전체 sha256 은 M4 PR merge 전에 PO 기계나 GitHub runner 에서 실제로 돌려 재야 함; TH39 와 다르면 M4 가 멈추고 보고 (계약 개정 필요, §2.9, §13.5 11). 기존 `eval render --lpips` 는 그대로 (S6) | 예: 지시서는 다운로드를 말함 | C0 감사 A9 (`probe_lpips` P2: 잘못된 캐시 backbone 을 조용히 씀; P3: pickle 실행; P4: 빈 선형층 → 음수 LPIPS) **[ran]**; `torch/hub.py:888-898` (repo venv 의 torch `2.15.0+cu132`) **[read]** | (b), 추천대로. backbone 의 전체 sha256 을 실제로 재기 전까지 LPIPS 는 `lpips_backbone_absent` 로 생략 (§13.5 11) |
| P10-17 | Phase 10 이 정합 claim_allowed 를 요구하는가 | (a) 요구하지 않음: claim 은 거부된 채로 두고 claim_allowed·claim_refusals 를 그대로 복사 (b) 요구함: register 임계값을 M0 에서 합성으로 정함 (`docs/PHASE3_CONTRACT.md:474-478` 개정) | (a) | 지시서는 말하지 않음; Phase 3 §7 개정 없이 "M0 고정" 과 "현장 자료" 사이를 풂 | `docs/PHASE3_CONTRACT.md:474-478`, `minegs/eval/register/models.py:247-248`, `:268-270` **[read]** | (a), 추천대로 |
| P10-18 | register RANSAC 이 뺀 통제 태그 | (a) 하나라도 빠지면 거부 (b) 남은 유효 support 가 모든 support 규칙 (≥ 5, 배치, 덮음, 반사, fallback 없음) 을 통과하면 `excluded_by_ransac` 를 기록하고 받음, 아니면 거부 | (b). register-check 라이브러리 하나가 M1·M3·M4 에 같은 규칙을 적용 | 지시서에 없음; C0 감사의 제안은 (a) (A3) | `probe_mirror_subset` (네 비평면 배치에서 거울상 0/300, 맞는 모델 300/300 받음) **[ran]**; (a) 는 드리프트하는 센서에 숫자를 하나도 남기지 않음 | (b), 추천대로. register-check 는 M1b |
| P10-19 | Phase 10 CSV 의 frame 열과 register 추가 거부 | (a) `id,x,y,z,frame` + register 가 있으나 틀린 frame 열 거부 (b) `id,x,y,z` 만, register 그대로, register-check 에만 기댐 | (a) | 예: 지시서는 `id,x,y,z` 만 | `minegs/eval/register/initial_alignment.py:17-25`, `tests/video_survey.py:75-82` **[read]**; C0 감사 A1 (추가 열 무시, `p1_csv`), A4 (S1 경로) **[ran]** | (a), 추천대로. P10-19 는 M1a 에 둔다 (S1, §13.3; PO 의 답 (나), §13 머리말) |
| P10-20 | 사진 태그 (PnP 전용 셋째 태그 종류) | (a) PnP 는 통제+검사 태그만 (b) 선택적 `split.photo` (측량함, 통제·검사 아님, PnP 에만) | (b), ACCEPTANCE: 검사 사진 구간의 양쪽 벽에 약 1.5 m 마다, 사진당 양쪽 벽 6–8 장. (b) 의 E57 기준 (약 5 mm) 으로는 τ_mis 를 통과하는 사진이 거의 없어 M4 가 "판단 불가" 로 끝날 것으로 예상된다는 것을 계약에 적음 | 지시서는 통제·검사 분할만, 12–14 장으로 "사진당 4 장" 가정 | C0 감사 A4 (`vis_pnp`: 지시서 배치 P(≥4)=0, 1.5 m 마다 중앙값 4.5) **[ran]**; `p_pnp_mask` (2 mm, k=8: 사진 50 % 가 픽셀 ≥ 30 % 유지; 5 mm, k=10: 0 %) **[ran]** | (b), 추천대로. 빈 목록 허용 |
| P10-21 | 신뢰구간 방법 | (a) 어디서나 percentile bootstrap (b) 통계마다 합성 덮음으로 고정 | (b): 검사 태그 RMSE → chi²(3n) 95 % (모형: 축마다 iid 평균 0 정규); 줄자 → 평균 상대오차의 t 구간과 RMSE 의 chi² (비 support 쌍, n ≥ 3); station series → moving-block bootstrap 5 station, B=2000, seed 20261216, percentile 95 %, lag-1 자기상관 기록·> 0.5 경고; 사진별 값 → 중앙값의 분포 무관 순서통계 95 % 구간 (seed 없음). 덮음 표를 계약에 적고 모든 레코드가 CI 는 datum·정합 공통 오차를 빼고 있다고 적음 | 예: n=4 percentile bootstrap 덮음 0.76 (`p_ci`; 넓지 않고 좁음, D17) | `p_ci` (태그 n=4/6/8/14 chi² 0.953/0.945/0.954/0.956, bootstrap 0.762/0.823/0.840/0.895; t3 꼬리 0.56–0.72; station MBB5 0.86–0.93 (r1≤0.2), 0.84–0.85 (≈0.5), 0.77–0.81 (≈0.7)), `p_ci_photo` **[ran]**; M0 설계 검토의 재확인: n=4 bootstrap 0.772 대 chi² 0.9505 **[ran]** (`ci_check`) | (b), 추천대로 |
| P10-22 | 순위 guard | (a) wording.FORBIDDEN 에 더함 (Phase 8 §5.3.4 개정) (b) 별도 RANKING 패턴 | (b), AD-25 (§3.25) 의 패턴, 모든 Phase 10 출력·현장 탭·사용자 id 에 | 예 (지시서: FORBIDDEN 에 더함) | `minegs/viz/wording.py:16-20` **[read]**; `p_rank2` **[ran]** | (b), 추천대로. `RANKING` 은 M1a 가 더한다 |
| P10-23 | image360_set 투영 증거 | (a) Phase 9 #23 처럼 증거 없으면 'absent' 기록하고 진행 (b) 측정 경로는 양성 equirect 증거 (GPano ProjectionType=equirectangular 또는 RICOH MakerNote ImageType=1) 필요, 반대 증거·증거 없음 거부 | (b), Phase 9 §5.5 JPEG 증거 판독기 (V1) 재사용. ACCEPTANCE: 카메라 원본 JPEG | 지시서는 dual-fisheye 거부만; Phase 9 #23 과 일부러 다름 (이 경로는 미터를 만든다) | `docs/PHASE9_CONTRACT.md:365` (§2.6 T4: 2:1 로는 dual-fisheye 를 못 가름), `:1042-1086` (§5.5) **[read]** | (b), 추천대로 |
| P10-24 | 검사 사진 형식·색 공간 | HEIC 변환/거부; Display-P3 변환/거부; 16-bit 거부 | HEIC/HEIF/DNG/TIFF 는 내보내기 안내와 함께 거부 (조용히 건너뛰지 않음); sRGB 아닌 ICC (Display P3) 는 Pillow ImageCms (relative colorimetric) 로 sRGB 변환, profile 설명·sha 기록; 못 읽는 ICC 거부; 16-bit/HDR 거부; EXIF orientation 적용 (exif_transpose) 하고 기록 | 새 세부 | `minegs/ingest/video/models.py:45`, `minegs/cli/eval_cmd.py:906-907` **[read]**; iPhone 기본값 (실파일 미확인) **[inferred]** | 추천대로 |
| P10-25 | ICP 를 쓴 정합 | (a) 받고 ICP support 구간을 영역에서 뺌 (b) 거부 | (b): register-check 가 icp/icp_support 가 있는 RegistrationRecord 를 거부 (exit 2), AD-11 결속 (§3.11) 으로 dataset 경로 우회도 막음 | 새 규칙 | ICP 표적은 비교의 참값인 조밀 reference 다; `minegs/eval/register/run.py:122-170` **[read]** | (b), 추천대로 |
| P10-26 | 출력 위치 형식 | (a) `--out DIR` (지시서) (b) `--out-root DIR` → `<DIR>/<내용 id>/` | (b) 모든 Phase 10 쓰기 명령에 (AD-14 의 접두사). 같은 입력 → 같은 id → "already computed" 거부; 새 분할 → 새 id; 이전 결과 유지; 런처는 고정 root 를 씀. 기존 `eval register` 는 위치 인자 OUT 그대로 | 예 | P10-5; Phase 9 `viz export-visual --out-root` 선례 (`docs/PHASE9_CONTRACT.md:1289-1300`) **[read]** | (b), 추천대로 |
| P10-27 | M4 렌더 해상도 | 축소 s 하나; supersampling 유무 | 측정 해상도 = 사진/8 (s=8, W·H 가 8 로 나눠지지 않으면 거부); 렌더는 사진/2 (q=4) 에서 하고 측정 해상도로 면적 평균 (사진·RGB·alpha 모두). q 는 처리 상수이고 근거는 **[inferred]** | 지시서: 축소 배율 하나; 이 결정은 고정 supersampling 을 더함 | `p_pnp`, `p_pnp_mask` (s=4→8 에서 오정렬 절반) **[ran]**; q 의 anti-aliasing (GPU 없음) **[inferred]** | 추천대로: s=8, q=4 |
| P10-28 | E57 자세 출처와 정밀도 | (a) 0C e57_pinhole 만 + SOURCE 중심 \|c\| ≥ 4096 m 거부 (b) (a) + 0B 가 FloatNode precision 을 기록하도록 개정하고 "single precision 이고 > 4096 m" 일 때만 거부 (c) 지시서의 `--e57-panos` (0B·spherical 포함) | (a) 를 M1 에, 실파일 좌표가 크면 (b) 를 나중 개정으로 | 예 (D1) | AD-7 (§3.7) | (a), 추천대로. 구현은 M1b. (b) 는 실파일 SOURCE 좌표가 4096 m 를 넘을 때 PO 가 정하는 나중 개정이다 (§13.4 의 E57 inventory, 대기) |
| P10-29 | metric-native (K2) SE3 정합 gate | (a) datum 과 같은 gate (LOO < 0.10 m, \|s−1\| ≤ 0.01) (b) 측정용 gate 만: 배치 규칙, 반사, 단위 점검 \|s−1\| ≤ 0.10, 통제·검사 분리; LOO·드리프트·Sim3 스케일은 기록 | (b) | 지시서 §5 의 SE3·Sim3 진단 규칙을 구체화; (a) 는 드리프트 K2 를 거부 | `p_se3plain` **[ran]** | (b), 추천대로 |
| P10-30 | register-check 를 통과하지 못한 센서 | (a) compare-sensors 전체 거부 (b) 도구가 자동으로 그 센서를 빼고 사유 기록 (c) 거부하되, PO 가 site.yaml 에 `exclude: {reason}` 를 적으면 그 행을 "제외 (PO): 사유" 로 표시하고 나머지를 비교 | (c) | 지시서의 "거부한다" 의 범위를 정함 | fail-closed 를 지키면서 PO 의 결정을 기록에 남김 (site.yaml sha 에 들어감) | (c), 추천대로 |

### 13.3 STOP 조건에 닿은 사실

지시서 §3 의 STOP 조건 S0–S8 이다. M0 은 문서 단계이므로 STOP 의 처리는 사실과 처리를 적고 PO 에게 보고하는 것이다
(지시서 §10 의 보고 (3)). 어느 것도 우회 구현이나 TODO 로 넘기지 않는다. 상태는 넷 가운데 하나다: **닿음** (조건이
성립한다), **위험** (설계가 없으면 성립하고, 설계가 닫거나 피한다), **닿지 않음**, **대기** (자료나 PO 의 확인을
기다린다).

| S | 지시서 조건 | 상태 | 사실과 처리 |
|---|---|---|---|
| S0 | M0 merge 전에 제품 코드가 필요하다 | 닿지 않음 | 이 M0 PR 은 문서 셋만 바꾼다: 이 문서, `docs/ARCHITECTURE.md` §14 항목 하나, `docs/ROADMAP.md` 상태 행 하나 (§14.2). 제품 코드와 테스트는 쓰지 않았다. C0 감사와 M0 설계의 probe 는 저장소 밖 scratch 에서만 돌렸고 commit 하지 않는다 (§15). 감사에 쓴 읽기 전용 checkout (`441b2f0`) 의 추적 파일은 바뀌지 않았다: `git status --short` 가 비어 있다 **[ran]**. gitignore 된 `__pycache__` 는 그 checkout 에 남아 있을 수 있다 (§2.0). M1–M6 과 `claude/phase3-crop-rig` (P10-14) 의 코드는 PO 가 이 PR 을 merge 한 뒤에 쓴다 |
| S1 | metric 이 아닌 입력이 m 단위 숫자에 닿는 경로가 생긴다 | 위험 | 설계가 없으면 닿는 경로가 일곱 있고, 설계가 닫는다. (1) M1a 의 `targets_SFM_INTERNAL.csv` 를 `--targets-tls` 로 넘기는 경로: M1a 의 P10-19 와 M1b 의 register-check 의 sha 결속. (2) SOURCE frame 의 E57 CSV: 만들지 않는다 (0C 만, P10-28). (3) e57_spherical convention 오류: 거부한다. (4) grid scale 측량: 선언하게 하고 단위는 \|s−1\| ≤ 0.01 로 본다. 선언하지 않은 grid scale (약 400 ppm) 은 거부할 수 없고 진단으로 기록한다 (명시한 한계. metric→metric 이라 S1 경로는 아니다). (5) picked CSV: 묶인 cloud (TLS_GLOBAL 또는 K2 SOURCE) 에만 받는다 (§6.7, P10-T48, P10-T68). (6) UNKNOWN, SOURCE, 결속 없는 LOCAL_METRIC 입력은 모든 Phase 10 자리에서 거부하고, K2 는 M2 레코드로만 들어온다. (7) dataset 이 다른 정합 (ICP 포함) 으로 만들어진 경우: AD-11 결속 (§3.11) |
| S2 | 기존 거부를 약하게 해야 한다 | 닿지 않음 | 모든 규칙은 거부를 더한다. P10-14 (`claude/phase3-crop-rig`) 는 파일 이름을 바꾸고 거부를 없애지 않는다. Phase 3 의 다중 component 거부는 약해지지 않는다 (global mapper 에서는 이미 공허하다, C0 감사 A3, §2.3). `eval register` 의 fit·RegistrationRecord (P10-19 는 거부를 더할 뿐이다), `dataset from-sfm`, `minegs/eval/render/metrics.py` 12–88 행, `minegs/eval/surface/render.py` 의 검사, `RENDERER_ASSUMED`, `RENDERABLE_CAMERA_MODELS`, `FORBIDDEN`, `video360` 은 그대로다. `image360_set` 은 기존 `video360` source 로 가므로 source 기준 거부가 모두 적용된다 |
| S3 | K2 파일이 독자 포맷뿐이다 | 대기 | A7 (K2 파일 목록) 을 기다린다 (§2.7). 목록이 독자 포맷 (`.lcc` 등) 뿐이면 STOP 이다 |
| S4 | PO 의 태그가 OpenCV 가 지원하지 않는 family 다 | 대기 | PO 가 인쇄한 family 와 생성기를 확인할 때까지 열려 있다 (§13.4). cv2.aruco 의 AprilTag 사전은 16h5·25h9·36h10·36h11 넷뿐이다 **[ran]** (§2.4). M1a 는 tag36h11 만 받는다 (P10-4). tagStandard*·tagCircle* 이면 S4 다 |
| S5 | 임계값을 현장 데이터를 봐야만 정할 수 있다 | 위험 | 설계로 피했다. 어느 Phase 10 임계값도 현장 자료를 기다리지 않는다. 대부분은 선언한 envelope 에 대한 합성 근거이고 (§5.2), TH18·TH19 는 기하 추론, TH22·TH28 은 기존 코드 기본값, TH29 의 q 는 근거가 추론인 처리 상수, TH39 는 출처 상수다. TH34 의 "구간 ≥ 60 %" 는 합성 근거를 주장하지 않는 PO 상수다 (AD-31, §13.5 6). Phase 3 §7 의 register 임계값은 Phase 10 밖이다 (P10-17). 남은 위험: (1) 실제 SfM 자세 잡음이 1 mrad 를 넘으면 태그가 더 거부된다. (2) picking 정밀도 (TH14) 는 현장 양이다. (3) M4 통과율은 측량 정밀도·태그 밀도에 달려 있다 (τ_mis 0.25 px 에서 픽셀의 30 % 이상을 쓰는 사진이 기준 2 mm·태그 8 장이면 약 50 %, 기준 5 mm·태그 10 장이면 0 %; `p_pnp_mask`). (4) station·사진의 자기상관과 실제 오차 꼬리는 모른다. 모두 H1/G2 의 발견이고 값을 옮기지 않는다 |
| S6 | 기존 테스트가 깨지고 계약이 그 변경을 적지 않았다 | 위험 | 이름 있는 변경만 있다 (§14.1): `tests/video_survey.py:186-188` (crop 이름 parser, P10-14) 와 `tests/test_phase3_gate.py:433` (T3 단언, P10-14, P10-T21) 은 `claude/phase3-crop-rig` 가, CI 설치 줄 `.github/workflows/ci.yml:30` 은 M1a 가 바꾼다. P10-19 는 추가이고 기존 4 열 CSV 테스트는 그대로다. FrameSetRecord 1.0→1.1 은 migration 이다 (테스트가 frame set 스키마·kind 목록을 고정하지 않는다 **[read]**). `minegs/viz/wording.py`·`minegs/eval/render/metrics.py` 에 더하는 것은 테스트된 줄을 바꾸지 않는다. `eval_cmd._write_once` 는 옮기지 않는다. crop 이름이나 `image_prefix` 에 기대는 Phase 9 V1 테스트는 main 에 아직 없다. `claude/phase3-crop-rig` 가 V1 보다 먼저 merge 되므로 (PO 결정 2026-12-17) V1 PR 이 자기 테스트를 새 이름에 맞추고 Phase 9 §12 에 나열한다. crop-rig PR 은 main 에 있는 테스트만 바꾼다 |
| S7 | G1 테스트에 GPU 가 필요하다 | 닿지 않음 | G1-M1a-geom, G1-M1a-img, G1-M1a-datum, G1-M1b-register 는 CPU 다. G1-M1a-360-real 도 CPU 다 (시간 문제이고 GPU 문제가 아니다). M4 G1 은 주입 렌더러 (numpy splat·echo stand-in) 와 StandInRenderer 표면을 쓰고 gsplat rasterization 을 import 하지 않는다. GsplatViewRenderer 는 PO 데스크톱이나 RunPod 의 ACCEPTANCE 실행까지 실행되지 않는다 (§10.2) |
| S8 | M3 를 시작할 때 O-18 이 코드에서 닫혀 있지 않다 | 닿음 (M3). M0 은 닿지 않음 | M0 은 막지 않고 M3 를 막는다. O-18 은 Phase 9 계약 §5.1 2b 에 결정됐지만 (`docs/PHASE9_CONTRACT.md:849-886`, 상태 줄 `:1772`) 코드에는 없다: `git diff 80c8013 441b2f0 -- minegs tests` 가 비어 있다 **[ran]**. C0 감사 A8 은 `SFM_INTERNAL` reference 와 opacity 를 가진 `UNKNOWN` reference 가 받아지는 것을 봤다 **[ran]** (§2.8). M3 는 main 에 Phase 9 V1 (Phase 9 §14 의 R20 과 R15·R16·R9) 이 있고 V-T59, V-T60, V-T62, V-T63 이 green 일 때만 시작한다 (**PO 확인**, §13.5). P10-T81 이 CI 에서 강제한다 (§9). M1 은 reference 를 `eval register` 를 거쳐서만 읽고, Phase 10 의 reference 결속 (datum sha) 은 O-18 에 기대지 않는다 |

### 13.4 열린 항목

PO 에게 묻는 것, 남은 위험, 미룬 것이다. 각 단계 PR 은 그 단계에서 닫지 못한 항목을 §12.6 에 적는다.

**PO 에게 묻는 것.** PO 결정 (2026-12-17): 아래 넷 (태그 family, E57 inventory, 측량 좌표계, K2 목록) 은 자료가 오는
대로 PO 가 따로 답하고, 그 전에는 대기다.
* 태그 family 와 생성기 (대기). 어느 AprilTag family 를 인쇄했고 어떤 생성기로 했는가 (AprilRobotics PNG 는 OpenCV
  그림을 180° 돌린 것이다). tag36h11 이 아니면 계약 개정이 필요하거나 S4 다 (§13.3).
* Matterport E57 의 inventory·pano-map (대기). M1b 가 E57 경로를 고정하기 전에 실제 Matterport E57 에
  `ingest e57 inventory`·`pano-map` 을 돌린다. sweep 당 pinhole face 6 장과 Image2D 자세가 있는가. 없으면 E57 쪽은
  picked_by_human 이다. SOURCE 좌표가 4096 m 를 넘으면 P10-28 (b) 다.
* 측량 좌표계 (대기). 축 순서 (ENU/NEU), 지상·투영 grid 와 k, 기대 모서리 정밀도. 2 mm envelope 는 가정이다 (§5.2).
* K2 내보내기 한 벌의 파일 목록 (대기, A7 §2.7). 목록이 오면 `docs/PHASE10_K2_AUDIT.md` 에 답하고 (§13.5 5) P10-9·P10-12
  의 조건을 푼다. 독자 포맷뿐이면 S3 이다 (§13.3).
* PO 결정 (2026-12-17): P10-1–P10-30 은 정해졌다 (§13 머리말, §13.1·§13.2 의 "결정 (2026-12-17)" 열). P10-15·P10-16 은
  M4, P10-29 는 M2, P10-23 은 M5 에서 쓰이지만 M0 에서 고정했다.
* P10-19 의 단계 (PO 답 대기). PO 의 말은 P10-19 를 M1b 에 적었고, 이 계약은 S1 때문에 M1a 에 두자고 제안한다 (§13
  머리말).
* LPIPS backbone `alexnet-owt-7be5be79.pth` 의 sha256 은 **[web]** 뿐이다 (공개 페이지, 공식 문서 아님;
  download.pytorch.org 가 이 세션에서 막혀 있다). M4 PR 이 merge 되기 전에 PO 기계나 GitHub runner 에서 한 번 실제로
  돌려 재고, 다르면 M4 가 멈추고 보고한다 (P10-16, §13.5 11).

**남은 위험.**
* datum LOO gate 는 Matterport 가 국소로 0.1 m 넘게 틀리면 site 전체의 비교를 막는다. §5.2 에 사전 약속과 함께
  적었다. PO 가 알아야 할 위험이다.
* metric-native (K2) 정합에 datum gate 를 쓰면 드리프트하는 K2 가 거부되어 지시서 §5 의 "드리프트가 보이게 한다" 를
  할 수 없다. 그래서 P10-29 가 측정용 gate 만 둔다 (PO 결정).
* 10 m H1 파일럿에서 `site datum-check` 의 통과 경로를 보려면 M1b 의 E57 쪽 입력과 ReferenceCloudRecord, 그리고 태그 9
  장 이상 (통제 5, 검사 4, 비평면) 이 필요하다. M1a 만 있거나 태그가 그보다 적으면 datum-check 거부가 기대되는 H1
  기록이다 (§1.5).
* 갱도 안 실제 SfM 자세 잡음은 모른다. envelope 를 넘으면 4.0 mrad gate 가 태그를 거부한다. H1 에 기록하고 값을 다시
  맞추지 않는다.
* iPhone 의 전자식 손떨림 보정은 PINHOLE SfM 모델에서 프레임마다 기하를 바꾼다. ACCEPTANCE 에 "손떨림 보정 끔" 을
  넣는다 (측정하지 않았다) **[inferred]**.
* 검사 사진의 태그 밀도는 M4 의 문제지만, 태그 배치는 파일럿 (H1, M1a) 과 같은 현장 방문에서 정한다.
* reference cloud 크기: Matterport E57 은 약 1e8 점일 수 있다. 정합용 부분표본 (2e6) 은 M0 에 고정했다. 전체 cloud 의
  메모리 요구는 M1b 가 merge 된 뒤 PO 기계에서 `site reference-cloud` 를 처음 돌릴 때 잰다 (AC-11).
* WSL2 `/mnt/<drive>` (drvfs) 에서 `os.link`·rename 의 write-once 동작은 확인하지 않았다. `xb` 대체가 덮고
  `publish_method` 로 기록한다.
* 실제 gsplat RGB 렌더, q=4 supersampling 의 anti-aliasing, τ_mis 의 ED 깊이 전파는 확인하지 않았다 (GPU 없음)
  **[inferred]**.
* LPIPS 의 마스크 방식 (사진으로 채움 + 공간 평균) 의 경계 치우침은 M0 설계에서 실행하지 않았다 (repo venv 에 lpips 가
  없다). C0 감사 A9 는 공간 map 의 평균이 스칼라와 같다는 것만 확인했다 **[ran]**.
* C0 감사 A6 의 τ_alpha·깎기 근거는 성긴 합성 장면이다. 값은 고정했고, G1 이 같은 값에서 다시 확인한다.
* NCC·dHash 결과는 합성 광선 추적 갱도에서 나왔고 실제 갱도 사진이 아니다. crop 은 잡지 못한다 (명시한 한계).
* 보정 변위 예측은 대각 `stdDeviationsIntrinsics` 를 쓴다 (상관 무시). probe 는 k1,k2 모델이었고 계약은 5 매개변수
  모델을 고정한다.
* iPhone HEIC·Display-P3 동작과 Theta 스틸 JPEG 의 GPano·MakerNote 존재는 실파일로 확인하지 않았다 (P10-23,
  P10-24).
* `minegs/eval/protocol.py:171` 의 "best quality" 는 기존 사유 문자열이다. RANKING guard (M1a 가 더함) 는 protocol
  문장을 검사 밖 (verbatim) 에 둔다. 그 문자열을 바꾸면 S6 이다. `docs/ARCHITECTURE.md:202` 의 "실무용 최고품질" 은
  문서 표라 guard 대상이 아니다 (guard 는 도구 출력만 본다).

**미룬 것과 선행.**
* `all` extra 에 `tags` 를 넣을지 (그러면 `all` 안의 opencv 가 4.11.x 로 묶인다) 는 M1a PR 이 pip dry-run 으로 정한다.
* laspy[lazrs] 와 numpy 1.26 의 호환은 M2 freeze 전에 실제로 돌린 pip dry-run 으로 확인한다 (P10-12).
* K2 (A7) 는 자료 대기다. K2 의 M3/M4 규칙은 M2 import 레코드 스키마에 달려 있다.
* `load_targets_csv` 의 약점 (중복 id 의 마지막 값, NaN 수용, 따옴표 없는 소수 쉼표 행이 열이 밀려 조용히 다른 좌표로
  읽힘, KeyError 로 exit 1; §2.1 #2) 은 Phase 10 밖의 `eval register` 사용자에게 남는다. PO 결정 (2026-12-17) 으로
  GitHub issue #36 을 열었다. Phase 10 은 그것에 기대지 않는다.
* 기존 `eval render --lpips` 가 pin 검사를 할지 (기존 명령의 동작 변경) 는 미룬다. Phase 10 밖이다.
* `compare_paths` 의 경로 사이 grid 빈 곳 (다른 축 sha, 다른 reference, 밀린 station) 은 기존 Phase 3 약점이다. Phase 10
  의 변경이 아니고, PO 결정 (2026-12-17) 으로 GitHub issue #37 을 열었다.
* Phase 9 §13.4 F15 의 PO 확인이 아직 열려 있다. PO 가 O-18 을 모든 non-TLS_GLOBAL reference 거부로 넓혀도 Phase 10 의
  reference 규칙은 영향을 받지 않는다.
* 선행: `claude/phase3-crop-rig` merge (P10-14, Phase 9 V1 보다 먼저), Phase 9 V1 merge (S8, M1a·M4 의 CI 도구, M5 의
  JPEG 증거 판독기), Phase 9 V3 merge (M5 의 GUI 탭) (§1.4).

### 13.5 PO 확인 해석

지시서도 번호 붙은 P10 결정도 정하지 않은 것을 이 문서가 해석한 곳이다 (머리말의 해석 표시). 본문의 해당 자리에
**PO 확인** 을 붙였다. PO 는 2026-12-17 에 아래 1–12 를 이 읽기대로 승인했다. 효력은 이 PR 의 merge 부터다.

1. **개정 표시 소절의 자리** (머리말 "기존 계약", §14.3). 지시서 §2 는 "해당 계약의 구현 기록 절에 개정 표시 소절을
   넣는다 (Phase 9 #21 선례)" 고 하고, 지시서 §10 은 M0 의 변경을 "docs/PHASE10_CONTRACT.md, ARCHITECTURE §14 항목
   하나, ROADMAP 상태 행 하나" 로 한정한다 (지시서 §3 도 같다). 이 계약은 M0 PR 에서 세 파일만 바꾸고, 표시 소절은 각
   개정을 구현하는 단계 PR 이 넣는다고 읽는다 (§14.3 의 표). 개정의 효력은 그래도 PO 가 이 PR 을 merge 한 때부터다.
   계약이 아닌 `docs/ARCHITECTURE.md:105-119` 의 개정은 M2 PR 이 ARCHITECTURE §14 항목으로 표시한다. Phase 9 의 C0 PR 은
   표시 소절 둘을 같은 PR 에 넣었다 (`docs/PHASE9_CONTRACT.md:6`).
2. **인용 형식** (머리말 인용 규칙). Phase 9 계약은 `minegs/` 아래 코드를 패키지 기준 (`cli/ingest.py:466`) 으로
   적었다 (`docs/PHASE9_CONTRACT.md:15`). 이 계약은 모든 저장소 파일을 repo root 기준 (`minegs/cli/ingest.py:466`) 으로
   적는다. 지시서는 인용 형식을 정하지 않았다. 지시서 문장을 옮긴 인용 안의 경로는 지시서의 형식 (`cli/eval_cmd.py:152-153`)
   그대로다.
3. **계약과 지시서의 관계** (머리말 "정본", §1.6). freeze 뒤에는 이 문서가 정본이고 지시서는 순서·작업 방식·STOP
   조건·보고 형식을 정한다. Phase 10 지시서는 이 관계를 따로 적지 않았다. Phase 9 의 관계 (`docs/PHASE9_CONTRACT.md:10`)
   를 잇는 읽기다.
4. **공통 negative test 의 단계** (§1.5). P10-T117–P10-T124 는 단계 하나에 묶이지 않는다. 각 단계 PR 이 그 단계에서
   더한 명령에 대해 넣는다.
5. **A7 의 답이 들어갈 곳** (§2.7). K2 파일 목록을 받은 뒤의 답은 지시서 §5 의 1 단계에 따라
   `docs/PHASE10_K2_AUDIT.md` 에 쓰고, freeze 된 §2.7 은 바꾸지 않는다.
6. **검사 사진 구간 하한** (AD-31 §3.31, §5 TH34). "사용한 사진이 있는 10 m chainage 구간 ≥ 60 %" 는 지시서 §7 의
   "고루" 를 옮긴 PO 상수이고 합성 근거를 주장하지 않는다.
7. **번호 결정에 딸리지 않은 이탈** (§4). D8 (SVG 만), D15 (줄자의 독립 쌍), D16 (G1 의 5 cm 이동 둘), D22 (검사
   사진 분리를 원 바이트·픽셀 sha·NCC·EXIF 정체로), D24 (M5 명령 형식), D30 (검사 사진 세트는 site.yaml 이 아니라
   `site calibrate`·`site check-photos` 의 입력이고 CheckPhotoSetRecord 가 `site_yaml_sha256` 과 함께 묶어
   `compare-views --check-photos` 로 넘긴다; site.yaml 은 `check_camera.same_device_as` 만 둔다) 는 P10 번호가 없는 이
   계약의 결정이다. 근거는 해당 AD 와 D 행에 있다.
8. **성숙도 표의 칸** (§10.3). 지시서 §9 의 두 칸 ("합성에서만 확인", "실데이터에서 PO 가 실행") 에 "미실행" 을 더한다.
9. **hostile review 기록** (§12.4). 지시서에는 이 항목이 없다. Phase 9 선례 (`docs/PHASE9_CONTRACT.md:1842-1845`) 를
   따라 M6 PR 이 채운다.
10. **S8 의 "O-18 이 코드에서 닫혀 있다"** (§13.3 S8). main 에 Phase 9 V1 (Phase 9 §14 의 R20 과 R15·R16·R9) 이 있고
    V-T59, V-T60, V-T62, V-T63 이 green 이라는 뜻으로 읽는다. P10-T81 이 이것을 CI 에서 확인한다.
11. **LPIPS backbone sha256 을 재는 때** (§2.9, TH39, §1.5 M4, P10-16, AC-10, §13.4). 전체 sha256 은 M4 PR 이 merge
    되기 전에 PO 기계나 GitHub runner 에서 한 번 실제로 돌려 잰다 (이 M0 PR 의 merge 전이 아니다). TH39 와 다르면 M4 는
    멈추고 보고하며, 값을 바꾸려면 계약 개정이 필요하다. 잴 때까지 LPIPS 는 `lpips_backbone_absent` 로 생략된다.
12. **E57 쪽이 picked_by_human 일 때의 PnP 기준점** (AD-22 (c), §6.9). basis e57 이고 E57 pinhole face 가 없어 E57 쪽
    태그가 picked CSV 에서 오면, PnP 기준 모서리는 그 picked CSV 의 모서리 (TLS_GLOBAL, `origin picked_by_human`) 다.

### 13.6 실데이터 결정 P10-31–P10-35 (PO 2026-12-20)

PO 가 2026-12-20 에 P10-31–P10-35 와 TH10 (값 불변) 을 정했다 **[read]** (지시서 (2026-12-20, 저장소 파일 아님) §10 메시지 2). 아래 결정 표의 "결정
(2026-12-20, PO 문구)" 열이 계약이고, 그 열에는 PO 의 문구만 둔다. PO 가 정하지 않은 설계는 "기본값 (PO 확인 Qn)" 으로 적는다. 질문 Q1–Q51 은 이 소절 끝의 **PO
확인** 표에 있고, 단계 PR 은 기본값으로 구현하되 PO 가 다르게 답한 질문은 그 답을 따른다. 효력은 PO 가 `claude/contract-realdata` 를 merge 한 때부터다. §13 머리말
(`:2942`) 의 "P10-1–P10-30" 과 §13.1–§13.5 는 frozen 본문이라 그대로이고, 새 결정과 그 읽기는 이 소절과 §13.7 이 적는다. 이 두 소절의 줄 번호는 모두 base
`aff7e5f` 의 줄이다 (머리말 인용 규칙의 base `441b2f0` 는 이 두 소절에 쓰지 않는다). 파일 이름 없는 `:N` 은 머리말의 짧은 인용 규칙대로 같은 행 (표 밖에서는
같은 문단) 에서 바로 앞에 적은 파일의 줄이고, 앞에 적은 파일이 없으면 이 파일의 줄이다. 지시서 (2026-12-20, 저장소 파일 아님) 는 머리말의 지시서와 같은 제목의 2026-12-20 판이다
**[read]** (그 판의 제목). 이 소절은 코드를 바꾸지 않고, 구현은 아래 **단계 PR** 표의 PR 이 한다.

PO 의 말 (2026-12-20, 지시서 (2026-12-20, 저장소 파일 아님) §10 메시지 2 의 문구 그대로. 근거 수치를 가리키는 첫 문장과 붙인 지시서 전문은 뺐다).

> M1a 전에 계약 개정 PR 하나를 연다 (브랜치 claude/contract-realdata, 문서만).
>
> 결정:
> - P10-31 태그 family: 3차 촬영부터 tag36h11 로 다시 인쇄한다. TH6·P10-4 는 그대로다. S4 는 "2차 자료는 tagStandard41h12, minegs 밖에서 처리, 3차부터
>   tag36h11" 로 닫는다.
> - P10-32 여러 입력: Phase 3 SfM 과 visual run 이 360 파노라마 폴더 하나와 영상 하나를 한 복원으로 받게 한다. Phase 10 비교 표에 "360+휴대폰" 조합 행을 둔다.
>   SfM 레코드에 카메라별 초점거리와 EXIF 35 mm 환산값의 비교를 진단으로 남긴다.
> - P10-33 프레임 선택: 영상은 일정 간격 (기본 0.5 s) 마다 가장 선명한 한 장을 고른다. Phase 3 선택 방식의 개정이고 visual run 의 video 기본값이다.
> - P10-34 깊이: M3 전에 minegs gsplat 모델에서 ED 깊이와 중앙 깊이를 비교하는 감사를 넣는다. 그 결과로 M3 표면 편차와 Phase 7 체적의 깊이를 정한다.
> - P10-35 비교 steps: 모든 센서를 같은 profile 로 학습하고 15,000 과 30,000 체크포인트를 모두 비교 표에 낸다.
> - TH10 (rig 회전 ≤ 0.5°) 은 바꾸지 않는다. 2차의 0.79° 는 minegs 밖 BA 의 값이다. M1a 에서 minegs 설정으로 다시 재서 H1 에 기록한다.
>
> 각 결정이 고치는 계약 절·코드 위치·테스트를 적고, 구현은 단계 PR (V1 후속, M1a, M3) 에 나눠라.
>
> 금지: 현장 자료를 보고 임계값을 바꾸지 않는다. 실데이터·좌표를 commit 하지 않는다. merge 는 내가 한다.

인용 안의 0.79° 는 minegs 밖 값, 이 저장소에서 확인 불가.

**결정별 지도.** PO 가 요청한 "각 결정이 고치는 계약 절·코드 위치·테스트" 의 요약이다. 칸에는 참조만 둔다. 규칙과 테스트 목록은 아래 결정별 문단에, 코드의 줄 목록은 §14.1 의 2026-12-20
행에, 이름 있는 기존 테스트 변경은 아래 STOP 표의 S6 행에 있다. 파일 이름 없는 절 번호는 이 문서의 절이다. 단계 열의 M4·M5·M6·Phase 9 V3 몫은 PO 문구 (V1 후속, M1a, M3)
밖이라 기본값이다 (PO 확인 Q41).

| 결정 | 고치거나 읽는 계약 절 | 코드 위치 (단계 PR) | 테스트 (새 / 이름 있는 변경 / 지킴) | 단계 |
|---|---|---|---|---|
| P10-31 (+S4) | 읽기만: §2.4 `:616`·`:621-622`, §8.2 `:2207`, P10-T2 `:2320`, §10.4 1·2 `:2623-2626`, AC-3 `:2661-2663`, §13.1 P10-3 `:2978`·P10-4 `:2979`, §13.3 S4 `:3028`, §13.4 `:3040-3041` | `ingest tags detect` 의 family 메시지, `site tag-sheet` notes (M1a); 현장 체크리스트 (M6) | P10-T2·P10-T7 (번호 그대로 읽기) / 없음 / 없음 (M1a 코드 없음) | 이 PR, M1a, M6 |
| TH10 (값 불변) | §5.1 `:1573` (값 그대로), §6.4 `:1792-1793`, §8.2 `:2213-2215`, §10.1 H1 `:2454`, G1-M1a-360-real `:2498-2501` | `ingest tags triangulate --sfm` 의 360 전제 (M1a) | P10-T125, P10-T126 / 없음 / "TH10" 문단 | 이 PR, M1a, M6, H1 (AC-15) |
| P10-32 | Phase 3 §4–§8 (Phase 3 §17.9), Phase 9 §4.1·§4.2·§5.3·§5.4·§5.5·§5.7·§6·§7 (Phase 9 §12.8); §6.1, TH2, TH7–TH10, AD-11, AD-21, §6.14, §6.17, §6.18 | `minegs/ingest/video/`, `minegs/ingest/common/` (새 모듈), `minegs/dataset/from_sfm.py`, `minegs/visual/`, `minegs/cli/` (V1 후속 2); `minegs/site/load.py` (새), triangulate 의 kind 검사 (M1a); 조합 행 (M3-b, M4) | 새 파일 셋과 새 함수, P10-T127, P10-T141–P10-T143, P10-T145, P10-T146 / S6 의 V1 후속 2·M3-b 몫 / "P10-32" 문단 | V1 후속 2, M1a, M3-b, M4, M5 |
| P10-33 | Phase 3 §1.1·§4.1·§5 (Phase 3 §17.9); Phase 9 §4.2, §5.9, §6, D16, §12.2, §13.3 O-8, 런처 줄 (Phase 9 §12.8); §6.18 `:2128-2142` | `minegs/ingest/video/` (frames, dedup_blur, build, models), `minegs/cli/ingest.py`, `minegs/e2e/`, `minegs/visual/run.py`, `minegs/cli/visual.py` (V1 후속 1); 런처 (Phase 9 V3) | `tests/test_phase3_interval_select.py` 와 새 함수 / S6 의 V1 후속 1 몫 / "P10-33" 문단 | V1 후속 1, Phase 9 V3, M5 |
| P10-34 | §1.5 M3 행 `:190`, AD-18 `:1217-1249`, §6.14 `:2001-2002`, §13.3 S5 `:3029`·S7 `:3031`; 그대로 둠: AD-22 `:1322`, TH31 `:1594`; 나중 (§13.7 끝 목록): Phase 7 §4.3·§5.8, ARCHITECTURE §11 | `minegs/eval/surface/depth_audit.py` (새), `minegs/cli/eval_cmd.py` 의 `eval depth-audit` (M3-a); `depth_renderer` 기록 (M3-b) | P10-T130–P10-T135, P10-T140 / 없음 (전환 개정 때 S6) / "P10-34" 문단 | M3-a, AC-14, M3-b, 나중 전환 개정 |
| P10-35 | §6.14 `:1977-2031`, §6.17 `:2088-2127`, §6.1 `:1695-1696`·`:1733-1734`, P10-15 `:2998`, §8.7 `:2292`, P10-T106 `:2424`, §7.1 `:2164`·`:2167`, §1.5 `:190` | heavy profile YAML 넷, `minegs/site/load.py` (M1a); `minegs/eval/surface/` 의 저장 step opt-in (M3-a); `site surfaces`, compare-sensors (M3-b); compare-views (M4) | P10-T128, P10-T129, P10-T136–P10-T139, P10-T144, P10-T147 / 없음 / "P10-35" 문단 | M1a, M3-a, M3-b, M4 |

**결정 표.** "선택지" 열은 지시서 (2026-12-20, 저장소 파일 아님) §0.1 의 결정 표에서 옮겼다 (TH10 은 그 판 §0.1 #9 의 할 일). "근거" 열의 minegs 밖 값은 그 판
§0.1 의 수치다. 단계 열의 M4·M5·M6·Phase 9 V3 몫은 PO 문구 (V1 후속, M1a, M3) 밖이라 기본값이다 (PO 확인 Q41).

| # | 항목 | 선택지 (지시서 (2026-12-20, 저장소 파일 아님) §0.1) | 결정 (2026-12-20, PO 문구) | 이 계약의 읽기 | 근거 | 단계 |
|---|---|---|---|---|---|---|
| P10-31 | 태그 family | (a) tag36h11 로 다시 인쇄 (b) 41h12 를 유지하고 pupil-apriltags 를 계약에 추가 | 3차 촬영부터 tag36h11 로 다시 인쇄한다. TH6·P10-4 는 그대로다. S4 는 "2차 자료는 tagStandard41h12, minegs 밖에서 처리, 3차부터 tag36h11" 로 닫는다. | M1a 는 tag36h11 만 받는다 (`:2207`). 2차 자료의 태그 (tagStandard41h12) 는 minegs 가 읽지 않는다 (PO 문구 "minegs 밖에서 처리"). 2차 360 스틸의 TH10 재측정은 TH10 의 PO 문구 "M1a 에서 minegs 설정으로 다시 재서" 를 따라 minegs 로 돈다 (AC-15; 기본값, PO 확인 Q5). S4 는 닫힘 (아래). 인쇄 원본·여백은 P10-3 (`:2978`)·AC-3 의 읽기이고 기본값 (PO 확인 Q1), 인쇄 기록 AC-12 도 기본값 (PO 확인 Q1), 현장 거리 지침은 기본값 (PO 확인 Q2) | cv2.aruco 의 AprilTag 사전은 16h5·25h9·36h10·36h11 넷이다 (`:576`) **[read]**. A4 에서 흰 여백 2 칸이면 36h11 의 검은 변은 최대 140 mm 다 **[ran]** (`family_layout`) | 이 PR, M1a, M6 |
| P10-32 | 여러 입력을 한 SfM 으로 | (a) Phase 3 SfM 과 V1 `visual run` 이 360 파노라마 폴더 하나와 영상 하나를 한 복원으로 받는다 (b) 지금처럼 하나만 | Phase 3 SfM 과 visual run 이 360 파노라마 폴더 하나와 영상 하나를 한 복원으로 받게 한다. Phase 10 비교 표에 "360+휴대폰" 조합 행을 둔다. SfM 레코드에 카메라별 초점거리와 EXIF 35 mm 환산값의 비교를 진단으로 남긴다. | frame set kind `combined` 하나와 SfM 하나 (기본값, PO 확인 Q6). crop K 고정·휴대폰 초점 추정의 SfM 은 COLMAP 4.0.4 probe 뒤 (기본값, PO 확인 Q7; S10). 조합 행은 센서 행과 따로 (기본값, PO 확인 Q11). 진단은 기록만 (임계값·거부·exit code 영향 없음) | 휴대폰 초점 1,326 px (합친 모델) 대 1,175–1,202 px (휴대폰만): minegs 밖 값, 이 저장소에서 확인 불가. 지금 visual run 은 입력 하나다 (`docs/PHASE9_CONTRACT.md:588`) **[read]** | V1 후속 2, M1a, M3-b, M4, M5 |
| P10-33 | 휴대폰 프레임 선택 | (a) 일정 간격마다 가장 선명한 한 장 (기본 0.5 s) (b) blur 임계값을 옵션으로 연다 (c) 그대로 | 영상은 일정 간격 (기본 0.5 s) 마다 가장 선명한 한 장을 고른다. Phase 3 선택 방식의 개정이고 visual run 의 video 기본값이다. | 범위는 `kind=video` 영상 파일, 후보는 창 안의 모든 디코드 프레임, PO 의 "가장 선명한" 은 지금 `blur_score` 의 최대, blur 하한·dHash 없음 (기본값, PO 확인 Q18–Q24, Q45, Q48, Q50). 0.5 s 는 PO 상수 | blur 60 이 379 장 중 154 장만 남기고 최대 23.5 s 를 비움: minegs 밖 값, 이 저장소에서 확인 불가. V1 은 blur·hamming 을 상수로 둔다 (`minegs/visual/run.py:138-139`) **[read]**. 2 fps 추출에서는 0.5 s 창에 후보가 하나뿐이다 **[ran]** (`probe_select` A) | V1 후속 1, Phase 9 V3, M5 |
| P10-34 | 표면 깊이 방식 | M3 전에 minegs gsplat 모델에서 ED 와 중앙 깊이를 비교하는 감사를 한다 / 하지 않는다 | M3 전에 minegs gsplat 모델에서 ED 깊이와 중앙 깊이를 비교하는 감사를 넣는다. 그 결과로 M3 표면 편차와 Phase 7 체적의 깊이를 정한다. | 같은 checkpoint·view 의 ED 와 중앙 깊이 (누적 불투명도가 0.5 에 닿는 Gaussian 의 중심 camera-z) 를 비교하는 진단, claim 없음 (§13.7; 기본값, PO 확인 Q25–Q32). 바꾸면 PO 가 레코드를 본 뒤의 별도 계약 개정 | Brush 모델의 중앙 깊이 오차 0.8–1.7 % 대 ED 10–16 %: minegs 밖 값, 이 저장소에서 확인 불가. minegs 의 깊이는 ED 다 (`minegs/eval/surface/render.py:136`, `:183`) **[read]**. CPU probe 의 sub-0.5 floater 장면에서 ED 13.38 % 대 중앙 0.00 % **[ran]** (`ed_vs_median`) | M3-a, AC-14, M3-b, 나중 전환 개정 |
| P10-35 | 비교할 steps | 15,000 / 30,000 / 둘 다 | 모든 센서를 같은 profile 로 학습하고 15,000 과 30,000 체크포인트를 모두 비교 표에 낸다. | 30,000 steps run 하나의 15,000 (파일 step 14999) 과 30,000 (29999) checkpoint (기본값, PO 확인 Q33). profile `heavy-base` 의 canonical sha 일치 (기본값, PO 확인 Q34). step 마다 따로 status (기본값, PO 확인 Q37) | M3·M4 의 step 은 이 계약에 없다 (`:1977-2031`, `:2088-2127`) **[read]**. heavy profile 은 이미 ckpt 15000·30000 을 저장한다 (`minegs/train/profiles/heavy.yaml:28`) **[read]**. PLY 는 6999·29999 만이다 **[ran]** (`steps_argv`) | M1a, M3-a, M3-b, M4 |
| TH10 (값 불변) | 360 같은 parent 회전 불일치 | — (그 판 §0.1 #9 의 할 일: minegs 설정으로 다시 재서 H1 에 기록) | TH10 (rig 회전 ≤ 0.5°) 은 바꾸지 않는다. 2차의 0.79° 는 minegs 밖 BA 의 값이다. M1a 에서 minegs 설정으로 다시 재서 H1 에 기록한다. | 값 그대로 (`:1573`). 식은 기본값 (PO 확인 Q3). 거부 메시지에 TH7–TH10 의 잰 값 (기본값, PO 확인 Q49). H1 기록은 AC-15 (범위는 기본값, PO 확인 Q5). H1 경로, 판정 순서와 0 검출에서도 내는 값 한 줄은 기본값 (PO 확인 Q51) | 1차 0.4°, 2차 0.79°: minegs 밖 값, 이 저장소에서 확인 불가. minegs 설정의 합성 값 0.23° (`:457`) **[read]**. 두 합성 모델의 parent 안 쌍별 최대 0.259°·0.249° (Q3 (a) 값의 상한) **[ran]** (`th10_parent`) | 이 PR, M1a, M6, H1 (AC-15) |

그 판 §0.1 의 나머지 발견은 결정이 없다. #1·#2 의 할 일 "#38 merge"·"#39 merge" 는 끝났고 (`7eb283b`, `aff7e5f`) **[ran]**
(`git log`), #3 의 할 일은 "그대로" 이며, #7 의 할 일은 P10-32 의 `focal_diagnostics` (모든 kind, 아래 "P10-32") 다 **[read]** (그 판 §0.1).

**S4 닫힘.** §13.3 S4 (`:3028`, 상태 "대기") 는 P10-31 로 닫혔다. PO 의 문구: "2차 자료는 tagStandard41h12, minegs 밖에서 처리, 3차부터
tag36h11". 같은 뜻으로 §2.4 의 S4 문장 (`:621-622`) 과 §13.4 의 첫 항목 "태그 family 와 생성기 (대기)" (`:3040-3041`) 도 닫힌 것으로 읽는다. 단계 PR 은
그 항목을 §12.6 의 대기로 세지 않는다 (선례: §12.6 의 "정정 (§13.4, frozen)", `:2920-2924`). 생성기 확인은 STOP 조건이 아니라 AC-12 의 인쇄 기록으로 남긴다
(기본값, PO 확인 Q1). tag16h5 문장 (`:621-622`) 과 tag36h11 밖 family 의 거부 (`:2207`) 는 그대로다.

**P10-31 과 S4.** 아래 코드·테스트 세부는 기본값이다 (PO 확인 Q1, Q4, Q41).
* frozen 줄의 읽기. P10-T2 (`:2320`) 의 "둘째 메시지가 S4 (OpenCV 미지원) 를 짚음" 은 exit 2 를 그대로 두고 "메시지가 tagStandard41h12, cv2.aruco
  에 사전이 없음, P10-31 을 짚음" 으로 읽는다. §10.4 1 (`:2623-2624`) 의 "(P10-4; 다른 family 는 계약 개정이나 S4)" 는 "3차부터 tag36h11 (P10-31)"
  로, §13.1 P10-4 (`:2979`) 의 "OpenCV 밖 family 는 S4" 는 "minegs 는 받지 않는다 (2차 41h12 태그는 minegs 밖)" 로 읽는다. §6.1
  `tags.side_m: 0.2` (`:1655`) 와 §6.3 TagSheetRecord (`:1764-1777`) 의 스키마·기본값은 그대로이고, AC-12 가 잰 변을 적게 한다 (기본값, PO 확인
  Q4).
* P10-3 (`:2978`, "`site tag-sheet` 가 인쇄 원본: 흰 여백 ≥ 2 칸"), 그 요약 §2.4 (`:616`), AC-3 (`:2661-2663`) 의 읽기 (기본값, PO 확인 Q1).
  PO 문구는 "TH6·P10-4 는 그대로다" 이고 P10-3 은 말하지 않으므로, frozen P10-3 을 다시 읽는 이 기본값은 PO 가 Q1 에서 확인한다 **[read]**. 3차 인쇄는 M1a 의
  tag-sheet 보다 먼저일 수 있다. 그래서 tag-sheet 전의 임시 인쇄를 받되, AC-12 를 기록하고, 모서리 번호는 무늬 기준 (cv2.aruco) 으로 적고, 종이 밖에 흰 폼보드 테두리를 1 칸
  (168 mm 판에서 21 mm) 이상 둔다. 흰 보드가 아니면 종이 위 흰 여백 2 칸이고, 그러면 A4 에서 검은 변은 최대 140 mm 다 **[ran]** (`family_layout`). 흰 여백 1
  칸의 검출 실패 (`:585`) 는 주변이 종이보다 밝은 조건이고, 흰 테두리가 그 조건을 막는다 **[inferred]**. AprilRobotics PNG 를 바로 세워 붙이면 OpenCV 의
  c0·c1·c2·c3 은 오른쪽 아래·왼쪽 아래·왼쪽 위·오른쪽 위다 (`:579`) **[read]**. 그래서 측량은 붙인 방향과 물리 위치로 모서리를 적고, M1a 가 무늬 번호로 바꾼다 (AC-12 의
  "붙인 방향").
* 검출 거리 메모 (기본값, PO 확인 Q2). 태그는 crop 에서 검출한다 (§7.1 의 detect 입력은 frame set). 기본 crop (1200 px, 90°,
  `minegs/cli/ingest.py:475-476`) 은 f = 600 px 다 **[read]**. 168 mm 태그의 검은 변이 30 px 가 되는 거리는 3.36 m, 20 px (TH5) 는
  5.04 m 다 **[inferred]** (산술). 원본 equirect 라면 (Z1 사진 폭 6720, `docs/PHASE9_CONTRACT.md:362` **[read]**; f ≈ 6720/2π ≈
  1070 px/rad) 30 px 거리는 5.99 m 다 **[inferred]** (산술). 지시서 (2026-12-20, 저장소 파일 아님) §9 의 "정면 ±60°, 4 m 안" 은 기본 crop 에서
  짧은 변이 약 13 px 라 TH5 아래다 **[inferred]** (산술). 기본 지침은 그 문장과 다르게 "태그마다 정면 ±45°, 3 m 안에 360 위치 세 곳 이상" 이다 (짧은 변
  약 24 px **[inferred]**). crop 크기 (`--size`) 는 임계값이 아니고 촬영 뒤의 처리 값이며, 바꾸려면 3차 촬영 전에 정한다.
* 코드 (M1a). 지금은 없다: `grep -rn 'tag36h11\|aruco\|apriltag' minegs tests` 가 비어 있다 **[ran]**. `ingest tags detect` 는
  tag36h11 밖 family 를 exit 2 로 거부하고 (`:2207`), tagStandard*·tagCircle* 의 메시지는 family 이름, "cv2.aruco 에 사전이 없음", P10-31 을
  적으며 S4 가 열려 있다고 말하지 않는다. 선택 (기본값, PO 확인 Q4): `site tag-sheet` 의 notes 에 "인쇄한 검은 테두리 한 변과 100 mm 막대를 자로 재서 site.yaml 에
  적는다" 를 고정 문장으로 둔다. M6 의 현장 체크리스트에 AC-12 와 Q2 의 지침을 넣는다.
* 테스트. 새 것은 없다. planned P10-T2 와 P10-T7 은 번호 그대로이고, P10-T2 의 메시지 단언은 위 읽기를 따른다 (tag16h5 도 exit 2, traceback 없음).
  P10-T7 은 선택으로 `--side-mm 168 --page A4` 의 exit 2 와 `--page A3` 의 exit 0 을 더한다. 이름 있는 변경과 지킴은 없다 (M1a 코드가 아직 없다).
* 단계: 문장은 이 PR, 코드는 M1a, 체크리스트는 M6 (Q41). 3차 인쇄가 M1a 보다 먼저일 수 있어 AC-12 와 Q1·Q2 의 지침을 이 소절에 둔다.

**TH10.**
* 값. PO 문구 "TH10 (rig 회전 ≤ 0.5°) 은 바꾸지 않는다." 값은 `:1573` 그대로다. 값은 새 합성 근거의 계약 개정으로만 바뀐다 (`:1553-1554`, `:1620-1622`,
  AD-30 `:1443-1450`, `:2463-2464`) **[read]**. 1차 0.4° 와 2차 0.79° 는 초점을 풀었다가 고정한 minegs 밖 BA 의 값이고 (minegs 밖 값, 이 저장소에서
  확인 불가) **[read]** (지시서 (2026-12-20, 저장소 파일 아님) §0.1 #9), TH10 의 측정이 아니다 **[inferred]**. minegs 설정의 합성 값은 C0 감사 A3 #10
  의 0.23° (`:457`) **[read]** 다. crop-rig probe 의 두 합성 모델 (COLMAP 4.0.4, 파노라마 12 × crop 8, Phase 9 §5.4 설정) 에서는 parent 안
  쌍별 최대가 0.259°·0.249° 이고 (Q3 (a) 값의 상한) **[ran]** (`th10_parent`), 모델 안의 parent 12 개가 같은 값이다.
* 식 (기본값, PO 확인 Q3; 값 불변). parent 마다 R_wp,i = R_world_from_cam_i · R_cam_i_from_pano (CropRecord 의 yaw·pitch) 이고, ref
  는 그 parent 의 등록 crop 가운데 CropRecord 순서의 첫째, 불일치는 max_i ∠(R_wp,ref, R_wp,i) 다. §6.4 의
  `rot_disagreement_deg {p50, p95, max}` (`:1792-1793`) 는 parent 에 걸친 분포이고 판정은 max 다. 쌍별 최대는 진단으로만 기록한다. 이 식은 TH10 의
  합성 근거 (`:1573`, `:457`) 를 낸 C0 감사 A3 의 probe `analyze` 의 식이다 **[read]** (probe 목록은 §15).
* 거부 메시지 (M1a; 기본값, PO 확인 Q49). 360 전제 거부는 exit 2 이고 레코드를 쓰지 않는다 (`:2177`, `:2213-2215`) **[read]**. 그래서 메시지가 TH7 (max
  |K/Kc−1|), TH8 (최소 완전성), TH9 (최대 퍼짐), TH10 (p50·p95·max 와 한계를 넘은 parent) 의 잰 값과 한계를 모두 적는다 (첫 실패만이 아님). 그래야 H1 이 거부된
  자료의 값을 적을 수 있다 **[inferred]**.
* H1 재측정 (AC-15; 범위는 기본값, PO 확인 Q5: 1·2차 360 스틸). 2차 360 스틸을 minegs 로 돌리는 것은 TH10 의 PO 문구 "M1a 에서 minegs 설정으로 다시 재서" 를
  따른 것이고, S4 의 "minegs 밖에서 처리" 는 2차의 태그 (41h12) 에 대한 것으로 읽는다 (같은 Q5). 경로는 Phase 3 CLI 다 (기본값, PO 확인 Q5·Q51):
  `ingest video frameset --kind video360 --hamming -1` (파노라마 폴더, 기본 링, Theta preset convention) →
  `ingest video sfm --fix-intrinsics` (AC-7) → `ingest tags triangulate --sfm`. M1a 는 Phase 9 WORKDIR 안의 SfM 을 거부하므로
  (`:2211-2212`) **[read]** visual run 을 쓰지 않는다. TH7–TH10 은 images.txt·cameras.txt·CropRecord 만 읽어 (`:2213-2215`)
  **[read]** 태그가 필요 없다. 다만 `triangulate` 는 detections (DET_DIR) 를 입력으로 받고 (`:2156`) **[read]**, 1차는 태그가 없고 2차는 41h12 판이다
  **[read]** (지시서 (2026-12-20, 저장소 파일 아님) §0.1 #3·#4). 기본값 (PO 확인 Q51): M1a 의 `ingest tags triangulate --sfm` 은 360 전제
  판정 (TH7–TH10) 을 검출 처리보다 먼저 돌리고, 잰 값 (TH10 p50·p95·max 와 TH7–TH9) 을 통과·거부와 무관하게 화면에 한 줄로 낸다. 그래서 0 검출 (1차는 태그 없음, 2차는
  41h12 판) 로 뒤에서 exit 2 가 되어도 H1 이 값을 적을 수 있다. `--hamming -1` 은 지금 코드에서 dHash 중복 제거를 끈다. 거리는 0 이상이라 `<= -1` 이 참이 되지 않는다
  (`minegs/ingest/video/dedup_blur.py:66`) **[read]**. 거부는 발견이고 TH10 을 옮기지 않는다.
* 코드: M1a 의 360 전제 (새 코드). G1-M1a-360-real (`:2498-2501`) 은 잰 `rot_disagreement_deg` 를 기록만 한다 (새 허용치 없음).
* 테스트. 새 것: P10-T125, P10-T126. P10-T18 (planned, `:2336`) 은 그대로다. 이름 있는 변경은 없다. 지킴:
  `tests/test_phase3_crop_rig.py:145`, `:160`, `:191` (rig frame 묶음), `tests/test_visual_run.py:231-232` (video360 SfM
  옵션), `tests/test_train_ingest_viz.py:352-359` (fix_intrinsics 와 rig_configurator) **[read]**.
* 단계: 문장은 이 PR, 코드는 M1a, H1 기록은 M1a runbook 과 M6.

**P10-32.** 결정 문구가 정한 것은 "한 복원", "360+휴대폰" 조합 행, 진단으로 남기는 초점 비교다. 아래 모양은 모두 기본값이다 (PO 확인 Q6–Q15, Q47).
* frozen 줄. Phase 3 의 입력 하나·카메라 하나·kind 셋 (`docs/PHASE3_CONTRACT.md:347`, `:359`, `:394-395`) 과 Phase 9 의 "작업 폴더 하나는
  입력 하나다" (`docs/PHASE9_CONTRACT.md:588`), "mapper 는 global 이다" (`docs/PHASE9_CONTRACT.md:1039-1040`) 는 조합 입력에서만 개정되고,
  Phase 3 §17.9 와 Phase 9 §12.8 이 표시한다. 기존 세 kind 의 동작과 거부는 그대로다.
* frame set (Q6, Q14). Phase 3 frame set 의 새 kind `combined` 하나다: part 둘 (pano = 360 파노라마 폴더, video = 영상 파일),
  `images/` 하나, SfM 하나. CLI 는 `ingest video frameset SOURCE OUT --kind combined --video FILE ...` 와
  `visual run SOURCE WORKDIR --kind combined --camera theta --video FILE` 이다 (SOURCE = 파노라마 폴더). FrameSetRecord 1.2 의
  `parts[2]` 는 part 마다 role, kind, 원본 sha256 또는 폴더 tree digest, extraction, selection, 영상의 camera_metadata 를 적는다. 두
  part 는 자기 kind 의 전처리 (pano: video360 디렉터리 규칙, M5 뒤에는 image360_set 도; video: P10-33) 를 그대로 거치고 `images/` 와 SfM 에서만
  만난다. 영상 프레임은 `images/video/` 에 두고 crop 이름은 그대로다. 선별 일치 검사는 part 마다 하고, 어느 part 에도 없는 이미지, pano part 의 360 영상,
  combined 의 `--max-frames` 는 거부한다.
* 카메라·SfM (Q7, Q8; S10). rig 는 crop 에만 둔다. 카메라는 crop view 마다 하나 (합성 K, 고정) 와 영상 하나 (SIMPLE_PINHOLE, 추정) 다. combined 에만
  incremental mapper, `--Mapper.constant_camera_list_path` (crop camera id), `--Mapper.ba_refine_sensor_from_rig 0`,
  exhaustive matcher 를 쓰고, combined 의 `--fix-intrinsics` 와 global mapper 는 거부한다. COLMAP 4.0.4 소스에 그 옵션이 있고
  (`src/colmap/controllers/option_manager.cc:636-637`, `:1103-1107`;
  `src/colmap/sfm/incremental_mapper.cc:1111-1113`), incremental 의 `ba_refine_sensor_from_rig` 기본은 true 다
  (`src/colmap/controllers/incremental_pipeline.h:108`) **[read]** (COLMAP 4.0.4 소스). sequential matcher 로는 두 part 가
  거의 만나지 않을 것이다 **[inferred]**. 이 SfM 은 V1 후속 2 가 COLMAP 4.0.4 로 crop K = CropRecord K 와 휴대폰 초점 추정을 실행해 확인한 뒤에만 구현한다
  (S10).
* 초점 진단 (결정 문구; 필드는 기본값, Q15). SfmRecord 1.1 의 `focal_diagnostics[]` (모든 kind) 는 카메라마다 camera_id, part, model, width,
  height, focal_px, focal_35mm 와 출처, expected_focal_px = f35·√(W²+H²)/43.27, ratio, status (compared | no_35mm_value |
  synthetic_crop_K | mixed_35mm) 를 적는다. 식은 COLMAP 의 CIPA 대각 환산과 같다 (`colmap:src/colmap/sensor/bitmap.cc:321-336`)
  **[read]**. 임계값·거부·exit code 영향은 없다. 35 mm 값의 출처는 영상이면 QuickTime `moov/meta` 의 mdta key
  `com.apple.quicktime.camera.focal_length.35mm_equivalent`, image_set 사진이면 EXIF 0xA405, crop 이면 없음 (합성 K) 이다. ffmpeg
  가 뽑은 PNG 에는 EXIF 가 없다 (`docs/PHASE9_CONTRACT.md:184`) **[read]**. iPhone 원본에 그 key 가 있는지는 확인하지 않았다 **[inferred]**
  (AC-16).
* dataset (Q10). `dataset from-sfm` 은 combined 의 모든 이미지를 capture group 에 넣는다 (crop: `pano_<stem>` camera_rig, 영상:
  `seg_<i>` trajectory_segment; 새 group 종류 없음). source 는 `video360` 이고 (AD-24 선례), group 없는 이미지는 거부한다. 지금 코드는 crop 이
  하나라도 있으면 pano group 만 내어, 섞인 집합의 영상 프레임이 학습에서 빠진다 **[ran]** (`minegs/dataset/from_sfm.py` 의 `_groups` 를 crop 둘·영상
  프레임 둘의 이름으로 직접 부름).
* visual run (Q9). 작업 폴더 하나 = 입력 한 쌍이다. theta 투영 증거·2:1 검사는 pano 폴더에만, data_factor 는 combined {1}, 재개 비교는 part 마다,
  VisualRunRecord 1.1 은 `source.parts[2]` 다. video·video360·image_set 의 기존 거부 메시지 문자열은 바이트 그대로 두고, combined 는 자기 분기와
  메시지를 갖는다 (기본값, PO 확인 Q9). 초점 진단은 visual.json 과 console 에 내지 않는다 (Phase 9 §5.2 guard:
  `tests/test_visual_wording.py:388`, `:661`; 순위 낱말 guard 는 `:694`). 런처 (Phase 9 V3) 는 combined 를 받지 않는다
  (`docs/PHASE9_CONTRACT.md:3094`, 명시적 비변경).
* 조합 행 (Q11–Q13). site.yaml 의 별도 목록
  `combined: [{combined_id, components, capture_time_min, exclude, artifacts, geometry, view_model}]` 이고, `components`
  는 `[theta360 센서, iphone 센서]` 이며 role 은 언제나 measured 다. 레코드는 `combined []` 이고, 원소는 sensors 와 같은 구조에 `components` 를
  더한다. P10-10·TH23 의 공통 영역과 TH30·TH31 의 공통 마스크는 센서 행으로만 정하고, 조합 행은 그 영역과 자기 영역에서 잰다. md·csv 는 센서 행 뒤에 "360+휴대폰" 구획을 두고
  정렬·강조하지 않는다. part 원본은 component 센서의 입력과 digest 로 묶인다 (AD-11). M3-b 와 M4 둘 다에 둔다 (Q12). 조합 행도 P10-35 의 profile·두 step 을
  따른다. combined frame set 의 `tags triangulate --sfm` 은 TH2 의 중심 정체를 part 별로, TH7–TH10 을 crop 에만 적용한다 (휴대폰 카메라는 TH7 밖).
  값은 그대로다.
* M1a 의 fail-closed (Q47). M1a 의 `ingest tags triangulate --sfm` 은 frame set kind 를 열거해 검사하고 kind `combined` 는 exit 2 로
  거부한다 (메시지: combined 의 규칙은 M3-b). V1 후속 2 가 M1a 보다 먼저 merge 되어도 combined frame set 이 video360·video 규칙으로 조용히 가지 않게 하려는
  것이다. 그 거부의 테스트 (P10-T127 의 둘째 문장) 는 M1a 와 V1 후속 2 가운데 나중에 merge 되는 PR 이 넣는다. M3-b 가 P10-T143 의 규칙으로 이 거부를 바꾼다. 이 소절이
  미리 적는 변경이라 S2 가 아니고, 그 테스트 변경은 S6 의 이름 있는 변경이다.
* 코드. V1 후속 2 는 Phase 3 (`minegs/ingest/`, `minegs/dataset/from_sfm.py`, `minegs/cli/ingest.py`) 와 Phase 9
  (`minegs/visual/`, `minegs/cli/visual.py`) 를 고친다. QuickTime meta 읽기는 `minegs/ingest/common/` 의 새 모듈이고,
  `minegs/visual/theta.py` 의 읽기 전용 box walker 를 옮겨 쓴다. M1a·M3-b·M4·M5 의 몫은 위 규칙대로이고, 줄 목록은 §14.1 이다.
* 테스트. 새 것 (V1 후속 2): `tests/test_phase3_combined.py` (원본 digest, part 별 선별, 거부 셋, crop 만의 rig, 1.0·1.1 읽기, 상수 camera 목록
  = crop camera id, combined 의 `--fix-intrinsics`·global 거부, SfmRecord 1.0 읽기, group 없는 이미지 거부),
  `tests/test_phase3_focal_diagnostic.py` (테스트 안에서 만든 합성 MOV 의 mdta key, status 넷, exit code 불변),
  `tests/test_visual_combined.py` (V1 후속 1 의 마지막 번호 다음부터: `--video` 는 combined 에만, theta 증거·2:1 은 pano 에만, part 마다 재개),
  `tests/test_visual_real.py` 의 새 함수 (실제 COLMAP 4.0.4, 합성 combined clip, crop K = CropRecord K, 새 허용치 없음). M1a 는
  P10-T127, M3-b 는 P10-T141–P10-T143, M4 는 P10-T145·P10-T146. 이름 있는 변경: S6 의 V1 후속 2 몫과 M3-b 몫. 지킴:
  `tests/test_visual_records.py:696-757`, `tests/test_visual_run.py:268-282`, `:285-297`, `:707-741` (V1 후속 1 이 바꾼 뒤의
  판), `:1353-1370`, `tests/test_visual_trainer_input.py:879-898`, `tests/test_phase3_gate.py:429-478`, `:750-758`,
  `:896-958`, `tests/test_phase3_crop_rig.py:145-305`, `tests/test_visual_real.py:188` 과 `tests/visual_scene.py:70`
  (KINDS 는 늘리지 않음), `tests/test_visual_wording.py:388`, `:661` (§5.2 guard), `:694` (순위 낱말 guard),
  `tests/test_visual_theta.py:644-653` ("--camera theta is only for --kind video360") **[read]**.
* 단계: 문장은 이 PR, Phase 3·9 코드는 V1 후속 2, site.yaml 구조는 M1a, 조합 행은 M3-b·M4, FrameSetRecord 번호는 M5.

**P10-33.** "일정 간격 (기본 0.5 s)" 과 "가장 선명한 한 장" 은 PO 문구이고, 아래 ①–⑫ 의 세부는 기본값이다 (PO 확인 Q18–Q24, Q45, Q48, Q50).
* frozen 줄. Phase 3 의 "frame 추출 → blur / 중복 선별" (`docs/PHASE3_CONTRACT.md:29-30`, `:353-354`) 과
  `extraction`·`selection` (`:396-397`) 은 kind video 영상 파일에서 아래 방식으로 개정되고, Phase 3 §17.9 가 표시한다. 360 의 `:367` 과 "지우지
  않음, 빠진 프레임도 기록" (`:360`, `:403`) 은 그대로 성립한다 **[read]**. Phase 9 의 "파일이면 `--fps` 를 항상 명시, 기본 2.0"
  (`docs/PHASE9_CONTRACT.md:1246-1251`) 과 D16 의 "selection 60/6" (`docs/PHASE9_CONTRACT.md:2105-2106`) 은 Phase 9 §12.8
  이 표시한다. 이 문서의 §6.18 은 아래 **레코드 버전** 으로 읽는다.
  ① 범위 (Q19): `kind=video` 이고 SOURCE 가 영상 파일인 경우다 (Phase 3 `build_frameset`·`ingest video frameset`·e2e
    `Phase3Inputs`, `visual run --kind video`). video360 영상 파일, 디렉터리 SOURCE, image360_set 은 지금 규칙 (blur 60·dHash 6)
    이다.
  ② 후보 (Q48 (a)): 창 안의 모든 디코드 프레임이다 (fps 필터 없음, `-fps_mode passthrough`). 지금의 2 fps 추출에서는 0.5 s 창에 후보가 하나뿐이라 아무것도 고르지
    않는다 **[ran]** (`probe_select` A: 24 창에 24 장, 창당 최대 1).
  ③ ffmpeg 판 (Q45): minegs 의 ffmpeg 옵션에는 지금 최소 판이 없다 (`docs/PHASE9_CONTRACT.md:313` W18) **[read]**. `-fps_mode` 는
    FFmpeg 5.1 에서 들어왔고, 실행 기준 WSL2 Ubuntu 22.04 (`docs/GATES.md:286`) 의 apt ffmpeg 는 4.4 계열이다 **[inferred]** (이 저장소에서
    확인하지 않음). 로컬 ffmpeg 6.1.1 의 도움말은 `-vsync` 를 "deprecated, use -fps_mode" 로 적는다 **[ran]**. CI `visual-real` 은
    ubuntu-24.04 다 (`.github/workflows/ci.yml:468`) **[read]**. 기본값 (PO 확인 Q45): ffmpeg 가 PATH 에 없으면 지금처럼
    `MissingDependencyError` (exit 4) 다 (frozen `docs/PHASE3_CONTRACT.md:638`, `docs/PHASE9_CONTRACT.md:1480` V-T30)
    **[read]**. 판 검사는 ffmpeg 가 있을 때만이고, `ffmpeg -version` 첫 줄 (Phase 9 §5.9 의 probe) 의 판이 5.1 미만이거나 그 줄에서 판을 읽지 못하면 kind
    video 영상 파일은 exit 2 다 (메시지에 판과 요구). M1a·M6 의 runbook 에 "WSL2 의 ffmpeg ≥ 5.1" 을 적는다. 판 검사는 Phase 3 가 ffmpeg 를 직접 부를
    때만이다. 대체 추출 (seam `Extractor`, `minegs/ingest/video/build.py:62`; `copy_extractor` `:121-138`) 은 경로만 돌려주고
    `real_execution false` 로 기록된다 **[read]**. 대체 추출에는 판 검사가 없다. 창 방식은 대체 추출의 프레임에 seam 의 settings 키 `synthetic_fps` (대체
    추출만 읽는 키) 의 간격으로 합성 pts 를 주고, `real_execution false` 로 기록한다. 대체 추출인데 `synthetic_fps` 가 없으면 exit 2 다 (fail closed).
    stand-in `tests/visual_fakes.py:808-824` 가 그 키를 준다 (S6 의 이름 있는 변경, 지금의 `fps=2.0` 자리). seam 의 꼴은 그대로다.
    `visual run` 은 대체 추출을 받은 kind video 영상 파일에 `synthetic_fps` 2.0 (지금의 `DEFAULT_FPS`) 을 넘긴다 (기본값, PO 확인 Q45;
    지금은 `_phase3_frameset` (`minegs/visual/run.py:613-627`, RD25) 이 그 자리에 `fps=req.fps` 를 넘김 **[read]**). 그래서 대체 추출로
    kind video 영상 파일을 돌리는 `build_visual_run` (`tests/visual_fakes.py:1766-1772`) 과 V-T51 의 자식
    (`tests/test_visual_run_tools.py:513-515`) 은 바뀌지 않는다 **[inferred]**.
  ④ 창 i 는 [t₀+iΔ, t₀+(i+1)Δ) 이고 t₀ 는 첫 디코드 프레임의 pts 다. stream time_base 의 정수 pts 로 계산한다 (반올림된 pts_time 이 아님). 마지막 창은
    짧아도 창이다.
  ⑤ PO 의 "가장 선명한 한 장" 은 지금 `blur_score` (Laplacian 분산, `minegs/ingest/video/dedup_blur.py:20-24` **[read]**) 가 가장 큰 한
    장이고, 같으면 이른 pts 다 (Q50).
  ⑥ blur 하한과 dHash 중복 제거는 없다 (Q20). 끈 임계값은 AD-24 관례로 기록하고 (`hamming_threshold −1`, `blur_threshold 0.0`) `method` 필드가
    뜻을 정한다 (Q22).
  ⑦ 디코드 프레임이 없는 창은 채우지 않고 번호를 기록한다 (거부 아님). `max_frames` 는 지금 뜻 (앞에서부터 N 장) 이다.
  ⑧ 모든 디코드 프레임이 결정 행 (pts·창·blur·keep·사유) 이 되고, 디스크에는 창마다 한 장만 쓴다 (Q21).
  ⑨ kind video 파일에 `--fps`·`--blur`·`--hamming` 을 주면 exit 2 다 (Phase 3 CLI·library, visual run; Q18). 옛 임계값 방식을 남기는
    `--select` 는 두지 않는다 (Q24). `--interval-s` (기본 0.5) 는 Phase 3 CLI 의 편의 옵션이고 visual run 은 기본값을 받는다 (D16 의 꼴). Phase 10
    의 3차 자료는 M1a·M6 의 runbook 이 `--interval-s` 없이 0.5 s 로 처리한다 (Q24). 런처 L2 는 kind video 영상 파일에 `--fps` 를 붙이지 않고 fps
    입력란을 보이지 않는다 (Q18). Phase 9 V3 가 merge 순서와 무관하게 이렇게 만든다 (Q41, 아래 **단계 PR** 의 1‴).
  ⑩ Δ = 0.5 s 는 PO 상수다 (합격선이 아닌 처리 상수, AD-31 의 분류; 합성 근거를 주장하지 않음). 지금의 기본 추출 2.0 fps 와 같은 간격이다
    (`minegs/ingest/video/frames.py:15`) **[read]**. 현장 자료로 바꾸지 않는다.
  ⑪ FrameSetRecord 1.1: `SelectionRecord.method`·`interval_s`·`windows`·`empty_windows`·`max_gap_s`,
    `FrameDecision.pts`·`window`, `ExtractionRecord.mode`·`decoded_frames`·`time_base`. MIGRATIONS 1.0→1.1 (method
    threshold, mode fixed_rate). migration 이 없으면 옛 WORKDIR 이 differs 가 아니라 damaged 로 분류된다
    (`minegs/core/config.py:93-98`, `minegs/visual/run.py:464-469`) **[read]**. `FrameDecision.phash` 는 창 방식에서도 모든 디코드
    프레임에 계산해 기록하고 선택에 쓰지 않는다 (스키마 그대로, `minegs/ingest/video/models.py:88`; 기본값, PO 확인 Q21). 그 비용은 따로 재지 않았다. dHash 는 회색
    영상을 9×8 로 줄여 비교하므로 (`minegs/ingest/video/dedup_blur.py:27-33`) **[read]** 프레임당 Laplacian 분산보다 작고 같은 자릿수일 것이다
    **[inferred]**.
  ⑫ 재개: 이 개정 앞의 `--kind video` 파일 WORKDIR 은 frameset 단계가 differs (exit 2, 지우지 않음) 이고, video360·디렉터리 WORKDIR 은 done
    그대로다.
* 코드 (V1 후속 1). `minegs/ingest/video/` (frames: 모든 프레임 디코드를 더하고 `extract_command` 는 그대로; dedup_blur: 창 선택기를 더하고
  `blur_score`·`dhash` 는 그대로; build·models: kind·SOURCE 별 기본을 내는 Phase 3 resolver 하나와 레코드 1.1),
  `minegs/cli/ingest.py`, `minegs/e2e/`, `minegs/visual/run.py`, `minegs/cli/visual.py` (도움말만). e2e `Phase3Inputs` 는
  지금 `blur_threshold 60.0`·`hamming_threshold 6` 을 언제나 넘기므로 (`minegs/e2e/models.py:129-130`) **[read]** 기본을 None 으로
  바꿔야 ⑨ 에 걸리지 않고, 지문에 `interval_s` 를 넣는다 (Q23). `docs/ROADMAP.md:1219` 의 visual fail-closed 행 보강도 V1 후속 1 이 한다. 줄 목록은
  §14.1.
* 테스트. 새 것: `tests/test_phase3_interval_select.py` (창마다 최대, 동점, 30000/1001 fps 스트림 (time_base 1/30000, 프레임 길이 1001) 의
  반열림 경계, 0 이 아닌 시작, 빈 창, max_frames, blur 60 아래인 고른 장, 왕복, 1.0 migration, `check_frameset` 의 재도출; 변이 다섯이 각각 실패),
  `tests/test_visual_real.py` 의 새 함수 (실제 ffmpeg: 아는 선명한 프레임, 흐린 구간에서 빈 창 없음, timestamp 구멍은 빈 창, 1080p·4K 프레임당 시간),
  `tests/test_visual_run.py` 의 새 함수 (kind video 파일 + `--fps` 는 exit 2·WORKDIR 없음, 옛 frame set 은 differs,
  video360·image_set 은 done). 이름 있는 변경: S6 의 V1 후속 1 몫. 그 가운데 `tests/test_visual_run.py:373-377` 은
  `Case(tmp_path, "video")` (파일 SOURCE) 에서 `--fps` 의 유한성을 단언하고, 그 검사는 지금 `minegs/visual/run.py:281-288` 에 있다
  **[read]**. ⑨ 의 거부를 그 앞에 두면 이 단언이 깨지므로 Case 를 `"video360"` 으로 옮겨 같은 뜻을 단언한다. 지킴: V-T50 (`tests/test_visual_real.py`;
  L·τ·τ_rot 그대로, video 의 새 숫자는 Phase 9 §12), `tests/test_phase3_gate.py:98-106`, `:462-470`, `:513-535`, `:1224-1230`,
  `:1336-1342` (모두 video360·image_set 의 명시 또는 기본 임계값; 여기서 실패하면 범위가 샌 것이고 S6 STOP),
  `tests/test_phase3_crop_rig.py:108-115`, `tests/phase4_scene.py:91-97`, `tests/video_survey.py`,
  `tests/test_train_ingest_viz.py:343-349`, `tests/test_visual_trainer_input.py:143`,
  `tests/test_visual_run.py:743-760`, `tests/test_visual_run_tools.py:221` (V-T30: ffmpeg 가 PATH 에 없으면 exit 4 그대로, ③),
  CI smoke `.github/workflows/ci.yml:182-249`, `:371-420` **[read]**.
* 단계: 문장은 이 PR, 코드는 V1 후속 1, 런처 줄은 Phase 9 V3 (merge 순서와 무관, ⑨ 와 아래 **단계 PR** 의 1‴), FrameSetRecord 번호는 M5.

**P10-34.** 감사의 설계는 §13.7 이고 모두 기본값이다 (PO 확인 Q25–Q32).
* frozen 줄. §1.5 M3 행의 "M3 에는 §14.1 개정이 없다" (`:190`) 는 이 개정부터 맞지 않는다 (M3-a·M3-b 몫, §14.1). AD-18 (`:1217-1249`) 과
  §6.14 `geometry_source` (`:2001-2002`) 에는 M3-b 가 `depth_renderer {name, version}` 을 더하고 섞인 깊이 렌더러를 거부한다 (Q28). AD-22
  (`:1322`) 와 TH31 (`:1594`) 의 ED 깊이는 그대로이고 전환 개정이 정한다 (Q29). §13.3 S5 (`:3029`) 와 S7 (`:3031`) 의 이 개정 몫은 아래 STOP 표에
  있다.
* 감사는 진단이고 claim 을 내지 않으며 깊이 방식을 바꾸지 않는다. 같은 minegs gsplat checkpoint·같은 view 에서 ED
  (`minegs/eval/surface/render.py:136`, `:183`) 와 중앙 깊이를 비교한다 (§13.7).
* 순서 (Q26). PO 문구는 "M3 전에" 감사를 넣고 "그 결과로" M3 표면 편차의 깊이를 정하라고 한다. 3차 자료 전에는 metric minegs 모델과 독립 기준이 없어서 현장 감사 (AC-14
  (b)) 는 M3-b 뒤에야 돈다 **[inferred]**. 기본값: 감사 코드는 M3 단계의 첫 PR M3-a 이고, 합성 GPU 감사 AC-14 (a) 의 레코드는 M3-b merge 전에 §12 에
  있으며, M3-b 는 frozen 대로 ED 로 표면 편차를 구현하고 `depth_renderer` 를 기록한다. 깊이를 바꾸기로 정하면 별도 개정이 M3-b 의 깊이를 바꾼다. 대안 (a′) 은 Q26 의
  행에 있다.
* 판독 (Q27) 은 §13.7 의 "판독" 이다. 깊이를 바꾸면 별도 계약 개정이 §13.7 끝 목록을 함께 고친다.
* 코드. M3-a: `minegs/eval/surface/depth_audit.py` (새), `minegs/cli/eval_cmd.py` 의 `eval depth-audit`,
  `docs/PHASE10_ACCEPTANCE.md` 의 AC-14 runbook. M3-b: `depth_renderer` 기록과 섞임 거부. P10-34 는 `GsplatDepthRenderer` 와
  `known_renderer_names` (`minegs/eval/surface/render.py:87-196`, `:272-280`) 를 고치지 않는다. `render_depths` 의 저장 step
  opt-in 은 P10-35 (RD26) 다. V1 후속의 몫은 없다: V1 은 깊이 경로를 바꾸지 않았다
  (`git diff --stat 7eb283b aff7e5f -- minegs/eval minegs/train` 이
  `minegs/eval/geometry/evaluate.py`·`minegs/eval/register/run.py` 만 보인다) **[ran]**.
* 테스트. 새 것: P10-T130–P10-T135 (M3-a, CPU), P10-T140 (M3-b). 이름 있는 변경은 없다 (M3 는 등록된 renderer 를 더하지 않는다). 지킴:
  `tests/test_depth_render.py`, `tests/test_section_volume.py`, `tests/test_phase5_compose.py`,
  `tests/test_change_pair_g1.py`, `tests/test_change_pair_record.py`, `tests/test_change_pair_cli.py`,
  `tests/test_change_pair_negative.py`.
* 단계: 문장은 이 PR, 감사 코드와 CPU 테스트는 M3-a, GPU 실행은 AC-14 (PO), 전환은 나중 계약 개정 (AC-14 (b) 레코드 뒤, G2 전). Phase 7·Phase 4 에는 개정할
  문장이 아직 없어 이 PR 은 표시 소절을 넣지 않는다 (Q31).

**P10-35.** 결정 문구는 "같은 profile" 과 "15,000 과 30,000 체크포인트를 모두" 다. 아래 세부는 기본값이다 (PO 확인 Q33–Q40).
* 읽기 (Q33). minegs 로 학습하는 모든 센서와 조합 (Matterport E57, Theta, iPhone, 360+휴대폰) 을 같은 profile 하나로 30,000 steps 학습한 run
  하나씩에서, 그 run 의 15,000 checkpoint (파일 step 14999) 와 30,000 checkpoint (29999, 최종) 를 M3-b·M4 표에 모두 낸다. 15,000 steps 로 따로
  학습한 run 은 이 뜻이 아니다. 학습률이 max_steps 에 맞춰 줄고 (`gsplat:examples/simple_trainer.py:558-563`) MCMC 정제가 25,000 까지 가기 때문이다
  (`gsplat:gsplat/strategy/mcmc.py:52`) **[read]**. steps (15000, 30000) 는 계약 상수이고 CLI 옵션이 없다. 주 열은 없고 step 마다 status 를
  따로 낸다 (Q37). 외부 자료 (K2 점군, K2 3DGS, reference cloud) 는 `step null` 이다.
* 같은 profile (Q34). run.json `profile` 의 canonical JSON sha 와 backend 버전이 같아야 한다 (`minegs/train/runner/base.py:420`).
  대상은 `run` 핀이 있는 모든 센서·조합이고 M3-b 와 M4 둘 다다. P10-15 (§13.2, 이름, M4 만) 보다 엄격하고 거부를 더할 뿐이다. 이름이 같고 내용이 다른 YAML 도 막는다.
  `load_profile` 은 YAML 경로를 builtin 이름보다 먼저 받는다 (`minegs/train/profiles/__init__.py:40-47`) **[read]**. 이름은 `heavy-base`
  이고 3차 자료 전에 고정한다. 추가 요구: `max_steps 30000`, `save_steps`·`ply_steps` ⊇ {15000, 30000}, `save_ply true`, run 에 ckpt
  14999·29999 와 PLY 14999·29999. K2 3DGS 면제 (P10-9 (b)) 는 그대로다. CLI 기본 profile 은 light 라서 (`minegs/cli/train.py:31`)
  **[read]** M3-b·M4 가 거부하고, AC-13 이 `--profile` 을 요구한다.
* 레코드 (Q38). §6.14 에 `steps`, `training {profile_name, profile_sha256, backend_version}`, `by_step {"15000", "30000"}`
  (그 아래 status·status_reasons·domain·sections·surface·coverage·repeat_pairs), step 별
  `geometry_source {step, checkpoint {file, sha256, file_step}, surface_id, depth_renderer}` 를 둔다.
  check_tags·tape·registration·binding 은 센서마다 한 번이다. csv 는 long 형식에 `step` 열, md 는 `15,000 | 30,000` 열이다. §6.17 은
  models[] 를 (센서, step) 으로, masks·status 를 step 별로 두고, grid 이름은 `grid/<photo_index>_<step>.png` 다. §6.1 에서
  `geometry: minegs_surface` 인 센서·조합은 `surface` 대신 `surfaces {"15000", "30000"}` 를 핀한다.
* 15,000 표면 (Q36). `render_depths` 에 키워드 전용 `checkpoint_step` (run.json `checkpoints` 의 저장 step 만), DepthManifest 1.1 의
  `checkpoint.selection`, 기본 `verify_depth_manifest(..., allow_recorded_step=False)` 를 둔다. 기존
  `eval render-depth`·`eval surface-depth`·Phase 7 rederive·geometry claim 경로는 opt-in 하지 않으므로, "최종 checkpoint 가 아닌
  manifest" 의 거부 (`docs/ROADMAP.md:1100`; `minegs/eval/surface/models.py:353-372` 의 `_verify_checkpoint_identity`) 와 그
  테스트는 그대로다 **[read]**. Phase 10 의 새 명령 `minegs site surfaces SITE.yaml --sensor ID --out-root DIR` (GPU; 두 step 의 depth
  를 렌더·융합해 surface 둘을 씀; 깊이 방식은 P10-34 를 따름) 만 opt-in 한다.
* 코드. M1a: heavy 계열 YAML 넷 (`minegs/train/profiles/heavy*.yaml`) 에 같은 `ply_steps: [15000, 30000]` (지금 PLY 는 6999·29999
  만 **[ran]** (`steps_argv`)), `minegs/site/load.py` 의 `artifacts.surfaces`. M3-a: `minegs/eval/surface/` 의 저장 step
  opt-in (rederive 는 엄격 그대로). M3-b: `site surfaces`, compare-sensors 의 `by_step`·canonical profile. M4: compare-views
  가 PLY 14999·29999 를 고르고 15,000 PLY 의 vertex 수를 `stats/train_step14999_rank0.json` 의 num_GS 와 비교한다.
  `tests/fake_upstream/simple_trainer.py:275-286` 은 마지막 step 만 쓰므로 **[read]** G1 은 합성 run 디렉터리로 만들고 이 fixture 는 고치지
  않는다. AD-6 (`docs/PHASE4_CONTRACT.md:358-375`) 은 ply_steps 를 고정하지 않으므로 Phase 4 표시 소절을 두지 않는다 (Q40). 줄 목록은 §14.1.
* 테스트. 새 것: P10-T128·P10-T129 (M1a), P10-T136 (M3-a), P10-T137–P10-T139 (M3-b), P10-T144 (M4), P10-T147 (공통). 이름 있는
  변경은 없다. 지킴: `tests/test_phase4_trainer.py:120-147` (네 heavy profile 은 두 request 만 다름; 그래서 네 YAML 에 같은 값),
  `:166-196`, `:198-226`, `tests/test_depth_render.py:458-480` (이른 checkpoint 의 manifest 거부),
  `tests/test_visual_profiles.py:97-101` (시각용 ply_steps) **[read]**. Phase 9 의 시각용 profile
  (`docs/PHASE9_CONTRACT.md:1101-1124`) 은 바뀌지 않는다 (명시적 비변경).
* 단계: 문장은 이 PR, profile YAML·SiteRecord 는 M1a (PO 가 M1a 전에 Matterport 를 학습하면 작은 별도 PR, Q39), 저장 step 경로는 M3-a,
  surfaces·compare-sensors 는 M3-b, compare-views 는 M4, AC-13 은 M1a runbook·M6.

**추가 negative test (planned).** §9 (`:2307-2443`) 의 번호를 잇는다 (마지막 P10-T124, `:2442`). 번호는 단계 순서 (M1a → M3-a → M3-b → M4 →
공통) 이고, §9 머리의 규칙 (기대 종료 코드, traceback 없음, "규칙을 끄면" 의 변이에서 실패) 이 그대로 적용된다. 표는 계획이고 각 단계 PR 이 쓴다. P10-T2 (`:2320`),
P10-T7 (`:2325`), P10-T18 (`:2336`), P10-T106 (`:2424`) 은 번호 그대로이고 읽기는 위 문단에 있다. V1 후속 1 이 Phase 3 는 T39, Phase 9 는
V-T64 부터 매기고 (마지막은 T38 `docs/PHASE3_CONTRACT.md:907` 과 V-T63) **[read]**, V1 후속 2 는 V1 후속 1 의 마지막 번호 다음부터 매긴다 (단계 순서는
기본값, PO 확인 Q41).

| id | 단계 | 결정 | 테스트 | 규칙을 끄면 |
|---|---|---|---|---|
| P10-T125 | M1a | TH10 | crop view 하나에 균일 회전 0.45° 는 통과 (`rot_disagreement_deg.max` ≈ 0.45), 0.55° 는 exit 2 `rig_inconsistent`, 메시지에 잰 최댓값과 0.5 | 한계를 넓히거나 회전 검사를 빼면 0.55° 가 exit 0 |
| P10-T126 | M1a | TH10 | (Q49 (a)) TH8 과 TH10 이 함께 실패하는 stand-in SfM: exit 2 메시지 하나가 TH7–TH10 의 잰 값과 한계를 모두 적음. (Q51 (a)) 통과하는 stand-in SfM 에서도 잰 값의 한 줄이 나오고, 0 검출 입력에서도 그 한 줄이 나옴 | 첫 실패에서 멈추면 TH10 값이 없어 실패; 판정을 검출 처리 뒤로 옮기면 0 검출 입력에서 그 한 줄이 없어 실패 |
| P10-T127 | M1a (kind combined 의 반은 M1a·V1 후속 2 가운데 나중) | P10-32 | SiteRecord `combined`: components 가 sensors 안의 theta360 하나·iphone 하나가 아니거나, id 가 두 목록에서 겹치거나, role 이 measured 가 아니면 exit 2. `tags triangulate --sfm` 에 kind `combined` frame set 을 주면 exit 2 (M3-b 가 P10-T143 으로 바꾸는 이름 있는 변경). 이 kind combined 의 반은 M1a 와 V1 후속 2 가운데 나중에 merge 되는 PR 이 넣는다 (그 전에는 kind combined 가 로드되지 않아 exit 2 가 규칙 없이도 나온다. kind 는 `minegs/ingest/video/models.py:49` 의 셋이고 검증 실패는 `ContractError` 다, `minegs/core/config.py:128-129` **[read]**) | 구조 검사나 kind 검사를 빼면 exit 0 |
| P10-T128 | M1a | P10-35 | SiteRecord `artifacts.surfaces`: `geometry: minegs_surface` 인 센서·조합은 `"15000"`·`"30000"` 두 키가 모두 있어야 하고, 다른 키나 단수 `surface` 는 exit 2 | 키 하나만 요구하면 실패 |
| P10-T129 | M1a | P10-35 | heavy 계열 profile 넷: `max_steps 30000`, `save_steps`·`ply_steps` ⊇ {15000, 30000}, `save_ply true`; argv 에 `--ply_steps 15000 30000` (`tests/test_phase4_trainer.py` 의 새 테스트) | YAML 하나에서 `ply_steps` 를 빼면 실패 |
| P10-T130 | M3-a | P10-34 | CPU 기준 합성기가 gsplat 1.5.3 규칙을 따름 (손으로 계산한 3-Gaussian 광선) | 포함 중단, 0.99 clamp, 1/255 의 `>=` 변이가 각각 실패 |
| P10-T131 | M3-a | P10-34 | 중앙 깊이 규칙: Gaussian k 뒤 T 가 정확히 0.5 면 k 의 깊이, alpha < 0.5 픽셀은 NaN, 단일 Gaussian alpha ≥ 0.5 는 그 깊이 | `T_before >= 0.5` 변이가 실패 |
| P10-T132 | M3-a | P10-34 | 합성 장면 A, B, B′, C, D (고정 seed) 가 §13.7 의 기대값 | 중앙 깊이를 ED 로 바꾸면 B 에서 실패 |
| P10-T133 | M3-a | P10-34 | DepthAuditRecord: write-once, 입력 sha 결속 (checkpoint, dataset_hash, reference cloud), claim 없음; 두 번째 실행 exit 2; reference 가 TLS_GLOBAL 이 아니면 exit 2 | 결속을 빼면 바뀐 입력에서 exit 0 |
| P10-T134 | M3-a | P10-34 | 감사의 중앙 깊이 경로로 쓴 depth 디렉터리는 surface 로 승격되지 않음 (`build_depth_surface` 가 모르는 renderer 이름을 거부, `minegs/eval/surface/models.py:401-408`) | 감사 이름을 `known_renderer_names` 에 넣으면 실패 |
| P10-T135 | M3-a | P10-34 | 감사는 `render_depths` 가 거부하는 run 을 모두 거부 (단위 아닌 T_local_from_internal, 렌더 결정 옵션, pin 되지 않은 backend, checkpoint 의 pose_adjust) | 검사 하나를 빼면 실패 |
| P10-T136 | M3-a | P10-35 | `render_depths(checkpoint_step=15000)` 는 selection `recorded_step`, file step 14999; `verify_depth_manifest` 는 기본으로 거부하고 opt-in 에서만 받음; run.checkpoints 에 없는 파일·blob step 불일치는 opt-in 에서도 거부; `eval render-depth`·`eval surface-depth`·Phase 7 rederive 는 비최종 manifest 를 그대로 거부 | 기본을 opt-in 으로 바꾸면 실패 |
| P10-T137 | M3-b | P10-35 | 같은 profile 이름에 canonical JSON 이 다른 두 센서는 exit 2; light run 은 exit 2; Matterport run 도 검사 대상 | 이름만 비교하면 exit 0 |
| P10-T138 | M3-b | P10-35 | `surfaces.15000` 에 29999 checkpoint 의 surface 를 핀하면 exit 2 | step 결속을 빼면 exit 0 |
| P10-T139 | M3-b | P10-35 | `by_step` 두 블록; K2 점군은 `step null` 이고 own_domain 이 두 step 에서 같음; 한 센서가 15,000 에서만 구멍이면 15,000 undecidable·30,000 comparable 이 따로 남음; 순위 문구 없음 | status 를 하나로 합치면 실패 |
| P10-T140 | M3-b | P10-34 | `geometry_source.depth_renderer {name, version}` 를 기록; minegs run 센서들의 depth renderer 가 다르면 exit 2 | 섞임 검사를 빼면 exit 0 |
| P10-T141 | M3-b | P10-32 | 조합 행은 `combined []` 에만 있고 `sensors []` 에 없음; 10 m 구멍이 있는 조합 행이 공통 영역을 줄이지 않음; md 에 "360+휴대폰" 구획; 순위 문구 없음 | 조합 행을 공통 영역 계산에 넣으면 실패 |
| P10-T142 | M3-b | P10-32 | 조합 행 결속: part 원본 digest 가 component 센서 frame set 의 원본과 다르면 exit 2; 다른 정합의 dataset 이면 거부 (AD-11) | digest 비교를 빼면 exit 0 |
| P10-T143 | M3-b | P10-32 | combined frame set 의 `tags triangulate --sfm`: TH7 은 crop camera 에만 (휴대폰 K 는 검사 안 함), TH2 의 중심 정체는 part 별, TH8–TH10 은 crop 에만 | 휴대폰 camera 에 TH7 을 걸면 합성 combined 가 거부되어 실패 |
| P10-T144 | M4 | P10-35 | 15,000 PLY 가 없으면 exit 2 가 step 15000 을 짚음; 15,000 PLY 의 Gaussian 수 ≠ `stats/train_step14999_rank0.json` 의 num_GS 면 exit 2; K2 3DGS 는 한 번 렌더하고 두 step 에 같은 rgb_sha256; models[] 는 (센서, step) | vertex 수 비교를 빼면 exit 0 |
| P10-T145 | M4 | P10-32 | 조합 frame set 의 사진을 검사 사진으로 쓰면 세트 거부 (AD-21) | combined frame set 을 걷지 않으면 exit 0 |
| P10-T146 | M4 | P10-32 | 조합 행이 component 의 `same_device_as` 를 물려받음 | 상속을 빼면 주석이 없어 실패 |
| P10-T147 | 공통 (M3-b·M4) | P10-35 | `compare-sensors`·`compare-views` 의 `--help` 에 step 옵션이 없음; 두 step 을 언제나 냄 | step 옵션을 더하면 실패 |

P10-T120 (`:2438`) 의 순위 문구 검사는 새 명령 `eval depth-audit` (M3-a) 와 `site surfaces` (M3-b) 의 모든 출력에도 건다 (frozen M1a 행 `:187`
의 "단계 PR 마다 자기 명령에 P10-T120 을 건다").

**추가 ACCEPTANCE 항목.** §10.4 (`:2616-2692`) 의 AC-11 (`:2687`) 다음 번호다. `docs/PHASE10_ACCEPTANCE.md` 에는 AC-12·AC-13·AC-15 를
M1a 와 M6 (Q41), AC-14 를 M3-a, AC-16 을 V1 후속 2 와 M6 (Q41) 이 옮긴다. PO 문구 "실데이터·좌표를 commit 하지 않는다" 가 ACCEPTANCE 기록에도 적용된다.
* **AC-12** (P10-31; M1a runbook, M6 (Q41) 체크리스트; 기본값, PO 확인 Q1) 인쇄 기록: 판마다 인쇄 원본, 종이 위 흰 여백 (칸), 폼보드 흰 테두리 (mm), 붙인 방향,
  자로 잰 검은 테두리 한 변 (mm) 을 적고, 잰 변은 site.yaml `tags.side_m`·`side_m_by_id` (m, `:1655-1656`) 에 적는다. 한 촬영 안에서 family 를 섞지
  않는다. 2차의 41h12 판은 3차 전에 뗀다.
* **AC-13** (P10-35; M1a runbook, M6 (Q41)) 모든 센서와 조합을 같은 profile (기본값 `heavy-base`, PO 확인 Q34) 로 `--profile` 을 명시해
  학습한다. CLI 기본 light 는 7,000 steps 라 (`minegs/cli/train.py:31`, `minegs/train/profiles/light.yaml:10`) **[read]**
  M3-b·M4 가 거부한다. run 마다 ckpt 14999·29999 와 PLY 14999·29999 가 있는지 본다. 30,000 steps 의 시간과 GPU 메모리는 잰 값을 H1 에 사실로만 적는다.
* **AC-14** (P10-34; M3-a runbook; 기본값, PO 확인 Q30·Q32) H-depth: GPU 감사 실행 (PO 데스크톱, 또는 PO 가 따로 승인한 RunPod). (a)
  synthetic_staging 모델, (b) 3차 run 의 15,000·30,000 checkpoint. 자기 검사를 먼저 보고 모든 view 를 쓴다 (§13.7). 실데이터 레코드와 깊이 맵은 commit
  하지 않고, 사실만 §12 에 적는다.
* **AC-15** (TH10; M1a runbook, M6 (Q41); 범위는 기본값, PO 확인 Q5) H1 의 TH10 재측정: 1·2차 360 스틸을 위 "TH10" 문단의 경로로 돌려 TH7–TH10 의
  값이나 exit 2 메시지를 적는다. minegs 밖 값 (0.4°, 0.79°; minegs 밖 값, 이 저장소에서 확인 불가) 은 다른 설정의 값으로 옆에 적는다.
* **AC-16** (P10-32; V1 후속 2 문서, M6 (Q41); 기본값, PO 확인 Q15) iPhone 4K 원본에 `ffprobe -show_entries format_tags` 를 돌려 35 mm
  환산 key 의 tag 줄만 H1 에 적는다 (파일은 commit 하지 않는다).

**레코드 버전.** 번호는 merge 순서대로 하나씩 올린다 (기본값, PO 확인 Q17). 각 migration 은 no-op 이고 `schema_version` 기본값도 함께 올린다. 불일치는
`minegs/core/config.py:85-98` 이 거부한다 **[read]**.

| 레코드 | 지금 | 바뀜 | 단계 |
|---|---|---|---|
| FrameSetRecord | 1.0 (`minegs/ingest/video/models.py:148`), MIGRATIONS 없음 | 1.1 = P10-33, 1.2 = P10-32 (`parts[2]`, `camera_metadata`), 1.3 = M5 (`image360_set`, `stills`). §6.18·§1.5·AD-24·§10.3 의 M5 "1.1" (§14.1 RD8) 은 M5 가 쓸 그때의 다음 번호 (기본 1.3) 로 읽는다 | V1 후속 1, V1 후속 2, M5 |
| SfmRecord | 1.0 (`minegs/ingest/video/sfm/models.py:69`) | 1.1: 모든 kind 의 `focal_diagnostics[]` (선택 필드), combined 의 options | V1 후속 2 |
| VisualRunRecord | 1.0 (`minegs/visual/records.py:388`) | 1.1: `source.parts[2]` (combined). P10-33 은 이 레코드를 바꾸지 않는다 | V1 후속 2 |
| SurfaceRecord | 1.0 (`minegs/eval/surface/models.py:60`) | 1.1: 선택 필드 `checkpoint {file, sha256, step, selection}`, 기본 None (손으로 만드는 `tests/test_surface.py:352`, `tests/test_section_volume.py:1077` 이 그대로 돈다 **[read]**) | M3-a |
| DepthManifest | 1.0 (`minegs/eval/surface/models.py:229`) | 1.1: `checkpoint.selection` = final 또는 recorded_step (migration: final) | M3-a |
| DepthAuditRecord | 없음 | 1.0 (새, §13.7) | M3-a |
| SiteRecord | 계약만 (§6.1) | 1.0 을 개정한 꼴로 M1a 가 처음 구현: `combined []`, `artifacts.surfaces` | M1a |
| TagSetRecord | 계약만 (§6.4) | 1.0 의 `rot_disagreement_deg` 에 식, 쌍별 최대 진단 | M1a |
| SensorComparisonRecord, ViewComparisonRecord | 계약만 (§6.14, §6.17) | 1.0 을 개정한 꼴: `steps`, `training`, `by_step`, `combined []`, `depth_renderer` | M3-b, M4 |

**단계 PR.** PO 문구는 구현을 "V1 후속, M1a, M3" 에 나누라고 한다. 아래 표의 M4 (P10-35 의 step 별 렌더, P10-32 의 조합 행), M5 (FrameSetRecord 번호),
M6 (체크리스트), Phase 9 V3 (P10-33 의 런처 줄) 몫은 그 목록 밖이라 기본값이다 (PO 확인 Q41). 브랜치 이름은 frozen 규칙 (`:179-180`) 을 따른 기본값이고 (PO 확인
Q46), M3 를 PR 둘로 나누는 것도 기본값이다 (PO 확인 Q26). 지시서 (2026-12-20, 저장소 파일 아님) §1 의 권장 순서 "#38 → #39 → 실데이터 개정 PR → M1a → M3·M4"
와 맞는다 **[read]** (그 판 §1).

| 순서 | PR (브랜치) | 내용 | 선행 |
|---|---|---|---|
| 0 | 이 PR `claude/contract-realdata` (문서만, PO 문구의 이름) | §13.6, §13.7, §12.7·§14.1·§14.3 의 2026-12-20 행, §14.4, Phase 3 §17.9, Phase 9 §12.8, ARCHITECTURE §14 항목 | V1 merge (`aff7e5f`) |
| 1 | V1 후속 1 `claude/phase10-v1fu-select` | P10-33 전부 (Phase 3·e2e·visual run), FrameSetRecord 1.1, ffmpeg 판 처리 (Q45), `docs/ROADMAP.md:1219` 행 보강, Phase 3 §17·Phase 9 §12 의 구현 기록 | 0 |
| 1′ | M1a `claude/phase10-m1a` (1 과 병행 가능) | 원래 M1a (`:187`), P10-31 의 메시지와 `site tag-sheet` 의 notes (Q4), TH10 의 식·메시지·G1 기록, SiteRecord 의 `combined` 구조·`surfaces`, triangulate 의 kind `combined` 거부 (Q47), heavy YAML 의 `ply_steps`, runbook AC-12·AC-13·AC-15 | 0 |
| 1″ | M1b `claude/phase10-m1b` (frozen §1.5 `:188`, 바뀌지 않음) | 원래 M1b. P10-31 의 family 규칙은 M1a 의 detect 를 그대로 쓴다 | 1′ |
| 1‴ | Phase 9 V3 (Phase 9 의 단계) | RD20 의 런처 줄 (`--kind video` 영상 파일에 `--fps` 를 붙이지 않음), combined 를 받지 않음 (RD23). Phase 9 V3 는 이 PR 뒤 언제 merge 되든 RD20 대로 만든다 (기본값, PO 확인 Q41). V1 후속 1 은 런처를 고치지 않는다. V1 후속 1 앞에서는 `visual run` 이 `--fps` 없는 영상 파일에 기본 2.0 을 넘기므로 (`minegs/visual/run.py:289`) **[read]** 어느 순서에서도 런처 줄이 돈다 **[inferred]** | 0 |
| 2 | V1 후속 2 `claude/phase10-v1fu-combined` | 먼저 COLMAP 4.0.4 probe (S10). 통과하면 P10-32 의 Phase 3·Phase 9 전부, 초점 진단, FrameSetRecord 1.2, SfmRecord 1.1, VisualRunRecord 1.1, AC-16 문서, 그리고 M1a 가 먼저 merge 되었으면 P10-T127 의 kind combined 의 반 (Q47). 실패하면 초점 진단만 내고 combined 부분은 PO 에게 보고한다 | 1 (영상 part 가 P10-33 을 쓰고 1.2 가 1.1 위) |
| 3 | M3-a `claude/phase10-m3a` | P10-34 감사 (CPU 기준, GPU 도우미, CLI, 레코드), P10-35 의 저장 step 경로, AC-14 runbook. M3 단계의 첫 PR 이라 S8 의 P10-T81 (`:2399`, "M3 테스트보다 먼저") 도 이 PR 이 넣는다 | 1′, 1″ (frozen §1.5 M3 행의 "M1", `:190`, `:195-196`, `:218-219`), 0 |
| 3′ | (PO) AC-14 (a) 합성 모델 GPU 감사 | 레코드의 사실을 §12 에 적는다 | 3 |
| 4 | M3-b `claude/phase10-m3` | 원래 M3, P10-35 (`site surfaces`, `by_step`, canonical profile), P10-34 (`depth_renderer`, 섞임 거부), P10-32 (조합 행, 결속, triangulate 의 combined 규칙) | 1′, 1″ (`:218-219`), 3, 3′, 2 (조합 부분만; 2 가 S10 이면 조합 부분은 기다린다) |
| 5 | M4 `claude/phase10-m4` | 원래 M4, P10-35 (models 를 step 마다, 15,000 PLY 검사), P10-32 조합 행 (Q12) | 4, 1″ |
| 6 | M2, M5, M6 | M5: image360_set (FrameSetRecord 1.3, combined 의 pano part 로도). M6: 현장 체크리스트 (AC-12–AC-16, Q2 지침), 성숙도 | frozen §1.5 대로 |
| 7 | 깊이 방식 전환 개정 (PO 가 바꾸기로 정하면) | §13.7 끝 목록 | AC-14 (b) 레코드, G2 전 |

이 소절의 글에서 접미사 없는 "M3" 는 M3-a 와 M3-b 둘 다다 (PO 문구 안의 M3 은 Q26 이 읽는다). compare-sensors 와 그 거부는 M3-b 다.

학습 시점 메모: Theta·iPhone 의 metric 학습은 M1a (태그) 뒤에만 가능하다 **[inferred]**. Matterport (Phase 2) 는 지금도 학습할 수 있지만, M1a 의 YAML
변경 전에 학습하면 15,000 PLY 가 없다 **[ran]** (`steps_argv`; Q39).

**GPU·RunPod·CPU 비용과 실행 자리.** 이 개정은 CI 에 GPU 를 요구하지 않고, CI 는 CPU 만 그대로다 (아래 S7). 아래 시간·메모리는 잰 적이 없다. 이 환경에는 CUDA 가 없고
`GsplatDepthRenderer` 는 실행된 적이 없다 (`minegs/eval/surface/render.py:20-22`) **[read]**. 실행 자리는 PO 데스크톱이 기본이고 (PO 확인
Q32), RunPod 은 PO 가 그 실행을 따로 명시적으로 승인할 때만 쓴다. Phase 6 의 RunPod 레코드는 요율만 적고 합계를 만들지 않는다
(`docs/PHASE6_CONTRACT.md:201-202`) **[read]**. 잰 시간과 GPU 메모리는 H1·§12 에 사실로만 적는다.
* GPU 학습 (P10-35): run 4 개 (Matterport, Theta, iPhone, 360+휴대폰) × 30,000 steps 다. Q33 의 기본값은 15,000 을 같은 run 의 중간
  checkpoint 로 읽어 학습을 늘리지 않고, 별도 15,000 run 이면 run 이 8 개다 **[inferred]**.
* GPU 렌더 (P10-35): `site surfaces` (M3-b) 는 센서·조합마다 모든 view 의 depth 렌더가 2 회이고, M4 의 검사 사진 렌더도 (센서, step) 마다라 두 배다
  **[inferred]**.
* GPU 감사 (P10-34, AC-14): (a) 합성 모델 1 개, (b) 3차 run 4 개 × step 2 × 두 방식의 모든 view. 중앙 깊이는 index 경로를 범위 묶음으로 여러 번 부르므로
  ED 렌더보다 느리다 **[inferred]**.
* GPU 시각용 학습 (P10-32, data_factor {1}, Q9): 4K 휴대폰 프레임을 원래 해상도로 학습한다. 메모리 부족은 오류로 드러나고 거짓 결과가 되지 않으며, PO 의 preview 실행이
  메모리를 기록한다 **[inferred]**.
* CPU 프레임 채점 (P10-33, Q48 (a)): 예를 들어 4K 30 fps 190 s 영상 (190 s 는 가정한 길이, Q48 메모) 의 모든 디코드 프레임에 단일 스레드 약 32 분이다 (지금 2
  fps 는 약 2–3 분) **[inferred]**. 잰 프레임당 시간은 1080p 64 ms, 4K 333 ms 다 **[ran]** (`probe_select`). HEVC 디코드는 재지 않았다.
* CPU/GPU combined SfM (P10-32, exhaustive, Q8): N 장이면 N(N−1)/2 쌍 (600 장이면 약 18 만 쌍) 이고 시간은 재지 않았다 (H1 에 적음). CI
  `visual-real` 은 작은 합성 clip 만 쓴다.

**STOP (2026-12-20 추가).** §13.3 (`:3024-3032`) 의 표는 M0 기준으로 frozen 이다. 아래는 이 개정에 대한 상태다. S2–S8 은 §13.3 의 번호이고 S9·S10 은
이 개정이 더한 번호다. 상태 어휘는 §13.3 과 같고 (닿음, 위험, 닿지 않음, 대기) **닫힘** 을 더한다. 이 개정은 §5 의 TH 값을 하나도 바꾸지 않으므로 `thresholds_id` 는
`phase10-m0` 그대로다 (`:1549-1551`, site.yaml 의 Literal `:1652`) **[read]**.

| S | 조건 | 상태 | 사실과 처리 |
|---|---|---|---|
| S2 | 기존 거부를 약하게 해야 한다 | 닿지 않음 | 모든 변경이 거부를 더하거나 새 명령의 opt-in 이다. P10-33 의 blur·dHash 는 fail-closed 거부가 아니라 선택 규칙이고 Phase 3 §13 의 목록 (`docs/PHASE3_CONTRACT.md:634-666`) 에 없다 **[read]**. kind video 파일의 `--fps` 거부가 더해진다. P10-35 의 저장 step 은 새 명령만 받고 `docs/ROADMAP.md:1100` 의 거부는 그대로다. P10-32 는 part 별 검사와 거부를 더하고, 지금 섞인 집합을 조용히 잘못 다룰 세 곳 (`minegs/dataset/from_sfm.py` 의 group, `minegs/ingest/video/models.py:294-309` 의 이른 return, `minegs/visual/run.py:374-386`·`:473-482` 의 전부 360 가정) 을 거부로 막는다 **[read]**. M1a 의 kind `combined` 거부를 M3-b 가 규칙으로 바꾸는 것은 이 소절이 미리 적은 변경이다 |
| S4 | PO 의 태그가 OpenCV 가 지원하지 않는 family 다 | 닫힘 (PO 2026-12-20) | PO 의 문구 "2차 자료는 tagStandard41h12, minegs 밖에서 처리, 3차부터 tag36h11". 읽기는 위 "S4 닫힘" |
| S5 | 임계값을 현장 데이터를 봐야만 정할 수 있다 | 위험 | 설계로 피했다. 새 수 (P10-33 의 Δ 0.5 s, P10-35 의 steps 15000·30000, §13.7 의 CPU 기대값과 GPU 자기 검사 한계) 는 TH 행이 아니라 PO 상수이거나 시험 기대값이고, 3차 자료 전에 고정해 현장 자료를 본 뒤 바꾸지 않는다. PO 가 Q48 (b) 나 Q50 (b) 로 새 수 (후보율, 다른 선명도 척도) 를 고르면 그 수도 같게 고정한다. Phase 10 의 3차 자료는 runbook 이 0.5 s 로 처리한다 (Q24). "3차 자료 처리 전" 이 붙은 PO 확인 질문은 그 전에 답을 받는다. 초점 진단은 기록만 한다. 깊이 방식은 임계값이 아니고, PO 의 판독은 G2 숫자 전에 모든 센서에 같게 한다 (Q27). TH10 의 식 (Q3) 은 M0 합성 근거의 식이라 값의 뜻을 바꾸지 않는다 |
| S6 | 기존 테스트가 깨지고 계약이 그 변경을 적지 않았다 | 위험 | 이름 있는 변경은 아래뿐이고 단언의 뜻은 유지한다. V1 후속 1: `tests/test_visual_run.py:102-150` (seam), `:169-190`, `:373-377` (Case 를 video360 으로, 위 "P10-33"), `:389-395`, `:707-718` (fps 경우), `:794-822`, `:1332-1349` (resolver 설계에 따라 그대로일 수 있음); `tests/test_visual_run_tools.py:163`, `:183-212` (V-T28: Case 를 video360 으로 옮겨 frozen V-T28 의 단언 (`ExtractionRecord.fps` 가 넘긴 값, 기본 2.0) 을 그대로 단언; 위 "P10-33" 의 Case 이동과 같음), `:381`, `:459`, `:571`, `:831`, `:886`, `:922`, `:961`; `tests/visual_fakes.py:808-824` (`fps=2.0` 자리에 `synthetic_fps`, 위 "P10-33" ③), `:1799` (stand-in 의 판 줄을 5.1 이상으로), `:1871-1904` (stand-in 이 passthrough 와 pts 를 다룸), `:1960-1984`; `tests/visual_scene.py:21-22`, `:59` (주석만). seam 의 꼴을 바꾸면 `tests/test_visual_run_tools.py:492-516` 과 `tests/visual_fakes.py:1741-1783` 도 이름 있는 변경이다 (기본은 그대로: seam 의 꼴을 두고 visual run 이 `synthetic_fps` 를 넘긴다, 위 "P10-33" ③). V1 후속 2: `tests/test_visual_profiles.py:179-182` (DATA_FACTORS 표와 kind 목록), `tests/test_visual_cli_surface.py:58-90` (RUN_PARAMS·RUN_CHOICES·RUN_PLAIN), `tests/test_visual_records.py:118` (저장된 VisualRunRecord 의 schema "1.0"); 도우미 확장 `tests/visual_fakes.py:1806-1814` (stand-in COLMAP 의 명령 목록, 단언 변경 아님). M3-b: M1a 와 V1 후속 2 가운데 나중에 merge 되는 PR 이 넣을 "triangulate 가 kind combined 를 거부" 테스트 (P10-T127 의 둘째 문장; 파일 이름은 그 PR 이 정하고 M3-b 가 적음) 를 P10-T143 의 수용으로 바꾼다. 나중 전환 개정: `tests/test_depth_render.py:51-126`, `:215`, `tests/video_survey.py:224-250`, `tests/phase9_scene.py:204-223` (그 개정이 적음) **[read]**. 그 밖의 기존 테스트를 고쳐야 하면 STOP 이다. 특히 `tests/test_phase3_gate.py` 가 깨지면 범위가 kind video 밖으로 샌 신호다 |
| S7 | G1 테스트에 GPU 가 필요하다 | 닿지 않음 | P10-34 의 CI 부분은 numpy 기준 합성기다 (P10-T130–P10-T135). GPU 부분은 사람 항목 AC-14 (H-depth) 이고 G1 이 아니다. P10-35 의 G1 은 합성 run 디렉터리를 쓴다 |
| S9 (새) | P10-34 의 GPU 자기 검사가 실패한다 | 대기 (AC-14) | 감사 레코드를 쓰지 않고 멈춰 PO 에게 보고한다. 한계 (§13.7) 를 넓히지 않는다. 한계는 돌려 본 적이 없는 추론 값이다 (`minegs/eval/surface/render.py:20-22`: GPU 렌더러는 실행된 적 없음) **[read]** |
| S10 (새) | P10-32 의 COLMAP 4.0.4 probe 가 crop K 정확과 휴대폰 초점 추정을 함께 보이지 못한다 | 대기 (V1 후속 2) | V1 후속 2 의 combined 부분은 멈추고 PO 에게 보고한다 (Phase 9 §5.4 의 global mapper 규칙은 그대로). 초점 진단 부분은 따로 갈 수 있다 |

**PO 확인 (2026-12-20).** 결정이 정하지 않은 것이다. "기본값" 열이 단계 PR 이 따르는 읽기이고, PO 가 다르게 답한 질문은 그 답을 따른다. "3차 전" 은 3차 인쇄·촬영 전에, "3차
자료 처리 전" 은 3차 자료를 처리하기 전에, "M1a 전" 은 M1a 를 구현하기 전에 답이 필요한 질문이다.

| Q | 결정 | 물음 | 기본값 | 다른 선택지 |
|---|---|---|---|---|
| Q1 | P10-31 | 3차 전. 인쇄 원본과 흰 여백 (frozen P10-3 `:2978`·§2.4 `:616`·AC-3 `:2661-2663` 과 지시서 (2026-12-20, 저장소 파일 아님) §9 가 다름) | (ii) tag-sheet 전 임시 인쇄를 받음: AC-12 기록, 무늬 기준 번호, 종이 밖 흰 폼보드 테두리 ≥ 1 칸 (21 mm), 한 촬영에 family 하나, 2차 41h12 판은 3차 전에 뗌. 흰 보드가 아니면 (iii) | (i) P10-3·AC-3 그대로 (M1a 뒤 tag-sheet 로 인쇄, 여백 ≥ 2 칸, 168 mm 는 A3); (iii) 종이 위 흰 여백 2 칸 (A4 에서 140 mm) |
| Q2 | P10-31 | 3차 전. 태그 경로의 360 crop 크기와 현장 거리 지침 (지시서 (2026-12-20, 저장소 파일 아님) §9 의 "정면 ±60°, 4 m 안" 과 다름) | (a) 1200 px (f = 600) 유지, 지침 "태그마다 정면 ±45°, 3 m 안에 360 위치 세 곳 이상" | (b) 측정 경로 crop 을 `--size 2048` 로 고정 (f ≈ 1024, 픽셀 약 2.9 배, SfM·학습 비용도 큼); (c) 지시서 §9 그대로 (기본 crop 에서 짧은 변 약 13 px, TH5 20 px 아래) |
| Q3 | TH10 | TH10 식 | (a) parent 마다 CropRecord 순서의 첫 등록 crop 에 대한 최대 각 (M0 의 식), 쌍별 최대는 진단 | (b) parent 안 쌍별 최대 (최대 2 배라 TH10 을 몰래 조임); (c) parent 평균 회전에 대한 각 |
| Q4 | P10-31 | 3차 전. `tags.side_m` 기본 0.2 m | (a) 스키마 그대로, AC-12 가 잰 값을 적게 함 | (b) M1a 로더에서 필수 (거부 추가) |
| Q5 | TH10 | 3차 전. H1 의 TH10 재측정 범위 (S4 의 PO 문구 "2차 자료는 … minegs 밖에서 처리" 와 TH10 의 "M1a 에서 minegs 설정으로 다시 재서" 가 다른 쪽을 가리킴) | (b) 1차와 2차의 360 스틸. S4 의 문구는 2차의 태그 (41h12) 에, TH10 의 문구는 2차 360 스틸에 적용 | (a) 2차만; (c) 1차만 (2차 자료는 minegs 에 넣지 않음) |
| Q6 | P10-32 | 조합 입력의 모양 | (a) kind `combined` 의 FrameSetRecord 하나 (`parts[2]`, `images/` 하나, SfM 하나) | (b) frame set 둘과 frameset_id 둘을 받는 SfM |
| Q7 | P10-32 | 내부표정 | (a) combined 에만 incremental + crop camera 상수 + `ba_refine_sensor_from_rig 0`, 휴대폰 SIMPLE_PINHOLE; COLMAP 4.0.4 probe 뒤 (S10). Phase 9 §5.4 의 global 만 규칙의 개정 | (b) global + fix_intrinsics + 휴대폰 prior (초점이 정제되지 않음); (c) global 자유 내부표정 (crop K 가 흘러 TH7 거부) |
| Q8 | P10-32 | matcher | (a) exhaustive | (b) sequential (지금 기본, `minegs/ingest/video/sfm/base.py:57` **[read]**); (c) vocab_tree (`docs/PHASE9_CONTRACT.md:1040` 이 뺌 **[read]**) |
| Q9 | P10-32 | 시각용 data_factor 와 visual run 의 기존 kind 거부 메시지 | (a) {1}, GPU 메모리는 PO 의 preview 실행이 기록. video·video360·image_set 의 기존 거부 메시지 문자열은 바이트 그대로 두고, combined 는 자기 분기와 메시지 | (b) {2}; (c) {1} + 영상 part 의 scale_width; (d) 메시지는 기존 문자열에 combined 를 넣어 고침 (`tests/test_visual_theta.py:644-653` 같은 단언이 S6 의 이름 있는 변경이 됨) |
| Q10 | P10-32 | dataset source | (a) `video360` (AD-24 선례) | (b) `video`; (c) 새 DatasetSource (거부 자리가 늘어남) |
| Q11 | P10-32 | 조합 행의 자리 | (a) site.yaml 의 별도 `combined` 목록과 레코드의 `combined []`, 공통 영역·마스크는 센서 행만 | (b) kind combined 인 센서 행 |
| Q12 | P10-32 | M4 에도 조합 행을 두는가 | (a) M3-b·M4 둘 다 | (b) M3-b 만 |
| Q13 | P10-32 | part 원본이 센서 행의 입력과 같아야 하는가 | (a) 예, digest 로 묶음 | (b) 독립 |
| Q14 | P10-32 | `--max-frames` 와 pano part 의 종류 | (a) combined 에서 `--max-frames` 거부, pano 는 폴더만 (M5 뒤 image360_set) | (b) part 별 적용, 360 영상도 받음 |
| Q15 | P10-32 | `focal_diagnostics` 의 필드, AC-16 의 확인, 35 mm 값이 없는 휴대폰 영상 (재압축본 등) | 위 "P10-32" 의 필드; AC-16 은 ffprobe 의 tag 줄만 H1 에; 값이 없으면 status `no_35mm_value` 로 기록만 (거부 없음) | 필드를 줄임; AC-16 없이 V1 후속 2 의 합성 MOV 시험만 |
| Q16 | 공통 | Phase 3 §17.9·Phase 9 §12.8 의 표시 소절을 넣는 PR | (a) 이 PR (이유는 §14.4) | (b) 단계 PR (§13.5 1 의 M0 읽기) |
| Q17 | 공통 | FrameSetRecord 번호 | merge 순서대로: 1.1 P10-33, 1.2 P10-32, 1.3 M5 | V1 후속 1·2 를 한 PR 로 합치면 1.1 하나, M5 는 1.2 |
| Q18 | P10-33 | 3차 자료 처리 전. `visual run --kind video` 파일의 `--fps` | (a) exit 2 | (b) `--fps F` 를 1/F 창으로 재해석; (c) 새 `--interval` |
| Q19 | P10-33 | 3차 자료 처리 전. 범위 | (a) kind video 영상 파일만 | (b) 모든 영상 파일 (video360 포함) |
| Q20 | P10-33 | 3차 자료 처리 전. 창 방식 안의 blur 하한·dHash | (a) 없음 | (b) 연속해 고른 장의 dHash; (c) 고른 장에 blur 60 하한 |
| Q21 | P10-33 | 3차 자료 처리 전. 디스크 | (a) 고른 장만 쓰고 모든 디코드 프레임은 결정 행 (`phash` 도 모든 디코드 프레임에 계산해 기록하고 선택에 쓰지 않음) | (b) 모든 프레임 PNG |
| Q22 | P10-33 | 3차 자료 처리 전. 끈 임계값의 기록 | (a) AD-24 관례 (hamming −1, blur 0.0) + `method` | (b) nullable 필드 |
| Q23 | P10-33 | 3차 자료 처리 전. e2e `Phase3Inputs` | (a) 새 기본을 따르고 지문에 `interval_s` (한 번 stale) | (b) e2e 는 임계값 방식 고정 |
| Q24 | P10-33 | 3차 자료 처리 전. kind video 파일에 옛 방식 (`--select threshold`) 을 남기는가, Phase 10 자료의 간격을 어떻게 지키는가 | (a) 남기지 않음 (`--interval-s` 만, Phase 3 의 편의 옵션). Phase 10 의 3차 자료는 M1a·M6 runbook 이 0.5 s 로 처리 | (b) 남김 (지시서 (2026-12-20, 저장소 파일 아님) §0.1 의 P10-33 (b) 에 가까움); (c) M3-b·M4 가 kind video frame set 의 `selection.interval_s` ≠ 0.5 를 exit 2 로 거부 |
| Q25 | P10-34 | 중앙 깊이 구현 | A 공개 `rasterize_to_indices_in_range` + torch 축약 (GPU), D numpy (CI oracle), B 깊이 조각 (≤ 5 view 의 bracket) | C CUDA kernel fork; E 2DGS; F 새 gsplat (PINNED_GSPLAT 이 바뀜) |
| Q26 | P10-34 | 감사 코드의 자리와 시기 (PO 문구 "M3 전에 … 그 결과로 … 정한다": 기본값은 감사를 M3 단계의 첫 PR 로 두고 M3-b 를 ED 로 먼저 구현하며, 깊이 결정은 AC-14 (b) 뒤의 별도 개정이다. (a′) 가 문구에 더 가깝다) | (a) M3 단계의 첫 PR M3-a (M3-b 보다 먼저 merge), AC-14 (a) 의 레코드는 M3-b merge 전, 현장 감사는 G2 숫자 전 | (a′) PO 가 AC-14 (a) 만 보고 M3-b 전에 깊이를 정함; (b) M3 PR 의 첫 작업 묶음; (c) 현장 감사만 |
| Q27 | P10-34 | 3차 자료 처리 전. 깊이 전환의 판단 | (a) PO 가 레코드를 읽음 (수치 규칙 없음). 볼 지표·집계를 현장 감사 전에 §12 에 적고, 모든 센서에 같게 | (b) 사전 수치 규칙 (현장 자료로 정할 임계값이 됨, S5); (c) 방향 규칙 |
| Q28 | P10-34 | M3-b 가 `depth_renderer` 를 기록하고 섞인 방식을 지금 거부하는가 | 예 | 아니오 |
| Q29 | P10-34 | M4 τ_mis 의 깊이 | (c) 전환 개정이 정함. M4 는 frozen 대로 ED, 0.25 px 그대로 | 없음 (확인만) |
| Q30 | P10-34 | 감사의 checkpoint | (a) P10-35 의 15,000·30,000 | (b) 최종만 |
| Q31 | P10-34 | Phase 7·Phase 4 에 미리 표시하는가 | (a) 하지 않음 (개정할 문장이 아직 없음) | (b) "대기 개정" 표시 |
| Q32 | P10-34 | GPU 실행 자리 | (a) PO 데스크톱 | (b) RunPod (비용; PO 가 그 실행을 따로 승인할 때만) |
| Q33 | P10-35 | PO 문구 "15,000 과 30,000 체크포인트" 의 15,000 의 뜻 | (a) 30,000 steps run 하나의 중간 checkpoint (파일 step 14999) | (b) max_steps 15000 인 별도 run (학습이 두 배) |
| Q34 | P10-35 | 3차 자료 처리 전. 같은 profile 의 이름 | (a) 계약에 `heavy-base` 를 적음 | (b) 같음만 요구; 다른 builtin (depth profile 은 센서 kind 마다 supervision 출처가 다름, `minegs/train/supervision/build.py:384-387` **[read]**) |
| Q35 | P10-35 | 15,000 PLY | (a) heavy YAML 넷에 `ply_steps` | (b) 새 builtin; (c) M4 가 ckpt 를 렌더 |
| Q36 | P10-35 | 15,000 표면 | (a) 새 `site surfaces` + opt-in 저장 step | (b) `eval render-depth --checkpoint-step` (`docs/ROADMAP.md:1100` 의 거부를 좁힘, S2); (c) 별도 15,000 run |
| Q37 | P10-35 | 3차 자료 처리 전. 주 step (지시서 (2026-12-20, 저장소 파일 아님) §0.1 의 P10-35 추천 "어느 쪽을 볼지는 현장 자료 전에 정한다" 는 PO 결정 문구에 없다. (b) 가 그 추천이다) | (a) 없음, step 마다 status | (b) 사전 지정 (3차 자료 전에 이 소절에 적음) |
| Q38 | P10-35 | 레코드 모양 | `by_step` 열 둘인 레코드 하나 | `--step` 별 레코드 둘 |
| Q39 | P10-35 | profile 변경의 단계 | (a) M1a. PO 가 M1a 전에 학습하면 작은 별도 PR | 없음 (조건 확인) |
| Q40 | P10-35 | heavy YAML 변경의 Phase 4 표시 | (a) 두지 않음 (AD-6 `docs/PHASE4_CONTRACT.md:358-375` 는 ply_steps 를 고정하지 않음 **[read]**) | (b) Phase 4 §14.6 표시 |
| Q41 | 순서 | 단계 순서와 M4·M5·M6·Phase 9 V3 몫 | 위 **단계 PR** 표의 순서와 몫 (M3-a 도 frozen §1.5 대로 M1b 뒤). Phase 9 V3 는 merge 순서와 무관하게 RD20 대로 런처 줄을 만들고 V1 후속 1 은 런처를 고치지 않음. 테스트 번호는 V1 후속 1 다음 V1 후속 2 | V1 후속 1 → V1 후속 2 → M1a (조합의 M1a 몫을 M1a 에); V3 가 먼저 merge 되면 V1 후속 1 이 런처 줄을 고침 (그러면 V3 의 런처 테스트가 S6 의 이름 있는 변경이 됨) |
| Q42 | 문서 | ROADMAP | (a) 고치지 않음 (Phase 10 상태 "계약 frozen (M0), NOT IMPLEMENTED" 는 그대로 참, `docs/ROADMAP.md:36` **[read]**) | (b) Phase 10 행의 "다음 순서" 를 새 순서로 |
| Q43 | 문서 | 새 test·AC 를 이 소절에 정의 | 예 (§9·§10.4 의 frozen 표는 그대로) | §9·§10.4 표 끝에 행을 더함 |
| Q44 | 문서 | §14.1·§14.3 에 더하는 방식 | 날짜 구분 행 (base `aff7e5f` 를 그 행에 적음), 다른 문서에 넣는 곳은 새 §14.4 | 새 §14.5 표; §14.2 에 행 추가 |
| Q45 | P10-33 | 3차 자료 처리 전. ffmpeg 판 (`-fps_mode` 는 5.1 부터) 과 대체 추출 | (a) ffmpeg 가 PATH 에 없으면 지금처럼 `MissingDependencyError` (exit 4). 있으면 Phase 3 가 ffmpeg 를 직접 부를 때 `ffmpeg -version` 첫 줄의 판이 5.1 미만이거나 그 줄에서 판을 못 읽으면 kind video 영상 파일을 exit 2, runbook 에 "ffmpeg ≥ 5.1". 대체 추출은 판 검사 없이 settings 키 `synthetic_fps` 간격의 합성 pts 와 `real_execution false`, 그 키가 없으면 exit 2. `visual run` 은 대체 추출을 받은 kind video 영상 파일에 `synthetic_fps` 2.0 (지금의 `DEFAULT_FPS`) 을 넘김 | (b) 5.1 미만에서 `-vsync passthrough` (4.4 에서 돌린 근거 없음); (c) 언제나 `-vsync passthrough` |
| Q48 | P10-33 | 3차 자료 처리 전. 창의 후보 프레임 | (a) 창 안의 모든 디코드 프레임 (PO 문구를 글자 그대로 읽음; Q45 가 필요) | (b) 고정 후보율 N fps (예: 10 fps 면 0.5 s 창당 후보 5) 를 지금의 ffmpeg `fps=` 필터로: 채점 약 1/3, ffmpeg ≥ 5.1 불필요, 대신 고른 장은 표본 후보 가운데 선명한 장이고 모든 프레임 가운데가 아님 |
| Q46 | 순서 | 단계 PR 의 브랜치 이름 | (a) frozen 규칙 (`:179-180`) 대로 `claude/phase10-<단계>` (`claude/phase10-v1fu-select`, `claude/phase10-v1fu-combined`, `claude/phase10-m3a`, `claude/phase10-m3`) | (b) PO 가 예외로 `claude/phase3-frame-select`·`claude/phase3-combined` 를 정함 (crop-rig 선례) |
| Q47 | P10-32 | M1a 의 triangulate 가 kind `combined` 를 만나면 | (a) exit 2 로 거부하고 M3-b 가 P10-T143 규칙으로 바꿈 | (b) combined 규칙을 M1a 에 넣음 (M1a 가 V1 후속 2 에 묶임) |
| Q49 | TH10 | 360 전제 거부 메시지의 내용 | (a) TH7–TH10 의 잰 값과 한계를 모두 적음 (첫 실패만이 아님; P10-T126) | (b) 첫 실패만 적고 값은 진단 파일에 |
| Q50 | P10-33 | 3차 자료 처리 전. PO 의 "가장 선명한" 의 척도와 동점 | (a) 지금 `blur_score` (Laplacian 분산) 최대, 같으면 이른 pts | (b) 다른 척도 (새 수가 생기면 3차 자료 처리 전에 고정) |
| Q51 | TH10 | M1a 전. H1 재측정의 경로, 360 전제 판정 (TH7–TH10) 과 검출 처리의 순서, 그리고 0 검출 입력에서도 잰 값을 내는가 (TH10 의 PO 문구 "M1a 에서 minegs 설정으로 다시 재서 H1 에 기록한다", AC-15) | (a) 경로는 Phase 3 CLI: `ingest video frameset --kind video360 --hamming -1` (파노라마 폴더, 기본 링, Theta preset convention) → `ingest video sfm --fix-intrinsics` → `ingest tags triangulate --sfm`. M1a 의 `ingest tags triangulate --sfm` 은 360 전제 판정을 검출 처리보다 먼저 돌리고, 잰 값 (TH10 p50·p95·max 와 TH7–TH9) 을 통과·거부와 무관하게 화면에 한 줄로 낸다. 0 검출 (1차는 태그 없음, 2차는 41h12 판) 로 뒤에서 exit 2 가 되어도 H1 이 값을 적는다 (P10-T126) | (b) M1a 가 정해 runbook 에 적음; (c) 360 전제만 재는 진단 옵션 |

Q48 은 Q45 와 묶어 Q45 다음에 둔다. Q48 메모. (a) 의 비용은 4K 30 fps 190 s 영상에 단일 스레드 약 32 분이다 **[inferred]** (잰 333 ms/프레임
**[ran]**). (b) 의 10 fps 는 그 약 1/3 이다 **[inferred]**. 지시서 (2026-12-20, 저장소 파일 아님) §0.1 #5 의 379 장 (minegs 밖 값, 이 저장소에서
확인 불가) 은 약 190 s 영상의 2 fps 추출 수와 맞는다 **[inferred]**. 2 fps 에서는 0.5 s 창에 후보가 하나뿐이므로 (`probe_select` A **[ran]**), minegs
밖의 처리는 2 fps 보다 촘촘한 후보를 썼을 것이다 **[inferred]**.

### 13.7 P10-34 깊이 감사 설계

§13.6 의 P10-34 기본값 (PO 확인 Q25–Q32) 의 설계다. 감사는 진단이고 claim 을 내지 않으며 깊이 방식을 바꾸지 않는다. 줄은 base `aff7e5f` 이고, `gsplat/...`
줄은 pin 된 gsplat 1.5.3 의 py3-none-any wheel (Python 과 CUDA 소스를 담음) 의 줄이다.

**정의.**
* ED 는 gsplat `render_mode "ED"` 의 Σ αᵢTᵢzᵢ / max(1−T, 1e-10) 이고, zᵢ 는 Gaussian 중심의 camera-z 다
  (`gsplat/cuda/csrc/ProjectionEWA3DGSFused.cu:205`, `gsplat/rendering.py:760-766`) **[read]**. minegs 의
  `GsplatDepthRenderer` 가 이것을 쓴다 (`minegs/eval/surface/render.py:136`, `:183`) **[read]**.
* 중앙 깊이는 앞에서 뒤로 누적 불투명도가 처음 0.5 에 닿는 Gaussian 의 중심 camera-z 다. gsplat 1.5.3 의 2DGS 규칙 ("앞의 T 가 0.5 보다 큰 마지막 Gaussian",
  `gsplat/cuda/csrc/RasterizeToPixels2DGSFwd.cu:402-405`) 을 그대로 쓴다 **[read]**. 3DGS `rasterization()` 에는 중앙 모드가 없다
  (`gsplat/rendering.py:51`) **[read]**. alpha < 0.5 픽셀은 NaN 이다 (minegs 의 `DEFAULT_MIN_ALPHA = 0.5`,
  `minegs/eval/surface/render.py:52` **[read]**).

**(i) CPU 합성 (CI, M3-a).** numpy 기준 합성기가 gsplat 1.5.3 규칙을 따른다: α = min(0.999, ·), α < 1/255 는 건너뜀, T·(1−α) ≤ 1e-4 에서
배타적 중단, 깊이는 중심 camera-z (`gsplat/cuda/csrc/RasterizeToPixels3DGSFwd.cu:148`, `:149`, `:154`) **[read]**. C0 감사 A6 의
stand-in 은 alpha clamp 0.99 라 (§2.6 의 #12) **[read]** 그대로 쓰지 않는다. 장면 다섯 (고정 seed): A 얇은 벽, B 반투명 floater (floater 만의
누적 불투명도 < 0.5), B′ 일부 픽셀에서 floater 가 0.5 를 넘음, C 두꺼운 벽, D 기운 벽. 기대값은 합성 근거이고 이 개정에서 고정한다 (probe `ed_vs_median`,
`oblique` **[ran]**). 테스트는 P10-T130–P10-T135 다.

| 장면 | 기대값 (상대오차 중앙값) | probe |
|---|---|---|
| A | ED·중앙 둘 다 ≤ 0.01 % | 0.00 % / 0.00 % |
| B | ED ≥ 10 %, 중앙 ≤ 0.1 % | 13.38 % / 0.00 % |
| B′ | 중앙 깊이의 실패 비율 = floater α > 0.5 인 픽셀 비율 ± 1 %p | 41.4 % = 41.4 % |
| C | 둘 다 ≤ 1 % | 0.59 % / 0.40 % |
| D | 두 방식 차의 중앙값 ≤ 0.5 % | 70° 에서 2.00 % / 2.35 % (중심 camera-z 치우침을 함께 가짐) |

중앙 깊이가 고르게 낫지는 않다. B″ (floater 만으로 0.5 를 넘는 B 의 변형, 300 × 0.20) 에서는 중앙 67 % 대 ED 50 % 였다 **[ran]** (`ed_vs_median`). 그래서
감사는 한 값이 아니라 분포와 floater 가 0.5 를 넘는 비율을 낸다.

**(ii) GPU (AC-14, H-depth).**
* 대상: (a) `minegs/core/synthetic_staging.py` 의 합성 장면으로 학습한 minegs gsplat 모델 (정답을 알고 현장 자료가 없어 3차 전·M3-b merge 전에 돌 수
  있다 **[inferred]**), (b) 3차 촬영 minegs run 의 15,000·30,000 checkpoint (P10-35) 와 K2·Matterport reference (TLS_GLOBAL,
  M3 와 같은 datum 결속). (b) 는 G2 비교 숫자를 읽기 전에 돈다.
* 모든 dataset view 를 두 방식으로 렌더한다 (자료를 본 뒤 view 를 고르지 않는다). ED 는 기존 `GsplatDepthRenderer`, 중앙은 아래 구현 경로다.
* 자기 검사 (유효성이고 판정 기준이 아님): 중앙 경로의 표본으로 다시 잰 ED·alpha 가 rasterization 의 ED·alpha 와 같아야 한다. 한계는 모든 kept 픽셀에서 ED 상대 차 ≤
  1e-4, alpha 절대 차 ≤ 1e-5 다 **[inferred]** (돌려 본 적 없음). 실패하면 S9 다 (§13.6).
* 잴 것 (두 방식 모두, 같은 stride 로 역투영해 TLS_GLOBAL 로): (1) TH28 의 표면 지표 (`compare_clouds`), (2) TH21·TH22 의 단면 지표 (|dr|
  중앙값·p95, 부호 평균, 면적 오차) 와 ∫A ds 의 reference 대비 차, (3) view 별 깊이 오차 (reference 를 각 view 에 z-buffer), (4) |ED − 중앙|/중앙
  의 분포, 중앙 < 0.95·ED 인 kept 픽셀 비율, floater 가 0.5 를 넘는 영역의 비율. 선택: ≤ 5 view 에 깊이 조각 bracket (독립 검사).
* 레코드: `depth_audit.json` (DepthAuditRecord 1.0) 을 `<out-root>/depth_audit_<id>/` 에 write-once 로 쓴다 (AD-14). 필드는
  `run {run_id, dataset_id, dataset_hash, backend, profile, checkpoint {file, sha256, step}}`,
  `renderers {ed, median {rule, min_alpha}}`, `self_check`, `reference {cloud_sha256, frame, producer_record_sha256}`,
  `T_tls_from_local`, `grid`, `per_mode {ed, median}` (surface, sections, volume, per_view), `ed_minus_median`, (a) 이면
  `synthetic {scene_id, seeds}`, `execution {host, gpu, real_gpu_evidence}`, §6.0 의 공통 필드다. `claim` 은 없다. 실데이터 레코드와 깊이
  맵은 commit 하지 않는다.
* 명령: `minegs eval depth-audit RUN_DIR DATASET_DIR --reference REF.ply --out-root DIR` (M3-a). reference 는 TLS_GLOBAL
  만 받고 (§8.6), Phase 9 §15.1 의 런처 허용 목록에 넣지 않는다.

**구현 경로 (기본값, PO 확인 Q25).** GPU 는 pin 된 gsplat 1.5.3 의 공개 `rasterize_to_indices_in_range` (`gsplat/__init__.py:15`) 를
범위 묶음으로 부르고 torch 로 줄인다. 그 kernel 은 같은 clamp·건너뜀·중단을 쓴다 (`gsplat/cuda/csrc/RasterizeToIndices3DGS.cu:141-163`)
**[read]**. `gsplat.accumulate` 는 nerfacc 가 필요하고 (`gsplat/cuda/_torch_impl.py:556-559`) train extra 에 nerfacc 가 없어
(`pyproject.toml:43`) 쓰지 않는다 **[read]**. CPU 는 numpy 기준이 CI 의 oracle 이다. 감사 경로의 이름은 `known_renderer_names`
(`minegs/eval/surface/render.py:272-280`) 에 넣지 않으므로 surface 로 승격되지 않는다. manifest 검증은 renderer 의 이름·판만 본다
(`minegs/eval/surface/models.py:386-432`) **[read]**. `PINNED_GSPLAT` 은 그대로다.

**판독 (기본값, PO 확인 Q27).** 새 수치 기준을 두지 않고 PO 가 레코드를 보고 정한다. 현장 감사 (b) 의 레코드는 센서별 TH28 표면 지표를 두 깊이 방식으로 담으므로, 그 자체가 G2 비교
숫자의 일부다 **[inferred]**. 그래서 PO 는 (b) 를 돌리기 전에 볼 지표와 집계를 §12 에 적고, 정한 깊이는 모든 센서에 같게 쓰며, 두 방식의 결과는 둘 다 레코드에 남는다.

**깊이 방식 전환 개정이 한꺼번에 고칠 곳.** 지금은 고치지 않는다. PO 가 AC-14 (b) 의 레코드를 보고 바꾸기로 정하면, G2 전의 별도 계약 개정이 아래를 함께 고친다.
* 새 renderer 이름 (예: `gsplat-median`) 을 `known_renderer_names`·`pinned_renderer_version` 에 넣고 `get_depth_renderer` 의
  기본을 정한다 (`minegs/eval/surface/render.py:236-243`, `:272-280`, `:283-291`). 새 이름이 필요한 것은 manifest 검증이 설정을 보지 않기 때문이다.
* Phase 10 AD-18·§6.14 (M3 표면·단면·커버리지의 깊이). M4 TH31 의 깊이가 따를지 (0.25 px 그대로).
* Phase 7 §4.3·§5.8 (`docs/PHASE7_CONTRACT.md:420-427`, `:815-816`): 깊이 렌더러를 method identity 에 넣고 방식이 다른 두 epoch 를
  거부한다. 지금 `minegs/eval/change/pair.py:437-443` 의 `_METHOD_FIELDS` 에는 renderer 가 없다 **[read]**.
* Phase 1C 체적 (`docs/ARCHITECTURE.md:375-401`), compare-runs·compare-paths·compare-execution, Phase 5 chunk compose 의
  섞인 방식 거부.
* Phase 4 #14 (`docs/PHASE4_CONTRACT.md:219-221`; 학습 항은 ED 그대로) 의 표시, `docs/ROADMAP.md:493`·`README.md:400` 을 적는
  ARCHITECTURE §14 항목.
* 이름 있는 테스트 변경 (S6): `tests/test_depth_render.py:51-126`, `:215`, `tests/video_survey.py:224-250`,
  `tests/phase9_scene.py:204-223`.
* 표시 소절의 자리: Phase 7 §12 의 §12.6 뒤 (`docs/PHASE7_CONTRACT.md:3178` 앞), Phase 4 §14 의 §14.5 뒤 (파일 끝
  `docs/PHASE4_CONTRACT.md:754`).

바꾸지 않기로 정하면 레코드와 PO 의 결정을 이 문서의 §12 와 ARCHITECTURE §14 에 적는다.

### 13.8 PO 확인 답 (2026-12-22)

PO 가 #40 (`claude/contract-realdata`) 을 merge 한 뒤 2026-12-22 에 §13.6 의 PO 확인 Q1–Q51 과 #40 의 관찰에 답했다. 이
소절은 그 답과 그 읽기의 기록이고 결정을 더하지 않는다. §13.6 의 규칙 "단계 PR 은 기본값으로 구현하되 PO 가 다르게 답한
질문은 그 답을 따른다" (`:3153`, 같은 뜻 `:3585`) 가 이 답에 적용된다. 이 기록은 V1 후속 1
(`claude/phase10-v1fu-select`) 이 넣었다. 줄 번호는 base `b8814fe` 의 줄이다.

PO 의 말 (2026-12-22, 실행자에게 보낸 메시지의 문구 그대로. "#40 을 merge 했다." 부터 끝까지).

```text
#40 을 merge 했다. PO 확인 답:
- Q48: (b). 후보는 10 fps 고정 표본, 0.5 s 창마다 blur_score 최대 한 장. ffmpeg 판 요구는 두지 않는다.
- 나머지 Q1–Q51 은 기본값으로 진행한다 (Q1 (ii), Q2 (a), Q5 (b), Q26 기본, Q33 기본 포함).
관찰 답:
1. "사진 12장 96/96" 은 실데이터다. 1차 촬영 360 사진 12장을 #38 브랜치 (cbd1730) 와 Phase 9 §5.4 설정으로 돌린 저장소 밖 기록이다. 계약 근거로는 쓰지 않는다.
2. Phase 3 ingest video frameset --kind video360 이 이중 어안 영상을 받는 것은 측정 경로의 구멍이다. V1 의 THETA 투영 증거 판독을 Phase 3 쪽에도 적용하는 거부를 V1 후속 1 에 넣어라 (Phase 3 개정 표시, 이름 있는 기존 테스트 변경은 S6 대로 보고).
3. ROADMAP :36 은 다음 단계 PR 에서 고친다.
다음 순서: V1 후속 1 과 M1a 를 병행해도 된다. me
```

마지막 낱말 "me" 는 받은 그대로 둔다 [sic].

읽기.
* Q48 = (b). 후보는 고정 10 fps 표본이고 0.5 s 창마다 `blur_score` 가 가장 큰 한 장을 남긴다. ffmpeg 판 요구는 없다. 10
  fps 는 Δ 0.5 s (⑩) 옆의 PO 상수다: §13.6 STOP 표의 S5 행이 "PO 가 Q48 (b) … 로 새 수 (후보율 …) 를 고르면 그 수도 같게
  고정한다" 고 적었다 (`:3579`). TH 행이 아니므로 `thresholds_id` 는 `phase10-m0` 그대로이고, 3차 자료 전에 고정해 현장
  자료를 본 뒤 바꾸지 않는다. Q45 의 판 부분은 이 답으로 없어지고, exit 4 와 `synthetic_fps` 부분은 기본값이다. 구현과,
  (b) 로 뜻이 없어지거나 고쳐 읽는 문장의 표는 §12.2 의 "V1 후속 1" 에 있다.
* Q42 = (b). 관찰 답 3 "ROADMAP :36 은 다음 단계 PR 에서 고친다" 는 Q42 의 기본값 (a) "고치지 않음" 과 다르고 (`:3631`)
  (b) "Phase 10 행의 '다음 순서' 를 새 순서로" 에 맞는다. 그래서 다음 단계 PR 이 `docs/ROADMAP.md:36` 의 Phase 10 행의
  "다음 순서" 를 고친다. 병행하는 V1 후속 1 과 M1a 가 둘 다 다음 단계 PR 이므로 둘 다 그 줄에 자기 몫을 적고, 나중에
  merge 되는 PR 이 그 줄을 합친다.
* 나머지 Q1–Q51 은 기본값이다. PO 가 괄호에 적은 Q1 (ii), Q2 (a), Q5 (b), Q26 의 기본값, Q33 의 기본값도 §13.6 의 기본값
  그대로다.
* 관찰 답 1. "사진 12장 96/96" 은 1차 촬영의 360 사진 12 장을 #38 branch (`cbd1730`) 와 Phase 9 §5.4 의 설정으로 돌린
  저장소 밖 기록이고 실데이터다. 이 저장소에서 확인할 수 없다. PO 의 문구대로 계약 근거로 쓰지 않으며, 이 문서와 다른
  계약 어디에서도 근거로 인용하지 않는다.
* 관찰 답 2. Phase 3 의 `--kind video360` 영상 파일에 V1 의 THETA 투영 증거 판독을 적용하는 거부는 V1 후속 1 이 넣는다.
  표시는 Phase 3 §17.10 이고, §14.1 에는 그 행이 없다 (§12.7). 이름 있는 기존 테스트의 변경은 없다 (Phase 3 §17.10).
* 다음 순서. V1 후속 1 과 M1a 는 병행한다. §13.6 의 단계 PR 표가 이미 그렇게 허용한다 (1′ 행의 "1 과 병행 가능",
  `:3538`).

이 소절과 그 앞의 빈 줄 (45 줄) 은 §13.7 의 끝 (3722 행) 뒤에 들어가 base 3723 행부터 밀고, §14 와 §15 의 밀림은 §12.7
에 적었다.

### 13.9 실데이터 결정 P10-36–P10-42 (PO 2026-12-25)

PO 가 2026-12-25 에 P10-36–P10-42 를 정하고 P10-34 의 깊이 감사 (M3-a) 를 할 자리를 정했다. 2026-12-26 에는 K2 의 단위와
시작, 이중 어안의 파일과 렌즈 보정, 어두운 영역의 정의를 답했다 **[read]** (PO 메시지 둘, 저장소 파일 아님). 효력은 PO
가 이 개정 PR (`claude/contract-realdata-2`) 을 merge 한 때부터다. 이 PR 은 문서만 고치고, 구현은 아래 **단계 PR** 표의
PR 이 한다. 일곱 결정은 모두 이 저장소에 처음 적는 것이다 **[ran]** (grep).

* 먼저 읽을 것. PO 의 답이 없어서 시작하지 못하는 단계 PR 은 없다. PO 는 이 소절 뒤쪽에서 **단계 PR** 표 바로 뒤의 **PO
  가 직접 하는 일** 목록과 **먼저 볼 질문** 넷을 읽으면 된다. PO 가 지금 돌려야 하는 것은 둘이다. AC-15 의 재측정은 V1
  후속 2 의 merge 와, 그 뒤에 시작하는 P10-37 의 단계 PR 이 기다린다. AC-9 (실제 Matterport E57 에 명령 둘) 는 M1b 의
  merge 가 기다리고, M3-a 부터 M4 까지가 M1b 를 기다린다. E57 에 사진이 없으면 비교 표를 만들 수 없는데, 그것도 AC-9
  에서 안다.
* 계약인 것. 아래 결정 표의 "결정 (2026-12-25, PO 문구)" 열과, §13.10 이 그대로 옮긴 2026-12-26 의 답이 계약이다. 표의
  그 열에는 PO 의 문구만 둔다. 그 답에서 온 규칙에는 "PO 답 2026-12-26" 이라고 적는다. PO 가 정하지 않은 규칙은 이
  문서가 고른 기본값이고 "기본값 (PO 확인 Qn)" 이라고 적는다. 아직 열린 질문은 이 소절 끝의 **PO 확인** 표에 있다. 단계
  PR 은 기본값으로 구현하되, PO 가 다르게 답한 질문은 그 답을 따른다.
* 규칙의 자리. 규칙은 결정마다 한 곳에만 적는다. P10-40 의 규칙은 §13.11 에, 나머지 결정의 규칙은 이 소절의 결정별
  문단에 있다. 표, §14.1 의 행, 다른 계약의 표시 소절은 그 문단을 가리킨다. §13.10 은 PO 의 답을 기록한다: #41·#42 의
  PQ, 그리고 이 개정의 질문에 2026-12-26 에 준 답이다.
* 앞의 글과의 관계. §13 머리말 (`:3979`) 과 §13.1–§13.8 은 고치지 않는다. 이 결정과 다른 문장이 거기 있으면 이 소절의
  읽기를 따른다. 바뀌는 문장의 목록은 §14.1 의 2026-12-25 행이다.
* 줄 번호. §13.9–§13.11, §14.1 과 §14.3 의 2026-12-25 행, §14.5, 그리고 세 표시 소절 (Phase 3 §17.13, Phase 4 §14.6,
  Phase 9 §12.10) 의 줄 번호는 모두 base `13d5a63` 의 줄이다. `git show 13d5a63:<path>` 로 읽는다. 앞 소절의 글은 저마다
  더 앞의 base 를 쓴다. 그래서 같은 줄의 번호가 다르다: STOP S4 의 행은 §13.6 에서 `:3028` 이고 여기서는 `:4065` 다.
  파일 이름 없는 `:N` 은 같은 행이나 같은 문단에서 바로 앞에 적은 파일의 줄이고, 앞에 적은 파일이 없으면 이 파일의
  줄이다.

**이 소절에서 쓰는 말.**
* **rig 관계** 는 한 카메라가 같은 순간에 낸 이미지들 사이의 상대 회전과 상대 위치다. 파노라마 하나에서 자른 crop 들이
  그렇고, 스티칭하지 않은 앞뒤 렌즈의 화상도 그렇다. minegs 는 이 관계를 미리 알고 `rig_config.json` 에 적어 COLMAP 에
  넘긴다. 그 값을 **설정값** 이라고 부른다.
* **mapper** 는 이미지들에서 카메라 자세와 3D 점을 처음 만드는 COLMAP 명령이다. global 과 incremental 두 가지가 있다.
  **BA** (bundle adjustment) 는 자세와 점을 함께 고쳐 재투영 오차를 줄이는 계산이다.
* **이중 어안 영상** 은 360 카메라의 앞뒤 렌즈가 찍은 둥근 화상 둘이, 한 장의 파노라마로 이어 붙이기 (스티칭) 전 그대로
  한 프레임에 나란히 든 영상이다.
* **스캐너 보조** 는 영상으로 만든 데이터셋을 스캐너 점군의 깊이로 감독하는 학습이다. 정확한 정의와 딸린 말은 §13.11 에
  있다.
* **단계 PR** 의 이름. V1 후속 2 는 360 rig 관계와 초점 진단을, "P10-37 의 단계 PR" 은 이중 어안 입력을 구현한다. M3 는
  셋으로 나뉜다: M3-a 는 깊이 감사, M3-s 는 스캐너 보조 학습, M3-b 는 센서 비교다. 이 소절에서 접미사 없는 "M3" 는 셋
  모두를 가리킨다.

**촬영 번호.** 이 개정부터 촬영은 실제 순서로 센다. 3차 촬영은 2026-12-21 에 끝났고 그 태그는 2차와 같은
tagStandard41h12 였다 (PO 답 2026-12-26, §13.10). 그런데 이 문서의 앞 소절과 다른 문서는 아직 하지 않은 다음 촬영을
"3차" 라고 불렀다. 그 글은 고치지 않고 아래처럼 읽는다. 줄의 목록은 §14.1 의 RD71 이다.
* 4차로 읽는 말. "3차 촬영", "3차 인쇄", "3차 자료", "3차 run", "3차 전", "3차 자료 처리 전" 은 모두 4차 촬영과 그
  자료를 말한다. PO 의 2026-12-20 문구 "3차 촬영부터 tag36h11 로 다시 인쇄한다" 도 PO 의 답대로 4차로 읽는다. 이
  저장소의 "3차" 가운데 이미 있는 자료를 가리킨 곳은 없다 **[ran]** (grep).
* 그대로 읽는 말. "1차" 와 "2차" 는 이미 있는 자료를 말한다. AC-15 의 범위도 1차와 2차의 360 스틸 그대로다 (Q5 (b)).
* 떼는 판. "2차의 41h12 판은 3차 전에 뗀다" (`:4532`) 는 이렇게 읽는다: 2차와 3차에 쓴 41h12 판을 4차 촬영 전에 모두
  뗀다. 한 촬영 안에서 family 를 섞지 않는다는 규칙은 그대로다.
* 3차 자료의 태그. S4 를 닫은 문구는 2차 자료의 태그를 minegs 밖에서 처리한다고 정했다. 3차의 태그도 같은 family 라서
  같게 다룬다. `ingest tags detect`, `site tag-sheet`, site.yaml 은 tagStandard41h12 를 exit 2 로 거부한다 **[ran]**
  (`family_41h12`). 그래서 3차 자료로는 DatumRecord 도, Phase 10 의 태그 정합도, 비교 표도 만들 수 없다. 이 거부는 풀지
  않는다.
* 3차 자료로 할 수 있는 것. 태그를 읽지 않는 명령은 그대로 돈다: K2 점군 가져오기 (AC-19), E57 의 inventory 와 pano-map
  (AC-9), reference cloud 의 메모리 (AC-11), 360 SfM 과 그 관계 기록 (AC-17), 이중 어안 입력의 개발과 진단, 어두운
  화소의 비율 (P10-41), Phase 9 의 시각용 경로. 여기서 나온 값은 개발과 진단의 기록이고 센서 비교의 결과가 아니다.
* 수를 고정하는 때. 앞 개정은 새 수를 "3차 자료 전에" 고정한다고 적었다 (`:4464`, `:4609`, `:4779`, `:4970`). 그 때는
  4차 촬영 전이다. 이 개정의 새 수도 모두 4차 촬영 전에 고정한다. 그때까지 3차 자료를 보고 수를 옮겨도 된다는 뜻은
  아니다. PO 문구 "현장 자료를 보고 임계값을 바꾸지 않는다" 는 3차 자료에도 그대로 걸린다. 창 방식의 10 fps 는 실제 3차
  촬영의 다음 날 (2026-12-22) 에 PO 가 답한 수이지만, 자료에서 온 것이 아니라 Q48 의 선택지에 있던 예다 (`:4665`)
  **[read]**. 이 계약에서 3차 자료로 한 실험에서 온 수는 PO 가 직접 정한 어두운 영역의 값뿐이다 (아래 STOP 표의 S5).

PO 의 말 (2026-12-25, 메시지의 문구 그대로). 2026-12-26 의 답은 §13.10 에 그대로 있다. 앞의 한 문단은 #42 의 충돌과 CI,
#41·#42 의 PQ 에 대한 것이라 뺐다. 그 가운데 PQ 에 관한 문장은 §13.10 이 인용한다.

> #42 merge 뒤 문서만 고치는 계약 개정 PR 을 연다 (claude/contract-realdata-2):
> - P10-36: 360 rig 관계 (crop 사이, 렌즈 사이) 를 BA 에서 고정하고, 결과에서 바뀌지 않았는지 검사한다.
>   COLMAP 4.0.4 옵션 이름은 probe 로 확인한다. TH10 값은 그대로 둔다.
> - P10-37: 이중 어안 360 영상 입력 (렌즈별 fisheye 모델, 렌즈 rig 고정, 렌즈 마스크).
> - P10-38: 360+휴대폰 조합은 보류한다. 초점거리 진단만 남긴다.
> - P10-39: M2 (K2) 를 M3 앞으로 당긴다. map.las 는 LAS 1.2, 점 형식 3, 지역 좌표 (m) 다.
>   P10-12 의 조건이 채워졌으니 numpy<2 dry-run 뒤 k2 extra 를 더한다.
> - P10-40 (새): 360·영상 데이터셋에 스캐너 점군 깊이 감독을 쓰는 경로. image-only 경로의 거부
>   (build_tls_projection) 는 그대로 두고, "스캐너 보조" 로 구분되는 별도 source 로 설계한다.
>   감독에 쓴 스캔과 평가 기준 스캔은 달라야 하고, 같으면 거부한다.
> - P10-41 (새): M3 표면 편차를 바닥·벽·천장과 어두운 영역으로 나눠 낸다. 전체 값만 내지 않는다.
> - P10-42 (새): 사진 밝기 전처리는 보류한다. 조명 맞춤 실험이 끝난 뒤 정한다.
> - P10-34 의 깊이 감사 (M3-a) 는 M2 다음 첫 작업으로 둔다.
> 근거 (minegs 밖 Brush 실험, 한 장소): 등짐 K2 사진의 조명 맞춤 전후로 SSIM 은 거의 같고 바닥 오차는
> 324 / 72 mm. K2 표면에서 시작해도 바닥 오차가 학습 중 19 → 54 mm 로 커졌다.
> 금지: 현장 자료를 보고 임계값을 바꾸지 않는다. 실데이터·좌표를 commit 하지 않는다. merge 는 내가 한다.

인용 안의 근거 수치는 minegs 밖 값이고 이 저장소에서 확인 불가다. 어떤 통계인지, 무엇을 기준면으로 쟀는지도 문구에 없다.
이 계약은 이 수치를 규칙, 임계값, 테스트의 기대값에 쓰지 않는다.

**결정별 지도.** 결정마다 고치거나 읽는 절, 코드 위치, 테스트의 자리다. 칸에는 참조만 둔다. 코드의 줄 목록은 §14.1 의
2026-12-25 행에 있다. 이름 있는 기존 테스트 변경은 아래 **이름 있는 테스트 변경** 목록에 있다. 파일 이름 없는 절 번호는
이 문서의 절이다.

| 결정 | 고치거나 읽는 계약 절 | 코드 위치 (단계 PR) | 새 테스트 | 단계 |
|---|---|---|---|---|
| P10-36 | Phase 3 §4.2, §6, §13 (표시 §17.13); Phase 9 §5.4, §6 (표시 §12.10); §5.1 의 TH9·TH10, §6.4, §8.2, §13.6 의 "TH10" | `minegs/ingest/video/sfm/`, `minegs/ingest/video/rig.py`, `minegs/tags/tagset.py`, `minegs/visual/run.py`, `minegs/cli/ingest.py` (V1 후속 2) | Phase 3 T56–T63, P10-T148, Phase 9 V-T76 | 이 PR, V1 후속 2; AC-15 는 그 앞 |
| P10-37 | Phase 3 §4.1, §4.2, §5, §7, §8, §13 (표시 §17.13); §5.1 의 TH2·TH7–TH10; AD-9, §6.4, §8.2, §8.4; 그대로 둠: AD-10, AD-17, AD-24, Phase 9 §1·§4.2·§15.2 (§12.10), Phase 4 §2.2 | `minegs/ingest/video/`, `minegs/ingest/common/`, `minegs/tags/`, `minegs/dataset/`, `minegs/train/supervision/`, `minegs/eval/`, `minegs/site/records.py`, `minegs/cli/`, `minegs/visual/records.py` (P10-37 의 단계 PR); 정합 검사 라이브러리의 거부 하나 (P10-37 의 단계 PR 과 M1b 가운데 나중) | Phase 3 T66–T78, P10-T149, P10-T150, Phase 9 V-T77 | 이 PR, P10-37 의 단계 PR, M1b |
| P10-38 | §13.6 의 "P10-32"; Phase 3 §17.9 (표시 §17.13); Phase 9 §12.8 (표시 §12.10); §6.14, §6.17 | 초점 진단: `minegs/ingest/video/`, `minegs/ingest/common/` (V1 후속 2). `combined` 의 거부: 비교 명령 (M3-b, M4) | Phase 3 T64·T65, P10-T178, P10-T194 | 이 PR, V1 후속 2, M3-b, M4 |
| P10-39 | §1.5, §2.7, §6.1, §6.7, §6.11, §6.12, §7.1, §8.5, §10.2, §13.3 의 S3, §13.4, §13.7 | `ingest k2 cloud`·`ingest k2 register` (새), `minegs/site/load.py`, `minegs/core/publish.py`, `pyproject.toml`, `.github/workflows/ci.yml` (M2); 기준의 생산 레코드와 centerline 투영 (M3-a) | P10-T151–P10-T160, P10-T165 | 이 PR, M2, M3-a |
| P10-34 의 자리 | §1.5, §13.6 의 "P10-34" 와 단계 PR 표, §13.7 | 감사의 설계는 바뀌지 않음 (M3-a) | P10-T164, P10-T165 | M3-a |
| P10-40 | Phase 4 AD-3 규칙 7, §4, §5.2, §7 (표시 §14.6); AD-15, AD-18, TH16, TH23, TH30, TH31, §6.1, §6.14, §6.17, §7.2, §13.6 의 "P10-35", §13.7 | `minegs/train/supervision/`, `minegs/cli/dataset.py`, `minegs/eval/`, `minegs/e2e/runner.py`, 새 모듈 (M3-s); 비교 표의 목록 (M3-b, M4) | P10-T159 (구조), P10-T166–P10-T177, P10-T179–P10-T181, P10-T195 | 이 PR, M2 (구조), M3-s, M3-b, M4 |
| P10-41 | AD-18, TH28, §6.1, §6.14, §7.1, §8.6, §10.2 의 G1-M3, §13.6 의 "P10-35", §13.7 | 부분을 나누는 함수와 감사 (M3-a), 비교 표와 `site dark-masks` 와 장면 깊이 (M3-b), `dark_masks` 핀의 구조 (M2) | P10-T159 (구조), P10-T161–P10-T164, P10-T182–P10-T193, P10-T196 | 이 PR, M2 (구조), M3-a, M3-b |
| P10-42 | 그대로 둠: P10-7, P10-24, Phase 4 AD-7, ARCHITECTURE `docs/ARCHITECTURE.md:266` | 없음 | 없음 | 기록만 |

**결정 표.** "이 계약의 읽기" 열은 결정별 문단의 요약이다. PO 문구에도 2026-12-26 의 답에도 없는 내용은 모두 기본값이다.
그 PO 확인 번호는 각 문단의 첫머리에 있다. 다른 선택지는 **PO 확인** 표에 있다. 단계 열에서 PO 문구가 정한 것은 M2 를 M3
앞에 두는 것과 M3-a 를 M2 다음에 두는 것이고, 나머지는 기본값이다 (PO 확인 Q63, Q65, Q79).

| # | 항목 | 결정 (2026-12-25, PO 문구) | 이 계약의 읽기 | 근거 | 단계 |
|---|---|---|---|---|---|
| P10-36 | 360 rig 관계 | 360 rig 관계 (crop 사이, 렌즈 사이) 를 BA 에서 고정하고, 결과에서 바뀌지 않았는지 검사한다. COLMAP 4.0.4 옵션 이름은 probe 로 확인한다. TH10 값은 그대로 둔다. | global mapper 에는 관계를 지키는 옵션이 없다. 그래서 mapper 뒤에 설정값을 되돌리고 관계를 고정한 BA 를 한 번 더 돌린다. SfM 단계가 결과를 검사하고, 바뀌었으면 거부한다 | global mapper 는 BA 앞에서 관계를 다시 추정한다. 합성 장면 둘에서 0.156° 와 0.364° 어긋났다 **[ran]** (`rig_stages`) | 이 PR, V1 후속 2, P10-37 의 단계 PR (렌즈 사이) |
| P10-37 | 이중 어안 360 입력 | 이중 어안 360 영상 입력 (렌즈별 fisheye 모델, 렌즈 rig 고정, 렌즈 마스크). | RICOH THETA Z1 의 합치지 않은 원본 영상 파일 하나와, PO 가 카메라와 해상도마다 하나씩 주는 렌즈 보정 파일을 받는다. 앞 렌즈는 필수이고 뒤 렌즈는 선택이다 (여기까지 PO 답 2026-12-26). 이 입력은 새 kind `dual_fisheye` 로 받고 `--kind video360` 의 거부는 그대로 둔다. 태그와 학습에는 렌즈마다 자른 pinhole crop 을 쓴다. SfM 자체 보정 파일로 만든 결과는 claim 과 비교 표에 들어가지 못한다 | 지금은 이중 어안이라는 증거가 있는 영상 파일을 `--kind video360` 이 거부하고 (Phase 3 §17.10), 그것을 받는 다른 입력이 없다 **[read]**. 실제 Z1 파일 셋도 그렇게 거부됐다 (PO 가 준 결과, §13.10) | 이 PR, P10-37 의 단계 PR, M1b |
| P10-38 | 360+휴대폰 조합 | 360+휴대폰 조합은 보류한다. 초점거리 진단만 남긴다. | 취소가 아니라 보류다. P10-32 의 규칙과 merge 된 코드는 그대로 두고 어느 PR 도 조합을 구현하지 않는다. 비교 명령은 비어 있지 않은 `combined` 를 거부한다 | PO 문구 | 이 PR, V1 후속 2 (초점 진단), M3-b, M4 |
| P10-39 | K2 의 순서와 형식 | M2 (K2) 를 M3 앞으로 당긴다. map.las 는 LAS 1.2, 점 형식 3, 지역 좌표 (m) 다. P10-12 의 조건이 채워졌으니 numpy<2 dry-run 뒤 k2 extra 를 더한다. | M2 는 K2 점군만 가져온다. LAS 헤더에 단위 기록이 없으면 `--unit m` 을 적을 때만 받고 "사람이 선언한 단위" 로 남긴다. 헤더가 미터가 아니면 거부한다. 파일은 나눠 읽는다. M3 에 쓰는 K2 는 통제 태그로 스케일을 먼저 잰다 (TH20). PO 의 답은 실측 거리로 재는 길도 들었고, 그 길을 두지 않는 것은 기본값이다 (PO 확인 Q88) | PO 문구와 PO 답 2026-12-26 (§13.10). dry-run 은 네 경우 모두 풀렸다 **[ran]** (`k2_dry_run`) | 이 PR, M2, M3-a |
| P10-34 의 자리 | 깊이 감사의 순서 | P10-34 의 깊이 감사 (M3-a) 는 M2 다음 첫 작업으로 둔다. | 감사의 설계는 그대로다. 감사가 내는 표면 지표도 부분별로 낸다. M3-a 는 M1b 도 기다린다 | 감사와 M3 표면 편차는 같은 지표를 쓴다 (`:4715`) **[read]** | M3-a |
| P10-40 | 스캐너 점군 깊이 감독 | 360·영상 데이터셋에 스캐너 점군 깊이 감독을 쓰는 경로. image-only 경로의 거부 (build_tls_projection) 는 그대로 두고, "스캐너 보조" 로 구분되는 별도 source 로 설계한다. 감독에 쓴 스캔과 평가 기준 스캔은 달라야 하고, 같으면 거부한다. | 새 출처 `scanner_assisted` 다. 이 site 에서 감독에 쓸 수 있는 스캔은 K2 하나다. 그 결과는 센서 행과 다른 목록에 둔다. 설계는 §13.11 이다 | PO 의 근거 문장 (위 인용): minegs 밖 값, 이 저장소에서 확인 불가. 지금 영상 데이터셋에 붙일 수 있는 깊이는 SfM 점의 깊이뿐이다 (`minegs/train/supervision/build.py:383-387`) **[read]** | 이 PR, M2 (구조), M3-s, M3-b, M4 |
| P10-41 | 표면 편차의 부분 | M3 표면 편차를 바닥·벽·천장과 어두운 영역으로 나눠 낸다. 전체 값만 내지 않는다. | 바닥·벽·천장은 reference 의 면 방향으로 정하고 모든 센서에 같게 쓴다. 어두운 영역은 기준 촬영의 원본 사진에서 어두운 화소다. 마스크를 한 번 만들어 모든 모델에 같게 쓰고, 중앙 깊이로 만든 점의 오차를 따로 낸다 | 어두운 영역의 정의는 PO 답 2026-12-26 (§13.10). PO 의 근거 문장 (위 인용): minegs 밖 값, 이 저장소에서 확인 불가. 합성에서 바닥만 50 mm 와 300 mm 낮춘 두 표면은 전체 중앙값으로 구별되지 않았다 **[ran]** (`parts_exp3`) | 이 PR, M2 (구조), M3-a, M3-b |
| P10-42 | 사진 밝기 전처리 | 사진 밝기 전처리는 보류한다. 조명 맞춤 실험이 끝난 뒤 정한다. | 기록만 한다. PO 가 다시 열 때까지 어느 PR 도 그런 코드나 옵션을 더하지 않는다 | PO 의 근거 문장 (위 인용): minegs 밖 값, 이 저장소에서 확인 불가 | 기록만 |

**P10-36.** PO 문구: "360 rig 관계 (crop 사이, 렌즈 사이) 를 BA 에서 고정하고, 결과에서 바뀌지 않았는지 검사한다. COLMAP
4.0.4 옵션 이름은 probe 로 확인한다. TH10 값은 그대로 둔다." 이 문구 밖의 세부는 모두 기본값이다 (PO 확인 Q52–Q56).

* 먼저 알릴 사실. BA 옵션만으로는 관계가 고정되지 않는다. COLMAP 4.0.4 의 `global_mapper` 는 BA 에서 이미 관계를
  고정한다. 옵션 `--GlobalMapper.ba_refine_sensor_from_rig` 의 기본값이 0 이다 **[ran]** (`colmap global_mapper -h`).
  관계는 BA 보다 앞에서 바뀐다. 첫 계산인 회전 평균 (rotation averaging) 은 설정한 상대 위치를 지우고 상대 회전까지 다시
  추정한다. 다음 계산인 전역 위치 추정 (global positioning) 은 상대 위치를 다시 추정한다. BA 는 그렇게 바뀐 값을 고정할
  뿐이다 **[read]** (COLMAP 4.0.4 소스 `src/colmap/estimators/rotation_averaging.cc:520-528`,
  `src/colmap/estimators/rotation_averaging_impl.cc:119-133`, `src/colmap/estimators/global_positioning.cc:244-262`).
  합성 장면 둘에서 회전 평균까지만 돌린 모델은 설정값과 0.156° 와 0.364° 어긋났고, 끝까지 돌린 모델도 같은 값만큼
  어긋났다. 둘째 장면에서 위 옵션을 0 으로 적어 넘겨도 0.364° 였다 **[ran]** (`rig_stages`). 4.0.4 의 `global_mapper`
  에는 이 재추정을 막는 옵션이 없다 **[read]**. 그래서 아래 규칙은 mapper 뒤에 단계를 더해 PO 문구의 "BA 에서 고정" 을
  이룬다.
* 확인한 옵션 이름. 셋 다 COLMAP 4.0.4 의 도움말에서 읽었다 **[ran]**.

  | 명령 | 옵션 | 4.0.4 의 기본값 | 이 결정에서 |
  |---|---|---|---|
  | `global_mapper` | `--GlobalMapper.ba_refine_sensor_from_rig` | 0 (고정) | 넘기지 않는다. 0 으로 적어도 결과가 같고, 4.1.0 의 소스에는 이 이름이 없다 **[read]** |
  | `mapper` (incremental) | `--Mapper.ba_refine_sensor_from_rig` | 1 (풀림) | 0 을 넘긴다 (⑤) |
  | `bundle_adjuster` | `--BundleAdjustment.refine_sensor_from_rig` | 1 (풀림) | 0 을 넘긴다 (②). 진단 ⑩ 에서만 1 이다 |

* frozen 줄. 고치는 문장은 없다. 거부와 명령이 더해진다.
  * Phase 3 은 한 파노라마의 crop 들이 한 rig 이고 광학 중심을 공유한다고 적는다 (`docs/PHASE3_CONTRACT.md:371-372`,
    `:382`). 이 결정은 그 관계가 결과 모델에서도 그대로일 것을 요구한다. Phase 3 의 fail-closed 목록
    (`docs/PHASE3_CONTRACT.md:634-666`) 에 거부가 더해진다 (④·⑦·⑨). 표시는 Phase 3 §17.13 이다.
  * Phase 9 는 video360 의 SfM 옵션을 두고 "옵션은 그대로 쓴다 (바꾸려면 계약 개정)" 라 하고
    (`docs/PHASE9_CONTRACT.md:1025-1026`), "mapper 는 global 이다" 라고 적는다 (`docs/PHASE9_CONTRACT.md:1039-1040`). 두
    문장은 그대로 참이다. mapper 와 그 옵션은 바뀌지 않고 mapper 뒤의 명령이 더해진다. 그 추가가 앞 문장이 말하는 계약
    개정이다. 표시는 Phase 9 §12.10 이다.
  * TH9·TH10 의 값 (`:1572-1573`), TH10 의 식과 거부 메시지 (§13.6 의 "TH10" 문단, `:4269-4296`), triangulate 가
    `rigs.txt` 와 `rig_config.json` 을 읽지 않는다는 규칙 (`:2213-2215`) 은 그대로다.
* 규칙.
  * ① 범위. crop 이 있는 모든 frame set 의 SfM 에 언제나 적용한다. 지금은 kind `video360` 이고, M5 의 `image360_set` 도
    같은 함수를 지난다. Phase 3 의 `ingest video sfm`, e2e, Phase 9 의 `visual run` 은 모두 `run_sfm` 하나를 부르므로
    규칙도 하나다. 끄는 옵션은 두지 않는다. PO 문구의 "렌즈 사이" 는 렌즈가 둘인 입력이 생기는 P10-37 의 단계 PR 이 같은
    검사로 구현한다.
  * ② global mapper 의 경로. mapper 는 global 그대로 두고 그 뒤에 두 단계를 더한다. 먼저 `rig_configurator` 가 설정값을
    완성된 모델에 다시 적는다. 이어 `bundle_adjuster` 가 관계를 고정한 채 카메라 위치와 점을 다시 맞춘다. 명령 순서는
    아래와 같다.

    ```text
    1 feature_extractor
    2 rig_configurator    database 에 설정값을 적음 (지금과 같음)
    3 sequential_matcher  또는 고른 matcher (지금과 같음)
    4 global_mapper       --output_path mapper
    5 rig_configurator    --database_path database.db --rig_config_path rig_config.json
                          --input_path mapper/0 --output_path sparse/0
    6 bundle_adjuster     --input_path sparse/0 --output_path sparse/0 --BundleAdjustment.refine_sensor_from_rig 0
    7 model_converter     sparse/0 을 TXT 로 (지금과 같음)
    8 bundle_adjuster     --input_path sparse/0 --output_path free_rig/0 --BundleAdjustment.refine_sensor_from_rig 1  (진단 ⑩)
    9 model_converter     free_rig/0 을 TXT 로                                                              (진단 ⑩)
    ```

    이 목록에는 더해지거나 눈여겨볼 인자만 적었다. 1–4 번의 `--database_path` 와 `--image_path` 같은 나머지 인자는
    지금과 같다. 5 번의 `--database_path` 는 모델만 고칠 때도 COLMAP 4.0.4 의 필수 인자이고, 없으면 exit 1 이다 (COLMAP
    4.0.4 소스 `src/colmap/exe/database.cc:132`) **[ran]**.

    BA 가 따로 필요한 까닭은 관계만 되돌리면 카메라 위치가 옛 관계에 맞춰진 채 남기 때문이다. 합성 장면에서 참 위치에
    맞춰 잰 카메라 중심의 오차 (rms) 는 mapper 뒤 6.2–6.4 mm, 5 번 뒤 1.2 mm, 6 번 뒤 0.22–0.23 mm 였다 **[ran]**
    (`rig_fix`). 400 px crop 240 장의 이 장면에서 5·6 번은 13–30 s, 8·9 번은 18 s 가 더 걸렸다 (CPU 2 thread) **[ran]**.
  * ③ 내부표정 K. `--fix-intrinsics` 를 준 실행은 6 번 명령에도 `--BundleAdjustment.refine_focal_length 0`,
    `--BundleAdjustment.refine_principal_point 0`, `--BundleAdjustment.refine_extra_params 0` 을 넘긴다. Phase 10 의
    측정 경로 (AC-7, `:2674-2677`) 와 `visual run` 이 이 경우다. `--fix-intrinsics` 를 주지 않은 실행에서는 5 번 명령이
    K 도 CropRecord 의 값으로 되돌린다. `rig_config.json` 에 crop 의 K 가 적혀 있고, `rig_configurator` 가 모델의
    카메라를 그 값으로 덮어쓰기 때문이다 (COLMAP 4.0.4 소스 `src/colmap/scene/rig.cc:360-373`,
    `minegs/ingest/video/rig.py:120-121`) **[read]**. 그 뒤 6 번 BA 가 그 값에서 K 를 다시 추정한다. mapper 가 추정한 K
    는 쓰이지 않는다. 이 경우는 돌려 보지 않았다.
  * ④ 재구성이 하나일 것. 실제 실행에서 mapper 가 쓴 모델 디렉터리를 센다. 자리는 global 이면 `mapper/`, incremental
    이면 `sparse/` 이고, `cameras.bin` 이나 `cameras.txt` 가 든 디렉터리를 모델 하나로 센다. 모델이 둘 이상이거나 이름이
    `0` 이 아니면 exit 2 다. `--component` 를 주어도 같다. 뒤의 명령이 `0` 번만 옮기거나 TXT 로 바꾸므로 다른 조각을
    고를 길이 없기 때문이다. 모델이 하나도 없으면 지금의 거부가 그대로 나온다.
    * 이 규칙이 따로 필요한 까닭. 지금의 거부 (`minegs/ingest/video/sfm/run.py:172-181`) 는 실제 COLMAP 의 둘째 재구성을
      보지 못한다. `enumerate_components` 는 TXT 파일이 있는 디렉터리만 세는데 (`minegs/ingest/video/sfm/run.py:45-54`),
      COLMAP 은 모델을 binary 로 쓰고 minegs 는 `0` 번만 TXT 로 바꾸기 때문이다 **[read]**. `1` 에 binary 만 든 시험
      디렉터리에서 이 함수는 `0` 하나만 돌려주었다 **[ran]**. Phase 9 가 이미 적어 둔 구멍이다 (O-11,
      `docs/PHASE9_CONTRACT.md:3047`).
    * COLMAP 4.0.4 의 global mapper 는 재구성을 하나만 낸다 (소스 `src/colmap/controllers/global_pipeline.cc:89-131`)
      **[read]**. incremental mapper 는 여럿을 낼 수 있다. P10-37 은 incremental mapper 만 쓰므로 이 거부가 그 입력에서
      특히 필요하다.
  * ⑤ incremental mapper 의 경로. 사용자가 `--mapper incremental` 을 고른 실행은 mapper 에
    `--Mapper.ba_refine_sensor_from_rig 0` 을 넘긴다. 넘기지 않으면 관계가 움직인다. 시차가 없는 합성 장면 셋에서
    0.007–0.019° 움직였고, 0 을 넘기면 1e-13° 아래였다 **[ran]** (`rig_fix`). minegs 는 어느 경우에도 mapper 를 조용히
    바꾸지 않는다.
  * ⑥ 검사. `run_sfm` 은 쓸 재구성을 고른 뒤, 레코드를 쓰기 전에 관계를 검사한다. 근거는 결과 모델의 `images.txt` 와
    frame set 의 CropRecord 다. `images.txt` 는 `model_sha256` 안에 있고 뒤의 모든 단계가 읽는 파일이다. 등록 crop 은
    `images.txt` 에 있는 crop 이다. 파노라마마다 CropRecord 순서의 첫 등록 crop 을 기준으로 (TH10 의 기준과 같다),
    나머지 등록 crop 의 상대 회전과 중심을 CropRecord 의 yaw·pitch 로 계산한 값과 비교한다.
  * ⑦ 검사의 허용치. 회전 차이는 1e-6° 이하, 중심 차이는 연속한 등록 파노라마 사이 간격 중앙값의 1e-6 배 이하여야 한다.
    간격은 TH9 와 같은 정의다. 하나라도 넘으면 exit 2 이고 `sfm.json` 을 쓰지 않는다. 메시지는 두 최댓값, 그 crop 의
    이름, 두 허용치, COLMAP 의 판을 적는다. 실패한 `run_sfm` 은 자기가 만든 디렉터리를 지우므로
    (`minegs/ingest/video/sfm/run.py:125-133`) 값은 메시지에만 남는다.
  * ⑧ 1e-6 의 근거. 이 수는 정확도의 임계값이 아니라 텍스트 저장의 반올림을 넘기기 위한 값이다. 정확한 관계를 COLMAP 과
    같은 17 자리 텍스트로 적고 다시 읽은 차이는 최대 1.2e-13° 와 간격의 1.3e-10 배였다 **[ran]** (`rig_roundtrip`).
    mapper 가 관계를 실제로 바꾼 실행에서 가장 작은 변화는 0.007° 와 0.0013 배였다 **[ran]** (`rig_fix`). 1e-6 은 두 값
    사이에 있다. TH 행이 아니므로 `thresholds_id` 는 그대로다.
  * ⑨ 검사를 하지 못하는 경우. 등록된 파노라마가 둘보다 적거나, 간격이 0 이거나, 등록 crop 이 둘 이상인 파노라마가
    없으면 실제 실행은 exit 2 다. 대체 실행 (테스트가 COLMAP 대신 넣는 모델, `real_sfm_execution: false`) 은 값을 재서
    적되 판정은 `not_judged` 이고 거부하지 않는다. TH10 의 거부를 시험하는 테스트가 crop 을 일부러 돌린 모델을 넣기
    때문이다 (P10-T18, P10-T125, P10-T126). `real_sfm_execution` 은 `run_sfm` 이 스스로 정하므로
    (`minegs/ingest/video/sfm/run.py:157-163`), 실제 실행이 `not_judged` 를 갖는 길은 없다. 대체 실행에서 잴 수 없는
    값은 null 이고 사유를 적는다. 등록된 파노라마가 둘보다 적으면 `fewer_than_two_registered_parents`, 간격이 0 이면
    `zero_median_step` 이고 (지금의 360 검사와 같은 낱말이다, `minegs/tags/rig360.py:88-89`), 등록 crop 이 둘 이상인
    파노라마가 없으면 `no_parent_with_two_crops` 다.
  * ⑩ 진단 `free_ba`. 관계를 고정하면 TH9 와 TH10 이 0 근처가 된다. 그러면 스티칭 시차 (두 렌즈의 중심이 달라 생기는
    어긋남) 나 잘못된 설정값을 보여 주는 값이 없어진다. 그래서 고정한 결과에서 출발해 관계만 풀고 BA 를 한 번 더 돌린 뒤
    (8·9 번, incremental 경로에서도 같다), 관계가 얼마나 움직였는지를 적는다. 이때 K 는 언제나 고정한다. 값은 기록만
    하고 한계와 판정을 두지 않으며, 레코드에 `rig_relation.free_ba` 로 남는다. `free_rig/` 의 모델은 어느 단계도 읽지
    않는다. 8·9 번 명령이 0 이 아닌 값으로 끝나면 다른 COLMAP 명령처럼 exit 2 다. 합성 장면에서 시차가 없는 둘은
    0.011–0.016°, 렌즈 간격 4 cm 의 시차를 넣은 하나는 0.14° 움직였다 **[ran]** (`rig_free_ba`). 장면이 셋뿐이라 이
    값으로 한계를 정하지 않는다.
  * ⑪ 검사가 보여 주지 않는 것. ② 의 경로에서는 5 번 명령이 관계를 설정값으로 되돌리므로 ⑥ 의 검사는 구성상 통과한다. 6
    번 BA 를 빼먹어도 통과한다. BA 가 돌았다는 증거는 검사가 아니라 `SfmRecord.commands` 에 남는 실제 실행 목록과,
    COLMAP 명령이 0 이 아닌 값으로 끝나면 멈추는 지금의 거부다 (`minegs/ingest/video/sfm/base.py:101-111`) **[read]**.
    검사가 잡는 것은 5 번이 빠진 실행, incremental 에 옵션이 빠진 실행, 옵션을 무시하는 COLMAP 판이다.
  * ⑫ TH10 과 AC-15. TH10 의 값 0.5° 와 식과 판정은 그대로다. 다만 이 규칙 뒤의 실제 실행에서 TH10 은 0 근처 (합성
    장면에서 1e-13° 아래 **[ran]** `rig_fix`) 가 되어, 측정이 아니라 자기 확인이 된다. 그래서 AC-15 (`:4539-4540`) 의
    재측정은 PO 가 #42 뒤의 main 에서 돌리고 commit 을 함께 적는다. V1 후속 2 의 merge 는 이 측정을 기다린다 (PO 확인
    Q53). PO 가 그 질문에 (b) 로 답하면 merge 는 기다리지 않고, 나중에 V1 후속 2 바로 앞의 commit 을 checkout 해 돌린다.
    그때도 같은 측정이다. 그 단계 PR 뒤의 실제 360 실행에서는 AC-17 이 `free_ba` 를 적는다.
  * ⑬ 옛 360 SfM. `ingest tags triangulate --sfm` 은 실제 실행의 360 SfM 레코드에 `rig_relation.verdict: "unchanged"` 가
    없으면 exit 2 로 거부한다. 이 결정 앞에 만든 SfM 이 그렇다. 메시지는 `ingest video sfm` 을 다시 돌리라고 적는다. 이
    거부는 TH7–TH10 의 한 줄과 판정 (Q51) 뒤에 두고, 그 한 줄과 기존 메시지는 바이트 그대로다. 대체 실행은 지금처럼
    지나간다.
  * ⑭ 기록. SfmRecord 1.1 이 `rig_relation` 을 담는다. 필드는 아래 **레코드 버전** 의 필드 목록에 있다. 허용치를 넘은
    실제 실행은 레코드를 쓰지 않으므로 verdict 에 "changed" 라는 값은 없다. `SfmRecord.options` 에는 rig 설정이 있을
    때만 `rig_relation: "fixed"` 가 더해진다. `visual run` 은 재개할 때 video360 에서만 이 키를 비교한다. 그래서 이 결정
    앞의 video360 작업 폴더는 SfM 단계가 "differs" (exit 2, 지우지 않음) 이고, video 와 image_set 작업 폴더는 그대로
    이어진다.
* 한계.
  * 스티칭한 파노라마는 중심이 하나라고 두지만 실제 두 렌즈의 중심은 다르다. THETA 의 입사동은 가운데에서 9.8–13.6 mm
    떨어져 있다 (`docs/PHASE9_CONTRACT.md:368`) **[read]**. 이때 고정한 관계는 실제와 다른 모델이고, 그 차이는 카메라
    자세와 점으로 옮겨 간다. 렌즈 간격 4 cm (THETA 보다 넓다) 를 넣은 합성 장면에서 카메라 중심 오차는 3.7–3.9 mm, 점과
    벽의 거리 중앙값은 16–18 mm 였다. 시차를 뺀 같은 장면은 0.23 mm 와 3.8 mm 이고, 시차가 있는 장면에서 관계를 풀면
    점과 벽의 거리가 10 mm 였다 **[ran]** (`rig_parallax`). 벽이 1.5–2 m 앞인 작은 장면의 값이고 갱도에서 나올 값을
    뜻하지 않는다.
  * `unchanged` 는 COLMAP 이 관계를 바꾸지 않았다는 뜻뿐이다. 스티칭이 바른지, yaw 의 부호가 맞는지, 자세가 정확한지는
    말하지 않는다. 이 값에서 claim 이나 정확도 문구를 만들지 않는다.
  * ② 를 돌려 본 것은 COLMAP 4.0.4 와 합성 장면뿐이다. 4.0.0 과 실제 사진으로는 돌리지 않았다.
    `docker/Dockerfile.gpu:17` 은 4.0.0 을 고정하고, Phase 9 F2 (`docs/PHASE9_CONTRACT.md:3076`) 대로 이 개정도 고치지
    않는다. 그 판이 관계를 지키지 못하면 ⑥ 이 거부한다.
  * `bundle_adjuster` 는 계산이 수렴하지 않아도 0 으로 끝난다 **[read]** (COLMAP 4.0.4 소스
    `src/colmap/controllers/bundle_adjustment.cc:101-106`, `src/colmap/exe/sfm.cc:193-198`). 그 경우는 거부하지 않고
    `sfm.log` 에만 남는다. 또 mapper 안의 BA 는 큰 오차의 영향을 줄이는 손실 함수 (Huber) 를 쓰지만 `bundle_adjuster` 는
    제곱 손실을 쓴다 **[read]**. 실제 사진에서 이 차이가 얼마나 큰지는 모른다 **[inferred]**.
  * ⑬ 의 거부는 triangulate 에만 있다. Phase 3 의 `eval register` 와 `dataset from-sfm` 은 이 결정 앞에 만든 360 SfM 을
    지금처럼 말없이 받는다. Phase 10 의 비교 행은 `sfm_id` 결속 (AD-11, `:1108-1119`) 으로 triangulate 를 지나므로 이
    구멍에 닿지 않고, Phase 3 만 따로 쓰는 경우에 남는다.
  * ④ 는 rig 설정이 있는 실행과 kind `dual_fisheye` 의 실행만 본다. 앞 렌즈만 쓴 `dual_fisheye` 에는 rig 설정이 없지만
    같은 거부를 건다 (P10-37 ⑨). kind `video` 와 `image_set` 의 incremental 실행에는 같은 구멍 (O-11) 이 그대로 남는다.
    이 개정의 범위 밖이라 고치지 않고 보고한다.
* 코드 (V1 후속 2). `minegs/ingest/video/sfm/colmap_global.py:15-52` 와
  `minegs/ingest/video/sfm/colmap_incremental.py:56-93` 이 명령을, `minegs/ingest/video/sfm/base.py:81-112` 가
  `mapper/`·`sparse/0`·`free_rig/0` 폴더를, `minegs/ingest/video/sfm/run.py:136-226` 이 ④·⑥–⑨ 와 기록을 맡는다. 검사는
  `minegs/ingest/video/rig.py` 의 순수 함수로 두어, 설정한 상대 위치가 0 이 아닌 rig (P10-37) 도 처음부터 받게 한다. 그
  밖에 `minegs/ingest/video/sfm/models.py:66-95`, `minegs/tags/tagset.py:329-341` (⑬), `minegs/visual/run.py:197-207`
  (⑭), `minegs/cli/ingest.py:666-675` 를 고친다. 마지막 자리의 `--dry-run` 은 지금 360 frame set 에서도 rig 명령을
  보이지 않는다 **[read]**. 이 PR 은 실제로 돌릴 명령을 그대로 보이게 한다.
* 테스트. 새 것은 Phase 3 T56–T63, P10-T148, Phase 9 V-T76 이다. 실제 COLMAP 4.0.4 에서의 확인은 G1-M1a-360-real 에
  단언을 더해 한다. V-T50 의 video360 은 고치지 않는다. ⑥ 이 `run_sfm` 안에 있어 그 실행도 판정하기 때문이다. 이름 있는
  변경은 아래 **이름 있는 테스트 변경** 목록에 있다. 지킴: `tests/test_visual_run_tools.py:366-371` (global mapper 의
  옵션 넷은 그대로), `tests/test_visual_run.py:232`, `:1372` (`extra`), `tests/test_train_ingest_viz.py:352-359`,
  `tests/test_phase3_crop_rig.py`, `tests/test_phase10_rig360.py` **[read]**.
* 단계. 문장은 이 PR 이고, 코드는 V1 후속 2 (`claude/phase10-v1fu-rig`) 다. M3 이 비교할 360 자료의 SfM 은 그 PR 뒤에
  돌린다. "렌즈 사이" 는 P10-37 의 단계 PR 이다.

**P10-37.** PO 문구: "이중 어안 360 영상 입력 (렌즈별 fisheye 모델, 렌즈 rig 고정, 렌즈 마스크)." PO 는 2026-12-26 에
입력 파일, 렌즈 보정 파일, 앞뒤 렌즈, 자체 보정 파일의 쓰임을 답했다 (§13.10). 그 답에서 온 규칙에는 "PO 문구" 나 "PO 답
2026-12-26" 이라고 적었다. 나머지 세부는 모두 기본값이다 (PO 확인 Q59–Q63, Q87).

지금 Phase 3 은 이중 어안이라는 증거가 있는 영상 파일을 `--kind video360` 으로 넣으면 거부한다 (PO 2026-12-22, Phase 3
§17.10). 이 결정은 그 거부를 풀지 않고, 렌즈마다 저마다의 중심을 가진 카메라로 다루는 새 입력을 더한다.

* frozen 줄. 아래 읽기는 새 kind 에만 적용되고, 기존 세 kind 의 동작과 거부는 그대로다. 표시는 Phase 3 §17.13 과 Phase 9
  §12.10 이다.
  * Phase 3 의 카메라 하나 (`docs/PHASE3_CONTRACT.md:359`), 한 파노라마의 crop 이 중심을 공유하고 상대 위치가 0 이라는
    문장 (`docs/PHASE3_CONTRACT.md:382`), kind 셋 (`docs/PHASE3_CONTRACT.md:394`) 은 새 kind 에서 렌즈마다 카메라 하나,
    두 렌즈 사이의 0 이 아닌 상대 위치, 넷째 kind 로 읽는다.
  * Phase 3 은 "COLMAP 은 이름이 어긋난 mask 를 조용히 무시한다" 고 적는다 (`docs/PHASE3_CONTRACT.md:403-404`). 이
    문장은 이미지를 찾지 못한 mask 를 말한 것이고 그대로 참이다. 반대쪽도 있다. COLMAP 4.0.4 는 mask 를 찾지 못한
    이미지를 database 에서 빼고 exit 0 으로 끝난다 **[ran]** (`mask_missing`: 이미지 4 장에 mask 3 장이면 3 장만 남음).
    ⑥ 이 이 경우를 막는다.
  * 정합 검사 라이브러리의 거부 목록 (AD-9 `:1070-1091`, §8.4 `:2240-2248`) 에 거부가 하나 더해진다 (⑯).
    RegistrationRecord 의 1.0 (AD-10 `:1093-1106`) 과, Phase 10 이 claim 을 요구하지 않는다는 것 (AD-17 `:1206-1215`) 은
    바뀌지 않는다.
  * triangulate 와 학습이 pinhole 카메라만 받는다는 규칙 (`:2211`, `docs/PHASE4_CONTRACT.md:141`) 과, M5 의
    `image360_set` 이 이중 어안 스틸을 거부하는 것 (`docs/PHASE10_CONTRACT.md:4043`, `:2426`) 은 그대로다.
* 규칙.
  * ① 이름. frame set 의 새 kind 는 `dual_fisheye` 다. `--kind video360` 의 거부는 메시지까지 바이트 그대로 둔다. 그
    거부를 열어 이 입력을 받으면 PO 가 2026-12-22 에 막은 구멍이 다시 생기고, 그것은 S2 다.
  * ② 받는 파일. PO 문구: "RICOH THETA Z1 의 합치지 않은 원본 MP4 (지금 1920x960, 다음 촬영부터 3840x1920)." 영상 파일
    하나이고, 영상 스트림이 하나이며, 두 렌즈가 한 프레임에 나란히 있고, 파일의 RMKN 상자에 적힌 Image Type 이 2
    (DualFisheye) 여야 한다. 이 증거는 반드시 있어야 한다. 다른 값, 읽을 수 없는 증거, 증거가 없는 파일은 exit 2 이고
    아무것도 쓰지 않는다. PO 가 돌린 결과 1–3차 촬영의 실제 원본 세 개에서 이 값이 읽혔다 (§13.10 의 #41 PQ4). Image
    Type 3 (upright) 도 거부한다. 이름대로라면 프레임마다 화상을 세워 돌린 파일이고, 그런 관계는 고정한 rig 가 아니기
    때문이다 **[inferred]**. 제조사 문서는 3 의 뜻을 더 설명하지 않는다 **[read]**.
  * ③ 받지 않는 파일. 렌즈마다 파일이 따로인 입력 (THETA X 의 `_0`·`_1`, Insta360), 영상 스트림이 둘인 파일, 이중 어안
    사진은 exit 2 이고 메시지가 이 규칙을 짚는다. 받는 형식은 제조사 문서에 근거가 있는 것 하나다
    (`docs/PHASE9_CONTRACT.md:362`, `:365`).
  * ④ 렌즈 보정 파일. PO 문구: "보정 파일은 PO 가 준다. minegs 는 측정 경로에서 자체 보정하지 않는다. 파일이 없으면
    거부한다." `--lens-calibration FILE` 로 JSON 하나를 받고, 주지 않으면 exit 2 다. 파일은 촬영마다가 아니라 카메라와
    해상도마다 하나이고, 담을 것도 PO 가 정했다 (PO 답 2026-12-26). 필드는 아래 **레코드 버전** 의 필드 목록에 있다.
    minegs 는 이 파일을 frame set 에 복사하고 sha256 을 적는다. 빠진 숫자를 채우는 기본값은 하나도 없다. 제조사가 공개한
    렌즈 표는 설계값이고 카메라마다 보정하라고 적혀 있으므로 **[read]** (`theta-api-specs:theta-lens/README.md`), minegs
    는 그 값을 코드·문서·테스트에 넣지 않는다.
    * 쓰는 렌즈. PO 문구: "앞 렌즈는 필수, 뒤 렌즈는 선택이다. 뒤 렌즈가 없으면 앞 렌즈만 쓴다." 파일에서 두 렌즈의
      이름은 `front` 와 `rear` 이고, minegs 는 파일에 있는 렌즈를 모두 쓴다. 앞 렌즈만 쓰려면 `rear` 와
      `rear_from_front` 를 뺀 파일을 준다.
    * 렌즈 화상. 프레임에서 `region` 을 잘라 반시계 방향으로 `rotation_ccw_deg` 만큼 돌린 이미지다. 각은 0, 90, 180, 270
      가운데 하나라서 화소의 자리만 바뀌고 값은 그대로다. `params` 의 여덟 값, 쓸 수 있는 최대 각, 마스크, 축은 모두
      돌린 뒤의 화상에서 잰 것이다. PO 문구: "앞 렌즈는 화면 오른쪽 절반이고 반시계 방향으로 90도 돌린 영상 기준이다."
      그래서 3840 × 1920 영상의 앞 렌즈는 `region` 이 `[1920, 0, 1920, 1920]`, `rotation_ccw_deg` 가 90 이다. 뒤 렌즈의
      자리와 각은 파일에 적힌 대로 쓴다. 아래 표는 `region` 이 `[x0, y0, w, h]` 일 때 렌즈 화상의 점 (u, v) 가 프레임의
      어느 점 (X, Y) 에서 오는지다. 두 좌표 모두 왼쪽 위 모서리에서 재고 첫 화소의 중심이 0.5 다 **[ran]** (`lens_turn`:
      네 각 모두 모든 화소가 맞음).

      | `rotation_ccw_deg` | 렌즈 화상의 폭 × 높이 | X | Y |
      |---|---|---|---|
      | 0 | w × h | x0 + u | y0 + v |
      | 90 | h × w | x0 + w − v | y0 + u |
      | 180 | w × h | x0 + w − u | y0 + h − v |
      | 270 | h × w | x0 + v | y0 + h − u |

    * 화소 중심 규약. `pixel_center` 는 첫 화소의 중심이 0 이면 `integer` (OpenCV 의 규약), 0.5 이면 `half` (COLMAP 의
      규약) 이고 반드시 적는다. minegs 안의 K 는 모두 `half` 를 쓰므로 (AD-6, `:1012-1020`), `integer` 이면 cx 와 cy 에
      0.5 를 한 번 더한다. 그 밖에 고치는 값은 없다.
    * 축. 렌즈 좌표의 x 는 돌린 화상의 오른쪽, y 는 아래쪽, z 는 렌즈가 보는 쪽이다. `rear_from_front` 는 앞 렌즈 좌표의
      점을 뒤 렌즈 좌표로 옮기는 회전과 이동이다: x_rear = R · x_front + t. 이동에서는 방향만 쓰므로 (⑩) 파일은 그
      길이의 단위를 적지 않고, minegs 는 그 길이를 미터로 읽지 않는다.
    * 만든 방법. `method` 는 `checkerboard` 나 `sfm_self_calibration` 이고, 이 낱말이 파일을 어디까지 쓸 수 있는지를
      정한다 (⑯). 파일의 값 가운데 하나라도 SfM 에서 왔으면 `sfm_self_calibration` 이라고 적는다. 두 렌즈 사이의 관계만
      SfM 에서 온 파일도 그렇다 (PO 확인 Q87).
  * ⑤ 보정 파일의 거부. 아래는 모두 exit 2 다.
    * 꼴. 빠지거나 낯선 key, `front` 가 없음, `rear` 와 `rear_from_front` 가운데 하나만 있음, 카메라 모델이
      `OPENCV_FISHEYE` 가 아님, `rotation_ccw_deg`·`pixel_center`·`method` 가 ④ 의 값이 아님.
    * 값. 자리가 프레임 밖이거나 두 자리가 겹침, `front` 의 자리가 프레임의 오른쪽 절반 안이 아니거나 `front` 의
      `rotation_ccw_deg` 가 90 이 아님 (PO 답 2026-12-26), 중심이 렌즈 화상 밖, 최대 각이 0 이하이거나 90° 이상, 최대
      각까지 가는 동안 화상 중심에서의 거리가 늘지 않는 곳이 있음, 회전 quaternion 의 길이가 1 에서 1e-5 넘게 다름,
      이동이 0 이거나 유한하지 않음. 1e-5 는 소수 다섯 자리로 적은 quaternion 까지 받기 위한 값이고, 그 안이면 길이로
      나눠 쓴다.
    * 해상도. 파일에 적힌 영상 크기가 영상 스트림의 크기와 다름. PO 문구: "해상도가 다르면 거부한다." minegs 는 값을
      늘이거나 줄여 맞추지 않는다. `--scale-width` 도 이 kind 에서는 exit 2 다. 영상을 줄여 다른 해상도의 보정 파일에
      맞추는 길이 되기 때문이다 (`minegs/ingest/video/frames.py:22-23`, `:101-102` **[read]**).
  * ⑥ 렌즈 마스크. 이미지마다 마스크를 언제나 쓰고, 렌즈 축에서 잰 각이 `valid_half_angle_deg` (쓸 수 있는 최대 각) 를
    넘는 화소를 가린다. 이 규칙은 화질이 아니라 틀린 광선을 막기 위한 것이다. COLMAP 의 fisheye 모델은 렌즈 축에서 90°
    를 넘는 방향을 투영하지 못하는데, 그 바깥의 화소를 주면 오류 없이 약 57–60° 방향의 광선으로 바꾼다 **[ran]**
    (`lens_fov`, COLMAP 의 fisheye 모델 일곱). 제조사의 렌즈 표는 100° 까지 있다 **[read]**. 그래서 가리지 않으면 방향이
    30° 넘게 틀린 특징점이 들어간다. `check_frameset` 은 이미지와 마스크가 하나씩 짝인지 두 방향으로 검사하고, 하나라도
    없으면 exit 2 다.
    * PO 가 주는 마스크. PO 문구: "렌즈별 마스크도 입력으로 받는다." 촬영자와 삼각대처럼 렌즈에 늘 보이는 것을 가리는 데
      쓴다. `--lens-mask front=FILE` 로 주고 뒤 렌즈는 `rear=FILE` 이다. 돌린 렌즈 화상과 크기가 같은 8 bit 회색 PNG
      이고, COLMAP 의 mask 처럼 0 은 가리고 255 는 쓴다. 크기가 다르거나, 0 과 255 밖의 값이 있거나, 보정 파일에 없는
      렌즈의 마스크이면 exit 2 다.
    * 합치는 법. 각의 마스크와 이 마스크가 모두 쓰라고 한 화소만 남긴다. 그래서 이 마스크로 각의 한계를 넘을 수 없다.
      남는 화소가 없으면 exit 2 다. 0 과 255 를 뒤바꾼 마스크는 알아낼 수 없으므로, 렌즈마다 남은 화소의 비율을 화면에
      찍고 레코드에 적는다.
    * 거는 곳은 둘이다. SfM 의 특징점과, 스캐너 보조 학습의 깊이 표본 (§13.11) 이다. 태그를 찾는 crop 과 학습 이미지에는
      걸지 않는다. 그래서 이 마스크로 가린 촬영자도 학습 이미지에는 남는다 (아래 한계).
  * ⑦ 카메라 모델과 K. 렌즈마다 COLMAP 의 `OPENCV_FISHEYE` 하나를 쓴다. 공개된 설계 곡선 셋에 맞춘 잔차가 최대 1.6 px
    였고 **[ran]** (`lens_model_fit`; 설계값이라 실제 렌즈의 근거는 아니다), minegs 의 COLMAP 판독기가 아는 fisheye
    모델이 이것뿐이다 (`minegs/ingest/common/colmap_io.py:18-26`) **[read]**. BA 는 보정 파일의 값을 바꾸지 않는다.
    바꾸면 그것이 자체 보정이다.
  * ⑧ 프레임 고르기. 영상 파일이므로 P10-33 의 창 방식 (0.5 s 창, 10 fps 표본, `blur_score` 최대) 을 쓴다. 점수는 언제나
    프레임 전체로 잰다. 그래서 뒤 렌즈를 쓰든 쓰지 않든 같은 프레임이 뽑히고, 한 렌즈의 화상만 남는 프레임이 없다.
    `--fps`·`--blur`·`--hamming` 은 kind video 영상 파일과 같이 exit 2 다. 렌즈 화상은 `images/<lens>/<lens>_<stem>.png`
    로 적어, COLMAP 이 한 순간의 두 화상을 한 rig frame 으로 묶게 한다.
  * ⑨ SfM. incremental mapper 만 쓴다. global mapper 는 두 렌즈의 관계를 다시 추정하고, P10-36 ② 로 관계를 되돌려도
    모델의 축척이 렌즈 간격과 맞지 않은 채 남는다 **[ran]** (`lens_scale`). 사용자는
    `--mapper incremental --fix-intrinsics` 를 둘 다 적어야 한다. Phase 3 CLI 의 기본은 global 이라, 적지 않으면 exit 2
    이고 메시지가 두 옵션을 알려 준다. minegs 가 mapper 를 대신 바꾸지 않는다. 실행에는 P10-36 ⑤ 의
    `--Mapper.ba_refine_sensor_from_rig 0` 이 들어간다. 재구성이 둘 이상이면 P10-36 ④ 가 거부한다.
    * 렌즈 값을 넘기는 법. feature extraction 에는 `--ImageReader.camera_params` 로 앞 렌즈의 값을 넘긴다. 이 옵션은
      모든 이미지에 값 한 벌만 받고, 넘기는 목적은 초점거리가 알려진 값이라는 것을 COLMAP 에 알리는 것이다. 빼면 오류
      없이 점의 14 % 가 줄었다 **[ran]** (`lens_fisheye`). 렌즈마다의 값은 이어지는 `rig_configurator` 가
      `rig_config.json` 에서 읽어 database 에 넣는다 (COLMAP 4.0.4 소스 `src/colmap/scene/rig.cc:360-373`) **[read]**.
    * 앞 렌즈만 쓸 때. 카메라가 하나이므로 `rig_config.json`, `rig_configurator`, 관계의 옵션을 쓰지 않는다. 나머지는
      같다. 한 kind 에 규칙을 하나만 두기 위해서다. 합성 장면에서 앞 렌즈의 화상 14 장은 모두 등록됐고, 결과의 카메라
      값은 파일과 같았으며, 카메라 중심의 오차는 0.67 mm (rms) 였다 **[ran]** (`lens_front`).
  * ⑩ 렌즈 간격은 길이 1 로 적는다. 렌즈 간격은 두 렌즈의 중심 사이 거리다. COLMAP 은 끝에서 모델 전체의 크기를 바꿔 이
    간격을 `rig_config.json` 의 숫자에 맞춘다 (COLMAP 4.0.4 소스 `src/colmap/estimators/alignment.cc:551-591`)
    **[read]**. 그 숫자를 미터로 적으면 모델의 길이도 미터처럼 읽히지만, 그것은 몇 cm 의 간격 하나를 갱도 전체로 늘린
    값이다. 간격을 정확히 적은 합성 장면에서도 모델의 길이가 참 길이와 2 배 넘게 다른 실행이 있었다 **[ran]**
    (`lens_scale`, global mapper). 그래서 minegs 는 파일의 이동을 그 길이로 나눠 적고, 좌표는
    `SFM_INTERNAL`·`arbitrary_scale` 그대로다. 미터는 `eval register` 에서만 나온다. 어느 출력도 모델의 길이에 렌즈
    간격을 곱하지 않는다. 곱하면 S1 이다.
  * ⑪ 관계의 검사. P10-36 ⑥–⑨ 의 검사를 그대로 쓰고, 설정값은 보정 파일의 회전과 ⑩ 의 길이 1 인 이동이다. 렌즈 간격의
    길이는 COLMAP 이 언제나 맞추므로, 길이가 같다는 것은 근거가 되지 않는다. 검사가 보는 것은 회전과 방향이다.
    `rig_relation.free_ba` 도 같은 필드에 적는다.
    * 앞 렌즈만 쓸 때. 검사할 관계가 없다. `rig_relation` 은 null 이고, 그 까닭은 frame set 의 `lens_rig` 에 사유
      `single_lens` 로 남는다. 통과로 적지 않으며 `free_ba` 도 없다. P10-36 ⑬ 의 triangulate 거부는 렌즈가 둘인 SfM 에만
      건다. 렌즈의 수는 SfM 레코드가 아니라 frame set 레코드에서 읽으므로, 렌즈가 둘인데 `unchanged` 가 없는 SfM 은
      거부된다.
    * `free_ba` 는 자체 보정이 아니라 진단이다. K 를 고정한 채 관계가 얼마나 움직이는지만 적고, 그때 얻은 모델은 어느
      단계도 읽지 않는다 (P10-36 ⑩). 그 값을 보정 파일로 옮기는 명령도 두지 않는다.
  * ⑫ 태그, 학습, 깊이는 pinhole crop 을 받는다. minegs 는 frame set 을 만들 때 렌즈마다 원래 화상에서 crop 을 잘라
    `crops/` 에 둔다. SfM 의 입력인 `images/` 밖이라 SfM 은 이것을 보지 않는다. 기본은 렌즈마다 yaw −45°·0°·+45°, pitch
    0°, 화각 80° 다. yaw 와 pitch 는 돌린 렌즈 화상의 축에서 재고, 부호는 지금의 360 crop 과 같다. 두 렌즈의 화소를 한
    crop 에 섞지 않는다. crop 의 자세는 SfM 이 구한 렌즈 자세에 crop 의 회전을 곱해 얻는다. 쓴 값은 `lens_crops[]` 에
    남는다. 두 렌즈를 다 써도 양옆의 10° 폭은 어느 crop 에도 들지 않고, 앞 렌즈만 쓰면 뒤쪽이 이 frame set 에 없다.
    * 크기. crop 의 초점거리는 렌즈의 초점거리를 넘을 수 없고, 넘으면 exit 2 다. 렌즈의 초점거리는 √(fx·fy) 이고, 렌즈가
      둘이면 작은 쪽이다. `--size` 를 주지 않으면 이 한계 안에서 가장 큰 짝수 px 를 쓴다. 렌즈의 초점거리가 600 px 이면
      1006 px, 300 px 이면 502 px 다 **[ran]** (산술).
    * 크기를 묶는 까닭. crop 의 가운데에서 화상을 늘리지 않게 하려는 것이다. TH5 의 20 px 은 crop 의 화소로 세므로,
      화상을 늘리면 렌즈에 작게 찍힌 태그도 20 px 를 넘겨 값을 바꾸지 않고도 규칙이 느슨해진다. 초점거리 300 px 의 합성
      렌즈 화상에서 변이 15 px 인 태그가 TH5 를 통과한 비율은 f = 715 px 의 crop 에서 78 %, 한계를 지킨 crop 에서 0 %
      였다 **[ran]** (`tag_crop_scale`). 그렇게 통과한 태그의 모서리 오차가 한계를 지킨 crop 의 20–30 px 태그보다 크지는
      않았다. 그러므로 까닭은 잰 피해가 아니라 TH5 의 뜻을 지키는 것이다. 가장자리에서는 이 한계 안에서도 화상이 1.9
      배까지 늘어난다 **[ran]** (산술).
    * 각의 한계. 가장 먼 화소가 `valid_half_angle_deg` 를 넘거나 렌즈 화상 밖에 떨어지는 crop 은 frame set 을 만들 때
      거부한다. 기본 crop 의 가장 먼 화소는 85.8° 다 **[ran]** (산술). 보정 파일의 최대 각이 그보다 작으면 기본 crop 이
      거부되고, 메시지가 두 각과 바꿀 옵션을 적는다. yaw 를 ±40° 로 줄이면 81.6°, ±35° 로 줄이면 77.4° 다 **[ran]**
      (산술). minegs 는 yaw 를 스스로 줄이지 않는다.
    * 옵션. 렌즈마다의 yaw 목록은 새 옵션 `--lens-yaws-deg` (예: `--lens-yaws-deg front=-45,0,45`) 로 바꾼다. pitch,
      화각, 크기는 이미 있는 `--pitches-deg`, `--fov-deg`, `--size` (`minegs/cli/ingest.py:492-494`) 로 바꾼다.
      파노라마에만 맞는 `--n-yaw`, `--yaw-offset-deg`, `--nadir-el-deg`, `--pano-*` 는 이 kind 에서 exit 2 다.
  * ⑬ 임계값의 읽기. 값은 하나도 바뀌지 않는다.
    * TH2 의 광학 중심은 영상 프레임이고 두 렌즈를 하나로 센다. 렌즈마다 세면 몇 cm 떨어진 중심 둘로 view 수가 부풀기
      때문이다.
    * TH7 은 `cameras.txt` 의 렌즈 값을 보정 파일에서 온 값과 비교한다. 초점거리와 중심은 TH7 의 상대 1e-6 이고, 왜곡
      계수는 0 일 수 있으므로 절대 1e-6 이다.
    * TH8 의 view 흐름은 렌즈다. TH10 은 두 렌즈가 각각 말하는 rig 방향의 차이다.
    * TH9 는 설정한 상대 위치를 뺀 뒤의 퍼짐으로 잰다. 빼지 않으면 렌즈 간격의 절반이 퍼짐으로 잡힌다. 그러면 렌즈
      간격이 26 mm 인 카메라는 프레임 사이 거리가 0.26 m 보다 짧을 때 아무 잘못이 없어도 거부된다 (산술).
    * 앞 렌즈만 쓸 때. TH2 와 TH7 은 그대로 판정한다. TH8, TH9, TH10 은 견줄 둘째 렌즈가 없어 언제나 1, 0, 0 이 된다. 그
      값을 적으면 검사를 통과한 것처럼 읽히므로, 셋은 null 과 사유 `single_lens` 를 적고 판정하지 않는다.
  * ⑭ dataset 과 SfM 점의 깊이.
    * `dataset from-sfm` 의 source 는 이미 있는 값 `video360` 을 쓰고 새 값을 만들지 않는다. 이유는 AD-24 와 같다
      (`:1358-1361`). 한 프레임에서 나온 crop 은 렌즈가 하나든 둘이든 capture group 하나 (`camera_rig`) 를 이룬다.
      `sparse/0` 에는 PINHOLE 카메라의 crop 만 들어간다. 보정 파일과 렌즈마다의 최종 마스크는 dataset 의
      `provenance/phase3/` 에 복사한다. 이 마스크는 crop 이 아니라 렌즈 화상의 것이므로 dataset 의 `masks/` 에는 넣지
      않는다.
    * 지금 코드는 모르는 kind 를 source `video` 로 넘기고 (`minegs/dataset/from_sfm.py:199`), pinhole 이 아닌 카메라의
      왜곡을 말없이 버린다 (`minegs/ingest/common/colmap_io.py:37-43`) **[read]**. 그래서 이 PR 은 kind 를 열거해
      검사하고, `dataset from-sfm` 과 image-only Golden Gate 가 PINHOLE·SIMPLE_PINHOLE 이 아닌 카메라를 거부하게 한다.
      뒤의 거부는 모든 kind 에 걸린다.
    * SfM 모델에는 렌즈 화상만 있고 crop 은 없다. 그래서 라이브러리 함수 하나가 crop 의 카메라와 자세를 만들고, 렌즈
      화상의 특징점을 crop 의 화소로 옮긴다. triangulate, `dataset from-sfm`, image-only Golden Gate, 그리고
      `sfm_tracks` 깊이를 만들고 검증하는 코드가 이 함수를 함께 쓴다. 옮기지 않으면 지금 코드가 그 점을 모두 학습 밖의
      트랙으로 보고 버려 `sfm_tracks` 가 표본을 하나도 내지 못한다 (`minegs/train/supervision/build.py:247-254`,
      `minegs/train/supervision/depth.py:447-451`) **[read]**. 한 관측은 그 방향을 담는 crop 가운데 축이 가장 가까운
      하나에만 넣는다. 겹친 crop 둘에 넣으면 한 번 본 점을 두 번 본 것으로 세기 때문이다. 어느 crop 에도 들지 않는
      관측은 버리고 그 수를 적는다. 원본 SfM 모델은 지금처럼 `source_assets` 에 남는다.
  * ⑮ 받지 않는 경로. `visual run`, 런처, e2e 의 `Phase3Inputs`, 보류 중인 `combined` 는 `dual_fisheye` 를 받지 않는다.
    시각용 문이 스티칭 전 원본을 받지 않는다는 Phase 9 의 non-goal (`docs/PHASE9_CONTRACT.md:129-130`) 도 그대로다. 다만
    시각용 레코드의 kind 는 지금 Phase 3 의 목록을 그대로 쓰므로 (`minegs/visual/records.py:121`) **[read]**, Phase 3 에
    kind 를 더하면 그 레코드까지 말없이 넓어진다. 그래서 이 PR 은 시각용 레코드의 kind 를 지금의 셋으로 묶는다.
    VisualRunRecord 의 판과 내용은 바뀌지 않는다.
  * ⑯ 자체 보정 파일의 쓰임. PO 문구: "SfM 자체 보정으로 만든 파일은 개발과 진단에만 쓴다. 측정에는 체커보드 보정 파일을
    쓴다." 이 영상에서 미터는 `eval register` 에서 처음 생기고, 뒤의 미터 숫자는 모두 그 정합을 지난다. 그래서 정합에
    사유를 적고, 거기에 기대는 claim 과 Phase 10 의 비교 표를 막는다. 정합 자체는 거부하지 않는다. 정합이 없으면 dataset
    을 만들 수 없어 학습과 진단도 하지 못하기 때문이다 (PO 확인 Q87).
    * 표시. `ingest video sfm` 은 보정 파일의 `method` 를 SfmRecord 에 이미 있는 필드 `intrinsics_source`
      (`minegs/ingest/video/sfm/models.py:80-82`) 에 `lens_calibration:checkerboard` 나
      `lens_calibration:sfm_self_calibration` 으로 적는다. `dataset from-sfm` 과 `ingest tags triangulate` 는 frame set
      과 SfM 레코드를 함께 읽으므로, kind 가 `dual_fisheye` 이면 이 값이 그 frame set 의 `lens_rig.calibration.method`
      와 같은지 보고 다르면 exit 2 다. 이 검사가 없으면 그 값을 적지 않았거나 손으로 고친 `sfm.json` 이 claim 을 얻는다
      **[ran]** (`calib_gate`).
    * claim. `checkerboard` 가 아닌 렌즈 보정을 쓴 SfM 의 정합은 임계값과 관계없이 언제나 `claim_allowed: false` 이고,
      `claim_refusals` 에 "개발과 진단용 보정" 이라는 고정 사유가 하나 들어간다. 이 판정은 읽을 때마다 SfM 레코드에서
      다시 계산하므로, 정합 레코드만 고친 파일은 거부된다. dataset 이 그 사유를 manifest 에 복사하고 `judge` 가
      읽으므로, 정합에 기대는 기존 claim 이 모두 함께 막힌다 **[ran]** (`calib_gate`).
    * 비교 표. Phase 10 의 정합은 언제나 `claim_allowed: false` 라서 (AD-17) 위의 규칙만으로는 비교 표를 막지 못한다.
      그래서 triangulate 가 같은 값을 태그 레코드의 `preconditions.lens` 에도 적고, AD-9 의 정합 검사 라이브러리는 그
      key 가 있는 센서에서 값이 `lens_calibration:checkerboard` 가 아니면 exit 2 로 거부한다. 이 kind 의 태그 레코드에는
      그 key 가 반드시 있고 `preconditions.360` 의 사유가 `dual_fisheye` 다. 둘 가운데 하나만 있는 레코드는 읽을 때
      거부한다 (exit 2). 그러지 않으면 key 를 적지 않은 레코드가 위의 거부를 지나간다. 이 라이브러리는 센서의 태그
      레코드를 언제나 읽고 (`:2160`), `site register-check`, `eval compare-sensors`, `site check-photos`,
      `eval compare-views` 가 모두 이것을 부르므로 (`:1074-1077`) 다른 길이 없다. 그 센서를 site.yaml 의 `exclude` 로
      빼면 나머지 행은 나온다 (P10-30). 이 거부는 M1b 와 이 PR 가운데 나중에 merge 되는 PR 이 넣는다.
    * 남는 것. frame set, SfM, `free_ba`, 태그 검출과 삼각측량, 정합의 잔차, dataset, 학습, 깊이 감사,
      `eval geometry --diagnostic` 은 그대로 돈다. 이것이 개발과 진단이다. 그래서 자체 보정 파일에서도 진단용 미터
      숫자는 나온다. dataset 을 읽고 미터 숫자를 찍는 평가 명령 (`eval geometry`, `eval sections`, `eval volume`,
      `eval compare-paths`, `eval compare-runs`, `eval depth-audit`) 은 그때마다 고정 사유를 화면에 한 줄로 찍는다. 그
      줄은 함수 하나가 만든다. `eval depth-audit` 의 줄은 M3-a 와 이 PR 가운데 나중에 merge 되는 PR 이 넣는다.
    * 현장 감사 (AC-14 (b)). 그 레코드는 센서끼리 견주는 숫자의 일부다 (`:4734`). 그래서 이중 어안 센서는 체커보드 보정
      파일로 만든 run 만 거기에 넣고, 자체 보정 파일로 만든 run 의 감사는 개발용이다. 레코드만 보아도 구별되도록 M3-a 의
      `depth_audit.json` 은 dataset manifest 의 `registration.claim_refusals` 를 `run.claim_refusals` 에 그대로 옮겨
      적는다.
* 한계.
  * 틀린 보정 파일은 모든 검사를 통과한다. 합성 장면에 틀린 파일 둘을 넣어 보았다. 하나는 렌즈 사이 회전을 1° 틀리게
    적은 파일이다. 다른 하나는 초점거리를 3 % 틀리게 적고, 왜곡을 0 으로, 중심을 화상 가운데로 둔 파일이다. 둘 다 모든
    이미지가 등록되고 `unchanged` 가 나왔지만, 카메라 중심은 9 mm 와 27 mm (rms) 어긋났다. 바른 파일은 0.4 mm 였다
    **[ran]** (`lens_fisheye`). 앞의 파일은 `free_ba` 가 1.0° 로 보여 준다 **[ran]** (`lens_free_ba`). 뒤의 파일은
    드러나지 않을 수 있다. `free_ba` 가 K 를 고정하기 때문이다 **[inferred]** (이 파일로 관계만 푼 BA 를 돌려 보지는
    않았다).
  * 앞 렌즈만 쓰면 단서가 더 적다. 위의 둘째 틀린 값으로 앞 렌즈의 화상만 돌린 실행도 모두 등록됐는데 카메라 중심은 97
    mm (rms) 어긋났다 **[ran]** (`lens_front`). `free_ba` 도 없으므로, 남는 단서는 태그의 재투영 잔차와 검사 태그의
    오차다.
  * minegs 는 보정 파일이 이 영상을 찍은 바로 그 카메라의 것인지, `method` 가 사실인지, `front` 의 값이 정말 앞 렌즈를
    잰 것인지 확인하지 못한다. 견주는 것은 영상 크기와 앞 렌즈의 자리와 돌린 각뿐이다. 그래서 AC-18 이 파일을 언제
    어떻게 만들었는지 적게 한다.
  * 마스크가 정합이나 표면을 바꾸는 크기는 주장하지 않는다. 합성 장면의 incremental 실행은 마스크 없이도 모든 이미지를
    등록했다 **[ran]** (`lens_fisheye`). ⑥ 의 근거는 90° 한계다.
  * 촬영자의 화소는 학습에 들어간다. 고정한 trainer 가 pinhole 이미지의 mask 를 읽지 않기 때문이다
    (`docs/PHASE9_CONTRACT.md:180`) **[read]**. 촬영자가 늘 보이는 방향은 `--lens-yaws-deg` 에서 빼서 그 crop 을 만들지
    않을 수 있다.
  * 실제 이중 어안 파일에서 확인된 것은 ② 의 증거 판독뿐이다. 그 파일로 SfM, 마스크, crop 을 돌려 본 적은 없다. 합성
    장면은 방 하나, 프레임 14 장이고 흐림, 잡음, rolling shutter, 두 렌즈의 노출 차이가 없다. 보정 파일의 자리나 각이
    틀리면 crop 이 눕거나 다른 렌즈를 본다. 그래서 frame set 을 만드는 명령이 렌즈마다의 자리, 각, 초점거리를 화면에
    찍고, 사용자는 `crops/` 의 이미지가 바로 서 있는지 눈으로 확인한다.
* 코드 (이 결정의 단계 PR). 줄 목록은 §14.1 의 RD40 에 있다. 새 모듈은 둘 (보정 파일, crop) 이다. `video360` 의 증거
  함수와 crop 의 rig 설정은 고치지 않는다. crop 과 파노라마의 옵션은 지금 기본값이 숫자로 정해져 있어
  (`minegs/cli/ingest.py:491-502`) 사용자가 주지 않은 것을 알아낼 수 없다. 그래서 기본값을 None 으로 바꾸고 `video360`
  에서는 지금의 수로 채운다. 이렇게 바꾼 사본에서 기존 테스트는 그대로 통과했다 **[ran]** (`lens_compat`).
* 테스트. 새 것은 Phase 3 T66–T78, P10-T149, P10-T150, Phase 9 V-T77 이다. 이름 있는 변경은 아래 **이름 있는 테스트
  변경** 목록에 있다. 지킴: `tests/test_phase3_video360_evidence.py` 의 T51 (① 의 바이트 그대로),
  `tests/test_phase10_triangulate.py:487` (모르는 kind 의 거부), P10-T22, 정합의 claim 을 보는
  `tests/test_phase3_gate.py` (⑯ 의 claim 거부를 흉내 낸 사본에서 그대로 통과 **[ran]** `calib_gate`).
* 단계. 문장은 이 PR 이고, 코드는 자기 단계 PR (`claude/phase10-v1fu-fisheye`) 이다. 그 PR 은 V1 후속 2 가 merge 된 뒤에
  시작하고, 그 밖에는 아무것도 기다리지 않는다. 보정 파일에 담을 것을 PO 가 정했고, 테스트는 만든 값의 파일을 쓰기
  때문이다. 실제 체커보드 파일은 그 영상으로 재기 전에 있어야 한다 (AC-18). 그 파일의 값은 코드, 문서, 테스트에 넣지
  않는다.

**P10-38.** PO 문구: "360+휴대폰 조합은 보류한다. 초점거리 진단만 남긴다." 이 문구 밖의 세부는 기본값이다 (PO 확인 Q64,
Q65).

P10-32 (§13.6, `:4298-4358`) 의 결정 문구는 세 문장이다. 첫째는 360 파노라마 폴더와 영상을 한 복원으로 받는 것, 둘째는
비교 표의 "360+휴대폰" 행, 셋째는 카메라별 초점거리의 진단이다. 이 결정은 첫째와 둘째를 멈추고 셋째만 남긴다.

* frozen 줄. 고치지 않고 보류로 읽는다. 대상은 P10-32 의 문단과 결정 표의 행 (`:4228`), 그 결정을 가리키는 §14.1 의 행
  (RD41), Phase 3 §17.9 의 RD16·RD18, Phase 9 §12.8 의 RD21 이다. 표시는 Phase 3 §17.13 과 Phase 9 §12.10 이다.
* 규칙.
  * ① 보류의 뜻. 취소가 아니다. P10-32 의 규칙과 2026-12-22 에 답한 Q6–Q14·Q47 의 기본값은 적힌 대로 남는다. PO 가 다시
    열 때까지 어느 단계 PR 도 그것을 구현하지 않는다. 아직 쓰지 않은 테스트 P10-T141–P10-T143, P10-T145, P10-T146 과
    P10-T127 의 둘째 문장도 보류한다. 그 번호를 다른 테스트에 쓰지 않는다.
  * ② 남는 것. 초점 진단이다. 필드와 식과 status 는 §13.6 의 "초점 진단" (`:4317-4323`) 과 Q15 그대로이고,
    임계값·거부·exit code 의 영향이 없다는 것도 그대로다. 적용 대상은 지금 있는 모든 kind 다. 영상 원본의 35 mm 환산값은
    frame set 을 만들 때 읽어 FrameSetRecord 1.2 의 `camera_metadata` 에 적는다. 레코드가 원본의 이름만 갖고 경로를 갖지
    않아 (`minegs/ingest/video/models.py:201`) SfM 단계가 영상을 다시 열 수 없기 때문이다. P10-37 의 fisheye 카메라에는
    status `not_applicable_fisheye` 를 더한다. 35 mm 환산은 pinhole 카메라의 초점거리에만 맞는 식이다.
  * ③ 이미 merge 된 코드. site.yaml 의 `combined []` 목록과 그 구조 검사, `site validate` 의 출력, 그 테스트는 그대로
    둔다 (`minegs/site/load.py:498-504`, `:584-613`; P10-T127 의 첫 문장, P10-T128).
  * ④ 비교 명령의 거부. site.yaml 의 `combined` 가 비어 있지 않으면 M3-b 의 `site surfaces`·`eval compare-sensors` 와 M4
    의 `eval compare-views` 는 exit 2 로 거부하고, 메시지가 P10-38 과 `combined` 키를 짚는다. 받고 무시하면 PO 가
    site.yaml 에 적은 행이 표에서 말없이 빠지기 때문이다.
  * ⑤ 태그 명령의 거부. `ingest tags detect` 와 `ingest tags triangulate --sfm` 이 kind `combined` 의 frame set 을
    거부하는 것 (Q47, `minegs/tags/detect.py:199-203`, `minegs/tags/tagset.py:172-177`) 은 보류가 풀릴 때까지의 규칙이
    된다. `tags triangulate` 의 메시지는 아직 "M3-b" 를 가리키지만, 그런 frame set 을 만드는 길이 없으므로
    (`minegs/ingest/video/models.py:50`) 지금 고치지 않는다.
  * ⑥ 남은 글의 읽기. §13.6 의 "센서·조합" 은 센서로 읽는다. GPU 학습 run 은 넷 (`:4588`) 이 아니라 셋 (Matterport,
    Theta, iPhone) 이다. AC-13 (`:4533-4535`) 의 "모든 센서와 조합" 도 모든 센서다. S10 (`:4613`) 은 "보류" 이고, 그
    COLMAP probe 를 어느 PR 도 하지 않아도 된다. P10-32 의 incremental mapper 옵션은 P10-36 의 근거로 쓰지 않는다.
* 코드 (V1 후속 2). `minegs/ingest/common/` 의 새 모듈이 QuickTime 의 35 mm key 를 읽는다. 상자를 걷는 함수는 #41 이
  이미 옮겨 둔 것 (`minegs/ingest/common/projection_evidence.py:232-290`) 을 쓴다. `minegs/ingest/video/build.py`,
  `minegs/ingest/video/models.py`, `minegs/ingest/video/sfm/run.py`, `minegs/ingest/video/sfm/models.py` 가 기록을
  맡는다. ④ 는 M3-b 와 M4 다.
* 테스트. 새 것은 Phase 3 T64·T65 (V1 후속 2), P10-T178 (M3-b), P10-T194 (M4) 다. §13.6 이 이름 지은 새 파일 가운데
  `tests/test_phase3_focal_diagnostic.py` 만 남고, `tests/test_phase3_combined.py` 와 `tests/test_visual_combined.py` 는
  보류다. §13.6 S6 행의 V1 후속 2 몫 (`docs/PHASE10_CONTRACT.md:4610`) 도 보류다. 초점 진단은 FrameSetRecord 의 판을
  올리므로 판을 글자로 단언하는 테스트만 바뀐다. 그 자리는 아래 **이름 있는 테스트 변경** 목록에 있다.
* 단계. V1 후속 2 가 초점 진단과 P10-36 을 함께 낸다. 둘 다 `minegs/ingest/video/sfm/` 와 SfmRecord 를 고치므로 레코드
  번호를 한 번만 올린다. 브랜치 이름은 `claude/phase10-v1fu-rig` 다. §13.6 의 `claude/phase10-v1fu-combined` 는 내용이
  맞지 않아 쓰지 않는다. AC-16 은 그대로 V1 후속 2 의 문서와 M6 이다.

**P10-39.** PO 문구: "M2 (K2) 를 M3 앞으로 당긴다. map.las 는 LAS 1.2, 점 형식 3, 지역 좌표 (m) 다. P10-12 의 조건이
채워졌으니 numpy<2 dry-run 뒤 k2 extra 를 더한다." PO 는 2026-12-26 에 단위, 시작 조건, 파일 목록, 축척 진단, merge 전의
실행을 답했다 (§13.10 의 답 1). 그 답이 정한 규칙에는 "PO 답 2026-12-26" 이라고 적는다. 나머지 세부는 기본값이다 (PO
확인 Q63, Q69, Q70, Q88, Q89).
* frozen 줄 (순서). §1.5 의 M3 행 (`:190`) 은 선행 조건에 M2 를 적지 않고, 권장 순서 (`:210-211`) 와 §13.6 의 단계 PR 표
  (`:4576`) 는 M2 를 M3·M4 뒤에 둔다 **[read]**. 권장 순서는 PO 가 정한다고 frozen 본문이 적었으므로 (`:211-212`), 이
  결정은 그 권한으로 순서를 바꾼 것이다. 새 순서는 아래 **단계 PR** 표다.
* frozen 줄 (시작 조건). P10-9 는 K2 에서 가져올 범위를 파일 목록 (A7) 뒤에 정하고 "그 전에는 M2 코드가 없다" 고 적었다
  (`:4021`; §1.5 의 M2 행 `:189` 도 같은 선행을 적는다) **[read]**. PO 가 목록을 주고 범위를 P10-9 의 (a) 점군으로
  정했으므로 이 조건은 채워졌다 (PO 답 2026-12-26). M2 는 합성 LAS 로 시작한다.
* 파일 목록이 정하는 것 (목록은 §13.10 의 답 1).
  * 점군은 `map.las` 하나다. 그래서 STOP S3 의 조건 (K2 파일이 독자 포맷뿐, `:4064`) 은 성립하지 않는다. `.xbin` 은 독자
    포맷으로 보고 읽지 않는다 **[inferred]**.
  * 표준 3DGS PLY 가 없으므로 P10-9 의 (b) 로 열 것이 없다. 모든 3DGS PLY 는 exit 2 이고, K2 센서의 `view_model` 은
    `none` 이다. (c) K2 사진으로 학습하는 일은 frozen 대로 Phase 11 이다 (`:4021`).
  * M2 는 frozen §2.7 (`:760-770`) 의 감사 문서 `docs/PHASE10_K2_AUDIT.md` 로 시작하고, 이 목록과 `poses.csv` 의 꼴을
    거기에 적는다. M2 의 코드가 여는 파일은 명령에 준 LAS 하나뿐이다.
* 받는 형식. LAS 1.2, 점 형식 3, 기록 길이 34 B 인 파일과 그것을 압축한 LAZ 다. 그 밖의 파일은 찾은 값을 적으며 exit 2
  로 거부하고, 필요하면 시험을 붙여 하나씩 연다. 폴더를 주어도 exit 2 다. 폴더에 LAS 나 LAZ 가 있으면 그 파일을
  지정하라고 안내하고, 없으면 S3 의 메시지를 낸다.
* 단위 (PO 답 2026-12-26). LAS 는 좌표의 단위를 헤더에 딸린 좌표계 기록에만 적는다. PO 가 적은 특징 (VLR 0) 대로면 실제
  두 파일에는 그 기록이 없다. 그래서 `ingest k2 cloud` 에 옵션 `--unit` 을 두고 아래처럼 읽는다. 기본값은 없고 받는 값은
  `m` 하나다. 다른 값은 언제나 exit 2 다.

| 헤더의 단위 기록 | `--unit` 이 없음 | `--unit m` |
|---|---|---|
| 없음 | exit 2 (frozen 그대로) | 받음. `unit_evidence.kind` 는 `declared_by_human` |
| 미터 | 받음. `las_geokey` | 받음. `las_geokey` |
| 미터가 아님 | exit 2 (frozen 그대로) | exit 2 |
| 있지만 단위를 읽을 수 없음 | exit 2 | exit 2 |

* 단위의 읽기.
  * "없음" 은 헤더에 좌표계 기록 (`LASF_Projection`) 이 하나도 없는 것이다. "미터" 는 GeoKey 3076 이 9001 이고, 수직
    단위 4099 가 있으면 그것도 9001 인 것이다. 둘 가운데 하나라도 다른 단위의 번호면 "미터가 아님" 이다. WKT 로만
    적었거나, 3076 이 없거나, 값이 사용자 정의이거나, 기록이 깨졌으면 "읽을 수 없음" 이다. frozen P10-9 는 WKT 의 단위도
    증거로 센다 (`:4021`). M2 가 받는 LAS 1.2 는 좌표계를 GeoKey 로 적는 판이므로 **[inferred]**, M2 는 WKT 를 읽지 않고
    거부한다 (기본값, PO 확인 Q89). frozen 보다 덜 받는 읽기이고, 거부를 푸는 것이 아니다.
  * PO 문구: "헤더에 단위가 있으면 헤더를 따르고, --unit 과 다르면 거부한다." 이 문구를 미터가 아닌 좌표를 미터로
    바꾸라는 뜻으로 읽지 않는다. frozen §7.1 (`:2162`) 과 P10-T63 (`:2381`) 이 그런 파일을 거부하므로 거부를 그대로 둔다
    (기본값, PO 확인 Q89).
  * 받은 선언은 레코드에 `unit_evidence {kind: "declared_by_human", value: "m", note: "사람이 선언한 단위"}` 로 남기고,
    화면에도 "사람이 선언한 단위" 라고 찍는다. 정합 레코드가 이 블록을 옮겨 적으므로 M3 의 비교 레코드까지 따라간다.
  * 이 표가 푸는 frozen 거부 (P10-9, §8.5 `:2252`, P10-T63) 는 첫 줄의 `--unit m` 한 칸뿐이다. STOP S2 에 닿는 변경이고
    PO 가 승인했다. 단위 없는 PLY 점군의 거부는 풀지 않는다.
* 축척 진단. PO 문구: "M3 의 기준으로 쓰기 전에 태그나 실측 거리로 잰 축척 진단 (|s_sim3 - 1| <= 0.10, P10-9) 이 있어야
  한다."
  * 태그의 길. `ingest k2 register` 가 통제 태그로 스케일을 재어 1 과의 차가 0.10 을 넘으면 거부하고 (TH20, `:1583`),
    통과할 때만 레코드와 TLS_GLOBAL 점군을 쓴다. K2 가 TLS_GLOBAL 로 가는 문은 이것 하나다 (`:1948`). M3-a, M3-s, M3-b
    는 TLS_GLOBAL 의 K2 만 받으므로, M3 가 K2 를 어디에 쓰든 이 진단이 먼저 있다.
  * 실측 거리 (PO 확인 Q88). 거리만으로는 좌표를 TLS_GLOBAL 로 옮길 수 없다. 그래서 거리로 진단하는 명령은 두지 않고,
    통제 태그가 없는 K2 는 M3 에 쓰지 않는다. `distances.csv` 의 쌍은 M3-b 가 K2 행의 `tape` 에 오차로 낸다.
  * 깊이 감사의 기준. 감사는 site.yaml 을 읽지 않고 PLY 하나를 기준으로 받는다 (`:4724`). frozen 본문은 import 레코드
    없는 K2 점군과 손으로 붙인 frame comment 를 거부하고 (`:2264`, `:1869`), 감사 레코드에 기준을 만든 레코드의 sha256
    을 적게 한다 (`:4720`) **[read]**. 그래서 M3-a 는 기준 PLY 와 같은 디렉터리에 그것을 만든 레코드 (`reference.json`
    이나 `metric_registration.json`) 가 있고 레코드의 sha256 이 PLY 와 맞을 때만 잰다. 아니면 exit 2 다 (P10-T165).
  * 거부의 순서. 스케일을 먼저 보고 TH14 의 대각 검사를 그 뒤에 본다. 단위가 틀리면 태그의 대각도 함께 틀려 TH14 에도
    걸리는데, TH14 가 먼저 끝나면 원인이 단위라는 말이 메시지에 나오지 않기 때문이다.
  * 합성 태그 14 장에서 ft, inch, cm, mm 파일을 미터로 선언하면 |s_sim3 − 1| 이 0.695, 0.975, 0.990, 0.999 라 모두
    거부되고, 1 % 틀린 파일은 0.0099 로 통과한다 **[ran]** (`scale_ways`). 새 임계값은 없다.
* `k2` extra (PO 확인 Q69). PO 문구의 "numpy<2" 는 minegs 가 아니라 gsplat 학습 환경의 조건이다
  (`docs/PHASE9_CONTRACT.md:1734-1737`). minegs 는 `numpy>=1.26` 만 요구한다 (`pyproject.toml:24`) **[read]**.
  `laspy[lazrs]>=2.7,<2.8` 과 `numpy<2` 를 함께 걸고 extras `k2` 와 `dev,e57,export,tags,k2` 를 Python 3.10 과 3.12 에서
  pip dry-run 하면, 네 경우 모두 laspy 2.7.0, lazrs 0.8.2, numpy 1.26.4 로 풀린다 **[ran]** (`k2_dry_run`, 2026-12-25).
  PO 도 이 판들로 읽기, 쓰기, 나눠 읽기가 된다고 답했다 (PO 답 2026-12-26). M2 PR 이 `k2 = ["laspy[lazrs]>=2.7,<2.8"]`
  를 `pyproject.toml` 에 더하고 `all` 에도 넣는다. 패키지 색인은 날마다 바뀌므로 더하기 직전에 dry-run 을 다시 돌려
  결과를 §12 에 적는다. laspy 는 `ingest k2 cloud` 안에서만 import 하고, 없으면 frozen §7.1 의 표대로 `minegs[k2]` 를
  짚는 exit 4 다.
* 나눠 읽기. PO 문구: "실제 파일은 약 5천만 점, 1.6-1.8 GB 라 나눠 읽어야 한다." `ingest k2 cloud` 와
  `ingest k2 register` 는 점을 1,000,000 개씩 읽어 곧바로 쓰고, 점군 전체를 메모리에 올리지 않는다. sha256 도 쓰면서
  계산한다.
  * 근거. 합성 5천만 점 (LAS 1.70 GB) 을 나눠 가져오면 메모리 최대 0.23 GB 로 12 s 가 걸렸다. 점군 전체를 올려 지금의
    `write_ply` 와 `publish_set` 으로 쓰면 7.8 GB 가 들었다 **[ran]** (`k2_perf`).
  * `publish_set` 은 구성 파일을 메모리의 bytes 로만 받는다 (`minegs/core/publish.py:236`, `:261`) **[read]**. 그래서 M2
    는 큰 파일을 조각으로 쓰는 길을 더한다. write-once 의 규칙 (AD-14) 은 그대로다: 임시 파일에 쓰고, 입력을 다시 해시한
    뒤에 이름을 붙이고, 레코드를 마지막에 내고, 실패하면 자기가 쓴 것을 모두 지운다.
  * M3-a 의 몫. 지금의 단면 함수는 점군 전체를 한꺼번에 centerline 에 투영한다 (`minegs/core/centerline.py:107-136`)
    **[read]**. 합성 5천만 점은 메모리 한도 11 GB 에서 끝나지 않았다. 나눠 투영하면 메모리가 늘지 않고 값은 비트 단위로
    같았다 **[ran]** (`k2_perf`). 그래서 M3-a 가 이 투영을 나눠 한다.
* 파일을 읽을 때 막을 것 (PO 확인 Q89). laspy 2.7.0 은 손상된 파일 일부를 오류 없이 읽고, 나눠 읽을 때도 같다 **[ran]**
  (`las_rt`, `laz_cut`, `las_chunks`). M2 는 아래처럼 막는다. 거부는 모두 exit 2 이고, traceback 도 쓰다 만 파일도 남지
  않는다.

| 입력 | 지금 일어나는 일 | M2 의 규칙 |
|---|---|---|
| 점 기록의 경계에서 잘린 `.las`, 헤더의 점 수가 틀린 `.las`, 끝에 다른 바이트가 붙은 `.las` | 있는 점이나 헤더에 적힌 수만큼만 돌려주고 오류가 없다 | 읽기 전에 거부: 파일 크기가 (점 자료의 시작 자리 + 점 수 × 34) 와 정확히 같아야 한다 |
| 점 기록의 가운데에서 잘린 `.las` | 앞 조각들은 돌려주고 마지막 조각에서 `ValueError` 가 난다 | 같은 크기 규칙이 먼저 거부 |
| 읽은 점 수가 헤더와 다름 | 판독 코드가 조각을 빠뜨려도 드러나지 않는다 | 다 읽은 뒤 두 수를 견주어 거부 |
| 잘린 `.laz` | `LazrsError` 가 난다 | 잘린 파일이라는 메시지로 거부 |
| 헤더의 점 수를 줄인 `.laz` | 줄인 수만큼만 돌려주고 오류가 없다 | 찾지 못한다. 한계로 적고 읽은 점 수를 화면에 찍는다 |
| 축척이 유한한 양수가 아니거나 offset 이 유한하지 않은 헤더 | 좌표가 NaN 이거나 한 값이거나 뒤집힌다 | 거부 |
| 16 비트 칸의 색 | 0–255 의 값을 16 비트 색으로 보고 줄이면 모두 0 이 된다 | 값을 그대로 8 비트 색으로 쓴다. 255 를 넘는 값이 하나라도 있으면 거부 |
| GPS 시각 | PLY 의 추가 열은 float32 로 바뀌어 (`minegs/core/pointcloud.py:174-178` **[read]**) 값이 바뀐다 | PLY 에 쓰지 않는다. 시각이 정렬되어 있지 않아도 점의 순서를 바꾸지 않는다 |

* 좌표와 색. 좌표는 파일의 축척을 그대로 곱해 얻는다. PO 가 준 축척 0.0010000000474974513 을 0.001 로 반올림하면 원본의
  좌표와 비트 단위로 같지 않다. PLY 에는 float64 의 xyz 와 8 비트 색만 담는다.
* 옮기지 않는 것. 좌표, offset, 경계 값은 화면에도 레코드에도 적지 않는다. LAS 헤더의 system identifier 와 generating
  software 의 글자도 옮기지 않는다. 기기 일련번호가 들어 있을 수 있기 때문이다 **[inferred]**. 화면에는 점 수, 형식,
  단위의 근거, 출력 자리만 찍는다. 레코드에는 frozen §6.0 대로 준 경로가 남으므로 (`:1635`), 실데이터의 레코드는 commit
  하지 않는다.
* 태그와 정합 (PO 확인 Q70). K2 frame 의 태그 레코드를 만드는 명령은 없고 (`:2156`) **[read]**, 내보내기의 이미지 파일은
  미리보기 사진 하나뿐이라 태그를 검출할 이미지도 없다. 그래서 `ingest k2 register` 는 사람이 K2 점군에서 찍은 CSV
  (`--picked`) 만 받고, frozen 명령 줄 (`:2163`) 의 `--tags` 는 두지 않는다. frozen §6.7 (`:1843-1846`) 은 이 CSV 의
  결속을 어디에 적을지 M2 에 맡겼다. 그 자리는 site.yaml 에서 K2 센서의
  `artifacts.tags.picked {file, sha256, picked_in_sha256, tool, operator}` 다. E57 쪽의 `datum.e57_tags.picked`
  (`:1667`) 와 같은 꼴이고, kind `xgrids_k2` 의 센서에만 받는다.
* TLS_GLOBAL 로 옮긴 점군. frozen §6.11 (`:1936-1944`) 은 변환 행렬만 적는다. 그런데 깊이 감사, M3-b, P10-40 은 모두
  TLS_GLOBAL 로 옮긴 K2 점군을 읽어야 한다. 그래서 `ingest k2 register` 는 측정한 SE3 를 한 번 적용한 점군
  `k2_TLS_GLOBAL.ply` (float64) 를 레코드와 함께 내고, 레코드가 그 sha256 과 import 레코드의 sha256 을 적는다.
* 핀 순서 (`:1725-1736`). 4 단계 뒤에 K2 의 단계가 들어간다. `ingest k2 cloud` 가 만든 세트를 `k2_import` 로 핀하고,
  사람이 그 점군에서 태그를 찍고, `ingest k2 register` 가 만든 세트를 `k2_registration` 으로 핀한다.
* 한계.
  * site.yaml 은 tag36h11 만 받는다 (`minegs/site/load.py:303-308`) **[read]**. 그래서 3차 촬영의 K2 는 가져올 수는
    있어도 정합과 M3 에는 쓰지 못한다.
  * Phase 10 밖의 기존 명령은 지금도 SOURCE 점군을 기준으로 받는다. `eval register` (`:780-781`) 는 claim 까지 허용하고,
    `eval geometry --diagnostic` 은 주의 문구만 적는다 (`minegs/eval/geometry/evaluate.py:203-228`) **[read]**. AD-26 이
    기존 명령을 더 조이지 않기로 했으므로 (`docs/PHASE10_CONTRACT.md:1397-1398`), 축척을 재지 않은 K2 점군을 거기에 직접
    넣는 일은 막지 못한다. 그 결과는 Phase 10 의 비교에 들어오지 않는다.
  * TH20 은 단위가 틀린 파일을 막는 검사이고 정확도 검사가 아니다. 9 % 틀린 K2 나 야드로 쓴 파일 (|s_sim3 − 1| 0.086) 은
    TH20 을 지난다. 사람이 찍은 자리에 잡음이 있으면 TH14 의 대각 검사가 그런 파일을 거부하기도 하지만 언제나 그렇지는
    않다. 잡음이 5 mm 인 합성 태그에서 야드 파일의 67 %, 9 % 틀린 파일의 41–48 % 가 TH14 에 걸렸다 **[ran]**
    (`scale_ways`). 거부되지 않은 파일은 그 값이 레코드에 남을 뿐이다. 0.10 은 옮기지 않는다.
* 코드 (M2). 새 명령 둘과 레코드 모델 둘, `minegs/site/load.py` 의 판과 핀, `minegs/core/publish.py`, `pyproject.toml`,
  CI 설치 줄 둘 (`.github/workflows/ci.yml:32`, `:561`) 이다. SE3 정합은 M1a 의 `minegs/site/fit.py` 를 쓴다. CI 설치
  줄이 바뀌면 Phase 8 의 문장 (`docs/PHASE8_CONTRACT.md:612`) 도 달라지므로, M2 가 Phase 8 §12 에 표시 소절을 넣는다
  (M1a 의 §12.9 와 같은 꼴). 줄 목록은 §14.1 이다.
* 테스트. 새 것은 P10-T151–P10-T160 (M2) 와 P10-T165 (M3-a) 다. 시험의 합성 LAS 는 PO 가 준 특징을 모두 갖고, 판독기와
  시험이 같은 실수를 하지 않도록 laspy 를 쓰지 않는 코드가 만든다. P10-T64–P10-T68 (`:2382-2386`) 은 번호와 내용이
  그대로다. P10-T63 (`:2381`) 은 첫 경우 "CRS 선형 단위 없는 LAS: exit 2" 를 `--unit` 을 주지 않은 때로 좁혀 읽는다.
  P10-T64 는 모든 3DGS PLY 의 거부로 통과하므로, 3DGS 로더를 시험한 것으로 세지 않는다. 이름 있는 변경은 아래 **이름
  있는 테스트 변경** 목록에 있다.
* 단계. 문장은 이 PR, 코드는 M2 `claude/phase10-m2` 다. M2 의 코드와 합성 시험이 기대는 앞 단계의 코드는 M1a 뿐이라, M2
  와 M1b 는 나란히 진행할 수 있다 (PO 확인 Q63). 실데이터에서 `ingest k2 register` 를 끝내려면 DatumRecord 가 있어야
  하고, DatumRecord 에는 M1b 의 입력이 필요하다 (`:220-224`) **[read]**. M2 의 merge 앞에는 AC-19 가 있어야 한다 (PO 답
  2026-12-26).

**P10-34 의 자리.** PO 문구: "P10-34 의 깊이 감사 (M3-a) 는 M2 다음 첫 작업으로 둔다." 감사의 설계 (§13.7) 와 Q25–Q32 의
답은 바뀌지 않는다.
* frozen 줄. 단계 PR 표의 M3-a 행 (`:4572`) 은 선행으로 M1a, M1b, #40 을 적는다. 이 결정으로 M2 가 더해지고, M2 뒤에
  여는 단계 PR 가운데 M3-a 가 처음이다.
* 기다리는 것이 하나 더 있다. frozen §1.5 는 M3 앞에 M1b 를 둔다 (`:190`, `:218-219`). M1b 는 E57 경로를 고정하기 전에
  PO 가 실제 Matterport E57 에 `ingest e57 inventory` 와 `ingest e57 pano-map` 을 돌리기를 기다린다 (AC-9, `:2680-2682`)
  **[read]**. 그래서 AC-9 가 늦어지면 M2 가 끝나도 M3-a 는 시작하지 못한다.
* 순서가 앞당겨져도 그대로인 것 (기본값, PO 확인 Q71). M2 가 먼저 오면 현장 감사의 기준으로 Matterport 뿐 아니라 K2
  점군도 쓸 수 있다 (`:4710-4711`). 그러나 현장 감사 (AC-14 (b)) 는 4차 촬영으로 학습한 metric 모델이 있어야 하므로,
  깊이 방식을 정하는 시기는 바뀌지 않는다 **[inferred]**. Q26 의 기본값 (a) 를 그대로 둔다.
* 코드와 테스트. §13.7 과 P10-T130–P10-T136 에 네 가지가 더해진다. 감사가 내는 표면 지표는 M3 표면 편차와 같은 지표라서
  (`:4715`) 부분별 값도 낸다. 부분을 나누는 함수는 M3-a 가 만들고 M3-b 가 다시 쓴다 (P10-T161–P10-T164). 기준 PLY 를
  만든 레코드가 있어야 재고 (P10-T165), centerline 투영을 나눠 한다. 이 둘은 "P10-39" 문단의 규칙이다. 감사 레코드에
  데이터셋의 claim 거부 사유를 옮겨 적는다 (P10-37 ⑯). 기준의 레코드가 있어야 하므로 AC-14 (a) 의 합성 기준도
  `site reference-cloud` 로 만든다 **[inferred]**.
* 단계: M3-a `claude/phase10-m3a`.

**P10-40.** PO 문구: "360·영상 데이터셋에 스캐너 점군 깊이 감독을 쓰는 경로. image-only 경로의 거부
(build_tls_projection) 는 그대로 두고, "스캐너 보조" 로 구분되는 별도 source 로 설계한다. 감독에 쓴 스캔과 평가 기준
스캔은 달라야 하고, 같으면 거부한다." 설계와 규칙은 모두 §13.11 에 있고, PO 문구가 정하지 않은 세부는 기본값이다 (PO
확인 Q72–Q79).
* 뜻. 깊이 감독은 학습 중에 렌더한 깊이를 미리 만든 깊이 표본과 견주는 손실이다. 지금 영상·360 데이터셋에는 SfM 점의
  깊이 (`sfm_tracks`) 만 붙일 수 있고, 스캐너 점군의 깊이 (`tls_projection`) 는 만들 때와 검증할 때 모두 거부된다
  (`minegs/train/supervision/build.py:383-387`, `minegs/train/supervision/depth.py:565-571`) **[read]**. 이 결정은 그 두
  거부를 그대로 두고, 이름이 다른 새 출처 `scanner_assisted` ("스캐너 보조") 를 더한다.
* frozen 줄. P10-35 의 같은 profile 규칙 (`:4461-4466`) 은 센서 행에 그대로 적용되고, 스캐너 보조 행은 따로 목록을
  갖는다 (§13.11 의 "비교 표의 자리"). Phase 4 의 AD-3 규칙 7 은 "TLS depth 는 image-only dataset 에 붙일 수 없다" 고
  넓게 적었다 (`docs/PHASE4_CONTRACT.md:308-309`). 이 결정은 그 문장에 예외를 하나 두는 개정이고, Phase 4 §14.6 이
  표시한다.
* 결과로 알아 둘 것. 이 site 에서 감독에 쓸 수 있는 스캔은 K2 점군뿐이다. 평가 기준이 Matterport E57 의 모든 sweep 을
  합친 점군이기 때문이다 (P10-6, `:4018`; PO 확인 Q86). K2 의 정합에는 tag36h11 이 필요하므로 이 경로에 쓸 자료는 4차
  촬영부터 생긴다 **[inferred]**. 깊이 감독이 표면 편차를 어떻게 바꾸는지는 아직 재지 않았고, 이 계약은 어떤 결과도
  예상하지 않는다.
* 코드와 테스트. 새 모듈과 고치는 자리는 §14.1 에 있다. 새 테스트는 P10-T166–P10-T177 (M3-s), P10-T179–P10-T181 (M3-b),
  P10-T195 (M4) 다. 지킴: `tests/test_phase4_depth.py:392-401` (기존 거부) 은 고치지 않고 통과해야 한다.
* 단계. 문장은 이 PR, 코드는 새 단계 PR M3-s `claude/phase10-m3s` 이고 M3-a 뒤, M3-b 앞이다 (기본값, PO 확인 Q79). 비교
  표의 행은 M3-b 와 M4 가 만든다.

**P10-41.** PO 문구: "M3 표면 편차를 바닥·벽·천장과 어두운 영역으로 나눠 낸다. 전체 값만 내지 않는다." 어두운 영역의
정의는 PO 가 2026-12-26 에 답했다 (§13.10 의 답 3). 바닥, 벽, 천장의 정의와 그 답이 정하지 않은 세부는 기본값이다 (PO
확인 Q81, Q82, Q90, Q86).
* 왜 나누는가. 합성 70 m 갱도 (폭 5 m, 높이 4 m) 에서 바닥만 50 mm 낮춘 표면과 300 mm 낮춘 표면을 재면, 센서에서
  reference 로 잰 거리의 전체 중앙값은 22.4 mm 와 22.5 mm 로 구별되지 않는다. 바닥만 따로 재면 52.5 mm 와 296.5 mm 다.
  바닥과 천장이 함께 50 mm 올라간 표면에서는 단면의 부호 있는 평균이 전체로 −6 mm 이고, 바닥은 −62 mm, 천장은 +55 mm 다
  **[ran]** (`parts_exp3`).
* frozen 줄. AD-18 의 지표, 공통 영역, 0.5 하한 (`:1239-1246`) 과 TH21–TH23, TH26, TH28 의 값은 그대로다. §6.14 의
  `sections`·`surface`·`repeat_pairs` (`:2013-2021`), §13.6 의 step 별 값 (`:4467-4468`), §13.7 의 감사 지표
  (`:4715-4721`) 에 부분별 값이 더해진다. 어두운 영역의 값은 이 지표들에 섞지 않고 따로 낸다. TH28 의 표면 편차는 ED
  깊이로 만든 표면의 점을 재고, 어두운 영역의 값은 중앙 깊이로 만든 점을 재기 때문이다.
* 바닥·벽·천장의 정의. 부분의 이름은 reference 점군만 보고 정한다. 센서의 표면으로 정하면 틀린 표면이 자기 부분을 바꿀
  수 있기 때문이다. 이름은 비교마다 한 번 계산하고, 모든 센서와 두 step 과 두 영역 (공통, 센서 자기 영역) 에 같은 것을
  쓴다.
  1. reference 의 정합용 부분표본 (AD-32, `:1472-1477`) 을 0.05 m voxel 로 솎는다. 감사의 기준이 K2 점군일 때처럼 그
     파일이 없으면 같은 방법 (최대 2,000,000 점, seed 0) 으로 뽑는다. 남은 점마다 0.3 m 안의 이웃으로 평면을 맞춰 법선을
     얻는다. 이웃이 6 개보다 적은 점은 `unclassified` (미분류) 다.
  2. 법선과 그 자리 단면 frame 의 위쪽 축 (`minegs/core/centerline.py:79-89`) 사이의 각을 0°–90° 로 잰다. 이 각이 45° 를
     넘으면 `wall` (벽) 이다.
  3. 나머지 점은 같은 1 m 구간의 중간 높이보다 낮으면 `floor` (바닥), 높으면 `ceiling` (천장) 이다. 중간 높이는 그 구간
     점 높이의 5 백분위와 95 백분위의 가운데다.
  4. reference 의 모든 점은 가장 가까운 솎은 점의 이름을 받는다. reference 에서 센서로 잰 거리는 출발한 reference 점의
     부분에 넣는다. 센서에서 reference 로 잰 거리는 그 센서 점에서 가장 가까운 reference 점의 부분에 넣는다. 그 거리가
     TH28 의 1.0 m 를 넘어도 그 점을 버리지 않고 같은 방법으로 부분을 정한다.
  5. 단면의 각도 칸은 그 칸의 reference 점 절반 넘게 가진 이름을 받고, 그런 이름이 없으면 `unclassified` 다.
  6. centerline 이 거의 연직인 자리 (`minegs/core/centerline.py:83` 의 0.99 규칙) 는 모두 `unclassified` 다.
* 정의의 근거. 상자, 아치, 작업대가 있는 아치, 원의 합성 단면에서 이 규칙은 면의 실제 기울기로 정한 이름과 99.1–99.6 %
  일치했다. 앞의 셋은 centerline 을 바닥 위 0.3 m, 1.5 m, 3.0 m 에 두어도 결과가 같았다 **[ran]** (`parts_exp8`). 45° 는
  벽과 바닥 사이를 똑같이 가르는 값으로 고른 계약 상수다. 0.05 m, 0.3 m, 이웃 6 개, 5·95 백분위는 처리 상수다 (TH29 의 q
  와 같은 분류, `:1463-1465`). 모두 합격선이 아니고 TH 행이 아니다. site.yaml 이나 CLI 로 바꿀 수 없고, 4차 촬영 전에
  고정하며, 레코드와 출력 id 의 매개변수에 들어간다.
* 정의의 한계. 부분은 면의 방향이지 물건의 이름이 아니다. 장비와 작업대의 윗면은 바닥으로, 옆면은 벽으로 센다. 아치
  천장은 45° 보다 가파른 아랫부분이 벽으로 센다: 합성 아치를 50 mm 올리면 천장은 52.6 mm, 벽은 45.4 mm 로 나온다
  **[ran]** (`parts_exp3`). 바닥을 300 mm 높게 만든 표면에서는 바닥 점의 12 % 가 벽 쪽으로 센다 **[ran]**
  (`parts_exp3`). reference 에서 센서로 잰 거리 (completeness) 는 reference 점에서 출발하므로 이렇게 섞이지 않는다.
  그래서 두 방향을 모두 낸다.
* 어두운 영역의 정의 (PO 답 2026-12-26). PO 문구: "실험의 정의를 쓴다. 구간을 적는 방식은 쓰지 않는다. 조명이 카메라와
  함께 움직여 같은 벽이 장면에 따라 어둡기도 밝기도 하다". 그래서 갱도의 어느 구간이 아니라 장면마다 어두운 화소를
  정한다. 장면은 기준 촬영의 사진 한 장이다. 아래 순서로 계산한다. 따옴표 안이 PO 문구이고, 나머지 세부는 기본값이다 (PO
  확인 Q90, Q86).
  1. 장면. "기준 촬영" 은 평가 기준 점군이 나온 촬영, 곧 `datum.e57_dataset` 의 Matterport E57 사진으로 읽는다. "기준
     스캔" 은 그 점군이고 아래에서 reference 라고 적는다. 학습용과 시험용 사진을 모두 쓴다. "밝기를 처리하지 않은 원본
     사진" 은 E57 에서 꺼낸 파일의 바이트 그대로이고 (`minegs/ingest/e57/extract.py:98-103` **[read]**), 파일에 저장된
     화소 배열을 그대로 읽는다.
  2. 크기. "기준 크기는 640x640, f 320 이다. 다른 크기는 이 크기로 맞춘 뒤 계산한다." 새 크기는 가로가 원래의 320/fx 배,
     세로가 320/fy 배에 가장 가까운 정수다. K 는 새 크기와 원래 크기의 비로 바꾼다. 화각이 90° 인 정사각형 사진은 언제나
     640×640 이 되고, 화각이 다른 사진도 f 가 320 이라 화소 하나가 보는 각이 같다. 새 화소의 값은 그 화소가 덮는 원래
     화소들의 평균이다. 덮은 넓이를 무게로 쓰고 반올림하지 않는다.
  3. 어두움. 크기를 맞춘 사진에서 "Y = 0.299R + 0.587G + 0.114B (8비트 값 그대로) 의 9x9 평균 < 40" 인 화소다. 색 공간을
     바꾸거나 감마를 풀지 않는다. 9×9 평균을 원래 크기에서 내거나 40 과 먼저 견주면 다른 영역이 된다: 4096 px 합성
     사진에서 겹침 비율 (교집합/합집합) 이 0.60 과 0.84 였다 **[ran]** (`dark_resize`).
  4. 쓰는 화소. "사용 마스크를 11x11 로 깎은 안쪽" 이다. 사용 마스크는 그 데이터셋의
     `masks/<확장자까지 쓴 이미지 이름>.png` 이고 (0 은 쓰지 않는 화소), 없으면 사진 전체다. 사용 마스크의 크기도 같게
     맞추고, 쓰지 않는 화소를 조금이라도 덮는 새 화소는 쓰지 않는다. 사진의 바깥도 쓰지 않는 곳이다. 그래서 가장자리에서
     5 화소가 빠지고, 4 화소까지만 보는 9×9 평균에는 쓰지 않는 화소가 섞이지 않는다.
  5. 깊이. "기준 스캔까지 깊이 10 m 안" 의 깊이는 카메라 앞 방향으로 잰 거리다. reference 의 모든 점을 2 에서 정한
     크기와 K 로 투영하고, 그 크기의 4×4 화소 칸마다 가장 가까운 점의 깊이를 남긴다. 그 깊이가 둘레 3×3 칸의 가장 작은
     깊이보다 15 % 넘게 크면 앞면의 틈으로 보인 뒷면이므로 그 칸을 버린다. 0.1 m 보다 가까운 점은 쓰지 않는다. 이 가림
     규칙만 `build_tls_projection` 과 같고 (`minegs/train/supervision/build.py:361-364`, `:439-455` **[read]**), 그
     함수의 hold-out 제외와 표본 상한은 쓰지 않는다. 한 칸의 화소는 모두 그 칸의 깊이를 갖는다. 깊이가 없는 칸은 10 m
     안인지 알 수 없으므로 뺀다. 4 와 5 를 모두 지난 화소 가운데 3 에 드는 것이 어두운 화소이고, 나머지가 어둡지 않은
     화소다.
  6. 모델의 점. "중앙 깊이로 만든 점" 이다. run 의 step 마다 §13.7 의 중앙 깊이를 그 장면의 자세와 2 의 K 로 렌더하고,
     화소의 중심에서 TLS_GLOBAL 의 점으로 되돌린다 (`minegs/eval/surface/depth.py:41-57` 의 규약 **[read]**). 중앙
     깊이가 없는 화소 (누적 불투명도 0.5 미만) 에는 값이 없다.
  7. 오차. 그 점에서 "기준 스캔까지의 거리 (10 cm 안이면 면까지의 거리)" 다. 먼저 reference 의 모든 점 가운데 가장
     가까운 점까지의 거리를 잰다. 0.10 m 를 넘으면 그 거리가 오차이고 상한은 없다. 0.10 m 이하면 면까지의 거리가 오차다.
     면은 reference 의 점들에 맞춘 평면이다. 모든 점을 0.05 m voxel 로 솎아 voxel 마다 파일에서 가장 먼저 나온 점을
     남기고 (`minegs/core/pointcloud.py:143-149` **[read]**), 남은 점마다 그 둘레 0.10 m 안의 reference 점 모두에 평면을
     맞춘다. 평면은 점에서 수직으로 잰 거리의 제곱합이 가장 작은 것이다. 화소의 점에서 가장 가까운 reference 점을 찾고,
     거기서 가장 가까운 솎은 점의 평면을 쓴다. 0.10 m 안에 점이 6 개보다 적으면 평면이 없고, 오차는 점까지의 거리다.
  8. 집계. "장면별 중앙값을 평균한다. 장면에 표본 50개 미만이면 뺀다." 표본은 어두운 화소 가운데 값이 있는 화소다.
     화소를 건너뛰지 않고 모두 센다. 평균은 장면마다 무게가 같은 산술 평균이다.
  9. "덮은 비율을 함께 낸다." 어두운 화소 가운데 값이 있는 화소의 비율이고, 뺀 장면까지 모든 장면을 합쳐 낸다.
  10. 8 과 9 를 같은 장면의 어둡지 않은 화소에도 따로 한다. 어두운 쪽의 값만으로는 그 크기가 어두움 때문인지 견줄 데가
      없기 때문이다.
* 면을 이렇게 정한 이유. 가장 가까운 점 하나를 지나는 평면을 쓰면 오차가 작게 읽힌다. 조밀하고 잡음이 있는 점군에서 가장
  가까운 점은 잡음이 모델 쪽으로 튄 점이기 때문이다. 1 m² 에 20,000 점인 합성 점군에서 아는 오차 30 mm 가 점 잡음 5 mm
  와 10 mm 일 때 21.3 mm 와 12.3 mm 로 읽혔고, 위의 평면으로는 30.0 mm 와 29.9 mm 였다. 정합용 부분표본 (AD-32) 에
  평면을 맞추지도 않는다. 그 점 수는 2,000,000 개로 정해져 있어 현장이 길수록 성기고, 같은 오차가 현장 길이에 따라
  다르게 읽히기 때문이다. 둘레 18 m 인 갱도의 밀도를 흉내 내면 30 mm 가 길이 70 m 에서는 30.0 mm, 600 m 에서는 26.7 mm
  로 읽혔다 **[ran]** (`dark_plane`).
* 마스크는 하나다. PO 문구: "마스크는 기준 촬영의 원본 사진으로 한 번 만들고, 비교하는 모든 모델에 같은 것을 쓴다.
  센서마다 자기 사진으로 만들지 않는다 (자동 노출이 다르다)." 합성에서 기준 사진의 어두운 곳에 60 mm, 나머지에 15 mm 의
  오차를 준 모델은 기준 마스크로 60.0 mm 로 읽힌다. 센서의 사진으로 마스크를 만들면 노출이 한 단계 어두운 사진에서는
  29.4 mm, 고정 투광등만 쓴 사진에서는 40.2 mm 로 읽혔다 **[ran]** (`dark_exposure`).
  * 새 명령 `minegs site dark-masks DATASET_DIR --reference REF_DIR --out-root DIR` (CPU) 가 `dark_<id>/` 에 장면마다
    PNG 하나 (0 은 영역 밖, 128 은 어둡지 않음, 255 는 어두움) 와 `dark_masks.json` 을 쓴다. site.yaml 과 모델은 읽지
    않는다. Phase 9 §15.1 의 런처 허용 목록에는 넣지 않는다. 화면에 장면 수, 어두운 화소의 비율, 어두운 화소가 50 개
    이상인 장면 수를 찍는다.
  * site.yaml 의 선택 key `dark_masks: {path, record_sha256}` 로 핀한다. 핀 순서 (`:1725-1736`) 에서 2 단계 뒤면 언제든
    된다. DatumRecord 는 이것에 묶이지 않으므로 앞 레코드가 무효가 되지 않는다.
  * 거부 (exit 2): DATASET_DIR 이 0C `e57_pinhole` 데이터셋이 아님, REF_DIR 의 레코드가 검증되지 않거나 다른 데이터셋의
    것임, 사진의 sha256 이 그 데이터셋 manifest 의 `source_assets` 에 없음, 8 비트 RGB 나 회색이 아닌 사진, PINHOLE 과
    SIMPLE_PINHOLE 밖의 카메라 모델, 사진이나 사용 마스크의 크기가 카메라와 다름, out 이 이미 있음.
* 장면의 깊이. `site surfaces` (`:4477-4478`) 가 두 step 의 표면을 만들 때 같은 checkpoint 로 모든 장면의 중앙 깊이도
  렌더한다. 렌더러는 M3-a 의 것이다. 장면의 자세는 float64 로 TLS_GLOBAL 을 거쳐 그 run 의 LOCAL_METRIC 으로 옮긴다. 그
  사진들로 학습한 run 에는 아래처럼 값을 내지 않으므로 렌더하지도 않는다. 결과는 표면 디렉터리의 `scene_depth/` 에 두고
  `surface.json` 의 선택 필드 `scene_depth` 가 sha256 으로 묶는다. 장면은 학습에 쓴 화면이 아니므로 깊이가 하나도 없는
  장면도 거부하지 않고 덮지 않은 화소로 센다. 이 렌더러의 이름은 `known_renderer_names` 밖이라 이 깊이가 표면이 될 수
  없다 (P10-T134). 어두운 영역이 중앙 깊이를 쓰는 것은 P10-34 의 깊이 방식을 정한 것이 아니다.
* 값이 있는 행. minegs 로 학습한 센서 행과 스캐너 보조 행이고, 두 step 을 모두 낸다. 공통 영역 (TH23) 으로 자르지
  않는다. PO 문구가 영역을 장면과 화소로 정했기 때문이다. 아래에서는 값이 null 이고 사유를 적는다.

| 사유 | 언제 |
|---|---|
| `dark_masks_not_pinned` | site.yaml 에 `dark_masks` 핀이 없음. md 에 "어두운 영역: 마스크 없음 (site dark-masks 를 먼저 돌린다)" 이라는 줄이 나온다 |
| `no_trained_model` | K2 점군의 행. 중앙 깊이를 낼 모델이 없다 |
| `trained_on_reference_capture` | 마스크를 만든 데이터셋으로 학습한 run (Matterport 의 모델). 행의 이름이 아니라 run 의 데이터셋으로 판정한다 |
| `too_few_pixels` | 어두운 (또는 어둡지 않은) 화소가 50 개 이상인 장면이 하나도 없음. 모든 행에 같다. 사진의 노출이 이미 고르게 맞춰져 있으면 이렇게 될 수 있다. 이때도 40 을 옮기지 않는다 |
| `too_few_samples` | 그런 장면은 있으나, 이 모델의 값이 50 개 이상인 장면이 없음 |

* Matterport 모델에 값을 내지 않는 이유. 그 모델은 바로 이 사진들로 학습했고 초기 점도 평가 기준과 같은 스캔에서 왔다
  (`minegs/dataset/materialize.py:756-762` **[read]**). 그래서 작은 오차가 잘 복원한 결과인지 기준을 물려받은 결과인지
  가릴 수 없다. frozen §8.6 도 reference 행의 단면과 표면을 재지 않는다 (`docs/PHASE10_CONTRACT.md:2273`).
* 결속 (`eval compare-sensors`, exit 2): 마스크의 데이터셋이나 reference 가 `datum` 의 것과 다름, 마스크를 만든 뒤 그
  데이터셋의 사용 마스크가 바뀜 (`scenes[].usage_mask_sha256` 이 지금의 `masks/` 파일과 다르거나 한쪽에만 있음), 장면
  깊이의 카메라가 마스크의 장면과 다름, 마스크를 핀했는데 값을 내야 하는 행에 장면 깊이가 없음, 행마다 중앙 깊이
  렌더러의 이름이나 판이 다름.
* 값 옆에 언제나 적는 것. 쓴 장면 수, 화소가 모자라 뺀 장면 수, 모델에 깊이가 모자라 뺀 장면 수, 덮은 비율이다. 덮은
  비율만으로는 빠진 장면이 보이지 않는다. 합성에서 네 장면의 중앙값이 10, 12, 15, 100 mm 인 모델의 값은 34.3 mm 인데,
  화소가 적은 마지막 장면에 깊이가 없으면 12.3 mm 로 읽히고 덮은 비율은 0.993 이었다 **[ran]** (`dark_sampling`).
  신뢰구간은 내지 않는다. 한 자리에서 찍은 여섯 장이 서로 따로 얻은 표본이 아니기 때문이다.
* 읽는 법과 한계. md 의 어두운 영역 표 아래에 고정 문장 셋을 언제나 적는다: "기준 촬영의 사진이 어두운 곳이다. 그 행의
  센서 사진이 어두운 곳이 아니다.", "이 값은 표면 편차와 다른 점, 다른 거리, 다른 집계로 냈다. 두 값을 견주지 않는다.",
  "40, 9×9, 10 m 는 2026-12-21 자료로 한 실험의 값이다. 그 자료에 적용한 결과는 탐색이다."
  * 등이 카메라와 함께 움직이면 어두운 화소는 먼 화소이기도 하다. 합성 장면에서 깊이의 중앙값이 어두운 화소는 4.4 m,
    어둡지 않은 화소는 2.5 m 였다 **[ran]** (`dark_exposure`). 그래서 두 값의 차이가 어두움 때문이라고 읽지 않는다.
  * 10 cm 에서 거리의 정의가 바뀌므로 그 근처의 값에는 턱이 있다. 점 잡음 2 mm 에서는 2 mm 쯤, 10 mm 에서는 20 mm
    쯤이었다. 0.4 m 마다 굽이치는 30 mm 요철에서는 오차가 없어도 4 mm 쯤으로 읽혔다 **[ran]** (`dark_plane`).
  * E57 에 이런 사진이 없으면 `e57_pinhole` 데이터셋도 DatumRecord 도 만들 수 없어 (`minegs/site/consume.py:124-128`
    **[read]**) 비교 표 자체가 없다. 사진이 있는지는 AC-9 에서 안다.
  * E57 을 만든 쪽이 사진의 밝기를 이미 바꿨는지 minegs 는 알 수 없다. E57 안에 따로 든 사진 마스크도 읽지 않는다.
* 고정과 탐색. PO 문구: "40, 9x9, 10 m 는 이번 계약에서 고정한다. 12-21 자료로 만든 실험의 값이므로 12-21 자료에 적용한
  결과는 탐색으로만 적는다." 그래서 이 수와 위의 다른 상수에는 CLI 와 site.yaml 의 옵션이 없고, 4차 촬영의 자료를 본
  뒤에도 바꾸지 않는다. 12-21 자료 (3차 촬영) 의 태그는 tagStandard41h12 라 DatumRecord 와 비교 표를 만들 수 없다. 그
  자료로 minegs 가 낼 수 있는 것은 마스크와 어두운 화소의 비율까지이고, 어느 문서에서나 "탐색 (12-21 자료)" 이라는 제목
  아래에만 적는다.
* 값을 내는 규칙. md, csv, console 은 바닥, 벽, 천장, 미분류, 전체를 언제나 이 순서로 함께 내고, 바로 뒤에 어두운 영역의
  표를 낸다. 어두운 영역의 값이 없으면 사유를 적은 줄이 그 자리에 나온다. 전체 값만 있는 표나 줄은 없다. json 에서도
  부분별 값과 `dark_region` 이 필수 항목이라, 그것이 없는 레코드는 검증을 통과하지 못한다. 표면 거리와 단면의 dr 을 모두
  부분별로 낸다. 면적 오차는 닫힌 단면 전체의 양이라 나누지 않고, 전체 값이라고 적는다. status 가 undecidable 이면
  부분별 값과 어두운 영역의 값도 `diagnostic` 아래에 둔다 (`:2029`).
* 점이 적은 부분. 부분의 점이 20 개 (TH22 의 수) 보다 적으면 값은 0 이 아니라 null 이고, 사유와 점 수를 적는다. 부분마다
  reference 의 점 간격 중앙값도 적는다. 거리가 점과 점 사이의 거리라서, 오차가 전혀 없어도 점이 성기면 중앙값이 커지기
  때문이다: 1 m² 에 1,587 점이면 11.8 mm, 400 점이면 23.3 mm 다 **[ran]** (`parts_exp4`). 단면에는 부분마다 관측한 각도
  칸의 비율을 적는다. 유효한 단면도 180 칸 가운데 18 칸까지 비어 있을 수 있고 (TH22), 그 칸이 모두 바닥일 수 있다.
* 레코드의 블록. SensorComparisonRecord 와 DepthAuditRecord 의 부분별 값은 아래의 같은 꼴이다. 어두운 영역의 필드
  (`dark_region`, `dark_masks`, `scene_depth`, DarkMaskRecord) 는 **레코드 버전** 표 아래의 필드 목록에 있다.

  ```text
  surface_parts       비교나 감사 하나에 한 번 (by_step 과 per_mode 의 밖)
    definition        {source_sha256, voxel_m, normal_radius_m, min_neighbours, boundary_deg, up, side}
    reference         floor, wall, ceiling, unclassified 마다 {share, n_points, spacing_p50_m}

  parts               floor, wall, ceiling, unclassified 마다
    surface 에서      {accuracy, completeness, n_points {accuracy, completeness}, ci}
    sections 에서     {median_abs_dr_m, p95_abs_dr_m, mean_signed_dr_m, n_stations, n_bins,
                       bins_observed_fraction, ci}
  ```

  * `parts` 는 표면과 단면의 영역 (`common`, `own_domain`) 마다 전체 값 옆에 있다. 단면의 `per_station[]` 과
    `repeat_pairs[]` 의 `metrics`, `sections_between` 에도 있다. 감사에서는 깊이 방식 (`per_mode`) 마다 있다.
  * `share` 는 솎은 점 가운데 그 부분의 비율이다. `parts` 의 `n_points` 는 그 방향의 통계에 들어간 점의 수이고,
    `reference` 의 `n_points` 는 그 부분에 든 reference 점의 수다.
  * `parts` 는 위에 적은 자리에서 빠질 수 없다. 값을 낼 수 없으면 null 이고 사유를 적는다. 사유는 `no_reference_points`,
    `no_sensor_points`, `too_few_points` (1–19 점), `centerline_vertical` 이다. 구간 (`ci`) 만 낼 수 없으면
    `fewer_stations_than_block` 이다 (station 이 TH26 의 블록 5 보다 적음).
* 부호와 크기. dr 은 바깥쪽이 + 이므로 바닥의 + 는 바닥이 너무 낮다는 뜻이고 천장의 + 는 너무 높다는 뜻이다. dr 은
  centerline 에서 잰 반경의 차라서 바닥을 50 mm 내리면 평균 61 mm 로 읽힌다 **[ran]** (`parts_exp3`). md 의 머리에 두
  가지를 적는다.
* G1-M3 의 S_noise (`:2538-2539`). 센서와 reference 의 점을 따로 뽑으면 TH28 의 점 수 한도에서 점 간격이 값에 섞여,
  요구한 6.7 ± 1.0 mm 대신 15.4 mm 가 나온다. 점 수를 한도 안에 두고 reference 의 점 자체에 잡음을 더한 표면이면 6.75 mm
  다 **[ran]** (`parts_exp4`, `s_noise`). frozen 값은 둘 다 그대로 두고 M3-b 가 조건을 지키는 장면을 고른다.
* 코드. M3-a 가 부분 이름과 부분별 통계의 순수 함수를 만들고 깊이 감사가 그것을 쓴다. M3-b 가 `eval compare-sensors`
  에서 다시 쓴다. `compare_clouds` 는 가장 가까운 점의 번호를 돌려주지 않으므로
  (`minegs/eval/geometry/metrics.py:36-42`, `:82-112`) **[read]**, 그것을 고치지 않고 같은 seed 로 같은 부분표본을 뽑는
  함수를 새로 둔다. 전체 값은 `compare_clouds` 의 값과 정확히 같아야 한다. `eval geometry` 와 GeometryReport 는 바뀌지
  않는다. 마스크와 어두운 영역의 값은 M3-b 가 CPU 코드로 만든다.
* 깊이 감사의 어두운 영역. `eval depth-audit` 는 site.yaml 을 읽지 않고 (`:4724`) 그 run 의 학습 화면만 렌더하므로
  어두운 영역의 값을 내지 않는다. 레코드의 `dark_region` 은 null 이고 사유는 `site_yaml_not_read` 이며, 화면에도 "어두운
  영역: 감사는 site.yaml 을 읽지 않음" 이라는 줄이 나온다.
* 테스트. 새 것은 P10-T161–P10-T164 (M3-a), P10-T182–P10-T193 (M3-b), P10-T196 (공통) 이다. 어두운 영역의 시험은
  P10-T187 과 P10-T189–P10-T193 이다. P10-T187 과 P10-T189–P10-T192 의 값과 변이는 합성 장면에서 확인했다 **[ran]**
  (`dark_tests`, `dark_plane`). M3-a 의 합성기나 M3-b 의 명령이 있어야 하는 셋은 돌려 보지 않았다: P10-T189 의 PNG 를
  다시 만드는 비교, P10-T191 의 부유물과 ED 의 경우, P10-T193.
* 단계. 문장은 이 PR, 부분의 함수와 감사와 중앙 깊이 렌더러는 M3-a, `site dark-masks` 와 장면 깊이와 비교 표는 M3-b 다.
  site.yaml 의 key `dark_masks` 의 구조는 M2 (SiteRecord 1.1) 가 넣는다. M3-b 전에는 이 핀을 검증할 코드가 없으므로
  거부한다.

**P10-42.** PO 문구: "사진 밝기 전처리는 보류한다. 조명 맞춤 실험이 끝난 뒤 정한다."
* 뜻 (기본값, PO 확인 Q83). 여기서 사진 밝기 전처리는 원본 파일의 화소를 SfM, 태그 검출, 학습, 깊이 감독이 읽기 전에
  밝기, 대비, 감마, 색을 바꾸는 일이다. PO 가 이 결정을 다시 열 때까지 어느 단계 PR 도 그런 코드나 옵션을 더하지 않는다.
  기본이 꺼짐인 옵션도 더하지 않는다. 모든 센서, 측정 경로와 시각용 경로에 같다.
* 지금의 코드. minegs 에는 사진의 밝기를 일부러 바꾸는 단계가 없다.
  `grep -rnE 'equalizeHist|createCLAHE|autocontrast|ImageEnhance|ImageOps|match_histograms' minegs` 는 비어 있고
  **[ran]**, 두 밝기로 된 합성 사진은 360 crop 과 절반 축소를 지난 뒤에도 회색 값 1 안에서 그대로였다 **[ran]**
  (`parts_exp9`).
* 바뀌지 않는 것. P10-41 의 마스크를 만들려고 밝기를 재는 일은 전처리가 아니다. 학습, SfM, 태그 검출이 읽는 사진을
  바꾸지 않기 때문이다. 렌더한 뒤 지표만 보정하는 `*_cc` (P10-7, `:4019`), 검사 사진의 색 공간 변환 (P10-24, `:4044`),
  촬영 때 노출을 고정하는 지침 (AC-7, `:2674`), 학습 중에 이미지마다 색을 맞추는 모형
  (`docs/PHASE4_CONTRACT.md:377-382`) 은 전처리가 아니고 그대로다. "지하 조명 변동은 백엔드 capability 로 처리"
  (`docs/ARCHITECTURE.md:266`) 라는 문장도 그대로다.
* 다시 여는 방법. PO 가 실험이 끝났다고 말하고 새 계약 개정이 있어야 한다. 그 개정이 대상 센서, 방법과 고정 값, 기록할
  자리를 적는다. PO 의 실험은 K2 사진을 썼는데 minegs 는 K2 사진으로 학습하지 않으므로 (P10-9 (c), `:4021`), 어느 센서에
  적용할지도 그때 정한다.
* 알 수 없는 것. minegs 밖에서 밝기를 바꾼 사진은 minegs 가 알아볼 수 없다. 기록하는 sha256 은 받은 파일의 것이기
  때문이다.
* frozen 줄, 코드, 테스트, 단계: 없다. 기록만 하는 결정이다.

**추가 negative test (planned).** 표는 계획이고 각 단계 PR 이 쓴다. Phase 10 의 번호는 §13.6 의 P10-T147 (`:4523`) 을,
Phase 3 은 T55 를, Phase 9 는 V-T75 를 잇는다. 번호는 단계 순서 (V1 후속 2, P10-37 의 단계 PR, M2, M3-a, M3-s, M3-b, M4,
공통) 로 매겼다. §9 머리의 규칙 (`:2309-2315`) 이 그대로 적용된다: 기대 종료 코드를 단언하고, traceback 이 없어야 하고,
"규칙을 끄면" 의 변이에서 실패해야 한다. Phase 3 과 Phase 9 의 테스트는 id 앞에 계약 이름을 적는다.

| id | 단계 | 결정 | 테스트 | 규칙을 끄면 |
|---|---|---|---|---|
| Phase 3 T56 | V1 후속 2 | P10-36 ② | global 경로의 명령 목록: rig 설정이 있으면 `COLMAPGlobal.commands` 가 ② 의 아홉 명령을 그 순서와 옵션으로 내고, 5 번에 필수 인자 `--database_path` 가 있다. rig 설정이 없으면 지금의 목록과 같다 | 6 번 `bundle_adjuster` 를 빼면 실패 (⑪ 대로 ⑥ 의 검사는 이 변이를 잡지 못한다). 5 번 `rig_configurator` 나 그 `--database_path` 를 빼거나, rig 설정이 없는 입력에도 5 번을 더하면 실패 |
| Phase 3 T57 | V1 후속 2 | P10-36 ⑤ | incremental 경로: rig 설정이 있을 때만 `mapper` 에 `--Mapper.ba_refine_sensor_from_rig 0` 이 있고, 진단 명령 둘이 끝에 붙는다 | 옵션을 빼면 실패 |
| Phase 3 T58 | V1 후속 2 | P10-36 ③·⑩ | `--BundleAdjustment.refine_*` 의 K 옵션 셋은 6 번에서 `fix_intrinsics` 일 때만, 8 번에서는 언제나 0 이다 | 6 번에서 빼면 마지막 BA 가 K 를 바꾸고 (TH7), 8 번에서 빼면 진단이 관계와 K 를 섞는다. 둘 다 실패 |
| Phase 3 T59 | V1 후속 2 | P10-36 ⑥–⑧ | 검사 함수 (순수 함수): 설정값대로 만든 모델은 17 자리 텍스트를 거쳐도 두 허용치 아래다. crop 하나를 1e-5° 돌리거나 중심을 간격의 1e-5 배 옮기면 위다. pitch 가 두 줄인 ring, 첫 crop 이 등록되지 않은 파노라마, 상대 위치가 0 이 아닌 설정값에서도 맞다 | 설정값을 자기 자신과 비교하거나, 중심을 보지 않거나, pitch 를 무시하거나, 기준 crop 을 첫 등록 crop 이 아니라 첫 crop 으로 두면 실패 |
| Phase 3 T60 | V1 후속 2 | P10-36 ④·⑦·⑨ | 실제 실행이라고 보고하는 backend (테스트가 `get_sfm_backend` 를 바꿔 넣음) 가 낸 모델: crop 하나를 0.1° 돌린 것, 중심 하나를 옮긴 것, 등록 파노라마가 하나뿐인 것, global 실행이 `mapper/1` 을 함께 남긴 것, incremental 실행이 binary 만 든 `sparse/1` 을 함께 남긴 것 (뒤의 둘은 `--component 0` 을 주어도). 각각 exit 2 이고 `sfm.json` 이 없으며, 앞 둘의 메시지에 두 최댓값, crop 이름, 허용치가 있다 | 검사를 빼면 exit 0. 허용치를 TH10 의 0.5° 로 두면 0.1° 가 exit 0. `mapper/` 를 보지 않거나 TXT 파일이 있는 디렉터리만 세면 뒤의 둘이 exit 0 |
| Phase 3 T61 | V1 후속 2 | P10-36 ⑨ | 대체 실행 (`executor=`) 이 낸, crop 하나를 0.1° 돌린 모델: 레코드를 쓰고 verdict 는 `not_judged`, 잰 회전은 0.1°, `free_ba` 는 null 이다. 등록 파노라마가 하나뿐인 대체 모델도 레코드를 쓰고, `max_translation_over_step` 은 null 이며 사유는 `fewer_than_two_registered_parents` 다 | 대체 실행도 거부하면 실패 (P10-T125 의 0.45° 도 실패한다). 잴 수 있는 값을 null 로 두거나, 잴 수 없는 값을 사유 없이 두어도 실패 |
| Phase 3 T62 | V1 후속 2 | P10-36 ⑭ | SfmRecord 1.0 파일이 1.1 로 읽히고 `rig_relation` 은 null 이다. video 와 image_set 의 새 레코드도 null 이고 `options` 에 `rig_relation` 키가 없다 | migration 을 빼면 1.0 파일을 읽지 못해 실패. 모든 kind 에 키를 쓰면 실패 |
| Phase 3 T63 | V1 후속 2 | P10-36 코드 | `ingest video sfm --dry-run` 이 360 frame set 에서 찍는 명령이 실행 때의 목록과 같고 OUT 을 만들지 않는다 | rig 설정을 채우지 않으면 rig 명령이 빠져 실패 (지금의 동작) |
| P10-T148 | V1 후속 2 | P10-36 ⑬ | `tags triangulate --sfm`: `real_sfm_execution: true` 인 360 SfM 의 `rig_relation` 이 null 이거나 `not_judged` 면 exit 2, 태그 레코드 없음, 메시지가 `ingest video sfm` 을 짚음. 그 앞에 TH7–TH10 의 한 줄이 나온다. 대체 실행은 지금처럼 exit 0 | 거부를 빼면 exit 0. 거부를 그 한 줄보다 앞에 두면 한 줄이 없어 실패 |
| Phase 9 V-T76 | V1 후속 2 | P10-36 ⑭ | `visual run` 재개: `options.rig_relation` 이 없는 video360 SfM 은 "differs" (exit 2, 바이트 그대로), 새로 만든 것은 건너뜀. 그 키가 없는 video·image_set SfM 도 건너뜀 | 비교를 빼면 옛 video360 이 건너뛰어짐. 모든 kind 에 비교하면 video·image_set 이 "differs". 둘 다 실패 |
| G1-M1a-360-real (번호 그대로, 단언 추가) | V1 후속 2 | P10-36 ②·⑥·⑩ | 실제 COLMAP 4.0.4: `rig_relation.verdict` 가 `unchanged`, `commands` 에서 `global_mapper` 뒤에 `rig_configurator` 와 `bundle_adjuster` 가 있음, `free_ba` 의 두 값이 기록됨 (판정하지 않음). 기존 단언은 그대로다 | 5 번을 빼면 verdict 가 나오지 않아 실패. 옵션을 무시하는 COLMAP 판에서도 실패 |
| Phase 3 T64 | V1 후속 2 | P10-38 ② | `tests/test_phase3_focal_diagnostic.py`: 테스트가 만든 MOV 와 EXIF 사진으로 status 넷 (`compared`, `no_35mm_value`, `synthetic_crop_K`, `mixed_35mm`). 비율이 1 에서 크게 벗어나도 exit code 와 거부가 달라지지 않는다 | 비율을 거부로 쓰면 실패. 값이 섞인 폴더를 `compared` 로 적으면 실패 |
| Phase 3 T65 | V1 후속 2 | P10-38 ② | FrameSetRecord 1.2: 35 mm key 가 있는 합성 MOV 의 frame set 은 `camera_metadata` 에 값과 key 를 갖고, key 가 없는 영상과 사진 폴더는 null 이다. 1.0 과 1.1 의 frame set 이 그대로 읽힌다 | key 를 읽지 않거나 migration 을 빼면 실패 |
| Phase 3 T66 | P10-37 의 단계 PR | P10-37 ②·③·④ | `--kind dual_fisheye`: 테스트가 만든 MP4 의 Image Type 2 는 받음. 1, 3, 4, 5, 6, 문서에 없는 값, stitched XML, 읽을 수 없는 RMKN, 증거 없음, MP4 가 아닌 파일, 영상 스트림 둘, 디렉터리, `--lens-calibration` 없음: 각각 exit 2, 아무것도 쓰지 않음, `--overwrite` 도 옛 frame set 을 지우지 않음 | 증거 없는 파일이나 3 을 받거나, 보정 파일 없이 진행하면 exit 0 |
| Phase 3 T67 | P10-37 의 단계 PR | P10-37 ④·⑤ | 보정 파일의 ⑤ 거부를 하나씩 (`front` 없음, 왼쪽 절반에 있는 `front`, `rotation_ccw_deg` 가 270 인 `front`, `rear` 만 있고 `rear_from_front` 없음과 그 반대, 겹친 자리, 프레임 밖, 화상 밖의 중심, 1920 × 960 영상에 3840 × 1920 의 파일, 최대 각 90°, 늘어나지 않는 곡선, 0 인 이동, 길이가 1.001 인 quaternion, 45° 의 `rotation_ccw_deg`, 없거나 낯선 `method`·`pixel_center`, 다른 카메라 모델, 낯선 key): 각각 exit 2. `--scale-width` 를 주면 줄인 크기가 보정 파일과 맞아도 exit 2. 앞 렌즈만 있는 파일과, quaternion 을 소수 다섯 자리로 적은 파일은 받음. 받은 파일은 복사본과 sha256 이 frame set 에 남음 | 거부 하나를 빼면 그 경우가 exit 0. 줄인 프레임의 크기와 견주면 `--scale-width` 의 경우가 exit 0 |
| Phase 3 T68 | P10-37 의 단계 PR | P10-37 ⑥ | 모든 이미지에 마스크가 있고, 0 인 화소는 테스트가 따로 계산한 "각이 최대 각을 넘음" 과 같다. `--lens-mask` 의 PNG 를 주면 두 마스크가 모두 쓰라고 한 화소만 남고, 다른 렌즈의 마스크는 바뀌지 않는다. 한쪽에만 구멍이 있는 PNG 가 돌린 화상의 같은 자리를 가린다. 크기가 다르거나, 값 128 이 있거나, 없는 렌즈의 마스크이거나, 남는 화소가 없으면 exit 2. 렌즈마다 남은 비율이 레코드와 화면에 있다. 마스크 하나를 지우면 `check_frameset` 이 거부한다 | PO 의 마스크로 각의 마스크를 갈아 끼우거나, 0 과 255 를 뒤집어 읽거나, 돌리기 전의 화상에 걸면 실패. 지금처럼 마스크에서 이미지 쪽만 검사하면 지운 경우를 받아 실패 |
| Phase 3 T69 | P10-37 의 단계 PR | P10-37 ⑧ | 창 방식이 프레임 하나에 점수 하나를 매기고, 고른 프레임마다 두 렌즈의 화상이 모두 있다. 이름이 `<lens>/<lens>_<stem>.png` 라 rig frame 의 크기가 2 다. 뒤 렌즈를 뺀 보정 파일로도 고른 프레임이 같다. `--fps`·`--blur`·`--hamming` 은 exit 2 | 렌즈마다 따로 고르거나, 쓰는 렌즈의 화상으로만 점수를 재면 고른 프레임이 달라져 실패 |
| Phase 3 T70 | P10-37 의 단계 PR | P10-37 ④·⑫ | 방향마다 색이 다른 합성 프레임에서 crop 화소의 색이 (렌즈, yaw, pitch, K) 가 가리키는 방향의 색이다. 앞 렌즈는 프레임의 오른쪽 절반에 90° 돌아 있고, 중심 cx, cy 는 화상 가운데가 아니다. 뒤 렌즈의 네 `rotation_ccw_deg` 와 두 `pixel_center` 에서 모두 맞고, 같은 렌즈를 두 규약으로 적은 두 파일은 같은 K 를 낸다. `--size` 가 없으면 초점거리 600 px 인 렌즈의 crop 은 1006 px 이고, `--size 1200` 은 exit 2. 가장 먼 화소가 최대 각을 넘거나 렌즈 화상 밖에 떨어지는 crop 은 exit 2. `--n-yaw` 나 `--pano-source` 를 주면 exit 2 | 시계 방향으로 돌리거나, 중심을 돌리기 전의 화상에서 재거나, `pixel_center` 를 무시하면 색이나 K 가 어긋나 실패. 크기나 각의 한계를 빼면 exit 0 |
| Phase 3 T71 | P10-37 의 단계 PR | P10-37 ⑨·⑩ | 렌즈 둘: `rig_config.json` 에 카메라 둘, 저마다의 값, 파일의 회전, 길이 1 인 이동이 있다. 명령에 `--Mapper.ba_refine_*` 의 0 넷과 `--ImageReader.camera_params` 가 있다. 이동의 길이만 다른 두 파일은 같은 `rig_config.json` 을 낸다. 앞 렌즈만: `rig_config.json` 과 `rig_configurator` 가 없고, `--ImageReader.camera_params` 가 파일의 값이며, K 를 고정하는 0 셋이 있다 | 옵션 하나를 빼거나, 이동을 파일의 길이 그대로 적거나, 앞 렌즈만 쓸 때 `--ImageReader.camera_params` 를 빼면 실패 |
| Phase 3 T72 | P10-37 의 단계 PR | P10-37 ⑨ | 이 kind 에서 `--mapper` 없음, `--mapper global`, `--fix-intrinsics` 없음: 렌즈가 하나든 둘이든 각각 COLMAP 을 부르기 전에 exit 2 이고, 메시지가 두 옵션을 적는다 | 조용히 incremental 로 바꾸거나 global 로 돌리면 실패 |
| Phase 3 T73 | P10-37 의 단계 PR | P10-37 ⑪ | 실제 실행이라고 보고하는 backend 의 모델에서 한 프레임의 뒤 렌즈를 0.08° 돌리거나 상대 위치의 방향을 1° 돌리면 (길이는 그대로) exit 2. 같은 변경을 `rigs.txt` 에만 하면 판정이 그대로다. 둘째 재구성이 binary 로 `sparse/1` 에 남아도 exit 2 (앞 렌즈만 쓸 때도). 앞 렌즈만 쓴 실행은 `rig_relation` 이 null 이고 frame set 에 사유 `single_lens` 가 있으며, 어느 출력에도 `unchanged` 가 없다 | 렌즈 간격의 길이만 비교하거나 `rigs.txt` 를 읽으면 실패. TXT 파일이 있는 디렉터리만 세면 둘째 재구성의 경우가 exit 0. 앞 렌즈만 쓴 실행을 `unchanged` 로 적으면 실패 |
| Phase 3 T74 | P10-37 의 단계 PR | P10-37 ⑭ | `dataset from-sfm`: `sparse/0` 의 카메라가 모두 PINHOLE, 자세가 렌즈 자세와 crop 회전의 곱, 한 프레임의 crop 이 group 하나 (렌즈가 하나든 둘이든), source `video360`, 보정 파일과 렌즈마다의 마스크가 `provenance/phase3/` 에 있음. OPENCV_FISHEYE 가 남은 모델은 `dataset from-sfm` 과 image-only Golden Gate 가 exit 2. 이 dataset 의 `dataset depth-supervision --source sfm_tracks` 는 표본을 하나 이상 내고 검증을 통과하며, 렌즈 화상의 관측 하나는 crop 하나에만 있다 | kind 를 열거하지 않으면 source 가 `video` 가 되어 실패. 카메라 모델 검사를 빼면 왜곡을 버린 채 exit 0. 관측을 crop 으로 옮기지 않으면 표본이 0 개라 실패. 겹친 crop 둘에 모두 넣어도 실패 |
| Phase 3 T75 | P10-37 의 단계 PR | P10-37 ⑩ | 이 kind 의 레코드, 화면, 도움말 어디에도 모델 길이에 렌즈 간격을 곱한 값이나 metric 이라는 말이 없고, `metric_state` 는 `arbitrary_scale` 이다 | 렌즈 간격을 곱한 길이를 찍으면 실패 |
| Phase 3 T76 | P10-37 의 단계 PR (실제 COLMAP 4.0.4, CPU job) | P10-37 ⑨·⑪ | 작은 합성 이중 어안 clip: 모든 프레임이 크기 2 인 rig frame, verdict `unchanged`, 카메라 값이 보정 파일과 같음. 같은 clip 을 앞 렌즈만 담은 보정 파일로 돌려도 모두 등록되고 카메라 값이 파일과 같음. Sim(3) 잔차의 한계는 Phase 9 §12.2 의 규칙으로 그 장면에서 정한다 (새 허용치 없음) | `--Mapper.ba_refine_sensor_from_rig 0` 을 빼거나 global mapper 로 바꾸면 관계가 움직여 실패 |
| Phase 3 T77 | P10-37 의 단계 PR | P10-37 ⑯ | 같은 합성 자료에서 `method` 만 다른 두 보정 파일. `checkerboard`: 임계값을 모두 통과한 정합이 `claim_allowed: true` 다. `sfm_self_calibration`: 같은 숫자로도 false 이고, 고정 사유가 정합 레코드, manifest, `judge` 의 거부에 있으며, `eval geometry` 는 `--diagnostic` 없이 exit 3 이다. 정합 레코드의 `claim_allowed` 를 true 로, `claim_refusals` 를 빈 목록으로 고치면 `dataset from-sfm` 이 exit 2. `sfm.json` 의 `intrinsics_source` 만 `lens_calibration:checkerboard` 나 기본값으로 고치고 정합을 다시 만들어도 `dataset from-sfm` 이 exit 2 | 사유를 적기만 하고 읽을 때 다시 계산하지 않으면 고친 정합 레코드가 exit 0. `method` 를 SfmRecord 로 옮기지 않으면 두 파일의 결과가 같아 실패. frame set 과 견주지 않으면 고친 `sfm.json` 이 exit 0 |
| Phase 3 T78 | P10-37 의 단계 PR (`eval depth-audit` 은 M3-a 와 이 PR 가운데 나중) | P10-37 ⑯ | `sfm_self_calibration` 으로 만든 dataset 에서 ⑯ 이 이름 지은 평가 명령마다 (진단으로 돌림) 고정 사유가 화면에 한 줄 있고 exit 0 이다. `depth_audit.json` 의 `run.claim_refusals` 에도 그 사유가 있다. 다른 kind 와 `checkerboard` 의 dataset 에서는 출력이 바이트 그대로다 | 한 명령에서 줄을 빼거나, 감사 레코드에 사유를 옮기지 않으면 실패. 모든 dataset 에 찍으면 기존 출력이 바뀌어 실패 |
| P10-T149 | P10-37 의 단계 PR | P10-37 ⑪·⑬·⑯ | `tags detect`·`tags triangulate --sfm` 의 `dual_fisheye`: 두 프레임 × 두 렌즈는 광학 중심 둘로 세어 TH2 (셋 이상) 에 못 미친다. 프레임 사이를 0.15 m 씩 움직이고 두 렌즈의 중심이 26 mm 떨어진 정확한 모델은 TH9 를 통과한다. 거기서 한 프레임의 뒤 렌즈 중심을 프레임 사이 거리의 0.12 배만큼 더 옮기면 퍼짐이 그 절반인 0.06 이 되어 exit 2. 렌즈 값을 1e-5 바꾼 `cameras.txt` 는 TH7 로 exit 2. 앞 렌즈만 쓴 실제 실행의 SfM 은 `rig_relation` 이 null 이어도 받고, `preconditions.lens` 의 TH8–TH10 값이 null 과 `single_lens` 다. 렌즈가 둘인 실제 실행의 `rig_relation` 이 null 이면 exit 2. `intrinsics_source` 가 frame set 의 `method` 와 다른 SfM 은 exit 2 | 렌즈마다 중심으로 세면 TH2 를 통과해 실패. 상대 위치를 빼지 않으면 정확한 모델이 TH9 에 걸려 실패. TH7 을 crop 에만 걸면 바꾼 렌즈 값을 받아 실패. `rig_relation` 이 null 이면 언제나 받거나 언제나 거부하면 두 경우 가운데 하나가 실패. frame set 과 견주지 않으면 마지막 경우가 exit 0 |
| P10-T150 | P10-37 의 단계 PR 과 M1b 가운데 나중 | P10-37 ⑯ | 다른 것은 모두 통과하는 합성 site 에서 한 센서의 태그 레코드의 `preconditions.lens.intrinsics_source` 가 `lens_calibration:sfm_self_calibration` 이면 `site register-check` 가 exit 2 이고 센서와 고정 사유를 적는다. `lens_calibration:` 뒤가 모르는 낱말이어도 exit 2, `checkerboard` 는 exit 0. `preconditions.360` 의 사유는 `dual_fisheye` 인데 `lens` 를 지운 태그 레코드도 exit 2 | 정합 레코드의 `claim_allowed` 만 보면 Phase 10 의 정합은 언제나 false 라 (AD-17) 앞의 세 경우를 가르지 못해 실패. `lens` 가 있을 때만 보면 지운 경우가 exit 0 |
| Phase 9 V-T77 | P10-37 의 단계 PR | P10-37 ⑮ | `visual run --kind dual_fisheye` 는 exit 2 이고 WORKDIR 을 만들지 않는다. `VisualKind` 의 선택지, e2e `Phase3Inputs.kind`, VisualRunRecord 의 `source.kind` 는 지금의 셋이다 | 새 kind 를 그 목록에 더하거나, 시각용 레코드가 Phase 3 의 kind 목록을 계속 쓰면 실패 |
| P10-T151 | M2 | P10-39 | PO 가 준 특징을 모두 가진 합성 LAS (2,500 점, 나눔 크기는 시험이 1,000 으로 바꿈) 에 `--unit m`: exit 0. xyz 가 시험이 따로 둔 이진 판독기의 `X·scale + offset` 과 비트 단위로 같고, 색과 순서도 같고, frame 은 SOURCE 이고, 화면과 레코드의 점 수가 2,500. `laspy.read` 는 부르면 실패하게 바꿔 둠 | float32 로 쓰거나, 축척을 0.001 로 반올림하거나, X 를 부호 없는 수로 읽거나, 시각으로 정렬하면 비교가 실패. 마지막 조각을 빠뜨리면 exit 2. 파일을 통째로 읽으면 실패. 점 수를 나눔 크기의 배수로 두면 마지막 조각의 실수를 잡지 못함 |
| P10-T152 | M2 | P10-39 | 점 기록의 경계에서 잘린 LAS (조각의 경계와 조각의 안), 점 기록의 가운데에서 잘린 LAS, 헤더의 점 수를 하나 줄인 LAS, 하나 늘린 LAS, 0 으로 바꾼 LAS, 끝에 34 바이트를 붙인 LAS, 축척이 NaN·0·음수인 LAS, 가운데에서 잘린 LAZ, 마지막 조각을 돌려주지 않는 대체 판독기: 각각 exit 2, 출력 디렉터리 없음, traceback 없음 | 크기 검사를 빼면 점 수를 하나 줄인 LAS 가 exit 0. 점 수 검사를 빼면 대체 판독기가 exit 0. 읽기 오류를 거부로 바꾸지 않으면 잘린 LAZ 가 traceback. 쓰다 만 파일을 지우지 않으면 출력이 남음 |
| P10-T153 | M2 | P10-39 | §13.9 의 단위 표 여덟 칸. 미터가 아닌 경우는 ft, US survey foot, 수평은 미터인데 수직이 ft 인 기록. 읽을 수 없는 경우는 WKT 만 있는 기록, 3076 이 없는 기록, 잘린 기록. `--unit ft`: exit 2. 선언을 받은 레코드에 `declared_by_human` 과 "사람이 선언한 단위", 화면에 같은 말 | 선언이 헤더를 덮으면 셋째와 넷째 줄이 exit 0. `m` 을 기본값으로 두면 P10-T63 이 실패. 헤더가 미터일 때 선언으로 적으면 `las_geokey` 단언이 실패 |
| P10-T154 | M2 | P10-39 | 16 비트 칸에 0–255 의 색을 쓴 LAS: PLY 의 색이 같은 값. 마지막 점 하나의 색만 256 인 LAS: exit 2 | 색을 8 비트 줄이면 모두 0 이라 실패. 첫 조각의 색만 보면 둘째가 exit 0 이고 256 이 0 으로 쓰임 |
| P10-T155 | M2 | P10-39 | ft, mm, cm 로 쓴 LAS 를 `--unit m` 으로 선언: 가져오기는 되고 `ingest k2 register` 가 exit 2, 메시지에 \|s−1\| 과 단위라는 말, TLS_GLOBAL 점군 없음. 미터이지만 12 % 틀린 LAS 를 잡음 없이 찍음 (TH14 는 지남): exit 2 | TH14 의 거부가 먼저 끝나면 단위라는 말이 없어 실패. 선언이 있을 때 스케일 검사를 건너뛰면 12 % 의 경우가 exit 0 |
| P10-T156 | M2 | P10-39 | `k2_TLS_GLOBAL.ply` 는 SOURCE 점군에 레코드의 `T` 를 한 번 적용한 것과 1e-9 m 안에서 같고, 정합 레코드의 `k2_import` 는 import 레코드의 뿌리 파일 sha256 과 `unit_evidence` 를 그대로 가짐. 두 점군이나 import 레코드 가운데 하나를 고친 뒤 `site validate`: exit 2. 정합 레코드의 `sim3_diag.scale` 을 0.3048 로 고치고 site.yaml 의 핀도 고친 레코드의 sha256 으로 바꾼 뒤 `site validate`: exit 2 이고 메시지가 스케일을 짚음. 점군 전체를 읽는 `read_ply` 는 부르면 실패하게 바꿔 둠 | sha256 결속을 빼거나 레코드를 읽을 때 TH20 을 다시 보지 않으면 exit 0. 선언이라는 표시를 옮기지 않으면 실패 |
| P10-T157 | M2 | P10-39 | LAS 1.4 점 형식 7, LAS 1.2 점 형식 2, 표준 3DGS PLY, `.xbin`: 각각 찾은 형식을 적으며 exit 2. LAS 가 든 폴더: 파일을 지정하라는 exit 2 | 판과 점 형식 검사를 빼면 앞의 둘이 exit 0. 폴더에서 LAS 를 골라 읽으면 마지막이 exit 0 |
| P10-T158 | M2 | P10-39 | laspy 가 없으면 `ingest k2 cloud` 가 `minegs[k2]` 를 짚어 exit 4 이고, `minegs --help` 와 `site validate` 는 laspy 없이 돎 | 모듈 머리에서 laspy 를 import 하면 뒤의 둘이 실패 |
| P10-T159 | M2 | P10-39, P10-40, P10-41 | SiteRecord 1.1: K2 센서의 `k2_import`·`k2_registration` 핀을 검증함. K2 가 아닌 센서의 K2 핀과 `tags.picked`: exit 2. 1.0 의 site.yaml 은 그대로 읽히고, 1.0 이라고 적은 파일에 1.1 의 새 key 가 있으면 exit 2. `scanner_assisted` 의 모르는 `base`·`supervised_by`, `dark_masks` 의 모르는 key, M3-b 전의 `dark_masks` 핀: 각각 exit 2 | 핀 검증을 빼면 고친 레코드가 exit 0. 1.0 을 읽지 않으면 옛 파일이 exit 2 가 되어 실패. `dark_masks` 핀을 검증 없이 받으면 exit 0 |
| P10-T160 | M2 | P10-39 | 헤더의 system identifier 와 software, 그리고 같은 폴더의 `project.json`·`poses.csv`·`gnss.csv` 에 표식 글자를 넣고, offset 을 눈에 띄는 합성 값으로 둠: 화면과 `k2_import.json` 에 표식, offset, 좌표의 최솟값과 최댓값이 없음 | 헤더의 글자나 경계 상자를 레코드에 옮기거나 폴더의 다른 파일을 읽어 적으면 실패 |
| P10-T161 | M3-a | P10-41 | 합성 상자, 아치, 작업대가 있는 아치에서 부분의 이름이 면의 실제 기울기로 정한 이름과 98 % 이상 일치하고, centerline 을 바닥 위 0.3 m 와 3.0 m 에 두어도 이름이 같음 | centerline 둘레의 각도로 나누면 상자 바닥의 일부만 바닥이 되어 실패 (0.3 m 에서 12 %) |
| P10-T162 | M3-a | P10-41 | centerline 이 바닥 위 0.5 m 일 때도 높이 1.0 m 인 장비의 윗면이 바닥. 바닥 아래에 거울상 점이 3 % 있어도 실제 면의 이름이 99 % 이상 맞음 | 바닥과 천장을 centerline 의 위아래로 가르면 윗면이 천장이 되어 실패. 1·99 백분위를 쓰면 98.3 % 라 실패 |
| P10-T163 | M3-a | P10-41 | 부분별 점 수의 합이 전체 점 수와 같고, 부분을 합친 거리의 통계가 `compare_clouds` 의 값과 같음. 1.2 m 어긋난 바닥의 점도 한 부분에 들어감 | 1.0 m 보다 먼 점을 버리면 합이 모자라 실패 |
| P10-T164 | M3-a | P10-41, P10-34, P10-37 ⑯ | `depth_audit.json` 의 두 깊이 방식 모두에 부분별 값이 있고, `dark_region` 은 null 이고 사유는 `site_yaml_not_read`. `run.claim_refusals` 는 manifest 의 값과 같음. 화면에서 전체 값이 부분의 줄 없이 나오지 않고, 어두운 영역의 줄이 있음 | 전체 값만 쓰면 실패. 어두운 영역의 줄이나 사유를 빼도, claim 거부 사유를 옮기지 않아도 실패 |
| P10-T165 | M3-a | P10-39, P10-34 | `eval depth-audit` 의 기준: `k2reg_<id>/k2_TLS_GLOBAL.ply` 는 받고 그 레코드의 sha256 이 `depth_audit.json` 에 있음. 레코드가 없는 곳에 복사한 같은 PLY, frame comment 만 TLS_GLOBAL 로 고친 `k2_SOURCE.ply`, 레코드의 sha256 과 다른 PLY: 각각 exit 2 | frame comment 만 읽으면 셋 다 exit 0 |
| P10-T166 | M3-s | P10-40 | `video`·`video360` 데이터셋에 `--source tls_projection`: exit 2 이고 메시지가 바이트 그대로. E57 데이터셋에 `--source scanner_assisted`: exit 2. `--source sensor_depth`: exit 2 | 새 출처를 더하면서 기존 source 검사를 풀면 첫째가 exit 0, 새 builder 의 source 검사를 빼면 둘째가 exit 0 |
| P10-T167 | M3-s | P10-40 | 합성 K2 로 `video` 와 `video360` 데이터셋의 깊이 표본을 만듦: 검증을 통과하고, `depth_supervision.json`, run.json, surface.json 에 모두 `scanner_assisted` 와 `scanner` 블록. 1.0 의 깊이 감독 레코드는 그대로 읽히고 artifact 의 sha256 이 같음 | 이름표를 표면에 옮기지 않으면 surface.json 단언이 실패. 읽을 때 옛 파일을 고쳐 쓰면 sha256 이 달라 실패 |
| P10-T168 | M3-s | P10-40 | 손으로 만든 K2ImportRecord 의 `files[].sha256` 을 reference 의 E57 과 같게 적고 점군만 바꾼 네 경우 (같은 점군, voxel 평균이나 잘라내기로 만든 사본, 같은 파일의 다른 sweep, 그 sweep 을 포함해 합친 reference): 각각 exit 3, 쓴 파일 없음. 지금 받는 형식에서는 이런 레코드가 저절로 생기지 않아 손으로 만든다 | 뿌리 파일을 보지 않고 점군의 sha256 만 견주면 뒤의 셋이 exit 3 이 아니어서 실패한다: 점이 reference 안에 있으면 내용 대조의 exit 2, voxel 평균 사본이면 exit 0 이 된다 |
| P10-T169 | M3-s | P10-40 | 뿌리 파일의 sha256 이 다른 사본 (float32, LAS 축척 1 mm, 5 mm 옮김): "다른 스캔임을 보일 수 없다" 로 exit 2. 여러 sweep 을 합친 합성 reference 에 대한 다른 스캔: 받고 두 비율을 기록. voxel 평균 사본: 받되 레코드에 한계 문장이 있음 | 내용 대조를 빼면 사본이 exit 0. 강체 맞춤을 빼면 5 mm 옮긴 사본이 exit 0 |
| P10-T170 | M3-s | P10-40 | K2ImportRecord 가 없는 점군, 뿌리 파일의 sha256 이 없는 레코드, TLS_GLOBAL 이라는 comment 만 있는 PLY: 각각 exit 2 이고 exit 3 이 아님 | 모름을 다름으로 읽으면 exit 0, 모름을 같음으로 읽으면 exit 3 이 되어 실패 |
| P10-T171 | M3-s | P10-40 | 판정은 "다름" 인데 `scanner` 블록의 두 뿌리 sha256 이 같은 artifact: 검증기가 exit 3. `scanner` 블록이 없거나 필드 하나가 빠진 artifact: exit 2. 블록에 적힌 내용 대조의 비율이 0.95 인 artifact 와 비율이 없는 artifact: 각각 exit 2 | 레코드에 적힌 판정을 읽으면 첫째가 exit 0. 블록의 두 비율로 다시 판정하지 않으면 뒤의 둘이 exit 0 |
| P10-T172 | M3-s | P10-40 | 통제 LOO 최대가 0.39 m 인 K2 정합과 \|s−1\| 이 0.02 인 K2 정합: 각각 exit 2. 같은 두 정합을 `ingest k2 register` 는 받음 (P10-T67) | TH20 만 보면 exit 0. TH16 을 register 에 걸면 뒤 문장이 실패 |
| P10-T173 | M3-s | P10-40 | 다른 datum 에 묶인 K2 정합, ICP 를 쓴 바탕 센서의 정합, site.yaml 의 `dataset` 핀이 아닌 DATASET_DIR: 각각 exit 2 | 그 결속을 하나 빼면 그 경우가 exit 0 |
| P10-T174 | M3-s | P10-40 | 스캐너 보조 표면을 `eval geometry` (`--diagnostic` 포함) 와 `eval sections` 에 줌. 스캐너 보조 run 을 `eval compare-runs` 에 줌: 이때 단면 레코드는 시험이 라이브러리로 직접 만들어 함께 주고, 다른 입력은 모두 유효하다. e2e 설정의 `depth_supervision` 에 스캐너 보조 표본을 적음: 학습 전에 멈춘다. 모두 exit 2 이고 메시지가 스캐너 보조를 짚는다. 같은 데이터셋의 감독 없는 run 은 지금처럼 돎 | 명령마다 자기 검사를 빼면 `eval` 명령은 exit 0 이고 e2e 는 학습을 시작해 실패 |
| P10-T175 | M3-s | P10-40 | 스캐너 보조 run 의 `eval depth-audit`: 기준이 감독에 쓴 K2 점군이면 exit 3, 같은 K2 파일을 한 번 더 가져와 정합한 점군이어도 exit 3. 레코드에 적힌 reference 면 재고, `depth_audit.json` 과 화면에 스캐너 보조라는 이름표가 있음. 생산 레코드가 없거나 다른 기준이면 exit 2 | 만들 때만 검사하면 K2 기준의 감사가 거부되지 않아 실패. 점군의 sha256 만 견주면 둘째가 exit 2 가 되어 실패. 이름표를 옮기지 않아도 실패 |
| P10-T176 | M3-s | P10-40 | 스캔이 달라도 holdout 안의 점과 holdout 을 지나는 광선의 표본은 빠지고, 그런 표본을 넣은 artifact 는 거부됨. 마스크가 가린 화소에는 표본이 없고 `masked_pixel` 의 수가 기록됨. 이중 어안 입력에서는 렌즈 마스크가 가린 방향에 표본이 없음 (M3-s 와 P10-37 의 단계 PR 가운데 나중에 merge 되는 PR 이 이 경우를 넣음) | 스캔이 다르다는 이유로 holdout 규칙을 건너뛰거나 마스크 규칙을 빼면 실패 |
| P10-T177 | M3-s | P10-40 | Phase 9 의 시각용 결과 폴더를 DATASET_DIR 로 줌: exit 2, traceback 없음 | manifest 없는 입력을 받는 길을 만들면 exit 0 |
| P10-T178 | M3-b | P10-38 ④ | site.yaml 의 `combined` 에 행이 하나 있으면 `site surfaces` 와 `eval compare-sensors` 는 exit 2, 출력 없음, 메시지에 P10-38 과 `combined`. 빈 목록은 이 까닭으로 거부되지 않는다 | 목록을 무시하면 exit 0 이고 행이 말없이 빠짐 |
| P10-T179 | M3-b | P10-40, P10-35 | 스캐너 보조 run 을 `sensors []` 에 핀함: exit 2 이고 메시지가 그 행과 스캐너 보조를 짚음 (profile 이 다르다는 메시지가 아님). `sfm_tracks` 로 감독한 `heavy-depth` run 을 `scanner_assisted []` 에 핀함: exit 2 | run.json 의 `source_kind` 를 보지 않으면 첫째는 메시지 단언이 실패하고 둘째는 exit 0 |
| P10-T180 | M3-b | P10-40 | 표면에 10 m 구멍이 있는 스캐너 보조 행을 더해도 공통 영역과 센서 행의 숫자가 바뀌지 않음. md 에 "스캐너 보조" 구획, `supervised_by` 열, 고정 문장. csv 의 모든 행에 `supervision`. 순위 문구 없음. `site surfaces` 의 `--sensor` 가 이 행의 `row_id` 를 받음 | 이 행을 공통 영역 계산에 넣거나 `row_id` 를 거부하면 실패 |
| P10-T181 | M3-b | P10-40, P10-35 | 바탕 센서 행과 `dataset_hash` 가 다른 run, `heavy-depth` 라는 이름에 `sh_degree` 가 다른 profile, 비교의 reference 가 깊이 표본의 레코드에 적힌 것과 다른 site, 감독 스캔 센서만 `exclude` 인 site: 각각 exit 2 | 그 검사를 하나 빼면 그 경우가 exit 0 |
| P10-T182 | M3-b | P10-41 | 바닥만 50 mm 낮춘 센서: 바닥 p50 ≥ 45 mm, 벽과 천장은 오차 없는 표면의 값에서 1 mm 안, 전체 p50 < 30 mm | 전체 값을 부분에 베끼거나 부분의 이름을 서로 바꾸면 실패 |
| P10-T183 | M3-b | P10-41 | 바닥과 천장이 함께 50 mm 올라간 센서: 단면의 부호 있는 평균이 전체는 0 에서 10 mm 안, 바닥은 −50 mm 아래, 천장은 +45 mm 위 | 부분의 값을 부호 없이 내면 실패 |
| P10-T184 | M3-b | P10-41 | 오차가 다른 두 센서와 두 step 에서 `surface_parts` 와 부분별 reference 점 수가 모두 같음 | 센서의 표면으로 부분을 정하면 실패 |
| P10-T185 | M3-b | P10-41 | 부분의 점이 0 개와 19 개면 null, 사유, 점 수. 20 개면 값. 빈 부분에 `0.0` 이나 NaN 이 없음 | 빈 부분을 0 이나 NaN 으로 쓰면 실패 |
| P10-T186 | M3-b | P10-41 | `parts` 나 `dark_region` 항목이 없는 레코드와, null 인데 사유가 없는 레코드는 검증을 통과하지 못함. md, csv, console 에서 전체 값이 나오는 표마다 부분의 줄이 있고, 그 뒤에 어두운 영역의 표나 사유의 줄이 있음 | 출력에서 부분의 줄이나 어두운 영역의 줄을 빼거나 항목을 선택 필드로 두면 실패 |
| P10-T187 | M3-b | P10-41 | 어두운 화소: 1280 px 합성 사진의 어두운 사각형 (기준 크기에서 200 × 120 화소, 회색 20, 바탕은 회색 120) 에서 어두운 화소가 정확히 22,112 개. 회색 39 는 어둡고 41 은 아니며, 초록 60 과 빨강 120 은 어두움. 검게 칠한 쓰지 않는 자리 (100 × 60, 바탕은 회색 60) 가 있는 사진에서 쓰는 화소가 정확히 389,200 개이고 어두운 화소는 0 개 | 9×9 평균을 빼거나, 원래 크기에서 내거나, 40 과 먼저 견주면 실패. 식의 계수나 40 을 바꾸면 실패. 사용 마스크를 읽지 않거나 9×9 로 깎으면 실패 |
| P10-T188 | M3-b | P10-41 | 40 m 구멍으로 undecidable 인 비교: 부분별 값과 어두운 영역의 값도 `diagnostic` 아래에만 있음 | 그 값을 밖에 두면 실패 |
| P10-T189 | M3-b | P10-41 | 영역: 갱도를 따라 본 장면에서 영역 안 참 깊이의 최댓값이 10.8 m 아래. reference 에 뚫은 1.5 m 구멍 안에는 영역의 화소가 0 개. `site dark-masks` 를 다시 돌려 얻은 PNG 의 화소가 같음 | 10 m 를 빼거나 reference 가 없는 화소를 10 m 안으로 세면 실패 |
| P10-T190 | M3-b | P10-41 | 거리: 아는 오차 0, 30, 90, 200 mm 가 0.5 mm 아래, 30 ± 0.5, 90 ± 0.5, 200 ± 3 mm. 점 잡음 5 mm 이고 1 m² 에 20,000 점인 reference 에서 30 ± 1 mm. reference 구멍의 가장자리에서 0.75 m 안쪽인 참 벽 위의 점은 750 ± 40 mm | 언제나 점까지 재거나, 가장 가까운 점 하나를 지나는 평면을 쓰거나, 10 cm 밖에서도 평면을 쓰면 실패. 평면을 1 m² 에 100 점인 부분표본에 맞추면 둘째가 실패 |
| P10-T191 | M3-b | P10-41 | 전체 경로: 어두운 화소에 60 mm, 나머지에 15 mm 를 준 모델에서 60 ± 1 과 15 ± 1 mm, 화소의 4 분의 1 이 비면 덮은 비율 0.75 ± 0.01. run 의 LOCAL_METRIC 원점이 datum 데이터셋과 달라도 같음. 모든 행의 장면별 영역 화소 수가 같음. 앞에 불투명도 0.5 미만의 부유물이 있어도 값이 같음 | 센서의 사진으로 마스크를 만들거나, LOCAL_METRIC 자세를 TLS_GLOBAL 로 읽거나, 화소 중심을 반 화소 옮기거나, 중앙 깊이를 ED 로 바꾸면 실패 |
| P10-T192 | M3-b | P10-41 | 집계: 장면 중앙값 10, 12, 15, 100 mm 에서 34.25 ± 0.1 mm. 표본 49 개인 장면은 빠지고 50 개면 들어감. 깊이가 없는 장면은 `too_few_samples` 로 세고, 그 화소는 덮은 비율의 분모에 남음 | 화소를 모두 모아 중앙값을 내거나, 뺀 장면을 덮은 비율에서도 빼면 실패 |
| P10-T193 | M3-b | P10-41 | 사유와 결속: K2 점군, 마스크를 만든 데이터셋의 run, 핀이 없는 site, 어두운 화소가 없는 사진에서 각자의 사유로 null 이고 md 에 그 줄이 있음. 어두운 영역의 표 아래에 고정 문장 셋이 있음. `site dark-masks` 에 바이트를 바꾼 사진, 16 비트 PNG 로 처음부터 만든 데이터셋 (사진의 sha256 은 `source_assets` 와 맞음), 다른 데이터셋의 REF_DIR: 각각 exit 2. `eval compare-sensors` 에 다른 reference 의 마스크, 마스크를 만든 뒤 `masks/` 에 파일을 더한 데이터셋, 다른 카메라의 장면 깊이, 장면 깊이가 없는 행: 각각 exit 2 | 결속 하나를 빼면 그 경우가 exit 0. 사유 없이 null 을 두거나 줄을 빼면 실패 |
| P10-T194 | M4 | P10-38 ④ | 같은 site.yaml 로 `eval compare-views` 도 exit 2, 같은 메시지 | 목록을 무시하면 exit 0 |
| P10-T195 | M4 | P10-40 | 화면 일부가 비는 스캐너 보조 행을 더해도 공통 마스크와 센서 행의 숫자가 바뀌지 않고, 이 행은 따로 둔 구획에 나옴 | 이 행의 alpha 나 τ_mis 를 공통 마스크에 넣으면 `common_fraction` 이 바뀌어 실패 |
| P10-T196 | 공통 (M3-a·M3-b) | P10-41 | `eval depth-audit`, `eval compare-sensors`, `site surfaces`, `site dark-masks` 의 `--help` 에 부분의 각도나 반경, 어두움의 기준 (크기, 40, 9×9, 11×11, 10 m, 10 cm, 50 개) 을 바꾸는 옵션이 없음 | 그런 옵션을 더하면 실패 |

* 어느 merge 순서에서도 변이가 잡히는지 확인했다 **[inferred]**. 각 테스트는 자기 규칙을 넣는 PR 안에 있고, 그 앞의 PR
  에만 기댄다. M5 가 P10-37 의 단계 PR 보다 먼저 merge 되면 FrameSetRecord 의 번호만 바뀐다. 그래서 두 PR 의 새 테스트는
  판 번호를 글자로 적지 않고 `FrameSetRecord.SCHEMA_VERSION` 을 읽는다.
* 순위 문구 검사 P10-T120 (`:2438`) 은 그 행이 이름 지은 명령에 더해, 새 명령 `site dark-masks` 의 모든 출력,
  `dataset depth-supervision --source scanner_assisted` 의 출력, 그리고 이 개정이 감사와 비교 명령에 더하는 줄에도 건다.

**추가 ACCEPTANCE 항목.** §13.6 의 AC-16 다음 번호다. 각 항목은 괄호에 적은 단계 PR 이 `docs/PHASE10_ACCEPTANCE.md` 에
옮긴다. PO 문구 "실데이터·좌표를 commit 하지 않는다" 가 이 기록에도 적용된다. AC-13 의 "조합" 은 P10-38 ⑥ 으로, AC-15 를
돌리는 때는 P10-36 ⑫ 로 읽는다. AC-16 은 그대로다. AC-18 과 AC-21 에는 촬영 날에 할 일이 있고, 촬영이 지나면 되돌릴 수
없다. 그래서 runbook 이 아직 없으면 아래 글이 4차 촬영의 지침이다.
* **AC-17** (P10-36; V1 후속 2 의 문서와 M6; 기본값, PO 확인 Q55) 실제 360 SfM 의 관계 기록. V1 후속 2 뒤에 실제 360
  자료로 `ingest video sfm` 을 돌리면 `sfm.json` 의 `rig_relation` 에서 verdict, 두 최댓값, `free_ba` 의 두 값을 H1 에
  사실로만 적는다. `free_ba` 에는 합격 기준이 없고, 이 값을 보고 기준을 만들지도 않는다. 값이 크면 파노라마의 스티칭이나
  렌즈 보정을 의심할 단서로만 읽는다.
* **AC-18** (P10-37; P10-37 의 단계 PR 의 문서와 M6; 체커보드 파일은 PO 문구, 적을 것은 기본값) 이중 어안의 보정 파일과
  자료.
  * 재기 전. PO 문구: "측정에는 체커보드 보정 파일을 쓴다." PO 가 그 카메라와 그 영상 해상도의 체커보드 보정 파일을
    준다. 파일은 해상도마다 하나라서 1920 × 960 자료로 개발할 때의 파일과 3840 × 1920 의 파일은 따로다. 4차 촬영의
    영상은 3840 × 1920 이므로 그 크기의 파일이 있어야 한다. 앞 렌즈만 담아도 된다. 두 렌즈를 다 써서 재려면 두 렌즈
    사이의 관계도 체커보드로 얻어야 한다. 관계만 SfM 에서 얻은 파일은 자체 보정으로 세므로 (기본값, PO 확인 Q87), 그때는
    앞 렌즈만 담은 파일로 잰다. 기본 crop 을 그대로 쓰려면 파일의 쓸 수 있는 최대 각이 85.8° 이상이어야 한다. 그보다
    작으면 `--lens-yaws-deg` 로 crop 을 안쪽으로 옮긴다: yaw 가 ±40° 이면 81.6°, ±35° 이면 77.4° 이상이면 된다 (P10-37
    ⑫).
  * 촬영 날. 보정 영상과 같은 해상도와 설정으로 찍고, 뒤 렌즈도 쓴다면 두 렌즈의 셔터와 노출을 같게 고정한다. 카메라가
    만든 합치지 않은 원본 MP4 를 그대로 보관한다. ACCEPTANCE 의 AC-7 이 요구하는 스티칭된 내보내기는 `--kind video360`
    의 입력이고 이 항목과 따로다.
  * 돌린 뒤 적을 것. 카메라 이름과 영상 설정, `ffprobe` 가 보인 영상 스트림 수와 프레임 크기,
    `ingest video frameset --kind dual_fisheye` 의 exit code, 보정 파일의 `method`·`pixel_center`·쓸 수 있는 최대 각과
    만든 날과 방법, 뒤 렌즈를 썼는지, 렌즈마다 남은 화소의 비율이다. 영상, 보정 파일, 좌표, 기기의 일련번호는 commit
    하지 않는다.
* **AC-19** (P10-39; M2 의 merge 전; 두 파일로 돌리는 것, 기대 점 수, `project.json` 을 commit 하지 않는 것은 PO 답
  2026-12-26, 나머지는 기본값) 실제 K2 파일 둘의 가져오기. M2 의 브랜치에서 `minegs[k2]` 를 설치하고, 스캔마다 한 번
  `minegs ingest k2 cloud <LAS 파일> --unit m --out-root <폴더>` 를 돌려 exit code 와 화면에 찍힌 점 수를 준다. 기대하는
  것은 둘 다 exit 0 이고 점 수가 PO 가 준 값 52,356,958 과 48,051,576 인 것이다. 하나라도 다르면 M2 를 merge 하지 않고
  까닭을 찾아 보고한다. 파일에 맞추려고 검사를 빼지 않는다. §12 에는 exit code 와 점 수만 적고 경로, 좌표, 레코드는
  옮기지 않는다. K2 내보내기의 파일과 이 명령이 만든 점군과 레코드는 하나도 commit 하지 않는다. `project.json` 에는 기기
  일련번호가 있고 (PO 가 준 사실), `gnss.csv`, `poses.csv`, `data.ulg`, `preview_photo.jpg` 에는 좌표나 현장 사진이 들어
  있을 수 있다 **[inferred]**. 출력에는 스캔마다 약 1.4 GB 의 자리가 필요하다.
* **AC-20** (P10-41; M3-b 의 runbook, M6; 기본값, PO 확인 Q86) 어두운 영역의 마스크. 촬영 날에 할 일은 없다.
  * 첫 비교를 돌리기 전에 `site dark-masks` 를 한 번 돌려 site.yaml 에 핀하고, exit code, 장면 수, 어두운 화소의 비율,
    어두운 화소가 50 개 이상인 장면 수를 사실로 적는다. 그 비율을 보고 40, 9×9, 10 m 를 바꾸지 않는다.
  * 마스크 그림을 눈으로 본다. 촬영 장비가 비친 자리나 검게 채운 자리가 어두운 화소로 잡혔으면 그 사진의 사용 마스크를
    데이터셋의 `masks/` 에 넣고 다시 만든다. `masks/` 는 `dataset_hash` 에 들어가므로
    (`minegs/train/runner/base.py:33-44` **[read]**) Matterport 모델을 학습하기 전에 한다. AC-14 (b) 의 현장 감사도 그
    모델을 쓰므로 이 뒤에 돌린다. 이미 학습한 모델이 있는데 `masks/` 를 고쳤으면 다시 학습한다. 비교 명령이
    `dataset_hash` 를 다시 계산해 옛 run 을 거부하기 때문이다 (`docs/PHASE10_CONTRACT.md:2260`).
  * 2026-12-21 자료로 낸 값은 "탐색 (12-21 자료)" 이라는 제목 아래에만 적는다.
* **AC-21** (P10-40; 촬영 날의 몫은 M2 의 runbook, 학습의 몫은 M3-s 의 runbook, M6; 기본값, PO 확인 Q73) 스캐너 보조에
  쓸 자료.
  * 촬영 날: K2 와 Matterport 를 같은 현장 상태에서 찍고, 두 촬영 사이에 장비, 태그, 적치물을 옮기지 않았는지 날짜와
    함께 적는다. K2 의 원본 파일은 편집하거나 다시 내보내지 않고 그대로 보관한다.
  * 학습: 스캐너 보조 행마다 30,000 steps 학습이 하나 더 필요하고 `--profile heavy-depth` 를 명시한다.

**레코드 버전.** 번호는 merge 순서대로 하나씩 올린다 (Q17 의 답, `:4636`). 그래서 M5 가 P10-37 의 단계 PR 보다 먼저
merge 되면 FrameSetRecord 의 1.3 은 M5 의 것이 되고 P10-37 은 그 다음 번호를 쓴다. §13.6 의 표 (`:4547-4557`) 에서
아래와 다른 행은 아래 표로 읽는다. 아래에 없는 레코드는 그 표 그대로다. 각 migration 은 no-op 이고, 옛 판의 파일은 고쳐
쓰지 않고 읽는다.

| 레코드 | 지금 | 바뀜 | 단계 |
|---|---|---|---|
| FrameSetRecord | 1.1 (`minegs/ingest/video/models.py:190`) | 1.2 = 초점 진단의 `camera_metadata` (P10-38 ②). 1.3 = 이중 어안 (P10-37). `parts[2]` 는 P10-38 로 보류 | V1 후속 2 / P10-37 의 단계 PR |
| SfmRecord | 1.0 (`minegs/ingest/video/sfm/models.py:69`) | 1.1 한 번에: `rig_relation` (P10-36 ⑭) 과 `focal_diagnostics[]` (P10-38 ②). P10-37 은 같은 필드를 쓰고 번호를 올리지 않는다. 이미 있는 `intrinsics_source` 에 보정 파일의 `method` 를 적는다 (P10-37 ⑯) | V1 후속 2 |
| LensCalibration | 없음 | 1.0 (새, P10-37 ④). PO 가 카메라와 해상도마다 하나씩 주는 입력 파일이고 minegs 가 만들지 않는다 | P10-37 의 단계 PR |
| VisualRunRecord | 1.0 (`minegs/visual/records.py:388`) | 1.0 그대로. §13.6 의 1.1 (`source.parts[2]`) 은 P10-38 로 보류 | — |
| TagDetectionRecord, TagSetRecord | 1.0 | 1.0 그대로. `dual_fisheye` 의 이미지는 crop 이고 `centre_group` 은 영상 프레임이다. TagSetRecord 의 `preconditions.360` 은 파노라마의 규약과 crop 의 값을 반드시 요구해 이 kind 를 담지 못한다 (`minegs/site/records.py:638-665` **[read]**). 그래서 이 kind 에서만 쓰는 선택 key `preconditions.lens` 를 더한다. 해당할 때만 쓰는 key 라 (`minegs/site/records.py:159-160`) 기존 레코드의 바이트는 그대로이고 **[ran]** (`lens_compat`), 앞 판의 minegs 는 이 key 가 든 레코드를 거부한다 | P10-37 의 단계 PR |
| RegistrationRecord | 1.0 (`minegs/eval/register/models.py:104-137`) | 1.0 그대로 (AD-10). `claim_refusals` 에 고정 사유 하나가 더 나올 수 있다 (P10-37 ⑯) | P10-37 의 단계 PR |
| SiteRecord | 1.0 (`minegs/site/load.py:60`) | 1.1: K2 센서의 `artifacts.tags.picked` (P10-39), 목록 `scanner_assisted []` (P10-40), `dark_masks {path, record_sha256}` (P10-41). 뒤의 둘은 구조만 검사하고 M3-s·M3-b 가 쓴다. `dark_masks` 핀은 M3-b 전에는 거부한다. 1.0 은 그대로 읽고, 1.0 이라고 적은 파일에 1.1 의 key 가 있으면 거부한다. 판을 올리지 않고 key 를 더할 수 없는 것은 로더가 판을 글자 그대로 견주기 때문이다 (`:526`, `:751` **[read]**) | M2 |
| K2ImportRecord | 계약만 (§6.12) | 1.0 으로 M2 가 처음 쓴다. 필드는 아래 목록에 있다. 명령이 LAS 하나만 열기 때문에 궤적과 파노라마의 유무는 null 이다. 좌표, offset, 경계 상자는 담지 않는다 (P10-39) | M2 |
| MetricRegistrationRecord | 계약만 (§6.11) | 1.0 으로 M2 가 처음 쓴다. `k2_import` 와 TLS_GLOBAL 로 옮긴 점군의 sha256 을 더한다 (아래 필드 목록). 읽을 때마다 `sim3_diag.scale` 로 TH20 을 다시 본다. 뿌리 파일의 sha256 을 옮겨 적는 것은 정합 레코드만 읽는 명령도 같은 스캔인지 볼 수 있게 하기 위해서다 (§13.11 의 "언제 보는가") | M2 |
| ReferenceCloudRecord | 1.0 (모델만, `minegs/site/records.py:874-891`) | 그대로 (§13.11 의 "같은 스캔인가") | M1b |
| DepthAuditRecord | 계약만 (§13.7) | 1.0 을 개정한 꼴: `surface_parts` 하나, 깊이 방식마다 `parts`, 언제나 null 인 `dark_region` (P10-41). `reference.producer_record_sha256` 은 null 일 수 없다 (P10-39). `run.claim_refusals` 는 dataset manifest 의 값을 옮긴 것이고, 정합이 없는 데이터셋이면 null 과 사유다 (P10-37 ⑯). 1.1 = 선택 필드 `run.supervision` (P10-40, §13.11 의 "기록과 이름표") | M3-a / M3-s |
| DepthSupervisionRecord | 1.0 (`minegs/train/supervision/depth.py:128`), MIGRATIONS 없음 | 1.1: `source_kind` 의 `scanner_assisted` 와 그때만 필수인 `scanner` 블록 (P10-40). 첫 MIGRATIONS 는 no-op 이다 | M3-s |
| SurfaceRecord | 1.0 (`minegs/eval/surface/models.py:60`) | 1.1 = P10-35 (M3-a, §13.6 그대로), 1.2 = 선택 필드 `supervision` (P10-40), 1.3 = 선택 필드 `scene_depth` (P10-41) | M3-a / M3-s / M3-b |
| SensorComparisonRecord | 계약만 (§6.14) | §13.6 의 개정한 1.0 에 `surface_parts` 하나, `by_step.<step>` 의 `sections`·`surface` 에 `parts`, `repeat_pairs[]` 에 `parts`, 비교마다 `dark_masks`, 행과 step 마다 `dark_region` (P10-41), 목록 `scanner_assisted []` 와 행마다 `geometry_source.supervision` (P10-40) 을 더한다 | M3-b |
| DarkMaskRecord | 없음 | 1.0 (새, P10-41) | M3-b |
| ViewComparisonRecord | 계약만 (§6.17) | §13.6 의 개정한 1.0 에 목록 `scanner_assisted []` (P10-40) | M4 |

이 개정이 레코드에 더하는 필드는 아래와 같다. `parts` 와 `surface_parts` 는 P10-41 문단에, `scanner` 는 §13.11 에 있다.

```text
FrameSetRecord 1.2
  camera_metadata      {focal_35mm, source, key} 또는 null

FrameSetRecord 1.3 (이중 어안)
  kind                 dual_fisheye 가 더해진다
  projection_evidence  읽은 투영 증거 (P10-37 ②)
  lens_rig             {calibration {file, sha256, camera, method}, lenses[], rear_from_front, null_reasons}
    lenses[]           {name, region, rotation_ccw_deg, width, height, params, valid_half_angle_deg,
                        mask {file, sha256, user_sha256, used_fraction}}
                       width, height, params 는 돌린 화상의 값이고, cx 와 cy 는 half 규약으로 바꾼 뒤의 값
    rear_from_front    {rotation_wxyz, translation (길이 1)}. 앞 렌즈만 쓰면 null, 사유 single_lens
  lens_crops[]         {name, parent_frame, lens, view, yaw_deg, pitch_deg, width, height,
                        fx, fy, cx, cy, max_lens_angle_deg, sha256}
  masks[].method       lens 가 더해진다 (각의 마스크와 PO 가 준 마스크를 합친 것)

SfmRecord 1.1
  rig_relation         아래의 필드. rig 가 없는 SfM (앞 렌즈만 쓴 dual_fisheye 도) 과 1.0 레코드에서는 null
    method             global_rerig_ba | incremental_fixed | substituted
    n_parents, n_pairs
    max_rotation_deg, max_translation_over_step
    worst              {rotation, translation}      가장 크게 어긋난 crop 의 이름
    tolerance          {rotation_deg, translation_step}
    free_ba            {max_rotation_deg, max_translation_over_step} 또는 null
    verdict            unchanged | not_judged
    null_reasons       null 인 값의 이름과 사유 (P10-36 ⑨)
  focal_diagnostics[]  §13.6 의 "초점 진단" 의 필드 (`:4317-4323`)
  options.rig_relation "fixed". rig 설정이 있을 때만
  intrinsics_source    이미 있는 필드. dual_fisheye 에서만 lens_calibration:checkerboard 나
                       lens_calibration:sfm_self_calibration (P10-37 ⑯)

LensCalibration 1.0 (PO 가 주는 JSON)
  schema_version       "1.0"
  camera               카메라 모델의 이름. 일련번호는 적지 않는다
  frame                {width, height}. 영상 스트림의 크기와 같아야 한다
  method               checkerboard | sfm_self_calibration
  pixel_center         integer | half
  lenses               {front} 또는 {front, rear}. 렌즈마다
    region             [x0, y0, w, h]. 프레임의 화소, 정수. front 는 프레임의 오른쪽 절반 안
    rotation_ccw_deg   0 | 90 | 180 | 270. front 는 90
    model              "OPENCV_FISHEYE"
    params             [fx, fy, cx, cy, k1, k2, k3, k4]. 돌린 화상의 값
    valid_half_angle_deg  렌즈 축에서 잰 쓸 수 있는 최대 각
  rear_from_front      {rotation_wxyz, translation}. rear 가 있을 때만, 그때는 반드시. translation 은 방향만 쓴다
  note                 선택. 언제 어떻게 만들었는지

TagSetRecord 1.0, preconditions 의 선택 key. dual_fisheye 에서만 쓰고, 그때는 반드시 있어야 한다
  lens                 {intrinsics_source, k_check[], completeness, spread, rot_disagreement_deg,
                        unregistered_parents, verdict, null_reasons}
    intrinsics_source  SfmRecord 의 값 그대로 (P10-37 ⑯)
    k_check[]          {lens, fx, fy, cx, cy, k1, k2, k3, k4}. TH7 의 차이
    completeness, spread, rot_disagreement_deg   TH8, TH9, TH10. 앞 렌즈만 쓰면 null 과 사유 single_lens
  360                  null, 사유 dual_fisheye

K2ImportRecord 1.0 (§6.12 가 A7 뒤로 미룬 값)
  files[]              {path, sha256, format: "las" | "laz"}. 명령에 준 파일 하나
  n_points             헤더의 점 수. 읽은 점 수와 같을 때만 레코드를 쓴다
  unit_evidence        {kind: "las_geokey" | "declared_by_human", value: "m", note}
  point_attributes     파일에 있는 속성의 이름만
  is_3dgs_standard     false
  sh_degree            null 과 사유
  has_panoramas, has_trajectory   null 과 사유 export_folder_not_read. 답은 감사 문서에 있다
  members              k2_SOURCE.ply {sha256}

MetricRegistrationRecord 1.0 (§6.11 의 필드에 더함)
  k2_import            {record_sha256, cloud_sha256, files[] {sha256, format}, unit_evidence}
  members              k2_TLS_GLOBAL.ply {sha256}

DarkMaskRecord 1.0 (dark_<id>/dark_masks.json)
  e57_dataset          {dataset_id, manifest_sha256, build_config_sha256, capture_epoch}
  reference            {record_sha256, full_sha256}
  definition           {focal_px, luma, window_px, level, erode_px, max_depth_m, cell_px,
                        occlusion_kernel_cells, occlusion_rel_tol, min_depth_m}
  scenes[]             {image, photo_sha256, usage_mask_sha256, width, height, K, T_tls_from_cam,
                        mask_sha256, n_dark, n_not_dark}

SurfaceRecord 1.3
  scene_depth          {manifest_sha256, n_scenes} 또는 없음. scene_depth/scene_depth.json 을 가리킨다

scene_depth/scene_depth.json
  renderer             {name, version, min_alpha}
  checkpoint           {file, sha256, step}
  cameras              {dataset_id, manifest_sha256, focal_px}
  maps[]               {image, file, sha256, valid_ratio}

SensorComparisonRecord 1.0 의 어두운 영역
  dark_masks           비교 하나에 한 번. {record_sha256, n_scenes, n_dark, n_not_dark, min_samples,
                        plane {within_m, radius_m, voxel_m, min_neighbours}} 또는 null
  dark_region          행과 step 마다 (by_step 의 안). null 이면 사유
    renderer           {name, version, min_alpha}
    dark, not_dark     저마다 {mean_of_scene_medians_m, covered_share, n_samples, n_no_plane,
                        scenes {used, too_few_pixels, too_few_samples}}
    scenes[]           {image, dark {n_region, n_samples, median_m}, not_dark {같은 꼴}}
```

**단계 PR.** 이 표는 §13.6 의 단계 PR 표 (`:4564-4577`) 가운데 아직 열지 않은 행 1″, 2, 3, 3′, 4, 5, 6 의 순서와 내용을
대신한다. 그 표의 0, 1, 1′ 행은 끝난 일이고, 1‴ (Phase 9 V3) 과 7 (깊이 방식 전환 개정) 은 그대로다. PO 문구가 정한
순서는 M2 가 M3 앞이고 M3-a 가 M2 다음이라는 것이다. 나머지 순서와 브랜치 이름은 기본값이다 (PO 확인 Q63, Q65, Q79). PO
의 2026-12-26 답으로 M2 와 P10-37 의 단계 PR 은 더 기다리는 답이 없다. 이 PR 이 merge 되면 V1 후속 2, M1b, M2 를 바로
시작할 수 있다. 브랜치 이름은 frozen 규칙 (`:179-180`) 을 따른다. 순서 번호는 이 표에서 새로 매긴 것이고 §13.6 의 번호와
다르다. "시작 전" 은 그 PR 의 구현을 시작하기 전에, "merge 전" 은 그 PR 을 merge 하기 전에 있어야 하는 것이다. 번호는 이
표의 순서 번호다.

| 순서 | PR (브랜치) | 내용 | 시작 전 | merge 전 |
|---|---|---|---|---|
| 0 | 이 PR `claude/contract-realdata-2` (문서만, PO 문구의 이름) | §13.9–§13.11, §12.6·§12.7·§14.1·§14.3 의 2026-12-25 글, §14.5, Phase 3 §17.13, Phase 4 §14.6, Phase 9 §12.10, ARCHITECTURE §14 항목, `docs/PHASE10_ACCEPTANCE.md` 의 촬영 번호 문단, `docs/ROADMAP.md:36` 의 두 구절 | #42 의 merge (`13d5a63`) | PO 의 검토 |
| 0′ | (PO) AC-15: TH10 의 재측정 | P10-36 ⑫. 이 PR 의 merge 를 기다리지 않아도 된다 | #42 의 merge | — |
| 1 | V1 후속 2 `claude/phase10-v1fu-rig` | P10-36 (crop 사이의 관계), P10-38 의 초점 진단, FrameSetRecord 1.2, SfmRecord 1.1, AC-16·AC-17 의 문서, `minegs/tags/idlist.py` 의 촬영 번호 메시지 | 0 | 0′ (Q53) |
| 1′ | M1b `claude/phase10-m1b` (1, 2 와 나란히 가능) | frozen §1.5 (`:188`) 그대로. 1″ 뒤에 merge 되면 정합 검사 라이브러리에 P10-37 ⑯ 의 거부와 P10-T150 을 넣는다 | M1a (#42) | PO 의 AC-9 (`ingest e57 inventory` 와 `ingest e57 pano-map`). E57 경로를 고정하기 전에 있어야 한다 |
| 1″ | P10-37 의 단계 PR `claude/phase10-v1fu-fisheye` (2–6 과 나란히 가능. 한 번에 하나씩 한다면 3 뒤) | P10-37, 렌즈 사이의 rig 관계 (P10-36), FrameSetRecord 1.3, 자체 보정의 claim 거부 (⑯), AC-18 의 문서. 1′ 뒤에 merge 되면 정합 검사 라이브러리의 거부와 P10-T150 도, 3 뒤에 merge 되면 `eval depth-audit` 의 한 줄도, 4 뒤에 merge 되면 스캐너 보조 표본에 렌즈 마스크를 쓰는 규칙 (P10-T176) 도 | 1. PO 의 답이나 파일은 더 기다리지 않는다 | —. 체커보드 보정 파일은 이 PR 이 아니라 4차 자료의 측정 전에 있어야 한다 (AC-18) |
| 2 | M2 `claude/phase10-m2` | `docs/PHASE10_K2_AUDIT.md` 로 시작한다. 이어 P10-39 의 두 명령과 `k2` extra, SiteRecord 1.1 (P10-40 과 P10-41 의 key 는 구조만), AC-19 의 문서와 AC-21 의 촬영 날 항목 | 0, M1a (#42). PO 의 답은 왔다 (§13.10) | AC-19: PO 가 실제 K2 파일 둘로 `ingest k2 cloud` 를 돌린 exit code 와 점 수 |
| 3 | M3-a `claude/phase10-m3a` | §13.7 의 깊이 감사와 §13.6 이 준 몫 (`:4572`) 그대로. 부분을 나누는 함수 (P10-41) 가 더해진다. 기준 점군의 생산 레코드를 요구하고 centerline 투영을 나눠 하며 (P10-39), 감사 레코드에 `run.claim_refusals` 를 적는다 (P10-37 ⑯). 1″ 뒤에 merge 되면 `eval depth-audit` 에 P10-37 ⑯ 의 한 줄을 넣는다 | 2, 1′ | — |
| 3′ | (PO) AC-14 (a): 합성 모델의 GPU 감사 | 레코드의 사실을 §12 에 적는다 | 3 | — |
| 4 | M3-s `claude/phase10-m3s` (새) | P10-40 (§13.11): 깊이 표본, 이름표, 기존 평가 명령의 거부, 감사의 같은 스캔 검사와 이름표, AC-21 의 학습 항목. 1″ 뒤에 merge 되면 이중 어안의 표본에 렌즈 마스크를 쓰는 규칙 (P10-T176) 도 | 3 | — |
| 5 | M3-b `claude/phase10-m3` | 원래의 M3 와 §13.6 의 P10-34·P10-35 몫, 부분별 표와 어두운 영역 (`site dark-masks`, 장면 깊이, 값; P10-41), AC-20 의 문서, 스캐너 보조 목록 (P10-40), `combined` 의 거부 (P10-38). 조합 행은 없다 | 4 | 3′. 실제 360 자료를 넣으려면 1 |
| 6 | M4 `claude/phase10-m4` | 원래의 M4 와 §13.6 의 P10-35 몫, 스캐너 보조 행, `combined` 의 거부. 조합 행은 없다 | 5 | frozen §1.5 (`:191`) 그대로 |
| 7 | M5, M6 | M5: `image360_set` (FrameSetRecord 는 그때의 다음 번호). M6: 현장 체크리스트 (AC-12–AC-21), 성숙도 | frozen §1.5 대로 | frozen §1.5 대로 |

**PO 가 직접 하는 일.** 이 개정이 바꾸거나 더한 것과, 그것을 기다리는 PR 이다. 앞 개정의 현장 항목 (AC-12 등) 은
그대로다.
* 지금 할 수 있는 것.
  * AC-15 의 재측정 (1차와 2차의 360 스틸). V1 후속 2 의 merge 가 기다린다. P10-37 의 단계 PR 은 그 merge 뒤에
    시작하므로 함께 기다린다.
  * AC-9: 실제 Matterport E57 에 `ingest e57 inventory` 와 `ingest e57 pano-map` 을 돌린다. M1b 의 merge 가 기다리고,
    그래서 M3-a 도 기다린다. 이 명령은 태그를 읽지 않으므로 3차 촬영의 E57 로 돌려도 된다. 비교에 쓸 어두운 영역의
    마스크는 4차 촬영의 Matterport E57 에 든 사진으로 만든다 (P10-41). 3차의 E57 로 돌리면, 같은 방법으로 내보낸 E57 에
    사진이 들어 있는지를 4차 촬영 전에 미리 안다. 사진이 없다고 나오면 멈추고 보고한다. 그때는 `e57_pinhole` 데이터셋을
    만들 수 없고 DatumRecord 가 그 데이터셋을 요구하므로 (`:1880-1881`), 어두운 영역만이 아니라 비교 표 전체를 만들 수
    없다. frozen AC-9 의 "없으면 E57 쪽은 picked_by_human 이다" 는 태그 좌표만 대신한다.
  * 체커보드로 만든 3840 × 1920 의 렌즈 보정 파일 (AC-18). 4차 자료의 이중 어안 영상으로 재기 전에 있어야 하고, 구현은
    이 파일을 기다리지 않는다. 앞 렌즈만 담아도 된다. 두 렌즈를 다 써서 재려면 파일을 만들기 전에 Q87 을 본다. 이미 있는
    1920 × 960 자료로는 비교 표를 만들지 못하고 개발과 진단만 하므로, 그 해상도의 파일은 SfM 자체 보정이어도 된다.
  * THETA 앱에서 합친 MP4 가 생기면 #41 PQ4 의 명령 (`:3807-3811`) 을 그 파일로 한 번 돌린다. 어느 PR 도 이것을 기다리지
    않는다.
* V1 후속 2 뒤에 할 것. AC-17: 실제 360 자료로 `ingest video sfm` 을 돌려 `rig_relation` 의 값을 H1 에 적는다. 어느 PR
  도 기다리지 않는다.
* M2 의 브랜치가 나온 뒤에 할 것. AC-19: 실제 K2 파일 둘로 `ingest k2 cloud` 를 한 번씩 돌려 exit code 와 점 수를 준다.
  M2 의 merge 가 기다린다.
* 4차 촬영 날에 할 것. 그날 하지 않으면 되돌릴 수 없다.
  * tag36h11 판을 붙이고 41h12 판을 모두 뗀다 (AC-12). 그러지 않으면 4차 자료도 3차 자료처럼 태그 경로에 들어오지
    못하고, 센서 비교를 할 수 없다.
  * AC-21: K2 와 Matterport 를 같은 현장 상태에서 찍고, K2 의 원본 파일을 그대로 둔다. 지키지 못하면 스캐너 보조 학습에
    쓸 자료가 없다.
  * AC-18: 이중 어안 영상은 3840 × 1920 으로 찍고 합치지 않은 원본을 보관한다. 뒤 렌즈도 쓴다면 두 렌즈의 셔터와 노출을
    같게 고정한다.
  * 조명은 고정 투광등이고, 네 센서를 찍는 동안 배치를 바꾸지 않는다 (frozen `:2641`; 기본값, PO 확인 Q91). 3차처럼
    카메라와 함께 움직이는 조명으로 찍으려면 촬영 전에 이 지침을 고쳐야 한다.
  * 어두운 영역을 위해 따로 적을 것은 없다. 마스크는 나중에 기준 촬영의 사진으로 만든다. 사진이 든 Matterport E57 의
    원본을 그대로 보관한다.
* M3-a 뒤에 할 것. AC-14 (a) 의 GPU 감사다. M3-b 의 merge 가 기다린다.
* M3-s 뒤에 할 것. 스캐너 보조 행을 낸다면 AC-21 의 학습이다: 행마다 `--profile heavy-depth` 로 30,000 steps 를 한 번 더
  학습한다. 어느 PR 도 기다리지 않는다.
* M3-b 뒤, 첫 비교 전에 할 것. 먼저 AC-20: `site dark-masks` 를 한 번 돌리고 마스크 그림을 본다. 그 다음에 Matterport
  모델을 학습하고, 그 모델도 쓰는 현장 감사 AC-14 (b) 를 돌린다. 모델을 먼저 학습해 두었는데 그 뒤에 사용 마스크를
  더하면 그 모델은 다시 학습해야 한다.

**비용과 실행 자리.** 실행 자리는 §13.6 (`:4584-4587`) 그대로다: CI 는 CPU 만 쓰고, GPU 실행은 PO 의 데스크톱이
기본이며, RunPod 은 PO 가 그 실행을 따로 승인할 때만 쓴다. 아래에 **[ran]** 이 없는 시간과 메모리는 재지 않았다.
* GPU 학습. 센서 행의 run 은 셋 (Matterport, Theta, iPhone) 이고 저마다 30,000 steps 다 (P10-38 ⑥). 스캐너 보조 행
  (P10-40) 하나마다 30,000 steps 의 run 이 하나 더 든다.
* GPU 렌더와 감사. §13.6 의 렌더 수와 AC-14 (b) 의 run 수에서 조합이 빠진다. 스캐너 보조 행이 있으면 그 수만큼 더해진다
  **[inferred]**.
* CPU, 360 SfM (P10-36). mapper 뒤에 BA 가 두 번 더 돈다. 400 px crop 240 장의 합성 장면에서 관계를 고정한 BA 까지 13–30
  s, 진단에 18 s 가 더 걸렸다 (2 thread) **[ran]** (`rig_fix`, `rig_free_ba`).
* CPU, CI. V1 후속 2 는 지금의 `m1a-360-real` job 에 단언을 더한다. P10-37 의 단계 PR 은 실제 COLMAP 4.0.4 로 작은 합성
  clip 을 도는 CPU job 이 필요하다. M2 는 core job 에 `k2` extra 를 더한다.
* CPU, K2 (P10-39). 합성 5천만 점의 가져오기는 12 s, 정합한 점군을 쓰는 것은 7 s 였다 (1 thread) **[ran]** (`k2_perf`).
* 어두운 영역 (P10-41). 값을 내는 행마다 두 step 의 장면 깊이 렌더 (GPU) 가 더해진다. 기준 촬영의 사진이 문서에 적힌
  대로 121 자리 × 6 장이면 (`:385`, 실파일로 확인되지 않음) 행과 step 마다 640×640 렌더 726 장, 깊이 파일 약 1.2 GB, CPU
  의 최근접 계산 약 9 분이다 (1 thread) **[inferred]**. 평면 맞춤은 비교마다 한 번이고 70 m 갱도에서 약 8 분이다
  **[inferred]**.
* CPU, 내용 대조 (P10-40). reference 전체 점군의 KD-tree 를 만든다. 실제 크기의 시간과 메모리는 AC-11 과 함께 PO 의
  기계에서 잰다 **[inferred]**.

**STOP (2026-12-25 추가).** §13.3 (`:4059-4069`) 의 표는 frozen 이고, 아래는 이 개정에 대한 상태다. S1–S10 은 §13.3 과
§13.6 의 번호이고 S11–S13 은 이 개정이 더한 번호다. 여기 없는 S0 과 S8 은 바뀌지 않는다. 상태의 낱말은 §13.6 과 같고
(닿음, 위험, 닿지 않음, 대기, 닫힘) **보류** 를 더한다. 이 개정은 §5 의 TH 값을 하나도 바꾸지 않는다. 그래서
`thresholds_id` 는 `phase10-m0` 그대로다 **[read]**.

| S | 조건 | 상태 | 사실과 처리 |
|---|---|---|---|
| S1 | metric 이 아닌 입력이 m 단위 숫자에 닿는 경로가 생긴다 | 위험 | 닿을 수 있는 길이 셋이고 설계로 막았다. (1) 단위를 사람이 선언한 K2 점군 (P10-39): SOURCE frame 에 머물고, TH20 을 지난 정합이 있어야 TLS_GLOBAL 이 된다. M3-a 의 감사는 그 정합 레코드가 없는 기준을 거부한다 (P10-T165). 그래서 축척 진단이 없는 K2 는 M3 가 읽지 못한다. (2) 렌즈 사이의 간격 (P10-37 ⑩, 뒤 렌즈도 쓸 때): 길이 1 로 적어서 모델의 길이를 미터로 읽을 수 없고 Phase 3 T75 가 본다. (3) 스캐너 점군의 깊이 (P10-40): 그 정합을 거친 점군만 받고, frame comment 만 있는 PLY 는 거부한다 (P10-T170) |
| S2 | 기존 거부를 약하게 해야 한다 | 닿음 (P10-39), PO 가 승인 (2026-12-26) | 푸는 거부는 하나다. 단위 기록이 없는 LAS 를 `--unit m` 으로 받는 것은 frozen P10-9·§8.5·P10-T63 의 거부를 약하게 하고, PO 가 그렇게 하라고 답했다 (§13.10 의 Q66). 기본값이 없어서, 적지 않으면 지금처럼 exit 2 다. 헤더가 미터가 아닌 파일의 거부는 그대로이고, 단위를 읽을 수 없는 파일 (WKT 로만 적은 것도) 은 `--unit m` 을 적어도 거부한다. "그 전에는 M2 코드가 없다" (`:4021`) 는 풀지 않는다. K2 파일 목록 (A7) 이 와서 그 조건이 채워졌기 때문이다. P10-40: Phase 4 AD-3 규칙 7 의 예외는 PO 결정이 만든 개정이고, 코드의 두 거부는 바이트 그대로다. P10-36, P10-37, P10-38, P10-41 은 거부와 명령을 더할 뿐이다. 이중 어안은 새 kind 로만 받고 `--kind video360` 의 거부는 바이트 그대로다. 3차 자료의 태그 (tagStandard41h12) 를 받으려고 family 의 거부를 풀지도 않는다 |
| S3 | K2 파일이 독자 포맷뿐이다 | 닿지 않음 (PO 답 2026-12-26) | 두 스캔의 내보내기에 모두 LAS 1.2, 점 형식 3 의 파일이 있다. 표준 3DGS PLY 와 E57 은 없다. M2 는 그 LAS 만 읽고, 목록의 나머지 파일은 열지 않는다. `.xbin` 은 독자 포맷이라 읽지 않는다 **[inferred]**. 헤더가 PO 의 답과 다르면 (다른 판이나 점 형식, m 가 아닌 단위) exit 2 로 거부하고 보고한다. 실제 파일이 M2 의 검사에 걸려도 (AC-19) 판독기를 말없이 넓히지 않는다 |
| S4 | PO 의 태그가 OpenCV 가 지원하지 않는 family 다 | 닫힘 그대로. 3차 촬영도 이 경우였다 | 3차 촬영 (2026-12-21) 의 태그도 tagStandard41h12 였다. 2차와 같게 다룬다: 그 태그는 minegs 가 읽지 않는다. 닫는 문구의 "3차부터 tag36h11" 은 4차부터로 읽는다 (위 "촬영 번호"). 4차 촬영의 태그도 tag36h11 이 아니면 이 STOP 이 다시 열린다 |
| S5 | 임계값을 현장 데이터를 봐야만 정할 수 있다 | 닿음 (P10-41, PO 가 고정함). 나머지는 위험 | P10-41 의 어두운 영역이 이 조건에 닿는다. 밝기 40, 9×9 평균, 깊이 10 m 는 PO 가 2026-12-21 자료로 한 minegs 밖 실험의 값이고 합성 근거가 없다. 함께 온 수 (기준 크기 640×640 과 f 320, 11×11, 10 cm, 표본 50 개) 도 똑같이 다룬다 (기본값). PO 가 이번 계약에서 고정했으므로 (§13.10) 멈추지 않는다. 대신 4차 자료를 보고 이 수를 바꾸지 않고, 12-21 자료에 적용한 결과는 탐색으로만 적는다. 어두운 화소가 적어 값이 비면 발견으로 기록하고 수를 옮기지 않는다. 면을 맞추는 반경 0.10 m 는 PO 의 10 cm 를, 이웃 6 개와 0.05 m 는 바닥·벽·천장 규칙의 수를, 4×4 칸과 15 % 는 이미 있는 투영 규칙의 수를 다시 쓴 것이다. 그 밖의 새 수는 모두 현장 자료 없이 정했고 4차 촬영 전에 고정하며 TH 행이 아니다. P10-36 의 1e-6 둘과 P10-37 ⑬ 이 렌즈의 왜곡 계수에 쓰는 절대 1e-6 은 텍스트 저장의 반올림에서, P10-37 ⑤ 의 1e-5 는 소수 다섯 자리의 반올림에서, P10-40 의 1 mm 와 0.90 은 합성과 산술에서, P10-41 의 45° 는 벽과 바닥을 똑같이 가르는 값에서 왔다. 부분을 비우는 점 수 20 은 TH22 의 수를 그대로 쓴다. 나머지는 판정에 쓰지 않는 처리 상수다: P10-41 의 0.05 m, 0.3 m, 이웃 6 개, 5·95 백분위, P10-37 의 crop 각도 (크기는 보정 파일의 초점거리에서 나온다), P10-39 의 나눔 크기 1,000,000. P10-40 의 강체 맞춤 값 (점 8,000 개, 반경 50 mm 에서 2 mm, 40 번) 도 처리 상수이지만 0.90 과 견주는 비율에 영향을 준다. 그래서 합성 probe 에서 쓴 값으로 정해 두고 4차 촬영 전에 고정한다. `free_ba` 에는 한계가 없다. K2 에서 태그를 TH14 안으로 찍지 못하거나 reference 에 바닥 점이 없으면 발견으로 기록하고 값을 옮기지 않는다 |
| S6 | 기존 테스트가 깨지고 계약이 그 변경을 적지 않았다 | 위험 | 이름 있는 변경은 이 표 아래의 목록뿐이다. 그 밖의 기존 테스트를 고쳐야 하면 STOP 이다. 특히 `tests/test_phase10_rig360.py` 나 `tests/test_phase3_gate.py` 가 깨지면 P10-36 ⑨ 의 대체 실행 규칙이 지켜지지 않은 신호다 |
| S7 | G1 테스트에 GPU 가 필요하다 | 닿지 않음 | 새 G1 은 모두 CPU 다. 실제 COLMAP 의 확인은 지금의 `m1a-360-real` job 과 P10-37 의 CPU job 이 한다. 깊이 표본, 스캔의 정체, 부분의 이름은 numpy 와 합성 점군으로, 학습은 기존 대체 학습기로 시험한다. 어두운 영역의 계산은 M3-a 의 numpy 기준 합성기가 만든 중앙 깊이와 합성 사진으로 시험한다. 실제 학습과 GPU 렌더는 PO 의 기계에서 한다 (AC-21) |
| S9 | P10-34 의 GPU 자기 검사가 실패한다 | 대기 (AC-14). 막는 것이 하나 늘었다 | 어두운 영역의 값은 중앙 깊이로 잰다 (PO 답 2026-12-26). 감사의 자기 검사가 실패하면 그 중앙 깊이를 믿을 수 없으므로, 감사 레코드뿐 아니라 어두운 영역의 값도 내지 않고 멈춰 PO 에게 보고한다. ED 깊이로 대신하지 않는다. M3-b 의 merge 는 AC-14 (a) 를 기다리므로 (단계 PR 3′) 이 확인이 먼저 온다 |
| S10 | P10-32 의 COLMAP 4.0.4 probe 가 crop K 정확과 휴대폰 초점 추정을 함께 보이지 못한다 | 보류 (P10-38) | §13.6 의 "대기 (V1 후속 2)" 를 보류로 읽는다. 그 probe 를 어느 PR 도 하지 않아도 된다. 보류가 풀리면 다시 대기다 |
| S11 (새) | V1 후속 2 의 CI 에서 실제 COLMAP 4.0.4 가 P10-36 ② 의 경로로 `unchanged` 를 내지 못한다 | 대기 (V1 후속 2) | 멈추고 PO 에게 보고한다. 1e-6 을 넓히지 않고, mapper 를 바꾸지 않고, 검사를 기록만으로 낮추지 않는다. 합성 장면 넷에서는 언제나 `unchanged` 였다 **[ran]** (`rig_fix`, `rig_parallax`) |
| S12 (새) | P10-37 의 CI clip 에서 incremental mapper 가 렌즈 관계를 지키지 못한다 | 대기 (P10-37 의 단계 PR). 두 렌즈를 함께 쓸 때만 | 멈추고 보고한다. 허용치를 넓히거나 global mapper 로 바꾸지 않는다. 합성 장면에서는 2e-14° 로 지켰다 **[ran]** (`lens_fisheye`) |
| S13 (새) | P10-40 에서 스캔의 정체를 가릴 수 없다 | 대기 (M3-s) | 두 경우다. (1) M2 의 레코드가 K2 원본 파일의 sha256 을 주지 못하거나, 핀한 데이터셋 manifest 에서 reference 의 E57 을 읽을 수 없어 모든 site 에서 결과가 "모름" 이다. (2) 여러 sweep 을 합친 합성 reference 에서 다른 스캔의 1 mm 비율이 0.90 에 닿는다. M3-s 는 멈추고 보고한다. 점군의 sha256 만 견주는 방식으로 물러서거나 0.90 을 옮기지 않는다 |

**이름 있는 테스트 변경.** 위 S6 의 목록이다. 단언의 뜻은 그대로 두고 아래만 고친다. 줄은 base `13d5a63` 에서 읽었다
**[read]**. V1 후속 2 와 P10-37 의 단계 PR 의 몫은 base 의 사본에 흉내 낸 변경을 넣고 테스트를 돌려 찾았다 **[ran]**
(`s6_probe`).
* V1 후속 2 의 P10-36 몫.
  * `tests/test_visual_run_tools.py:341-348`: video360 이 부른 COLMAP 명령의 목록이 다섯에서 아홉으로 바뀐다.
    `model_converter` 앞에 `rig_configurator` 와 `bundle_adjuster` 가, 뒤에 `bundle_adjuster` 와 `model_converter` 가
    들어간다. image_set 의 목록 (`:349-355`) 은 그대로다.
  * `tests/test_visual_run_tools.py:356`: mapper 를 뒤에서 둘째 (`cmds[-2]`) 로 집던 것을 이름 `global_mapper` 로
    찾는다. 이어지는 옵션 단언 (`:363-374`) 은 그대로다.
  * `tests/visual_fakes.py:1809-1817`: 대체 COLMAP 이 아는 명령 목록에 `bundle_adjuster` 를 더한다. 도우미의 확장이고
    단언의 변경이 아니다. 더하지 않으면 대체 COLMAP 이 exit 1 로 끝나 `tests/test_visual_run_tools.py:336-338` 이 다른
    메시지로 실패한다.
  * `tests/test_phase10_360_real.py:264-287`: 단언을 더하기만 한다. 기존 단언은 바뀌지 않는다.
* V1 후속 2 의 초점 진단 (P10-38) 몫. FrameSetRecord 가 1.2 가 되어 판을 글자로 적은 단언이 바뀐다. 새 레코드와 옮긴
  레코드가 지금의 판이고 더 새 판은 거부된다는 뜻은 그대로다.
  * `tests/test_phase3_interval_select.py:709`: 지금의 판 "1.1" 을 "1.2" 로 바꾼다. `:711`, `:721`, `:732`, `:1067` 은
    글자 대신 `FrameSetRecord.SCHEMA_VERSION` 을 읽게 한다. `:740` 의 "더 새 판" 은 "1.2" 에서 그 다음 판으로 바꾼다.
  * `tests/test_visual_run.py:1902-1906`, `:1958`: "1.1" 대신 `FrameSetRecord.SCHEMA_VERSION` 을 읽게 한다.
  * SfmRecord 의 판이 1.1 이 되는 것은 어느 테스트도 깨지 않는다 **[ran]** (`s6_probe`).
* V1 후속 2 의 촬영 번호 메시지 (RD71). `minegs/tags/idlist.py` 의 메시지를 고쳐도 깨지는 테스트가 없다. P10-T2 의
  테스트는 family 이름, "cv2.aruco 에 사전이 없음", P10-31 만 단언한다 **[ran]** (`doc_and_message`).
* P10-37 의 단계 PR 과 M5. 둘 다 FrameSetRecord 의 판과 kind 를 더하므로 아래 둘이 걸린다. M5 의 몫은 §13.6 이 적지
  않았던 것이다.
  * `tests/test_phase3_interval_select.py:709`, `:740`: 판의 글자를 그 PR 의 번호로 바꾼다.
  * `tests/test_visual_profiles.py:182`: `set(DATA_FACTORS) == set(FrameSetKind.__args__)` 는 Phase 3 의 kind 가 넷이
    되면 깨진다. 비교 대상을 시각용 레코드의 kind 셋으로 바꾼다. 시각용 kind 마다 data_factor 가 있다는 뜻은 그대로다.
    두 PR 가운데 먼저 merge 되는 PR 이 이 단언을 바꾼다. 시각용 레코드의 kind 를 셋으로 제한하는 변경 (P10-37 ⑮) 도 그
    PR 이 넣는다.
* M2 의 몫.
  * `tests/test_phase10_site.py:440-446` (`test_k2_pins_are_refused_until_m2`): §12.6
    (`docs/PHASE10_CONTRACT.md:3907-3908`) 이 예고한 대로, K2 핀의 검증을 단언하는 테스트로 바꾼다.
  * `.github/workflows/ci.yml:32`, `:561`: CI 설치 줄 둘에 `k2` 를 더한다.
  * `tests/test_phase10_site.py:241-246` 은 SiteRecord 1.1 뒤에도 바뀌지 않는다. 판을 거부하는 메시지는 지금 문구로
    시작하고 뒤에 "1.1" 을 더한다.
* M3-b 의 P10-41 몫. M2 가 P10-T159 로 넣은 `dark_masks` 핀의 거부를, K2 핀 때처럼 핀 검증의 단언으로 바꾼다. base 에
  있는 테스트의 변경은 아니다.
* M3-a, M3-s, M4 의 몫과 M3-b 의 나머지 몫 (P10-34, P10-38, P10-40, P10-41) 에는 이름 있는 변경이 없다.
  `tests/test_phase4_depth.py:238-244`, `:392-401` 도 고치지 않는다.
* 보류되는 몫. §13.6 S6 행 (`docs/PHASE10_CONTRACT.md:4610`) 의 V1 후속 2 몫 (`tests/test_visual_profiles.py:179-182`,
  `tests/test_visual_cli_surface.py:58-90`, `tests/test_visual_records.py:118`, `tests/visual_fakes.py:1806-1814`) 과
  M3-b 몫 (P10-T127 의 둘째 문장) 은 조합의 것이라 P10-38 로 보류다. 이 줄 번호는 §13.6 의 base `aff7e5f` 의 것이다.

**먼저 볼 질문.** 아직 열린 질문 가운데 PO 가 먼저 보아야 하는 넷이다. 넷 다 답이 없으면 기본값으로 진행하고, PO 가
나중에 답하면 그 답을 따른다. 다만 1 은 기본값대로 하려면 PO 가 AC-15 를 직접 돌려야 한다.
1. AC-15 를 돌리는 때 (Q53; V1 후속 2 를 merge 하기 전). AC-15 는 이미 있는 1차와 2차의 360 스틸에서, 한 파노라마에서
   자른 crop 들의 회전이 서로 얼마나 어긋나는지 (TH10, 한계 0.5°) 를 다시 재는 일이다. V1 후속 2 는 P10-36 대로 그
   회전을 고정하는 PR 이다. 그것이 들어가면 TH10 의 값은 언제나 0 근처가 되어 재는 뜻이 없어진다. PO 가 지금의 main 에서
   AC-15 를 먼저 돌려 주겠는가? 기본값은 예다. 명령은 `docs/PHASE10_ACCEPTANCE.md` §4 (`:242-255`) 에 있고, 돌린 commit
   을 함께 적는다. 4차 촬영을 기다리지 않아도 된다.
2. 평가 기준과 기준 촬영, K2 의 축척 (Q86, Q88; M3-s 를 시작하기 전). PO 의 답에는 "M3 의 기준", "기준 스캔", "기준
   촬영" 이라는 말이 있고, 어느 스캔인지는 적혀 있지 않다. frozen P10-6 의 평가 기준은 Matterport E57 이다. 그래서
   기본값은 "기준 스캔" 을 Matterport E57 의 점군으로, "기준 촬영의 원본 사진" 을 같은 E57 에 든 사진으로 읽는다. 그
   사진으로 학습한 Matterport 모델에는 어두운 영역의 값을 내지 않는다. K2 는 비교하는 센서, 감독 스캔, 깊이 감사의
   기준으로만 쓴다. PO 의 답은 K2 의 축척을 태그나 실측 거리로 재라고 했는데, 기본값은 태그만 쓴다. 거리만으로는 K2 를
   기준 좌표로 옮길 수 없기 때문이다. 그래서 태그가 tagStandard41h12 인 3차의 K2 는 M3 에 쓰지 못한다. 두 읽기가 맞는가?
3. 어두운 영역의 "면" (Q90; M3-b 를 시작하기 전). PO 의 답은 10 cm 안에서 "면까지의 거리" 를 오차로 쓰라고 했고,
   실험에서 그 면을 어떻게 구했는지는 PO 만 안다. 기본값은 둘레 0.10 m 안의 기준 점 모두에 맞춘 평면이다. 가장 가까운 점
   하나를 지나는 평면을 쓰면, 합성 점군에서 아는 오차 30 mm 가 점군의 잡음에 따라 12–28 mm 로 작게 읽혔다 **[ran]**
   (`dark_plane`). 실험은 어느 쪽이었는가?
4. 스캐너 보조 학습 (Q72, Q73, Q74; M3-s 를 시작하기 전). 영상으로 만든 데이터셋을 스캐너 점군의 깊이로 감독하는 학습
   (P10-40) 의 기본값 셋이다. 첫째, 결과를 센서 행과 다른 목록에 둔다. P10-35 는 모든 센서를 같은 profile 로 학습하라고
   하는데, 깊이 감독에는 다른 profile 이 필요하기 때문이다. 둘째, 감독에는 K2 만 쓴다. 평가 기준이 Matterport E57
   전체이기 때문이다. 셋째, 감독에 쓰는 K2 는 비교만 하는 K2 보다 엄격하게 본다. 모든 통제 태그의 LOO 잔차 (그 태그를
   빼고 맞춘 정합에서 잰 어긋남) 가 0.10 m 미만이고, 축척이 1 에서 0.01 안이어야 한다 (TH16 의 지금 값). 이 셋에
   동의하는가?

**PO 확인 (열린 질문).** 결정도 2026-12-26 의 답도 정하지 않은 것이다. PO 가 이미 답한 Q57, Q58, Q66, Q67, Q68, Q80 은
§13.10 의 표에 있어서 아래 표에는 그 번호가 없다. "기본값" 열이 단계 PR 이 따르는 읽기다. "M3-s 시작 전" 처럼 때를 적은
질문은 그때까지 답하면 다시 만드는 일이 없다는 뜻이고, 답이 없으면 기본값으로 진행한다. 때가 없는 질문도 답이 없으면
기본값이다. 고른 이유는 그 칸의 끝이나 그 결정의 문단에 있다. 원 안의 번호 (②, ③ …) 는 그 결정의 문단에 있는 규칙의
번호다.

| Q | 결정 | 물음 | 기본값 | 다른 선택지 |
|---|---|---|---|---|
| Q52 | P10-36 | COLMAP 4.0.4 의 global mapper 에는 관계를 지키는 옵션이 없다. 어떻게 고정하는가 | (a) global mapper 는 그대로 두고, 그 뒤에 설정값을 모델에 되돌린 다음 관계를 고정한 BA 를 한 번 더 돌린다 (②). 이유: mapper 와 COLMAP 판의 고정 (Phase 9 §5.4, #10) 을 건드리지 않는다 | (b) 모든 360 입력을 incremental mapper 로 (Phase 9 §5.4 의 mapper 규칙 개정; 합성 장면의 시간은 비슷했음); (c) COLMAP 을 4.1 이상으로 올려 global mapper 의 새 옵션을 씀 (4.0.4 고정의 개정, 돌려 보지 않음) |
| Q53 | P10-36, TH10 | V1 후속 2 의 merge 전. 이 결정 뒤에는 실제 실행의 TH10 이 0 근처가 되어 AC-15 가 재는 것이 없어진다. AC-15 를 언제 돌리는가 | (a) PO 가 #42 뒤의 main 에서, V1 후속 2 가 merge 되기 전에 돌리고 commit 을 적는다 (⑫). 이유: "M1a 에서 minegs 설정으로 다시 재서 H1 에 기록한다" (`:4201`) 를 뜻대로 지키는 마지막 때다. V1 후속 2 의 구현은 이 답을 기다리지 않고, merge 만 기다린다 | (b) V1 후속 2 뒤에 옛 commit 을 checkout 해 돌린다; (c) AC-15 를 하지 않고 AC-17 의 `free_ba` 만 적는다 |
| Q54 | P10-36 | 검사의 자리와 허용치 | (a) Phase 3 의 `run_sfm` 이 `images.txt` 로 검사하고 1e-6°·간격의 1e-6 배를 넘으면 exit 2, 대체 실행은 `not_judged` (⑥–⑨). 재구성이 둘 이상이면 `--component` 를 주어도 거부한다 (④). 이유: 잘못된 SfM 이 레코드를 갖기 전에 멈추고, 수는 텍스트 저장의 반올림에서 나온다 | (b) Phase 10 의 triangulate 에서만 검사 (Phase 3 만 쓰는 길은 검사받지 않음); (c) 거부하지 않고 기록만 |
| Q55 | P10-36 | PO 문구에 없는 추가: 관계를 푼 BA 를 한 번 더 돌려 `free_ba` 를 기록하는가 | (a) 예, 기록만 (⑩). 이유: 고정한 뒤에는 스티칭 시차나 틀린 렌즈 보정을 보여 주는 값이 이것뿐이다. 시간이 더 든다 (합성 240 crop 에서 18 s) | (b) 아니오 |
| Q56 | P10-36 | 이 결정 앞에 만든 360 SfM 을 어떻게 하는가 | (a) `tags triangulate` 는 거부하고, Phase 3 의 `eval register`·`dataset from-sfm` 은 지금처럼 받는다 (⑬, 한계). 이유: 미터로 가는 Phase 10 의 길을 막으면서 이미 있는 Phase 3 결과를 쓰지 못하게 만들지 않는다 | (b) Phase 3 의 두 명령도 거부 (옛 360 결과는 모두 다시 돌려야 함); (c) 어디서도 거부하지 않음 |
| Q59 | P10-37 | 태그 검출과 학습이 fisheye 화상을 직접 쓰는가. crop 의 크기 | (a) 아니오. 렌즈마다 자른 pinhole crop 을 쓴다: 기본은 yaw −45°·0°·+45°, 화각 80° 이고 옵션으로 바꿀 수 있다. crop 의 초점거리는 렌즈의 초점거리를 넘지 못하고, 기본 크기는 거기서 나온다 (⑫). 이유: triangulate, 깊이 renderer, 고정한 trainer 설정이 모두 pinhole 만 다루고, 늘린 crop 은 TH5 의 20 px 이 뜻하는 것을 바꾼다. PO 가 준 렌즈 마스크로도 촬영자의 화소는 학습에서 가려지지 않는다 (⑥) | (b) 늘린 crop 도 받음. 작은 태그를 더 많이 찾지만, TH5 를 렌즈의 화소로 다시 정해야 함; (c) crop 의 기본 수·화각·pitch 를 다르게 함; (d) fisheye 화상으로 학습 (Phase 4 의 renderer 와 trainer 계약 개정) |
| Q60 | P10-37 | SfM 의 mapper 와 렌즈 간격의 단위 | (a) incremental 만, 사용자가 `--mapper incremental --fix-intrinsics` 를 적음. 앞 렌즈만 쓸 때도 같다. 렌즈 간격은 길이 1 로 적음 (⑨·⑩). 이유: global mapper 는 관계와 축척을 지키지 못하고, 미터로 적으면 정합 없는 모델이 미터처럼 보인다 | (b) 이 kind 의 CLI 기본값을 incremental 로 (옵션 없이 mapper 가 달라짐); (c) 앞 렌즈만 쓸 때는 global 도 받음 (합성 장면에서 두 mapper 모두 돌았음 **[ran]** `lens_front`); (d) 렌즈 간격을 미터로 적음 (S1 에 닿음) |
| Q61 | P10-37 | TH2, TH7–TH10 을 이 입력에 어떻게 읽는가 | (a) ⑬ 의 읽기, 값은 그대로. 앞 렌즈만 쓰면 TH8–TH10 은 null 과 사유. 이유: 읽지 않으면 바른 모델이 TH9 에 걸리고 중심 수는 두 배로 부풀며, 렌즈 하나의 0 을 적으면 재지 않은 것이 통과로 보인다 | (b) `dual_fisheye` 의 triangulate 를 이 읽기의 합성 근거를 따로 낼 때까지 거부 |
| Q62 | P10-37 | 프레임 고르기와 쓰는 곳 | (a) P10-33 의 창 방식 (0.5 s), `visual run`·런처·e2e 는 받지 않음 (⑧·⑮). 이유: 영상 파일이고 새 수가 생기지 않으며, PO 의 2026-12-22 문구가 측정 경로를 말했다 | (b) `video360` 의 규칙 (`--fps`, blur 60, dHash 6); (c) `visual run` 도 받음 (Phase 9 non-goal 의 개정) |
| Q63 | P10-37, P10-39 | PO 문구가 정하지 않은 순서: 이중 어안의 단계 PR 을 여는 때와, M2 와 M1b 의 앞뒤 | (a) 이중 어안의 단계 PR 은 V1 후속 2 의 merge 뒤에 시작하고 M2 부터 M4 까지와 나란히 간다. M2 와 M1b 는 나란히 가고 둘 다 M3-a 앞에 merge 한다. 작업을 한 번에 하나씩 한다면 M2 다음은 M3-a 이고 이중 어안은 그 뒤다. 브랜치는 `claude/phase10-v1fu-fisheye`. 이유: 이중 어안은 P10-36 의 검사와 명령을 그대로 쓰고, M2 의 코드는 M1b 에 기대지 않는다 | (b) 이중 어안을 M3-b 앞에 merge 하도록 고정 (그 자료를 비교 표의 Theta 행으로 쓸 때); (c) M1b 를 M2 보다 먼저 끝냄 |
| Q64 | P10-38 | 보류 동안 site.yaml 의 `combined` 와 이미 merge 된 코드 | (a) 코드와 테스트는 그대로 두고, M3-b 와 M4 의 비교 명령이 비어 있지 않은 목록을 거부한다 (③·④). 이유: 읽는 곳이 없는 검사를 지울 까닭이 없고, 무시하면 적은 행이 말없이 빠진다 | (b) `site validate` 부터 거부 (merge 된 코드와 테스트를 고침); (c) 무시하고 경고만 |
| Q65 | P10-38, P10-36 | 초점 진단과 P10-36 을 한 PR 로 내는가, 그 브랜치 이름 | (a) 한 PR, `claude/phase10-v1fu-rig`. 이유: 같은 폴더와 같은 레코드를 고쳐 SfmRecord 를 한 번만 올린다 | (b) PR 둘 (SfmRecord 1.1 과 1.2) |
| Q69 | P10-39 | `k2` extra 를 어느 PR 이 더하는가. 판 범위와 `all` | (a) M2 PR 이 더한다. 이 PR 은 문서만 고치기 때문이다. 범위는 `laspy[lazrs]>=2.7,<2.8` 이고 `all` 에도 넣음 (dry-run 과 읽기 시험을 한 판이 2.7.0 이고, PO 도 laspy 2.7.0 과 lazrs 0.8.2 가 numpy 1.26.4 에서 읽고 쓰고 나눠 읽는 것을 확인했다) | (b) 이 PR 바로 뒤의 작은 별도 PR 이 더함; (c) `all` 에는 넣지 않음; (d) 상한을 <3 으로 (2.8 이상은 읽기 시험을 하지 않음) |
| Q70 | P10-39 | K2 의 태그를 받는 방법과 그 결속의 자리 | (a) 사람이 찍은 CSV 만 받고 site.yaml 의 `artifacts.tags.picked` 에 핀. `--tags` 는 두지 않음: 내보내기의 파일 목록에 태그를 검출할 사진이 없다 (§13.10) | (b) 결속을 `ingest k2 register` 의 입력으로만 받고 site.yaml 에 두지 않음 |
| Q71 | P10-34 | K2 가 먼저 오므로 깊이 방식을 M3-b 앞에서 정하는가 (Q26) | (a) 아니오. Q26 (a) 그대로: 현장 감사의 레코드를 보고 정함 | (b) AC-14 (a) 의 합성 감사만 보고 M3-b 앞에서 정함 (Q26 의 (a′)) |
| Q72 | P10-40 | M3-s 시작 전. "모든 센서를 같은 profile 로" (P10-35) 와 깊이 감독이 부딪히는 것 | (a) 스캐너 보조 run 을 따로 둔 목록에 놓음. 센서 행은 모두 `heavy-base`, 이 목록은 모두 `heavy-depth` | (b) 모든 센서를 깊이 감독 profile 로 학습 (Matterport 와 iPhone 의 감독 출처가 서로 다름); (c) 스캐너 보조 run 을 비교 표에 넣지 않음 |
| Q73 | P10-40 | M3-s 시작 전. 같은 Matterport E57 의 다른 sweep 으로 감독해도 되는가 | (a) 아니오. 측량 파일 하나를 스캔 하나로 센다. 그래서 이 site 의 감독 스캔은 K2 뿐 | (b) 예. 그러면 평가 기준에서 그 sweep 을 빼야 하고 P10-6 을 고쳐야 함 |
| Q74 | P10-40 | M3-s 시작 전. 감독에 쓰는 K2 의 정합이 TH16 의 값 (LOO < 0.10 m, \|s−1\| ≤ 0.01) 도 만족해야 하는가 | (a) 예. 못 미치는 K2 는 비교만 되고 감독은 안 됨 | (b) 아니오. TH20 만 (스케일이 1 % 틀린 K2 도 학습 목표가 됨) |
| Q75 | P10-40 | 파일이 달라도 점이 거의 같은 두 점군을 거부하는가 | (a) 예. 1 mm 안의 비율이 0.90 이상이면 exit 2 "다른 스캔임을 보일 수 없다". 비율은 언제나 기록. 이유: Matterport E57 의 점을 LAS 로 다시 내보낸 사본은 파일의 sha256 이 다르므로, PO 문구의 "같으면 거부한다" 를 그런 사본에 대해 지키는 것은 이 대조뿐이다. 평균을 낸 사본은 찾지 못한다 (§13.11) | (b) 기록만 하고 거부하지 않음 |
| Q76 | P10-40 | 기존 평가 명령 (`eval geometry`, `eval sections`, `eval compare-runs`, e2e) 이 스캐너 보조 결과를 받는가 | (a) 거부. 이 명령들은 기준이 어느 스캔인지 기록하지 않음 | (b) 기준의 생산 레코드를 함께 주면 받음 (네 명령의 입력을 고침) |
| Q77 | P10-40 | 초기 점과 마스크 | (a) 초기 점은 SfM 의 점 그대로. 마스크가 가린 화소의 깊이 표본은 버리고 셈 | (b) 초기 점도 스캐너에서 (image-only 데이터셋의 검사를 고쳐야 함); (c) 마스크를 보지 않음 (`tls_projection` 과 같음) |
| Q78 | P10-40 | 검사 사진 비교 (M4) 에도 스캐너 보조 행을 두는가 | (a) 예. 공통 마스크를 정하는 데는 넣지 않음 | (b) M3-b 의 기하 비교에만 |
| Q79 | P10-40 | 구현하는 PR | (a) 새 단계 PR M3-s `claude/phase10-m3s`, M3-a 뒤이고 M3-b 앞 | (b) M3-b 안에서 함께 (비교 도구와 새 학습 경로가 한 PR 이 됨) |
| Q81 | P10-41 | 4차 자료 처리 전. 벽과 바닥·천장의 경계, 장비와 작업대 | (a) 45°. 부분은 면의 방향이고 장비의 윗면은 바닥, 옆면은 벽으로 셈. 한계로 적음 | (b) 아치의 스프링라인 높이를 경계로 (site 마다 높이를 적어야 함); (c) 장비 구간을 빼는 mask |
| Q82 | P10-41 | "표면 편차" 에 단면의 dr 도 드는가, 부분을 비우는 점 수 | (a) 표면 거리와 단면 dr 을 모두 부분별로. 점 20 개 미만은 null. 면적 오차는 나누지 않음 | (b) 표면 거리만 |
| Q83 | P10-42 | 보류의 범위 | (a) 모든 센서와 두 경로 (측정, 시각용). 다시 여는 것은 새 계약 개정 | (b) K2 사진에만 |
| Q84 | §13.10 | #41·#42 의 번호 없는 "PO 확인" 표시 | (a) 답을 받은 것으로 세지 않음. 구현은 지금 그대로 | (b) 모두 기본값으로 닫음 |
| Q85 | 문서 | `docs/ROADMAP.md:36` 의 "다음 순서" 와 "M2 (K2) 는 파일 목록 대기" 를 이 PR 이 고치고, `docs/PHASE10_ACCEPTANCE.md` 에 촬영 번호를 읽는 법을 더하는가 | (a) 예, 그 두 구절과 문단 하나만. ACCEPTANCE 의 기존 줄은 고치지 않는다. 이유: 이 PR 이 merge 되면 두 구절이 사실과 달라진다. PO 는 그 행을 "다음 단계 PR 에서 고친다" 고 했고 (`docs/PHASE10_CONTRACT.md:4770`), 이 PR 은 단계 PR 이 아니므로 묻는다. ACCEPTANCE 는 PO 가 4차 촬영에 들고 갈 문서인데 "3차" 라고 적혀 있다 | (b) 고치지 않고 다음 단계 PR 에 맡김 |
| Q86 | P10-6, P10-39, P10-41 | M3-s 시작 전. PO 답 (2026-12-26) 의 "M3 의 기준", "기준 스캔", "기준 촬영" 은 어느 촬영인가 | (a) 평가 기준은 frozen P10-6 (`:4018`) 그대로 Matterport E57 이다. "기준 스캔" 은 그 점군이고 "기준 촬영의 원본 사진" 은 같은 E57 에 든 사진이다. 그 사진으로 학습한 Matterport 모델에는 어두운 영역의 값을 내지 않는다 (P10-41). K2 는 비교하는 센서, 감독 스캔, 깊이 감사의 기준 (`:4710-4711`) 으로만 쓰고, 셋 다 축척 진단 뒤에만 쓴다. 이유: P10-40 은 감독 스캔과 평가 기준이 달라야 한다고 정했고, 이 site 에서 감독에 쓸 수 있는 스캔은 K2 뿐이다 | (b) K2 점군을 M3 의 평가 기준으로 쓴다. P10-6 을 고쳐야 하고, K2 로 감독하는 스캐너 보조 행을 만들 수 없게 된다. K2 의 파일 목록에는 마스크를 만들 사진이 없다. 축척 한계 0.10 도 평가 기준에는 모자란다: 반폭 2.5 m 의 갱도에서 250 mm 까지 어긋난다 (산술); (c) M4 의 검사 사진으로 마스크를 만듦 (어느 모델도 보지 않았으나 태그가 있는 자리만 덮음) |
| Q87 | P10-37 | SfM 자체 보정 파일로 만든 결과를 어디서 막는가. 두 렌즈 사이의 관계만 SfM 에서 얻은 파일은 어느 쪽인가 | (a) 정합은 되지만 claim 이 언제나 거부되고, Phase 10 의 비교 명령이 그 센서를 거부한다 (⑯). 학습과 진단용 평가는 사유가 찍힌 채 돈다. 관계만 SfM 에서 온 파일도 자체 보정으로 센다. 이유: PO 문구는 그 파일을 개발과 진단에 쓰게 했고, 정합이 없으면 학습까지 가지 못한다. 관계가 틀려도 검사는 통과한다 (한계) | (b) `eval register` 부터 거부: 미터 숫자가 하나도 나오지 않지만 학습은 못 함; (c) 관계의 만든 방법을 따로 적고, 렌즈 값이 체커보드이면 측정에도 받음. 두 렌즈는 등을 맞대어 한 체커보드를 함께 보기 어려우므로 두 렌즈로 재려면 이것이 필요할 수 있다 **[inferred]** |
| Q88 | P10-39 | 축척 진단의 두 길 가운데 실측 거리를 어떻게 쓰는가 | (a) M3 에 들어가는 K2 는 언제나 통제 태그로 진단한다. 거리만 있고 태그가 없는 K2 는 M3 에 쓰지 않는다. 거리의 오차는 M3-b 의 `tape` 에 나온다. 이유: 거리만으로는 TLS_GLOBAL 로 옮길 수 없고, 합성에서 두 길은 같은 파일을 거부했다 **[ran]** (`scale_ways`) | (b) (a) 에 더해 `ingest k2 register` 가 `distances.csv` 도 읽어 비를 적고, 1 에서 0.10 넘게 벗어나면 거부 (M3-b 의 판독기와 P10-T69 를 M2 로 당겨야 함) |
| Q89 | P10-39 | 형식이 어긋난 LAS 를 어디까지 거부하는가 | (a) 넷을 모두 거부: 헤더의 단위가 미터가 아닌 파일, 단위 기록이 있는데 읽을 수 없는 파일 (WKT 로만 적은 것도), 크기가 헤더와 정확히 맞지 않는 파일, 색이 255 를 넘는 점이 있는 파일. 이유: 첫째는 frozen 의 거부 (`:2162`, P10-T63) 이다. WKT 는 LAS 1.2 가 좌표계를 적는 꼴이 아니고 **[inferred]**, 나머지는 추측해야 받을 수 있다. PO 가 준 특징의 파일은 어느 것에도 걸리지 않는다 | (b) 색은 파일 전체의 최댓값으로 8 비트인지 16 비트인지 정해 받음; (c) 헤더보다 긴 파일은 받음; (d) 헤더의 단위로 환산해 받음 (P10-T63 을 고쳐야 함); (e) WKT 의 단위도 읽음 |
| Q90 | P10-41 | M3-b 시작 전. PO 의 실험에서 "면" 은 어떻게 구했는가. PO 의 답이 적지 않은 세부는 어떻게 하는가 | (a) 면은 둘레 0.10 m 안의 기준 점 모두에 맞춘 평면. 표본은 모든 화소. 뺄 장면은 모델마다 정하고 뺀 수를 함께 적음. 덮은 비율은 모든 장면을 합친 화소의 비율. 어둡지 않은 화소의 값도 냄 | (b) 가장 가까운 점을 지나고 그 둘레의 법선을 쓰는 평면 (실험과 같다면 이것을 쓰되, 잡음이 있는 조밀한 점군에서 오차가 작게 읽힘); (c) 모든 모델이 표본 50 개 이상을 가진 장면만으로 평균 |
| Q91 | §13.10, P10-41 | 4차 촬영 전. 4차에도 고정 투광등을 쓰는가 | (a) 예. frozen 지침 (`:2641`) 그대로. 이유: PO 의 답은 조명이 카메라와 함께 움직인 촬영을 말했지만, 이 지침을 바꾼다고 하지는 않았다 | (b) 조명이 카메라와 함께 움직임. `:2641` 을 고쳐야 함. 어두운 영역의 정의는 어느 쪽에서도 쓸 수 있음 |

### 13.10 PO 확인 답: #41·#42 의 PQ (2026-12-25) 와 이 개정의 질문 (2026-12-26)

PO 는 두 번 답했다. 2026-12-25 에는 #41 을 merge 한 뒤 (main `5db13e0`) #41 과 #42 가 남긴 PO 확인 질문 (PQ) 에,
2026-12-26 에는 이 개정이 먼저 물은 질문 셋에 답하고 #41 PQ4 의 결과와 촬영 번호를 함께 주었다. 이 소절은 그 답과 읽기의
기록이고 결정을 더하지 않는다. 답에서 온 규칙은 §13.9 의 결정별 문단에 있다. #41 과 #42 는 질문 번호를 따로 매겼으므로
여기서는 언제나 "#41 PQn", "#42 PQn" 으로 적는다. 줄 번호는 base `13d5a63` 의 줄이다.

**#41·#42 의 PQ.** PO 문구 (2026-12-25): "#41·#42 의 PQ 는 기본값으로 한다. #41 의 PQ4 는 내가 따로 돌려 결과를 준다."

| 질문 | 자리 | 답 | 상태 |
|---|---|---|---|
| #41 PQ1 | `:3790-3793` | 기본값. Phase 3 은 `--kind video360` 에 준 **폴더** (JPEG 파노라마) 의 투영 증거를 읽지 않는다 | 닫힘 |
| #41 PQ2 | `:3794-3796` | 기본값. 투영 증거가 없는 `--kind video360` 영상 파일은 거부하지 않고 진행한다. 증거를 잃은 이중 어안 파일도 지나가며, 이것은 알려진 구멍으로 남는다 | 닫힘 |
| #41 PQ3 | `:3797-3799` | 기본값. 관찰로만 남긴다. 이웃 창에 되풀이된 장을 지우지 않고, 창 간격의 하한을 두지 않는다 | 닫힘 |
| #41 PQ4 | `:3800-3819` | PO 의 실행 결과 (2026-12-26). 1차, 2차, 3차 촬영의 THETA Z1 원본 MP4 셋이 모두 exit 2 이고, 메시지는 Image Type 2 (DualFisheye) 다. `:3815-3816` 이 적은 기대값과 같다. 합친 MP4 는 아직 없어 돌리지 못했다 | 이중 어안 쪽은 닫힘. 합친 파일 쪽은 대기 |
| #42 PQ1 | `:3923-3924` | 기본값. Phase 9 의 잠금 파일을 담은 조상 디렉터리도 `phase9_visual_workdir` 로 거부한다 | 닫힘 |
| #42 PQ2 | `:3924-3926` | 기본값. `site tag-sheet` 에 `--page` 를 주지 않으면 쪽 크기를 태그에 맞춘다 | 닫힘 |
| #42 PQ3 | `:3926-3928` | 기본값. `ingest tags triangulate` 는 검출 레코드의 `path_as_given` 으로 frame set 을 찾는다. runbook 은 절대 경로를 권한다 | 닫힘 |
| #42 PQ4 | `:3928-3930` | 기본값. SfM 좌표의 태그 레코드는 `side_lengths_m`·`ctr_sigma_pred_mm` 이라는 frozen 이름을 그대로 쓴다. 값은 SfM 단위이고 미터가 아니며, 레코드의 `frame` 이 그 사실을 적는다 | 닫힘 |
| #42 PQ5 | `:3930` | 기본값. P10-T46 의 배치를 TH15 규칙으로 다시 만든 것은 보고로 끝난다 | 닫힘 |

PQ 의 읽기.
* 두 PR 은 이미 기본값으로 구현되어 있다. 그래서 이 답으로 바뀌는 코드와 테스트는 없다 **[read]** (§12.6 의 두 목록).
  코드 주석의 "PO 확인 PQn" 도 그대로 둔다.
* #41 PQ4 의 결과는 실제 Z1 원본에서 투영 증거를 읽는 자리가 맞았다는 것을 보여 준다. P10-37 ② 는 이 판독에 기댄다. 같은
  증거 (Image Type 2) 를 요구해도 이 파일들은 지나간다. 합친 MP4 에서 값이 1 로 읽히는지는 아직 모른다. 그 파일이
  거부되면 규칙을 풀지 않고 보고한다 (`:3813-3819`). 어느 단계 PR 도 이것을 기다리지 않는다.
* §12.2 와 §12.6 에는 번호가 없는 **PO 확인** 표시도 있다 (예: `:3125`, `:3832`, `:3899`). PO 문구는 번호가 붙은 PQ 를
  말하므로, 번호 없는 표시는 답을 받은 것으로 세지 않는다. 구현은 지금 그대로 둔다 (기본값, PO 확인 Q84).

**이 개정의 질문.** PO 의 말 (2026-12-26, 메시지의 문구 그대로, 처음부터 끝까지).

```text
질문 셋의 답이다. 수치는 실제 파일에서 잰 값이다.

1. K2: 둘 다 예.
- 단위 정보가 없는 LAS 는 --unit m 을 적은 경우에만 받는다. 기본값은 없고, 없으면 지금처럼 exit 2 다.
  허용 값은 m 하나다. 헤더에 단위가 있으면 헤더를 따르고, --unit 과 다르면 거부한다.
  레코드에 "사람이 선언한 단위" 로 남긴다. M3 의 기준으로 쓰기 전에 태그나 실측 거리로 잰
  축척 진단 (|s_sim3 - 1| <= 0.10, P10-9) 이 있어야 한다.
- 합성 LAS 로 M2 를 시작한다. 파일 목록 (A7) 은 지금 준다. 두 스캔의 구성이 같다:
  map.las, <날짜시각>.xbin, project_data/{control_points.csv (0 B), gnss.csv, poses.csv,
  preview_photo.jpg, log/{data.ulg, lixel.zip, project.json},
  model/{hierarchy.bin, octree.bin, metadata.json, log.txt}}.
  표준 3DGS PLY, E57, .lcc 는 없다. 범위는 P10-9 (a) 점군이다.
- 합성 LAS 가 따라야 할 특징: LAS 1.2, 점 형식 3, 레코드 34 B, 헤더 227 B, VLR 0, global_encoding 0,
  scale 0.0010000000474974513, offset 0, 음수 좌표, 16비트 칸의 RGB 가 0-255, gps_time 은 정렬 안 됨.
  실제 파일은 약 5천만 점, 1.6-1.8 GB 라 나눠 읽어야 한다.
- poses.csv: 헤더 줄 없음, 시각 + 위치 3 + 사원수 (x y z w), 10 Hz.
- laspy 2.7.0 + lazrs 0.8.2 는 numpy 1.26.4 에서 읽기·쓰기·나눠 읽기가 된다.
- merge 전에 실제 두 파일로 ingest k2 cloud 를 한 번 돌려 exit code 와 점 수를 준다.
  기대 점 수: 52,356,958 / 48,051,576. project.json 에는 기기 일련번호가 있으니 commit 하지 않는다.

2. 이중 어안: RICOH THETA Z1 의 합치지 않은 원본 MP4 (지금 1920x960, 다음 촬영부터 3840x1920).
- 보정 파일은 PO 가 준다. minegs 는 측정 경로에서 자체 보정하지 않는다. 파일이 없으면 거부한다.
- 보정 파일은 촬영마다가 아니라 (카메라, 해상도) 마다 하나다. 해상도가 다르면 거부한다.
  근거: 같은 카메라의 자체 보정값이 촬영 사이에 최대 0.48도 달랐다.
- 담을 것: 카메라 모델, 영상 해상도, 렌즈별 화면 위치와 회전, OPENCV_FISHEYE 8개 값, 쓸 수 있는 최대 각,
  두 렌즈 사이의 고정 관계, 만든 방법 (체커보드 / SfM 자체 보정), 화소 중심 규약.
- 앞 렌즈는 화면 오른쪽 절반이고 반시계 방향으로 90도 돌린 영상 기준이다.
  앞 렌즈는 필수, 뒤 렌즈는 선택이다. 뒤 렌즈가 없으면 앞 렌즈만 쓴다. 렌즈별 마스크도 입력으로 받는다.
- SfM 자체 보정으로 만든 파일은 개발과 진단에만 쓴다. 측정에는 체커보드 보정 파일을 쓴다.

3. 어두운 영역: 실험의 정의를 쓴다. 구간을 적는 방식은 쓰지 않는다. 조명이 카메라와 함께 움직여
같은 벽이 장면에 따라 어둡기도 밝기도 하다 (장면 3개 이상에서 본 25 cm 조각의 76 %).
- 단위는 (장면, 화소) 다. 밝기를 처리하지 않은 원본 사진에서 Y = 0.299R + 0.587G + 0.114B
  (8비트 값 그대로) 의 9x9 평균 < 40. 기준 크기는 640x640, f 320 이다.
  다른 크기는 이 크기로 맞춘 뒤 계산한다.
- 사용 마스크를 11x11 로 깎은 안쪽, 기준 스캔까지 깊이 10 m 안.
- 오차는 중앙 깊이로 만든 점에서 기준 스캔까지의 거리 (10 cm 안이면 면까지의 거리) 다.
  장면별 중앙값을 평균한다. 장면에 표본 50개 미만이면 뺀다. 덮은 비율을 함께 낸다.
- 마스크는 기준 촬영의 원본 사진으로 한 번 만들고, 비교하는 모든 모델에 같은 것을 쓴다.
  센서마다 자기 사진으로 만들지 않는다 (자동 노출이 다르다).
- 40, 9x9, 10 m 는 이번 계약에서 고정한다. 12-21 자료로 만든 실험의 값이므로 12-21 자료에
  적용한 결과는 탐색으로만 적는다.

촬영 번호: 실제 3차 촬영은 2026-12-21 에 끝났고 태그는 tagStandard41h12 였다.
계약의 "3차 촬영 (tag36h11)" 은 다음 촬영, 즉 4차로 읽고 이번 개정에 적어라.

#41 PQ4 결과: 1-3차 THETA Z1 원본 MP4 세 개 모두 exit 2, Image Type 2 (DualFisheye) 로 거부됐다.
THETA 앱에서 합친 MP4 는 아직 없어 확인하지 못했다.
```

이 답이 닫은 질문이다. 질문 번호는 §13.9 의 **PO 확인** 표와 같은 순서의 번호이고, 거기서는 빠져 있다.

| Q | 결정 | 물음 | PO 의 답 | 규칙이 있는 곳 |
|---|---|---|---|---|
| Q57 | P10-37 | 이중 어안 자료는 어느 카메라의 어떤 파일인가 | RICOH THETA Z1 의 합치지 않은 원본 MP4. 지금은 1920x960, 4차 촬영부터 3840x1920 | §13.9 의 "P10-37" |
| Q58 | P10-37 | 렌즈 보정값은 누가 만들고, minegs 가 고쳐도 되는가 | PO 가 (카메라, 해상도) 마다 하나씩 준다. minegs 는 측정 경로에서 자체 보정하지 않고, 파일이 없거나 해상도가 다르면 거부한다. 측정에는 체커보드로 만든 파일만 쓴다 | §13.9 의 "P10-37", AC-18 |
| Q66 | P10-39 | 단위 기록이 없는 LAS 를 받는가 | `--unit m` 을 적은 경우에만. 기본값은 없고 허용 값은 `m` 하나다 | §13.9 의 "P10-39", 단위 표 |
| Q67 | P10-39 | K2 에서 가져올 범위 | P10-9 (a) 점군. 표준 3DGS PLY 는 내보내기에 없다 | §13.9 의 "P10-39" |
| Q68 | P10-39 | M2 를 언제 시작하는가 | 합성 LAS 로 지금 시작한다. 파일 목록 (A7) 도 함께 왔다. merge 전에 PO 가 실제 파일 둘로 한 번 돌린다 | §13.9 의 "P10-39", AC-19 |
| Q80 | P10-41 | "어두운 영역" 을 무엇으로 정하는가 | (장면, 화소) 마다 원본 사진의 밝기로 정한다. 구간을 적는 방식은 쓰지 않는다 | §13.9 의 "P10-41", AC-20 |

답의 읽기.
* 촬영 번호. "3차 촬영 (tag36h11)" 을 4차로 읽는 법과, 3차 자료로 할 수 있는 것은 §13.9 의 "촬영 번호" 에 있다.
* "M3 의 기준으로 쓰기 전에". 이 말은 K2 를 M3 의 어디에 쓰든 그 전에 축척 진단이 있어야 한다는 뜻으로 읽는다. frozen
  계약에서 K2 가 실제로 "기준" 이 되는 곳은 깊이 감사 (M3-a, `:4710-4711`) 하나다. 비교 표의 평가 기준을 Matterport E57
  로 둔 P10-6 (`:4018`) 은 바꾸지 않는다. "기준 스캔" 과 "기준 촬영" 도 Matterport E57 로 읽는다 (기본값, PO 확인 Q86).
* 축척 진단의 길. PO 의 답은 태그나 실측 거리 가운데 하나를 요구한다. M3 에 들어가는 K2 는 언제나 태그로 잰다
  (`ingest k2 register`, TH20). 그 길에는 DatumRecord 가 있어야 하고 DatumRecord 는 tag36h11 현장에서만 만들 수
  있으므로, 3차 촬영의 K2 는 가져오기까지만 되고 M3 에는 쓰지 못한다 **[inferred]**. 실측 거리만으로는 좌표를 TLS_GLOBAL
  로 옮길 수 없어서 거리로 진단하는 명령은 두지 않는다 (기본값, PO 확인 Q88).
* 조명. frozen 지침은 네 센서를 찍는 동안 고정 투광등의 배치를 바꾸지 않는 것이다 (`:2641`). PO 의 답은 조명이 카메라와
  함께 움직인 촬영을 말하지만, 이 지침을 바꾼다고 하지는 않았다. 그래서 4차 촬영의 지침은 그대로다 (기본값, PO 확인
  Q91). 어두운 영역의 정의는 (장면, 화소) 마다 정해지므로 조명이 고정이든 움직이든 쓸 수 있다.
* 답하지 않은 질문. PO 의 답이 말하지 않은 세부는 답을 받은 것으로 세지 않는다. 그것은 §13.9 의 **PO 확인** 표에
  기본값으로 남아 있다.
* 인용 안의 수. 0.48도, 76 %, 점 수, 파일 크기는 PO 가 준 값이고 이 저장소에서 확인 불가다. 이 문구에는 좌표, 기기
  일련번호, 현장 이름, 렌즈 보정값이 없고, 날짜가 든 파일 이름은 PO 가 가려서 적었다. 그래서 그대로 옮겨도 PO 문구
  "실데이터·좌표를 commit 하지 않는다" 에 어긋나지 않는다 **[read]**.

### 13.11 P10-40 스캐너 보조 깊이 감독 설계

§13.9 의 P10-40 기본값 (PO 확인 Q72–Q79) 의 설계다. P10-40 의 규칙은 이 소절에만 두고 다른 표는 여기를 가리킨다. 줄
번호는 base `13d5a63` 의 줄이다.

**용어.**
* 스캐너 보조 (`scanner_assisted`) 는 카메라 자세와 초기 점은 영상의 SfM 에서 오고, 학습 중의 깊이 목표만 스캐너
  점군에서 오는 학습이다. 이 이름 하나를 깊이 감독 레코드의 `source_kind`, CLI 의 `--source`, site.yaml 과 비교 레코드의
  목록 이름, 화면의 낱말에 똑같이 쓴다. 지금 저장소에는 이 이름이 없다 **[ran]** (grep).
* 이미 있는 말 "TLS-assisted" 는 다른 뜻이다. 그 말은 카메라와 초기 점까지 스캐너에서 온 E57 데이터셋의 학습을 가리킨다
  (`docs/PHASE3_CONTRACT.md:236-238`) **[read]**. 두 말을 섞지 않는다.
* 감독 스캔은 깊이 목표를 만든 점군이다. 평가 기준은 비교가 참값으로 쓰는 reference cloud 다 (§6.8). 뿌리 파일은 어느
  점군이 처음 나온 측량 파일이다: K2 는 `ingest k2 cloud` 에 준 원본 파일, reference 는 0B 가 읽은 E57 파일이다.
* "image-only" 는 데이터셋이 아니라 run 의 성질로 읽는다. 스캐너 보조로 학습해도 데이터셋에는 스캐너의 점이 들어가지
  않으므로, 데이터셋은 image-only 그대로이고 run 이 image-only 가 아니다.

**바꾸지 않는 것.**
* `build_tls_projection` 과 검증기가 영상·360 데이터셋의 `tls_projection` 을 거부하는 코드와 메시지는 바이트 그대로다
  (`minegs/train/supervision/build.py:383-387`, `minegs/train/supervision/depth.py:565-571`) **[read]**. 새 출처는 이
  문을 여는 것이 아니라 다른 이름의 문이다.
* 예약된 이름 `sensor_depth` 는 계속 거부된다 (`docs/PHASE4_CONTRACT.md:494-497`). P10-40 은 그 이름을 쓰지 않는다.
* 데이터셋 manifest 에 새 source 값을 만들지 않는다. `video`, `video360` 이라는 값으로 거부하는 자리가 여럿이고, 새 값을
  한 자리에라도 빠뜨리면 기존 거부가 풀리기 때문이다 (AD-24 와 같은 이유, `:1358-1361`). manifest 가 그대로라서 감독
  없이 학습한 run 과 `dataset_hash` 도 같다.
* 초기 점은 SfM 의 점 그대로다 (PO 확인 Q77). K2 표면에서 학습을 시작하는 것은 다른 실험이고, 지금 코드가 거부한다
  (`minegs/dataset/from_sfm.py:505-530`) **[read]**. PO 문구는 깊이 감독만 말한다.

**감독에 쓸 수 있는 스캔 (PO 확인 Q73).**
* 이 site 에서는 K2 점군 하나뿐이다. 평가 기준은 Matterport E57 의 모든 sweep 을 합친 점군이고 (P10-6, `:4018`;
  `per_scan[]`, `:1861`), 아래 규칙에서 같은 E57 의 다른 sweep 도 같은 스캔이기 때문이다.
* K2 점군은 M2 의 K2ImportRecord 와 이 site 의 datum 에 묶인 MetricRegistrationRecord 를 거친 것만 받는다. frame comment
  만 TLS_GLOBAL 인 PLY 는 받지 않는다. 그런 파일을 받으면 측정하지 않은 좌표가 미터 깊이가 된다 (S1).
* 그래서 M2 앞에는 이 경로의 입력이 없다.

**깊이 표본을 만드는 명령.** 기존 명령에 `--source` 값 하나와 옵션 셋을 더한다. `--cloud` 는 이 source 에서 거부하고, 새
옵션 셋은 다른 source 에서 거부한다. 출력 자리는 이 명령의 지금 규칙 그대로다 (`<dataset>/supervision/depth/<id>`, 또는
`--out`; `minegs/cli/dataset.py:533`). 모든 Phase 10 쓰기 명령이 `--out-root` 를 받는다는 §7.1 의 규칙
(`docs/PHASE10_CONTRACT.md:2148-2150`) 은 이미 있던 이 명령에 걸지 않는다.

```text
minegs dataset depth-supervision DATASET_DIR --source scanner_assisted \
  --site SITE.yaml --sensor BASE_ID --scan-sensor K2_ID
```

순서는 아래와 같다. 1–9 가운데 하나라도 실패하면 아무것도 쓰지 않는다.
1. site.yaml 과 쓰는 핀을 검증한다. 쓰는 핀은 datum, reference cloud, K2 센서의 `k2_import` 와 `k2_registration`,
   BASE_ID 센서의 `dataset`, `registration`, `tags` 다. DATASET_DIR 은 BASE_ID 센서의 `dataset` 핀과 같아야 한다.
2. 데이터셋의 source 가 `video` 나 `video360` 이고 `check_image_only_dataset` 을 통과하는지 본다. E57 데이터셋은
   거부한다. 그쪽에는 `tls_projection` 이 있다.
3. BASE_ID 센서의 정합을 register-check 라이브러리와 AD-11 의 결속 (`:1108-1119`) 으로 확인한다. ICP 를 쓴 정합은
   거부된다 (P10-25).
4. K2 정합의 `datum_record_sha256` 이 이 site 의 datum 이고, 아래 "감독 스캔의 자격" 을 만족하는지 본다.
5. 감독 스캔과 평가 기준이 같은 스캔인지 본다 (아래 "같은 스캔인가"). 점을 투영하기 전이다.
6. TLS_GLOBAL 로 옮긴 K2 점군을 데이터셋의 LOCAL_METRIC 으로 옮긴다.
7. `build_tls_projection` 과 같은 계산과 같은 고정값으로 점을 학습 이미지에 투영하고 가려진 점을 버린다
   (`minegs/train/supervision/build.py:361-369`). 계산은 두 builder 가 함께 부르는 함수로 옮기고, `build_tls_projection`
   의 거부는 그 함수를 부르기 전의 첫 검사로 남는다.
8. Phase 4 AD-3 의 holdout 규칙 1–6 을 그대로 적용한다. 스캔이 다르다는 사실은 holdout 을 대신하지 않는다.
9. frame set 이 학습 이미지에 마스크를 두었으면, 그 마스크가 가린 화소 (예: 촬영자) 에 떨어진 표본은 버리고
   `masked_pixel` 로 센다 (PO 확인 Q77). 그 화소에는 표본이 말하는 면이 찍히지 않았기 때문이다. `tls_projection` 에는 이
   규칙이 없고, 그것은 바꾸지 않는다.
10. artifact 를 쓰고 곧바로 검증기로 다시 읽는다.

검증기는 이 source 에 대해 규칙을 더한다. 데이터셋은 `video` 나 `video360` 이어야 하고, 아래 `scanner` 블록이 빠짐없이
있어야 한다. 같은 스캔인지의 판정은 레코드에 적힌 결론을 읽지 않고 블록의 값으로 다시 계산한다. `source_assets` 의
역할은 `scan_cloud`, `scan_import`, `scan_registration`, `reference_record` 가 하나씩이어야 한다. `scan_cloud` 는
`k2_TLS_GLOBAL.ply` 다. 지금의 검증기도 출처마다 정해 둔 역할의 목록을 정확히 견준다
(`minegs/train/supervision/depth.py:86-90`, `:352-371`) **[read]**. K2 점군은 RunPod 에 올라가지 않으므로
(`docs/PHASE6_CONTRACT.md:43`, `:84`) 블록만으로 검증할 수 있어야 한다.

**같은 스캔인가.** PO 문구 "감독에 쓴 스캔과 평가 기준 스캔은 달라야 하고, 같으면 거부한다" 를 라이브러리 함수 하나로
구현한다. builder, 검증기, 스캔을 기준으로 재는 모든 Phase 10 명령이 이 함수를 부른다. 위에서부터 차례로 보고, 5 를 누가
보는지는 표 아래에 적는다.

| 보는 것 | 견주는 값 | 결과 |
|---|---|---|
| 1. 점군 파일 | 감독 점군의 sha256 이 reference 의 전체 점군이나 정합용 부분표본의 sha256 과 같음 | 같은 스캔: exit 3 |
| 2. 뿌리 파일 | K2ImportRecord 의 `files[].sha256` 이 reference 를 만든 E57 의 sha256 과 같음 | 같은 스캔: exit 3 |
| 3. E57 의 GUID | 두 쪽 레코드에 모두 GUID 가 있고 같음 | 같은 스캔: exit 3 |
| 4. 증거 | 뿌리 파일의 sha256 을 어느 한쪽에서 알 수 없음 | 다른 스캔임을 보일 수 없음: exit 2 |
| 5. 내용 대조 | 감독 점 가운데 reference 점에서 1 mm 안에 있는 비율이 0.90 이상 | 다른 스캔임을 보일 수 없음: exit 2 |

* 단위는 측량 파일이다 (PO 확인 Q73). 같은 파일에서 나온 점군은 사본이든, 잘라낸 것이든, 다른 sweep 이든, 여러 sweep 을
  합친 것이든 모두 같은 스캔으로 센다. 같은 파일의 sweep 들은 기기와 정합을 함께 쓰므로 서로 다른 스캔이라고 부르지
  않는다.
* 1–3 이 실제로 걸리는 때. 깊이 표본을 만들 때와 센서를 비교할 때는, 지금 받는 형식에서 1–3 이 맞는 일이 없다. K2 의
  뿌리 파일은 언제나 LAS 나 LAZ 이고 (P10-39), reference 의 뿌리 파일은 E57 이기 때문이다. 이때 1–3 은 레코드가 잘못
  묶인 경우와, 나중에 K2 로 E57 을 받게 될 경우를 막는다. 1 과 2 가 지금 실제로 걸리는 것은 깊이 감사의 기준으로 K2 점군
  자신을 준 경우다 (아래 "언제 보는가").
* 그래서 다시 내보낸 사본을 막는 것은 5 다. Matterport E57 의 점을 LAS 로 다시 내보내 K2 라고 준 파일은 뿌리 파일의
  sha256 이 달라 1–4 를 모두 지난다. 점의 자리가 그대로면 5 가 exit 2 로 거부한다. 5 가 찾지 못하는 사본은 "내용 대조"
  에 적는다.
* 5 를 보는 쪽. 점군으로 비율을 재는 것은 깊이 표본을 만들 때 한 번이다. 검증기는 1–4 를 블록의 값으로 다시 계산하고, 5
  는 블록에 적힌 두 비율로 다시 판정한다. 비율이 없거나 큰 쪽이 0.90 이상이면 exit 2 다. `eval compare-sensors` 와
  `eval depth-audit` 는 점군을 다시 견주지 않는다. 대신 자기가 여는 기준이 깊이 표본의 레코드에 적힌 reference 와
  같은지를 본다.
* exit 3 인 이유. 평가 기준을 학습에 쓰는 것은 검사 태그가 정합에 들어가는 것과 같은 누수다 (AD-15, `:1183-1185`; §7.2,
  `:2178`). frozen P10-T75 (`:2393`) 는 그대로 exit 2 다. 그것은 site.yaml 에 센서의 기하와 reference 를 같은 파일로
  적은 잘못된 입력이고, 학습에 관한 규칙이 아니다.
* exit 2 인 이유. 4 와 5 는 같은 스캔이라는 증거가 아니라 다르다는 증거가 모자란 경우다. 메시지는 "다른 스캔임을 보일 수
  없다" 이고 누수라고 적지 않는다. 우회 옵션은 없다 (§8.1).
* reference 의 뿌리 파일을 아는 방법. ReferenceCloudRecord 는 E57 의 sha256 을 적지 않는다
  (`minegs/site/records.py:874-891`) **[read]**. 그 레코드는 데이터셋 manifest 의 sha256 을 적고 (`manifest_sha256`),
  site.yaml 은 같은 manifest 를 `datum.e57_dataset` 으로 핀하며, manifest 의 source 목록 첫 항목이 E57 의 sha256 이다
  (`minegs/dataset/materialize.py:837-838`) **[read]**. 그래서 M1b 가 만드는 레코드의 스키마는 바뀌지 않는다. sha256
  없이 추출한 E57 은 0C 의 코드 (`minegs/dataset/staging_input.py:269-275`) 와 `site reference-cloud` 의 frozen 거부
  (`docs/PHASE10_CONTRACT.md:2158`) 가 막으므로 **[read]** 이 사슬은 정상 경로에서 끊기지 않는다.
* GUID 는 지금 쓰이지 않는다. ReferenceCloudRecord 에 GUID 가 없기 때문이다.

**내용 대조 (PO 확인 Q75).** 파일을 다시 내보내면 sha256 이 달라지므로 1–3 만으로는 사본을 찾지 못한다. 그래서 점의
자리를 견준다.
* 방법. 감독 점에서 TH28 의 수 (최대 2,000,000 점, seed 0) 로 표본을 뽑아 reference 의 전체 점군에서 1 mm 안에 점이 있는
  비율을 잰다. K2 점군은 태그로 정합하면서 몇 mm 움직이므로 사본도 제자리에 있지 않다. 그래서 작은 강체 맞춤 (ICP) 을 한
  번 한 뒤에도 재고, 두 비율 가운데 큰 값을 쓴다. 이 맞춤은 사본을 찾는 데만 쓰고, 그 변환은 저장하거나 정합에 쓰지
  않는다 (P10-25 그대로). 맞춤의 값은 probe 에서 쓴 것을 기본값으로 한다: 점 8,000 개, 짝을 찾는 반경은 50 mm 에서 2 mm
  까지 줄임, 40 번 반복.
* 언제나 하는 일. 두 비율, 1 mm, 표본 수를 레코드에 적고 화면에 찍는다. 1 mm 는 축척 1 mm 로 다시 내보낸 LAS 의 반올림
  (대각선의 절반 0.87 mm) 을 덮는 값이다 **[inferred]** (산술).
* 0.90 의 근거는 합성 값뿐이다.

| 감독 점군 (합성, 폭 5 m · 높이 4 m 갱도 또는 평면) | 1 mm 안의 비율 |
|---|---|
| reference 의 사본: 순서를 바꿈, float32, LAS 축척 0.1 mm 와 1 mm, 10 점마다 하나 | 1.000 |
| 5 mm, 0.5 mrad 움직인 사본 | 맞추기 전 0.001–0.113, 맞춘 뒤 1.000 |
| 다른 스캔, 점 간격 2–10 mm 의 sweep 하나가 reference | 0.179 이하 (두 스캔의 잡음이 2 mm 이상이면 0.144 이하) |
| 다른 스캔, 점 간격 1 mm 의 sweep 하나가 reference | 0.554 이하 |
| 다른 스캔, 겹친 sweep 넷 또는 열이 reference | 0.568 이하 |
| 2 cm voxel 평균으로 솎은 사본 | 0.109–0.199 (찾지 못함) |

* 표의 값은 모두 **[ran]** 이다 (`probe_same_scan`, `probe_merged`). 움직인 사본을 맞춘 값은 점 간격 3, 5, 10 mm 의
  것이고 2 mm 는 끝나지 않았다. 겹친 sweep 의 값은 맞추기 전의 것이다.
* 찾지 못하는 사본이 있다. 평균을 낸 사본 (voxel 중심) 과 1 mm 보다 거칠게 반올림한 사본은 이 대조에 걸리지 않는다. 뿌리
  파일까지 다르면 도구는 그것을 다른 스캔으로 받는다. 그래서 AC-21 이 K2 의 원본 파일을 그대로 두라고 적고, 레코드가 이
  한계를 고정 문장으로 담는다.
* M3-s 는 여러 sweep 을 합친 합성 reference 에서 맞춤 뒤의 비율까지 다시 잰다. 다른 스캔의 비율이 0.90 에 닿으면 수를
  옮기지 않고 멈춘다 (S13). 0.90 은 4차 촬영 전에 고정하는 계약 상수이고 TH 행이 아니다.

**언제 보는가.**
* 만들 때: site 의 reference 와 견준다.
* 잴 때: 스캔을 기준으로 재는 명령이 자기가 실제로 여는 기준과 다시 견준다. M3-b 의 `eval compare-sensors` 와 M3-a 의
  `eval depth-audit` 가 그렇다.
* `eval compare-sensors` 는 site.yaml 에서 양쪽의 뿌리 파일을 안다. 같은 스캔이면 exit 3 이다. 기준이 깊이 표본의
  레코드에 적힌 reference 와 다르면 exit 2 이고 깊이 표본을 다시 만들어야 한다.
* `eval depth-audit` 는 site.yaml 을 읽지 않으므로 (`:4724`) 기준 PLY 옆의 생산 레코드를 읽는다. 기준이 K2 점군이면 그
  레코드는 MetricRegistrationRecord 이고, 거기 옮겨 적은 뿌리 파일의 sha256 (`k2_import.files[]`) 을 감독 스캔의 것과
  견준다. 같으면 exit 3 이다. 그래서 같은 K2 파일을 두 번 가져와 점군의 sha256 이 달라진 경우도 걸린다. 기준이 깊이
  표본의 레코드에 적힌 그 reference 면 잰다. 그 밖의 기준은 뿌리 파일을 알 수 없으므로 exit 2 다. 기준 PLY 의 생산
  레코드를 요구하는 것은 M3-a 가 먼저 넣고 (§13.9 의 "P10-39"), 뿌리 파일을 견주는 이 검사는 M3-s 가 넣는다.

**감독 스캔의 자격 (PO 확인 Q74).** 감독에 쓰는 K2 는 정합이 TH16 의 기존 값도 만족해야 한다: 모든 통제 태그의 LOO 잔차
< 0.10 m, |s_sim3 − 1| ≤ 0.01 (`:1579`). 못 미치면 exit 2 다.
* P10-29 (b) 와 TH20 (`:1583`, `:4049`) 은 그대로다. 그 느슨한 gate 는 오차가 있는 K2 를 거부하지 않고 재기 위한 것이다
  (`:1277-1279`). 재는 대상일 때는 맞는 이유지만, 학습의 목표로 쓰면 그 오차가 모델에 들어간다. 예를 들어 스케일이 1 %
  틀린 합성 K2 는 통제 LOO 최대가 393 mm 인데 (`:1277`) **[read]**, 비교 표에는 들어가지만 감독에는 쓰지 못한다.
* 그래서 비교는 되고 감독은 안 되는 K2 가 있을 수 있다. 새 수는 없다.

**정합 오차와 가림.** 카메라는 Sim(3) 로, K2 는 SE3 로 같은 통제 태그에 맞춘다. 두 정합의 오차가 겹치면 물체의 윤곽에서
표본이 틀린 면의 깊이를 가질 수 있다. 20 mm 어긋남은 2 m 거리, 초점 600 px 에서 6 px 이다 **[inferred]** (산술). 가림
계산은 같은 점군의 점끼리만 견주므로 이 어긋남을 보지 못한다. 가림의 고정값이 실제 스캔 밀도에 맞는지는 Phase 4 의 열린
질문이고 (`docs/PHASE4_CONTRACT.md:614`), 현장 자료로 바꾸지 않는다 (S5). 대신 데이터셋의 SfM 점에서 가장 가까운 K2
점까지의 거리 p50 과 p90 을 진단으로 적는다. 거부 기준은 아니다. 합성 벽에서 p90 은 어긋남 0, 20, 50, 100 mm 에 11, 16,
40, 86 mm 로 늘었고 p50 은 8–12 mm 에 머물렀다 **[ran]** (`probe_consistency`).

**기록과 이름표.** 이름표와 아래의 거부는 표본을 만드는 코드와 같은 PR 에 넣는다. 표본만 먼저 들어가면 기존 평가 명령이
이 run 의 표면을 image-only 로 받아 스캐너의 흔적 없이 숫자를 내기 때문이다 **[read]** (`minegs/eval/geometry`,
`minegs/eval/sections`, `minegs/eval/surface` 에 supervision 이라는 낱말이 없다 **[ran]**).

| 자리 | 적는 것 |
|---|---|
| `depth_supervision.json` (DepthSupervisionRecord 1.1) | `source_kind: scanner_assisted` 와 필수 블록 `scanner` |
| `run.json` | 이미 있는 `depth_supervision` 요약에 같은 `scanner` 블록. RunRecord 의 판은 그대로다 (`minegs/train/runner/base.py:257`) |
| `surface.json` (SurfaceRecord 1.2) | 선택 필드 `supervision {source_kind, artifact_sha256, scanner}`. run.json 에서 옮겨 적는다 |
| `depth_audit.json` (DepthAuditRecord 1.1) | 선택 필드 `run.supervision {source_kind, artifact_sha256, scanner}`. run.json 에서 옮겨 적는다. M3-b 앞에서 이 표면의 숫자를 낼 수 있는 명령은 감사뿐이라 여기에도 이름표가 있어야 한다 |
| site.yaml (SiteRecord 1.1), 비교 레코드 | 목록 `scanner_assisted []` (아래) |
| 화면 | 표본을 만들 때, 검증할 때, 학습을 시작할 때, 표면을 만들 때, 감사할 때, 비교할 때 스캐너 보조라는 것과 감독 스캔, 평가 기준을 적은 한 줄 |

* `scanner` 블록의 필드는 아래와 같고, 모두 있어야 한다.

  ```text
  scanner
    sensor_id, kind: "xgrids_k2"
    root_files[]         {sha256, format, guid}      ingest k2 cloud 에 준 원본 파일
    cloud_sha256         깊이 표본을 만든 k2_TLS_GLOBAL.ply 의 sha256 (가져온 SOURCE 점군이 아니다)
    import_record_sha256, registration_record_sha256
    T_tls_from_scan
    registration         {control_loo_max_m, sim3_scale}
    datum_record_sha256, base_registration_record_sha256
    reference            {record_sha256, full_sha256, reg_sha256, root_files[] {sha256, format, guid}}
    same_scan            {verdict, matched}           verdict: different
    content_check        {radius_m, n_queried, share_before_fit, share_after_fit}
    consistency          {n, p50_m, p90_m}            위 "정합 오차와 가림" 의 진단
    limits[]             찾지 못하는 사본에 대한 고정 문장
  ```

  `guid` 와 `matched` 는 없으면 null 이고 사유를 적는다.
* 판이 올라도 옛 파일은 고쳐 쓰지 않는다. 1.0 의 깊이 감독 레코드는 그대로 읽히고 artifact 의 sha256 도 바뀌지 않는다.

**비교 표의 자리 (PO 확인 Q72, Q78).** P10-35 는 모든 센서를 같은 profile 로 학습하라고 하고, 기본값은 `heavy-base` 다
(Q34, `:4653`). `heavy-base` 는 깊이 손실을 끄고 (`minegs/train/profiles/heavy-base.yaml:13`), 깊이 손실을 끈 profile 에
깊이 표본을 주면 학습이 거부된다 (`minegs/train/runner/base.py:386-391`) **[read]**. 그래서 스캐너 보조 run 은 센서 행이
될 수 없다. 두 결정을 함께 지키는 기본값은 목록을 나누는 것이다.

```yaml
scanner_assisted:
  - row_id: theta_k2depth        # sensors, combined 와 겹치지 않는 id
    base: theta360_a             # 바탕 센서: kind theta360 또는 iphone, role measured
    supervised_by: k2_a          # 감독 스캔: kind xgrids_k2
    exclude: null
    artifacts: {run: ..., surfaces: {"15000": ..., "30000": ...}}
    geometry: minegs_surface
    view_model: minegs_run_ply
```

* 센서 행의 규칙은 바뀌지 않는다. `sensors []` 의 run 은 모두 `heavy-base` 이고, 스캐너 보조 run 은 `sensors []` 와
  `combined []` 에 들어갈 수 없다.
* 이 목록 안에도 같은 profile 규칙이 있다. 모든 행이 `heavy-depth` 하나를 쓴다. 두 profile 은 이름, 설명,
  `requests.depth_loss`, `backend_args.depth_lambda` 에서만 다르고 **[read]**, 그 밖의 차이는 exit 2 다. 15,000 과
  30,000 의 두 step 도 똑같이 낸다.
* 행의 run 은 바탕 센서 행의 run 과 `dataset_id`, `dataset_hash` 가 같아야 한다. 그래야 두 행이 깊이 감독만 다르다.
* 이 행의 두 표면 (15,000 과 30,000 step) 은 `site surfaces SITE.yaml --sensor <row_id>` 로 만든다. `--sensor` 는
  `sensors []` 의 id 와 `scanner_assisted []` 의 `row_id` 를 모두 받는다 (M3-b).
* 어느 목록에 속하는지는 site.yaml 의 자리가 아니라 핀한 run.json 의 `depth_supervision` 으로 다시 판정한다. 목록과 맞지
  않으면 exit 2 다.
* 이 행들은 공통 영역 (TH23) 과 M4 의 공통 마스크 (TH30, TH31) 를 정하는 데 들어가지 않는다. 들어가면 스캐너를 쓴 모델이
  센서 행의 숫자를 바꾼다. 조합 행에 정한 규칙 (`:4336`) 과 같다.
* md 와 csv 에서는 센서 행 뒤의 "스캐너 보조" 구획에 `base` 와 `supervised_by` 열과 함께 나온다. 값으로 정렬하거나
  강조하지 않는다. 모든 행의 `geometry_source` 에 `supervision` (`none` 또는 `scanner_assisted`) 이 있어서 csv 만 보는
  사람도 구별할 수 있다.
* 각 행에 고정 문장을 단다: "이 행의 표면은 <supervised_by> 점군의 깊이로 감독했다. <supervised_by> 행과 따로 얻은
  결과가 아니다."
* 검사 태그와 줄자 지표는 정합의 값이라 바탕 센서와 같다. 이 행에는 null 과 사유 `same_registration_as_base` 를 적는다.
* 감독 스캔 센서에 `exclude` (P10-30) 가 있으면 그 스캔을 쓴 행에도 `exclude` 가 있어야 한다. 없으면 exit 2 다.
* `combined` 를 바탕으로 쓰는 것은 P10-38 의 보류가 풀릴 때까지 거부한다.
* P10-41 의 부분과 어두운 영역의 마스크는 이 행들에도 같은 것을 쓴다. 이 행의 모델도 장면의 중앙 깊이를 렌더하므로
  어두운 영역의 값이 나온다.

**기존 평가 명령 (PO 확인 Q76).** 스캐너 보조 run 의 표면은 Phase 10 명령으로만 잰다. `eval geometry`, `eval sections`,
`eval compare-runs`, e2e 는 이 입력을 exit 2 로 거부하고, `--diagnostic` 을 주어도 거부한다. 이 명령들의 기준은 경로
하나로 받는 PLY 라서 어느 스캔인지 기록이 없고 (`minegs/eval/geometry/evaluate.py:203`,
`minegs/eval/geometry/metrics.py:24-33`) **[read]**, PO 문구의 "같으면 거부한다" 를 지킬 수 없기 때문이다.
* `eval compare-paths` 는 `eval sections` 의 출력을 받으므로 따로 고치지 않아도 이 표면이 들어갈 수 없다. e2e 는 학습
  전에 거부한다.
* 지금까지 이런 입력이 없었으므로 기존 입력의 동작은 바뀌지 않는다.
* 한계. 표면 레코드 없이 PLY 만 넘기면 이름표가 없다. 그런 입력은 지금도 `--diagnostic` 에서만 받는다
  (`minegs/eval/geometry/evaluate.py:144-151`) **[read]**.

**다른 단계와의 관계.**
* P10-36 뒤에 SfM 을 다시 하면 카메라 자세가 바뀌고, 옛 깊이 표본은 지금 코드가 거부한다
  (`minegs/train/supervision/depth.py:609-623`) **[read]**. 표본을 다시 만든다.
* P10-37 의 이중 어안 입력은 pinhole crop 으로만 이 경로에 들어온다. 깊이 표본은 pinhole 카메라에서만 정의되기 때문이다
  (`minegs/train/supervision/depth.py:644-651`) **[read]**. 이 입력의 렌즈 마스크는 crop 이 아니라 렌즈 화상의 것이고,
  dataset 의 `provenance/phase3/` 에 있다 (P10-37 ⑭). 그래서 표본의 방향이 가리키는 렌즈 화소의 마스크를 본다. 이 규칙은
  M3-s 와 P10-37 의 단계 PR 가운데 나중에 merge 되는 PR 이 넣는다 (P10-T176).
* Phase 9 의 시각용 결과는 이 경로를 쓸 수 없다. 그 모델의 단위는 미터가 아니다. 지금도 manifest 가 없어 거부된다
  (`docs/PHASE9_CONTRACT.md:252`) **[read]**. 명시적 비변경이다.

**보장하는 것과 보장하지 못하는 것.**
* 레코드로 보장하는 것: 감독 스캔과 평가 기준의 뿌리 파일이 다르다. K2 점군과 영상 모델은 태그로만 옮겼고, 평가 기준의
  면에 맞춰 옮기지 않았다 (ICP 없음). 무엇으로 감독했는지가 표까지 따라간다.
* 보장하지 못하는 것: 두 스캔은 같은 통제 태그로 이어진다. reference 의 E57 이 TLS_GLOBAL 을 정하고, K2 와 영상 모델은
  그 안의 통제 태그에 맞춰 놓인다. 태그 좌표의 공통 오차는 이 비교에 나타나지 않는다 (`:1996`). basis 가 e57 이면 통제
  좌표를 평가 기준과 같은 E57 에서 읽으므로 더 그렇다. 평균을 낸 사본은 찾지 못한다. 두 촬영 사이에 현장이 바뀌었는지도
  알 수 없다 (AC-21).
* 그래서 계약과 화면은 평가 기준을 "다른 스캔" 이라고만 부른다. 스캐너 보조 행의 값은 K2 와 Matterport 가 서로 맞는
  정도에도 달려 있으므로, 읽는 사람은 같은 표의 K2 행을 함께 보아야 한다 **[inferred]**.

**비용.** 스캐너 보조 행 하나마다 30,000 steps 학습이 하나 늘어난다 (PO 의 GPU). 깊이 표본을 만들 때는 감독 점군 전체를
메모리에 올리고 이미지마다 모두 투영한다. 합성 5천만 점에서 이미지 한 장에 4.4 s, 메모리 최대 3.8 GB 가 들었다 (1
thread) **[ran]** (`k2_perf`). CI 는 합성 점군과 기존 stand-in 학습기로 돌고 GPU 가 필요 없다. 내용 대조는 reference
전체 점군의 KD-tree 를 만든다. 실제 크기의 메모리는 재지 않았다 (AC-11 과 같은 문제).

## 14. 기존 계약 개정 목록

### 14.1 개정 표

아래 개정은 PO 가 이 PR 을 merge 한 때부터 효력이 있다. 기존 계약의 본문 줄은 고치지 않는다 (지시서 §2). "단계" 열은 그
개정을 구현하는 PR 이다 (Phase 10 단계 PR, 또는 P10-14 의 `claude/phase3-crop-rig`). "M0" 행은 코드 변경이 없고, 이
문서와 §14.2 의 두 삽입이 그 개정을 적는다. 개정 표시 소절은 어느 행이든 §14.3 이 정한 PR 이 넣는다. 인용은 base
`441b2f0` 의 줄이다.

| 대상 | 지금 | 바꿈 | 단계 |
|---|---|---|---|
| `docs/PHASE3_CONTRACT.md:371-372` (+ §17 구현 기록) | "COLMAP rig (같은 parent frame 의 crop 들이 한 rig)" / "SfM (fix_intrinsics: true)". 둘 다 지금 성립하지 않는다: crop 은 크기 1 frame 이고 (C0 감사 A3 **[ran]**), CLI 기본은 fix_intrinsics=False 다 (`minegs/cli/ingest.py:606` **[read]**) | P10-14 (b): crop 이름 `<view>/<view>_<stem>.png`, rig image_prefix `<view>/<view>_`. M1a 의 360 측정 경로는 K 일치를 요구한다 (runbook 에 `--fix-intrinsics`, AC-7). Phase 3 §17 에 개정 표시 | `claude/phase3-crop-rig` (Phase 9 V1 전) |
| `minegs/ingest/video/build.py:287`; `minegs/ingest/video/rig.py:90` (와 legacy 기본 prefix `rig.py:34`); `minegs/ingest/common/equirect.py:1-6` docstring; `tests/video_survey.py:186-188`; `tests/test_phase3_gate.py:433` | `f"{view.name}/{stem}_{view.name}.png"`; `f"{crop.view}/"`; stand-in parser 가 `_<view>` 접미사를 뗀다; T3 단언이 `k.rsplit("_",1)[0]` 로 stem 을 해석한다 | P10-14 (b) 이름 변경. `tests/video_survey.py` parser 와 `tests/test_phase3_gate.py:433` (`crops[].parent_frame` 기준으로 다시 씀, P10-T21) 는 이름 있는 S6 변경이다. crop-rig PR 은 main 에 있는 테스트만 바꾼다. Phase 9 V1 은 crop-rig 뒤에 merge 되므로 crop 이름·`image_prefix` 에 기대는 자기 테스트를 새 이름에 맞추고 Phase 9 §12 에 나열한다. V1 의 `visual-real` job 은 새 이름으로 돈다 | `claude/phase3-crop-rig` (Phase 9 V1 전) |
| `docs/ARCHITECTURE.md:459` (Phase 3 결정 "360 crop 이름은 view 를 품는다") | view 가 stem 의 접미사다 | 여전히 참이다 (view 는 디렉터리와 stem 둘 다에 있고, 이제 접두사로 COLMAP 이 rig frame 을 묶는다). ARCHITECTURE §14 의 새 항목에 적고 그 줄은 고치지 않는다 | M0 |
| `minegs/eval/register/run.py:101-102` 와 `docs/PHASE3_CONTRACT.md` §7 규칙 (`:461-478`) | `--targets`/`--targets-tls` CSV 의 frame 을 검사하지 않는다 (도움말만, `minegs/cli/eval_cmd.py:152-153`) | P10-19: CSV 의 선택 frame 열이 역할과 어긋나면 추가 거부. RegistrationRecord 1.0, gate, 출력은 그대로. Phase 3 §17 표시 | M1a |
| `docs/PHASE3_CONTRACT.md:474-478` | 정합 임계값은 파일럿 자료에서 정한다 | 고치지 않는다 (P10-17 (a), PO 결정 2026-12-17) | M0 (개정 없음) |
| `docs/PHASE3_CONTRACT.md:226-228` (Phase 3 AD-2 조건 1: "inlier, residual" 기록) | 코드는 개수만 기록한다 (`minegs/eval/register/run.py:108-121`) | 고치지 않는다. Phase 10 이 TagRegistrationCheckRecord 에서 inlier·태그별 잔차를 register 밖에서 기록한다. ARCHITECTURE §14 항목에 기존 빈 곳으로 적는다 | M0 (메모만) |
| `docs/PHASE3_CONTRACT.md:394` 와 `:319` | kind = video \| video360 \| image_set; source = video 또는 video360 | image360_set 을 더하고 source 가 video360 이 됨을 적는다. Phase 3 구현 기록에 개정 소절 (Phase 9 #21 선례) | M0 (문장) / M5 (코드) |
| `minegs/ingest/video/models.py:47-49` (FrameSetKind), `:145-170`, `:325-333` | Literal video\|video360\|image_set; FrameSetRecord 1.0, MIGRATIONS 없음; `_check_crops` 는 video360 만 | image360_set 추가; schema 1.1 + 선택 `stills[]`; MIGRATIONS 1.0→1.1 no-op; `_check_crops` 는 두 링 kind 에 | M5 |
| `minegs/ingest/video/build.py:397`, `:399`, `:447` | kind == 'video360' 검사 (링, convention, crop) | 링 kind 소속 검사; image360_set 은 image_dir, 정확히 2:1, 크기 하나, 투영 증거, dedup 끔, stills 메타데이터 | M5 |
| `minegs/cli/ingest.py:466`, `:472`, `:505-506`, `:508`, `:518` | kind 도움말·검사 video\|video360\|image_set; hamming 기본 6; 링과 `--pano-source` 는 video360 만 | image360_set 수용; hamming 기본 None (None 은 video·video360·image_set 에서 6, image360_set 에서는 명시값을 거부); 링과 `--pano-source` 는 두 링 kind 에; image360_set 의 영상 파일 source 거부 | M5 |
| `minegs/dataset/from_sfm.py:199` | `expected_source = 'video360' if rec_fs.kind == 'video360' else 'video'` | image360_set 도 'video360' 으로 (DatasetSource 와 `:82` 그대로) | M5 |
| `minegs/e2e/models.py:119`; `docs/PHASE9_CONTRACT.md` §15.2 의 input kind 행 | kind video\|video360\|image_set | 고치지 않는다: e2e 와 Phase 9 시각 경로는 image360_set 을 받지 않는다. 이 개정 표에 명시적 비변경으로 적는다 | M0 |
| `pyproject.toml:41-60` | opencv-python-headless>=4.9 는 video extra (pycolmap 과) 안에만 있다; `eval = [open3d, scikit-image, lpips>=0.1.4]` | 새 extra `tags = ["opencv-python-headless>=4.11,<4.12"]`; 새 extra `views = ["lpips==0.1.4", "torchvision" (버전 기록)]`; video·eval 그대로; `all` 은 M0 에서 그대로 (M1a PR 이 실제로 돌린 pip dry-run 으로 정한다) | M1a (tags) / M4 (views) |
| `.github/workflows/ci.yml:30` 과 `docs/PHASE8_CONTRACT.md:612` (core job 설명) | `pip install -e ".[dev,e57,export]"` | core job 이 `.[dev,e57,export,tags]` 와 opencv-python-headless==4.11.0.86 을 설치한다 (minegs·tests 에 cv2 import 가 없으므로 기존 테스트 동작은 그대로 **[read]**). Phase 8 §12 표시. G1-M1a-360-real 용 별도 CPU job (V1 COLMAP 이미지). M4: views extra job 에 `MINEGS_REQUIRE_LPIPS=1` (`MINEGS_REQUIRE_VIZ` 선례, `tests/conftest.py:13-21`); PO 기계 대신 GitHub runner 에서 backbone sha256 을 재면 그 workflow_dispatch job (G1 아님, §2.9) | M1a / M4 |
| `minegs/viz/wording.py` (60 행 뒤) | FORBIDDEN (Phase 8) 만 | RANKING + `ranking_violations()` 를 끝에 더한다; 16–20 행은 그대로라 `docs/PHASE8_CONTRACT.md:413-418` 과 Phase 9 의 인용은 개정이 없다 (P10-22 (b)). M1a 가 더하고 단계 PR 마다 자기 명령에 P10-T120 을 건다 | M1a |
| `minegs/eval/render/metrics.py` (88 행 뒤) | psnr/ssim/lpips/evaluate_pairs/RenderReport, 마스크 없음 | 마스크 함수와 colour_fit 를 더한다; 12–88 행 그대로 (`tests/test_eval.py:224-228` 그대로) | M4 |
| `minegs/core/publish.py` (새) — `docs/PHASE7_CONTRACT.md:884-887` | write-once 는 `eval_cmd._write_once` 만 | 개정 없음: 새 도우미가 알고리즘을 재사용하고 `eval_cmd._write_once` 는 그대로라 Phase 7 인용이 유효하다 | M1a |
| `docs/PHASE4_CONTRACT.md:133-134` | cc_psnr/cc_ssim/cc_lpips 를 held-out render quality 로 보고하면 안 된다 | 개정 메모: Phase 10 은 사진별 affine 보정값을 `*_cc` 이름으로 주 view 지표로 내고, render_quality/Claim.RENDER_QUALITY 로 부르지 않고 언제나 원본 옆에 둔다 | M0 |
| `docs/PHASE4_CONTRACT.md:143-144` (Q9 app_opt / bilateral grid 행) | "예 (기하만 읽음)" — 기하만 읽어서 재현된다 | 개정 메모: RGB 렌더러에는 거짓이다; M4 는 PLY 의 구운 색을 렌더하고 color_model 을 기록한다 (P10-15) | M0 |
| `docs/PHASE2_CONTRACT.md:118-121`, `:168-178` | 렌더러를 바꾸는 CLI 플래그가 없다; 합성 렌더러는 G2 가 아니다 | M4 에 그대로 가져간다 (인용, 개정 아님) | M0 |
| `docs/PHASE9_CONTRACT.md:2119-2150` (§15.1 허용 목록) | L1–L6 + V 만; ingest *, eval *, dataset *, train *, --overwrite 금지; 출력은 WORKDIR 고정 이름 | L7 site validate, L8 tags detect, L9 tags triangulate (sfm·e57 변형), L10 site reference-cloud, L11 site datum-check, L12 eval register (basis·targets·targets-tls·reference-ply·target-ranges-m 는 검증한 SiteRecord 와 datum.json register_command_template 에서; --overwrite, --icp-*, 임계값·구간 자유 문장 금지), L13 site register-check, L14 eval compare-sensors, L15 site calibrate, L16 site check-photos, L17 eval compare-views 를 더한다. 각각 `--out-root SITE_DIR/out/<고정>` (register 는 OUT 위치 인자 `SITE_DIR/out/registration/<sensor_id>_<datum_id>`) 와 위치 인자 앞 `--`. 금지 목록은 나머지 ingest/eval/dataset/train 을 그대로 금지한다. PY = sys.executable (trainer venv 는 numpy<2, 그래서 L8–L9·L15–L17 의 cv2 ≤ 4.11) | M5 (Phase 9 V3 뒤) |
| `docs/PHASE9_CONTRACT.md:2151-2180` (§15.2 입력 검증) | workdir, 영상·사진 입력, kind, profile, export 행 | 행 추가: site.yaml (절대, 파일, 접미사 .yaml/.yml, SiteRecord 로 읽힘; SITE_DIR = 부모); 파생 경로는 모두 검증한 SiteRecord 에서 오고 존재해야 한다; 보정·검사 사진 디렉터리 (절대, 디렉터리, 허용 영상만); 출력은 `SITE_DIR/out/<고정>/` 아래만, 이미 있으면 거부; 결과 디렉터리는 레코드 JSON 이 있는 직계 자식만; 같은 `D:\` 형식·UNC 거부와 `/mnt/<drive>` 안내 | M5 |
| `docs/PHASE9_CONTRACT.md:1226` (§5.8 범위) | 런처 범위 = 시각 경로; 측정 run 의 view/export 는 CLI; E57/e2e/RunPod 탭 없음 | Phase 10 현장 프로젝트 탭 추가: 레코드에서 읽은 읽기 전용 상태 표·결과, L7–L17 실행; 여전히 E57/e2e/RunPod 탭 없음, 현장 탭에서 학습 없음 | M5 |
| `docs/PHASE9_CONTRACT.md:927-945` (§5.2 guard 대상) | 런처 고정 문자열에 길이 단위와 정확/accuracy 금지 | §5.2 guard 는 시각 탭에 한정; 현장 탭 문자열은 미터 값을 보이고 wording.RANKING 이 지킨다 | M5 |
| `docs/PHASE9_CONTRACT.md:1302` (§6 CLI) | `minegs gui [--port P] [--workdir DIR]` | `minegs gui [--port P] [--workdir DIR] [--site SITE.yaml]` | M5 |
| `docs/PHASE9_CONTRACT.md:1892` (#13) 과 `:1925` (O-6) | 기록만, Phase 3 개정으로 미룸 | `claude/phase3-crop-rig` 가 Phase 9 V1 전에 P10-14 (b) 를 구현해 닫힌다. #13 의 결정 (Phase 9 코드는 crop 이름을 바꾸지 않고 `rig_frames` 를 기록한다) 은 그대로다. 닫힘 표시는 `claude/phase3-crop-rig` 가 Phase 9 §12 에 적는다 (§14.3) | `claude/phase3-crop-rig` (Phase 9 V1 전) |
| `docs/ROADMAP.md:168-170` (0B.3) | "pinhole·visual_reference·unknown 은 skipped_images" — 낡았다: `minegs/ingest/e57/extract.py:98-103` 는 pinhole face 를 쓴다 | 고치지 않는다. 이 문서 (§2.2 #4 와 그 결정, AD-7) 와 ROADMAP Phase 10 행 (§14.2) 이 M1b (E57 자세 출처) 는 0B 가 실제로 쓰는 pinhole face 에 기댄다고 적는다 | M0 |
| `docs/ARCHITECTURE.md:105-119` (SOURCE → TLS_GLOBAL 은 0C 선언으로만) | 선언 문만 | metric 센서 cloud (K2) 용 측정 SE3 문 (MetricRegistrationRecord) 추가, `resolve_tls_from_source` 는 쓰지 않는다 | M2 (P10-9 뒤) |
| `docs/ARCHITECTURE.md` §14 (534 행 뒤, 535 행 "보류 — GLUEMAP" 앞) | 마지막 항목: Phase 9 freeze | 항목 하나 (§14.2) | M0 |
| `docs/ROADMAP.md` 상태 표 (35 행 Phase 9 뒤) | Phase 10 행 없음 | 행 하나 (§14.2) | M0 |
| 지시서 (저장소 파일 아님). 요약: §0 "360 스틸 입력 없음", §3 P10-11 "2.0 px" 등 임계값, §4 `--e57-panos`·known_target 명령, §6 grid·bootstrap·입력, §7 "태그 4 장 미만", §8 M5 명령, §2 `.partial → rename`·FORBIDDEN | 지시서 문장 그대로 | 지시서는 고치지 않는다. 계약이 다르게 정한 지시서 문장의 전체 목록은 §4 의 이탈 표 D1–D30 이다 (D 행이 없는 것은 §1.6) | M0 |
| **2026-12-20 실데이터 개정 (P10-31–P10-35). 아래 행의 인용은 base `aff7e5f`** | 효력은 PO 가 `claude/contract-realdata` 를 merge 한 때부터다. "지금" 열은 "대상" 열의 줄을 base `aff7e5f` 에서 읽은 것이다 **[read]** | 규칙은 §13.6 의 결정별 문단에 있고 이 행들은 가리키기만 한다. 행 번호는 RD1–RD31 이다 ("RD" 는 2026-12-20 실데이터 개정의 행이고, Phase 9 §14 의 R1–R20 과 다른 번호다). §13.6·§14.1·§12.7·§14.3·§14.4, Phase 3 §17.9, Phase 9 §12.8 이 이 번호를 쓴다 | 단계 이름은 §13.6 의 **단계 PR** 표 |
| RD1. `:616` (§2.4 의 P10-3 요약), `:621-622` (§2.4 S4), `:2207` (§8.2), `:2320` (P10-T2), `:2623-2626` (§10.4 1·2), `:2661-2663` (AC-3), `:2978` (P10-3), `:2979` (P10-4), `:3028` (§13.3 S4), `:3040-3041` (§13.4), `:1655`·`:1764-1777` (`tags.side_m`, TagSheetRecord) | S4 대기, 인쇄는 `site tag-sheet` 만 (흰 여백 ≥ 2 칸), 거리 문장은 Theta 의 4–5 m | 줄은 고치지 않는다. S4 닫힘과 읽기는 §13.6 의 "S4 닫힘"·"P10-31 과 S4" 문단 (AC-12, Q1·Q2·Q4; P10-3 의 읽기는 Q1). family 규칙·값·스키마 그대로 | 이 PR (문장) / M1a (메시지) / M6 (체크리스트) |
| RD2. `:1573` (TH10), `:1792-1793` (§6.4), `:2213-2215` (§8.2), `:2454` (§10.1 H1), `:2498-2501` (G1-M1a-360-real) | 값 ≤ 0.5°, 식 없음, 거부 메시지 규정 없음 | 값 그대로. 식 (Q3), 쌍별 최대 진단, TH7–TH10 의 잰 값을 담은 거부 메시지 (Q49), AC-15 (Q5), H1 경로와 판정 순서·0 검출의 값 한 줄 (Q51), G1 기록은 §13.6 의 "TH10" 문단 | M1a (H1 기록은 M1a runbook·M6) |
| RD3. `:1683`, `:1695-1696`, `:1710-1711`, `:1733-1734` (§6.1) | 센서 행만, `surface` 하나 | `combined []` 목록 (구조 검사 M1a, 결속 M3-b) 과 `artifacts.surfaces {"15000", "30000"}`: §13.6 의 "P10-32"·"P10-35" 문단, P10-T127·P10-T128 | M1a / M3-b |
| RD4. `:1565` (TH2), `:1570-1573` (TH7–TH10) | kind 별 규칙 | combined frame set 은 M1a 에서 exit 2 (Q47), M3-b 부터 중심 정체는 part 별·TH7–TH10 은 crop 에만 (P10-T143). 값 그대로 | M1a / M3-b |
| RD5. `:1108-1119` (AD-11), `:1285-1307` (AD-21), `:1680` (`check_camera`) | 센서 행만 | 조합 행의 digest 결속, 검사 사진 분리, `same_device_as` 상속: §13.6 의 "P10-32" 문단, P10-T142·P10-T145·P10-T146 | M3-b / M4 |
| RD6. `:1977-2031` (§6.14, `geometry_source` `:2001-2002`), `:1217-1249` (AD-18) | step 없음, `depth_source` 만 | `steps`·`training`·`by_step`, step 별 `geometry_source` 와 `depth_renderer`, `combined []`: §13.6 의 "P10-35"·"P10-34"·"P10-32" 문단 | M3-b |
| RD7. `:2088-2127` (§6.17) | step 없음 | `steps`·`training`, (센서, step) 의 models[], step 별 masks·status, grid 이름, `combined []`: §13.6 의 "P10-35" 문단 | M4 |
| RD8. `:2128-2142` (§6.18), `:192` (§1.5 M5 행), `:1351` (AD-24), `:2608` (§10.3), 이 표의 `:3160`·`:3162` | FrameSetRecord 1.1 과 `--hamming` 기본 None 은 M5 몫 | 번호는 §13.6 의 "레코드 버전" (1.1 P10-33, 1.2 P10-32, M5 는 다음 번호; Q17). `--hamming` None 규칙은 kind video 영상 파일의 창 방식 (`--hamming` 을 주면 exit 2, §13.6 의 "P10-33" ⑨) 과 함께 읽는다 | 이 PR (문장) / V1 후속 1·2 / M5 |
| RD9. `:2998` (P10-15), `:2292` (§8.7), `:2424` (P10-T106), `:741` (§2.6), `:2255-2275` (§8.6) | profile 이름 일치, M4 만 | canonical profile sha 와 backend, M3-b·M4 둘 다, step 산출물 요구: §13.6 의 "P10-35" 문단, P10-T137 | M3-b / M4 |
| RD10. `:2164`, `:2167` (§7.1) | step 옵션 없음 | step 옵션을 더하지 않고 두 step 을 언제나 낸다 (P10-T147). 새 명령 `eval depth-audit` (§13.7) 과 `site surfaces` (§13.6 의 "P10-35") | M3-a / M3-b / M4 |
| RD11. `:190` (§1.5 M3 행) | "M3 에는 §14.1 개정이 없다" | 이 개정부터 맞지 않는다: RD3–RD6, RD9, RD10, RD26, RD30 에 M3 (M3-a·M3-b) 몫이 있다. 줄은 고치지 않는다 | 이 PR (문장) |
| RD12. `:2307-2443` (§9, 번호 규칙 `:2311-2312`) | P10-T124 까지 | P10-T125–P10-T147 은 §13.6 의 "추가 negative test (planned)" 표 (Q43) | 이 PR (정의) / 각 단계 PR (테스트) |
| RD13. `:2616-2692` (§10.4) | AC-11 까지 | AC-12–AC-16 은 §13.6 의 "추가 ACCEPTANCE 항목" (Q43) | 이 PR (정의) / M1a·M3-a·V1 후속 2·M6 (ACCEPTANCE 문서) |
| RD14. `:3024-3032` (§13.3) | S0–S8 (M0 기준) | 이 개정의 상태와 새 S9·S10 은 §13.6 의 "STOP (2026-12-20 추가)" 표 | 이 PR |
| RD15. `docs/PHASE3_CONTRACT.md:29-30`, `:353-354`, `:396-397` | 고정 fps 추출 뒤 blur·중복 선별 | §13.6 의 "P10-33" 문단 (kind video 영상 파일만). 표시는 Phase 3 §17.9 | V1 후속 1 |
| RD16. `docs/PHASE3_CONTRACT.md:347`, `:359`, `:394-395`, `:403-404` | 입력 하나, 카메라 하나, kind 셋 | §13.6 의 "P10-32" 문단 (kind `combined`, part 둘). 기존 세 kind 그대로. 표시는 Phase 3 §17.9 | V1 후속 2 |
| RD17. `docs/PHASE3_CONTRACT.md:416-417` | options 와 카메라 요약만 | SfmRecord 1.1 의 `focal_diagnostics[]` (진단만) 와 combined 의 options (§13.6 의 "P10-32"). 표시는 Phase 3 §17.9 | V1 후속 2 |
| RD18. `docs/PHASE3_CONTRACT.md:501`, `:522-524` | source 하나, kind 별 group 종류 | combined 의 source `video360`, group 은 part 마다, group 없는 이미지는 거부 (§13.6 의 "P10-32"). 표시는 Phase 3 §17.9 | V1 후속 2 |
| RD19. `docs/PHASE9_CONTRACT.md:1246-1251`, `:1327`, `:1347-1348`, `:2105-2106` (D16), `:1887-1889` (§12.2), `:625`, `:688`, `:2856` (O-8) | 영상 파일이면 `--fps` 명시 (기본 2.0), 비교에 60/6 | §13.6 의 "P10-33" 문단 (③, ⑨, ⑪, ⑫). 표시는 Phase 9 §12.8 | V1 후속 1 |
| RD20. `docs/PHASE9_CONTRACT.md:3058` (§15.1 L2), `:3096` (§15.2 fps 행), `:1185-1187` (§5.8) | 런처 L2 는 영상 파일에 `--fps` | §13.6 의 "P10-33" ⑨ (kind video 영상 파일에는 `--fps` 를 붙이지 않고 fps 입력란을 보이지 않는다, Q18). 표시는 Phase 9 §12.8 | Phase 9 V3 (merge 순서와 무관, Q41; §13.6 단계 PR 표의 1‴) |
| RD21. `docs/PHASE9_CONTRACT.md:588`, `:599-600`, `:622-641`, `:972`, `:1019-1040`, `:1064-1065`, `:1115-1123`, `:1294-1296`, `:1308-1309`, `:1321-1333`, `:1439` | 입력 하나, mapper 는 global, data_factor 는 kind 별 | §13.6 의 "P10-32" 문단 (visual run, 카메라·SfM). 표시는 Phase 9 §12.8 | V1 후속 2 |
| RD22. `docs/PHASE9_CONTRACT.md:1338`, `:2826` (#18), `:132-134` (§1 non-goal, 인용) | Phase 3 함수를 바꾸지 않고 부름 | 그대로 참이다 (개정된 Phase 3 함수를 그대로 부른다). Phase 9 §12.8 이 적는다 | 개정 없음 (인용) |
| RD23. `docs/PHASE9_CONTRACT.md:3094` (§15.2 입력 종류), `:1101-1124` (§5.7) | kind 셋, 시각용 profile | 고치지 않는다: 런처는 combined 를 받지 않고, 시각용 profile 은 P10-35 밖이다. Phase 9 §12.8 이 적는다 | 명시적 비변경 |
| RD24. `minegs/ingest/video/frames.py:12-31`; `minegs/ingest/video/dedup_blur.py:49-74`; `minegs/ingest/video/build.py:62`, `:121-138` (seam, 꼴은 그대로), `:141-196`, `:199-243`, `:374-394`, `:442-449`, `:477-480`; `minegs/ingest/video/models.py:78-113`, `:148`, `:281-322`; `minegs/cli/ingest.py:462-473`, `:543-554`, `:559-562`; `minegs/e2e/models.py:119-131`; `minegs/e2e/phase3.py:108-131`, `:183-200` | fps 필터 추출, blur·dHash 임계값, FrameSetRecord 1.0 | §13.6 의 "P10-33" 문단 (①–⑫ 와 코드) | V1 후속 1 |
| RD25. `minegs/visual/run.py:132-140`, `:281-289`, `:389-432`, `:613-627`; `minegs/cli/visual.py:150-156` (도움말) | blur·hamming 상수, 영상 파일 fps 기본 2.0 | §13.6 의 "P10-33" 문단 (③, ⑨, ⑪, ⑫). 이름 있는 테스트 변경은 §13.6 STOP 표의 S6 행 | V1 후속 1 |
| RD26. `minegs/eval/surface/render.py:506-516`, `:549-555`, `:625`, `:665-670`; `minegs/eval/surface/models.py:57-88`, `:218-239`, `:262-300`, `:353-372`; `minegs/eval/surface/depth.py:281-300`; `docs/ROADMAP.md:1100` | 깊이·표면은 run 의 최종 checkpoint 만 | 키워드 전용 opt-in 저장 step, SurfaceRecord 1.1, DepthManifest 1.1 (§13.6 의 "P10-35" 문단, P10-T136). 기본, 기존 CLI, rederive (`minegs/eval/surface/depth.py:421-470`), ROADMAP 의 거부는 그대로 | M3-a |
| RD27. `minegs/ingest/video/models.py:47-49`, `:145-170`, `:294-309`, `:325-333`; `minegs/ingest/video/build.py:374-484`; `minegs/visual/theta.py:266-326` (새 `minegs/ingest/common/` 모듈로 옮김); `minegs/cli/ingest.py:462-573`, `:599-662`; `minegs/ingest/video/sfm/base.py:38-62`; `minegs/ingest/video/sfm/colmap_incremental.py:11-24`, `:59-79`; `minegs/ingest/video/sfm/run.py:90-226`; `minegs/ingest/video/sfm/models.py:58-95`; `minegs/dataset/from_sfm.py:82`, `:154-168`, `:199-204`, `:321-325`, `:371-379` | 입력 하나, 카메라 하나 | §13.6 의 "P10-32" 문단 (frame set, 카메라·SfM, 초점 진단, dataset) | V1 후속 2 |
| RD28. `minegs/visual/run.py:115`, `:156-169`, `:188-205`, `:219-327`, `:374-386`, `:389-453`, `:456-483`, `:486-515`, `:613-640`, `:651-668`, `:700-712`, `:840-867`; `minegs/cli/visual.py:56-61`, `:78-81`, `:138-177`; `minegs/visual/profiles/__init__.py:28-34`; `minegs/visual/records.py:119-156`, `:388`, `:452-462`; `minegs/visual/trainer_input.py:196-232` | SOURCE 하나 | §13.6 의 "P10-32" 문단 (visual run). 이름 있는 테스트 변경은 §13.6 STOP 표의 S6 행 | V1 후속 2 |
| RD29. `minegs/train/profiles/heavy.yaml:27-29`, `minegs/train/profiles/heavy-base.yaml:23-25`, `minegs/train/profiles/heavy-appearance.yaml:23-25`, `minegs/train/profiles/heavy-depth.yaml:24-26` | `ply_steps` 없음 (PLY 6999·29999 **[ran]**, `steps_argv`) | 네 profile 에 같은 `ply_steps: [15000, 30000]` (§13.6 의 "P10-35", P10-T129). Phase 4 표시 소절 없음 (Q40, §14.3 의 끝 목록) | M1a |
| RD30. `minegs/eval/surface/render.py:87-196`, `:272-280` | ED 렌더러 하나 | 고치지 않는다. 감사는 새 모듈이고 그 이름은 `known_renderer_names` 밖이다 (§13.7) | M3-a |
| RD31. `:1322` (AD-22), `:1594` (TH31); `docs/PHASE7_CONTRACT.md:420-427`, `:815-816`; `docs/PHASE4_CONTRACT.md:219-221`; `docs/ROADMAP.md:493`; `README.md:400`; `docs/ARCHITECTURE.md:375-401` | ED 깊이 전제 | 이 개정에서 고치지 않는다. 깊이 방식 전환 개정이 한꺼번에 고친다 (§13.7 의 끝 목록) | 나중 개정 |
| **2026-12-25 실데이터 개정 2 (P10-36–P10-42). 아래 행의 인용은 base `13d5a63`** | 효력은 PO 가 `claude/contract-realdata-2` 를 merge 한 때부터다. "지금" 열은 "대상" 열의 줄을 base `13d5a63` 에서 읽은 것이다 **[read]** | 규칙은 §13.9 의 결정별 문단과 §13.11 에 있고 이 행들은 가리키기만 한다. 행 번호는 RD32 부터 잇는다. 2026-12-20 구분 행은 RD 를 그 개정의 행이라 했고, 이 행부터 RD 는 두 실데이터 개정의 행이다 (Phase 9 §14 의 R1–R20 과 다른 번호다) | 단계 이름은 §13.9 의 **단계 PR** 표 |
| RD32. `:1572-1573` (TH9, TH10), `:1792-1793` (§6.4), `:4269-4296` (§13.6 의 "TH10"), `:4539-4540` (AC-15), `:4624` (Q5), `:4670` (Q51) | 값과 식, H1 재측정 | 값·식·메시지 그대로. 실제 실행의 값이 0 근처가 되는 까닭과 AC-15 를 돌리는 때는 §13.9 의 P10-36 ⑫ | 이 PR (문장) / V1 후속 2 |
| RD33. `:1801-1804` (§6.4 규칙), `:2213-2215` (§8.2) | TH7–TH10 의 거부만 | 실제 실행의 360 SfM 이 `rig_relation` 의 `unchanged` 를 갖지 않으면 거부가 더해진다: §13.9 의 P10-36 ⑬, P10-T148. `rigs.txt`·`rig_config.json` 을 읽지 않는 것은 그대로 (`sfm.json` 만 더 본다) | V1 후속 2 |
| RD34. `docs/PHASE3_CONTRACT.md:371-372`, `:382`, `:415-418`, `:425-426`, `:634-666` | rig 를 쓰지만 결과를 검사하지 않음. "여러 개면 거부" 가 실제 COLMAP 의 둘째 재구성을 보지 못함 (Phase 9 O-11) | §13.9 의 P10-36 ①–⑭. 표시는 Phase 3 §17.13 | V1 후속 2 |
| RD35. `docs/PHASE9_CONTRACT.md:1019-1026`, `:1039-1040` (§5.4), `:1321-1324` (§6 재개) | video360 의 옵션, mapper 는 global, 비교하는 옵션 | mapper 와 그 옵션은 그대로. 그 뒤의 명령과 재개 비교의 키가 더해진다: §13.9 의 P10-36 ②·⑭. 표시는 Phase 9 §12.10 | V1 후속 2 |
| RD36. `minegs/ingest/video/sfm/colmap_global.py:15-52`; `minegs/ingest/video/sfm/colmap_incremental.py:56-93`; `minegs/ingest/video/sfm/base.py:81-112`; `minegs/ingest/video/sfm/run.py:136-226`; `minegs/ingest/video/sfm/models.py:66-95`; `minegs/ingest/video/rig.py:68-130`; `minegs/tags/tagset.py:329-341`; `minegs/visual/run.py:197-207`; `minegs/cli/ingest.py:666-675` | mapper 뒤에 변환만, 검사 없음, `--dry-run` 이 rig 명령을 보이지 않음 | §13.9 의 P10-36 문단 | V1 후속 2 |
| RD37. `:99` (§1.1 의 Theta 행), `:1565` (TH2), `:1570-1573` (TH7–TH10), `:1070-1091` (AD-9), `:1779-1804` (§6.4), `:2211-2215` (§8.2), `:2240-2248` (§8.4), §13.6 의 Q2 (`:4621`)·Q19 (`:4638`) | Theta 는 스티칭된 파노라마, crop 은 중심 하나. 정합 검사는 렌즈 보정을 묻지 않음 | 새 kind `dual_fisheye` 의 읽기는 §13.9 의 P10-37 ⑧·⑫·⑬, 정합 검사에 더하는 거부는 ⑯. 값과 스티칭 입력의 규칙은 그대로. AD-10·AD-17 과 `image360_set` (`:1346-1364`, `:2426`, `:4043`) 도 그대로 | 이 PR (문장) / P10-37 의 단계 PR, M1b |
| RD38. `docs/PHASE3_CONTRACT.md:359`, `:371-372`, `:382`, `:394`, `:398-399`, `:403-404`, `:433-478`, `:501`, `:522-524`, `:634-666` | kind 셋, 카메라 하나, 중심 하나, mask 는 이미지가 있으면 됨. 정합의 claim 은 렌즈 보정을 묻지 않음 | 새 kind 에서만 §13.9 의 P10-37 문단. §17.10 의 거부는 바이트 그대로. 표시는 Phase 3 §17.13 | P10-37 의 단계 PR |
| RD39. `docs/PHASE9_CONTRACT.md:129-130`, `:3282`; `docs/PHASE4_CONTRACT.md:141`, `:475-481` | 시각용 경로는 스티칭 전 원본을 받지 않음, 런처의 kind 셋, renderer 는 pinhole, `sfm_tracks` 는 관측 이미지에 재투영 | 고치지 않는다. Phase 9 §12.10 이 적는다. Phase 4 는 pinhole crop 을 받으므로 표시가 없다. 이 입력에서 §5.1 의 "관측 이미지" 는 그 관측이 옮겨 간 crop 이다: §13.9 의 P10-37 ⑭ | 명시적 비변경 |
| RD40. `minegs/ingest/video/models.py:50`, `:57`, `:373-402`, `:538-570`; `minegs/ingest/video/build.py:690-736`; `minegs/ingest/common/projection_evidence.py`; `minegs/ingest/video/rig.py`; `minegs/ingest/video/sfm/run.py:136-226`; `minegs/ingest/video/sfm/colmap_incremental.py:8-28`; `minegs/tags/detect.py:185-202`; `minegs/tags/tagset.py:165-182`, `:298-341`, `:424-444`; `minegs/tags/rig360.py`; `minegs/site/records.py:638-683`; `minegs/eval/register/models.py:178-226`, `:293-343`; `minegs/eval/register/run.py:215-222`, `:255`; `minegs/eval/geometry/evaluate.py:169-181`; `minegs/dataset/from_sfm.py:193-204`, `:227-238`, `:562`; `minegs/dataset/golden_gate_sfm.py:64`, `:119`; `minegs/train/supervision/build.py:231-262`; `minegs/train/supervision/depth.py:435-451`; `minegs/cli/ingest.py:468`, `:473`, `:491-505`, `:528-531`; `minegs/cli/eval_cmd.py:243-286`, `:315-373`, `:405-583`, `:923-1020`, `:1023-1100`; `minegs/visual/records.py:121`, `minegs/visual/trainer_input.py:197` (kind 를 지금의 셋으로 묶음) | kind 셋, 모르는 kind 를 `from-sfm` 이 `video` 로 읽음, pinhole 이 아닌 카메라의 왜곡을 버림, 이미지가 없는 마스크만 거부, `intrinsics_source` 는 언제나 기본값 | §13.9 의 P10-37 문단 | P10-37 의 단계 PR |
| RD41. `:4228` (결정 표의 P10-32), `:4298-4358` (P10-32 문단), `:4503` 의 둘째 문장 (P10-T127), `:4517-4519` (P10-T141–P10-T143), `:4521-4522` (P10-T145·P10-T146), `:4571` (단계 표의 V1 후속 2), `:4613` (S10), RD3 의 `combined []`, RD4, RD5, RD6·RD7 의 `combined []`, RD16, RD18, RD21, RD27 의 조합 몫, RD28 | 조합을 V1 후속 2, M3-b, M4 가 구현 | 보류. 규칙과 번호는 남고 어느 PR 도 구현하지 않는다: §13.9 의 P10-38 ①·⑥ | 이 PR (문장) |
| RD42. `docs/PHASE3_CONTRACT.md:998`, `:1018-1038` (§17.9 의 RD16–RD18) | V1 후속 2 가 구현 | RD16·RD18 보류, RD17 은 초점 진단만. 표시는 Phase 3 §17.13 | 이 PR (문장) / V1 후속 2 |
| RD43. `docs/PHASE9_CONTRACT.md:2812-2828` (§12.8 의 RD21) | V1 후속 2 가 구현 | 보류. 표시는 Phase 9 §12.10 | 이 PR (문장) |
| RD44. `:2164`, `:2167` (§7.1), `:1977-2031` (§6.14), `:2088-2127` (§6.17) | `combined` 를 표의 행으로 냄 (RD6, RD7) | 비어 있지 않은 `combined` 는 exit 2: §13.9 의 P10-38 ④, P10-T178, P10-T194 | M3-b / M4 |
| RD45. `:190` (§1.5 M3 행), `:210-211` (권장 순서), `:4572`, `:4576` (§13.6 단계 PR 표), `:4660` (Q41) | M2 는 M3·M4 뒤. M3 와 M3-a 의 선행에 M2 가 없음 | M2 를 M3 앞에 두고, M3-a 는 M2 뒤의 첫 단계 PR 이다: §13.9 의 "P10-39"·"P10-34 의 자리" 문단과 **단계 PR** 표 | 이 PR (문장) |
| RD46. `:101`, `:125`, `:171` (§1), `:189` (§1.5 M2 행), `:758-770` (§2.7), `:4064` (S3), `:4083-4084`, `:4127` (§13.4), `:4021` (P10-9 의 "그 전에는 M2 코드가 없다") | K2 파일 목록을 기다림. 목록 전에는 M2 코드가 없음. S3 대기 | 목록이 왔다 (PO 답 2026-12-26, §13.10). 그래서 M2 를 시작하는 frozen 조건이 채워졌고, §13.4 의 K2 항목은 닫는다. 범위는 P10-9 (a) 점군이다. S3 의 조건은 성립하지 않는다. 감사 문서는 M2 가 이 답으로 쓴다: §13.9 의 "P10-39" 문단, AC-19 | 이 PR (문장) / M2 |
| RD47. `:762-763` (§2.7), `:2162` (§7.1), `:2252` (§8.5), `:2381` (P10-T63), `:4021` (P10-9) | LAS 의 단위는 헤더 증거로만. 단위 없는 LAS 는 exit 2 | 헤더에 단위 기록이 없을 때만 사용자의 `--unit m` 을 받는다. frozen 거부를 약하게 하는 변경이고 (S2) PO 가 승인했다: §13.9 의 "P10-39" 문단의 단위 표 (PO 답 2026-12-26). 단위를 WKT 로만 적은 LAS 는 받지 않는다 (Q89) | M2 |
| RD48. `:774-775` (§2.7), `:4024` (P10-12), `:4126` (§13.4); `pyproject.toml:33-65`; `.github/workflows/ci.yml:32`, `:561`; `docs/PHASE8_CONTRACT.md:612` | A7 이 LAS 를 보일 때까지 `k2` extra 를 더하지 않음. laspy dry-run 미실행 | 조건이 채워졌고 dry-run 을 돌렸다. M2 가 extra 와 CI 설치 줄을 더한다: §13.9 의 "P10-39" 문단 (Q69). Phase 8 의 표시 소절은 M2 가 넣는다 | M2 |
| RD49. `:1697-1698`, `:1725-1736` (§6.1), `:1843-1846` (§6.7), `:1936-1944` (§6.11), `:1954-1960` (§6.12), `:2163` (§7.1) | K2 의 picked 결속 자리 미정. 정합 레코드는 `T` 만 적음. A7 에 달린 필드는 미정. 핀 순서에 K2 단계 없음 | `artifacts.tags.picked`, `unit_evidence` 의 값, A7 에 달린 필드, TLS_GLOBAL 로 옮긴 점군, 핀 순서의 K2 단계, `--tags` 를 두지 않음: §13.9 의 "P10-39" 문단과 필드 목록 (Q70) | M2 |
| RD50. `minegs/site/load.py:60`, `:83`, `:428`, `:433-434`, `:526`, `:751`, `:798-802` | SiteRecord 1.0 만 읽음. K2 핀은 M2 전까지 거부 | SiteRecord 1.1, 1.0 도 읽음: §13.9 의 "레코드 버전". 이름 있는 변경은 같은 절의 **이름 있는 테스트 변경** 목록 | M2 |
| RD51. `:2459`, `:2513-2516` (G1-M2), `:2521-2522` (G1-M3 장면) | G1-M2 는 A7·P10-9 뒤에만 쓴다. M3 의 K2 레코드는 M2 코드 없이 만든다 | M2 가 G1-M2 의 LAS 부분을 쓴다. 허용치는 그대로다. PLY 부분은 쓰지 않는다. PLY 점군에는 단위를 적을 자리가 없어 언제나 거부되기 때문이다 (P10-T63). M3-b 의 장면은 M2 의 명령으로 K2 레코드를 만들 수 있다 | M2 / M3-b |
| RD52. `minegs/core/publish.py:236`, `:261`; `minegs/core/pointcloud.py:155-195`; `minegs/core/centerline.py:107-136`; `minegs/eval/sections/sections.py:88` | 구성 파일은 메모리의 bytes. PLY 쓰기와 centerline 투영은 점군 전체를 메모리에 둠 | 큰 파일을 조각으로 쓰는 길을 더한다 (M2). centerline 투영을 나눠 한다 (M3-a). `write_ply` 와 `read_ply` 는 고치지 않는다: §13.9 의 "P10-39" 문단의 나눠 읽기 | M2 / M3-a |
| RD53. `:4437-4440` (§13.6 P10-34 의 순서), `:4645` (Q26), `:4715-4721` (§13.7) | 감사는 M3 의 첫 PR. 표면 지표는 전체 값 | M2 뒤의 첫 단계 PR 이고, 감사의 지표를 부분별로도 낸다. Q26 (a) 는 그대로다: §13.9 의 "P10-34 의 자리"·"P10-41" 문단 | M3-a |
| RD54. `docs/PHASE4_CONTRACT.md:308-309` (AD-3 규칙 7), `:451` (§4), `:485` (§5.2), `:545` (§7) | TLS depth 는 image-only dataset 에 붙일 수 없다 | `tls_projection` 의 거부는 그대로 두고 `scanner_assisted` 하나를 예외로 둔다: §13.11. 표시는 Phase 4 §14.6 | M3-s |
| RD55. `:1183-1185` (AD-15), `:2178` (§7.2), `:2266` (§8.6), `:2393` (P10-T75) | 누수의 예에 스캔이 없음. reference 와 센서 기하가 같은 파일이면 exit 2 | 평가 기준과 같은 스캔으로 감독하면 exit 3 을 더한다. P10-T75 의 exit 2 는 그대로다: §13.11 의 "같은 스캔인가" | M3-s / M3-b |
| RD56. `:1579` (TH16), `:1583` (TH20), `:4049` (P10-29) | K2 의 정합 gate 는 TH20 | 값과 gate 는 그대로다. 감독에 쓰는 K2 에만 TH16 의 두 값을 더 본다: §13.11 의 "감독 스캔의 자격" (Q74) | M3-s |
| RD57. `:4461-4466` (P10-35 의 같은 profile), `:4653` (Q34), `:4513` (P10-T137) | 모든 센서가 `heavy-base` 하나 | 센서 행의 규칙은 그대로다. 스캐너 보조 행은 따로 둔 목록에서 `heavy-depth` 하나를 쓴다: §13.11 의 "비교 표의 자리" (Q72) | M3-b / M4 |
| RD58. `:1244-1246` (AD-18), `:1586` (TH23), `:1593-1594` (TH30, TH31), `:1997-2019` (§6.14), `:2103-2117` (§6.17), `:1681-1700` (§6.1) | 센서 행과 조합 행만 | 목록 `scanner_assisted []`. 이 행은 공통 영역과 공통 마스크를 정하지 않는다: §13.11 의 "비교 표의 자리" (Q72, Q78) | M2 (구조) / M3-b / M4 |
| RD59. `:1859-1870` (§6.8), `:2158` (§7.1 의 `site reference-cloud`) | ReferenceCloudRecord 에 E57 의 sha256 이 없음. `--no-hash` staging 은 거부 | 고치지 않는다. 뿌리 파일은 핀한 데이터셋 manifest 에서 읽는다 (§13.11). `--no-hash` 거부에 P10-40 이 기대므로 M1b 는 이 거부를 frozen 대로 구현한다 | 명시적 비변경 (M1b) |
| RD60. `:4724-4725` (§13.7 의 명령), `:4720` | 기준은 TLS_GLOBAL 이기만 하면 됨 | M3-a 부터 기준 PLY 를 만든 레코드가 같은 디렉터리에 있어야 한다: §13.9 의 "P10-39" 문단의 축척 진단, P10-T165. 스캐너 보조 run 이면 그 레코드로 같은 스캔을 거부한다: §13.11 의 "언제 보는가" | M3-a / M3-s |
| RD61. `minegs/train/supervision/depth.py:82-90`, `:125-152`, `:257-276`, `:345-370`, `:539-571`; `minegs/train/supervision/build.py:356-493`; `minegs/cli/dataset.py:526-568`; `minegs/eval/surface/models.py:57-88`; `minegs/eval/surface/depth.py:395-417`; `minegs/eval/geometry/evaluate.py:98-151`; `minegs/eval/compare/runs.py:368-375`; `minegs/e2e/runner.py:117-118` | 깊이 감독의 출처 둘. 표면과 평가 명령은 감독을 모름 | 새 출처와 `scanner` 블록, 함께 쓰는 투영 함수, 표면의 이름표, 기존 평가 명령의 거부, 새 모듈 (스캔의 정체): §13.11. builder 와 검증기의 `tls_projection` 거부 두 곳은 바이트 그대로다 | M3-s |
| RD62. `:1239-1246` (AD-18), `:1591` (TH28), `:2013-2021` (§6.14), `:4467-4468` (§13.6 의 `by_step`), `:2164` (§7.1) | 단면과 표면 편차는 영역마다 값 하나 | 값과 영역은 그대로 두고 부분별 값을 함께 낸다. 전체 값만 내지 않는다: §13.9 의 "P10-41" 문단 | M3-a / M3-b |
| RD63. `:1646-1736` (§6.1 과 핀 순서), `:2164` (§7.1), `:4477-4478` (`site surfaces`) | 어두운 영역을 적을 자리가 없음 | 새 명령 `site dark-masks DATASET_DIR --reference REF_DIR --out-root DIR`, 핀 `dark_masks`, 표면의 `scene_depth`, 비교 표의 값과 그 거부: §13.9 의 "P10-41" 문단 (PO 답 2026-12-26) | M2 (구조) / M3-b |
| RD64. `:2538-2539` (G1-M3 S_noise), `:1591` (TH28) | 표면 accuracy p50 6.7 ± 1.0 mm, 점 수 한도 2,000,000 | 두 값 모두 고치지 않는다. 장면을 고르는 조건은 §13.9 의 "P10-41" 문단 | M3-b |
| RD65. `:4019` (P10-7), `:4044` (P10-24); `docs/PHASE4_CONTRACT.md:377-382`; `docs/ARCHITECTURE.md:266` | 지표의 색 보정, 검사 사진의 색 공간 변환, 이미지별 색 모형. 조명 변동은 backend 가 처리 | 고치지 않는다. 사진 밝기 전처리는 보류다: §13.9 의 "P10-42" 문단 | 명시적 비변경 |
| RD66. `:2307-2443` (§9), `:4493-4526` (§13.6 의 계획한 테스트) | P10-T147, Phase 3 T55, Phase 9 V-T75 까지 | 새 번호는 §13.9 의 "추가 negative test (planned)" 표 | 이 PR (정의) / 각 단계 PR (테스트) |
| RD67. `:2616-2692` (§10.4), `:4528-4542` (§13.6 의 추가 ACCEPTANCE 항목) | AC-16 까지. AC-13 은 조합도 학습 | AC-17–AC-21 과 AC-13·AC-15 의 읽기는 §13.9 의 "추가 ACCEPTANCE 항목" | 이 PR (정의) / V1 후속 2·P10-37 의 단계 PR·M2·M3-s·M3-b·M6 (ACCEPTANCE 문서) |
| RD68. `:4059-4069` (§13.3), `:4601-4613` (§13.6 의 STOP) | S0–S10 | 상태가 바뀐 행과 새 S11–S13 은 §13.9 의 "STOP (2026-12-25 추가)" 표 | 이 PR |
| RD69. `:4547-4557` (§13.6 의 레코드 버전), `:4636` (Q17) | FrameSetRecord 1.2 = P10-32, 1.3 = M5; VisualRunRecord 1.1 = P10-32 | 1.2 는 초점 진단, 1.3 은 P10-37, M5 는 그 다음 번호. 번호를 merge 순서대로 올리는 규칙은 그대로: §13.9 의 "레코드 버전" 표 | 이 PR (문장) / 각 단계 PR |
| RD70. `:4584-4599` (§13.6 의 비용) | GPU 학습 run 4 개, 조합의 SfM 과 렌더 | 센서 run 3 개, 스캐너 보조 행마다 하나 더: §13.9 의 "비용과 실행 자리" | 이 PR (문장) |
| RD71. `:3798`, `:3801-3802`, `:4194-4195`, `:4227`, `:4237`, `:4244`, `:4249`, `:4260`, `:4267`, `:4396`, `:4437`, `:4464`, `:4532`, `:4537`, `:4592`, `:4608-4609`, `:4615-4616`, `:4620-4621`, `:4623-4624`, `:4637-4643`, `:4646`, `:4653`, `:4656`, `:4664-4665`, `:4669`, `:4709-4710`, `:4779`, `:4970`; `docs/ARCHITECTURE.md:557-558`; `docs/PHASE10_ACCEPTANCE.md:51`, `:73`, `:82`; `minegs/tags/idlist.py:10-11`, `:36-38` | 아직 하지 않은 다음 촬영을 "3차" ("3rd capture") 라고 부름 | 4차로 읽는다. 실제 3차 촬영은 2026-12-21 에 끝났고 태그는 tagStandard41h12 였다: §13.9 의 "촬영 번호". 계약과 ARCHITECTURE 의 글은 고치지 않는다. ACCEPTANCE 에는 읽는 법 한 문단을 더한다. `idlist.py` 의 거부 메시지와 docstring 은 V1 후속 2 가 "2차와 3차는 tagStandard41h12, 4차부터 tag36h11" 로 고친다. exit code 와 거부는 그대로다 | 이 PR (문장) / V1 후속 2 (메시지) |

### 14.2 이 PR 이 다른 문서에 넣는 곳

M0 PR 이 이 문서 밖에서 바꾸는 곳은 둘이다 (지시서 §3, §10). 둘 다 줄을 더하기만 하고, 지우거나 고치는 줄은 없다. 넣는
문장은 그 파일에 있고 여기 다시 적지 않는다.

| 파일 | 자리 (base `441b2f0`) | 줄 수 | 내용 |
|---|---|---|---|
| `docs/ARCHITECTURE.md` §14 | 534 행 (2026-12-16 Phase 9 항목의 끝) 뒤, 535 행 "보류 — GLUEMAP" 앞 | 19 | Phase 10 계약 freeze (M0) 항목 하나. 링크는 이 문서다 |
| `docs/ROADMAP.md` 상태 표 | 35 행 (Phase 9 행) 뒤 | 1 | Phase 10 상태 행 하나 (계약 frozen (M0), NOT IMPLEMENTED). 링크는 이 문서다 |

그래서 이 branch 와 이 PR 의 merge 뒤 main 에서는 ARCHITECTURE 535 행과 ROADMAP 36 행부터 줄이 밀린다. 이 문서는 그
뒤의 줄도 base 번호로 인용한다 (머리말 인용 규칙).

### 14.3 개정 표시 소절

지시서 §2 는 기존 계약을 바꿀 때 해당 계약의 구현 기록 절에 개정 표시 소절을 넣으라고 한다 (Phase 9 #21 선례). 지시서
§10 은 M0 의 변경을 이 문서, ARCHITECTURE §14 항목 하나, ROADMAP 상태 행 하나로 한정한다. 그래서 이 M0 PR 은 표시 소절을
넣지 않고, 각 개정을 구현하는 PR (Phase 10 단계 PR, 또는 P10-14 의 `claude/phase3-crop-rig`) 이 아래 자리에 넣는다
(**PO 확인**, §13.5 1). P10-14 가 닫는 Phase 9 #13·O-6 의 표시도 그래서 `claude/phase3-crop-rig` 가 넣는다. 개정의
효력은 PO 가 이 PR 을 merge 한 때부터이고, 표시 소절은 그 사실과 바뀐 계약 줄, §14.1 의 해당 행을 적는다. 각 PR 은 넣은
소절을 §12.7 에 적는다.

| 대상 | 표시 소절의 자리 | 적는 개정 (§14.1) | 넣는 PR |
|---|---|---|---|
| Phase 3 (`docs/PHASE3_CONTRACT.md`) | §17 구현 기록, §17.7 (`:947`) 뒤의 새 소절 | P10-14 crop 이름·rig (`:371-372`) | `claude/phase3-crop-rig` |
| Phase 3 | 같은 §17 의 새 소절 | P10-19 register CSV frame 열 거부 (§7, `:461-478`) | M1a |
| Phase 3 | 같은 §17 의 새 소절 | `image360_set` 과 source video360 (`:394`, `:319`) | M5 |
| Phase 4 (`docs/PHASE4_CONTRACT.md`) | §14 구현 기록 (`:618`) 의 새 소절 | `*_cc` 이름 메모 (`:133-134`), Q9 app_opt 행 메모 (`:143-144`) | M4 |
| Phase 8 (`docs/PHASE8_CONTRACT.md`) | §12 구현 기록, §12.8 (`:1421`) 뒤의 새 소절 | CI core job 의 `tags` extra (`:612`) | M1a |
| Phase 9 (`docs/PHASE9_CONTRACT.md`) | §12 구현 기록 (`:1818`) 의 새 소절 | #13 (`:1892`) 과 O-6 (`:1925`) 이 P10-14 (b) 로 닫힘 | `claude/phase3-crop-rig` |
| Phase 9 | 같은 §12 의 새 소절 | §15.1 허용 목록 L7–L17 (`:2119-2150`), §15.2 입력 검증 (`:2151-2180`), §5.8 범위 (`:1226`), §5.2 guard 대상 (`:927-945`), §6 `minegs gui --site` (`:1302`) | M5 |
| `docs/ARCHITECTURE.md:105-119` (계약이 아님, 구현 기록 절 없음) | ARCHITECTURE §14 의 새 항목 | metric 센서 cloud (K2) 의 측정 SE3 문 (MetricRegistrationRecord) | M2 (P10-9 뒤) |
| **2026-12-20 실데이터 개정 (P10-31–P10-35). 아래 행의 인용은 base `aff7e5f`** | 아래 두 소절은 개정 PR 이 넣는다 (이유는 §14.4) | §14.1 의 2026-12-20 행 번호 | 구현 사실은 단계 PR 이 그 계약의 구현 기록에 적는다 |
| Phase 3 (`docs/PHASE3_CONTRACT.md`) | §17 구현 기록, §17.8 뒤의 새 §17.9 (파일 끝 `:992` 뒤) | RD15–RD18 (P10-33, P10-32) | `claude/contract-realdata` (이 PR) |
| Phase 9 (`docs/PHASE9_CONTRACT.md`) | §12 구현 기록, §12.7 뒤의 새 §12.8 (빈 `:2783` 뒤, §13 `:2784` 앞) | RD19–RD23 (P10-33, P10-32, 런처 줄, 인용, 명시적 비변경) | `claude/contract-realdata` (이 PR) |
| **2026-12-25 실데이터 개정 2 (P10-36–P10-42). 아래 행의 인용은 base `13d5a63`** | 아래 세 소절은 개정 PR 이 넣는다 (이유는 §14.5) | §14.1 의 2026-12-25 행 번호 | 구현 사실은 단계 PR 이 그 계약의 구현 기록에 적는다 |
| Phase 3 (`docs/PHASE3_CONTRACT.md`) | §17 구현 기록, §17.12 뒤의 새 §17.13 (파일 끝 `:1303` 뒤) | RD34, RD38, RD42 (P10-36, P10-37, P10-38) | `claude/contract-realdata-2` (이 PR) |
| Phase 4 (`docs/PHASE4_CONTRACT.md`) | §14 구현 기록, §14.5 뒤의 새 §14.6 (파일 끝 `:754` 뒤) | RD54 (P10-40) | `claude/contract-realdata-2` (이 PR) |
| Phase 9 (`docs/PHASE9_CONTRACT.md`) | §12 구현 기록, §12.9 뒤의 새 §12.10 (빈 `:2971` 뒤, §13 `:2972` 앞) | RD35, RD39, RD43 (P10-36, P10-37 의 명시적 비변경, P10-38) | `claude/contract-realdata-2` (이 PR) |

표시 소절이 없는 §14.1 행.
* 코드·테스트·설정 행 (`minegs/…`, `tests/…`, `pyproject.toml`, `.github/workflows/ci.yml`) 은 계약 문장이 아니다. 그
  단계 PR 이 §12 에 적는다. `ci.yml` 의 계약 문장 쪽은 위 Phase 8 행이다.
* 개정하지 않는 행: `docs/ARCHITECTURE.md:459` 와 `docs/PHASE3_CONTRACT.md:226-228` (ARCHITECTURE §14 항목에 적음),
  `minegs/e2e/models.py:119` 와 Phase 9 §15.2 의 kind 행 (명시적 비변경), `docs/PHASE2_CONTRACT.md:118-121`·`:168-178` 과
  `docs/PHASE7_CONTRACT.md:884-887` (인용), `docs/PHASE8_CONTRACT.md:413-418` (`minegs/viz/wording.py` 16–20 행 그대로).
* `docs/ROADMAP.md:168-170` 은 계약이 아니다. 이 M0 PR 이 이 문서 (§2.2 #4 와 그 결정, AD-7) 와 ROADMAP 의 Phase 10
  행에 이미 적었다 (§14.1).

표시 소절이 없는 2026-12-20 행.
* RD1–RD14 는 이 문서의 절이다. 읽기와 정의는 §13.6·§13.7 에 있고 다른 계약의 표시 소절은 없다.
* RD24–RD30 은 코드 행이다. 그 단계 PR 이 구현 기록 (이 문서의 §12, Phase 3 §17, Phase 9 §12) 에 적는다. RD26 의
  `docs/ROADMAP.md:1100` 은 계약이 아니고, 그 거부 행은 그대로 참이라 고치지 않는다 **[read]**.
* RD29 에는 Phase 4 의 표시 소절이 없다. AD-6 (`docs/PHASE4_CONTRACT.md:358-375`) 은 `ply_steps` 를 정하지 않고 "네
  profile 은 `requests.{appearance_embedding, depth_loss}` 만 다르다" 는 그대로 참이다 **[read]** (기본값, PO 확인 Q40).
* RD31 은 나중 개정이다. 깊이 방식을 바꾸기로 정하면 그 개정이 Phase 7 §12.6 뒤 (`docs/PHASE7_CONTRACT.md:3178` 앞) 와
  Phase 4 §14.5 뒤 (파일 끝 `docs/PHASE4_CONTRACT.md:754`) 에 표시한다 (§13.7; 기본값, PO 확인 Q31).
* 행이 아닌 `docs/ARCHITECTURE.md:250-264` (§6.2, 영상·360 입력) 는 계약이 아니다. ARCHITECTURE §14 의 2026-12-20
  항목이 적고 그 줄은 고치지 않는다. 같은 파일의 §11 (`:375-401`) 은 RD31 의 행이고 위 RD31 항목을 따른다.

표시 소절이 없는 2026-12-25 행.
* 이 문서의 절: RD32, RD33, RD37, RD41, RD44, RD45–RD47, RD49, RD51, RD53, RD55–RD60, RD62–RD64, RD66–RD71. 읽기와
  정의는 §13.9 와 §13.11 에 있고 다른 계약의 표시 소절은 없다.
* 코드 행: RD36, RD40, RD50, RD52, RD61, 그리고 RD71 의 `minegs/tags/idlist.py` 몫. 그 단계 PR 이 구현 기록 (이 문서의
  §12, Phase 3 §17, Phase 4 §14, Phase 9 §12) 에 적는다.
* RD48 의 Phase 8 문장 (`docs/PHASE8_CONTRACT.md:612`) 은 CI 설치 줄이 실제로 바뀌는 M2 가 Phase 8 §12 에 표시한다. M1a
  의 Phase 8 §12.9 와 같은 방식이다. `docs/ARCHITECTURE.md:105-119` 의 표시도 위 표의 행대로 M2 의 몫이다.
* 고치지 않는 행: RD65, RD39 의 Phase 4 줄 (`docs/PHASE4_CONTRACT.md:141`), RD59.

### 14.4 실데이터 개정 PR 이 넣는 곳

2026-12-20 실데이터 개정 PR (`claude/contract-realdata`, 문서만) 이 바꾸는 곳이다. 모두 base `aff7e5f` 의 어느 줄
**뒤**에 줄을 더하기만 하고, 지우거나 고치는 줄은 없다 (`git diff -U0 aff7e5f -- docs` 의 hunk 가 모두 `-N,0` 이다)
**[ran]**. 줄 수는 그 뒤 줄이 이 branch 에서 밀리는 수다. 넣은 문장은 그 자리에 있고 여기 다시 적지 않는다.

| 파일 | 자리 (base `aff7e5f`) | 줄 수 | 내용 |
|---|---|---|---|
| 이 문서 §12.7 | 표의 끝 `:2934` 뒤, 빈 `:2935` 앞 | 2 | 행 둘: Phase 3 §17.9, Phase 9 §12.8 |
| 이 문서 §12.7 | 끝의 빈 `:2939` 뒤, "## 13." `:2940` 앞 | 5 | 문단 하나와 빈 줄: Phase 9 §12.8 이 미는 줄, 이 PR 이 표시 소절을 넣는다는 것 |
| 이 문서 §13 | §13.5 끝 `:3141` 뒤, "## 14." `:3142` 앞 | 575 | 새 §13.6 "실데이터 결정 P10-31–P10-35 (PO 2026-12-20)" 과 새 §13.7 "P10-34 깊이 감사 설계" |
| 이 문서 §14.1 | 표의 끝 `:3183` 뒤 | 32 | 날짜 구분 행과 RD1–RD31 |
| 이 문서 §14.3 | 표의 끝 `:3216` 뒤 | 3 | 날짜 구분 행과 Phase 3·Phase 9 의 행 |
| 이 문서 §14.3 | 끝의 빈 `:3226` 뒤, "## 15." `:3227` 앞 | 77 | 목록 "표시 소절이 없는 2026-12-20 행" 과 이 §14.4 |
| `docs/PHASE3_CONTRACT.md` | 파일 끝 `:992` 뒤 | 46 | §17.9 (RD15–RD18 의 표시) |
| `docs/PHASE9_CONTRACT.md` | §12.7 끝의 빈 `:2783` 뒤, "## 13." `:2784` 앞 | 53 | §12.8 (RD19–RD23 의 표시) |
| `docs/ARCHITECTURE.md` | §14, `:553` (2026-12-17 Phase 10 항목의 끝) 뒤, `:554` "보류 — GLUEMAP" 앞 | 18 | 항목 하나 |

그래서 이 branch 와 이 PR 의 merge 뒤 main 에서는 이 문서의 base `:2935` 부터 2 줄, `:2940` 부터 7 줄, `:3142` 부터
582 줄, `:3184` 부터 614 줄, `:3217` 부터 617 줄, `:3227` (§15) 부터 694 줄이 밀린다 (§15 는 이 branch 의 3921 행).
Phase 9 는 `docs/PHASE9_CONTRACT.md:2784` 부터 53 줄, ARCHITECTURE 는 `docs/ARCHITECTURE.md:554` 부터 18 줄 밀리고,
Phase 3 은 밀리는 줄이 없다 **[ran]**. 2026-12-20 의 글 (§13.6, §13.7, §14 의 2026-12-20 행, 이 §14.4, Phase 3 §17.9,
Phase 9 §12.8) 은 그 뒤의 줄도 base `aff7e5f` 번호로 인용한다 (`git show aff7e5f:<path>` 로 읽는다). 머리말 인용 규칙의
base `441b2f0` 는 그 앞의 글에만 쓴다.

**표시 소절을 이 PR 이 넣는 이유** (기본값, PO 확인 Q16). 지시서 (2026-12-20, 저장소 파일 아님) §2 는 기존 계약을 바꿀 때
해당 계약의 구현 기록 절에 개정 표시 소절을 넣으라고 하고, 그 판 §10 메시지 2 는 이 PR 을 "문서만" 으로 정할 뿐 바꿀 파일을
한정하지 않는다 **[read]**. §13.5 1 (`:3107-3112`) 과 §14.3 머리말 (`:3200-3205`) 의 "단계 PR 이 넣는다" 는 M0 PR 의
변경을 세 파일로 한정한 M0 지시서에 묶인 읽기였다 **[read]**. Phase 9 C0 는 표시 소절을 같은 PR 에 넣었다 (`docs/PHASE9_CONTRACT.md:6`)
**[read]**. 그래서 결정 문구와 바뀐 계약 줄을 적는 Phase 3 §17.9 와 Phase 9 §12.8 은 이 PR 이 넣고, 구현 사실은 V1 후속
1·2 와 V3 이 그 계약의 구현 기록에 적는다. PO 가 Q16 에 (b) 로 답하면 이 PR 은 두 소절을 빼고 V1 후속 1·2 가 넣는다.

**이 PR 이 표시 소절을 넣지 않는 곳.** Phase 4 (RD29 는 AD-6 이 정한 값이 아님, Q40; RD31 은 나중 개정, Q31), Phase 7
(RD31, Q31), Phase 8 (이 개정이 바꾸는 문장이 없음). `docs/ROADMAP.md` 는 고치지 않는다: Phase 10 행의 "계약 frozen (M0),
NOT IMPLEMENTED" 는 그대로 참이다 (`docs/ROADMAP.md:36`) **[read]** (기본값, PO 확인 Q42). README 와 `docs/GATES.md` 도
그대로다 **[ran]**.

**임계값.** 이 개정은 §5 의 TH 값을 하나도 바꾸지 않으므로 `thresholds_id` 는 `phase10-m0` 그대로다 (`:1549-1551`,
site.yaml 의 Literal `:1652`) **[read]**. 이 개정이 더하는 수 (P10-33 의 Δ 0.5 s, P10-35 의 steps 15000·30000, §13.7 의
CPU 기대값과 GPU 자기 검사 한계) 는 TH 행이 아니라 PO 상수이거나 G1·H-depth 의 시험 기대값이다. PO 가 Q48 (b)·Q50 (b) 로 고르는
수도 그렇다. 모두 3차 촬영 자료 전에 고정하고 현장 자료를 본 뒤 바꾸지 않는다 (지시서 (2026-12-20, 저장소 파일 아님) §2; PO 문구 "현장 자료를 보고 임계값을
바꾸지 않는다"). TH10 의 식 (기본값, PO 확인 Q3) 은 TH10 의 합성 근거를 낸 C0 감사 A3 의 probe `analyze` 의 식 (parent
마다 첫 등록 crop 에 대한 최대 각) 이라 값의 뜻을 바꾸지 않는다 **[read]**.

**대안** (기본값, PO 확인 Q44). 이 소절 대신 §14.2 표에 날짜 구분 행을 더할 수도 있다. §14.2 머리말 (`:3187-3188`) 이
"M0 PR 이 이 문서 밖에서 바꾸는 곳은 둘이다" **[read]** 라서 거기 행을 더하면 그 문장과 어긋나 보이므로, 새 §14.4 를 기본으로 한다.

**근거 probe (2026-12-20).** frozen §15 에 덧붙이지 않고 여기 둔다. 꼴은 §15 와 같다 (이름 — 잰 것 — 환경). probe 는
저장소 밖 scratch 에서 돌렸고 commit 하지 않으며, 장면과 파일은 모두 합성이다. C0 감사 A3 의 `analyze` 는 §15 에 있다.
* `family_layout` — libapriltag 의 family 배치 (tag36h11 은 PNG 10 칸·검은 사각 8 칸, tagStandard41h12 는 9·5 칸) 와
  A4 폭 210 mm 의 검은 변 (흰 여백 1 칸이면 168.0 mm, 2 칸이면 140.0 mm) — pupil-apriltags 1.0.4.post11.
* `rig_drift` — crop-rig probe 의 COLMAP 4.0.4 CPU 합성 모델 둘 (파노라마 12 × crop 8 × 1200 px, Phase 9 §5.4 설정) 에서
  설정한 cam_from_rig 와 모델의 각 차 (0.04–0.26°) — numpy 2.4.6.
* `th10_parent` — 같은 두 모델의 parent 안 쌍별 최대 회전 각 (12 parent, 0.259°·0.249°; Q3 (a) 의 식은 정의상 이 값
  이하) — base `aff7e5f` 와 같은 트리의 minegs `CropView`.
* `probe_qt` — ffmpeg 6.1.1 로 쓴 합성 MOV 의 QuickTime mdta key (35 mm 환산 26) 를 ffprobe 가 format tag 로 보이고, 뽑은
  PNG 에는 EXIF 가 없음 — ffmpeg·ffprobe 6.1.1.
* `probe_select` (A·B·C) — 합성 clip 에서 2 fps 추출의 0.5 s 창당 후보 (최대 1), passthrough 디코드의 창당 후보와 빈 창,
  timestamp 구멍, pipe 와 PNG 의 픽셀 일치, 프레임당 채점 시간 (1080p 64 ms, 4K 333 ms) — ffmpeg 6.1.1, CPU 4 개
  컨테이너, minegs `dedup_blur`.
* `ed_vs_median`, `oblique` — gsplat 1.5.3 규칙을 따른 numpy 합성기의 ED 와 중앙 깊이 (§13.7 의 장면 표) — numpy 2.4.6.
* `steps_argv` — builtin profile 마다 `GsplatBackend.build_command` 의 argv 와 upstream 저장 규칙이 내는 ckpt·PLY step
  (heavy 계열 PLY 6999·29999) — base `aff7e5f` 와 같은 트리의 minegs.
* 소스 읽기 (실행 아님): pin 된 gsplat 1.5.3 wheel (§13.7), COLMAP 4.0.0 소스 (`colmap:` 접두사), COLMAP 4.0.4 소스
  (`CMakeLists.txt` 의 판 문자열 4.0.4).

### 14.5 2026-12-25 개정 PR 이 넣는 곳

2026-12-25 개정 PR (`claude/contract-realdata-2`, 문서만) 이 바꾸는 곳이다. 계약 문서에는 base `13d5a63` 의 어느 줄
**뒤**에 줄을 더하기만 하고, 지우거나 고치는 줄은 없다 (`git diff -U0 13d5a63 -- docs` 의 hunk 가 `docs/ROADMAP.md`
하나를 빼고 모두 `-N,0` 이다) **[ran]**. 넣은 문장은 그 자리에 있고 여기 다시 적지 않는다.

| 파일 | 자리 (base `13d5a63`) | 줄 수 | 내용 |
|---|---|---|---|
| 이 문서 §12.6 | `:3931` 뒤, "### 12.7" 앞 | 6 | 문단 하나: PQ 의 답은 §13.10, 보류와 M2 의 순서는 §13.9 |
| 이 문서 §12.7 | 표의 끝 `:3945` 뒤 | 3 | 행 셋: Phase 3 §17.13, Phase 4 §14.6, Phase 9 §12.10 |
| 이 문서 §12.7 | `:3976` 뒤, "## 13." 앞 | 8 | 문단 하나: 이 PR 의 줄 밀림 |
| 이 문서 §13 | §13.8 끝 `:4798` 뒤, "## 14." 앞 | 1800 | 새 §13.9 "실데이터 결정 P10-36–P10-42 (PO 2026-12-25)", §13.10 "PO 확인 답: #41·#42 의 PQ (2026-12-25) 와 이 개정의 질문 (2026-12-26)", §13.11 "P10-40 스캐너 보조 깊이 감독 설계" |
| 이 문서 §14.1 | 표의 끝 `:4872` 뒤 | 41 | 날짜 구분 행과 RD32–RD71 |
| 이 문서 §14.3 | 표의 끝 `:4908` 뒤 | 4 | 날짜 구분 행과 Phase 3·Phase 4·Phase 9 의 행 |
| 이 문서 §14.3 | `:4929` 뒤, "### 14.4" 앞 | 9 | 목록 "표시 소절이 없는 2026-12-25 행" |
| 이 문서 §14.4 뒤 | `:4995` 뒤, "## 15." 앞 | 142 | 이 §14.5 |
| `docs/PHASE3_CONTRACT.md` | 파일 끝 `:1303` 뒤 | 62 | §17.13 (RD34, RD38, RD42 의 표시) |
| `docs/PHASE4_CONTRACT.md` | 파일 끝 `:754` 뒤 | 30 | §14.6 (RD54 의 표시) |
| `docs/PHASE9_CONTRACT.md` | §12.9 끝의 빈 `:2971` 뒤, "## 13." 앞 | 42 | §12.10 (RD35, RD39, RD43 의 표시) |
| `docs/ARCHITECTURE.md` | §14, `:571` (2026-12-20 항목의 끝) 뒤, "보류 — GLUEMAP" 앞 | 22 | 항목 하나 |
| `docs/PHASE10_ACCEPTANCE.md` | 머리말 끝 `:21` 뒤, "## 0. 환경" 앞 | 5 | 문단 하나: "3차" 를 4차 촬영으로 읽는 법 |
| `docs/ROADMAP.md` | Phase 10 행 `:36` | 0 (한 줄을 고침) | "다음 순서" 와 "M2 (K2)" 두 구절 |

그래서 이 PR 의 merge 뒤에는 이 문서의 base `:3932` 부터 6 줄, `:3946` 부터 9 줄, `:3977` (§13) 부터 17 줄, `:4799`
(§14) 부터 1817 줄, `:4873` 부터 1858 줄, `:4909` 부터 1862 줄, `:4930` (§14.4) 부터 1871 줄, `:4996` (§15) 부터 2013
줄이 밀린다. §15 는 7009 행이 된다. Phase 9 는 `docs/PHASE9_CONTRACT.md:2972` 부터 42 줄, ARCHITECTURE 는
`docs/ARCHITECTURE.md:572` 부터 22 줄, ACCEPTANCE 는 `docs/PHASE10_ACCEPTANCE.md:22` 부터 5 줄 밀린다. Phase 3, Phase 4,
ROADMAP 은 밀리는 줄이 없다 **[ran]**.

**표시 소절을 이 PR 이 넣는 이유.** §14.4 와 같다. 표시 소절은 결정 문구와 바뀐 계약 줄을 적으므로, 문서만 고치는 개정
PR 이 넣는다 (Q16 의 답). 구현 사실은 단계 PR 이 그 계약의 구현 기록에 적는다.

**이 PR 이 표시 소절을 넣지 않는 곳.**
* Phase 5 는 명시적 비변경이다. chunk 학습은 전체 데이터셋에서 검증한 깊이 artifact 를 바이트 그대로 받아 Phase 4 와
  같은 검증기로 다시 본다 (`docs/PHASE5_CONTRACT.md:123-127`) **[read]**. 스캐너 보조 artifact 도 그 길로 간다.
* Phase 2, Phase 6, Phase 7 에는 이 개정이 바꾸는 문장이 없다. Phase 8 의 문장 하나는 M2 가 바꾼다 (RD48).
* Phase 4 의 자리. §13.7 (`:4749-4750`) 과 §14.3 (`:4925-4926`) 은 나중의 깊이 방식 전환 개정이 Phase 4 의 "§14.5 뒤" 에
  표시한다고 적었다. 이 PR 이 §14.6 을 쓰므로 그 표시는 §14.7 이 된다.

**`docs/ROADMAP.md`.** 이 PR 이 줄을 고치는 유일한 파일이고, 계약 문서가 아니다. Phase 10 행 (`:36`) 의 두 구절이 이 PR
의 merge 와 함께 사실과 달라지기 때문이다 (기본값, PO 확인 Q85). "다음 순서" 는 §13.9 의 단계 PR 표를 따르게 고치고, 그
가운데 PO 가 정한 순서와 기본값을 나눠 적었다. "M2 (K2) 는 파일 목록 대기" 는 목록이 왔고 M2 의 merge 전에 PO 가 실제
파일로 한 번 돌리는 것을 반영하게 고쳤다. 상태를 적은 "M1b–M6 NOT IMPLEMENTED" 는 그대로 참이라 두었다.
`docs/ROADMAP.md:35` (Phase 9 행) 의 낡은 상태는 §12.6 (`docs/PHASE10_CONTRACT.md:3921`) 이 보고한 대로 남아 있다.

**`docs/PHASE10_ACCEPTANCE.md`.** 이 PR 은 머리말 끝에 "촬영 번호" 문단 하나만 더하고 기존 줄은 고치지 않는다 (기본값,
PO 확인 Q85). 그 문서는 PO 가 다음 촬영에 쓰는 지침인데 "3차 촬영부터 tag36h11" 이라고 적혀 있기 때문이다. 이 파일을
읽는 테스트는 없다 **[ran]** (`doc_and_message`). 나머지는 단계 PR 과 PO 가 쓴다. 단계 PR 이 고칠 곳은 이렇다. V1 후속
2: AC-15 를 돌리는 때와 AC-17 (`docs/PHASE10_ACCEPTANCE.md:242-255`), "모든 센서와 조합" 이라는 말 (`:259`), 다른 단계의
항목 목록에서 AC-16 옆에 적을 AC-17 (`:275`). P10-37 의 단계 PR: AC-18 (`:157-173` 뒤의 새 소절). M2: K2 의 줄
(`:208-209`, `:235`), AC-19, AC-21 의 촬영 날 항목. M3-b: AC-20. M3-s: AC-21 의 학습 항목. M6: 현장 체크리스트의 범위
"AC-12–AC-16" (`:277`).

**임계값.** 이 개정은 §5 의 TH 값을 하나도 바꾸지 않고 TH 행을 더하지 않는다. `thresholds_id` 는 `phase10-m0` 그대로다
(site.yaml 의 Literal, `minegs/site/load.py:529`) **[read]**. 더한 수와 그 근거는 §13.9 STOP 표의 S5 행에 있다. 어두운
영역의 값은 PO 가 2026-12-21 자료의 실험에서 정했고, 나머지는 현장 자료 없이 정했다. 모두 4차 촬영 전에 고정하고 현장
자료를 본 뒤 바꾸지 않는다 (PO 문구: "현장 자료를 보고 임계값을 바꾸지 않는다.").

**근거 probe (2026-12-25, 2026-12-26).** frozen §15 에 덧붙이지 않고 여기 둔다. 꼴은 §15 와 같다 (이름 — 잰 것 — 환경).
저장소 밖 scratch 에서 돌렸고 commit 하지 않으며, 장면과 파일은 모두 합성이다. "COLMAP CPU" 는 COLMAP 4.0.4 를 CPU 로
돌렸다는 뜻이다.
* `rig_stages` — global mapper 를 회전 평균, 전역 위치 추정, BA 뒤에서 멈춰 가며 설정값과의 회전 차이를 잼 (파노라마 30
  × crop 8 의 장면은 어느 단계에서도 0.156°; 파노라마 10 × crop 8 의 장면은 회전 평균 뒤, 끝,
  `ba_refine_sensor_from_rig 0` 을 적은 끝이 모두 0.364°) — COLMAP CPU.
* `rig_fix` — 시차가 없는 장면 셋 (파노라마 30, 12, 10 × crop 8 × 400 px) 에서 지금의 global, 관계만 되돌림, 되돌리고
  BA, 지금의 incremental, 옵션 0 의 incremental 의 관계 차이, 참 위치에 맞춘 카메라 중심 오차, 시간 — COLMAP CPU, 2
  thread.
* `rig_parallax` — 파노라마 12 장의 앞뒤 절반을 렌즈 간격 4 cm 로 그린 장면과 시차를 뺀 같은 장면의 비교 — COLMAP CPU.
* `rig_free_ba` — 고정한 결과에서 관계만 푼 BA 가 옮긴 회전과 위치 (시차 없는 장면 둘 0.011–0.016°, 4 cm 장면 0.14°) —
  COLMAP CPU.
* `rig_roundtrip` — 정확한 관계를 COLMAP 의 17 자리 텍스트로 적고 다시 읽은 차이 (최대 1.2e-13°, 간격의 1.3e-10 배) —
  numpy.
* `lens_scale` — 렌즈 간격 4 cm 를 정확히 적은 두 렌즈 crop rig (장소 8) 에서 모델 단위 하나의 참 길이 (global 0.40 m,
  관계를 되돌린 뒤 0.39 m, incremental 1.11 m) — COLMAP CPU.
* `lens_fisheye` — 1000 × 1000 px 의 합성 fisheye 렌즈 둘, 프레임 14 장의 합성 갱도 방에서 mapper, 마스크, 보정값의
  오류, `--ImageReader.camera_params` 를 바꾼 실행 — COLMAP CPU.
* `lens_free_ba` — 위 장면에서 관계만 푼 BA (바른 파일 0.003°, 1° 틀린 파일 0.999°) — COLMAP CPU.
* `lens_turn` — 7 × 16 화소 배열에서 자른 6 × 5 화소 자리를 네 각으로 돌려, P10-37 ④ 의 표를 모든 화소에서 numpy 의
  `rot90` 과 견줌 (어긋난 화소 0) — numpy, PIL.
* `lens_front` — `lens_fisheye` 의 장면에서 앞 렌즈의 화상 14 장만 쓴 SfM 넷: 바른 값의 incremental (카메라 중심 0.67 mm
  rms) 과 global (0.48 mm), 렌즈 하나를 적은 `rig_config.json` 을 준 incremental (0.67 mm), 틀린 값의 incremental (97
  mm). 넷 모두 14 장이 등록되고 exit 0 — COLMAP CPU.
* `tag_crop_scale` — 합성 tag36h11 을 초점거리 300·600 px 의 fisheye 화상에 그리고 (렌즈 화상에서 짧은 변 8–40 px;
  이상적 조건, 그리고 흐림 0.7 px·잡음 4 DN·JPEG q60; 칸마다 40 장), 렌즈의 초점거리와 715 px 로 자른 crop 에서 minegs
  의 검출기로 찾음. 본문의 비율은 뒤 조건의 값이다. 틀린 id 는 없었다 — OpenCV 4.11.0.
* `calib_gate` — base 의 사본에 P10-37 ⑯ 의 claim 거부를 흉내 내어 넣고 Phase 3 의 합성 gate 장면을 돌림. 자체 보정은
  같은 임계값에서 claim 이 거부되고 checkerboard 는 허용됐다. 거기서 `sfm.json` 의 `intrinsics_source` 만 checkerboard
  나 기본값으로 고치면 새 정합의 claim 판정이 허용으로 나왔다. frame set 과 견주는 검사는 이 사본에 넣지 않았다. 기존
  테스트 파일 다섯 (`tests/test_phase3_gate.py`, `tests/test_phase10_register_frame.py`, `tests/test_phase10_g1.py`,
  `tests/test_phase10_triangulate.py`, `tests/test_visual_reference.py`) 은 고치지 않고 통과했다 — Python 3.11, OpenCV
  4.11.0, CPU.
* `lens_compat` — base 의 사본에 선택 key `preconditions.lens` 와, crop·파노라마 옵션의 기본값을 None 으로 바꾸고
  `video360` 에서 지금의 수로 채우는 변경을 넣고, Phase 10 의 테스트 (`tests/test_phase10_g1.py` 와
  `tests/test_phase10_360_real.py` 는 빼고) 와 Phase 3 의 테스트 파일 넷, `tests/test_cli.py` 를 돌림. 결과는 base 와
  같았다 (두 쪽 모두 741 항목 통과) — Python 3.11, OpenCV 4.11.0, CPU.
* `lens_fov` — COLMAP 의 fisheye 모델 일곱에 90° 안팎의 방향과 픽셀을 넣음 — pycolmap 4.0.4.
* `lens_model_fit` — 제조사가 공개한 설계 곡선 셋에 카메라 모델을 맞춘 잔차 — numpy. 제조사의 값 자체는 어디에도 적지
  않는다.
* `mask_missing` — 이미지 4 장에 mask 3 장을 준 feature extraction (database 에 3 장, exit 0) — COLMAP CPU.
* `s6_probe` — base 의 사본에 FrameSetRecord 1.2, SfmRecord 1.1, P10-36 의 명령 목록·재개 키·triangulate 거부를 흉내 낸
  변경을 넣고 Phase 3·Phase 9·Phase 10 의 테스트와
  `tests/test_cli.py`·`tests/test_e2e.py`·`tests/test_train_ingest_viz.py` 를 돌림. 변경 때문에 깨진 것은 §13.9 의 V1
  후속 2 몫뿐이고, 그 몫을 고치면 통과했다. 이 환경에 OpenCV 가 없어 태그 검출 항목 79 개는 돌지 않았다. kind
  `dual_fisheye` 까지 더한 둘째 사본에서는 `tests/test_visual_profiles.py` 의 한 항목이 더 깨졌다 (시각용 테스트 파일
  일곱과 `tests/test_phase10_triangulate.py` 만 돌림) — Python 3.11, CPU.
* `k2_dry_run` — `laspy[lazrs]>=2.7,<2.8` 을 더한 `pyproject.toml` 사본의 pip dry-run (`k2`, `dev,e57,export,tags,k2`;
  `numpy<2` 함께; 네 경우 모두 성공) — Python 3.10·3.12, 2026-12-25 의 PyPI 색인.
* `las_rt`, `rgb16` — 합성 LAS 1.2 점 형식 3 (5,000 점) 의 왕복, 잘린 파일, NaN·0 축척, 단위 기록의 유무, 16 bit 색, GPS
  시각 — laspy 2.7.0, lazrs 0.8.2, numpy 1.26.4 와 2.x, Python 3.10–3.12.
* `laz_cut` — 위의 LAS 를 압축한 LAZ 를 여러 자리에서 자르거나 헤더의 점 수를 줄여 읽음 (자르면 언제나 `LazrsError`, 점
  수를 줄이면 오류 없이 그 수만큼) — laspy 2.7.0, lazrs 0.8.2, numpy 2.4.6, Python 3.11.
* `las_chunks` — PO 가 준 특징을 가진 합성 LAS 1.2 점 형식 3 을 laspy 없이 만들어 바이트마다 확인하고, 한 번에 읽은 값과
  여섯 가지 나눔 크기로 읽은 값, 잘리거나 헤더가 틀린 파일들, 일부러 틀린 판독기 다섯, 단위 표의 여덟 칸을 견줌 — laspy
  2.7.0, lazrs 0.8.2, numpy 1.26.4, Python 3.11.
* `k2_perf` — 합성 1천만 점과 5천만 점의 나눠 가져오기, 전체를 올리는 가져오기, 정합한 점군 쓰기, `read_ply`, 표면 지표,
  단면, 나눠 한 centerline 투영, 한 이미지의 투영에 든 시간과 메모리 최대 — 1 thread, Python 3.11.
* `scale_ways` — 합성 70 m 갱도의 태그 14 장에서 단위와 스케일을 틀리게 한 K2 의 |s_sim3 − 1|, 실측 거리 다섯 쌍의 비,
  TH14 에 걸리는 수 (야드와 9 % 의 파일은 찍은 자리의 잡음마다 300 번) — base `13d5a63` 와 같은 트리의 minegs.
* `probe_same_scan`, `probe_merged` — 사본과 다른 스캔의 1 mm 안 비율 (reference 가 sweep 하나일 때와 겹친 sweep 넷·열일
  때), 강체 맞춤 앞뒤 — numpy, scipy.
* `probe_consistency` — SfM 점에서 어긋난 점군까지의 거리 p50·p90 — numpy, scipy.
* `parts_exp1`–`parts_exp4`, `parts_exp6`, `parts_exp8`, `parts_exp9`, `s_noise` — 합성 상자·아치·원 단면에서 부분의
  이름, 아는 오차의 부분별 값, 점 간격과 점 수의 영향, 두 밝기 사진의 왕복, G1-M3 S_noise 의 값 — base `13d5a63` 와 같은
  트리의 minegs.
* `dark_resize` — 합성 사진에서 크기를 맞추는 방법과 계산 순서가 어두운 화소를 바꾸는 정도, 화각이 다른 사진의 크기 —
  numpy, scipy, Pillow.
* `dark_exposure` — 카메라와 함께 움직이는 등과 고정 투광등으로 만든 합성 사진에서 센서마다 만든 마스크와 기준 마스크의
  겹침, 읽힌 오차, 어두운 화소의 깊이 — numpy, scipy.
* `dark_sampling` — 장면별 중앙값의 평균, 표본 50 개의 규칙, 장면 하나가 빠졌을 때의 값과 덮은 비율 — numpy.
* `dark_plane` — 아는 오차 0, 30, 60 mm 를 맞춘 평면과 가장 가까운 점을 지나는 평면으로 읽은 값 (점 밀도, 잡음, 요철,
  현장 길이에 따른 부분표본의 밀도), 10 cm 에서 생기는 턱 — numpy, scipy.
* `dark_tests` — P10-T187 과 P10-T189–P10-T192 의 값과 변이 (P10-T189 의 PNG 를 다시 만드는 비교와 P10-T191 의 부유물과
  ED 의 경우는 빼고), 글로 적은 절차를 따로 한 번 더 구현해 견준 결과 (다른 화소 0 개, 값의 차 0.001 mm 아래) — base
  `13d5a63` 와 같은 트리의 minegs.
* `family_41h12` — `site tag-sheet` 와 `ingest tags detect` 에 `--family tagStandard41h12` 를, `site validate` 에 그
  family 를 적은 site.yaml 을 줌 (셋 다 exit 2) — base `13d5a63` 와 같은 트리의 minegs.
* `doc_and_message` — base 의 사본에 ACCEPTANCE 의 "촬영 번호" 문단과 `idlist.py` 의 고친 메시지를 넣고, 문서를 읽는
  테스트 파일 셋과 태그·site·종료 코드의 테스트 파일 넷을 돌림. 넣기 전과 실패 목록이 같다. 이 환경에 OpenCV 가 없어
  그것이 필요한 항목 76 개는 두 쪽 모두 돌지 않았다 — Python 3.11, CPU.
* 소스와 도움말 읽기 (실행 아님): COLMAP 4.0.4 소스 (commit `9c23f69`), 4.0.0·4.1.0·4.2.1 의 `option_manager.cc` 와 변경
  기록 (옵션 이름만).

## 15. 근거 probe (scratch, commit 하지 않음)

probe 는 저장소 밖 scratch 에서 돌렸고 commit 하지 않는다 (지시서 §2). 이 계약이 쓴 사실은 이 문서에 옮겨 적었으므로
probe 파일 없이도 계약이 선다. 아래는 이 계약이 인용하는 probe 다. 한 항목에 이름 — 잰 것 — 환경을 적는다. 이름은
확장자 없는 파일 이름이다. 장면과 수치는 모두 합성이고, 실데이터와 측량 좌표는 쓰지 않았다.

환경의 약칭.
* **repo venv**: `/root/venv-minegs` (Python 3.11.18, numpy 2.4.6, scipy 1.17.1, pye57 0.4.19, torch `2.15.0+cu132`,
  GPU 없음). minegs 는 읽기 전용 checkout 에서 import 했다 (`80c8013`; minegs·tests 는 `441b2f0` 과 같다).
* **cv2 venv**: opencv-python-headless 5.1.0.95 + numpy 2.4.6 (pupil-apriltags 1.0.4.post11 함께), 4.11.0.86 +
  numpy 1.26.4, 4.9.0.80 + numpy 1.26.4. M0 설계는 4.11.0.86 + numpy 1.26.4 (scipy 1.17.1, Pillow 함께) 와
  4.11.0.86 + numpy 2.4.6 (pip dry-run 과 import·검출) 을 따로 두었다.
* **pycolmap venv**: pycolmap 4.0.0 과 4.0.4 (CPU).
* **lpips venv**: torchvision 0.29.2 + lpips 0.1.4 (`--no-deps`), torch 는 repo venv 의 것, TORCH_HOME 은 scratch.

**C0 감사.**

A1 기준 좌표계.
* `p1_csv` — `load_targets_csv`·`match_by_id` 의 CSV 처리 (BOM, cp949, 중복 id, NaN, 추가 열, 헤더) — repo venv.
* `p3_frames` — 측량 frame 과 E57 frame 에서 Sim(3) 정합의 강체 불변 (최대 차 9.0e-11 m) — repo venv.
* `p4_degenerate` — 통제 배치 (교대 벽, 한 벽, 평면) 의 특이값 비와 검사 오차 — repo venv.
* `p5_register_e2e` — `eval register --basis known_target` 끝에서 끝까지: RegistrationRecord, 검사 id 를 뺀 holdout,
  reference frame 무검사 — repo venv.
* `p5b_more` — `min_correspondences` 가 SfM 점 수와 비교됨, CSV 에서의 비트 단위 재유도, 작은 frame 오표기 통과 —
  repo venv.
* `p5c_basis` — `known_target`·`sim3_to_tls` 선언과 claim·support 구간 — repo venv.
* `p6_nan` — NaN 행 처리, RANSAC 상수 (0.1 m, n ≤ 4 에서 RANSAC 없음) — repo venv.
* `p7_handedness` — X=Northing·Y=Easting 측량의 SE3 잔차와 반사 fit — repo venv.

A2 E57 sweep.
* `probe1_equirect_rays` — equirect uv↔방향 왕복 (8 convention), 픽셀 각해상도, 쿼터니언 반올림 — repo venv.
* `probe2_crop_pinhole` — `crop_equirect` crop 과 직접 pinhole 광선 투사의 일치 (0.254 crop px) — repo venv.
* `probe3_pinhole_cube` — 합성 Matterport 식 staging 트리에서 pinhole 체인의 자세 재현, 한 station 의 삼각측량 불가
  (cond 3e15) — repo venv.
* `probe4_e57_embedded` — images2D spherical 항목이 있는 작은 E57 을 쓰고 minegs 로 읽기 — repo venv (pye57 0.4.19).
* `probe4b_e57_embedded` — 같은 E57 에서 single precision FloatNode 의 위치 손실 (+44 mm), legacy
  `E57Embedded.load` 의 TypeError — repo venv (pye57 0.4.19).

A3 Theta crop 과 rig.
* `make_crops` — 파노라마 100 장에서 이름 규칙 셋의 crop 과 rig config 를 만든다 (`cut_ring_crops`,
  `rig_config_from_crops`) — repo venv.
* `pairs_probe` — 그 crop 의 `apply_rig_config` 결과 (크기 1 frame 800 개 대 크기 8 frame 100 개), sequential matcher
  의 쌍, stem 유일성 (800/800) — pycolmap 4.0.0·4.0.4.
* `gap_probe` — 이웃 parent 사이의 다른 view 쌍이 생기는가 (최소 parent 간격) — pycolmap 4.0.0·4.0.4.
* `render_tunnel` — 합성 30 m 상자 갱도의 파노라마 50 장 렌더 (minegs equirect·geometry) — repo venv.
* `sfm_probe` — 그 파노라마의 crop 400 장 SfM (Phase 3 기본값): 등록 300/400, 옆 view 0/50 — pycolmap 4.0.0 (CPU).
* `map_only` — 같은 database 를 COLMAP 4.0.4 기본값으로 mapping — pycolmap 4.0.4.
* `analyze` — SfM 결과에서 같은 parent crop 의 중심 퍼짐, 태그 삼각측량 RMS, Sim(3) 정합 (`align_correspondences`) —
  repo venv.

A4 검출기.
* `bench` — tag36h11 검출률·모서리 오차 (크기, 각도, blur, 잡음, JPEG, 어둠, 정제 방법), extras (다른 family, 비트
  뒤집기, 가림, 4K 최소 둘레) — cv2 5.1.0.95, 4.11.0.86 (출력 `ver_cv51`, `ver_cv411`).
* `table` — `bench` 출력의 표 (`table_cv51`, `table_cv51_dark`) — 같은 venv.
* `corner_order` — AprilTag 사전, 회전 아래 모서리 순서, `maxCorrectionBits`, 거울상, pupil-apriltags 의 id·모서리
  순서 — cv2 4.9·4.11·5.1.
* `official_vs_opencv` — AprilRobotics 공식 PNG 가 OpenCV 그림의 180° 회전임 — cv2 4.9·4.11·5.1.
* `bias_probe` — 정제 방법별 모서리 치우침 (APRILTAG (+0.43, +0.43) px, NONE 의 안쪽 치우침), 출력 `bias_cv51` —
  cv2 4.9·4.11·5.1.
* `mcb_probe` — `maxCorrectionBits` 0 (4.11 기본) 대 5 에서 작은 태그의 검출 — cv2 4.11.0.86, 5.1.0.95.
* `sim_triang` — 렌더·SUBPIX 검출·알려진 자세의 삼각측량: 모서리·`.ctr` 오차, 여백 칸 수 (출력 `triang_cv51`) —
  cv2 5.1.0.95.
* `sim_pnp` — 검사 사진 PnP (4032×3024, 양쪽 벽 1.5 m 마다 태그) 의 재투영 RMS (출력 `pnp_cv51`) — cv2 5.1.0.95.
* `vis_pnp` — 갱도 기하 가시성 모형: 지시서 배치에서 사진당 태그 수 (P(≥4)=0) — numpy.
* `dbg_pnp3` — 정확한 기준점에서 `solvePnPRansac` 실패 (40 장 중 6) 와 SQPNP·ITERATIVE 의 해 — cv2 4.11, 5.1.

A5 기존 비교 코드.
* `probe_grid` — `compare_paths` 가 다른 축 sha·다른 reference·밀린 station 을 받는가 — repo venv.
* `probe_wording` — Phase 8 FORBIDDEN 이 비교 문장에서 잡는 것과 놓치는 순위어 — repo venv.
* `probe_textio` — `read_user_text`·`load_structured`·YAML 의 한국어·공백 경로, cp949, 중복 키, 따옴표 없는 id —
  repo venv.
* `probe_coverage` — `coverage_fraction` (길이) 대 station 비율 — repo venv.
* `probe_bootstrap` — 검사 태그 RMSE 의 percentile bootstrap 덮음, station 시계열 — repo venv.
* `probe_bootstrap2` — chi² 구간의 덮음 (공통 편향 유무) — repo venv.
* `probe_frames` — frame comment 없는 3DGS PLY 가 `to_tls` 에서 LOCAL_METRIC 으로 가정됨 — repo venv.
* `probe_nway` — 센서별 구간의 교집합으로 만든 공통 영역, 1 % 스케일의 부피 오차 — repo venv.
* `probe_translation` — 5 cm 이동과 1 % 스케일에서 단면 면적과 bin 별 반경 dr 이 보는 것 — repo venv.
* `cl` — 같은 site centerline 파일로 만든 두 from-sfm dataset 의 `centerline.csv` 가 서로 같고 site 파일과는 다름 —
  repo venv.
* `wo` — `.partial` 도우미의 `os.replace` 덮어쓰기와 비어 있는 기존 디렉터리 위 디렉터리 rename 의 성공 — repo venv.

A6 검사 사진 렌더.
* `gsplat_cpu` — gsplat 1.5.3 에 CPU 경로가 없음, 왜곡은 `with_ut=True` 에서만 — gsplat 1.5.3 소스, repo venv torch.
* `metrics_probe` — `minegs/eval/render/metrics.py` 의 조용한 실패 (uint16, float 0..255, broadcast, NaN, clamp),
  `psnr(a,a)=inf` 의 JSON, 전역 affine 흡수 — repo venv.
* `renderer_seam` — 카메라 이동과 Gaussian 이동의 동치, numpy classic-EWA splat stand-in, 마스크 임계값 — repo venv.
* `cv_convention` — OpenCV 모서리 좌표의 정수 중심 규약과 INTER_AREA 축소 — cv2 5.1.0.95 + numpy 2.4.6.
* `cv_convention2` — 면적 적분 체커보드에서 그 규약의 평균 이동 (+0.5 px) — cv2 5.1.0.95 + numpy 2.4.6.
* `ssim_cmp_a` — minegs ssim 과 scikit-image SSIM 의 차 (≤ 0.0011) — scikit-image 0.26.0 (cv2 5.1.0.95 venv).
* `ssim_cmp_b` — 같은 비교의 다른 쌍 — scikit-image 0.26.0 (cv2 5.1.0.95 venv).

A8 O-18 과 reference 자리.
* `probe_ref` — `evaluate_geometry(diagnostic=True)`·`register_sfm` 의 reference frame 수용 (SFM_INTERNAL, UNKNOWN,
  opacity, SOURCE, LOCAL_METRIC), ICP target 의 frame 검사 — repo venv.
* `probe_ref2` — frame 없는 `--targets-tls` CSV 와 SOURCE reference 의 수용, `eval sections` 의 다른 dataset cloud —
  repo venv.
* `probe_cli_geom` — CLI `eval geometry --diagnostic` 가 SFM_INTERNAL reference 로 exit 0, 기록에 reference 표시
  없음 — repo venv.
* `probe_paths` — `compare_paths` 가 자기 예측에서 자른 reference 와 다른 reference 를 받음 — repo venv.
* `probe_axis` — `compare_paths` 가 축 sha 가 다른 두 dataset 을 받음 — repo venv.

A9 LPIPS.
* `probe_lpips` — backbone 바꿔치기 (P2), pickle 실행 (P3), 빈 선형층 (P4), 공간 map 평균, CPU 시간 — lpips venv.
* `run_cli` — `minegs eval render --lpips` CLI: 빈 TORCH_HOME 에서 exit 1, 잘못 심은 backbone 에서 exit 0 — lpips
  venv.

C0 감사가 항목의 주장을 다시 확인한 probe.
* `p_aruco` — 회전 아래 모서리 순서와 `maxCorrectionBits` (4.11 은 0, 5.1 은 5) — cv2 4.11.0, 5.1.0.
* `p_csv` — 한국어·공백 경로에서 `load_targets_csv` 의 동작 — repo venv.
* `p_mirror` — 거울상 재구성을 한 벽 통제에 맞추면 RMS 2.9 mm·28/28 inlier, 다른 벽 오차 10 m — repo venv
  (`align_correspondences`).
* `p_yaml` — `yaml.safe_load` 의 중복 키·따옴표 없는 id, `.YAML` 접미사 — repo venv.

**M0 설계.**
* `probe_triang` — 합성 70 m 갱도의 태그 모서리 삼각측량: 재투영 RMS (mrad) 정의, view 수·교차각별 `.ctr` 오차,
  자세 잡음 envelope (결과 `probe_triang_s0`) — numpy.
* `probe_triang_s0` — `probe_triang` 의 결과 표 (Theta 전 시야 RMS p50 2.81 mrad @1 mrad/3 mm, k=3 백분위) — numpy.
* `probe_triang2` — G1 허용치 (seed), 교차각 gate 의 거부율, LOO 이상치 규칙, 중복 id RMS — numpy.
* `probe_g1_register` — 삼각측량한 태그 중심을 알려진 Sim(3) 에서 `align_correspondences` 로 정합: 검사 오차와 Sim(3)
  회복 — repo venv.
* `probe_px_convention` — cv2.aruco 모서리의 정수 중심 규약 대 연속 규약 (+0.5 px) — cv2 4.11.0.86 + numpy 1.26.4.
* `probe_halfpx` — +0.5 px 변환을 빠뜨렸을 때 태그 중심 오차 — numpy.
* `probe_layout` — 통제 배치의 퇴화와 거울상 검출 (교대 벽, 특이값 비) — repo venv.
* `probe_layout_sweep` — σ3 를 바꿔 가며 거울상 검출률과 오경보 — repo venv.
* `probe_mirror_subset` — 거울상 모델과 비평면 통제에서 RANSAC 이 남긴 부분집합이 support 규칙을 통과하는가 — repo venv.
* `probe_datum` — 측량→E57 SE3 datum fit (국가 좌표 크기 offset, ENU/NEU, feet, grid scale) — repo venv.
* `probe_rederive` — 묶인 CSV 두 개로 register 초기 Sim(3) 재유도와 JSON 왕복, RANSAC 제외, n ≤ 4 (한국어 경로
  '현장 1') — repo venv.
* `probe_loo` — 통제 4–7 장의 leave-one-out 잔차: 오경보와 0.2 m·0.15 m 오류 검출 — repo venv.
* `probe_drift` — 선형 드리프트가 있는 metric cloud 의 SE3 정합 잔차 기울기, float32 간격 — repo venv.
* `p_calib` — 합성 9×6 보드의 `calibrateCamera`: K·왜곡 회복, RMS, 픽셀 규약 — cv2 4.11.0.86 + numpy 1.26.4.
* `p_calib_ext` — `stdDeviationsIntrinsics` 로 예측한 2σ 변위 대 실제 모델 차 (6 장, 15 장) — numpy.
* `p_ci` — 검사 태그 RMSE 구간 (bootstrap 대 chi²(3n)) 과 station series (iid 대 moving-block) 의 덮음 — numpy,
  scipy 1.17.1.
* `p_ci_photo` — 사진별 값 중앙값의 95 % 구간 (bootstrap, moving-block, 순서통계) — numpy, scipy 1.17.1.
* `p_dhash` — minegs dHash (64·256 bit) 와 NCC 가 검사 사진의 파생본과 근처의 다른 사진을 가르는가 (합성 광선 추적
  갱도) — Pillow, minegs `dedup_blur`.
* `p_pnp` — 태그 k 장 PnP 의 자세 오차, 측량 2 mm 대 삼각측량 5 mm 기준, 공분산 예측 — cv2 4.11.0.86 + numpy 1.26.4.
* `p_pnp_mask` — 측정 해상도 s=8 에서 예측 오정렬 τ 마스크를 통과하는 비율과 넘는 비율 — cv2 4.11.0.86 (`p_pnp` 재사용).
* `p_shift` — 모든 센서에 공통인 자세 오정렬이 PSNR·SSIM 의 대소를 뒤집는 크기 (0.5 px 는 4/4, 0.25 px 는 0/4) — repo
  venv (`minegs/eval/render/metrics.py`, scipy.ndimage).
* `p_tape` — Sim(3)·SE(3) 정합 뒤 줄자 거리와 검사 태그가 보는 것 (인접 쌍) — repo venv.
* `p_tape2` — 비 support (검사-검사) 쌍을 더한 줄자: 1 % 스케일의 평균 상대오차 −0.001 % — repo venv.
* `p_se3plain` — metric-native 센서의 RANSAC 없는 SE3 정합: 검사 RMSE, LOO 최대, \|s_sim3−1\| — repo venv.
* `p_diag` — 측량·picked 대각과 중점 검사의 오거부와 검출 — numpy.
* `p_rank` — 순위어 패턴의 첫 안 (영어 단어 경계, 한국어 부분 문자열) — Python `re`.
* `p_rank2` — RANKING 패턴의 놓침과 오탐: 첫 안은 오탐 7·놓침 3, AD-25 의 패턴은 0·0 — Python `re`.
* `mirror_ids` — 거울상이 어떤 codeword 와 Hamming 4·5 안에 드는 tag36h11 id — cv2 4.11.0.
* `ci_check` (M0 설계 검토) — n=4 검사 태그 구간 덮음의 독립 재확인 (bootstrap 0.772, chi² 0.9505) — numpy, scipy.
* `mirror_codes` (M0 설계 검토) — tag36h11 의 거울상 Hamming 거리와 id 수 (587) — cv2.
* `rederive` (M0 설계 검토) — `probe_rederive` 의 재실행 (한국어·공백 경로): 재유도 최대 차 3.55e-15 m — repo venv.
