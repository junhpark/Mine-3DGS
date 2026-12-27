# minegs 아키텍처 v2

지하 갱도 metric Gaussian Splatting 연구 프레임워크. TLS(E57) 와 영상(일반·360)
두 입력 경로, 로컬/RunPod 이중 실행, 정합·형상·체적 평가, 웹 기반 시각화.

## 1. 원칙

1. **데이터셋 계약 하나.** 입력 경로가 무엇이든 `dataset/` 은 같은 모양.
   학습·평가·시각화는 이 계약만 읽는다.
2. **코드 한 벌, 목적별 런타임.** GPU 학습 이미지는 로컬과 RunPod 에서
   digest 까지 동일하게 쓴다. CPU 인제스트는 네이티브 파이썬 또는 CPU 컨테이너를
   허용한다. 거대 단일 컨테이너는 만들지 않는다.
3. **CLI 가 진실의 원천.** UI 는 CLI 가 노출하는 파이썬 API 의 얇은 껍데기.
4. **원본은 로컬에만.** E57·원본 영상은 파드에 올리지 않는다. `dataset/` 만 간다.
5. **좌표 프레임 3계층.** 평가·공간 산출물은 TLS_GLOBAL(m) 로 환원 가능해야 한다.
   학습은 수치안정성을 위해 LOCAL_METRIC(m) 을 쓴다. 프레임 간 변환은 manifest 에
   반드시 명시한다 (§3).
6. **평가 누수는 계약 수준에서 차단.** 어떤 TLS 데이터가 초기화·학습에 들어갔는지
   manifest 가 선언하고, 평가 모듈은 그 선언에 맞지 않는 주장을 거부한다 (§5).
7. **가우시안 중심은 표면이 아니다.** 형상 평가는 항상
   GS → 깊이/메시/표면 표현 → TLS 비교 순서를 따른다. 이 경계는 계약으로 강제된다:
   surface 는 `SurfaceRecord` 를 남기는 명시적 artifact 이고 (`eval/surface/models.py`),
   claim 을 담는 `eval geometry` 는 그 artifact 없이는 실행되지 않는다. 그리고 record 를
   믿는 것이 아니라 점들을 다시 읽어 digest 로 대조하며, artifact 라는 것만으로는 부족하다 —
   `depth_source` 가 이 프로젝트가 렌더한 depth 를 가리킬 때만 accuracy claim 이 열린다
   (Phase 1A 의 외부 depth 는 diagnostic 전용).
8. **모든 산출물에 계보.** raw → dataset → run → eval → export 각 단계가
   입력 해시·설정 해시·git SHA·도구 버전·부모 ID 를 기록한다 (§9).

## 2. 디렉토리

```
minegs/
  minegs/
    core/        config 스키마(pydantic, schema_version + migration), manifest,
                 frames(SE3/Sim3), centerline, chunking, provenance
    dataset/     Phase 0C materialization: build_config(strict), staging_input(0B 계약 reader),
                 frames(SOURCE→TLS→LOCAL), cameras(E57 pinhole→COLMAP, 축 규약), calibrate,
                 materialize(groups·split·holdout·leak-free init·transactional publish),
                 reprojection, golden_gate(report·overlay·Viser sample)
    ingest/
      common/    geometry, equirect, colmap_io               ← 두 경로가 공유
      e57/       _nodes(단일 pye57 seam), inventory+models+exceptions (SOURCE 프레임 계약),
                 images+mapping(증거 기반 station↔image), extract(추출·마스크·manifest),
                 scan_split(deprecated), tiles(PDAL), pose_to_colmap,
                 pano/  PanoSource 어댑터: E57Embedded · ExternalJpeg · VendorExport
      video/     frames(ffmpeg), dedup_blur, masks,
                 sfm/   SfMBackend: COLMAPIncremental · COLMAPGlobal · (exp) GLUEMAP
                 rig.py 360 크롭 → COLMAP rig 정의
    chunks/    plan (ChunkPlanRecord · owner_index · verifier) · run (train_chunks) ·
               compose (ChunkRunSet: core-only stitching · coverage · seam 수치) — Phase 5
    train/     staging (쓰기 가능 복사본 · max_images 서브셋 · init_points→points3D)
      backends/  base.py(BackendCapabilities), gsplat.py
                 (later) splatfacto.py, pgsr.py — INRIA 는 외부 호출만, 저장소 미포함
      runner/    base.py, local.py, runpod.py, sync.py(rclone)
      profiles/  light.yaml, heavy.yaml
    eval/        register/ (initial_alignment, sim3, rigid_icp, diagnostics)
                 surface/  (models=surface·depth manifest 계약 · render=gsplat metric depth · depth 역투영 · TSDF·mesh 추출)
                 geometry/ (accuracy, completeness, chamfer, 분위수)
                 sections/ (중심선 기준 단면 A(s))
                 volume/   (∫A(s)ds, 메시 체적, 설계 대비 여굴·미굴)
                 change/   (epoch 간 차분)
                 render/   (홀드아웃 그룹 PSNR·SSIM·LPIPS)
    viz/         viewer(Viser, loopback) · overlay(파노라마 PanoConvention 추정 보조) · export(.ply/.splat/.spz)
    cli/         typer: ingest / dataset / train / eval / viz / sync
  docker/        Dockerfile.gpu (CUDA, PyTorch, gsplat, COLMAP ≥4.0)
                 Dockerfile.cpu (PDAL, pye57, ffmpeg, COLMAP CPU) — 선택
  configs/
  tests/
  data/                              (git 제외)
    <dataset_id>/
      raw/           E57, mp4, 설계 중심선
      dataset/       ← 계약 (§3)
      runs/<run_id>/     ckpt, point_cloud/*.ply (LOCAL_METRIC), log, run.json
      eval/<eval_id>/    mesh, geometry.json, sections.json (SectionRecord), volume.json, eval.json
      export/<export_id>/ export.json + <run_id>.{ply,splat,spz}
```

## 3. 좌표 프레임

```
SCANNER        개별 스캔 자신의 좌표             ← 0B.3 --raw 추출 (unregistered)
   │  T_source_from_scan (E57 pose)
   ▼
SOURCE        원본 파일 자신의 좌표 (스캐너 로컬, 이미 m)   ← 0B 추출 산출물
   │  Phase 0C 의 선언 (SE(3), scale 없음)
   │
   │            SFM_INTERNAL   독립 SfM 자신의 좌표 — 임의 scale, 임의 원점
   │                  │  측정된 Sim(3) (Phase 3 §7, registration artifact 에 근거와 품질)
   ▼                  ▼
TLS_GLOBAL     실제 계측 좌표, m        ← 평가·보고
   │  SE(3), 병진·회전만
   ▼
LOCAL_METRIC   갱도 또는 청크 중심 원점, m ← 학습 입력·출력
   │  백엔드 내부 정규화 (gsplat scene_scale 등)
   ▼
BACKEND_INTERNAL                        ← 어댑터가 반드시 역변환해서 .ply 를
                                           LOCAL_METRIC 으로 내보낸다
```

* LOCAL_METRIC 도 1 unit = 1 m. 스케일은 건드리지 않는다.
* UTM 급 좌표(10⁶ m)를 float32 에 넣으면 유효 정밀도가 수십 cm 로 떨어진다.
  체적 계측에서 이 하나로 결과가 무의미해진다.
* `T_tls_from_local` 은 manifest 필수 항목. run 이 청크 단위면 청크마다 하나.
* **`SFM_INTERNAL` 은 `SOURCE` 가 아니다 (Phase 3 AD-1).** 독립 image/360 SfM 의 출력은 scale 까지
  임의다. `SOURCE` → `TLS_GLOBAL` 의 문(`SourceFrameConfig`)은 `explicit_identity` /
  `explicit_transform` 두 모드의 **선언**이고 `se3()` 를 돌려주므로 구조적으로 scale 을 담을 수 없다.
  임의 scale 재구성을 `SOURCE` 라 부르면 `explicit_identity` 한 줄로 "이 좌표가 곧 측량 기준" 이라고
  **측정 없이** 선언할 수 있게 된다. 그래서 `SFM_INTERNAL` 을 별도로 두고, 그 프레임에서 나가는
  유일한 출구를 **측정된 Sim(3)** 로 고정한다. 선언은 이 경로에서 거부된다. 계약 전문은
  [docs/PHASE3_CONTRACT.md](PHASE3_CONTRACT.md) §3 AD-1, 정합 규칙은 같은 문서 §7.
  구현됨: `Frame.SFM_INTERNAL`, `require_metric_frame()`(`minegs/core/frames.py`), 그리고
  `resolve_tls_from_source()` 가 이 프레임을 거부한다(`minegs/dataset/frames.py`).
* `SOURCE` 와 `SCANNER` 는 Phase 0B ingest 전용이며 dataset 계약에 등장하지 않는다. E57 의
  좌표가 `TLS_GLOBAL` 인지는 파일이 말해 주지 않으므로, 그 선언은 dataset materialization
  (Phase 0C, `minegs/dataset/`) 이 명시적으로 한다 — `source_frame.mode: explicit_identity`
  또는 `explicit_transform`. 선언 없는 identity 는 없다. Phase 0B 산출물에는
  `TLS_GLOBAL`/`LOCAL_METRIC` 이라는 문자열이 주석으로도 등장하지 않는다 — 산출물을 grep 했을 때
  나오면 그것은 진짜 주장이어야 한다.
* **`TLS_GLOBAL` 의 GLOBAL 은 측지/global CRS 를 뜻하지 않는다.** 여러 scan 과 camera 를 하나의
  metric survey 좌표계로 표현하는 *평가 기준 프레임* 이라는 뜻이다. Matterport E57 의 registered
  survey frame 을 명시적으로 TLS_GLOBAL 로 채택할 수 있지만, 그것이 UTM/EPSG 좌표라는 주장은 아니다.
* LOCAL_METRIC ← TLS_GLOBAL 은 baseline 에서 translation-only 다 (`R = I`, scale 1). 원점은
  deterministic policy(station centroid, 0.1 m round) 또는 명시값이며 build config 에 기록된다.

## 4. 데이터셋 계약

```
dataset/
  images/              pinhole 이미지
  sparse/0/            cameras.txt · images.txt · points3D.txt · (rigs.txt)
  init_points.ply      초기 가우시안 위치, LOCAL_METRIC
  masks/               선택 — 삼각대·작업자·나다르
  manifest.json
  supervision/depth/<id>/   선택 (Phase 4) — DepthSupervisionRecord + samples.npy.
                            init 과 분리된 depth 증거; dataset_hash 밖, run 마다 자기 hash 로 기록
```

### manifest.json — v1 필수 6 + 선택

```jsonc
{
  "schema_version": "1.0",                          // 필수
  "dataset_id": "kigam_tunnelA_ep1_v003",
  "coordinate_frames": {                            // 필수
    "evaluation": "TLS_GLOBAL", "training": "LOCAL_METRIC", "unit": "m",
    "T_tls_from_local": [[1,0,0,318300.0],[0,1,0,4012300.0],[0,0,1,120.0],[0,0,0,1]]
  },
  "capture_groups": {                               // 필수 — 광학중심/궤적 단위
    "S07":  {"type": "tls_station",        "members": ["S07_f00.jpg", ...],
             "chainage_m": 63.2},
    "V013": {"type": "trajectory_segment", "members": ["v_000412.jpg", ...],
             "chainage_range_m": [58.0, 71.5]}
  },
  "split": {                                        // 필수
    "train_groups": ["S01","S02","S03","S05","S06","S07"],
    "test_groups":  ["S04","S08"],
    "geometry_holdout": {                           // 스테이션이 아니라 구간으로
      "chainage_ranges_m": [[38.0, 46.0], [94.0, 102.0]],
      "points_excluded": true,                      // init_points 에서 제외
      "images_excluded": false                      // 사진은 남김 = 복원 시험
    }                                               // true 면 외삽 시험 (다른 질문)
  },
  "initialization": {                               // 필수
    "source": "tls | sfm_sparse | random",
    "file": "init_points.ply",
    "groups": ["S01","S02","S03","S05","S06","S07"],
    "excluded_chainage_ranges_m": [[38.0, 46.0], [94.0, 102.0]]
  },
  "provenance": {                                   // 필수
    "minegs_version": "0.1.0", "git_commit": "...", "config_hash": "...",
    "source_assets": [{"path": "raw/tunnelA.e57", "sha256": "..."}]
  },

  "source": "tls | video | video360",               // 이하 선택
  "capture_epoch": {"id": "ep1", "date": "2026-10-14"},
  "scale": {"basis": "tls_pose | sim3_to_tls | known_target", "factor": 1.0},
  "registration": {"method": "sim3+icp", "scale": 1.0032, "rmse_m": 0.018,
                   "inlier_ratio": 0.91, "transform": [...]},
  "pano_convention": {"az_sign": 1, "el_flip": false, "az_offset": 0.0,
                      "source": "E57Embedded", "vendor": "Leica"},
  "centerline": {"file": "raw/centerline.csv", "source": "design | extracted"},
  "chunks": {"basis": "centerline_chainage", "length_m": 80, "overlap_m": 15,
             "list": [{"id": "C01", "range_m": [0, 80]}, ...]}
}
```

* `capture_groups` 가 `stations` 를 대체한다. 타입은 `tls_station`,
  `trajectory_segment`, 향후 `camera_rig`, `mobile_mapping_segment`.
* 렌더 평가(PSNR 등)는 그룹 단위 분할. **형상 홀드아웃은 chainage 구간 단위.**
  TLS 스캔은 인접 스테이션과 겹치므로 스테이션 단위로는 형상 누수를 못 막는다.
* schema_version 은 첫날부터. `core/manifest.py` 에 migration 함수를 둔다.
* `scale.basis` 없이 평가 모듈은 실행을 거부한다. (예외: dataset 을 받지 않는 진단용 `eval change` 는
  manifest 를 읽지 않으므로 `scale.basis` 없이 돈다 — 결과는 영구히 `geometry_diagnostic`. claim 경로인
  Phase 7 pair evaluator `eval change-pair` 는 `source_admissible` 에서 양쪽 `scale.basis` 가 `tls_pose`
  인지 확인한다 — [PHASE7_CONTRACT.md](PHASE7_CONTRACT.md) AD-5·§5.2.)

## 5. 평가 프로토콜

| 프로토콜 | 초기화 | 학습 이미지 | 평가 | 주장 가능 범위 |
|---|---|---|---|---|
| `reconstruction` | TLS 전부 | 전부 | 없음 | 실무용 최고품질. 성능 주장 불가 |
| `novel_view` | train 그룹 | train 그룹 | test 그룹 이미지 | PSNR/SSIM/LPIPS |
| `geometry_holdout` | 홀드아웃 구간 제외 | 설정에 따름 | 홀드아웃 구간 TLS | 형상·체적 정확도 |
| `change` | epoch 별 위 중 하나 | | 두 epoch 의 동일 구간 | 차분 체적 (pair evaluator 만. Phase 7 에서는 부여 불가) |

평가 모듈은 manifest 의 `split`·`initialization` 을 읽어 프로토콜을 판정하고,
`reconstruction` run 에 대해 형상 정확도 수치를 내는 요청을 거부한다.

단, **`change` 는 pair-level 프로토콜이다.** 단일 manifest 를 보는 `judge(manifest)` 는
`Protocol.CHANGE` 도 `Claim.CHANGE_VOLUME` 도 절대 생성하지 않는다 (`capture_epoch` 가 있어도
마찬가지). epoch 호환성(서로 다른 epoch id, 프레임·scale basis, 공통 reference axis, 겹치는
평가 구간, 누수 없는 초기화)을 검사하는 pair evaluator 는 Phase 7 의 순수 `judge_change`
(`minegs/eval/change/pair.py`) 다 (ROADMAP.md). 입력은 manifest 두 개가 아니라 (manifest 에는 frame
증거가 없다) 두 epoch 의 검증된 `EpochSide`, 각 epoch 의 바뀌지 않은 `judge(manifest)` 출력, pair spec,
격자·station 과 측정 결과, calibration 목록 (`ChangeThresholds.calibration`, threshold 가 없으면 None),
frame·유의성 gate verdict 다 (PHASE7_CONTRACT.md AD-2).
이 pair evaluator 는 implemented and structurally tested (G1) 이다. `load_epoch` 가 epoch 마다 artifact 를 다시
결속하고, CLI `minegs eval change-pair` 가 `DIR/change_pair.json` 을 한 번만 쓰며, `check_change_record` (library)
가 다시 연 artifact 에서 판정과 측정값을 재도출한다. 누수 규칙은 위 표의 "epoch 별 위 중 하나" 보다 엄격하다:
epoch 마다 `geometry_holdout` 과 `volume_accuracy` 를 모두 요구하고, 모든 range station 의 slab 이 그 epoch 의
합친 holdout 구간 하나 안에 있어야 한다 (PHASE7_CONTRACT.md AD-7, §5.4-2. 아래 §14 의 Phase 7 계약 항목).
유의성 규칙은 Phase 7 에서 정하지 않으므로 (`ChangeThresholds.significance` 는 null, 정하려면 계약 개정) 유의성
gate 는 늘 undecidable 이고, 제품 경로의 모든 pair 는 `geometry_diagnostic` 으로 끝난다. `change_volume` 은
Phase 7 에서 부여할 수 없다 (thresholds NOT FROZEN; significance NOT DETERMINED; change_volume NOT GRANTABLE in
Phase 7; G2/G3 PENDING; NOT VALIDATED). 진단용 `eval change` (`diff_sections`) 의 두 단면 시계열 차분도 영구히
`geometry_diagnostic` 이다.

## 6. 입력 경로

### 6.1 E57 (TLS)
inventory(pye57, 헤더만) → 증거 기반 image↔scan 매핑 → 추출(staging, SOURCE 프레임)
→ **Phase 0C** (`minegs/dataset/`): SOURCE→TLS_GLOBAL 선언 → LOCAL_METRIC 원점 → 카메라 →
COLMAP → leak-free `init_points.ply` → 재투영 **골든 게이트** → Viser.

두 camera path:

* **pinhole** (primary — Matterport Pro3 E57 은 scan 당 6 pinhole face). intrinsics 는 E57
  `pinholeRepresentation` 선언값만 (`fx = focalLength / pixelWidth`). E57 image frame ↔ COLMAP
  camera 축 규약 `R_e57cam_from_cam` 은 `calibrate-camera` 가 24 개 proper rotation 을 TLS RGB
  재투영으로 채점해 3 station 이상에서 일관되게 이길 때만 채택하거나, config 에 명시한다.
  `T_local_from_cam = T_local_from_tls @ T_tls_from_source @ T_source_from_e57cam @ R_e57cam_from_cam`.
* **spherical**: `PanoConvention` → ring crop → COLMAP (합성 K). cylindrical 은 거부.

* E57 에 파노라마가 반드시 있다고 가정하지 않는다. 요구하는 것은
  `station_id ↔ panorama_id` 매핑 계약뿐이다.
* PDAL `readers.e57` 은 내부 클라우드를 병합해 읽고 공통 dimension 만 취하며
  spherical 은 미지원 → 인벤토리·스캔 분리는 pye57, 대용량 타일링만 PDAL.

### 6.2 영상 · 360
ffmpeg → 블러·중복 제거 → (360: equirect → 링 크롭, K 는 합성이므로 정확히 알려짐,
**같은 프레임의 크롭은 COLMAP rig 로 등록**) → 마스킹 → SfM → 희소점 → `register` (§7) →
metric dataset (`init_points.ply` 는 등록된 SfM 희소점에서). 순서와 증거 요구는
[docs/PHASE3_CONTRACT.md](PHASE3_CONTRACT.md) §6–§8 이 정한다 — SfM 희소점은 등록 전까지
`SFM_INTERNAL` 이므로 그 상태로 dataset 에 들어가지 않는다.

```yaml
sfm:
  backend: colmap          # ≥ 4.0
  mapper: global | incremental   # 반복 패턴·저텍스처면 incremental 폴백 유지
  fix_intrinsics: true     # 360 크롭·보정된 카메라
  rig: auto                # 360 이면 자동 생성
  experimental: gluemap    # 저텍스처·저겹침 특화, 의존성 무거움 — Phase 2 이후
```

지하 조명 변동은 백엔드 capability 로 처리 (§8).

## 7. 정합 (register)

영상 SfM 은 similarity geometry. 좌표계가 전혀 다르니 ICP 부터 넣지 않는다.

```
알려진 타깃 / 스테이션 대응
      ↓  initial_alignment
   Sim(3)  (scale + R + t)
      ↓  robust refine
   SE(3) ICP
      ↓
   diagnostics → manifest.registration (scale, rmse_m, inlier_ratio, transform)
```

TLS 경로는 항등. 품질 지표 없는 정합 결과는 평가에 쓸 수 없다.

image-only 경로의 추가 규칙(정합 support 와 evaluation holdout 의 분리, ICP target 까지 support 에
포함, 측정된 Sim(3) 만 허용)은 [docs/PHASE3_CONTRACT.md](PHASE3_CONTRACT.md) §3 AD-2 와 §7 이
source of truth 다.

## 8. 학습 엔진

### 8.1 백엔드
v0.1 은 **gsplat 하나**. `BackendCapabilities(appearance_embedding, bilateral_grid,
depth_loss, ...)` 를 어댑터가 선언하고 프로파일은 capability 로 옵션을 요청한다 —
gsplat 버전이 바뀌어도 프로파일 계약이 깨지지 않는다.
Phase 0 은 pinned `simple_trainer` 래퍼. Phase 4 부터 depth supervision 또는 MCMC 를 쓰는 run 은
얇은 MineGS adapter (`minegs.train.trainers.advanced_gs`) 를 거친다: upstream `simple_trainer.py`
를 **그 파일 그대로** 실행하고 (`gsplat.distributed.cli` hook 으로 `Runner` 하위 클래스를 넣는다)
바꾸는 것은 depth 항 (autograd 로 gradient 를 더함) 과 MCMC 의 길이 단위 parameter 뿐이다. upstream
학습 loop 는 복사하지 않는다. upstream `depth_loss` 는 target 이 init 점 자체라 거부한다.
splatfacto 는 rasterizer 만 같고 실행 계약이 다르므로 별도 어댑터 (later). PGSR/2DGS 는 Phase 4
범위 밖 (미정). INRIA 원본은 non-commercial 라이선스 → 저장소·Docker 미포함, 베이스라인 비교 시
외부 호출.

어댑터 책임: `(dataset, profile) → 커맨드`, 그리고 **출력 .ply 를
LOCAL_METRIC 으로 역변환**해 `runs/<id>/` 규약으로 정규화.

### 8.2 러너
```
Runner.submit(run_config) -> RunHandle
RunHandle.status() / .logs() / .fetch_artifacts()
```
* `LocalRunner` — `docker run --gpus device=<n> minegs:gpu@sha256:...`. CUDA 없으면 거부하고
  RunPod 저가 GPU 라우팅 제안.
* `RunPodRunner` (Phase 6, [계약](PHASE6_CONTRACT.md)) — network volume 이 persistent truth.
  비용 전 검증 → dataset hash 가 덮는 파일만 (symlink 거부) content-addressed·write-once 경로로
  upload, sidecar 는 digest 로
  → `inputs.json` 마지막 → pod 생성 (`minegs train remote-worker`). pod 는 같은 이미지에서
  LocalRunner 의 native 경로를 그대로 실행하고 (`runner: runpod`), 학습 전에 모든 identity 를 다시
  도출한다. 성공은 worker 의 `status.json` (exit code) + output manifest 이고 lifecycle 이 아니다.
  pull 은 manifest 로 모든 파일을 검증한 뒤에만 publish.
* 두 러너의 GPU 이미지 digest 는 동일. run.json 에 기록. bare-environment `--native` 개발 run 은 이미지
  안에서 돌지 않으므로 image·digest 를 기록하지 않는다 (재현성 쌍이 되지 않는다).
* **Training resume 은 구현되어 있지 않다.** `--resume-from` 은 명시적 옵션으로 존재하지만
  `Runner.prepare` 에서 항상 거부되며, 이는 trainer 실행 이전이자 run directory 생성 이전이다.
  gsplat v1.5.3 은 학습을 이어붙일 수 없고 (`--ckpt` = evaluation only), 진짜 resume 은 완전한
  training state 를 복원하는 checkpoint contract 를 요구한다 — Phase 0D.3, ROADMAP 참조.
  재시작은 "조금 느린 resume" 이 아니라 다른 실험이므로 fail closed 한다.

### 8.3 프로파일
| | light | heavy (Phase 4) |
|---|---|---|
| 이미지 | ≤100 장 | 전체 |
| 해상도 | 1/4 | 1/2 |
| iter | 7k | 30k |
| 전략 | default | mcmc (metric 보정) |
| appearance / depth supervision | 끔 / 끔 | 켬 / 켬 (`--depth-supervision`) |
| 기본 러너 | local | local (`--runner runpod` 가능, Phase 6) |

heavy 의 ablation 은 `heavy-base` · `heavy-appearance` · `heavy-depth` (두 request 만 다르다).

## 9. 계보 (provenance)

```
raw ──▶ dataset ──▶ run ──▶ eval ──▶ export
 sha256   dataset_id   run_id    eval_id    export_id
          config_hash  config_hash + dataset_hash + git_commit
          git_commit   + docker_digest + backend{name, version}
```

run_id 예: `gsplat_20260910_a91f2c`. 6개월 뒤 "이 .ply 는 어느 E57·어느 크롭
설정·어느 commit 에서 나왔나"에 즉답할 수 있어야 한다.

**입력은 하나도 빠지지 않는다.** `source_assets` 에는 결과를 바꾸는 입력이 전부 들어간다 —
Phase 0B 라면 E57 뿐 아니라 매핑 파일, vendor manifest, 외부 이미지까지. 같은 E57 을 다른
매핑 CSV 로 돌리면 다른 결과이므로, E57 만 적힌 기록은 두 결과를 구분하지도 재현하지도
못한다. 한 산출물 트리 안의 여러 artifact 는 **한 번 계산한 같은 digest** 를 공유한다:
`scan_000`·`image_000` 은 특정 파일 안의 index 라서, 어느 바이트를 읽었는지 말할 수 없는
artifact 는 자기 ID 가 무엇을 가리키는지도 말할 수 없다. hash 를 생략했다면 **artifact 가 그
이유를 적는다** (`hash_skipped_reason`) — 값이 비어 있다는 것과 "왜 비었는지" 는 다른 사실이고,
`SourceAsset` 자체에는 이유를 적을 자리가 없으므로 그 진술은 artifact 수준과 입력별 레코드
(`MappingInput`·`ImageAsset`·`ImageOutput`) 에 남는다.

## 10. 청킹 · 중심선

장거리 갱도(100 m–1 km)는 단일 모델로 안 간다. 청킹 기준은 XYZ 격자가 아니라
**중심선 chainage**. 나누는 것은 **학습 단위**뿐이다 (Phase 5, [계약](PHASE5_CONTRACT.md)):
`chunks/<plan_id>/chunk_plan.json` (`ChunkPlanRecord`) 은 dataset hash 밖의 별도 artifact 이고, 모든
chunk run 은 같은 dataset·같은 `LOCAL_METRIC`·같은 전역 split·같은 depth artifact 를 쓴다. 소유권은
`owner_index` 하나 (`[lo,hi)`, 마지막 `[lo,hi]`) 이고 planner 와 합성이 같은 함수를 쓴다. 합성
(`ChunkRunSet`) 은 station 을 소유 chunk 하나에서만 읽고 Gaussian 을 병합하지 않는다. 기존
`manifest.chunks` 창은 읽기 호환용이며 학습에 쓰이지 않는다.

`centerline` 은 1급 산출물: 설계 중심선(DXF/측점표) 임포트가 기본, 없으면 TLS
클라우드에서 추출(`core/centerline.py`). 청킹·단면·체적·change 가 모두 이걸 참조한다.

## 11. 형상 · 체적 평가

* **형상**: 양방향 — TLS→GS(accuracy) 와 GS→TLS(completeness) 를 따로. 대칭 Chamfer,
  median, P90/P95, RMSE. 한 방향만 보면 큰 hole 을 놓친다.
* **단면**: 중심선 따라 일정 간격 단면 → A(s). 단면은 **artifact** 로 남긴다
  (`SectionRecord`): 어느 dataset 의, 어느 verified surface 에서, 어느 run 에서, 어떤
  depth provenance 로, 어느 reference axis 를 따라, 어떤 parameters 로 잘랐는가.
  기록한 것은 평가 직전에 전부 지금의 dataset·축·surface 에 대해 다시 대조한다.
* **체적**: 기본 ∫A(s)ds (여굴·미굴 산정 관행), 보조 닫힌 메시 체적.
  `volume.json` 필수 항목: `start_chainage, end_chainage, section_interval,
  valid_section_count, missing_section_count, reference_axis`, 그리고 coverage —
  `requested/integrated/missing_intervals_m`, `covered/requested_length_m`,
  `coverage_fraction`, `segments[]`.
* **결측은 적분하지 않는다**: 적분은 연속된 관측 station 의 run 안에서만 일어난다.
  결측 구간은 interval 로 보고하고 보간하지 않으므로, coverage 가 불완전한 체적은 항상
  과소 추정이다. 서로 다른 holdout 구간 사이도 잇지 않는다. `integrate_sections` ·
  `compare_to_design` · `diff_sections` 가 같은 helper 를 쓴다.
* **`volume_accuracy` 는 surface provenance 를 요구한다** (§5, §1.7): protocol 허용 +
  section artifact + 지금의 dataset/축/surface 와 일치 + `depth_source = minegs_render` +
  선언된 holdout 으로 제한된 적분 + 그 구간의 완전한 coverage. 임의 점군·외부 depth·
  bare series·불완전 coverage 는 diagnostic 으로만 계산한다.
* **설계 대비**: 설계 프로파일이 있으면 Design vs TLS vs 3DGS 를 동일 단면에서 비교해
  overbreak / underbreak / reconstruction error 를 분리한다. 여굴·미굴 체적도 같은
  integration segment 를 쓴다.
* **change**: 두 epoch 의 동일 chainage 구간 차분 → 차분 체적 가설 검증.
  단일 manifest 로는 주장할 수 없다 (§5, pair protocol = Phase 7).

## 12. 시각화

Viser(파이썬 API, WebGL) 를 연구용 **표시 전용** UI 로 쓴다 (Phase 8, [PHASE8_CONTRACT.md](PHASE8_CONTRACT.md)).
`viz/scene.py` 가 dataset 에 **바인딩된** 산출물만 모아 하나의 `LOCAL_METRIC` 장면 (offset 0) 을 만들고 모든
거부를 viser 없이 끝낸다 (`viz view --describe`). `viz/viser_adapter.py` 는 그것을 127.0.0.1 에서 그릴 뿐이다:
카메라 프러스텀 (train/test/holdout-excluded 색)·init 점·run 별 splat layer·TLS (`TLS_GLOBAL` → `LOCAL_METRIC`
float64 hop) 또는 golden-gate sample·중심선 polyline·holdout band·chainage 스크러버, 그리고 검증된 surface·
`SectionRecord` ring (축에서 다시 배치)·chunk plan band·거리 히트맵 (검증된 surface ↔ `TLS_GLOBAL` TLS,
보기 시점 재계산). 아무것도 측정·판정하지 않고, change 와 Gaussian 병합은 표시하지 않는다. 파노라마
`PanoConvention` 추정 보조용 2D `overlay` 는 0C golden-gate 판정의 일부가 아니다.
`export`: 바인딩된 run 하나의 final model → `.ply` (canonical header + payload 바이트 복사)·`.splat`·`.spz`
(v4 native zstd, 선택 v3 gzip) + `export.json`. 축은 변환하지 않고 선언한다. 외부 도구 호환은 H1 관찰 전까지
NOT VERIFIED. minegs 의 어떤 평가도 export 를 읽지 않는다.
다중 사용자·원격 접근이 기록된 필요로 생기면 FastAPI 를 CLI 위에 얹는다 (그 전에는 계획 없음, loopback 만).

## 13. 단계 · 게이트

구현 순서, Phase 별 범위, validation gate(G0–G3), Definition of Done 은
[ROADMAP.md](ROADMAP.md) 가 source of truth 다. 이 문서는 invariant 만 다룬다.

큰 흐름: **0A** Foundation & Contract Freeze → **0B** 실제 E57 ingest → **0C** Metric dataset
golden gate → **0D** Local GS baseline → **1** Metric surface & evaluation → **2** E57
end-to-end MVP(v0.1) → **3** 영상·360 독립 재구성 → **4** Advanced GS / heavy →
**5** 장거리 청킹 → **6** RunPod → **7** Multi-epoch change → **8** Viewer/Export/Web.

두 가지만 여기서 못박는다.

* Phase 는 Gate 를 통과해야 완료다. 코드가 있다는 사실(implemented)과 실데이터에서
  확인됐다는 사실(validated)을 구분해 표기한다.
* 검증되지 않은 경로는 부분 지원하지 않고 fail-closed 한다 (§1.6). 현재 거부 목록은
  ROADMAP.md §6 에 있다.

## 14. 결정 이력

* 2026-09 — Phase 0A closeout: 단일 manifest 는 change claim 불가(§5 change 는 2 epoch),
  `depth_loss` 는 TLS staging 이 COLMAP observation track 을 제거하므로 거부(Phase 4 재설계),
  `normalize_world_space=true` 는 upstream equivalence 검증 전까지 거부. Phase/게이트 정의는
  ROADMAP.md 로 분리.
* 2026-09 — 리포 `e57gs` → `minegs`. `ingest/common/` 은 기존 모듈 그대로.
* 2026-09 — UI 는 웹(Viser → FastAPI). 3DGS 뷰어가 전부 WebGL, 데스크톱 패키징 비용 과다. FastAPI 는
  기록된 multi-user/remote 필요가 생길 때만 얹는다 (Phase 8 계약 §1; 그때까지 Viser 는 loopback 만).
* 2026-09 — TLS 단독 경로 순환논증 → 영상 경로 Phase 2, 평가 프로토콜을 계약으로 승격.
* 2026-09 — v2 반영: TLS_GLOBAL/LOCAL_METRIC 분리, capture_groups, chainage 구간
  홀드아웃, COLMAP ≥4.0 global mapper(GLOMAP 독립 저장소 2026-03 아카이브), 360 rig,
  epoch/change, PanoSource 어댑터, v0.1 백엔드 gsplat 단일, INRIA 저장소 미포함,
  CPU/GPU 런타임 분리, Sim3→SE3, 양방향 형상 지표, provenance 계층, Phase 0 을 0A–0D 로 분할.
* 2026-09 — Phase 3 C0 (AD-1): 독립 SfM 출력은 `SOURCE` 가 아니라 **`SFM_INTERNAL`** 이고, 그
  프레임에서 `TLS_GLOBAL` 로 나가는 유일한 경로는 **측정된 Sim(3)** 다 (선언 금지). 함께 고정한
  것 — 정합 support 는 초기 Sim3 대응과 **ICP target 의 합집합**이며 evaluation holdout 과 겹치면
  claim 을 거부한다(scale 의 출처가 독립이어도 pose 가 평가 기준을 보고 최적화되면 leakage다);
  image-only dataset 은 같은 dataset 계약을 쓰되 `init_points` 가 SfM sparse 에서 왔음이 **검증**
  되어야 한다. 근거와 reality audit 은 [docs/PHASE3_CONTRACT.md](PHASE3_CONTRACT.md).
* 2026-09 — Phase 3 구현: image/360 경로가 Phase 2 의 workflow·ledger·report 를 **그대로** 쓴다.
  `INGEST` 가 frame set·재구성·registration, `DATASET` 이 image-only 빌더가 되고 그 뒤 단계는
  Phase 2 handler 그대로다 — 학습·depth·surface·sections·volume 의 구현이 하나뿐이어야 두 경로가
  갈라지지 않는다. 함께 고정한 것 — chainage holdout 은 `init_points.ply` 와 `sparse/0` **양쪽**
  에서 실제로 제외된다(선언만으로는 부족하고, 학습기가 둘 중 어느 쪽으로도 초기화될 수 있다);
  360 crop 이름은 view 를 품는다(depth map 이름이 image stem 하나당 하나이므로); frame set 검사는
  `images/` 를 열거해 record 에 없는 파일을 거부한다(SfM 은 목록이 아니라 디렉토리를 본다).
  §17 구현 기록 참조.
* 2026-10 — Phase 4: depth supervision 은 init 과 분리된 versioned artifact
  (`DepthSupervisionRecord`) 이고, 검증은 저장된 샘플을 dataset camera 로 역투영해 holdout 점·ray·
  held-out 이미지·위치 불명 support 를 **재도출**한다. upstream trainer 는 수정하지 않고 adapter 가
  depth 항만 더한다; 요청과 trainer 자신의 config 가 다르면 run 은 FAILED. `normalize_world_space`
  는 7 조건 미충족으로 계속 거부. artifact 분리는 정보 독립이 아니다 (두 source 모두 init 과 같은
  측량에서 나온다) — 그 관계는 측정해 기록한다. "real GPU" 는 run 자신의 기록이 GPU 와 고정된 upstream
  trainer (버전 + `simple_trainer.py` sha256) 를 보여 줄 때만이고, 비교 입력은 자기 run 에 묶인다.
  근거: [docs/PHASE4_CONTRACT.md](PHASE4_CONTRACT.md) (§14.5 적대적 검토).
* 2026-10 — Phase 5: 장거리 갱도는 **하나의 dataset 을 학습 단위로만** 나눈다. chunk plan 은 dataset
  hash 밖의 versioned artifact 이고 (manifest 를 고치면 dataset identity 가 바뀐다), chunk frame 은
  없다 — 모든 chunk 가 dataset 의 `LOCAL_METRIC` 에서 `T_local_from_internal = I` 로 학습되므로 chunk
  사이 변환을 추정할 것도 (ICP), Gaussian 을 병합할 것도 없다. capture group 은 전역 split 뒤에
  atomic 하게 선택되고, init 은 기존 support locator, depth 는 전역 artifact 그대로다. 평가는
  station 소유권으로 이어 붙인 section 하나를 기존 `compare_to_reference` 로 잰다; seam 은 일치도
  수치일 뿐 pass 가 없다. 근거: [docs/PHASE5_CONTRACT.md](PHASE5_CONTRACT.md).
* 2026-10 — Phase 6: RunPod 는 compute provider 이지 과학 backend 가 아니다. pod 는 LocalRunner 의
  실행 경로를 그대로 돌리고 runner 이름만 다르다. network volume 이 진실이고 (pod 수명 ≠ 데이터 수명),
  dataset 은 hash 로 주소가 정해져 다른 run 이 쓰는 바이트를 덮을 수 없다. provider 가 exit code 를 주지
  않으므로 성공은 worker 가 volume 에 쓰는 status 와 output manifest 로만 판정하고 로컬에서 다시
  검증한다. 같은 실험인지는 fingerprint (dataset hash · code SHA · image digest · profile · trainer 요청 ·
  sidecar) 로 먼저 정하고, 허용범위는 live G3 에서 정한다. 근거: [docs/PHASE6_CONTRACT.md](PHASE6_CONTRACT.md).
* 2026-12 — Phase 7 계약 (C0, 구현 전): change 는 **pair evaluator 하나** (`eval change-pair`) 만 낼 수
  있고 단일 manifest `judge()` 는 바뀌지 않는다 (`judge_change(manifest_a, manifest_b)` 와 동등한 evaluator —
  manifest 에는 frame 증거가 없어서 manifest 만으로는 판정할 수 없다). 누수는 §5 의 "epoch 별 위 중 하나" 보다
  엄격하게: epoch 마다 `GEOMETRY_HOLDOUT` 과 `VOLUME_ACCURACY` 를 모두 요구하고, 모든 station 의 slab
  [s − t/2, s + t/2] 가 두 epoch 각각의 holdout 구간 (겹치거나 맞닿은 holdout range 를 합친 것) 하나 안에
  있어야 한다. pair 는 TLS 빌더 epoch (`tls_pose`↔`tls_pose`) 만이고, 공통 datum 은 선언 +
  `init_points.ply` 측정 identity check 이며 아무것도 fit 하지 않는다. `raw_cloud` 는 change 에서도
  diagnostic 이다. chunk·image/360 epoch 는 제외한다. 유의성 규칙이 계약으로 정해지기 전에는 (계약 개정)
  `change_volume` 을 부여하지 않는다. frame gate·유의성 규칙의 형태와 값은 PO 결정이고, 값은 claim 이 아닌
  calibration pair 에서만 freeze 한다. 그 전에는 모든 pair 가 `geometry_diagnostic` 이다. 이 항목의 slab·유의성
  문구는 계약 §3 끝 문단이 요구한 정정이다 (C4 에서 반영).
  근거: [docs/PHASE7_CONTRACT.md](PHASE7_CONTRACT.md).
* 2026-12 — Phase 8 계약 (C0, 구현 전): viewer 는 **표시 전용**이고 display frame 은 dataset 의
  `LOCAL_METRIC` (offset 0) 이다. 모든 배열은 float64 에서 해석해 `check_float32_safe` 를 통과한 뒤에만
  cast 하고, point cloud 는 float32 로 보낸다. server 는 loopback (127.0.0.1) 만이고 `--host` 는 없다.
  run 의 "바인딩" 정의는 compare-runs 와 하나 (`check_run_binding`) 이고, 검증은 viser import 전에 끝난다.
  export 는 `.ply` (canonical header + payload 바이트 복사)·`.splat`·`.spz` (v4 native zstd, 선택 v3 gzip) 이고
  "primary" 형식은 없으며, 축은 변환하지 않고 `export.json` 이 선언한다. golden-gate report 에 additive key
  `tls_sample_sha256` 을 더한다 (Phase 0C artifact, 기존 key 불변). 호출자 없는 compare helper 는 지운다.
  Gaussian 은 병합하지 않는다 (chunk 는 layer·파일 별도). 근거: [docs/PHASE8_CONTRACT.md](PHASE8_CONTRACT.md).
* 2026-12-12 — Phase 7 C1 검토 PO 결정: change range 의 `range_id` 중복은 `spec_file` (U) 로 거부한다
  (§4.1 한 줄 개정, §12.2 C1). 근거: [docs/PHASE7_CONTRACT.md](PHASE7_CONTRACT.md).
* 2026-12-13 — Phase 7 C4 검토 PO 결정 둘. (1) change·stability·datum support range 의 경계는 유한한 숫자만
  받는다. bool·문자열·무한은 `spec_file` (U) 로 거부한다 (Phase 7 계약 §4.1 한 줄 개정, §12.2, C4 hostile review
  A7). (2) Phase 8 viewer 배너 `DISPLAY_ONLY` 의 "(Phase 7 is not implemented)" 를 "(the viewer does not show
  change)" 로 바꾼다. Phase 7 이 구현된 뒤에도 viewer 는 change 를 보이지 않는다 (Phase 8 계약 §5.3.4 한 줄 개정).
  근거: [docs/PHASE7_CONTRACT.md](PHASE7_CONTRACT.md), [docs/PHASE8_CONTRACT.md](PHASE8_CONTRACT.md).
* 2026-12-16 — Phase 9 계약 freeze (C0, PO 결정 2026-12-16; 효력은 PO 가 PR #31 을 merge 한 때부터, 구현 없음): TLS
  없이 일반 영상·360 (스티칭된 equirectangular)·사진 묶음에서 3DGS 를 만드는 **시각용 문**을 측정 경로와 따로 둔다.
  Phase 3 의 frameset·SfM 은 바꾸지 않고 쓴다. 그 뒤의 시각용 학습 문이 `visual/<id>/` 에 모델과 `visual.json` 을 쓴다
  (`SFM_INTERNAL`, `metric: false`, 단위 arbitrary, 화면 표시 "NOT METRIC"). 시각용 경로는 manifest·dataset·`run.json`
  을 만들지 않는다. 측정용으로 가는 길은 기존 `eval register` → `dataset from-sfm` 하나뿐이고 우회 flag 는 없다. 실행
  런처 (`minegs gui`) 는 127.0.0.1 Viser 화면 하나에 얹은 CLI 껍데기다: 계약의 allowlist 명령만 인자 목록으로 부르고
  (shell 없음), 상태는 디스크 record 에서만 읽고, 한 번에 한 단계만 돌리고, 취소하면 자식 프로세스 트리 전체를 끝낸다.
  PO 결정 (계약 §13): #2 PO 데스크톱은 WSL2 안 native (같은 interpreter, V4 runbook 은 WSL2 기준). #4 `data_factor` 는
  입력별 (video360 1, video·image_set 2 또는 4; 기본 4 는 계약의 읽기, 계약 §13.4 F1). #10·#11 COLMAP 4.0.4 고정, CI
  `visual-real` 은 4.0.4 CPU 소스 빌드 + prefix 캐시 (`Dockerfile.gpu` 를 4.0.0 그대로 두는 것은 계약의 읽기, §13.4 F2).
  #14 시각용 PLY 에 `SFM_INTERNAL` frame comment, 그리고 raw PLY diagnostic 경로 (`eval geometry --diagnostic`·
  `eval sections`·`dataset centerline-extract`) 가 frame comment 없는 3DGS PLY 를 거부한다. #25 측정용 viewer 에도
  share·Origin guard. 나머지 #1–#31 은 계약 추천대로다. 기존 계약 개정 (계약 §14, 효력은 freeze 부터): Phase 8
  R1–R5·R12–R14 (시각용 모드에 한해 §1 목적 1, AD-5·§5.1 의 `SFM_INTERNAL` 거부, §5.4.2 `.ply` header, §4.1
  `verify-export`, §4.2 `SceneDescription`, §5.3.3 `points3D`, §5.4 run 바인딩) 는 Phase 8 §12.8 에, Phase 3 R8 (§1.2
  non-goal "viewer/web") 은 Phase 3 §17.7 에 표시했다. R6·R7·R11 은 개정 없음. 코드 행 R9·R15·R16·R20
  (`dataset centerline-extract` 의 `SFM_INTERNAL` 거부, `to_tls`·centerline 의 frame comment 없는 3DGS PLY 거부, reference
  자리의 `SFM_INTERNAL`·3DGS PLY 거부) 은 V1, R10 (측정용 viewer guard) 은 아래 별도 PR 이 했다. R17·R18 은 (ii') 가 좁히는
  ROADMAP §1A·§1C 의 raw PLY 문장이고 표시는 V1 의 ROADMAP §6 행이 맡는다. R19 는 README 의 같은 표 행이고 V1 이 고친다. PO
  확인이 남은 해석은 계약 §13.4 (F1–F15) 이고 merge 로 그 읽기대로 freeze 된다. freeze 리뷰에서 찾은 O-18
  (`eval geometry --diagnostic --tls-ply`·`eval register --reference-ply` 가 시각용 PLY 를 reference 로 받음) 은 merge 전에 PO
  가 추천대로 정했다: `eval geometry` 는 `--diagnostic` 에서도, `eval register` 는 언제나 `SFM_INTERNAL` 과 frame comment 없는
  3DGS PLY 를 reference 로 받지 않는다 (코드 행 R20, V1, 계약 §5.1 2b). Phase 9 밖의 별도 작업: `claude/viewer-guard` (PO 결정
  #25, GitHub PR #33, merge 됨), `claude/gates-wsl2` (`docs/GATES.md` §11, 문서만, PR #34, merge 됨), GitHub issue #32
  (`Dockerfile.gpu` 의 OpenImageIO), PO 결정 #20·#24 의 작은 수정 PR. 근거: [docs/PHASE9_CONTRACT.md](PHASE9_CONTRACT.md).
* 2026-12-17 — Phase 10 계약 freeze (M0, 다중 센서 비교, PO 결정 2026-12-17; 효력은 PO 가 merge 한 때부터, 구현 없음):
  네 센서 (Matterport E57, XGRIDS K2, Ricoh Theta, iPhone) 의 3DGS 를 한 좌표계·같은 구간·같은 검사 사진에서 재는 도구를
  둔다. 도구는 숫자·구간·표본 수·영역만 내고 순위 문구를 쓰지 않는다 (새 `wording.RANKING`; Phase 8 의 FORBIDDEN 은
  그대로). TLS_GLOBAL 은 E57 0C dataset 이 선언한 frame 이고, 측량 좌표는 통제 태그 중심 (`.ctr`) 에 맞춘 SE3 하나로
  들어온다 (DatumRecord, 새 Frame 값 없음). 정합·검사의 점은 `.ctr` 이고 태그 모서리는 진단·PnP 용이다. `eval register`
  의 fit 과 RegistrationRecord 는 그대로이고, Phase 10 타깃 CSV 의 frame 열이 역할과 어긋나면 거부하는 추가 거부 하나만
  더한다 (P10-19). `site register-check` 가 sha 로 묶인 CSV 로 변환을 다시 유도해 RANSAC 제외·거울상·퇴화 배치를 잡고,
  비교 명령은 그 결과와 dataset 의 registration 결속을 요구한다. Phase 10 비교는 protocol Claim 을 내지 않고 정합의
  claim_allowed 를 요구하지 않는다 (P10-17). reference 점군은 정확히 TLS_GLOBAL 만 받는다 (O-18 보다 엄격하며 새 명령
  안에서만). 검사 사진 지표는 어느 센서의 학습에도 쓰지 않은 사진에서 재고, 색 보정값은 `*_cc` 이름이며
  Claim.RENDER_QUALITY 가 아니다. 출력은 write-once 세트 (레코드를 마지막에, `--out-root` 아래 내용 id 디렉터리) 다.
  임계값은 M0 에서 고정한다 (`thresholds_id = "phase10-m0"`; 근거는 계약 §5 의 행마다이고 대부분 합성 자료다). M1 은
  M1a·M1b 로 나뉜다 (파일럿에는 M1a 만 필요하다). 개정 (주요 항목; 전체는 계약 §14.1·§14.3): Phase 3 360 crop 이름·rig
  (P10-14, Phase 9 V1 전의 `claude/phase3-crop-rig`), Phase 9 #13·O-6 이 P10-14 로 닫힘 (같은 PR), register
  CSV frame 열 거부 (P10-19, 추가 거부만, M1a), CI core job 의 `tags` extra (M1a), 이 문서 §3 의 SOURCE → TLS_GLOBAL
  문에 K2 의 측정 SE3 (MetricRegistrationRecord, M2, P10-9 뒤), Phase 4 cc 이름·Q9 app_opt 메모 (M4), `image360_set`
  (source video360, M5), Phase 9 §15.1 허용 목록 L7–L17·§15.2·§5.8·§5.2·§6 (M5). Phase 3 결정 "360 crop 이름은 view 를
  품는다" (이 문서 Phase 3 항목) 는 P10-14 뒤에도 참이다 (view 가 디렉터리와 이름 앞쪽에 있다). 기존 빈 곳 Phase 3 AD-2
  조건 1 (inlier·잔차 기록) 은 register 밖의 레코드가 채운다. 근거: [docs/PHASE10_CONTRACT.md](PHASE10_CONTRACT.md).
* 2026-12-20 — Phase 10 실데이터 개정 (문서만, `claude/contract-realdata`; PO 결정 2026-12-20, 효력은 PO 가 merge 한
  때부터). 구현은 PO 가 정한 단계 PR (V1 후속, M1a, M3) 이고 일부는 M4·M5·M6·Phase 9 V3 (기본값, Q41).
  「P10-3x:」·「TH10:」 뒤의 따옴표 안이 PO 의 결정 문구이고, 줄 번호와 함께 쓴 따옴표 안은 그 frozen 줄의 문구다.
  기본값은 계약 §13.6 의 PO 확인 항목 (Q1–Q51) 이다. P10-31: "3차 촬영부터 tag36h11 로 다시 인쇄한다. TH6·P10-4 는
  그대로다. S4 는 "2차 자료는 tagStandard41h12, minegs 밖에서 처리, 3차부터 tag36h11" 로 닫는다." TH10: "TH10 (rig 회전
  ≤ 0.5°) 은 바꾸지 않는다." 와 "M1a 에서 minegs 설정으로 다시 재서 H1 에 기록한다." 임계값은 하나도 바뀌지 않는다
  (`thresholds_id` 는 `phase10-m0` 그대로) **[read]** (계약 §13.6 의 STOP 머리말, §14.4). P10-32: "Phase 3 SfM 과 visual
  run 이 360 파노라마 폴더 하나와 영상 하나를 한 복원으로 받게 한다. Phase 10 비교 표에 "360+휴대폰" 조합 행을 둔다. SfM
  레코드에 카메라별 초점거리와 EXIF 35 mm 환산값의 비교를 진단으로 남긴다." 기본값: frame set kind `combined`, rig 는
  crop 에만, crop K 고정·휴대폰 초점 추정, 조합 행은 센서 행과 따로. 그 SfM 은 COLMAP 4.0.4 확인 뒤에만 (S10). P10-33:
  "영상은 일정 간격 (기본 0.5 s) 마다 가장 선명한 한 장을 고른다. Phase 3 선택 방식의 개정이고 visual run 의 video
  기본값이다." 기본값: `kind=video` 영상 파일만, 창 안의 모든 디코드 프레임, blur 하한·dHash 없음. §6.2 의 base
  `aff7e5f` 251 행 "ffmpeg → 블러·중복 제거" 는 그 밖의 입력에 그대로다 **[read]**. P10-34: "M3 전에 minegs gsplat
  모델에서 ED 깊이와 중앙 깊이를 비교하는 감사를 넣는다. 그 결과로 M3 표면 편차와 Phase 7 체적의 깊이를 정한다." 기본값:
  감사는 진단 (claim 없음), 바꾸면 PO 가 레코드를 본 뒤의 별도 개정 (그때까지 §11 그대로). P10-35: "모든 센서를 같은
  profile 로 학습하고 15,000 과 30,000 체크포인트를 모두 비교 표에 낸다." 기본값: 30,000 steps run 하나의 두 checkpoint.
  기존 깊이·표면 경로와 시각용 profile 은 그대로다. 표시 소절: Phase 3 §17.9, Phase 9 §12.8. 근거:
  [docs/PHASE10_CONTRACT.md](PHASE10_CONTRACT.md) §13.6–§13.7·§14.
* 2026-12-25 — Phase 10 실데이터 개정 2 (문서만, `claude/contract-realdata-2`; PO 결정 2026-12-25 와 답 2026-12-26,
  효력은 PO 가 merge 한 때부터). 구현은 계약 §13.9 의 단계 PR (V1 후속 2, P10-37 의 단계 PR, M2, M3-a, M3-s, M3-b, M4)
  이다. 「P10-3x:」·「P10-4x:」 뒤의 따옴표 안이 PO 의 결정 문구다. 2026-12-26 의 답은 계약 §13.10 이 그대로 옮기고,
  아직 열린 기본값은 계약 §13.9 의 PO 확인 표에 있다. 촬영 번호: 3차 촬영은 2026-12-21 에 끝났고 태그는 tagStandard41h12
  였다. 그래서 위 2026-12-20 항목의 "3차 촬영부터 tag36h11" 은 4차 촬영부터로 읽는다. 임계값은 하나도 바뀌지 않는다
  (`thresholds_id` 는 `phase10-m0` 그대로) **[read]**. P10-36: "360 rig 관계 (crop 사이, 렌즈 사이) 를 BA 에서 고정하고,
  결과에서 바뀌지 않았는지 검사한다." 기본값: global mapper 뒤에 설정한 관계를 되돌리고 BA 를 한 번 더 돌리며, 검사는
  SfM 단계가 한다. P10-37: "이중 어안 360 영상 입력 (렌즈별 fisheye 모델, 렌즈 rig 고정, 렌즈 마스크)." 답: RICOH THETA
  Z1 의 합치지 않은 원본 MP4, PO 가 카메라와 해상도마다 하나씩 주는 렌즈 보정 파일, 앞 렌즈는 필수이고 뒤 렌즈는 선택.
  기본값: 새 kind `dual_fisheye`, 태그와 학습에는 pinhole crop, SfM 자체 보정 파일로 만든 결과는 claim 과 Phase 10 의
  비교 표에서 거부. P10-38: "360+휴대폰 조합은 보류한다. 초점거리 진단만 남긴다." 2026-12-20 항목의 P10-32 는 그 진단만
  남기고 보류다. P10-39: "M2 (K2) 를 M3 앞으로 당긴다." 답: K2 점군만 가져오고, 헤더에 단위 기록이 없는 LAS 는 사용자가
  `--unit m` 을 적은 경우에만 받는다. 이것은 frozen 거부 하나를 PO 의 승인으로 푸는 것이다. K2 파일 목록이 와서 M2 의
  시작 조건은 채워졌다. P10-34: "P10-34 의 깊이 감사 (M3-a) 는 M2 다음 첫 작업으로 둔다." P10-40: "360·영상 데이터셋에
  스캐너 점군 깊이 감독을 쓰는 경로. image-only 경로의 거부 (build_tls_projection) 는 그대로 두고, "스캐너 보조" 로
  구분되는 별도 source 로 설계한다. 감독에 쓴 스캔과 평가 기준 스캔은 달라야 하고, 같으면 거부한다." 그래서 영상
  데이터셋에 스캐너 깊이를 붙이지 않는다는 Phase 4 의 규칙에 이름이 다른 예외가 하나 생긴다. 이 예외로 학습한 run 은
  image-only 라고 부르지 않는다. P10-41: "M3 표면 편차를 바닥·벽·천장과 어두운 영역으로 나눠 낸다. 전체 값만 내지
  않는다." 답: 어두운 영역은 기준 촬영의 원본 사진에서 (장면, 화소) 마다 밝기로 정하고, 그 수 (40, 9×9, 10 m) 는 PO 가
  2026-12-21 자료의 실험에서 정해 이 계약에 고정했다. P10-42: "사진 밝기 전처리는 보류한다. 조명 맞춤 실험이 끝난 뒤
  정한다." §6.2 의 "지하 조명 변동은 백엔드 capability 로 처리" (`:266`) 는 그대로다. 표시 소절: Phase 3 §17.13, Phase 4
  §14.6, Phase 9 §12.10. 근거: [docs/PHASE10_CONTRACT.md](PHASE10_CONTRACT.md) §13.9–§13.11·§14.
* 2026-12-27 — Phase 10 M2: 스스로 미터인 센서 점군 (XGRIDS K2) 이 측정한 SE3 로 `TLS_GLOBAL` 에 들어가는 문 (P10-29,
  P10-39; PO 결정 2026-12-17·2026-12-25, 답 2026-12-26). 위 §3 의 frame 규칙 (`:105-119`) 에서 `SOURCE` 가 `TLS_GLOBAL`
  이 되는 문은 0C 의 선언 하나였다. 여기에 문이 하나 더 생긴다. `minegs ingest k2 cloud` 는 LAS 를 frame `SOURCE` 로만
  가져오고 (그래서 `SOURCE` 는 Phase 0B ingest 밖에서도 쓰이지만, dataset 계약에는 여전히 나오지 않는다),
  `minegs ingest k2 register` 는 사람이 그 점군에서 찍은 통제 태그로 SE3 를 재어 MetricRegistrationRecord 에 적고 그
  변환을 한 번 적용한 점군을 낸다. 선언의 문 (`resolve_tls_from_source`) 은 쓰지 않는다. 스케일은 재기만 하고 적용하지
  않으며, |s − 1| 이 0.10 을 넘으면 단위가 틀린 것으로 보고 거부한다 (TH20). 이 문은 LAS 의 import 레코드가 있는 점군만
  받고 PLY 는 모두 거부하므로, minegs 가 `SFM_INTERNAL` 로 쓴 결과가 이 문으로 들어오는 길은 없다. 단위는 LAS 헤더가
  정하고, 헤더에 단위 기록이 없을 때만 사용자의 `--unit m` 을 받는다. 근거:
  [docs/PHASE10_CONTRACT.md](PHASE10_CONTRACT.md) §13.9 의 "P10-39", §12.2 의 "M2".
* 보류 — GLUEMAP: 갱도 조건에 특화되나 의존성 무거움. Phase 2 이후 experimental 백엔드.
