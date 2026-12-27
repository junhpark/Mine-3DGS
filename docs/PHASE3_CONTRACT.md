# Phase 3 — Image / 360 Independent Reconstruction 계약 (freeze)

이 문서는 Phase 3 구현 **전에** 고정하는 계약이다. 구현이 이 문서를 바꾸는 것이 아니라, 이 문서가
구현의 판정 기준이다.

source of truth: 범위와 gate 는 [docs/ROADMAP.md](ROADMAP.md) §3, 불변식은
[docs/ARCHITECTURE.md](ARCHITECTURE.md) §3·§6.2·§7. 이 문서는 그 둘 위에서 Phase 3 만 다룬다.
Phase 3 는 ROADMAP 의 Phase 3 정의를 바꾸지 않는다.

기준 commit: `main @ ad39f4d` (Phase 2 PR #12 merge).

> Phase 2 E57 end-to-end workflow is implemented and structurally tested.
> Real-data scientific validation remains NOT VALIDATED.
> Phase 2 G2 remains PENDING.

Phase 2 가 main 에 들어간 것과 real E57 G2 는 별개다. 이 문서 어디에서도 Phase 2 G2 를 PASS 로
바꾸지 않는다.

---

## 1. 목적과 non-goals

### 1.1 만드는 것

TLS point cloud 를 **초기 GS geometry 로 쓰지 않는** 독립 image/360 재구성 경로.

```
일반 영상 / 360 영상
 → frame 추출
 → blur / 중복 선별, mask
 → (360) 결정론적 ring crop + COLMAP rig
 → SfM (global / incremental)
 → 독립 sparse reconstruction        ← 여기까지 metric 이 아니다
 → metric registration (측정된 Sim3)
 → 기존 MineGS dataset 계약 (단일 계약)
 → GS 학습
 → Phase 1A/1B/1C 증거 사슬로 평가
 → TLS-assisted GS 와 image-only GS 의 동일 조건 비교
```

### 1.2 non-goals (Phase 3 에서 하지 않는다)

새 reconstruction 알고리즘, 새 SfM 알고리즘, 새 registration 알고리즘, 두 번째 dataset schema,
TSDF/mesh, 2DGS/PGSR, depth supervision, appearance embedding, RunPod, long-tunnel chunking,
viewer/web, multi-epoch, GLUEMAP backend(§14 에서 계속 보류), 임의의 accuracy/coverage 임계값
신설.

### 1.3 Phase 3 가 기존 계약을 바꾸지 않는 지점

* dataset 계약은 하나다. image-only 경로도 같은 `manifest.json` / `sparse/0` / `images/` /
  `init_points.ply` 를 만족해야 한다.
* `LOCAL_METRIC` 은 1 unit = 1 m. Phase 3 가 scale 을 도입하는 곳은 **SfM → TLS_GLOBAL 한 군데뿐**
  이고, 그것은 측정값이며 artifact 에 남는다.
* Gaussian center 는 surface 가 아니다. image-only 경로의 geometry/volume 주장도 Phase 1A/1B/1C 의
  `run → rendered depth → verified surface → sections → volume` 사슬을 그대로 통과해야 한다.

---

## 2. Reality audit — 2026-09-21, `main @ ad39f4d`

Phase 3 는 greenfield 가 아니다. 아래는 **파일 이름이나 docstring 이 아니라 실제 호출 경로**를 따라
확인한 현재 상태다. 분류는 다섯 단계다.

1. `placeholder only` — stub / `NotYetImplementedError` / 아무도 도달하지 않는 코드
2. `implemented not wired` — 로직은 있으나 CLI·파이프라인이 닿지 않음
3. `CLI-wired` — CLI 에서 끝까지 도달함
4. `structurally tested` — 구현을 stub 으로 바꾸면 실패하는 테스트가 있음
5. `production / real-data validated` — 실측 데이터로 검증됨

| capability | 상태 | 근거 (file:line) |
|---|---|---|
| ffmpeg frame 추출 | **CLI-wired** (command builder 만 테스트됨) | `cli/ingest.py:428` → `ingest/video/frames.py:34 extract_frames` 가 실제 `subprocess.run`; 테스트는 `tests/test_train_ingest_viz.py:334` 의 argv 문자열 검사뿐. CLI 는 `--fps` 만 노출한다 — `pattern`·`scale_width`·`start_s`·`duration_s` (`frames.py:16-19`) 는 도달 불가라 긴 4K 영상을 자르거나 줄일 수 없다. ffmpeg `-y` 라서 fps 를 바꿔 같은 디렉토리에 다시 추출하면 프레임이 말없이 섞인다 |
| ffprobe | **implemented not wired** | `frames.py:44 probe_command` — 호출자 없음 |
| blur / dHash 중복 선별 | **structurally tested** | `dedup_blur.py:20 blur_score`, `:27 dhash`; `cli/ingest.py:447` 이 `select_frames` 실행 후 결정을 JSON 으로 씀. 지표 자체는 `tests/test_train_ingest_viz.py:329` 가 실제로 계산 |
| 선별 결정의 identity | **없음** | `cli/ingest.py:458` 이 `dataclass.__dict__` 를 그대로 dump. 원본 video digest·fps·임계값·추출 설정 없음, record id 없음. `--out` 없이 쓰면 콘솔 한 줄 뒤에 JSON 이 붙어 stdout 이 파싱되지 않는다 |
| 선별 결과의 소비 | **없음** | `FrameDecision` 을 읽는 코드가 저장소에 없다. `select` 는 아무것도 지우지도 옮기지도 않고, `sfm` 은 디렉토리의 **모든** 이미지를 feature-extract 한다 — 현재 이 단계는 파이프라인에 아무 효과가 없는 보고서다 |
| 선별의 파일 탐색 | **조용한 누락** | `cli/ingest.py:458` 의 glob 은 비재귀·대소문자 구분(`*.png`, `*.jpg`)이다. `.jpeg`/`.JPG` 는 말없이 빠지고, 링 crop 이 만들 `p0y00/` 같은 하위 디렉토리 구조에서는 `kept 0 / 0` 을 찍고 **exit 0** 으로 끝난다 |
| equirect → pinhole crop 리샘플 | **structurally tested (E57 경로에서 production-wired)** | `ingest/common/equirect.py:74 crop_equirect`; 실제 사용처는 `dataset/materialize.py:347` (E57 파노라마) |
| **video 360 ring crop 생성 경로** | **없음** | `crop_equirect` 를 부르는 video 경로가 없다. `minegs ingest video` 에 crop 명령이 없음 |
| ring crop 기하 (`RingCropSpec`) | **structurally tested** | `equirect.py:23`, `:60 R_scanner_from_cam`; `core/synthetic.py:143`, `dataset/materialize.py:347` 이 사용 |
| COLMAP rig config 작성 | **CLI-wired + structurally tested** | `cli/ingest.py:467` → `video/rig.py:53 write_rig_config`; `tests/…:313` 이 `cam_from_rig_rotation` 구조를 검사 |
| crop ↔ orientation 결속 | **약함 (계약 부재)** | `rig.py:46` 이 `image_prefix = f"{view.name}/"` — 즉 디렉토리 이름이 회전을 가리킨다. rig_config 안의 회전은 명시적이지만, `p0y03/` 에 실제로 yaw index 3 으로 렌더된 crop 이 들어 있는지는 **아무도 검증하지 않는다** |
| mask 생성 (nadir / box) | **implemented not wired** | `video/masks.py:14, 23, 33` 은 배열을 만들고 `:40 write_mask` 가 파일을 쓰지만 **`write_mask` 호출자가 저장소에 하나도 없다**. `nadir_mask_for_crop` 은 테스트에서만 불린다 (`tests/…:322`) |
| mask → COLMAP 전달 | **CLI-wired** | `sfm/colmap_incremental.py:29` 이 `--ImageReader.mask_path` 를 붙이고 `cli/ingest.py:491 --masks` 로 전달됨. 즉 **소비 경로는 있고 생산 경로가 없다** |
| COLMAP feature/matcher/mapper 명령 구성 | **structurally tested (문자열만)** | `sfm/colmap_incremental.py:8 _common`, `:48`; `sfm/colmap_global.py:15`; 테스트 `tests/…:338` 은 `"global_mapper" in cmd` 수준의 문자열 검사 |
| COLMAP 실행 | **배선은 있으나 한 번도 실행된 적 없음** | `sfm/base.py:43 run` 이 `subprocess.run(..., check=True)` 로 실제 실행하고 `sfm.log` 에 명령을 남긴다(`ab` 모드라 재실행이 구분 없이 덧붙는다). CI·docker·이 작업 환경 어디에도 COLMAP 이 없어 `base.py:52` 이후 한 줄도 실행된 적이 없다. 첫 실제 실행에서 걸릴 것으로 보이는 두 곳: `base.py:53` 이 `work_dir` 만 만들고 mapper 의 `--output_path`(=`work_dir/sparse`) 를 만들지 않는다; `sequential_matcher` 에 `--SequentialMatching.loop_detection 1` 만 주고 vocab tree 경로가 없다 |
| `--mapper` 값 검증 | **fail-open** | `sfm/base.py:80-88 get_sfm_backend` 은 `"global"` 만 보고 나머지는 전부 incremental 로 떨어뜨린다. `--mapper globl` 이 경고 없이 incremental 을 돌린다 |
| `SfMOptions.mapper` | **dead field** | 어떤 backend 도 `opts.mapper` 를 읽지 않는다. 실제 선택은 `get_sfm_backend` 의 인자로 이뤄진다 (`cli/ingest.py:498`) |
| SfM 옵션 노출 범위 | **CLI 도달 불가** | `camera_model`, `camera_params`, `matcher`, `use_gpu`, `extra` (`base.py:18-24`) 에 CLI 옵션이 없다 — matcher 는 항상 sequential, `use_gpu` 는 `Dockerfile.cpu` 가 있어도 항상 `1` |
| GLUEMAP 도달성 | **CLI 도달 불가** | `cli/ingest.py:498` 이 backend 이름을 `"colmap"` 으로 고정한다. ROADMAP 의 fail-closed 행이 설명하는 거부를 사용자가 실제로 유발할 수 없다 |
| 다중 sparse model 처리 | **미정의 (fail-open)** | `base.py:58` 과 `colmap_global.py:43` 이 `sparse/0` 을 하드코딩한다. COLMAP 이 분리된 component 를 여러 개 낼 때 조용히 0 번을 집는다 |
| `SfMResult` | **휘발성 (증거 아님)** | `sfm/base.py:29` — `sparse_dir`, `n_registered`, `n_points`, `backend`, `log` 뿐인 in-memory dataclass. 디스크에 남는 것은 COLMAP 산출물과 `sfm.log` 뿐이고, backend 버전·옵션·입력 이미지 집합·모델 digest·frame 의미는 **아무 데도 기록되지 않는다** |
| GLUEMAP | **placeholder only** | `sfm/gluemap.py:14` → `NotYetImplementedError` |
| COLMAP model IO | **structurally tested** | `ingest/common/colmap_io.py`; `tests/test_pointcloud_colmap.py` |
| Umeyama Sim3 | **structurally tested** | `eval/register/sim3.py:11`; `tests/test_eval.py:87` 이 scale 1.02 복원을 검사 |
| RANSAC 대응 정합 | **structurally tested, fail-open 잔존** | `register/initial_alignment.py:35`; inlier 가 3 개 미만이면 `:60` 에서 **전체 점으로 되돌아가 fit** 한다 (조용한 degrade) |
| SE(3) ICP | **structurally tested** | `register/rigid_icp.py:24`; `umeyama(..., with_scale=False)` (`:58`) 이므로 **scale 을 바꾸지 않는다**. 다만 `converged=False` 여도 결과를 반환한다 (호출자가 판정해야 함) |
| registration diagnostics | **사실상 미검증** | `register/diagnostics.py:38 diagnose` 를 "완벽한 정합"(rmse 0, inlier 1.0) 을 돌려주는 상수 stub 으로 바꿔도 **640 개 테스트가 전부 통과한다**. `tests/test_eval.py:108` 의 단언(`inlier_ratio > 0.99`, `scale == 1.0`)이 상수로 충족되기 때문이다. 또 `rmse_m` 는 **inlier 에 대해서만** 계산되므로 (`:52`) inlier_ratio 없이는 의미가 없다 |
| **`minegs eval register` 자체** | **깨져 있음 (모든 호출이 실패)** | `cli/eval_cmd.py:180` 의 `T = res.T @ T0` 는 `SE3 @ Sim3` 다. `core/frames.py:182 SE3.__matmul__` 은 SE3 가 아니면 `NotImplemented` 를 돌려주고 `Sim3` 에는 `__rmatmul__` 이 없다 → **`TypeError` 로 종료, 출력 파일 없음**. 타깃을 주는 분기(`align_correspondences` → Sim3)와 안 주는 분기(`Sim3.identity()`)가 **둘 다** 여기로 온다. 이 저장소의 유일한 정합 CLI 는 한 번도 동작한 적이 없다 (실제 실행으로 확인: exit 1, `reg.json` 미생성) |
| registration → manifest | **수작업, 게다가 도달 불가** | `cli/eval_cmd.py:152` 의 도움말이 그대로 말한다: *"registration JSON (paste into manifest.registration)"*. 위 버그 때문에 붙여넣을 JSON 자체가 생성되지 않는다 |
| registration 의 **적용** | **없음** | `Registration.sim3` (`core/manifest.py:147`) 과 `Scale.factor` (`:135`) 는 **호출자가 0 건**이다. `manifest.registration` 은 게이트 토큰으로 읽히고(`protocol.py:75`, `manifest.py:320-322`) 보고될 뿐, **어떤 좌표도 이 변환으로 옮겨지지 않는다** |
| target 없는 registration | **fail-open** | `cli/eval_cmd.py:174` — 타깃이 없으면 노란 경고를 찍고 **`Sim3.identity()` 로 진행**한다. 즉 "이미 metric 이라고 가정" |
| registration support 기록 | **없음** | `diagnose` 는 `n_source` 만 남긴다. **어느 TLS 기하를 정합 근거로 썼는지 남지 않는다** |
| crop 레이아웃 정합성 | **모순, 검사 없음** | `rig.py:34` 의 기본 prefix 는 `p0y00/` 같은 **디렉토리**인데, 저장소의 유일한 crop 생산자(`dataset/materialize.py:348`)는 `{station}_{view}.png` 를 **한 디렉토리에 평평하게** 쓴다. 게다가 `colmap_incremental.py:20-21` 은 `--ImageReader.single_camera_per_folder 1` 을 항상 준다. 셋이 서로 맞지 않는데 아무도 확인하지 않는다 |
| `write_mask` 의 `images_dir` | **무시됨** | `video/masks.py:40` 의 시그니처에 있지만 본문(`:42-45`)이 쓰지 않는다. 호출자도 없는 함수의 무시되는 파라미터 |
| COLMAP 포맷 적합성 | **검증 없음** | 테스트의 모든 `cameras.txt`/`images.txt`/`rigs.txt` 는 `colmap_io.py:173 write_model` 이 쓰고 `:278 read_model` 이 되읽는다. 서로만 맞는 한 쌍이어도 통과한다 — 진짜 COLMAP 이 읽어 준 적은 없다 |
| video source 의 claim 차단 | **부분 검증** | `eval/protocol.py:75-83` — `source in ("video","video360")` 인데 `registration` 이 없거나 품질 지표가 0 이면 metric claim 거부. 테스트는 `reg is None` 분기(`tests/test_eval.py:81-84`)만 덮고, **품질 지표가 0 인 분기(`:81-83`)는 테스트가 없다** |
| image-only dataset 빌더 | **없음** | 유일한 실빌더는 `cli/dataset.py:258 from-e57`. `dataset/materialize.py:755` 이 `initialization.source="tls"` 를, `:768` 이 `source="tls"` 를 **하드코딩**한다 |
| SfM frame 의 표현 | **없음** | `core/frames.py:23 Frame` 은 `SOURCE / TLS_GLOBAL / LOCAL_METRIC / BACKEND_INTERNAL` 뿐. 감사 시점의 ARCHITECTURE §3 은 SOURCE 를 "스캐너 로컬 / SfM 임의" 로 설명했지만, SOURCE → TLS_GLOBAL 의 문 (`dataset/build_config.py:30 SourceFrameConfig`) 은 `se3()` (`:60`) 를 돌려준다 — **구조적으로 scale 을 담을 수 없다**. §3 AD-1 의 결정에 따라 이 C0 에서 ARCHITECTURE §3·§14 를 갱신했고, enum 값은 Phase 3A 에서 들어온다 |
| manifest 의 registration/scale 어휘 | **이미 존재** | `core/manifest.py:138 Registration`, `:32 DatasetSource = "tls"\|"video"\|"video360"`, `ScaleBasis = "tls_pose"\|"sim3_to_tls"\|"known_target"`, `InitSource = "tls"\|"sfm_sparse"\|"random"` |

### 2.1 재사용할 수 있는 것

* **frame 선별 지표**: `blur_score` / `dhash` / `hamming` (`dedup_blur.py`) — 실제 로직, 테스트 있음.
* **ring crop 기하 전체**: `RingCropSpec` / `CropView.R_scanner_from_cam` / `crop_equirect`
  (`equirect.py`) — E57 파노라마 경로에서 이미 production 으로 쓰인다. 360 영상은 **같은 코드를
  다른 입력에 연결**하는 문제이지 새 구현이 아니다.
* **COLMAP rig**: `rig_from_ring` / `rig_config_json` (`rig.py`).
* **COLMAP 명령 구성과 실행 골격**: `sfm/base.py`, `colmap_incremental.py`, `colmap_global.py`.
  mask 전달(`--ImageReader.mask_path`)과 rig 구성(`rig_configurator`)이 이미 들어 있다.
* **정합 수학**: `umeyama`, `align_correspondences`, `icp_point_to_point` — 실제 로직이고
  `tests/test_eval.py:87,97` 이 합성 데이터로 검증한다. Phase 3 는 여기에 **게이트와 provenance 를
  씌우는 것**이지 다시 구현하는 것이 아니다. **단 `diagnose` 는 예외다** — 상수 stub 으로 바꿔도
  테스트가 통과하므로, 재사용하되 먼저 실제 테스트를 붙여야 한다.
* **manifest 어휘**: `Registration`, `ScaleBasis`, `InitSource.sfm_sparse`, `DatasetSource.video*` —
  schema 를 새로 만들 필요가 없다.
* **claim 경계**: `eval/protocol.py:75` 의 video 규칙, 그리고 Phase 1A/1B/1C 의 surface/section/volume
  증거 사슬 전체.
* **구조 게이트 방식**: Phase 2 의 `tests/test_e2e_gate.py` 와 대체 seam(`renderer=`, `trainer=`)
  기록 방식.

### 2.2 placeholder / dead / 검증되지 않은 것

* `write_mask` — 호출자 없음. `probe_command` — 호출자 없음. `GLUEMAP` — `NotYetImplementedError`.
* `SfMBackend.run` — 실행 경로는 있으나 **한 번도 실행된 적이 없고** 테스트가 없다. COLMAP 4.x 플래그
  (`global_mapper`, `rig_configurator`, `--FeatureExtraction.use_gpu`, `--SequentialMatching.loop_detection`)
  는 **문자열로만** 검증되어 있다. 실제 COLMAP 과의 호환성은 Phase 3 에서 처음 확인된다. 이미 눈에
  보이는 두 곳(`--output_path` 디렉토리 미생성, vocab tree 없는 `loop_detection`)은 3A 에서 먼저 고친다.
* **`minegs eval register` 는 깨져 있다.** `SE3 @ Sim3` 타입 오류로 모든 호출이 실패한다
  (`cli/eval_cmd.py:180`). 실제 실행으로 확인했다. 즉 "정합 결과를 손으로 manifest 에 붙여 넣는다" 는
  현재 상태조차 성립하지 않는다 — 붙여 넣을 파일이 만들어지지 않는다.
* **정합 결과를 적용하는 코드가 없다.** `Registration.sim3` 과 `Scale.factor` 는 호출자가 0 건이다.
  오늘의 `manifest.registration` 은 claim 게이트의 토큰이지 좌표를 옮기는 변환이 아니다.
* `diagnose` 는 상수 stub 으로 바꿔도 전체 테스트가 통과한다. 테스트가 있는 것과 검증되는 것은 다르다.
* video → 360 crop 경로 자체가 없다.
* image-only dataset 빌더가 없다.
* registration 결과를 manifest 로 옮기는 자동 경로가 없다 (복사/붙여넣기).
* `sparse/0` 하드코딩, RANSAC 전체 fallback, target 없는 identity Sim3, 미수렴 ICP 반환 — 모두
  **조용한 degrade** 이고 Phase 3 에서 fail-closed 로 바꿔야 한다.

### 2.3 문서 정정

ARCHITECTURE §3 은 `SOURCE` 를 "스캐너 로컬 / SfM 임의" 로 정의하고 있었다. AD-1 이 그 절반을
떼어 내므로 §3 의 프레임 그림, §6.2·§7 의 포인터, §14 의 결정 이력을 이번 C0 에서 함께 고친다.
문서 변경뿐이고 코드는 건드리지 않는다.

ROADMAP §1 표의 Phase 3 행은 "부분 implemented (커맨드 빌더·rig·정합), 미검증" 이다. 방향은 맞지만
두 가지가 빠져 있어 사실관계만 보강한다: (1) SfM 실행 경로는 존재하되 **한 번도 실행된 적이 없고**
CI 에 COLMAP 이 없다, (2) **360 영상 crop 경로와 image-only dataset 빌더는 아예 없다**. 구현하지
않은 것을 implemented 로 바꾸지 않는다.

---

## 3. Architecture decisions

### AD-1 — SfM 출력 frame: `SFM_INTERNAL` 을 명시적으로 만든다

독립 SfM 의 출력은 **scale 까지 임의인 similarity frame** 이다. 이것을 처음부터 `TLS_GLOBAL` 이나
`LOCAL_METRIC` 이라고 부르지 않는다.

기존 `SOURCE` 를 재사용하지 **않는** 이유는 이름 취향이 아니라 문의 모양 때문이다. `SOURCE` →
`TLS_GLOBAL` 의 유일한 문인 `SourceFrameConfig` 는 `explicit_identity` / `explicit_transform` 두
모드이고 `se3()` 를 돌려준다 (`dataset/build_config.py:30-63`). 즉 **선언이며 rigid 다**. 임의
scale 의 재구성을 `SOURCE` 로 부르는 순간, `mode: explicit_identity` 한 줄로 "이 파일의 좌표가 곧
측량 기준" 이라고 **측정 없이** 선언할 수 있게 된다. 그것이 Phase 3 가 막아야 할 바로 그 사고다.

```
SFM_INTERNAL          독립 SfM 의 자기 좌표 — 임의 scale, 임의 원점
      │  측정된 Sim(3), registration artifact 에 근거와 품질이 함께 남는다
      ▼
TLS_GLOBAL            측량 좌표, m
      │  기존 규칙 그대로: SE(3), translation-only baseline, scale 1
      ▼
LOCAL_METRIC          학습 입력 좌표, 1 unit = 1 m
```

규칙:

* `SFM_INTERNAL` 은 `Frame` 에 값을 하나 더한다. 코드에서 frame 은 문자열로 다루고 `Frame.X` 참조가
  현재 0 건이므로 파급은 작다 — `core/frames.py:23` 과 frame 을 열거하는 소수의 `Literal` 뿐이다.
* **`SFM_INTERNAL` 클라우드는 metric 을 요구하는 어떤 소비자에도 들어갈 수 없다.** 기존 소비자들은
  `TLS_GLOBAL`/`LOCAL_METRIC` 을 요구하므로 별도 조치 없이 거부된다 (fail-closed by construction).
* `SFM_INTERNAL` 에서 나가는 유일한 출구는 **측정된 Sim3** 이다. `SourceFrameConfig` 의 선언 문은
  `SFM_INTERNAL` 을 받지 않는다.
* Phase 3A 산출물에는 `TLS_GLOBAL` / `LOCAL_METRIC` 문자열이 등장하지 않는다 (Phase 0B 와 같은 규칙).
* **ARCHITECTURE §3 은 이번 C0 에서 함께 고친다.** 그 문서가 `SOURCE` 를 "스캐너 로컬 / SfM 임의"
  라고 정의하고 있었기 때문에, 이 계약만 바꾸면 source of truth 가 둘이 된다. §3 의 프레임 그림과
  §14 결정 이력을 지금 갱신하고, `Frame` enum 에 값이 들어가는 것은 Phase 3A 로 남긴다 — 결정의
  기록이 먼저이고 구현이 뒤따른다.

### AD-2 — TLS registration/evaluation leakage (BLOCKING, 이번 C0 의 핵심 결정)

image-only SfM 은 metric scale 이 없다. TLS 로 Sim3 를 fit 하면 scale 과 정렬을 얻지만, **같은 TLS
점으로 정렬을 맞추고 그 점에 정확도를 재면 평가가 오염된다.**

Phase 3 는 **두 모델을 모두 허용하되, 어느 쪽인지 artifact 가 말하게 한다.** 이 구분은 새 어휘가
아니라 이미 있는 `Scale.basis` (`core/manifest.py:133`) 로 표현한다.

| scale basis | 정합 근거 | TLS holdout | 허용되는 주장 |
|---|---|---|---|
| **`known_target`**, TLS ICP 없음 (선호) | 측량 타깃·기준선 등 **TLS 가 아닌 독립 metric 증거**뿐 | 전체를 평가에 쓸 수 있다 | `geometry_accuracy`, `volume_accuracy` 가능 |
| **`known_target`** + 선언된 TLS 부분집합으로 ICP | 타깃 + **그 TLS 부분집합** | 그 부분집합과 **겹치지 않는** 구간만 | support ∩ holdout = ∅ 일 때만 claim |
| **`sim3_to_tls`** (허용, 조건부) | **선언된 registration support 집합**의 TLS 기하 | support 와 **겹치지 않는** 구간만 | support ∩ holdout = ∅ 일 때만 claim, 아니면 거부 |
| 그 외 (타깃 없음, **또는 전체 TLS 클라우드 ICP**) | 평가 기준 클라우드 자체 | — | **diagnostic 전용**, 영구히 claim 불가 |

**`basis` 는 scale 의 출처일 뿐 pose 의 출처가 아니다.** 독립 타깃으로 scale 을 얻었더라도 그 뒤
전체 TLS 클라우드에 ICP 를 돌리면 **최종 `T_tls_from_sfm` 은 평가 기준 클라우드를 보고 최적화된
것**이다. 그 상태로 같은 클라우드에서 accuracy 를 재면 leakage 다. 그래서 support 는 basis 가 아니라
**최종 변환을 움직인 기하 전체**로 정의한다: ① 초기 Sim3 의 대응과 ② ICP 의 target 의 **합집합**
(§7 `support_ranges_m`). 전체 TLS 로 ICP 를 돌렸다면 support 는 사실상 TLS 전체이므로 disjoint 한
holdout 이 남지 않고, `known_target` 이어도 결과는 diagnostic 이다. ICP 를 claim 경로에서 쓰려면
target 을 **선언된 부분집합**으로 제한해야 한다.

강제 조건:

1. **정합에 무엇을 썼는지 남는다.** `RegistrationRecord` (§7) 가 초기 Sim3 의 support 와 ICP 의
   support 를 **각각** 기록한다: 종류(타깃 CSV / TLS 부분집합), 파일 digest, **chainage 구간**,
   대응 개수, inlier, residual. 둘의 합집합이 claim gate 가 보는 support 다.
2. **겹침을 판정할 수 있다.** support 구간(①∪②)과 `split.geometry_holdout.chainage_ranges_m` 의
   교집합을 계산할 수 있어야 한다. 계산할 수 없으면 (support 구간 미기록, 또는 ICP 를 돌렸는데
   `icp_support` 가 비어 있음) 그것 자체가 거부 사유다.
3. **겹치면 fail closed.** 겹친 상태로 `geometry_accuracy` / `volume_accuracy` 를 내지 않는다.
   숫자를 죽이는 것이 아니라 **claim 을 죽인다** — 같은 숫자를 `geometry_diagnostic` 으로는 낼 수 있다.
4. **diagnostic 정렬과 claim 정렬을 구분한다.** 전체 클라우드 ICP 는 "그림이 맞는지 보는" 용도로
   유효하고, 그 결과로 만든 숫자는 **basis 와 무관하게** 영구히 diagnostic 이다.
5. **비교는 같은 평가 영역에서 한다.** TLS-assisted GS 와 image-only GS 를 비교할 때 holdout,
   section 파라미터, 적분 구간이 같아야 한다 — Phase 1C/2 의 `eval/volume/paired.py` 규칙(같은 grid,
   공통 구간만)을 그대로 쓴다.

이 결정은 Phase 3B 에서 코드가 된다. 새 알고리즘은 없다: `diagnose` 가 이미 내는 숫자에 **support
기록과 겹침 판정**을 붙이고, `eval/protocol.py:75` 의 video 규칙을 확장하는 일이다.

#### AD-2.1 — 지금 코드에 있는 leakage 경로 (Phase 3B 가 닫아야 할 목록)

오늘 **활성** 인 누수는 없다. image-only dataset 빌더가 아예 없기 때문이다. 아래는 전부 **잠재**이고,
Phase 3B 가 그 빌더를 쓰는 순간 실제가 된다. 감사에서 확인한 것만 적는다.

1. **`source="tls"` 하드코딩이 video 게이트를 통째로 우회한다.** `dataset/materialize.py:755`·`:768`.
   Phase 3 가 새 빌더 대신 `from-e57` 를 재사용하면 manifest 가 `source="tls"` 라고 말하게 되고,
   그러면 `core/manifest.py:320` 과 `eval/protocol.py:74-83` 의 **video 정합 요구가 둘 다 적용되지
   않는다**. image-only 재구성이 정합 기록 없이 metric claim 을 받는다. 가장 먼저 닫아야 할 하나.
2. **holdout 선언 요구가 `sfm_sparse` 에서 건너뛰어진다.** `eval/protocol.py:109` 는
   `if missing and init.source == "tls"` 다. image-only dataset 은 `init.source="sfm_sparse"` 이므로
   holdout 구간을 init 제외 목록에 선언하지 않아도 거부되지 않는다.
3. **정합 기준이 학습 초기화 클라우드를 가리키고 있다.** `configs/dataset/video.yaml:28` 과
   `video360.yaml:36` 의 `register.reference_tls` 는 동반 TLS dataset 의 **`init_points.ply`** —
   즉 그 TLS 모델을 학습 초기화한 바로 그 점들이다. 아직 아무도 읽지 않지만, 쓰인 대로 배선하면
   평가용이 아니라 학습 초기화 기하에 정합하게 된다. 정합 기준은 **평가측 TLS 산출물**이어야 한다.
4. **init 파일 경로가 자유롭고 dataset hash 밖으로 나갈 수 있다.** `manifest.initialization.file` 은
   dataset 디렉토리에 붙는 임의 상대경로이고 `core/manifest.py:363` 은 존재 여부만 본다. 반면
   `train/runner/base.py:35` 의 dataset hash 는 리터럴 `init_points.ply` 만 glob 한다. `../raw/tls_full.ply`
   를 가리키면 학습 초기화로 읽히면서 dataset hash 에는 잡히지 않는다.
5. **init 클라우드의 출처를 확인하는 코드가 없다.** `sfm_sparse` 라고 선언하고 TLS PLY 를 놓아도
   모든 소비자가 믿는다 (`golden_gate.py:218-233` 은 frame 과 bbox 만, `train/staging.py:113` 은
   frame 이 `UNKNOWN` 이어도 통과).
6. **`sparse/0/points3D.txt` 는 오늘 TLS 기하의 두 번째 사본이다** (`materialize.py:675-686`), 그리고
   manifest 에는 points3D 의 출처를 적는 칸이 없다. image-only 경로에서는 여기가 SfM 구조여야 한다.
7. **staging 은 언제나 init 파일로 points3D 를 대체한다** (`train/staging.py:111`, `use_init_points` 는
   CLI 에서 끌 수 없다). 반대로 끄면 `init_source="points3D.txt"` 로 기록되는데, 이 저장소가 만들 수
   있는 모든 dataset 에서 그 파일도 TLS 다 — 즉 "TLS 로 초기화하지 않았다" 고 기록된 run 이 TLS 로
   초기화된다.
8. **평가 기준 클라우드의 identity 가 어디에도 안 남는다.** `eval/geometry/evaluate.py` 는 `--tls-ply`
   를 자유 경로로 받아 frame 과 chainage 만 보고, `GeometryReport` 에 기준 파일의 해시가 없다. 그래서
   같은 `raw/tls_full.ply` 가 정합 대상이자 평가 기준이어도 **어느 쪽 artifact 에도 흔적이 없다.**
9. **정합 support 를 적을 칸이 없다.** `diagnose` 는 `n_source` 만 남기고 (`diagnostics.py:52-62`),
   `Registration` 은 `extra="forbid"` 라 손으로 붙여 넣어도 support 를 표현할 수 없다.
10. **SfM 출력 디렉토리가 dataset 의 `sparse/0` 과 형태가 같다.** `sfm/base.py:59` 가 만드는
    `work_dir/sparse/0/*.txt` 는 `core/manifest.py` 가 LOCAL_METRIC 이라고 선언하는 레이아웃과
    구별되지 않는다. **임의 scale 임을 말하는 표지가 없다** — AD-1 이 필요한 이유다.
11. **360 crop 의 convention 이 기본값으로 E57 을 사칭한다.** `equirect.py:75` 의 `conv` 기본값은
    `PanoConvention()` 이고 그 `source` 는 문자열 `"E57Embedded"` 다. 보정 없이 만든 video crop 이
    E57 에서 온 것처럼 manifest 에 기록되고, `fix_intrinsics: true` 와 고정 rig 외부파라미터까지
    더해지면 **아무도 측정하지 않은 기하 구속**이 SfM 에 주어진다. golden gate 는 spherical 경로에서
    orientation 채점을 건너뛰므로 잡히지 않는다.
12. **`SfMOptions.camera_params`** (`sfm/base.py:21` → `colmap_incremental.py:25`) 는 CLI 에 없지만
    옵션 하나만 열면 TLS 로 측정한 intrinsics 를 "독립" 재구성에 못 박을 수 있고, 그 사실이 기록되지
    않는다.
13. **`ingest/e57/pose_to_colmap.py:21 stations_to_colmap`** 은 TLS station pose 와 `RingCropSpec` 으로
    완전히 포즈가 잡힌 COLMAP 모델을 만든다. "360 rig 에 초기 포즈를 주자" 는 쉬운 지름길이고, 그
    지름길은 독립 재구성이 아니다.
14. **`materialize.py:388-391 sanity_checks`** 는 카메라 중심이 TLS bounding box 밖이면 거부한다 —
    SfM 모델을 이 빌더에 통과시키면 **TLS 범위가 어떤 카메라를 받아들일지 결정**하게 된다.
15. **mask 는 학습까지 간다.** `train/runner/base.py:38` 의 dataset hash 가 `masks/**/*` 를 포함하고
    `train/staging.py:102-106` 이 staged tree 로 복사한다. 오늘 mask 는 TLS 입력이 없다 — 그 상태를
    유지해야 한다.

이 목록은 §13 의 fail-closed 표로 이어진다.

### AD-3 — SfM 증거는 artifact 여야 한다

`SfMResult` (`sfm/base.py:29`) 는 프로세스가 끝나면 사라진다. 남는 것은 COLMAP 산출물과 `sfm.log`
뿐이고, **어느 이미지 집합을, 어느 backend 의 어느 버전이, 어떤 옵션으로 재구성했는지** 알 수 없다.
그 상태로는 "이 dataset 은 image-only 로 만들어졌다" 를 나중에 증명할 수 없다.

Phase 3A 는 `SfmRecord` 를 만든다. 새 아키텍처가 아니라 `SurfaceRecord` / `DepthManifest` 와 **같은
모양** 이다: 디스크에 있고, 자기 identity 를 갖고, 소비자가 다시 읽어 검증한다.

### AD-4 — 전처리 증거도 artifact 여야 한다

현재 `minegs ingest video select --out` 은 결정 리스트를 dump 하지만 원본 video digest 도, 추출
설정도, record id 도 없다. Phase 3A 는 `FrameSetRecord` 로 **추출 → 선별 → (360) crop → mask** 를
하나의 계보로 묶는다.

### AD-5 — dataset 은 하나, 문만 하나 더

두 번째 schema 를 만들지 않는다. `materialize.py` 가 하드코딩한 `source="tls"` /
`initialization.source="tls"` 를 **경로에 따라 결정되도록** 열고, image-only 경로에서는

* `source`: `video` 또는 `video360`
* `initialization.source`: `sfm_sparse`
* `init_points.ply`: **SfM sparse 점**을 측정된 Sim3 로 TLS_GLOBAL → LOCAL_METRIC 으로 옮긴 것

이어야 한다. 그리고 이것은 **선언이 아니라 검증 가능해야 한다**: dataset 은 자신의 init 클라우드가
어느 `SfmRecord` 에서 나왔는지 기록하고, 빌더는 그 결속을 다시 확인한다. TLS 는 이 경로에서
registration/evaluation 증거이지 training initialization 이 아니다.

### AD-6 — claim 경계

image-only dataset 은 기본적으로 `geometry_diagnostic` 이다. `geometry_accuracy` /
`volume_accuracy` 로 올라가려면 **전부** 충족해야 한다.

1. `RegistrationRecord` 가 있고 품질 게이트를 통과한다 (§7).
2. AD-2 의 leakage 규칙을 통과한다.
3. `scale.basis` 가 무엇이든 **support ∩ holdout = ∅** 이다. `known_target` 은 *scale* 의 출처를
   말하지 pose 의 출처를 말하지 않으므로, 타깃으로 scale 을 잡았더라도 TLS 로 pose 를 refine 했다면
   그 TLS 가 support 다 (AD-2). TLS support 가 전혀 없으면 support 는 빈 집합이고 overlap 도 없다.
4. Phase 1A/1B/1C 사슬을 그대로 통과한다 — 검증된 `minegs_render` depth 에서 나온 verified surface,
   재현되는 sections, gap-safe volume. **Gaussian center 를 surface 로 쓰지 않는다.**
5. 학습이 holdout 이미지·구간을 보지 않았다 (기존 `split` / `init.excluded_chainage_ranges_m` 규칙).

하나라도 불충분하면 숫자는 나오되 claim 은 나오지 않는다.

---

## 4. Image / 360 input 계약

일반 영상과 360 영상은 **다른 입력**이다. 하나의 전처리인 척하지 않는다.

### 4.1 일반 영상 / 이미지 집합

```
video (또는 이미지 디렉토리)
 → frame 추출 (fps, scale, start/duration)     … 설정과 원본 digest 가 기록된다
 → blur / 중복 선별                             … 결정이 프레임별로 기록된다 (삭제하지 않는다)
 → (선택) mask                                  … 생산 경로가 기록되고 COLMAP 에 전달된다
 → SfM 입력 이미지 집합
```

* 카메라는 하나이고 intrinsics 는 SfM 이 추정한다 (`fix_intrinsics: false` 가 기본).
* 프레임 선별은 **파일을 지우지 않는다**. 어떤 프레임이 왜 빠졌는지가 증거다.

### 4.2 360 영상

```
equirectangular video / 이미지
 → frame 추출
 → blur / 중복 선별 (파노라마 수준)
 → 결정론적 ring crop (N yaw × M pitch, 합성 K)
 → crop ↔ parent frame ↔ (yaw, pitch, K) 결속이 artifact 에 남는다
 → nadir mask (삼각대·작업자)
 → COLMAP rig (같은 parent frame 의 crop 들이 한 rig)
 → SfM (fix_intrinsics: true)
```

* crop 의 intrinsics 는 합성이므로 정확히 알려져 있다 (`RingCropSpec.K()`).
* **crop 의 orientation 은 파일 이름이나 인덱스가 아니라 명시적 기록이 증거다.** 현재
  `rig_config_json` 은 `image_prefix = "p0y03/"` 같은 디렉토리 규약으로 회전을 결속한다
  (`rig.py:46`). rig_config 안의 회전은 명시적이지만 **그 디렉토리에 실제로 그 yaw 로 렌더된 crop 이
  들어 있는지는 아무도 확인하지 않는다.** Phase 3A 는 crop 마다 `(parent_frame_id, yaw_deg,
  pitch_deg, K, digest)` 를 기록하고, rig 생성은 그 기록에서 파생시킨다. 이름은 편의이고 기록이
  증거다.
* 한 parent frame 의 crop 들은 광학 중심을 공유한다 — rig 의 `cam_from_rig` 는 회전만, translation 은 0.

---

## 5. 전처리 artifact — `FrameSetRecord`

SfM 에 들어가는 이미지 집합 하나를 설명하는 디스크 artifact. 기존
`ProvenanceRecord` / `sha256_tree` 를 재사용한다.

| 필드 | 내용 |
|---|---|
| `frameset_id` | 이 집합의 identity |
| `kind` | `video` \| `video360` \| `image_set` |
| `source` | 원본 파일/디렉토리 이름과 **digest** (video 는 파일 digest) |
| `extraction` | fps, scale, start/duration, ffmpeg argv, ffmpeg 버전 |
| `selection` | 프레임별 `(name, blur, hash, keep, reason)` + 임계값 |
| `crops` | 360 일 때: `RingCropSpec` + crop 별 `(parent_frame, yaw, pitch, K, digest)` |
| `masks` | mask 생산 방식(nadir/box·파라미터)과 파일 digest, 어느 이미지에 대응하는지 |
| `images` | SfM 에 실제로 들어가는 이미지 목록과 digest, 집합 digest |
| `frame` | `SFM_INTERNAL` 이전 단계이므로 frame 주장 없음 |

규칙: 선별에서 빠진 프레임도 **기록에 남는다**. mask 는 이미지 이름과 **대응이 확인된 것만** 유효하다
(COLMAP 은 이름이 어긋난 mask 를 조용히 무시한다).

---

## 6. SfM artifact 와 frame semantics — `SfmRecord`

| 필드 | 내용 |
|---|---|
| `sfm_id` | identity |
| `frameset_id` + `images_sha256` | 무엇을 재구성했는지 (재확인 가능) |
| `backend` / `backend_version` | `colmap_global` \| `colmap_incremental`, 실제 `colmap --version` 출력 |
| `commands` | 실행된 argv 목록 (구성된 것이 아니라 실행된 것) |
| `options` | matcher, camera model, fix_intrinsics, rig_config digest, masks 사용 여부 |
| `model` | `sparse/0` 의 digest, 등록 이미지 수, 3D 점 수, 카메라 모델/파라미터 |
| `components` | COLMAP 이 만든 sparse model 개수. **1 이 아니면 선택은 명시적이어야 한다** |
| `frame` | `SFM_INTERNAL` |
| `metric_state` | `arbitrary_scale` — 이 재구성은 metric 이 아니다 |
| `substitution` | SfM 이 대체 구현으로 실행되었는가 (`real_sfm_execution: false`) |

규칙:

* **`sparse/0` 하드코딩을 끝낸다.** component 가 여럿이면 어느 것을 쓰는지 명시적으로 기록하고,
  기본값은 "여러 개면 거부" 다. 조용히 0 번을 집지 않는다.
* `SfmRecord` 없이 만들어진 sparse model 은 Phase 3 의 어떤 metric 경로에도 들어갈 수 없다.
* `metric_state: arbitrary_scale` 은 장식이 아니다. 이 값이 `registered_metric` 으로 바뀌는 유일한
  방법은 §7 의 registration 이다.

---

## 7. Metric registration 계약 — `RegistrationRecord`

```
SFM_INTERNAL sparse / 포인트
      │  ① 초기 Sim(3)  : 타깃 대응 (known_target) 또는 선언된 TLS support (sim3_to_tls)
      │  ② SE(3) ICP    : scale 을 바꾸지 않는 정밀화 (선택)
      │  ③ diagnostics  : scale, rmse, median, p90, inlier_ratio, n
      ▼
TLS_GLOBAL
```

| 필드 | 내용 |
|---|---|
| `registration_id` | identity |
| `sfm_id` | 무엇을 정합했는지 |
| `basis` | `known_target` \| `sim3_to_tls` |
| `initial_support` | ① 에 쓴 것: 타깃 CSV digest **또는** TLS 파일 digest + 사용한 부분집합의 정의 |
| `initial_support_ranges_m` | ① 의 support 가 덮는 chainage 구간 |
| `icp_support` | ② 에 쓴 target 기하: TLS 파일 digest + 부분집합의 정의 (ICP 를 돌렸다면 필수) |
| `icp_support_ranges_m` | ② 의 support 가 덮는 chainage 구간 |
| `support_ranges_m` | 위 둘의 **합집합**. claim gate 가 holdout 과 겹침을 판정하는 값 |
| `T_tls_from_sfm` | 측정된 Sim3 (scale 포함) |
| `icp` | 사용 여부, `converged`, iterations, max_dist |
| `diagnostics` | 기존 `RegistrationDiagnostics` 그대로 |
| `quality_gate` | 통과 여부와 어떤 기준으로 판정했는지 |

규칙:

* **선언 금지.** `SFM_INTERNAL → TLS_GLOBAL` 은 언제나 측정이다. `SourceFrameConfig` 의
  `explicit_identity` 는 이 경로에서 거부된다.
* **support 는 최종 변환을 움직인 모든 기하다.** ① 의 대응만이 아니라 ② 의 ICP target 까지
  포함한다 — ICP 는 target 클라우드를 보고 transform 을 계속 최적화하므로, ICP 에 들어간 TLS 는
  정합 근거이지 무관한 참조가 아니다. `basis` 가 무엇이든 `support_ranges_m` 은 둘의 합집합이고,
  claim gate 는 그 합집합으로 판정한다 (§AD-2).
* **ICP 는 scale 을 바꾸지 않는다** (`rigid_icp.py:58`, `with_scale=False`). 이것은 유지되는 불변식이고
  테스트로 고정한다.
* **미수렴 ICP 는 claim 경로에서 거부**된다. 현재는 `converged=False` 여도 결과가 반환된다.
* **RANSAC 전체 fallback 금지.** `align_correspondences` 는 inlier 가 부족하면 전체 점으로 fit 한다
  (`initial_alignment.py:60`). claim 경로에서는 그 fallback 이 일어났다는 사실이 기록되고 거부된다.
* **`rmse_m` 단독 신뢰 금지.** `diagnose` 의 rmse 는 inlier 에 대해서만 계산된다
  (`diagnostics.py:52`). 게이트는 `inlier_ratio` 와 함께 판정한다.
* **임계값은 이번 C0 에서 정하지 않는다.** 숫자(최소 inlier_ratio, 최대 rmse, 최소 대응 수)는
  **pilot / commissioning 데이터 또는 pre-G2 관측**으로 정하고 **freeze 한 뒤**, claim-bearing G2
  에서는 바꾸지 않는다. 즉 threshold 를 정하는 데이터와 claim 을 만드는 데이터는 같지 않다 —
  결과를 보고 기준을 맞추면 그 기준은 아무것도 거르지 못한다. 그 전까지는 **게이트의 형태만**
  계약이고, 값이 없으면 claim 은 나오지 않는다 (fail closed). 임의 숫자를 지금 발명하지 않는다.

### 7.1 진단이 잡는 것과 잡지 못하는 것

잡는다: 큰 잔차, 낮은 inlier 비율, 뒤집힌 scale, 대응 부족.
**잡지 못한다**: 갱도처럼 축 방향으로 near-degenerate 한 형상에서 축을 따라 미끄러진 정합(국소적으로
좋고 전역적으로 틀린 해), support 가 한 구간에 몰려 있을 때의 외삽 오차, mirrored 해(Umeyama 의 det
보정이 막지만 대응 자체가 잘못된 경우는 아니다). 그래서 `support_ranges_m` 이 진단의 일부다 — 어디를
근거로 맞췄는지 모르면 어디까지 믿을 수 있는지도 말할 수 없다.

---

## 8. 기존 dataset 계약으로의 변환

`minegs dataset from-sfm` (가칭) 이 하는 일:

```
SfmRecord + RegistrationRecord + FrameSetRecord
 → sparse/0      : SfM 모델을 LOCAL_METRIC 으로 옮겨 기록 (카메라·이미지·점)
 → images/       : FrameSet 의 이미지 (hardlink/copy, 기존 규칙)
 → masks/        : 있으면 그대로
 → init_points.ply : **SfM sparse 점**에서 생성 (voxel/max_points 는 기존 설정 재사용)
 → centerline.csv  : 설계 중심선 또는 추출 (기존 규칙)
 → manifest.json   : source=video|video360, initialization.source=sfm_sparse,
                     scale.basis=known_target|sim3_to_tls, registration=<diagnostics>,
                     T_tls_from_local (기존 규칙: SE3, translation-only baseline)
```

규칙:

* dataset schema 를 포크하지 않는다. 기존 `dataset validate` 와 `eval protocol` 은 그대로 돈다.
* **Golden Gate 는 그대로 돌지 않는다.** `dataset/golden_gate.py:118` 은 `tls_station` capture group 이
  없으면 거부한다 — 그 게이트는 "각 station 의 자기 스캔을 그 station 의 이미지에 투영해 한 공간임을
  보인다" 는 TLS 전용 증거다. image-only dataset 에는 station 스캔이 없으므로 이 게이트는 **적용
  불가이며, 통과했다고 말해서도 안 된다**. 대신 Phase 3B 가 같은 질문("카메라와 기하가 한 물리 공간에
  있는가")에 답하는 image-only 판을 만든다: (i) SfM 자체의 reprojection 증거, (ii) **등록된** TLS
  reference 를 SfM 카메라에 투영한 overlay — 이것은 TLS 를 *증거*로 쓰는 것이지 initialization 으로
  쓰는 것이 아니다 — 그리고 (iii) `real_data_validation_status` 는 여전히
  `pending_human_inspection` 이다. 자동 점수가 사람의 확인을 대신하지 않는다.
* **`init_points.ply` 는 TLS 에서 오지 않는다.** 그리고 그것은 선언이 아니라 확인이다: manifest 는
  init 클라우드가 파생된 `sfm_id` 를 기록하고, 빌더와 검증기는 그 결속을 다시 확인한다.
* `train/staging.py:111` 은 `init_points.ply` 로 `points3D` 를 대체하고 track 을 비운다. image-only
  경로에서는 SfM track 을 보존하는 편이 나을 수 있다 (Phase 4 `depth_loss` 와도 얽힌다). **이번
  C0 에서는 결정하지 않는다** — §16 의 열린 질문이다.
* capture group 어휘도 이미 있다: `core/manifest.py:30 GroupType` 은 `tls_station` 외에
  `trajectory_segment` / `camera_rig` / `mobile_mapping_segment` 를 갖는다. 일반 영상은
  `trajectory_segment`, 360 ring 은 `camera_rig` 다 — 새 타입을 만들지 않는다.
* `T_tls_from_local` 은 여전히 SE(3) 다. scale 은 registration 에서 이미 끝났다.

---

## 9. Provenance chain

```
video/이미지 (digest)
  → FrameSetRecord      (추출 설정, 선별 결정, crop 결속, mask)
  → SfmRecord           (backend+버전+명령, 이미지 집합, 모델 digest, SFM_INTERNAL/arbitrary_scale)
  → RegistrationRecord  (basis, support+구간, 측정된 Sim3, ICP, diagnostics, gate)
  → dataset             (dataset_id/hash, source=video*, init=sfm_sparse+sfm_id, registration)
  → run → depth → surface → sections → volume     (Phase 0D/1A/1B/1C 그대로)
  → Phase 3 비교 report
```

각 단계는 **앞 단계의 identity 를 다시 읽어 확인**한다. Phase 2 의 규칙을 그대로 따른다: 주장은
읽는 것이 아니라 다시 도출하는 것이고, fingerprint 는 원장에서 복사하지 않는다.

---

## 10. Claim 경계 요약

| 상황 | 숫자 | claim |
|---|---|---|
| SfM 만 있고 registration 없음 | 없음 (metric 아님) | 없음 |
| registration 있으나 품질 게이트 미달 | diagnostic | 없음 |
| `sim3_to_tls`, support ∩ holdout ≠ ∅ | diagnostic | **없음** |
| `sim3_to_tls`, support ∩ holdout = ∅, 게이트 통과 | claim 가능 | `geometry_accuracy`, `volume_accuracy` |
| `known_target`, TLS support 없음, AD-2 leakage gate + 품질 게이트 통과 | claim 가능 | `geometry_accuracy`, `volume_accuracy` |
| `known_target`, 선언된 TLS 부분집합 ICP, support ∩ holdout = ∅, 두 게이트 통과 | claim 가능 | `geometry_accuracy`, `volume_accuracy` |
| `known_target` + 전체 TLS ICP | diagnostic | **없음** (basis 는 pose 의 출처를 말하지 않는다) |
| 위 모두 + 검증된 surface 사슬 없음 | diagnostic | 없음 |
| 합성 데이터 / 대체 SfM | 구조 검증 | **어떤 과학적 claim 도 없음** |

---

## 11. Structural test 전략

CI 에는 COLMAP 도 ffmpeg 도 GPU 도 없다. Phase 2 가 trainer/renderer 를 대체하고 **그 사실을
기록했던** 방식을 그대로 쓴다.

**Phase 3 가 새로 추가하는 substitution seam 은 SfM 하나다.** 그러나 3C 의 전 구간 게이트는
image-only dataset → 학습 → depth → surface → geometry/section/volume 까지 도는 것이므로, **Phase 2
의 trainer·renderer 대체를 그대로 함께 쓴다.** ffmpeg 가 없으면 프레임 추출도 대체된다. 즉 3C 에서
동시에 대체되는 것은 하나가 아니라 셋 또는 넷이고, 문서가 "SfM 하나뿐" 이라고 말하면 그 게이트가
무엇을 증명하는지 잘못 말하는 것이 된다.

| seam | 언제 | 기록 |
|---|---|---|
| SfM (신규, Phase 3) | CI 에 COLMAP 없음 | `real_sfm_execution: false` — `SfmRecord` 와 report |
| trainer (Phase 2) | CI 에 GPU·gsplat 없음 | `real_gpu_execution: false` |
| renderer (Phase 2) | CI 에 CUDA 없음 | `real_renderer_execution: false` |
| frame extraction | CI 에 ffmpeg 없음 → 파일 복사 | 추출 설정과 대체 사실을 `FrameSetRecord` 에 |

규칙:

* 모든 seam 은 **Python 에서만** 주입된다. CLI 에는 어떤 seam 도 여는 플래그를 만들지 않는다.
* 모든 대체 사실은 artifact 와 report 에 남고, 하나라도 대체되었으면 그 실행은 **어떤 과학적
  claim 도 만들지 않는다**. 구조 검증이지 G2 가 아니다.
* 그 외는 실제 코드로 돈다: 실제 crop 리샘플, 실제 선별 지표, 실제 rig 구성, 실제 COLMAP 모델 IO,
  실제 Umeyama/ICP/diagnostics, 실제 dataset 빌더·validator·protocol judge, 실제 Phase 1A/1B/1C 사슬.
* 합성 입력은 기존 `core/synthetic.py` 의 터널과 렌더 경로에서 만든다 — 파노라마를 만들고, 거기서
  ring crop 을 잘라 "360 영상 프레임" 으로 쓰면 crop→rig→SfM 입력 경로 전체가 실제 코드로 검증된다.

최소 구조 테스트 (Phase 3C 에서 확정):

| # | 무엇을 고정하는가 |
|---|---|
| S1 | `SFM_INTERNAL` 클라우드는 metric 소비자에 들어가지 못한다 |
| S2 | registration 없는 image-only dataset 은 metric claim 을 받지 못한다 |
| S3 | support ∩ holdout ≠ ∅ 이면 claim 이 거부된다 (숫자는 diagnostic 으로 남는다) |
| S3b | `known_target` 이어도 전체 TLS ICP 를 거치면 claim 이 거부된다 (support 는 ①∪②) |
| S4 | `init_points.ply` 가 SfM 에서 오지 않으면 image-only 빌드가 거부된다 |
| S5 | crop 의 orientation 기록과 실제 crop 이 어긋나면 거부된다 |
| S6 | ICP 가 scale 을 바꾸지 않는다 |
| S7 | 미수렴 ICP / RANSAC 전체 fallback 은 claim 경로에서 거부된다 |
| S8 | sparse component 가 여럿이면 명시적 선택 없이는 거부된다 |
| S9 | mask 이름이 이미지와 어긋나면 조용히 무시되지 않고 거부된다 |
| S10 | TLS-assisted 와 image-only 비교가 같은 grid·공통 구간에서만 이뤄진다 |
| S11 | 대체된 seam 이 하나라도 있으면 report 가 그것을 전부 드러내고 claim 이 나오지 않는다 |

---

## 12. Real G2 정의

Phase 3 G2 는 **실측 데이터로만** 성립한다.

필요한 것: 실제 갱도의 영상/360 영상, 실제 COLMAP 실행, 실제 GPU 학습과 렌더, 실제 TLS reference,
그리고 사람이 눈으로 본 결과.

G2 판정 항목:

1. image-only 재구성이 TLS reference 에 등록되고, registration 품질이 기록된다.
2. 등록된 image-only GS 의 `geometry_accuracy` / `volume_accuracy` 가 leakage 없이 산출된다.
3. **같은 평가 조건**(같은 holdout, 같은 section 파라미터, 공통 적분 구간)에서 TLS-assisted GS 와
   image-only GS 를 비교한 수치가 하나의 report 에 남는다.
4. `human_visual_review_status` 는 사람이 본 뒤에만 바뀐다. minegs 는 절대 `pass` 를 쓰지 않는다.

그 전까지의 표현은 고정이다:

> Phase 3 image/360 independent reconstruction path is <구현 상태>.
> Real-data scientific validation remains NOT VALIDATED.
> Phase 3 G2 remains PENDING.

합성 SfM 결과를 G2 라고 부르지 않는다.

---

## 13. Fail-closed 목록

| 상황 | 동작 |
|---|---|
| ffmpeg / COLMAP 없음 | `MissingDependencyError` (기존 동작 유지) |
| SfM 이 모델을 못 냄 / 등록 이미지가 기준 미만 | 실패 |
| sparse component 가 여럿 | 명시적 선택이 없으면 거부 |
| rig_config 를 지정했는데 파일이 없음/깨짐 | 거부 |
| mask 디렉토리를 줬는데 이미지 이름과 대응하지 않음 | 거부 (조용한 무시 금지) |
| crop 기록과 실제 crop digest 불일치 | 거부 |
| `SFM_INTERNAL` 클라우드가 metric 소비자에 도달 | 거부 |
| `SourceFrameConfig` 로 SfM 출력을 TLS_GLOBAL 로 선언 | 거부 |
| registration 없음 / 품질 지표 없음 | metric claim 거부 (기존 `protocol.py:79`) |
| registration 게이트 미달 | claim 거부, diagnostic 유지 |
| support 구간 미기록 | claim 거부 (겹침을 판정할 수 없으므로) |
| ICP 를 돌렸는데 `icp_support` 미기록 | claim 거부 |
| 전체 TLS 클라우드로 ICP (basis 무관) | claim 거부, diagnostic 유지 |
| support ∩ holdout ≠ ∅ | claim 거부 |
| RANSAC 전체 fallback 발생 | claim 경로에서 거부 |
| ICP 미수렴 | claim 경로에서 거부 |
| `init_points` 가 `sfm_id` 와 결속되지 않음 | image-only 빌드 거부 |
| image-only dataset 에 TLS Golden Gate 를 통과했다고 기록 | 거부 (해당 게이트는 적용 불가) |
| image-only dataset 이 `source="tls"` 로 기록됨 | 거부 (video 게이트 우회, AD-2.1 §1) |
| `init.source="sfm_sparse"` 인데 holdout 구간이 init 제외 목록에 없음 | 거부 (`protocol.py:109` 의 구멍) |
| 정합 기준이 `init_points.ply` 를 가리킴 | 거부 (평가측 산출물이어야 한다) |
| `initialization.file` 이 dataset hash 밖을 가리킴 | 거부 |
| `sfm_sparse` 선언과 실제 init 클라우드의 출처 불일치 | 거부 |
| 평가 기준 클라우드의 identity 미기록 | claim 거부 (겹침을 판정할 수 없다) |
| 360 crop 의 pano convention 이 보정 없이 기본값 | 거부 (측정하지 않은 기하 구속) |
| SfM 카메라 intrinsics 가 TLS 측정값으로 고정됨 | 기록 없으면 거부 |
| TLS station pose 가 image-only 재구성의 초기 포즈로 들어감 | 거부 |
| `scale.basis` 없음 | metric claim 거부 (기존 동작) |
| 대체 SfM 으로 만든 결과 | 구조 검증 전용, claim 없음 |

---

## 14. PR 분할

### Phase 3A — Image/360 input + SfM evidence boundary

* `minegs ingest video` 정리: 360 crop 생성 경로 신설(기존 `crop_equirect` 재사용), mask 생산 경로
  연결(`write_mask` 를 실제로 부르는 길), 선별 결정의 identity.
* `FrameSetRecord`, `SfmRecord` 도입. `sparse/0` 하드코딩과 다중 component 처리.
* 눈에 보이는 fail-open 정리: `--mapper` 값 검증, dead field `SfMOptions.mapper`, 비재귀 glob,
  `--output_path` 디렉토리 생성, vocab tree 없는 `loop_detection`, crop 레이아웃과
  `single_camera_per_folder` 의 모순.
* `SFM_INTERNAL` frame 도입과 fail-closed 경계.
* **metric 주장 없음.** 이 PR 이 끝나도 image-only dataset 은 만들 수 없다.

### Phase 3B — Metric registration + dataset materialization

* **`minegs eval register` 의 `SE3 @ Sim3` 오류를 먼저 고친다.** 이 명령은 지금 한 번도 성공한 적이
  없으므로, 3B 의 첫 커밋은 버그 수정과 그 버그를 고정하는 테스트다.
* `diagnose` 에 실제 테스트를 붙인다 — 상수 stub 이 통과하지 못하도록.
* 측정된 Sim3 를 **실제로 적용**하는 지점을 하나로 정한다: dataset materialization 에서 한 번
  (`SFM_INTERNAL` → `TLS_GLOBAL` → `LOCAL_METRIC`). 평가 시점에 변환하지 않는다.
* `RegistrationRecord`: support·구간·gate·측정된 Sim3 를 artifact 로.
* `align_correspondences` fallback / 미수렴 ICP / rmse 단독 판정의 fail-closed 처리.
* leakage 규칙(AD-2)과 `protocol.py` 확장.
* `minegs dataset from-sfm`: 기존 dataset 계약으로 변환, `init_points` 는 SfM 에서.
* image-only 판 Golden Gate (TLS station overlay 가 아니라 SfM reprojection + 등록된 TLS overlay).

### Phase 3C — Independent reconstruction structural gate + G2 비교

* image-only dataset → 학습 → depth → surface → geometry/section/volume 구조 게이트.
  신규 대체는 SfM 하나지만, 이 구간은 Phase 2 의 trainer·renderer 대체 위에서 돈다 (§11 표).
* TLS-assisted vs image-only 를 공통 구간에서 비교하는 report.
* real-data G2 runbook.

**왜 이 분할인가.** 3A 와 3B 의 경계는 "metric 주장이 시작되는 지점" 이다. 3A 가 끝나도 아직
`SFM_INTERNAL` 이고, 그래서 3A 를 잘못 만들어도 틀린 과학적 숫자가 나올 수 없다. 3B 는 그 경계를
넘는 유일한 PR 이고 leakage 결정 전부가 여기에 모인다. 3C 는 실행 증거와 비교이며, Phase 2 가
증명했듯이 구조 게이트는 앞 단계가 고정된 뒤에 붙여야 한다.

reality audit 결과 3A 를 더 쪼갤 이유는 보이지 않는다 — 360 crop·mask·SfM record 는 모두 `FrameSet`
→ `SfmRecord` 라는 한 계보에 속하고, 따로 내면 중간 상태의 artifact 를 두 번 설계하게 된다. 다만
3B 는 실제 구현 중에 (i) registration artifact + fail-closed 와 (ii) dataset 변환으로 갈라질 수 있다.
그때는 이유를 적고 분리한다.

---

## 15. Definition of Done

### C0 (이 문서)

1. `docs/PHASE3_CONTRACT.md` 가 존재하고 §1–§15 를 담는다.
2. reality audit 이 실제 호출 경로에 근거한다 (file:line).
3. TLS registration/evaluation leakage 결정이 명시되어 있다 (AD-2).
4. SfM frame 결정이 명시되어 있다 (AD-1).
5. ROADMAP 의 Phase 3 서술이 audit 결과와 어긋나지 않는다.
5b. ARCHITECTURE 가 AD-1 과 어긋나지 않는다 — frame 그림, §7 정합, §14 결정 이력.
6. 구현은 시작하지 않는다. 이 문서 + stale docstring 정정 + ROADMAP/ARCHITECTURE 문서 정정이 전부다.
7. PR 을 열되 **merge 하지 않는다**. 독립 검토 후 Phase 3A 지시를 받는다.

### Phase 3 전체 (참고)

* 3A/3B/3C 가 각각 구조적으로 검증되고 CI 가 통과한다.
* image-only dataset 이 기존 dataset 계약을 **포크 없이** 만족한다.
* leakage 규칙이 코드로 강제되고 negative test 가 있다.
* real E57/영상 G2 는 실제 실행 전까지 **PENDING / NOT VALIDATED** 다.

---

## 16. 열린 질문 (C0 에서 닫지 않는다)

1. **image-only staging 의 track 처리.** `train/staging.py:111` 은 `init_points.ply` 로 `points3D` 를
   대체하고 image track 을 비운다. TLS 초기화에서는 옳지만, image-only 에서는 SfM 이 만든 track 이
   곧 그 재구성의 관측 증거다. 보존이 나은지, 보존이 Phase 4 `depth_loss` 설계와 어떻게 맞물리는지는
   실제 학습 결과를 한 번 본 뒤 결정한다.
2. **registration 품질 게이트의 숫자.** 최소 `inlier_ratio`, 최대 `rmse_m`, 최소 대응 수. 임의 숫자를
   지금 발명하지 않는다 — Phase 3 G2 에서 실측을 근거로 고정한다. 그 전까지 값이 없으면 claim 은
   나오지 않는다.
3. **`sim3_to_tls` support 의 최소 조건.** 구간이 분리되어 있기만 하면 되는가, 아니면 support 가
   holdout 을 기하적으로 둘러싸야 하는가(외삽 금지). 갱도의 축방향 near-degeneracy 를 감안하면
   후자가 안전하지만, 실측 배치를 보기 전에는 과도한 제약일 수 있다.
4. **일반 영상의 scale 증거.** 360 이 아닌 단일 카메라 영상에서 `known_target` 을 실제로 확보할 수
   있는지(현장에 측량 타깃이 있는지)는 운영 조건이다. 없다면 그 경로는 `sim3_to_tls` 로만 가능하고,
   holdout 분리가 유일한 방어선이 된다.
5. **COLMAP 버전 호환.** `global_mapper` / `rig_configurator` / `--FeatureExtraction.use_gpu` 등은
   문자열로만 검증되어 있다. 실제 COLMAP 과 처음 만나는 순간은 Phase 3A 이고, 거기서 플래그가 틀리면
   계약이 아니라 명령을 고친다.

---

## 17. 구현 기록 — `phase-3-image360`

§1–§16 은 C0 freeze 그대로 둔다. 이 절은 그 계약에 맞춰 실제로 구현된 것과, **구현 중에 계약이
틀렸거나 비어 있던 곳**을 기록한다. 계약이 판정 기준이므로, 어긋난 곳은 여기서 명시한다.

### 17.1 분할 변경

§14 는 3A/3B/3C 세 PR 로 나눠 두었다. Product Owner 지시로 **하나의 branch·하나의 PR** 로
구현했다. 내부 체크포인트 C1–C4 는 §14 의 경계를 그대로 따르고(C1 = 3A, C2/C3 = 3B, C4 = 3C),
각 체크포인트는 별도 commit 으로 남아 있어 순서대로 읽을 수 있다. 분할의 근거였던 "metric 주장이
시작되는 지점" 은 commit 경계로 보존된다.

### 17.2 만들어진 것

| 계약 | 구현 |
|---|---|
| §5 `FrameSetRecord` | `minegs/ingest/video/models.py`, 빌더 `.../build.py` |
| §6 `SfmRecord` | `minegs/ingest/video/sfm/models.py`, 실행 `.../sfm/run.py` |
| §7 `RegistrationRecord` | `minegs/eval/register/models.py`, 측정 `.../register/run.py` |
| §8 dataset 변환 | `minegs/dataset/from_sfm.py` |
| §7.1 image-only Golden Gate | `minegs/dataset/golden_gate_sfm.py` |
| §14(3C) 구조 게이트 | `minegs/e2e/phase3.py` + `tests/test_phase3_gate.py` |
| §14(3C) 비교 | `minegs/eval/compare/paths.py` |

CLI: `minegs ingest video frames|frameset|rig|sfm`, `minegs eval register`,
`minegs dataset from-sfm`, `minegs dataset golden-gate`(source 에 따라 분기),
`minegs eval compare-paths`. `minegs ingest video select` 는 없어졌다 — 선별 결과가 디렉토리
레이아웃이 되었으므로 독립 명령으로 남을 이유가 없다.

Phase 3 workflow 는 Phase 2 의 `Stage` 열거와 ledger 를 **그대로** 쓴다. `INGEST` 가 프레임
집합·재구성·registration 이 되고 `DATASET` 이 image-only 빌더가 될 뿐, `TRAIN`–`REPORT` 는 Phase 2
handler 그대로다. 학습·depth·surface·geometry·sections·volume 의 구현은 하나뿐이고, 두 경로가
따로 흐를 수 없다.

### 17.3 대체된 seam (§11 표의 실제 값)

| seam | 이 저장소에서 | 기록되는 곳 |
|---|---|---|
| frame extraction | `copy_extractor` — ffmpeg 없음 | `ExtractionRecord.real_execution: false` |
| SfM | 테스트 stand-in — COLMAP 없음 | `SfmRecord.real_sfm_execution: false` |
| trainer | Phase 2 stand-in — GPU 없음 | `real_gpu_execution: false` |
| renderer | Phase 2 stand-in — CUDA 없음 | `real_renderer_execution: false` |

네 개 모두 Python 에서만 주입된다. CLI 에 여는 플래그는 없다. 넷 다 report 의 maturity note 로
올라오고, `eval compare-paths` 의 `real_execution` 은 **선언된 플래그가 전부 있고 전부 참일 때만**
참이다 — 아무도 보고하지 않은 단계는 "대체되지 않았다" 가 아니라 "모른다" 이고, 모르면 거짓이다.

**REAL COLMAP EXECUTION: NOT PERFORMED.** 이 저장소에서 COLMAP 은 한 번도 실행되지 않았다.
`colmap_incremental` / `colmap_global` 의 argv 는 문자열 수준에서만 검증되어 있다(§16.5).
"SfM validated" 라고 쓸 수 있는 근거는 없다.

### 17.4 §11 의 S1–S11 이 어디에 있는가

| S | 테스트 |
|---|---|
| S1 | T1, T2 |
| S2 | T24 |
| S3 | T18 |
| S3b | T16 |
| S4 | T21 |
| S5 | T9 |
| S6 | `tests/test_eval.py` 의 registration scale 회복 + T-gate `test_registration_recovers_the_scale_nothing_told_it` |
| S7 | T15, T17, T19 |
| S8 | `run_sfm` 의 다중 component 거부 (`tests/test_cli.py`) |
| S9 | T10 |
| S10 | T29, T30 |
| S11 | `test_the_report_says_what_was_substituted_and_claims_nothing`, `test_the_comparison_refuses_to_be_read_as_a_measurement`, T34, T34b |

### 17.5 계약이 비어 있던 곳 — 구현 중 발견

1. **holdout 이 선언만 되고 제외되지 않았다.** §8 은 `init.excluded_chainage_ranges_m` 에 holdout 을
   적게 했지만, image-only 경로에서 init cloud 는 **재구성 그 자체**다. 구간의 점을 남겨두면
   holdout 이 학습에서 빼놓은 프레임으로 삼각측량된 구조를 모델에 그대로 넘겨주면서, manifest 는
   빼놓았다고 말한다. `init_points.ply` 와 `sparse/0` 를 chainage 로 걸러 넣었다. 둘 다 거른 이유는
   `stage_dataset(use_init_points=False)` 가 `sparse/0` 로 초기화할 수 있기 때문이다 — 두 경로 중
   하나만 지키는 제외는 제외가 아니다.
2. **360 crop 의 stem 이 겹쳤다.** `p0y00/v_07.png` 와 `p0y01/v_07.png` 는 Phase 1B 의 depth 이름
   규약(§stem 하나에 map 하나)에서 같은 `v_07.npy` 를 요구한다. 한쪽 렌더가 다른 쪽을 덮어쓰고 두
   view 가 같은 map 을 back-project 했을 것이다. crop 이름이 view 를 품도록 바꿨다. Phase 1B 계약은
   건드리지 않았다 — 고칠 곳은 이름을 만드는 쪽이다.
3. **frame set 이 밀항자를 잡지 못했다.** `check_frameset` 은 record 가 **적은** 이미지의 digest 만
   검사했고, SfM 은 그 목록이 아니라 `images/` 디렉토리를 glob 한다. 나중에 복사해 넣은 파일은 모든
   digest 가 맞은 채로 재구성에 들어갔다. 이제 디렉토리를 열거해 record 에 없는 이미지를 거부한다.
   §5 가 "선별이 레이아웃의 성질" 이라고 말한 것을 실제로 성질로 만든 것은 이 검사다.
4. **image-only gate 의 가시성 기준이 틀렸다.** 카메라별 하한은 긴 갱도의 올바른 재구성을 떨어뜨린다
   — 갱도에서 모든 view 는 자기 주변만 보고, 갱구의 view 는 바깥의 어둠을 본다. 잡아야 할 실패는
   "**모든** 카메라가 아무것도 못 본다" 이므로, 중앙값과 blind 비율로 판정하고 분포는 어느 쪽이든
   report 에 남긴다.

### 17.5b 독립 검토(round 1) 가 찾은 claim boundary 구멍 4건

§17.5 의 4건은 구현 중에 찾은 것이고, 아래 4건은 **첫 독립 검토**가 찾았다. 전부 "기능이 안
돌아간다" 가 아니라 **claim/provenance 를 우회할 수 있는 경로**였다. 공통 원인은 하나다 —
*결론을 다시 도출하지 않고 읽었다*.

1. **registration 의 claim 을 재도출하지 않았다.** `decide_claim()` 은 생성 시 한 번 실행되고,
   `claim_allowed` / `claim_refusals` / `support_ranges_m` 는 그 결론이다. `check_registration()`
   은 그 결론을 되읽기만 했고, 품질 게이트의 판정은 `quality_gate.json` 이라는 **record 밖 파일**
   에 있어서 재도출할 재료조차 없었다. → `QualityGate` 를 `RegistrationRecord` 안으로 옮기고,
   `check_registration()` 이 `evaluate_gate()` 와 `decide_claim()` 을 **다시 실행**해 기록된
   결론과 대조한다. 어긋나면 거부.
   덧붙여 **manifest 의 사본**이 record 와 같은지도 검사하지 않았다 — protocol judge 는 record 가
   아니라 manifest 를 읽는다. record digest 가 맞아도 manifest 쪽 `claim_allowed` 만 뒤집으면
   측정이 거부한 claim 이 허용되었다. → `CLAIM_BEARING_FIELDS` 전부를 record 와 대조한다.
2. **"숨은 TLS init 없음" 이 원본 SfM 에 묶여 있지 않았다.** `_check_init_is_sfm_geometry` 는
   `init_points.ply` 를 **같은 dataset 안의** `sparse/0` 와 비교했다. 둘 다 같은 TLS geometry 로
   바꾸면 서로 완벽히 일치하므로 통과했다. 한 주장의 사본 두 개는 그 주장의 증거가 아니다.
   → 선택된 SFM_INTERNAL model 을 `provenance/phase3/sfm_model/` 에 **번들**하고(digest 로 고정),
   거기서 측정된 Sim(3) → local origin → holdout 제외 순서로 **다시 도출**해 dataset 의 두 cloud
   와 **카메라 중심**까지 대조한다. 포즈까지 보는 이유는 점만 보면 view 를 갈아끼울 수 있기 때
   문이고, 이것이 golden gate 를 대체하지는 않는다 — 원본 재구성 자체가 어긋난 경우는 여기서
   충실히 재현되고 **눈으로 보는 쪽**에서 걸린다.
3. **`images_excluded=True` 가 실제 train split 과 연결되지 않았다.** `train_images()` 가 읽기
   시점에 걸러 주기는 하지만 chainage 를 **아는** 그룹만 거르고, 못 재는 그룹은 **남긴다**. 즉
   manifest 는 외삽 시험이라고 기록하면서 holdout 안의 그룹이 학습에 들어갈 수 있었다. CLI 에는
   플래그조차 없어 기본값 `True` 가 자동 적용되었다. → 기본값을 **`False`(복원 시험)** 로 내리고
   CLI 에 노출했으며, `True` 일 때는 빌드 시점에 holdout 과 겹치는 capture group 을
   `train_groups` 에서 **빼고**, chainage 를 못 재는 그룹이 있으면 **거부**한다. 확인할 수 없는
   제외는 제외가 아니다.
4. **`real_execution` 이 누락과 덮어쓰기를 통과시켰다.** 두 경로의 flag 를 하나의 dict 로 합쳐
   판정했기 때문에 (i) 필수 key 존재 여부를 보지 않았고 — flag 하나만 true 여도 참이 되었다 —
   (ii) image 쪽 값이 같은 이름의 TLS 쪽 값을 **덮어썼다**. 실제 G2 에서 TLS trainer 대체 사실이
   사라질 수 있었다. → 경로별 필수 목록(`REQUIRED_EXECUTION`)을 두고 **따로** 판정한다. 없는
   key 는 "모른다" 이고, 모르면 거짓이다.

부수적으로, inlier 가 하나도 없을 때 diagnostics 가 NaN 이 되고 NaN 은 JSON 왕복을 통과하지
못해 record 가 **쓰이고 다시 읽히지 않는** 상태가 되었다. 두 단계 뒤에 "null 은 float 이 아니다"
라는 스키마 오류로 드러나던 것을, 발생 지점에서 그 이유로 거부한다.

T31–T36 이 이 여섯을 고정한다. 여섯 guard 모두 mutation check 로 load-bearing 임을 확인했다 —
각각 무력화하면 담당 테스트가 실제로 깨진다.

### 17.5c 독립 검토(round 2)

1. **capture group 의 chainage 가 한 점이었다.** traverse 경로의 그룹은 연속 프레임의 묶음이라
   갱도의 **구간**을 덮는데, `chainage_m` 하나(멤버 평균)만 기록했다. 그래서 *중앙은 holdout 밖,
   한쪽 끝은 holdout 안* 인 그룹 — straddling group — 이 학습에 남았다. `CaptureGroup` 에는
   `chainage_range_m` 필드가 이미 있었고 채우지 않았을 뿐이다. 이제 멤버들의 chainage 최소·최대를
   기록하고, 제외 판정은 **span ∩ holdout** 으로 한다. 판정 함수는 manifest 의 `train_images()`
   가 쓰는 것과 **같은** `spans_overlap()` 이다 — 두 개를 두면 경계에 걸친 그룹에서 언젠가
   서로 다른 답을 낸다. 360 그룹은 crop 들이 광학 중심을 공유하므로 span 이 한 점이고 비용이 없다.
   T37 이 고정한다.
2. **품질 게이트의 threshold 집합이 검증되지 않았다.** `.get` 으로 읽고 없으면 건너뛰었기 때문에
   `{}` 가 **전부 통과**시켰다 — 대응 3점에 잔차 9.9 m 인 정합이 `passed=True` 로 claim 을 얻었다.
   부분 집합도, 오타 난 key 하나도 마찬가지였다. claim 을 지는 게이트는
   `max_rmse_m`·`min_inlier_ratio`·`min_correspondences` **셋 다** 필요하다 — 각각은 혼자서는
   눈이 멀었다: `rmse_m` 은 inlier 위에서 계산되므로 2% 만 맞춘 fit 도 작은 잔차를 보고하고,
   inlier 비율은 점의 개수를 말하지 않으며, 대응 몇 개로 둘 다 만족시킬 수 있다. 누락·미지의
   key 는 이유와 함께 거부되고, `None`(아직 정하지 않음) 과 `{}`(판정했다고 기록되었으나 아무것도
   보지 않음) 를 구분한다. T38 이 고정한다.

T37·T38 의 guard 4개도 mutation check 로 load-bearing 임을 확인했다.

### 17.5d 실제 COLMAP 과의 첫 접촉 (2026-09-22)

§16.5 가 열어 둔 질문 — "실제 COLMAP 과 처음 만나는 순간 플래그가 틀리면" — 에 대한 부분적
답이다. acceptance 컨테이너에 COLMAP 을 설치해 CLI 를 처음으로 실물 바이너리에 물렸다.
**설치된 것은 3.9.1 이고 이 프로젝트는 ≥ 4.0 을 구동하므로, 실제 재구성은 수행되지 않았다.**
그럼에도 두 건이 드러났고 둘 다 실물 이미지도 사람의 눈도 필요하지 않았다.

1. **실패한 version probe 가 version 으로 기록되고 있었다.** `_cli_version()` 은 `check=False`
   로 실행하고 `stdout or stderr` 를 그대로 기록했다. COLMAP 3.9.1 은 `--version` 을 받지
   않으므로, 그 바이너리를 거친 모든 provenance record 가 재구성을 만든 엔진의 버전 자리에
   ``E... colmap.cc:158] Command `--version` not recognize`` 를 담았다. 조용히. 이제 종료
   코드가 0 이 아니면 아무것도 확정되지 않은 것이고, 확정되지 않은 것은 `None` 이다 — 나중에
   버전으로 읽힐 문장이 아니라. `-h`(COLMAP 이 배너를 찍는 곳) 는 `--version` 이 실패한 뒤에만
   시도한다. 이 필드는 Phase 0–3 의 모든 `ProvenanceRecord.tool_versions` 와
   `SfmRecord.backend_version` 에 들어간다.
2. **버전 게이트가 없었다 — 존재 여부만 확인했다.** 현재 Ubuntu LTS 에서 `apt install colmap`
   이 주는 것은 3.9.1 이고, 그것은 같은 인터페이스의 옛 버전이 아니다. `global_mapper` 도
   `rig_configurator` 도 없고 `FeatureExtraction.*` 를 `SiftExtraction.*` 로 부른다. 그래서
   첫 명령이 ``unrecognised option '--FeatureExtraction.use_gpu'`` 와 로그 경로만 남기고
   죽었다 — 잘못된 COLMAP 이 아니라 이 프로젝트의 버그처럼 읽히는 실패였다. 이제 실행 전에
   거부하고 이유를 말한다. **읽을 수 없는 버전은 거부하지 않는다**: 파싱에 실패했다고 멀쩡한
   4.x 를 막는 것은 잘못된 것을 막는 것과 다르다.

여전히 수행되지 않은 것: 실제 갱도 영상, 실제 COLMAP 재구성, 사람의 육안 확인. 절차는
[PHASE3_ACCEPTANCE.md](PHASE3_ACCEPTANCE.md).

### 17.6 성숙도

> Phase 3 image/360 independent reconstruction path is implemented and structurally tested.
> Real-data scientific validation remains NOT VALIDATED.
> Phase 3 G2 remains PENDING.

§12 의 real G2 조건은 하나도 충족되지 않았다. 합성 터널, 대체 SfM, 대체 학습, 대체 렌더러이고,
image-only gate 의 `real_data_validation_status` 는 `pending_human_inspection` 이다 — 사람이 아직
보지 않았고, 이 저장소의 어떤 코드도 그 값을 다른 것으로 쓰지 않는다(T28).

### 17.7 Phase 9 계약의 개정 표시 (2026-12-16)

Phase 9 계약 (`docs/PHASE9_CONTRACT.md` §14) 이 이 계약에 대해 적은 개정이다. §1–§16 의 본문은 고치지 않았다
(Phase 9 #21). 효력: Phase 9 계약 freeze (PO 결정 2026-12-16, PO 가 그 PR 을 merge 한 때) 부터다. 아래 `:N` 은 이
파일의 줄이다.

* R8 (§1.2 non-goal "viewer/web", `:45`): Phase 3 자신의 범위는 그대로다. Phase 8 (viewer) 과 Phase 9 (시각용
  viewer·런처) 가 Phase 3 산출물 위에 viewer/web 을 올리고, 그 계약이 각자의 규칙을 정한다.
* Phase 9 는 frameset·SfM 의 library 함수 (`build_frameset`·`run_sfm`) 를 바꾸지 않고 부른다. §7 (`:433-489`, 특히
  `:461` "`SFM_INTERNAL → TLS_GLOBAL` 은 언제나 측정이다"), AD-1 (`:166-199`), §6 (`:427`), §1.3 (`:48-57`) 은 개정하지
  않는다.
* R20 (코드, 이 계약 문장의 개정이 아님): `eval register --reference-ply` 는 reference 가 `SFM_INTERNAL` 이거나 frame
  comment 없이 3DGS property 를 가진 PLY 이면 거부한다 (Phase 9 O-18, 구현은 Phase 9 V1). §7 의 필드와 규칙은 그대로다.

### 17.8 Phase 10 계약의 개정 표시: 360 crop 이름과 rig (P10-14, 2026-12-17)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §14.1, §14.3) 이 이 계약에 대해 적은 개정이다. §1–§16 의 본문은 고치지
않았다 (Phase 9 #21 선례). 효력: Phase 10 계약 freeze (PO 결정 2026-12-17, PO 가 그 PR 을 merge 한 때) 부터다. 구현은
별도 PR `claude/phase3-crop-rig` 이고 Phase 9 V1 보다 먼저 merge 된다 (PO 결정 2026-12-17). 아래 `:N` 은 이 파일의
줄이다.

* P10-14 (b) (§4.2 `:371` "COLMAP rig (같은 parent frame 의 crop 들이 한 rig)"): 360 crop 이름은
  `<view>/<view>_<stem>.png` (예: `p0y03/p0y03_v_000007.png`) 이고, rig 의 `image_prefix` 는 `<view>/<view>_` 다.
  레코드에서 rig 를 만드는 `rig_config_from_crops` 와 손으로 돌리는 `ingest video rig` 의 `rig_config_json` 이 같은
  prefix 를 쓴다. COLMAP 4 는 `image_prefix` 를 뗀 나머지 이름이 같은 이미지를 한 rig frame 으로 묶는다 (COLMAP
  4.0.0·4.0.4 소스 `src/colmap/scene/rig.cc:346-352`). 새 이름에서 그 나머지는 parent 의 stem 이므로 같은 parent 의
  crop 이 한 frame 이 된다. 옛 이름 `<view>/<stem>_<view>.png` 에서는 crop 마다 크기 1 인 frame 이었다 (Phase 10
  §2.3). 그래서 `:371` 의 문장은 이 개정부터 성립한다. 실제 COLMAP 4.0.4 로 본 것은 합성 clip 하나다 (Phase 10 §12.5).
* view 는 여전히 디렉터리와 stem 둘 다에 있다. 그래서 depth map 이름이 겹치지 않게 한 §17.5 2 의 결정은 그대로다.
  `:376-381` 이 적은 그때의 `image_prefix = "p0y03/"` (`rig.py:46`) 는 이 개정 앞의 기록이다. "이름은 편의이고 기록이
  증거다" (`:380-381`) 는 그대로다: prefix 는 여전히 crop 레코드에서 만들고, 레코드는 crop 의 digest 에 묶여 있다.
* 이 개정 앞에 쓴 360 frame set (옛 이름) 에 `ingest video sfm` 을 돌리면 출력 디렉터리를 건드리기 전에 거부한다
  (ContractError, exit 2). `--overwrite` 도 이전 출력을 지우지 않고, `--dry-run` 도 같은 거부다. 새 prefix 가 그 이미지
  어느 것에도 맞지 않아 rig 가 아무것도 묶지 못하기 때문이다. 메시지는 prefix 로 시작하지 않는 crop 이름을 짚고, P10-14
  앞에 쓴 frame set 은 `ingest video frameset` 으로 다시 만들어야 한다고 말한다.
  `check_frameset` 은 옛 이름을 거부하지 않는다. `dataset from-sfm` 이 이미 만든 SfM 의 frame set 을 읽기 때문이다.
  이 거부는 더해진 것이고 기존 거부는 약해지지 않았다 (Phase 10 §13.3 S2).
* §4.2 `:372` "SfM (fix_intrinsics: true)": Phase 3 CLI 의 기본값 (`--fix-intrinsics` 를 주지 않으면 False,
  `minegs/cli/ingest.py:606`) 은 바꾸지 않는다. Phase 10 의 360 측정 경로는 K 일치 (Phase 10 TH7) 를 요구하고, 그
  검사는 Phase 10 M1a (`ingest tags triangulate --sfm`) 가 넣는다. runbook 은 `--fix-intrinsics` 를 쓴다 (Phase 10
  AC-7).
* 이름 있는 테스트 변경 (Phase 10 §13.3 S6, P10-T21): `tests/video_survey.py:186-188` 의 stand-in parser 는 view
  접미사 대신 접두사를 뗀다. `tests/test_phase3_gate.py:433` 의 T3 은 이름을 `rsplit("_")` 로 해석하지 않고
  `crops[].parent_frame` 을 따라간다. gate 의 선별은 파노라마를 하나도 거부하지 않으므로, T3 은 gate 의 파노라마
  하나를 되풀이한 frame set 을 gate 와 같은 설정으로 만들어 함께 검사한다. 새 테스트는 `tests/test_phase3_crop_rig.py`
  다 (Phase 10 §12.3).

### 17.9 Phase 10 계약의 개정 표시: 실데이터 결정 (P10-32·P10-33, 2026-12-20)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §13.6, §14.1, §14.3) 이 이 계약에 대해 적은 개정이다. §1–§16 의 본문은 고치지
않았다 (Phase 9 #21 선례). 효력: PO 결정 2026-12-20, PO 가 `claude/contract-realdata` (문서만) 를 merge 한 때부터다. 이
소절은 그 PR 이 넣었고 (이유는 Phase 10 §14.4), 구현은 Phase 10 의 단계 PR V1 후속 1 (P10-33) 과 V1 후속 2 (P10-32) 다.
「PO 문구:」 뒤의 따옴표 안이 PO 의 결정 문구이고, 줄 번호와 함께 쓴 따옴표 안은 그 frozen 줄의 문구다. 기본값은
Phase 10 §13.6 의 PO 확인 항목 (Q 번호) 이고, RDn 은 Phase 10 §14.1 의 2026-12-20 행 번호다. 아래 `:N` 은 base `aff7e5f`
에서 이 파일의 줄이다. 이 소절은 파일 끝에 붙어 밀리는 줄이 없다.

* RD15 (P10-33; `:29-30`, `:353-354`, `:396-397`). PO 문구: "영상은 일정 간격 (기본 0.5 s) 마다 가장 선명한 한 장을
  고른다. Phase 3 선택 방식의 개정이고 visual run 의 video 기본값이다." 기본값 (Q18–Q24, Q45, Q48, Q50): `kind=video`
  이고 SOURCE 가 영상 파일이면, 0.5 s 창마다 창 안의 모든 디코드 프레임 가운데 `blur_score` 가 가장 큰 한 장을 쓰고
  (같으면 이른 pts), blur 하한과 dHash 중복 제거는 두지 않는다. 모든 디코드 프레임이 결정 행이 되고 디스크에는 창마다 한
  장만 쓴다. 그 입력에 `--fps`·`--blur`·`--hamming` 을 주면 exit 2 이고, `--interval-s` (기본 0.5) 는 이 CLI 의 편의
  옵션이다. ffmpeg 가 없으면 §13 (`:638`) 대로 `MissingDependencyError` 다 **[read]**. ffmpeg 가 있고 Phase 3 가 그것을
  직접 부를 때 `ffmpeg -version` 첫 줄의 판이 5.1 미만이거나 그 줄에서 판을 읽지 못하면 그 입력은 exit 2 다 (Q45). 대체
  추출은 판 검사 없이 settings 키 `synthetic_fps` 간격의 합성 pts 를 쓰고, 그 키가 없으면 exit 2 다. 이 exit 2 셋
  (`--fps`·`--blur`·`--hamming`, ffmpeg 판, `synthetic_fps` 없음) 은 §13 (`:634-666`) 의 목록에 더해지는 거부이고,
  목록의 기존 행은 그대로다 **[read]**. FrameSetRecord 는 1.1 (선택 방식 필드, MIGRATIONS 1.0→1.1) 이고, 이 개정 앞의
  frame set 은 그대로 읽힌다. 세부는 Phase 10 §13.6 의 P10-33 문단 ①–⑫ 다.
* RD15 에서 그대로인 것. `:360`·`:403` (파일을 지우지 않고 빠진 프레임도 기록) 은 새 방식에서도 성립한다 **[read]**.
  video360 (`:367`), 디렉터리 SOURCE, image_set 의 선별 (blur 60·dHash 6) 과 기존 거부는 그대로다 (기본값, Q19). frozen
  `:585` (§11) 의 "실제 선별 지표" 도 그대로다: `blur_score` (`minegs/ingest/video/dedup_blur.py:20-24`) 는 바뀌지
  않는다 **[read]**.
* RD16–RD18 (P10-32; `:347`, `:359`, `:394-395`, `:403-404`, `:416-417`, `:501`, `:522-524`). PO 문구: "Phase 3 SfM 과
  visual run 이 360 파노라마 폴더 하나와 영상 하나를 한 복원으로 받게 한다." 와 "SfM 레코드에 카메라별 초점거리와 EXIF
  35 mm 환산값의 비교를 진단으로 남긴다." 기본값 (Q6–Q15):
  * 새 kind `combined` 의 frame set 하나 (`ingest video frameset SOURCE OUT --kind combined --video FILE`, SOURCE 는 360
    파노라마 폴더), part 둘 (pano, video), `images/` 하나, SfM 하나. frozen `:347` 의 "다른 입력" 은 part 마다 성립한다:
    두 part 는 자기 kind 의 전처리를 따로 거치고 `images/` 와 SfM 에서만 만난다. 선별 일치 검사는 part 마다다.
    `:403-404` 의 규칙도 part 마다다: 선별에서 빠진 프레임은 그 part 의 기록에 남고, mask 는 `images/` 안의 이름 (영상
    프레임은 `images/video/` 아래) 과 대응이 확인된 것만 유효하다.
  * frozen `:359` 의 "카메라는 하나" 는 combined 에서 crop view 마다 하나 (CropRecord K, 고정) 와 영상 하나
    (SIMPLE_PINHOLE, 추정) 로 개정된다. rig 는 crop 에만 둔다. SfM 은 combined 에만 incremental mapper, crop camera
    상수, `ba_refine_sensor_from_rig 0`, exhaustive matcher 다 (Q7, Q8). V1 후속 2 가 COLMAP 4.0.4 로 실행해 확인한
    뒤에만 구현하고, 실패하면 Phase 10 §13.6 STOP 표의 S10 이다.
  * RD17. SfmRecord 1.1 은 모든 kind 에 `focal_diagnostics[]` 를 더해 기록만 한다 (임계값·거부·exit code 영향 없음).
    `:416-417` 의 options 에는 combined 의 SfM 옵션이 기록된다.
  * RD18. `dataset from-sfm` (`:501`, `:522-524`) 은 combined 의 모든 이미지를 capture group 에 넣고 (crop `camera_rig`,
    영상 `trajectory_segment`; 새 group 종류 없음), source 는 `video360` (Q10) 이며, group 없는 이미지는 거부한다.
  * 기존 세 kind 의 동작과 거부는 그대로다. 세부는 Phase 10 §13.6 의 P10-32 문단이다.
* RD15–RD18 의 테스트. 새 테스트 번호는 V1 후속 1 이 T39 부터 매기고 (마지막 T38, `:907`) **[read]**, V1 후속 2 는
  V1 후속 1 의 마지막 번호 다음부터 매긴다. 이름 있는 기존 테스트 변경은 Phase 10 §13.6 STOP 표의 S6 행에 있고, S6 행의
  V1 후속 1·2 몫에는 Phase 3 의 테스트 파일이 없다 (`tests/test_phase3_gate.py` 가 깨지면 S6 STOP). 각 V1 후속 PR 이
  구현 사실을 이 §17 에 적는다.

### 17.10 Phase 10 계약의 개정 표시: video360 영상의 투영 증거 거부 (PO 2026-12-22)

PO 가 2026-12-22 에 Phase 10 의 단계 PR V1 후속 1 (`claude/phase10-v1fu-select`) 에 넣으라고 한 이 계약의 개정이다.
§1–§16 의 본문은 고치지 않았다 (Phase 9 #21 선례). 효력: PO 가 V1 후속 1 을 merge 한 때부터다. 이 소절과 구현은 그 PR 이
넣었다. Phase 10 §14.1 에는 이 개정의 행이 없고, 근거는 Phase 10 §13.8 의 PO 확인 답 (2026-12-22) 의 관찰 답 2 다 (Phase
10 §12.7). 아래 `:N` 은 base `b8814fe` 에서 이 파일의 줄이고, 다른 파일 이름 뒤의 `:N` 은 그 파일의 base `b8814fe`
줄이다. 이 소절은 파일 끝에 붙어 밀리는 줄이 없다.

PO 문구: "Phase 3 ingest video frameset --kind video360 이 이중 어안 영상을 받는 것은 측정 경로의 구멍이다. V1 의 THETA
투영 증거 판독을 Phase 3 쪽에도 적용하는 거부를 V1 후속 1 에 넣어라 (Phase 3 개정 표시, 이름 있는 기존 테스트 변경은 S6
대로 보고)."

* 개정하는 것 (읽기로만). §4.2 의 360 입력 (`:362-383`) 과 §13 의 목록 (`:634-666`) 에 행 하나가 더해진다: "video360
  영상 파일의 투영 증거가 equirectangular 가 아님 (RICOH Image Type ≠ 1, Spherical v1 XML 이 stitched equirectangular 가
  아님) 또는 증거가 있는데 읽을 수 없음 → 거부 (ContractError, exit 2), 아무것도 쓰지 않음". §13 의 기존 행은 그대로다.
  더해진 거부이고 기존 거부는 약해지지 않는다 (Phase 10 §13.3 S2).
* 판독. Phase 9 §5.5 의 V1 판독 (D17, #23; `docs/PHASE9_CONTRACT.md:1064-1084`) 과 같은 함수다. `trak` 의 Spherical
  Video RFC v1 `uuid` XML 은 Stitched true 와 ProjectionType equirectangular (Spherical 을 적으면 true) 여야 한다.
  `moov/udta/RMKN` 의 RICOH THETA IFD Image Type 은 1 (Equirectangular) 이어야 하고, 2–6 과 maker 의 README 에 없는 값은
  거부한다. 증거가 있는데 읽을 수 없으면 (상자 구조가 깨짐, Image Type 이 없는 RMKN, 해석할 수 없는 XML, 열 수 없는
  파일) 거부한다. ISO base media 파일이 아니거나 두 증거가 모두 없으면 "absent" 이고 frame set 을 만든다 (#23,
  `docs/PHASE9_CONTRACT.md:1080-1082`). 긍정 증거를 요구하는 P10-23 (b) 의 규칙 (M5 `image360_set`) 은 여기 쓰지 않는다
  (Phase 10 §12.6 의 PO 확인 PQ2).
* 자리와 순서. `build_frameset` 이 `kind == "video360"` 이고 SOURCE 가 영상 파일이면, 선택 resolver
  (`resolve_selection`, §17.11) 뒤, `prepare_frameset_dir` 와 ffmpeg 앞에서 증거를 읽는다. 그래서 ffmpeg 없이도
  거부하고, `--overwrite` 도 이미 있는 frame set 을 지우지 않는다 (바이트 그대로). CLI `ingest video frameset` (exit 2),
  e2e (`Phase3Inputs` 의 INGEST), `visual run` 이 모두 이 library 함수를 지난다. 반대 증거의 메시지는 증거의 자리와 값을
  짚고 "--kind video360 takes a stitched equirectangular input" 을 적는다 (Spherical v1 XML 은 "which is what --kind
  video360 takes"). 증거에서 읽은 메시지는 모두 이 소절 (`docs/PHASE3_CONTRACT.md §17.10`) 을 적는다: 읽을 수 없는
  증거는 그 자리와 읽지 못한 까닭을, 상자 구조의 거부는 까닭만 적는다. 열 수 없는 SOURCE 는 "cannot read SOURCE (…)"
  뿐이다. `build_frameset` 이 모두에 "; no frame set was written" 을 붙인다.
* 읽지 않는 것. 디렉터리 SOURCE (JPEG 파노라마 폴더) 는 읽지 않는다 (Phase 10 §12.6 의 PO 확인 PQ1, 기본값 아니오).
  AC-15·H1 경로가 실제 Z1 JPEG 폴더를 이 명령으로 돌리고 (Phase 10 Q51), JPEG MakerNote 의 offset 기준이 확인하지 않은
  가정이라 다르게 놓인 실제 파일을 "읽을 수 없음" 으로 거부할 수 있기 때문이다. kind video 와 image_set 의 영상 파일도
  읽지 않는다. 2:1 검사는 더하지 않았다 (요청 밖).
* 영상의 RMKN 판독도 같은 TIFF·MakerNote 구조와 같은 offset 기준의 가정에 기댄다
  (`minegs/ingest/common/projection_evidence.py` 의 모듈 설명). 실제 stitched THETA MP4 로 돌려 본 적이 없다
  **[inferred]**. 다르게 놓인 실제 파일은 exit 2 로 거부된다 (fail closed). Phase 10 §12.6 의 PO 확인 PQ4 가 PO 의 실행
  두 번을 묻는다.
* 기록과 출력. FrameSetRecord 에 증거 필드는 없다 (계약된 필드가 없다. THETA 의 visual run 은
  `VisualRunRecord.source.projection_evidence` 가 이미 기록한다). Phase 3 는 어느 증거 값에도 아무것도 출력하지 않고
  (console 줄 없음), 같은 입력의 레코드는 증거가 있든 없든 같다.
* visual run. `--kind video360` 은 언제나 `--camera theta` 가 필요하고 visual run 은 Phase 3 보다 먼저 같은 증거를
  읽으므로 (Phase 9 §5.5), dual-fisheye THETA 파일은 지금처럼 Phase 9 의 메시지로 먼저 거부된다. Phase 3 는 frame
  단계에서 같은 파일을 다시 읽어 같은 답을 낸다. Phase 9 의 동작은 바뀌지 않는다 (Phase 9 §12.9).
* 코드. 영상 판독기 (TIFF·RMKN, MP4 상자 walker, Spherical v1 XML, `mp4_projection_evidence`) 를
  `minegs/visual/theta.py` 에서 새 `minegs/ingest/common/projection_evidence.py` 로 옮겼다 (Phase 10 RD27 의 상자 walker
  를 앞당김, Phase 10 §12.2). 새 모듈은 표준 라이브러리와 `minegs.core.errors` 만 import 한다. `theta.py` 는 옮긴 공개
  이름을 다시 내보내고, Phase 9 의 메시지는 바이트 그대로다 (Phase 9 V-T69). JPEG 판독기와 폴더 판독은 `theta.py` 에
  남았다. 메시지의 낱말은 `EvidenceWording` 으로 고른다 (Phase 3: `--kind video360` 과 이 소절, Phase 9:
  `--camera theta` 와 Phase 9 §5.5).
* 테스트 (`tests/test_phase3_video360_evidence.py`). T51: RMKN Image Type 2–6 과 7 은 거부 (library, `overwrite` 로 이미
  있는 frame set 이 바이트 그대로, CLI exit 2, 메시지 전체가 Phase 3 의 낱말). T52: XML 이 stitched 가
  아님·cubemap·spherical 아님·해석할 수 없음, Image Type 없는 RMKN 과 쓰레기 RMKN, 잘린 `moov`, 읽을 수 없는 SOURCE.
  T53: Image Type 1, spherical, 둘 다, 일반 MP4, 텍스트 "video" 는 frame set 을 만들고, 아무것도 출력하지 않으며,
  레코드가 증거의 유무와 무관하게 같다. T54: video360 영상 파일만 읽는다 (RMKN 2 를 가진 kind video MP4, image_set 파일,
  MakerNote 2 를 가진 video360 JPEG 폴더는 모두 만들어진다). T55: e2e INGEST 의 거부. 변이는 §17.11 의 표다. 이름 있는
  기존 테스트의 변경은 없다 (PO 문구의 "S6 대로 보고": 보고할 변경 없음).

### 17.11 P10-33 구현 기록 (V1 후속 1)

§17.9 의 끝 (`:1035-1038`) 이 각 V1 후속 PR 에 맡긴 구현 사실 가운데 V1 후속 1 (`claude/phase10-v1fu-select`) 의 몫이다.
규칙은 PO 의 Q48 (b) 답 (2026-12-22, Phase 10 §13.8) 으로 읽은 Phase 10 §13.6 의 P10-33 문단이고, 설계의 읽기는 Phase 10
§12.2 의 "V1 후속 1" 이다. 아래 `:N` 은 base `b8814fe` 에서 이 파일의 줄이고, 이 PR 이 더한 코드는 함수 이름으로 적는다.
이 소절은 파일 끝에 붙어 밀리는 줄이 없다.

* 만든 것.
  * `minegs/ingest/video/frames.py` (`:57` 뒤에 더하기만): `CANDIDATE_FPS` (10.0), `FFMPEG_MISSING`, `sample_command`
    (`-vf fps=10.0[,scale=W:-2] -pix_fmt rgb24 -f image2pipe -c:v ppm pipe:1`, `-ss`·`-t` 는 `extract_command` 와 같은
    자리), `iter_samples` (P6 머리의 폭·높이·maxval 을 읽은 뒤에만 raster 를 1 MiB 씩 읽음), `open_samples`
    (`contextlib.closing`). `extract_command`·`extract_frames`·`probe_command` 는 바이트 그대로다.
  * `minegs/ingest/video/dedup_blur.py`: `select_by_interval`, `IntervalSelection`, `WindowDecision` 과 창 계산
    (`exact_positive`, `samples_per_window`, `window_of`, `empty_window_runs`, `max_gap_s`).
    `blur_score`·`dhash`·`select_frames` 는 그대로다.
  * `minegs/ingest/video/models.py`: FrameSetRecord 1.1 (아래) 과 `_check_window_choice`.
  * `minegs/ingest/video/build.py`: Phase 3 resolver 하나 `resolve_selection` 과 그 결과 `SelectionPlan`, 창 방식의
    추출·선택 `extract_select_interval`, 상수 `THRESHOLD_BLUR`·`THRESHOLD_HAMMING` (60.0·6) 과 `DEFAULT_INTERVAL_S`
    (0.5). `build_frameset` 의 `blur_threshold`·`hamming_threshold` 기본은 None 이 되었고 (resolver 가 60.0·6 으로 채움)
    `interval_s`·`synthetic_fps` 키워드가 더해졌다. `resolve_selection` 은 `max_frames` 도 받고, `build_frameset` 은 창
    방식의 ffmpeg 가 PATH 에 없음을 `prepare_frameset_dir` 앞에서 말한다 (리뷰 1 회차).
  * `minegs/cli/ingest.py` 의 `ingest video frameset`: `--blur`·`--hamming` 기본 None, `--interval-s`, 창 방식의 console
    줄 "selected K / N candidates, one per Δ s window (W windows, E empty), from a F per second sample". 임계값 방식의
    줄은 그대로다.
  * e2e: `Phase3Inputs` 의 `blur_threshold`·`hamming_threshold` 기본 None 과 `interval_s` (`minegs/e2e/models.py`),
    INGEST 지문과 호출의 `interval_s` (`minegs/e2e/phase3.py`), 이 PR 앞의 ledger 를 읽는
    `Phase3Inputs.read_stored`·`same_settings` 와 그것을 쓰는 reopen 비교 (`minegs/e2e/runner.py`; Phase 10 §12.2 의 V1
    후속 1 12, PO 확인).
* Q48 (b) 로 읽은 §17.9. "창 안의 모든 디코드 프레임 가운데" (`:1005`) 는 "초당 10 장 표본 가운데" 로, "(같으면 이른
  pts)" (`:1006`) 는 "같으면 앞 표본" 으로, "모든 디코드 프레임이 결정 행" (`:1006`) 은 "모든 표본이 결정 행" 으로
  읽는다. ffmpeg 판 검사 (`:1008-1010`) 는 PO 문구 "ffmpeg 판 요구는 두지 않는다" 로 뜻이 없다: 판을 검사하지도 그것으로
  거부하지도 않는다 (레코드의 `tool_version` 은 임계값 방식처럼 적는다). "합성 pts" (`:1010`) 는 대체 추출 프레임의 간격
  1/`synthetic_fps` 로 읽는다. ffmpeg 가 PATH 에 없으면 `:638` 대로 `MissingDependencyError` (exit 4) 이고, 메시지는
  `extract_frames` 와 같다 (`FFMPEG_MISSING`, 같은 세 인자).
* §13 (`:634-666`) 에 더해진 거부 (읽기로; 줄은 그대로). §17.9 의 "이 exit 2 셋" (`:1010-1012`) 가운데 둘
  (`--fps`·`--blur`·`--hamming`, `synthetic_fps` 없음) 이 남는다. 아래는 모두 exit 2 이고 더해진 것이다.
  * 요청의 거부 (`resolve_selection`, `prepare_frameset_dir` 앞, 메시지 끝 "; no frame set was written"; `--overwrite`
    로도 이미 있는 frame set 을 지우지 않음): kind video 영상 파일의 `--interval-s` 가 유한한 양수가 아님, 다른 입력에
    준 `--interval-s` 와 `synthetic_fps` (조용히 무시하지 않음), 실제 ffmpeg 에 준 `synthetic_fps` 와 유한한 양수가 아닌
    `synthetic_fps`, 영상 파일과 이미지 디렉터리를 함께 준 library 호출 (모든 kind), 창마다 이미지 파일 이름 하나를 내지
    못하는 `pattern` (형식 오류, 모든 창에 같은 이름, 이미지 확장자가 아님, `frames/` 밖), 1 이상의 정수가 아닌 창
    방식의 `max_frames` (0 은 어느 창의 장도 남기지 못함; 리뷰 1 회차), video360 영상 파일의 투영 증거 (§17.10). 창
    방식의 ffmpeg 가 PATH 에 없음 (exit 4) 도 `prepare_frameset_dir` 앞이다.
  * 표본의 거부 (추출 중이라 `prepare_frameset_dir` 뒤, `frameset.json` 을 쓰지 않음; 임계값 방식의 추출 실패와 같은
    자리): 8 bit RGB PPM 이 아닌 표본 (P6 아님, maxval ≠ 255, 깨진 머리), ffmpeg 가 0 으로 끝났는데 이미지 중간에서 끝난
    표본, 3×3 픽셀보다 작은 후보 (`blur_score` 를 낼 수 없음), 후보가 없는 표본, 이름이 파일 시스템의 이름 길이를 넘는
    남길 장 (아주 짧은 `--interval-s`; 리뷰 1 회차). 하나도 남기지 못한 선택 (`max_frames 0`) 의 거부와, 실제 ffmpeg 에
    초당 10 이 아닌 `rate` 의 거부 (ffmpeg 앞) 는 library 함수 `extract_select_interval` 의 것이다.
  * ffmpeg 가 0 이 아닌 값으로 끝나면 `CalledProcessError` 를 그대로 올리고 frame set 을 쓰지 않는다 (그 전과 같다.
    visual run 은 그것을 exit 2 로 바꾸고, Phase 3 CLI 는 그 전처럼 exit 1 이다, Phase 10 §12.6).
* FrameSetRecord 1.1. `SCHEMA_VERSION` 과 `schema_version` 필드 기본값이 "1.1" 이다. 더한 필드: `SelectionRecord.method`
  (기본 `"threshold"`, 창 방식은 `"interval_max_blur"`), `interval_s`, `windows`, `empty_windows` (후보 없는 창을 포함
  구간 `[first, last]` 의 목록으로; 없으면 `[]`), `max_gap_s` (연이어 남긴 두 장 사이의 가장 긴 명목 시간),
  `FrameDecision.sample` (표본의 0 부터 센 번호, decoder 순서) 과 `FrameDecision.window`. `sample` 은 pts 가 아니다:
  표본은 timestamp 가 없는 pipe 로 오고 명목 시간은 sample / fps 다. `ExtractionRecord` 에는 새 필드가 없고 `fps` 가
  표본율이다 (ffmpeg 10.0, 대체 추출은 `synthetic_fps`). 창 방식은 끈 규칙을 `blur_threshold 0.0`·`hamming_threshold -1`
  로 적는다 (AD-24, Phase 10 Q22). 임계값 방식의 레코드에서 새 필드는 모두 None 이다. MIGRATIONS 의 1.0→1.1 은 no-op
  이다: 1.0 파일은 `method "threshold"` 와 새 필드 None 으로 읽히고 `check_frameset` 을 통과하며, "1.2" 는 더 새로운
  판으로 거부된다.
* `check_frameset` 의 재도출 (`_check_window_choice`). 레코드만으로 본다: kind video 와 source digest, `extraction.fps`
  와 `interval_s` 가 유한한 양수, 0.0/−1, 행의 `sample` 이 0..K−1, `window` = ⌊k/(f·Δ)⌋ (정확한 유리수), 창마다 남긴
  행이 그 창의 blur 최대이고 같으면 앞 표본, `max_frames` 와 그 사유 "max_frames reached", `windows`, `empty_windows`,
  `max_gap_s`. 임계값 방식의 레코드에 창 필드가 있으면 거부한다. 픽셀은 다시 계산하지 않는다: `check_frameset` 은 불러올
  때마다 돌고 4K 의 blur 는 남긴 장마다 약 284 ms 다 **[ran]** (계획 단계의 scratch). 이미지 바이트는 이미 sha256 으로
  묶여 있다. 남긴 PNG 의 blur·phash 의 재도출은 T43 과 Phase 9 의 V-T70–V-T72 가 한다.
* 이름과 디스크 (Phase 10 Q21 (a), `:360`). 창 w 에서 남긴 장만 `frames/` 에 `pattern % (w + 1)` (기본 `v_%06d.png`) 로
  쓰고 `images/` 에 복사한다. 남기지 않은 후보는 pipe 에서 채점만 하고 쓰지 않으며, 그 결정 행의 이름은 `sample_%06d` %
  (k + 1) 이고 이미지 확장자가 없다. 그래서 `:360` 의 "파일을 지우지 않는다" 는 글자 그대로 성립한다.
* 대체 추출 (seam, §11 `:582`). seam 의 꼴은 그대로다. kind video 영상 파일의 대체 추출은 settings
  `{"pattern", "synthetic_fps"}` 와 준 trim 을 받고 `fps` 는 받지 않는다. 돌려준 경로가 그 순서대로 후보이고 자기
  이름으로 `frames/` 에 남는다. 레코드는 `method "copy"`, `real_execution false`, `tool_version None`, `fps` =
  `synthetic_fps` 이다. CLI 에는 이 길이 없다. e2e 는 `synthetic_fps` 를 넘길 수 없으므로 대체 추출의 kind video 영상
  파일은 INGEST 에서 frame set 을 쓰기 전에 거부된다. 이 PR 앞의 e2e ledger 는 그대로의 config 로 다시 열리고 INGEST 가
  한 번 stale 이다 (Phase 10 Q23 (a); Phase 10 §12.2 의 V1 후속 1 12).
* 이 개정 앞의 frame set. 1.0 의 kind video 영상 파일 frame set 은 migration 으로 그대로 읽히고, 레코드를 읽는 명령
  (`ingest video sfm`, `dataset from-sfm`) 은 그것을 받는다. visual run 의 재개는 그것을 differs 로 본다 (Phase 9
  §12.9).
* `docs/PHASE3_ACCEPTANCE.md:48`. 그 명령 (`--kind video --fps 2 --blur 60 --hamming 6`) 은 영상 파일에서 이 개정부터
  exit 2 다. 줄은 고치지 않고 A1 블록 아래에 날짜를 단 메모를 더했다: 영상 파일은
  `minegs ingest video frameset <video> work/fs --kind video` (0.5 s 창, blur 하한·중복 제거 없음, `--interval-s` 는
  선택), 이미지 디렉터리는 그 줄 그대로다.
* 테스트 (T39–T55). 번호는 §17.9 대로 T39 부터다 (마지막 T38, `:907`). T51–T55 는 §17.10 이다. 이름 있는 기존 테스트의
  변경은 Phase 10 §13.6 STOP 표의 S6 행 안이고 Phase 3 의 테스트 파일은 없다 (Phase 9 §12.9).
  `tests/test_phase3_gate.py` 는 바뀌지 않았고 통과한다.

| T | 테스트 (`tests/test_phase3_interval_select.py`) | 보는 것 |
|---|---|---|
| T39 | `test_t39_each_window_keeps_the_candidate_with_the_largest_blur_score`, `test_t39_a_candidate_too_small_to_score_is_refused` | 창마다 `blur_score` 최대, 동점은 앞 표본, 3×3 보다 작은 후보의 거부 |
| T40 | `test_t40_windows_are_half_open_in_exact_rational_time`, `test_t40_binary_floats_misplace_the_windows_this_selector_places_exactly`, `test_t40_a_rate_or_window_that_is_not_a_finite_positive_number_is_refused` | 반열림 창과 정확한 유리수 (이진 float 이 틀리는 k), 짧은 마지막 창, 유한한 양수가 아닌 율·창의 거부 |
| T41 | `test_t41_a_window_without_a_candidate_is_recorded_not_filled_or_refused`, `test_t41_the_empty_windows_cost_follows_the_candidates_not_the_windows` | f·Δ < 1 의 빈 창은 채우지 않고 구간으로 기록, Δ = 1e-6 s 에서도 후보 사이의 구간 둘 (후보 셋), 빈 창의 비용이 후보 수를 따름 (10^15 창, 자식 프로세스와 60 s timeout) |
| T42 | `test_t42_no_blur_floor_and_no_duplicate_removal_in_the_window_method` | blur 하한도 중복 제거도 없음 |
| T43 | `test_t43_every_candidate_is_a_row_and_only_kept_frames_are_written_by_window`, `test_t43_the_cli_takes_interval_s_and_says_what_the_window_method_did`, `test_t43_a_substituted_extraction_is_spaced_at_synthetic_fps` | 모든 후보가 행, 남긴 장만 창 이름으로 디스크에, 남긴 PNG 의 재도출, CLI 의 `--interval-s` 와 console 줄, 대체 추출의 settings 와 간격 |
| T44 | `test_t44_max_frames_keeps_the_first_windows_choices` | `max_frames` 는 앞 창들의 선택 |
| T45 | `test_t45_a_kind_video_file_s_refusals_come_before_anything_is_written` (23), `test_t45_interval_s_and_synthetic_fps_on_another_input_are_refused_not_ignored` (6), `test_t45_the_cli_refuses_with_exit_2_and_writes_nothing` (11) | 요청의 거부 (`max_frames` 포함): 빈 PATH, 출력 디렉터리 없음, `overwrite`·`--overwrite` 로도 이미 있는 frame set 이 바이트 그대로 |
| T46 | `test_t46_other_inputs_keep_the_threshold_method_and_its_defaults`, `test_t46_the_resolver_picks_the_window_method_for_a_kind_video_file_only`, `test_t46_a_request_with_both_a_video_and_an_image_directory_is_refused` | video360 파일·kind video 디렉터리·image_set 은 60/6 과 창 필드 없음, 순수 resolver, 두 SOURCE 의 거부 |
| T47 | `test_t47_frameset_1_1_round_trip_and_a_1_0_record_migrates` | 1.1 왕복, 1.0 migration, 더 새로운 판의 거부 |
| T48 | `test_t48_check_frameset_rederives_the_window_choice`, `test_t48_max_frames_and_empty_windows_rederive`, `test_t48_a_threshold_record_with_window_fields_is_refused` | `check_frameset` 이 조작한 창 레코드를 거부 (kind video 가 아닌 set 과 source digest 없음 포함), `max_frames`·빈 창의 재도출 (Δ = 1e-6 s 의 구간 셋, 후보 넷), 섞인 스키마의 거부 |
| T49 | `test_t49_the_sample_command_is_the_fps_filter_at_ten_per_second_to_an_rgb24_ppm_pipe`, `…_no_ffmpeg_on_path_is_the_extract_frames_refusal`, `…_the_stand_in_s_samples_arrive_as_rgb_arrays`, `…_the_decoder_starts_ffmpeg_with_its_standard_input_closed`, `…_ffmpeg_exiting_non_zero_is_called_process_error`, `…_a_malformed_stream_is_refused_with_exit_2`, `…_a_malformed_stream_from_a_running_ffmpeg_kills_it`, `…_the_decoder_is_killed_when_its_consumer_raises`, `…_ffmpeg_failing_in_the_build_raises_its_exit_code_and_publishes_no_frame_set`, `…_a_failed_write_or_an_interrupt_in_the_build_kills_ffmpeg`, `…_no_ffmpeg_for_a_kind_video_file_is_exit_4`, `…_a_sample_with_no_candidate_or_a_selection_that_kept_none_is_refused`, `…_the_real_path_records_only_the_rate_ffmpeg_samples_at`, `…_a_window_too_short_to_name_is_refused_not_a_traceback` | 표본 argv, ffmpeg 없음 (exit 4, 메시지 전체), ffmpeg 의 stdin 이 `subprocess.DEVNULL` (작업자 터미널의 `q` 가 표본을 끝내지 못함), 0 이 아닌 종료, 깨진 표본 (maxval 65535·254·1, 메모리보다 큰 크기를 약속한 머리 포함), consumer 의 OSError·KeyboardInterrupt 와 build 안의 쓰기 실패·interrupt 에서 ffmpeg 가 남지 않음, ffmpeg 없음에도 `--overwrite` 의 frame set 이 그대로, 빈 표본과 남긴 것 없음의 거부, 실제 경로의 초당 10 이 아닌 율, 이름이 너무 긴 장 (exit 2) |
| T50 | `test_t50_e2e_follows_the_new_defaults_and_fingerprints_interval_s`, `test_t50_the_ingest_stage_passes_interval_s_to_the_frame_set`, `test_t50_a_workflow_written_before_p10_33_reopens_and_its_ingest_is_stale_once` (5), `test_t50_a_workflow_of_this_version_reads_the_thresholds_its_config_gave` (3), `test_t50_interval_s_unset_and_written_out_as_its_default_are_the_same_settings` (2) | e2e 의 새 기본과 지문의 `interval_s`, 대체 추출의 거부, INGEST 의 전달, 이 PR 앞의 ledger 가 다시 열리고 INGEST 가 한 번 stale, 이 PR 의 ledger 는 config 가 준 60.0·6 을 그대로 읽음 (kind video 영상 파일은 INGEST 에서 거부, video360 은 다시 열려도 stale 아님), 창 방식 입력의 `interval_s` 없음과 0.5 는 같은 설정 |
| T51–T55 | `tests/test_phase3_video360_evidence.py` | §17.10 |

* 변이. scratch 의 저장소 사본 하나에 변이 하나를 넣고 그 사본의 `minegs` 를 import 하는지 확인한 뒤 돌렸다 **[ran]**
  (commit 하지 않음, 사본은 지움). 모두 잡혔다. 괄호 안은 실패한 항목 수다. Phase 9 쪽의 변이 (visual run, V-T69) 는
  Phase 9 §12.9 에 있다. visual run 과 Phase 9 의 stand-in ffmpeg 를 바꾼 뒤 표의 앞 22 개 (선택기·표본·레코드) 를 다시
  돌려 모두 잡혔고, build 와 증거의 변이 11 개 ("모든 후보를 씀", "남긴 장을 표본 번호로 이름 지음", "대체 추출에 율 10
  을 기록" 과 증거의 여덟 행) 는 실패한 집합이 처음과 같았다 **[ran]**. T53 의 "출력하지 않음" 검사는 tmp 경로를 빼고
  낱말을 본다: 첫 변이 실행에서 변이 이름이 든 basetemp 경로에 걸렸고, 테스트를 고친 뒤 그 변이들을 다시 돌렸다. 표의 끝
  열다섯 가운데 앞 열하나는 리뷰 1 회차의 고침과 그 테스트의 변이다 (같은 방법, `tests/test_phase3_interval_select.py`
  로 돌림; 모두 잡힘) **[ran]**. 그 뒤의 넷은 리뷰 2 회차에 더한 테스트와 고침의 변이다 (같은 방법; e2e 의 둘은
  `tests/test_e2e.py`·`tests/test_e2e_gate.py` 도 함께 돌림; 모두 잡힘) **[ran]**. 그 회차에 T48 에 조작 하나
  (`other_kind`) 를 더해 `_check_window_choice` 없음의 수를 다시 셌다.

| 변이 | 실패한 테스트 |
|---|---|
| 가장 작은 점수를 남김 | T39, T44, T47, T48 (21) |
| 동점에서 뒤 표본 | T39, T42 |
| float `floor(k/f/Δ)` | T40, T41, T48 |
| 오른쪽이 닫힌 창 | T39, T40, T41, T42, T47, T48, T49 (29) |
| 빈 창을 하나씩 나열 | T41, T48 |
| 표본 간격보다 짧은 창을 거부 | T41, T48 |
| 창 방식에 blur 하한 60 | T42 |
| dHash 제거 (같은 hash 를 버림) | T42, T48 |
| `max_frames` 를 무시 | T44, T48 |
| `-pix_fmt rgb24` 없음 | T49 (표본 argv); Phase 9 V-T75 |
| maxval 검사 없음 | T49 (16 bit 표본, 도는 ffmpeg 의 kill); Phase 9 V-T75 |
| 종료 코드보다 짧은 읽기를 먼저 알림 | T49 (이미지 중간의 0 이 아닌 종료) |
| 끝의 종료 코드를 무시 | T49 (끝의 0 이 아닌 종료) |
| `finally` 가 죽이지 않고 기다림 | T49 (consumer 의 OSError, KeyboardInterrupt) |
| `closing` 없는 `open_samples` | T49 (같은 둘) |
| 다른 `MissingDependencyError` 문구 | T49 (ffmpeg 없음) |
| PATH 검사 없음 | T49 (ffmpeg 없음) |
| `MIGRATIONS` 없음 | T47 |
| `schema_version` 필드 기본값 "1.0" | T47 |
| `_check_window_choice` 없음 | T48 (24 모두; 리뷰 2 회차에 다시 셈) |
| 섞인 스키마의 거부 없음 | T48 (5) |
| 작은 후보의 거부 없음 | T39 |
| video360 에도 창 방식 | T45, T46, T51, T52, T53, T55 (27) |
| kind video 디렉터리에도 창 방식 | T45, T46, T47, T48 (42) |
| `--fps`·`--blur`·`--hamming` 을 거부하지 않음 | T45 (7) |
| resolver 를 `prepare_frameset_dir` 뒤로 | T45 (`overwrite` 경우), T51 (40) |
| `interval_s` 검사 없음 | T45 (9) |
| 실제 ffmpeg 에 준 `synthetic_fps` 를 받음 | T45 (1) |
| `synthetic_fps` 없는 대체 추출을 초당 10 으로 읽음 | T45, T50 (2) |
| 다른 입력의 `interval_s`·`synthetic_fps` 를 무시 | T45 (9) |
| 두 SOURCE 를 받음 | T46 (3) |
| 모든 후보를 씀 | T43 (1) |
| 남긴 장을 표본 번호로 이름 지음 | T43 (1) |
| 대체 추출에 율 10 을 기록 | T43, T54 (2) |
| `open_samples` 없이 표본을 읽음 | T49 (build 안의 kill, 2) |
| CLI 가 `--interval-s` 를 버림 | T43, T45 (7) |
| e2e 지문에 `interval_s` 없음 | T50 (1) |
| INGEST 호출에 `interval_s` 없음 | T50 (1) |
| CLI `--blur` 기본 60 | T43, T45, T49 (7) |
| `pattern` 검사 없음 | T45 (5) |
| 남긴 것 없음을 거부하지 않음 | T49 (1) |
| 증거를 읽지 않음 | T51, T52, T53, T55 (20) |
| 증거를 `prepare_frameset_dir` 뒤에 읽음 | T51, T53 (11) |
| 읽을 수 없는 증거를 absent 로 읽음 | T52, T53 (9) |
| 모든 kind 에서 증거를 읽음 | T54 (1) |
| 디렉터리의 증거도 읽음 | T54 (1) |
| absent 를 거부 | T46, T53 (8) |
| Phase 3 의 거부에 Phase 9 의 낱말 | T51, T52, T55 (14) |
| 증거를 출력함 | T53 (6) |
| 실제 경로의 `rate` 를 검사하지 않음 | T49 (율 2·5·20, 3) |
| 창 방식의 `max_frames` 0 을 받음 (음수만 거부) | T45 (library·CLI 의 0, 2) |
| 남길 장의 이름 길이를 보지 않음 | T49 (이름이 너무 긴 장, 1) |
| raster 를 한 번에 청함 | T49 (메모리보다 큰 머리 둘, 2) |
| maxval 이 255 보다 클 때만 거부 | T49 (maxval 254·1, 2) |
| 빈 창을 창마다 셈 | T41 (자식 프로세스의 timeout, 1) |
| 옛 ledger 의 60.0·6 을 그대로 읽음 | T50 (옛 ledger, 4) |
| reopen 비교가 None 과 60·6 을 다르게 봄 | T50 (옛 ledger 의 video360 둘, 2) |
| 옛 ledger 의 읽기를 kind video 에만 | T50 (옛 ledger, 3) |
| 하나도 남기지 못한 선택을 거부하지 않음 (library) | T49 (1) |
| 창 방식의 ffmpeg 없음을 `prepare_frameset_dir` 뒤에 말함 | T49 (ffmpeg 없음, 1) |
| 이 PR 의 ledger 도 그 60.0·6 을 None 으로 읽음 (`read_stored` 의 `interval_s` 판별 없음) | T50 (이 PR 의 ledger, 3) |
| 창 방식 입력의 None `interval_s` 를 적힌 대로 비교 | T50 (`interval_s` 없음과 0.5, 2) |
| decoder 의 ffmpeg 가 stdin 을 물려받음 (`stdin=subprocess.DEVNULL` 없음) | T49 (stdin, 1) |
| 창 레코드의 kind 검사 없음 (source digest 만 봄) | T48 (`other_kind`, 1) |

### 17.12 Phase 10 계약의 개정 표시: eval register 의 target CSV frame 열 거부 (P10-19, M1a)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §14.1, §14.3) 이 이 계약에 대해 적은 개정이다. §1–§16 의 본문은 고치지 않았다
(Phase 9 #21 선례). 효력: Phase 10 계약 freeze (PO 결정 2026-12-17, PO 가 그 PR 을 merge 한 때) 부터다. P10-19 를 M1a 에
둔 것은 같은 날의 PO 답이다 (Phase 10 §1.5, §13 머리말). 구현은 Phase 10 의 단계 PR M1a (`claude/phase10-m1a`) 다. 아래
`:N` 은 base `b8814fe` 에서 이 파일의 줄이다. 이 소절은 파일 끝에 붙어 밀리는 줄이 없다.
* P10-19 (Phase 10 AD-10, §8.4). `minegs eval register` 의 `--targets`·`--targets-tls` CSV 가 선택 열 `frame` 을 가지면
  그 값이 역할의 frame 과 같아야 한다: `--targets` 는 `SFM_INTERNAL`, `--targets-tls` 는 `TLS_GLOBAL` 이다. 다르면
  ContractError (exit 2) 이고 registration 출력을 쓰지 않는다. Phase 10 의 target CSV 는 다섯 열 `id,x,y,z,frame` 이다
  (Phase 10 §6.5). 이 거부는 Phase 10 의 `ingest tags triangulate --sfm` 이 쓴 `targets_SFM_INTERNAL.csv` 를
  `--targets-tls` 에 주는 경로 (Phase 10 의 S1) 를 막는다.
* 그대로인 것. §7 의 규칙 (`:461-478`: 선언 금지 `:461`, support 는 최종 변환을 움직인 모든 기하, ICP 는 scale 을 바꾸지
  않음, 미수렴 ICP 와 RANSAC 전체 fallback 의 거부, `rmse_m` 단독 신뢰 금지, 임계값은 파일럿 자료에서 `:474-478`) 은
  바뀌지 않는다. RegistrationRecord 1.0, gate, 출력도 그대로다. `frame` 열이 없는 네 열 CSV (`id,x,y,z`) 는 이 개정 앞과
  같이 읽힌다. 좌표를 읽는 `load_targets_csv` 는 바이트 그대로이고, frame 검사는 그 앞에서 두 역할에 부르는 별도 함수다
  (`minegs/eval/register/target_frame.py` 의 `require_role_frame`).
* 읽기 (fail closed, Phase 10 §12.2 의 M1a 16). 머리는 `load_targets_csv` 와 같은 `csv.reader` (`newline=""`) 로 읽어
  UTF-8 BOM 과 CRLF 가 같게 읽힌다. 열 이름은 정확히 `frame` 이고, 공백이나 대소문자만 다른 이름 (`Frame`, ` frame`) 과
  `frame` 두 번은 이름을 짚어 거부한다. `frame` 열이 있으면 빈 줄이 아닌 모든 행이 역할의 frame 을 정확히 적어야 하고,
  빈 칸과 frame 이 섞인 파일은 거부한다. 빈 파일은 이 개정 앞의 "no targets" 거부다.
* 이 거부는 더해진 것이고 기존 거부는 약해지지 않았다 (Phase 10 §13.3 S2). §13 의 목록 (`:634-666`) 의 기존 행은
  그대로다. `eval register` 의 `--targets`·`--targets-tls` 도움말은 `id,x,y,z[,frame]` 을 적는다.
* 테스트. 새 테스트는 `tests/test_phase10_register_frame.py` 다 (Phase 10 P10-T52 와 행마다·머리·BOM·CRLF·네 열의 경우;
  Phase 10 §12.3). 이름 있는 기존 테스트 변경은 없다. 네 열 CSV 의 기존 테스트 (`tests/video_survey.py:75-82`,
  `:149-150`, `tests/test_phase3_gate.py:110-111`, `tests/test_text_encoding.py:218-262`) 는 바뀌지 않고 통과한다 (Phase
  10 §12.5).

### 17.13 Phase 10 계약의 개정 표시: 실데이터 결정 (P10-36·P10-37·P10-38, 2026-12-25)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §13.9, §14.1, §14.3) 이 이 계약에 대해 적은 개정이다. §1–§16 의 본문은 고치지
않았다 (Phase 9 #21 선례). 효력: PO 결정 2026-12-25 와 답 2026-12-26 (Phase 10 §13.10), PO 가
`claude/contract-realdata-2` (문서만) 를 merge 한 때부터다. 이 소절은 그 PR 이 넣었다 (이유는 Phase 10 §14.5). 구현은
Phase 10 의 단계 PR 이다: P10-36 과 초점 진단은 V1 후속 2 (`claude/phase10-v1fu-rig`), P10-37 은
`claude/phase10-v1fu-fisheye`. 「PO 문구:」 뒤의 따옴표 안이 PO 의 결정 문구이고, 줄 번호와 함께 쓴 따옴표 안은 그
frozen 줄의 문구다. PO 문구와 그 답 밖의 규칙은 모두 기본값이고, 물음은 Phase 10 §13.9 의 PO 확인 표에 있다. RDn 은
Phase 10 §14.1 의 행 번호다. 아래 `:N` 은 base `13d5a63` 에서 이 파일의 줄이다. 이 소절은 파일 끝에 붙어 밀리는 줄이
없다.

* RD34 (P10-36; `:371-372`, `:382`, `:415-418`, `:425-426`, `:634-666`). PO 문구: "360 rig 관계 (crop 사이, 렌즈 사이)
  를 BA 에서 고정하고, 결과에서 바뀌지 않았는지 검사한다."
  * `:371-372` 의 "COLMAP rig (같은 parent frame 의 crop 들이 한 rig)" 와 `:382` 의 중심 공유는 그대로다. 개정은 그
    관계가 COLMAP 의 결과에서도 그대로일 것을 요구한다. COLMAP 4.0.4 의 global mapper 는 BA 앞에서 관계를 다시 추정한다.
    그래서 `ingest video sfm` 은 crop 이 있는 frame set 에서 mapper 뒤에 설정값을 모델에 다시 적고, 관계를 고정한 BA 를
    한 번 더 돌린다. mapper 는 바꾸지 않는다.
  * §13 (`:634-666`) 의 목록에 거부가 더해진다 (모두 ContractError, exit 2, `sfm.json` 을 쓰지 않음). 결과의 rig 관계가
    설정값과 다르거나 잴 수 없음, 그리고 360 SfM 에서 COLMAP 이 재구성을 둘 이상 냄 (global 과 incremental 모두). 뒤의
    것은 `:425-426` 의 "여러 개면 거부" 를 실제 COLMAP 의 binary 결과에도 지키는 것이다. 지금 코드는 TXT 로 바꾼
    `sparse/0` 만 세므로 둘째 재구성을 보지 못한다 (Phase 9 O-11). 뒤의 명령이 0 번 재구성만 다루므로 이 거부는
    `--component` 로 넘을 수 없다. video 와 image_set 에는 그 구멍이 그대로 남는다. 기존 행은 그대로이고 약해지지 않는다
    (Phase 10 §13.3 S2).
  * `:415-417` 의 `commands` 에는 더해진 COLMAP 명령이 실제로 돈 순서로 남고, `options` 에는 `rig_relation` 이 더해진다.
    SfmRecord 는 1.1 이 되어 검사의 값과 판정을 `rig_relation` 에 담는다. 1.0 레코드는 그대로 읽히고 그 필드는 null
    이다. 대체 SfM (`:421`) 은 값을 재서 적되 `not_judged` 이고 거부하지 않는다.
  * 이 개정 앞에 만든 360 SfM 을 `eval register` 와 `dataset from-sfm` 은 지금처럼 받는다. 그것을 거부하는 것은 Phase 10
    의 `ingest tags triangulate --sfm` 뿐이다.
  * 규칙, 허용치와 그 근거, 한계는 Phase 10 §13.9 의 P10-36 문단이다.
* RD38 (P10-37; `:359`, `:371-372`, `:382`, `:394`, `:398-399`, `:403-404`, `:433-478`, `:501`, `:522-524`, `:634-666`).
  PO 문구: "이중 어안 360 영상 입력 (렌즈별 fisheye 모델, 렌즈 rig 고정, 렌즈 마스크)."
  * `:394` 의 kind 에 넷째 `dual_fisheye` 가 더해진다. 스티칭하지 않은 RICOH THETA 영상 파일 하나이고, 투영 증거 (Image
    Type 2) 와 PO 가 주는 렌즈 보정 파일이 반드시 있어야 한다. 보정 파일에 적힌 영상 크기가 다르면 거부한다. §17.10 이
    적은 `--kind video360` 의 거부는 메시지까지 그대로다.
  * 이 kind 에서 `:359` 의 카메라 하나는 렌즈마다 하나로, `:382` 의 "translation 은 0" 은 두 렌즈 사이의 0 이 아닌
    고정된 상대 위치로 읽는다. 앞 렌즈는 필수이고 뒤 렌즈는 선택이다 (PO 답 2026-12-26). 앞 렌즈만 있으면 카메라가
    하나이고 검사할 rig 관계도 없다. 상대 위치는 길이 1 로 적으므로 이 재구성도 `:420` 의 `arbitrary_scale` 이고, 미터는
    §7 의 registration 에서만 나온다.
  * `:403-404` 의 "COLMAP 은 이름이 어긋난 mask 를 조용히 무시한다" 는 그대로 참이다. COLMAP 4.0.4 는 mask 를 찾지 못한
    이미지도 말없이 뺀다 **[ran]** (Phase 10 §13.9). 그래서 이 kind 에서는 모든 이미지에 mask 가 있어야 하고, 하나라도
    없으면 frame set 의 검사가 거부한다. 렌즈마다의 마스크 PNG 도 입력으로 받는다.
  * SfM 은 이 kind 에서만 incremental mapper 와 고정된 K 를 요구하고, 사용자가 두 옵션을 적지 않으면 거부한다.
  * dataset (`:501`, `:522-524`) 은 렌즈 화상이 아니라 렌즈마다 자른 pinhole crop 을 담는다. source 는 `video360`,
    capture group 은 영상 프레임마다 하나 (`camera_rig`) 다. PINHOLE·SIMPLE_PINHOLE 이 아닌 카메라의 거부는 모든 kind 에
    더해진다.
  * §7 (`:433-478`) 의 claim. PO 문구: "SfM 자체 보정으로 만든 파일은 개발과 진단에만 쓴다. 측정에는 체커보드 보정
    파일을 쓴다." 그래서 체커보드가 아닌 렌즈 보정으로 만든 SfM 의 정합은 임계값과 관계없이 claim 이 거부되고 diagnostic
    으로 남는다. 어느 보정인지는 SfmRecord 에 이미 있는 `intrinsics_source` 가 적고, `dataset from-sfm` 은 그 값이 frame
    set 의 보정 파일과 다르면 거부한다. §13 (`:634-666`) 의 목록에 두 거부가 더해진다. RegistrationRecord 의 필드와 판은
    그대로다.
  * 규칙은 Phase 10 §13.9 의 P10-37 문단이다. `:398-399` 의 `crops`·`masks` 옆에 더하는 필드는 같은 절의 **레코드 버전**
    의 필드 목록에 있다.
* RD42 (P10-38; §17.9 의 RD16–RD18, `:1018-1034`). PO 문구: "360+휴대폰 조합은 보류한다. 초점거리 진단만 남긴다."
  * RD16 (kind `combined`, part 둘, 조합의 SfM) 과 RD18 (조합의 dataset) 은 보류다. 규칙은 지우지 않으며, PO 가 다시 열
    때까지 어느 단계 PR 도 구현하지 않는다.
  * RD17 은 초점 진단 `focal_diagnostics[]` 만 살아 있고, 조합의 options 는 보류다.
  * §17.9 의 `:998` 과 `:1035-1038` 이 말한 V1 후속 2 의 내용은 P10-36 과 초점 진단으로 바뀐다.
* 테스트. 새 번호는 T55 다음부터 매긴다. V1 후속 2 가 T56–T63 과 T64·T65, P10-37 의 단계 PR 이 T66–T78 을 쓴다. 표와
  잡는 변이는 Phase 10 §13.9 에 있다. 이름 있는 기존 테스트 변경은 FrameSetRecord 의 판을 글자로 적은
  `tests/test_phase3_interval_select.py` 의 단언뿐이고, Phase 10 §13.9 의 **이름 있는 테스트 변경** 목록에 있다. 각 단계
  PR 이 구현 사실을 이 §17 에 적는다.

### 17.14 P10-36 과 초점 진단의 구현 기록 (V1 후속 2)

§17.13 의 끝 (`:1364-1365`) 이 각 단계 PR 에 맡긴 구현 사실 가운데 V1 후속 2 (`claude/phase10-v1fu-rig`) 의 몫이다.
규칙은 Phase 10 §13.9 의 P10-36 ①–⑭ 와 P10-38 ② 이고, 계약이 정하지 않아 고른 읽기는 Phase 10 §12.2 의 "V1 후속 2" 에
있다. 아래 `:N` 은 base `e3acd74` 에서 이 파일의 줄이고, 이 PR 이 더한 코드는 함수 이름으로 적는다. 이 소절은 파일 끝에
붙어 밀리는 줄이 없다.

* 만든 것.
  * `minegs/ingest/video/sfm/base.py`: 폴더 이름 `MAPPER_DIR` (`mapper`) 과 `FREE_RIG_DIR` (`free_rig`), 두 backend 가
    함께 쓰는 명령 조각 `model_to_text`·`rig_bundle_adjuster`·`free_rig_commands`, 그리고 `SfMBackend.output_dirs`.
    `run` 은 첫 명령 앞에서 그 폴더들을 만든다. COLMAP 4.0.4 는 `--output_path` 의 폴더가 없으면 `rig_configurator` 가
    abort 하고 `bundle_adjuster` 가 exit 1 로 끝나기 때문이다 **[ran]**.
  * `minegs/ingest/video/sfm/colmap_global.py` 와 `minegs/ingest/video/sfm/colmap_incremental.py`: 아래의 명령 목록. rig
    설정이 없는 실행의 목록은 바이트 그대로다.
  * `minegs/ingest/video/rig.py`: 검사의 순수 함수 `measure_rig_relation` 과 그 결과 `RigMeasurement`, crop 레코드에서
    설정값을 얻는 `crop_cam_from_rig`, 허용치 `RIG_ROTATION_TOL_DEG` 와 `RIG_TRANSLATION_TOL_STEP` (둘 다 1e-6). 순수
    함수는 파일을 읽지 않고, 거부하지 않으며, crop 과 COLMAP 을 모른다. 설정한 상대 위치가 0 이 아닌 rig 도 받으므로
    P10-37 이 그대로 쓸 수 있다. `rig_config_from_crops` 의 출력은 그대로다. K 를 견주는 순수 함수 `crop_k_deviation` 과
    그 한계 `CROP_K_TOL` (1e-6) 도 여기에 있다.
  * `minegs/ingest/common/colmap_io.py`: `read_images_by_name`.
  * `minegs/ingest/common/focal35.py` (새 파일): 35 mm 환산 초점거리를 읽는 `quicktime_focal_35mm` 과 `exif_focal_35mm`.
    상자를 걷는 함수는 `minegs/ingest/common/projection_evidence.py` 의 것이고 그 파일은 고치지 않았다.
  * `minegs/ingest/video/models.py` 와 `minegs/ingest/video/build.py`: FrameSetRecord 1.2 와 `CameraMetadata`, 값을 읽어
    적는 `_camera_metadata`.
  * `minegs/ingest/video/sfm/models.py`: SfmRecord 1.1 과
    `RigRelation`·`RigWorst`·`RigTolerance`·`FreeRigBA`·`FocalDiagnostic`.
  * `minegs/ingest/video/sfm/run.py`: 재구성의 수를 보는 `_require_one_model`, 관계를 재고 거부하고 기록하는
    `_measure_rig`·`_require_unchanged`·`_rig_relation`, K 를 고정하지 않은 실행을 막는 `require_fixed_crop_k`, 결과의 K
    를 보는 `_require_crop_k`, 초점 진단 `_focal_diagnostics`.
  * `minegs/cli/ingest.py` 의 `ingest video sfm`: `--dry-run`, 그리고 `--component` 와 `--fix-intrinsics` 의 도움말. 새
    옵션은 없고, 검사를 끄는 옵션도 없다 (P10-36 ①).
* 명령 (P10-36 ②·③·⑤·⑩). rig 설정이 있는 실행, 곧 crop 이 있는 frame set 의 실행은 아래 순서로 COLMAP 을 부른다. 괄호는
  입력과 출력의 폴더다.

  ```text
  global        1 feature_extractor      2 rig_configurator (database)      3 matcher
                4 global_mapper (mapper/)                 5 rig_configurator (mapper/0 → sparse/0)
                6 bundle_adjuster (sparse/0, 관계 고정)   7 model_converter (sparse/0)
                8 bundle_adjuster (sparse/0 → free_rig/0, 관계 풂)     9 model_converter (free_rig/0)
  incremental   1 feature_extractor      2 rig_configurator (database)      3 matcher
                4 mapper (sparse/, --Mapper.ba_refine_sensor_from_rig 0)    5 model_converter (sparse/0)
                6 bundle_adjuster (sparse/0 → free_rig/0, 관계 풂)     7 model_converter (free_rig/0)
  ```

  관계를 고정한 BA (global 의 6 번) 에는 `fix_intrinsics` 일 때만 K 를 고정하는 옵션 셋을 넘기고, 관계를 푼 진단 BA 에는
  언제나 넘긴다. K 를 고정하지 않은 목록은 명령을 만드는 함수에만 남는다. 실제 실행과 `--dry-run` 은 그 앞에서 거부된다
  (다음 항목). `extra` 는 지금처럼 mapper 에만 간다. `--GlobalMapper.ba_refine_sensor_from_rig` 는 넘기지 않는다.
* K 를 고정하지 않은 360 실행 (PO 답 2026-12-27; Phase 10 §12.6 의 V1 후속 2 PQ4). crop 의 K 는 minegs 가 정한 값이라
  정확하다. crop 이 있는 frame set 의 실제 실행에서 `fix_intrinsics` 가 꺼져 있으면 `run_sfm` 이 거부한다. 자리는 COLMAP
  을 부르기 전이고, `overwrite` 가 앞의 결과를 지우기 전이다. P10-14 앞의 crop 이름은 옵션과 관계없이 frame set 을 다시
  만들어야 하므로 그 거부가 먼저다. `--dry-run` 도 같은 함수로 거부하고 명령을 찍지 않는다. 메시지는 `--fix-intrinsics`
  와 e2e 설정의 `sfm_options.fix_intrinsics: true` 를 둘 다 적는다. 값을 대신 켜지 않는다: 넘겨받은 옵션 객체는 그대로고
  기본값도 False 그대로다. 대체 실행과 crop 이 없는 frame set 은 전과 같다.
* 결과의 K (같은 PO 답). 실제 실행은 관계의 검사 바로 뒤에, 고른 모델의 K 를 CropRecord 의 K 와 견준다. 식과 한계는 TH7
  과 같다: 등록된 crop 마다 fx, fy, cx, cy 의 `|K_model / K_crop − 1|` 이 1e-6 이하여야 한다. 넘으면 exit 2 이고
  메시지는 최댓값, crop 이름, 값의 이름, 한계, COLMAP 의 판을 적는다. 견줄 K 를 읽을 수 없는 camera (PINHOLE 과
  SIMPLE_PINHOLE 이 아닌 모델, 유한하지 않은 값, `cameras.txt` 에 없는 id) 도 거부한다. 대체 실행의 K 는 판정하지
  않는다.
* 검사의 자리와 근거 (P10-36 ④·⑥–⑩). `_reconstruct` 는 backend 가 끝나면 먼저 재구성의 수를 보고, 재구성을 고른 뒤
  레코드를 만들기 전에 관계를 본다. 근거는 고른 모델의 `images.txt` 와 frame set 의 CropRecord 뿐이다. `rigs.txt`,
  `frames.txt`, `rig_config.json` 은 근거로 읽지 않는다. `free_rig/0` 은 관계가 통과한 뒤에만 읽는다. 그래서 움직인
  관계의 거부가 진단 모델의 결함에 가리지 않는다.
  * 재는 법. 파노라마마다 CropRecord 순서의 첫 등록 crop 이 기준이고, 나머지 등록 crop 을 기준과 비교한다. 회전 차이는
    sine 과 cosine 으로 atan2 를 써서 낸다. acos 만으로는 1e-6° 를 가르지 못한다. 중심 차이는 crop 의 중심과, 기준 crop
    의 자세에서 설정값이 정하는 자리 사이의 거리다. 그 거리를 연속한 등록 파노라마의 rig 원점 사이 간격의 중앙값으로
    나눈다. 파노라마의 순서는 CropRecord 에 처음 나온 순서이고 TH9 와 같다.
* §13 (`:634-666`) 에 더해진 거부 (읽기로; 줄은 그대로). 모두 ContractError (exit 2) 이고 `sfm.json` 을 쓰지 않는다.
  K 를 고정하지 않은 실행과 `rig_config` 의 거부는 COLMAP 앞이고, 나머지는 COLMAP 이 끝난 뒤이며 이 실행이 만든 출력
  디렉터리를 지운다. 앞의 일곱은 crop 이 있는 frame set 에서만 나온다.
  * 실제 실행과 `--dry-run`: `fix_intrinsics` 가 꺼져 있다 (위).
  * 실제 실행: 결과의 K 가 CropRecord 의 K 와 1e-6 넘게 다르거나, 견줄 K 를 읽을 수 없다 (위).
  * 실제 실행: mapper 의 폴더 (global 은 `mapper/`, incremental 은 `sparse/`) 에 `cameras.bin` 이나 `cameras.txt` 가 든
    디렉터리가 둘 이상이거나, 하나인데 이름이 `0` 이 아니다. `--component` 를 주어도 같다. 메시지는 mapper, 폴더,
    디렉터리 이름을 적는다.
  * 실제 실행: 관계가 1e-6° 나 간격 중앙값의 1e-6 배를 넘는다. 메시지는 두 최댓값, 저마다의 crop 이름, 두 허용치, COLMAP
    의 판을 적는다.
  * 실제 실행: 관계를 판정할 수 없다. 사유는 `fewer_than_two_registered_parents`, `zero_median_step`,
    `no_parent_with_two_crops` 이고, 메시지가 사유와 등록 파노라마 수와 비교한 crop 수를 적는다. 파노라마가 하나만
    등록된 실제 실행 (예: `--max-frames 1`) 도 여기에 든다.
  * 실제 실행: 등록된 이미지에 그 이름의 CropRecord 가 없다 (`sparse/0` 과 `free_rig/0`). 건너뛰면 그 이미지가 rig 의
    어디에 놓였는지 모르는 채 `unchanged` 가 되기 때문이다.
  * 실제 실행과 대체 실행: `images.txt` 를 읽을 수 없거나, 이미지 줄이 아닌 줄이 있거나, 같은 이름이 두 번 나온다.
  * 모든 kind, 실제 실행과 대체 실행: `sparse/` 의 텍스트 모델을 읽을 수 없다. UTF-8 이 아닌 바이트, 잘린 줄, 숫자가
    아니거나 범위를 벗어난 값, 폭이나 높이가 1 보다 작은 camera, 초점거리가 없는 camera 가 여기에 든다. 이 PR 앞에서는
    초점거리가 없는 camera 는 그대로 기록되고, 나머지는 traceback (exit 1) 이었다 **[ran]**. `read_model` 은 고치지
    않았다. `run_sfm` 이 그 예외를 거부로 바꾸고, 예외 없이 읽히는 두 가지 camera 는 고른 모델에서 직접 본다. 초점거리
    뒤에서 잘린 camera 줄은 지금처럼 기록된다.
  * crop 이 없는 frame set 에 `SfMOptions.rig_config` 가 들어 있다 (Python 호출과 e2e 의 `sfm_options` 에서만 생긴다).
    rig 는 crop 레코드에서만 오고 관계의 검사도 그 레코드와 비교하므로, 이런 rig 로 만든 결과는 검사할 수 없다. 조용히
    버리지 않고, COLMAP 을 부르기 전에 그리고 `overwrite` 가 앞의 결과를 지우기 전에 거부한다. 이 PR 앞에서는 검사 없이
    그 rig 로 돌았다 **[ran]**.
  * 그대로인 것: mapper 가 모델을 남기지 않은 경우의 거부. 실제 COLMAP 4.0.4 의 mapper 는 모델이 없으면 0 이 아닌 값으로
    끝나므로 (소스 `src/colmap/exe/sfm.cc:278-281`, `:377-380`) **[read]** 지금의 "colmap global_mapper failed with exit
    code N" (incremental 은 "colmap mapper …") 이 나온다. "SfM produced no reconstruction" 은 모델 없이 exit 0 으로
    끝나는 도구에 남는다.
* `read_images_by_name` 과 `read_model`. `read_model` 은 이미지 이름을 첫 공백에서 자른다. `R001 (0).png` 같은
  파노라마의 crop 은 그 이름으로 레코드를 찾지 못해, COLMAP 이 바르게 끝낸 실행도 거부하게 된다 **[ran]** (계획 단계의
  scratch). 그래서 이름을 통째로 읽는 함수를 따로 더해 관계의 검사와 초점 진단에만 쓴다. `read_model` 은 고치지 않았다.
  고치면 지금 그런 이름에서 멈추는 `visual run` 이 학습까지 가게 되어 기존 거부가 약해진다 (Phase 10 §13.3 S2)
  **[ran]**.
* SfmRecord 1.1. `SCHEMA_VERSION` 과 `schema_version` 필드 기본값이 "1.1" 이고, MIGRATIONS 의 1.0→1.1 은 no-op 이다. 1.0
  파일은 두 새 필드가 null 로 읽히고 고쳐 쓰이지 않는다. 더 새로운 판은 거부된다.
  * `rig_relation`: `method` (`global_rerig_ba`, `incremental_fixed`, `substituted`), `n_parents` (등록 파노라마 수),
    `n_pairs` (기준과 비교한 등록 crop 수), `max_rotation_deg`, `max_translation_over_step`, `worst` 의 `rotation` 과
    `translation` (두 최댓값의 crop 이름), `tolerance` 의 `rotation_deg` 와 `translation_step`, `free_ba` 의
    `max_rotation_deg` 와 `max_translation_over_step`, `verdict` (`unchanged`, `not_judged`), `null_reasons`. rig 가
    없는 SfM 과 1.0 레코드에서는 null 이다.
  * `null_reasons` 의 key 는 null 인 값의 자리 (`max_translation_over_step`, `worst.rotation`,
    `free_ba.max_rotation_deg` 처럼) 이고 값은 사유다. 대체 실행의 `free_ba` 는 null 이고 사유는 `substituted_execution`
    이다. 잴 수 있는 값은 null 로 두지 않는다. 예를 들어 등록 파노라마가 하나면 회전과 두 crop 이름은 그대로 적고,
    간격으로 나눈 값만 null 이다.
  * `options.rig_relation` 은 crop 이 있을 때만 `"fixed"` 이고, 대체 실행에도 적는다. 적지 않으면 대체 실행으로 만든 360
    작업 폴더를 `visual run` 이 재개하지 못한다.
  * `verdict: "unchanged"` 는 COLMAP 이 관계를 움직이지 않았다는 뜻뿐이다. 스티칭, yaw 의 부호, 자세가 맞다는 뜻이
    아니다. `free_ba` 에는 한계도 판정도 없다.
* FrameSetRecord 1.2. 판과 필드 기본값이 "1.2" 이고 1.1→1.2 도 no-op 이다. 더한 필드는 `camera_metadata` 하나다:
  `focal_35mm` (0 보다 큰 유한한 수), `source` (`quicktime_mdta`), `key`. 영상 파일 (`video`, `video360`) 이면 frame set
  을 만들 때 읽고, 폴더면 null 이다. 레코드가 원본의 이름만 갖고 경로를 갖지 않으므로 뒤의 단계는 영상을 다시 열 수
  없다.
  * 읽는 자리는 `moov/meta` 의 key `com.apple.quicktime.camera.focal_length.35mm_equivalent` 하나다. 값의 형식은 UTF-8
    (1), 부호 있는 정수 (21, 65, 66, 67, 74), 부호 없는 정수 (22, 75–78), 실수 (23, 24) 를 받는다. 없거나, 깨졌거나,
    읽을 수 없거나, 0 보다 큰 유한한 수가 아니면 null 이고 거부하지 않는다.
* 초점 진단 `focal_diagnostics[]` (P10-38 ②; §17.9 의 RD17, `:1030-1031`). 고른 모델의 camera 마다 한 항목이고 모든 kind
  와 대체 실행에 적는다. 필드는 Phase 10 §13.6 의 "초점 진단" 그대로다.
  * `focal_px` 는 초점거리가 하나인 모델 (`SIMPLE_*`, `RADIAL*`) 이면 그 값, 둘이면 √|fx·fy| 다. COLMAP 4.0.4 의 BA 에는
    초점거리의 아래쪽 한계가 없어서 (소스 `src/colmap/estimators/bundle_adjustment_ceres.cc`) **[read]** 하나가 음수로
    끝날 수 있다. 그때 곱의 제곱근이 예외를 내면 끝난 재구성이 지워지므로 절댓값을 쓴다. 부호는 `cameras[].params` 에
    그대로 있다. `ratio` 는 `focal_px / expected_focal_px` 이고 `status` 가 `compared` 일 때만 있다.
  * `status`: crop 은 `synthetic_crop_K` 다. 영상 파일은 `camera_metadata` 의 값을 쓰고, 없으면 `no_35mm_value` 다.
    폴더는 그 camera 에 등록된 사진의 EXIF 0xA405 를 읽어, 하나도 없으면 `no_35mm_value`, 모두 같으면 `compared`, 그
    밖은 `mixed_35mm` 다. `part` 는 언제나 null 이다.
  * 임계값, 거부, console 줄은 없고 exit code 도 바꾸지 않는다. EXIF 가 깨진 사진은 값이 없는 사진이다. (그런 사진에는
    Pillow 자신의 경고가 stderr 에 나올 수 있다.) 같은 이름이 두 번 나오는 사진 모델도 여기서 거부하지 않는다: 그 모델의
    진단은 `no_35mm_value` 이고, 모델을 쓰는 뒤의 단계가 지금처럼 거부한다.
  * 값은 frame set 을 만들 때 읽으므로 이 PR 앞에 만든 영상의 frame set 에는 없다. 그런 frame set 의
    `camera_metadata: null` 과 `no_35mm_value` 는 "key 가 없음" 이 아니라 "읽지 않음" 이다. 값이 필요하면 frame set 을
    다시 만든다.
* `--dry-run`. 360 frame set 에서도 실제로 돌릴 명령을 그대로 찍는다: rig 설정의 경로를 채우되 파일은 쓰지 않는다. 줄은
  `typer.echo` 로 찍는다. 앞의 `console.print` 는 터미널 폭에서 줄을 꺾고, 경로의 `[x]` 와 `:x:` 를 서식으로 읽었다
  **[ran]**. `--fix-intrinsics` 가 없으면 명령 대신 실행과 같은 거부를 낸다.
* `run_sfm` 은 넘겨받은 `SfMOptions` 를 고치지 않고 사본으로 일한다. rig 설정은 그 frame set 의 crop 레코드에서만 온다.
  그래서 360 frame set 에 쓴 옵션 객체를 다시 써도 앞 자료의 rig 가 따라오지 않는다. crop 이 없는 frame set 에 부르는
  쪽이 넣은 rig 설정은 위의 거부대로 받지 않는다.
* 이 PR 앞의 산출물. 옛 360 SfM 은 1.1 로 읽히고 `rig_relation` 이 null 이다. `eval register` 와 `dataset from-sfm` 은
  그것을 지금처럼 받고 (`:1331-1332`), Phase 10 의 `ingest tags triangulate --sfm` 은 거부하며, `visual run` 의 재개는
  "differs" 로 본다 (Phase 9 §12.11). 거꾸로, 이 PR 뒤에 만든 frame set (1.2) 과 SfM (1.1) 은 앞의 commit 이 읽지 못한다
  ("newer than supported", exit 2).
* 디스크. global mapper 로 만든 360 SfM 의 디렉터리는 모델 셋 (`mapper/0`, `sparse/0`, `free_rig/0`) 을 갖는다.
  incremental 은 `sparse/0` 과 `free_rig/0` 이다. `mapper/` 와 `free_rig/` 를 읽는 뒤의 단계는 없다.
* 테스트 (T56–T65, T79, T80). T56–T65 의 번호는 Phase 10 §13.9 의 표대로다. T79 와 T80 은 그 표 뒤의 PO 답에서 왔고,
  T66–T78 이 P10-37 의 몫이라 그 다음 번호를 썼다. 이름 있는 기존 테스트 변경은 `tests/test_phase3_interval_select.py`
  에서 FrameSetRecord 의 판을 적은 단언뿐이다: 지금의 판 "1.1" 을 "1.2" 로, 다른 넷은 `FrameSetRecord.SCHEMA_VERSION` 을
  읽게, "더 새 판" 은 "1.3" 으로 바꿨다. 괄호 안은 항목 수다.

| T | 테스트 | 보는 것 |
|---|---|---|
| T56 | `tests/test_phase3_rig_relation.py` 의 `test_t56_the_global_commands_with_and_without_a_rig`, `test_t56_every_output_directory_exists_when_its_command_runs` (4) | 글자 그대로 적은 global 의 아홉 명령과 rig 가 없을 때의 네 명령. 모든 `--output_path` 의 폴더가 그 명령이 시작할 때 있고, rig 가 없으면 `sparse/` 만 만든다 |
| T57 | `test_t57_the_incremental_commands_with_and_without_a_rig` | incremental 의 일곱 명령과 rig 가 없을 때의 네 명령. 관계를 고정하는 옵션은 rig 가 있을 때 `mapper` 에만 있다 |
| T58 | `test_t58_k_is_held_with_fix_intrinsics_and_always_in_the_diagnostic` (4) | K 를 고정하는 옵션 셋은 6 번에서 `fix_intrinsics` 일 때만, 진단 BA 에서는 언제나 있다 |
| T59 | `test_t59_a_kept_ring_is_below_both_tolerances_and_a_small_move_above`, `test_t59_the_reference_is_the_first_registered_crop`, `test_t59_the_step_follows_the_panoramas_in_record_order`, `test_t59_a_rig_whose_members_are_apart` | 좌표가 1000 근처인 두 줄 pitch 의 ring 이 17 자리 텍스트를 지나도 두 허용치 아래다. crop 하나를 1e-5° 돌리거나 중심을 간격의 1e-5 배 옮기면 그 값이 그 crop 이름과 함께 나온다. 첫 crop 이 등록되지 않은 파노라마, 파노라마의 순서, 간격 1·2·10 의 평균이 아닌 중앙값, 상대 위치가 0 이 아닌 rig |
| T60 | `test_t60_a_real_run_that_kept_the_relation_is_recorded` (2), `test_t60_a_diagnostic_without_a_value_says_why_and_refuses_nothing`, `test_t60_a_real_run_with_spaces_in_the_file_names_is_recorded`, `test_t60_a_relation_that_moved_is_refused_with_its_values` (2), `test_t60_a_moved_relation_is_refused_without_the_diagnostic_model`, `test_t60_a_relation_that_cannot_be_judged_is_refused` (2), `test_t60_a_mapper_that_left_more_than_reconstruction_0_is_refused` (6), `test_t60_a_text_model_counts_as_a_reconstruction_too`, `test_t60_an_image_without_a_crop_record_is_refused` (2), `test_t60_a_line_that_is_no_image_line_is_refused` (8), `test_t60_an_unreadable_model_is_refused` (7), `test_t60_an_image_name_that_appears_twice_is_refused` (2) | 실제 실행이라고 보고하는 backend 를 CLI 로 돌린다. 위 거부마다 exit 2, traceback 없음, 출력 디렉터리 없음, 메시지의 값. 통과하는 쌍둥이는 mapper 마다 exit 0, `unchanged`, 맞는 `method`, `free_rig/0` 에서 온 `free_ba` 다. `free_ba` 의 값 하나를 잴 수 없으면 사유와 null 이고 거부가 아니다. 이미지 줄이 아닌 줄과 UTF-8 이 아닌 파일은 `sparse/0` 과 `free_rig/0` 에서, 잘린 camera 줄 (둘), 폭이 0 인 camera, 범위를 벗어난 색은 `sparse/0` 에서 본다. 관계의 거부, 판정할 수 없음, 재구성의 수, 레코드 없는 이미지, 읽을 수 없는 모델의 메시지는 Phase 9 의 `visual_violations` 도 지난다 |
| T61 | `test_t61_a_substituted_run_is_recorded_and_not_judged`, `test_t61_an_image_without_a_crop_record_is_left_out_of_a_substituted_run`, `test_t61_only_what_cannot_be_had_is_null`, `test_t61_image_names_with_spaces_are_read_whole` | 대체 실행은 0.1° 를 재서 적고 `not_judged` 다. 레코드 없는 이미지는 거부하지 않고 재지 않는다 (`n_pairs` 가 하나 준다). null 은 잴 수 없는 값에만 있고 모두 사유가 있다. 공백이 든 이름도 레코드를 찾는다 |
| T62 | `test_t62_a_1_0_record_reads_as_1_1_without_a_relation`, `test_t62_other_kinds_have_no_relation_and_no_option_key` (2), `test_t62_a_real_run_of_the_other_kinds_is_judged_as_before` (2), `test_t62_a_model_of_the_other_kinds_that_cannot_be_read_is_refused`, `test_t62_a_rig_config_for_a_set_without_crops_is_refused` | 1.0 파일의 읽기, 더 새 판의 거부. video 와 image_set 은 `rig_relation` 이 null 이고 `options` 에 그 key 가 없으며, 360 실행에 쓴 옵션 객체를 다시 써도 같다. 그 둘의 실제 실행은 binary 뿐인 둘째 재구성이 있어도 지금처럼 지난다 (O-11). 읽을 수 없는 모델은 이 kind 에서도 exit 2 다. crop 이 없는데 준 `rig_config` 는 앞의 결과를 지우기 전에 거부된다 |
| T63 | `test_t63_the_dry_run_prints_the_commands_of_the_run` (2) | `--dry-run` 의 줄이 실행의 목록과 같다 (폭 60, OUT 이름에 `[x]` 와 `:x:`). OUT 을 만들지 않는다 |
| T64 | `tests/test_phase3_focal_diagnostic.py` 의 `test_t64_a_video_with_the_key_is_compared`, `test_t64_photos_are_compared_only_when_they_all_state_one_value` (10), `test_t64_each_camera_has_its_own_photos`, `test_t64_a_360_crop_has_the_k_minegs_gave_it`, `test_t64_the_focal_length_of_each_camera_model` (4), `test_t64_a_wild_ratio_changes_neither_the_exit_code_nor_the_output`, `test_t64_a_photo_with_a_damaged_exif_block_does_not_cost_the_reconstruction` (3), `test_t64_a_focal_length_below_zero_does_not_cost_the_reconstruction`, `test_t64_a_model_that_names_a_photo_twice_is_recorded_as_before`, `test_t64_exif_in_a_png_and_in_what_is_no_photo` | 네 status 와 식의 값. camera 마다 자기 사진만 보고 등록되지 않은 사진은 보지 않는다. 비율이 10 배나 0.1 배여도 exit 0 이고 출력이 바이트까지 같다. 깨진 EXIF, 음수인 fy, 같은 이름 두 번이 재구성을 버리게 하지 않는다 |
| T65 | `test_t65_the_value_is_read_in_every_number_type` (30), `test_t65_what_is_missing_or_no_focal_length_is_null` (15), `test_t65_a_file_that_cannot_be_walked_is_null`, `test_t65_a_key_of_size_zero_does_not_hang_the_reader`, `test_t65_the_frame_set_of_a_video_records_the_value_and_its_key`, `test_t65_a_1_1_video_set_loads_and_has_no_value`, `test_t65_a_1_0_photo_set_loads` | `moov/meta` 의 값이 형식마다, QuickTime 과 ISO 의 `meta` 두 꼴에서 읽힌다. 다른 자리, 다른 key, 0, 음수, NaN, 무한대, 깨진 상자는 null 이다. 크기 0 인 key 는 자식 프로세스에서 바로 끝난다. frame set 의 레코드와 1.0·1.1 의 읽기 |
| T79 | `tests/test_phase3_rig_relation.py` 의 `test_t79_a_real_360_run_without_fixed_k_is_refused` (2), `test_t79_the_refusal_comes_before_overwrite_removes_anything` (2), `test_t79_the_dry_run_is_refused_too` (2), `test_t79_crop_names_from_before_p10_14_keep_their_own_refusal`, `test_t79_a_substituted_run_is_left_as_it_was`, `test_t79_the_other_kinds_are_left_as_they_were` (2) | CLI 의 두 mapper 에서 exit 2, 메시지에 두 방법, COLMAP 을 부르지 않음, OUT 없음. 옵션을 주지 않은 Python 호출과 기본 옵션도 거부되고 `overwrite` 가 있어도 앞의 결과가 바이트 그대로다. `--dry-run` 은 명령을 찍지 않는다. 옛 crop 이름의 거부가 먼저다. 대체 실행은 K 가 1 % 달라도 기록된다. video 와 image_set 의 실제 실행과 `--dry-run` 은 옵션 없이 지난다 |
| T80 | `test_t80_a_result_with_another_k_is_refused` (2), `test_t80_the_k_quarter_too_short_of_the_run_that_raised_it`, `test_t80_one_camera_of_the_ring_is_enough` (6), `test_t80_the_deviation_is_th7`, `test_t80_each_parameter_is_compared_with_its_own`, `test_t80_a_crop_whose_name_has_a_space_is_compared_too` | fy 가 2e-6 길면 값, crop, `fy`, 한계, COLMAP 의 판을 적고 거부하며 5e-7 이면 지난다. PQ4 를 부른 fy 0.755 배도 거부한다. 기울어진 줄의 view 하나의 camera 만 달라도 (cx, 음수, NaN, 잘린 줄, 다른 모델, 없는 id) 거부한다. 한계는 `max_k_deviation` 과 같은 수이고, 값은 같은 모델에서 triangulate 의 TH7 과 같다. 등록되지 않은 crop 은 보지 않는다. 네 값은 저마다 자기 값과 견주고, 레코드의 cx 가 0 이면 거부다. 공백이 든 이름의 crop 도 견준다 |

* 변이. scratch 의 저장소 사본에 변이를 하나씩 넣어 새 테스트로 돌렸다 **[ran]** (2026-12-27, commit 하지 않음, 사본은
  지움). T79 와 T80 의 39 개는 따로 돌려 모두 잡혔다. T56–T63 의 67 개와 T64·T65 의 48 개, T47 의 하나가 모두 잡혔다. 첫
  실행에서는 key 크기의 위쪽 검사를 뺀 변이 하나가 살아남았다. 그 경우의 입력이 다른 까닭으로 통과하고 있었으므로 입력을
  고쳐 다시 돌렸다. 리뷰가 찾은, 앞의 테스트가 잡지 못하던 변이도 테스트를 더해 이 수에 들었다: 중앙값 대신 평균, 사유
  없는 `free_ba` 의 null, `free_ba` 로 거부, 대체 실행의 레코드 없는 이미지를 거부, 재구성 수의 검사를 모든 kind 에,
  정수 형식 다섯.

| T | 잡힌 변이 |
|---|---|
| T56 | 6 번을 뺌; 5 번을 뺌; 5 번의 `--database_path` 를 뺌; rig 가 없어도 5 번을 더함; `mapper`, `sparse/0`, `free_rig/0` 폴더를 저마다 만들지 않음 |
| T57 | 옵션을 뺌; rig 가 없어도 옵션을 넘김; 진단 명령 둘을 뺌 |
| T58 | 6 번에서 K 옵션을 뺌; 6 번에 언제나 넣음; 진단 BA 에서 뺌 |
| T59 | 설정값을 자기 자신과 비교; 중심을 보지 않음; pitch 를 무시; 기준을 등록과 관계없이 첫 crop 으로; 설정한 상대 위치를 0 으로; 간격을 camera 중심에서 잼; 파노라마를 등록된 순서로 셈; 간격의 중앙값 대신 평균; `acos` |
| T60 | 검사를 뺌; 회전 허용치 0.5°; 위치 허용치 0.5; 잴 수 없는 값을 거부하지 않음; `mapper/` 를 보지 않음; TXT 가 든 디렉터리만 셈; binary 가 든 디렉터리만 셈; 이름 `0` 을 보지 않음; `--component` 가 거부를 넘김; `free_rig/0` 을 거부 앞에서 읽음; `free_ba` 를 결과 자신에서 잼; 레코드 없는 이미지를 건너뜀; `method` 를 바꿔 적음; 메시지에 COLMAP 의 판이 없음; `free_ba` 의 null 에 사유가 없음; 잴 수 없는 `free_ba` 로 거부; 읽을 수 없는 모델의 예외 셋을 저마다 올림; 초점거리가 없는 camera 를 받음; 폭이 0 인 camera 를 받음; reader 의 여섯 (같은 이름, 없는 파일, UTF-8 아님, 깨진 줄, NaN, 회전이 아닌 quaternion) |
| T61 | 대체 실행을 거부; 대체 실행에서 레코드 없는 이미지를 거부; 간격이 없으면 회전이나 crop 이름도 null; 사유 없는 null (두 자리); 이름을 공백에서 자름 |
| T62 | migration 없음; 필드 기본값 1.0; 모든 kind 에 option key; 넘겨받은 옵션 객체를 고침; 재구성 수의 검사를 모든 kind 의 실제 실행에; crop 이 없는데 준 `rig_config` 를 조용히 버림, 그대로 씀, `overwrite` 뒤에 거부 |
| T63 | rig 설정의 경로를 채우지 않음; `console.print`; `markup=False` 와 `soft_wrap=True` 를 준 `console.print` (`:x:` 가 바뀜) |
| T64 | 먼 비율을 거부; 먼 비율에 줄을 찍음; 섞인 폴더를 `compared` 로; 값 없는 사진을 무시; 이름을 공백에서 자름; 모든 camera 에 모든 사진; 등록되지 않은 사진도 봄; crop 이 영상의 값을 받음; 영상 폴더를 영상 파일로 다룸; fy 를 무시; fx 와 fy 의 평균; RADIAL 의 둘째 값을 fy 로 읽음; 대각 대신 폭; 43.27 대신 43.2666; 비율을 거꾸로; 값이 없는데 출처를 적음; 예외를 좁게 잡음; 음수인 곱의 제곱근; EXIF 0 을 값으로; 이름이 두 번인 모델을 거부; 목록을 쓰지 않음 |
| T65 | key 를 읽지 않음; 1.1→1.2 와 1.0→1.1 의 migration 을 저마다 뺌; key 크기의 검사 전부, 아래쪽만, 위쪽만 뺌; handler 를 보지 않음; ISO 꼴만; QuickTime 꼴만; 첫 `ilst` 항목을 씀; 정수 형식 열 개를 저마다 모름; 부호 있는 정수와 없는 정수를 바꿔 읽음 (둘); 무한대를 받음; 예외 넷을 저마다 올림 |
| T47 | FrameSetRecord 의 필드 기본값을 1.1 로 둠 |
| T79 | 거부를 뺌; 대체 실행도 거부; `overwrite` 뒤에 거부; 값을 말없이 켬; 넘겨받은 객체에 켬; 옵션을 주지 않으면 지남; 사진도 거부; 메시지에서 두 방법을 저마다 뺌; `--dry-run` 을 지남; 사진의 `--dry-run` 을 거부; 옛 crop 이름보다 먼저 거부 |
| T80 | 검사를 뺌; 대체 실행도 판정; 한계 1e-5 와 1e-7; 무한대를 지남; fx 만 봄; fx 와 fy 만 봄; 절댓값끼리 견줌; NaN 을 건너뜀; 첫 crop 만 봄 (둘); 기울어진 줄을 건너뜀; cx 와 cy 를 다른 값과 견줌 (넷); 레코드의 0 으로 나눔, 0 이면 지남; 매개변수의 수를 보지 않음; 잘린 camera 를 건너뜀; 이름을 공백에서 자름; 등록되지 않은 crop 을 거부; 다른 camera 모델을 건너뜀; SIMPLE_PINHOLE 을 거부; 최솟값을 적음; 없는 camera id 에서 KeyError; 메시지에 COLMAP 의 판이 없음 |

* 남은 것 (고치지 않고 보고한다).
  * `eval register` 와 `dataset from-sfm` 은 이 PR 앞의 360 SfM 을 받는다 (P10-36 ⑬ 의 한계).
  * 이 PR 앞에 만든 Phase 3 e2e 작업 디렉터리는 360 의 INGEST 단계를 다시 돌리지 않는다. 지문에 minegs 나 레코드의 판이
    없다 (`minegs/e2e/phase3.py:108-158`).
  * Phase 3 e2e 의 INGEST 는 frame set 을 만든 뒤에 `run_sfm` 을 부른다. 그래서 360 설정에 `sfm_options.fix_intrinsics:
    true` 가 없으면 frame set 을 만드는 시간을 쓴 뒤에 거부된다. `Workflow.execute` 의 `rebuild_from` 으로 다시 돌릴
    때도 frame set 은 새로 만들어지고 앞의 SfM 은 그대로 남는다 **[ran]**. 설정에 옵션을 더하면 다른 설정이 되므로 같은
    작업 디렉터리는 다시 열리지 않는다 (`rebuild_from` 을 주어도 같다). 새 작업 디렉터리로 돌리고, 설정이 `frameset_dir`
    을 적으면 그것도 새 폴더로 바꾼다 **[ran]**.
  * kind `video` 와 `image_set` 의 incremental 실행은 둘째 재구성을 지금처럼 보지 못한다 (Phase 9 O-11).
  * `read_model` 은 이름을 공백에서 자르고, 읽을 수 없는 파일에서 ContractError 가 아닌 예외를 낸다. `run_sfm` 과
    `check_sfm_model` 은 그것을 exit 2 로 바꾸지만, `read_model` 을 직접 부르는 다른 명령은 traceback (exit 1) 으로 끝날
    수 있다 **[read]**.
  * camera 의 값이 NaN 이나 무한대인 모델에서는 `run_sfm` 이 이 PR 앞과 같이 `sfm.json` 을 쓰지만, 그 파일은 읽을 때
    거부된다 (exit 2) **[ran]**. 360 의 실제 실행에서는 K 의 검사가 먼저 거부한다 (T80).
  * 두 이미지 사이에서 정확히 잘린 `images.txt` 는 이미지가 적은 모델로 읽힌다. 두 reader 모두 COLMAP 이 머리에 적은
    이미지 수를 견주지 않는다.
