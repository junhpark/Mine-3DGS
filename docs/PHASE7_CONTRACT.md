# Phase 7 — Multi-Epoch Change Detection 계약 (freeze)

구현 **전에** 고정한다. 이 문서는 계약만 고정한다. 코드는 이 문서 뒤의 단계 (§12 C1–C4) 에서 쓴다. 계약이
비어 있던 곳은 §12 구현 기록에 남긴다. 범위·gate 는 [ROADMAP.md](ROADMAP.md) §Phase 7
(`docs/ROADMAP.md:907-923`), 불변식은 [ARCHITECTURE.md](ARCHITECTURE.md) 와 ROADMAP §5 의 12 개
(`docs/ROADMAP.md:952-970`).

줄 번호는 모두 base 기준이다. `minegs/` 아래 코드는 패키지 기준 경로 (`eval/protocol.py:41`), 그 밖은 repo
root 기준 (`tests/…`, `docs/…`, `README.md`). "probe" 는 base 에서 repo 를 바꾸지 않고 메모리 안에서 실행한
확인이다.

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

ARCHITECTURE 는 change 를 "차분 체적 가설 검증" 으로 정의한다 (`docs/ARCHITECTURE.md:383`). 그래서 2 와 3
의 gate 값이 없는 동안 (오늘) 모든 pair 는 `geometry_diagnostic` 이다.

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
* e2e CHANGE stage, e2e image-pin 결함 수정 (별도 PR, §5.8).
* Phase 8 시각화.
* `NoGpuError` exit code 문서 불일치. ROADMAP 은 exit 4 로 적고 (`docs/ROADMAP.md:1003,1095`) 코드는 exit
  2 다 (`core/errors.py:41`, `cli/_common.py:53-55`). Phase 7 의 표에 이것을 옮겨 적지 않는다.

ROADMAP 범위 줄 (`docs/ROADMAP.md:911-912`) 은 C4 에서 나눈다. surface 차분·image epoch·정합·chunk epoch 는
NOT IMPLEMENTED 로 표시한다.

## 2. C0 reality audit (증거 표)

5 개 영역 (identity·frame, axis·section, change·protocol, measure·uncertainty, workflow·provenance) 을 독립
감사했고, 각 답은 별도 verifier 가 다시 확인했다. 반박된 진술은 버렸고 정정된 것은 정정본을 쓴다.

| Q | 실제 코드 경로 | 발견 | 결정 |
|---|---|---|---|
| Q1 epoch 표현 | `core/manifest.py:128-130,223`; `dataset/build_config.py:198-200,219,269`; `dataset/materialize.py:769-771`; `dataset/from_sfm.py:75-102`; `core/synthetic.py:265`; `cli/eval_cmd.py:586-587`; `eval/change/change.py:29,57` | `CaptureEpoch{id: str, date: str\|None}` 는 선택이고 validator 가 없다. probe: `CaptureEpoch(id='', date='not-a-date')` 와 `CaptureEpochConfig(id='', date='yesterday')` 가 둘 다 생성된다. TLS 빌더만 epoch 를 설정하고, image-only config 에는 그 필드가 없다 (extra=forbid, `core/config.py:82`). `manifest.json` 안에 있으므로 dataset hash 안이다 (`train/runner/base.py:34`). `eval change` 의 epoch 는 CLI 문자열 (기본 ep1/ep2) 이고 ΔV 부호는 인자 순서를 따른다. example config 와 fixture 는 date 없이 `{"id": "ep1"}` 이다 (`dataset/build_config.py:269`, `tests/conftest.py:102`, `tests/test_e2e_gate.py:60`). `configs/dataset/*.yaml` 의 `capture_epoch` 는 읽는 코드가 없다: `configs/README.md:8-10` 이 이름 붙인 `E57IngestConfig`·`VideoIngestConfig` 는 minegs 에 없다 | epoch identity 는 manifest 의 `capture_epoch` 만 쓴다 (AD-3). schema·validator 는 바꾸지 않고 pair 단계에서 검증한다. date 없는 epoch 는 pair 에서 claim 할 수 없다 |
| Q2 dataset identity | `core/manifest.py:215`; `train/runner/base.py:33-44`; `core/provenance.py:68-75`; `dataset/materialize.py:701-704,726,734,761-767,832-868` | `dataset_id` 는 운영자가 정한 문자열이다. `dataset_hash` = `sha256_tree(DATASET_HASH_PATTERNS)` 이고 소비자가 매번 다시 계산한다. `build_config.json` (source_frame 선언 포함) 은 hash 밖이고 `provenance.config_hash` 로만 묶이는데, 그것을 재도출하는 코드는 없다 (`dataset/golden_gate.py:300` 은 보고만 한다). manifest provenance 에 `git_commit`·`tool_versions` 가 있어 같은 raw 를 다시 빌드하면 hash 가 바뀐다. 그러므로 hash 가 같다/다르다는 것은 capture 가 같다/다르다는 증거가 아니다. `source_assets` 는 E57 sha, staging artifact, mapping input, scan·image 출력, camera convention, 공급 centerline 파일, config 파일을 담는다 (`:835-867`) | 각 side 는 (id, 다시 계산한 hash) 로 식별하고, hash 를 capture 증거로 쓰지 않는다. capture 구분은 raw digest 가 서로소인지로 한다 (AD-3). `build_config.json` 은 `config_hash` 를 재도출한 뒤에만 읽는다 (AD-4) |
| Q3 frame / datum | `dataset/build_config.py:27-63`; `dataset/frames.py:5-10`; `docs/ARCHITECTURE.md:120-124`; `core/manifest.py:40-57`; `dataset/materialize.py:741`; `dataset/staging_input.py:290-297` | `TLS_GLOBAL` 은 선언이다 (`explicit_identity`/`explicit_transform` + 자유 note). manifest 는 자기 `T_tls_from_local` 만 담고, 두 dataset 의 `TLS_GLOBAL` 이 같은 datum 인지 말하는 필드·artifact 는 없다 (grep `crs\|epsg\|datum\|geodetic\|control_point\|georef` → `dataset/frames.py:7` docstring 뿐). E57 `coordinateMetadata` 는 inventory 에만 있다 (dataset 은 `inventory.json` 을 path+sha 로만 기록). "같은 survey 면 비교 가능" 은 같은 survey 에 한정된 진술이다 (`dataset/frames.py:9-10`) | label·identity 선언·같은 `T_tls_from_local`·note 는 증거가 아니다. 증거는 선언과, hash 에 묶인 측정이다 (AD-4) |
| Q4 정합 primitive | `eval/register/sim3.py:11-37`; `eval/register/initial_alignment.py:53-56`; `eval/register/rigid_icp.py:24-68`; `eval/register/run.py:90-106`; `eval/register/models.py:45,89-101,104-137,229-273` | umeyama 는 `with_scale` 를 받는다. RANSAC 은 n > 4 에서만 돌아서, 점이 3–4 개면 나쁜 점 하나를 거르지도 표시하지도 못한다. ICP trim 은 기본이 꺼져 있다. 기록 계층은 SfM 전용이다 (`register_sfm` 은 `with_scale=True`, `RegistrationRecord` 의 source frame 은 `SFM_INTERNAL`). `QualityGate` 는 threshold `None` = diagnostic 이고, `{}`·부분 집합은 이름으로 거부하며, verdict 는 재도출한다. `min_correspondences` 는 맞춘 target 수가 아니라 `diagnostics.n_source` 와 비교된다 (`:268-270`) | Phase 7 은 B→A 를 fit·적용하지 않는다 (non-goal; deferred route 는 AD-4). gate 형태 (`None` 까지는 diagnostic, 이름 붙은 완전 집합, 재도출 verdict) 는 frame gate 에 다시 쓴다 |
| Q5 scale basis | `core/manifest.py:33,133-135,153`; `dataset/materialize.py:772`; `dataset/from_sfm.py:216-219,426-429`; `eval/protocol.py:71-73` | `Scale.basis` 는 Literal 이고 `Registration.basis` 는 자유 `str` 이다. `factor` 의 뜻이 빌더마다 다르다 (TLS: 1.0, 재척도 없음; image-only: 이미 적용된 Sim(3) scale). judge 는 scale 이 있는지만 본다 | 명시적 호환 표를 두고 `tls_pose↔tls_pose` 만 허용한다 (AD-5) |
| Q6 축 / chainage | `eval/sections/models.py:147-152,166-174,261-277`; `cli/eval_cmd.py:607-614`; `dataset/materialize.py:70,164-180,687-688,773-775,862-864`; `core/centerline.py:39,77-87,144-151,187-195,199-233`; `eval/sections/sections.py:107-130` | 모든 빌더가 축 파일을 `centerline.csv` 로 쓰므로 축 문자열 `centerline:<source>:<file>` 은 사실상 두 값뿐이다. `reference_axis_sha256` 은 자기 dataset 과만 대조되고, epoch 사이 비교는 문자열뿐이며 한쪽이 bare 면 그마저 생략된다. 추출 축은 각 epoch 자신의 cloud 의 PCA 다. 축이 slab 법선·극 원점·bin 기준을 정하므로 면적 자체가 축에 따라 바뀐다. station 은 snap 되지 않는다. probe: staging centerline 을 `to_csv`→`from_csv`→`to_csv` 하면 첫 왕복에서 91 행 중 5 행의 chainage 가 바뀐다 (예: 19.0038→19.0037). `_s` 를 반올림된 꼭짓점에서 다시 계산하기 때문이다 (`:39`, 4 자리 `:194`) | 공통 축 = 축 digest 가 같고, 같은 공급 입력 파일 digest 가 양쪽에 있는 것 (AD-6). 한 epoch 의 dataset `centerline.csv` 를 다른 epoch 의 입력으로 쓰지 않는다 |
| Q7 section / coverage | `eval/sections/sections.py:84,90,104-106,113-130`; `eval/sections/build.py:95-104,163-244`; `eval/volume/coverage.py:22-24,54,146-153,193-277` | slab 은 station ±t/2 다. validity 규칙 (`min_points=20`, `angle_bins//10`) 은 record 에 저장되지 않는다. claim 경로는 surface 에서 다시 자르고, `raw_cloud` 와 두께 > 간격을 거부한다. `finite_runs` 는 'epoch difference' 를 소비자로 명시한 유일한 gap 규칙이다 (`:235-237`). coverage 모듈에는 threshold 가 없고 `EPS_M` 은 허용치가 아니다. probe: 0.25+k 격자에 (1.0, 4.0) 을 요청하면 `complete=False`, missing `[(1.0,1.25),(3.25,4.0)]` | 적분·gap·coverage 는 기존 helper 를 그대로 쓴다 (AD-8). range 경계는 공통 격자의 station 이어야 하고 snap 하지 않는다 |
| Q8 오늘의 change | `eval/change/change.py:20-83`; `cli/eval_cmd.py:582-625`; `cli/_common.py:58-65` | 검사는 간격이 같은지와 공통 chainage ≥ 2 뿐이다. probe 결과: (1) thickness 0.5/3.0·bins 4/8·frame `TLS_GLOBAL`/`LOCAL_METRIC`·같은 label 로도 ΔV 가 계산된다. (2) 차분된 구간이 없으면 ΔV = 0.0 이다 (null 이 아니다). (3) `ChangeReport.model_validate(… claim='change_volume')` 가 통과한다. (4) chainage 12.0000005/13.0000005/14.0000005 → `KeyError(12.0)`. `np.round` (`:48`) 와 `round` (`:51-52`) 가 다르게 반올림한다 (`round(12.0000005,6)=12.000001`, `np.round=12.0`). `MinegsError` 가 아니므로 exit 1 이다. missing 구간은 공통 envelope 안에서만 잰다 (`:80-82`). 축 검사는 record 끼리 문자열만 보고 (`cli/eval_cmd.py:607-613`), 둘 다 bare 면 label 이 "centerline" 이다 (`:614`). exit 3 경로는 없다 | 계속 dataset-free diagnostic 으로 두고 제자리에서 강화한다 (§8). claim 경로로 올리지 않는다 |
| Q9 dataset 하나의 누수 | `eval/protocol.py:108-144,194-210`; `dataset/materialize.py:743-759,802-808`; `eval/compare/paths.py:165-188`; `docs/ARCHITECTURE.md:202` | holdout 은 범위 끝 기준으로 init 제외 구간 안에 들어가야 하고, init PLY·points3D 에서 실제로 빠지고, 정합 support 와 서로소일 때만 `GEOMETRY_HOLDOUT`/`VOLUME_ACCURACY` 가 나온다. ARCHITECTURE §5 의 change 행은 "epoch 별 위 중 하나" 다. Phase 3 비교는 holdout 이 완전히 같기를 요구한다 | 각 epoch 의 `judge()` 를 그대로 쓰되 더 엄격하게 쓴다 (AD-7, §14 기록). holdout 이 같기는 요구하지 않는다 |
| Q10 불확실성 | grep (§0); probe; `docs/PHASE3_CONTRACT.md:474-478`; `docs/ROADMAP.md:672-685`; `docs/PHASE4_CONTRACT.md:326-327` | 코드가 없다. probe: `core/synthetic.py` 기본 spec, seed 0 대 1, 2.0 m/0.5 m/72 bin → 61 station, ΔA 평균 −0.000367 m², std 0.005438 m² (ddof=0), max \|ΔA\| 0.014066 m², ΔV −0.03884 m³ (0–120 m). 변화가 없는 쌍도 ΔV ≠ 0 이다. 프로젝트는 threshold 를 별도 데이터로 freeze 하기 전에는 만들지 않는다 | 경험적 noise floor 만 기록한다. 유의성 규칙의 형태와 값은 PO 가 정한다 (AD-9) |
| Q11 chunk | `train/runner/base.py:233`; `chunks/compose.py:221-227`; `docs/PHASE5_CONTRACT.md:46` | stitched series 는 저장되지 않는 `SimpleNamespace` 이고, 단일 출처 claim 경로를 통과할 수 없다 | chunk epoch 는 `NotYetImplementedError` 로 거부한다 (AD-10) |
| Q12 계산 provenance | `eval/compare/execution.py:44-57,96-116`; `train/runner/base.py:279-283,572-581`; `eval/compare/runs.py:229-258`; `e2e/stages.py:430,571`; `e2e/report.py:289`; `train/runner/local.py:222-224` | fingerprint 에 `dataset_hash` 가 들어 있어 두 epoch 는 결코 재현성 쌍이 될 수 없다. `real_gpu_evidence` 는 run 자신의 기록에서 나온다. renderer 실행 flag 는 e2e ledger·report 에만 있다. `compare_runs` 의 report 결속은 부분적이다: `dataset_hash`·`surface_id` 가 null 이면 통과한다. e2e TRAIN 의 `RunnerConfig` 에는 image 가 없어서, docker run 은 digest 없는 image 를 거부하고 native run 은 digest 를 기록하지 않는다 | fingerprint 의 방법 부분집합만 비교하고, 실행 flag 는 양쪽 모두 요구한다 (AD-10). e2e 결함은 별도 PR 로 고친다 |
| Q13 protocol / CLI / test | `eval/protocol.py:47-61,178-191`; `tests/test_eval.py:29-41`; `tests/test_cli.py:31-40`; `cli/_common.py:33-55`; `core/errors.py:10-15`; `cli/eval_cmd.py:462-535,698-722`; `eval/compare/paths.py:246-262` | `Judgement` 은 manifest 하나 모양이고, 테스트가 judge 에 change 가 없음과 protocol 목록을 고정한다. exit 대응은 `ProtocolViolation`→3, `NotYetImplementedError`→4, 그 밖의 `MinegsError`→2 다. eval volume 은 "claim 미부여 = 3, 입력 불일치 = 2" 로 나눈다. Phase 3 `compare_paths` 의 pair 규칙은 CLI 에만 있어서 library 호출이 우회한다 | judge 는 바꾸지 않고 새 pair judgement 를 둔다. 규칙은 library 에 둔다 (AD-2). exit 분리는 그대로 따른다 (§6) |
| Q14 합성 생성기 | `core/synthetic.py:45-62,119,265`; `core/synthetic_staging.py:56-77,97-104,117-127,207-208,247`; `tests/test_eval.py:144,179-195`; `tests/test_depth_render.py:92,111-126`; `tests/test_e2e_gate.py:106`; `tests/video_survey.py:17-22,224` | 두 생성기 모두 반경이 스칼라이고 `generate` 는 epoch 를 `ep1` 로 고정한다. staging 의 placeholder E57 digest 는 seed 마다 다르고, scan 은 f8 로 쓴다. 기존 known-change test 는 같은 표본을 휘므로 변화 밖의 ΔA 가 정확히 0 이다. Phase 2 gate 의 `StandInRenderer` 는 상수 깊이 (7 m) 라 벽 형상이 없다. `TunnelDepthRenderer` 는 주어진 cloud 를 z-buffer 한다 ("None of this is G2") | staging 경로에 known-change 를 넣는다 (§10) |
| Q15 문서 vs 코드 | `docs/ROADMAP.md:690-691,698-700,922-923,1033`; `README.md:611-614,776`; `docs/ARCHITECTURE.md:193` | ROADMAP 은 `eval change` 가 "아무것도 대조하지 않" 는다고 쓰지만, record 끼리는 축 문자열을 본다. ROADMAP 과 README 는 축 거부를 무조건으로 적지만, 실제로는 문자열 비교이고 bare 입력이면 생략된다. ARCHITECTURE:193 "scale.basis 없이 평가 거부" 는 `eval change` 와 맞지 않는다. Phase 7 gate 줄은 합성 복원을 G2/G3 로 표시하지만 §2 정의상 G1 이다 (`docs/ROADMAP.md:42-47`) | §8·§12 C1/C4 에서 동작을 바꾸는 같은 PR 로 고친다 (불변식 11) |

## 3. Architecture decisions

* **AD-1 claim 은 하나이고 두 gate 뒤에 있다.** Phase 7 은 pair 단위 claim `Claim.CHANGE_VOLUME` 하나만 열고,
  그것을 만드는 곳은 pair evaluator 하나다. 의미는 §1 그대로다. 부여 조건은 §6 의 모든 check 가 pass 인 것인데,
  여기에는 다음이 들어 있다:
  * frame gate threshold 가 frozen 이고 record 가 통과한다.
  * 유의성 gate 가 frozen 이고 record 가 통과한다.
  * 두 epoch 의 방법이 같다.
  * 양쪽의 실제 실행 flag 가 있고 true 다.

  어느 gate 든 `None` 인 동안 (오늘) 모든 pair 는 `geometry_diagnostic` 이다. 유의성이 NOT_DETERMINED 인
  상태로 claim 을 주는 것은 "가설 검증" 정의 (`docs/ARCHITECTURE.md:383`) 와 범위의 "불확실성, 유의성 임계"
  (`docs/ROADMAP.md:911-912`) 를 어기므로 하지 않는다.
* **AD-2 동등한 pair evaluator 를 둔다.** ROADMAP 은 `judge_change(manifest_a, manifest_b)` "또는 동등한 pair
  evaluator" 를 허용한다 (`docs/ROADMAP.md:914`). manifest 에는 frame 증거가 없으므로 (Q3) manifest 만 받는
  `judge_change` 는 frame 을 판정할 수 없다. 그래서 evaluator 를 쓴다.
  * `judge()`·`require()`·`Judgement` 과 "two-epoch" 문구는 바이트 그대로 둔다 (`eval/protocol.py:47-191`;
    고정 테스트 `tests/test_eval.py:29-41`, `tests/test_cli.py:31-40`).
  * 새 모듈 `minegs/eval/change/pair.py` 가 모든 규칙을 library 안에 담는다 (`compare_runs` 선례,
    `eval/compare/runs.py:350-441`). 반례는 CLI 에만 규칙이 있는 `compare_paths` 다
    (`cli/eval_cmd.py:698-722`, `eval/compare/paths.py:246-262`).
  * `eval/protocol.py:10-13` docstring 과 `docs/ARCHITECTURE.md:210` 은 같은 PR 에서 고친다. §14 결정으로
    남긴다.
* **AD-3 epoch identity 는 hash 에 묶인 manifest 와 raw digest 에서 온다.** `capture_epoch` 은 이미 dataset
  hash 안에 있다 (`train/runner/base.py:33-44`). Phase 7 은 `CaptureEpoch` (`core/manifest.py:128-130`) 도
  `CaptureEpochConfig` (`dataset/build_config.py:198-200`) 도 바꾸지 않으므로 어떤 hash 도 움직이지 않는다.
  검증은 pair 단계에서 한다 (§5.1). capture 가 서로 다르다는 증거는 `source_assets` raw digest 가 서로소인
  것이다 (`dataset/materialize.py:832-868`). label 이나 hash 의 다름은 증거로 쓰지 않는다. 날짜가 뒤집혀 있으면
  조용히 바꾸지 않고 거부한다.
* **AD-4 frame 은 "선언된 공통 datum + 측정 identity check" 하나뿐이다.** mode 이름은
  `declared_shared_datum_identity_check` 다 (§5.2).
  * 운영자의 datum 선언은 기록하고 digest 하지만 증거로 쓰지 않는다.
  * 측정은 hash 에 묶인 유일한 TLS 형상인 `init_points.ply` (`train/runner/base.py:36`;
    `dataset/materialize.py:663-674`) 끼리의 양방향 최근접 거리로 한다. holdout 밖의 선언된 support 에서만 잰다.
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
  (`docs/ARCHITECTURE.md:202`) 보다 엄격하다. 또 slab 범위 [s − t/2, s + t/2] 가 두 epoch 의 holdout 안에
  있어야 한다. 둘 다 §14 결정으로 남긴다 (`docs/ROADMAP.md:969-970`).
* **AD-8 측정량은 기존 적분·gap·coverage helper 하나로만 계산한다.** 입력은 claim-capable surface
  `SectionRecord` 뿐이고, claim 경로에서 epoch 마다 다시 자른다 (`eval/sections/build.py:163-244`). claim 측정량은
  station ΔA 와 선언 range ΔV 다 (§5.5). 진단용으로 두 가지를 덧붙인다:
  * TLS reference change. label 은 "unbound reference".
  * bin 별 radial Δr. label 은 "radial about the axis, not wall-normal".

  둘 다 claim 근거가 아니다. `raw_cloud` 는 change 에서도 영구 diagnostic 이다 (`eval/sections/models.py:79-82`).
* **AD-9 불확실성은 기록된 증거에서 이름 붙은 추정기로만 만든다** (§5.6).
  * 추정기는 `stable_range_empirical_v1` 이고, raw ΔA 를 저장한다.
  * 정의할 수 없는 항은 이름으로 나열하고 0 으로 채우지 않는다.
  * 유의성 gate 는 형태만 있고 값은 `None` 이다. 규칙의 형태는 PO 결정이고, 값은 claim 데이터가 아닌
    pilot/calibration pair 에서 freeze 한다 (`docs/PHASE3_CONTRACT.md:474-478`).
* **AD-10 chunk epoch 는 거부하고, 계산 identity 는 `run.json` 에서 읽는다** (§5.7, §5.8).
  * chunk 에 묶인 run 은 `NotYetImplementedError` (exit 4) 다.
  * 방법이 같은지는 `compare_execution` fingerprint 에서 dataset 별 항목을 뺀 부분집합으로 판단한다
    (`eval/compare/execution.py:44-57`).
  * runner 가 같아야 한다 (Local↔RunPod NOT VALIDATED, `docs/ROADMAP.md:896-899`).
  * 실제 실행 flag 가 양쪽 모두 true 여야 하고, flag 가 없으면 false 로 친다.
* **AD-11 pair 수치는 float64 로 계산한다.** 각 epoch 의 점은 그 epoch 의 `T_tls_from_local` 로 옮긴다. 조건화는
  A 의 `LOCAL_METRIC` 에서 `t_B − t_A` 로 한다 (translation-only, 1 unit = 1 m). pair evaluator 는 점 파일을
  쓰지 않는다. 언젠가 쓴다면 f8 이거나 LOCAL 한계 안이어야 한다 (`core/frames.py:59-62`,
  `core/pointcloud.py:155-160`). UTM 급 크기의 float32 는 0.25–0.48 m 까지만 분해한다 (audit 계산:
  4 012 300 m 에서 ULP 0.25 m, `float32_precision_m` 0.478 m; `docs/ARCHITECTURE.md:101-103`).
* **AD-12 오늘의 `eval change` 는 영구 diagnostic 으로 남기고 제자리에서 강화한다** (§8). claim 경로로 올리지
  않는다.

**ARCHITECTURE §14 에 넣을 결정 (C0, 코드보다 먼저):**
* 동등한 pair evaluator (AD-2).
* epoch 마다 `VOLUME_ACCURACY` 를 요구하는 엄격한 누수 규칙과 slab 범위 containment (AD-7).
* TLS 빌더 pair 만 허용하고 선언 datum 을 identity check 한다 (AD-4, AD-5).
* change 에서도 `raw_cloud` 는 diagnostic 이다 (AD-8).
* chunk·image epoch 는 제외한다 (AD-10, non-goals).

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
  sections: str                                surface SectionRecord 경로 (claim 입력)
  reference_sections: str | None               raw_cloud SectionRecord (진단 TLS reference change 전용)
  e2e_report: str | None                       renderer 실행 flag 의 출처 (§5.8), 소비 시 hash
change_ranges: list[DeclaredRange] (min 1)
  range_id: str
  range_m: [lo, hi]                            lo < hi, 공통 격자 station, 축 안
  intent: Literal["excavation","convergence","support_installation","unknown"]   보고 전용 (§13)
  expected_direction: Literal["increase","decrease","none","unknown"]            보고 전용
stability_ranges_m: list[[lo, hi]] = []        claim 에 필수 (비어 있으면 claim 거부)
datum_support_ranges_m: list[[lo, hi]] = []    claim 에 필수
datum_declaration: {statement: str (min 1), reference: str | None}   선언일 뿐 증거 아님
thresholds: str | None = None                  ChangeThresholds 경로
```

### 4.2 `ChangeThresholds` (입력, PO freeze 로만 생긴다, 저장소에 파일을 두지 않는다)

```
thresholds_id: str
frame_gate: {datum_max_p90_m: float>0, datum_max_rmse_m: float>0, datum_min_points_per_epoch: int>0}
            # 세 이름 모두 필수. {} · 부분 · 오타 집합은 이름으로 ContractError
            # (register/models.py:89-101,229-273 형태). 이름은 제안이며 PO 가 확정한다 (§13 #1)
significance: None                             # 예약. Phase 7 에서 null 이 아니면 ContractError —
                                               # 규칙의 형태가 정해지지 않았다 (§5.6, §13 #2)
calibration: {change_ids: list[str] (min 1), dataset_hashes: list[str], raw_asset_sha256: list[str]}
                                               # 값을 정한 pilot pair. 여기 이름이 있는 epoch 는 claim 데이터로 거부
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
axis: {reference_axis_sha256, centerline_input_sha256, reference_axis_a, reference_axis_b,
       frame: Literal["TLS_GLOBAL"]}
grid: {interval_m, thickness_m, angle_bins, station_count, first_station_m, last_station_m,
       validity_rule: {min_points: int, max_missing_bins: int, code_commit: str}}   기록 전용
stations: list[StationDelta]
  chainage_m, area_a_m2|None, area_b_m2|None, delta_area_m2|None, valid_a, valid_b,
  empty_bins_a, empty_bins_b, role: Literal["change","stability","other"], range_id|None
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
  n_stations: int, delta_area_m2: list[float]  (raw 값 — 나중에 freeze 될 규칙을 재도출하기 위해)
  mean_m2: float, std_m2: float|None (ddof=1, n<2 이면 null), max_abs_m2: float
  delta_volume_m3_per_range: list[float|None], delta_volume_per_m_m2: list[float|None]
datum_check: DatumCheck (§5.2)
  mode: Literal["declared_shared_datum_identity_check"]
  declaration, declaration_sha256, support_ranges_m
  conditioning_frame: Literal["LOCAL_METRIC of epoch_a"], t_localA_from_localB_m: [3 float64]
  sampling: {a: {voxel_m, max_points, n_points, init_points_sha256}, b: {…}}   기록 전용, threshold 아님
  n_support_points_a, n_support_points_b
  b_to_a, a_to_b: {n, median_m, p90_m, p95_m, max_m, rmse_m}   clip 없음, inlier 문턱 없음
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
execution: {real_execution: bool, method_identity_equal: bool, method_differences: list[str],
            runner_equal: bool}
maturity: str   상수 "Phase 7 G1 only; thresholds NOT FROZEN; significance NOT DETERMINED; G2/G3 PENDING;
                NOT VALIDATED"
notes: list[str]
provenance: stamp(config={spec, thresholds},
                  parents=[dataset_id_a, run_id_a, surface_id_a, section_id_a,
                           dataset_id_b, run_id_b, surface_id_b, section_id_b])   (빈 값 제외)
```

`GateVerdict{frozen: bool, passed: bool, reasons: list[str]}`. `frozen=False` 이면 check 는 `undecidable` 이다.

`EpochSide` 는 `load_epoch` 가 검증한 사실의 저장 형태다:

```
role: Literal["a","b"]; dataset_dir; dataset_id; dataset_hash (다시 계산한 값)
capture_epoch: {id, date}; capture_parsed: str|None
source: Literal["tls"]; scale_basis: Literal["tls_pose"]; scale_factor (보고 전용)
config_hash (재도출 일치); source_frame_mode; T_tls_from_source|None; T_tls_from_local
raw_asset_sha256: list[str]       서로소 판정에 쓴 집합
shared_inputs: {centerline_input_sha256, camera_convention_sha256|None}
holdout_ranges_m; judgement: Judgement
section_id; section_source: SectionSource; reference_axis; reference_axis_sha256
claim_evidence_refusal: str|None; max_point_gap_m: float|None
reference_section_id|None; reference_point_sha256|None
compute: {run_id, run_dir, runner, image|None, docker_digest|None, git_commit, status, backend, profile,
          expected_trainer_config_sha256, max_steps, depth_supervision_used: bool, chunk|None,
          remote_provider_execution|None, artifact_sync_verified_reported|None,
          depth_manifest_id, renderer: {name, version}}
execution: {real_gpu_training: bool, real_renderer_execution: bool, e2e_report_sha256: str|None}
```

`check_change_record(record)` 는 library 함수다. 하는 일:
* 두 dataset hash 를 다시 계산한다.
* 두 section id·record 를 다시 대조한다.
* 저장된 증거와 저장된 threshold 에서 check·gate verdict·claim 을 다시 도출한다
  (`eval/register/models.py:293-354` 선례).

하나라도 어긋나면 `ContractError` 다.

### 4.4 per-epoch artifact 결속 (평가 시점에 모두 재도출)

| 대상 | 결속 | 근거 |
|---|---|---|
| dataset | `dataset_hash` 다시 계산 | `train/runner/base.py:33-44`, `core/provenance.py:68-75` |
| `capture_epoch`·scale·source·`T_tls_from_local`·`CenterlineRef`·`source_assets` | `manifest.json` 안이므로 dataset hash 안 | `train/runner/base.py:34` |
| `build_config.json` (source_frame 선언, init 설정) | hash 밖이다. `config_hash(build_config["config"]) == manifest.provenance.config_hash` 일 때만 읽는다 | `dataset/materialize.py:701-702,726,734,764`; `core/config.py:136-143` |
| `init_points.ply` | dataset hash 안, sha 기록 | `train/runner/base.py:36` |
| `centerline.csv` | dataset hash 안, `check_section_record` 가 `reference_axis_sha256` 대조 | `eval/sections/models.py:261-277` |
| 공급 centerline 입력 | `source_assets` digest, 양쪽 같음 | `dataset/materialize.py:862-864` |
| surface `SectionRecord` | `check_section_record` + `check_claim_evidence` 재절단 | `eval/sections/models.py:205-238`; `eval/sections/build.py:163-244` |
| surface → run | `rederive_depth_source` → `check_run` | `eval/surface/depth.py:212,421-470` |
| `run.json` | `check_run` (run 의 dataset id·hash) | `eval/surface/depth.py:212` |
| e2e report | 소비 시 sha256. 내용으로 `run_id`·`dataset_hash`·`surface_id` 에 결속하고 셋 다 non-null 이어야 한다 (`compare_runs` 의 null 통과보다 엄격) | `eval/compare/runs.py:229-258` |
| spec·thresholds | sha256 기록 | — |
| **결속하지 않는 것** | `phase2_report.json`·`workflow.json` 의 hash. 둘 다 다시 쓰인다 | `e2e/stages.py:953-966`; `e2e/report.py:126,139`; `e2e/runner.py:275-277` |

### 4.5 기존 `ChangeReport` 변경 (diagnostic, plain `BaseModel` 유지)

* `claim: Literal["geometry_diagnostic"]`
* `delta_volume_m3: float | None`
* 새 필드 `axis_checked: bool = False`, `thickness_m`, `angle_bins`, `frame`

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
   붙은 공유 입력 둘만 뺀다: 공급 centerline 파일과 camera convention (`:854-864`). 둘은 검증된
   `build_config.json` 이 기록한 경로로 식별한다. 그 밖에 digest 하나라도 겹치면 epoch id 가 무엇이든 거부한다.
   image-only dataset 은 `source_assets` 가 없으므로 (`dataset/from_sfm.py:419-424`) §5.2 단계에서 이미 거부된다.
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
* `T_tls_from_local` 의 회전이 I (translation-only, `dataset/frames.py:127-166`)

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
그 다음 `source_frame.mode`·`T_tls_from_source`·`initialization.{voxel_m, max_points}` 를 기록한다. 이 값들로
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
* 표본 하한을 함께 기록한다: `voxel_m`·`max_points` (`dataset/build_config.py:191-196`), `n_points`
  (`dataset/materialize.py:759`), 자기 간격 중앙값. 이것들은 threshold 로 다시 쓰지 않는다.
* 아무것도 fit·적용하지 않으므로 정합 오차 항이 없다. 잔차 통계는 ΔV 옆에 두고 gate 에만 쓴다. 불확실성으로
  전파하지 않는다 (§5.6 `undefined_terms`).
* `unobservable` 은 상수다: "translation along a uniform tunnel axis", "rotation about the axis". 이 check 가
  보여 주는 것은 관측 가능한 자유도에서 표본 하한 수준의 모순이 없다는 것까지다. datum identity 자체가 아니다.

**frame gate.** threshold 이름은 `datum_max_p90_m`·`datum_max_rmse_m`·`datum_min_points_per_epoch` (제안) 이고 값은
`None` 이다.
* `None` → check `frame_gate` = `undecidable` (P).
* `{}`·부분·오타 집합 → `ContractError` (U).
* support 에 init 점이 0 인 epoch 는 `refused` (P).
* verdict 는 저장된 통계와 저장된 threshold 에서 다시 도출한다.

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
| 각 record 가 자기 dataset 에 대해 `check_section_record` 통과 (`eval/sections/models.py:205-238`) | `ContractError` (U) |
| 두 manifest 의 `CenterlineRef.frame == "TLS_GLOBAL"` (`core/manifest.py:177-180`) | `ContractError` (U) |
| 같은 공급 centerline 입력 digest 가 두 `source_assets` 에 있다 (증인, `dataset/materialize.py:862-864`) | claim 거부 (E). `--diagnostic` record 는 "axis not common" 을 적는다 |

U 는 `--diagnostic` 도 면제하지 않는다 (`docs/ROADMAP.md:1023`). 추출 축은 입력 digest 가 없어서 claim 경로에서
늘 거부된다. 실제로는 추출 축끼리 바이트가 달라서 U 단계에서 먼저 거부된다 (`core/centerline.py:199-233`).

**작업 흐름.**
* TLS_GLOBAL 축 파일 **하나**를 두 빌드에 모두 공급한다.
* 한 epoch 의 dataset `centerline.csv` 를 다른 epoch 의 입력으로 쓰지 않는다. 첫 왕복이 바이트를 바꾼다 (Q6
  probe). 그렇게 하면 두 digest 가 모두 달라져 거부된다.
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
   엄격하므로 §14 에 기록한다.
2. slab containment (P). 모든 change·stability range 의 모든 station s 에서 [s − t/2, s + t/2] 가 epoch A 의
   holdout range **하나** 안과 epoch B 의 holdout range **하나** 안에 들어가야 한다. t 는 record 의 `thickness_m`
   이다. slab 은 station ±t/2 를 표본으로 쓴다 (`eval/sections/sections.py:104-106`). `judge()` 의 containment
   (`eval/protocol.py:118-121`) 는 범위 끝만 보므로, 경계 station 의 slab 이 학습 chainage 를 반쯤 읽는 구멍이
   있다. 이 규칙이 그 구멍을 닫는다. 이것은 도출된 경계이고 지어낸 여유가 아니다.
3. change ∩ stability = ∅ (U, spec). `ranges_overlap` 의 엄격한 hi > lo 를 쓰므로 맞닿는 것은 허용된다
   (`eval/register/models.py:163-175`).
4. datum support ∩ (holdout_A ∪ holdout_B ∪ change ∪ stability) = ∅ (U, spec).
5. 두 epoch 의 holdout 이 같을 필요는 없다. `require_same_holdout` (`eval/compare/paths.py:165-188`) 은 다시 쓰지
   않는다.
6. 각 run 은 자기 dataset 에 대해 `check_run` 으로 확인한다 (U, `eval/surface/depth.py:212,464`).
7. `run_id`·`surface_id`·section `point_sha256` 이 epoch 사이에 서로 달라야 한다 (U). reference section 이 있으면
   그 `point_sha256` 도 서로 달라야 하고 (U), 각자 자기 dataset 에 대해 `check_section_record` 를 통과해야 한다.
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
threshold 는 없다 (`docs/ROADMAP.md:672-675`). 불완전하면 `ContractError` 이고, `--diagnostic` 은 차분된 segment
가 있을 때만 내려간다 (`cli/eval_cmd.py:529-530` 선례).

**null-not-zero.** 차분된 구간이 없으면 `delta_volume_m3 = null` 이다.

**함께 보고 (적분하지 않음).**
* `a_only_intervals_m`·`b_only_intervals_m`: 한 epoch 만 관측한 구간. 막장 전진·부분 재측량이 여기 나온다. 0 으로
  채우지 않는다. change 에서 빠진 span 은 관측되지 않은 변화의 부호를 띠므로 "안전한 방향" 이 없다.
* epoch 별 `interpolated_bin_fraction`, station 별 `empty_bins`.

**입력.** `SectionRecord` 만 받는다. bare series 는 `ContractError` (U). claim 경로에서는 각 record 가 kind
`surface` 이고 depth_source 가 `minegs_render` 로 재도출되어야 하며, epoch 마다 change ∪ stability range 에 대해
`check_claim_evidence` 를 돈다 (E). 가우시안 중심·raw PLY·mesh·TSDF 는 받지 않는다 (불변식 8).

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
* spec 이 결과 전에 `stability_ranges_m` 을 선언한다. 이 range 는 두 holdout 안에 있고 (§5.4-2), change·datum
  support 와 서로소이며, 두 epoch 모두 coverage 가 완전해야 한다.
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
것이 된다. raw ΔA 를 저장하므로 나중에 freeze 될 규칙은 기존 record 에서 다시 도출할 수 있다.

### 5.7 chunk epoch

* 어느 쪽 run 이든 `RunRecord.chunk` 가 있으면 (`train/runner/base.py:233`) claim 경로는
  `NotYetImplementedError` (exit 4) 다. `--diagnostic` 은 계산하고 refusal 을 기록한다.
* stitched series 는 저장되지 않는 `SimpleNamespace` 라 (`chunks/compose.py:221-227`) `SectionRecord` 로 읽히지
  않는다. Phase 7 은 stitched section artifact 를 정의하지 않는다 (`docs/PHASE5_CONTRACT.md:46`; §13 #9).
* 두 epoch 에 같은 chunk plan 을 요구하지 않는다. plan 은 dataset 별이다.

### 5.8 계산 provenance

**계산 identity 는 `run.json` 에서 읽는다.** `rederive_depth_source` 가 이미 `surface.parameters.run_dir` 로
`check_run` 을 부른다 (`eval/surface/depth.py:451-465`). report·workflow ledger 에서는 읽지 않는다.

**claim 조건 (P).**
* method identity: `compare_execution.fingerprint` 에서 `{dataset_hash, depth_supervision artifact sha, chunk}` 를
  뺀 부분이 같아야 한다 (`eval/compare/execution.py:44-57`). 그 규칙도 그대로 따른다
  (`eval/compare/execution.py:99-106`): code 가 `unknown`·`-dirty` 가 아니고, `docker_digest` 가 non-null 이고
  같으며, 두 run 모두 SUCCEEDED.
* runner 가 같아야 한다 (Local↔RunPod NOT VALIDATED, `docs/ROADMAP.md:896-899`).
* depth supervision 을 둘 다 쓰거나 둘 다 쓰지 않아야 한다.
* 실제 실행 flag 가 양쪽 모두 true 여야 한다. 없는 flag 는 false 다.
  * `real_gpu_training` = `real_gpu_evidence(run)` (`train/runner/base.py:572-581`).
  * `real_renderer_execution` 은 오늘 e2e ledger·report 에만 있다 (`e2e/stages.py:571`, `e2e/report.py:289`;
    `DepthManifest.renderer` 는 대체 renderer 도 shipped 이름을 쓴다: `tests/test_depth_render.py:111-126`).
    그래서 출처는 §4.4 처럼 내용으로 결속한 e2e report 하나이고, 없으면 false 다.

**오늘 e2e epoch 가 claim 할 수 없는 이유.**
* e2e TRAIN 은 `RunnerConfig(runner=cfg.runner, native=cfg.native)` 만 만든다 (`e2e/stages.py:430`). image 가 없다.
* docker run 은 digest 로 고정되지 않은 image 를 거부한다 (`train/runner/local.py:222-224`; RunPod 도 같다:
  `train/runner/runpod.py:159-169`).
* native run 은 digest 를 기록하지 않는다 (`train/runner/base.py:279-283`).

e2e 가 digest 고정 run 을 만들게 하는 수정은 pair evaluator 안에서 하지 않는다. 같은 branch 의 실데이터 gate
준비 단계 (이 계약 commit 다음) 가 `E2EConfig.runner_config` 로 train stage 에 runner config (digest 고정 image)
를 넘기게 한다. 그것이 들어간 뒤에도 e2e epoch 가 claim 할 수 있는지는 이 절의 나머지 조건 (method identity·
실제 실행 flag) 이 정한다 (§13 #4).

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

**판정 순서.** U 는 record 없이 즉시 `ContractError` 다. 그 뒤 E·P·N check 를 모두 계산한다. `--diagnostic` 이
없으면 아래 순서에서 처음 거부된 check 의 class 로 예외를 내고, 메시지에 모든 refusal 을 나열한다.

1. 출력 write-once (U)
2. spec·threshold 파일 형식 (U)
3. epoch 별 load: manifest, dataset hash, `config_hash`, `check_section_record`, `check_run` (U)
4. pair identity: epoch 존재·id·dataset·raw digest·spec 기대값·역순 날짜 (U)
5. source·scale·registration·회전 (U)
6. 축 digest·frame (U), 입력 증인 (E)
7. 격자 (U)
8. spec range: 경계, 서로소 (U)
9. run·surface·point 서로 다름 (U)
10. chunk (N)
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

| class | 예외 | exit | `--diagnostic` |
|---|---|---|---|
| — (모든 check pass) | — | 0 | claim `change_volume` |
| U identity·호환·결속·spec | `ContractError` | 2 | 면제 없음, record 없음 |
| E 증거 (claim evidence, coverage, 축 입력 증인) | `ContractError` | 2 | record 작성, `geometry_diagnostic`. coverage 는 차분된 segment 가 있을 때만 |
| P claim 미부여 | `ProtocolViolation` | 3 | record 작성, `geometry_diagnostic` |
| N chunk epoch | `NotYetImplementedError` | 4 | record 작성, `geometry_diagnostic` |

exit 대응은 `run_guarded` 그대로다 (`cli/_common.py:33-55`). `ProtocolViolation` 은 `ContractError` 가 아니다
(`core/errors.py:10-15`). eval volume 의 분리 방식을 따른다 (`cli/eval_cmd.py:462-485,505-510`).

## 7. Fail-closed 목록 (Phase 7 추가)

| 요청 | 결과 | check | 근거 |
|---|---|---|---|
| 한쪽 manifest 에 `capture_epoch` 없음 (image-only 포함) | `ContractError` (2, `--diagnostic` 포함) | `epoch_declared` | §5.1-1 |
| 빈·공백 epoch id, 같은 epoch id | `ContractError` (2) | `epoch_ids_distinct` | §5.1-2 |
| 같은 `dataset_id` 또는 같은 재계산 `dataset_hash` | `ContractError` (2) | `dataset_distinct` | §5.1-3 |
| 이름 붙은 공유 입력 밖의 raw digest 공유 | `ContractError` (2) | `raw_assets_disjoint` | §5.1-4 |
| spec 기대 id 와 manifest 불일치 | `ContractError` (2) | `spec_expectations` | §5.1-5 |
| A 의 날짜가 B 보다 늦음 | `ContractError` (2), 교환 없음 | `capture_order` | §5.1-6 |
| 날짜 없음·해석 불가·동률·naive/aware 혼합 | `ProtocolViolation` (3). `--diagnostic` 은 `order_basis="caller"` | `capture_order` | §5.1-6 |
| `source ≠ tls`, `scale.basis ≠ tls_pose`, registration 있음, 회전 ≠ I | `ContractError` (2) | `source_admissible` | §5.2 |
| `build_config.json` 없음 또는 `config_hash` 불일치 | `ContractError` (2) | `build_config_verified` | §5.2 |
| label·identity 선언·같은 `T_tls_from_local`·note·선언문을 frame 증거로 사용 | 절대 받지 않음 | — | §5.2 |
| frame gate threshold 없음 (오늘) | `ProtocolViolation` (3). diagnostic 은 "no frozen frame thresholds" | `frame_gate` = undecidable | §5.2 |
| threshold 파일 `{}`·부분·오타·`significance` non-null | `ContractError` (2) | `thresholds_file` | §4.2 |
| support 에 init 점 0, frozen gate 불통과 | `ProtocolViolation` (3) | `frame_gate` | §5.2 |
| `reference_axis_sha256` 불일치, `check_section_record` 실패, `CenterlineRef.frame ≠ TLS_GLOBAL` | `ContractError` (2, `--diagnostic` 포함) | `axis_common` | §5.3 |
| 공급 centerline 입력 digest 가 양쪽에 같게 있지 않음 (추출 축 포함) | `ContractError` (2). diagnostic 은 "axis not common" | `axis_input_witness` | §5.3 |
| bare `SectionSeries` | `ContractError` (2) | `section_record` | §5.5 |
| 격자 불일치 (interval·thickness·bins·station 목록) | `ContractError` (2, `--diagnostic` 포함) | `grid_identical` | §5.3 |
| station 이 아닌 range 경계, 축 밖, change ∩ stability, support 가 holdout·change·stability 와 겹침 | `ContractError` (2) | `spec_ranges` | §5.3, §5.4 |
| 같은 `run_id`·`surface_id`·`point_sha256` (reference 포함), 자기 dataset 이 아닌 run | `ContractError` (2) | `distinct_runs`, `run_binding` | §5.4-6,7 |
| chunk 에 묶인 run | `NotYetImplementedError` (4) | `chunked` | §5.7 |
| 한 epoch 의 `judge()` 가 `GEOMETRY_HOLDOUT`·`VOLUME_ACCURACY` 를 주지 않음 | `ProtocolViolation` (3) | `epoch_protocol` | §5.4-1 |
| slab [s − t/2, s + t/2] 가 어느 epoch 의 holdout 하나 안에 없음 | `ProtocolViolation` (3) | `slab_containment` | §5.4-2 |
| `raw_cloud`·`external_unverified`, 재도출 불가 depth_source, surface 부재, 재절단 불일치, 두께 > 간격 | `ContractError` (2). diagnostic 은 계산 | `section_evidence` | §5.5 |
| change·stability range 의 coverage 불완전 (격자 밖 경계 포함) | `ContractError` (2). diagnostic 은 segment 가 있을 때만 | `coverage_complete` | §5.5 |
| 차분된 구간 없음 | `delta_volume_m3 = null`, 0.0 아님 | — | §5.5 |
| stability range 없음 | `ProtocolViolation` (3) | `stability_declared` | §5.6 |
| 유의성 규칙 없음 (Phase 7 전체) | `ProtocolViolation` (3) | `significance_gate` = undecidable | §5.6 |
| calibration 에 이름 있는 epoch | `ProtocolViolation` (3) | `calibration_excluded` | §5.6 |
| 방법 불일치, `unknown`·`-dirty` code, null digest, 비 SUCCEEDED, runner 다름, depth supervision 한쪽만 | `ProtocolViolation` (3), 차이 키 나열 | `method_identity` | §5.8 |
| 실제 실행 flag 없음·false (양쪽 중 하나라도) | `ProtocolViolation` (3) | `real_execution` | §5.8 |
| 출력 파일이 이미 있음 | `ContractError` (2) | `output_write_once` | §6 |
| 저장된 증거·threshold 에서 재도출되지 않는 claim·verdict, stale hash·section | `ContractError` (2, `check_change_record`) | — | §4.3 |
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
| epoch label | CLI 문자열 (ep1/ep2). 같은 label 도, 같은 파일 두 번도 받는다 (`tests/test_section_volume.py:984-989`) | `cli/eval_cmd.py:586-587` |
| 출력 | `--out` 없으면 JSON 과 console 줄이 같은 stdout | `cli/_common.py:14,58-61` |
| exit | 0 또는 2. 3 경로 없음 | `cli/_common.py:33-55` |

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
2. `delta_volume_m3: float | None`. 차분 구간이 없으면 null 이다.
3. station 짝짓기는 한 번의 반올림 (`np.intersect1d(..., return_indices=True)`) 으로 한다. 반올림 경계 입력의
   결과는 정상 차분이거나 `ContractError` 이고, `KeyError` (exit 1) 는 없다.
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

**기존 고정, 그대로 green.**
* `tests/test_eval.py:29-41`, `:44-49`, `:179-195`
* `tests/test_cli.py:31-40`
* `tests/test_section_volume.py:311-318`, `:957-968`, `:971-981`, `:984-989`

**epoch.**
* `core/synthetic.py::generate` 두 개 (둘 다 `ep1`) → epoch id 거부 메시지.
* 한쪽 `capture_epoch` None → exit 2, `--diagnostic` 에서도.
* id `''`·`'  '` → 거부.
* dataset 은 다르고 id 가 같음 → 거부.
* 같은 dataset 디렉터리를 양쪽에 → 거부.
* 같은 staging tree (같은 seed) 를 `ep1`/`ep2` 로 두 번 빌드 → raw digest 거부.
* 날짜 `2026-03-01`(A)/`2026-01-01`(B) → exit 2, 교환 없음.
* 날짜 없음·`yesterday`·같은 날 (date-only)·naive/aware 혼합 → exit 3. `--diagnostic` 은 `order_basis="caller"`.
* 같은 날 서로 다른 시각 (둘 다 aware) → 순서 통과.
* spec 의 `expected_epoch_id` 불일치 → exit 2.
* `dataset_id` 가 `*_ep2_*` 인데 manifest 가 `ep1` → `ep1` 로 읽음.

**frame.**
* image-only dataset 한쪽 → exit 2.
* 빌드 뒤 `build_config.json` 의 `T_tls_from_source` 수정 → `config_hash` 불일치 exit 2.
* 양쪽 `explicit_identity` + threshold 없음 → claim 없음, `frame_gate` undecidable.
* threshold `{}`·부분·오타·`significance` non-null → exit 2.
* support 에 init 점 없음 → 거부.
* `sim3_to_tls`·`known_target`·scale 없음 → 표대로 거부.

**축·격자.**
* 각자 추출한 축 (문자열 같고 sha 다름) → exit 2.
* 같은 공급 파일 → digest 같음, 통과. "같은 입력 → 바이트가 같은 `centerline.csv`" 회귀.
* 한쪽 dataset `centerline.csv` 를 다른 쪽 입력으로 → 거부.
* bare series → exit 2.
* thickness·bins·interval 다름, station 0.25 m 어긋남 → exit 2.
* range 경계가 격자 밖 → exit 2, snap 없음.

**누수.**
* B 가 reconstruction protocol → exit 3.
* holdout 끝 station 의 slab 이 학습 chainage 로 나감 → exit 3 (range 끝 containment 만으로는 통과하는 경우).
* change range 가 B 의 holdout 밖 → exit 3, `--diagnostic` 은 "evaluated over training chainage".
* change ∩ stability, support ∩ holdout → exit 2.
* 같은 surface·run·`point_sha256` 를 양쪽에 → exit 2.

**측정.**
* `raw_cloud` record → claim 거부, `--diagnostic` 은 `geometry_diagnostic` 기록.
* `surface.json` 의 depth_source 만 고침 → 재도출 거부.
* `area_m2` 수정 → `check_claim_evidence` 거부.
* A 에서 invalid station 이 change range 안 → exit 2. `--diagnostic` 은 차분 span 만의 ΔV 와 gap 을 보고.
* 차분 span 없음 → null.
* B 가 더 길게 잘림 (막장 전진) → `b_only_intervals_m` 보고, 적분 안 함.
* radial Δr 는 양쪽 관측 bin 만 씀.
* reference 두 쪽이 같은 `point_sha256` → exit 2.
* 굴착 (Δr > 0) 이 나중 epoch → 양수 ΔV.

**계산.**
* git_commit 다름, `-dirty`, `unknown`, digest None, profile 다름, runner local/runpod, depth supervision 한쪽만 →
  각각 따로 거부 (`judge_change` 표 테스트).
* e2e report 의 `run_id`·`dataset_hash`·`surface_id` 중 하나가 null 이거나 다름 → exit 2.
* report 없음 → `real_renderer_execution` false → exit 3.
* `RunRecord.chunk` → exit 4, `--diagnostic` 기록.

**record.**
* 출력 파일 존재 → exit 2.
* `claim` 을 `change_volume` 으로 고친 record, threshold 를 고친 record, 기록 뒤 dataset 재빌드 →
  `check_change_record` 거부.
* `judge_change` granted 분기: test-only threshold 와 test-only 유의성 규칙을 넘기고 모든 조건 true → 부여.
  조건 하나씩 뒤집기 → 각각 거부 (check 당 테스트 하나).

**`eval change` (§8.3).**
* `ChangeReport.model_validate(claim='change_volume')` → 실패.
* chainage 12.0000005… → `KeyError` 아님.
* thickness 0.5/3.0·bins 4/8 → exit 2.
* record 두 개, 문자열 같고 sha 다름 → exit 2.
* record + bare → exit 0, `axis_checked=False`, 안내문.
* 같은 label → exit 2.
* 같은 파일 두 번 + 다른 label → exit 0 (고정 유지).

## 10. 합성 known-change fixture 와 G1 구조 gate

**gate 대응.** ROADMAP §2 (`docs/ROADMAP.md:42-47`) 를 따른다. Phase 7 gate 줄 (`docs/ROADMAP.md:922-923`) 의
"G2/G3" 표시는 C4 에서 다시 붙인다.
* **G1** (CI, 합성): known-change 복원과 모든 fail-closed 경로. 아래가 전부다.
* **G2** (사람, 실데이터): 실제 반복 TLS 측량에서 frozen gate 로 판정한 안정 구간의 안정성, 사전 등록한 intent
  에 대한 ΔV 의 사람 타당성 검토, digest 고정 image, claim 과 다른 calibration pair.
* **G3**: multi-epoch benchmark (`docs/ROADMAP.md:45`).

G2·G3 는 PENDING / NOT VALIDATED 다. G1 을 구현했다고 validation 이 되지는 않는다 (불변식 12).

**생성기 확장** (`core/synthetic_staging.py`). 실제 materialize 경로가 `source_assets`·`capture_epoch`·축 digest
를 그대로 거치게 하려고 staging 쪽을 확장한다.
* `StagingSpec.wall_changes: tuple[WallChange, ...] = ()`. `WallChange(s_lo, s_hi, theta_lo, theta_hi,
  delta_r_m)` 는 full circle 과 sector 를 모두 받는다. `sample_wall` 의 반경 (`:123`) 에서 적용한다. rng 추출
  순서 (`:119-120,126`) 를 바꾸지 않으므로 기본값이면 출력이 바이트 그대로다 (회귀 테스트).
* `StagingResult.known_change`: patch 마다 두 truth 를 낸다.
  * 연속 truth. full circle 은 π((r+Δr)²−r²)(s_hi−s_lo), sector 는 ((θ_hi−θ_lo)/2)((r+Δr)²−r²)(s_hi−s_lo).
  * n-각형 이산 truth. bin 반경에 `polygon_area` (`eval/sections/sections.py:69-72`) 를 적용한 해석식이다. full
    circle 이면 (n/2π)·sin(2π/n) 배가 되고, n = 72 에서 0.998731 (probe) 이다 (`README.md:51-53`,
    `tests/test_eval.py:144` 선례). sector 는 θ 경계가 bin 경계에 있을 때만 정확하다.
* epoch id/date 는 기존 `DatasetBuildConfig.capture_epoch` 로 준다. seed 를 다르게 하면 placeholder E57 digest 가
  달라진다 (`:207-208`). 테스트는 두 tree 의 raw digest 가 서로소임을 먼저 단언한다. seed 와 무관한 staging
  출력이 있다면 규칙이 아니라 fixture 를 바꾼다.
* 두 tree 가 같은 SOURCE frame 을 쓰는 것 (`SOURCE_OFFSET` 상수 `:48`, 결정적 centerline `:97-104`) 은 합성
  전용 가정이다. 테스트 docstring 과 record notes 에 그렇게 적는다. 실데이터 frame 증거가 아니다.

**G1a: 정확 복원** (`raw_cloud` section, diagnostic 경로).
* 조건: curvature 0, grade 0, noise 0, 반경 2.5 m, 72 bin. 그러면 축 꼭짓점은 `SOURCE_OFFSET` + 정수 m 이라 4 자리
  CSV 에 정확히 표현된다 (`core/synthetic_staging.py:97-104`, `core/centerline.py:194`). 테스트는 ΔV 보다 먼저
  공급 축 파일 → dataset `centerline.csv` 가 바이트 그대로임을 단언한다.
* patch 경계는 station 중점에 두고 thickness < interval 로 한다. change range 양쪽에 변하지 않은 station 을
  하나 이상 둔다.
* epoch A 는 seed 0, date 2026-01-01. epoch B 는 seed 1, 나중 date, patch 있음. 두 빌드에 같은 공급
  `TLS_GLOBAL` 축 파일을 쓰고, holdout 은 change·stability range 를 slab 범위까지 덮으며, datum support 는 holdout
  밖에 둔다.
* 단언:
  1. range ΔV = 이산 truth. 허용치는 `SOURCE_OFFSET` 크기에서의 float64 분해능에서 테스트 안에서 유도하고 그
     유도를 적는다 (scan 은 f8: `:247`). `rel=0.1` 같은 숫자는 없다.
  2. stability ΔA = 0 (같은 허용치).
  3. datum check 의 양방향 통계가 유한하다.
  4. claim 은 `geometry_diagnostic` 이고 refusal 에 `raw_cloud`·frame threshold 없음·유의성 규칙 없음이 있다.
* 변형:
  * B 의 LOCAL 원점을 다르게 한다 (`origin_tls` 명시). ΔV 와 datum 통계가 바뀌지 않아야 한다. float64 `t_B − t_A`
    합성을 확인한다.
  * patch 없는 쌍: ΔV = 0.
  * 기본 noise: 구조와 "stability spread ≠ 0 이 기록됨" 만 단언한다. 복원 경계는 두지 않는다 — 경계를 두려면 k 를
    지어내야 한다.

**G1b: frame 증거 민감도.**
* B 는 실제로 A 의 frame 에 있는 scan 에 알려진 횡 offset 의 `explicit_transform` 을 선언한다. 축 파일은
  `TLS_GLOBAL` frame 이라 바이트가 같다.
* 단언: B→A median·p90 이 올바른 선언 빌드보다 크다. 비교 단언만 한다.
* test 전용 threshold (저장소의 제품 경로에 두지 않는다; `tests/test_phase3_gate.py:51` 선례) 로 frame gate 가
  거부됨을 확인한다.
* 축 파일을 SOURCE frame 으로 주면 B 의 축 바이트가 달라져 U 로 거부되는 것도 확인한다.

**G1c: claim 사슬 구조.**
* 두 epoch 를 stand-in trainer + `TunnelDepthRenderer` (`tests/video_survey.py:224`) 로 돌린다. 이 renderer 는 각
  epoch 의 벽을 z-buffer 한다. `StandInRenderer` 는 상수 깊이라 벽 형상이 없으므로 쓰지 않는다
  (`tests/test_depth_render.py:92`, `tests/test_e2e_gate.py:106`).
* surface `SectionRecord` 를 만들고 `evaluate_change` 를 실행한다.
* 단언:
  * claim 이 거부되고 refusal 에 `frame_gate`·`significance_gate` undecidable 과 `real_execution` false 가 있다
    (`tests/video_survey.py:17-19`).
  * `--diagnostic` 이 record 를 쓰고 `check_change_record` 가 받는다. 고친 사본은 거부한다.
* 어떤 ΔV 도 복원 증거로 단언하지 않는다. label 은 "not G2, not recovery evidence".

**표 테스트.** 순수 `judge_change` 를 fixture `EpochEvidence` 로 돈다 (§9 record 항목).

**회귀.** 오늘의 `generate` dataset 두 개는 거부된다.

## 11. claim 경계와 성숙도

**허용 (C4 뒤).** "epoch-pair evaluator implemented and structurally tested (G1)". 함께 적어야 하는 것:
"thresholds NOT FROZEN; significance NOT DETERMINED; G2/G3 PENDING; NOT VALIDATED".

**금지.**
* change detected·significant change
* change volume validated
* convergence·overbreak measured on a mine
* datum proven
* surface differencing implemented
* image/360 change
* G2/G3 passed
* thresholds 가 frozen 이고 record 가 통과하지 않은 상태의 `change_volume`

**이 문서 시점의 성숙도:**

```
Phase 7 contract:                   FROZEN (이 문서)
Phase 7 implementation:             NOT STARTED
Epoch-pair evaluator:               NOT IMPLEMENTED
change_volume claim:                NOT GRANTABLE (frame gate · significance gate NOT FROZEN)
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
```

**G2·G3 정의 (구현이 바꾸지 않는다).**
* G2 PASS 의 조건:
  * 실제 반복 TLS 측량 쌍이다.
  * spec 을 결과 전에 등록했다.
  * frame gate 와 유의성 규칙이 claim 이 아닌 calibration pair 에서 frozen 되었다.
  * 그 위에서 안정 구간이 gate 를 통과했다.
  * 변화 구간 ΔV 의 사람 타당성 기록이 있다.
  * 두 epoch 모두 digest 고정 image 로 실제 GPU·renderer 를 실행했다.
* G3 는 multi-epoch benchmark 다.

## 12. 구현 기록 (구현 단계에서 채운다)

### 12.1 checkpoint

| checkpoint | 내용 | 같은 PR 의 문서 |
|---|---|---|
| C0 | 이 문서를 `docs/PHASE7_CONTRACT.md` 로 freeze. ARCHITECTURE §14 에 §3 의 결정들. ROADMAP Phase 7 에 계약 링크 | ARCHITECTURE §14, ROADMAP §Phase 7 |
| C1 | `eval/change/pair.py` 의 모델 (`ChangePairSpec`·`ChangeThresholds`·`EpochSide`·`ChangeJudgement`·`ChangePairRecord`, 닫힌 Literal, claim validator), spec range 검증, 순수 `judge_change` 와 `check_change_record` 의 재도출 논리, fixture 표 테스트. `eval change` 강화 (§8.3) | §8.4 전부 |
| C2 | `load_epoch` (§5.1·§5.2·§5.8: epoch·날짜, dataset hash, `config_hash`, raw digest, `check_section_record`, `check_claim_evidence` (change ∪ stability), `check_run`, 계산 identity, e2e report 결속). 격자·축 검사. Δ kernel (`plan_integration`·`finite_runs`·`segmented_integral`, range 별 `CoverageReport`, null-not-zero, a_only/b_only). stability 증거. `DatumCheck` (float64 합성, 축 투영, 양방향 무클립 NN, 표본 하한). 진단 reference change·radial Δr. materialize 한 staging 합성 dataset 위의 거부 테스트 | ROADMAP §6 의 해당 새 행 |
| C3 | `minegs eval change-pair` (write-once, exit 0/2/3/4), `StagingSpec.wall_changes`·`known_change`, G1a·G1b·G1c, CLI exit 테스트 | ROADMAP §6 행, README CLI 절 |
| C4 | 문서 마감과 G2 runbook | 아래 |

C4 의 문서 작업:
* ROADMAP status row 7 (`docs/ROADMAP.md:33`): "implemented and structurally tested (G1); thresholds NOT FROZEN;
  significance NOT DETERMINED; G2/G3 PENDING; NOT VALIDATED".
* ROADMAP §6 row 979 는 `judge_change` 가 부여한 경우에만 풀린다.
* ROADMAP Phase 7 범위 줄을 나누고 (§1), gate 줄을 G1/G2/G3 로 다시 붙인다 (§10).
* ARCHITECTURE §5 change 행 (`docs/ARCHITECTURE.md:202,207-211`).
* README 상태표 (`README.md:795`) 와 change 절 (`README.md:773-776`).
* `eval/protocol.py:10-13` docstring.
* `docs/PHASE7_ACCEPTANCE.md`: 사전 등록, digest 고정 image, calibration pair 와 freeze 절차, 사람 타당성 기록 양식.

### 12.2 구현하며 정한 것

(구현 단계에서 채운다.)

### 12.3 negative test 대응 (§9)

(구현 단계에서 채운다.)

### 12.4 hostile review

(구현 단계에서 채운다. 한 번, bounded.)

### 12.5 검증

(구현 단계에서 채운다. ruff, format, pytest 전체, torch 테스트, CI CLI smoke.)

### 12.6 한계와 미룬 것

(구현 단계에서 채운다.)

## 13. PO 결정이 필요한 항목

결정 전까지는 오른쪽 기본값이 계약이다. 어느 결정이든 계약 개정과 ARCHITECTURE §14 기록으로만 바뀐다.

| # | 항목 | 결정 전 기본값 |
|---|---|---|
| 1 | frame gate 의 통계 집합과 값. 제안 이름 `datum_max_p90_m`·`datum_max_rmse_m`·`datum_min_points_per_epoch` 를 확정하거나 바꾸고, 값은 claim 이 아닌 pilot/commissioning pair 에서 freeze 하며 `calibration` 에 기록 | 값 `None`. 모든 실제 pair 는 `geometry_diagnostic` |
| 2 | 유의성 규칙의 형태: station spread → range ΔV 불확실성 전파 (독립·상관), 결정 규칙과 k, 최소 안정 station 수·길이, 여러 range 의 `family_size` (다중 검정), 비검출이 결과인지 거부인지 | 규칙 없음. `significance_gate` undecidable, verdict null. 규칙이 정해지면 비검출은 거부가 아니라 결과로 둘 것을 제안 |
| 3 | 엄격한 누수 규칙: epoch 마다 `VOLUME_ACCURACY` + 두 holdout 안의 slab containment. 실무상 holdout 을 change·stability 구간을 덮도록 설계해야 하는 결과를 받아들일지 | 엄격 (§5.4). §14 에 기록 |
| 4 | method identity 의 엄격도 (같은 고정 digest, clean 하고 같은 commit, 같은 runner, 실제 실행 flag) | 엄격. e2e image-pin (`e2e/stages.py:430`) 은 같은 branch 의 gate 준비 단계가 `E2EConfig.runner_config` 로 연다; 그 전의 e2e epoch 는 claim 불가 |
| 5 | 같은 shift 의 반복 측량: `capture_epoch.date` 에 ISO datetime 을 쓰는 것으로 충분한지 | ISO datetime 허용 (schema 변경 없음). date-only 동률은 claim 거부 |
| 6 | 사전 등록 절차: spec digest 를 결과 전에 어디에, 누가 남기는가 (예: G2 log) | `spec_sha256` 기록. 시점은 코드가 증명할 수 없으므로 `PHASE7_ACCEPTANCE` 의 절차 |
| 7 | 타당성 검토 절차와 `intent` 어휘 → 기대 부호 대응 | §4.1 의 제안 어휘. 보고 전용 |
| 8 | 이름 붙은 둘 (centerline 입력, camera convention) 밖의 공유 raw 입력 (예: 공유 mapping 파일) 허용 여부 | 거부 |
| 9 | 미룬 track: B→A fit·control network 증거, image/360 epoch (`SfmDatasetConfig.capture_epoch` + 정합→TLS dataset 의 hash 결속), raw-cloud→`source_assets` 결속을 통한 TLS-vs-TLS claim 과 reference gate, surface 차분, stitched section artifact, 3 epoch 이상 | 모두 제외. 각각 별도 계약 |
| 10 | `CaptureEpochConfig`·`Manifest` 의 epoch 검증 강화 (schema bump·migration) | Phase 7 에서 바꾸지 않음 |
| 11 | 최소 coverage·최대 section 간격 (Phase 1 에서 넘어온 미결, `docs/ROADMAP.md:676-685`) | 선언 range 의 완전 coverage 만. 최대 간격 없음. `sampled_fraction` 은 보고 |
| 12 | `check_change_record` 의 CLI 를 둘지 | library 만 |
| 13 | ROADMAP Phase 7 을 7a (이 최소 pair) 와 이후 sub-phase 로 공식 분리할지 | 범위 줄만 나누고 항목마다 IMPLEMENTED/NOT IMPLEMENTED 표시 |
