# Phase 7 — Multi-Epoch Change Detection 계약 (freeze)

구현 **전에** 고정한다. 이 문서는 계약만 고정한다. 코드는 이 문서 뒤의 단계 (§12 C1–C4) 에서 쓴다. 계약이
비어 있던 곳은 §12 구현 기록에 남긴다. 범위·gate 는 [ROADMAP.md](ROADMAP.md) §Phase 7
(`docs/ROADMAP.md:907-923`), 불변식은 [ARCHITECTURE.md](ARCHITECTURE.md) 와 ROADMAP §5 의 12 개
(`docs/ROADMAP.md:952-970`).

줄 번호는 모두 base 기준이다. `minegs/` 아래 코드는 패키지 기준 경로 (`eval/protocol.py:41`), 그 밖은 repo
root 기준 (`tests/…`, `docs/…`, `README.md`). `docs/`·`README.md`·`minegs/`·`tests/` 인용은 모두 base
(d0792f02) 를 가리키므로 `git show d0792f02:<path>` 로 확인한다. branch HEAD 에서는 C0 commit 의 문서 수정 (§8.4)
과 그 뒤 commit 의 코드·테스트 수정 때문에 줄 번호와 문구가 다를 수 있다. "probe" 는
base 에서 repo 를 바꾸지 않고 repo 밖 임시 디렉터리에서 실행한 확인이다.

## 0. 시작 기록 (2026-12-08)

| 항목 | 값 |
|---|---|
| base | `main @ d0792f02c35a034822f0966216b61a5e26d91dd9` (PR #18 merge) |
| branch | `claude/underground-3dgs-project-lfy3au` |
| 테스트 수 (base) | 1009 collected (1008 passed, 1 skipped — live RunPod), CPU torch 포함 |
| change 토큰 | `Protocol.CHANGE`·`Claim.CHANGE_VOLUME` 은 있고 만드는 코드는 없다 (`eval/protocol.py:34,41,150-160,178-186`) |
| change 코드 | `diff_sections` + `minegs eval change`: dataset 을 받지 않고 결과는 `geometry_diagnostic` (`eval/change/change.py:20-83`, `cli/eval_cmd.py:582-625`) |
| `ChangeReport` | plain `BaseModel`, schema_version·provenance 없음, `claim: str` (`eval/change/change.py:20-39`) |
| `CaptureEpoch` | manifest 의 선택 필드, validator 없음 (`core/manifest.py:128-130,223`) |
| schema | `Manifest` 1.0, `RunRecord` 1.4 (`train/runner/base.py:167`), `SectionRecord` 1.0 (`eval/sections/models.py:141`) |
| 불확실성·유의성 코드 | 없음 (grep `uncertaint\|significan\|bootstrap` → `train/supervision/depth.py:543` 뿐, change 와 무관) |

시작 성숙도 (이 문서가 바꾸지 않는다): Phase 6 implementation COMPLETE · structural validation PASS · Live
RunPod execution NOT PERFORMED · Local↔RunPod reproducibility NOT VALIDATED · Phase 6 G3 PENDING · Phase 5 G3
PENDING · Phase 4 G3 PENDING · Phase 3 G2 PENDING (`docs/PHASE6_CONTRACT.md:350-368`).

## 1. 목적과 non-goals

**목적.** 같은 갱도 구간을 다시 TLS 로 측량한 두 epoch 사이의 체적 변화 ΔV = V_B − V_A 를, 각 epoch 의
누수 없는 (holdout) 재구성 surface 에서 하나의 공통 `TLS_GLOBAL` 축과 같은 station 격자 위로 잰다. Phase 7
이 여는 claim 은 기존 토큰 `Claim.CHANGE_VOLUME` (`eval/protocol.py:41`) 하나다. 그것을 만드는 곳은 새 pair
evaluator 하나이고, 단일 manifest 의 `judge()` 는 지금처럼 change 를 만들지 않는다.

`change_volume` 이 주장하는 것은 다음 넷이 **모두** 성립한다는 것이다. 미리 선언한 change range 마다:
1. ΔV 는 두 epoch 각각의 검증된 holdout surface 에서 같은 축·같은 격자로 측정되었다.
2. 운영자가 선언한 공통 datum 이 측정 (§5.2) 으로 frozen frame gate 를 통과했다.
3. 선언된 안정 구간의 noise floor 에 대해 frozen 유의성 규칙 (§5.6) 으로 판정되었다.
4. 두 epoch 의 계산 방법이 같고 실제로 실행되었다 (§5.8).

ARCHITECTURE 는 change 를 "차분 체적 가설 검증" 으로 정의한다 (`docs/ARCHITECTURE.md:383`). 3 의 유의성
규칙은 Phase 7 에서 정하지 않고 `ChangeThresholds.significance` 는 null 로 예약되어 있으므로 (§4.2, §5.6) 유의성
gate 는 Phase 7 동안 frozen 될 수 없다. 그래서 Phase 7 동안 모든 pair 는 `geometry_diagnostic` 이다. frame gate
값만 주어져도 이것은 바뀌지 않는다.

**non-goals.** 아래 항목은 별도 계약이나 ARCHITECTURE §14 결정 없이는 열지 않는다 (§13).

* image·video·360 epoch. image-only 빌더에는 `capture_epoch` 가 없다 (`dataset/from_sfm.py:75-102`).
* `sim3_to_tls`·`known_target` scale basis 의 pair.
* B→A 정합의 fit·적용, control network, 측지 datum, E57 `coordinateMetadata` 승격.
* 3D surface 차분 (C2C·M3C2), mesh·TSDF (`eval/surface/tsdf.py:13-19`).
* TLS-vs-TLS (`raw_cloud`) change 를 claim 으로 쓰는 것.
* chunk·stitched epoch.
* 불확실성 전파 모델과 모든 threshold 값.
* 물리적 타당성·clutter 의 자동 판정.
* 3 개 이상 epoch, 변화율 (rate).
* `Manifest`·`DATASET_HASH_PATTERNS`·`SfmDatasetConfig`·`CaptureEpochConfig` 의 schema·validator 변경.
* e2e CHANGE stage. e2e TRAIN 의 image-pin 결함 (`e2e/stages.py:430`) 수정은 pair evaluator 의 범위가 아니다
  (§5.8).
* Phase 8 시각화.
* `NoGpuError` exit code 문서 불일치. ROADMAP 은 exit 4 로 적고 (`docs/ROADMAP.md:1003,1095`) 코드는 exit
  2 다 (`core/errors.py:41`, `cli/_common.py:53-55`). Phase 7 의 표에 이것을 옮겨 적지 않는다.

ROADMAP 범위 줄 (`docs/ROADMAP.md:911-912`) 은 C4 에서 항목별로 나눈다. epoch pair 계약·동일 chainage 정렬·
epoch 호환성 검사·단면 차분·체적 변화는 implemented and structurally tested (G1) 로 표시한다. "불확실성" 은 경험적
noise floor (`stable_range_empirical_v1`, §5.6) 만 IMPLEMENTED 이고 전파 모델은 NOT IMPLEMENTED 로, "유의성 임계"
는 NOT DETERMINED (PO, §13 #2; Phase 7 에서 claim 불가) 로 표시한다. surface 차분·image epoch·정합·chunk epoch 는
NOT IMPLEMENTED 로 표시한다.

pair-level 검증 항목 (`docs/ROADMAP.md:914-917`) 과 check (§6·§7) 의 대응:
* 서로 다른 epoch ID → `epoch_ids_distinct` (label 검사), capture 구분의 필요조건은 `raw_assets_disjoint` (AD-3).
* 호환 가능한 좌표 프레임 → `build_config_verified`·`source_admissible`·`frame_gate` (AD-4).
* 호환 가능한 metric scale basis → `source_admissible` 의 scale 호환 표 (AD-5).
* 공통 reference axis → `section_record` (3 단계 `check_section_record` 의 축 sha 대조)·`axis_common`·
  `axis_input_witness`·`grid_identical` (AD-6).
* 겹치는 평가 chainage → `spec_ranges` (경계가 공통 격자 station 이고 축 안) + `slab_containment` (모든 range
  station 의 slab 이 각 epoch 의 holdout 구간 하나 안) + `coverage_complete` (두 epoch 모두 선언 range 를 완전히 덮음).
* 누수 없는 initialization/evaluation 구간 → `epoch_protocol`·`slab_containment`·`spec_ranges` (support 서로소)
  (AD-7).

## 2. C0 reality audit (증거 표)

5 개 영역 (identity·frame, axis·section, change·protocol, measure·uncertainty, workflow·provenance) 을 독립
감사했고, 각 답은 별도 verifier 가 다시 확인했다. 반박된 진술은 버렸고 정정된 것은 정정본을 쓴다.

| Q | 실제 코드 경로 | 발견 | 결정 |
|---|---|---|---|
| Q1 epoch 표현 | `core/manifest.py:128-130,223`; `dataset/build_config.py:198-200,219,269`; `dataset/materialize.py:769-771`; `dataset/from_sfm.py:75-102`; `core/synthetic.py:265`; `cli/eval_cmd.py:586-587`; `eval/change/change.py:29,57` | `CaptureEpoch{id: str, date: str\|None}` 는 선택이고 validator 가 없다. probe: `CaptureEpoch(id='', date='not-a-date')` 와 `CaptureEpochConfig(id='', date='yesterday')` 가 둘 다 생성된다. epoch 를 설정하는 것은 TLS 빌더 (`dataset/materialize.py:769-771`) 와 합성 생성기 (`core/synthetic.py:265`, date 포함) 뿐이고, image-only config 에는 그 필드가 없다 (extra=forbid, `core/config.py:82`). `manifest.json` 안에 있으므로 dataset hash 안이다 (`train/runner/base.py:34`). `eval change` 의 epoch 는 CLI 문자열 (기본 ep1/ep2) 이고 ΔV 부호는 인자 순서를 따른다. TLS example config 와 build-config fixture 는 date 없이 `{"id": "ep1"}` 이다 (`dataset/build_config.py:269`, `tests/conftest.py:102`, `tests/test_e2e_gate.py:60`, `tests/test_phase3_gate.py:272`). session `synthetic` fixture (`tests/conftest.py:31-34`, `generate`) 의 epoch 에는 date 가 있다. `configs/dataset/*.yaml` 의 `capture_epoch` 는 읽는 코드가 없다: `configs/README.md:8-10` 이 이름 붙인 `E57IngestConfig`·`VideoIngestConfig` 는 minegs 에 없다 | epoch identity 는 manifest 의 `capture_epoch` 만 쓴다 (AD-3). schema·validator 는 바꾸지 않고 pair 단계에서 검증한다. date 없는 epoch 는 pair 에서 claim 할 수 없다 |
| Q2 dataset identity | `core/manifest.py:215`; `train/runner/base.py:33-44`; `core/provenance.py:68-75`; `dataset/materialize.py:701-704,726,734,761-767,832-868` | `dataset_id` 는 운영자가 정한 문자열이다. `dataset_hash` = `sha256_tree(DATASET_HASH_PATTERNS)` 이고 소비자가 매번 다시 계산한다. `build_config.json` 은 hash 밖이고, 그 `config` 부분 (source_frame 선언 포함) 만 `provenance.config_hash` (`dataset/materialize.py:726`) 로 묶인다. `frames`·`stations`·`split`·`initialization`·`outputs` 등 나머지 키는 어디에도 묶이지 않는다 (probe: 빌드한 dataset 에서 `config_hash(build_config["config"]) == provenance.config_hash`). config_hash 를 재도출하는 코드는 없다 (`dataset/golden_gate.py:300` 은 보고만 한다). manifest provenance 에 `git_commit` (dirty 표시 포함, `core/provenance.py:97-117`)·`tool_versions` 와 source 의 경로 문자열 (`dataset/staging_input.py:292`, `dataset/materialize.py:864,867`. staging artifact·config 파일은 호출자가 준 경로 그대로이고, 공급 centerline 만 config 디렉터리 기준 절대 경로다: `dataset/build_config.py:231-251`) 이 들어 있어, 같은 raw 라도 다른 commit·tool 버전·경로·config 로 다시 빌드하면 hash 가 바뀐다 (같은 commit·경로·config 로 다시 빌드하면 같다 — probe). 그러므로 hash 가 다르다는 것은 capture 가 다르다는 증거가 아니다 (hash 가 같으면 hash 안의 manifest 가 같으므로 `source_assets` digest 도 같다). `source_assets` 는 E57 sha, staging artifact, mapping input, scan·image 출력, camera convention, 공급 centerline 파일, config 파일을 담는다 (`:835-867`) | 각 side 는 (id, 다시 계산한 hash) 로 식별하고, hash 를 capture 증거로 쓰지 않는다. capture 구분의 필요조건으로 raw digest 가 서로소이기를 요구한다 (AD-3, 증명은 아니다). `build_config.json` 은 `config_hash(build_config["config"])` 를 재도출한 뒤 그 `config` 부분만 읽는다 (§5.2) |
| Q3 frame / datum | `dataset/build_config.py:27-63`; `dataset/frames.py:5-10`; `docs/ARCHITECTURE.md:120-124`; `core/manifest.py:40-57`; `dataset/materialize.py:741`; `dataset/staging_input.py:290-297` | `TLS_GLOBAL` 은 선언이다 (`explicit_identity`/`explicit_transform` + 자유 note). manifest 는 자기 `T_tls_from_local` 만 담고, 두 dataset 의 `TLS_GLOBAL` 이 같은 datum 인지 말하는 필드·artifact 는 없다 (grep `crs\|epsg\|datum\|geodetic\|control_point\|georef` → `dataset/frames.py:7` docstring 뿐). E57 `coordinateMetadata` 는 inventory 와 e2e ledger·report (`e2e/stages.py:173,219`, `e2e/report.py:172`) 에만 있고 dataset (manifest·hash 대상) 에는 없다 (dataset 은 `inventory.json` 을 path+sha 로만 기록). "같은 survey 면 비교 가능" 은 같은 survey 에 한정된 진술이다 (`dataset/frames.py:9-10`) | label·identity 선언·같은 `T_tls_from_local`·note 는 증거가 아니다. 증거는 선언과, hash 에 묶인 측정이다 (AD-4) |
| Q4 정합 primitive | `eval/register/sim3.py:11-37`; `eval/register/initial_alignment.py:53-56`; `eval/register/rigid_icp.py:24-68`; `eval/register/run.py:90-106`; `eval/register/models.py:45,89-101,104-137,229-273` | umeyama 는 `with_scale` 를 받는다. RANSAC 은 n > 4 에서만 돌아서, 점이 3–4 개면 나쁜 점 하나를 거르지도 표시하지도 못한다. ICP trim 은 기본이 꺼져 있다. 기록 계층은 SfM 전용이다 (`register_sfm` 은 `with_scale=True`, `RegistrationRecord` 의 source frame 은 `SFM_INTERNAL`). `QualityGate` 는 threshold `None` = diagnostic 이고, `{}`·부분 집합은 이름으로 거부하며, verdict 는 재도출한다. `min_correspondences` 는 맞춘 target 수가 아니라 `diagnostics.n_source` 와 비교된다 (`:268-270`) | Phase 7 은 B→A 를 fit·적용하지 않는다 (non-goal; deferred route 는 AD-4). gate 형태 (`None` 까지는 diagnostic, 이름 붙은 완전 집합, 재도출 verdict) 는 frame gate 에 다시 쓴다 |
| Q5 scale basis | `core/manifest.py:33,133-135,153`; `dataset/materialize.py:772`; `dataset/from_sfm.py:216-219,426-429`; `eval/protocol.py:71-73` | `Scale.basis` 는 Literal 이고 `Registration.basis` 는 자유 `str` 이다. `factor` 의 뜻이 빌더마다 다르다 (TLS: 1.0, 재척도 없음; image-only: 이미 적용된 Sim(3) scale). judge 는 scale 이 있는지만 본다 | 명시적 호환 표를 두고 `tls_pose↔tls_pose` 만 허용한다 (AD-5) |
| Q6 축 / chainage | `eval/sections/models.py:147-152,166-174,261-277`; `cli/eval_cmd.py:607-614`; `dataset/materialize.py:70,164-180,687-688,773-775,862-864`; `core/centerline.py:39,77-87,144-151,187-195,199-233`; `eval/sections/sections.py:107-130` | 모든 빌더가 축 파일을 `centerline.csv` 로 쓰므로 축 문자열 `centerline:<source>:<file>` 은 사실상 두 값뿐이다. `reference_axis_sha256` 은 자기 dataset 과만 대조되고, epoch 사이 비교는 문자열뿐이며 한쪽이 bare 면 그마저 생략된다. 추출 축은 각 epoch 자신의 cloud 의 PCA 다. 축이 slab 법선·극 원점·bin 기준을 정하므로 면적 자체가 축에 따라 바뀐다. station 은 snap 되지 않는다. probe: staging centerline 을 `to_csv`→`from_csv`→`to_csv` 하면 첫 왕복에서 91 행 중 5 행의 chainage 가 바뀐다 (예: 19.0038→19.0037). 두 번째 왕복부터는 바이트가 같다. `_s` 를 반올림된 꼭짓점에서 다시 계산하기 때문이다 (`:39`, 4 자리 `:194`) | 공통 축 = 축 digest 가 같고, 같은 공급 입력 파일 digest 가 양쪽에 있는 것 (AD-6). 한 epoch 의 dataset `centerline.csv` 를 다른 epoch 의 입력으로 쓰지 않는다 |
| Q7 section / coverage | `eval/sections/sections.py:84,90,104-106,113-130`; `eval/sections/build.py:95-104,163-244`; `eval/volume/coverage.py:22-24,54,146-153,193-277` | slab 은 station ±t/2 다. validity 규칙 (`min_points=20`, `angle_bins//10`) 은 record 에 저장되지 않는다. claim 경로는 surface 에서 다시 자르고, `raw_cloud` 와 두께 > 간격을 거부한다. `finite_runs` 는 'epoch difference' 를 소비자로 명시한 유일한 gap 규칙이다 (`:235-237`). coverage 모듈에는 threshold 가 없고 `EPS_M` 은 허용치가 아니다. probe: 0.25+k 격자에 (1.0, 4.0) 을 요청하면 `complete=False`, missing `[(1.0,1.25),(3.25,4.0)]` | 적분·gap·coverage 는 기존 helper 를 그대로 쓴다 (AD-8). range 경계는 공통 격자의 station 이어야 하고 snap 하지 않는다 |
| Q8 오늘의 change | `eval/change/change.py:20-83`; `cli/eval_cmd.py:582-625`; `cli/_common.py:33-55` | 검사는 간격이 같은지와 공통 chainage ≥ 2 뿐이다. probe 결과: (1) thickness 0.5/3.0·bins 4/8·frame `TLS_GLOBAL`/`LOCAL_METRIC`·같은 label 로도 ΔV 가 계산된다. (2) 차분된 구간이 없으면 ΔV = 0.0 이다 (null 이 아니다). (3) `ChangeReport.model_validate(… claim='change_volume')` 가 통과한다. (4) chainage 12.0000005/13.0000005/14.0000005 → `KeyError(12.0)`. `np.round` (`:48`) 와 `round` (`:51-52`) 가 다르게 반올림한다 (`round(12.0000005,6)=12.000001`, `np.round=12.0`). `MinegsError` 가 아니므로 exit 1 이다. missing 구간은 공통 envelope 안에서만 잰다 (`:80-82`). 축 검사는 record 끼리 문자열만 보고 (`cli/eval_cmd.py:607-613`), 둘 다 bare 면 label 이 "centerline" 이다 (`:614`). exit 3 경로는 없다 | 계속 dataset-free diagnostic 으로 두고 제자리에서 강화한다 (§8). claim 경로로 올리지 않는다 |
| Q9 dataset 하나의 누수 | `eval/protocol.py:108-144,194-210`; `dataset/materialize.py:743-759,802-808`; `eval/compare/paths.py:165-188`; `docs/ARCHITECTURE.md:202` | holdout 은 범위 끝 기준으로 init 제외 구간 안에 들어가야 하고 (`eval/protocol.py:118-121`), `points_excluded=true` 로 선언되어야 하며 (`:113-117`), scale 이 있고 (`:71-73`), 정합 support 와 서로소일 때만 (`:131-138`) `GEOMETRY_HOLDOUT`/`VOLUME_ACCURACY` 가 나온다 (`:139-141`). init PLY·points3D 에서 실제로 빠졌는지는 TLS 빌더가 빌드 시점에만 확인하고 (`dataset/materialize.py:802-808`; golden gate 보고서는 init PLY 만 다시 센다, `dataset/golden_gate.py:248-258`), judge 는 선언을 읽을 뿐이다 (manifest 가 hash 에 묶여 있어서 성립하는 신뢰). ARCHITECTURE §5 의 change 행은 "epoch 별 위 중 하나" 다. Phase 3 비교는 명시 range 가 없을 때 holdout 이 완전히 같기를 요구한다 (`eval/compare/paths.py:165-188`, `cli/eval_cmd.py:723-724`). library `compare_paths` 는 holdout 을 검사하지 않는다 (`eval/compare/paths.py:246-266`) | 각 epoch 의 `judge()` 를 그대로 쓰되 더 엄격하게 쓴다 (AD-7, ARCHITECTURE §14 기록). holdout 이 같기는 요구하지 않는다 |
| Q10 불확실성 | grep (§0); probe; `docs/PHASE3_CONTRACT.md:474-478`; `docs/ROADMAP.md:672-685`; `docs/PHASE4_CONTRACT.md:326-327` | 코드가 없다. probe: `core/synthetic.py` 기본 spec, seed 0 대 1, 2.0 m/0.5 m/72 bin → 61 station, ΔA 평균 −0.000367 m², std 0.005438 m² (ddof=0; §5.6 의 ddof=1 로는 0.005483 m²), max \|ΔA\| 0.014066 m², ΔV −0.03884 m³ (0–120 m). 변화가 없는 쌍도 ΔV ≠ 0 이다. 프로젝트는 threshold 를 별도 데이터로 freeze 하기 전에는 만들지 않는다 | 경험적 noise floor 만 기록한다. 유의성 규칙의 형태와 값은 PO 가 정한다 (AD-9) |
| Q11 chunk | `train/runner/base.py:233`; `chunks/compose.py:221-227`; `docs/PHASE5_CONTRACT.md:46` | stitched series 는 저장되지 않는 `SimpleNamespace` 이고, 단일 출처 claim 경로를 통과할 수 없다 | chunk epoch 는 `NotYetImplementedError` 로 거부한다 (AD-10) |
| Q12 계산 provenance | `eval/compare/execution.py:44-57,96-116`; `train/runner/base.py:279-283,572-581`; `eval/compare/runs.py:229-258`; `e2e/stages.py:430,571`; `e2e/report.py:289`; `train/runner/local.py:222-224` | fingerprint 에 `dataset_hash` 가 들어 있어 두 epoch 는 결코 재현성 쌍이 될 수 없다. `real_gpu_evidence` 는 run 자신의 기록에서 나온다. renderer 실행 flag 는 e2e ledger·report 에만 있다. `compare_runs` 의 report 결속은 부분적이다: `dataset_hash`·`surface_id` 가 null 이면 통과한다. e2e TRAIN 의 `RunnerConfig` 에는 image 가 없어서, docker run 은 digest 없는 image 를 거부하고 native run 은 digest 를 기록하지 않는다 | fingerprint 의 방법 부분집합만 `run.json` 에서 비교하고, 실행 flag 는 양쪽 모두 요구한다: `real_gpu_training` 은 `real_gpu_evidence(run.json)` 로, `real_renderer_execution` 은 내용으로 결속한 e2e report (§4.4) 에서만 읽으며 없으면 false 다 (AD-10, §5.8). e2e TRAIN 의 image-pin 결함은 pair evaluator 안에서 고치지 않는다 (§5.8) |
| Q13 protocol / CLI / test | `eval/protocol.py:47-61,178-191`; `tests/test_eval.py:29-41`; `tests/test_cli.py:31-40`; `cli/_common.py:33-55`; `core/errors.py:10-15,22-38`; `cli/eval_cmd.py:462-535,698-722`; `eval/compare/paths.py:246-262` | `Judgement` 은 manifest 하나 모양이고, 테스트가 judge 에 change 가 없음과 protocol 목록을 고정한다. exit 대응은 `ProtocolViolation`→3, `NotYetImplementedError`→4, 그 밖의 `MinegsError`→2 다. eval volume 은 "claim 미부여 = 3, 입력 불일치 = 2" 로 나눈다. Phase 3 `compare_paths` 의 pair 규칙은 CLI 에만 있어서 library 호출이 우회한다 | judge 는 바꾸지 않고 새 pair judgement 를 둔다. 규칙은 library 에 둔다 (AD-2). exit 분리는 그대로 따른다 (§6) |
| Q14 합성 생성기 | `core/synthetic.py:45-62,119,265`; `core/synthetic_staging.py:56-77,97-104,117-127,207-208,247`; `tests/test_eval.py:144,179-195`; `tests/test_depth_render.py:92,111-126`; `tests/test_e2e_gate.py:106`; `tests/video_survey.py:17-22,224` | 두 생성기 모두 반경이 스칼라이고 `generate` 는 epoch 를 `ep1` 로 고정한다. staging 의 placeholder E57 digest 는 seed 마다 다르고, scan 은 f8 로 쓴다. 기존 known-change test 는 같은 표본을 휘므로 변화 밖의 ΔA 가 정확히 0 이다. Phase 2 gate 의 `StandInRenderer` 는 상수 깊이 (7 m) 라 벽 형상이 없다. `TunnelDepthRenderer` 는 주어진 cloud 를 z-buffer 한다 ("None of this is G2") | staging 경로에 known-change 를 넣는다 (§10) |
| Q15 문서 vs 코드 | `docs/ROADMAP.md:690-691,698-700,922-923,1033`; `README.md:611-614,776`; `docs/ARCHITECTURE.md:193` | ROADMAP 은 `eval change` 가 "아무것도 대조하지 않" 는다고 쓰지만, record 끼리는 축 문자열을 본다. ROADMAP 과 README 는 축 거부를 무조건으로 적지만, 실제로는 문자열 비교이고 bare 입력이면 생략된다. ARCHITECTURE:193 "scale.basis 없이 평가 거부" 는 `eval change` 와 맞지 않는다. Phase 7 gate 줄은 합성 복원을 G2/G3 로 표시하지만 pair evaluator 의 산술 복원은 §2 정의상 G1 이다 (`docs/ROADMAP.md:42-47`). 재구성 경로를 거친 복원은 실제 GPU 학습이 필요하므로 G2 다 (§10) | §8·§12 C1/C4 에서 동작을 바꾸는 같은 PR 로 고친다 (불변식 11). 이 행의 문서 진술은 base 기준이다. C0 commit 이 그 문구를 base 동작에 맞게 먼저 고쳤다 (§8.4) |

## 3. Architecture decisions

* **AD-1 claim 은 하나이고 두 gate 뒤에 있다.** Phase 7 은 pair 단위 claim `Claim.CHANGE_VOLUME` 하나만 열고,
  그것을 만드는 곳은 pair evaluator 하나다. 의미는 §1 그대로다. 부여 조건은 §6 의 모든 check 가 pass 인 것인데,
  여기에는 다음이 들어 있다:
  * frame gate threshold 가 frozen 이고 record 가 통과한다.
  * 유의성 gate 가 frozen 이고 record 가 통과한다.
  * 두 epoch 의 방법이 같다.
  * 양쪽의 실제 실행 flag 가 있고 true 다.

  유의성 gate 는 Phase 7 에서 frozen 될 수 없으므로 (아래 문단, §4.2) Phase 7 의 제품 경로는 `change_volume`
  을 부여할 수 없고 모든 pair 는 `geometry_diagnostic` 이다. 부여 경로는 유의성 규칙의 형태를 정하는 계약 개정
  (§13 #2) 과 frame gate 값의 PO freeze (§13 #1) 가 모두 있어야 열린다. 유의성이 NOT_DETERMINED 인
  상태로 claim 을 주는 것은 "가설 검증" 정의 (`docs/ARCHITECTURE.md:383`) 와 범위의 "불확실성, 유의성 임계"
  (`docs/ROADMAP.md:911-912`) 를 어기므로 하지 않는다.

  유의성 규칙은 Phase 7 전체에서 정해지지 않는다 (`ChangeThresholds.significance` 는 null 이어야 한다, §4.2·§5.6).
  그래서 이 계약 아래에서는 `change_volume` 을 담은 record 가 만들어질 수 없고, 그것을 열려면 계약을 개정한다
  (§5.6). granted 분기는 frozen `GateVerdict` 를 직접 넘긴 순수 `judge_change` 에서만 테스트하고,
  `ChangeThresholds`·`check_change_record` 를 거치지 않는다 (§9). gate 둘만 빠진 것도 아니다. base 코드의 CLI·
  기본 trainer 경로로는 실행 조건 (`real_execution`·`method_identity`) 도 함께 성립할 수 없다 (AD-10).
* **AD-2 동등한 pair evaluator 를 둔다.** ROADMAP 은 `judge_change(manifest_a, manifest_b)` "또는 동등한 pair
  evaluator" 를 허용한다 (`docs/ROADMAP.md:914`). manifest 에는 frame 증거가 없으므로 (Q3) manifest 만 받는
  `judge_change` 는 frame 을 판정할 수 없다. 그래서 evaluator 를 쓴다.
  * `judge()`·`require()`·`Judgement` 의 동작과 "two-epoch" 문구 (`eval/protocol.py:157-159,182-186`) 는 바이트
    그대로 둔다 (고정 테스트 `tests/test_eval.py:29-41`, `tests/test_cli.py:31-40`).
  * 새 모듈 `minegs/eval/change/pair.py` 가 모든 규칙을 library 안에 담는다 (`compare_runs` 선례,
    `eval/compare/runs.py:351-584`). 반례는 CLI 에만 규칙이 있는 `compare_paths` 다
    (`cli/eval_cmd.py:698-722`, `eval/compare/paths.py:246-262`).
  * 공개 이름: `load_epoch` (`EpochInput` → `EpochSide`, U 검사와 I/O), 순수 `judge_change` (입력은 두
    `EpochSide`, 두 epoch 의 `Judgement` (각 manifest 에 대한 바뀌지 않은 `judge()` 출력. `EpochSide` 는 사본을
    두지 않는다, §4.3), spec, 격자 (`grid`)·`stations`, 측정 결과 (coverage·stability·`DatumCheck`),
    calibration 목록 (`ChangeThresholds.calibration`, threshold 가 null 이면 None), frame gate·유의성 gate
    `GateVerdict`; 출력 `ChangeJudgement`; I/O 없음), `check_change_record(record)` (§4.3), CLI
    `minegs eval change-pair` (§6). 정확한 서명은 C1 이 정해 §12.2 에 기록한다.
  * `eval/protocol.py:10-13` docstring·`:150-153` 주석은 Phase 7 이 만들지 않는 서명
    `judge_change(manifest_a, manifest_b)` 를 적고 있고, `docs/ARCHITECTURE.md:210` 은 `judge_change(a, b)` 를 pair
    evaluator 라고 적는다. C1 이 다른 입력의 순수 `judge_change` 를 들여오는 순간 이 문구는 틀리므로, 셋 다
    `judge_change` 를 들여오는 C1 PR 에서 고친다 (불변식 11, §12.1). 동등한 evaluator 결정은 C0 에서
    ARCHITECTURE §14 에 남긴다.
* **AD-3 epoch identity 는 hash 에 묶인 manifest 와 raw digest 에서 온다.** `capture_epoch` 은 이미 dataset
  hash 안에 있다 (`train/runner/base.py:33-44`). Phase 7 은 `CaptureEpoch` (`core/manifest.py:128-130`) 도
  `CaptureEpochConfig` (`dataset/build_config.py:198-200`) 도 바꾸지 않으므로 어떤 hash 도 움직이지 않는다.
  검증은 pair 단계에서 한다 (§5.1). pair 단계가 요구하는 capture 구분 조건은 `source_assets` raw digest 가
  서로소인 것이다 (`dataset/materialize.py:832-868`). 이것은 필요조건이다. 같은 파일 (같은 E57 포함) 을 두
  epoch 로 쓰는 것은 막지만, 같은 survey 를 다시 export·저장한 E57 은 digest 가 달라 막지 못한다. 그러므로 capture
  가 다르다는 증명은 아니고, 그 확인은 G2 사전 등록·사람 검토의 몫이다 (§10). label 이나 hash 의 다름은 이 조건으로도
  쓰지 않는다. 날짜가 뒤집혀 있으면 조용히 바꾸지 않고 거부한다.
* **AD-4 frame 은 "선언된 공통 datum + 측정 identity check" 하나뿐이다.** mode 이름은
  `declared_shared_datum_identity_check` 다 (§5.2).
  * 운영자의 datum 선언은 기록하고 digest 하지만 증거로 쓰지 않는다.
  * 측정은 hash 에 묶인 TLS 형상 중 가장 조밀한 `init_points.ply` 끼리의 양방향 최근접 거리로 한다
    (`sparse/0/points3D.txt` 도 hash 안이지만 같은 집합의 부분표본이다: `train/runner/base.py:35-36`;
    `dataset/materialize.py:663-686`). holdout 밖의 선언된 support 에서만 잰다.
  * 아무것도 fit·적용하지 않으므로 측정이 변화를 흡수할 수 없다 (`docs/PHASE3_CONTRACT.md:201-222`).
  * 관측 불가능한 자유도를 상수로 적는다.
  * fit→rebuild→verify 경로는 deferred remedy 로만 기록한다.
* **AD-5 scale basis 는 명시적 표로 정한다.** 허용되는 쌍은 `tls_pose↔tls_pose` 하나다 (§5.2).
  `scale.factor` 는 숫자로 비교하지 않고, `Registration.basis` (자유 `str`, `core/manifest.py:153`) 는 읽지
  않는다.
* **AD-6 공통 축은 바이트와 입력 증인으로 정한다.** 다음을 모두 요구한다 (§5.3):
  * `reference_axis_sha256` 이 같다.
  * 각 record 가 자기 dataset 에 대해 `check_section_record` 를 통과한다.
  * `CenterlineRef.frame == "TLS_GLOBAL"` 이다.
  * 같은 공급 centerline 입력 digest 가 두 manifest 의 `source_assets` 에 있다 (`dataset/materialize.py:862-864`).

  축 문자열과 `design`/`extracted` label 은 보고용일 뿐이다.
* **AD-7 누수 규칙은 epoch 마다 더 엄격하게 적용한다** (§5.4). 각 epoch 의 바뀌지 않은 `judge()` 가
  `GEOMETRY_HOLDOUT` 과 `VOLUME_ACCURACY` 를 모두 줘야 한다. 이것은 ARCHITECTURE §5 의 "epoch 별 위 중 하나"
  (`docs/ARCHITECTURE.md:202`) 보다 엄격하다. 또 slab 범위 [s − t/2, s + t/2] 가 각 epoch 의 holdout 구간 (겹치거나
  맞닿은 holdout range 를 합친 것) 하나 안에 있어야 한다 (§5.4-2). 둘 다 ARCHITECTURE §14 결정으로 남긴다
  (`docs/ROADMAP.md:969-970`).
* **AD-8 측정량은 기존 적분·gap·coverage helper 하나로만 계산한다.** 입력은 claim-capable surface
  `SectionRecord` 뿐이고, claim 경로에서 epoch 마다 다시 자른다 (`eval/sections/build.py:163-244`). claim 측정량은
  station ΔA 와 선언 range ΔV 다 (§5.5). 진단용으로 두 가지를 덧붙인다:
  * TLS reference change. label 은 "unbound reference".
  * bin 별 radial Δr. label 은 "radial about the axis, not wall-normal".

  둘 다 claim 근거가 아니다. `raw_cloud` 는 Phase 7 change 에서 diagnostic 이다 (`eval/sections/models.py:79-82`;
  TLS-vs-TLS claim 은 §13 #9 의 별도 계약).
* **AD-9 불확실성은 기록된 증거에서 이름 붙은 추정기로만 만든다** (§5.6).
  * 추정기는 `stable_range_empirical_v1` 이고, raw ΔA 를 저장한다.
  * 정의할 수 없는 항은 이름으로 나열하고 0 으로 채우지 않는다.
  * 유의성 gate 는 기록 형태 (`GateVerdict`, 재도출) 만 있다. 규칙의 형태와 값은 Phase 7 에서 정하지 않으며
    (`ChangeThresholds.significance` 는 null 로 예약, §4.2), 정하려면 계약 개정이 필요하다 (규칙의 형태는 PO
    결정, §13 #2). 값은 claim 데이터가 아닌 pilot/calibration pair 에서 freeze 한다
    (`docs/PHASE3_CONTRACT.md:474-478`).
* **AD-10 chunk epoch 는 거부하고, 계산 identity 는 `run.json` 에서 읽는다** (§5.7, §5.8).
  * chunk 에 묶인 run 은 `NotYetImplementedError` (exit 4) 다. phase 문구는 §5.7 대로 명시한다.
  * 방법이 같은지는 `compare_execution` fingerprint 에서 dataset 별 항목을 뺀 부분집합으로 판단한다
    (`eval/compare/execution.py:44-57`).
  * runner 가 같아야 한다 (Local↔RunPod NOT VALIDATED, `docs/ROADMAP.md:896-899`).
  * 실제 실행 flag 가 양쪽 모두 true 여야 하고, flag 가 없으면 false 로 친다. `real_gpu_training` 은 `run.json`
    에서, `real_renderer_execution` 은 run.json 에 없으므로 내용으로 결속한 e2e report (§4.4) 에서만 읽는다
    (계산 identity 를 `run.json` 에서 읽는다는 규칙의 유일한 예외, §5.8).
  * base 코드의 CLI (`minegs e2e run`, `cli/e2e_cmd.py:77`) 와 기본 trainer (`e2e/stages.py:469-480`) 경로에는
    digest 고정 run 이면서 `real_renderer_execution` 출처가 있는 경로가 없다. 그 flag 는 e2e 만 만들고
    (`e2e/stages.py:571`), e2e TRAIN 은 image 없는 `RunnerConfig` 를 만들어 기본 trainer 에 넘긴다
    (`e2e/stages.py:430,432`, `train/runner/base.py:75`): docker run 은 거부되고 (`train/runner/local.py:222-224`)
    native run 은 digest 를 기록하지 않는다 (`train/runner/base.py:279-283` → `eval/compare/execution.py:103-104`).
    그래서 gate 가 frozen 되더라도 e2e image-pin 수정 (§5.8, §13 #4) 전에는 이 경로의 epoch 쌍은
    `real_execution`·`method_identity` 가 동시에 pass 할 수 없다.
  * library seam `Workflow.execute(trainer=…)` (`e2e/runner.py:328-338`, `e2e/stages.py:432`) 는 위 진술에서
    제외한다. 주입한 trainer 는 넘겨받은 `RunnerConfig` 를 쓰지 않고 digest 고정 docker run 을 돌려줄 수 있고
    (`train/runner/base.py:279-283` 는 그 digest 를 기록한다), renderer 를 대체하지 않으면 report 의
    `real_renderer_execution` 은 trainer 와 무관하게 true 다 (`e2e/stages.py:571`). report 의
    `training.real_gpu_execution` 은 주입 trainer 면 false 이지만 (`e2e/stages.py:453,483-497`) `real_gpu_training` 은
    `run.json` 에서 읽으므로 (§5.8) 이 seam 을 막지 않는다. 주입 trainer 의 run 을 거부하는 규칙은 이 계약에 없다.
  * run 은 surface 를 거쳐서만 닿는다. run 에 닿지 못하는 epoch (`raw_cloud` section, surface 부재 등) 는 계산
    identity 가 없으므로 (`compute = null`, §5.4-6) run 에 의존하는 check 가 거부되고 claim 은 나오지 않는다.
* **AD-11 pair 수치는 float64 로 계산한다.** 각 epoch 의 점은 그 epoch 의 `T_tls_from_local` 로 옮긴다. 조건화는
  A 의 `LOCAL_METRIC` 에서 `t_B − t_A` 로 한다 (translation-only, 1 unit = 1 m). pair evaluator 는 점 파일을
  쓰지 않는다. 언젠가 쓴다면 f8 이거나 LOCAL 한계 안이어야 한다 (`core/frames.py:59-62`,
  `core/pointcloud.py:155-160`). UTM 급 크기의 float32 는 0.25–0.48 m 까지만 분해한다 (audit 계산:
  4 012 300 m 에서 ULP 0.25 m, `float32_precision_m` 0.478 m; `docs/ARCHITECTURE.md:101-103`).
* **AD-12 오늘의 `eval change` 는 영구 diagnostic 으로 남기고 제자리에서 강화한다** (§8). claim 경로로 올리지
  않는다.

**ARCHITECTURE §14 에 넣을 결정 (C0, 코드보다 먼저):**
* 동등한 pair evaluator (AD-2).
* epoch 마다 `VOLUME_ACCURACY` 를 요구하는 엄격한 누수 규칙과 slab 범위 containment. slab 은 각 epoch 의 holdout
  구간 (겹치거나 맞닿은 holdout range 를 합친 것) 하나 안이다 (AD-7, §5.4-2).
* TLS 빌더 pair 만 허용하고 선언 datum 을 identity check 한다 (AD-4, AD-5).
* change 에서도 `raw_cloud` 는 diagnostic 이다 (AD-8).
* chunk·image epoch 는 제외한다 (AD-10, non-goals).
* 유의성 규칙이 계약으로 정해지기 전에는 `change_volume` 을 부여하지 않고, frame gate·유의성 규칙의 형태와 값은
  PO 결정이며 값은 claim 이 아닌 calibration pair 에서만 freeze 한다 (AD-1, AD-9).

C0 commit (a9d4c99) 이 넣은 §14 Phase 7 항목 (`docs/ARCHITECTURE.md:468-476`) 은 두 곳이 위 목록과 다르다:
slab 을 "두 epoch 각각의 holdout 하나 안" 으로 적어 합친 holdout 구간을 말하지 않고, 유의성 규칙의 계약 개정과
calibration pair 에서만의 freeze 를 적지 않는다. 이 계약 정정을 commit 하는 같은 commit 이 §14 항목을 위 목록에
맞게 고친다 (불변식 11, §12.1 C0 행).

## 4. Records

공통 사항:
* 모두 `VersionedModel` (`core/config.py:79-99`) 이고 `SCHEMA_VERSION = "1.0"`, `extra="forbid"`,
  `MIGRATIONS` 없음.
* `schema_version` 은 생성할 때 명시적으로 넘긴다 (`train/runner/base.py:379-380` 선례).
* id 는 `make_id` 로 만든다 (`core/provenance.py:218-220`).
* JSON float 은 float64 다.
* 점 파일은 쓰지 않는다.

### 4.1 `ChangePairSpec` (epoch-pair record, 입력 YAML/JSON)

운영자가 결과를 보기 전에 선언하는 쌍이다. 파일 sha256 을 결과에 기록한다.

```
spec_id: str (min 1)
declared_at: str                               운영자 선언 시각 (정보; 사전 등록은 절차, §13)
epoch_a, epoch_b: EpochInput
  dataset_dir: str
  expected_dataset_id: str                     manifest 와 다르면 ContractError
  expected_epoch_id: str                       manifest.capture_epoch.id 와 다르면 ContractError
  sections: str                                SectionRecord 경로. claim 입력은 kind surface 만이다.
                                               raw_cloud 는 claim 을 실을 수 없고 run 도 없어서
                                               (§5.5, §5.4-6) --diagnostic 에서만 record 를 낸다
  reference_sections: str | None               raw_cloud SectionRecord (진단 TLS reference change 전용)
  e2e_report: str | None                       renderer 실행 flag 의 출처 (§5.8). 소비 시 sha256 을 기록만
                                               한다 (대조 키 아님, 결속은 내용으로, §4.4).
                                               compute 가 null 이면 읽지 않는다 (§4.4)
change_ranges: list[DeclaredRange] (min 1)
  range_id: str                                change range 사이에서 유일. 중복은 spec_file (U) (PO 결정 2026-12-12)
  range_m: [lo, hi]                            lo < hi, 공통 격자 station, 축 안, 다른 change·stability
                                               range 와 station 공유 없음 (맞닿음 포함, §5.4-3)
  intent: Literal["excavation","convergence","support_installation","unknown"]   보고 전용 (§13)
  expected_direction: Literal["increase","decrease","none","unknown"]            보고 전용
stability_ranges_m: list[[lo, hi]] = []        claim 에 필수 (비어 있으면 claim 거부)
datum_support_ranges_m: list[[lo, hi]] = []    claim 에 필수 (비어 있으면 frame_gate refused, §5.2)
                                               change·stability·support range 경계는 유한한 숫자만. bool·문자열·무한은 spec_file (U) (PO 결정 2026-12-13)
datum_declaration: {statement: str (min 1), reference: str | None}   선언일 뿐 증거 아님
thresholds: str | None = None                  ChangeThresholds 경로
```

spec 안의 상대 경로 (`dataset_dir`·`sections`·`reference_sections`·`e2e_report`·`thresholds`) 는 spec 파일의
디렉터리를 기준으로 해석한다 (`dataset/build_config.py:231-251` 선례). 그래서 결과가 cwd 에 따라 달라지지 않는다.
record 의 `spec` 에는 해석된 절대 경로를 저장하고, `spec_sha256` 은 원래 spec 파일 바이트의 digest 다.
`thresholds_sha256` 도 thresholds 파일 바이트의 digest 다. 둘 다 기록 전용이고, `check_change_record` 는 파일을
다시 열지 않으므로 (§4.3) 이 둘을 재도출하지 않는다. 재도출의 입력은 record 에 들어 있는 `spec`·`thresholds`
값이다.

### 4.2 `ChangeThresholds` (입력, 저장소에 파일을 두지 않는다)

PO freeze 의 결과를 담는 입력 형식이다. 코드는 파일이 PO freeze 에서 왔는지 검증할 수 없다 (test 전용 threshold
도 같은 형식이다, §10 G1b). freeze 사실은 `decision_ref` 가 가리키는 ARCHITECTURE §14 기록과 G2 절차
(`PHASE7_ACCEPTANCE`) 가 증명한다.

```
thresholds_id: str
frame_gate: {datum_max_p90_m: float>0, datum_max_rmse_m: float>0, datum_min_points_per_epoch: int>0}
            # 세 이름 모두 필수. {} · 부분 · 오타 집합은 이름으로 거부한다. 선례
            # `eval/register/models.py:45,89-101,247-273` 는 그것을 gate 실패 사유 (passed=False) 로
            # 기록하지만, Phase 7 은 threshold 파일 load 단계의 ContractError (U) 로 더 엄격하게 한다.
            # 판정식: max(b_to_a.p90_m, a_to_b.p90_m) ≤ datum_max_p90_m,
            #         max(b_to_a.rmse_m, a_to_b.rmse_m) ≤ datum_max_rmse_m,
            #         min(n_support_points_a, n_support_points_b) ≥ datum_min_points_per_epoch.
            # 한 방향이라도 n = 0 이면 refused (P, §5.2).
            # 이름과 판정식은 제안이며 PO 가 확정한다 (§13 #1)
significance: None                             # 예약. Phase 7 에서 null 이 아니면 ContractError —
                                               # 규칙의 형태가 정해지지 않았다 (§5.6, §13 #2)
calibration: {change_ids: list[str] (min 1), dataset_hashes: list[str], raw_asset_sha256: list[str] (min 1)}
                                               # 값을 정한 pilot pair. epoch 의 raw_asset_sha256 (§4.3) 중
                                               # 하나라도 여기 있거나 dataset_hash ∈ dataset_hashes 이면
                                               # calibration_excluded = refused (P). 주 키는 raw digest 다:
                                               # 다른 config·commit 으로 rebuild 하면 hash 는 바뀌지만
                                               # (§5.1-8, Q2) E57 digest 는 그대로다.
                                               # thresholds 가 null 이면 calibration 목록이 없으므로
                                               # calibration_excluded = undecidable (P)
decision_ref: str                              # ARCHITECTURE §14 항목
frozen_at: str
```

### 4.3 `ChangePairRecord` (change result record, `DIR/change_pair.json`, write-once)

```
change_id: str                                 make_id("change")
spec: ChangePairSpec;  spec_sha256: str
thresholds: ChangeThresholds | None;  thresholds_sha256: str | None
epoch_a, epoch_b: EpochSide                    a = 이른 epoch (order_basis="capture_time" 일 때)
order_basis: Literal["capture_time","caller"]  "caller" 는 diagnostic record 에만
sign_convention: Literal["delta = epoch_b - epoch_a; positive = epoch_b encloses more"]
axis: {reference_axis_sha256, centerline_input_sha256: str|None, reference_axis_a, reference_axis_b,
       frame: Literal["TLS_GLOBAL"]}
       # centerline_input_sha256 은 양쪽이 같은 입력 digest 를 가질 때만 non-null 이다 ("axis not common"
       # diagnostic record 에서는 null). side 별 값은 EpochSide.shared_inputs 에 있다
grid: {interval_m, thickness_m, angle_bins, station_count, first_station_m, last_station_m,
       validity_rule: {min_points: int, max_missing_bins: int, code_commit: str}}   기록 전용
stations: list[StationDelta]
  chainage_m, area_a_m2|None, area_b_m2|None, delta_area_m2|None, valid_a, valid_b,
  empty_bins_a, empty_bins_b, role: Literal["change","stability","other"], range_id: str|None
  # §5.4-3 이 range 사이의 station 공유 (겹침·맞닿음) 를 금지하므로 station 마다 role 이 하나다.
  # range_id 는 change station 의 range id 이고 그 밖은 null. stability ΔA 는 role == "stability" 이고
  # delta_area_m2 가 non-null 인 (두 epoch 모두 valid) station 의 값이다. stability coverage 가 불완전한
  # --diagnostic record (§5.5) 에서 빠진 station 은 여기 stations 에만 남는다
change_ranges: list[RangeResult]
  range_id, range_m, intent, expected_direction,
  coverage_a, coverage_b: CoverageReport       (eval/volume/coverage.py:111-156, 선언 range 기준)
  volume_a_m3|None, volume_b_m3|None,
  delta_volume_m3: float|None                  차분된 구간이 없으면 null, 0.0 이 아님
  differenced_intervals_m, missing_intervals_m, a_only_intervals_m, b_only_intervals_m  (적분하지 않음)
  interpolated_bin_fraction_a, interpolated_bin_fraction_b,
  observed_sign: Literal["+","-","0"]|None, sign_consistent: bool|None   보고 전용
  significance_verdict: None                   규칙 freeze 전까지 항상 null
stability: StabilityEvidence | None
  estimator: Literal["stable_range_empirical_v1"]
  ranges_m, coverage_a, coverage_b: list[CoverageReport]
  n_stations: int, delta_area_m2: list[float]  (raw 값 — 나중에 freeze 될 규칙을 재도출하기 위해. 위 정의의
                                               station 만 담고 n_stations 는 그 수, mean·std·max 도 그 값으로)
  mean_m2: float|None, std_m2: float|None (ddof=1, n<2 이면 null), max_abs_m2: float|None
                                               (mean·max 는 n_stations = 0 이면 null)
  delta_volume_m3_per_range: list[float|None], delta_volume_per_m_m2: list[float|None]
datum_check: DatumCheck (§5.2)
  mode: Literal["declared_shared_datum_identity_check"]
  declaration, declaration_sha256, support_ranges_m
  conditioning_frame: Literal["LOCAL_METRIC of epoch_a"], t_localA_from_localB_m: [3 float64]
  sampling: {a: {voxel_m: float|None, max_points, n_points, init_points_sha256}, b: {…}}
                                               기록 전용, threshold 아님 (voxel_m null = voxel 축소 없음)
  n_support_points_a, n_support_points_b
  b_to_a, a_to_b: {n, median_m|None, p90_m|None, p95_m|None, max_m|None, rmse_m|None}
                  clip 없음, inlier 문턱 없음. n = 0 이면 통계는 null (diagnostic record 는 그때도 쓴다)
  self_spacing_median_m_a, self_spacing_median_m_b              맥락
  unobservable: ["translation along a uniform tunnel axis", "rotation about the axis"]  상수
  gate: GateVerdict
significance: {estimator, undefined_terms: ["frame_error_propagation","tls_instrument_model",
               "inter_station_correlation"], rule: str|None, gate: GateVerdict}
diagnostics:
  reference_change: list[{range_id, delta_volume_ref_m3|None, gs_minus_ref_m3|None,
                          coverage_ref_a, coverage_ref_b}] | None,  label: "unbound reference"
  radial_delta: {bins_compared, bins_excluded_interpolated, per_station: [...]} | None,
                label: "radial about the axis, not wall-normal"
judgement: ChangeJudgement
  per_epoch: {a: Judgement, b: Judgement}      각 epoch 의 judge() 출력 그대로
  checks: list[Check{name: str, status: Literal["pass","refused","undecidable"], reason: str,
                     evidence: dict}]          undecidable 은 refused 로 센다
  protocols: list[Protocol]                    모든 check 가 pass 일 때만 Protocol.CHANGE
  claims: list[Claim]                          {CHANGE_VOLUME} 또는 {GEOMETRY_DIAGNOSTIC}
  refusals: list[str]
claim: Literal["change_volume","geometry_diagnostic"]
       validator: claim == "change_volume" ⇔ CHANGE_VOLUME ∈ judgement.claims ⇔ 모든 check pass
execution: {real_execution: bool, method_identity_equal: bool|None, method_differences: list[str],
            runner_equal: bool|None}    한쪽 compute 가 null 이면 (§5.4-6) real_execution=false,
                                        method_identity_equal·runner_equal=null (판정 불가), method_differences=[]
maturity: str   record 에서 도출: "Phase 7 G1 only; frame thresholds {NOT SUPPLIED | SUPPLIED <thresholds_id>
                (freeze not verifiable by code)}; significance NOT DETERMINED; change_volume NOT GRANTABLE in
                Phase 7; G2/G3 PENDING; NOT VALIDATED". `check_change_record` 가 재도출해 대조한다
notes: list[str]
provenance: stamp(config={spec, thresholds},
                  parents=[dataset_id_a, run_id_a, surface_id_a, section_id_a,
                           dataset_id_b, run_id_b, surface_id_b, section_id_b])   (빈 값 제외)
```

`GateVerdict{frozen: bool, passed: bool, reasons: list[str]}`. `frozen=True` 는 "값이 있는 threshold 가 주어졌다"
는 뜻일 뿐이다. 코드는 PO freeze 를 검증할 수 없다 (§4.2). `frozen=False` 이면 check 는 `undecidable` 이다.
단 `frame_gate` 는 `datum_support_ranges_m` 이 비었거나 support 의 init 점이 0 인 epoch 가 있으면 (§5.2) frozen
여부와 무관하게 `refused` 이고, 이 우선순위는 `check_change_record` 의 재도출에도 같다.

`EpochSide` 는 `load_epoch` 가 검증한 사실의 저장 형태다:

```
role: Literal["a","b"]; dataset_dir; dataset_id; dataset_hash (다시 계산한 값)
capture_epoch: {id, date}; capture_parsed: str|None
source: Literal["tls"]; scale_basis: Literal["tls_pose"]; scale_factor (보고 전용)
config_hash (재도출 일치); source_frame_mode; T_tls_from_source|None; T_tls_from_local
raw_asset_sha256: list[str]       서로소 판정에 쓴 집합
shared_inputs: {centerline_input_sha256|None, camera_convention_sha256|None}
          # 이름 붙은 공유 입력. 식별 방법은 §5.1-4 (centerline: asset path == str(Path(config.centerline.file)),
          # camera convention: asset path == CONVENTION_FILE)
holdout_ranges_m                  epoch 의 Judgement 는 judgement.per_epoch 에만 둔다 (사본 없음)
section_id; section_source: SectionSource; reference_axis; reference_axis_sha256
claim_evidence_refusal: str|None; max_point_gap_m: float|None
reference_section_id|None; reference_point_sha256|None
compute: {run_id, run_dir, runner, image|None, docker_digest|None, git_commit, status, backend, profile,
          expected_trainer_config_sha256, max_steps, depth_supervision_used: bool, chunk|None, chunk_id|None,
          remote_provider_execution|None, artifact_sync_verified_reported|None,
          depth_manifest_id: str|None, renderer: {name, version}|None} | None
          # null ⇔ run 에 닿지 못함 (§5.4-6: raw_cloud section, surface 부재, surface 의 run_dir 없음)
          # depth_manifest_id·renderer 는 run.json 이 아니라 surface.parameters 와 그 depth_dir 의 DepthManifest
          # 에서 읽고, DepthManifest 가 있을 때만 채운다 (eval/surface/depth.py:291-293,391-393. surface 는 renderer
          # 이름만 담는다). external_unverified surface 는 run 에 닿아도 둘 다 null 이다. 정보용이고 method
          # identity 부분집합 (§5.8) 에 들지 않는다
execution: {real_gpu_training: bool, real_renderer_execution: bool, e2e_report_sha256: str|None}
          # compute 가 null 이면 둘 다 false 이고 e2e report 는 읽지 않는다 (sha null, notes 에 기록)
```

`check_change_record(record)` 는 library 함수다. 몇몇 check 는 record 에 결론만 있고 근거가 record 밖에 있다
(`claim_evidence_refusal` 은 재절단, `real_gpu_training` 은 `run.json` 의 runtime — `EpochSide.compute` 에 없다,
`real_renderer_execution` 은 e2e report, `epoch_protocol` 은 manifest). 결론을 다시 읽는 것은 선례가 금지하므로
(`eval/register/models.py:302-309`) 그 artifact 를 다시 연다:
* 두 dataset 의 hash 를 다시 계산하고 manifest 를 다시 읽는다 (`judge()`·identity·frame check). `build_config.json`
  의 `config_hash` 를 재도출한다.
* record 의 spec 경로에서 section record 를 다시 읽어 id·`check_section_record` 를 대조하고, surface 를 다시 잘라
  `check_claim_evidence` 를 돈다 (`eval/sections/build.py:163-244`).
* 측정값도 결론이므로 다시 계산한다. 다시 읽은 두 section record 의 series 에 같은 kernel (§5.5·§5.6) 을 돌려
  `stations`·`change_ranges` (ΔV·V_A·V_B·coverage·구간)·`stability` 를 다시 계산하고, 다시 계산한 dataset hash 에
  묶인 두 `init_points.ply` 에서 `DatumCheck` (support 점 수·양방향 통계·자기 간격) 를 다시 계산한다. 저장값과
  다르면 `ContractError` 다. 그래서 저장된 ΔA·ΔV·`DatumCheck` 통계를 고친 record 는 verdict 가 바뀌든 아니든
  거부된다. `diagnostics` (reference change·radial Δr) 는 claim·gate 근거가 아니어서 다시 계산하지 않는다 (이
  함수의 한계).
* run 에 닿는 epoch (§5.4-6) 는 `run.json` 을 다시 읽어 `check_run`·fingerprint·`real_gpu_evidence` 를 재도출한다
  (`train/runner/base.py:572-581`).
* run 에 닿는 epoch (§5.4-6) 만 e2e report 를 기록된 경로에서 다시 읽고 내용 결속 (§4.4) 을 다시 한 뒤 flag 를
  읽는다. sha256 은 대조하지 않는다. `compute` 가 null 인 epoch 의 report 는 평가 때처럼 열지 않는다.
* spec·thresholds 파일은 다시 열지 않는다 (sha256 기록만, §4.4).
* 그 위에서, 위에서 대조한 증거와 저장된 threshold 에서 check·gate verdict·claim 을 다시 도출한다
  (`eval/register/models.py:293-354` 선례). 그래서 저장된 threshold 를 고쳐도 다시 도출한 verdict 가 바뀌지 않으면
  이 함수는 잡지 못한다.

다시 열 수 없는 artifact 가 있거나 하나라도 어긋나면 `ContractError` 다.

### 4.4 per-epoch artifact 결속 (평가 시점에 모두 재도출)

| 대상 | 결속 | 근거 |
|---|---|---|
| dataset | `dataset_hash` 다시 계산 | `train/runner/base.py:33-44`, `core/provenance.py:68-75` |
| `capture_epoch`·scale·source·`T_tls_from_local`·`CenterlineRef`·`source_assets` | `manifest.json` 안이므로 dataset hash 안 | `train/runner/base.py:34` |
| `build_config.json` (source_frame 선언, init 설정, 공급 centerline 경로) | hash 밖이다. `config_hash(build_config["config"]) == manifest.provenance.config_hash` 일 때만, 그리고 `config` 하위 값만 읽는다: `config.source_frame.{mode, T_tls_from_source}`, `config.initialization.{voxel_m, max_points}`, `config.centerline.file`. 최상위 `frames`·`initialization` (init 통계)·`centerline`·`camera_convention`·`outputs` 등은 config_hash 밖이므로 이름이 겹쳐도 읽지 않는다 (Q2) | `dataset/materialize.py:701-726,734,764`; `core/config.py:136-143` |
| `init_points.ply` | dataset hash 안, sha 기록 | `train/runner/base.py:36` |
| `centerline.csv` | dataset hash 안, `check_section_record` 가 `reference_axis_sha256` 대조 | `eval/sections/models.py:261-277` |
| 공급 centerline 입력 | `source_assets` 에서 path == `str(Path(config.centerline.file))` 인 asset 의 digest, 양쪽 같음 (§5.1-4) | `dataset/materialize.py:862-864` |
| camera convention | `source_assets` 에서 path == `CONVENTION_FILE` 인 asset 의 digest. 기록하고 서로소 비교에서만 뺀다 (§5.1-4) | `dataset/materialize.py:69,854-861` |
| `SectionRecord` (`sections`) | 모든 kind 에 `check_section_record` (U). `check_claim_evidence` 재절단 (E): `raw_cloud`·surface 부재는 여기서 거부된다 | `eval/sections/models.py:205-238`; `eval/sections/build.py:163-244` (`:186,202`) |
| surface → run | kind `surface` 이고 surface 가 디스크에 있고 `surface.parameters.run_dir` 가 디렉터리일 때만 (§5.4-6). 그 run 에 `check_run`, run 의 `run_id` = surface 의 `run_id`. `rederive_depth_source` 도 같은 경로를 쓴다 | `eval/sections/models.py:320-324`; `eval/surface/depth.py:212-239,421-470` |
| `run.json` | 위 경로로 run 에 닿을 때만 `check_run` (SUCCEEDED, run 의 dataset id·hash, `frame_of_outputs`). 닿지 못하면 `compute = null` (§5.4-6) | `eval/surface/depth.py:212-239` |
| e2e report (`phase2_report.json`, `e2e/report.py:9`) | `compute` 가 non-null 일 때만 읽는다. 소비 시 sha256 (`e2e_report_sha256`) 을 기록만 한다. finalise 가 같은 파일을 다시 쓰므로 (아래 행) 이후 대조 키로 쓰지 않는다. 결속은 내용으로만 한다: `run_id`·`dataset_hash`·`surface_id` 가 셋 다 non-null 이고 이 epoch 의 값과 같아야 한다 (`compare_runs` 의 null 통과보다 엄격). 실패는 `e2e_report_binding` (U, §6 3 단계·§7) | `eval/compare/runs.py:229-258` |
| spec·thresholds | sha256 기록 | — |
| **결속하지 않는 것** | `phase2_report.json` (= e2e report)·`workflow.json` 의 hash. 둘 다 다시 쓰인다 (report_id 는 유지되지만 `generated_at`·stage 행·`provenance.created_at` 이 바뀐다) | `e2e/stages.py:953-966`; `e2e/report.py:128,138-139`; `e2e/runner.py:275-277` |

### 4.5 기존 `ChangeReport` 변경 (diagnostic, plain `BaseModel` 유지)

* `claim: Literal["geometry_diagnostic"]`
* `delta_volume_m3: float | None`
* 새 필드 `axis_checked: bool = False`, `thickness_m: float | None = None`, `angle_bins: int | None = None`,
  `frame: str | None = None`

기존 JSON 은 그대로 읽힌다 (새 필드에 기본값이 있다). §8 참조.

## 5. 규칙

### 5.1 epoch identity

1. 두 manifest 모두 `capture_epoch` 이 있어야 한다. 없으면 `ContractError` (U).
2. `id.strip()` 이 비어 있지 않고, `id_a != id_b` (정확히 비교) 여야 한다. 아니면 `ContractError` (U). 이것은
   label 검사일 뿐이다.
3. `dataset_id` 가 서로 다르고, 다시 계산한 `dataset_hash` 도 서로 달라야 한다 (U). hash 의 다름을 capture 가
   다르다는 증거로 쓰지 않는다 (`dataset/materialize.py:761-767`).
4. raw digest 가 서로소여야 한다 (U). 비교 집합은 `provenance.source_assets` sha256 전부다: E57,
   `tree.artifact_assets`, mapping input, scan·image 출력, config 파일 (`dataset/materialize.py:835-867`). 이름
   붙은 공유 입력 둘만 뺀다: 공급 centerline 파일과 camera convention (`:854-864`).
   * 공급 centerline 은 `SourceAsset.path == str(Path(build_config["config"]["centerline"]["file"]))` 인 asset
     이다 (검증된 `build_config.json`, `:862-864`). builder 가 path 를 `str(Path(…))` 로 적으므로 (앞의 `./` 가
     빠진다) config 문자열을 그대로 비교하지 않는다.
   * camera convention 은 path 가 `CONVENTION_FILE` (`camera_convention.json`, `dataset/materialize.py:69,854-861`)
     인 asset 이다. 이 asset 은 dataset 안의 사본이고 build_config 의 경로가 아니다 (명시 `R_e57cam_from_cam` 이면
     `config.camera.convention_file` 은 null 이다). calibrate 된 convention 은 E57 digest 에 묶이므로
     (`dataset/cameras.py:304-310`) 두 epoch 가 실제로 공유할 수 있는 것은 명시 `R_e57cam_from_cam` 으로 쓴
     convention 뿐이다.

   그 밖에 digest 하나라도 겹치면 epoch id 가 무엇이든 거부한다. 서로소는 필요조건일 뿐 capture 가 다르다는
   증명이 아니다 (AD-3).
   각 side 에서 이름 붙은 공유 입력을 뺀 비교 집합은 비어 있지 않아야 한다 (U). 빈 집합이면 서로소 판정이
   공허하게 참이 되기 때문이다 (`source_assets` 의 기본값은 빈 목록이고 `core/synthetic.py::generate` 의 manifest 는
   그것을 채우지 않는다: `core/manifest.py:123`, `core/synthetic.py:258-263`). image-only dataset 은 이 규칙에
   기대지 않고 여러 U 규칙에 걸린다: `build_config.json` 이 없고 (§5.2 선언 읽기, §6 3 단계), `capture_epoch`
   이 없으며 (§5.1-1, `dataset/from_sfm.py:395-451`), scale·registration 이 허용 조건 밖이다 (§5.2). §6 순서에서
   처음 걸리는 것은 3 단계 `build_config_verified` 다. `build_config.json` 은 TLS 빌더만 쓰기 때문이다
   (`dataset/materialize.py:68,734`). `generate` dataset 도 `build_config.json` 이 없고 `config_hash` 가
   `"synthetic"` 이라 (`core/synthetic.py:261`) 같은 단계에서 먼저 거부된다.
5. spec 의 `expected_dataset_id`·`expected_epoch_id` 는 manifest 와 같아야 한다. 다르면 `ContractError` (U).
   epoch 는 CLI·spec·`dataset_id` 에서 추론하지 않는다.
6. 순서. `date` 는 ISO 8601 date (`YYYY-MM-DD`) 또는 datetime 으로 해석한다.
   * 한쪽이라도 date-only 이면 날짜 단위로 비교한다. 같은 날이면 동률이다.
   * 둘 다 datetime 이면 naive 끼리 또는 aware 끼리만 비교한다. 섞여 있으면 순서를 정할 수 없다.
   * 판정은 A 가 B 보다 엄격히 이를 때만 성립한다.
   * 역순이면 `ContractError` (U) 다. 조용히 바꾸지 않는다.
   * 없음·해석 불가·동률·naive/aware 혼합은 claim 거부 (P, exit 3) 다. `--diagnostic` 이면 spec 순서를 쓰고
     `order_basis="caller"` 를 기록한다.
7. schema·validator 는 바꾸지 않는다. 오늘의 example config 와 fixture 는 date 가 없으므로
   (`dataset/build_config.py:269`, `tests/conftest.py:102`, `tests/test_e2e_gate.py:60`) 그런 dataset 은 pair 에서
   diagnostic 만 된다. C4 에서 README 와 example config 에 date 가 있는 예를 넣는다 (validator 변경 없음).
8. epoch 를 다시 빌드하는 것은 정당하다 (예: holdout 이동). 그러면 hash 가 바뀌고, 옛 hash 에 묶인 section·run·
   pair record 는 stale 로 거부된다.

### 5.2 frame / datum

**허용 조건 (U).** 둘 다 다음을 만족해야 한다:
* `manifest.source == "tls"`
* `scale.basis == "tls_pose"`
* `registration is None`
* `T_tls_from_local` 의 회전이 I (translation-only). 판정은 빌더와 같은 `np.allclose(R, I, atol=1e-12)`
  (`dataset/frames.py:149`) 를 그대로 쓴다. 새 허용치를 두지 않는다

**scale 호환 표 (AD-5):**

| A \ B | `tls_pose` | `sim3_to_tls` | `known_target` | 없음 |
|---|---|---|---|---|
| `tls_pose` | 허용 | 거부 (U) | 거부 (U) | 거부 (U) |
| 그 밖 | 거부 (U) | 거부 (U) | 거부 (U) | 거부 (U) |

`factor` 는 보고만 하고 숫자로 비교하지 않는다. 빌더마다 뜻이 다르다 (`dataset/materialize.py:772` vs
`dataset/from_sfm.py:426-429`). `sim3_to_tls` epoch 는 TLS 에서 scale 과 pose 를 빌려 오므로 상대 epoch 와
독립적이지 않다.

**선언 읽기 (U).** 각 epoch 의 `build_config.json` 은 `config_hash(build_config["config"])` 가
`manifest.provenance.config_hash` 와 같을 때만 읽는다 (`dataset/materialize.py:726,764`; `core/config.py:141-143`).
config_hash 는 `config` 부분만 묶으므로 그 부분만 읽는다 (`frames`·`stations` 등 나머지 키는 묶이지 않는다, Q2).
최상위 `initialization` (init 통계) 과 `frames` (해석된 frame chain) 는 이름이 겹치지만 묶이지 않으므로 읽지 않는다
(`dataset/materialize.py:701-726`). 그 다음 `config` 안의 `source_frame.mode`·`source_frame.T_tls_from_source`·
`initialization.{voxel_m, max_points}` 를 기록한다 (`config.centerline.file` 은 §5.1-4 의 식별에만 쓴다). 이 값들로
호환성을 추론하지 않는다.

**증거가 아닌 것:**
* label `"TLS_GLOBAL"` (`core/manifest.py:40-44`)
* 양쪽 `explicit_identity`
* 같거나 비슷한 `T_tls_from_local`
* `source_frame.note` (`dataset/build_config.py:41-42`)
* `coordinateMetadata`
* `datum_declaration` 문장

`datum_declaration` 은 기록하고 digest 하는 선언일 뿐이다.

**측정 identity check (`DatumCheck`):**
* 입력은 각 epoch 의 `init_points.ply` 다. TLS 에서 나왔고, holdout 이 제외되었고, `LOCAL_METRIC` 에 f4 로
  저장되며, dataset hash 안이다 (`dataset/materialize.py:663-674`; `core/pointcloud.py:155-160`).
* float64 로 각 epoch 자신의 `T_tls_from_local` 을 써서 옮긴다. A 의 `LOCAL_METRIC` 에서 x_A = x_B + (t_B − t_A)
  로 조건화한다.
* 공통 축에 투영해서 선언된 `datum_support_ranges_m` 안의 점만 쓴다. support 는 holdout_A ∪ holdout_B ∪ change ∪
  stability 와 서로소여야 한다 (U, spec). 그 구간에 init 점이 있다.
* 양방향 (B→A, A→B) 최근접 거리를 잰다. 부호 없음, clip 없음, inlier 문턱 없음이다. `eval/geometry/metrics.py`
  의 기존 통계는 `max_dist` 에서 clip 하므로 그대로 쓰지 않는다.
* 표본 하한을 함께 기록한다: `voxel_m` (null 이면 voxel 축소 없음, `dataset/materialize.py:249`)·`max_points`
  (`dataset/build_config.py:191-192`), `n_points` (`dataset/materialize.py:759`), 자기 간격 중앙값. 이것들은 threshold 로 다시 쓰지 않는다.
* 아무것도 fit·적용하지 않으므로 정합 오차 항이 없다. 잔차 통계는 ΔV 옆에 두고 gate 에만 쓴다. 불확실성으로
  전파하지 않는다 (§5.6 `undefined_terms`).
* `unobservable` 은 상수다: "translation along a uniform tunnel axis", "rotation about the axis". 이 check 가
  보여 주는 것은 관측 가능한 자유도에서 표본 하한 수준의 모순이 없다는 것까지다. datum identity 자체가 아니다.

**frame gate.** threshold 이름은 `datum_max_p90_m`·`datum_max_rmse_m`·`datum_min_points_per_epoch` (제안) 이고 값은
`None` 이다.
* `None` → check `frame_gate` = `undecidable` (P). 단 아래 두 `refused` 경우가 먼저다 (§4.3 의 우선순위).
* `{}`·부분·오타 집합 → `ContractError` (U).
* `datum_support_ranges_m` 이 비어 있으면 threshold 와 무관하게 `frame_gate` = `refused` (P) 다. 그때
  `n_support_points_a`·`n_support_points_b` 는 0 이고 `b_to_a`·`a_to_b` 통계는 null 이다.
* support 에 init 점이 0 인 epoch 는 threshold 와 무관하게 `refused` (P). 그러면 한 방향 이상의 n 이 0 이고 그
  통계는 null 이다.
* verdict 는 저장된 통계와 저장된 threshold 에서 §4.2 의 판정식 (양방향 중 큰 p90·rmse, 두 epoch 중 적은 support
  점 수) 으로 다시 도출한다. 판정식은 이름과 함께 제안이다 (§13 #1).

**deferred remedy (Phase 7 에서 구현하지 않는다).** 순서는 다음과 같다:
1. B→A SE(3) 을 진단용으로 fit 한다.
2. B 를 `explicit_transform` 으로 다시 빌드한다. 이때 새 `T_tls_from_source_B` 는
   `T_a_from_b · T_tls_from_source_B(old)` 의 합성이다. 옛 B 의 source frame 이 identity 였을 때만 `T_a_from_b`
   자체와 같다.
3. `config_hash` 를 재도출한 뒤에 그 합성을 확인한다.
4. fit support 와 서로소인 support 에서 identity check 를 한다.

control network 는 deferred 증거 종류다 (§13 #9).

### 5.3 축 / chainage

**공통 축.** 다음을 모두 요구한다.

| 조건 | 실패 시 |
|---|---|
| 두 `SectionRecord` 의 `reference_axis_sha256` 이 같다 | `ContractError` (U) |
| 각 record 가 자기 dataset 에 대해 `check_section_record` 통과 (`eval/sections/models.py:205-238`) | `ContractError` (U). §6 3 단계의 check `section_record` (§7) |
| 두 manifest 의 `CenterlineRef.frame == "TLS_GLOBAL"` (`core/manifest.py:177-180`) | `ContractError` (U) |
| 같은 공급 centerline 입력 digest 가 두 `source_assets` 에 있다 (증인, `dataset/materialize.py:862-864`) | claim 거부 (E). `--diagnostic` record 는 "axis not common" 을 적는다 |

U 는 `--diagnostic` 도 면제하지 않는다 (이 계약의 규칙; 선례 `docs/ROADMAP.md:1023,1025,1028`). 추출 축은 입력
digest 가 없어서 claim 경로에서 늘 거부된다. 실제로는 추출 축끼리 바이트가 달라서 U 단계에서 먼저 거부된다
(`core/centerline.py:199-233`).

**작업 흐름.**
* TLS_GLOBAL 축 파일 **하나**를 두 빌드에 모두 공급한다.
* 한 epoch 의 dataset `centerline.csv` 를 다른 epoch 의 입력으로 쓰지 않는다. `from_csv`→`to_csv` 는 첫
  왕복만 바이트를 바꾸고 두 번째부터는 같다 (Q6 probe: 2–4 번째 왕복은 바이트 그대로). 그래서 공급 파일 F 로
  빌드한 A 의 `centerline.csv` C_A 를 B 의 입력으로 쓰면, B 의 `centerline.csv` 도 C_A 와 같아 두
  `reference_axis_sha256` 이 같고 U 는 통과한다. 공급 입력 digest 가 sha(F) 와 sha(C_A) 로 달라 입력 증인 (E)
  에서 claim 이 거부된다 (`--diagnostic` record 는 "axis not common").
* A 를 공유 입력 없이 이미 빌드했다면 A 를 다시 빌드한다.
* C1 테스트가 고정하는 것은 "같은 공급 파일 → materialize → 바이트가 같은 `centerline.csv`" 다. 왕복 안정성이
  아니다.

**격자 identity (U).**
* `interval_m`·`thickness_m`·`angle_bins` 가 정확히 같아야 한다.
* frame 은 `TLS_GLOBAL` 이어야 한다.
* station 목록은 `EPS_M` (`eval/volume/coverage.py:54`) 안에서 같아야 한다. 비교는 series 필드와 도출된 station
  목록으로 한다. `parameters` dict 로 하지 않는다 (없는 키는 건너뛴다: `eval/sections/models.py:248-258`).
  `start_m=None` 과 `start_m=s_start` 는 같은 격자다.
* claim 경로에서 `thickness_m ≤ interval_m` 은 `check_claim_evidence` 가 이미 강제한다 (E,
  `eval/sections/build.py:190-200`).

**range 경계 (U, spec).** change·stability range 의 경계는 공통 격자의 station 이어야 하고 축 안이어야 한다. snap 은
없다. `EPS_M` 은 float 여유이지 허용치가 아니다 (Q7 probe: 격자 밖 경계는 coverage 를 영원히 불완전하게 만든다).

**validity 규칙.** `min_points=20`, `max_missing_bins=angle_bins//10` (`eval/sections/sections.py:84,90`) 은 code
commit 과 함께 `grid.validity_rule` 에 기록한다. threshold 로는 쓰지 않는다.

### 5.4 누수

1. 각 epoch 의 바뀌지 않은 `judge()` 가 `GEOMETRY_HOLDOUT` 과 `VOLUME_ACCURACY` 를 모두 줘야 한다. 아니면 claim
   거부 (P). reconstruction·novel_view 로 초기화된 epoch 는 diagnostic change 만 낸다. ARCHITECTURE:202 보다
   엄격하므로 ARCHITECTURE §14 에 기록한다.
2. slab containment (P). 모든 change·stability range 의 모든 station s 에서 [s − t/2, s + t/2] 가 epoch A 의
   holdout 구간 **하나** 안과 epoch B 의 holdout 구간 **하나** 안에 들어가야 한다. holdout 구간은 그 epoch 의
   holdout range 를 겹치거나 맞닿은 것끼리 `merge_intervals` (`eval/volume/coverage.py:62-71`) 로 합친 것이다 (맞닿은
   두 holdout range 의 합은 빈틈 없이 holdout 이다). 경계 비교는 `EPS_M` (`:54`) 여유로 한다. float 표현 여유이지
   허용치가 아니다. t 는 record 의 `thickness_m` 이다. slab 은 station ±t/2 를 표본으로 쓴다 (`eval/sections/sections.py:104-106`). `judge()` 의 containment
   (`eval/protocol.py:118-121`) 는 범위 끝만 보므로, 경계 station 의 slab 이 학습 chainage 를 반쯤 읽는 구멍이
   있다. 이 규칙이 그 구멍을 닫는다. 이것은 도출된 경계이고 지어낸 여유가 아니다.
3. change range 와 stability range 는 station 을 공유하지 않는다 (U, spec). change range 끼리도 같다. 두 range
   가 공통 격자 station 을 하나라도 함께 포함하면 (양 끝 포함, `EPS_M` 여유: `eval/volume/coverage.py:218` 과
   같은 포함 규칙) 거부하므로 겹침과 맞닿음 (한쪽 hi 와 다른 쪽 lo 가 `EPS_M` 안에서 같음) 이 모두 거부된다.
   경계는 station 이므로 (§5.3) 맞닿은 경계 station 은 두 range 에 모두 들고, 그 ΔA 가 change ΔV 에 적분되면서
   stability noise floor 에도 들어가며 그 slab 은 변화 patch 에 걸친다. 그래서 맞닿음을 허용하는
   `ranges_overlap` 의 엄격한 hi > lo (`eval/register/models.py:163-175`) 는 쓰지 않는다. 결과로 station 마다
   role·range_id 가 하나다 (§4.3).
4. datum support ∩ (holdout_A ∪ holdout_B ∪ change ∪ stability) = ∅ (U, spec).
5. 두 epoch 의 holdout 이 같을 필요는 없다. `require_same_holdout` (`eval/compare/paths.py:165-188`) 은 다시 쓰지
   않는다.
6. run 은 surface 를 거쳐서만 닿는다. spec 에 run 필드는 없고 (§4.1), run 경로는 `surface.parameters.run_dir`
   뿐이다 (`eval/surface/depth.py:386,451`). section record 가 kind `surface` 이고, 그 surface 가 디스크에 있고
   (`find_surface(point_path)`, `eval/sections/models.py:320-324` 와 같은 조건), `run_dir` 가 디렉터리이면
   (`eval/surface/depth.py:451-459` 와 같은 조건) run 에 닿는다. 그러면 그 run 을 자기 dataset 에 대해 `check_run`
   으로 확인하고 (U, `eval/surface/depth.py:212-239`. 비 SUCCEEDED 도 여기서 거부된다: `:221-225`), run 의
   `run_id` 가 surface 의 `run_id` 와 같아야 한다 (U).

   run 에 닿지 못하는 경우는 셋이다:
   * `raw_cloud` record. run 을 이름 붙일 수 없다 (`eval/sections/models.py:124-127`).
   * surface 가 디스크에 없는 surface record. `check_section_record` 는 이것을 건너뛰고 (`:320-324`), 따라갈
     `run_dir` 가 없다.
   * surface 는 있지만 그 `run_dir` 가 디렉터리가 아닌 record.

   이때 `EpochSide.compute = null` 이고 U 거부는 없다. `section_evidence` 는 반드시 거부된다 (E: `raw_cloud`·surface
   부재는 `eval/sections/build.py:186,202`, `run_dir` 부재는 `eval/surface/depth.py:445-449,452-459`). run 에
   의존하는 `chunked` (§5.7)·`method_identity`·`real_execution` 은 refused (P) 로 기록하고 (예외 class 는 §6),
   `--diagnostic` 은 계속한다.
7. section `point_sha256` 이 epoch 사이에 서로 달라야 한다 (U). 모든 kind 에 있으므로
   (`eval/sections/models.py:122-129`) 항상 비교한다. `run_id`·`surface_id` 도 서로 달라야 하지만 (U) 양쪽 모두
   non-null 일 때만 비교한다. `raw_cloud` source 는 둘 다 null 이고, null 끼리를 같다고 보지 않는다. reference
   section 이 있으면 그 `point_sha256` 도 서로 달라야 하고 (U), 각자 자기 dataset 에 대해 `check_section_record` 를
   통과해야 한다.
8. raw digest 서로소 (§5.1-4).

**remedy.** range 가 holdout 밖이면 그 range 를 덮는 holdout 으로 epoch 를 다시 빌드한다. 새 hash 가 생기고 아래
record 를 모두 다시 만든다. containment 규칙을 느슨하게 하지 않는다. `--diagnostic` 은 holdout 밖 range 도
계산하지만 record 에 "evaluated over training chainage" 를 적고 claim 은 `geometry_diagnostic` 이다.

### 5.5 측정량

**claim 측정량.**
* station 별 ΔA = A_B − A_A.
* 선언 change range 별 ΔV = ∫ΔA ds. 적분은 `plan_integration`·`finite_runs`·`segmented_integral` 에
  `max_step=interval_m` 으로 한다 (`eval/volume/coverage.py:193-277`). `diff_sections` 는 쓰지 않는다. V_A·V_B 도
  보고한다.
* 부호: Δ = B − A. 양수는 B 가 더 큰 단면을 가진다는 뜻이다 (굴착·overbreak·scaling).

**coverage.** range 마다 epoch 마다 `CoverageReport` 를 낸다. 기준은 선언 range 다. 공통 envelope 가 아니다
(`eval/change/change.py:80-82` 의 결함). claim 은 두 epoch 모두 완전한 coverage 를 요구한다 (E). coverage
threshold 는 없다 (`docs/ROADMAP.md:672-675`). 불완전하면 `ContractError` 이고, `--diagnostic` 은 선언 change
range 전체에서 차분된 segment 가 하나라도 있을 때만 내려간다. range 별 조건이 아니다. 선례도 요청 range 전체의
`segments` 로 판단한다 (`cli/eval_cmd.py:522-530`). 차분 span 이 없는 range 는 언제나 coverage 가 불완전하므로,
range 별로 읽으면 아래 null 은 record 에 나올 수 없다.

**null-not-zero.** 차분된 구간이 없으면 `delta_volume_m3 = null` 이다. 이 값은 다른 change range 에 차분 span 이
있는 `--diagnostic` record 에서 나온다.

**함께 보고 (적분하지 않음).**
* `a_only_intervals_m`·`b_only_intervals_m`: 공통 격자 위에서 한 epoch 만 valid 인 station 구간. station 목록은
  §5.3 에서 같아야 하므로 (U) 이 구간은 validity 차이로만 생긴다. 막장 전진·부분 재측량은 같은 격자로 자른 한
  epoch 의 station 이 invalid 로 나오는 형태로만 여기 나온다 (예: A 의 막장 너머 station). series 범위가 다르면
  station 목록이 달라 §5.3 에서 U 로 거부된다 (`core/centerline.py:144-151`, `eval/sections/models.py:280-305`).
  0 으로 채우지 않는다. change 에서 빠진 span 은 관측되지 않은 변화의 부호를 띠므로 "안전한 방향" 이 없다.
* epoch 별 `interpolated_bin_fraction`, station 별 `empty_bins`.

**입력.** `SectionRecord` 만 받는다. bare series 는 `ContractError` (U). claim 경로에서는 각 record 가 kind
`surface` 이고 depth_source 가 `minegs_render` 로 재도출되어야 하며, epoch 마다 change ∪ stability range 에 대해
`check_claim_evidence` 를 돈다 (E). `raw_cloud` record 는 여기서 거부되고 run 도 없으므로 (§5.4-6) `--diagnostic`
에서만 record 를 낸다. 가우시안 중심·raw PLY·mesh·TSDF 는 받지 않는다 (불변식 8).

**진단 추가 (claim 근거가 아니다):**
* (a) TLS reference change. 각 epoch 의 `reference_sections` (`raw_cloud`, 같은 격자) 로 ΔV_ref 와 ΔV_GS − ΔV_ref
  를 range 마다 낸다. label 은 "unbound reference". reference cloud 는 epoch 에 결속되어 있지 않다: e2e 에서는
  config PLY 이고 digest 만 기록하며 (`e2e/stages.py:691-706`), `raw_cloud` 점은 다시 hash 하지 않는다
  (`eval/sections/models.py:308-322`). raw-cloud→`source_assets` 결속이 생기기 전에는 gate 로 쓰지 않는다
  (§13 #9).
* (b) bin 별 radial Δr. 두 epoch 모두에서 관측된 (non-None) bin 만 쓰고, 보간된 bin 은 개수로 센다. label 은
  "radial about the axis, not wall-normal". `radii_m` 은 축 점에서 잰 bin 중앙값이기 때문이다
  (`eval/sections/sections.py:113-122`; `core/centerline.py:77-87`).

### 5.6 불확실성과 유의성

**noise floor (claim 에 필수).**
* spec 이 결과 전에 `stability_ranges_m` 을 선언한다. 이 range 는 두 holdout 안에 있고 (§5.4-2), change range
  와 station 을 공유하지 않고 (맞닿음 포함, §5.4-3), datum support 와 서로소이며 (§5.4-4), 두 epoch 모두 coverage
  가 완전해야 한다.
* 추정기 `stable_range_empirical_v1` 이 raw ΔA·n·평균·std (ddof=1, n<2 이면 null)·max|ΔA|·range 별 ΔV·미터당 ΔV
  를 저장한다.
* stability range 가 없으면 claim 거부 (P).

**정의되지 않은 항 (`undefined_terms`, 이름으로 기록).**
* frame 오차 전파 (§5.2: fit 이 없고 전파 모델도 없다)
* TLS 기기 모델 (E57 에는 registered/unregistered 상태뿐이다)
* station 간 상관

`None` 인 성분을 0 으로 다루지 않는다.

**유의성 gate.** 형태는 `GateVerdict` 이고 재도출된다. 규칙의 **형태**는 PO 결정이다 (§13 #2):
* 전파 모델
* 상관 처리
* 결정 규칙과 k
* 최소 안정 station 수·길이
* range 가 여러 개일 때 `family_size`
* 비검출을 결과로 볼지 거부로 볼지

Phase 7 은 규칙도 이름도 정하지 않는다. `ChangeThresholds.significance` 는 `None` 이어야 하고 (null 이 아니면 U),
check `significance_gate` 는 `undecidable` (P) 이며, `significance_verdict` 는 null 이다. 규칙이 정해지면 계약을
개정하고, 값은 claim 데이터가 아닌 pilot/calibration pair 에서 freeze 하고, ARCHITECTURE §14 에 기록한다
(`docs/PHASE3_CONTRACT.md:474-478`). calibration pair 에 이름이 오른 epoch 는 claim 데이터로 거부된다 (P).
이름이 올랐는지는 raw digest 를 주 키로 정한다: epoch 의 `raw_asset_sha256` 중 하나라도
`calibration.raw_asset_sha256` 에 있거나 `dataset_hash` 가 `calibration.dataset_hashes` 에 있으면 거부한다 (§4.2).
dataset hash 만으로 정하면 calibration epoch 를 다시 빌드해 claim 데이터로 되돌릴 수 있다 (§5.1-8). threshold 가
null 이면 calibration 목록이 없으므로 `calibration_excluded` 는 `undecidable` (P) 이다 (pass 가 아니다).

**부여 분기의 시험 경로.** 순수 `judge_change` 는 frame gate 와 유의성 gate 를 `GateVerdict` 입력으로 받는다.
제품 경로 (`load_epoch`→`judge_change`, `check_change_record`) 는 유의성에 항상
`GateVerdict(frozen=False, passed=False, reasons=[…])` 를 넘기고, frame gate 는 저장된 threshold 에서 도출한 것을
넘긴다. 표 테스트만 `frozen=True, passed=True` 를 직접 주입해 부여 분기를 확인한다 (§9, AD-1). 이 주입은
`ChangeThresholds` 나 `ChangePairRecord` 를 거치지 않고 record 로 쓰이지 않는다.

**물리적 타당성.** spec 의 range 별 `intent`·`expected_direction` 을 보고한다 (`observed_sign`,
`sign_consistent`). gate 로 쓰지 않고 크기 경계도 두지 않는다. 판정은 G2/G3 의 사람 검토다. "물리적으로 타당한 ΔV"
는 `docs/ROADMAP.md:923` 외에 정의된 곳이 없다.

**threshold 로 다시 쓰지 않는 것 (algorithm parameter):**
* `min_points=20`, `angle_bins//10` (`eval/sections/sections.py:84,90`)
* `EPS_M` (`eval/volume/coverage.py:54`)
* RANSAC 0.1 m, ICP 0.5 m (`eval/register/run.py:73,105`)
* `voxel_m`

**근거.** 변화가 없는 합성 쌍도 ΔV = −0.03884 m³ 이다 (Q10 probe). 연속 신뢰도를 지어내지 않는다는 선례가 있다
(`docs/PHASE4_CONTRACT.md:326-327`). 지금 z-test 형태나 비율 이름을 고정하면 검증되지 않은 모델을 미리 정하는
것이 된다. raw ΔA 를 저장하므로 나중에 freeze 될 규칙은 기존 record 에서 다시 도출할 수 있다 (저장된 ΔA 는
`check_change_record` 가 section record 에서 다시 계산해 대조한다, §4.3).

### 5.7 chunk epoch

* 어느 쪽 run 이든 `RunRecord.chunk` 또는 `RunRecord.chunk_id` 가 있으면 (`train/runner/base.py:172,233`)
  claim 경로는 `NotYetImplementedError` (exit 4) 다. `chunk_id` 도 보는 이유는 1.2→1.3 migration 이 legacy run
  의 `chunk` 를 null 로 두고 manifest plan 에서 온 `chunk_id` 만 남기기 때문이다 (`train/runner/base.py:157-161`).
  `--diagnostic` 은 계산하고 refusal 을 기록한다.
* 이 예외의 메시지는 언제나 "… is scheduled for Phase {phase} (docs/ROADMAP.md §3)." 이다 (`core/errors.py:33-38`).
  chunk epoch 는 예정된 phase 가 없는 non-goal 이므로 phase 문구를 명시한다:
  `NotYetImplementedError("chunked change epochs", "TBD; excluded from Phase 7 (docs/PHASE7_CONTRACT.md §13 #9)")`
  (선례 `train/backends/base.py:181`). C4 의 ROADMAP Phase 7 범위 줄 분할 (§1) 이 chunk epoch 를 NOT IMPLEMENTED
  로 적어 그 문구와 맞춘다 (불변식 11).
* run 에 닿지 못한 epoch (`compute = null`, §5.4-6) 는 chunk 인지 알 수 없다. 닿은 run 에 chunk 가 없고 한쪽
  `compute` 가 null 이면 `chunked` 는 refused (P) 로 기록하고, 예외 class 는 §6 이 정한다. 닿은 run 에 chunk 가
  있으면 위 bullet 대로 N 이다.
* stitched series 는 저장되지 않는 `SimpleNamespace` 라 (`chunks/compose.py:221-227`) `SectionRecord` 로 읽히지
  않는다. Phase 7 은 stitched section artifact 를 정의하지 않는다 (`docs/PHASE5_CONTRACT.md:46`; §13 #9).
* 두 epoch 에 같은 chunk plan 을 요구하지 않는다. plan 은 dataset 별이다.

### 5.8 계산 provenance

**계산 identity 는 `run.json` 에서 읽는다.** 읽는 run 은 §5.4-6 에서 `surface.parameters.run_dir` 로 닿은 run
이다. `rederive_depth_source` 도 같은 경로로 `check_run` 을 부른다 (`eval/surface/depth.py:451-465`). run
identity·fingerprint 는 report·workflow ledger 에서 읽지 않는다 (renderer 실행 flag 만 예외다, 아래). `compute` 의
`depth_manifest_id`·`renderer` 는 판정에 쓰지 않는 정보용 필드이고 surface 의 DepthManifest 에서 읽는다 (§4.3). 한쪽이라도
`compute` 가 null 이면 아래 조건을 판정할 run 이 없으므로 `method_identity`·`real_execution` 은 refused (P) 다
(예외 class 는 §6).

**claim 조건 (P).**
* method identity: `compare_execution.fingerprint` 에서 `{dataset_hash, depth_supervision artifact sha, chunk}` 를
  뺀 부분이 같아야 한다 (`eval/compare/execution.py:44-57`). 그 규칙도 그대로 따른다
  (`eval/compare/execution.py:99-104`): code 가 `unknown`·`-dirty` 가 아니고, `docker_digest` 가 non-null 이고
  같다. 같은 곳의 SUCCEEDED 조건 (`:105-106`) 은 P 조건이 아니다. §5.4-6 의 `check_run` 이 이미 U 로 강제한다
  (`eval/surface/depth.py:221-225`).
* runner 가 같아야 한다 (Local↔RunPod NOT VALIDATED, `docs/ROADMAP.md:896-899`).
* depth supervision 을 둘 다 쓰거나 둘 다 쓰지 않아야 한다.
* 실제 실행 flag 가 양쪽 모두 true 여야 한다. 없는 flag 는 false 다.
  * `real_gpu_training` = `real_gpu_evidence(run)` (`train/runner/base.py:572-581`).
  * `real_renderer_execution` 은 오늘 e2e ledger·report 에만 있다 (`e2e/stages.py:571`, `e2e/report.py:289`;
    `DepthManifest.renderer` 는 대체 renderer 도 shipped 이름을 쓴다: `tests/test_depth_render.py:111-126`).
    그래서 출처는 §4.4 처럼 내용으로 결속한 e2e report 하나이고, 없으면 false 다.

**오늘 CLI·기본 trainer 경로의 어떤 epoch 도 §5.8 을 통과할 수 없는 이유.**
* `real_renderer_execution` 의 출처는 결속된 e2e report 뿐이므로 (위), e2e 밖 run 은 언제나 false 다
  (`real_execution` refused). base 의 다른 소비자도 이 flag 를 e2e report 에서만 읽는다
  (`eval/compare/runs.py:254`, `eval/compare/paths.py:137-138`).
* e2e TRAIN 은 `RunnerConfig(runner=cfg.runner, native=cfg.native)` 만 만든다 (`e2e/stages.py:430`). image 가 없다
  (`RunnerConfig.image` 기본값 `""`, `train/runner/base.py:75`). 그것을 쓰는 것은 기본 trainer 다
  (`e2e/stages.py:432,469-480`; CLI `minegs e2e run` 은 trainer 를 주입하지 않는다, `cli/e2e_cmd.py:77`).
* docker run 은 digest 로 고정되지 않은 image 를 거부한다 (`train/runner/local.py:222-224`; RunPod 도 같다:
  `train/runner/runpod.py:159-165`).
* local `--native` run 은 digest 를 기록하지 않는다 (`train/runner/base.py:279-283`; RunPod worker 는 image 안에서
  돌아 기록한다: `train/remote/worker.py:116`). 그래서 기본 trainer 로 실행되는 e2e run 은 local `--native` 뿐이고
  `docker_digest` 가 null 이라 `method_identity` 가 refused 다 (`eval/compare/execution.py:103-104`).

따라서 §13 #4 의 e2e image-pin 수정은 e2e epoch 만이 아니라 CLI·기본 trainer 경로의 모든 claim 의 전제다.
library seam `Workflow.execute(trainer=…)` 는 이 진술에서 제외한다 (AD-10).

e2e 가 digest 고정 run 을 만들게 하는 수정은 pair evaluator 안에서 하지 않는다. base 의 `E2EConfig` 에는 TRAIN
stage 로 image 나 runner config 를 넘길 필드가 없다 (training 필드는 `profile`·`backend`·`runner`·`native`·
`depth_supervision` 이고 그중 TRAIN 의 `RunnerConfig` 에 들어가는 것은 `runner`·`native` 뿐이다,
`e2e/runner.py:76,108-114`, `e2e/stages.py:430`).
같은 branch 의 후속 단계 (실데이터 gate 준비; §12 의 C1–C4 가 아니다) 가 `E2EConfig.runner_config` 를 더해 e2e
TRAIN 이 digest 고정 image 로 학습할 수 있게 할 예정이다. 그것이 들어가도 열리는 것은 e2e epoch 가
`method_identity` 의 digest 조건과 `real_execution` 을 함께 만족할 가능성뿐이고, claim 은 여전히 이 절의 나머지
조건 (method identity·실제 실행 flag), §5.2 frame gate 와 §5.6 유의성 gate (Phase 7 에서 frozen 불가, §4.2) 에
막힌다 (§13 #4).

**갱신 (2026-12-09, 실데이터 gate 준비 commit `c305629`).** 위 필드가 들어갔다. 이 절의 다른 인용은 base
(`d0792f02`) 그대로다.
* 형태: `E2EConfig.runner_config: str | None = None`. runner config 파일 (`configs/runner/local.yaml` 형식) 의
  경로이고 `PATH_FIELDS` 에 들어 있어 e2e config 파일 기준 상대 경로로 풀린다 (`e2e/runner.py`).
* 검증: TRAIN stage 가 `RunnerConfig.load` 로 읽고, 파일의 `runner`·`native` 가 e2e config 의 값과 다르면
  `ContractError` 다. 비어 있으면 base 와 같은 `RunnerConfig(runner, native)` 를 쓴다 (`e2e/stages.py`
  `_runner_config`). docker 경로의 image 검증은 runner 가 한다 (`require_pinned_image`: tag·형식 오류·0 placeholder
  digest 를 거부한다).
* schema 처리: `SCHEMA_VERSION` 은 `"1.0"` 그대로다 (기본값이 있는 선택 필드). TRAIN fingerprint 입력에는 필드가
  설정된 경우에만 `runner_config` 가 들어가고, 읽은 `RunnerConfig` 중 계산과 장비를 정하는 항목
  (`TRAIN_IDENTITY_FIELDS`: `runner`·`native`·`image`·`gpus`·`gpu_types`·`gpu_count`) 만 담는다 (후속 review
  수정). 그래서 필드 없이 기록된 workflow 의 fingerprint 는 바뀌지 않고, digest 를 다시 고정하면 다른 run 이 된다.
* 이 문구 갱신은 그 commit 과 같은 commit 에 들어가지 못하고 후속 commit 에 들어갔다 (불변식 11 에서 벗어난 것을
  여기 적는다).
* 상태: 구현과 구조 테스트뿐이다. digest 고정 image 는 아직 빌드·고정된 적이 없고 (shipped config 는 0
  placeholder digest), 이 경로로 실제 GPU 학습을 한 기록은 없다. G2 전제 (ii) 는 코드로는 풀렸지만 실행으로
  확인되지 않았고, 전제 (i) (유의성 계약 개정) 는 그대로 남아 있어 Phase 7 에서 claim 은 여전히 없다.

## 6. CLI 와 exit code

```
minegs eval change-pair SPEC --out DIR [--diagnostic]
```

* `DIR/change_pair.json` 을 쓴다. 고정 이름이고 비교 명령의 관례를 따른다 (`cli/eval_cmd.py:681,760,782,840`).
  `--out` 은 필수다.
* write-once: 대상이 이미 있으면 `ContractError` (U). `dump_json` 은 덮어쓰므로 (`cli/_common.py:58-65`) 이 파일에
  쓰지 않는다.
* JSON 은 파일로만 쓰고 사람용 줄은 console 로만 낸다.
* `check_change_record` 는 library 다. CLI 를 둘지는 §13 #12.
* threshold 파일은 저장소에 두지 않는다.
* e2e stage 는 없다.

**판정 순서.** U check 는 아래 순서대로 돌고, 처음 실패한 U check 에서 record 없이 `ContractError` 다 (6 단계의
E check 뒤에 있는 7–9 단계의 U 도 같다). U 가 모두 통과한 뒤 E·P·N check 를 모두 계산한다. `--diagnostic` 이
없으면 아래 순서에서 처음 거부된 E·P·N check 의 class 로 예외를 내고, 메시지에 모든 refusal 을 나열한다. N 은
예외다: `NotYetImplementedError` 의 메시지는 `what`·`phase` 로만 만들어져 §5.7 문구로 고정되므로
(`core/errors.py:36-37`) 다른 refusal 은 메시지에 들어가지 않는다. 그때 refusal 전부는 `--diagnostic` record 의
`judgement.refusals` 에서 본다 (N 은 `--diagnostic` 에서 record 를 쓴다, 아래 표).

1. 출력 write-once (U)
2. spec·threshold 파일 형식 (U)
3. epoch 별 load: manifest, dataset hash, `config_hash` (`build_config_verified`), `check_section_record`
   (`section_record`) (U).
   section record 가 run 에 닿을 때만 (§5.4-6: kind `surface`, surface 가 디스크에 있고 `run_dir` 가 디렉터리)
   `check_run` (run 이 SUCCEEDED 가 아니면 여기서 `ContractError`, `eval/surface/depth.py:221-225`) 과 run 의
   `run_id` = surface 의 `run_id` (U), 그리고 spec 에 `e2e_report` 가 있으면 그 내용 결속
   (`e2e_report_binding`: `training.run_id`·`dataset.dataset_hash`·`reconstruction.surface_id` 셋 다 non-null
   이고 이 epoch 의 값과 같음, §4.4, U). 닿지 못하면 `compute = null` 로 두고 e2e report 는 읽지 않고 계속한다
4. pair identity: epoch 존재·id·dataset·raw digest·spec 기대값·역순 날짜 (U)
5. source·scale·registration·회전 (U)
6. 축 digest·frame (U), 입력 증인 (E)
7. 격자 (U)
8. spec range: 경계, station 공유 없음·서로소 (U)
9. point 서로 다름, 양쪽 non-null 인 run·surface id 서로 다름 (U)
10. chunk (N. 닿은 run 에 chunk 가 없고 한쪽 `compute` 가 null 이면 refused P, 아래)
11. 날짜 순서 판정 불가 (P)
12. epoch 별 protocol (P)
13. slab containment (P)
14. section claim evidence (E)
15. coverage (E)
16. stability 선언 (P)
17. frame gate (P)
18. 유의성 gate (P)
19. calibration 제외 (P)
20. method identity·runner (P)
21. 실제 실행 (P)

**run 이 없는 epoch.** 한쪽이라도 `compute` 가 null 이면 (§5.4-6) run 의존 check `chunked`·`method_identity`·
`real_execution` 은 refused (P) 로 record 에 남는다. 그렇게 compute null 때문에 거부된 check 는 위 순서에서 예외
class 를 정하지 않는다. 그 pair 에서는 14 단계 `section_evidence` (E) 가 반드시 거부되므로 (§5.4-6), 처음 거부된
check 는 나머지 check 에서 고른다. 그래서 run 에 닿지 못한 epoch (`raw_cloud`·surface 부재) 가 있는 pair 는 14
단계 앞에 다른 거부가 없으면 `ContractError` (2) 이고, `--diagnostic` 은 record 를 쓴다.

| class | 예외 | exit | `--diagnostic` |
|---|---|---|---|
| — (모든 check pass) | — | 0 | claim `change_volume`. Phase 7 제품 경로에서는 도달할 수 없다 (`significance_gate` 는 늘 undecidable, §4.2·§5.6). 순수 `judge_change` 표 테스트에서만 존재한다 (§9) |
| U identity·호환·결속·spec | `ContractError` | 2 | 면제 없음: exit 2, record 없음 |
| E 증거 (claim evidence, coverage, 축 입력 증인) | `ContractError` | 2 | record 작성, `geometry_diagnostic`, exit 0. coverage 는 선언 change range 전체에서 차분된 segment 가 하나라도 있을 때만 (§5.5) |
| P claim 미부여 | `ProtocolViolation` | 3 | record 작성, `geometry_diagnostic`, exit 0 |
| N chunk epoch | `NotYetImplementedError` | 4 | record 작성, `geometry_diagnostic`, exit 0 |

exit 대응은 `run_guarded` 그대로다 (`cli/_common.py:33-55`). `ProtocolViolation` 은 `ContractError` 가 아니다
(`core/errors.py:10-15`). eval volume 의 분리 방식을 따른다 (`cli/eval_cmd.py:462-485,505-510`).

## 7. Fail-closed 목록 (Phase 7 추가)

`ContractError` (2) 행 가운데 `--diagnostic` 의 동작을 따로 적지 않은 행은 U 다: `--diagnostic` 에서도 exit 2
이고 record 가 없다 (§6). E·P·N 행은 `--diagnostic` 에서 record 를 쓰고 exit 0 이다.

| 요청 | 결과 | check | 근거 |
|---|---|---|---|
| 한쪽 manifest 에 `capture_epoch` 없음 (TLS 빌더에 `capture_epoch` 를 주지 않음) | `ContractError` (2) | `epoch_declared` | §5.1-1 |
| 빈·공백 epoch id, 같은 epoch id | `ContractError` (2) | `epoch_ids_distinct` | §5.1-2 |
| 같은 `dataset_id` 또는 같은 재계산 `dataset_hash` | `ContractError` (2) | `dataset_distinct` | §5.1-3 |
| 이름 붙은 공유 입력 밖의 raw digest 공유, 또는 공유 입력을 뺀 raw digest 집합이 빔 | `ContractError` (2) | `raw_assets_disjoint` | §5.1-4 |
| spec 기대 id 와 manifest 불일치 | `ContractError` (2) | `spec_expectations` | §5.1-5 |
| A 의 날짜가 B 보다 늦음 | `ContractError` (2), 교환 없음 | `capture_order` | §5.1-6 |
| 날짜 없음·해석 불가·동률·naive/aware 혼합 | `ProtocolViolation` (3). `--diagnostic` 은 `order_basis="caller"` | `capture_order` | §5.1-6 |
| `source ≠ tls`, `scale.basis ≠ tls_pose`, registration 있음, 회전 ≠ I | `ContractError` (2) | `source_admissible` | §5.2 |
| `build_config.json` 없음 또는 `config_hash` 불일치. image-only (`from_sfm`)·`generate` dataset 은 여기서 (§6 3 단계) `epoch_declared`·`source_admissible` 보다 먼저 거부된다 | `ContractError` (2) | `build_config_verified` | §5.1-4, §5.2 |
| label·identity 선언·같은 `T_tls_from_local`·note·선언문을 frame 증거로 사용 | 절대 받지 않음 | — | §5.2 |
| frame gate threshold 없음 (오늘) | `ProtocolViolation` (3). diagnostic 은 "no frozen frame thresholds" | `frame_gate` = undecidable | §5.2 |
| spec 파일 형식 위반 (모르는 키, 필수 필드 없음, `lo ≥ hi`, Literal 밖 값) | `ContractError` (2) | `spec_file` | §4.1, §6 2 단계 |
| threshold 파일 `{}`·부분·오타·`significance` non-null | `ContractError` (2) | `thresholds_file` | §4.2 |
| `datum_support_ranges_m` 이 비어 있음, support 에 init 점 0 (둘 다 threshold 와 무관하게 refused, undecidable 보다 먼저), frozen gate 불통과 | `ProtocolViolation` (3). `--diagnostic` 은 record 작성 (통계 null) | `frame_gate` | §5.2 |
| `reference_axis_sha256` 불일치, `CenterlineRef.frame ≠ TLS_GLOBAL` | `ContractError` (2) | `axis_common` | §5.3, §6 6 단계 |
| 공급 centerline 입력 digest 가 양쪽에 같게 있지 않음 (추출 축 포함) | `ContractError` (2). diagnostic 은 "axis not common" | `axis_input_witness` | §5.3 |
| bare `SectionSeries`, 자기 dataset 에 대한 `check_section_record` 실패 (dataset id·hash, 축 sha, surface 결속 등) | `ContractError` (2) | `section_record` | §5.5, §5.3, §6 3 단계 |
| 격자 불일치 (interval·thickness·bins·station 목록) | `ContractError` (2) | `grid_identical` | §5.3 |
| station 이 아닌 range 경계, 축 밖, change·stability 또는 change 끼리 station 공유 (겹침·맞닿음), support 가 holdout·change·stability 와 겹침 | `ContractError` (2) | `spec_ranges` | §5.3, §5.4 |
| 같은 `point_sha256` (reference 포함), 양쪽 모두 non-null 인데 같은 `run_id`·`surface_id`, 닿은 run 이 `check_run` 실패 (`run.json` 없음·비 SUCCEEDED·자기 dataset 이 아님), surface 의 `run_id` 와 다른 run | `ContractError` (2) | `distinct_runs`, `run_binding` | §5.4-6,7 |
| run 에 닿은 epoch 의 e2e report 에서 `training.run_id`·`dataset.dataset_hash`·`reconstruction.surface_id` 중 하나라도 null 이거나 이 epoch 의 값과 다름 | `ContractError` (2) | `e2e_report_binding` | §4.4, §6 3 단계 |
| run 에 닿지 못함 (`raw_cloud` section, surface 부재, surface 의 `run_dir` 없음) | `compute = null`. `chunked`·`method_identity`·`real_execution` 은 refused (P) 로 남지만 예외 class 를 정하지 않는다 (닿은 쪽 run 에 chunk 가 있으면 `chunked` 는 N, §5.7). `section_evidence` (E) 로 `ContractError` (2). `--diagnostic` 은 record 작성 | `chunked`·`method_identity`·`real_execution` | §5.4-6, §6 |
| chunk 에 묶인 run (`chunk` 또는 legacy `chunk_id`, run 에 닿은 경우) | `NotYetImplementedError` (4) | `chunked` | §5.7 |
| 한 epoch 의 `judge()` 가 `GEOMETRY_HOLDOUT`·`VOLUME_ACCURACY` 를 주지 않음 | `ProtocolViolation` (3) | `epoch_protocol` | §5.4-1 |
| slab [s − t/2, s + t/2] 가 어느 epoch 의 holdout 구간 (겹치거나 맞닿은 range 를 합친 것) 하나 안에 없음 (`EPS_M` 여유) | `ProtocolViolation` (3) | `slab_containment` | §5.4-2 |
| `raw_cloud`·`external_unverified`, 재도출 불가 depth_source, surface 부재, 재절단 불일치, 두께 > 간격 | `ContractError` (2). `--diagnostic` 은 record 작성. `raw_cloud`·surface 부재는 run 도 없다 (`compute = null`, §5.4-6) | `section_evidence` | §5.5, §5.4-6 |
| change·stability range 의 coverage 불완전 (격자 위 경계 사이의 invalid·누락 station. 격자 밖 경계는 여기 닿지 않고 8 단계 `spec_ranges` (U) 에서만 거부된다) | `ContractError` (2). `--diagnostic` 은 선언 change range 전체에서 차분된 segment 가 하나라도 있을 때만 record 작성 (range 별 아님, `cli/eval_cmd.py:522-530`). 하나도 없으면 `--diagnostic` 에서도 exit 2, record 없음 | `coverage_complete` | §5.5 |
| 한 change range 에 차분된 구간 없음 | 그 range 의 `delta_volume_m3 = null`, 0.0 아님 (다른 range 에 차분 span 이 있는 `--diagnostic` record) | — | §5.5 |
| stability range 없음 | `ProtocolViolation` (3) | `stability_declared` | §5.6 |
| 유의성 규칙 없음 (Phase 7 전체) | `ProtocolViolation` (3) | `significance_gate` = undecidable | §5.6 |
| calibration 에 이름 있는 epoch (raw digest 가 `calibration.raw_asset_sha256` 과 겹침, 또는 `dataset_hash` ∈ `calibration.dataset_hashes`) | `ProtocolViolation` (3) | `calibration_excluded` | §4.2, §5.6 |
| threshold 없음 (calibration 목록 없음) | `ProtocolViolation` (3) | `calibration_excluded` = undecidable | §4.2 |
| 방법 불일치, `unknown`·`-dirty` code, null digest, runner 다름, depth supervision 한쪽만 | `ProtocolViolation` (3), 차이 키 나열 | `method_identity` | §5.8 |
| 실제 실행 flag 없음·false (양쪽 중 하나라도) | `ProtocolViolation` (3) | `real_execution` | §5.8 |
| 출력 파일이 이미 있음 | `ContractError` (2) | `output_write_once` | §6 |
| 저장된 증거·threshold 와 다시 연 artifact (manifest·section·surface·`run.json`·e2e report) 에서 재도출되지 않는 claim·verdict, 다시 읽은 section record·`init_points.ply` 에서 다시 계산한 값과 다른 측정값 (station ΔA·range ΔV·coverage·stability·`DatumCheck` 통계), stale hash·section, 다시 열 수 없는 artifact | `ContractError` (library `check_change_record`. §13 #12 의 기본값대로 CLI 가 없으므로 exit code 도 없다) | — | §4.3 |
| `judge(manifest)` 가 `Protocol.CHANGE`·`Claim.CHANGE_VOLUME` 을 냄 | 일어나지 않음. `require(m, CHANGE_VOLUME)` 은 여전히 `ProtocolViolation` | — | AD-2 |

## 8. 오늘의 진단용 `eval change` 처리

### 8.1 base 의 실제 동작

| 항목 | 동작 | 근거 |
|---|---|---|
| 입력 | `SectionRecord` 또는 bare series, dataset 없음 | `cli/eval_cmd.py:598-603` |
| 축 검사 | record 끼리만, 문자열만, 둘 다 bare 면 label "centerline", 한쪽 bare 면 record 의 축을 그대로 보고 | `cli/eval_cmd.py:607-614` |
| 격자 검사 | `interval_m` 같음과 공통 chainage ≥ 2 뿐. thickness·bins·frame 이 달라도 계산 (Q8 probe ΔV 4.0) | `eval/change/change.py:45-50` |
| station 짝짓기 | `np.round` 교집합 + `round` dict. 반올림 경계에서 `KeyError` (exit 1) | `eval/change/change.py:48-52` |
| ΔV | gap-safe `segmented_integral`. 차분 구간이 없으면 0.0 | `eval/change/change.py:66`; `eval/volume/coverage.py:271-277` |
| missing | 공통 envelope 안에서만 | `eval/change/change.py:80-82` |
| claim | `claim: str`, 로드 시 `change_volume` 허용 | `eval/change/change.py:39` |
| epoch label | CLI 문자열 (ep1/ep2). 같은 label 도 받고 (probe: `--epoch-a x --epoch-b x` → exit 0, 고정 테스트 없음), 같은 파일 두 번도 받는다 (`tests/test_section_volume.py:984-989`, label 은 기본값 ep1/ep2) | `cli/eval_cmd.py:586-587` |
| 출력 | `--out` 없으면 JSON 과 console 줄이 같은 stdout | `cli/_common.py:14,58-61` |
| exit | 0, 2, 또는 1. exit 1 은 `MinegsError` 가 아닌 예외의 traceback 이다: 반올림 경계의 `KeyError` (§8.3-3 에서 제거) 와 깨진 JSON 입력의 `JSONDecodeError` (`load_structured` 를 감싸지 않는다, `eval/sections/models.py:190`; probe exit 1). 3·4 경로 없음 | `cli/_common.py:33-55` |

### 8.2 유지하는 것

* dataset 을 받지 않는 명령이다.
* 결과는 영구 `geometry_diagnostic` 이다.
* bare 입력을 받는다 (`tests/test_section_volume.py:311-318`).
* 같은 입력 파일을 두 번 받는다 (`tests/test_section_volume.py:984-989` — 거부하지 않는다).
* 한 epoch 에만 있는 station 은 gap 이다 (`tests/test_section_volume.py:957-968`).
* 축 문자열이 다르면 exit 2 다 (`tests/test_section_volume.py:971-981`).
* 동일 series 의 ΔV 는 0 이다 (`tests/test_eval.py:44-49`).
* 간격이 다르면 `ContractError` 다 (`tests/test_eval.py:179-195`).

### 8.3 강화 (C1, 각각 회귀 테스트)

1. `ChangeReport.claim: Literal["geometry_diagnostic"]`. 로드된 `change_volume` 은 validation error 다.
2. `delta_volume_m3: float | None`. 차분 구간이 없으면 null 이다. console 줄 (`cli/eval_cmd.py:615-616` 의
   `{rep.delta_volume_m3:+.2f}`) 도 None 을 처리한다. 지금 형식에 None 이 들어가면 `TypeError` (exit 1) 이므로,
   null 은 숫자로 적지 않는다 (예: `ΔV = n/a`).
3. station 짝짓기는 한 번의 반올림 (`np.intersect1d(..., return_indices=True)`) 으로 한다. `intersect1d` 는 같은
   key 로 반올림되는 station 중 첫 번째만 조용히 남기므로 (probe: `[0, 1, 1.0000001, 2]` 대 `[0, 1, 2]` → index
   `[0, 1, 3]`, 오류 없음), 짝짓기 전에 각 series 를 검사한다. `_stations` 의 중복 station 규칙 (`EPS_M` 안,
   `eval/volume/coverage.py:159-178`, 거부 `:167-174`) 과, 그 규칙을 통과해도 같은 반올림 key 를 갖는 두
   station 이 있으면 `ContractError` 다. `EPS_M` 은 1e-9 이므로 (`:54`) 1.0 과 1.0000001 은 `_stations` 를
   통과하고 key 만 같다 (probe). 오늘의 `round` dict (`eval/change/change.py:51-52`) 도 뒤 station 을 조용히 고른다
   (probe: 이런 입력에서 exit 0). 반올림 경계 입력의 결과는 정상 차분이거나 `ContractError` 이고, `KeyError`
   (exit 1) 는 없다.
4. `thickness_m`·`angle_bins`·series `frame` 이 다르면 `ContractError` 다.
5. record 두 개면 문자열과 함께 `reference_axis_sha256` 도 비교한다.
6. 한쪽이라도 bare 면 `axis_checked=False` 이고 console 에 그렇다고 적는다. 어느 쪽 축도 빌려 보고하지 않는다
   (그때의 `reference_axis` 값은 C1 에서 정해 §12 에 기록한다).
7. 같은 epoch **label** 은 거부한다. 같은 파일은 거부하지 않는다.
8. `diff_sections` 는 pair kernel 과 같은 gap 규칙 함수를 쓴다 (적분기는 하나).
9. CLI 안내문은 확인하지 않은 pair 조건 전부를 나열하고 `eval change-pair` 를 가리킨다.

### 8.4 같은 PR 에서 고칠 문서 (불변식 11)

* `docs/ROADMAP.md:690-691` (축 거부 문구의 범위) 과 `:698-700` ("아무것도 대조하지 않고" → 실제 검사 범위).
* `docs/ROADMAP.md:1033` (record 끼리, digest·문자열, bare 면 생략).
* `README.md:611-614`, `README.md:776`.
* `docs/ARCHITECTURE.md:193`: diagnostic 명령은 `scale.basis` 없이 돌 수 있고, claim 경로는 `tls_pose` 를 확인한다.
* `eval/change/change.py:3-5` docstring: "same" 을 이 계약의 조건 목록으로 바꾼다.

C0 commit 에서 먼저 한 것: `docs/ROADMAP.md` (축 거부 문구, "아무것도 대조하지 않고") ·`README.md` ·
`docs/ARCHITECTURE.md` (scale.basis 문장) 의 문구를 **base 의 실제 동작** 에 맞게 고쳤다 (불변식 11). C1 은 동작을
바꾸는 PR 에서 이 문구들을 다시 고친다.

## 9. negative tests (planned)

**판정 단언 규칙.** `significance_gate` 는 Phase 7 내내 undecidable 이고 `frame_gate` 도 threshold 없이는
undecidable 이므로, exit 3 은 어느 P check 가 거부했는지 말하지 않는다 (6·10·14·15 단계의 E·N check 가 모두
통과한 pair 에서는 대상 check 가 통과해도 exit 3 이다). 그래서 아래에서 P check (exit 3) 를 겨냥한 테스트는
`--diagnostic` 으로 record 를 쓰고, `judgement.checks` 에서 대상 check 가 `refused`·`undecidable` 중 기대한 status
이고 그 밖의 E·P·N check status 가 기준 fixture 와 같음을 먼저 단언한다. exit code 단언은 그 다음이다. 14·15
단계의 E check (exit 2) 를 겨냥한 테스트도 같은 방식으로 대상 check 를 확인한다. 그 앞의 E·P·N check (6·10–13
단계, 10 은 exit 4) 가 먼저 거부하면 exit code 가 대상 check 를 말하지 않기 때문이다. `--diagnostic` 도 record 를
쓰지 않는 경우 (§5.5 의 차분 segment 없음) 는 예외 메시지의 refusal 목록 (§6) 에서 대상 check 이름을 단언한다.

**기준 fixture.** 16–21 단계 check 를 겨냥해 exit 3 을 단언하는 테스트 (아래 `stability_ranges_m: []`, report
없음 등) 는 6·10–15 단계가 통과하는 surface pair 를 기준으로 한다: G1c 처럼 e2e (`Workflow.execute`, stand-in
trainer, `TunnelDepthRenderer`) 로 만든 claim-capable `minegs_render` surface 의 section record 이고, 날짜 순서가
정해지며, holdout 이 change·stability range 를 slab 범위까지 덮고, 두 epoch 의 coverage 가 완전한 pair 다 (§10
G1c). 테스트는 먼저 그 기준 pair 의 `--diagnostic` record 에서 6·10–15 단계 check 가 pass 임을 단언한다.
G1a·G1b 의 `raw_cloud` pair 를 기준으로 쓰면 14 단계 `section_evidence` 가 늘 거부하므로 (§5.4-6) 16 단계 이후를
겨냥한 테스트의 non-diagnostic exit 는 2 다. 그 기준에서는 exit 2 (`section_evidence`) 를 단언하고 대상 check 는
`--diagnostic` record 로만 확인한다.

**기존 고정, 그대로 green.**
* `tests/test_eval.py:29-41`, `:44-49`, `:179-195`
* `tests/test_cli.py:31-40`
* `tests/test_section_volume.py:311-318`, `:957-968`, `:971-981`, `:984-989`

**epoch.**
* staging fixture 경로 (`tests/conftest.py:62-112`) 로 서로 다른 staging seed·`dataset_id` 의 dataset 을
  `build_dataset` 으로 두 번 빌드하고 둘 다 `capture_epoch: {id: ep1}` → `epoch_ids_distinct` 거부 메시지, exit 2.
  fixture 의 `calibration_small` 은 seed 0 tree 에서 잰 것이라 다른 seed 의 빌드에 쓰면 빌더가 거부하므로
  (`tests/conftest.py:74-82,97`; `dataset/materialize.py:143-150` → `dataset/cameras.py:303-309`) camera 설정은
  §10 생성기 확장의 규칙을 따른다.
* `core/synthetic.py::generate` dataset 한쪽 → `build_config.json` 이 없어 3 단계 `build_config_verified` 거부,
  exit 2 (별도 테스트). U 는 즉시 거부이므로 이 dataset 으로는 4 단계의 epoch id check 에 닿지 않는다.
* 한쪽 `capture_epoch` None → exit 2, `--diagnostic` 에서도.
* id `''`·`'  '` → 거부.
* dataset 은 다르고 id 가 같음 → 거부.
* 같은 dataset 디렉터리를 양쪽에 → 거부.
* 같은 staging tree (같은 seed) 를 `ep1`/`ep2` 로 두 번 빌드 → raw digest 거부.
* 한쪽 manifest 의 `source_assets` 에 이름 붙은 공유 입력만 남김 → 4 단계 `raw_assets_disjoint` 의 빈 비교 집합
  거부, exit 2. `manifest.json` 은 dataset hash 안이므로 (`train/runner/base.py:33-44`) fixture 는 manifest 를 고친
  뒤 그 epoch 의 section record 를 고친 dataset 에 대해 다시 자른다 (예: `raw_cloud`. surface record 는 그 surface·run
  이 옛 hash 에 묶여 있다). 고치기 전에 자른 section 은 3 단계 `check_section_record` 의 `dataset_hash` 에서 먼저
  거부된다 (`eval/sections/models.py:224-229`). 그 경우도 3 단계 거부로 고정한다.
* 날짜 `2026-03-01`(A)/`2026-01-01`(B) → exit 2, 교환 없음.
* 날짜 없음·`yesterday`·같은 날 (date-only)·naive/aware 혼합 → exit 3. `--diagnostic` 은 `order_basis="caller"`.
* 같은 날 서로 다른 시각 (둘 다 aware) → 순서 통과.
* spec 의 `expected_epoch_id` 불일치 → exit 2.
* `dataset_id` 가 `*_ep2_*` 인데 manifest 가 `ep1` → `ep1` 로 읽음.

**frame.**
* image-only (`from_sfm`) dataset 한쪽 → 3 단계 `build_config_verified` 거부, exit 2 (`build_config.json` 이
  없다. `epoch_declared`·`source_admissible` 보다 먼저다, §5.1-4).
* `explicit_transform` 으로 빌드한 dataset 의 `build_config.json` 에서 `config.source_frame.T_tls_from_source` 수정
  → `config_hash` 불일치 exit 2. `explicit_identity` fixture (`tests/conftest.py:96`) 로는 만들 수 없다: 그
  `config.source_frame.T_tls_from_source` 는 null 이어야 하고 (`dataset/build_config.py:53-57`), 파일 안의
  `T_tls_from_source` 는 config_hash 밖의 `frames` 사본뿐이다 (`dataset/materialize.py:701-703,726`,
  `dataset/frames.py:45-52`).
* `frames.T_tls_from_source`·`frames.T_tls_from_local`·최상위 `initialization` 만 수정 (config_hash 밖) → 거부 없음,
  record 값이 바뀌지 않음 (읽지 않음). `EpochSide.T_tls_from_source` 와 `sampling` 의 `voxel_m`·`max_points` 는
  `config` 블록에서만 읽는다 (§4.4, §5.2).
* 양쪽 `explicit_identity` + threshold 없음 → claim 없음, `frame_gate` undecidable.
* threshold `{}`·부분·오타·`significance` non-null → exit 2.
* support 에 init 점 없음 → 거부.
* `datum_support_ranges_m: []` → `frame_gate` refused (P, threshold 를 주어도). `--diagnostic` record 의
  `b_to_a`·`a_to_b` 통계는 null.
* `sim3_to_tls`·`known_target`·scale 없음 → `source_admissible` 거부, exit 2. TLS 빌더는 늘 `tls_pose` 를 쓰고
  (`dataset/materialize.py:772`) `from_sfm` dataset 은 3 단계에서 먼저 거부되므로, fixture 는 빌드한 TLS
  manifest 의 `scale` 을 고친 뒤 그 dataset 에 대해 section 을 다시 자른다. 고치기 전에 자른 section 은 3 단계
  `check_section_record` 의 `dataset_hash` 에서 먼저 거부된다 (`eval/sections/models.py:224-229`). 그 경우도
  3 단계 거부로 고정한다.

**축·격자.**
* 각자 추출한 축 (문자열 같고 sha 다름) → exit 2.
* 같은 공급 파일 → digest 같음, 통과. "같은 입력 → 바이트가 같은 `centerline.csv`" 회귀.
* 한쪽 dataset `centerline.csv` 를 다른 쪽 입력으로 (공급 파일은 첫 왕복이 바이트를 바꾸는 것) → 축 sha 는 같아
  U 통과, 입력 증인 거부로 exit 2 (E). `--diagnostic` 은 record 작성 ("axis not common").
* bare series → exit 2.
* thickness·bins·interval 다름, station 0.25 m 어긋남 → exit 2.
* range 경계가 격자 밖 → exit 2, snap 없음.

**누수.**
* B 가 reconstruction protocol → exit 3.
* holdout 끝 station 의 slab 이 학습 chainage 로 나감 → exit 3 (range 끝 containment 만으로는 통과하는 경우).
* change range 가 B 의 holdout 밖 → exit 3, `--diagnostic` 은 "evaluated over training chainage".
* change ∩ stability, change·stability 가 경계 station 에서 맞닿음, change range 끼리 맞닿음, support ∩ holdout →
  exit 2.
* 같은 surface·run·surface `point_sha256` 를 양쪽에 → CLI 는 3 단계에서 exit 2 (`check_section_record`·
  `run_binding`). section record·surface·run 은 각자 자기 dataset 에 묶이므로 (`eval/sections/models.py:219-223,326`,
  `eval/surface/depth.py:212`) CLI 에서는 9 단계 `distinct_runs` 에 닿지 않는다. `distinct_runs` 자체는
  `judge_change` 표 테스트에서 고정한다.
* 양쪽 `raw_cloud` (run·surface id 둘 다 null): null 끼리로 거부하지 않는다. `point_sha256` 이 다르면 이 check 는
  통과하고, 같으면 `distinct_runs` exit 2 (raw cloud 하나를 두 dataset 에 대해 각각 자를 수 있으므로 CLI 에서
  닿는다).
* 디스크에 있는 surface 의 run 에서 `run.json` status 를 SUCCEEDED 가 아니게 고침 → `check_run` exit 2,
  `--diagnostic` 에서도 record 없음.
* surface 의 `run_dir` 에 다른 run 을 둠 → exit 2.
* surface record 의 surface 를 지움 → load 는 `check_run` 없이 통과, `compute = null`, `section_evidence` 거부로
  exit 2. `--diagnostic` 은 record 를 쓰고 `chunked`·`method_identity`·`real_execution` 이 refused 다.

**측정.**
* `raw_cloud` record → claim 거부 (`section_evidence`, exit 2), `compute = null`, run 의존 check refused.
  `--diagnostic` 은 `geometry_diagnostic` 기록.
* `surface.json` 의 depth_source 만 고침 → 재도출 거부.
* `area_m2` 수정 → `check_claim_evidence` 거부.
* A 에서 invalid station 이 change range 안 → exit 2. `--diagnostic` 은 차분 span 만의 ΔV 와 gap 을 보고.
* change range 둘 — 하나는 차분 span 이 있고 하나는 없음 → `--diagnostic` record 에서 뒤 range 의
  `delta_volume_m3` = null (0.0 아님). 어느 change range 에도 차분 span 이 없으면 `--diagnostic` 에서도 exit 2,
  record 없음 (§5.5).
* 같은 격자로 잘랐고 change range 안에서 A 의 막장 너머 station 이 invalid (막장 전진) → coverage 불완전으로
  exit 2. `--diagnostic` 은 `b_only_intervals_m` 을 보고하고 적분하지 않는다 (§5.5).
* 한쪽 series 를 다른 `end_m` 으로 자름 (station 목록 다름) → exit 2 (격자, U).
* radial Δr 는 양쪽 관측 bin 만 씀.
* reference 두 쪽이 같은 `point_sha256` → `distinct_runs` exit 2 (CLI 에서 닿는다).
* 굴착 (Δr > 0) 이 나중 epoch → 양수 ΔV.
* `stability_ranges_m: []` → `stability_declared` refused (P, surface 기준 fixture 에서 exit 3. 위 판정 단언
  규칙대로 `--diagnostic` record 에서 확인. `raw_cloud` 기준이면 exit 2).

**계산.**
* git_commit 다름, `-dirty`, `unknown`, digest None, profile 다름, runner local/runpod, depth supervision 한쪽만 →
  각각 따로 거부 (`judge_change` 표 테스트).
* e2e report 의 `run_id`·`dataset_hash`·`surface_id` 중 하나가 null 이거나 다름 → `e2e_report_binding` exit 2,
  `--diagnostic` 에서도 record 없음 (U, §6 3 단계).
* report 없음 → `real_renderer_execution` false → exit 3 (surface 기준 fixture, 위 판정 단언 규칙. run 에 닿아야
  하므로 `raw_cloud` 기준은 쓸 수 없다).
* `RunRecord.chunk` → exit 4, `--diagnostic` 기록. `chunk` 는 null 이고 `chunk_id` 만 있는 1.2 legacy
  `run.json` → exit 4. fixture 는 surface 가 디스크에 있어 run 에 닿아야 한다 (§5.4-6). 닿지 못하면 chunk 를 알
  수 없다.

**record.**
* 출력 파일 존재 → exit 2.
* spec 에 모르는 키·필수 필드 없음·`lo ≥ hi`·`intent` 오타 → `spec_file` exit 2, `--diagnostic` 에서도 record 없음.
* `claim` 을 `change_volume` 으로 고친 record, 다시 도출한 verdict 가 바뀌도록 저장된 threshold 를 고친 record
  (verdict 를 바꾸지 않는 수정은 잡히지 않는다, §4.3), 기록 뒤 dataset 재빌드 → `check_change_record` 거부.
* `judge_change` granted 분기: 순수 `judge_change` 에 test-only frozen `GateVerdict` (frame·유의성) 를 직접 넘기고
  모든 조건 true → 부여. `ChangeThresholds`·`check_change_record` 는 거치지 않는다 (`significance` 가 null 이어야
  하므로 그 경로로는 부여될 수 없다, AD-1). 조건 하나씩 뒤집기 → 각각 거부 (check 당 테스트 하나). 유의성 규칙은
  만들지 않는다 (§5.6).
* 제품 경로 회귀: test 전용 frame threshold 를 준 `--diagnostic` 실행의 record 에서 `significance.gate.frozen` 이
  false 이고 `significance_gate` 가 undecidable 이다 (제품 경로는 유의성 gate 를 늘 `frozen=False` 로 만든다, §5.6).
  그 record 의 `significance.gate` 를 `frozen=True, passed=True` 로 고친 사본 → `check_change_record` 거부 (재도출
  불일치).
* `stability.delta_area_m2` 의 값 하나, 또는 `datum_check.b_to_a.p90_m` 을 고친 record → `check_change_record`
  거부 (다시 계산한 측정값과 불일치, §4.3. threshold 를 준 record 에서 p90 수정이 `frame_gate` verdict 를 바꾸는
  경우와 바꾸지 않는 경우 모두).
* `check_change_record` 가 다시 여는 artifact (§4.3) 하나를 지우거나 고침 → 거부. e2e report 를 finalise 처럼
  다시 써도 (`generated_at`·stage 행·`created_at` 만 바뀜) 내용 결속이 같으면 통과.
* calibration 에 raw digest 가 오른 epoch 를 다시 빌드 (새 hash, 같은 E57) → `calibration_excluded` refused.

**`eval change` (§8.3).**
* `ChangeReport.model_validate(claim='change_volume')` → 실패.
* chainage 12.0000005… → `KeyError` 아님.
* 한 series 에 같은 반올림 key 의 station 둘 (예: 1.0 과 1.0000001) → exit 2 (오늘은 exit 0 으로 하나를 조용히
  고른다, §8.3-3).
* 공통 station ≥ 2 인데 인접한 유효 쌍이 없음 → `delta_volume_m3` null, console 은 ΔV 를 숫자로 적지 않음, exit 0
  (오늘은 `ΔV = +0.00`, §8.3-2).
* thickness 0.5/3.0·bins 4/8 → exit 2.
* series `frame` `TLS_GLOBAL`/`LOCAL_METRIC` → exit 2 (오늘은 exit 0, §8.3-4).
* record 두 개, 문자열 같고 sha 다름 → exit 2.
* record + bare → exit 0, `axis_checked=False`, 안내문.
* 안내문이 확인하지 않은 pair 조건을 모두 나열하고 `eval change-pair` 를 가리킴 (§8.3-9).
* 같은 label → exit 2.
* 같은 파일 두 번 + 다른 label → exit 0 (고정 유지).

## 10. 합성 known-change fixture 와 G1 구조 gate

**gate 대응.** ROADMAP §2 (`docs/ROADMAP.md:42-47`) 를 따른다. Phase 7 gate 줄 (`docs/ROADMAP.md:922-923`) 의
"G2/G3" 표시는 C4 에서 다시 붙인다.
* **G1** (CI, 합성): §9 의 negative test 전부와 아래 G1a·G1b·G1c·표 테스트·회귀. G1 은 이것이 전부다. G1 의
  known-change 복원은 pair evaluator 의 산술·결속 복원이다 (G1a: TLS scan 에서 자른 `raw_cloud` section 위 ΔV =
  이산 truth). 재구성 (GS surface) 을 거친 known-change 복원은 G1 이 아니다 (G1c 는 stand-in trainer·대체 renderer
  라 ΔV 를 단언하지 않는다). ROADMAP gate 줄의 "합성 known-change 데이터셋에서 ground truth 복원" 은 C4 에서 이
  둘로 나눠 표시한다 (§12.1).
* **G2** (사람, 실데이터): 실제 반복 TLS 측량에서 frozen gate 로 판정한 안정 구간의 안정성, 사전 등록한 intent
  에 대한 ΔV 의 사람 타당성 검토, digest 고정 image, claim 과 다른 calibration pair, 합성 또는 실제 known-change 의
  재구성 경로 복원 (실제 GPU 학습이 필요하다, `docs/ROADMAP.md:44`). 구현 밖의 전제 둘은 §11 에 적는다.
* **G3**: multi-epoch benchmark (`docs/ROADMAP.md:45`).

G2·G3 는 PENDING / NOT VALIDATED 다. G1 을 구현했다고 validation 이 되지는 않는다 (불변식 12).

**생성기 확장** (`core/synthetic_staging.py`). 실제 materialize 경로가 `source_assets`·`capture_epoch`·축 digest
를 그대로 거치게 하려고 staging 쪽을 확장한다.
* `StagingSpec.wall_changes: tuple[WallChange, ...] = ()`. `WallChange(s_lo, s_hi, theta_lo, theta_hi,
  delta_r_m)` 는 full circle 과 sector 를 모두 받는다. `sample_wall` 의 반경 (`:123`) 에서 적용한다. rng 추출
  순서 (`:119-120,126`) 를 바꾸지 않으므로 기본값이면 점이 바이트 그대로다. 회귀 테스트는 `wall_changes=()` 의
  `points_source.xyz` 와 scan PLY 바이트를, 기존 식 (`:119-126`) 을 테스트 안에서 그대로 계산한 점과 그 점으로 쓴
  PLY 바이트와 비교한다.
  `git_commit()`·tool 버전이 들어가는 JSON artifact (`ProvenanceRecord`, `:217-221`) 는 commit 마다 바뀌므로
  비교하지 않는다.
* `StagingResult.known_change`: patch 마다 두 truth 를 낸다.
  * 연속 truth. full circle 은 π((r+Δr)²−r²)(s_hi−s_lo), sector 는 ((θ_hi−θ_lo)/2)((r+Δr)²−r²)(s_hi−s_lo).
  * n-각형 이산 truth. bin 반경에 `polygon_area` (`eval/sections/sections.py:69-72`) 를 적용한 해석식이다. full
    circle 이면 (n/2π)·sin(2π/n) 배가 되고, n = 72 에서 0.998731 (probe) 이다 (`README.md:51-53`,
    `tests/test_eval.py:144` 선례). sector 는 θ 경계가 bin 경계에 있을 때만 정확하다. θ 는 생성기와 절단이 같은
    `Centerline.frame_at` 의 (y, z) 평면에서 잰다 (생성 `core/synthetic_staging.py:117-125` 는 그 벡터판
    `frames_at` 를 쓴다, `core/centerline.py:77-102`; 절단 `eval/sections/sections.py:107-114`). 이 θ 원점이 bin
    경계의 기준이다.
* epoch id/date 는 기존 `DatasetBuildConfig.capture_epoch` 로 준다. seed 를 다르게 하면 placeholder E57 digest 가
  달라진다 (`:207-208`). 테스트는 두 tree 의 raw digest 가 서로소임을 먼저 단언한다. seed 와 무관한 staging
  출력이 있다면 규칙이 아니라 fixture 를 바꾼다.
* seed 가 다른 두 tree 는 camera calibration 을 공유할 수 없다. calibration 은 잰 source 의 digest 에 묶이고
  (`dataset/cameras.py:303-309`, `dataset/materialize.py:143-150`), placeholder E57 digest 는 seed 마다 다르다. 그래서
  두 빌드 모두 명시 `R_e57cam_from_cam` (`MATTERPORT_LIKE`, `core/synthetic_staging.py:51,73`) 을 쓴다. 그러면
  `camera_convention.json` 은 config 의 convention 만으로 쓰이므로 (`dataset/materialize.py:699-700`) 두 epoch 가
  실제로 공유하는 이름 붙은 입력이 된다 (§5.1-4). 각 tree 를 자기 tree 에서 calibrate 해도 되지만 그때 두
  convention digest 는 다르다 (서로소 비교에서는 어차피 빠진다).
* 두 tree 가 같은 SOURCE frame 을 쓰는 것 (`SOURCE_OFFSET` 상수 `:48`, 결정적 centerline `:97-104`) 은 합성
  전용 가정이다. 테스트 docstring 과 record notes 에 그렇게 적는다. 실데이터 frame 증거가 아니다.

**G1a: 정확 복원** (`raw_cloud` section, diagnostic 경로).
* `sections` 가 `raw_cloud` 이므로 두 epoch 모두 run 에 닿지 않는다 (§5.4-6). `check_run`·surface→run·e2e report
  결속은 하지 않고, 두 `EpochSide.compute` 는 null, execution flag 는 모두 false 다. §5.4-7 은 `point_sha256` 만
  비교한다 (서로 달라야 한다). 테스트는 `--diagnostic` 으로 돈다.
* 조건: curvature 0, grade 0, noise 0, 반경 2.5 m, 72 bin. 그러면 축 꼭짓점은 `SOURCE_OFFSET` + 정수 m 이라 4 자리
  CSV 에 정확히 표현된다 (`core/synthetic_staging.py:97-104`, `core/centerline.py:194`). 테스트는 ΔV 보다 먼저
  공급 축 파일 → dataset `centerline.csv` 가 바이트 그대로임을 단언한다.
* patch 경계는 station 중점에 두고 thickness < interval 로 한다. change range 양쪽에 변하지 않은 station 을
  하나 이상 둔다.
* epoch A 는 seed 0, date 2026-01-01. epoch B 는 seed 1, 나중 date, patch 있음. 두 빌드에 같은 공급
  `TLS_GLOBAL` 축 파일을 쓰고, holdout 은 change·stability range 를 slab 범위까지 덮으며, datum support 는 holdout
  밖에 둔다.
* 단언:
  0. ΔV 를 단언하기 전에 change·stability station 의 `empty_bins` 가 두 epoch 모두 0 임을 단언한다. 빈 bin 은
     보간되므로 (`eval/sections/sections.py:124-128`) 이산 truth 가 정확하지 않다.
  1. range ΔV = 이산 truth. 허용치는 `SOURCE_OFFSET` 크기에서의 float64 분해능에서 테스트 안에서 유도하고 그
     유도를 적는다 (scan 은 f8: `:247`). `rel=0.1` 같은 숫자는 없다.
  2. stability ΔA = 0 (같은 허용치).
  3. datum check 의 양방향 통계가 유한하다.
  4. claim 은 `geometry_diagnostic` 이고 refusal 에 `raw_cloud`·frame threshold 없음·유의성 규칙 없음이 있다.
     `chunked`·`method_identity`·`real_execution` 은 run 없음으로 refused 다.
* 변형:
  * B 의 LOCAL 원점을 다르게 한다 (`local_metric: {origin_policy: explicit, origin_tls: [...]}`. `origin_tls` 만
    주면 config 가 거부한다: `dataset/build_config.py:78-84`). 이 변형의 단언:
    * (a) raw_cloud ΔV 는 바이트 그대로 같다. section 은 TLS_GLOBAL 에서 자르고 (`eval/sections/build.py:79-104`)
      raw cloud 는 TLS_GLOBAL f8 PLY 로 주므로 (`tests/test_e2e.py:512-525` 선례) LOCAL 원점이 들어가지 않는다.
    * (b) 기록된 `t_localA_from_localB_m` 가 float64 `t_B − t_A` 와 정확히 같다.
    * (c) datum 통계는 두 빌드 모두 `initialization.voxel_m: null` 이고 init 점 수가 `max_points` 이하인 fixture
      에서만 같음을 단언한다. 그때 두 빌드의 init 점은 같은 집합이고 `init_points.ply` 의 f4 저장
      (`core/pointcloud.py:155-164`, `dataset/materialize.py:674`) 반올림만 다르다. 허용치는 테스트 안에서 LOCAL
      좌표 최대 |x| 의 float32 ulp 로부터 유도하고 그 유도를 적는다 (최근접 거리는 두 점 위치에 대해
      1-Lipschitz 다). 기본 `voxel_m` (0.02, `dataset/build_config.py:191`) 에서는 같음을 단언하지 않는다. voxel
      격자 `floor(xyz/voxel_m)` 가 LOCAL 원점에 고정되어 (`core/pointcloud.py:147`; LOCAL 좌표에서 호출:
      `dataset/materialize.py:241,249-251,264-266`) 원점을 옮기면 다른 점이 뽑힌다 (probe: noise 0 벽에서 원점을
      (0.013, 0.007, 0) m 옮기면 B 의 점 수와 B→A median·p90 이 바뀐다. voxel 축소가 없으면 f4 반올림 수준만
      바뀐다).
  * patch 없는 쌍: |ΔV| ≤ 위 단언 1 과 같은 유도 허용치 (seed 가 다르면 표본이 달라 정확히 0 은 아니다).
  * 기본 noise: 구조와 "stability spread ≠ 0 이 기록됨" 만 단언한다. 복원 경계는 두지 않는다 — 경계를 두려면 k 를
    지어내야 한다.

**G1b: frame 증거 민감도.**
* G1a 와 같은 `raw_cloud`·`--diagnostic` 경로다. run 이 없으므로 (`compute = null`, §5.4-6) run 결속은 하지 않는다.
  `DatumCheck` 는 `init_points.ply` 만 쓰므로 run 없이 계산된다.
* B 는 실제로 A 의 frame 에 있는 scan 에 알려진 횡 offset 의 `explicit_transform` 을 선언한다. 축 파일은
  `TLS_GLOBAL` frame 이라 바이트가 같다.
* 단언: B→A median·p90 이 올바른 선언 빌드보다 크다. 비교 단언만 한다.
* test 전용 threshold (저장소의 제품 경로에 두지 않는다; `tests/test_phase3_gate.py:51` 선례) 로 frame gate 가
  거부됨을 확인한다.
* 축 파일을 SOURCE frame 으로 주면 B 의 축 바이트가 달라져 U 로 거부되는 것도 확인한다.

**G1c: claim 사슬 구조.**
* 두 epoch 를 각각 e2e `Workflow.execute(..., trainer=stand_in_trainer, renderer=…)` 로 돌린다 (staging_dir 입력,
  선례 `tests/test_e2e.py:499-508,528-551`). renderer 는 `TunnelDepthRenderer` (`tests/video_survey.py:224`) 이고,
  LOCAL 원점은 dataset 단계에서 정해지므로 `tests/test_phase3_gate.py:147-166` 처럼 늦게 묶는다. 이 renderer 는
  각 epoch 의 벽을 z-buffer 한다. `StandInRenderer` 는 상수 깊이라 벽 형상이 없으므로 쓰지 않는다
  (`tests/test_depth_render.py:92`, `tests/test_e2e_gate.py:106`).
* 각 epoch 의 e2e report 를 spec 의 `e2e_report` 에 넣는다 (§4.4 내용 결속). renderer 를 바꿔 끼웠으므로 report 의
  `real_renderer_execution` 은 false 다 (`e2e/stages.py:571` 의 `ctx.renderer is None`, `e2e/report.py:289`).
* surface `SectionRecord` 를 만들고 `minegs eval change-pair SPEC --out DIR` (§6) 을 실행한다.
* 이 pair 는 §9 판정 단언 규칙의 surface 기준 fixture 다. 그래서 spec 은 날짜 순서, change·stability range 를 slab
  범위까지 덮는 holdout, 두 epoch 모두 완전한 coverage 를 갖추고, 테스트는 `--diagnostic` record 에서 6·10–15
  단계 check 가 pass 임을 단언한다.
* 단언:
  * claim 이 거부되고 refusal 에 `frame_gate`·`significance_gate` undecidable 과 `real_execution` false 가 있다
    (report 의 flag 가 false 다. report 가 없어도 §5.8 에 따라 false 다).
  * `--diagnostic` 이 record 를 쓰고 `check_change_record` 가 받는다. 고친 사본은 거부한다.
* 어떤 ΔV 도 복원 증거로 단언하지 않는다. label 은 "not G2, not recovery evidence".

**표 테스트.** 순수 `judge_change` 를 fixture `EpochSide` (§4.3) 와 AD-2 의 나머지 입력 (epoch 별 `Judgement`,
격자·`stations`, 측정 결과, calibration 목록, `GateVerdict`) 으로 돈다 (§9 record 항목).

**회귀.** 오늘의 `generate` dataset 두 개는 거부된다. `build_config.json` 이 없고 `config_hash` 가 `"synthetic"`
이므로 (`core/synthetic.py:261`) 3 단계 `build_config_verified` (U) 에서 거부되고, epoch id check 에는 닿지 않는다
(§5.1-4, §9). epoch id 규칙 (`generate` 는 둘 다 `ep1`, `:265`) 은 같은 `capture_epoch.id` 로 materialize 한
staging 쌍으로 따로 고정한다 (§9 epoch 첫 항목).

## 11. claim 경계와 성숙도

**허용 (C4 뒤).** "epoch-pair evaluator implemented and structurally tested (G1)". 함께 적어야 하는 것:
"thresholds NOT FROZEN; significance NOT DETERMINED; change_volume NOT GRANTABLE in Phase 7; G2/G3 PENDING; NOT
VALIDATED".

**금지.**
* change detected·significant change
* change volume validated
* convergence·overbreak measured on a mine
* datum proven
* surface differencing implemented
* image/360 change
* G2/G3 passed
* frame gate·유의성 규칙이 frozen 되고 그 frozen 값으로 record 가 통과하기 전의 모든 `change_volume` 표현 (오늘은
  전부)

**이 문서 시점의 성숙도:**

```
Phase 7 contract:                   FROZEN (이 문서)
Phase 7 implementation:             NOT STARTED
Epoch-pair evaluator:               NOT IMPLEMENTED
change_volume claim:                NOT GRANTABLE in Phase 7 (significance rule shape undefined — contract
                                    revision required (AD-1); frame gate values NOT FROZEN; no digest-pinned run with a
                                    renderer flag on the CLI/default-trainer path before the e2e
                                    image-pin (AD-10))
Significance:                       NOT DETERMINED
Surface differencing:               NOT IMPLEMENTED (non-goal)
Image/360 epochs:                   NOT SUPPORTED (non-goal)
Chunked epochs:                     NOT SUPPORTED (non-goal)
Real repeated-survey change:        NOT VALIDATED
Phase 7 G1:                         NOT RUN
Phase 7 G2:                         PENDING
Phase 7 G3:                         PENDING
Phase 6 G3:                         PENDING
Phase 5 G3:                         PENDING
Phase 4 G3:                         PENDING
Phase 3 G2:                         PENDING
Phase 2 G2:                         PENDING
Phase 0C G2:                        DEFERRED / NOT VALIDATED
```

**G2·G3 정의 (구현이 바꾸지 않는다).**
* G2 PASS 의 조건:
  * 실제 반복 TLS 측량 쌍이다.
  * spec 을 결과 전에 등록했다.
  * frame gate 와 유의성 규칙이 claim 이 아닌 calibration pair 에서 frozen 되었다.
  * 그 위에서 안정 구간이 gate 를 통과했다.
  * 변화 구간 ΔV 의 사람 타당성 기록이 있다.
  * 두 epoch 모두 digest 고정 image 로 실제 GPU·renderer 를 실행했다.
  * 합성 또는 실제 known-change 의 재구성 (GS surface) 경로 복원이 기록되어 있다 (G1 은 raw_cloud 산술 복원뿐이다,
    §10).
* G2 의 전제 (이 계약의 구현 밖). 둘 다 들어가기 전에는 위 조건을 만족할 수 없으므로 G2 를 실행할 수 없다:
  * (i) §13 #2 결정에 따른 계약 개정과 `ChangeThresholds.significance` 구현. Phase 7 에서는 `significance` 가
    null 이 아니면 `ContractError` 이고 (§4.2), 유의성 gate 는 frozen 될 수 없다 (AD-1).
  * (ii) e2e TRAIN 이 digest 고정 image 를 runner 에 넘기게 하는 e2e image-pin 수정 (`e2e/stages.py:430`; §5.8,
    §13 #4). 그 전에는 `real_renderer_execution` 의 출처가 e2e report 뿐이고 CLI·기본 trainer 로 만든 e2e run 은
    digest 를 기록하지 못하므로, 그 경로의 어떤 epoch 쌍도 `method_identity` 와 `real_execution` 을 동시에 통과할 수
    없다 (§5.8, AD-10. library seam `Workflow.execute(trainer=…)` 는 제외).
    갱신 (2026-12-09): 실데이터 gate 준비 commit `c305629` 가 `E2EConfig.runner_config` 를 더했다 (§5.8 갱신).
    (ii) 는 코드로 풀렸지만 digest 고정 image 로 실제 학습한 기록이 없어 실행으로는 확인되지 않았다. (i) 은 그대로다.
* G3 는 multi-epoch benchmark 다.

## 12. 구현 기록 (구현 단계에서 채운다)

### 12.1 checkpoint

| checkpoint | 내용 | 같은 PR 의 문서 |
|---|---|---|
| C0 | 이 문서를 `docs/PHASE7_CONTRACT.md` 로 freeze. ARCHITECTURE §14 에 §3 의 결정들. ROADMAP Phase 7 에 계약 링크 | ARCHITECTURE §14, ROADMAP §Phase 7. 정정 commit 은 §14 Phase 7 항목을 §3 목록에 맞게 고친다 (합친 holdout 구간의 slab containment, 유의성 규칙의 계약 개정과 calibration pair 에서만의 freeze; §3 끝 문단) |
| C1 | `eval/change/pair.py` 의 모델 (`ChangePairSpec`·`ChangeThresholds`·`EpochSide`·`ChangeJudgement`·`ChangePairRecord`, 닫힌 Literal, claim validator), spec range 검증, 순수 `judge_change` 와 `check_change_record` 의 재도출 논리, fixture 표 테스트. `eval change` 강화 (§8.3) | §8.4 전부. `eval/protocol.py:10-13` docstring·`:150-153` 주석과 `docs/ARCHITECTURE.md:210` 의 `judge_change` 서명 문구 (AD-2. "two-epoch" 문구 `:157-159,182-186` 는 그대로) |
| C2 | `load_epoch` (§5.1·§5.2·§5.8: epoch·날짜, dataset hash, `config_hash`, raw digest, `check_section_record`, `check_claim_evidence` (change ∪ stability), run 에 닿을 때만 `check_run`·계산 identity·e2e report 결속, 닿지 못하면 `compute = null` (§5.4-6)). 격자·축 검사. Δ kernel (`plan_integration`·`finite_runs`·`segmented_integral`, range 별 `CoverageReport`, null-not-zero, a_only/b_only). stability 증거. `DatumCheck` (float64 합성, 축 투영, 양방향 무클립 NN, 표본 하한). `check_change_record` 의 측정값 재계산 (§4.3). 진단 reference change·radial Δr. materialize 한 staging 합성 dataset 위의 거부 테스트 | ROADMAP §6 의 해당 새 행 |
| C3 | `minegs eval change-pair` (write-once, exit 0/2/3/4), `StagingSpec.wall_changes`·`known_change`, G1a·G1b·G1c, CLI exit 테스트 | ROADMAP §6 행, README CLI 절 |
| C4 | 문서 마감과 G2 runbook | 아래 |

C4 의 문서 작업. C0 commit 이 같은 문서를 먼저 고쳐 줄이 밀렸으므로 대상은 이름으로 가리킨다 (괄호 안 줄 번호는
base):
* ROADMAP §1 상태표의 Phase 7 행 (base `docs/ROADMAP.md:33`): "implemented and structurally tested (G1);
  thresholds NOT FROZEN; significance NOT DETERMINED; change_volume NOT GRANTABLE in Phase 7; G2/G3 PENDING; NOT
  VALIDATED".
* ROADMAP §6 의 "single manifest 의 change claim" 행 (base `docs/ROADMAP.md:979`) 은 풀리지 않는다. single
  manifest 의 `judge()` 는 계속 change 를 만들지 않기 때문이다 (AD-2, §7 마지막 행). 그 행의 해제 시점 칸을
  "해당 없음 (설계) — `change_volume` 은 pair evaluator (`eval change-pair`) 만 부여한다 (AD-1, AD-2)" 로 바꾼다.
  pair evaluator 의 거부 행은 C2·C3 가 ROADMAP §6 에 새 행으로 넣는다 (위 표).
* ROADMAP §Phase 7 의 범위 줄을 나누고 (§1, base `docs/ROADMAP.md:911-912`), "**Gate (G2/G3)**" 줄을 G1/G2/G3 로
  다시 붙인다 (§10, base `docs/ROADMAP.md:922-923`). "합성 known-change 복원" 은 G1 (raw_cloud 산술 복원, G1a) 과
  G2 (재구성 경로 복원) 로 나눠 적는다.
* ARCHITECTURE §5 표의 `change` 행과 그 아래 pair-level 문단 (base `docs/ARCHITECTURE.md:202,207-211`) 의 상태
  문구. `:210` 의 `judge_change` 서명 문구는 C1 이 이미 고쳤다 (위 표).
* README "단계 · 상태" 표의 7 행 (base `README.md:795`) 과 "평가 주장 게이트" 절의 change 항목 (base
  `README.md:773-776`).
* `docs/PHASE7_ACCEPTANCE.md`: 사전 등록, digest 고정 image, calibration pair 와 freeze 절차, 사람 타당성 기록 양식.
  G2 를 시작하기 전의 전제 둘 (§11: 유의성 규칙의 계약 개정과 구현, e2e image-pin 수정) 을 시작 조건으로 적는다.

### 12.2 구현하며 정한 것

계약이 정하지 않았거나 "C1 이 정한다" 고 넘긴 곳만 적는다. checkpoint 별로 쌓는다.

#### C1

**모듈과 공개 서명 (AD-2).**
* 모듈은 둘로 나눈다. `minegs/eval/change/pair_records.py` 에는 닫힌 어휘 (`CheckName`·`CheckStatus`·
  `CheckClass`·`PairClaim`), §6 표 (`IO_CHECKS`·`PAIR_CHECKS`·`PAIR_CHECK_ORDER`·`CHECK_CLASS`·
  `RUN_DEPENDENT_CHECKS`), 상수, 날짜 해석, 모든 record 모델과 자기 정합 validator, 도출 helper 가 있다.
  `minegs/eval/change/pair.py` 에는 순수 `judge_change`, gate verdict, `enforce_outcome`, `check_change_record`,
  spec·threshold 해석이 있다. `pair.py` 가 `pair_records` 의 모든 이름을 다시 내보내므로 공개 import 경로는
  `minegs.eval.change.pair` 하나다. `minegs/eval/change/__init__.py` 는 바꾸지 않았다.
* 서명:

  ```
  judge_change(side_a: EpochSide, side_b: EpochSide, *,
               judgement_a: Judgement, judgement_b: Judgement,   # 각 manifest 의 바뀌지 않은 judge() 출력
               spec: ChangePairSpec,
               grid_a: EpochGrid, grid_b: EpochGrid,             # epoch 별 격자 (7 단계 비교)
               stations: Sequence[StationDelta],
               change_ranges: Sequence[RangeResult],
               stability: StabilityEvidence | None,
               datum_check: DatumCheck,
               calibration: Calibration | None,                  # thresholds 가 null 이면 None
               frame_gate: GateVerdict,
               significance_gate: GateVerdict) -> ChangeJudgement
  enforce_outcome(judgement, *, diagnostic: bool) -> None        # §6 class 표 (raise helper)
  check_change_record(record: ChangePairRecord) -> None
  JudgeInputs(...).judge_product(thresholds: ChangeThresholds | None) -> ProductJudgement
  frame_gate_verdict(...)·frame_gate_of(datum_check, thresholds) -> GateVerdict
  significance_gate_verdict() -> GateVerdict                     # 늘 frozen=False
  parse_spec(data) -> ChangePairSpec                             # spec_file (U)
  parse_thresholds(data) -> ChangeThresholds                     # thresholds_file (U)
  u_refusal(name, reason) -> ContractError                       # 1–3 단계 check 를 같은 어휘로
  EpochGrid(interval_m, thickness_m, angle_bins, frame, chainages_m), EpochGrid.from_series(series)
  ```
* 제품 경로의 판정 입구는 `JudgeInputs.judge_product(thresholds)` 하나다. calibration 과 frame verdict 는
  thresholds 에서, 유의성 verdict 는 `significance_gate_verdict()` 에서 만든다. 호출자는 verdict 를 넘길 수 없다.
  CLI (C3) 와 `check_change_record` 가 이 함수를 쓴다. frozen verdict 를 받는 `judge_change` (와 같은 일을 하는
  `JudgeInputs.judge`) 는 표 테스트만 부른다. `change_id` (`make_id("change")`) 는 record 를 쓰는 CLI (C3) 가 만든다.

**모델 (§4.1–§4.3).**
* `SCHEMA_VERSION = "1.0"` 인 `VersionedModel` 은 파일 하나씩인 세 record (`ChangePairSpec`·`ChangeThresholds`·
  `ChangePairRecord`) 다. 그 안의 블록 (`EpochSide`·`DatumCheck`·`StabilityEvidence`·`GateVerdict`·
  `StationDelta`·`RangeResult`·`Check`·`ChangeJudgement` 등) 은 `extra="forbid"` 인 strict `BaseModel` 이다
  (`SectionRecord`·`RegistrationRecord` 의 중첩 블록 선례). 지시서의 "모두 `SCHEMA_VERSION`" 을 "파일이 되는
  record 마다" 로 읽은 것이다.
* check 이름은 §6·§7 의 30 개 (1–3 단계 7 개 + 4–21 단계 23 개) 를 닫힌 `Literal` 로 둔다. 1–3 단계 check 는
  저장되는 `Check` 에 나오지 않고 `u_refusal` 로 raise 한다.
* `ChangeJudgement.checks` 는 4–21 단계 23 개를 §6 순서대로 정확히 담는다. 빠진 check 가 있는 목록의
  "모두 pass" 는 누락에 의한 pass 이므로 validator 가 거부한다. judgement 가 있으면 U check 는 늘 `pass` 다.
* `capture_order` 는 이름 하나로 두 단계를 맡는다. 역순 날짜는 4 단계 U 로 바로 raise 하고 저장하지 않는다.
  저장되는 항목은 11 단계 자리의 P 판정이다. 날짜 없음·해석 불가·동률·naive/aware 혼합은 모두 `undecidable` 이다.
* `protocols` 는 모든 check 가 pass 일 때 `[change]`, 아니면 `[]` 이다. `claims` 는 `[change_volume]` 또는
  `[geometry_diagnostic]` 이다. `refusals` 는 pass 가 아닌 check 마다 `"<name> (<status>): <reason>"` 한 줄을
  순서대로 담는다.
* `ChangePairRecord` validator:
  * claim ⇔ `CHANGE_VOLUME ∈ judgement.claims` ⇔ 모든 check pass.
  * claim 이 `change_volume` 이면 저장된 `datum_check.gate` 와 `significance.gate` 가 모두 frozen·passed.
  * `datum_check.gate.frozen == (thresholds is not None)` (PO 검토, PR #21). §4.3 `GateVerdict` 의 "frozen = 값이
    있는 threshold 가 주어졌다" 를 record 안에서 강제한다.
  * `significance.rule` 은 null 이다. §5.6 "Phase 7 은 규칙도 이름도 정하지 않는다" 를 record 에 옮긴 것이다.
  * `maturity` 는 §4.3 도출 문구.
  * `order_basis` 는 `capture_order` 가 pass 이면 `capture_time`, 아니면 `caller`.
  * role 은 a/b.
  * `spec.thresholds`·`thresholds`·`thresholds_sha256` 은 셋 다 있거나 셋 다 null.
* PO 검토 (PR #21): 모델만으로 JSON 을 읽는 코드가 위조 claim 을 믿지 않도록 (§8.3-1 의 `ChangeReport.claim`
  Literal 과 같은 이유) record 자기 정합 규칙을 더했다.
  * `SignificanceRecord`: `gate.frozen` 이면 `rule` 이 non-null (PO 지시).
  * `ChangePairRecord`: frame gate frozen ⇔ thresholds 있음 (PO 지시), `significance.rule` null (위).
  * 마지막 규칙은 PO 지시 두 규칙에 작성자가 더한 것이다. 두 규칙만으로는 `rule` 에 아무 문자열을 넣은 위조
    record (모든 check pass, claim `change_volume`, 두 gate frozen·passed) 가 통과한다. 그래서 "Phase 7 에서
    claim 이 `change_volume` 인 record 를 만들 수 없다" 는 결과가 성립하지 않는다. 근거는 계약 §5.6 문장이고,
    새 유의성 규칙·이름·threshold 는 없다 (validator 하나를 더했을 뿐이다).
  * 결과: Phase 7 record 는 frozen 유의성 gate 를 가질 수 없고, claim validator 의 gate 조항을 채울 수 없다.
    claim 이 `change_volume` 인 record 는 JSON 편집으로도 로드되지 않는다. 부여 분기는 순수 `judge_change` 표
    테스트 (`ChangeJudgement`) 에만 있다 (AD-1).
  * `check_change_record` 의 `significance` 대조는 그대로 둔다. 모델이 볼 수 없는 편집 (gate 의 `reasons`) 을
    잡는다.
* `ChangeThresholds`:
  * `frame_gate` 에는 세 이름이 정확히 있어야 한다. `{}`·일부만·오타·null 이면 빠졌거나 모르는 이름을 적은
    `ContractError` 다.
  * 값은 strict (bool·문자열 거부) 이고 유한해야 한다. `inf` 는 모든 것을 통과시키는 gate 이므로 거부한다.
  * `datum_min_points_per_epoch` 는 strict int 다.
  * `significance` 가 null 이 아니면 record 안에 중첩되어 있어도 `ContractError` 다.
* `EpochSide` 는 §4.3 의 서술을 validator 로 옮겼다:
  * `capture_parsed` 는 `canonical_capture(capture_epoch.date)` 다.
  * `compute = null` 이면 두 실행 flag 가 false, `e2e_report_sha256` 이 null, `claim_evidence_refusal` 이
    non-null 이다 (§5.4-6 "반드시 거부된다").
  * `compute` 가 non-null 이면 section kind 가 `surface` 이고 `compute.run_id == section_source.run_id` 다.
  * `reference_section_id` 와 `reference_point_sha256` 은 함께 있거나 함께 없다.
  * `T_tls_from_local` 은 유한한 4×4 다.
  * `capture_epoch` 은 4 단계 `epoch_declared` 가 이름으로 거부할 수 있도록 nullable 이다.
* `ComputeIdentity.chunk_bound` 는 `chunk is not None or chunk_id is not None` 이다. 빈 dict·빈 문자열도 chunk
  결속으로 본다 (fail closed). `backend`·`profile` 은 `canonical_json` 으로 비교한다.
* 작은 블록의 validator:
  * `GateVerdict`: `passed=True` 이면 `frozen=True`.
  * `NearestNeighbourStats`: `n = 0` ⇔ 다섯 통계가 모두 null.
  * `DatumCheck`: `declaration_sha256 = config_hash(declaration)`, `unobservable` 은 상수, support 가 비면 support
    점 수와 방향별 n 이 0. `self_spacing_median_m_*` 는 `float | None` (점이 2 개 미만이면 null).
* `StationDelta`: `valid_x` ⇔ `area_x` non-null 이다. ΔA 는 두 쪽이 valid 일 때만 있고 정확히 `area_b − area_a`
  다. `range_id` 는 role `change` 에만 있다.
* `RangeResult`:
  * `delta_volume_m3` 가 null ⇔ `differenced_intervals_m` 이 비었다 (null-not-zero 양방향).
  * `observed_sign` 은 ΔV 의 부호다.
  * `sign_consistent` 는 `increase→"+"`, `decrease→"-"` 만 판정한다. `none`·`unknown`·ΔV null 이면 null 이다.
    "변화 없음" 과 작은 ΔV 를 가르려면 크기 규칙, 곧 유의성 규칙이 필요하기 때문이다.
* `StabilityEvidence` 의 `(n_stations, mean, std(ddof=1), max|ΔA|)` 는 `stability_summary(delta_area_m2)` 와
  bitwise 같아야 한다. range 별 목록의 길이는 range 수다.
* `Diagnostics` 의 두 label 은 Literal 상수 필드다. `RadialDelta.per_station` 은 계약이 `[...]` 로만 정했으므로
  `list[dict]` 로 둔다. C2 가 좁힐 수 있다.
* capture date 문법 (§5.1-6):
  * 받는 형식은 `YYYY-MM-DD`, 또는 `YYYY-MM-DD` + `T`/공백 + 시각에 선택적인 `Z` 또는 `±HH:MM` 을 붙인 것이다.
    시각은 `HH`, `HH:MM`, `HH:MM:SS`, `HH:MM:SS.f` (소수 1–6 자리) 가운데 하나다.
  * 일치한 값은 `HH:MM:SS.ffffff` 한 형태로 다시 써서 `datetime.fromisoformat` 에 넘긴다. 소수는 6 자리로 오른쪽에
    0 을 채우므로 정확하고, Python 3.10–3.12 가 같게 읽는다. strip·추측은 없다.
  * 그 밖의 형식은 해석 불가 (P) 다. ISO 8601 이지만 이 문법 밖인 것도 마찬가지다: 소수 7 자리 이상, `+0900`
    같은 basic offset, 쉼표 소수, basic·ordinal·week 날짜.
  * 결과: 그런 형식으로 적은 역순 날짜는 4 단계 U 가 아니라 11 단계 `capture_order` undecidable (P) 로 거부된다.
    `--diagnostic` 은 `order_basis="caller"` 로 record 를 쓴다. claim 은 어느 쪽이든 거부된다.

**`judge_change` (§6).**
* 4–9 단계 U 를 순서대로 돈다. 처음 실패에서 `ContractError("change pair refused at check <name> (U): …")` 를
  낸다. 한 check 안의 위반은 메시지에 모두 나열한다. U 가 모두 통과하면 6 단계 E (`axis_input_witness`) 와 10–21
  단계를 모두 계산한다.
* 5 단계 `registration is None` (§5.2) 과 6 단계 `CenterlineRef.frame == "TLS_GLOBAL"` (§5.3) 은 `EpochSide` 에
  필드가 없다. 또 `source`·`scale_basis` 는 `EpochSide` 의 닫힌 Literal 이다. 그래서 이 넷은 C2 의 epoch 적재가
  `EpochSide` 를 만들기 전에 `source_admissible`·`axis_common` 이름으로 거부한다. §6 순서는 적재를 나눠서 지킨다:
  1. 3 단계 사실 (manifest, hash, `config_hash`, section record) 을 두 epoch 모두 읽는다.
  2. 4 단계 pair identity 를 판정한다.
  3. 5·6 단계 허용 조건을 판정한다.
  4. 그 다음에 `EpochSide` 를 만든다.

  `_u_checks` 의 source·scale 분기는 검증된 `EpochSide` 에서는 도달할 수 없다. 방어용 재진술로 남겼고 주석에
  그렇게 적었다.

  **PO 결정 (2026-12-12):** 이 안 (적재를 단계로 나눠 5·6 단계를 판정) 대로 간다. 계약은 개정하지 않는다. §4.3
  이 `source`·`scale_basis` 를 Literal 로 정했으므로 적재 쪽 판정은 어차피 필요하다. C2 조건:
  * 4 단계 pair identity 판정은 함수 하나이고, 적재 단계와 `judge_change` 가 함께 쓴다 (규칙 두 벌 금지).
  * 테스트: 4·5 단계를 동시에 어기는 pair 는 4 단계 check 이름으로 거부된다.
  * 테스트: registration 있음, `CenterlineRef.frame ≠ TLS_GLOBAL`, `source ≠ tls`, `scale_basis ≠ tls_pose` 가
    각각 해당 check 이름으로 거부된다.
  * 이 조건으로 구현할 수 없으면 S2 로 멈추고 보고한다.
* 7 단계는 epoch 별 `EpochGrid` 의 interval·thickness·bins 정확 일치, frame `TLS_GLOBAL`, station 목록
  (`EPS_M`) 일치를 본다. record 의 `grid` 는 공통 격자 하나뿐이다. 그래서 C1 의 `check_change_record` 는 두 쪽에
  같은 격자를 넣고, 이 check 를 자명하게 통과한다. 두 section record 를 다시 읽는 재판정은 C2 가 한다.
* 8 단계:
  * change·stability 경계는 공통 격자 station (`EPS_M`) 이어야 한다. station 이면 "축 안" 은 함의된다.
  * station 공유 판정은 coverage 의 포함 규칙 (양 끝 포함, `EPS_M`) 을 쓴다.
  * support 와 holdout_A·holdout_B·change·stability 의 교집합은 닫힌 구간으로 본다. 한 점에서 맞닿는 것도
    교집합이다 (`= ∅` 를 문자 그대로, fail closed).
  * stability range 끼리의 겹침은 계약이 금지하지 않으므로 거부하지 않는다.
  * change range 의 `range_id` 중복: 처음에는 계약이 `spec_file` 거부로 적지 않았으므로 거부하지 않고 PO 에게
    보고했다. **PO 결정 (2026-12-12):** `spec_file` (U) 로 거부한다. §4.1 을 한 줄 개정했고 ARCHITECTURE §14 에
    기록했다. `ChangePairSpec` validator 가 거부하고 `parse_spec` 이 `spec_file` 로 감싼다. 격자가 필요 없는 검사라
    2 단계에서 끝난다.
  * 지시서는 격자가 필요한 range 검증을 C2 에 두었지만, §6 8 단계는 `judge_change` 의 단계이므로 (AD-2) C1 에서
    `judge_change` 가 받은 격자로 판정한다. C1 의 `parse_spec` 은 격자 없이 되는 것 (`lo < hi`, 모르는 키, 필수
    필드, Literal 밖 값, `range_id` 중복) 만 본다.
* 9 단계: `point_sha256` 은 늘 비교한다. `run_id`·`surface_id`·reference `point_sha256` 은 양쪽이 non-null 일
  때만 비교한다.
* U 통과 뒤의 입력 정합 전제 (check 가 아니다. 실패하면 `ContractError("judge_change inputs do not belong
  together: …")`):
  * epoch 별 `holdout_ranges_m` 이 그 `Judgement.holdout_ranges_m` 과 같다.
  * `stations` 의 chainage 가 격자 station 이다.
  * `change_ranges` 가 spec 의 change range 와 순서·id·구간·intent·direction 이 같다. 두 coverage 의
    `requested_intervals_m` 이 선언 range 다.
  * `stability` 는 spec 에 stability range 가 있을 때만 있고, 그 range·coverage 가 spec 의 것이다.
  * `datum_check` 의 support·declaration 이 spec 의 것이다.
* 13 단계: `merge_intervals` 로 합친 holdout 구간 가운데 하나 안에 [s − t/2, s + t/2] 가 들어가야 한다 (`EPS_M`
  여유). t 는 격자 thickness, s 는 change ∪ stability range 안의 모든 격자 station 이다.
* refusal 사유의 고정 구절. C3 가 record notes 를 refusal 에서 만들 수 있도록 넣는다:
  * 13 단계: "evaluated over training chainage".
  * 6 단계 E: "axis not common".
  * 17 단계 undecidable: "no frozen frame thresholds".
* 15 단계 evidence 에 `any_change_range_differenced` 를 담는다. §5.5 의 diagnostic record 조건이고
  `enforce_outcome` 이 읽는다.
* 17 단계의 판정 순서:
  1. support 가 비었거나, 한 epoch 의 support 점이 0 이거나, 한 방향 n 이 0 이면 verdict 와 무관하게 refused.
  2. 그다음 `frozen=False` 면 undecidable.
  3. 그다음 verdict.

  `frame_gate_verdict` 도 같은 구조 거부를 먼저 적는다. threshold 가 없으면 `frozen=False` 와 "no frozen frame
  thresholds" 이고, 있으면 §4.2 판정식이다. 경계값은 통과한다 (≤, ≥).
* 19 단계: calibration 이 None 이면 undecidable 이다. raw digest 교집합이 있거나 `dataset_hash ∈ dataset_hashes`
  이면 refused 다.
* 20 단계:
  * fingerprint 부분집합의 키는 fingerprint 이름 그대로다: `code`·`docker_digest`·`backend`·`profile`·
    `expected_trainer_config`·`max_steps`.
  * 거부 사유는 그 밖에도 있다: epoch 별 `unknown`/`-dirty` code, null digest, runner 다름, 한쪽만 depth
    supervision.
  * 차이 문자열 목록은 `PairExecution.method_differences` 와 같다.
* run 의존 check (`chunked`·`method_identity`·`real_execution`) 의 evidence 에는 `compute_null_roles` 를 담고,
  `chunked` 에는 `chunk_bound_roles` 도 담는다. class 는 evidence 에서 정한다: `chunked` 는 `chunk_bound_roles` 가
  있으면 N, 없으면 P.

**`enforce_outcome` (§6 class 표).**
* 모든 check 가 pass 이면 return 한다.
* `diagnostic=True` 이면 return 한다. 단 어느 change range 에도 차분 segment 가 없으면 `ContractError` 이고
  record 는 없다 (§5.5).
* 그 밖에는 §6 순서에서 처음 거부된 check 가운데 class 를 정하는 것의 class 로 raise 한다. compute = null
  때문에만 거부된 run 의존 check 는 건너뛰고, chunk 결속 run 이 있는 `chunked` 는 class 를 정한다.
  * E 는 `ContractError`, P 는 `ProtocolViolation` 이다.
  * N 은 `NotYetImplementedError("chunked change epochs", "TBD; excluded from Phase 7 (docs/PHASE7_CONTRACT.md
    §13 #9)")` 다.
  * E·P 메시지는 `"change pair refused at check <name> (<class>)…. Refusals: r1 | r2 | …"` 형태로 모든 refusal
    을 나열한다.
* class 를 정할 거부가 하나도 없으면 `ProtocolViolation` 으로 닫는다. `EpochSide` validator 때문에 도달할 수 없는
  경우다.

**`check_change_record` (C1 범위, §4.3).**
* `recorded_judge_inputs(record)` 가 record 에 저장된 증거로 `JudgeInputs` 를 만든다. 이것이 C2 seam 이다: C2 는
  artifact 를 다시 열고 측정값을 다시 계산한 입력으로 바꾼다. 이때 `grid.station_count`·first·last 가 저장된
  station 과 맞는지도 본다.
* 그다음 `judge_product(record.thresholds)` (제품 경로와 같은 함수) 로 frame verdict·유의성 block·judgement 를
  다시 만든다. 그리고 다음 항목을 JSON 형태로 정확히 비교한다. 하나라도 다르거나 U 가 실패하면
  `ContractError` 다:
  * `datum_check.gate`
  * `significance`
  * `judgement` (checks 의 name·status·reason·evidence, protocols, claims, refusals, per_epoch)
  * `claim`·`order_basis`·`execution`·`axis`·`maturity`
* 마지막으로 다시 만든 judgement 를 `enforce_outcome(…, diagnostic=True)` 에 넣는다. Phase 7 record 는 모두
  diagnostic 이기 때문이다. 평가기가 record 를 쓰지 않았을 judgement 이면 거부한다 ("could not have been
  written"). `enforce_outcome` 를 건너뛰고 조립한 record 를 막는다.
* C1 에서는 파일을 하나도 열지 않는다. 저장된 측정값을 verdict 와 일관되게 고친 record 는 C2 전까지 잡히지 않는다.

**`eval change` (§4.5, §8.3).**
* `ChangeReport`:
  * plain `BaseModel` 로 둔다. `claim: Literal["geometry_diagnostic"]` 의 기본값은 유지해서 기존 JSON 이 로드된다.
  * `delta_volume_m3: float | None` 은 기본값이 없는 필수 필드다.
  * 새 필드 `axis_checked=False`·`thickness_m`·`angle_bins`·`frame` 은 끝에 붙였다. 뒤의 셋은 같음을 확인한 뒤의
    series 값이다.
* 축 검사를 library 로 옮겼다: `common_reference_axis(rec_a, rec_b) -> (reference_axis, axis_checked)` 와
  `diff_section_inputs(...)`. CLI 는 이것만 부른다. 고정 테스트 때문에 `diff_sections(a, b, epoch_a, epoch_b,
  reference_axis)` 서명은 그대로 두었다. 넘겨받은 label 은 검사하지 않으므로 이 함수의 결과는 늘
  `axis_checked=False` 다.
* §8.3-6: bare 입력이면 `reference_axis = "unchecked"` (상수 `UNCHECKED_AXIS`) 다. 축 문자열 형식
  `centerline:<source>:<file>` 이 아니므로 축으로 오인되지 않는다. 한쪽만 bare 이든 둘 다 bare 이든 이 값이다.
* record 두 개는 축 문자열, 그다음 `reference_axis_sha256` 순서로 비교한다. 문자열이 다를 때의 메시지는 고정
  테스트 때문에 base 문구를 그대로 둔다. sha 가 다르면 "different axis files" 로 따로 낸다.
* `diff_sections` 의 검사 순서:
  1. epoch label
  2. `interval_m`
  3. `thickness_m`
  4. `angle_bins`
  5. series `frame`
  6. epoch 별 station: `_stations` 중복, 그다음 같은 key
  7. 공통 station ≥ 2
* 격자 매개변수의 float 비교 여유는 `EPS_M` (1e-9) 이다. base 의 interval 리터럴과 같은 값이다. 비교식은
  `not abs(Δ) <= EPS_M` 로 써서 NaN 은 "다름" 이 된다. base 는 NaN 을 통과시켰고, NaN `max_step` 은 gap 절단을 끈다.
* §8.3-3:
  * key 는 `np.round(s, 6)` 한 번이고, 짝짓기는 `np.intersect1d(ka, kb, return_indices=True)` 다.
  * 짝짓기 전에 epoch 마다 두 가지를 거부한다. `_stations` (coverage 의 private 함수를 그대로 쓴다) 가 찾은 중복
    station, 그리고 정렬된 series 에서 같은 key 를 가진 이웃 station 이다.
* 적분·보고 chainage 는 짝지은 두 station 의 실제 chainage 평균 `(s_a + s_b) / 2` 다.
  * 반올림 key 로 적분하면 station 이 최대 0.5 µm 움직인다. 그러면 간격이 interval + 1e-6 인 두 key 가 gap 이
    되는데, 두 series 각각의 `plan_integration` 은 그 gap 을 보지 않는다.
  * 평균은 epoch 에 대칭이고, 같은 격자로 자른 두 series 에서는 그 격자 값 그대로다.
* §8.3-8: station 이 관측인지는 `_stations` 의 규칙 (유한하지 않은 면적은 관측 아님) 으로 정한다. 적분은
  `segmented_integral` 에 `max_step=interval_m` 이다. base 는 면적이 inf 인 station 을 valid 로 세고 JSON 에
  `Infinity` 를 썼다. C2 의 pair kernel 도 같은 helper 를 쓴다. C2 는 change.py docstring 을 현재형으로 되돌리고,
  `diff_sections` 와 kernel 이 같은 함수에 묶였음을 테스트로 고정한다.
* §8.3-2: `delta_volume_m3 = None` 은 `segmented_integral` 이 낸 구간이 비었을 때다. console 은 `ΔV = n/a (no
  span observed in both epochs)` 로 쓴다. missing 구간은 base 와 같이 공통 envelope 기준이다.
* §8.3-7: 같은 epoch label 은 CLI 가 아니라 library `diff_sections` 에서 거부한다 (문자열 정확 비교).
* §8.3-9: 안내문은 상수 `UNCHECKED_PAIR_CONDITIONS` 다.
  * §6·§7 의 check 30 개 가운데 pair evaluator 자기 파일의 check 셋 (`output_write_once`·`spec_file`·
    `thresholds_file`) 을 뺀 27 개를 7 묶음으로 실행할 때마다 출력한다. 그 위에 "checked here" 한 줄을 둔다.
  * `grid_identical`·`axis_common`·`epoch_ids_distinct` 는 `eval change` 의 검사와 일부만 겹치므로 확인하지 않음
    쪽에 둔다.
  * `eval change-pair` 는 "the claim path, not implemented yet" 로 가리킨다. C3 가 CLI 를 넣을 때 이 문구와 문서의
    "(CLI 는 아직 없다)" 를 지운다.
* console 의 경로·축 문자열은 `rich.markup.escape` 를 거친다.

**문서.** README "평가 주장 게이트" change 항목의 "구현은 시작 전" 은 C4 로 남겼다. 같은 상태 문구가 README "단계 ·
상태" 표 7 행과 ROADMAP §1 Phase 7 행에도 있고, §12.1 은 이 셋을 C4 에 둔다. 한 곳만 바꾸면 서로 어긋난다.

**테스트.**
* `tests/test_change_diagnostic.py` 에 §8.3 회귀 12 개가 있다 (`test_8_3_<항목>_…`, 항목 4 는 parametrize 3 + NaN
  1). 모듈 수준 import 는 C1 전부터 있던 이름만 쓴다. 그래서 부모 commit `bd8dfff` 에서 테스트마다 따로 실패한다
  (12/12 확인).
* `tests/change_pair_scene.py` 는 fixture helper 다. 디스크도 실데이터도 쓰지 않는다. test 전용 threshold 는
  `make_thresholds` 안에만 있다. 표 테스트는 `tests/test_change_pair_models.py`·`tests/test_change_pair_judge.py`
  에 있다.
* granted 분기는 `judge_change` 에 test 전용 frozen `GateVerdict` 를 직접 넣은 `granting_pair()` 에서만 나온다.
  그 judgement 는 record 로 조립하지 않는다. record 는 `make_record` 가 `judge_product` 로만 만든다.
* `enforce_outcome` 를 건너뛴 record 는 테스트 안에서 `monkeypatch` 로만 만든다.
* PO 검토 (PR #21) 로 더한 테스트. 부모 commit `1c926e5` 의 제품 코드 (테스트는 새 것) 로 돌린 결과와, 규칙을
  하나씩 끈 결과를 적는다.
  * `test_record_with_a_frozen_significance_gate_does_not_load` (4 case): PO 가 적은 위조 JSON (`forged-significance`),
    같은 위조에 `rule` 을 채운 것 (`forged-with-rule`), frozen·미통과, thresholds 없음. 앞의 둘은 부모에서 record 가
    로드되어 실패한다 (DID NOT RAISE). 뒤의 둘은 부모에서도 claim validator 의 gate 조항으로 거부되었고, 메시지가
    달라 실패할 뿐이다. 그래서 부모에서 실패한 것이 위조 로드를 보여 주는 case 는 앞의 둘이다.
  * `test_significance_record_refuses_a_frozen_gate_without_a_rule`: 부모에서 로드되어 실패한다.
  * `test_record_frame_gate_is_frozen_exactly_when_thresholds_are_supplied` (3 case, 양방향): 셋 다 부모에서 로드되어
    실패한다 (PO 의 "thresholds 없이 frame gate frozen" 은 앞의 두 case).
  * `test_spec_refuses_a_repeated_change_range_id`: PO 결정 (b). 부모에서 실패한다.
  * `test_inputs_that_do_not_belong_to_the_spec_are_refused` 에 `datum_check.declaration ≠ spec.datum_declaration`
    한 줄을 더했다. 규칙은 C1 부터 있었으므로 부모에서는 통과하고, 그 규칙을 끄면 실패한다 (전에는 꺼도 실패하는
    테스트가 없었다).
  * 기존 `test_record_change_volume_needs_both_stored_gates_frozen_and_passed` 에는 case (a) (유의성 gate 가 제품
    경로대로 unfrozen) 만 남겼다. 옛 case (b) frozen·미통과, (c) thresholds 없음, (d) "두 gate 가 frozen·passed 이면
    로드된다" 는 `test_record_with_a_frozen_significance_gate_does_not_load` 로 옮겼고, (d) 는 이제 로드되지 않음을
    단언한다.
  * `test_check_change_record_refuses_a_forged_significance_gate` 의 frozen·passed 편집은 이제 `ValidationError` 를
    단언한다 (부모에서는 로드되어 실패한다). 같은 테스트가 `reasons` 편집으로 `check_change_record` 의
    `significance` 대조를 계속 지킨다 (그 대조를 끄면 실패함 확인).

#### C2

계약이 정하지 않았거나 구현에 넘긴 곳, 그리고 C2 에 적용한 PO 결정만 적는다. C1 기록과 달라진 곳은 그렇다고
적는다.

**PO 확인 항목.** 계약이 정하지 않은 곳에서 고른 해석이다. 아래 각 묶음에 "PO 확인 n" 으로 표시했다. 바꾸려면 PO
결정이 필요하다.
1. reference series 가 pair 격자 밖이면 `grid_identical` (U) 로 거부한다 (diagnostics).
2. `artifact_sync_verified_reported` 를 run_dir 의 `remote.json` 에서 읽는다. 그래서 `check_change_record` 가
   `remote.json` 도 결속한다 (3 단계, `check_change_record`).
3. `grid.validity_rule` 의 두 값을 `extract_sections` 의 서명 기본값에서 읽는다 (record 조립).
4. `provenance.parents` 에 닿지 못한 run 의 run·surface id 도 담는다 (record 조립).
5. spec 의 datum declaration 문장을 record notes 에 옮긴다. §10 의 합성 전용 가정이 이 경로로 들어간다 (record 조립).
6. `change_id` 를 CLI 가 아니라 library pipeline 이 만든다. C1 기록을 바꾼다 (record 조립).
7. radial Δr 는 한 epoch 만 관측인 station 을 쓰지 않는다 (diagnostics).

**모듈과 공개 서명.**
* 새 모듈 셋:
  * `minegs/eval/change/pair_load.py`: §6 2–6 단계의 I/O (spec·thresholds 파일, epoch 적재와 결속, 쌍 허용).
  * `minegs/eval/change/pair_measure.py`: 측정 (§5.5·§5.6·§5.2). 순수 함수이고 파일을 읽는 것은
    `read_init_points` 하나다.
  * `minegs/eval/change/pair_eval.py`: library pipeline 과 `check_change_record` 의 artifact 쪽 절반.
* `pair.py` 에 `PairFacts`·`admission_checks`·`rederive_record` 를 더해 `__all__` 로 내보낸다. 새 모듈 셋의 이름은
  `pair` 에서 다시 내보내지 않고 각자의 경로로 import 한다 (`pair_load` 가 `pair` 를 import 한다). C1 모델
  (`pair_records.py`) 과 `minegs/eval/change/__init__.py` 는 바꾸지 않았다.
* 순환 import 를 피하는 방법: `pair_measure` 는 `pair` 를 이름이 아니라 모듈로 import 하고
  (`from minegs.eval.change import pair as _judge`) `u_refusal`·`frame_gate_of` 를 호출할 때 찾는다.
  `check_change_record` 는 `pair_eval` 을 호출 시점에 import 한다.
* 서명:

  ```
  load_spec_file(path) -> LoadedSpec                                 # 2 단계
  resolve_spec_paths(spec, base) -> ChangePairSpec                   # base=None 은 절대 경로만
  load_epoch(role, epoch_input: EpochInput) -> EpochLoad             # 3 단계, epoch 하나
  load_pair(spec, spec_dir) -> LoadedPair                            # 3 단계 A → B, 4–6 단계, 두 EpochSide
  named_shared_inputs(manifest, centerline_file) -> (SharedInputs, 비교 집합)
  PairFacts(...), PairFacts.of_side(side); admission_checks(a, b, spec) -> list[Check]   # 4–6 단계
  measure_pair(series_a, series_b, spec) -> PairMeasurements(stations, change_ranges, stability)
  measure_diagnostics(series_a, series_b, change_ranges, reference_a=None, reference_b=None)
      -> Diagnostics
  measure_datum_check(points_a, points_b, *, T_tls_from_local_a, T_tls_from_local_b, axis,
                      support_ranges_m, declaration, sampling, thresholds) -> DatumCheck
  read_init_points(path) -> ndarray                                  # float64, LOCAL_METRIC
  nn_stats(query, reference); self_spacing_median_m(points); support_mask(axis, points_tls, support_ranges_m)
  evaluate_change_pair(spec_path, *, diagnostic: bool) -> ChangePairRecord   # §6 2–21 단계, 쓰지 않음
  reopen_record(record) -> Reopened; check_derived_lines(record, reopened, product)
  rederive_record(record, inputs: JudgeInputs) -> ProductJudgement
  ```
* AD-2 의 `load_epoch` 는 3 단계의 epoch 하나 적재 (`EpochInput` → `EpochLoad`) 다. AD-2 는 `load_epoch` 를
  `EpochInput` → `EpochSide` 로, 지시서 §4 C2 는 §6 3–5 단계로 적었지만, C1 기록 (4–6 단계가 통과한 뒤에
  `EpochSide` 를 만든다) 대로 4–6 단계 판정과 `EpochSide` 생성은 `load_pair` 가 한다.
* `change.py` docstring 의 "the C2 pair kernel … does not exist yet" 를 현재형으로 고쳤다 (C1 기록의 약속).
  `test_diff_sections_and_the_pair_kernel_share_the_gap_rule_and_the_integrator` 가 두 경로가 같은 coverage helper
  를 부르고 같은 입력에서 같은 ΔV 를 냄을 고정한다.

**2 단계 파일 읽기.**
* spec·thresholds 는 `load_structured` (utf-8-sig) 로 읽는다. 파일 없음, `UnicodeDecodeError` (UTF-8 로 저장하라는
  안내, BOM 허용), YAML 오류, JSON 오류는 모두 `spec_file`/`thresholds_file` (U) 다. YAML 오류는 위치만 적고
  내용은 적지 않는다 (`VersionedModel.load` 선례).
* thresholds 경로도 spec 파일 디렉터리 기준이다. `spec_sha256`·`thresholds_sha256` 은 원래 파일 바이트의
  `sha256_file` 이다. 파싱과 digest 가 같은 파일을 두 번 읽지만 digest 는 기록 전용이라 그대로 두었다.
* `resolve_spec_paths(spec, None)` 과 `load_pair(spec, None)` 은 모든 경로가 절대 경로인 spec (record 에 저장된
  해석된 spec, §4.1) 만 받는다. 상대 경로는 cwd 에 기대므로 `spec_file` (U) 로 거부한다. `load_epoch` 도 같다.
* 지시서 §3.4 의 계약 밖 테스트 (한글 디렉터리, UTF-8 BOM, spec 디렉터리 기준 상대 경로, cp949 거부) 는 library
  수준에서 다음 둘이 한다. 한글 디렉터리 아래에는 spec 만 두었다 (threshold·dataset 은 아니다). 동작은 바꾸지
  않았고, CLI 수준은 C3 다.
  * `test_spec_paths_resolve_against_the_spec_file_not_the_cwd`
  * `test_an_unreadable_spec_file_is_refused_by_name`

**3 단계 적재와 결속 (§4.4).**
* epoch A 를 3 단계 끝까지 적재한 뒤 B 를 적재한다 (`test_step_3_loads_epoch_a_completely_before_epoch_b`). 한
  epoch 안의 순서는 manifest → dataset hash 재계산 → `build_config_verified` → dataset 축 → section record 와
  reference section record 의 `check_section_record` → run 도달 → `run_binding` → `e2e_report_binding` 이다.
* manifest 를 읽지 못함 (파일 없음, strict layout 위반) 은 닫힌 어휘 안에서 `build_config_verified` 로 낸다. 대조할
  `config_hash` 가 없기 때문이다.
* `build_config.json` 은 utf-8 artifact 로 읽는다. 없음·읽기 불가·`config` 블록 없음·`config_hash` 불일치는
  `build_config_verified` 다. 그 뒤 `config` 의 `source_frame`·`initialization`·`centerline` 하위 블록만 각자의
  모델 (`SourceFrameConfig`·`InitializationConfig`·`CenterlineConfig`) 로 검증하고 다섯 값 (`mode`·
  `T_tls_from_source`·`voxel_m`·`max_points`·`centerline.file`) 만 쓴다.
  * `source_frame`·`initialization` 에 키가 없으면 기본값을 채우지 않고 `build_config_verified` 로 거부한다.
  * `config.centerline` 이 없으면 공급 centerline 이 없는 것으로 읽는다 (입력 증인 digest 가 null, 6 단계 E).
* section record 의 파일 없음·JSON/UTF-8 오류·YAML 오류·schema 위반·bare series 는 `section_record` (U) 다.
  YAML 오류 (`.yaml`/`.yml` 로 저장한 record) 는 spec·threshold 파일처럼 위치만 적고 내용은 적지 않는다
  (C2 hostile review H-1). `check_change_record` 의 재오픈도 같은 거부를 받고, 그 밖의 YAML 오류도
  `ContractError` 로 바꾼다. manifest 에
  centerline 이 없거나 축 파일을 읽지 못해도 `section_record` 다 (`check_section_record` 가 축을 대조하기 때문이다).
  `LOCAL_METRIC` 축은 대조에만 쓰려고 TLS_GLOBAL 로 옮기고, frame 자체는 6 단계 `axis_common` 이 거부한다.
* reference section 에도 `check_section_record` 를 돌린다. kind 는 검사하지 않는다 (계약에 규칙이 없다).
* run 도달은 §5.4-6 의 세 조건 그대로다. `check_run` 실패와 `run.run_id ≠ surface.run_id` 는 모두 `run_binding`
  (U) 다.
* e2e report 는 `Phase2Report.load` (strict schema) 로 읽는다. 파일 없음·읽기 불가와 세 키의 null·불일치는
  `e2e_report_binding` (U) 이고 메시지에 해당 필드를 모두 적는다. `real_renderer_execution` 은
  `report.reconstruction.real_renderer_execution is True` 다.
* run 에 닿지 못하면 적재기 note "epoch x reaches no run (compute=null …)" 를 남기고, spec 이 report 를 이름
  붙였으면 "; its e2e report was not read" 를 덧붙인다 (§4.3 "notes 에 기록").
* §5.1-4 의 공유 입력은 path 로 찾아 그 asset 만 뺀다. digest 값으로 빼지 않으므로 같은 바이트의 다른 입력은 비교
  집합에 남는다. path 하나에 서로 다른 digest 가 여럿 걸리면 그 공유 입력의 digest 는 null 이고 (입력 증인 E) 그
  asset 은 모두 빠진다. `raw_asset_sha256` 은 정렬·중복 제거한 비교 집합이다.
* `claim_evidence_refusal`·`max_point_gap_m` 은 change ∪ stability range 로 `check_claim_evidence` 를 돈 결과다.
  그 안에서 난 `ContractError` (depth manifest 재검증 실패, legacy `chunk_id` run 의 view 미결정 등) 는 U 가 아니라
  "claim evidence could not be re-derived" 로 시작하는 claim evidence 거부 (E) 로 기록한다 (§4.4 표에서 재절단은
  E). 그래서 legacy chunk run 은 10 단계 N 이 class 를 정한다.
* `compute` (§5.8, 닿은 `run.json`):
  * `expected_trainer_config_sha256 = config_hash(run.expected_trainer_config)`. fingerprint 의 `canonical_json`
    비교를 고정 폭으로 담은 것이다.
  * `depth_supervision_used = run.depth_supervision is not None`.
  * `remote_provider_execution = runner == "runpod" and remote_execution is not None` (`compare_execution` 선례).
  * `run_dir` 은 surface 가 기록한 경로를 `str(Path(…))` 로 적은 것이다 (resolve 하지 않는다).
  * `depth_manifest_id` 는 `surface.parameters`, `renderer {name, version}` 은 depth_dir 의
    `DepthManifest.renderer` 에서 읽는다. surface 가 `minegs_render` 이고 manifest 가 있을 때만 채운다. manifest 를
    읽지 못하면 둘 다 null 이다 (그때는 claim evidence 가 E 로 거부한다).
  * **PO 확인 2.** `artifact_sync_verified_reported` 는 `run.json` 에 없다 (§5.8 은 compute 를 `run.json` 에서
    읽는다고 적는다). run_dir 의 `remote.json` 이 보고하는 값을 읽는다 (`compare_execution` 선례). 파일이 없으면
    null 이고, 읽을 수 없으면 거부 사유를 만들지 않고 null 과 note 다 (판정에 쓰지 않는 정보다). 파일에 키가 없으면
    false 다 (producer `RemoteExecutionRecord` 는 늘 쓴다). `check_change_record` 가 `EpochSide` 전체를 대조하므로
    기록 뒤 보고값이 바뀌게 `remote.json` 을 고치거나 지우면 거부된다. §4.3 의 재오픈 목록에는 `remote.json` 이
    없다. 이 값을 늘 null 로 두거나 대조에서 빼려면 PO 결정이 필요하다.
* `execution.real_gpu_training` 은 run 에 닿았고 `real_gpu_evidence(run)` 일 때 true 다.
* `holdout_ranges_m` 은 바뀌지 않은 `judge(manifest).holdout_ranges_m` 이고, 그 `Judgement` 는 `LoadedEpoch` 로
  넘긴다 (`EpochSide` 에 사본 없음).
* init 점은 manifest 의 `initialization.file` 과 무관하게 `dataset_dir/init_points.ply` (`DATASET_HASH_PATTERNS` 가
  이름으로 묶는 파일, AD-4) 와 그 sha256 이다. `sampling` 의 `voxel_m`·`max_points` 는 `config.initialization`,
  `n_points` 는 `manifest.initialization.n_points` 다.
* 적재한 사실이 `EpochSide` validator 를 통과하지 못하면 pydantic `ValidationError` 를 감싼 `ContractError` 다.

**4–6 단계 (PO 결정 (a)).**
* PO 결정 (2026-12-12, C1 기록) 대로 계약은 개정하지 않고, 적재를 단계로 나눠 5·6 단계를 판정한다.
* 4–6 단계 U 의 구현은 `pair.py` 의 `admission_checks(a: PairFacts, b: PairFacts, spec)` 하나다.
  * 적재기는 manifest 와 검증된 `build_config.json` 에서 `PairFacts` 를 만든다. registration 유무,
    `CenterlineRef.frame`, 공유 입력을 뺀 비교 집합이 여기 들어간다. 두 epoch 의 3 단계가 끝난 뒤 한 번 부르고,
    통과한 뒤에만 `EpochSide` 를 만든다.
  * `judge_change` 는 `PairFacts.of_side(side)` 로 같은 함수를 부르고 그 뒤 7–9 단계를 돈다. `of_side` 는
    `EpochSide` 에 필드가 없는 registration (없음) 과 `CenterlineRef.frame` (`TLS_GLOBAL`) 을 "이미 허용됨" 으로
    재진술한다.
  * 함수 안의 순서는 §6 그대로다. 4 단계 (`epoch_declared`·`epoch_ids_distinct`·`dataset_distinct`·
    `raw_assets_disjoint`·`spec_expectations`, 역순 날짜의 `capture_order`), 5 단계 `source_admissible` (source·
    scale·registration·회전의 위반을 한 메시지에 모두), 6 단계 `axis_common` (축 digest 와 두 manifest 의 frame).
  * 새로 생긴 실패 문구는 registration 과 `CenterlineRef.frame` 둘뿐이다. `judge_change` 의 동작과 그 C1 표
    테스트는 그대로다. 검증된 `EpochSide` 에서는 source·scale·registration 분기에 닿지 않는다 (방어용 재진술).
  * `EpochSide` 의 `source`·`scale_basis` 는 허용된 뒤에 `"tls"`·`"tls_pose"` 로 채운다.
* PO 조건의 테스트 (`tests/test_change_pair_load.py`):
  * `test_the_loader_runs_the_same_step_4_6_checks_judge_change_runs`: `pair_load.admission_checks` 를 spy 로
    감싼다. 적재기가 정확히 한 번 부르고, 받은 facts 가 각 side 의 `PairFacts.of_side` 와 같고 (role,
    capture_epoch, dataset_id·hash, 비교 집합, source, scale_basis, 축 sha, `T_tls_from_local`), registration 이
    없고 frame 이 `TLS_GLOBAL` 임을 단언한다.
  * `test_a_pair_breaking_step_4_and_a_later_step_is_refused_at_step_4` (4 case: registration, source,
    scale_basis, centerline_frame): B 에 A 의 `capture_epoch.id` 와 5·6 단계 위반을 함께 넣으면
    `epoch_ids_distinct` 로 거부된다. 같은 5·6 단계 위반만 넣으면 그 check 이름으로 거부된다.
  * `test_an_inadmissible_epoch_is_refused_at_source_admissible` (sim3_to_tls, known_target, scale 없음, video,
    registration, 회전): manifest 를 고친 뒤 다시 자른다 (§9 방식). 고치기 전에 자른 section 이 3 단계
    `section_record` 로 거부됨도 함께 단언한다.
  * `test_a_centerline_not_in_tls_global_is_refused_at_axis_common`.
  * 순서 변형 확인은 §12.5 C2 에 적는다.

**측정 (§5.5).**
* station 이 관측인지는 coverage 의 `_stations` 규칙 하나로 정한다 (`valid` 가 아니거나 면적이 유한하지 않으면
  관측이 아니다). `StationDelta.valid_x`·`area_x_m2` 도 이 규칙을 따른다.
* station chainage 는 두 epoch chainage 의 평균 `(s_a + s_b) / 2` 다. `diff_sections` 와 같은 선택이고, 같은
  격자로 자른 두 series 에서는 격자 값 그대로다. `empty_bins`·`radii_m` 은 `_stations` 와 같은 stable 정렬로
  station 에 붙인다.
* kernel 은 7 단계 규칙 (interval·thickness·bins 정확 일치, frame `TLS_GLOBAL`, station 목록 `EPS_M`, station 하나
  이상) 을 다시 확인하고 어기면 같은 이름 `grid_identical` (U) 로 거부한다. 새 규칙이 아니라 재진술이다. 격자가
  다르면 station 별 짝짓기가 뜻이 없기 때문이다.
* 8 단계 읽기 (C2 hostile review H-2): change·stability range 의 `hi − lo` 가 `EPS_M` 이하이면 float 으로는
  `lo < hi` 라 2 단계 `spec_file` 을 통과해도 공통 격자 위에서는 station 하나다. §4.1 "lo < hi, 공통 격자 station"
  을 격자 위에서 읽어 `spec_ranges` (U) 로 거부한다. 판정은 `pair.empty_on_the_grid` 하나다. 조건은
  `plan_integration` 이 이름 없이 거부하는 것과 같다. 8 단계는 `judge_change` 에 있지만 제품 경로는 그 입력인 측정을
  먼저 하므로, `measure_pair` 가 적분 전에 같은 함수로 같은 이름의 거부를 낸다 (7 단계 `_pair` 다음).
* role·range_id 는 coverage 의 포함 규칙 (양 끝 포함, `EPS_M`) 으로 정한다. 두 range 에 걸친 station 은 spec 순서의
  첫 change range, 없으면 첫 stability range 에 붙이고 kernel 은 거부하지 않는다. 그래서 거부 이름은 §6 순서대로
  `judge_change` 8 단계 `spec_ranges` 가 정한다.
* range ΔV 는 range 안 station 의 ΔA 에 `segmented_integral(..., max_step=interval_m)` 을 쓴 값이고, 차분 span 이
  없으면 null 이다. `volume_a_m3`·`volume_b_m3` 는 `plan_integration(series, [range])` 의 segment 부피 합이고,
  segment 가 없으면 null 이다 (0.0 이 아니다).
* `missing_intervals_m` 은 선언 range − `differenced_intervals_m` 이다 (`CoverageReport.missing` 이 요청 구간
  기준인 것과 같은 정의. `ChangeReport` 는 같은 뺄셈을 공통 envelope 에서 한다).
* `a_only_intervals_m`·`b_only_intervals_m` (C2 review 에서 고침):
  * `a_only` 는 선언 range 안 (coverage 포함 규칙) 의 station 가운데 A 는 관측이고 B 는 관측이 아닌 것이다.
    `b_only` 는 대칭이다.
  * 연속한 격자 station 의 최대 run 을 `(첫 station chainage, 마지막 station chainage)` 로 낸다. station 하나는
    `(s, s)` 다. chainage 는 `StationDelta.chainage_m` 이고, 적분하지 않는다.
  * "연속" 은 한 격자 step 이내다 (`finite_runs(..., max_step=interval_m)`, 적분과 같은 gap 규칙). 두 series
    모두에서 빠진 station 행이 있으면 run 이 거기서 끊긴다.
  * 처음 구현 ("그 epoch 의 적분 span − 차분 span") 은 §5.5 의 정의가 아니어서 고쳤다. 그 구현에서는 두 epoch 모두
    valid 인 station 이 들어가고 한 epoch 만 valid 인 station 이 빠졌다. C1 모델 (`list[Interval]`) 은 그대로다.
* `interpolated_bin_fraction_a/b` 는 그 epoch 의 `coverage_x.interpolated_bin_fraction` 이다.

**안정 구간 (§5.6).**
* `delta_area_m2` 는 role `stability` 이고 ΔA 가 non-null 인 station 의 값을 station 순서로 담는다. 요약은
  `stability_summary` 그대로이므로 validator 와 bitwise 같다.
* range 별 ΔV 는 change range 와 같은 kernel 이고, coverage 는 range 마다 `plan_integration` 의 것이다.
* `delta_volume_per_m_m2` 는 ΔV ÷ 차분 span 길이의 합이다. 선언 range 길이로 나누면 관측되지 않은 부분을 ΔA = 0
  으로 읽게 된다. ΔV 가 null 이면 null 이다.
* spec 에 stability range 가 없으면 `stability = None` 이다.

**DatumCheck (§5.2).**
* 축은 dataset A 의 TLS_GLOBAL `centerline.csv` 다 (6 단계가 B 와 같은 바이트임을 보였다). 점은 두 dataset hash
  안의 `init_points.ply` 이고 `read_init_points` (`read_ply`) 로 읽는다. frame 주석이 `LOCAL_METRIC` 이 아니면
  `ContractError` 다 (`assert_no_holdout_leak` 선례). f4 → float64 변환은 정확하다.
* 재진술 확인: `T_tls_from_local` 의 회전은 빌더·5 단계와 같은 `np.allclose(R, I, atol=1e-12)` 로 보고 어기면
  `source_admissible` (U), 축의 frame 이 `TLS_GLOBAL` 이 아니면 `axis_common` (U) 이다. 적재가 먼저 거부하므로
  제품 경로에서는 닿지 않는다. 점 좌표가 유한하지 않으면 cKDTree 의 `ValueError` 대신 `ContractError` 다.
* 조건화: `t_ab = t_B − t_A` (float64) 를 한 번 계산해 B 의 점에 더한다. 기록값 `t_localA_from_localB_m` 은 그
  float64 벡터 그대로다.
* support: 각 epoch 의 점을 자기 `t` 로 TLS_GLOBAL 에 옮기고 (`x + t`) `Centerline.project` 로 chainage 를 구한다.
  빌더의 holdout 판정과 같은 투영이고, 축 끝 밖의 점은 끝 chainage 로 clamp 된다. 닫힌 `lo ≤ s ≤ hi` 안의 점만
  쓴다 (`holdout_mask` 와 같은 규칙, 여유 없음).
* 최근접 거리는 `scipy.spatial.cKDTree(reference).query(query, k=1)` 다 (float64 유클리드,
  `distance_upper_bound` 없음). 기준 쪽 점이 0 이면 그 방향은 n = 0 이고 통계는 null 이다.
* median·p90·p95 는 모두 `numpy.percentile(..., method="linear")` (`PERCENTILE_METHOD`, numpy 기본값, Hyndman–Fan
  type 7) 다. max 는 최대 거리, rmse 는 `sqrt(mean(d²))` 다. clip·trim 은 없다.
* `self_spacing_median_m_x` 는 그 epoch 의 support 점에서 자기 외 최근접 점까지 거리의 중앙값이다 (같은
  percentile). 점이 2 개 미만이면 null 이고 중복점은 0 으로 센다. 측정에 쓴 표본의 간격이므로 support 점으로 정했다.
* gate 는 `frame_gate_of(측정 block, thresholds.frame_gate)` 로만 채운다. 입력은 `ChangeThresholds | None` 이고
  `GateVerdict` 는 받지 않는다. record 에는 `judge_product` 가 낸 frame verdict 를 넣는다. 같은 함수·같은 입력이라
  값이 같다 (`test_the_stored_gate_is_the_one_the_product_path_derives`).
* `sampling` 은 적재기가 읽은 사실을 그대로 받는다. 측정은 이것을 검사하지도 threshold 로 쓰지도 않는다.

**diagnostics (§5.5 (a)(b)).**
* `reference_change` 는 두 epoch 모두 reference series 가 있을 때만 만들고, 하나라도 없으면 null 이다. ΔV_ref 는
  같은 kernel 이고, `gs_minus_ref_m3` 는 두 ΔV 가 모두 non-null 일 때만 숫자다.
* **PO 확인 1.** reference series 가 서로, 그리고 claim section 과 같은 격자가 아니면 `grid_identical` (U) 로
  거부한다. §5.5 (a) 는 "같은 격자" 라고만 적고 그렇지 않은 경우를 정하지 않았다. 서로 다른 station 집합끼리의
  ΔV_GS − ΔV_ref 는 뜻이 없어서 조용히 null 로 두지 않았다. null 과 note 를 원하면 PO 결정이 필요하다
  (`test_a_reference_section_on_another_grid_is_refused_at_grid_identical`).
* 그래서 `evaluate_change_pair` 는 `diagnostic` 이 아니어도 diagnostics 를 `enforce_outcome` 전에 계산한다. 이 U
  가 어떤 E·P·N 예외보다 먼저 나오게 하려는 것이고, 거부되는 실행에서 측정 한 번이 더 든다.
* `radial_delta` 는 두 epoch 모두 관측인 station 만 쓴다. bin 마다 두 반경이 모두 있으면 `r_B − r_A` 를 내고,
  하나라도 `None` 이면 빼고 `bins_excluded_interpolated` 로 센다. 관측 section 의 `None` bin 은 정확히 보간된
  bin 이다 (`extract_sections`). `bins_compared + bins_excluded_interpolated = angle_bins × 쓴 station 수` 다.
* **PO 확인 7.** 한 epoch 만 관측인 station 의 bin 은 radial Δr 에 쓰지 않는다. invalid section 의 빈 bin 은
  보간된 것이 아니어서 `RadialDelta` 의 두 개수 어디에도 맞지 않기 때문이다. 계약은 이 경우를 정하지 않았다.
* `RadialDelta.per_station` 은 C1 대로 `list[dict]` 이고, 키를 `RADIAL_PER_STATION_KEYS` 로 고정했다:
  `chainage_m`, `delta_r_m` (bin 별 `float | None`, `None` 은 제외), `bins_compared`,
  `bins_excluded_interpolated`. 모델은 바꾸지 않았다.
* `check_change_record` 는 diagnostics 를 다시 계산하지 않는다 (§4.3 의 한계).

**record 조립과 change_id.**
* `evaluate_change_pair(spec_path, *, diagnostic)` 은 record 객체를 돌려줄 뿐 아무것도 쓰지 않는다. 1 단계
  (write-once) 와 파일 쓰기는 C3 CLI 의 몫이다.
* 순서: `load_spec_file` (2) → `load_pair(loaded.spec, None)` (3–6) → `measure_pair` → `read_init_points`·
  `measure_datum_check` → `measure_diagnostics` → `JudgeInputs.judge_product(thresholds)` (7–21, 제품 경로의 유일한
  판정 입구) → `enforce_outcome` → record 조립. 측정 단계의 격자 재진술도 7 단계 이름이므로 모든 U 가 어떤 E·P·N
  예외보다 먼저 나온다.
* **PO 확인 6.** C1 기록은 "`change_id` (`make_id("change")`) 는 record 를 쓰는 CLI (C3) 가 만든다" 였다. record
  를 조립하는 곳이 library pipeline 이 되었으므로 `make_id("change")` 도 `evaluate_change_pair` 가 부른다. CLI 는
  받은 record 를 write-once 로 쓰기만 한다. 이 줄이 C1 기록의 그 문장을 대신한다.
* `grid` 는 공통 격자 (7 단계로 두 epoch 의 격자가 같다) 와 측정한 station 의 수·처음·끝이다.
  `validity_rule.code_commit` 은 record provenance 의 `git_commit` 과 같은 값이다.
* **PO 확인 3.** `validity_rule` 의 `min_points`·`max_missing_bins` 는 `extract_sections` 의 서명 기본값에서
  읽는다. `build_section_record` 가 둘 다 넘기지 않기 때문이다 (`max_missing_bins` 기본값 None 은
  `angle_bins // 10`). 상수를 복사하지 않아 record 가 코드가 한 일을 적는다. 그 기본값이 바뀌면
  `check_change_record` 가 같은 방식으로 재도출하므로 옛 record 는 거부된다.
* `datum_check.gate` 는 `judge_product` 가 낸 frame verdict 다.
* manifest 에 `initialization.n_points` 가 없으면 `DatumCheck.sampling` 을 진술할 수 없으므로 새 check 이름 없이
  `ContractError` 로 거부한다. TLS 빌더는 늘 쓰므로 오늘의 artifact 로는 닿지 않는다.
* `notes` 는 도출값이고 `check_change_record` 가 다시 도출해 대조한다. 순서:
  1. 적재기 note: run 에 닿지 못함 (그때 spec 이 이름 붙인 e2e report 를 읽지 않음), `remote.json` 읽기 불가.
  2. C1 이 refusal reason 앞에 둔 고정 구절로 시작하는 check 마다 `"<check> (<status>): <reason>"`
     (`NOTE_PHRASES`: `axis_input_witness` "axis not common", `slab_containment` "evaluated over training
     chainage", `frame_gate` "no frozen frame thresholds"). `frame_gate` 가 구조적으로 refused 이면 (support 없음
     등) reason 이 고정 구절로 시작하지 않으므로 note 는 없다. refusal 은 `judgement.refusals` 에 그대로 있다.
  3. spec 의 datum declaration 문장. 머리에 `"datum declaration (recorded and digested, not evidence, §5.2): "`
     를 붙인다.
* **PO 확인 5.** 3 번 줄은 운영자가 쓴 자유 문장을 notes 에 옮긴다. §10 은 합성 전용 가정 (같은 SOURCE frame) 을
  record notes 에 적으라고 하지만, 제품 pipeline 에는 fixture 전용 입력이 없다. 그래서 그 가정은 spec 의 선언문을
  거쳐 들어간다 (테스트 fixture 의 선언문이 그 가정을 적는다). 원하지 않으면 §10 을 채울 다른 경로가 필요하다.
* `provenance = stamp(config={"spec": 저장된 spec (절대 경로), "thresholds": record thresholds | null},
  parents=…)` 다. parents 는 A 다음 B 의 `dataset_id`·`section_source.run_id`·`section_source.surface_id`·
  `section_id` 에서 빈 값을 뺀 것이다.
* **PO 확인 4.** parents 의 run·surface id 는 section record 가 이름 붙인 계보이고, run 에 닿았는지와 무관하다.
  surface 가 지워져 `compute = null` 인 epoch 도 section 이 이름 붙인 run·surface id 를 담는다 (`raw_cloud` 는 둘 다
  없다). §4.3 은 "빈 값 제외" 만 적는다.

**check_change_record 재오픈·재계산 (§4.3).**
* artifact 위치: §4.1 대로 record 의 `spec` 에 해석된 절대 경로가 있으므로, 새 필드 없이 `load_pair(record.spec,
  None)` 으로 같은 적재기를 다시 돈다. spec·thresholds 파일은 열지 않고 `record.thresholds` 를 쓴다. 저장된 spec
  에 상대 경로가 있으면 `spec_file` (U) 로 거부된다.
* 순서:
  1. `recorded_judge_inputs(record)`: record 의 grid 가 자기 station 의 grid 인지 본다.
  2. `reopen_record`: 같은 적재기로 dataset hash 재계산, manifest 재독 (`judge()`·identity·frame), `config_hash`
     재도출, section record 재독과 `check_section_record`, surface 재절단 (`check_claim_evidence`). run 에 닿는
     epoch 는 `check_run`·compute·`real_gpu_evidence` 와 e2e report 의 내용 결속. 그 위에서 같은 측정 함수로
     stations·change_ranges·stability·DatumCheck 를 다시 계산한다.
  3. `rederive_record(record, reopened.inputs)`: gate·judgement·claim·`order_basis`·`execution`·`axis`·
     `maturity`·§6 outcome. 7 단계는 이제 다시 읽은 두 section series 의 epoch 별 격자로 판정한다 (C1 이 C2 에
     남긴 것).
  4. `check_derived_lines`: notes, provenance 의 `config_hash`·`parent_ids`.
* 대조 범위 (JSON 형태로 정확히):
  * `EpochSide` 둘은 전체를 대조한다. `execution.e2e_report_sha256` 만 값이 아니라 있음/없음을 대조한다 (§4.4:
    finalise 가 같은 report 를 다시 쓴다).
  * `grid` 는 `validity_rule.code_commit` (쓴 commit, 재도출할 수 없다) 을 뺀다.
  * `stations`·`change_ranges`·`stability` 는 전부, `datum_check` 는 `gate` 를 뺀 측정값이다 (gate 는 3 에서
    대조한다).
  * 대조하지 않는 것: `diagnostics`, `spec_sha256`·`thresholds_sha256` (파일을 다시 열지 않는다), provenance 의
    `config_hash`·`parent_ids` 밖의 필드 (`git_commit`·`tool_versions`·`created_at` 등).
* 거부 메시지는 처음 다른 위치를 점 경로로 적는다 (예: `stability.delta_area_m2.0`, `datum_check.b_to_a.p90_m`).
* 다시 열 때 적재기의 U 거부는 원래 check 이름을 담은 `ContractError` ("do not re-open as recorded") 로,
  `OSError`·`ValueError` 는 "cannot be re-opened" `ContractError` 로 바꾼다 (exit 1 traceback 이 되지 않게).
* 기록 뒤 재빌드된 dataset 은 section record 의 `dataset_hash` 대조 (`section_record`) 에서 stale 로 거부된다. 같은
  경로에 section 을 다시 잘라도 `EpochSide` (section id·claim evidence) 대조에서 거부된다.
* C1 의 재도출 본문은 `rederive_record` 로 떼어 냈다 (동작·메시지는 C1 그대로, 입력만 인자). `recorded_judge_inputs`
  는 "record 가 스스로 적은 입력" 으로 남는다. 위 1 과, artifact 가 없는 in-memory record 위의 순수 테스트에
  쓰이며, 그것만으로는 record 검사가 아니다. C1 기록의 한계 ("저장된 측정값을 verdict 와 일관되게 고친 record 는
  C2 전까지 잡히지 않는다") 는 여기서 닫혔다.
* 관찰 (계약 문장보다 엄격한 쪽, 고치지 않음): §4.3 은 "저장된 threshold 를 고쳐도 다시 도출한 verdict 가 바뀌지
  않으면 이 함수는 잡지 못한다" 고 적는다. `rederive_record` 에서는 그대로다
  (`test_rederivation_refuses_thresholds_edited_to_change_the_verdict`). `check_change_record` 전체는 그런 수정도
  `provenance.config_hash` 불일치로 거부한다 (위 4). 다만 `config_hash` 를 함께 다시 계산한 수정은 §4.3 문장대로
  잡지 못한다. 이 동작을 고정하는 테스트는 없고, C4 가 §12.6 에 반영한다.
* C1 테스트 조정: `check_change_record` 가 artifact 를 다시 열게 되어 (§4.3), artifact 가 없는 in-memory record 를
  받던 `tests/test_change_pair_judge.py` 의 호출 18 곳을 helper `rederive(rec)` (=
  `rederive_record(rec, recorded_judge_inputs(rec))`) 로 바꿨다. 단언·메시지는 그대로다.
  * 이름이 `test_check_change_record_*` 이던 C1 테스트 8 개는 `test_rederivation_*` 로 바꿨다. C1 기록의
    `test_check_change_record_refuses_a_forged_significance_gate` 는 이제
    `test_rederivation_refuses_a_forged_significance_gate` 다.
  * 같은 in-memory record 를 `check_change_record` 에 넣으면 "do not re-open as recorded" 로 거부됨은
    `test_a_record_whose_artifacts_do_not_exist_is_refused` 가 고정한다.
* C1 의 PO 검토 수정 (`2a06ad5`) 에 맞춰 고친 C2 record 테스트 둘 (`tests/test_change_pair_record.py`):
  * `test_an_edited_significance_gate_is_refused`: frozen·passed 편집은 `ValidationError` 다 (record 가 로드되지
    않는다). 모델이 볼 수 없는 `reasons` 편집은 `check_change_record` 가 "stored significance does not follow" 로
    거부한다.
  * `test_a_record_forged_to_claim_change_volume_is_refused` (no-rule·with-rule): written record 의 check 를 모두
    pass, claim 을 `change_volume`, 유의성 gate 를 frozen·passed 로 고치면 `model_validate` (`ValidationError`)
    로도 `ChangePairRecord.load` (`ContractError`) 로도 로드되지 않는다. 그래서 §9 record 의 이 항목은
    `check_change_record` 앞의 load 단계에서 거부된다.

**테스트 fixture.** 계약 밖 규칙은 없다.
* `tests/change_pair_epochs.py` 는 실제 빌더로 epoch 를 만든다. 두 staging seed (0, 1), 명시 `R_e57cam_from_cam`
  `MATTERPORT_LIKE`, 공급 TLS_GLOBAL 축 파일 하나다. 기준 쌍은 e2e `Workflow.execute` (stand-in trainer, 늦게 묶은
  `TunnelDepthRenderer`) 로 surface·run·e2e report 를 디스크에 만든다.
* B 는 `explicit_transform` + 단위 행렬로 선언해, `config.source_frame.T_tls_from_source` 가 non-null 인 빌드도
  기준 쌍에 둔다 (§9 의 config 편집 테스트가 추가 빌드 없이 돈다). 같은 SOURCE frame 은 합성 전용 가정이고 (§10)
  helper docstring 과 spec 의 datum declaration 에 그렇게 적는다.
* 범위: 길이 60 m, holdout [20, 40], change [24, 28], stability [32, 36], datum support [4, 14] (init 점 있음).
  격자 1.0 m / 0.5 m / 72 bin.
* e2e depth→surface 의 stride 는 1 이다. 64 px 면에서 두 station 사이 slab 은 전방 면에서 약 1 px 폭이라 stride 2
  는 change·stability station 을 invalid 로 만든다 (probe: stride 2 에서 23–26 m·34–37 m invalid).
* session 캐시는 fixture 가 아니라 `tmp_path_factory.getbasetemp()` 를 키로 하는 모듈 dict 다. 같은 fixture 함수를
  여러 테스트 모듈이 import 하면 모듈마다 따로 계산되기 때문이다. 고치는 테스트는 사본 (`copy_dataset`,
  `tampered_epoch`) 이나 새로 만든 run→depth→surface→section chain (`fresh_surface_chain`) 만 고친다.
* `TEST_FRAME_GATE` (1.0 m, 1.0 m, 100) 는 테스트 코드 안에만 있는 값이다. PO freeze 도 제안도 아니다. 기준 쌍의
  datum p90 (수 cm) 이 통과하도록 느슨하게 두어, 테스트가 통계 하나를 경계 너머로 옮길 수 있게 했다.
* 거부 fixture:
  * invalid station: 렌더 cloud 에서 25.6–26.4 m 의 벽을 지운 fresh surface chain 이다 (station 26 의 slab
    [25.75, 26.25] 에 실제로 점이 없다). surface 기준이라 15 단계 `coverage_complete` 가 class 를 정한다.
  * 막장 전진: A 의 raw cloud 를 26.4 m 이후 지우고 같은 격자로 자른다 (`masked_tls_cloud`).
  * reconstruction protocol 의 B: manifest 의 test group 을 train 으로 옮기고 `points_excluded=false` 로 고쳐 다시
    자른다 (holdout range 는 남아 slab 은 통과한다). "B 의 holdout 밖 change range" 는 B 의 holdout 을 [30, 40]
    (init 제외 구간 안) 으로 고쳐 다시 자른다.
  * RunPod run: 기본값과 다른 compute identity 의 stand-in run 을 `make_run` 으로 만든 뒤 `run.json` 의 `runner`
    만 `runpod` 로 고친다 (`make_run` 은 local run 만 쓴다). `remote.json` 은 손으로 쓰지 않고 producer
    (`RemoteExecutionRecord` + `runpod._write_remote`) 로 쓴다. 읽을 수 없는 경우는 그 파일을 자른 것이다. GPU
    runtime 은 `tests/test_phase4_compare.py::_gpu_runtime` 을 쓴다 (`tests/test_phase5_compose.py` 선례).
  * `surface.json` 의 depth_source 만 고침: 고치기 전에 자른 section 은 3 단계 `section_record` (U) 로 거부되고,
    고친 surface 로 다시 자르면 14 단계 `section_evidence` (E) 만 refused 다.
* §9 단언 해석: `raw_cloud` 기준에서 14 단계보다 앞선 P target (11 `capture_order`, 12 `epoch_protocol`, 13
  `slab_containment`) 은 그 자신이 class 를 정하므로 `ProtocolViolation` 을 단언한다. §9 의 "raw_cloud 기준이면
  exit 2" 는 16 단계 이후 target 에 대한 문장이다.
* 측정 테스트는 dataset 을 materialize 하지 않고 메모리 안의 series 와 격자 점을 쓴다 (`read_init_points` 테스트만
  ply 파일을 쓴다). 정확히 단언하는 값은 모든 연산이 정확한 dyadic 값이 되게 골랐고, 허용치는 없다.
* 테스트 수 (collect): `tests/test_change_pair_load.py` 65, `tests/test_change_pair_measure.py` 26,
  `tests/test_change_pair_record.py` 72 (hostile review H-1·H-2 테스트 5 개 포함).

**§9 중 C3 로 넘긴 것.**
* image-only (`from_sfm`) dataset → 3 단계 `build_config_verified`: SfM 빌드 fixture 가 무거워 C2 에 넣지 않았다.
  같은 거부 경로 (`build_config.json` 없음) 를
  `test_a_generate_dataset_is_refused_at_build_config_verified` 가 지킨다. C3 의 §12.3 대응표에 이 사실과 함께
  적는다.
* "support 에 init 점 없음" 의 materialize 한 데이터 판: C1 표 테스트와 메모리 안의 측정 테스트
  (`test_empty_support_or_no_support_points_is_refused_by_the_frame_gate`) 에만 있다. 이 fixture 의 holdout 밖
  chainage 에는 늘 init 점이 있다.
* 나중 epoch 의 굴착 → 양수 ΔV, known change 에 대한 radial Δr: 메모리 안의 측정 테스트만 있다. materialize 한
  known change 는 C3 의 `StagingSpec.wall_changes`·`known_change` 가 필요하다.
* CLI 항목: `output_write_once`, CLI 의 `--diagnostic` 에서도 `spec_file`, exit code 0/2/3/4, CLI 수준의 한글 경로·
  BOM·cp949, 수동 change-pair smoke.
* G1a·G1b·G1c, 그리고 §12.3 의 §9 → 테스트 이름 대응표. §9 record 셋째 bullet 은 materialize 한 테스트 셋에
  대응한다:
  * `test_a_record_forged_to_claim_change_volume_is_refused`
  * `test_thresholds_edited_to_change_the_frame_verdict_are_refused`
  * `test_a_dataset_rebuilt_after_the_record_is_a_stale_hash`

#### C3

계약이 정하지 않았거나 구현에 넘긴 곳만 적는다. C1·C2 기록이나 C3 구현 중의 결정과 달라진 곳은 그렇다고 적는다.
마감 review 로 고친 곳은 "(review F<n>)"·"(review C3-INV-<n>)" 으로 표시한다.

**CLI (`minegs eval change-pair`, §6).**
* 정의는 `minegs/cli/eval_cmd.py` 의 `change_pair(spec, out, diagnostic=False)` 이고, 고정 이름 상수
  `CHANGE_PAIR_FILE = "change_pair.json"` 도 같은 파일에 있다. 판정은 C2 의 `evaluate_change_pair` 하나다. 새
  옵션은 없다. `check_change_record` 는 library 로 남는다 (§13 #12).
* 1 단계: `os.path.lexists(DIR/change_pair.json)` 이면 spec 을 읽기 전에 `u_refusal("output_write_once", …)` (U,
  exit 2) 다. 같은 이름의 dangling link 도 있는 것으로 본다.
* (review C3-INV-1) `--out` 이 디렉터리가 될 수 없으면 1 단계 바로 뒤, spec 을 읽기 전에 `ContractError` (exit 2)
  로 거부한다. 판정은 `_out_blocker`: `--out` 자신 또는 가장 가까운 존재하는 상위 경로가 디렉터리가 아니다 (파일,
  dangling link, 파일 아래의 경로). 디렉터리로의 link 는 받는다.
  * 계약 §6·§7 은 이 경우의 check 이름을 정하지 않는다. 그래서 새 이름을 만들지 않았고, `output_write_once`
    ("출력 파일이 이미 있음") 도 쓰지 않았다. Phase 8 의 파일인 `--out-root` (`viz/export.py`) 선례를 따른 check
    이름 없는 `ContractError` 다.
  * 전에는 평가를 모두 마친 뒤 `mkdir` 의 `FileExistsError`·`NotADirectoryError` traceback (exit 1) 이었다. 사용자의
    파일은 그때도 바뀌지 않았다.
* 쓰기: 같은 디렉터리에 임시 파일 `.change_pair.json.<hex16>.partial` 을 `os.open(O_CREAT|O_EXCL, 0o666)` (umask
  적용) 으로 만들어 UTF-8 바이트를 쓰고 fsync 한 뒤 `os.link` 로 게시한다. link 는 기존 이름을 바꾸지 않으므로 평가
  중에 생긴 대상도 덮어쓰지 않고, 대상은 완전하게 생기거나 아예 생기지 않는다.
* hard link 가 안 되는 파일 시스템 (FAT/exFAT, 일부 network share) 이거나 link 가 실패하면 `open(target, "xb")` 배타
  생성으로 쓴다.
  * 이 경로도 이미 있는 이름은 `output_write_once` 로 거부하고, 쓰기에 실패하면 만든 파일을 지운다. 임시 파일은
    어느 경우든 지운다.
  * link 실패 뒤의 `FileExistsError` 전용 분기는 지웠다. 변형 확인에서 그 분기를 지워도 배타 생성이 같은 이름을
    같은 거부로 막아 동작이 같았다.
* mkstemp 를 쓰지 않은 이유: 파일이 0o600 이 되어 record 를 쓴 사람만 읽을 수 있다. 다른 산출물과 같은 umask 권한으로
  맞췄다.
* (review C3-INV-1, CLI 구현 때의 결정을 바꾼다) 디렉터리 생성·임시 파일 생성·쓰기의 `OSError` (평가 중에 경로가
  파일이 됨, 권한 없음, 디스크) 는 경로를 적은 `ContractError` (exit 2, "cannot create …"·"cannot write …; nothing
  was written") 다. record 도 임시 파일도 남기지 않는다.
  * 구현 때는 계약에 check 이름이 없다는 이유로 `run_guarded` 관례대로 traceback (exit 1) 으로 두었다.
  * "거부는 traceback 이 아니다" 는 저장소 관례 (ROADMAP §6 의 Phase 8 행, C2 의 재오픈 `OSError` →
    `ContractError`) 를 따라 바꿨다. check 이름은 붙이지 않는다.
* 직렬화는 `VersionedModel.save` 의 JSON 분기와 같은 `json.dumps(record.model_dump(mode="json"), indent=2,
  ensure_ascii=False) + "\n"` 이고, UTF-8 바이트로 쓴다. `ChangePairRecord.load` 로 다시 읽어 같은 방식으로
  직렬화하면 바이트가 같다. `dump_json` 은 거치지 않는다.
* `--out` 디렉터리는 record 를 쓸 때만 만든다. 거부된 실행 (U, 그리고 `--diagnostic` 없는 E·P·N) 은 디렉터리도
  만들지 않는다.
* console 줄은 다음 넷이다. 값은 모두 `rich.markup.escape` 를 거친다.
  * `change pair <change_id>: claim <claim>; epoch a <id> (<dataset_id>), epoch b <id> (<dataset_id>), order
    <order_basis>`
  * `judgement.refusals` 의 줄마다 `refused: …`
  * `record.maturity`
  * `wrote <path>`

  거부 메시지는 `run_guarded` 가 stderr 로 낸다. JSON 은 stdout 에 쓰지 않는다.
* `eval change` 안내문의 "(the claim path, not implemented yet)" 를 "(the claim path)" 로 고쳤다. (review F4)
  `minegs/eval/change/change.py` docstring 의 "(its CLI is not implemented yet)" 도 "(docs/PHASE7_CONTRACT.md §6)"
  으로 고쳤다. 둘 다 C1 기록 ("C3 가 CLI 를 넣을 때 이 문구 … 를 지운다") 의 약속이다.

**문서 (같은 PR).**
* README 에는 CLI 전용 절이 없다. 그래서 Phase 8 절 앞에 "Epoch pair 평가 CLI (Phase 7)" 절을 새로 두었고, "알려진
  한계" 의 "CLI 는 아직 없다" 는 그 절을 가리키게 바꿨다.
* (review F6) 그 절의 exit 설명에 §6 "run 이 없는 epoch" 의 예외를 더했다. compute null 때문에 거부된 run 의존 check
  는 class 를 정하지 않으므로, raw_cloud pair 는 14 단계 앞에 다른 거부가 없으면 exit 2 다. 처음 문장 ("처음 거부된
  check 의 class") 만으로는 raw_cloud pair 가 10 단계 `chunked` 의 class 로 끝나는 것처럼 읽혔다. (review
  C3-INV-1) 디렉터리가 될 수 없는 `--out` 과 쓰기 `OSError` 의 거부도 같은 절에 적었다.
* ROADMAP §6:
  * spec 행의 "CLI 는 아직 없다" 를 CLI 이름과 exit 대응 (U·E 2, P 3, N 4) 으로 바꿨다.
  * `output_write_once` 행을 chunk 행 다음에 새로 넣었다. (review C3-INV-1) 그 다음에 디렉터리가 될 수 없는
    `--out`·쓰기 `OSError` 행을 넣었다. 나머지 "(library)" 행은 그대로다.
* ROADMAP Phase 1C 의 "(CLI 는 아직 없다)" 도 "(Phase 7 계약 §6)" 으로 고쳤다. §6 밖이지만 성숙도 줄이 아니고, 이
  PR 로 거짓이 되는 문장이다.
* 성숙도 줄과 C3 로 낡는 상태 문구 (README 첫머리의 Phase 7 문장, "평가 주장 게이트" 의 "구현은 시작 전", "단계 ·
  상태" 7 행, ROADMAP §1 Phase 7 행·§Phase 7 의 "구현은 시작하지 않았다") 는 §12.1 대로 C4 로 남겼다.

**생성기 확장 (§10, `minegs/core/synthetic_staging.py`).**
* 새 공개 이름은 `FULL_TURN = 2*np.pi`, `WallChange`, `KnownChange`, `StagingSpec.wall_changes:
  tuple[WallChange, ...] = ()`, `StagingResult.known_change: tuple[KnownChange, ...]` 다. 내부 helper 는
  `_checked_wall_changes`·`_wall_radius`·`_bin_edges` 다. `sample_wall(cl, spec, rng)` 의 서명은 그대로다.
* `WallChange` 는 frozen dataclass 다.
  * 다섯 인자는 계약 순서 그대로 모두 필수다. 실수 (bool 제외) 만 받고 float 로 바꾼다.
  * 유한하지 않은 값, `s_lo >= s_hi`, `0 <= theta_lo < theta_hi <= 2π` 밖의 θ 범위는 `ValueError` 다 (같은 모듈의
    `face_order` 선례).
  * (review F7, 생성기 구현 때의 결정을 바꾼다) θ = 0 을 가로지르는 sector 는 줄 수 없다. 한 patch 로는 θ 범위 밖이고,
    θ = 0 에서 나눈 두 patch 는 같은 chainage 에서 2π/0 경계에 맞닿아 아래의 맞닿음 규칙으로 거부된다. 구현 때의
    메시지와 docstring 은 "patch 둘로 준다" 고 안내해 그 자체가 거부되는 형태를 가리켰다. 이제 "지원하지 않는다" 와
    그 이유를 적는다. 계약 §10 은 θ 원점을 넘는 sector 를 요구하지 않으므로 wrap sector 의 이산 truth 는 만들지
    않았다.
* patch 소속은 반열린 구간 `s_lo <= s < s_hi`, `theta_lo <= θ < theta_hi` 이고, 생성기가 뽑은 s·θ 로 판정한다. full
  circle 은 `(0, FULL_TURN)` 이다. 맞닿은 두 patch 는 같은 점을 갖지 않는다.
* θ 원점은 Centerline frame `[t, y, z]` 의 (y, z) 평면이다. `y = up×t`, `z = t×y` 이고 θ = `arctan2(z, y)` mod 2π
  다 (0 = +y, π/2 = crown). 생성기는 `frames_at`, 절단은 `frame_at` 을 쓴다. 이것을 `WallChange` docstring 에 적었다.
* `wall_changes=()` 이면 `sample_wall` 은 예전과 같은 스칼라 `radius_m` 을 곱한다. patch 가 있으면 반경 배열을 쓰고,
  patch 밖의 점은 같은 `radius_m` 값을 곱하므로 바이트가 변하지 않는다. rng 추출 순서는 바꾸지 않았다.
* `known_change` 는 patch 마다 `KnownChange(change, radius_m)` 하나이고 spec 순서를 따른다. 연속 truth 는 property
  `continuous_area_m2`·`continuous_volume_m3` 이다. ((θ_hi−θ_lo)/2)((r+Δr)²−r²) 한 식이 `FULL_TURN/2 == np.pi` 이므로
  full circle 의 π((r+Δr)²−r²)L 과 비트 단위로 같다.
* n-각형 이산 truth 는 bin 수 n 을 받는 method `discrete_area_m2(n)`·`discrete_volume_m3(n)` 이다.
  * 계약이 n 을 정하지 않으므로 `StagingSpec` 에 `angle_bins` 필드를 만들지 않았다.
  * 해석식은 `polygon_area` 의 ½·sin(2π/n)·Σρ_kρ_{k+1} 에서 유도했다. full circle 은 (n/2)sin(2π/n)((r+Δr)²−r²),
    m bin sector 는 ½sin(2π/n)[(m−1)((r+Δr)²−r²) + 2rΔr] 다.
  * ΔV_n = ΔA_n·L 이다. patch 경계가 station 중점이면 trapezoid 적분과 같다.
  * core → eval import 를 만들지 않으려고 이산 truth 는 해석식으로 core 에 둔다. `polygon_area` 와 같음은 테스트가
    bin 반경에 실제 `polygon_area` 를 적용해 확인한다 (10 case).
* "θ 경계가 bin 경계에 있다" 는 절단의 `np.linspace(0, 2π, n+1)` 원소와 정확히 같은 float 이라는 뜻이다. 허용치는
  없다. 아니면 `discrete_*` 가 `ValueError` 로 거부한다. `on_bin_boundaries(n)` 이 판정을 알려 준다. `angle_bins` 는
  정수 ≥ 3 만 받는다.
* 장면 의존 검사 `_checked_wall_changes` 는 `generate_staging` 이 파일을 쓰기 전과 `sample_wall` 에서 한다. 거부하는
  것: `r+Δr <= 0`, centerline chainage `[s_start, s_end]` 밖의 patch, 겹치는 두 patch, `wall_changes` 가
  tuple·list 가 아니거나 원소가 `WallChange` 가 아님. `KnownChange` 자신도 `r > 0`·`r+Δr > 0` 을 확인한다.
* chainage 가 겹치고 θ 경계를 공유하는 두 patch (2π/0 넘김 포함) 는 거부한다. 계약에 없는 거부다. 그 단면의
  n-각형 ΔA 가 patch 별 이산 truth 의 합이 아니기 때문이다 (공유 polygon 변이 R_A·R_B−r² 를 낸다). chainage 에서만
  맞닿거나 θ 에 한 bin 이상 틈이 있는 patch 는 받는다.
* `StagingResult.known_change` 는 기본값 없는 필수 필드다. `StagingResult` 를 만드는 곳은 `generate_staging`
  하나뿐이다.
* 회귀 테스트 (`tests/test_synthetic_staging_changes.py`) 는 `make_centerline`·`wall_colour`·`sample_wall`·station
  loop 의 C3 이전 식을 테스트에 복사한다. 공용 fixture spec (seed 0) 과 spherical spec (seed 1) 에서 centerline·점·
  chainage·rgb·scan PLY 바이트를 비교한다. 기본 `StagingSpec()` 은 sampler 만 비교한다. provenance JSON 은 비교하지
  않는다 (§10).
* 허용치는 모두 테스트 주석에서 유도했다. 기준은 `SOURCE_OFFSET` 크기 좌표의 반 ulp (x: 2^-35 m, y: 2^-32 m,
  z: 2^-47 m) 와 Sterbenz 정확 뺄셈, `polygon_area` 의 n 항 내적 반올림 상한이다.
* 계약 §10·§2 Q14 의 `core/synthetic_staging.py` 줄 인용은 이 확장으로 밀렸다. 지시서대로 이름으로 찾는다.

**G1 (§10, `tests/test_change_pair_g1.py`).**
* G1a·G1b·G1c 는 새 파일 하나에 둔다. 모든 pair 는 CLI (`minegs eval change-pair SPEC --out DIR [--diagnostic]`,
  CliRunner) 로 돈다. 대상 check 는 `--diagnostic` record 로 먼저 단언하고 exit code 를 뒤에 단언한다.
* G1a 장면은 curvature 0, grade 0, noise 0, 반경 2.5 m, 72 bin, 격자 1.0 m / 0.5 m, 길이 60 m 이다. patch 는 둘이다.
  * full circle Δr = +0.25 m, s ∈ [24.5, 27.5), change range [24, 28] (intent excavation).
  * crown sector Δr = −0.125 m, θ ∈ [bin 경계 9, bin 경계 27) = [π/4, 3π/4), s ∈ [29.5, 30.5), change range [29, 31]
    (intent convergence). sector 를 넣은 것은 θ 원점이 bin 경계와 맞는지를 pipeline 전체에서 보이려는 것이다.
  * 두 range 모두 양 끝 station 은 바뀌지 않는다. holdout [20, 40], stability [32, 36], support [4, 14] 는 C2 fixture
    값 그대로다.
* G1a 의 모든 빌드는 `initialization: {voxel_m: null, max_points: 1000000, sparse_max_points: 20000}` (`G1A_INIT`)
  로 만든다. init 점 수가 약 1.9e5 라 cap 에 닿지 않는다. 그래서 LOCAL 원점 변형 (c) 가 같은 A 빌드를 쓴다. 기준
  pair 의 datum 통계는 유한함만 단언한다.
* (review F5) 변형 (c) 의 전제 단언을 고쳤다.
  * `sampling.n_points` 는 빌더의 cap 뒤 개수이고 cap 은 정확히 `max_points` 를 남긴다. 그래서 처음 단언
    `n_points <= max_points` 는 늘 참이었고, B 두 빌드가 subsample 되어도 변형 테스트가 통과했다 (review probe).
  * 이제 A·B·B' 마다 `n_points < max_points` 와, 빌더 자신의 개수 (`build_config.json` 최상위 `initialization`) 에서
    `points_out == points_read − points_removed_by_holdout == n_points` 를 단언한다.
  * 그 블록은 `config_hash` 밖이라 pair evaluator 는 읽지 않는다 (§9 frame). 테스트만 빌더의 기록으로 읽는다.
* B 는 C2 `PLAN_B` 처럼 `explicit_transform` + 단위 행렬로 선언한다. G1b 의 잘못된 빌드는 행렬 (횡 0.25 m 평행이동,
  TLS y) 만 다르다.
* G1a 허용치 유도는 helper `g1a_float64_bounds`·`g1a_volume_bound` 의 주석에 있고, 테스트 함수 안에는 요약 주석이 있다.
  * 분해능: ulp(max|SOURCE_OFFSET|) = 2^-31 m.
  * 그 크기의 반올림은 벽 좌표마다 한 번이다 (생성기의 origin + R·local). 절단기의 p − t 는 Sterbenz 로 정확하다.
  * 그래서 반경 오차는 (√2/2)·ulp + 8u·ρ_max 이고, median 이 이를 보존한다.
  * 면적 감도는 n·sin(2π/n)·ρ_max 다. ΔA 는 두 epoch 라 ×2, ΔV 는 ×range 길이다.
  * `polygon_area`·사다리꼴·truth 닫힌 식의 반올림은 각각 횟수로 센다.
  * 결과는 ΔA 약 1.15e-8 m², ΔV 약 4.6e-8 m³ 다. 측정 오차는 약 1.2e-10 m³ 다. 같은 허용치로 ΔV 가 연속 truth 와는
    다름도 단언한다.
* LOCAL 원점 변형은 원점을 B 의 기본 원점 + (0.013, 0.007, 0) m 로 둔다 (§10 probe 값, `origin_policy: explicit`).
  * 허용치는 δ + (n+8)u·통계값이고 δ = √3·((spacing32_B + spacing32_B')/2 + spacing64) 다.
  * 같은 support 집합임은 B 점이 support 경계에서 δ + 8·spacing64(max|SOURCE_OFFSET|) 보다 멀다는 단언으로 확인한다.
  * 기본 `voxel_m` 에서는 아무것도 단언하지 않는다.
* G1b 의 잘못된 빌드는 raw cloud 도 선언한 TLS frame (T·SOURCE) 으로 쓴다. epoch 전체가 일관되게 선언 frame 에
  있게 하려는 선택이다.
* 테스트 전용 frame gate 는 `G1B_FRAME_GATE` 이고 테스트 코드 안에만 있다. p90·rmse 는 offset 의 절반 (0.125 m),
  최소 점 수는 C2 `TEST_FRAME_GATE` 의 100 이다. 같은 threshold 로 올바른 빌드는 pass, 잘못된 빌드는 refused 임을
  함께 단언한다. 제품 경로가 아니고 freeze 도 제안도 아니다.
* G1b 의 SOURCE frame 축은 같은 공급 파일을 `frame: SOURCE` 로 잘못된 빌드에 준다. 축 바이트가 달라지고
  `axis_common` (U) 로 거부됨을 `--diagnostic` 유무 모두에서 단언한다 (exit 2, record 없음).
* G1c 는 C2 `epoch_pair` (e2e surface 쌍) 를 그대로 쓴다. 고친 사본은 둘이고 `check_change_record` 가 각각
  거부한다.
  * change station 의 `area_b_m2`·`delta_area_m2` 를 모델이 받도록 일관되게 고친 것 (`stations` 불일치).
  * `epoch_b.execution.real_renderer_execution = true` 위조 (`epoch_b.execution.real_renderer_execution` 불일치).
* §10 G1a 단언 목록에 없는 테스트 하나를 더했다: `test_g1a_the_radial_delta_puts_each_known_patch_on_its_own_bins`.
  θ 원점이 회전하거나 거울상이 되어도 n-각형 ΔA 와 ΔV 는 바뀌지 않으므로, 진단 radial Δr 가 patch 의 bin 에만 Δr 를
  갖는지 본다. 허용치는 2·d_rho + u·ρ_max 다. C2 기록 "§9 중 C3 로 넘긴 것" 의 "known change 에 대한 radial Δr" 에
  대응한다.

**테스트 helper (`tests/change_pair_epochs.py`).** 기존 호출의 동작은 그대로다.
* `EpochPlan.staging` (`StagingSpec` 필드, 기본 빈 dict).
* `staging_tree(factory, seed, **scene)` 는 seed·scene 으로 캐시한다.
* `shared_centerline(factory, scene)` 는 `AXIS_FIELDS` (length·curvature·grade) 로 축 파일을 캐시한다.
* `tls_ply`·`build_raw_epoch`·`raw_epoch` 에 `tls_from_source` 를 더했다. `raw_epoch` 는 config 키
  (`initialization`·`local_metric`·`centerline` 등) 를 빌더 config 로 넘긴다.

**CLI 테스트 (`tests/test_change_pair_cli.py`).**
* surface 기준은 두 e2e report 를 이름 붙이고 reference section 이 없는 spec 이다. 기준 record 자체도 CLI
  `--diagnostic` 으로 쓴 것이다. C2 library 테스트의 기준은 reference 가 있다.
* N 테스트의 chunk run 은 `run.json` 손편집이 아니라 producer 경로로 만든다. `build_chunk_plan(dataset, 100, 10,
  out_dir=dataset 밖)` 으로 60 m 축 위 chunk 하나를 만들고, `fresh_surface_chain(run={chunk_id, chunk})` 로 run 을
  만든다 (`RunRecord.save`). plan 이 검증되므로 chunk 의 view 가 정해지고 claim evidence 재절단이 통과한다. 그래서
  기준과 다른 check 는 `chunked` 하나다.
* 지시서 §3.4 테스트 (CLI 수준) 는 spec, 테스트 전용 threshold, 두 dataset 사본, TLS cloud 사본, 그 사본 dataset 에
  대해 다시 자른 raw-cloud section 을 모두 한글·공백 디렉터리 아래에 둔다. dataset 사본은 상대 경로 hash 라 hash 가
  같다. spec 은 BOM 을 붙여 저장하고 다른 cwd 에서 실행한다. cp949 로 저장한 spec 은 `spec_file` 와 UTF-8 안내로
  exit 2 이고, 아무것도 쓰지 않는다.
* (review C3-INV-1) 두 테스트를 더했다.
  * `test_an_out_that_is_not_a_directory_is_refused_before_the_pair_is_evaluated` (파일, dangling link, 파일 아래의
    경로): exit 2, spec 을 읽지 않고 평가하지 않음, 막는 경로의 바이트 그대로, 아무것도 생기지 않음.
  * `test_an_out_that_turns_into_a_file_while_the_pair_is_evaluated_is_refused`: "cannot create" `ContractError`
    (exit 2), 그 파일의 바이트 그대로.
* (review C3-INV-2) stdout·stderr 를 따로 단언하는 테스트 셋은 helper `stream_runner()` 로 돈다.
  * 셋: `cli::test_a_diagnostic_run_writes_one_utf8_record_that_round_trips`,
    `cli::test_a_chunk_bound_run_is_not_yet_implemented_and_exits_4`,
    `neg::test_a_legacy_chunk_id_run_is_not_yet_implemented_and_exits_4`.
  * pyproject 의 `typer>=0.12` 가 허용하는 Click < 8.2 의 `CliRunner` 는 stderr 를 stdout 에 섞으므로
    `mix_stderr=False` 를 준다. 그 인자가 없는 Click ≥ 8.2 (새 typer 가 내장) 에서는 기본 runner 를 쓴다. 모듈의
    기본 runner 는 그대로라 `result.output` 은 두 API 모두에서 거부 문구를 담는다.
  * 의존성 하한은 바꾸지 않았다. typer 0.12.5·click 8.1.7 로도 셋이 통과함을 확인했다 (§12.5 C3).
* §9 중 C3 로 넘어온 CLI 항목의 대응:
  * `output_write_once` → `test_a_second_run_into_the_same_directory_is_refused_and_the_record_is_untouched`,
    `test_write_once_is_checked_before_the_spec_is_read`, `test_a_record_appearing_while_the_pair_is_evaluated_is_not_overwritten`,
    `test_without_hard_links_the_record_is_created_exclusively`.
  * `--diagnostic` 에서도 `spec_file` → `test_a_malformed_spec_is_refused_at_spec_file_and_nothing_is_written`.
  * exit 0/2/3/4 → round trip·raw_cloud 기준·surface 기준·`stability_declared`·막장 전진·chunk 테스트.
  * 한글 경로·BOM·cp949 → `test_a_spec_under_a_korean_directory_with_a_bom_runs_and_a_cp949_spec_is_refused`.

**§9 negative test (`tests/test_change_pair_negative.py`) 와 §12.3 대응표.**
* §12.3 표의 node id 는 파일 약칭 (`load`·`record`·`judge`·`models`·`measure`·`cli`·`neg`·`diag`·`g1`·`stg`) 과,
  반복되는 parametrize 테스트의 약칭 (`U-CLI`·`P-CLI`·`judge::EPN`·`judge::U`) 으로 적는다. 약칭 표는 표 앞에 둔다.
  기존 고정 테스트만 전체 경로로 적는다. (review F1) G1 행과 "굴착 → 양수 ΔV" 행의 자리표시를 실제 node id 로
  채우고 `g1`·`stg` 약칭을 더했다.
* U 항목은 check 이름을 담은 library `ContractError` 단언을 대응 테스트로 인정한다 (exit 2 는 `run_guarded` 가
  낸다). library 수준 테스트만 있던 U 항목은 CLI 로 다시 돌려, `--diagnostic` 이 있을 때와 없을 때 모두 exit 2,
  check 이름과 거부 사유, record 없음 (출력 디렉터리도 생기지 않음) 을 단언한다 (`U-CLI` 39 case).
* P 항목 가운데 library 테스트만 있던 것 (11–13 단계 대상, surface 기준의 끝 station slab, report 없음) 은 CLI 로
  record → 대상·나머지 status → exit 3 순서로 다시 고정했다 (`P-CLI` 8 case). E·N 의 CLI 판 일곱 개도 같은 순서다.
* image-only (`from_sfm`) dataset 은 `tests/phase4_scene.py::video_scene` (`build_dataset_from_sfm`, stand-in SfM,
  known_target 정합) 으로 만든다. 빌드는 몇 초라 C2 가 적은 무게 문제는 없었다. 테스트는 그 dataset 이 4·5 단계
  규칙도 어기고 자기 section record 는 `check_section_record` 를 통과함을 먼저 단언해, 거부 이름이 §6 순서에서
  나옴을 보인다. A·B 양쪽 모두 돌린다.
* "support 에 init 점 없음" 의 materialize 판은 support [4, 14] 를 덮는 scan (S000·S001) 을 test group 으로 둔 명시
  split 빌드다. artifact 를 고치지 않은 빌더 출력이다. raw_cloud 기준이라 exit 2 (14 단계) 를 단언하고 대상은
  record 로 확인한다. test 전용 threshold 판은 같은 threshold 를 준 기준 쌍과 status 를 비교한다.
* §9 "threshold `{}`" 는 frame gate 집합 `{}` 와 파일 전체 `{}` 둘 다로 읽어 둘 다 고정했다. "range 경계가 격자 밖" 은
  station 이 아닌 경계 (32.5 m) 와 축 밖 경계 (64 m) 둘 다로 읽었다.
* "station 0.25 m 어긋남" 의 CLI case 는 두 쪽을 모두 60 station ([0, 59] 와 [0.25, 59.25]) 으로 잘라, 개수는 같고
  station 만 어긋나게 했다. 메시지 "station lists differ (max |Δs| 0.25 m)" 를 단언한다.
* "frames·최상위 initialization 만 수정 → record 값 불변" 은 CLI 가 쓴 record 전체를 기준 record 와 비교한다. 실행마다
  다른 `change_id`·`spec`·`spec_sha256`·`provenance` 와 사본 경로 `epoch_b.dataset_dir` 만 뺀다.
* "같은 surface·run·surface `point_sha256` → CLI 는 3 단계 exit 2" 는 두 경로로 대응했다. A 의 surface section 을 B
  에 주면 `section_record` 로, surface 의 run 이 아닌 run 은 `run_binding` 으로 거부된다. `distinct_runs` 자체는
  `judge` 표 테스트다.
* "report 없음 → `real_renderer_execution` false" 는 기준의 report 도 renderer 를 바꿔 끼운 실행이라 false 이므로
  `real_execution` status 가 기준과 같다. 대상은 evidence (false flag 목록의 renderer flag, report digest null) 로
  단언하고, exit 3 의 첫 P check 는 `frame_gate` 다.
* `neg` 의 추가 빌드 cache key 는 `neg_` 접두사를 붙여, 다른 모듈의 같은 key (다른 plan 일 수 있다) 와 겹치지 않게
  했다.

**C2 가 C3 로 넘긴 것 (§12.2 C2 "§9 중 C3 로 넘긴 것") 의 처리.**
* image-only (`from_sfm`) → 3 단계 `build_config_verified`: `neg::test_an_image_only_epoch_is_refused_at_build_config_verified_before_its_epoch_and_source`.
* "support 에 init 점 없음" 의 materialize 판: `neg::test_a_datum_support_with_no_init_points_in_one_epoch_refuses_the_frame_gate`.
* 나중 epoch 의 굴착 → 양수 ΔV, known change 의 radial Δr: `g1::test_g1a_a_raw_cloud_pair_recovers_the_n_gon_discrete_truth`,
  `g1::test_g1a_the_radial_delta_puts_each_known_patch_on_its_own_bins`.
* CLI 항목: 위 "CLI 테스트" 의 대응. 수동 change-pair smoke 는 §12.5 C3 에 적는다.
* G1a·G1b·G1c 와 §9 → 테스트 이름 대응표: `g1` 과 §12.3.

#### C4

계약이 정하지 않은 곳에서 C4 가 정한 것만 적는다. hostile review 의 방법·결과·수정 근거는 §12.4 에 있다.

**hostile review 의 시점 (지시서와 어긋남).** 지시서 §4 C4 작업 1 은 C3 merge 뒤를 요구한다. 실제로는 C3 PR (#27) 이
열린 채로 그 head `9cfcf18` 위에 쌓은 `claude/phase7-c4` 에서 했다. 이유와 덮는 범위는 §12.4 "C3 merge 전에 했다" 에
있다.

**hostile review 수정에서 정한 것** (§12.4 의 A1–A6. 계약 변경은 없다).
* A1: 19 단계는 calibration digest 를 값으로 대조한다 (`_digest_value`: 앞뒤 공백을 떼고 소문자로). §4.2·§5.6 의
  "하나라도 … 있으면" 을 hex SHA-256 의 값으로 읽은 것이다. evidence `raw_hits` 는 epoch 쪽 표기를 적는다. 64 자 hex
  형식 거부는 새 거부라 하지 않았다 (PO 확인).
* A2: `ChangeThresholds` 의 이름 검사는 문자열이 아닌 `frame_gate` 키를 `repr` 로 적는다. 거부 이름은 그대로
  `thresholds_file` 이다.
* A3·A4: 7 단계와 입력 소속 검사의 station 비교는 `not max|Δs| <= EPS_M` 로 쓴다 (측정층과 같은 형태, NaN 은 다름).
  14 단계는 `claim_evidence_refusal is not None` 으로 읽는다 (`EpochSide` validator 와 같은 읽기). 둘 다 같은 규칙의
  다른 표기다.
* A5: `evaluate_change_pair` 는 `measure_pair` 앞에서 `require_common_grid` (`pair_measure.py`) 를 부른다. §12.2 C2
  "record 조립" 의 순서는 `load_spec_file` (2) → `load_pair` (3–6) → `require_common_grid` (7) → `measure_pair` → …
  가 된다. `check_change_record` 의 재오픈 경로는 바꾸지 않았다.
* A6: `_write_once` 는 record 를 게시하지 못하면 그 호출이 만든 디렉터리를 깊은 것부터 `rmdir` 한다 (빈 것만, 원래
  있던 디렉터리는 그대로). CLI 는 `--out` 을 `os.path.normpath` 로 한 번 접고 1 단계·`_out_blocker`·쓰기가 같은 경로를
  쓴다. `..` 는 글자로 접는다 (symlink 를 따라가지 않는다). §12.2 C3 의 "거부된 실행은 디렉터리도 만들지 않는다" 에
  "쓰기 실패도 그 실행이 만든 디렉터리를 남기지 않는다" 가 더해졌다.
* 고치지 않은 것 (A7, A8, B-P1, B-P4) 과 refuted 둘 (B-P2, B-P3) 은 §12.6 의 한계로 옮겼다.

**성숙도 블록의 위치.**
* §11 은 고치지 않는다 (§0–§11 은 freeze). §11 의 블록은 C0 시점의 기록으로 남는다.
* C4 시점의 블록은 §12.6 끝과 `docs/PHASE7_ACCEPTANCE.md` §9 에 둔다. 문구는 지시서 §7.2 의 Phase 7 완료 블록
  그대로다. 다른 Phase 의 줄은 넣지 않았다 (§11 의 C0 블록에 있고, C4 는 바꾸지 않는다).
* "Phase 7 G1" 줄의 "CI green" 은 G1 테스트 (C3 에서 들어왔다) 가 green 인 CI 실행에 근거한다. 지금의 근거는 C3
  PR (#27) head `9cfcf18` 의 두 실행이다 (§12.5 C4 의 링크).
* C4 는 G1 테스트가 지나는 제품 코드 (`pair.py`·`pair_records.py`·`pair_measure.py`·`pair_eval.py`·`eval_cmd.py`,
  §12.4 A1–A6) 를 바꿨다. 그래서 이 줄은 C4 PR head 의 CI 5 job 도 green 이어야 선다. 그 확인은 push 뒤에 한다
  (§12.5 C4 마지막 항목). green 이 아니면 §12.6 과 `docs/PHASE7_ACCEPTANCE.md` §9 의 G1 줄을 CI 결과 대기 문구로
  바꾼다. C4 commit `10ac7ef` (PR #28) 의 CI 두 실행에서 5 job 이 모두 green 이었으므로 G1 줄은 그대로 둔다.
* "COMPLETE (C1–C4)" 는 C1–C4 의 구현을 말한다. PR 의 merge 는 PO 가 한다 (지시서 §7.2).

**`docs/PHASE7_ACCEPTANCE.md` 의 구성.**
* `docs/PHASE6_ACCEPTANCE.md`·`docs/PHASE3_ACCEPTANCE.md` 의 모양 (준비 → 단계 → 기록) 을 따랐다. 실행할 수 없는
  runbook 이므로 시작 조건 (§11 (i)(ii)) 과 데이터 조건을 맨 앞에 두었다. 둘 다 조건으로 적고 날짜·약속을 적지
  않았다.
* 새 규칙·threshold·record 필드·CLI 옵션은 없다. 단계마다 계약 절을 인용한다. 계약이 정하지 않은 값 (frame gate 값을
  정하는 방법, 유의성 규칙의 형태, 재구성 경로 복원의 허용치) 은 "정하지 않는다" 로 적었다.
* 사전 등록 (§13 #6): 코드가 시점을 증명할 수 없으므로 (§4.1) 절차로 적었다. spec·threshold 파일의 digest 를 첫
  `eval change-pair` 실행 전에 PR 기록에 남기고, record 의 `spec_sha256`·`thresholds_sha256` 과 사람이 값으로 대조한다.
  PR 을 등록 위치로 쓴 것은 결정 전의 작업 방식이고, "어디에·누가" 의 결정은 §13 #6 으로 남겼다.
* `check_change_record` 가 spec·thresholds 파일과 그 내용을 대조하지 않으므로 (§4.1·§4.3, §12.6) runbook 은 등록한
  spec 의 선언과 record 의 `spec` 을 사람이 대조하게 했다. 평가 중에 두 파일을 바꾸지 않게 한 것은 `load_spec_file` 이
  파일을 두 번 읽기 때문이다 (§12.6).
* range 선언을 빌드 앞에 두었다. §5.4-2 의 slab containment 때문에 holdout 이 range 를 덮어야 하므로 (§13 #3 의
  결과) range 는 빌드보다 먼저 정해진다. spec 파일 자체 (경로 포함) 는 빌드·절단 뒤, 첫 평가 전에 확정한다.
* calibration pair 의 threshold 파일 필드는 §4.2 그대로다. `calibration` 의 세 목록은 calibration pair record 의 값
  (`change_id`, `epoch_x.raw_asset_sha256`, `epoch_x.dataset_hash`) 을 옮긴다. digest 형식을 검사하지 않으므로 (A1)
  손으로 치지 않게 했다. freeze 는 §13 #1 의 결정이므로 계약 개정과 ARCHITECTURE §14 기록으로 남긴다고 적었다 (§13
  머리말).
* 사람 타당성 기록 양식은 `docs/GATES.md` §9 기록 표의 열을 Phase 7 record 의 필드 (§4.3 이름) 로 늘린 것이다.
  양식에 G2 판정 칸은 없다. G2·G3 줄은 PENDING 이고 PO 의 수용만 바꾼다. range 별 사람 판단 칸 (타당 / 타당하지 않음 /
  판단 불가) 은 §5.6 "판정은 G2/G3 의 사람 검토다" 의 기록 자리다. reviewer 는 이름이 아니라 역할로 적는다.
* `minegs gate preflight` 에 Phase 7 항목을 만들지 않았다. 새 CLI 동작이 되고, 시작 조건 (i)(ii) 와 데이터 조건은 한
  머신의 도구로 확인할 것이 아니다.
* `check_change_record` 는 CLI 가 없으므로 (§13 #12) runbook 은 python 한 줄로 부른다. 새 진입점은 만들지 않았다.

**계약 §5.1-7 의 date 예.**
* `minegs/dataset/build_config.py::example_config` (`minegs dataset build-config-example` 의 출력) 의
  `capture_epoch` 에 `date: "2026-10-14"` 를 넣었다. `configs/dataset/*.yaml` 의 예와 같은 날짜다. validator
  (`CaptureEpochConfig`) 와 schema 는 바꾸지 않았다.
* README "Epoch pair 평가 CLI" 절에 날짜가 있는 `capture_epoch` 예를 넣었다. 날짜가 없거나 순서를 정할 수 없는
  dataset 의 pair 는 `capture_order` 가 undecidable 이라 진단 record 만 된다고 적었다 (§5.1-6). "Metric dataset"
  절의 `build-config-example` 줄 주석에 `capture_epoch` 을 더했다.
* §5.1-7 이 인용한 test fixture (`tests/conftest.py`, `tests/test_e2e_gate.py`) 는 바꾸지 않았다. §5.1-7 은 README
  와 example config 만 말한다. `example_config` 를 읽는 테스트는 `tests/test_text_encoding.py` 하나이고 날짜를
  단언하지 않는다.

**문서 마감에서 정한 것.**
* GATES.md §7 의 Phase 7 문단을 C4 상태로 다시 썼다. "구현이 시작되지 않았다" 가 거짓이 되었기 때문이다. 상태
  문구는 §12.1 C4 의 ROADMAP 문구와 같고, G2 시작 조건 (§11 의 전제 (i)·(ii) 와 데이터 조건) 과 runbook 링크를
  적었다. §12.1 은 GATES.md 를 C4 대상으로 이름하지 않는다.
* README 머리 문단의 "change 평가는 Phase 7 이 구현될 때까지 pipeline 출력이 아니다" 를 고쳤다. change 평가는
  지금도 pipeline 출력이 아니다 (e2e CHANGE stage 는 non-goal, §1). pair evaluator 와 진단용 `eval change` 가 따로
  돌고, 모든 pair 가 `geometry_diagnostic` 이라고 적었다.
* ROADMAP §1 Phase 8 행의 괄호 "(Phase 7 미구현)" 만 "(Phase 8 non-goal. Phase 7 계약도 Phase 8 시각화를
  제외한다)" 로 바꿨다. 근거는 `docs/PHASE8_CONTRACT.md` 의 non-goals 와 이 계약 §1 non-goals 다. 다른 Phase 의
  G2·G3 줄은 바꾸지 않았다.
* ROADMAP §Phase 7 의 "pair-level protocol" 문단은 원래 검증 항목 문장을 두고, 구현이 동등한 pair evaluator 라는
  문장 (AD-2) 과 check 이름 대응의 위치 (§1) 를 더했다. 범위 표의 상태어는 항목에 IMPLEMENTED·NOT IMPLEMENTED·NOT
  DETERMINED 를, claim·실데이터 행에 성숙도 용어를 쓴다.
* ARCHITECTURE §5 표 `change` 행의 초기화 칸 "epoch 별 위 중 하나" 는 architecture 수준의 정의라 그대로 두었다.
  Phase 7 의 더 엄격한 규칙 (AD-7, §5.4-2) 은 표 아래 문단과 §14 에 적었다. 표에서는 마지막 칸에 "pair evaluator 만.
  Phase 7 에서는 부여 불가" 를 더했다.
* ARCHITECTURE §14 의 "2026-12 — Phase 7 계약 (C0, 구현 전)" 항목을 §3 끝 문단과 §12.1 C0 행이 요구한 대로
  고쳤다: 합친 holdout 구간 안의 slab containment, 유의성 규칙의 계약 개정 전에는 `change_volume` 부여 없음,
  값은 claim 이 아닌 calibration pair 에서만 freeze. C0 정정 commit 이 이 수정을 넣지 않았다 (`git log` 에서
  ARCHITECTURE.md 의 마지막 수정은 C1 `fc4ebaf`). 그래서 C4 가 반영했고 항목 끝에 그렇게 적었다. 항목의 날짜와
  머리말 "(C0, 구현 전)" 은 C0 시점의 기록이라 그대로 두었다.
* 일부러 고치지 않은 옛 문구. 모두 그 시점의 기록이거나 다른 계약이 고정한 것이다.
  * `docs/PHASE8_CONTRACT.md` 의 Phase 7 상태: §0 의 "implementation NOT STARTED", §11 성숙도 블록의 "NOT
    STARTED" 두 줄, §12.6 의 "(Phase 7 미구현)". Phase 8 계약은 frozen 이고 그 시점의 스냅숏이다.
  * 이 계약 §11 의 C0 성숙도 블록 ("Phase 7 implementation: NOT STARTED"). §0–§11 은 freeze 다. C4 블록은 §12.6
    에 있다.
  * `minegs/viz/wording.py` 의 `DISPLAY_ONLY` 배너 "(Phase 7 is not implemented)". Phase 8 계약 §5.3.4 가 문구를
    고정하고 `tests/test_phase8_viewer.py` 가 단언한다. 지금은 사실과 다르므로 §12.6 의 PO 결정 대기에 적었다.
    (2026-12-13 PO 결정으로 바꿨다. 아래 "C4 이후".)
* 문서 review 의 nit 도 반영했다. `--out` 의 `..` 설명에서 셸 `cd` 비유를 뺐다 (bash 의 logical `cd` 는 없는
  경로의 `..` 를 거부한다). README, §12.4 A6, `eval_cmd.py` 주석이 같은 문장을 쓴다. 문구만 바뀌었고 동작은 같다.
  G2 시작 조건은 ROADMAP·GATES.md 모두 "§11 의 전제 (i)·(ii) 와 데이터 조건 (같은 구간의 반복 TLS 측량, claim 과
  다른 calibration pair)" 으로 적는다. 데이터 조건은 §11 의 "G2 의 전제" 가 아니라 G2·G3 정의의 조건 목록에서
  나온다 (`docs/PHASE7_ACCEPTANCE.md` §2). GATES.md §7 에 runbook 링크를, `docs/PHASE7_ACCEPTANCE.md` §8 에
  GATES.md §9 줄의 "결과"·"reviewer" 읽는 법을 더했다.

**§12.5·§12.6.**
* §12.6 은 C1–C4 기록·§1 non-goals·§13 에서 한계를 모아 종류별 (claim 과 gate, `check_change_record` 의 범위,
  write-once, 입력 해석, Phase 7 이전 코드, 테스트와 도구, 미룬 것, PO 결정 대기) 로 묶었다. 새 규칙은 없다.
* §12.5 C4 는 마감 단계가 실제 결과로 채웠다. 실행하지 않은 것은 그렇다고 적었다.

#### C4 이후 (PO 결정 2026-12-13)

C1–C4 PR (#21·#26·#27·#28) 이 merge 된 뒤 PO 가 C4 의 PO 확인 항목 일부를 결정했다. 결정마다 바뀐 코드·문서와
테스트를 적는다. C3 PO 확인 1–5 (PR #27 보고) 와 C4 PO 확인 1 (calibration digest 형식)·4 (`--out` 의 `..`,
PR #28 보고) 는 지금 해석 그대로 둔다 (PO 결정 2026-12-13). 이 절의 테스트는 follow-up branch 의 hostile review
(코드·문서 두 관점, 지적마다 반박 검증) 뒤의 것이다.

**spec range 경계는 유한한 숫자 (§12.4 A7).** §4.1 을 한 줄 개정했고 ARCHITECTURE §14 에 기록했다.
* `ChangePairSpec` 의 `change_ranges[].range_m`·`stability_ranges_m`·`datum_support_ranges_m` 경계는 `strict`,
  `allow_inf_nan=False` 인 float 다 (`pair_records.py` 의 `_FiniteBound`. `FrameGateThresholds` 와 같은 방식).
  모델이 거부하고 `parse_spec` 이 `spec_file` (U) 로 감싼다. 격자가 필요 없는 검사라 2 단계에서 끝난다.
* bool (`true`·`false`, library 호출자의 numpy `bool_` 포함), 문자열 (`"24"`), `inf`·`-inf` 를 거부한다. strict
  float 는 Python `bool` 만 거부하고 `__float__` 가 있는 다른 객체는 읽으므로, boolean 은 앞의 validator 가 따로
  거부한다. NaN 은 전에도 `lo < hi` 로 `spec_file` 였고 지금은 같은 check 에서 "finite number" 로 거부된다. 정수와
  numpy 수 (`float32`·`int64`) 는 유한한 숫자이므로 받고 float 로 읽는다.
* 바뀐 것:
  * 무한인 change·stability 경계는 전에는 8 단계 `spec_ranges` (U) 였고 지금은 2 단계 `spec_file` (U) 다. 둘 다
    exit 2 이고 record 가 없다.
  * 무한인 datum support 경계는 전에는 통과해 record 에 `-Infinity` 로 쓰였고 (`--diagnostic`, exit 0), 지금은
    `spec_file` 이다. `ChangePairRecord.spec` 도 같은 모델이므로 그런 경계가 든 옛 record 는 이제 로드되지
    않는다 (fail closed).
  * PyYAML (YAML 1.1) 은 점이 없거나 부호 없는 지수 (`1e1`, `1.0e1`, `1e400`) 를 문자열로 읽는다. 전에는 그 문자열이
    숫자로 읽혔고 지금은 `spec_file` 로 거부된다. YAML spec 에는 `24.0` 이나 `2.4e+1` 처럼 쓴다.
* 테스트:
  * `models::test_spec_refuses_a_range_bound_that_is_not_a_finite_number` (21 case: true·false·문자열·inf·-inf·
    nan·numpy bool × change·stability·support). 부모 (C4 head) 에서 21 개 모두 실패한다. 18 개는 거부하지 않았고
    (DID NOT RAISE: true·false·numpy bool 은 lo 1.0·0.0, `"99"` 는 hi 99.0, ±inf 는 그대로 읽혔다), nan 3 개는
    다른 메시지 (`lo < hi`) 로 거부되어 실패한다.
  * `models::test_a_record_whose_spec_holds_an_infinite_bound_does_not_load`: 부모에서 실패한다 (그 record 가
    로드되었다).
  * `models::test_spec_keeps_an_integer_range_bound_as_a_number` (3 case): 동작을 지키는 테스트라 부모에서도
    통과한다.
  * `cli::test_a_range_bound_that_is_not_a_finite_number_is_refused_at_spec_file` (8 case: YAML 의 support
    `-.inf`, stability `'32'`, change hi `.inf`, change lo `true` × `--diagnostic`·claim): 부모에서 8 개 모두
    실패한다. support `-.inf` 와 stability `'32'` 는 `--diagnostic` 에서 exit 0 (record 작성), claim 에서 exit 2
    `section_evidence` (E) 였다. change 두 case 는 두 방식 모두 `spec_ranges` (U) 로 거부되었다.

**`eval change` 는 `change_pair.json` 이름에 쓰지 않는다 (§12.4 A8).**
* `minegs eval change --out` 의 파일 이름이 `change_pair.json` 이면 두 입력을 읽기 전에 `ContractError` (exit 2)
  로 거부하고 아무것도 쓰거나 만들지 않는다 (`eval_cmd.py` 의 `_names_the_change_pair_record`). `eval change` 는
  §6 의 pair evaluator 가 아니므로 check 이름은 없다 (C3 PO 확인 1 과 같은 방식).
* 이름 비교는 PO 가 쓰는 파일 시스템이 이름을 읽는 방식으로 한다 (**PO 확인**, 결정 문구의 해석):
  * 대소문자를 무시한다 (Windows·macOS 기본 파일 시스템).
  * Windows 가 버리는 끝의 점·공백을 뗀다.
  * NTFS stream 표기 (`:` 뒤) 를 뗀다. `change_pair.json::$DATA` 는 그 파일 자체에 쓴다.
  * `--out` 이 link 이면 끝까지 따라간 경로의 이름도 본다 (link 사슬, 아직 없는 record 를 가리키는 link 포함).
  * 그래서 `Change_Pair.JSON`, `change_pair.json.`, `change_pair.json::$DATA`, record 를 가리키는 `report.json` 도
    거부한다. hard link 와 8.3 짧은 이름은 이름으로 알 수 없다 (§12.6).
* write-once 는 여전히 `eval change-pair` 명령의 성질이다. `VersionedModel.save`·다른 도구·`rm` 은 그 파일을 바꿀
  수 있다 (§12.6).
* 테스트 (`tests/test_change_diagnostic.py`):
  * `test_eval_change_refuses_the_change_pair_record_name_and_leaves_the_record` (5 case: 그대로·대소문자·끝의
    점·끝의 공백·NTFS stream): 부모에서 5 개 모두 실패한다 (exit 0, 보고가 그 이름으로 쓰였다). 입력을 읽기 전의
    거부인지 (없는 입력으로도 같은 거부), `--out` 의 부모 디렉터리도 만들지 않는지도 본다.
  * `test_eval_change_refuses_a_link_that_resolves_to_the_change_pair_record` (5 case: 바로·사슬·dangling·상대
    경로 link, 그리고 다른 파일을 가리키는 `change_pair.json` 이름의 link): 부모에서 5 개 모두 실패한다 (link 를
    따라 record 나 가리킨 파일을 덮어쓰거나 record 를 만들었다).
  * `test_eval_change_still_writes_any_other_name` (3 case: `c.json`·`change_pair.json.bak`·
    `my_change_pair.json`): 동작을 지키는 테스트라 부모에서도 통과한다.

**viewer 배너.** `minegs/viz/wording.py` 의 `DISPLAY_ONLY` 끝 괄호를 "(the viewer does not show change)" 로
바꿨다. Phase 8 계약 §5.3.4 를 한 줄 개정했고 ARCHITECTURE §14 에 기록했다. `tests/test_phase8_viewer.py` 의
`test_a_describe_file_is_written_once_and_never_over` 가 상수 전체와 배너에 "Phase 7" 이 없음을 단언한다. 부모에서
실패한다. 전에는 그 테스트가 상수를 자기 자신과 비교했을 뿐이라 문구가 고정되지 않았다. 그래서 위 §12.2 C4 의
"`tests/test_phase8_viewer.py` 가 단언한다" 는 정확하지 않았다. `DISPLAY_ONLY` 는 `wording.py` 의 고정 부정 상수
(whitelist) 라 금지어 검사 대상이 아니다.

**사전 등록 확인 (`docs/PHASE7_ACCEPTANCE.md` §6).** 등록한 spec 으로 새 `<DIR2>` 에 다시 평가해 두 record 의
spec·판정·측정값을 비교하는 줄을 더했다.
* PO 의 "spec·판정·측정값" 을 record 필드로 옮긴 목록은 **PO 확인** 이다: spec 은 `spec`·`spec_sha256`·
  `thresholds`·`thresholds_sha256`, 판정은 `judgement`·`claim`·`significance`, 측정값은 `stations`·
  `change_ranges`·`stability`·`datum_check`·`diagnostics`.
* 같은 기계·같은 commit 에서 같은 spec 을 두 번 평가한 G1a fixture record 는 `change_id` 와
  `provenance.created_at` 만 달랐다. 목록 밖의 필드 (epoch·축·격자·`execution`·`provenance` 등) 는 비교하지 않는다.

**문서.**
* README ("Epoch pair 평가 CLI" 의 spec 설명, "평가 주장 게이트" 의 `eval change`), ROADMAP §6 (spec 형식 행에
  유한한 숫자, `eval change --out` 이름 행), §12.6 (해결된 A7·A8·배너 항목, 남은 PO 확인) 을 고쳤다.
* §12.2 C4 의 배너 줄 아래에 이 절을 가리키는 한 줄을 더했다. §12.4 는 C4 시점의 기록이라 고치지 않았다.

### 12.3 negative test 대응 (§9)

§9 의 항목마다 그것을 고정하는 테스트를 적는다 (C3). 구현하지 못한 항목은 없다. 표 끝의 §10 행은 참고로
생성기 확장과 G1a·G1b·G1c 의 테스트를 적는다.

**읽는 법.**
* node id 는 파일 약칭 + `::` + 테스트 이름 (+ `[param id]`) 이다. 약칭은 다음과 같다. 기존 고정 테스트는 전체
  경로로 적는다.

  | 약칭 | 파일 |
  |---|---|
  | `load` | `tests/test_change_pair_load.py` |
  | `record` | `tests/test_change_pair_record.py` |
  | `judge` | `tests/test_change_pair_judge.py` |
  | `models` | `tests/test_change_pair_models.py` |
  | `measure` | `tests/test_change_pair_measure.py` |
  | `cli` | `tests/test_change_pair_cli.py` |
  | `neg` | `tests/test_change_pair_negative.py` |
  | `diag` | `tests/test_change_diagnostic.py` |
  | `g1` | `tests/test_change_pair_g1.py` |
  | `stg` | `tests/test_synthetic_staging_changes.py` |

* `U-CLI[id]` 는 `neg::test_a_section_9_u_refusal_is_exit_2_with_or_without_diagnostic_and_writes_nothing[id]`
  (39 case) 다. `P-CLI[id]` 는 `neg::test_a_section_9_p_refusal_writes_its_diagnostic_record_and_exits_3[id]`
  (8 case) 다. `judge::EPN[id]` 는 `judge::test_epn_check_refuses_alone_and_maps_to_its_class[id]`, `judge::U[id]` 는
  `judge::test_u_check_raises_contract_error_with_no_judgement[id]` 다.
* U 항목. library 테스트 (`load`·`record`) 는 check 이름을 담은 `ContractError` 를 단언한다. `run_guarded` 가
  그것을 exit 2 로 낸다. `U-CLI` 는 같은 거부를 CLI 로 돌려 `--diagnostic` 이 있을 때와 없을 때 모두 exit 2,
  check 이름과 거부 사유, record 없음 (출력 디렉터리도 생기지 않음) 을 단언한다 (§6 class 표: U 는 면제 없음).
* E·P·N 항목. `record` 의 library 테스트는 `evaluate_change_pair(…, diagnostic=True)` 의 record 에서 대상 check 의
  status 와 나머지 check 의 status 를 기준 fixture 와 비교한 뒤 `--diagnostic` 없는 실행의 예외 class 를 단언한다
  (`ContractError` 2, `ProtocolViolation` 3, `NotYetImplementedError` 4; `run_guarded`). `cli`·`neg` 의 CLI 테스트는
  같은 순서로 CLI 가 쓴 record 와 exit code 를 단언한다 (§9 판정 단언 규칙, 지시서 §5.1). `--diagnostic` 도 record 를
  쓰지 않는 경우 (§5.5) 는 메시지의 refusal 목록에서 대상 check 이름을 단언한다.
* `judge` 는 fixture `EpochSide` 위의 순수 `judge_change` 표 테스트다. 같은 규칙을 materialize 한 epoch 에서 지키는
  테스트가 있으면 함께 적는다.

| §9 묶음 | 항목 | 테스트 node id | 비고 |
|---|---|---|---|
| 기준 fixture | surface 기준: `--diagnostic` record 에서 6·10–15 단계 pass, `--diagnostic` 없이 exit 3 | `cli::test_the_surface_base_passes_steps_6_and_10_to_15_and_exits_3`; `record::test_the_surface_pair_passes_steps_6_and_10_to_15_and_is_a_protocol_violation` | e2e (`Workflow.execute`, stand-in trainer, `TunnelDepthRenderer`) 로 만든 `minegs_render` surface 의 section record 다. surface 기준의 E·P·N 테스트는 이 record 와 status 를 비교한다 |
| 기준 fixture | raw_cloud 기준: 14 단계 `section_evidence` 거부, `--diagnostic` 없이 exit 2 | `cli::test_the_raw_cloud_base_writes_its_record_once_and_exits_2_at_section_evidence`; `record::test_the_raw_cloud_pair_writes_a_diagnostic_record_and_refuses_at_section_evidence` | 16 단계 이후 대상은 이 기준에서 record 로만 확인하고 exit 2 를 단언한다 |
| 기존 고정 | `tests/test_eval.py:29-41` | `tests/test_eval.py::test_single_manifest_never_claims_change_volume` | 기존 고정 여덟 개가 든 세 파일은 base `d0792f0` 이후 바뀌지 않았다 (`git diff d0792f0 HEAD` 가 비어 있다). 줄 번호는 base 그대로다 |
| 기존 고정 | `tests/test_eval.py:44-49` | `tests/test_eval.py::test_change_report_is_diagnostic_not_a_claim` | |
| 기존 고정 | `tests/test_eval.py:179-195` | `tests/test_eval.py::test_change_between_epochs` | |
| 기존 고정 | `tests/test_cli.py:31-40` | `tests/test_cli.py::test_cli_phase0a_gate` | 줄 31–40 은 이 테스트 안의 `dataset info`·`eval protocol` 단언이다 (single-epoch dataset 은 change claim 을 내세우지 않는다) |
| 기존 고정 | `tests/test_section_volume.py:311-318` | `tests/test_section_volume.py::test_eval_change_reads_both_shapes` | |
| 기존 고정 | `tests/test_section_volume.py:957-968` | `tests/test_section_volume.py::test_a_station_only_one_epoch_has_is_a_gap_in_the_difference` | |
| 기존 고정 | `tests/test_section_volume.py:971-981` | `tests/test_section_volume.py::test_change_refuses_two_series_cut_along_different_axes` | |
| 기존 고정 | `tests/test_section_volume.py:984-989` | `tests/test_section_volume.py::test_change_records_the_axis_the_sections_declare` | |
| epoch | 서로 다른 seed·`dataset_id` 의 두 빌드가 둘 다 `ep1` → `epoch_ids_distinct` 거부 메시지, exit 2 | `load::test_two_seeds_built_with_the_same_epoch_id_are_refused`; `U-CLI[epoch: two seeds both ep1]` | 빌더는 `tests/conftest.py:62-112` 와 같은 `build_dataset` 이다. camera 는 §10 규칙대로 두 빌드 모두 명시 `R_e57cam_from_cam` 이다 (`tests/change_pair_epochs.py`) |
| epoch | `generate` dataset 한쪽 → 3 단계 `build_config_verified`, exit 2 | `load::test_a_generate_dataset_is_refused_at_build_config_verified`; `U-CLI[epoch: generate dataset]` | 그 dataset 에 대해 유효한 section record 를 준다. 4 단계 epoch id check 에는 닿지 않는다 (§10 회귀) |
| epoch | 한쪽 `capture_epoch` None → exit 2, `--diagnostic` 에서도 | `load::test_a_manifest_without_capture_epoch_is_refused`; `U-CLI[epoch: capture_epoch None]`; `judge::U[epoch_declared: b has no capture_epoch]` | manifest 를 고친 뒤 다시 자른다. 고치기 전에 자른 section 은 3 단계 `section_record` (`dataset_hash`) 로 거부됨도 `load` 가 고정한다 |
| epoch | id `''`·`'  '` → 거부 | `load::test_an_empty_or_blank_epoch_id_is_refused[]`, `[  ]`; `U-CLI[epoch: id '']`, `[epoch: id '  ']`; `judge::U[epoch_ids_distinct: blank id]`, `[epoch_ids_distinct: empty id]` | |
| epoch | dataset 은 다르고 id 가 같음 → 거부 | `load::test_two_seeds_built_with_the_same_epoch_id_are_refused`; `U-CLI[epoch: two seeds both ep1]`; `judge::U[epoch_ids_distinct: same id]` | |
| epoch | 같은 dataset 디렉터리를 양쪽에 → 거부 | `load::test_the_same_dataset_on_both_sides_is_refused`; `U-CLI[epoch: same dataset directory]` | 같은 manifest 이므로 4 단계에서 처음 걸리는 것은 `epoch_ids_distinct` 다. id 만 다른 같은 `dataset_id` 는 `load::test_the_same_dataset_id_under_two_epochs_is_refused`·`U-CLI[epoch: same dataset_id, other epoch id]` 가 `dataset_distinct` 로 고정한다 |
| epoch | 같은 staging tree (같은 seed) 를 `ep1`/`ep2` 로 두 번 빌드 → raw digest 거부 | `load::test_one_staging_tree_built_twice_is_refused_at_raw_assets_disjoint`; `U-CLI[epoch: one staging tree built twice]`; `judge::U[raw_assets_disjoint: shared digest]` | id·`dataset_id`·hash 는 모두 다르다 |
| epoch | `source_assets` 에 이름 붙은 공유 입력만 남김 → `raw_assets_disjoint` 빈 비교 집합, exit 2 | `load::test_a_comparison_set_of_named_shared_inputs_only_is_refused`; `U-CLI[epoch: named shared inputs only]`; `judge::U[raw_assets_disjoint: empty comparison set]` | manifest 를 고친 뒤 다시 자른다. 고치기 전에 자른 section 의 3 단계 거부도 `load` 가 고정한다 |
| epoch | 날짜 A `2026-03-01` / B `2026-01-01` → exit 2, 교환 없음 | `load::test_reversed_capture_dates_are_refused_not_swapped`; `U-CLI[epoch: reversed dates]`; `judge::U[capture_order: reversed dates (no swap)]` | |
| epoch | 날짜 없음·`yesterday`·같은 날 (date-only)·naive/aware 혼합 → exit 3, `--diagnostic` 은 `order_basis="caller"` | `record::test_an_undecidable_capture_order_is_p_and_records_the_caller_order[missing]`, `[yesterday]`, `[same day]`, `[naive-aware]`; `P-CLI[capture date missing]`, `[capture date yesterday]`, `[capture date same day]`, `[capture date naive vs aware]`; `judge::EPN[capture_order: date missing]`, `[capture_order: not ISO]`, `[capture_order: same day, date-only]`, `[capture_order: naive vs aware]` | raw_cloud 기준이다. 11 단계가 14 단계보다 앞이므로 대상이 class 를 정한다 (exit 3) |
| epoch | 같은 날 서로 다른 시각 (둘 다 aware) → 순서 통과 | `record::test_the_same_day_at_two_aware_times_is_ordered`; `judge::test_capture_order_same_day_different_times_passes` | |
| epoch | spec 의 `expected_epoch_id` 불일치 → exit 2 | `load::test_spec_expectations_must_match_the_manifests`; `cli::test_a_u_refusal_with_diagnostic_is_exit_2_and_writes_no_record[spec_expectations]`; `judge::U[spec_expectations: epoch id]` | |
| epoch | `dataset_id` 가 `*_ep2_*` 인데 manifest 가 `ep1` → `ep1` 로 읽음 | `load::test_two_seeds_built_with_the_same_epoch_id_are_refused`; `U-CLI[epoch: two seeds both ep1]` | 두 번째 빌드의 `dataset_id` 는 `chg_ep2_seed1` (`neg` 는 `chg_neg_ep2_seed1`) 이고, 읽은 epoch 는 `ep1` 이다 |
| frame | image-only (`from_sfm`) dataset 한쪽 → 3 단계 `build_config_verified`, exit 2 (`epoch_declared`·`source_admissible` 보다 먼저) | `neg::test_an_image_only_epoch_is_refused_at_build_config_verified_before_its_epoch_and_source[a]`, `[b]` | C3 에서 넣었다. C2 는 같은 거부 경로를 `generate` dataset 으로 지켰다 (§12.2 C2). dataset 은 `tests/phase4_scene.py::video_scene` (`build_dataset_from_sfm`, stand-in SfM, known_target 정합) 이고 빌드는 몇 초다. 테스트는 그 dataset 이 4·5 단계 규칙도 어기고 (`capture_epoch` 없음, source `video`, scale `known_target`, registration 있음) 자기 section record 는 `check_section_record` 를 통과함을 먼저 단언한다. A·B 어느 쪽이든 그 epoch 의 3 단계에서 거부된다 |
| frame | `explicit_transform` 빌드의 `config.source_frame.T_tls_from_source` 수정 → `config_hash` 불일치, exit 2 | `load::test_editing_config_source_frame_breaks_the_config_hash`; `U-CLI[frame: config.source_frame edited]` | 기준 쌍의 B 가 `explicit_transform` (단위 행렬) 빌드다 |
| frame | `frames.T_tls_from_source`·`frames.T_tls_from_local`·최상위 `initialization` 만 수정 → 거부 없음, record 값 불변 | `load::test_top_level_frames_and_initialization_are_never_read`; `neg::test_editing_top_level_frames_and_initialization_leaves_the_record_unchanged` | `load` 는 `EpochSide` 와 sampling 을, `neg` 는 CLI 가 쓴 record 전체를 기준 record 와 비교한다 (`change_id`·`spec`·`spec_sha256`·`provenance`·`epoch_b.dataset_dir` 만 뺀다) |
| frame | 양쪽 `explicit_identity` + threshold 없음 → claim 없음, `frame_gate` undecidable | `record::test_both_epochs_declaring_explicit_identity_is_no_frame_evidence` | |
| frame | threshold `{}`·부분·오타·`significance` non-null → exit 2 | `load::test_an_incomplete_or_significance_bearing_thresholds_file_is_refused` (4 case); `models::test_thresholds_refuse_incomplete_frame_gate_by_name[empty]`, `[partial]`, `[misspelt]`; `models::test_thresholds_significance_non_null_is_a_contract_error`; `cli::test_a_u_refusal_with_diagnostic_is_exit_2_and_writes_no_record[thresholds_file]`; `U-CLI[frame: thresholds file {}]`, `[frame: thresholds frame_gate {}]`, `[frame: thresholds typo]`, `[frame: thresholds significance non-null]` | `{}` 는 frame gate 집합 `{}` 와 파일 전체 `{}` 둘 다 고정했다. `load` 의 param id 는 lambda 라 이름만 적는다 |
| frame | support 에 init 점 없음 → 거부 | `neg::test_a_datum_support_with_no_init_points_in_one_epoch_refuses_the_frame_gate`; `measure::test_empty_support_or_no_support_points_is_refused_by_the_frame_gate`; `judge::EPN[frame_gate: no init points in a beats a frozen pass]` | materialize 한 판은 C3 에서 넣었다. B 를 support [4, 14] 를 덮는 scan (S000·S001) 이 test group 인 명시 split 으로 빌드하면 init 점이 support 에 없다 (빌더 출력 그대로이고 고친 artifact 는 없다). threshold 없이도, test 전용 threshold 를 주어도 `frame_gate` 는 refused, 두 방향 통계는 null, 나머지 status 는 같은 조건의 기준과 같다. raw_cloud 기준이라 `--diagnostic` 없이 exit 2 (14 단계) 이고 refusal 목록에 `frame_gate` 가 있다 |
| frame | `datum_support_ranges_m: []` → `frame_gate` refused (threshold 를 주어도), `b_to_a`·`a_to_b` 통계 null | `record::test_an_empty_datum_support_refuses_the_frame_gate_whatever_the_thresholds`; `judge::EPN[frame_gate: empty support beats a frozen pass]`; `judge::test_frame_gate_structural_refusal_comes_before_undecidable_without_thresholds` | |
| frame | `sim3_to_tls`·`known_target`·scale 없음 → `source_admissible`, exit 2 (고치기 전에 자른 section 은 3 단계) | `load::test_an_inadmissible_epoch_is_refused_at_source_admissible[sim3_to_tls]`, `[known_target]`, `[no_scale]`; `U-CLI[frame: sim3_to_tls]`, `[frame: known_target]`, `[frame: no scale]`, `[frame: sim3_to_tls, section not re-cut]` | 같은 `load` 테스트가 video·registration·회전도 고정한다 |
| 축·격자 | 각자 추출한 축 (문자열 같고 sha 다름) → exit 2 | `load::test_independently_extracted_axes_are_refused_at_axis_common`; `U-CLI[axis: independently extracted axes]`; `judge::U[axis_common: different axis bytes]` | |
| 축·격자 | 같은 공급 파일 → digest 같음, 통과. "같은 입력 → 바이트가 같은 `centerline.csv`" 회귀 | `load::test_one_supplied_axis_file_materializes_byte_identical_axes` | |
| 축·격자 | 한쪽 dataset `centerline.csv` 를 다른 쪽 입력으로 → U 통과, 입력 증인 거부 exit 2 (E), `--diagnostic` 은 "axis not common" | `record::test_a_dataset_centerline_csv_as_the_other_input_is_axis_not_common`; `neg::test_a_dataset_centerline_csv_as_the_other_input_is_axis_not_common_and_exits_2`; `load::test_a_datasets_centerline_csv_as_the_other_input_passes_u_but_not_the_witness`; `judge::EPN[witness: different supplied centerline]` | 6 단계 E 는 14 단계보다 앞이므로 raw_cloud 기준에서도 대상이 class 를 정한다 |
| 축·격자 | bare series → exit 2 | `load::test_a_bare_series_is_refused_at_section_record`; `U-CLI[axis: bare series]` | |
| 축·격자 | thickness·bins·interval 다름, station 0.25 m 어긋남 → exit 2 | `record::test_a_section_record_on_another_grid_is_refused_at_grid_identical[thickness]`, `[bins]`, `[interval]`, `[stations shifted 0.25 m]`; `U-CLI[grid: thickness]`, `[grid: bins]`, `[grid: interval]`, `[grid: stations shifted 0.25 m]`; `judge::U[grid_identical: interval]`, `[grid_identical: thickness]`, `[grid_identical: angle bins]`, `[grid_identical: stations shifted 0.25 m]` | `U-CLI[grid: stations shifted 0.25 m]` 는 두 쪽을 모두 60 station ([0, 59] 와 [0.25, 59.25]) 으로 잘라 개수는 같고 station 만 0.25 m 어긋난다. `record` 의 같은 case 는 station 개수도 다르다 |
| 축·격자 | range 경계가 격자 밖 → exit 2, snap 없음 | `record::test_spec_ranges_that_share_stations_or_leave_the_grid_are_refused[boundary off the grid]`; `U-CLI[grid: range boundary off the grid]`, `[grid: range boundary beyond the axis]`; `judge::U[spec_ranges: boundary off the grid (no snap)]`, `[spec_ranges: boundary outside the axis]` | "격자 밖" 을 station 이 아닌 경계 (32.5 m) 와 축 밖 경계 (64 m) 둘 다로 읽었다 |
| 누수 | B 가 reconstruction protocol → exit 3 | `record::test_epoch_b_on_the_reconstruction_protocol_refuses_epoch_protocol`; `P-CLI[B on the reconstruction protocol]`; `judge::EPN[epoch_protocol: b is reconstruction]` | raw_cloud 기준이다. 12 단계가 class 를 정한다 |
| 누수 | holdout 끝 station 의 slab 이 학습 chainage 로 나감 → exit 3 (range 끝 containment 만으로는 통과) | `record::test_the_slab_of_a_range_end_station_leaving_the_holdout_is_refused`; `P-CLI[range end station's slab leaves the holdout]`; `judge::EPN[slab_containment: boundary slab leaves the holdout]` | surface 기준이다. range [37, 40] 은 holdout [20, 40] 안이고 station 40 의 slab 만 밖이다 |
| 누수 | change range 가 B 의 holdout 밖 → exit 3, `--diagnostic` 은 "evaluated over training chainage" | `record::test_a_change_range_outside_b_holdout_is_evaluated_over_training_chainage`; `P-CLI[change range outside B's holdout]` | |
| 누수 | change ∩ stability, change·stability 맞닿음, change range 끼리 맞닿음, support ∩ holdout → exit 2 | `record::test_spec_ranges_that_share_stations_or_leave_the_grid_are_refused[change ∩ stability]`, `[change touches stability]`, `[change ranges touch]`, `[support ∩ holdout]`; `judge::U[spec_ranges: change overlaps stability]`, `[spec_ranges: change touches stability at a station]`, `[spec_ranges: change ranges touch]`, `[spec_ranges: support overlaps holdout]`, `[spec_ranges: support touches holdout]` | library 실행이 `diagnostic=True` 이므로 `--diagnostic` 에서도 record 가 없음을 함께 고정한다 |
| 누수 | 같은 surface·run·surface `point_sha256` 를 양쪽에 → CLI 는 3 단계에서 exit 2 (`check_section_record`·`run_binding`). `distinct_runs` 는 표 테스트 | `load::test_the_same_surface_on_both_sides_is_refused_at_step_3`; `U-CLI[leak: same surface on both sides]`; `load::test_another_run_in_the_surface_run_dir_is_refused_at_run_binding`; `judge::U[distinct_runs: same points]`, `[distinct_runs: same run]`, `[distinct_runs: same surface]` | A 의 surface section 을 B 에 주면 B 의 `check_section_record` (`section_record`) 에서, surface 의 run 이 아닌 run 은 `run_binding` 에서 거부된다 |
| 누수 | 양쪽 `raw_cloud`: null 끼리로 거부하지 않음. `point_sha256` 이 같으면 `distinct_runs` exit 2 | `judge::test_distinct_runs_never_equates_two_nulls`; `record::test_both_raw_records_cut_from_one_raw_cloud_are_refused_at_distinct_runs`; `U-CLI[leak: both raw records from one raw cloud]` | `point_sha256` 이 다른 쌍의 통과는 raw_cloud 기준 record 자체다 |
| 누수 | 디스크의 surface 의 run 에서 `run.json` status 를 SUCCEEDED 가 아니게 → `check_run` exit 2, `--diagnostic` 에서도 record 없음 | `load::test_a_reached_run_that_did_not_succeed_is_refused_at_run_binding`; `U-CLI[leak: reached run not succeeded]` | |
| 누수 | surface 의 `run_dir` 에 다른 run → exit 2 | `load::test_another_run_in_the_surface_run_dir_is_refused_at_run_binding`; `U-CLI[leak: another run in the surface run_dir]` | |
| 누수 | surface 를 지움 → `check_run` 없이 load 통과, `compute = null`, `section_evidence` exit 2, `--diagnostic` record 에 `chunked`·`method_identity`·`real_execution` refused | `record::test_a_deleted_surface_reaches_no_run_and_refuses_section_evidence`; `neg::test_a_deleted_surface_reaches_no_run_writes_its_record_and_exits_2`; `load::test_a_deleted_surface_reaches_no_run_and_check_run_is_not_called` | `load` 는 실패로 고친 `run.json` 을 읽지 않음도 고정한다 |
| 측정 | `raw_cloud` record → `section_evidence` exit 2, `compute = null`, run 의존 check refused, `--diagnostic` 은 `geometry_diagnostic` | `record::test_the_raw_cloud_pair_writes_a_diagnostic_record_and_refuses_at_section_evidence`; `cli::test_the_raw_cloud_base_writes_its_record_once_and_exits_2_at_section_evidence`; `load::test_a_raw_cloud_pair_reaches_no_run`; `judge::test_run_less_epoch_refusals_do_not_decide_the_class` | |
| 측정 | `surface.json` 의 depth_source 만 고침 → 재도출 거부 | `record::test_a_surface_json_with_only_its_depth_source_edited_is_refused`; `neg::test_a_surface_json_with_only_its_depth_source_edited_is_refused_through_the_cli`; `record::test_a_surface_whose_depth_source_cannot_be_rederived_refuses_section_evidence` | 고치기 전에 자른 section 은 3 단계 `section_record` (U, record 없음) 로, 고친 surface 로 다시 자른 section 은 14 단계 `section_evidence` (E) 로 거부된다. C2 는 library pipeline 에서, C3 는 CLI 에서 고정했다 |
| 측정 | `area_m2` 수정 → `check_claim_evidence` 거부 | `record::test_an_edited_area_refuses_section_evidence`; `neg::test_an_edited_area_refuses_section_evidence_and_exits_2`; `judge::EPN[section_evidence: re-cut mismatch]` | |
| 측정 | A 의 invalid station 이 change range 안 → exit 2, `--diagnostic` 은 차분 span 만의 ΔV 와 gap 을 보고 | `record::test_an_invalid_station_in_a_change_range_refuses_coverage`; `neg::test_an_invalid_station_in_a_change_range_is_a_gap_and_radial_delta_skips_it`; `measure::test_a_station_invalid_in_a_inside_a_change_range_is_a_gap`; `judge::EPN[coverage_complete: change range gap in A]` | `record` 는 surface 기준 (15 단계가 class 를 정한다), `neg` 는 raw_cloud 기준 (14 단계가 정하고 refusal 목록에 `coverage_complete` 가 있다) 이다 |
| 측정 | change range 둘 (하나는 차분 span 이 있고 하나는 없음) → 뒤 range 의 `delta_volume_m3` null. 어느 range 에도 없으면 `--diagnostic` 에서도 exit 2, record 없음 | `record::test_a_change_range_without_a_differenced_span_has_a_null_volume`; `record::test_no_differenced_span_in_any_change_range_writes_no_record`; `neg::test_a_change_range_with_no_differenced_span_is_null_and_with_none_anywhere_nothing_is_written`; `measure::test_a_change_range_without_a_differenced_span_has_a_null_volume_not_zero`; `judge::test_diagnostic_writes_no_record_without_any_differenced_segment` | record 가 없는 경우는 메시지의 refusal 목록에서 `coverage_complete` 를 단언한다. `neg` 는 출력 디렉터리가 생기지 않음도 단언한다 |
| 측정 | 같은 격자에서 A 의 막장 너머 station 이 invalid (막장 전진) → coverage 불완전 exit 2, `--diagnostic` 은 `b_only_intervals_m` 을 보고하고 적분하지 않음 | `record::test_a_face_advance_is_reported_as_b_only_and_not_integrated`; `cli::test_a_face_advance_is_refused_at_coverage_complete_and_exits_2`; `measure::test_face_advance_is_reported_as_b_only_and_not_integrated` | |
| 측정 | 한쪽 series 를 다른 `end_m` 으로 자름 (station 목록 다름) → exit 2 (격자, U) | `record::test_a_section_record_on_another_grid_is_refused_at_grid_identical[another end_m]`; `U-CLI[grid: another end_m]`; `judge::U[grid_identical: different end]` | |
| 측정 | radial Δr 는 양쪽 관측 bin 만 씀 | `measure::test_radial_delta_uses_only_bins_observed_in_both_epochs`; `neg::test_an_invalid_station_in_a_change_range_is_a_gap_and_radial_delta_skips_it`; `g1::test_g1a_the_radial_delta_puts_each_known_patch_on_its_own_bins` | `neg` 는 materialize 한 데이터에서 A 만 관측을 잃은 station 26 이 `per_station` 에 없고 bin 수가 `angle_bins × 양쪽 관측 station 수` 임을 단언한다. `g1` 은 C2 가 넘긴 "known change 에 대한 radial Δr" 이다: 모든 bin 이 양쪽 관측인 G1a 쌍에서 patch 의 Δr 가 patch 가 덮는 bin 에만 있다 |
| 측정 | reference 두 쪽이 같은 `point_sha256` → `distinct_runs` exit 2 (CLI 에서 닿는다) | `record::test_both_raw_records_cut_from_one_raw_cloud_are_refused_at_distinct_runs`; `U-CLI[measure: both reference sections from one raw cloud]`; `judge::U[distinct_runs: same reference points]` | |
| 측정 | 굴착 (Δr > 0) 이 나중 epoch → 양수 ΔV | `measure::test_excavation_in_the_later_epoch_is_a_positive_volume`; `g1::test_g1a_a_raw_cloud_pair_recovers_the_n_gon_discrete_truth` | 메모리 안의 측정 테스트는 C2 의 것이다. `g1` 은 `StagingSpec.wall_changes` 로 materialize 한 known change 에서, 나중 epoch B 의 굴착 patch (full circle, Δr = +0.25 m) 가 든 range 의 ΔV 가 양수인 n-각형 이산 truth 와 유도 허용치 안에서 같고 `observed_sign` 이 `+` 임을 단언한다. 같은 테스트에서 수렴 sector (Δr = −0.125 m) 는 `-` 다 |
| 측정 | `stability_ranges_m: []` → `stability_declared` refused (surface 기준 exit 3, raw_cloud 기준 exit 2) | `cli::test_no_stability_range_is_refused_at_stability_declared_and_exits_3`; `record::test_no_stability_range_refuses_stability_declared[surface]`, `[raw]`; `judge::EPN[stability_declared: none declared]` | |
| 계산 | git_commit 다름, `-dirty`, `unknown`, digest None, profile 다름, runner local/runpod, depth supervision 한쪽만 → 각각 따로 거부 (`judge_change` 표) | `judge::EPN[method_identity: git commit differs]`, `[method_identity: dirty code]`, `[method_identity: unknown code]`, `[method_identity: no image digest]`, `[method_identity: profile differs]`, `[method_identity: runner local vs runpod]`, `[method_identity: depth supervision on one side]` | 같은 표에 digest·backend·trainer config·step budget 다름도 있다. 이 값들을 `run.json` 에서 읽는 것은 `load::test_a_runpod_runs_compute_identity_and_remote_record_are_read_from_its_run_dir` 가 고정한다 |
| 계산 | e2e report 의 `run_id`·`dataset_hash`·`surface_id` 중 하나가 null 이거나 다름 → `e2e_report_binding` exit 2, `--diagnostic` 에서도 record 없음 | `load::test_an_e2e_report_not_bound_to_this_epoch_is_refused` (6 case); `U-CLI[compute: report training.run_id null]`, `[… other]`, `[compute: report dataset.dataset_hash null]`, `[… other]`, `[compute: report reconstruction.surface_id null]`, `[… other]` | `[… other]` 는 같은 필드의 `other` case 다 |
| 계산 | report 없음 → `real_renderer_execution` false → exit 3 (surface 기준) | `record::test_a_missing_report_leaves_real_renderer_execution_false`; `P-CLI[no e2e report]`; `judge::EPN[real_execution: renderer replaced on b]` | 기준의 report 도 renderer 를 바꿔 끼운 실행이라 false 이므로 `real_execution` 은 기준에서도 refused 다. 테스트는 false flag 목록에 renderer flag 가 있고 report digest 가 null 임을 단언한다. exit 3 의 첫 P check 는 `frame_gate` 다 |
| 계산 | `RunRecord.chunk` → exit 4, `--diagnostic` 기록. `chunk` null 이고 `chunk_id` 만 있는 1.2 legacy `run.json` → exit 4 | `cli::test_a_chunk_bound_run_is_not_yet_implemented_and_exits_4`; `record::test_a_chunk_bound_reached_run_is_not_yet_implemented[chunk]`, `[legacy chunk_id]`; `neg::test_a_legacy_chunk_id_run_is_not_yet_implemented_and_exits_4`; `judge::EPN[chunked: RunRecord.chunk]`, `[chunked: legacy chunk_id only]` | 모든 fixture 에서 surface 가 디스크에 있어 run 에 닿는다. `cli` 의 chunk run 은 실제 chunk plan 과 producer 경로 (`RunRecord.save`) 로 만든 것이다 |
| record | 출력 파일 존재 → exit 2 | `cli::test_a_second_run_into_the_same_directory_is_refused_and_the_record_is_untouched[diagnostic]`, `[claim]`; `cli::test_write_once_is_checked_before_the_spec_is_read`; `cli::test_a_record_appearing_while_the_pair_is_evaluated_is_not_overwritten`; `cli::test_without_hard_links_the_record_is_created_exclusively` | |
| record | spec 에 모르는 키·필수 필드 없음·`lo ≥ hi`·`intent` 오타 → `spec_file` exit 2, `--diagnostic` 에서도 record 없음 | `cli::test_a_malformed_spec_is_refused_at_spec_file_and_nothing_is_written[unknown key-diagnostic]` 외 8 case (네 수정 × diagnostic·claim); `load::test_a_malformed_spec_is_refused_at_spec_file[unknown_key]`, `[missing_field]`, `[lo_ge_hi]`, `[intent_typo]`; `models::test_spec_refuses_unknown_keys`; `models::test_spec_refuses_missing_required_field`; `models::test_spec_refuses_lo_not_below_hi`; `models::test_spec_refuses_values_outside_the_closed_vocabulary` | |
| record | `claim` 을 `change_volume` 으로 고친 record, 다시 도출한 verdict 가 바뀌도록 threshold 를 고친 record, 기록 뒤 dataset 재빌드 → `check_change_record` 거부 | `record::test_a_record_forged_to_claim_change_volume_is_refused[no-rule]`, `[with-rule]`; `record::test_thresholds_edited_to_change_the_frame_verdict_are_refused`; `record::test_a_dataset_rebuilt_after_the_record_is_a_stale_hash` | 첫째는 PO 검토 (PR #21) 이후 `check_change_record` 앞의 load 에서 거부된다 (§12.2 C2). verdict 를 바꾸지 않는 threshold 수정은 `judge::test_rederivation_refuses_thresholds_edited_to_change_the_verdict` 가 §4.3 문장대로 다룬다 |
| record | `judge_change` granted 분기: test 전용 frozen `GateVerdict` 로 모든 조건 true → 부여. 조건 하나씩 뒤집기 → 각각 거부 | `judge::test_granting_branch_only_with_injected_frozen_gates`; `judge::test_product_path_never_grants`; `judge::U[…]` (33 case); `judge::EPN[…]` (36 case) | 4–21 단계 23 개 check 마다 한 case 이상이 있다. `ChangeThresholds`·`check_change_record` 는 거치지 않는다 |
| record | 제품 경로 회귀: test 전용 frame threshold 를 준 `--diagnostic` record 의 `significance.gate.frozen` 은 false, `significance_gate` 는 undecidable. gate 를 frozen·passed 로 고친 사본 → 거부 | `record::test_the_written_record_is_accepted_and_is_the_product_path_regression`; `record::test_an_edited_significance_gate_is_refused`; `record::test_the_product_path_gives_judge_change_no_frozen_significance_gate` | 고친 사본은 PO 검토 (PR #21) 이후 record 모델이 로드하지 않는다 (`ValidationError`). 모델이 보지 못하는 `reasons` 수정은 `check_change_record` 가 거부한다 |
| record | `stability.delta_area_m2` 값 하나, 또는 `datum_check.b_to_a.p90_m` 을 고친 record (verdict 를 바꾸는 경우와 바꾸지 않는 경우) → 거부 | `record::test_an_edited_stability_delta_area_is_refused`; `record::test_an_edited_datum_p90_is_refused_whether_or_not_the_verdict_changes[same verdict]`, `[verdict changes]` | |
| record | 다시 여는 artifact 하나를 지우거나 고침 → 거부. e2e report 를 finalise 처럼 다시 써도 내용 결속이 같으면 통과 | `record::test_a_deleted_or_edited_reopened_artifact_is_refused` (6 case); `record::test_a_dataset_artifact_deleted_or_edited_after_the_record_is_refused` (4 case); `record::test_a_report_rewritten_like_finalise_still_passes_and_an_edited_one_does_not` | |
| record | calibration 에 raw digest 가 오른 epoch 를 다시 빌드 (새 hash, 같은 E57) → `calibration_excluded` refused | `record::test_an_epoch_of_the_calibration_pair_rebuilt_with_a_new_hash_is_excluded`; `judge::EPN[calibration_excluded: raw digest named]`, `[calibration_excluded: rebuilt hash named]` | |
| `eval change` (§8.3) | `ChangeReport.model_validate(claim='change_volume')` → 실패 | `diag::test_8_3_1_a_report_read_back_with_change_volume_is_a_validation_error` | |
| `eval change` (§8.3) | chainage 12.0000005… → `KeyError` 아님 | `diag::test_8_3_3_stations_are_paired_on_one_rounding_and_ambiguity_is_refused` | 테스트의 (a) 부분 |
| `eval change` (§8.3) | 한 series 에 같은 반올림 key 의 station 둘 → exit 2 | `diag::test_8_3_3_stations_are_paired_on_one_rounding_and_ambiguity_is_refused` | 테스트의 (b)·(c) 부분 |
| `eval change` (§8.3) | 공통 station ≥ 2, 인접한 유효 쌍 없음 → `delta_volume_m3` null, console 은 숫자를 적지 않음, exit 0 | `diag::test_8_3_2_no_differenced_span_is_null_not_zero_and_the_console_never_prints_a_number` | |
| `eval change` (§8.3) | thickness 0.5/3.0·bins 4/8 → exit 2 | `diag::test_8_3_4_thickness_bins_or_frame_that_differ_are_refused[thickness_0.5_vs_3.0]`, `[bins_4_vs_8]` | |
| `eval change` (§8.3) | series `frame` `TLS_GLOBAL`/`LOCAL_METRIC` → exit 2 | `diag::test_8_3_4_thickness_bins_or_frame_that_differ_are_refused[frame_TLS_GLOBAL_vs_LOCAL_METRIC]` | |
| `eval change` (§8.3) | record 두 개, 문자열 같고 sha 다름 → exit 2 | `diag::test_8_3_5_two_records_with_one_axis_string_and_two_digests_are_refused` | |
| `eval change` (§8.3) | record + bare → exit 0, `axis_checked=False`, 안내문 | `diag::test_8_3_6_a_bare_input_leaves_the_axis_unchecked_and_borrows_neither_axis` | |
| `eval change` (§8.3) | 안내문이 확인하지 않은 pair 조건을 모두 나열하고 `eval change-pair` 를 가리킴 | `diag::test_8_3_9_the_notice_names_every_unchecked_pair_condition_and_the_pair_evaluator` | |
| `eval change` (§8.3) | 같은 label → exit 2 | `diag::test_8_3_7_the_same_epoch_label_is_refused_and_the_same_file_is_not` | |
| `eval change` (§8.3) | 같은 파일 두 번 + 다른 label → exit 0 (고정 유지) | `diag::test_8_3_7_the_same_epoch_label_is_refused_and_the_same_file_is_not`; `tests/test_section_volume.py::test_change_records_the_axis_the_sections_declare` | |
| §10 생성기 (참고) | `wall_changes=()` 의 점·scan PLY 바이트 회귀, patch 적용, `known_change` 의 연속·n-각형 이산 truth | `stg::test_default_wall_changes_keep_points_and_scan_ply_bytes[fixture_spec_seed0]`, `[spherical_seed1]`; `stg::test_the_default_spec_points_match_the_pre_extension_expressions`; `stg::test_a_patch_moves_exactly_its_points_and_nothing_else`; `stg::test_the_cutter_sees_the_patch_on_the_bins_known_change_says`; `stg::test_known_change_continuous_truth_is_the_contract_formula`; `stg::test_known_change_full_circle_discrete_factor_is_the_inscribed_polygon_ratio`; `stg::test_known_change_discrete_truth_is_polygon_area_of_the_bin_radii` (10 case); `stg::test_a_sector_off_the_bin_boundaries_has_no_discrete_truth` | 바이트 회귀는 C3 이전 식을 테스트 안에서 그대로 계산한 점과 그 점으로 쓴 PLY 와 비교한다. provenance JSON 은 비교하지 않는다 (§10). 입력 거부 테스트는 같은 파일의 나머지다 (§12.2 C3) |
| §10 G1 (참고) | G1a: `raw_cloud` 정확 복원과 변형 셋 | `g1::test_g1a_fixture_layout_is_the_one_section_10_asks_for`; `g1::test_g1a_a_raw_cloud_pair_recovers_the_n_gon_discrete_truth`; `g1::test_g1a_the_radial_delta_puts_each_known_patch_on_its_own_bins`; `g1::test_g1a_moving_b_local_origin_changes_no_raw_cloud_number`; `g1::test_g1a_a_pair_without_a_patch_differences_to_zero_within_the_derived_bound`; `g1::test_g1a_with_default_noise_only_structure_and_a_nonzero_stability_spread_are_asserted` | 둘째가 §10 단언 0–4 를 계약 순서대로 단언하고, 넷째–여섯째가 변형 셋 (LOCAL 원점, patch 없음, 기본 noise) 이다. 셋째 (radial Δr) 는 §10 목록 밖의 추가다 (§12.2 C3). 모두 CLI `--diagnostic` record 를 먼저 단언하고 exit code 를 뒤에 단언한다 |
| §10 G1 (참고) | G1b: frame 증거 민감도 | `g1::test_g1b_a_wrongly_declared_lateral_offset_raises_the_b_to_a_median_and_p90`; `g1::test_g1b_a_test_only_frame_gate_refuses_the_wrong_declaration`; `g1::test_g1b_an_axis_file_given_in_the_source_frame_is_refused_at_axis_common` | 비교 단언, 테스트 전용 frame gate (`G1B_FRAME_GATE`, 테스트 코드 안), SOURCE frame 축의 `axis_common` (U) 거부 |
| §10 G1 (참고) | G1c: claim 사슬 구조 | `g1::test_g1c_the_e2e_surface_pair_chains_every_check_and_grants_no_claim`; `g1::test_g1c_check_change_record_accepts_the_written_record_and_refuses_a_tampered_copy` | not G2, not recovery evidence. ΔV 를 단언하지 않는다 |

**C3 에서 새로 넣은 테스트 (`neg`).** C2 가 C3 로 넘긴 §9 항목 (§12.2 C2 "§9 중 C3 로 넘긴 것") 가운데 G1 밖의 것과,
library 수준 테스트만 있던 항목의 CLI exit 다.
* image-only epoch: `test_an_image_only_epoch_is_refused_at_build_config_verified_before_its_epoch_and_source` (2).
* materialize 한 "support 에 init 점 없음": `test_a_datum_support_with_no_init_points_in_one_epoch_refuses_the_frame_gate`.
* config 밖 사본 수정의 record 불변: `test_editing_top_level_frames_and_initialization_leaves_the_record_unchanged`.
* U 의 CLI exit: `U-CLI` 39 case. P 의 CLI exit: `P-CLI` 8 case.
* E·N 의 CLI exit: 입력 증인, surface 삭제, `area_m2` 수정, depth_source 수정, invalid station·radial Δr, 차분 span 없는
  range, legacy `chunk_id` (7 개).

### 12.4 hostile review

**범위와 방법.**
* 한 번, 범위를 정해 했다 (지시서 §4 C4 작업 1). 관점은 둘이다.
  * lens A: `change_volume` 이 제품 경로에서 도달 가능한가, fail-open 인 check 가 있는가, write-once 가 깨지는가.
  * lens B: 재도출되지 않는 저장값이 있는가, 테스트가 실제로 규칙을 지키는가 (규칙을 끈 변형이 살아남는가).
* lens 마다 한 agent 가 찾고, 다른 agent 가 찾은 것을 하나씩 적대적으로 다시 확인했다 (독립 재현, 변형, 계약
  대조). verdict 는 confirmed 또는 refuted 다. 고치기와 테스트는 그 뒤 단계가 했다.
* 변형과 "고치기 전 코드에서 실패" 확인은 모두 scratch 사본에서 했다. 사본마다 `minegs` 의 import 경로가 사본
  안인지 확인했고, 작업 트리는 임시로도 고치지 않았다.
* node id 의 파일 약칭은 §12.3 과 같다.

**C3 merge 전에 했다 (지시서와 어긋남).**
* 지시서 §4 C4 작업 1 은 hostile review 를 "C3 merge 뒤, 문서 작업 전에 한다" 고 한다.
* 실제로는 C3 head `9cfcf18` (PR #27, open, merge 전) 위에 쌓은 branch `claude/phase7-c4` 에서 했다. PO 가
  2026-12-12 에 "C3 끝나면 PR 열고 C4까지 이어서 진행해" 라고 지시했기 때문이다.
* 그래서 review 대상은 merge 된 main 이 아니라 C3 PR 의 head 다. C3 가 merge 전에 더 바뀌면 그 변경은 이 review
  가 덮지 않는다.
* branch 운영은 지시서 §2 를 따랐다 ("merge 를 기다리는 동안 계속해야 하면 앞 branch 위에 쌓는다").

**결과 요약.**
* 찾은 것 18 개 가운데 confirmed 16 개 (should_fix 8, nit 8. B-M22 는 nit 으로 보고되었고 재확인이 should_fix 로
  올렸다), refuted 2 개 (B-P2, B-P3) 다. unverified 는 없다.
* `change_volume` 이 제품 경로에서 도달 가능한 입력은 찾지 못했다 (STOP S4 없음). 계약 변경이 필요한 수정은 없었다
  (STOP S2 없음). G1a 허용치와 기존 고정 테스트는 바꾸지 않았다.
* 제품 코드를 고친 것 6 개 (A1–A6), 테스트만 더한 것 6 개 (B-M40, B-M41, B-M16, B-M10, B-M22, B-M01), 고치지 않은
  것 4 개 (A7, A8, B-P1, B-P4) 다. A1 의 형식 거부도 하지 않았다. 새 테스트는 36 case 다.

**고친 것 (lens A).**
* A1 (should_fix) `calibration_excluded` 가 digest 표기에 따라 fail open 이었다.
  * calibration 목록을 문자열 그대로 대조했다. 대문자 hex (PowerShell `Get-FileHash` 의 출력 형태) 나 앞뒤 공백이
    붙은 digest 는 calibration pair 의 epoch 를 pass 시켰다. claim 도달은 없었다 (유의성 gate 가 막는다). 저장된
    check status 만 틀렸다.
  * 고침: 19 단계가 digest 를 값으로 대조한다 (`_digest_value`: 앞뒤 공백을 떼고 소문자로). 새 규칙이 아니라 §4.2·
    §5.6 "하나라도 … 있으면 거부" 를 값으로 읽은 것이다. hex SHA-256 은 대소문자가 달라도 같은 값이다.
  * evidence `raw_hits` 는 epoch 자신의 digest 표기를 적는다. `check_change_record` 는 같은 `judge_change` 로
    재도출하므로 따로 고칠 곳이 없다.
  * 테스트: `judge::EPN[calibration_excluded: raw digest named in upper case]`,
    `judge::EPN[calibration_excluded: raw digest named with surrounding whitespace]`,
    `judge::EPN[calibration_excluded: rebuilt hash named in upper case]`,
    `record::test_a_calibration_digest_is_matched_by_value_whatever_its_spelling`.
* A2 (should_fix) frame_gate 의 문자열이 아닌 키가 `TypeError` (exit 1, traceback) 였다.
  * YAML 의 `5: 1`·`~: 1` 같은 키를 문자열로 정렬·연결하다 실패했다. 기록도 디렉터리도 남지 않아 fail closed 였지만
    §7 의 `thresholds_file` (U, exit 2) 가 아니었다.
  * 고침: `ChangeThresholds` 의 이름 검사가 문자열이 아닌 키를 `repr` 로 적는다. 같은 `thresholds_file` 거부다.
  * 테스트: `models::test_thresholds_refuse_a_frame_gate_key_that_is_not_a_string_by_name` (4 case),
    `cli::test_a_thresholds_frame_gate_key_that_is_not_a_string_is_exit_2_at_thresholds_file` (4 case).
* A3 (should_fix) NaN station 이 `judge_change` 7 단계와 입력 소속 검사를 통과했다.
  * `max|Δs| > EPS_M` 형태는 NaN 에서 False 다. 제품 경로를 지킨 것은 측정층의 재진술 (`not … <= EPS_M`) 하나였고,
    그것을 `>` 로 바꾼 변형은 모든 Phase 7 테스트를 통과하며 NaN chainage 의 record 를 exit 0 으로 썼다.
  * 고침: `judge_change` 7 단계와 `_require_inputs_belong` 의 station 비교를 `not max|Δs| <= EPS_M` 로 썼다. 같은
    규칙이므로 계약 변경은 없다.
  * 테스트: `judge::U[grid_identical: a NaN station in b]`,
    `judge::test_a_nan_station_is_not_the_common_grid_station_list`, `measure::test_the_kernel_refuses_a_nan_station`.
  * 변형 확인: 측정층을 review 의 `>` 형태로 되돌린 사본에서 `measure::test_the_kernel_refuses_a_nan_station` 이
    실패한다. 같은 사본에서 review 의 NaN station CLI 재현은 이제 `judge_change` 7 단계가 거부한다 (exit 2
    `grid_identical`, record·디렉터리 없음).
* A4 (nit) 14 단계 `section_evidence` 가 refusal 을 truthiness 로 읽었다.
  * EpochSide validator 는 `is None` 만 막으므로, compute null 이고 refusal 이 빈 문자열인 side 가 14 단계를
    통과했다. 제품 경로의 refusal 은 빈 문자열이 아니므로 손으로 만든 입력에서만 생긴다.
  * 고침: 14 단계가 `claim_evidence_refusal is not None` 으로 읽는다 (validator 와 같은 읽기). validator 는 그대로다.
  * 테스트: `judge::test_section_evidence_reads_an_empty_refusal_as_a_refusal`.
* A5 (nit) §6 순서 어긋남.
  * reference section 의 격자가 다르고 (7 단계 `grid_identical`, C2 PO 확인 1) change range 가 한 station 폭인
    (8 단계 `spec_ranges`, C2 H-2) pair 가 8 단계로 거부되었다. `measure_pair` 의 빈 range 거부가 reference 격자
    비교보다 먼저 돌았다. exit code 는 같고 거부한 check 이름만 달랐다.
  * 고침: `evaluate_change_pair` 가 `measure_pair` 앞에서 `require_common_grid` (`pair_measure.py`) 를 부른다.
    claim section 둘, 그리고 두 epoch 모두 reference 가 있으면 reference 와 claim section, reference 둘의 격자를 본다
    (7 단계). C2 기록 ("record 조립" 의 호출 순서) 앞에 이 호출이 더해진 것이다.
  * `check_change_record` 의 재오픈 경로는 바꾸지 않았다 (diagnostics 를 다시 계산하지 않는다, §4.3).
  * 테스트: `record::test_a_reference_grid_off_the_pair_is_refused_at_step_7_before_a_step_8_range` (2 case).
* A6 (nit) 쓰기 경로가 디렉터리를 남겼다.
  * (1) `mkdir(parents=True)` 뒤에 쓰기가 실패하면 만든 디렉터리가 남았다. 메시지는 "nothing was written" 이었다.
  * (2) `--out X/change_pair.json/..` 은 mkdir 가 `X/change_pair.json` 디렉터리를 만든 뒤 그 이름을
    `output_write_once` 로 거부했다. 그 디렉터리가 X 로의 이후 실행을 모두 막았다.
  * record 를 덮어쓰거나 일부만 게시한 경우는 없었다. write-once 는 깨지지 않았다.
  * 고침 (1): `_write_once` 가 만들 디렉터리를 먼저 적어 두고, record 를 게시하지 못하면 깊은 것부터 `rmdir` 한다.
    빈 디렉터리만 지워지고, 원래 있던 디렉터리는 그대로다.
  * 고침 (2): `--out` 을 `os.path.normpath` 로 한 번 접는다. 1 단계 검사, `_out_blocker`, 쓰기가 같은 경로를 본다.
    `..` 는 경로가 있는지와 상관없이 글자로 접는다 (Windows 의 경로 정규화와 같다). symlink 뒤의 `..` 도 글자로
    읽힌다.
  * C3 기록 ("거부된 실행은 디렉터리도 만들지 않는다", "record 도 임시 파일도 남기지 않는다") 에 "쓰기 실패도 만든
    디렉터리를 남기지 않는다" 가 더해졌다. README CLI 절과 ROADMAP §6 의 해당 행을 고쳤다.
  * 테스트: `cli::test_a_failed_write_leaves_no_directory_it_made_behind`,
    `cli::test_an_out_with_dot_dot_is_read_as_one_path` (2 case).
* 위 A1–A6 의 새 테스트 21 case 는 C3 head 사본 (`git archive 9cfcf18`) 에서 모두 실패한다. 단
  `measure::test_the_kernel_refuses_a_nan_station` 은 그 사본에 없는 `require_common_grid` 때문에 실패하므로 위의
  변형 확인으로 대신한다.

**테스트를 더한 것 (lens B, 제품 코드는 맞았다).** 고친 트리의 사본에 review 의 변형을 넣고 새 테스트를 돌렸다.
review 때는 모든 change-pair 테스트 (9 파일 469 개) 가 통과한 변형이다.
* B-M40 (should_fix) change range 의 coverage 가 epoch B 에서 불완전한 경우를 지키는 테스트가 없었다.
  * 테스트: `judge::EPN[coverage_complete: change range gap in B]`. helper `make_range` 에 `missing_b` 를 더했다.
  * 변형 (A 의 coverage 만 봄): 이 case 가 실패한다.
* B-M41 (should_fix) stability range 의 coverage 가 epoch A 에서 불완전한 경우를 지키는 테스트가 없었다.
  * 테스트: `judge::EPN[coverage_complete: stability gap in A]`. helper `make_stability` 에 `missing_a` 를 더했다.
  * 변형 (B 의 stability coverage 만 봄): 이 case 가 실패한다.
* B-M16 (should_fix) `std_m2` 의 ddof=1 (§4.3·§5.6) 을 고정하는 독립 값이 없었다. 쓰는 쪽, validator,
  `check_change_record` 가 같은 `stability_summary` 를 부르기 때문이다.
  * 테스트: `models::test_stability_std_is_the_sample_standard_deviation` (√0.5 와 0.625, 유도는 docstring,
    `statistics.stdev` 와 같음).
  * 변형 (ddof=0): 실패한다.
* B-M10 (should_fix) record 의 정보용 compute 필드 수정을 `check_change_record` 가 거부함을 지키는 테스트가 없었다.
  * 코드는 이미 거부했다 (C2: "EpochSide 둘은 전체를 대조한다").
  * 테스트: `record::test_an_edited_informational_compute_field_is_refused` (7 case: `run_dir`, `image`, `status`,
    `remote_provider_execution`, `artifact_sync_verified_reported`, `depth_manifest_id`, `renderer`).
  * 변형 (이 7 필드를 재오픈 비교에서 뺌): 7 case 가 모두 실패한다.
* B-M22 (재확인 should_fix) §4.2 판정식의 "두 방향 중 큰 값" 이 우연히만 지켜졌다. rmse 쪽은 아무 테스트도 없었다.
  * 테스트: `judge::test_frame_gate_takes_the_worse_of_the_two_directions` (4 case: p90·rmse × 나쁜 방향 b_to_a·a_to_b).
  * 변형: p90·rmse 를 모두 min 으로 하면 4 case, rmse 만 min 으로 하면 rmse 2 case 가 실패한다.
* B-M01 (nit) §5.2 의 float64 conditioning 을 지키는 테스트가 없었다. 기존 테스트의 좌표는 float32 가 정확히 담는
  값이었다.
  * 테스트: `measure::test_conditioning_keeps_coordinates_a_float32_sum_would_round`. A 의 x 를 float32 격자 밖
    (k + 0.5 + 2⁻³⁰) 에 두고 t = (2⁻¹⁰, 2⁻¹¹, 0) 으로 옮긴다. float64 에서는 모든 거리가 정확히 0 이다. 허용치는 없다.
  * 변형 (float32 합): 거리가 2⁻³⁰ m 가 되어 실패한다.
  * 제품의 `init_points.ply` 는 f4 이므로 실제 효과는 입력 분해능 아래다. 이 테스트는 산술만 고정한다.

**refuted.**
* B-P2: `provenance.source_assets` 와 쓴 쪽 사실 (`git_commit`·`created_at`·`host`·`minegs_version`·`tool_versions`)
  을 고쳐도 받아들여진다. 동작은 재현되었으나 이미 기록된 한계다. §12.2 C2 의 "대조하지 않는 것" 이 "provenance 의
  config_hash·parent_ids 밖의 필드" 를 적는다. 고치지 않았다. `source_assets == []` 검사는 §4.3 `stamp(config,
  parents)` 에서 따라 나오는 선택 hardening 으로 남긴다. §12.6 의 한계 대상이다.
* B-P3: `grid.validity_rule.code_commit` 을 `provenance.git_commit` 과 대조하지 않는다. 두 제외 모두 §12.2 C2 에
  기록되어 있다 (쓴 commit 은 재도출할 수 없다). 같음 검사는 선택 hardening 이다. §12.6 의 한계 대상이다.

**고치지 않은 것.**
* A7 (nit, PO 확인) spec 숫자의 타입이 느슨하다.
  * range 경계의 `true` 는 1.0, `"24"` 는 24.0 으로 읽힌다. 무한인 datum support 경계는 `spec_file` 을 통과하고,
    CLI 가 JSON 이 아닌 토큰 `-Infinity` 를 record 에 쓴다. change·stability range 의 무한 경계는 `spec_ranges`
    (U) 로 거부된다. claim 도달은 없다.
  * spec 숫자를 엄격한 유한 float 로 하는 것 (bool·문자열·무한을 `spec_file` 로 거부) 은 §7 `spec_file` 행에 없는
    새 거부다. 그래서 하지 않았다. 직렬화에 `allow_nan=False` 만 넣으면 평가 뒤 traceback (exit 1) 이 되므로 그것도
    하지 않았다.
* A8 (nit) `minegs eval change A B --out DIR/change_pair.json` 은 `dump_json` 으로 change record 를 덮어쓴다.
  * §6 의 write-once 는 `eval change-pair` 명령의 성질이고, §8.2 는 `eval change` 의 동작을 유지한다.
    `eval change` 에 새 거부를 만들지 않았다. 그 이름을 거부할지는 PO 결정이다.
  * write-once 는 파일 시스템의 성질이 아니다. `eval change --out`, `VersionedModel.save`, `rm` 은 그 파일을 바꿀 수
    있다. §12.6 의 한계 대상이다.
* B-P1 (nit) `change_id` 는 검사되지 않는다. 어떤 문자열로 바꿔도 모델과 `check_change_record` 가 받는다.
  * id 는 `make_id` 의 무작위 값이라 재도출할 수 없고, verdict 는 이것을 읽지 않는다 (`calibration_excluded` 는
    raw digest 와 dataset hash 만 본다). `make_id("change")` 형태 검사는 §4.3 에서 끌어낼 수 있으나 새 거부이므로
    하지 않았다. `change_id` 는 이름표이고 재검사 대상이 아니다. §12.6 의 한계 대상이다.
* B-P4 (nit, 문서) §12.2 C2 의 한계 문장이 실제 범위보다 좁다. 코드는 바꾸지 않았다.
  * record 에 저장된 spec·thresholds 의 내용 (재도출의 입력) 은 파일과 대조하지 않는다 (§4.1, §4.3).
  * 그 내용을 고치고, 그에 따르는 줄 (gate·significance·judgement·notes, `change_ranges` 의 `intent` 등) 과
    `provenance.config_hash` 를 함께 다시 계산한 record 는 받아들여진다. spec 내용 수정도, verdict 를 바꾸는 threshold
    수정도 그렇다. `config_hash` 를 다시 계산하지 않으면 거부된다.
  * `change_volume` 으로 가는 길은 없다. 유의성 gate 는 frozen 될 수 없고, record 모델이 non-null
    `significance.rule` 과 rule 없는 frozen gate 를 거부한다.
  * §12.6 에는 이 넓은 문장으로 옮길 대상이다.
* A1 의 형식 거부 (PO 확인): 64 자 소문자 hex 가 아닌 calibration 항목을 2 단계 `thresholds_file` 로 거부하는 것은
  새 거부라 하지 않았다. 지금은 값 대조 (대소문자·앞뒤 공백 무시) 만 한다. 테스트 helper 의 calibration 은 hex 가
  아닌 `raw_pilot_e57` 이다.
* 범위 밖 발견: `check_section_record` 의 `_check_station_grid` (`minegs/eval/sections/models.py`) 도 `> _EPS_M`
  형태라 NaN chainage 를 통과시킨다. Phase 7 이전 코드이고 Phase 7 의 제품 경로는 이제 두 층 (측정층과
  `judge_change` 7 단계) 에서 막으므로 고치지 않았다.

**건전하다고 확인한 것 (lens A).**
* 제품 판정 경로: `significance_gate_verdict()` 는 상수 `frozen=False` 다. `JudgeInputs.judge_product` 는 threshold 만
  받고 verdict 를 받지 않는다. `evaluate_change_pair` 와 `check_change_record` 는 모두 `judge_product` 로만 판정한다.
  가장 유리한 입력과 test 전용 threshold 에서도 남는 비통과는 `significance_gate` undecidable 하나이고 claim 은
  `geometry_diagnostic` 이다.
* CLI: 실제 e2e surface pair 와 test 전용 threshold 로 `--diagnostic` 은 `geometry_diagnostic`, `--diagnostic` 없이
  exit 3 과 디렉터리 없음이다. 쓴 record 를 `check_change_record` 가 받는다.
* 디스크의 record: 모두 pass·claim `change_volume`·두 gate frozen passed 로 고친 record (significance.rule 이 있든
  없든) 는 `ChangePairRecord.load` 가 거부한다. `model_construct` 로 만든 위조 셋 (전체, claim 만, judgement 만) 은
  `check_change_record` 가 거부한다.
* grep: `ChangePairRecord`·`ChangeJudgement`·`SignificanceRecord` (rule=None, frozen 아님) 의 생성은 각각 한 곳이다.
  `protocol.judge()`·`require()` 는 여전히 change 를 만들지 않는다.
* threshold 의 이상한 값 (bool, `.nan`, `.inf`, 문자열 숫자, int 칸의 100.0, significance `false`·`0`·`''`·`[]`·`{}`,
  frame_gate list·null, 최상위 list, `frozen` 같은 추가 키) 은 모두 `thresholds_file` (U, exit 2, 디렉터리 없음) 이다
  (예외는 A2). 중복 키는 마지막 값이고 (`load_structured`, 저장소 공통), 유의성 gate 는 파일에서 오지 않으므로 도달이
  없다.
* spec 의 추가 키 (`significance`·`frame_gate`·`claim`·`diagnostic`) 는 `spec_file`, NaN range 는 `spec_file`,
  change·stability range 의 무한 경계는 `spec_ranges` 다 (느슨한 타입은 A7).
* 예외 처리 (pair, pair_load, pair_measure, pair_eval, pair_records): 실패를 pass 로 바꾸는 handler 는 없다.
* NaN·빈 값·기본값: 4–21 단계마다 확인했다. `ChangeJudgement` 는 23 check 를 정확히 요구하므로 `all([])` 로 통과하는
  경로가 없다 (예외는 A3, A4).
* §6 class 순서: `PAIR_CHECKS` 순서는 §6 4–21 단계와 같다. `decides_class` 는 compute null 로만 거부된 run 의존
  check 를 건너뛴다. U 는 언제나 `enforce_outcome` 전에 raise 된다 (예외는 A5).
* write-once: spec 을 읽기 전의 `os.path.lexists` (dangling link 포함), 평가 전의 `_out_blocker`, `O_CREAT|O_EXCL`
  임시 파일과 fsync 뒤 `os.link` (교체 없음), `open(target, "xb")` 대체 경로, 임시 파일 삭제, `json.dumps` 직렬화
  (`dump_json` 미사용). 같은 디렉터리로의 두 번째 실행은 exit 2 이고 record 는 그대로다 (남는 디렉터리는 A6, 다른
  명령은 A8).

**건전하다고 확인한 것 (lens B).**
* record 의 필드마다 재도출 여부를 확인했다 (CLI 가 쓴 surface record 와 raw_cloud record 위에서 필드를 하나씩 고침).
  * 재도출되거나 모델이 강제한다: EpochSide 전체 (재오픈 비교), `order_basis`, `sign_convention`, `axis`, `grid`
    (`validity_rule.code_commit` 제외), `stations`, `change_ranges`, `stability`, `datum_check` (gate 는 재판정),
    `significance`, `judgement`, `claim`, `execution`, `maturity`, `notes`, `provenance.config_hash`·`parent_ids`.
  * 계약대로 재도출하지 않는다: `spec_sha256`·`thresholds_sha256` (§4.1), `diagnostics` (§4.3), e2e report digest
    (있음만 대조, §4.4).
  * 검사하지 않는다: `change_id` (B-P1), provenance 의 그 밖 필드 (B-P2), `code_commit` (B-P3). 저장된 spec·thresholds
    내용과 `config_hash` 를 함께 고친 record (B-P4).
* 변형 확인 (scratch 사본, 사본마다 import 경로 확인). 변형 없는 사본에서 change-pair 테스트 9 파일은 469 passed 다.
  * 하나 이상 실패한 변형: M02 stability 의 null ΔA 를 0 으로 셈, M03 V_A·V_B 를 null 대신 0, M05 undecidable 을
    부여에서 pass 로 셈, M06 13·14 단계 순서 교환, M07 "change_volume 은 두 gate frozen passed" validator 끔, M08
    "compute null 이면 claim evidence 거부" validator 끔, M09 U 거부를 저장 거부로 바꿈, M33 e2e report 의 null
    `run_id`·`dataset_hash`·`surface_id` 결속 통과, M35 stability ΔV per metre 를 선언 길이로 나눔.
  * 살아남은 변형은 M01·M10·M16·M22·M40·M41 이었다. 위의 새 테스트가 모두 실패시킨다.
  * §12.5 C1·C2·C3 에 이미 적은 변형은 다시 돌리지 않았다.

### 12.5 검증

(구현 단계에서 채운다. ruff, format, pytest 전체, torch 테스트, CI CLI smoke.)

**C2.** 규칙을 하나씩 끈 변형 확인 (지시서 §5.4). 변형마다 작업 트리 밖의 사본 하나에서 그 사본의 `minegs` 를
import 해 돌렸고, 작업 트리는 고치지 않았다. 각 항목 끝의 수는 실패한 테스트 수다.
* C2 fixer 의 변형 20 개 (review 반영 뒤). 모두 하나 이상 실패했다. C1 의 PO 검토 수정 (`2a06ad5`) 이 들어오기 전의
  C2 트리에서 돌렸으므로 수는 그 트리의 것이다.
  * M1a `raw_assets_disjoint` 를 적재기 경로에서만 끔 (facts 에 다른 digest) 3. M1b 공유 구현에서 끔 4. M1c 적재기가
    `admission_checks` 를 부르지 않음 19 (4–6 단계 load 테스트 전부와 spy).
  * M2 `slab_containment` 끔 4. M3 유의성 gate 를 frozen·passed 로 13.
  * M4 `check_change_record` 의 측정값 대조 끔 4. M4b `check_change_record` 를 C1 seam (artifact 를 열지 않음) 으로
    되돌림 19.
  * M5a `check_run` 끔 2. M5b run↔surface `run_id` 대조 끔 1. M6 `e2e_report_binding` 끔 7.
  * M7a compute 필드를 상수로 3. M7b runner, M7c `depth_supervision_used`, M7d `max_steps`, M7e
    `remote_provider_execution` 을 각각 상수로 각 1.
  * M8 report 의 renderer flag 무시 1. M9 GPU flag 무시 2. M10 a_only/b_only 를 옛 span 읽기로 6. M10b run 을 격자
    step 으로 끊지 않음 1. M11 `remote.json` 무시 1.
* PO 결정 (a) 의 순서 변형 (`2a06ad5` 위의 C2 commit 사본): `admission_checks` 에서 5–6 단계를 4 단계 앞으로
  옮기면 `test_a_pair_breaking_step_4_and_a_later_step_is_refused_at_step_4` 의 4 case 가 모두 실패한다. 같은
  실행에서 단일 위반 테스트 (`source_admissible` 6 case, `axis_common` frame 1 개) 는 통과한다.
* C2 hostile review 수정의 변형 (`2a06ad5` 위의 C2 commit 작업 트리를 임시로 고치고 되돌림): `_load_record` 의 YAML
  거부를 끄면 1 개, `measure_pair` 의 빈 range 거부를 끄면 4 개, `judge_change` 8 단계의 같은 규칙을 끄면 표 테스트
  2 개가 실패한다.
* 지시서 §5.4 의 핵심 거부 가운데 `output_write_once` 는 CLI 가 생기는 C3 에서 확인한다.
* 구현 단계에서도 모듈마다 변형을 돌렸다 (적재기 6 개, 측정 21 개, 통합 MI1–MI8). 위 목록은 review 반영 뒤의 것이다.
  적재기 변형 6 개는 사본이 아니라 작업 트리의 `pair_load.py` 를 임시로 고친 뒤 되돌리고 바이트 비교로 확인했다.
  나머지는 사본에서 돌렸다.

**C3.** 마감 단계의 검증이다. 실행하지 않은 것은 그렇다고 적는다.
* 규칙을 하나씩 끈 변형 확인 (지시서 §5.4). 변형마다 작업 트리의 `minegs`·`tests`·`pyproject.toml` 을 scratch 의
  `p7c3/mut/<이름>` 사본으로 복사해 고치고, 그 사본을 `PYTHONPATH` 로 import 해 (변형마다 import 경로를 확인했다) 대상
  테스트만 돌렸다. 작업 트리는 고치지 않았다. 각 항목 끝의 수는 실패한 테스트 수다. 모두 하나 이상 실패했다.
  * `output_write_once` 의 1 단계 존재 검사를 끔 2 (`cli::test_a_second_run_into_the_same_directory_is_refused_and_the_record_is_untouched[claim]`,
    `cli::test_write_once_is_checked_before_the_spec_is_read`). 같은 테스트의 `[diagnostic]` 은 쓰기 단계의 link·배타
    생성이 같은 이름으로 거부하므로 통과한다.
  * CLI 가 덮어쓰는 경로로 씀 (`_write_once` 를 `mkdir` + `write_text` 로 바꿈) 2
    (`cli::test_a_record_appearing_while_the_pair_is_evaluated_is_not_overwritten`,
    `cli::test_without_hard_links_the_record_is_created_exclusively`). 1 단계도 함께 끄면 6 (write-once 테스트 전부).
  * WallChange 적용을 끔 (`_wall_radius` 가 늘 스칼라 반경) 4: `g1` 의 이산 truth 와 radial Δr, `stg` 의 patch 적용과
    절단 테스트.
  * 이산 truth 대신 연속 truth (`discrete_area_m2` 가 `continuous_area_m2` 를 냄) 13:
    `g1::test_g1a_a_raw_cloud_pair_recovers_the_n_gon_discrete_truth` 와 `stg` 12.
  * `raw_assets_disjoint` 의 공유 digest 검사를 끔 3: `load::test_one_staging_tree_built_twice_is_refused_at_raw_assets_disjoint`,
    `judge::U[raw_assets_disjoint: shared digest]`, `U-CLI[epoch: one staging tree built twice]`.
  * `slab_containment` 을 끔 6: `judge` 2, `P-CLI` 2, `record` 2.
  * 유의성 gate 를 frozen·passed 로 1 실패 + 4 오류. rule 없는 frozen gate 를 record 모델이 받지 않으므로 (C1 PO 검토
    수정) 제품 경로가 record 를 만들지 못한다. 실패는 `record::test_the_product_path_gives_judge_change_no_frozen_significance_gate`,
    오류는 G1a·G1b fixture 와 `record` 의 제품 경로 회귀 둘이다.
  * `check_change_record` 의 측정값 대조 (stations·change_ranges·stability·datum_check) 를 끔 5: `record` 4 와
    `g1::test_g1c_check_change_record_accepts_the_written_record_and_refuses_a_tampered_copy`.
  * (review C3-INV-1) `--out` 사전 검사를 끔 3 (세 경우 모두. 평가가 돌고 traceback exit 1 이 된다). 쓰기 `OSError` →
    `ContractError` 대응을 끔 1 (`cli::test_an_out_that_turns_into_a_file_while_the_pair_is_evaluated_is_refused`).
  * (review F5) G1a fixture 의 `max_points` 를 50 000 으로 바꿈 (두 B 빌드가 정확히 50 000 점으로 subsample 됨) 1:
    `g1::test_g1a_moving_b_local_origin_changes_no_raw_cloud_number` 가 `n_points < max_points` 에서 실패한다. 고치기
    전의 단언 (`<=`) 은 같은 변형에서 통과했다 (review probe).
  * (review F7) θ = 0 sector 메시지를 옛 문구로 되돌림 1.
* (review C3-INV-2) typer 0.12.5·click 8.1.7 (pyproject 의 `typer>=0.12` 하한) 을 `pip --target` 으로 받은 scratch
  디렉터리를 `PYTHONPATH` 앞에 두고 `cli`·`neg`·`g1` 을 돌렸다: 96 passed. 고치기 전에는 stdout·stderr 를 따로
  단언하는 세 테스트가 `ValueError: stderr not separately captured` 로 실패했다 (review 확인). 설치된 typer 0.29.3
  에서도 통과한다 (아래 전체 실행).
* 부모 commit 확인: main `3ded1ba` 의 git worktree (scratch) 에 새 테스트 파일 넷과 고친 `tests/change_pair_epochs.py`
  를 넣고 그 worktree 의 제품 코드로 돌렸다. worktree 는 확인 뒤 지웠다.
  * `g1`·`stg`: 수집 단계의 `ImportError` (`FULL_TURN` 없음). 새 API 가 없어서다 (자명).
  * `cli`·`neg`: 85 개 모두 실패한다 (57 failed, 28 setup error). 모두 `eval change-pair` 명령이 없어서다 (자명). 그중
    14 개는 click 의 "No such command" 도 exit 2 라 exit code 단언은 통과하고 거부 문구 단언에서 실패한다. exit code
    만 단언하는 테스트가 아무것도 지키지 않는 이유의 예다 (지시서 §5.1).
* 수동 change-pair smoke (지시서 §5.5): G1a fixture (A seed 0, B seed 1 + patch 둘) 를 test helper 로 scratch 에
  빌드하고 실제 `minegs` 실행 파일로 돌렸다.
  * `--diagnostic` exit 0, record 작성, claim `geometry_diagnostic`. range ΔV 는 excavation 12.354326534600057 m³
    (이산 truth 12.354326534480544 m³, `observed_sign` `+`), crown −0.47867568098638813 m³ (이산 truth
    −0.4786756808719038 m³, `-`) 다.
  * 같은 명령을 다시 실행하면 exit 2 (`output_write_once`, record 그대로).
  * `--diagnostic` 없이 exit 2 (`section_evidence`, 거부 목록 전부, 출력 디렉터리 없음).
  * 파일인 `--out` 은 exit 2 ("exists and is not a directory", 평가 전).
* ruff check·`ruff format --check` (저장소 전체): 통과.
* `pytest -m "not viz"` (CPU torch 설치 환경, 작업 트리): 1726 passed, 1 skipped (live RunPod opt-in), 3 deselected,
  경고 1 (기존 torch `UserWarning`), 14 분 47 초. `pytest -m viz` (viser 1.1.1): 3 passed.
* `PYTHONWARNDEFAULTENCODING=1 pytest -m "not viz" -W default::EncodingWarning`: 1726 passed, 1 skipped, 3
  deselected. EncodingWarning 줄 391 개는 모두 기존 `tests/` 파일 (test_section_volume, test_e57_mapping 등) 의 것이고,
  `minegs/` 를 가리키는 줄과 C3 의 새 테스트 파일을 가리키는 줄은 0 이다.
* 수집 수 (`pytest --collect-only -q -o addopts=""`): 1730. main `3ded1ba` 는 1579 이고, 차이 151 은 새 테스트 파일
  넷 (`cli` 27, `neg` 58, `g1` 11, `stg` 55) 이다. 줄어든 테스트는 없다.
* ci.yml 의 "CLI smoke" 블록을 그대로 재생했다 (`/tmp/` 경로만 scratch 로 바꿈, `bash -e`, venv 의 `minegs`): rc 0,
  "smoke ok" 19 줄.
* 새 테스트 파일 넷만 따로 (`--durations=15`): 151 passed, 117.5 초 (wall 1 분 58 초). 가장 긴 것은
  `cli::test_a_diagnostic_run_writes_one_utf8_record_that_round_trips` 의 setup 16.9 초 (C2 e2e 쌍 빌드) 이고, 나머지는
  모두 4.5 초 이하다.
* §12.3 의 node id 270 개를 `pytest --collect-only` 결과와 대조했다. 모두 있다. pytest 가 비 ASCII param id 를
  `∩` 로 escape 하는 `record` 의 두 case (`[change ∩ stability]`, `[support ∩ holdout]`) 도 같은 테스트다.
* CI 5 job 은 이 단계에서 확인하지 않았다 (push 는 orchestrator 가 한다).

**C4.** 마감 단계의 검증이다 (지시서 §5.5). 실행하지 않은 것은 그렇다고 적는다.
* 대상: branch `claude/phase7-c4` 의 작업 트리 (C4 commit 전. branch 의 HEAD 는 아직 `9cfcf18` 이다). base 는
  `claude/phase7-c3` (C3 head `9cfcf18`, PR #27, merge 전) 다. C4 commit 의 hash 는 이 단계가 알 수 없다.
* "Phase 7 G1" 성숙도 줄 (§12.6) 의 근거. G1 테스트는 C3 에 있다. PR #27 head `9cfcf18` 의 CI 두 실행에서 5 job (test
  3.10·3.11·3.12, viz, dockerfiles) 이 모두 success 다. test job 은 1726 passed, 1 skipped, 3 deselected 다.
  * https://github.com/junhpark/Mine-3DGS/actions/runs/48991708512
  * https://github.com/junhpark/Mine-3DGS/actions/runs/48991736311
* hostile review 수정의 변형 확인은 §12.4 에 적었다. 이 단계는 변형을 다시 돌리지 않았다.
* 부모 확인 (C3 head 사본): `git archive 9cfcf18` 의 `minegs`·`tests`·`pyproject.toml` 을 scratch 에 풀고, C4 가
  바꾼 test 파일 여섯 (새 테스트가 들어간 파일 다섯과 helper `tests/change_pair_scene.py`) 을 덮어 그 사본의
  `minegs` 를 import 해 (import 경로 확인) C4 의 새 node id 36 개를 돌렸다. 21 failed, 15 passed 다.
  * 실패 21 개는 §12.4 A1–A6 의 테스트 전부다. `measure::test_the_kernel_refuses_a_nan_station` 은 그 사본에 없는
    `require_common_grid` 의 `AttributeError` 로 실패한다 (§12.4 가 변형 확인으로 대신한다).
  * 통과 15 개는 lens B 의 테스트 (B-M40·B-M41 각 1, B-M22 4, B-M16 1, B-M10 7, B-M01 1) 다. 제품 코드가 이미
    맞았던 곳이라 부모에서도 통과한다. 지키는지는 §12.4 의 변형 확인 (변형마다 실패) 이 보인다.
  * 기존 테스트의 수정은 없다. helper 변경은 기본값 `None` 의 새 인자 (`missing_b`, `missing_a`) 뿐이다.
* ruff check·`ruff format --check` (저장소 전체): 통과 ("All checks passed!", 246 files already formatted).
* `pytest -m "not viz"` (CPU torch 설치 환경, 작업 트리, `PYTHONWARNDEFAULTENCODING=1`, `-W
  default::EncodingWarning`): 1762 passed, 1 skipped (live RunPod opt-in), 3 deselected, 14 분 30 초. 경고는
  EncodingWarning 391 줄과 기존 torch `UserWarning` 1 개다. 이 실행은 제품 코드·테스트를 다 고친 뒤 시작했고, 문서
  수정은 그 뒤에도 이어졌다. 문서를 읽는 테스트는 `tests/test_gate_prep.py` (GATES.md) 뿐이므로 문서 수정을 마친 뒤
  그 파일과 `tests/test_text_encoding.py` 를 다시 돌렸다: 79 passed.
* `pytest -m viz` (viser 1.1.1): 3 passed, 1763 deselected.
* 위 실행의 EncodingWarning 391 줄은 모두 기존 `tests/` 파일 (test_section_volume 42, test_e57_mapping 36 등) 의
  것이다. `minegs/` 를 가리키는 줄과 C4 가 바꾼 test 파일 (`cli`·`judge`·`measure`·`models`·`record`,
  `tests/change_pair_scene.py`) 을 가리키는 줄은 0 이다. C3 의 391 줄과 같다.
* 수집 수 (`pytest --collect-only -q -o addopts=""`): 1766. C3 의 1730 보다 36 많다. 차이는 C4 의 새 테스트
  (`cli` 7, `judge` 12, `measure` 2, `models` 5, `record` 10) 이고, §12.4 의 "새 테스트는 36 case" 와 같다.
  C3 사본의 수집 결과와 node id 를 비교했다. 없어진 node id 는 없다.
* ci.yml 의 "CLI smoke" 블록 재생: ci.yml 은 C1 전부터 바뀌지 않았다 (`git log` 의 마지막 수정은 `bd8dfff`, C4
  diff 에 없음). ci.yml 에서 뽑은 run 블록과 재생 스크립트는 `/tmp` 경로를 scratch 로 바꾼 것 밖에는 같다. `bash -e`,
  venv 의 `minegs`: rc 0, "smoke ok" 19 줄.
* 수동 change-pair smoke (G1a fixture, A seed 0, B seed 1 + patch 둘, test helper 로 scratch 에 빌드, 실제 `minegs`
  실행 파일):
  * `--diagnostic` exit 0, `DIR/change_pair.json` 작성, claim `geometry_diagnostic`. range ΔV 는 excavation
    12.354326534600057 m³ (이산 truth 12.354326534480544 m³, `+`), crown −0.47867568098638813 m³ (이산 truth
    −0.4786756808719038 m³, `-`) 다. C3 의 값과 같다.
  * 같은 `--out` 으로 다시 실행하면 exit 2 (`output_write_once`). record 의 sha256 은 실행 전후로 같다.
  * `--diagnostic` 없이 exit 2 (`section_evidence`, 거부 목록 전부). 출력 디렉터리는 만들어지지 않았다.
* §12.3·§12.4 의 node id 와 `pytest --collect-only` 대조: §12.3 의 270 개가 모두 있다 (`∩` 를 escape 한 `record`
  의 두 case 포함). §12.4 가 인용한 node id 21 개도 모두 있다.
* 금지 표현 grep (지시서 §7.1 의 명령, base `9cfcf18`): 추가된 줄의 10 개 (이 항목의 다음 줄 포함) 와 아직 추적되지
  않은 `docs/PHASE7_ACCEPTANCE.md` 의 3 개가 잡혔다. 모두 "NOT VALIDATED" 이고, 그 밖의 패턴은 잡히지 않았다.
* 데이터 파일 없음: `git diff --stat 9cfcf18` 에 `.e57`·`.ply`·`data/` 가 없다. 추적되지 않은 파일은
  `docs/PHASE7_ACCEPTANCE.md` 하나이고 C4 commit 에 넣어야 한다 (README·ROADMAP·이 계약이 링크한다).
* 계약 freeze: §0–§11, §12.1, §12.3, §13 은 `9cfcf18` 과 글자 그대로 같다. 바뀐 곳은 §12.2·§12.4·§12.5·§12.6 이다.
* 성숙도 블록: §12.6 과 `docs/PHASE7_ACCEPTANCE.md` §9 의 블록이 지시서 §7.2 의 블록과 글자 그대로 같다.
* commit 직전, 같은 작업 트리에서 다시 돌렸다. `pytest -m "not viz"` (같은 옵션): 1762 passed, 1 skipped, 3
  deselected, rc 0, 14 분 20 초. EncodingWarning 391 줄, `minegs/` 를 가리키는 줄 0. ci.yml "CLI smoke" 재생: rc 0,
  "smoke ok" 19 줄.
* C4 PR (#28) 의 CI 5 job: 마감 단계는 push 전이라 확인하지 않았고, push 뒤에 확인했다. C4 commit `10ac7ef` 의 두
  실행 (push, pull_request) 에서 5 job (test 3.10·3.11·3.12, viz, dockerfiles) 이 모두 success 다. test job 은
  여섯 모두 1762 passed, 1 skipped, 3 deselected 다. 그래서 §12.6 의 G1 줄은 고치지 않는다.
  * https://github.com/junhpark/Mine-3DGS/actions/runs/49004192687
  * https://github.com/junhpark/Mine-3DGS/actions/runs/49004214066
  * 이 항목을 적은 문서만의 후속 commit 의 CI 는 PR #28 에서 확인한다.

### 12.6 한계와 미룬 것

C1–C4 의 기록 (§12.2·§12.4), §1 non-goals, §13 에서 모았다. 여기 있는 것은 Phase 7 이 고치지 않고 남기는 것이다. 새
규칙은 없다. 괄호 안은 근거가 적힌 곳이다.

**claim 과 gate (설계).**
* `change_volume` 은 Phase 7 에서 부여되지 않는다. 유의성 규칙이 없어 `significance_gate` 가 늘 undecidable 이고, 제품
  경로의 모든 pair 는 `geometry_diagnostic` 이다 (AD-1, §5.6). 부여 분기는 주입한 frozen `GateVerdict` 로 도는 순수
  `judge_change` 표 테스트에만 있다 (§9).
* frame gate 의 통계 집합·판정식은 제안이고 값은 없다 (§4.2, §13 #1). threshold 를 주어도 `frozen=True` 는 "값이
  주어졌다" 는 뜻일 뿐이고 코드는 PO freeze 를 검증할 수 없다 (§4.2, §4.3). record `maturity` 도 "freeze not
  verifiable by code" 로 적는다.
* G2 는 시작할 수 없다. 시작 조건 (i) 유의성 규칙의 계약 개정과 구현, (ii) e2e image-pin 의 실행 확인, 그리고 같은
  구간의 반복 TLS 측량과 claim 과 다른 calibration pair 라는 데이터 조건이 성립하지 않았다 (§11,
  `docs/PHASE7_ACCEPTANCE.md` §1·§2). 지금 실데이터는 Matterport Pro3 한 번의 측량 (한 epoch) 뿐이다.
* raw digest 서로소는 capture 구분의 필요조건이다. 같은 survey 를 다시 export·저장한 E57 은 막지 못한다 (AD-3).
* `DatumCheck` 가 보이는 것은 관측 가능한 자유도에서 표본 하한 수준의 모순이 없다는 것까지다. datum identity 자체가
  아니다. 축 방향 평행이동과 축 회전은 관측할 수 없다 (§5.2).
* 정의되지 않은 항 셋 (frame 오차 전파, TLS 기기 모델, station 간 상관) 은 이름으로만 기록한다 (§5.6).
* 물리적 타당성은 자동 판정하지 않는다. `observed_sign`·`sign_consistent` 는 보고 전용이다 (§5.6).
* G1 은 합성 구조 검사이고 validation 이 아니다 (불변식 12). G1a 는 `raw_cloud` 산술 복원이고, G1c 의 ΔV 는 복원
  증거가 아니다 (§10). 재구성 경로의 known-change 복원 기록은 없다.

**`check_change_record` 의 범위.**
* CLI 가 없다. library 함수뿐이다 (§13 #12 기본값).
* spec·thresholds 파일을 다시 열지 않으므로 `spec_sha256`·`thresholds_sha256` 을 재도출하지 않는다 (§4.1, §4.3).
* record 에 저장된 spec·thresholds 의 내용 (재도출의 입력) 은 파일과 대조하지 않는다. 그 내용을 고치고 그에 따르는
  줄 (gate·significance·judgement·notes, `change_ranges` 의 `intent` 등) 과 `provenance.config_hash` 를 함께 다시
  계산한 record 는 받아들여진다. spec 내용 수정도, verdict 를 바꾸는 threshold 수정도 그렇다. `config_hash` 를 다시
  계산하지 않은 수정은 거부된다. 받아들여지는 쪽을 고정하는 테스트는 없다 (§12.2 C2 의 관찰, §12.4 B-P4).
  `change_volume` 으로 가는 길은 없다. 유의성 gate 는 frozen 될 수 없고, record 모델이 non-null `significance.rule`
  과 rule 없는 frozen gate 를 거부한다.
* `diagnostics` (reference change, radial Δr) 는 다시 계산하지 않는다 (§4.3). e2e report digest 는 있음/없음만
  대조한다 (§4.4).
* `change_id` 는 검사하지 않는다. `make_id` 의 무작위 값이라 재도출할 수 없고 어떤 verdict 도 읽지 않는다. `make_id`
  형태 검사는 새 거부라 하지 않았다 (§12.4 B-P1).
* provenance 의 `config_hash`·`parent_ids` 밖의 필드 (`source_assets`·`git_commit`·`created_at`·`host`·
  `minegs_version`·`tool_versions`) 와 `grid.validity_rule.code_commit` 은 대조하지 않는다. 쓴 commit 은 재도출할 수
  없다. `source_assets == []` 검사와 `code_commit` 과 `provenance.git_commit` 의 같음 검사는 하지 않은 선택
  hardening 이다 (§12.2 C2, §12.4 B-P2·B-P3).

**write-once 와 출력 경로.**
* write-once 는 `eval change-pair` 명령의 성질이다. 파일 시스템의 성질이 아니다. `minegs eval change --out` 은
  `change_pair.json` 이름을 거부한다 (PO 결정 2026-12-13. 대소문자·끝의 점·공백·NTFS stream·link 를 읽는 방식은
  PO 확인, §12.2 "C4 이후"). 그래도 hard link·8.3 짧은 이름 같은 다른 이름 (§12.2 "C4 이후"),
  `VersionedModel.save`, 다른 도구, `rm` 은 그 파일을 바꾸거나 지울 수 있다 (§12.4 A8).
* `--out` 의 `..` 는 글자로 접는다. symlink 뒤의 `..` 도 글자로 읽힌다 (§12.4 A6).

**입력 해석.**
* YAML spec 의 range 경계는 PyYAML (YAML 1.1) 이 읽는 대로 받는다. 점이 없거나 부호 없는 지수 (`1e1`, `1.0e1`)
  는 문자열로 읽혀 `spec_file` 로 거부된다 (유한한 숫자만 받는 PO 결정 2026-12-13 의 결과, §4.1, §12.2 "C4 이후").
  `24.0`·`2.4e+1` 처럼 쓴다. C4 시점의 느슨한 읽기 (A7) 는 §12.4 에 기록으로 남는다.
* calibration digest 의 형식 (64 자 소문자 hex) 은 검사하지 않는다. 값 대조 (대소문자·앞뒤 공백 무시) 만 한다
  (§12.4 A1, PO 확인).
* `load_spec_file` 은 spec 파일 (과 threshold 파일) 을 파싱할 때와 digest 를 낼 때 두 번 읽는다. 그 사이에 파일이
  바뀌면 기록된 digest 가 파싱한 바이트의 것이 아니다 (§12.2 C2). `docs/PHASE7_ACCEPTANCE.md` §3 은 평가 중에 두
  파일을 바꾸지 않게 한다.
* threshold 파일의 중복 키는 마지막 값이다 (`load_structured`, 저장소 공통, §12.4).

**Phase 7 이전 코드의 문제 (고치지 않았다).**
* GitHub issue #22 (open): `minegs eval change` 에 문법이 깨진 JSON 을 주면 `load_structured` 가 `JSONDecodeError`
  를 감싸지 않아 traceback 과 exit 1 이다 (§8.1). 결과 파일은 쓰지 않는다. `eval change-pair` 의 spec·threshold·
  section record 읽기는 같은 오류를 check 이름의 `ContractError` 로 낸다 (§12.2 C2).
* GitHub issue #24 (open): `finite_runs` 는 `max_step > 0` 일 때만 gap 을 자른다. section series 의 `interval_m` 이
  0 이하이면 gap 절단이 꺼져 빠진 구간을 가로질러 적분한다. `SectionSeries.interval_m` 에는 양수 검사가 없다. pair
  kernel 도 같은 `finite_runs`·`segmented_integral` 을 쓴다. `SectionRecord` 경로에서 막히는지는 issue 가 확인하지
  않았다.
* `check_section_record` 의 `_check_station_grid` (`eval/sections/models.py`) 는 `> _EPS_M` 형태라 NaN chainage 를
  통과시킨다. Phase 7 제품 경로는 측정층과 `judge_change` 7 단계에서 막는다 (§12.4).
* `extract_sections` 는 bin 번호를 `θ/2π·n` 의 정수 부분으로 정한다. 생성기·G1a 의 bin 경계는
  `np.linspace(0, 2π, n+1)` 의 원소다. 식이 달라 경계에서 약 1e-16 rad 안의 점은 어느 쪽 bin 에도 들어갈 수 있다.
  G1a 는 bin 의 median 반경을 쓰므로 영향이 없다 (C3 보고).
* console 의 rich 는 emoji shortcode 를 바꾼다 (`emoji` 기본값 true). `rich.markup.escape` 는 markup 만 막으므로
  `mine:cd:2026` 같은 사용자 id 가 console 에서 emoji 로 찍힌다. JSON record 는 영향이 없다. CLI 전체의 기존 패턴이고
  `minegs gate preflight` 만 `emoji=False` 다.
* mypy 는 손대지 않은 `minegs/ingest/e57` 에서 오류 3 개 (`mapping.py` 1, `extract.py` 2) 를 낸다. CI 는 mypy 를
  돌리지 않는다.

**테스트와 도구.**
* 일부 CLI 출력 테스트는 긴 `--basetemp` 경로에서 실패한다. rich 가 긴 경로를 줄바꿈해 문자열 단언이 맞지 않는다.
  기본 pytest tmp 디렉터리로 돌린다.
* 생성기는 θ = 0 을 가로지르는 sector 를 지원하지 않는다. chainage 가 겹치고 θ 경계를 공유하는 두 patch 는 거부한다
  (계약에 없는 생성기 거부, §12.2 C3).
* `measure::test_conditioning_keeps_coordinates_a_float32_sum_would_round` 는 산술만 고정한다. 제품의
  `init_points.ply` 는 f4 라 실제 효과는 입력 분해능 아래다 (§12.4 B-M01).
* 테스트 코드의 threshold (`TEST_FRAME_GATE`, `G1B_FRAME_GATE`) 는 PO freeze 도 제안도 아니다 (§12.2 C2·C3).

**미룬 것과 non-goal (§1, §13 #9).** 각각 별도 계약이 필요하다.
* surface 차분 (C2C·M3C2·mesh·TSDF). 구현하지 않았다.
* image·video·360 epoch. image-only 빌더에는 `capture_epoch` 가 없다.
* chunk·stitched epoch. chunk 에 묶인 run 은 `NotYetImplementedError` (exit 4) 다 (§5.7).
* `sim3_to_tls`·`known_target` scale basis 의 pair.
* B→A 정합의 fit·적용과 deferred remedy (fit → `explicit_transform` 재빌드 → verify, §5.2), control network, 측지
  datum, E57 `coordinateMetadata` 승격.
* `raw_cloud` (TLS-vs-TLS) change 를 claim 으로 쓰는 것과 reference gate. raw-cloud→`source_assets` 결속이 먼저다
  (§5.5).
* 불확실성 전파 모델, 3 개 이상 epoch, 변화율.
* 물리적 타당성·clutter 의 자동 판정.
* e2e CHANGE stage, Phase 8 시각화 연동.
* `Manifest`·`CaptureEpoch`·`CaptureEpochConfig`·`DATASET_HASH_PATTERNS`·`SfmDatasetConfig` 의 schema·validator 변경
  (§13 #10).
* `NoGpuError` exit code 의 문서 불일치 (ROADMAP exit 4, 코드 exit 2) 는 Phase 7 표에 옮기지 않았다 (§1).

**PO 결정 대기.**
* §13 의 13 항목은 모두 결정 전 기본값으로 구현했다. G2 를 막는 것은 #1 (frame gate 의 통계 집합·판정식·값) 과 #2
  (유의성 규칙의 형태) 다.
* #6 (사전 등록을 어디에·누가) 과 #7 (타당성 검토 절차, `intent` → 기대 부호 대응) 은 `docs/PHASE7_ACCEPTANCE.md` 가
  결정 전의 절차와 양식으로 다룬다. 어디에·누가 와 `intent` → 부호 대응은 정하지 않았다.
* 나머지 (#3–#5, #8–#13) 도 기본값 그대로 열려 있다.
* 구현 중 PO 확인으로 남긴 해석: §12.2 C2 의 PO 확인 1–7, C3 의 PO 확인 1–5 (PR #27 보고), C4 의 A1 형식 거부를
  하지 않은 것과 A6 의 `..` 읽기 (PR #28 보고의 PO 확인 1·4). PO 는 2026-12-13 에 C3 1–5 와 C4 의 둘을 지금 해석
  그대로 두기로 했다. A7·A8 과 viewer 배너는 같은 날 결정되어 반영했다 (§12.2 "C4 이후").
* 그 반영에서 새로 생긴 PO 확인 둘 (§12.2 "C4 이후"): `eval change` 가 `change_pair.json` 이름을 읽는 방식
  (대소문자·끝의 점·공백·NTFS stream·link), `docs/PHASE7_ACCEPTANCE.md` §6 의 "spec·판정·측정값" 을 record 필드로
  옮긴 목록.

**C4 시점의 성숙도.** §11 의 블록은 C0 시점의 기록이다 (§0–§11 은 고치지 않는다). C4 뒤의 성숙도는 다음과 같다.
"Phase 7 G1" 줄의 근거는 §12.5 C4 의 CI 기록이다 (C3 head `9cfcf18` 과 C4 commit `10ac7ef` 의 CI, 둘 다 5 job
green, §12.2 C4). G2·G3 줄은 PO 의 수용만 바꾼다.

```
Phase 7 contract:                   FROZEN
Phase 7 implementation:             COMPLETE (C1–C4)
Epoch-pair evaluator:               IMPLEMENTED, structurally tested (G1)
change_volume claim:                NOT GRANTABLE in Phase 7
Frame gate thresholds:              NOT FROZEN
Significance:                       NOT DETERMINED
Real repeated-survey change:        NOT VALIDATED
Phase 7 G1:                         implemented and structurally tested (CI green, synthetic)
Phase 7 G2:                         PENDING (start conditions: §11 (i)(ii) + repeated TLS survey)
Phase 7 G3:                         PENDING
```

## 13. PO 결정이 필요한 항목

결정 전까지는 오른쪽 기본값이 계약이다. 어느 결정이든 계약 개정과 ARCHITECTURE §14 기록으로만 바뀐다.

| # | 항목 | 결정 전 기본값 |
|---|---|---|
| 1 | frame gate 의 통계 집합·판정식 (§4.2 의 제안) 과 값. 제안 이름 `datum_max_p90_m`·`datum_max_rmse_m`·`datum_min_points_per_epoch` 를 확정하거나 바꾸고, 값은 claim 이 아닌 pilot/commissioning pair 에서 freeze 하며 `calibration` 에 기록 | 값 `None`. 모든 실제 pair 는 `geometry_diagnostic` |
| 2 | 유의성 규칙의 형태: station spread → range ΔV 불확실성 전파 (독립·상관), 결정 규칙과 k, 최소 안정 station 수·길이, 여러 range 의 `family_size` (다중 검정), 비검출이 결과인지 거부인지 | 규칙 없음. `significance_gate` undecidable, verdict null. 규칙이 정해지면 비검출은 거부가 아니라 결과로 둘 것을 제안 |
| 3 | 엄격한 누수 규칙: epoch 마다 `VOLUME_ACCURACY` + 두 holdout 안의 slab containment. 실무상 holdout 을 change·stability 구간을 덮도록 설계해야 하는 결과를 받아들일지 | 엄격 (§5.4). ARCHITECTURE §14 에 기록 |
| 4 | method identity 의 엄격도 (같은 고정 digest, clean 하고 같은 commit, 같은 runner, 실제 실행 flag) | 엄격. e2e image-pin (`e2e/stages.py:430`) 은 같은 branch 의 후속 gate 준비 단계가 `E2EConfig.runner_config` 를 더해 풀 예정이다 (§5.8). 갱신 (2026-12-09): `c305629` 가 그 필드를 더했다 (구현·구조 테스트뿐, 실제 digest 고정 학습 기록 없음, §5.8 갱신). 풀려도 유의성 gate (§5.6) 때문에 Phase 7 에서 claim 은 없다. 그 전에는 CLI·기본 trainer 경로에서 e2e 든 아니든 어떤 epoch 도 claim 불가: `real_renderer_execution` 의 유일한 출처가 e2e report 이고 그 경로의 e2e run 은 digest 를 기록하지 못한다 (§5.8, §11 G2 전제. library seam `Workflow.execute(trainer=…)` 는 제외, AD-10) |
| 5 | 같은 shift 의 반복 측량: `capture_epoch.date` 에 ISO datetime 을 쓰는 것으로 충분한지 | ISO datetime 허용 (schema 변경 없음). date-only 동률은 claim 거부 |
| 6 | 사전 등록 절차: spec digest 를 결과 전에 어디에, 누가 남기는가 (예: G2 log) | `spec_sha256` 기록. 시점은 코드가 증명할 수 없으므로 `PHASE7_ACCEPTANCE` 의 절차 |
| 7 | 타당성 검토 절차와 `intent` 어휘 → 기대 부호 대응 | §4.1 의 제안 어휘. 보고 전용 |
| 8 | 이름 붙은 둘 (centerline 입력, camera convention) 밖의 공유 raw 입력 (예: 공유 mapping 파일) 허용 여부 | 거부 |
| 9 | 미룬 track: B→A fit·control network 증거, image/360 epoch (`SfmDatasetConfig` 에 아직 없는 `capture_epoch` 필드 추가 (`dataset/from_sfm.py:75-102`) + 정합→TLS dataset 의 hash 결속), raw-cloud→`source_assets` 결속을 통한 TLS-vs-TLS claim 과 reference gate, surface 차분, stitched section artifact, 3 epoch 이상 | 모두 제외. 각각 별도 계약 |
| 10 | `CaptureEpochConfig`·`Manifest` 의 epoch 검증 강화 (schema bump·migration) | Phase 7 에서 바꾸지 않음 |
| 11 | 최소 coverage·최대 section 간격 (Phase 1 에서 넘어온 미결, `docs/ROADMAP.md:672-685`) | 선언 range 의 완전 coverage 만. 최대 간격 없음. `sampled_fraction` 은 보고 |
| 12 | `check_change_record` 의 CLI 를 둘지 | library 만 |
| 13 | ROADMAP Phase 7 을 7a (이 최소 pair) 와 이후 sub-phase 로 공식 분리할지 | 범위 줄만 나누고 항목마다 IMPLEMENTED/NOT IMPLEMENTED/NOT DETERMINED 표시 (§1) |
