# minegs 개발 로드맵

**이 문서가 implementation sequence · validation gate · Definition of Done 의 source of truth 다.**
architecture invariant 는 [ARCHITECTURE.md](ARCHITECTURE.md) 가 담당한다. 두 문서는 서로를 참조하되
같은 내용을 중복해서 길게 갖지 않는다.

## 0. 읽는 법

이 문서는 두 단어를 엄격히 구분한다.

| 용어 | 뜻 |
|---|---|
| **implemented** | 코드가 있고 synthetic/unit 레벨에서 동작한다. 실데이터·GPU 검증은 아직이다. |
| **validated** | 해당 Phase 의 Gate 를 실제 데이터(또는 실제 GPU)에서 통과했다. |

Phase 는 Gate 를 통과해야 완료다. 코드가 머지되었다는 사실만으로 Phase 를 완료로 선언하지 않는다.
검증되지 않은 경로는 흉내 내지 않고 **fail-closed** 한다 (ARCHITECTURE.md §1.6, invariant 6·11·12).

## 1. 현재 상태 요약

| Phase | 이름 | 상태 |
|---|---|---|
| 0A | Foundation & Contract Freeze | **implemented, G1 통과** — PR #1 이 closeout |
| 0B | Real E57 Ingest | **0B.1·0B.2·0B.3 implemented** (inventory·매핑·추출), **not validated** — 실제 E57 필요 |
| 0C | Metric Dataset Golden Gate | **implementation complete, G1 structurally tested** (합성 staging → dataset → 재투영 Golden Gate) — **G2: DEFERRED / NOT VALIDATED** (PO 결정, §0C) |
| 0D | Local GS Baseline | **0D.1 resume safety contract** 및 **0D.2 local GPU baseline execution contract** implemented + structurally tested. **실제 GPU baseline 미실행**. 0D 전체는 **NOT COMPLETE** (§0D) |
| 1 | Metric Surface & Evaluation | **1A metric surface artifact + depth fusion** 및 **1B metric depth rendering: implemented + structurally tested** (§1). 검증된 depth manifest 가 있을 때만 `minegs_render` → `geometry_accuracy`; 외부 depth 는 diagnostic 전용. **실제 GPU rendering 미실행** (CI 에 CUDA·gsplat 없음), TSDF/mesh: NOT IMPLEMENTED, 실측 과학적 검증: NOT VALIDATED |
| 2 | E57 End-to-End MVP | **implemented + structurally tested** — E57 한 개를 ingest→dataset→train→depth→surface→geometry→section/volume→report 로 관통하는 단일 orchestration (`minegs e2e`), stage checkpoint, paired TLS validation, Phase 2 report. 합성 structural gate 는 실제 E57 파일에서 돌지만 **trainer/renderer 는 대체**된다. **real E57 G2: NOT RUN**, 실측 과학적 검증: **NOT VALIDATED** (§2) |
| 3 | Image / 360 Independent Reconstruction | **implemented and structurally tested, 미검증** (manual acceptance: **DEFERRED**, [runbook](PHASE3_ACCEPTANCE.md)) — 영상/360 → `FrameSetRecord` → `SfmRecord` → `RegistrationRecord` → image-only dataset → 기존 학습·depth·surface·sections·volume → TLS-assisted 대비 비교까지 한 workflow 로 이어진다. 합성 갱도 하나를 스캐너와 파노라마 양쪽으로 재구성하는 구조 게이트와 T1–T30 negative test 가 있다. **실제 COLMAP·GPU·렌더러·실측 영상은 한 번도 실행되지 않았다** — SfM·프레임 추출·학습·렌더러 네 seam 모두 대체되고 그 사실이 artifact 와 report 에 기록된다. 계약: [docs/PHASE3_CONTRACT.md](PHASE3_CONTRACT.md) (C0 freeze + §17 구현 기록) |
| 4 | Advanced GS / Heavy Profile | **implemented and structurally tested** — metric depth supervision artifact (`DepthSupervisionRecord`, init 과 분리, holdout leakage 재도출 검증), upstream `simple_trainer.py` 를 그대로 실행하는 MineGS trainer adapter (depth 항·MCMC metric 보정), 실행 가능한 heavy profile 과 ablation 셋, 요청↔실제 trainer config 대조, baseline↔advanced 비교 경로. **real GPU heavy training: NOT PERFORMED**, **baseline vs heavy 실측 비교: NOT PERFORMED**, **G3: PENDING**, 실측 과학적 검증: **NOT VALIDATED**. 계약: [docs/PHASE4_CONTRACT.md](PHASE4_CONTRACT.md) |
| 5 | Long Tunnel & Chunking | **implemented and structurally tested** — 중심선 chainage 를 따라 dataset 하나를 versioned `ChunkPlanRecord` (core/support, `[lo,hi)` 소유권, atomic capture group, 전역 split 보존) 로 나누고, 각 chunk 를 기존 run 경로 그대로 같은 dataset·같은 `LOCAL_METRIC` 에서 학습한 뒤 (`train chunks`), station 마다 소유 chunk 하나의 section 만 읽어 `ChunkRunSet` 으로 합성한다 (`eval chunk-set`: coverage·누락 구간·holdout 평가·seam 일치도 수치). Gaussian 병합 없음. **real GPU chunked training: NOT PERFORMED**, **real long-tunnel mine dataset: NOT VALIDATED**, **optimal chunk size: NOT DETERMINED**, **G3: PENDING**. 계약: [docs/PHASE5_CONTRACT.md](PHASE5_CONTRACT.md) |
| 6 | RunPod / Reproducible Compute | **implemented and structurally tested** — 같은 digest 의 GPU 이미지, dataset hash 가 덮는 바로 그 파일만 network volume 에 (content-addressed, raw 거부), sidecar (chunk plan·depth artifact) 는 digest 로, `inputs.json` 마지막 publish, pod 안에서 dataset hash·sidecar·GPU 를 다시 검증한 뒤 LocalRunner 와 같은 학습 경로 (`runner: runpod`), 성공은 pod lifecycle 이 아니라 worker 의 durable `status.json` (exit code) + output manifest, 로컬 pull 은 모든 파일을 manifest 로 검증한 뒤에만 publish, chunk·depth run 호환, secret 미기록. **Live RunPod GPU execution: NOT PERFORMED**, **Local↔RunPod reproducibility: NOT VALIDATED**, **G3: PENDING**. 계약: [docs/PHASE6_CONTRACT.md](PHASE6_CONTRACT.md), runbook: [docs/PHASE6_ACCEPTANCE.md](PHASE6_ACCEPTANCE.md) |
| 7 | Multi-Epoch Change Detection | **implemented and structurally tested (G1); thresholds NOT FROZEN; significance NOT DETERMINED; change_volume NOT GRANTABLE in Phase 7; G2/G3 PENDING; NOT VALIDATED** — epoch-pair evaluator `minegs eval change-pair` (write-once `change_pair.json`, 재검사 `check_change_record` 는 library 만). 합성 G1 은 G1a (`raw_cloud` 산술 복원)·G1b (frame 증거 민감도)·G1c (claim 사슬 구조) 다. single manifest 는 change claim 불가. `change_volume` 은 pair evaluator 하나만 낼 수 있다. 유의성 규칙은 Phase 7 에서 정하지 않으므로 (계약 개정 필요) 제품 경로의 모든 pair 는 `geometry_diagnostic` 이고, frame gate 값만 주어져도 이것은 바뀌지 않는다. 계약: [docs/PHASE7_CONTRACT.md](PHASE7_CONTRACT.md), G2 runbook: [docs/PHASE7_ACCEPTANCE.md](PHASE7_ACCEPTANCE.md) |
| 8 | Viewer / Export / Web | **implemented and structurally tested (G1)** — 표시 전용 viewer scene builder (바인딩·frame·float32·cap, 검증된 surface·`SectionRecord`·chunk plan/set·거리 히트맵 layer, `viz view --describe`), Viser 1.1.x adapter (127.0.0.1 만), 바인딩된 `.ply`·`.splat`·`.spz` (v4 native, 선택 v3) export + `export.json`, `viz verify-export`. **external-tool compatibility: NOT VERIFIED (H1 not performed)**, **human review (G2): NOT PERFORMED**, **real data: NOT USED**, **NOT VALIDATED**. mesh layer 없음 (mesh producer 없음), epoch before/after 없음 (Phase 8 non-goal. Phase 7 계약도 Phase 8 시각화를 제외한다), FastAPI 계획 없음. 계약: [docs/PHASE8_CONTRACT.md](PHASE8_CONTRACT.md) |
| 9 | Visual Video Path & Launcher | **계약 frozen (C0), NOT IMPLEMENTED** — TLS 없이 일반 영상·360 (Ricoh Theta 의 스티칭된 equirectangular)·사진 묶음에서 시각용 3DGS 를 만드는 경로 (Phase 3 frameset·SfM 그대로 → 시각용 학습 문 → `visual/<id>/`, `SFM_INTERNAL`, `metric: false`, NOT METRIC) 와 127.0.0.1 실행 런처 (`minegs gui`) 의 계약만 있다 (PO 결정 2026-12-16, 효력은 PO 의 merge 부터). 코드·테스트 없음. 실제 ffmpeg·COLMAP 실행: 아직 없음. 측정 경로의 판정은 계약 §14 가 적은 개정 (raw PLY diagnostic 경로와 reference 자리의 거부 추가) 밖에서는 바뀌지 않는다. 계약: [docs/PHASE9_CONTRACT.md](PHASE9_CONTRACT.md) |
| 10 | Multi-Sensor 3DGS Comparison | **계약 frozen (M0); M1a·M1b implemented and structurally tested (G1: 합성 테스트 통과, 실데이터 미실행); M2–M6 NOT IMPLEMENTED** — 네 센서 (Matterport E57, XGRIDS K2, Ricoh Theta, iPhone) 의 3DGS 를 한 좌표계·같은 구간·같은 검사 사진으로 비교하는 도구 (숫자와 불확실성만, 순위 판정 없음) 의 계약 (PO 결정 2026-12-17, 효력은 PO 의 merge 부터; 2026-12-20 실데이터 개정 #40) 과 그 첫 두 단계 M1a·M1b 가 있다. M1a 는 `site validate` (site.yaml 과 핀), `site tag-sheet` (tag36h11 인쇄 원본), `ingest tags detect` (Phase 3 frame set 과 0C e57_pinhole dataset, OpenCV 4.11), `ingest tags triangulate --sfm` (`SFM_INTERNAL`, 360 전제 TH7–TH10 의 잰 값 한 줄), `site datum-check` (TLS_GLOBAL 의 통제·검사 태그와 배치), `eval register` 의 target CSV `frame` 열 거부 (P10-19), write-once 출력, heavy profile 의 15,000·30,000 PLY 다. H1 (10 m 파일럿) 은 실행하지 않았다 (runbook: [docs/PHASE10_ACCEPTANCE.md](PHASE10_ACCEPTANCE.md)). M1b 는 `ingest tags triangulate --e57-dataset` (0C e57_pinhole dataset 의 자세로 `TLS_GLOBAL` 태그), `site reference-cloud` (0B scan 전체의 `TLS_GLOBAL` 점군과 정합용 부분표본), `site register-check` (센서 정합의 재유도, 결속·배치·반사 검사) 다. AC-9 (실제 Matterport E57 의 `ingest e57 inventory`·`pano-map`) 는 M1b 의 merge 전에 PO 가 돌리고 결과는 ACCEPTANCE §7.6 에 적는다. 실데이터의 `site datum-check` 는 M1b 의 E57 쪽 입력이 있어야 통과한다. V1 후속 1 은 Phase 10 의 결정 P10-33 (`--kind video` 영상 파일은 0.5 s 창마다 초당 10 장 표본 가운데 `blur_score` 가 가장 큰 한 장, FrameSetRecord 1.1) 과 `ingest video frameset --kind video360` 에서 메타데이터가 dual-fisheye 라고 하는 영상의 거부를 Phase 3·Phase 9 코드에 넣었다. Phase 10 의 비교 명령은 아직 없다. 다음 순서 (계약 §13.9 의 단계 PR 표; M2 를 M3 앞에, M3-a 를 M2 다음에 두는 것은 PO 결정 2026-12-25, 나머지 순서는 기본값): V1 후속 1 (#41) 과 M1a (#42) 뒤로 V1 후속 2 와 M1b 와 M2 (K2), 그 다음 M3-a (깊이 감사), M3-s (스캐너 보조 학습), M3-b (센서 비교), M4, 끝에 M5·M6. 이중 어안 360 입력 (P10-37) 은 V1 후속 2 뒤에 나란히 간다. M1b 의 E57 자세 출처는 0B 가 쓰는 E57 pinhole face 에 기대고, M2 (K2) 는 파일 목록이 와서 (PO 답 2026-12-26, 계약 §13.10) 합성 LAS 로 시작할 수 있고 merge 전에 PO 가 실제 파일 둘로 한 번 돌리며 (P10-39), M3 는 Phase 9 V1 의 O-18 코드 뒤. 계약: [docs/PHASE10_CONTRACT.md](PHASE10_CONTRACT.md) |

## 2. Validation gate 체계

모든 검증을 같은 무게로 돌리지 않는다.

| Gate | 언제 | 내용 | 비용 |
|---|---|---|---|
| **G0 Fast CI** | 매 push / PR update | ruff, format, unit, schema, contract test, CLI smoke | 수십 초~수 분 |
| **G1 Synthetic Integration** | 기능 PR 에서 필요 시 | 합성 갱도, 프레임 변환, manifest 검증, 단면·체적 해석값, 커맨드 생성, fail-closed 동작 | GPU·실 E57 불필요 |
| **G2 Real-Data Golden Gate** | Phase 종료 / 명시적 milestone | 실제 E57 ingest, 파노라마 재투영, GPU gsplat 실행, TLS 오버레이, holdout 형상 평가 | 매 commit 수행 금지 |
| **G3 Benchmark / Release** | 큰 milestone | 장거리 갱도, heavy profile, RunPod 재현성, multi-epoch benchmark, runtime/memory | 개발 중 반복 금지 |

G0/G1 은 GitHub Actions 가 돌린다. G2/G3 는 실데이터·GPU 가 있는 환경에서 사람이 돌리고 결과를 기록한다.
실행 전 공통 선행 조건 (digest 고정 이미지, gsplat 1.5.3, e2e `runner_config`, GPU architecture) 과 gate 별
runbook 색인·기록 template 은 [GATES.md](GATES.md) 에 있고, `minegs gate preflight` 가 이 머신에서 빠진 것을
보기만 하는 방식으로 보고한다 (통과 판정이 아니다).

## 3. Phase 정의

### Phase 0A — Foundation & Contract Freeze

데이터 계약·좌표계 계약·실행 계약·provenance·CLI·evaluation claim gate·CI 구조를 고정한다.

**범위**: 패키지 구조, config/schema versioning, manifest v1, migration, 좌표 프레임 타입,
provenance, CLI, 합성 데이터셋, contract 강제, CI, 미지원 경로 fail-closed.

**Gate**: G1 synthetic contract gate.

**Definition of Done**
- config/manifest/schema 계약이 일관됨
- TLS_GLOBAL ↔ LOCAL_METRIC frame invariant 가 명확함
- 미지원 경로가 fail-closed (silent fallback 없음)
- provenance hash 가 training-relevant artifact 를 포함함
- synthetic contract test 통과
- Python 3.10/3.11/3.12 CI 통과
- Dockerfile lint 통과
- architecture / roadmap 문서가 이후 Phase 범위를 명확히 정의함

**주장하지 않는 것**: 실제 E57 pipeline 검증, 파노라마 정합, GPU 학습 검증, RunPod 실행 가능,
heavy profile 실행, 논문급 형상 검증, multi-epoch 검증.

### Phase 0B — Real E57 Ingest

실제 E57 파일 구조를 안전하게 해석한다. 세 개의 PR 로 나눈다.

| 하위 | 범위 | 상태 |
|---|---|---|
| **0B.1** | inventory, scan enumeration, scan/station 계약, pose 검사, CLI 리포트 | implemented (PR #2), **not validated** |
| **0B.2** | image asset 탐지, representation 분류, 증거 기반 station↔image 매핑 계약 | implemented (PR #4), **not validated** |
| **0B.3** | scan/image 추출, invalid-state mask, extraction manifest, staging 산출물 | implemented (PR #4), **not validated** |

**하지 않을 것**: 3DGS 학습, 형상 평가, cloud.

**0B.1 원칙 — inspection first, interpretation second.** E57 구조를 가정하지 않는다.
scan 하나가 station 하나라고, 모든 scan 에 pose·RGB·이름·GUID 가 있다고, 파노라마가 파일 안에
있다고, 좌표가 TLS_GLOBAL 이라고 가정하지 않는다. 없는 것은 `None` 으로 기록하고 이유를 남긴다.

* **식별자**: `scan_000`, `S000` 은 **해당 source 파일 안의 scan index** 로 결정된다. vendor
  name/GUID 에는 의존하지 않으므로 그것들이 없는 파일도 안정적으로 참조할 수 있지만, 파일 안의
  scan 순서에는 의존한다. 파일의 SHA-256 과 함께 쓰면 scan 을 모호함 없이 지목할 수 있다.
  vendor GUID 는 있으면 함께 보존하되 identity 로 삼지 않는다.
* **좌표**: E57 자체 좌표는 `SOURCE` 다. `T_source_from_scan` 처럼 방향을 이름에 적는다.
  TLS_GLOBAL 선언과 LOCAL_METRIC 변환은 dataset materialization(0C) 의 몫이다.
* **pose**: `absent`(선언 안 됨) · `unreadable`(선언됐으나 파싱 실패) · `invalid` · `identity` ·
  `valid` 다섯 상태를 구분한다. 선언됐으나 읽히지 않은 pose 를 "없음"으로 합치지 않는다.
  유효하지 않은 pose 에 `se3()` 를 호출하면 `E57PoseUnusableError` 로 거부된다 —
  추출 경로(`split`)도 같은 리더를 쓰므로 inventory 와 다른 답을 낼 수 없다.
  검증 항목은 finite·orthonormal·det ≈ +1·unit quaternion 이다.
  잘못된 pose 를 identity 로 바꾸지 않는다. 반올림된 회전(4~6자리)은 문제가 아니라 note 로 구분하고,
  변환용으로 orthonormalise 했다는 사실과 편차를 함께 기록한다.
* **비용**: header 만 읽는다. point count 는 `points.childCount()`, bounds 는 header 값이므로
  **메타데이터 파싱은 O(scan 수)** 이고 점 배열을 적재하지 않는다. 단 provenance SHA-256 은
  **O(파일 크기)** 다(`compute_hash=False` / `--no-hash` 로 생략 가능).
* **station**: `mapping_status = inferred_from_scan`. 확정은 0B.2 가 파노라마 근거로 한다.

**0B.2 원칙 — 매핑은 추론이 아니라 증거다.** "이 파노라마는 어느 station 것인가" 에 대한
답은 데이터가 말해 준 것만 쓴다. 틀린 매핑은 crash 하지도 warn 하지도 않는다 — 학습이 되고
수렴까지 하는 무의미한 재구성이 나올 뿐이다.

| 근거 | 출처 | status |
|---|---|---|
| `e57_associated_guid` | E57 자신의 `associatedData3DGuid` 가 정확히 한 scan GUID 와 연결 | `confirmed` |
| `vendor_manifest` | 캡처 소프트웨어가 생성한 index (`vendor`·`generated_by` 선언 필수) | `confirmed` |
| `explicit_mapping` | 사용자가 직접 작성한 CSV/JSON | `manual` |

* **금지되는 근거**: scan index == image index, 개수 동일, 파일 순서, lexical sort, fuzzy
  name matching, timestamp/EXIF 근접, 문서화되지 않은 vendor 관례, 검증된 카메라 형상 없는
  최근접 pose. 각각에 "매핑을 만들지 않는다" 를 확인하는 회귀 테스트가 있다. 진단용 **hint**
  로 출력하는 것은 가능하지만 `MappingRecord` 의 target 이 되지 않는다.
* **status**: `confirmed` · `manual` · `unmapped` · `ambiguous`(하나의 근거가 여러 target) ·
  `orphan`(근거는 있으나 target 없음) · `conflict`(근거끼리 모순). GUID 를 두 scan 이
  선언하면 first match 가 아니라 `ambiguous` 다. 사용자 매핑이 파일 자체 근거와 다르면
  덮어쓰기가 아니라 `conflict` 다 — **E57 이 선언한 GUID 가 이 파일에 없을 때(orphan)도
  마찬가지다.** target 이 없다는 것은 파일의 진술이 *해석 불가능*하다는 뜻이지 *진술이 없다*는
  뜻이 아니고, 그 진술을 가장 이해하지 못하는 순간에 다른 근거가 조용히 이기게 두는 것이
  이 모듈이 막으려는 바로 그 override 다. 명시적 override 정책이 필요해지면 그때는 선언된
  flag 여야지 target 이 없다는 부작용이어서는 안 된다.
* **provenance**: 결과를 바꾸는 입력은 전부 hash 한다 — E57, `--mapping`, `--vendor-manifest`,
  외부 이미지 각각. 같은 E57 을 서로 다른 CSV 로 매핑하면 서로 다른 결과이므로, E57 만 적힌
  provenance 는 둘을 구분하지도 재현하지도 못한다. 외부 이미지는 파일별 digest 와, 그것들로부터
  유도한 image-set digest 하나(추가 I/O 없음)를 함께 기록한다. `--no-hash` 는 전부에 일관되게
  적용되고 이유를 남긴다 — 일부만 반영된 digest 는 없는 것보다 나쁘다.
* **산출물**: `PanoMappingReport` (schema 1.0) — `E57Inventory` 에 필드를 더하지 않는다.
  inventory 는 "파일에 무엇이 있는가", 이쪽은 "무엇이 무엇과 짝인가" 이고, 두 번째 질문은
  새 매핑 파일로 다시 답할 수 있어야 한다.
* **외부 이미지**: 디렉토리만으로는 매핑하지 않는다. 파일명을 station ID 로 해석하지 않는다
  (`VendorExport` 의 `Station_03.jpg → S03` 추론도 이때 fail-closed 로 바뀌었다).

**0B.3 원칙 — 처음으로 point payload 를 읽는다. 산출물은 staging 이지 dataset 이 아니다.**

```
<work_dir>/inventory.json  pano_mapping.json  extraction_manifest.json
           scans/scan_000.ply + scan_000.pose.json
           images/image_000.jpg
```

`dataset/` 계약으로 오인될 구조를 만들지 않는다. TLS_GLOBAL 선언, LOCAL_METRIC origin,
train/test split, `init_points.ply`, dataset manifest 는 전부 0C 다.

* **invalid-state mask**: E57 scan 은 고정 길이 record array 다. `cartesianInvalidState` 로
  점을 지운 뒤 색을 `rgb[:len(xyz)]` 로 자르면 **첫 invalid 점 이후의 모든 색이 한 칸씩
  밀린다** — 뷰어에서는 멀쩡해 보이고 결과만 틀린다. boolean mask 를 한 번 만들어 xyz · RGB ·
  intensity · row/column · 나머지 유지 컬럼 **전부에 동일하게** 적용한다. 길이가 다른 컬럼은
  하드 실패다. state 1(방향만 유효)과 2 는 모두 제거한다.
* **색 범위**: scan 의 `colorLimits` 를 읽는다. 0..255 는 그대로, 다른 범위는 한 번 변환하고
  **변환 사실을 manifest 에 기록**한다. 선언이 없으면 8-bit 라고 가정하지 않고 raw 로 보존한다.
* **pose**: registered 추출(기본)은 SOURCE 프레임에 점을 놓고 usable pose 를 요구한다.
  pose 없는 scan 은 `--raw` 를 알려주며 거부한다. `--raw` 는 SCANNER 프레임 클라우드를
  `unregistered` 로 표시해 쓰고, 없는 pose 는 `null` 로 남긴다 — **identity 로 채우지 않는다**.
  `unreadable`/`invalid` pose 는 양쪽 경로 모두 거부한다. 점은 `read_scan_raw` 로 읽는다:
  `read_scan(transform=True)` 는 pye57 의 `rotation_matrix`/`translation` 으로 변환을 만들고,
  그 둘은 pose 없는 scan 에서 identity·0 을 돌려주는 silent fallback 이다.
* **이미지**: spherical·cylindrical embedded image 만 내보낸다. 바이트가 선언한 코덱과
  맞는지 확인하고, 아니면 이름만 바꿔 저장하지 않고 거부한다. pinhole·visual_reference·
  unknown 은 `skipped_images` 에 이유와 함께 기록한다 — 다른 projection 으로 재해석하지 않는다.
  perspective crop·cubemap·ring crop·COLMAP camera·undistortion 은 여기서 하지 않는다.
* **transactional staging**: run 전체를 `.<name>.minegs-partial` 임시 트리에 쓰고, 전부
  성공했을 때만 최종 `work_dir` 로 rename 해서 publish 한다. header preflight 는 잘린 payload 를
  볼 수 없으므로 실패는 12/40 번째 scan 에서 날 수 있고, 그때 scan 12개와 manifest 없는
  디렉토리가 남으면 PLY 개수만 세는 쪽에는 완성된 run 으로 보인다. 이전 트리는 지우지 않고
  옆으로 옮겼다가 마지막 rename 이 실패하면 되돌린다. 어디서 실패하든 `work_dir` 는 그대로다.
  `--overwrite` 도 "좋은 run 을 먼저 지우고 시도한다" 가 아니다. publish 도중(옆으로 옮긴 뒤
  rename 전) 죽으면 다음 실행이 그 백업을 복구한다 — stale 로 보고 지우면 crash 가 곧 데이터
  손실이 된다. 이 보장은 `extract` 의 것이고, deprecated `split` 은 여전히 flat 레이아웃에
  하나씩 쓴다.
* **디렉토리 소유권**: `inventory.json`·`pano_mapping.json`·`extraction_manifest.json`·`scans/`·
  `images/` 와 그 안의 `scan_NNN.*`/`image_NNN.*` 만 이 추출기의 산출물이다. 그 외 파일이
  하나라도 있으면 `--overwrite` 여부와 무관하게 거부한다 — 오타 난 경로가 데이터를 지울 수
  없어야 하고, 옵션의 뜻은 "내 지난 추출을 교체하라" 이지 "이 디렉토리를 비워라" 가 아니다.
  대상 검사는 hash 를 계산하기 전에 먼저 한다.
* **대용량**: pye57 에는 chunked reader 가 없어 scan 을 통째로 읽는다. 선언된 점 개수로 추정
  peak memory 를 note 로 보고하고, `--max-scan-points` 로 fail-closed 할 수 있다. production
  규모 타일링은 PDAL 경로(§22 경계)의 몫이고, PDAL 은 인터페이스 + fail-closed 의존성 검사로
  남는다 (bare pip CI 에 억지로 설치하지 않는다; 실제 PDAL 런타임 검증은 G2/manual).

**Gate (G2)**: 실제 E57 소구간 ingest 성공. 산출물 — scan/station inventory, pose table,
파노라마 매핑 리포트, 추출 point cloud 샘플, provenance.

실데이터로 확인할 것:

```
minegs ingest e57 inventory REAL.e57 --json inventory.json
minegs ingest e57 pano-map  REAL.e57 --json pano_mapping.json
minegs ingest e57 extract   REAL.e57 output/
```

사람이 확인: scan 수 · pose status · scan 배치 · image representation · station/image 매핑 ·
추출된 point cloud · 파노라마 추출 · SOURCE-frame 일관성.

실제 E57 데이터가 없으면 Phase complete 로 선언하지 않는다. 0B.1~0B.3 은 합성·fake·test-time
생성 E57 로만 검증되었고, 사용자의 실제 파일에서 위 세 명령을 돌려 확인하기 전까지
**Phase 0B 는 implementation complete 이지 validated 가 아니다.**

### Phase 0C — Metric Dataset Golden Gate

E57 point cloud · 카메라 pose · 이미지 · LOCAL_METRIC 좌표가 실제 공간에서 일치함을 증명한다.
데이터셋을 만드는 것이 목적이 아니라 **frame/camera convention 이 맞다는 것을 증명**하는 것이 목적이다.

```
E57 SOURCE  --explicit SE(3)-->  TLS_GLOBAL  --deterministic origin-->  LOCAL_METRIC
                                                                           |
                                          COLMAP cameras + images + leak-free TLS init
```

**상태**: `Phase 0C implementation complete · G1 structurally tested · G2: DEFERRED / NOT VALIDATED`.
G2 는 Product Owner 결정으로 개발 blocking gate 에서 일시적으로 제외했다. **PASS 로 간주하지 않는다** —
실제 E57 로 프레임·카메라 convention 을 확인하기 전까지 이 저장소는 실데이터 결과를 주장하지 않는다.
실제 E57 은 아직 이 경로로 실행하지 않았다. G2 는 사람이 오버레이와 Viser 를 보는 검사를 포함하며,
자동 점수 하나로 PASS 하지 않는다.

**입력**: Phase 0B.3 staging tree (`inventory.json` · `pano_mapping.json` · `extraction_manifest.json` ·
`scans/` · `images/`). 원본 E57 을 다시 해석하지 않는다. `--raw`(SCANNER 프레임) 트리와 `--no-hash`
트리는 거부한다 — 전자는 배치할 수 없고, 후자는 provenance 를 세울 수 없다.

**구현** (`minegs/dataset/`, `minegs dataset from-e57 STAGING OUT --config build.yaml`):

* **SOURCE 는 TLS_GLOBAL 이 아니다.** `source_frame.mode` 가 `explicit_identity` 또는
  `explicit_transform` 이어야 하고, 둘 다 사용자의 선언이다. 선언 없는 identity 는 없다. 반사(det −1),
  scale, 비강체 행렬은 거부한다. `TLS_GLOBAL` 의 GLOBAL 은 측지 CRS 가 아니라 "여러 scan/camera 를
  하나의 metric survey 좌표계로 표현하는 평가 기준 프레임" 이다 (ARCHITECTURE §3).
* **LOCAL_METRIC 은 translation-only.** `R = I`, scale 1. 원점은 `station_centroid_rounded`
  (station 위치 centroid 를 0.1 m 로 round) 또는 `explicit`. 같은 입력·설정이면 같은 변환이다.
* **Pinhole camera path 가 primary** (실제 Matterport Pro3 E57 = 121 scan × 6 pinhole face, 4096²).
  intrinsics 는 E57 `pinholeRepresentation` 이 선언한 `focalLength / pixelWidth / pixelHeight /
  principalPointX/Y` 에서만 온다 (`fx = focalLength / pixelWidth`). 하나라도 없으면 거부.
  FOV·focal·principal point 를 추측하지 않는다. 파일명(`Skybox 3`)과 index 는 orientation 근거가 아니다.
* **축 규약은 측정한다.** `minegs dataset calibrate-camera STAGING` 이 24 개 axis-aligned proper
  rotation 을 station 자신의 scan 을 station 자신의 image 에 투영해 RGB residual 로 채점하고,
  spatially separated **3 station 이상**(principal axis 기준 early/middle/late, index hard-code 아님)
  에서 같은 후보가 margin 이상으로 이기면 `camera_convention.json` 에 `selected` 로 기록한다.
  station 이 3 개 미만이면 `insufficient`, 불일치면 `inconsistent`, margin 부족이면 `ambiguous` 이고
  builder 는 모두 거부한다. scan 에 RGB 가 없으면 calibration 자체를 거부한다 — 색 없이 threshold 를
  넘길 수 있는 scoring 은 baseline 에 없으므로, 그 경우는 `R_e57cam_from_cam` 을 명시하는 사용자
  책임 경로만 남는다. artifact 는 `source_sha256` 으로 staging tree 에 묶이며, 다른 survey 에서 측정한
  artifact 는 유효해도 거부된다. 규약은 `R_e57cam_from_cam` (E57 image frame ← COLMAP camera frame)
  으로 저장되며, PR #3 의 Matterport 증거 `diag(1,−1,−1)` = `cam(+X,−Y,−Z)` 는 default 가 아니라
  명시적 설정 또는 calibration 결과로만 들어온다.
* **COLMAP pose 는 방향이 이름에 있다**: `T_local_from_cam = T_local_from_tls @ T_tls_from_source @
  T_source_from_e57cam @ R_e57cam_from_cam`.
* **Capture group** = resolved mapping 이 확정한 `image → scan → station` 하나당 `tls_station` 하나.
  `unmapped / ambiguous / orphan / conflict` 이미지가 하나라도 있으면 드롭하지 않고 build 를 거부한다.
* **Split** 은 요청될 때만 (`test_every` 또는 명시 목록). 아무것도 없으면 reconstruction-only.
* **Geometry holdout** 은 centerline 이 있을 때만, 그리고 모든 구간이 centerline 범위 **안에 완전히**
  들어갈 때만 (`s_start ≤ lo < hi ≤ s_end`, 1e-6 m 허용) — 끝을 넘는 구간은 survey 에 없는 chainage 에
  대한 형상 주장을 열어 준다. holdout 구간 point 는 **실제 좌표를 centerline 에 투영해** init 에서 제거하고, `points3D.txt` 는 **같은** leak-free 집합의 subsample 이다. 쓰고 난
  PLY 를 다시 읽어 holdout 안에 point 가 없음을 확인한 뒤에야 publish 한다.
* **Spherical path** 는 기존 `RingCropSpec`/`PanoConvention` 재사용. cylindrical 은 spherical 로
  처리하지 않고 거부한다.
* **Provenance 는 실제로 소비한 바이트를 기술한다.** 0C 가 읽는 scan/image 는 소비 시점에 다시 해싱해
  extractor 가 기록한 digest 와 비교하고(불일치 = 거부, 파일당 한 번만 해싱), 그 검증된 digest 가
  `source_assets` 에 들어간다. source E57 · 0B artifact 3개 · mapping input · camera convention ·
  centerline · config 파일도 전부 포함되며, 결과를 바꾸는 설정 전체가 `config_hash` 에 들어간다.
  `pano_mapping.json` 과 `extraction_manifest.json` 안의 mapping report 가 서로 모순이면 합치지
  않고 거부한다. 해석된 설정은 `dataset/build_config.json` 에 남는다.
* **Transactional**: `.<name>.minegs-partial` 에서 build → `Manifest.load_dataset` →
  `consistency_issues` → `judge` → §27 수치 검사 → 그 뒤에만 rename. `--overwrite` 는 이 도구가 쓴
  dataset(`manifest.json` + `build_config.json`, 그 외 파일 없음) 만 교체한다 — 오타 난 경로가 남의
  디렉토리를 지울 수 없어야 한다 (0B 와 같은 규칙).

**Golden Gate** (`minegs dataset golden-gate DATASET --staging STAGING --out DIR`): sampled station 의 scan 을
각 image 에 재투영한 depth/TLS-RGB overlay, 24 규약 재채점과 margin, 좌표 범위, roundtrip, holdout 누수
재검사, `report.json`, Viser 용 LOCAL_METRIC TLS sample. staging tree 는 같은 E57 이라는 것으로는
부족하고 — artifact·scan·image 가 dataset provenance 에 기록된 digest 와 **정확히** 일치해야 한다
(재추출·재매핑한 tree 는 다른 입력이다). `structural_result` 는 수치가 말하는 것이고 실패면 report 와
overlay 를 먼저 쓴 뒤 non-zero 로 종료한다. `real_data_validation_status` 는 항상
`pending_human_inspection` 이다.

**Gate (G2) — Golden Gate** (실데이터): 실제 0B production path (`inventory → pano-map → extract`) 로 만든
staging 에서 dataset 을 만들고, early/middle/late 3 station 이상에서 (Matterport 라면 face 여러 장) 벽면
edge · 갱도 경계 · 파이프/케이블 · 표지/물체 · 천장/바닥 방향 · scanner 위치 · 좌우 일관성이 overlay 와
정렬되고, Viser 에서 TLS ≈ init cloud, frustum 이 실제 station 위에, 시선이 갱도 영상과 맞는다.
PR #3 의 one-off exporter 출력은 G2 증거가 아니다.

**이 Gate 가 실패하면 Phase 0D.2 로 이동하지 않는다.** 잘못된 convention 으로 GPU 를 돌리는 것은 시간 낭비다.

### Phase 0D — Local GS Baseline

실제 소구간을 로컬 GPU 에서 gsplat baseline 으로 끝까지 학습한다.

| 하위 | 범위 | 상태 |
|---|---|---|
| **0D.1** | resume safety contract — silent restart 경로 제거, gsplat resume 능력 독립 확인, fail-closed 거부 | **implemented + structurally tested** |
| **0D.2** | 실제 GPU baseline (중단 없는 단일 학습) | **execution contract implemented + structurally tested — 실제 GPU run 미실행** |
| **0D.3** | MineGS 소유 resumable trainer & checkpoint contract | **보류 — 필요할 때만** |

**Phase 0D entry blocker — Docker `--resume`.** PR #1 검증에서 확인된 문제이며 0D 시작 시
**가장 먼저** 해결한다. 0B.2–0B.3 PR 에서는 고치지 않는다.

> Phase 0D entry blocker: Docker LocalRunner `--resume` must resolve checkpoints using the
> host staging path and translate only the executed command path into the container
> namespace. A requested but missing checkpoint must fail closed; silent restart from
> iteration 0 is forbidden.

당시 Docker 학습 경로는 container 안의 checkpoint 경로를 host 에서 검사했기 때문에 체크포인트를
찾지 못하고, `--resume` 을 요청해도 조용히 iteration 0 부터 다시 시작할 수 있었다. 재시작은
"조금 느린 resume" 이 아니라 다른 실험이다.

#### Phase 0D.1 — resume safety contract (완료)

Phase 0D.1 resume safety contract: **implemented + structurally tested.**
gsplat v1.5.3 training resume is unsupported and fails closed.

0D.1 이 실제로 보장하는 것은 다음 여섯 가지다.

* 이전의 silent restart 경로를 제거했다. `if resume: glob(out_dir/"ckpts")` 는 사라졌다.
* gsplat 의 training resume 능력을 upstream 소스로 **독립 확인**했다 (아래).
* `GsplatBackend` 는 `resume=False` 를 선언한다.
* resume 요청은 fail closed — `--resume-from` 은 `Runner.prepare` 에서 거부되고, 이는
  trainer 실행 이전이자 **child run directory 생성 이전**이다.
* raw `--ckpt` 가 학습 run 을 eval-only 로 바꿀 수 없다. `backend_args` 를 통한 경로도 포함해
  조립된 argv 를 스캔해서 거부하며, **철자에 의존하지 않는다** — key 와 argv token 을 같은
  규칙으로 정규화하므로 `--ckpt`, `-ckpt`, `ckpt `, `CKPT` 가 모두 같은 거부에 걸린다. 한 가지
  철자만 잡는 거부는 거부가 아니다.
* fresh command 에는 checkpoint 인자가 없다. run directory 안에 우연히 checkpoint 가 있어도
  자동 resume 하지 않는다 — resume 은 요청되는 것이지 추론되는 것이 아니다.

**주장하지 않는 것**: host/container resume 실행은 production capability 로 검증되지 않았다.
generic LocalRunner resume 은 구현되어 있지 않다. resume 가능한 backend 가 capability flag 만
켜면 되는 상태도 아니다 — checkpoint contract 자체가 아직 없다 (0D.3).

`--resume-from` 은 미래 인터페이스를 명확히 하기 위해 CLI 에 남아 있으나, 오늘은 항상 실패한다.

**gsplat v1.5.3 은 training 을 resume 할 수 없다** — upstream `examples/simple_trainer.py`
(sha256 `79319e1cd7404e4d1ba0c425634235c39e6054f0643b904a01feea6179462c05`, pinned image 가
clone 하는 것과 동일) 확인 결과:

* `Config.ckpt` docstring: *"Path to the .pt files. If provide, it will skip training and run
  evaluation only."*
* `main()` 은 `if cfg.ckpt is not None:` 이면 `eval`/`render_traj` 만 하고 끝나고, 아니면
  `train()` 을 부른다. 둘은 **상호 배타적**이다.
* `train()` 은 `init_step = 0` 을 무조건 설정하고 checkpoint 를 전혀 읽지 않는다.
* 저장되는 `.pt` 에는 `step` 과 `splats` (+ pose/appearance 모듈) 만 있다. optimizer moment 도,
  densification strategy 상태도 없다.

학습 argv 에 `--ckpt` 를 넣으면 학습이 아니라 parent 가중치에 대한 **evaluation pass** 가
실행되며 아무 오류도 나지 않는다. 그래서 거부한다.

**PO/architect 결정 (채택: (a)).** gsplat v1.5.3 용 training resume 은 구현하지 않는다.
0D.2 는 중단 없는 단일 학습으로 첫 실제 GPU baseline 을 검증한다. 진짜 중단-이어붙임은
Mine-3DGS 가 완전한 training state 를 복원할 수 있는 trainer/checkpoint contract 를 소유할
때까지 보류한다 (0D.3).

#### Phase 0D.2 — 실제 GPU baseline (미수행)

**진입 조건**: Phase 0C G2 는 DEFERRED 이므로 0D.2 **개발**은 진행한다. 다만 프레임·카메라
convention 이 실제 데이터에서 확인되지 않았으므로, 실제 신풍갱 데이터로 돌린 결과는 scientific
validation 으로 주장하지 않는다 — 합성 데이터 위의 execution contract 검증이다.

**현재 상태**: execution contract 는 구현·구조 검증 완료. `LocalRunner` 는 trainer 의 exit code
만으로 성공을 기록하지 않고, checkpoint·final PLY·step 진행·finite 좌표·frame invariant 를 모두
확인한 뒤에만 `SUCCEEDED` 를 publish 한다. **실제 GPU run 은 아직 수행하지 않았다.**

**범위**: pinned GPU docker image, gsplat v1.5.3 executable contract, LocalRunner,
light profile, staging, checkpoint/output, LOCAL_METRIC 출력 정규화 계약.

**원칙**: `normalize_world_space=false`, BACKEND_INTERNAL = LOCAL_METRIC, **GPU 정확히 1개**.

gsplat v1.5.3 은 `torch.cuda.device_count()` 만 보고 distributed 로 전환하며 (`gsplat/distributed.py`
`cli()`), 그 모드에서 PLY 는 rank 로 구분되지 않는다 (`ply/point_cloud_{step}.ply`, rank guard 없음).
따라서 baseline 은 docker `--gpus device=<n>` 과 `CUDA_VISIBLE_DEVICES` 양쪽으로 한 장에 고정한다.
multi-GPU 는 Phase 0D.2 범위가 아니다.

**detach 불가**: run 은 끝날 때 검증되고, 중간에 떠난 run 을 나중에 finalize 하는 경로가 없다.
그래서 `minegs train run` 은 항상 끝까지 기다린다 — detach 는 finalize-on-inspection 이 생긴 뒤의 일이다.

**Gate** — 중단 없는 단일 학습으로 다음 10 항목을 모두 확인한다. 1·3·4·5·6·7·8·9 는
`LocalRunner` 가 run 마다 자동으로 확인하고 `run.json` 에 기록한다 (아래 fail-closed 표 참조);
하나라도 확인되지 않으면 그 run 은 `SUCCEEDED` 가 되지 않는다. 2 와 10 은 사람이 한다.

1. pinned GPU image 를 빌드/사용한다 (`image@sha256:...`).
2. 작은 실제 또는 합성 갱도 구간으로 학습 job 을 실행한다.
3. CUDA / runtime 을 확인한다.
4. checkpoint 생성을 확인한다.
5. 예상한 training iteration 진행을 확인한다.
6. 생성된 PLY 를 확인한다.
7. BACKEND_INTERNAL → LOCAL_METRIC 계약을 확인한다.
8. `run.json` / provenance 를 확인한다.
9. runtime 과 GPU memory 를 기록한다.
10. 시각적·과학적 sanity check 를 수행한다.

기존의 "중단 → resume → 이어붙임" gate 는 0D.3 으로 연기한다.

GPU smoke 를 통과하지 않으면 Phase 0D 완료라고 하지 않는다.

#### Phase 0D.3 — MineGS-owned resumable trainer & checkpoint contract (보류)

진짜 resume 이 필요해진 경우에만 착수한다. 구현 **이전에** checkpoint 가 최소한 다음을 담도록
정의해야 한다.

* model / splats
* optimizer states
* LR scheduler states
* densification strategy state
* current training step
* pose / appearance / bilateral optimization state (활성화된 경우)
* 관련 RNG state
* checkpoint schema version
* trainer / backend version

Cross-version checkpoint migration 은 명시적으로 설계되기 전까지 지원하지 않으며 fail closed
한다. 이 계약이 정의되기 전에 checkpoint 이름 규칙(`ckpt_<iteration>.pt`,
`ckpt_<iteration>_rank<n>.pt`)이나 `--ckpt` 같은 gsplat 고유 가정 위에 generic resume API 를
고정하지 않는다.

### Phase 1 — Metric Surface & Evaluation

3DGS representation 을 측량 가능한 surface representation 으로 변환한다.

**범위**: rendered depth, surface point 생성, mesh/TSDF, 양방향 형상 지표, geometry holdout,
중심선 단면, A(s), 체적 적분, 설계 대비, missing-data 처리.

**원칙**: 가우시안 중심을 TLS 와 직접 비교하지 않는다. 항상 GS → depth/mesh/surface → 평가.

#### Phase 1A — metric surface artifact & depth fusion (완료)

Phase 1A metric surface artifact + depth fusion: **implemented + structurally tested.**

경계 하나만 닫는다: surface 는 **유도된 artifact** 이고, claim 을 담는 geometry 평가는 그 artifact
를 요구한다.

* `minegs eval surface-depth <depth_dir> <dataset_dir> --run-dir <run_dir> [--out] [--stride]
  [--max-depth]` — depth map(`<image stem>.npy`, 카메라 z 미터) 을 dataset 의 `sparse/0` pose 로
  역투영해 `runs/<run_id>/surface/depth_v001/{surface.json, surface_points.ply}` 를 publish 한다.
  Gaussian PLY(`point_cloud/`) 와 디렉터리를 섞지 않는다.
* `SurfaceRecord` (`minegs/eval/surface/models.py`, schema 1.0) — `surface_id · dataset_id ·
  dataset_hash · run_id · method · depth_source · frame · unit · point_file · point_sha256 ·
  point_count · depth_map_count · depth_sha256 · parameters · provenance`.
  `frame == LOCAL_METRIC`, `unit == m` 은 모델 수준 invariant 이고, `method` 는
  `depth_backprojection` 하나다. **surface.json 은 정확도를 주장하지 않는다.**
* **record 는 surface 가 아니다.** `check_surface` 는 `point_file` 을 다시 읽어
  `point_sha256`·point count·frame·유한성을 확인한다. 이 검증이 없으면 경계가 "surface 인가"
  가 아니라 "surface.json 이라는 파일이 옆에 있는가" 를 묻게 되고, Gaussian PLY 에 손으로 쓴
  record 를 붙이면 claim 경로로 그대로 들어온다.
* **surface 라는 것과 accuracy claim 을 할 수 있다는 것은 다르다.** `depth_source` 가 그 경계다.
  Phase 1A 가 받을 수 있는 depth 는 전부 `external_unverified`: 디렉터리의 `.npy` 는 기록된 run
  에서 나왔다는 증거를 갖고 있지 않고, 같은 depth 를 이 dataset 의 아무 성공한 run 에 붙여도
  같은 artifact 가 나온다. 따라서 **Phase 1A 에서는 `geometry_accuracy` 에 도달할 수 없고**
  `--diagnostic` 로만 수치를 낸다. `minegs_render` 는 Phase 1B renderer 가 run id·dataset hash·
  depth 별 digest 를 함께 낼 때 쓰는 값이며, gate 는 지금 써 둔다 — 나중에 검사를 추가해서가
  아니라 증거를 만들어서 여는 구조다.
* **Fail closed**: run 이 `succeeded` 가 아니거나 `dataset_id`/`dataset_hash` 가 다르거나
  `frame_of_outputs != LOCAL_METRIC` 이면 거부. 카메라 view 수 ≠ depth map 수 이면 거부
  (조용히 빠진 view = completeness·단면·체적의 계통 구멍). camera view 에 해당하지 않는
  depth map 이 섞여 있어도 거부한다. depth 해상도가 camera intrinsics 해상도와 다르면 거부한다 —
  full-resolution `fx,fy,cx,cy` 로 half-resolution grid 를 역투영하면 모든 ray 가 조용히 휘고,
  surface·record·평가가 전부 성공한 채로 기하만 틀린다. publish 는
  `.<name>.minegs-partial` → rename 으로 원자적이다.
* **Geometry gate**

  | 입력 | `--diagnostic` 없이 | `--diagnostic` |
  |---|---|---|
  | 원시 PLY | `ContractError` (exit 2) — "Gaussian centres are not surfaces" | 경고 + `geometry_diagnostic` |
  | surface artifact, `external_unverified` | `ContractError` (exit 2) — depth 가 run 과 묶여 있지 않음 | 경고 + `geometry_diagnostic` |
  | surface artifact, `minegs_render` | `geometry_accuracy` | `geometry_accuracy` |

* **구조적 검증만**: `tests/test_surface.py` T1–T10 (평면 역투영 · 무효 depth 필터 · 누락 실패 ·
  artifact publication · dataset/run mismatch · claim 경로의 원시 PLY 거부 · diagnostic 유지 ·
  실제 builder artifact 의 evaluator 도달과 claim demotion · record ≠ surface (digest 검증) ·
  depth 해상도 불일치). GPU 도, 렌더된 depth 도, 실측 데이터도 쓰지 않는다.
* **알려진 한계**: record 는 생산자의 선언이다. `point_sha256` 은 "이 record 는 저 바이트에 대한
  것" 을 보장하지만, 손으로 `depth_source: minegs_render` 를 적고 digest 까지 맞춘 파일을 막지는
  못한다. 이 경계는 사고를 막기 위한 것이고, 서명이 아니다.

#### Phase 1B — trained run → rendered metric depth (구현, 실제 GPU 미실행)

Phase 1B metric depth rendering: **implemented and structurally tested. Real GPU rendering and
scientific validation remain pending.**

`minegs eval render-depth <run_dir> <dataset_dir> [--out] [--min-alpha]` →
`render_depths(run_dir, dataset_dir, out_dir)` 가 `runs/<run_id>/depth/` 에
`<image stem>.npy` 와 `depth_manifest.json` 을 원자적으로 publish 한다.

* **책임 분리가 신뢰의 근거다.** renderer adapter(`DepthRenderer`)는 rasterizer 와 그 요구사항만
  갖고 배열을 낸다. 계약 검증(run 상태·dataset identity·metric frame·checkpoint identity·view별
  해상도·coverage·digest·publication)은 전부 orchestrator(`render_depths`)에 있다. 그래서 GPU 없는
  머신에서 adapter 를 대체해도 검사는 하나도 우회되지 않는다.
* **`GsplatDepthRenderer`**: `render_mode="ED"` — alpha 정규화된 expected ray termination depth,
  카메라 +z 방향으로 `backproject_depth` 가 먹는 것과 같은 양. metric 인 이유는 baseline 이
  `normalize_world_space` 를 거부해 BACKEND_INTERNAL = LOCAL_METRIC 이기 때문이고, 이는 가정이
  아니라 run 마다 `T_local_from_internal` 이 항등인지로 확인한다.
* **NaN 정책**: ray 가 `--min-alpha`(기본 0.5)만큼 불투명도를 쌓지 못하면 거리값이 없으므로 NaN.
  0 은 렌즈에 표면을 만들고 far plane 은 없는 벽을 만든다.
* **`DepthManifest`** (`models.py`, schema 1.0): `manifest_id · run_id · dataset_id ·
  dataset_hash · backend · checkpoint{file, sha256, step} · renderer{name, version, settings} ·
  frame · unit · depths[{image_id, camera_id, image_name, file, width, height, sha256,
  valid_ratio, min_m, max_m}] · provenance`.
* **승격 (§1A 연결)**: `build_depth_surface` 는 depth 디렉터리의 manifest 를 **검증한다** —
  `verify_depth_manifest` 가 run id, dataset id/hash, checkpoint identity(file·step, 파일이
  남아 있으면 digest), view 집합, camera 해상도, 파일별 digest 를 모두 대조해야
  `depth_source = minegs_render` 다. 하나라도 어긋나면 강등이 아니라 거부한다 (어긋났다는 것은
  무언가 움직였다는 뜻이고, 그때 조용히 계속하는 것이 가장 나쁘다). manifest 가 없으면
  `external_unverified` — PR #9 에서 남겨 둔 문자열 우회는 production path 에서 닫혔다.
* **검증한 bytes 와 소비한 bytes 는 같아야 한다**: fuser 는 manifest 의 `file` 을 읽지 않고
  naming contract(`<image stem>.npy`)로 파일을 찾으므로, verifier 는 `entry.file` 이 그 이름과
  같은지를 먼저 강제한다. 아니면 한 파일의 digest 를 검사하고 다른 파일을 역투영하게 된다.
* **renderer 가 재현하지 않는 run 은 거부**: `RENDER_CRITICAL_OPTIONS` = `pose_opt`(학습 중
  카메라 pose 갱신 → dataset pose 는 모델이 맞춰진 pose 가 아님), `antialiased`(opacity 누적
  방식이 달라 expected depth 가 달라지고 equivalence 미측정). 증인은 넷 — 실행된 argv,
  `backend_out/cfg.yml`, profile 의 requests, 그리고 `backend_args` — 이고 **하나라도** 걸리면
  거부한다. 추가로 checkpoint 에 `pose_adjust` 가 있으면 `check_checkpoint_blob` 이 그것만으로
  거부한다. `normalize_world_space` 를 재구현 대신 거부한 것과 같은 논리다.
* **`backend_args` 는 allowlist 로 읽는다** (`RENDER_NEUTRAL_BACKEND_ARGS`). `build_command` 가
  `backend_args` 를 trainer 에 그대로 전달하므로 나쁜 이름 목록으로는 `camera_model`·`with_ut`·
  `far_plane` 처럼 boolean 도 아니고 이름도 모르는 옵션을 잡을 수 없다. argv 는 docker 플래그가
  섞여 있어 이 방식이 불가능하지만 `backend_args` 는 순수한 gsplat 네임스페이스라 가능하다.
  reasoned about 하지 않은 키는 거부한다.
* **승격 시 재확인**: manifest 는 metric frame 도 재현 가능 여부도 기록하지 않으므로
  `build_depth_surface` 가 promotion 직전 `require_metric_outputs` 와
  `require_reproducible_render` 를 run record 에 대해 다시 돌린다. 가드가 없던 빌드가 만든
  depth 가 manifest 존재만으로 승격되는 경로를 닫는다.
* **reference cloud 의 frame 도 거부 대상**: `eval geometry --tls-ply` 가 `TLS_GLOBAL` 이
  아니면 (`UNKNOWN` 포함) claim 경로에서 거부한다. 예전에는 경고 한 줄이었고 JSON 에는 남지
  않았다. `dataset/init_points.ply`(LOCAL_METRIC) 는 `raw/tls_full.ply` 바로 옆에 있어서 흔한
  실수이고, 그 비교는 두 표면이 아니라 두 좌표계의 거리를 잰다. 예측 쪽은 `_to_tls` 가 이미
  같은 이유로 거부하고 있었다.
* **checkpoint 는 restricted unpickler 로 읽는다** (`weights_only=True`). run artifact 는 GPU
  호스트에서 가져오는 것이고, 기존 방식은 `check_checkpoint_blob` 이 보기 *전에* 임의 코드를
  실행할 수 있었다. upstream 은 tensor·dict·int 만 저장하므로 정상 checkpoint 는 모두 로드된다.
* **학습에 쓴 view 를 기록하고 검증한다**: depth 는 dataset 의 모든 view 에 대해 렌더되지만
  `max_images` 프로파일은 일부만 학습한다. manifest 의 `staged` 가 run.json 의 것을 복사해
  두 artifact 가 구별되게 하고, promotion 때 run 과 다시 대조한다 (렌더가 틀렸다는 뜻은 아니다).
* **renderer 도 신원을 검증한다**: `render_depths(renderer=...)` 주입 seam 은 GPU 없이 계약을
  테스트하기 위한 것이므로, manifest 의 `renderer.name` 이 이 빌드가 실제로 제공하는 renderer
  (`known_renderer_names()`) 가 아니면 승격하지 않는다. 기록만 하고 대조하지 않는 필드를 남기지
  않는다는 같은 원칙이다.
* **rasterizer 노브를 기본값에 기대지 않는다**: 거부 논리가 "이 renderer 는 classic mode 이고
  pinhole 로 투영한다" 를 근거로 삼으므로, 호출이 `rasterize_mode="classic"` 과
  `camera_model="pinhole"` 을 명시하고 `settings()` 에 기록한다.
* **`--no-holdout-only` 는 claim 을 내리지 않는다**: `geometry_accuracy` 는 정의상 holdout TLS
  에 대한 주장(`Claim` docstring)이고, judge 가 그것을 허용한 이유도 그 구간이 초기화에서
  제외되었기 때문이다. holdout mask 를 끄면 run 이 학습에 쓴 형상을 다시 재게 되므로 경고와
  함께 `geometry_diagnostic` 으로 강등한다.
* **camera model**: `RENDERABLE_CAMERA_MODELS = {PINHOLE, SIMPLE_PINHOLE}`. 왜곡 모델은
  pinhole 로 투영되어 모든 ray 가 조용히 틀어지므로 거부한다.
* **image 실측 크기 = intrinsics 크기**: `fx,fy,cx,cy` 는 픽셀 단위 값이므로 `sparse/0` 가
  4096x4096 이라 하는데 `images/` 가 2048x2048 이면 그 intrinsics 는 그 이미지를 기술하지
  않는다. render-depth 진입 시 헤더만 읽어 대조하고 불일치면 거부한다.
* **rasteriser 버전도 증거의 일부**: manifest 의 `renderer.version` 이 이 빌드가 pin 한
  `PINNED_GSPLAT` 과 다르면 (`"not installed"` 포함) 승격하지 않는다. gsplat 의 투영·합성은
  릴리스 간 고정이 아니고, 그 equivalence 를 측정한 적이 없다 — `antialiased` 를 거부하는 것과
  같은 논리다.
* **training backend 버전도 같은 pin 에 묶는다** (`require_pinned_backend`): manifest 의
  `backend` 가 run 의 것과 일치하는 것만으로는 부족하다. 둘 다 gsplat 1.4 를 가리키고 renderer
  만 pin 된 1.5.3 이면 나머지 검사는 전부 통과하면서, 이 renderer 가 대응해 쓰이지 않은
  parameterisation 의 weights 로 claim 에 도달한다. `train` extra 가 (pin 전에는) `gsplat>=1.4` 였고
  extra 밖의 native 설치에서는 지금도 나올 수 있는 조합이다. render-depth 진입 시 한 번, promotion 에서 다시
  검사한다.
* **checkpoint 내부 step**: `check_checkpoint_blob` 이 blob 의 `step` 을 run.json 의
  `checkpoint_step` 과 대조한다. 둘은 upstream 에서 같은 분기가 쓰므로, 불일치는 그 경로의
  파일이 run 이 기록한 checkpoint 가 아니라는 뜻이다.
* **fail closed, CPU fallback 없음**: run != succeeded · dataset id/hash 불일치 · checkpoint
  미기록/부재 · `T_local_from_internal` 비항등 · backend 가 `depth_render` 미선언 · 지원하지 않는
  backend · torch/gsplat 부재 · CUDA 부재 · view 누락/중복/유령 · image stem 충돌 · 해상도
  불일치 · Inf/음수 depth · 전 픽셀 empty · 출력 디렉터리 존재 · render-critical 옵션 ·
  왜곡 camera model.
* **실행되지 않은 부분**: `GsplatDepthRenderer.render` 는 gsplat rasterization API 에 맞춰 작성했고
  이 저장소에서 **한 번도 실행된 적이 없다** — CI 에 CUDA 도 gsplat 도 없다. 주변 계약은 전부
  테스트되지만 rasterizer 호출은 아니다. `tests/test_depth_render.py` 는 adapter 를 대체하되
  validation path 를 우회하지 않으며, 실제 adapter 에 대해서는 "GPU 없이는 절대 돌지 않는다" 만
  단언한다.

TSDF(`eval/surface/tsdf.py`) 와 mesh 재구성은 여전히 미구현이고, Open3D 는 CI 의존성이 아니다.

Phase 1A/1B 는 **artifact 경계와 증거 경로**를 닫았을 뿐이다. 3DGS 형상이 정확하다거나 surface 가
과학적으로 검증되었다는 주장은 하지 않는다.

#### Phase 1C — section/volume evidence boundary & gap-safe integration (구현, 실데이터 미검증)

Phase 1 section/volume evidence boundary: **implemented and structurally tested. Real-data
scientific validation remains NOT VALIDATED.**

Phase 1A·1B 는 `run → rendered depth → surface` 까지만 닫았다. `eval volume` 은 dataset
manifest 의 `judge()` 만 통과하면 `volume_accuracy` 를 부여했고, 그 manifest 는 *데이터셋* 이
그 주장을 지탱할 수 있다고 말할 뿐 누가 넣은 어떤 구름인지는 말하지 않는다. 그래서
`raw/tls_full.ply` 로 자른 단면이 복원으로 자른 단면과 같은 주장에 도달했다. 1C 는 체인을
`→ sections → volume` 까지 연장하고, 위에 적어 둔 적분 부채를 함께 갚는다.

* **`SectionRecord`** (`eval/sections/models.py`, schema 1.0): `section_id · dataset_id ·
  dataset_hash · source{kind, surface_id, run_id, depth_source, point_sha256, point_path} ·
  reference_axis · reference_axis_sha256 · frame · unit · series · parameters · provenance`.
  `SectionSeries` 는 그대로 기하 컨테이너로 남고, record 가 그 위에 provenance 를 얹는다.
* **기록한 것은 전부 대조한다** (`check_section_record`, `--diagnostic` 여부와 무관):
  dataset id/hash, 축 문자열, 축 CSV 의 digest, 그리고 **지금의 centerline 과 기록된 parameters
  로 다시 만든 station 격자**. 마지막 것이 점군 없이 할 수 있는 가장 강한 검사다 — 다른 축,
  다른 interval, 다른 sub-range 로 자른 시계열은 재유도를 통과하지 못한다. source surface 가
  아직 디스크에 있으면 `check_surface` 로 다시 검증하고 `surface_id`·**`run_id`**·
  `point_sha256`·`depth_source` 를 대조한다 — `run_id` 는 chain 의 맨 끝이고, 기록만 되고
  대조되지 않던 동안에는 sections.json 한 줄을 고쳐 A run 에서 측정한 체적을 B run 의 결과로
  발행할 수 있었다. `SectionSource` 는 `kind` 가 요구하는 필드가 모두 채워져 있는지도 강제한다
  (null 로 비우면 그 필드에 대한 검사가 조용히 no-op 이 되기 때문) (Phase 1B 가 checkpoint 에 대해 한 것과 같은 거래: 남아 있으면
  믿지 않고 확인하고, 사라졌으면 기록된 id 만 남는다).
* **축 digest 가 따로 필요한 이유**: `DATASET_HASH_PATTERNS` 는 dataset 루트의
  `centerline.csv` 만 덮는다. manifest 가 다른 경로를 가리키면 dataset hash 는 축 편집을 보지
  못하고, chainage 는 다른 polyline 위에서 다른 뜻이 된다.
* **`volume_accuracy` 는 일곱 가지가 동시에 성립할 때만**: protocol 허용 · bare series 가 아닌
  section artifact · record 가 지금의 dataset/축/surface 와 일치 · `source.kind == "surface"` 이고
  `depth_source == "minegs_render"` · **series 를 그 surface 에서 다시 잘라 재현 가능** ·
  슬랩이 station 간격보다 넓지 않음 · 적분이 선언된 holdout 으로 제한됨 · 그 구간의 coverage 가
  완전함. 하나라도 빠지면 거부하고, `--diagnostic` 이면 `geometry_diagnostic` 으로 계산한다
  (이 경우에도 holdout 은 유지한다 — 전 구간은 `--no-holdout-only` 의 몫이다).
* **surface 의 `depth_source` 도 claim 경로에서 다시 유도한다** (`rederive_depth_source`,
  `eval geometry` 와 `eval sections`/`eval volume` 모두):
  그 값은 fusion 시점에 한 번 정해져 record 에 쓰이고 `check_surface` 는 점군 digest 만 다시
  본다. 그래서 `surface.json` 의 문자열 한 줄을 고치면 `external_unverified` surface 가
  승격되고 section record 가 그대로 물고 내려왔다 (적대적 탐침이 재현). claim 경로는 surface 가
  기록한 depth/run 디렉터리에 대해 Phase 1B promotion 을 다시 돌리고 manifest id 까지 대조한다.
  이를 위해 `build_depth_surface` 가 `parameters` 에 두 경로를 절대경로로 남긴다. 디렉터리가
  없으면 재유도가 불가능하므로 claim 은 거부다 (`--diagnostic` 은 동작하며, 그때는 **다시 유도된
  값** 을 쓴다 — 선언된 값이 아니라).
  같은 이유로 `eval geometry` 의 claim 경로에도 적용했다. Phase 1A 범위지만 결함이 같고,
  `raw/tls_full.ply` 를 surface 로 위장해 `geometry_accuracy` 0.0 mm 를 얻는 것이 감사에서
  재현되었다. Phase 1C 의 volume 경로만 닫고 geometry 경로를 열어 두는 것은 방어할 수 없다.
* **면적은 claim 경로에서 다시 계산한다** (`reproducibility_refusal`): identity 검사는 record 를
  옳은 dataset·축·surface 에 묶지만 면적이 그 surface 에서 나왔다는 것은 말하지 않는다 —
  series 가 record 안에 있으므로 `area_m2` 편집이나 invalid station 뒤집기는 identity 검사를
  전부 통과한다. 그래서 surface 점군을 `check_surface` 로 읽어 TLS_GLOBAL 로 옮기고 기록된
  parameters 로 다시 잘라 station 별 valid·면적·반경을 대조한다 (상대오차 1e-9, 부동소수
  표현용). diagnostic 경로에서는 하지 않는다: 전체 재추출 비용이 들고, 생산자의 선언이라는
  것이 diagnostic 의 뜻이다. surface 가 사라졌으면 claim 은 강등이 아니라 거부다.
* **raw PLY 워크플로는 깨지 않는다**: `eval sections` 는 여전히 PLY 를 받고, `kind="raw_cloud"`
  로 기록하고 경고한다. 금지하는 것은 임의 PLY 가 아니라 임의 PLY 가 scientific claim 으로
  승격되는 경로다. 1C 이전의 bare `SectionSeries` JSON 도 계속 읽히며 diagnostic 전용이다.
* **`--no-holdout-only`**: `eval geometry` 와 같은 강등. `volume_accuracy` 는 정의상 holdout 에
  대한 주장이고 전 구간 적분은 run 이 학습에 쓴 형상을 다시 재는 것이므로, 경고와 함께
  `geometry_diagnostic` 으로 보고한다.
* **station 이 빠진 것도 gap 이다**: NaN 규칙이 보는 것은 "있는데 invalid" 뿐이므로, 행이
  지워지면 이웃이 붙어 사다리꼴이 구멍을 가로지른다. 시계열이 선언한 station 간격보다 넓은
  step 은 gap 으로 처리하고, `diff_sections` 의 "한쪽 epoch 에만 있는 station" 도 같다.
* **슬랩이 station 간격보다 넓으면 claim 불가**: 이웃 슬랩이 겹쳐 자기 형상이 없는 station 이
  이웃의 점으로 채워진다. 품질 임계값이 아니라 `A(s_i)` 가 `s_i` 에서의 측정이기 위한 조건이다.
* **격자가 부풀릴 수 없는 수치**: claim 경로는 surface 를 다시 읽으므로 점군에서
  `max_point_gap_m` (주장 구간 안에서 복원된 점이 없는 가장 긴 구간) 을 계산해 싣는다.
  `coverage_fraction` 은 station 이 구간을 덮는지를, 이것은 그 아래에 무엇이라도 있는지를 말한다.
* **각도 방향 보간도 보고**: `extract_sections` 는 빈 angle bin 을 `angle_bins//10` 까지 이웃에서
  보간하고 section 을 valid 로 둔다. 알고리즘 재설계는 범위 밖이므로 적분된 station 들의
  `interpolated_bin_fraction` 을 coverage 블록에 싣는다. 이 값은 `empty_bins` 에서 계산되므로
  claim 경로에서 `empty_bins`·`n_points` 도 재절단 결과와 대조한다 — 그러지 않으면 "벽의 몇
  %가 지어낸 값인가" 를 생산자가 선언하게 된다. `parameters.point_count` 도 같은 이유로
  surface 의 실제 점 개수와 대조한다.
* **`radii_m` 길이는 `angle_bins` 와 같아야 한다** (`SectionSeries` validator): 짧은 리스트는
  구조적으로 유효한 채 claim 경로의 `np.array` 에 도달해 numpy `ValueError` 로 exit 1 +
  traceback 을 냈다. contract 거부가 있어야 할 자리다.
* **holdout 에 연속 관측 station 이 2개 미만이면 `--diagnostic` 도 거부한다**: 그 구간에 대한
  partial volume 자체가 없기 때문이다. 거부 메시지가 `--no-holdout-only` 를 안내한다 — 이전에는
  없는 partial volume 을 약속하고 "nothing to integrate" 로 떨어졌다.
* **gap-safe 적분** (`eval/volume/coverage.py`): 연속된 관측 station 의 run 안에서만 적분한다.
  `10, 10, -, 10, 10` 은 20 m³ 이지 40 m³ 가 아니다. gap 의 체적은 추정하지도 보간하지도
  않으므로 coverage 가 불완전한 수치는 항상 **과소** 추정이고, 그것이 안전한 방향이다.
  서로 다른 holdout 구간 사이도 같은 이유로 잇지 않는다 (겹치거나 맞닿으면 union 후 각각 독립).
  관측 station 이 하나뿐인 run 은 길이 0 이라 적분에 기여하지 않으며, 그 station 은 관측됨으로
  세고 주변은 missing 으로 센다.
* **coverage 는 요청 구간 기준**: 시계열이 holdout 중간에서 끝나면 coverage 는 절반이지 "짧은
  갱도의 완전 coverage" 가 아니다. `VolumeReport.coverage` 에 `requested/integrated/missing
  _intervals_m · requested/covered_length_m · coverage_fraction · valid/missing_section_count ·
  missing_chainages_m` 이 실리고, `segments[]` 의 합이 `volume_m3` 와 정확히 같다.
  `DesignComparison` 도 같은 coverage 블록과 segment 별 over/underbreak 를 싣는다.
* **`integrate_sections` · `compare_to_design` · `diff_sections` 가 같은 helper 를 쓴다.**
  `diff_sections` 는 directive 가 명시한 두 함수 밖이지만, 같은 사다리꼴 버그를 그대로 두면 이
  PR 의 정의 자체가 저장소 안에서 거짓이 된다. 셋이 "어느 구간이 관측되었는가" 에 대해
  갈라지지 않는 것이 요점이다.
* **임의 임계값을 만들지 않는다**: 80 %/90 % 같은 coverage threshold 는 도입하지 않는다. claim
  은 "요청한 holdout 을 전부 적분할 수 있어야 한다" 로 두고, 실측 검증으로 허용 가능한 최소
  coverage 가 정해지면 그때 별도 결정으로 완화한다. 1e-9 m 의 epsilon 은 부동소수 표현 오차용
  이지 coverage 허용치가 아니다.
* **남아 있는 결정 — 최소 section 해상도**: coverage 는 station 격자에 대한 진술이고 격자는
  사용자가 고른다. `--interval-m 6 --start-m 20 --end-m 26` 처럼 holdout 양 끝에 맞춘 거친
  격자는, 1 m 격자라면 거부될 4 m 짜리 무관측 구간을 지나쳐 `volume_accuracy` 에 도달한다
  (`tests/test_section_volume.py::test_a_coarse_station_grid_reports_how_little_of_the_span_it_sampled`
  가 이 동작을 고정한다). 게이트로 막으려면 최대 section interval 이라는 숫자가 필요한데,
  그것이 바로 이 directive 가 금지한 종류의 임의 임계값이다. 그래서 막는 대신 드러낸다:
  `coverage.sampled_length_m` / `sampled_fraction` (적분 구간 중 슬랩이 실제로 들여다본 길이)
  과 `section_parameters` 가 report 에 실리고, CLI 가 claim 줄 바로 아래에 출력한다. 위 예시는
  `sampled 0.50 m of that (8.3%)` 로 보고된다. **최소 coverage 와 함께 실측 검증 뒤에 정할
  미결 결정으로 남긴다** (Phase 1 G2).
* **fail closed**: dataset id/hash 불일치 · 축 문자열/digest 불일치 · station 격자 불일치 ·
  parameters 와 series 불일치 · surface 가 record 와 달라짐 · claim 경로에서 surface 부재 ·
  재현되지 않는 면적/반경/valid 플래그 · surface 와 다른 `source.run_id` ·
  `kind` 가 요구하는 `source` 필드 누락 · 재유도되지 않는 surface `depth_source` ·
  claim 경로에서 depth/run 디렉터리 부재 · 슬랩이 station 간격보다 넓음 · 서로 다른 축의 두
  시계열 차분 (`eval change` 에서는 두 입력이 모두 `SectionRecord` 일 때만: 축 문자열·
  `reference_axis_sha256` 대조, bare series 가 섞이면 검사 없음) · bare series 로 claim 요청 ·
  `raw_cloud` 로 claim 요청 ·
  `external_unverified` 로 claim 요청 · holdout 미선언 · holdout coverage 불완전 ·
  중복 chainage · 연속 관측 station 2개 미만 · 축 범위 밖 station 요청 · 면적은 있는데 반경이
  없는 section · 잘못된 형태의 적분 구간.
* **알려진 한계**: claim 경로는 면적을 다시 계산하지만 diagnostic 경로는 하지 않고, surface 가
  사라진 record 도 하지 못한다 (그 경우 claim 자체가 거부된다). 재현 대조도 서명은 아니다:
  surface 점군 자체를 바꾸고 record 를 그에 맞춰 다시 만들면 전부 일관된다 —
  `DepthManifest` 와 같은 경계이고, 사고를 막는 경계이지 서명이 아니다. `eval change` 는
  dataset 을 받지 않으므로 dataset identity·frame·scale·누수를 대조하지 않는다. 확인하는 것은
  이것뿐이다 ([Phase 7 계약](PHASE7_CONTRACT.md) §8.3): 두 epoch label 이 다름 (같은 파일 두 번은
  받는다), `interval_m`·`thickness_m`·`angle_bins`·series `frame` 이 같음, 각 series 에 중복 station
  이나 같은 짝짓기 key 의 station 이 없음, 공통 station ≥ 2, 그리고 두 입력이 모두 `SectionRecord`
  일 때만 `reference_axis` 문자열과 `reference_axis_sha256` 이 같음 (`axis_checked=true`). 한쪽이라도
  bare series 이면 축 검사는 없고 (`axis_checked=false`, `reference_axis="unchecked"`) 어느 쪽 축도
  빌려 보고하지 않는다. 차분된 구간이 없으면 ΔV 는 0 이 아니라 null 이다. 나머지 epoch-pair 조건은
  claim 경로인 pair evaluator `minegs eval change-pair` (Phase 7 계약 §6) 의 몫이고, `eval change` 의 안내문이
  확인하지 않은 그 조건을 모두 나열한다. 그래서 결과가 영구히 `geometry_diagnostic` 이다.

구조적 검증만이다 (`tests/test_section_volume.py`). 실제 갱도에서 단면·체적이 정확하다는 주장은
하지 않는다.

**Gate**: G1 (합성 known geometry) + G2 (실제 holdout 형상 평가, 양방향 지표,
section/volume 리포트 일관성).

### Phase 2 — E57 End-to-End MVP

최초의 완전한 scientific workflow 를 실제 갱도에서 완성한다. **minegs v0.1 MVP milestone.**

E57 → 파노라마 → metric dataset → local gsplat → surface → TLS_GLOBAL → 형상 비교 →
단면 → 체적 → 리포트.

계약은 [PHASE2_CONTRACT.md](PHASE2_CONTRACT.md), 실행 절차는
[PHASE2_E57_G2.md](PHASE2_E57_G2.md) 가 담당한다.

**구현된 것** (`minegs/e2e/`, `minegs eval` 과 `minegs e2e`):

* **thin orchestration** — stage 순서·상태·artifact identity·시간만 책임진다. ingest/dataset/
  train/eval logic 을 복제하지 않고 기존 domain 함수를 그대로 호출한다. 그래서 orchestrated
  경로가 손으로 돌린 경로와 갈라질 자리가 없다.
* **fail-closed checkpoint** — stage 마다 입력 identity 를 **세상에서 다시 읽어** digest 하고,
  앞 stage 의 fingerprint 를 사슬로 엮는다. E57 교체·build config 변경·dataset hash 변경·run
  교체·surface 교체 중 하나라도 있으면 downstream 은 stale 이고, 조용한 재사용 대신 무엇이
  움직였는지 말하고 멈춘다. `--rebuild-from` 이 명시적 답이다.
* **paired TLS validation** (`minegs/eval/volume/paired.py`) — 복원과 held-out TLS 를 **같은
  section grid** 에서 station 단위로 pair 하고, 체적은 **common integration domain** 에서만
  비교한다. 결측을 가로지르는 사다리꼴은 없고, 새 사다리꼴 구현도 없다 (Phase 1C helper 재사용).
* **Phase 2 report** — `phase2_report.json` 이 source of truth, `phase2_report.md` 가 그 표현.
  report 는 집계만 한다. 다시 계산하지 않고, 못 채운 값은 **null + 이유**이며, maturity status
  를 올리지 않는다.
* **CLI** — `minegs e2e run | status | report`. report 재생성은 stage 를 하나도 실행하지 않는다.
  trainer/renderer 를 대체하는 flag 는 **없다**.

**Structural gate** (`tests/test_e2e_gate.py`): 테스트 시점에 쓴 **실제 E57 파일**에서
inventory·추출·camera convention 측정·dataset·golden gate·run 검증·depth manifest·surface
promotion·geometry·section record·paired validation·report 까지 실제 production 함수를 관통한다.
대체되는 것은 선언된 두 hardware seam — **trainer 와 renderer** — 뿐이고, 둘 다 대체 사실이
stage 와 report 양쪽에 기록된다. T1–T10 adversarial case 가 여기 붙어 있다.

**이것은 G2 가 아니다.** 합성 renderer 결과를 G2 라고 부르지 않는다.

**Gate (G2)**: 실제 갱도 한 구간에서 end-to-end 리포트 생성 — 갱도 연장, 스테이션 수,
이미지 수, 학습 설정, 재구성 소요시간, 형상 정확도 median/P95, completeness, 단면 면적 오차,
체적 오차, valid coverage. 여기에 실제 GPU gsplat training 과 **실제
`GsplatDepthRenderer.render` 최초 실행**, 사람의 육안 검토가 포함된다.

실제 G2 전까지의 표현:

> Phase 2 E57 end-to-end workflow is implemented and structurally tested.
> Real-data scientific validation remains NOT VALIDATED.
> Phase 2 G2 remains PENDING.

이 Phase 완료 전에는 cloud infrastructure 와 advanced backend 최적화를 우선하지 않는다.

### Phase 3 — Image / 360 Independent Reconstruction

TLS 초기 형상 없이 일반 영상·360 영상만으로 독립 재구성 경로를 만든다.

**범위**: ffmpeg 추출, 블러/중복 제거, 마스크, 360 ring crop, COLMAP rig,
global/incremental SfM, 희소 재구성, Sim3 초기 정합, SE3 ICP, 정합 진단,
metric dataset 계약으로 변환.

**Gate (G2)**: 독립 영상/360 재구성을 TLS reference 에 등록하고 정량 검증.
TLS-assisted GS 와 image-only GS 의 metric accuracy 비교가 가능해야 한다.

**계약**: [docs/PHASE3_CONTRACT.md](PHASE3_CONTRACT.md) — §1–§16 이 구현 전 freeze(reality
audit, SfM frame `SFM_INTERNAL` 결정, TLS registration/evaluation leakage 규칙, provenance
artifact, fail-closed 목록), §17 이 구현 기록이다. 분할은 3A/3B/3C 세 PR 대신 하나의 PR 안의
체크포인트 C1–C4 로 갔다(§17.1).

**현재 상태**: C0 reality audit 이 찾은 구멍은 모두 닫혔다. `minegs eval register` 의
`SE3 @ Sim3` 오류, 타깃 없을 때의 identity Sim3, RANSAC 전체 fallback 의 침묵, 미수렴 ICP,
`--mapper` 미검증, `sparse/0` 하드코딩, `write_mask` 호출자 없음, 360 영상용 crop 경로 없음,
image-only dataset 빌더 없음, SfM·정합 결과의 영속 증거 없음 — 각각 artifact 와 fail-closed 거부로
바뀌었고, 정합은 dataset materialization 한 지점에서 **실제로 적용된다**.

경로는 이렇게 이어진다.

```
video/360 → FrameSetRecord → SfmRecord(SFM_INTERNAL, arbitrary_scale)
          → RegistrationRecord(측정된 Sim(3), support 기록, claim 게이트)
          → image-only dataset(init 은 재구성 자신의 점, holdout 은 실제로 제외)
          → 기존 학습 → depth → surface → geometry / sections / volume
          → TLS-assisted 대비 공통 구간 비교
```

구조 게이트(`tests/test_phase3_gate.py`)는 합성 갱도 하나를 스캐너와 파노라마 양쪽으로 재구성하고
둘이 **함께 관측한 구간에서만** 비교한다. T1–T30 이 frame 경계·frame set·360·mask·SfM·registration
leakage·dataset·gate·비교의 거부를 고정한다.

**실행되지 않은 것**: 실제 COLMAP, 실제 GPU 학습, 실제 `GsplatDepthRenderer.render`, 실제 갱도
영상. 네 seam 모두 대체되고 `real_sfm_execution` / `frame_extraction_real` /
`real_gpu_execution` / `real_renderer_execution` 로 기록되며, 하나라도 거짓이면 비교 report 의
`real_execution` 이 거짓이다.

실제 G2 전까지의 표현:

> Phase 3 image/360 independent reconstruction path is implemented and structurally tested.
> Real-data scientific validation remains NOT VALIDATED.
> Phase 3 G2 remains PENDING.

### Phase 4 — Advanced GS / Heavy Profile

계약: [docs/PHASE4_CONTRACT.md](PHASE4_CONTRACT.md) (C0 reality audit + freeze, §14 구현 기록).

원래 이 Phase 는 Phase 2/3 에서 **실제로 관측된 failure mode** 를 근거로 하기로 했다. Phase 2/3
는 실제 GPU 에서 한 번도 돌지 않았으므로 관측된 failure mode 는 아직 없다. 그래서 Phase 4 는 최소
기술만 넣고 성능 이득을 주장하지 않는다 (2DGS/PGSR/normal supervision/RunPod/chunking 은 범위 밖).

| 항목 | 상태 |
|---|---|
| depth supervision 재설계 (`DepthSupervisionRecord`, `sfm_tracks` / `tls_projection`) | **implemented + structurally tested** |
| holdout leakage (점·ray (bend 에서도 표본 판정)·held-out 이미지·held-out track (검증기 재도출), 위치 불명 support fail-closed) | **implemented + structurally tested** (고의 오염 negative test, mutation check) |
| init ↔ depth 분리 (artifact 분리, init 파일 사칭 거부, 공유 출처를 `init_relation` 으로 측정·공개) | **implemented + structurally tested** — 두 source 모두 init 과 같은 측량에서 나오므로 **독립 정보는 아니다** |
| MineGS trainer adapter (upstream loop 그대로, depth 항 gradient 주입, MCMC metric 보정) | **implemented + structurally tested** — CI 에서 CPU torch 로 stand-in upstream 을 끝까지 실행 |
| heavy profile + ablation (`heavy-base`/`-appearance`/`-depth`) | **implemented + structurally runnable** (local runner) |
| appearance embedding | **implemented** (capability → `--app_opt`, cfg.yml 로 대조, init 색 clamp) |
| 요청 ↔ 실제 trainer config / adapter evidence 대조 | **implemented + structurally tested** |
| baseline ↔ advanced 비교 (`minegs eval compare-runs`) | **implemented + structurally tested** |
| real GPU heavy training | **NOT PERFORMED** |
| baseline vs heavy 실측 비교 | **NOT PERFORMED** |
| G3 | **PENDING** |

C0 감사가 드러낸 **Phase 0D 부터의 결함**도 여기서 고쳤다 (실제 GPU 실행이 없어 숨어 있었다):
고정된 pycolmap fork 는 MineGS 가 쓰던 COLMAP text 모델을 Python 3 에서 읽지 못한다 → staging 이
binary 모델을 함께 쓴다. `data_factor > 1` 은 `images_<factor>/` 가 필요하다 → staging 이 만든다.

C4 의 한 번의 적대적 검토 (8 개 진술, 계약 §14.5) 는 7 개를 반증했고, 지적은 모두 재현 후 고쳤다:
bend 에서 holdout 을 지나는 ray, 검증기의 track 규칙·source asset 미검증, init 파일의 깊이 증거 사칭,
검증 identity 의 TOCTOU, 렌더 크기 ≠ parser 크기, denormal weight 의 NaN 과 상대적일 뿐인 confidence,
docker 경로의 host trainer 경로, 다른 run 의 보고서로 "real" 이 되던 비교, geometry 키 오독, 자기
예측을 기준으로 쓰는 비교, 고정되지 않은 upstream trainer 가 real 로 보고될 수 있던 것.

계속 거부되는 것: upstream `depth_loss` (target 이 init 점 자체), `normalize_world_space=true`
(계약 §8 의 7 조건 미충족), `normal_loss` (v1.5.3 3DGS trainer 에 없음). (`--runner runpod` 는 Phase 6 에서 구현.)
알려진 미해결: depth renderer 가 학습 해상도가 아니라 full 해상도로 렌더한다 (Phase 1B 부터,
SHOULD_FIX deferred, 계약 §2.3-13).

**Gate (G3)**: 동일 dataset/protocol 에서 baseline 대비 정량적 개선.
"학습이 됐다" 만으로 Phase complete 로 하지 않는다.

### Phase 5 — Long Tunnel & Chunking

계약: [docs/PHASE5_CONTRACT.md](PHASE5_CONTRACT.md) (C0 reality audit + freeze, §12 구현 기록).

긴 갱도 dataset 하나를 중심선 chainage 를 따라 학습 단위로 나눈다. 나누는 것은 학습 단위뿐이고
dataset identity · `LOCAL_METRIC` frame · 전역 train/test/holdout split · depth leakage 계약 ·
evidence provenance · geometry/volume 평가는 하나 그대로다. XYZ 격자 청킹이 아니다.

| 항목 | 상태 |
|---|---|
| `ChunkPlanRecord` (versioned, dataset id/hash·centerline sha·정책·plan digest, dataset hash 밖의 별도 artifact) | **implemented + structurally tested** |
| core/support, 소유권 `[lo,hi)` · 마지막 `[lo,hi]`, overlap 이하의 짧은 나머지는 앞 core 에 병합 | **implemented + structurally tested** |
| plan verifier (gap·중복 소유·id·단조·support⊇core·policy·digest·dataset·centerline·재계획 일치) | **implemented + structurally tested** |
| capture group atomic 선택 (360 ring·video 를 쪼개지 않음, 전역 split 뒤 선택, test·holdout 제외 이미지 부활 없음) | **implemented + structurally tested** |
| chunk-aware staging (기존 `stage_dataset` 확장, 기존 `Support.locate` 로 init 선택, 전역 depth artifact 재사용) | **implemented + structurally tested** |
| chunk 학습 (`train run --chunk-plan --chunk`, `train chunks` 순차·첫 실패에서 정지), `RunRecord` 1.3 chunk binding | **implemented + structurally tested** (stand-in trainer, CPU torch stand-in upstream) |
| chunk run 의 depth 렌더·surface 를 plan 의 chunk view 로 한정 (`run_views`) | **implemented + structurally tested** |
| `ChunkRunSet` 합성 (섞인 artifact 거부, core-only stitching, coverage·누락 구간, holdout 평가, seam 수치) | **implemented + structurally tested** |
| real GPU chunked training | **NOT PERFORMED** |
| 실제 장거리 갱도 dataset | **NOT VALIDATED** |
| 최적 chunk 크기 | **NOT DETERMINED** (사용자가 `core_length`·`overlap` 을 정한다) |
| G3 | **PENDING** |

범위 밖 (Phase 5 non-goal): RunPod·분산·multi-GPU, Gaussian 병합 (overlap 평균·중복 제거·opacity
blending), chunk ICP, 자동 chunk 크기, VRAM scheduler, retry/resume, normalized world space, viewer/LOD.
seam 수치는 두 복원의 **일치도**이며 정확도가 아니다 (둘 다 틀리면서 일치할 수 있다) — pass 필드가 없다.

**Gate (G3)**: 실제 장거리 갱도에서 모든 chunk 완료, seam 불연속의 정량적 거동, 전역 TLS 대비 holdout
평가, 메모리/런타임 거동 문서화.

### Phase 6 — RunPod / Reproducible Compute

검증된 로컬 파이프라인을 cloud GPU 로 옮긴다. RunPod 는 연구 core 가 아니라 compute
infrastructure 이므로 로컬 scientific workflow 가 안정화된 뒤 구현한다.

**범위**: 동일 GPU 이미지 digest, dataset-only 업로드, network volume, pod-side staging,
checkpoint, **exit-code 기반 status**, artifact 동기화 복귀, provenance, GPU 타입 기록.
resume 은 Phase 6 범위가 아니다 — runner 와 무관하게 Phase 0D.3 이다 (§Phase 0D).

계약: [docs/PHASE6_CONTRACT.md](PHASE6_CONTRACT.md) (C0 audit + freeze, §13 구현 기록). Live runbook:
[docs/PHASE6_ACCEPTANCE.md](PHASE6_ACCEPTANCE.md).

| 항목 | 상태 |
|---|---|
| RunPod runner (`--runner runpod`, `train fetch` / `cancel`, `--dry-run`) | **implemented + structurally tested** |
| provider seam (`runpod>=1.12,<1.13`, create/get/terminate), 첫 GPU type 할당 실패 시 다음 type | **implemented** (fake provider 로 test) |
| dataset/sidecar sync (hash 가 덮는 파일 목록 그대로, content-addressed, raw 거부, `inputs.json` 마지막) | **implemented + structurally tested** |
| network-volume workflow (pod 가 volume 을 mount, 로컬은 rclone remote 또는 mount 경로) | **implemented + structurally tested** (temp volume, rclone stand-in) |
| pod 안 재검증 (dataset hash, bundle digest, chunk plan, depth artifact, GPU 1 개·arch, 빈 run dir) | **implemented + structurally tested** |
| exit-code 기반 job status (`status.json`, worker 재시작 시 재학습 없음) | **implemented + structurally tested** |
| artifact 왕복 검증 (output manifest, 임시 디렉터리로 pull → 전부 검증 → publish) | **implemented + structurally tested** |
| chunk·advanced profile (`train chunks --runner runpod`, heavy-depth + chunk + depth) | **implemented + structurally tested** (heavy 는 CPU torch stand-in) |
| 재현성 fingerprint / `eval compare-execution` | **implemented** — 허용범위 없음 |
| Live RunPod GPU execution | **NOT PERFORMED** |
| Local↔RunPod reproducibility | **NOT VALIDATED** |
| G3 | **PENDING** |

pod lifecycle (EXITED/TERMINATED/사라짐) 은 성공이 아니다. resume·multi-GPU·자동 retry·job queue 는
범위 밖이다.

**Gate (G3)**: Local ↔ RunPod 재현성. 동일 code SHA · docker digest · dataset hash · profile
조건에서 결과 차이가 허용범위 내인지 확인.

### Phase 7 — Multi-Epoch Change Detection

동일 갱도 구간의 반복 계측에서 실제 변화량을 추정한다.

**범위**: 원래 범위 줄 (epoch pair 계약, 동일 chainage 정렬, epoch 호환성 검사, surface 차분, 단면 차분, 체적 변화,
불확실성, 유의성 임계) 을 항목별로 나누고 상태를 적는다 (계약 §1, §13 #13). 항목의 상태어는 IMPLEMENTED (C1–C4 의
코드, 구조 테스트만), NOT IMPLEMENTED (non-goal 이거나 별도 계약), NOT DETERMINED (PO 결정 전) 셋이다. claim 과
실데이터 행은 성숙도 용어 (NOT GRANTABLE in Phase 7, NOT VALIDATED) 를 쓴다.

| 항목 | 상태 |
|---|---|
| epoch pair 계약: `ChangePairSpec`·`ChangeThresholds`·`ChangePairRecord`, write-once `DIR/change_pair.json` (`minegs eval change-pair SPEC --out DIR [--diagnostic]`), 다시 연 artifact 에서 판정과 측정값을 재도출하는 `check_change_record` (library 만, §13 #12) | **IMPLEMENTED**, structurally tested (G1) |
| 동일 chainage 정렬: 공통 `TLS_GLOBAL` 축 (`reference_axis_sha256` + 양쪽의 같은 공급 centerline 입력 digest), 같은 station 격자, range 경계는 공통 격자의 station | **IMPLEMENTED**, structurally tested (G1) |
| epoch 호환성 검사: `capture_epoch`·raw digest 서로소·날짜 순서, `tls_pose`↔`tls_pose`, 선언된 공통 datum + `init_points.ply` 측정 (`DatumCheck`, fit 없음), epoch 마다 `GEOMETRY_HOLDOUT`·`VOLUME_ACCURACY` 와 합친 holdout 구간 안의 slab containment, 방법 identity·runner·실제 실행 flag | **IMPLEMENTED**, structurally tested (G1) |
| 단면 차분: station ΔA. 진단용 bin 별 radial Δr ("radial about the axis, not wall-normal") 과 TLS reference change ("unbound reference") 는 claim 근거가 아니다 | **IMPLEMENTED**, structurally tested (G1) |
| 체적 변화: 선언 change range 의 ΔV (기존 `plan_integration`·`finite_runs`·`segmented_integral`), range 별 coverage, 차분 span 이 없는 range 의 ΔV 는 0 이 아니라 null | **IMPLEMENTED**, structurally tested (G1) |
| 불확실성 — 경험적 noise floor `stable_range_empirical_v1` (stability range 의 raw ΔA 와 그 요약. 정의할 수 없는 항은 `undefined_terms` 로 나열하고 0 으로 채우지 않는다) | **IMPLEMENTED**, structurally tested (G1) |
| 불확실성 — 전파 모델 | **NOT IMPLEMENTED** (non-goal, 계약 §1) |
| 유의성 임계 (규칙의 형태·k·최소 안정 station 수·다중 검정) | **NOT DETERMINED** (PO, 계약 §13 #2). `ChangeThresholds.significance` 가 null 이 아니면 거부하고, 유의성 gate 는 늘 undecidable 이다. Phase 7 에서 claim 불가 |
| frame gate 의 통계 집합·판정식·값 | **NOT DETERMINED** (PO, 계약 §13 #1). threshold 가 없으면 frame gate 는 undecidable 이다 |
| surface 차분 (C2C·M3C2·mesh·TSDF) | **NOT IMPLEMENTED** (non-goal, 별도 계약) |
| image·video·360 epoch, `sim3_to_tls`·`known_target` scale basis 의 pair | **NOT IMPLEMENTED** (non-goal) |
| B→A 정합의 fit·적용, control network | **NOT IMPLEMENTED** (non-goal) |
| chunk·stitched epoch | **NOT IMPLEMENTED** (chunk 에 묶인 run 은 `NotYetImplementedError`, excluded from Phase 7. 계약 §5.7, §13 #9) |
| `raw_cloud` (TLS-vs-TLS) change 를 claim 으로 쓰는 것 | **NOT IMPLEMENTED** (diagnostic 만, 계약 AD-8) |
| 3 개 이상 epoch, 변화율, e2e CHANGE stage | **NOT IMPLEMENTED** (non-goal) |
| `change_volume` claim | **NOT GRANTABLE in Phase 7** |
| 실제 반복 측량의 change | **NOT VALIDATED** |

**pair-level protocol**: 이 Phase 에서 `judge_change(manifest_a, manifest_b)` (또는 동등한
pair evaluator) 를 도입한다. 검증 항목 — 서로 다른 epoch ID, 호환 가능한 좌표 프레임,
호환 가능한 metric scale basis, 공통 reference axis, 겹치는 평가 chainage,
누수 없는 initialization/evaluation 구간. 구현은 동등한 pair evaluator 다 (계약 AD-2: `load_epoch` → 순수
`judge_change` → `check_change_record`). 검증 항목과 check 이름의 대응은 계약 §1 에 있다.

**현재 상태**: implemented and structurally tested (G1); thresholds NOT FROZEN; significance NOT DETERMINED;
change_volume NOT GRANTABLE in Phase 7; G2/G3 PENDING; NOT VALIDATED. single manifest 의 `judge()` 는
`Protocol.CHANGE` 도 `Claim.CHANGE_VOLUME` 도 절대 생성하지 않는다. `diff_sections` (`eval change`) 는 산술
결과이며 `geometry_diagnostic` 으로만 표시된다. claim 경로는 pair evaluator `minegs eval change-pair` 하나다.
유의성 gate 가 Phase 7 내내 undecidable 이므로 그 경로의 모든 pair 도 `geometry_diagnostic` 으로 끝난다.

**계약 (C0 freeze, 2026-12)**: [docs/PHASE7_CONTRACT.md](PHASE7_CONTRACT.md). 구현 기록 (C1–C4) 은 계약 §12 에 있다.
요지 — pair evaluator (`eval change-pair`, AD-2) 하나만 `change_volume` 을 낼 수 있다; TLS 빌더 epoch 쌍만
(`tls_pose`↔`tls_pose`, AD-5); epoch 는 hash 에 묶인 `capture_epoch` + raw digest 서로소로 구분 (AD-3);
frame 은 선언된 공통 datum + `init_points.ply` 측정 identity check, fit 없음 (AD-4); 공통 축은
`reference_axis_sha256` + 같은 공급 centerline 입력 (AD-6); epoch 마다 `GEOMETRY_HOLDOUT`·`VOLUME_ACCURACY` +
slab containment (AD-7); frame gate·유의성 규칙은 값이 없고 (PO 결정, 계약 §13) 그 전까지 모든 pair 는
`geometry_diagnostic`. surface 차분·image/360 epoch·chunk epoch·B→A 정합은 이 계약에서 제외 (별도 계약).
합성 known-change 복원은 둘로 나뉜다: pair evaluator 의 산술 복원은 §2 정의상 G1 이고, 재구성 경로를 거친 복원은
G2 다 (계약 §10).

**Gate (G1/G2/G3)**: 계약 §10 이 §2 의 정의대로 셋으로 나눈다. G1 은 합성 구조 검사이고 validation 이 아니다 (불변식 12).

* **G1** (CI, 합성): **implemented and structurally tested**. 계약 §9 의 negative test 전부, 순수 `judge_change`
  표 테스트, G1a·G1b·G1c, 생성기 회귀 (`StagingSpec.wall_changes`·`StagingResult.known_change`).
  * 합성 known-change 복원 (G1a, `raw_cloud` 산술 복원): staging 합성 TLS scan 에서 자른 `raw_cloud` section 위의
    range ΔV 가 n-각형 이산 truth 와 같다. pair evaluator 의 산술·결속 복원이고 `--diagnostic` 경로다.
  * G1b: 잘못 선언한 `explicit_transform` 은 B→A median·p90 을 키우고, 테스트 전용 threshold 의 frame gate 가 그
    선언을 거부한다.
  * G1c: e2e (stand-in trainer, 대체 renderer) surface pair 가 claim 사슬의 check 를 모두 거치고 claim 은
    거부된다. ΔV 는 복원 증거로 단언하지 않는다 (not G2, not recovery evidence).
* **G2** (사람, 실데이터): **PENDING**.
  * 합성 또는 실제 known-change 의 재구성 (GS surface) 경로 복원. 실제 GPU 학습이 필요하다.
  * 실제 반복 계측에서 변화 없는 구간의 안정성 확인. frame gate 와 유의성 규칙은 claim 이 아닌 calibration pair 에서
    frozen 한다.
  * 변화 구간에서 물리적으로 타당한 ΔV. 결과 전에 spec 을 등록하고 사람 타당성 기록을 남긴다.
  * 두 epoch 모두 digest 고정 image 로 실제 GPU·renderer 를 실행한다.
  * 시작 조건: 계약 §11 의 전제 (i) §13 #2 결정에 따른 계약 개정과 `ChangeThresholds.significance` 구현, (ii)
    e2e image-pin 의 실제 실행 확인 (`E2EConfig.runner_config` 는 코드로 들어왔지만 digest 고정 image 로 실제
    학습한 기록이 없다), 그리고 데이터 조건 (같은 구간의 반복 TLS 측량, claim 과 다른 calibration pair). runbook:
    [docs/PHASE7_ACCEPTANCE.md](PHASE7_ACCEPTANCE.md).
* **G3**: **PENDING**. multi-epoch benchmark (§2).

### Phase 8 — Viewer / Export / Web

연구 결과를 분석·공유 가능한 인터페이스로 만든다.

**현재 상태**: implemented and structurally tested (G1) — [docs/PHASE8_CONTRACT.md](PHASE8_CONTRACT.md) §12.
viewer 는 표시 전용이고 dataset 에 **바인딩된** 산출물만 하나의 `LOCAL_METRIC` 장면 (offset 0, loopback 127.0.0.1)
에 그린다. export 는 바인딩된 run 하나의 final model 을 `export/<export_id>/export.json` provenance 와 함께
내보낸다. external-tool compatibility NOT VERIFIED (H1 not performed), human review NOT PERFORMED, real data NOT
USED, NOT VALIDATED. 사람 기록은 [docs/PHASE8_ACCEPTANCE.md](PHASE8_ACCEPTANCE.md) 에 PR 로만 남는다.
H1 준비 (2026-12-13, 계약 §12.7): 손으로 만든 합성 sample 생성기 `scripts/phase8_h1_sample.py` 를 더하고, 기록
절차·viewer walk-through (usability only) 를 ACCEPTANCE 에 두었다. H1 은 수행되지 않았다 (도구 목록·reviewer 는 PO
미지정, 계약 §13 #6. 그 지정은 계약 §13 #6 개정과 ARCHITECTURE §14 기록으로 하고, H1 관찰은 그 뒤에 시작한다).

**범위**: Viser 뷰어 개선, TLS/GS/surface 토글 (mesh 는 mesh artifact 가 생길 때까지 없음), 단면 슬라이더,
chainage 스크러버, 히트맵 (검증된 surface 에서만), epoch 간 비교는 Phase 7 이후 (같은 dataset 의 run 은 별도
layer), `.ply`·`.splat`·`.spz` (v4 native) export + export.json, 외부 도구 호환은 H1 관찰 기록,
(선택) FastAPI.

FastAPI 는 실제 multi-user/remote 요구가 생길 때만 추가한다.

**Gate**: 연구자가 CLI 결과를 시각적으로 검토하고 export 할 수 있을 것.
Web application 자체를 core research gate 로 삼지 않는다. 계약 §9 가 이것을 셋으로 나눈다:
**G1** (CI, 합성, 구조) 은 "implemented + structurally tested" 만 준다. **H1** (사람, 실데이터 불필요) 은
외부 viewer 가 export 파일을 여는지 관찰해 `docs/PHASE8_ACCEPTANCE.md` 에 기록한다. **G2** (사람, 실데이터) 는
§2 의 G2 정의를 따른다.

## 4. PR 크기 및 개발 방식

Phase 하나 = 1~3 PR. 하나의 PR 에서 ingest · training · evaluation · cloud · UI 를
동시에 구현하지 않는다.

Phase 0B 예시:

| PR | 범위 |
|---|---|
| #2 | E57 inventory + scan/station contract (0B.1) |
| #4 | panorama 매핑 계약 (0B.2) + scan/image 추출 (0B.3) |
| 다음 | Phase 0B real-E57 closeout (실데이터 검증 수정만) |

실데이터 검증에서 나온 수정은 별도 closeout PR 로 둔다.

## 5. Architecture freeze

다음 invariant 는 임의로 변경하지 않는다 (상세: ARCHITECTURE.md §1, §3, §5, §9).

1. dataset contract 는 하나.
2. raw source 는 training runtime 에 직접 의존하지 않는다.
3. TLS_GLOBAL ↔ LOCAL_METRIC 은 metric-preserving transform.
4. LOCAL_METRIC 은 1 unit = 1 m.
5. backend internal transform 은 반드시 reversible.
6. 검증되지 않은 scientific claim 은 fail-closed.
7. evaluation leakage 는 manifest contract 에서 차단.
8. 가우시안 중심을 geometry surface 로 간주하지 않는다.
9. raw → dataset → run → eval → export provenance 를 유지한다.
10. cloud execution 이 local scientific result 를 바꾸지 않는다.
11. 실제 기능과 문서/상태 표현은 항상 일치한다.
12. 실데이터 Gate 를 통과하지 않은 Phase 는 implemented 와 validated 를 구분한다.

architecture 변경이 필요하면 구현 중 암묵적으로 바꾸지 말고 ARCHITECTURE.md §14
(결정 이력) 에 별도 decision 으로 기록한다.

## 6. 현재 fail-closed 목록

계약상 거부되는 경로와 근거. 각 항목은 회귀 테스트를 가진다.

| 요청 | 결과 | 근거 | 해제 시점 |
|---|---|---|---|
| `reconstruction` run 에 형상 정확도 요청 | `ProtocolViolation` (exit 3) | §5 성능 주장 불가 | 해당 없음 (설계) |
| single manifest 의 change claim | `judge` 가 부여 안 함, `require` 는 `ProtocolViolation` | change = 2 epochs | 해당 없음 (설계) — `change_volume` 은 pair evaluator (`eval change-pair`) 만 부여한다 (AD-1, AD-2) |
| upstream `depth_loss` (backend_args, 어떤 철자든) | `ContractError` (exit 2) | upstream depth target 은 init points3D 자체 (Phase 4 C0 Q6) | 해당 없음 (설계) — depth 는 `DepthSupervisionRecord` 로 |
| depth 요청 profile 에 `--depth-supervision` 없음 / 반대로 요청 없는 profile 에 줌 | `ContractError` (exit 2) | 증거 없는 depth run, 조용히 무시되는 supervision 금지 | 해당 없음 (설계) |
| holdout 안·holdout 을 지나는·위치 불명 depth 샘플, held-out 이미지 샘플, held-out view 를 포함한 SfM track 의 샘플, 변조된 artifact 또는 source asset | `ContractError` (exit 2) | 재도출 검증 (Phase 4 AD-3) | 해당 없음 (설계) |
| dataset 의 init 파일을 depth source 로 사용 | `ContractError` (exit 2) | init 이 깊이 증거를 사칭 (Phase 4 AD-1) | 해당 없음 (설계) |
| 카메라 크기와 다른 이미지 / `data_factor` 가 나누지 못하는 카메라 크기 | `ContractError` (exit 2) | upstream 이 모든 K 를 첫 이미지 비율로 rescale (Phase 4 AD-5) | 해당 없음 (설계) |
| 다른 run·dataset·surface 의 e2e 보고서, run 자신의 예측을 기준으로 한 비교 | `ContractError` (exit 2) | 비교 입력은 자기 run 에 묶여야 한다 (Phase 4 AD-12) | 해당 없음 (설계) |
| `normalize_world_space: true` | `ContractError` (exit 2) | upstream 은 변환을 저장하지 않고 출력을 되돌릴 수 없다 (Phase 4 계약 §8) | 7 조건 충족 시 |
| run 후 cfg.yml / adapter evidence 가 요청과 다름 | run **FAILED** | 요청한 실험이 아님 (Phase 4 AD-8) | 해당 없음 (설계) |
| `core_length ≤ 0`, `overlap < 0`, `overlap ≥ core_length` | `ContractError` (exit 2) | 정의되지 않는 chunk (Phase 5 §5.1) | 해당 없음 (설계) |
| gap·중복 소유·support ⊉ core·digest 불일치 plan, plan 생성 뒤 dataset·centerline 변경 | `ContractError` (exit 2) | plan verifier 가 재도출로 확인 (Phase 5 §5.2) | 해당 없음 (설계) |
| plan 없는 `--chunk`, `--chunk` 없는 `--chunk-plan`, plan 에 없는 chunk, legacy `manifest.chunks` 로 학습 | `ContractError` (exit 2) | chunk 는 검증된 plan 에서만 학습한다 (Phase 5 AD-1) | 해당 없음 (설계) |
| `dataset chunks --write` | `ContractError` (exit 2) | manifest 를 바꿔 dataset identity 가 바뀐다 | 해당 없음 (설계) |
| chunk 의 계획된 이미지보다 작은 `max_images` (capture group 을 이미지 단위로 솎게 됨) | `ContractError` (exit 2, run 디렉터리 생성 전) | capture group 은 atomic (Phase 5 §5.3, 리뷰 B1) | 해당 없음 (설계) — `max_images: null` 또는 더 작은 chunk |
| frame 이 `LOCAL_METRIC` 이 아닌 (`UNKNOWN` 포함) `init_points.ply` 로 chunk staging | `ContractError` (exit 2) | chunk init 은 위치(chainage)로 선택된다 (리뷰 B2) | 해당 없음 (설계) |
| depth profile chunk 인데 chunk 이미지에 depth 샘플 없음 | `ContractError` (exit 2, 학습 전) | 증거 없는 depth run 금지 | 해당 없음 (설계) |
| 다른 dataset·plan·profile·chunk binding 의 run, 중복·누락 chunk, FAILED chunk run, 비 metric run, 다른 grid·그 run 이 아닌 section·스캔이 아닌 reference 로 `eval chunk-set` | `ContractError` (exit 2) — 누락·FAILED 는 `--allow-incomplete` 일 때만 incomplete set 으로 보고 | 하나의 실험만 합성한다 (Phase 5 §7) | 해당 없음 (설계) |
| chunk binding 이 다른 두 run 의 `compare-runs` | `ContractError` (exit 2) | 갱도의 다른 부분을 비교하게 된다 | 해당 없음 (설계) |
| RunPod: digest 없는 image, network volume 없음, `gpu_count ≠ 1`, 잘못된 `volume_mount`·`sync.remote`, `RUNPOD_API_KEY` 없음, rclone 없음, 파일 profile | `ContractError` (exit 2), upload·pod 전 | 비용 전에 거부 (Phase 6 계약 §3, §7) | 해당 없음 (설계) |
| RunPod: raw 파일·project root·`raw/`, 다른 hash 를 주장하는 dataset 경로, 이미 있는 remote run id | `ContractError` (exit 2), pod 전 | raw 는 로컬에 남고 remote 는 write-once (§4, §5) | 해당 없음 (설계) |
| pod 의 dataset·sidecar·bundle 이 제출한 것과 다름, GPU 가 1 개가 아니거나 image arch 밖 | job FAILED (trainer 미실행) | pod 가 다시 도출한다 (§8) | 해당 없음 (설계) |
| final status 없이 pod 종료·소멸, status SUCCEEDED 인데 exit ≠ 0, run.json FAILED, manifest·파일 불일치, 다른 run 의 run.json, 로컬 run dir 의 남의 파일 | run FAILED, 아무것도 publish 안 함 | lifecycle 은 성공이 아니고 pull 은 검증 후에만 (§6, §9) | 해당 없음 (설계) |
| `backend_args` 에 하이픈/언더스코어 두 철자 | `ContractError` | tyro 는 둘 다 받으므로 거부를 우회할 수 있다 | 해당 없음 (설계) |
| TSDF / mesh 추출 | `NotYetImplementedError` | 미구현 | Phase 1 후속 |
| CUDA·gsplat 없이 `eval render-depth` | `NoGpuError` / `MissingDependencyError` (exit 4) | rasterizer 는 CUDA 전용이고 CPU fallback 은 없다 | 해당 없음 (설계) |
| `T_local_from_internal` 이 항등이 아닌 run 의 depth 렌더 | `ContractError` (exit 2) | backend 단위가 미터라고 보장할 수 없다 | 해당 없음 (설계) |
| 검증에 실패하는 depth manifest | `ContractError` (exit 2) | 강등이 아니라 거부 — 무언가 움직였다는 신호다 | 해당 없음 (설계) |
| `pose_opt`/`antialiased` run 의 depth 렌더 | `ContractError` (exit 2) | renderer 가 재현하지 않는 설정이다 — equivalence 미검증 재현은 증거가 아니다 | pose 복원·mode 재현을 실제로 검증한 뒤 |
| 왜곡 camera model 의 depth 렌더 | `ContractError` (exit 2) | pinhole 로 투영되어 모든 ray 가 조용히 틀어진다 | 해당 없음 (설계) |
| intrinsics 와 크기가 다른 image | `ContractError` (exit 2) | intrinsics 가 그 이미지를 기술하지 않는다 | 해당 없음 (설계) |
| pin 되지 않은 rasteriser 버전의 depth | `ContractError` (exit 2) | 릴리스 간 렌더 semantics 가 보장되지 않는다 | 해당 버전의 equivalence 를 측정한 뒤 |
| pin 되지 않은 trainer 버전으로 학습한 run 의 depth | `ContractError` (exit 2) | renderer 가 대응해 쓰이지 않은 parameterisation 의 weights 다 | 해당 버전의 equivalence 를 측정한 뒤 |
| blob 의 step 이 run 의 step 과 다른 checkpoint | `ContractError` (exit 2) | 그 경로의 파일이 run 이 기록한 checkpoint 가 아니다 | 해당 없음 (설계) |
| 2-D 가 아닌 depth `.npy` | `ContractError` (exit 2) | depth map 은 (H, W) 배열이다 | 해당 없음 (설계) |
| manifest 의 `file` 이 naming contract 와 다름 | `ContractError` (exit 2) | 검사한 파일과 역투영할 파일이 달라진다 | 해당 없음 (설계) |
| reasoned about 하지 않은 `backend_args` 키의 depth 렌더 | `ContractError` (exit 2) | trainer 에 그대로 전달되는 옵션이 투영/frustum 을 바꿀 수 있다 | 해당 항목이 neutral 임을 보인 뒤 |
| `--no-holdout-only` 에 `geometry_accuracy` | claim 을 `geometry_diagnostic` 으로 강등 + 경고 | 학습에 쓴 형상을 다시 재는 수치다 | 해당 없음 (설계) |
| holdout 구간에 점이 없는 reference/prediction | `ContractError` (exit 2) | 빈 cloud 에 대한 accuracy/completeness 는 수치가 아니라 입력 누락이다 | 해당 없음 (설계) |
| run 의 최종 checkpoint 가 아닌 manifest | `ContractError` (exit 2) | 다른 모델을 기술하면서 나머지 검사를 통과한다 | 해당 없음 (설계) |
| claim 을 담는 `eval geometry` 에 원시 PLY | `ContractError` (exit 2) | 가우시안 중심은 표면이 아니다 (§1A) | 해당 없음 (설계) |
| claim 을 담는 `eval volume` 에 bare `SectionSeries` JSON | `ContractError` (exit 2) | provenance 가 없어 대조할 것이 하나도 없다 | 해당 없음 (설계) |
| claim 을 담는 `eval volume` 에 `raw_cloud` section artifact | `ContractError` (exit 2) | 임의 점군은 어떤 복원에 대한 증거도 아니다 | 해당 없음 (설계) |
| claim 을 담는 `eval volume` 에 `external_unverified` 기반 section | `ContractError` (exit 2) | surface 의 depth 가 run 과 묶여 있지 않다 | 해당 없음 (설계) |
| holdout coverage 가 불완전한 `volume_accuracy` | `ContractError` (exit 2) | 적분하지 못한 구간의 체적은 측정된 것이 아니다 | 실측 검증으로 최소 coverage 가 정해지면 |
| dataset/축이 다른 section artifact | `ContractError` (exit 2) | chainage 는 다른 polyline 위에서 다른 뜻이다 (`--diagnostic` 도 면제 아님) | 해당 없음 (설계) |
| surface 에서 다시 잘랐을 때 재현되지 않는 면적/반경 | `ContractError` (exit 2) | 그 면적은 그 surface 에서 측정된 것이 아니다 | 해당 없음 (설계) |
| surface 와 다른 `source.run_id` 를 기록한 section artifact | `ContractError` (exit 2) | 다른 run 은 약한 증거가 아니라 다른 artifact 의 identity 다 (`--diagnostic` 도 면제 아님) | 해당 없음 (설계) |
| 재절단과 다른 `empty_bins`/`n_points`/`point_count` | `ContractError` (exit 2) | 보고되는 수치는 선언이 아니라 재유도의 결과여야 한다 | 해당 없음 (설계) |
| `angle_bins` 와 길이가 다른 `radii_m` | `ContractError` (exit 2) | numpy ValueError 가 아니라 계약 위반이다 | 해당 없음 (설계) |
| holdout 에 연속 관측 station 2개 미만 | `ContractError` (exit 2, `--diagnostic` 포함) | 그 구간에 대한 partial volume 이 존재하지 않는다 | 해당 없음 (설계) |
| `kind` 가 요구하는 필드를 null 로 비운 `SectionSource` | `ContractError` (exit 2) | 없는 필드에 대한 검사는 조용히 일어나지 않는다 | 해당 없음 (설계) |
| `--thickness-m` > `--interval-m` 로 자른 section 의 claim | `ContractError` (exit 2) | 겹친 슬랩은 자기 형상이 없는 station 을 이웃의 점으로 채운다 | 해당 없음 (설계) |
| `surface.json` 의 `depth_source` 만 고친 surface 의 claim | `ContractError` (exit 2) | 승격 판정은 읽는 것이 아니라 다시 유도하는 것이다 | 해당 없음 (설계) |
| `depth_source` 재유도 불가 surface 로 `eval geometry` claim | `ContractError` (exit 2) | 같은 결함이므로 같은 게이트 (Phase 1A 경로) | 해당 없음 (설계) |
| 서로 다른 reference axis 의 두 시계열 차분 (`eval change`: 두 입력이 모두 `SectionRecord` 일 때 record 끼리 축 문자열과 `reference_axis_sha256` 비교, dataset 대조 없음. bare series 가 섞이면 검사하지 않고 `axis_checked=false` — Phase 7 계약 §8.3) | `ContractError` (exit 2) | 다른 polyline 위의 chainage 를 빼면 좌표계 차이가 나온다 | 해당 없음 (설계) |
| `minegs eval change --out FILE` 의 파일 이름이 `change_pair.json` | `ContractError` (exit 2, 입력을 읽기 전), 아무것도 쓰거나 만들지 않음 | change-pair record 는 `eval change-pair` 만 한 번 쓴다. 진단 보고가 그 이름으로 record 를 덮어쓰지 않는다 (PO 결정 2026-12-13, Phase 7 계약 §12.2. 대소문자·Windows 가 버리는 끝의 점·공백·NTFS stream 표기를 무시하고 link 는 가리키는 이름도 보는 것은 구현의 해석, PO 확인; `tests/test_change_diagnostic.py`) | 해당 없음 (설계) |
| 시계열에서 아예 빠진 station | gap 으로 처리 (적분 경계) | 이웃이 붙어 사다리꼴이 구멍을 가로지른다 | 해당 없음 (설계) |
| claim 경로에서 source surface 부재 | `ContractError` (exit 2) | 검증할 수 없는 증거 위의 주장은 주장이 아니다 (`--diagnostic` 은 동작) | 해당 없음 (설계) |
| station 격자가 지금의 축에서 재유도되지 않는 section artifact | `ContractError` (exit 2) | 그 시계열은 이 축을 따라 잘린 것이 아니다 | 해당 없음 (설계) |
| record 를 만든 뒤 내용이 바뀐 source surface | `ContractError` (exit 2) | 디스크에 남아 있으면 믿지 않고 다시 검증한다 | 해당 없음 (설계) |
| 결측 구간을 가로지르는 체적 적분 | segment 별 적분 + missing interval 보고 | 결측 형상은 결측으로 보고한다, 사다리꼴로 대체하지 않는다 | 해당 없음 (설계) |
| `--no-holdout-only` 에 `volume_accuracy` | claim 을 `geometry_diagnostic` 으로 강등 + 경고 | 학습에 쓴 형상을 다시 재는 수치다 | 해당 없음 (설계) |
| claim 을 담는 `eval geometry` 에 `external_unverified` surface | `ContractError` (exit 2) | 외부 depth 는 기록된 run 과 묶여 있지 않다 | Phase 1B (`minegs_render`) |
| surface.json 과 내용이 다른 `point_file` | `ContractError` (exit 2) | record 는 surface 가 아니다 | 해당 없음 (설계) |
| camera 해상도와 다른 depth map | `ContractError` (exit 2) | intrinsics 불일치는 조용히 기하를 틀리게 한다 | 해당 없음 (설계) |
| 카메라 view 보다 적은 depth map 으로 surface 생성 | `ContractError` (exit 2) | 조용한 구멍은 미복원 형상과 구별되지 않는다 | 해당 없음 (설계) |
| 매핑 없는 `E57Embedded` 파노라마 | `ContractError` | station↔panorama 추론은 증거가 필요하다 | 해당 없음 (설계) |
| index/개수/파일명/유사도 기반 station↔image 매핑 | 매핑을 만들지 않음 — `unmapped` | 틀린 매핑은 학습·수렴까지 되고 결과만 무의미하다 | 해당 없음 (설계) |
| 하나의 GUID 를 두 scan 이 선언 | `ambiguous` (first match 아님) | 근거가 target 을 특정하지 못한다 | 해당 없음 (설계) |
| 사용자 매핑이 E57 자체 근거와 모순 | `conflict` (덮어쓰기 아님) | 어느 쪽이 틀렸는지 알 수 없다 | 해당 없음 (설계) |
| `vendor`/`generated_by` 없는 vendor manifest | `ContractError` | 손으로 쓴 파일이 confirmed 로 보고되면 안 된다 | 해당 없음 (설계) |
| 파일명 기반 `VendorExport` station 추론 | `ContractError` | 문서화되지 않은 관례는 조용히 깨진다 | 해당 없음 (설계) |
| pose 없는 scan 의 registered 추출 | `E57PoseUnusableError` | SOURCE 배치는 pose 를 요구한다 (`--raw` 로 unregistered 추출) | 해당 없음 (설계) |
| `unreadable`/`invalid` pose 의 추출 | `E57PoseUnusableError` | 깨진 pose 를 identity 로 대체하지 않는다 | 해당 없음 (설계) |
| 길이가 다른 point/attribute 컬럼 | `ContractError` | 한쪽을 잘라 맞추면 속성이 엉뚱한 점에 붙는다 | 해당 없음 (설계) |
| 선언한 코덱과 다른 image blob | `ContractError` / `skipped` | 내용으로 포맷을 추측하지 않는다 | 해당 없음 (설계) |
| 미지원 image representation (visual-reference, unknown) | `skipped_images` 에 이유 기록 | 다른 projection 으로 재해석하지 않는다 | 해당 없음 (설계) |
| 선언 없는 SOURCE → TLS_GLOBAL | build config 검증 실패 | identity 도 사용자의 선언이어야 한다 (0C §5) | 해당 없음 (설계) |
| 반사·scale·비강체 `T_tls_from_source` | `ContractError` | 거울 프레임은 모든 카메라의 좌우를 뒤집는다 | 해당 없음 (설계) |
| E57 pinhole intrinsic 누락 | `ContractError` | FOV/focal/principal point 를 추측하지 않는다 | 해당 없음 (설계) |
| image pose 없음/비단위 quaternion | `ContractError` | 파일명·index 는 orientation 근거가 아니다 | 해당 없음 (설계) |
| camera convention 미선언·미측정 | build config 검증 실패 | 추측한 축 규약으로 학습하면 수렴까지 하고 결과만 무의미하다 | 해당 없음 (설계) |
| calibration `ambiguous`/`inconsistent` | `ContractError` | 근거가 하나를 특정하지 못한다 | 해당 없음 (설계) |
| `unmapped/ambiguous/orphan/conflict` 이미지가 dataset 입력에 존재 | `ContractError` (드롭 아님) | 조용히 빠진 face 는 아무도 모른다 | 해당 없음 (설계) |
| centerline 없는 geometry holdout | build config 검증 실패 | scan 순서는 chainage 가 아니다 | 해당 없음 (설계) |
| cylindrical 을 spherical 로 | `ContractError` | 검증 없는 projection 재해석 금지 | 별도 설계 |
| `--raw` / `--no-hash` staging tree 로 dataset build | `ContractError` | 배치 불가 / provenance 불가 | 해당 없음 (설계) |
| init PLY 에 holdout point 잔존 | publish 거부 | manifest 필드가 아니라 실제 PLY 로 증명한다 | 해당 없음 (설계) |
| 추출 후 바뀐 scan/image 바이트 | `ContractError` (소비 시점 재해싱) | provenance 는 실제 소비한 바이트를 기술한다 | 해당 없음 (설계) |
| 서로 모순인 `pano_mapping.json` 과 carried mapping report | `ContractError` | 다른 이야기를 하는 두 artifact 는 합치지 않는다 | 해당 없음 (설계) |
| 다른 source 에서 측정한 calibration artifact | `ContractError` | 다른 survey 에 대한 증거다 | 해당 없음 (설계) |
| station 3 개 미만의 calibration | `insufficient` / `--stations < 3` 거부 | 한 station 의 규약은 규약이 아니다 | 해당 없음 (설계) |
| RGB 없는 scan 의 자동 calibration | `ContractError` | threshold 를 넘길 수 있는 색 없는 scoring 이 없다 | 명시적 규약 (사용자 책임) |
| centerline 끝을 넘는 holdout 구간 | `ContractError` | survey 에 없는 chainage 에 대한 주장을 연다 | 해당 없음 (설계) |
| provenance 와 다른 staging tree 로 golden-gate | `ContractError` | 같은 E57 ≠ 같은 입력 | 해당 없음 (설계) |
| golden-gate `structural_result=fail` | report/overlay 기록 후 exit 2 | 실패한 gate 가 성공처럼 끝나면 안 된다 | 해당 없음 (설계) |
| `--overwrite` 대상이 이 도구의 dataset 이 아니거나 외부 파일을 포함 | `ContractError` | 오타 난 경로가 데이터를 지울 수 없어야 한다 | 해당 없음 (설계) |
| 이미 추출 산출물이 있는 디렉토리 (`inventory.json` 하나라도) | `ContractError` (`--overwrite` 로 교체) | 두 실행이 섞이면 구분할 수 없다 | 해당 없음 (설계) |
| 추출기 산출물 아닌 파일이 있는 디렉토리 | `ContractError` (`--overwrite` 여도) | 오타 난 경로가 데이터를 지울 수 없어야 한다 | 해당 없음 (설계) |
| 대상 경로가 디렉토리가 아님 | `ContractError` | staging 은 자기 디렉토리를 요구한다 | 해당 없음 (설계) |
| payload 도중 실패한 추출 (`extract`) | 아무것도 publish 하지 않음 (임시 트리 삭제) | 부분 결과가 완성된 run 처럼 보인다 | 해당 없음 (설계) |
| publish 도중 중단된 추출 | 다음 실행이 백업을 복구하고 note 로 보고 | crash 를 조용한 데이터 손실로 바꾸지 않는다 | 해당 없음 (설계) |
| symlink 인 대상 디렉토리 | `ContractError` | rename 은 링크를 갈아치우지 대상을 바꾸지 않는다 | 해당 없음 (설계) |
| 같은 파일을 `--mapping` 과 `--vendor-manifest` 둘 다로 | `ContractError` | 자기 자신과 일치해 confirmed 가 되어버린다 | 해당 없음 (설계) |
| 실패한 `--overwrite` run | 이전 추출 그대로 보존 | 새 run 의 실패가 좋은 run 을 파괴하면 안 된다 | 해당 없음 (설계) |
| 남아 있는 임시 트리 안의 외부 파일 | `ContractError` | 이 도구가 쓰지 않은 것은 지우지 않는다 | 해당 없음 (설계) |
| E57 의 orphan association 을 사용자 매핑이 덮어씀 | `conflict` (scan_id 없음) | target 이 없다고 진술이 없는 것은 아니다 | 명시적 override 정책 (미설계) |
| 결과를 바꾸는 입력이 provenance 에 없음 | E57·매핑 파일·vendor manifest·외부 이미지 전부 hash | 재현할 수 없는 결과는 근거가 아니다 | 해당 없음 (설계) |
| gsplat 에 `--resume-from` | `ContractError` (upstream 근거 인용, run directory 생성 이전) | v1.5.3 은 학습을 이어붙일 수 없다 — §Phase 0D | Phase 0D.3 (보류) |
| resume=true 를 선언하는 backend 에 `--resume-from` | `NotYetImplementedError` (Phase 0D.3) | 완전한 training state 를 복원하는 checkpoint contract 가 아직 없다 | Phase 0D.3 (보류) |
| `backend_args` 로 들어온 `ckpt` (모든 철자) | `ContractError` | 학습이 아니라 evaluation pass 가 조용히 실행된다 | 해당 없음 (설계) |
| trainer exit 0 인데 checkpoint 없음 | `FAILED` + `failure_reason` | 아무것도 쓰지 않고 끝난 프로세스도 exit 0 이다 | 해당 없음 (설계) |
| trainer exit 0 인데 최종 PLY 없음 | `FAILED` + `failure_reason` | 위와 같다 | 해당 없음 (설계) |
| 출력 gaussian 좌표에 non-finite | `FAILED` | 학습이 발산했다 | 해당 없음 (설계) |
| `max_steps` 에 못 미친 step 에서 종료 | `FAILED` | 짧게 끝난 run 은 다른 실험이다 | 해당 없음 (설계) |
| trainer `cfg.yml` 이 `normalize_world_space: true` | `FAILED` | upstream 기본값이 true 다 — 출력이 metre 가 아니게 된다 | 해당 없음 (설계) |
| 출력 span 이 init span 대비 20배 밖 | `FAILED` | scale 이 바뀌었다는 정황 (보조 신호) | 해당 없음 (설계) |
| CUDA 없음 | `NoGpuError` (exit 4) | CPU 학습은 느린 GPU 학습이 아니라 다른 실험이다 | 해당 없음 (설계) |
| 이미 사용된 run directory | `ContractError` | 이전 run 의 artifact 를 이번 run 의 증거로 읽게 된다 | 해당 없음 (설계) |
| `runner.gpus` 가 GPU 를 2개 이상 노출 | `ContractError` | gsplat 이 device count 만 보고 distributed 로 가고, PLY 는 rank 로 구분되지 않아 서로 덮어쓴다 | multi-GPU 는 범위 밖 |
| container 안의 torch 가 CUDA 를 못 봄 | `ContractError` | 학습할 런타임이 GPU 를 못 보면 GPU baseline 이 아니다 | 해당 없음 (설계) |
| option name 이 될 수 없는 `backend_args` key (내부 공백) | `ContractError` | flag 로 넘길 수 없고, 출력된 command 에서는 인자 두 개로 읽힌다 | 해당 없음 (설계) |
| 읽을 수 없는/scan 없는 E57 | `E57*` (`ContractError`, exit 2) | 무엇이 문제인지 문장으로 보고 | 해당 없음 (설계) |
| GLUEMAP SfM | `NotYetImplementedError` | 의존성 무거움, 보류 | Phase 3 |
| `pgsr` / `2dgs` / `splatfacto` backend | `NotYetImplementedError` | 미구현 | 미정 (Phase 4 non-goal) |
| `inria` backend | `ContractError` | non-commercial 라이선스 | 해당 없음 |
| gsplat trainer 미탐지 | `ContractError` | wheel 에 trainer 없음 | 해당 없음 (docker 로 해결) |
| `raw/` push | `ContractError` | 원본은 로컬에만 (§1.4) | 해당 없음 (설계) |
| `scale.basis` 없는 metric claim | claim 거부 | §4 | 해당 없음 (설계) |
| viewer·export 에 SUCCEEDED 아님·다른 dataset·`LOCAL_METRIC` 아님·`run.json` 없음 run | `ContractError` (exit 2), viser 생성 전 | 바인딩 정의는 compare-runs 와 하나 (Phase 8 AD-3; `test_phase8_viewer.py::test_t1/t2/t3/t4`, `test_phase8_export.py::test_t1`) | 해당 없음 (설계) |
| run 의 final model 이 아닌 PLY (`outputs` 밖·`point_cloud/` 밖·symlink·`backend_out/`·frame comment 없음·개수 불일치) | `ContractError`/`FrameError` (exit 2) | 끝난 run 의 그 model 만 바인딩된다 (Phase 8 §5.1; `test_t5`, `test_t6`, `test_t7`) | 해당 없음 (설계) |
| 3DGS layout 밖의 PLY (property 누락·f_rest 수·비 float·ascii·big-endian·list·추가 element·알 수 없는 comment), non-finite 값, 영 quaternion | `ContractError` (exit 2), 아무것도 쓰지 않음 | base 는 `KeyError` (exit 1)·NaN byte (exit 0) 였다 (Phase 8 §5.4.1; `test_t8`, `test_t9`) | 해당 없음 (설계) |
| 기대값이 아닌 frame label (init·`--tls`·golden-gate sample), hop 뒤 5000 m 를 넘는 layer | `FrameError` (exit 2), layer 이름 | 표시 좌표도 frame 계약 안에 있다 (Phase 8 AD-4/5; `test_t10`, `test_t11`, `test_t12`) | 해당 없음 (설계) |
| 다른 dataset·다른 manifest·변조된 sample 의 golden-gate 디렉터리, `--tls` 와 동시 사용 | `ContractError` (exit 2) (실패한 gate 는 banner 와 함께 표시) | report 와 sample 이 이 dataset 에 묶인다 (Phase 8 §5.1; `test_t13`, `test_t14`) | 해당 없음 (설계) |
| bare `SectionSeries`·다른 dataset 의 record·record 아닌 JSON 을 `--sections` 로, `--tls` digest 와 다른 `raw_cloud` section | `ContractError` (exit 2) | Gaussian 중심 dump 는 section 근거가 아니다 (Phase 8 AD-7; `test_phase8_layers.py::test_t19`, `test_t22`) | 해당 없음 (설계) |
| 검증된 surface·`TLS_GLOBAL` TLS·scale 없는 히트맵, holdout 미선언의 기본 영역 | `ContractError` (exit 2) | 히트맵은 검증된 입력의 보기 시점 재계산일 뿐이다 (Phase 8 §5.3.2; `test_t24`) | 해당 없음 (설계) |
| 다른 plan 의 chunk run·같은 chunk 두 번·sha 가 null/다른 chunk set | `ContractError` (exit 2) | chunk 는 layer·파일 별도, 병합 없음 (Phase 8 AD-6; `test_t25`, `test_phase8_export.py::test_t44`) | 해당 없음 (설계) |
| export `--format` 없음·알 수 없음·중복, 대상 디렉터리 존재 | 사용 오류·`ContractError` (exit 2), 덮어쓰지 않음 | 기본 형식 없음, write-once (Phase 8 AD-10/12; `test_t32`, `test_t33`) | 해당 없음 (설계) |
| `.spz` 에 ±2048 m 밖 Gaussian, reference reader 비율 한계를 넘는 cloud, 잘못된 header·TOC·stream·꼬리 바이트 | `ContractError` (exit 2), 아무것도 쓰지 않음 | reference writer 는 조용히 wrap 한다 (Phase 8 §5.4.4; `test_t37`, `test_t38`, `test_t39`) | PO 결정 (§13 #4) |
| `.partial`·`export.json` 없는 디렉터리·sha/크기/decode 개수 불일치의 `verify-export` | `ContractError` (exit 2) | crash 가 남긴 것은 export 가 아니다 (Phase 8 §4.1; `test_t33`, `test_t34`) | 해당 없음 (설계) |
| zstandard 없이 `.spz` v4, viser 없이 `viz view` (serve) | `MissingDependencyError` (exit 4), 데이터 거부가 먼저 | 실제 extra 만 이름 붙인다 (Phase 8 §5.6; `test_t29`, `test_t40`) | `minegs[export]`·`minegs[viz]` 설치 |
| epoch pair (library `evaluate_change_pair`, CLI `minegs eval change-pair` — exit 은 `run_guarded` 대로 U·E 2, P 3, N 4): 형식이 틀린 spec·thresholds 파일 (모르는 키, 필수 필드 없음, `lo ≥ hi`, 닫힌 어휘 밖 값, change `range_id` 중복 (PO 결정 2026-12-12), 유한한 숫자가 아닌 range 경계 (bool·문자열·무한, PO 결정 2026-12-13), UTF-8 이 아닌 파일, frame gate 이름 `{}`·부분·오타, `significance` non-null) | `ContractError` (`spec_file`·`thresholds_file`, U: `diagnostic` 도 record 없음) | spec 은 결과 전에 선언한 입력이고 threshold 는 이름으로만 읽는다 (Phase 7 계약 §4.1, §4.2, §6 2 단계; `tests/test_change_pair_load.py`, `tests/test_change_pair_models.py`, `tests/test_change_pair_cli.py`) | 해당 없음 (설계) |
| epoch pair (library): `build_config.json` 없음·`config_hash` 불일치 (image-only·`generate` dataset 포함), 자기 dataset 에 대한 `check_section_record` 실패·bare series, surface 로 닿은 run 의 `check_run` 실패·surface 와 다른 run, e2e report 의 run·dataset hash·surface 중 null 이거나 다름 | `ContractError` (`build_config_verified`·`section_record`·`run_binding`·`e2e_report_binding`, U) | 선언과 artifact 는 평가 시점에 다시 결속한다 (§4.4, §6 3 단계) | 해당 없음 (설계) |
| epoch pair (library): `capture_epoch` 없음, 빈·같은 epoch id, 같은 dataset id·hash, 이름 붙은 공유 입력 둘 밖의 raw digest 공유 또는 빈 비교 집합, spec 기대 id 불일치, 역순 날짜 | `ContractError` (4 단계 U, 순서를 바꾸지 않는다) | label·hash 는 capture 가 다르다는 증거가 아니다 (§5.1, AD-3) | 해당 없음 (설계) |
| epoch pair (library): `tls`·`tls_pose` 밖·registration 있음·회전 있는 `T_tls_from_local`, 축 digest 다름·`CenterlineRef.frame ≠ TLS_GLOBAL`, 격자 불일치 (reference section 포함), station 이 아닌 range 경계·range 끼리 station 공유 (맞닿음 포함)·support 겹침, 같은 point·run·surface | `ContractError` (5–9 단계 U) | 같은 datum·축·격자·누수 없는 구간 위에서만 뺀다 (§5.2–§5.4; `tests/test_change_pair_record.py`) | 해당 없음 (설계) |
| epoch pair (library): 공급 centerline 입력 digest 가 양쪽에 같게 없음, section claim evidence 거부 (`raw_cloud`·surface 부재·재절단 불일치·재도출 불가 depth source), 선언 range 의 coverage 불완전 | `ContractError` (E). `diagnostic=True` 는 `geometry_diagnostic` record ("axis not common" 기록). coverage 는 선언 change range 전체에 차분 segment 가 하나라도 있을 때만 record, 차분 span 없는 range 의 ΔV 는 null | 검증된 surface 의 완전한 coverage 만 claim 측정량이다 (§5.3, §5.5, §6) | 해당 없음 (설계) |
| epoch pair (library): 날짜 순서 판정 불가, epoch 의 `judge()` 가 `geometry_holdout`·`volume_accuracy` 를 주지 않음, slab 이 그 epoch 의 합친 holdout 구간 밖, stability range 없음, frame gate (threshold 없음 = undecidable, support 없음·support 점 0 = refused), 유의성 gate (Phase 7 내내 undecidable), calibration pair 의 epoch (raw digest 주 키. digest 는 값으로 대조한다: 대소문자·앞뒤 공백은 표기다), 방법·runner 불일치, 실제 실행 flag 없음 | `ProtocolViolation` (P). `diagnostic=True` 는 `geometry_diagnostic` record ("evaluated over training chainage", "no frozen frame thresholds" 기록) | claim 미부여 (§5.1-6, §5.2, §5.4, §5.6, §5.8). 제품 경로의 유의성 verdict 는 늘 frozen 이 아니다 (AD-1) | frame gate 값의 PO freeze 와 유의성 규칙의 계약 개정 (§13 #1, #2) — Phase 7 안에서는 없음 |
| epoch pair (library): surface 로 닿은 run 이 chunk 에 묶임 (`chunk` 또는 legacy `chunk_id`) | `NotYetImplementedError` (§5.7 고정 문구). `diagnostic=True` 는 record | chunk epoch 는 Phase 7 non-goal (§5.7, §13 #9) | 해당 없음 (non-goal) |
| epoch pair (CLI `minegs eval change-pair SPEC --out DIR`): `DIR/change_pair.json` 이 이미 있음 (spec 을 읽기 전, 1 단계) 또는 평가 중에 같은 이름이 생김 | `ContractError` (`output_write_once`, U, exit 2. `--diagnostic` 도 덮어쓰지 않는다) | change record 는 한 번만 쓴다. `dump_json` 은 덮어쓰므로 이 파일에 쓰지 않는다 (Phase 7 계약 §6; `tests/test_change_pair_cli.py`) | 해당 없음 (설계) |
| epoch pair (CLI): `--out` 이 디렉터리가 될 수 없음 (파일·dangling link·파일 아래의 경로. 1 단계와 함께 spec 을 읽기 전), 쓰는 중의 OS 오류 (디렉터리를 만들 수 없음·권한·디스크) | `ContractError` (exit 2, check 이름 없음, record·임시 파일·그 실행이 만든 디렉터리 없음) | 거부는 traceback (exit 1) 이 아니다. 계약 §6 은 이 경우의 check 이름을 정하지 않으므로 새 이름을 만들지 않는다 (Phase 8 의 파일인 `--out-root` 선례; `tests/test_change_pair_cli.py`) | 해당 없음 (설계) |
| `check_change_record` (library): 다시 열 수 없는 artifact, 기록 뒤 재빌드·수정된 dataset (stale hash), 다시 연 artifact 와 다른 epoch 사실, 다시 계산한 값과 다른 측정값 (station ΔA·range ΔV·coverage·stability·`DatumCheck` 통계, verdict 가 바뀌든 아니든), 재도출되지 않는 gate·judgement·claim·notes. e2e report 는 내용으로만 다시 결속한다 (finalise 의 재작성은 통과) | `ContractError` | 결론은 다시 연 artifact 에서 재도출한다 (§4.3, §4.4; `tests/test_change_pair_record.py`) | 해당 없음 (설계) |
| 같은 `run_id` 두 번, 범위 밖 `--port`, 파일인 `--out-root`·`--describe` 부모, 경로 성분이 여럿인 `run_id`, 깨진 run.json·export.json·golden-gate report·PLY | `ContractError` (exit 2) | 거부는 traceback (exit 1) 이 아니다 (Phase 8 §12.2, §12.4; `test_review_*`) | 해당 없음 (설계) |
| 설치된 viser 가 1.1.x 아님 | `MissingDependencyError` (exit 4) | adapter 의 signature 는 1.1.1 에서 읽었다 (Phase 8 §12.2) | `minegs[viz]` 설치 |
| 시각용 작업 폴더·`visual/<id>/`·`visual.json`·시각용 모델 PLY (`SFM_INTERNAL`) 를 측정 경로의 명령에: `dataset from-sfm` (REGISTRATION·FRAMESET·SFM 자리), `eval geometry` (`--diagnostic` 포함)·`eval sections`·`eval volume`·`eval change`, `eval change-pair` spec 의 `dataset_dir`, `e2e run`·`status`·`report`, `dataset golden-gate`, manifest 나 `run.json` 을 읽는 그 밖의 명령 (`sync push` 포함), `dataset migrate` | exit 2, 입구마다 기존 문구 (`not a registration artifact`·`not a frame set artifact`·`not an SfM artifact`·`requires a surface artifact`·`not a surface artifact`·`cannot evaluate a cloud in frame SFM_INTERNAL`·`no manifest.json`·`not a section artifact`·`build_config_verified`·`not found`·`no workflow there`·`no run.json`·`validation error`). 출력을 쓰지 않고 작업 폴더는 바이트 그대로다 | 시각용 결과는 임의 축척 (`SFM_INTERNAL`) 이고 dataset 이 아니다. 시각용 작업 폴더에는 이 거부들이 기대는 이름 (`manifest.json`·`run.json`·`registration.json`·`surface.json`·`export.json`, JSON 의 `section_id` 키) 이 없다. 우회 option 없음 (Phase 9 AD-1·AD-3, §5.1 1·4; `tests/test_visual_separation.py::test_vt1_from_sfm_refuses_an_sfm_dir_or_a_visual_tree_as_registration`, `::test_vt1_from_sfm_refuses_a_visual_tree_as_frame_set`, `::test_vt2_the_visual_model_is_refused_by_its_frame`, `::test_vt2_diagnostic_paths_say_not_a_surface_artifact`, `::test_vt3_change_pair_refuses_a_visual_tree_as_an_epoch_dataset`, `::test_vt4_e2e_status_and_report_find_no_workflow`, `::test_vt8_a_visual_run_writes_none_of_the_names_the_refusals_rely_on`, `::test_vt9_manifest_readers_refuse_a_visual_tree`, `::test_vt9_run_readers_refuse_a_visual_tree`, `::test_vt10_dataset_migrate_refuses_visual_json_and_leaves_its_bytes`) | 해당 없음 (설계) |
| `dataset centerline-extract` 에 `SFM_INTERNAL` PLY (시각용 모델 포함) | `FrameError` (exit 2), `require_metric_frame` 문구, CSV 를 쓰지 않음. 그 밖의 frame 의 읽기는 그대로 | 임의 축척 점군에서 낸 길이에는 단위가 없다 (Phase 9 #15, §14 R9; `tests/test_visual_refusals.py::test_vt6_centerline_extract_refuses_the_visual_model`, `::test_vt6_any_cloud_labelled_sfm_internal_is_refused_by_its_frame`, `::test_r9_every_other_frame_is_read_as_before`) | 해당 없음 (설계) |
| frame comment 가 없고 3DGS property (`f_dc_0`·`opacity`·`scale_0`·`rot_0` 중 하나라도) 를 가진 PLY 를 raw PLY diagnostic 경로 (`eval geometry --diagnostic`·`eval sections`·`dataset centerline-extract`) 에 (comment 를 잃은 시각용 모델, upstream raw PLY, Phase 8 `.ply` export 포함) | `ContractError` (exit 2), `PLY has no frame comment` 와 property 이름, `assuming LOCAL_METRIC` note 없음, 출력·CSV 를 쓰지 않음. 3DGS property 가 없는 원시 PLY 는 그대로 (`eval` 은 `LOCAL_METRIC` 가정과 note, `centerline-extract` 는 `TLS_GLOBAL`) | 학습된 Gaussian 은 스캐너 점군이 아니다 (Phase 9 #14 (ii'), §5.1 2a, §14 R15·R16; `tests/test_visual_refusals.py::test_vt59_eval_geometry_diagnostic_refuses_a_gaussian_ply_without_a_frame_comment`, `::test_vt59_eval_sections_refuses_a_gaussian_ply_without_a_frame_comment`, `::test_vt59_a_scanner_cloud_without_a_frame_comment_is_still_assumed_local_metric`, `::test_vt60_centerline_extract_refuses_a_gaussian_ply_without_a_frame_comment`, `::test_vt60_a_scanner_cloud_without_a_frame_comment_is_still_read_as_tls_global`). 이 행은 §Phase 1A 의 Geometry gate 표 "원시 PLY" 행 (`--diagnostic` 열) 과 §Phase 1C 의 "raw PLY 워크플로는 깨지 않는다" 문장을 좁힌다 (Phase 9 §14 R17·R18). 그 두 문장은 고치지 않는다 | 해당 없음 (설계) |
| reference 자리 (`eval geometry --tls-ply`, `eval register --reference-ply`) 에 `SFM_INTERNAL` PLY, 또는 frame comment 가 없고 3DGS property 를 가진 PLY | `SFM_INTERNAL` 은 `FrameError` (exit 2, `require_metric_frame` 문구), 3DGS property 를 가진 `UNKNOWN` 은 `ContractError` (exit 2, `PLY has no frame comment` 와 property 이름). `eval geometry` 는 `--diagnostic` 에서 거부한다 (`--diagnostic` 이 없으면 기존 `not TLS_GLOBAL` 거부 그대로), `eval register` 는 언제나. 출력·`registration.json` 을 쓰지 않음. `TLS_GLOBAL`·`LOCAL_METRIC`·`SOURCE`·3DGS property 가 없는 `UNKNOWN` reference 의 판정은 그대로 | 비교 기준이 임의 축척이면 잔차 숫자에 단위가 없다 (Phase 9 O-18, §5.1 2b, §14 R20; `tests/test_visual_reference.py::test_vt62_eval_geometry_diagnostic_refuses_a_sfm_internal_reference`, `::test_vt62_eval_geometry_diagnostic_refuses_a_gaussian_reference_without_a_frame_comment`, `::test_vt62_without_diagnostic_the_refusal_is_the_base_one`, `::test_vt62_other_references_keep_their_reading`, `::test_vt63_eval_register_refuses_a_sfm_internal_reference`, `::test_vt63_eval_register_refuses_a_gaussian_reference_without_a_frame_comment`, `::test_vt63_other_references_keep_their_reading`) | 해당 없음 (설계) |
| `visual train`·`visual run` 의 입력·결속: frame set 과 SfM 의 `frameset_id`·`images_sha256` 불일치, `sparse/` 의 모델 디렉터리 둘 이상, 3D 점 0 개, camera model id 0–5 밖, `images_<f>/` 의 파일 집합이 record 와 다름, factor 가 카메라 크기를 나누지 못함, kind 의 허용 집합 밖 `--data-factor`, 이미 있는 대상 `visual/<id>/`, 다른 minegs 프로세스가 쥔 쓰기 잠금, 작업 폴더의 단계가 요청과 다르거나 손상됨, SOURCE 디렉터리와 WORKDIR 이 서로를 담음, 디렉터리 입력의 `--fps`, `--kind video` 영상 파일의 `--fps` (0.5 s 창 방식, Phase 10 P10-33), video360 밖의 `--nadir-el-deg`·`--camera theta`, `--camera theta` 없는 video360, THETA 입력이 2:1 이 아니거나 dual-fisheye·스티칭되지 않은 영상이라는 증거 | `ContractError` (exit 2), 결과를 쓰지 않음. 인자 거부는 WORKDIR·OUT_ROOT 를 만들기 전이다. 요청과 다르거나 손상된 단계 디렉터리는 지우지 않고 경로를 알린다 | Phase 9 §4.1, §5.3, §5.5, §6, §7, Phase 10 §13.6 의 P10-33 ⑨ (`tests/test_visual_train.py::test_vt12_an_sfm_of_another_image_set_is_refused`, `tests/test_visual_trainer_input.py::test_vt14_a_file_injected_into_the_downscaled_folder_is_refused`, `::test_vt17_a_second_model_directory_is_refused`, `::test_vt18_a_camera_model_outside_ids_zero_to_five_is_refused`, `tests/test_visual_train_failures.py::test_vt15_a_factor_that_does_not_divide_the_cameras_writes_nothing`, `::test_vt16_an_sfm_without_points_writes_nothing`, `::test_vt22_an_existing_target_is_refused_and_left_as_it_is`, `::test_vt61_a_data_factor_outside_the_kind_s_set_is_refused_before_anything`, `tests/test_visual_run.py::test_vt26_a_nadir_mask_is_refused_outside_video360`, `::test_the_camera_preset_is_for_video360_and_video360_needs_it`, `::test_vt27_a_damaged_stage_is_refused_named_and_kept`, `::test_vt27_a_request_with_another_input_or_setting_is_refused`, `::test_vt27_source_and_workdir_must_not_hold_each_other`, `::test_vt64_fps_on_a_kind_video_file_is_refused_before_workdir_exists`, `tests/test_visual_theta.py::test_vt25_a_ricoh_image_type_other_than_1_is_refused`, `::test_vt25_a_folder_whose_images_are_not_2_to_1_is_refused_before_anything_is_written`, `tests/test_visual_run_tools.py::test_vt51_a_run_is_refused_while_another_holds_workdir_and_cleans_up_after_it_dies`) | 해당 없음 (설계) |
| `visual train`·`visual run` 의 학습 단계: CUDA 없음 (trainer 를 주입하지 않은 library 호출, CLI 는 언제나), trainer exit ≠ 0, 최종 PLY 없음, 요청과 다른 `cfg.yml`, frame comment 없는 PLY 가 트리에 남음, `trainer/ply/` 를 지울 수 없음, `.partial` rename 실패 | CUDA 없음은 `NoGpuError` (exit 2), 아무것도 쓰지 않음. 나머지는 `ContractError` (exit 2): trainer log 를 `visual/<id>.failed.log` 로 남기고 `.partial` 을 지운다. rename 실패만 `.partial` 이 남고, 그것은 결과가 아니다 (`check_visual` 이 거부한다) | Phase 9 AD-9·AD-10, §4.2, §5.3 7·9 (`tests/test_visual_train_failures.py::test_vt23_visual_train_without_cuda_is_refused_and_writes_nothing`, `tests/test_visual_run_tools.py::test_vt23_the_command_without_cuda_is_refused_and_writes_nothing`, `tests/test_visual_train_failures.py::test_vt52_a_trainer_that_fails_leaves_a_failed_log_and_no_partial`, `::test_a_run_without_a_final_ply_is_refused`, `::test_a_stray_unlabelled_ply_anywhere_in_the_tree_is_refused`, `::test_trainer_ply_that_cannot_be_removed_writes_no_result`, `::test_a_failed_rename_leaves_the_partial_and_the_next_run_removes_it`, `::test_vt22_a_crash_before_visual_json_leaves_only_a_partial_no_reader_takes`, `tests/test_visual_train.py::test_vt24_a_cfg_yml_other_than_the_request_is_refused`, `::test_vt20_every_ply_of_the_run_reads_as_sfm_internal`) | 해당 없음 (설계) |
| `visual run` 의 도구: ffmpeg 가 0 이 아닌 값으로 끝남 / ffmpeg·COLMAP 이 PATH 에 없음 / COLMAP 4.0 미만, `global_mapper` 실패 | `ContractError` (exit 2, traceback 의 1 이 아님) / `MissingDependencyError` (exit 4) / `ContractError` (exit 2), incremental mapper 로 바꾸지 않음 | Phase 9 §5.4, §6 (`tests/test_visual_run_tools.py::test_vt31_ffmpeg_that_exits_non_zero_is_refused_with_2_not_1`, `::test_vt30_no_ffmpeg_on_path_is_a_missing_dependency`, `::test_vt30_no_colmap_on_path_is_a_missing_dependency`, `::test_vt30_colmap_3_9_1_is_refused_before_any_command`, `::test_vt30_a_colmap_without_global_mapper_fails_and_nothing_else_is_tried`) | 해당 없음 (설계) |
| site.yaml (`site validate`, 그리고 site.yaml 을 읽는 모든 Phase 10 명령): 접미사가 `.yaml`·`.yml` 이 아님, UTF-8 이 아님 (cp949), 같은 키 두 번·YAML merge key, 따옴표 없는 id (`07`·`no`), 범위 밖·0 을 앞에 붙인 id (`T587`·`T00`), 통제·검사·사진 목록의 겹침, 통제 < 5·검사 < 4, Windows 경로 (`D:\`·UNC·`~`·백슬래시), Phase 8·9 트리 안의 경로, sha256 이 맞지 않는 핀, 레코드 없는 Phase 10 디렉터리 핀, 있지만 읽을 수 없는 site.yaml·핀 (`OSError`), 핀으로 준 DatumRecord 와 다른 tag_spec·basis·결속된 datum 입력·측량 선언 (`axis_order`·`coordinate_kind`·k), 순위어나 대문자가 든 id, `combined`·`surfaces` 의 구조 위반, `k2_import`·`k2_registration` 핀 | `ContractError` (exit 2, 모든 실패 핀을 한 메시지에; site.yaml 의 자유 문장은 찍지 않음). 핀으로 준 DatumRecord 와 다른 분할은 `ProtocolViolation` (exit 3) | 분할·핀·경로는 계약 입력이다 (Phase 10 §6.1, AD-27, P10-5; `tests/test_phase10_site.py::test_duplicate_split_check_key_is_refused_by_name`, `::test_split_overlap_and_minimum_counts_name_the_ids`, `::test_windows_drive_path_is_refused_with_mnt_hint_and_output_is_cwd_independent`, `::test_reference_cloud_changed_after_pin_is_sha256_mismatch`, `::test_validate_split_differs_from_pinned_datum_is_exit_3`, `::test_validate_survey_declaration_differs_from_pinned_datum_is_exit_2`, `::test_validate_each_bound_datum_input_differs_from_pinned_datum_is_exit_2`, `::test_validate_picked_e57_side_differs_from_pinned_datum_is_exit_2`, `tests/test_phase10_exit_codes.py::test_an_unreadable_input_is_exit_2_never_a_traceback`) | 해당 없음 (설계). K2 핀은 M2 가 레코드를 정할 때 |
| `ingest tags detect`: tag36h11 밖 family (tagStandard41h12 포함), 편집된 이미지·stowaway 파일, 뒤집힌 검출 ≥ 1 이고 ≥ 정상 검출 (`mirrored_input`), Phase 9 작업 폴더·Phase 8 export 트리 안의 source, `e57_spherical`·0B staging source, 8 bit 가 아닌 이미지, 이미 있는 (빈 것 포함) 출력 | `ContractError` (exit 2, 출력 디렉터리 없음). OpenCV 가 없거나 4.11 밖이면 `MissingDependencyError` (exit 4, family 거부가 먼저) | 검출은 검증한 source 의 바이트에서만, 거울상 인쇄는 기록만 (Phase 10 §6.2, AD-16, P10-31; `tests/test_phase10_detect.py::test_t2_other_families_are_refused_with_the_p10_31_reading`, `::test_t4_a_mirrored_frameset_is_refused_with_no_record`, `::test_t11_edited_image_or_stowaway_file_is_exit_2`, `::test_t27_frameset_inside_a_phase9_workdir_is_refused`, `::test_t9_cv2_missing_or_out_of_range_is_exit_4`) | family 는 계약 개정 |
| `site tag-sheet`: id ≥ 587, 같은 id 두 번, 태그와 흰 여백 2 칸이 맞지 않는 `--page` (A4 는 검은 변 140 mm, A3 는 198 mm 까지), 0 이하이거나 유한하지 않은 변 | `ContractError` (exit 2, OpenCV 를 부르기 전). OpenCV 없음·4.11 밖은 exit 4 | 인쇄 원본의 번호와 여백 (Phase 10 P10-3, AC-3; `tests/test_phase10_tag_sheet.py::test_t12_tag_sheet_refuses_ids_0_600_duplicates_and_small_pages`, `::test_t7_168_mm_needs_a3`, `::test_t9_tag_sheet_without_cv2_is_exit_4`) | 해당 없음 (설계) |
| `ingest tags triangulate --sfm`: 레코드 없는 DET_DIR (미완료), 검출·frame set·SfM 의 frame set 이 다름, 0C dataset 의 검출, PINHOLE·SIMPLE_PINHOLE 밖 camera (SIMPLE_RADIAL 포함), 이미지 크기 ≠ camera 크기, 열거되지 않은 frame set kind (`combined` 포함), 360 전제 TH7–TH10 의 실패 (K 불일치, view 완전성, 파노라마 중심 퍼짐, 회전 불일치), Phase 9 작업 폴더 안의 SfM, 이미 있는 출력 | `ContractError` (exit 2). 360 은 TH7–TH10 의 잰 값 한 줄을 먼저 찍고 거부 메시지에 모든 값과 한계를 적음. OpenCV 없이도 exit 4 가 아님. 받은 태그가 0 이면 exit 0 과 `tags.json` 만 | 태그 좌표는 결속한 SfM 의 `SFM_INTERNAL` 이다 (Phase 10 §8.2, TH7–TH10, Q47, Q51; `tests/test_phase10_triangulate.py::test_detection_and_sfm_of_different_frame_sets_are_refused`, `::test_t22_distorted_camera_models_are_refused`, `::test_t23_image_size_differs_from_camera`, `::test_a_kind_not_enumerated_is_refused`, `tests/test_phase10_rig360.py::test_t126_one_message_carries_th7_to_th10`, `::test_t126_the_line_comes_before_a_detection_stage_refusal`) | `combined` 은 M3-b (P10-T143 규칙). `--e57-dataset` 은 아래 행 |
| `ingest tags triangulate --e57-dataset`: 0B staging 폴더, `e57_spherical` dataset, Phase 3 frame set, 검출한 뒤에 바뀐 dataset (`manifest.json`·`build_config.json`·이미지), 다른 source 의 검출, SOURCE 좌표가 4096 m 이상인 카메라 중심 (`pose_precision_unknown_at_magnitude`), 직교 오차가 큰 `source_frame` 회전 (`source_transform_not_rigid`), PINHOLE·SIMPLE_PINHOLE 밖 camera, 이미지 크기 ≠ camera 크기, 광선이나 예측 sigma 가 수가 아니게 되는 camera 값, `--sfm` 과 함께 주거나 둘 다 없음, 이미 있는 출력 | `ContractError` (exit 2, CSV 없음). OpenCV 없이도 exit 4 가 아님 | E57 쪽 태그의 frame 은 0C 선언에서만 `TLS_GLOBAL` 이 된다 (Phase 10 §8.2, AD-7, TH11; `tests/test_phase10_e57_cli.py::test_t24_t25_refused_pose_sources_are_exit_2_and_write_nothing`, `::test_exactly_one_pose_source`, `tests/test_phase10_e57_tagset.py::test_detections_of_another_source_are_refused`, `::test_images_changed_after_the_detections_are_refused`, `::test_a_rotation_typed_with_too_few_digits_is_refused_by_name`) | 4096 m 이상은 P10-28 (b) (0B 개정) |
| `site datum-check`: 빠진 datum 핀, 측량 CSV 의 결함 (머리·id·NaN·cp949·`tags.ids` 밖 태그), 대각 길이·중점 (TH13·TH14), 거울상 fit (`axis_order`), 단위·grid 축척 (`\|s − 1\| > 0.01`, k 가 0.99–1.01 밖), 통제 LOO ≥ 0.10 m, 배치 (TH15), centerline 밖 (TH19), E57 변 (TH12), `SFM_INTERNAL` 의 E57 쪽 `tags.json`, picked CSV 의 결속, E57 쪽에서 빠지거나 거부된 분할 태그, 있지만 읽을 수 없는 입력 (`OSError`), 이미 있는 출력 | `ContractError` (exit 2, 계산한 숫자를 모두 찍은 뒤, 레코드 없음). OpenCV 없이도 exit 4 가 아님 | datum 은 통제만으로 RANSAC 없이 맞추고 아무것도 조용히 빼지 않는다 (Phase 10 §6.9, TH12–TH19; `tests/test_phase10_datum.py::test_pilot_without_e57_pins_is_exit_2_naming_every_pin`, `::test_t40_neu_declared_enu_is_the_axis_message`, `::test_t42_one_control_moved_0_15_m_fails_loo_by_name`, `::test_t43_rejected_e57_control_tag_is_not_intersected_away`, `::test_t44_sfm_internal_tags_json_as_e57_side`, `::test_t46_layout_through_datum_check`, `tests/test_phase10_exit_codes.py::test_an_unreadable_input_is_exit_2_never_a_traceback`) | E57 쪽 핀은 `ingest tags triangulate --e57-dataset` 과 `site reference-cloud` 의 출력 |
| `site reference-cloud`: dataset 을 만든 것이 아닌 staging 폴더 (같은 E57 을 다시 extract 한 것 포함, `staging_not_of_dataset`), `--raw`·`--no-hash` 로 만든 staging, extract 뒤에 바뀐 scan, PLY 로 읽을 수 없거나 좌표가 유한하지 않은 scan, scan 하나를 두 번 적은 `extraction_manifest.json`, 점이 없는 staging, `source_transform_not_rigid`, 이미 있는 출력 | `ContractError` (exit 2, 출력 디렉터리 없음). pye57 없이도 exit 4 가 아님 (E57 을 읽지 않음) | reference 는 0C 선언과 그 dataset 의 0B scan 으로만 만든다 (Phase 10 §6.8, AD-32; `tests/test_phase10_refcloud.py::test_t51_a_staging_tree_of_another_dataset_is_refused`, `::test_a_raw_or_unhashed_tree_and_an_edited_scan_are_refused_for_what_they_are`, `::test_a_rotation_typed_with_too_few_digits_is_refused_by_name`) | 해당 없음 (설계) |
| `site register-check`: datum 의 통제 CSV 가 아닌 파일로 맞춘 정합, 통제 CSV 의 검사 태그, datum 과 다른 분할 / 기록된 변환이나 `scale` 이 다시 맞춘 fit 과 1e-9 m 넘게 다름, 다른 SfM 모델·reference cloud·basis·target 구간, ICP (`icp_support` 만 적힌 레코드도), RANSAC fallback, fit 이 쓴 통제 태그의 배치 (TH15) 와 반사, 빠진 핀, `matterport_e57`·`xgrids_k2` 센서, 이미 있는 출력 | 앞의 셋은 `ProtocolViolation` (exit 3), 나머지는 `ContractError` (exit 2, 계산한 숫자를 모두 찍은 뒤 어긋난 규칙을 한 메시지에). 레코드 없음. RANSAC 이 뺀 통제 태그는 거부가 아니라 목록 (P10-18 (b)) | 정합 레코드는 변환만 적으므로 fit 을 다시 만들어 본다 (Phase 10 AD-9, §6.10, §8.4; `tests/test_phase10_regcheck.py::test_t53_a_registration_fitted_to_another_control_csv_is_exit_3`, `::test_t53_a_check_tag_in_the_control_csv_is_exit_3`, `::test_t54_the_recorded_transform_is_compared_never_trusted`, `::test_t56_the_layout_of_the_support_alone_refuses_a_mirrored_model`, `::test_t59_icp_and_the_ransac_fallback_are_refused`, `::test_t60_the_reference_and_the_model_are_bound_unconditionally`, `tests/test_phase10_m1b_g1.py::test_g1_m1b_mirror`) | 렌즈 보정에 따른 거부 (P10-37 ⑯) 는 M1b 와 P10-37 의 단계 PR 가운데 나중 것 |
| `eval register` 의 `--targets`·`--targets-tls` CSV 의 `frame` 열이 역할과 다름 (`--targets` 는 `SFM_INTERNAL`, `--targets-tls` 는 `TLS_GLOBAL`), 빈 칸·섞인 frame·`Frame` 처럼 다르게 쓴 열 이름 | `ContractError` (exit 2, registration 출력 없음). `frame` 열이 없는 네 열 CSV 는 그대로 | SfM 쪽 태그 좌표를 TLS 쪽으로 넣는 길을 막는다 (Phase 10 P10-19, Phase 3 §17.12; `tests/test_phase10_register_frame.py::test_t52_sfm_targets_given_as_tls_targets_is_exit_2`, `::test_frame_column_must_match_on_every_row`, `::test_four_column_csvs_behave_as_before`) | 해당 없음 (설계) |
| Phase 10 의 모든 쓰기 명령 (`--out-root`): 이미 있는 (빈 것·레코드 없는 것 포함) `<prefix>_<id>/`, 읽은 뒤 낼 때까지 바뀐 입력, 레코드 없는 디렉터리를 입력으로 | `ContractError` (exit 2). 남은 디렉터리는 이름을 짚고 지우지 않음. `--overwrite`·`--no-hash`·`--diagnostic`·임계값 옵션은 없다 | 출력은 한 번만 쓰고 레코드는 마지막이다 (Phase 10 AD-14, §8.1; `tests/test_phase10_infra.py::test_an_existing_output_directory_is_refused_before_anything_and_kept`, `::test_publish_set_killed_child_leaves_an_incomplete_dir_that_is_named_not_deleted`, `::test_publish_set_refuses_an_input_changed_before_publish`, `tests/test_phase10_site.py::test_no_overwrite_no_hash_diagnostic_or_threshold_option`) | 해당 없음 (설계) |
| Phase 10 M1a·M1b 명령의 negative 경로가 exit 1 이나 traceback 으로 끝남 | 없어야 한다 (테스트가 막음) | 사용자 입력의 KeyError·ValueError 와 있지만 읽을 수 없는 입력의 `OSError` 는 버그다 (Phase 10 §7.2, P10-T124; `tests/test_phase10_exit_codes.py::test_every_m1a_negative_path_has_its_exit_code`, `::test_damaged_inputs_never_exit_1`, `::test_an_unreadable_input_is_exit_2_never_a_traceback`, `tests/test_phase10_m1b_exit_codes.py::test_every_m1b_negative_path_has_its_exit_code`) | 해당 없음 (설계) |
