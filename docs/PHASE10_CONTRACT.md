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

실제 commit: crop-rig 는 commit 둘이다. "Phase 3: bind 360 crops of one panorama into one COLMAP rig frame (P10-14 b)"
(base `cc1c2f0`) 와 그 위의 리뷰 반영 "Phase 3 crop-rig review: refuse old crop names before --overwrite and in
--dry-run" 이다. 이 §12 의 줄 번호도 머리말의 인용 규칙대로 base `441b2f0` 기준이다. `minegs/` 와 `tests/` 는
`441b2f0` 과 `cc1c2f0` 사이에 바뀌지 않았다 (`git diff 441b2f0 cc1c2f0 -- minegs tests .github` 가 비어 있다) **[ran]**.
이 PR 이 더한 코드는 함수 이름으로 적는다.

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

### 12.7 개정 표시 (§14.3)

(각 개정을 구현하는 PR (단계 PR 과 `claude/phase3-crop-rig`) 이 채운다. 해당 계약의 구현 기록 절에 넣은 개정 표시 소절을
§14.1 의 행과 함께 적는다.)

| PR | 넣은 개정 표시 소절 | §14.1 의 행 | §14.3 의 행 |
|---|---|---|---|
| `claude/phase3-crop-rig` | `docs/PHASE3_CONTRACT.md` §17.8 "Phase 10 계약의 개정 표시: 360 crop 이름과 rig (P10-14, 2026-12-17)" (base 959 행 뒤, 파일 끝) | `docs/PHASE3_CONTRACT.md:371-372` 행; `minegs/ingest/video/build.py:287` … `tests/test_phase3_gate.py:433` 행 | Phase 3 의 P10-14 행 |
| `claude/phase3-crop-rig` | `docs/PHASE9_CONTRACT.md` §12.7 "Phase 10 계약의 개정 표시: #13·O-6 이 P10-14 (b) 로 닫힘 (2026-12-17)" (base 1854 행 뒤, §13 앞) | `docs/PHASE9_CONTRACT.md:1892` (#13) 과 `:1925` (O-6) 행 | Phase 9 의 #13·O-6 행 |

Phase 9 §12.7 이 §13 앞에 27 줄을 넣으므로, 이 PR 뒤에는 Phase 9 의 base 1855 행부터 27 줄 밀린다 (#13 은 1919 행,
O-6 은 1952 행). 이 문서는 머리말의 인용 규칙대로 그 줄도 base 번호로 인용한다. Phase 3 §17.8 은 파일 끝에 붙어 밀리는
줄이 없다.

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

표시 소절이 없는 §14.1 행.
* 코드·테스트·설정 행 (`minegs/…`, `tests/…`, `pyproject.toml`, `.github/workflows/ci.yml`) 은 계약 문장이 아니다. 그
  단계 PR 이 §12 에 적는다. `ci.yml` 의 계약 문장 쪽은 위 Phase 8 행이다.
* 개정하지 않는 행: `docs/ARCHITECTURE.md:459` 와 `docs/PHASE3_CONTRACT.md:226-228` (ARCHITECTURE §14 항목에 적음),
  `minegs/e2e/models.py:119` 와 Phase 9 §15.2 의 kind 행 (명시적 비변경), `docs/PHASE2_CONTRACT.md:118-121`·`:168-178` 과
  `docs/PHASE7_CONTRACT.md:884-887` (인용), `docs/PHASE8_CONTRACT.md:413-418` (`minegs/viz/wording.py` 16–20 행 그대로).
* `docs/ROADMAP.md:168-170` 은 계약이 아니다. 이 M0 PR 이 이 문서 (§2.2 #4 와 그 결정, AD-7) 와 ROADMAP 의 Phase 10
  행에 이미 적었다 (§14.1).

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
