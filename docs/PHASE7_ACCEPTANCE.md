# Phase 7 G2 runbook — 반복 TLS 측량 epoch pair

Phase 7 G2 를 사람이 수행할 때의 절차다. **지금은 실행할 수 없다.** 시작 조건 (이 문서 §1) 과 데이터 조건 (이 문서
§2) 이 하나도 성립하지 않았다. 이 문서는 G2 의 결과가 아니고 G2 를 약속하지도 않는다. 조건이 언제 성립할지는 적지 않는다.

계약: [PHASE7_CONTRACT.md](PHASE7_CONTRACT.md). G2·G3 의 정의는 계약 §11 이고 구현이 바꾸지 않는다. 기록 형식은
§4.1 (`ChangePairSpec`)·§4.2 (`ChangeThresholds`)·§4.3 (`ChangePairRecord`) 이다. 이 문서는 새 규칙·threshold·record
필드·CLI 옵션을 만들지 않는다. 계약과 어긋나면 계약을 따른다. 아래의 `§n` 은 따로 적지 않으면 계약의 절이다.

> Real repeated-survey change remains NOT VALIDATED. Phase 7 G2 remains PENDING. Phase 7 G3 remains PENDING.

* G2·G3 의 status 는 PO 만 바꾼다. PO 가 §11 의 G2 조건 전부를 기록으로 보고 수용하면, 그 수용을 PR 로 남긴다.
  코드·CI·구현 담당자는 G2·G3 status 를 바꾸지 않는다.
* 이 문서의 양식 (이 문서 §7) 을 채워도 status 는 바뀌지 않는다. 양식은 사람 판단의 기록이고 gate 판정이 아니다.
* G1 (CI, 합성) 은 G2 가 아니다. G1a 는 `raw_cloud` section 위의 산술 복원이고, G1c 는 stand-in trainer·대체
  renderer 라 ΔV 를 복원 증거로 단언하지 않는다 (§10).
* 비밀값 (registry token, `RUNPOD_API_KEY`, rclone 비밀번호) 은 어디에도 기록하지 않는다. 기록에는 변수 이름만 쓴다
  ([GATES.md](GATES.md)).

**순서** (시작 조건과 데이터 조건이 성립한 뒤).
1. range·intent·datum 선언을 정한다 (이 문서 §3 의 1).
2. calibration pair 와 claim pair 의 epoch 를 빌드·학습·절단한다 (이 문서 §2, §4).
3. calibration pair 로 frame gate 값을 freeze 한다 (이 문서 §5).
4. claim pair 의 spec 과 threshold 파일을 확정하고 digest 를 등록한다 (이 문서 §3).
5. claim pair 를 평가하고 record 를 다시 도출한다 (이 문서 §6).
6. 사람 타당성 기록을 남긴다 (이 문서 §7, §8).
7. PO 가 §11 의 G2 조건을 보고 수용 여부를 정한다.

## 1. 시작 조건

G2 는 아래 둘이 모두 성립하기 전에는 시작하지 않는다 (§11 "G2 의 전제"). 둘 다 이 계약의 구현 밖이다.

**(i) 유의성 규칙의 계약 개정과 구현.**
* 필요한 것: §13 #2 의 PO 결정 (규칙의 형태), 그 결정에 따른 계약 개정, `ChangeThresholds.significance` 의 구현.
* 지금: `significance` 가 null 이 아니면 threshold 파일을 읽는 단계에서 `thresholds_file` (U, exit 2) 로 거부한다
  (§4.2, §7). 제품 경로가 판정에 넘기는 유의성 verdict 는 늘 `frozen=False` 다 (`significance_gate_verdict()`,
  §5.6). 그래서 `significance_gate` 는 늘 undecidable 이고 모든 pair 는 `geometry_diagnostic` 이다 (AD-1).
* 이 조건 전에는 유의성 gate 를 freeze 할 수 없고, 이 문서 §5 의 유의성 부분도 구체적으로 쓸 수 없다.

**(ii) e2e image-pin 의 실행 확인.**
* 코드: `E2EConfig.runner_config` 가 commit `c305629` 로 들어왔다 (§5.8 갱신). e2e TRAIN 은 그 runner config 의
  image 로 학습할 수 있다. docker 경로의 image 는 runner 가 검사한다 (`require_pinned_image`: tag·형식 오류·0
  placeholder digest 를 거부한다).
* 실행: digest 고정 image 를 빌드·고정한 기록이 없다. 저장소의 `configs/runner/local.yaml`·`runpod.yaml` 의 digest
  는 0 placeholder 다. 이 경로로 실제 GPU 학습을 한 기록도 없다.
* 그래서 (ii) 는 코드로는 풀렸지만 실행으로 확인되지 않았다. 확인되려면 digest 고정 image 로 e2e TRAIN 이 실제 GPU
  학습을 끝낸 기록이 있어야 한다 (§5.8 갱신의 "상태").

## 2. 데이터 조건

* 지금 PO 가 가진 실데이터는 Matterport Pro3 로 한 번 측량한 `cloud_0.e57` 하나다. epoch 하나이므로 pair 를 만들 수
  없다.
* G2 에 필요한 데이터는 아래 둘이다. 둘 다 시작 조건이다. 계획이나 약속이 아니다.
  * **claim pair.** 같은 갱도 구간을 다시 TLS 로 측량한 두 epoch.
  * **calibration pair.** claim pair 와 다른 epoch 쌍. frame gate 값은 여기서 freeze 한다 (AD-9, §5.6). 그 epoch 는
    claim 에 쓰지 않는다 (이 문서 §5 "calibration 제외").
* 각 epoch 가 갖춰야 할 것. 계약이 정한 조건을 모은 것이다.
  * TLS 빌더 dataset: `source: tls`, `scale.basis: tls_pose`, registration 없음, 회전 없는 `T_tls_from_local`
    (§5.2). image·video·360 epoch 와 chunk epoch 는 non-goal 이다 (§1).
  * `capture_epoch` 에 `id` 와 `date` 가 있다. `date` 는 ISO 8601 date 또는 datetime 이고 A 가 B 보다 엄격히 이르다
    (§5.1-6). 같은 날 두 번 측량하면 datetime 으로 적는다 (§13 #5).
  * 두 epoch 의 빌드에 같은 `TLS_GLOBAL` 공급 centerline 파일 **하나**를 준다. 한 epoch 의 dataset `centerline.csv`
    를 다른 epoch 의 입력으로 쓰지 않는다 (§5.3).
  * holdout 이 change·stability range 의 모든 station s 의 slab [s − t/2, s + t/2] 를 덮는다 (§5.4-2). 그래서 range
    는 빌드 전에 정한다 (이 문서 §3). 덮지 못하면 덮는 holdout 으로 epoch 를 다시 빌드한다 (§5.4 remedy).
  * datum support 구간은 holdout·change·stability 와 서로소이고, 두 epoch 모두 그 구간에 init 점이 있다 (§5.2,
    §5.4-4).
  * 두 epoch 의 raw digest (`provenance.source_assets`) 는 서로소다. 이름 붙은 공유 입력 둘 (공급 centerline 파일,
    camera convention) 만 예외다 (§5.1-4).
* raw digest 서로소는 필요조건일 뿐이다. 같은 survey 를 다시 export·저장한 E57 은 막지 못한다 (AD-3). 두 epoch 가
  서로 다른 측량이라는 확인은 사람이 하고, 그 근거를 이 문서 §7 양식에 적는다.

build config 의 해당 부분 (값은 자리표시다. schema 는 바꾸지 않는다):

```yaml
capture_epoch: { id: <epoch id>, date: "<YYYY-MM-DD 또는 ISO datetime>" }
centerline: { file: <두 epoch 가 공유하는 TLS_GLOBAL 축 파일>, frame: TLS_GLOBAL }
geometry_holdout: { ranges_m: [[<lo>, <hi>]] }   # change·stability range 의 slab 을 덮는다
```

## 3. 사전 등록 (spec digest 를 결과 전에 남긴다)

spec 은 `ChangePairSpec` (§4.1) 형식의 YAML 또는 JSON 파일 하나다. record 는 spec 파일 바이트의 sha256 을
`spec_sha256` 으로, threshold 파일 바이트의 sha256 을 `thresholds_sha256` 으로 담는다 (§4.1). 코드는 등록 시점을
증명할 수 없다 (`declared_at` 은 정보다, §4.1·§13 #6). 그래서 시점은 아래 절차의 기록이 보인다.

**spec 에 적는 것 (§4.1 의 필드 그대로).**

| 필드 | 적는 것 | 계약 |
|---|---|---|
| `spec_id`, `declared_at` | 이름, 선언 시각 (정보) | §4.1 |
| `epoch_a`, `epoch_b` | `dataset_dir`, `expected_dataset_id`, `expected_epoch_id`, `sections` (surface `SectionRecord`), 선택 `reference_sections` (`raw_cloud`, 진단 전용), `e2e_report` | §4.1, §4.4 |
| `change_ranges` | `range_id` (유일), `range_m` (공통 격자 station), `intent`, `expected_direction` | §4.1, §5.3, §5.4-3 |
| `stability_ranges_m` | 안정 구간. 비어 있으면 claim 거부 | §5.6 |
| `datum_support_ranges_m` | datum support 구간. 비어 있으면 `frame_gate` refused | §5.2 |
| `datum_declaration` | `statement`, `reference`. 선언일 뿐 증거가 아니다 | §5.2 |
| `thresholds` | 이 문서 §5 에서 freeze 한 threshold 파일 경로 | §4.2 |

* 상대 경로는 spec 파일 디렉터리 기준이다 (§4.1).
* `intent`·`expected_direction` 은 보고 전용이다 (§13 #7). 이 문서 §7 의 사람 검토가 결과를 이것과 견준다.
* range 경계는 공통 격자 station 이다. change range 와 stability range, change range 끼리는 station 을 공유하지
  않는다 (맞닿음 포함, §5.3·§5.4-3). support 는 holdout·change·stability 와 겹치지 않는다 (§5.4-4).

**절차.**
1. range (`change_ranges`·`stability_ranges_m`·`datum_support_ranges_m`), `intent`·`expected_direction`, datum 선언은
   epoch 를 빌드하기 전에 정한다. holdout 이 range 를 덮어야 하기 때문이다 (이 문서 §2).
2. 두 epoch 의 빌드·학습·절단이 끝나면 spec 파일과 threshold 파일 (이 문서 §5) 을 확정한다. 경로도 spec 바이트 안에
   있으므로, 그 뒤에는 두 파일의 바이트도 위치도 바꾸지 않는다.
3. 두 파일의 sha256 을 계산한다. 예: `sha256sum <spec> <thresholds>`. PowerShell 은
   `Get-FileHash -Algorithm SHA256 <file>` 이고 대문자 hex 로 출력한다.
4. `minegs eval change-pair` 를 처음 실행하기 **전에** 두 digest 를 PR 기록에 남긴다 (이 문서 §8). commit 시각이
   등록 시각의 기록이다. 어디에·누가 남기는지는 §13 #6 의 PO 결정 항목이다.
5. 평가한다 (이 문서 §6). record 의 `spec_sha256`·`thresholds_sha256` 이 등록한 digest 와 값으로 같은지 사람이
   본다 (대소문자는 표기다).
6. 다르거나, 결과를 본 뒤 spec 을 고쳤다면 그 실행은 사전 등록된 실행이 아니다. 기록에 그렇게 적는다.

**코드가 확인하지 않는 것 (그래서 사람이 본다).**
* `check_change_record` 는 spec·threshold 파일을 다시 열지 않고 두 digest 를 재도출하지 않는다 (§4.1, §4.3).
* record 에 저장된 spec·thresholds 의 내용은 파일과 대조되지 않는다. 그 내용과 그에 따르는 줄, `provenance.config_hash`
  를 함께 다시 계산한 record 는 받아들여진다 (§12.4 B-P4, §12.6). 그래서 등록한 spec 의 선언 (range·intent·direction·
  support·declaration·thresholds 경로) 과 record 의 `spec` 이 같은지 사람이 본다. record 의 `spec` 은 경로를 절대
  경로로 푼 것이다 (§4.1).
* spec·threshold 파일은 파싱할 때와 digest 를 낼 때 두 번 읽힌다 (`load_spec_file`, §12.6). 평가 중에 두 파일을
  바꾸지 않는다.

## 4. digest 고정 image 와 실제 실행 (§5.8)

두 epoch 의 run 은 같은 digest 고정 image 로, e2e TRAIN 을 거쳐, 실제 GPU 와 실제 renderer 로 만든다.

1. **image.** 한 번 빌드해 push 하고 digest 로 고정한다. 빌드는 [PHASE6_ACCEPTANCE.md](PHASE6_ACCEPTANCE.md) §0 의
   1 번과 같다. `MINEGS_GIT_SHA` 없이 빌드한 image 는 code 가 `unknown` 이라 `method_identity` 가 거부한다 (§5.8).
2. **runner config.** `configs/runner/local.yaml` 형식의 파일에 `image: <registry>/minegs:gpu@sha256:<digest>` 를
   적는다. 두 epoch 가 같은 image 와 같은 runner 를 쓴다. runner 가 다르면 `method_identity` 가 거부한다
   (Local↔RunPod NOT VALIDATED, §5.8).
3. **e2e.** e2e config 의 `runner_config` 에 그 파일 경로를 적는다 (e2e config 파일 기준 상대 경로). 파일의
   `runner`·`native` 가 e2e config 의 값과 다르면 `ContractError` 다 (§5.8 갱신). 실행은
   [PHASE2_E57_G2.md](PHASE2_E57_G2.md) 를 따른다. renderer 를 바꿔 끼우지 않는다. 바꿔 끼운 실행의 report 는
   `real_renderer_execution` 이 false 다 (§5.8).
4. **section record.** 두 epoch 의 surface 를 같은 격자로 자른다:
   `minegs eval sections <surface dir> <dataset dir> --interval-m <Δs> --thickness-m <t> --angle-bins <n> --out <file>`.
   `interval_m`·`thickness_m`·`angle_bins` 는 두 epoch 에서 정확히 같다 (§5.3). claim 경로는 `thickness_m` ≤
   `interval_m` 을 요구한다 (`check_claim_evidence`, §5.3).
5. **spec 의 `e2e_report`.** 각 epoch 의 e2e report (`phase2_report.json`) 를 적는다. 내용으로 결속한다:
   `training.run_id`·`dataset.dataset_hash`·`reconstruction.surface_id` 가 셋 다 non-null 이고 그 epoch 의 값과
   같아야 한다 (§4.4, `e2e_report_binding`). report 가 없으면 `real_renderer_execution` 은 false 다.

**record 에서 확인할 것.**
* `epoch_a.compute`·`epoch_b.compute` 가 둘 다 non-null 이다 (surface 로 run 에 닿았다, §5.4-6).
* 두 `compute.docker_digest` 가 non-null 이고 같다. `compute.git_commit` 은 `unknown`·`-dirty` 가 아니다.
* `epoch_x.execution.real_gpu_training`·`real_renderer_execution` 이 네 값 모두 true 다.
* `execution.real_execution` true, `method_identity_equal` true, `runner_equal` true, `method_differences` 빈 목록.
  check `method_identity`·`real_execution` 이 pass 다.
* chunk 에 묶인 run 은 `NotYetImplementedError` (exit 4) 다. chunk epoch 는 non-goal 이다 (§5.7).
* RunPod 실행은 과금이 있다. PO 의 별도 승인 없이 하지 않는다 ([GATES.md](GATES.md)).

## 5. calibration pair 와 freeze 절차

값은 claim pair 가 아닌 calibration pair 에서 PO 가 freeze 한다 (AD-9, §5.6, §13 #1). 코드는 threshold 파일이 PO
freeze 에서 왔는지 검증할 수 없다. `GateVerdict.frozen=True` 는 "값이 있는 threshold 가 주어졌다" 는 뜻일 뿐이다
(§4.2, §4.3). record 의 `maturity` 도 "SUPPLIED <thresholds_id> (freeze not verifiable by code)" 로 적는다. freeze
사실은 `decision_ref` 가 가리키는 ARCHITECTURE §14 기록과 이 절차의 기록이 보인다 (§4.2).

**frame gate.**
1. 통계 이름 (`datum_max_p90_m`·`datum_max_rmse_m`·`datum_min_points_per_epoch`) 과 판정식 (§4.2) 은 제안이다. PO 가
   확정한다 (§13 #1).
2. calibration pair 를 claim pair 와 같은 방법 (이 문서 §2·§4) 으로 빌드·학습·절단하고, threshold 없이
   `--diagnostic` 으로 평가한다. `frame_gate` 는 undecidable ("no frozen frame thresholds") 이다.
3. 그 record 의 `datum_check` 를 PO 가 읽는다: `support_ranges_m`, `n_support_points_a`·`n_support_points_b`,
   `b_to_a`·`a_to_b` 의 `n`·`median_m`·`p90_m`·`p95_m`·`max_m`·`rmse_m`, `self_spacing_median_m_a`·`_b`,
   `sampling`, `unobservable`.
4. PO 가 값을 정한다. 값을 정하는 방법과 여유는 이 문서가 정하지 않는다 (§13 #1). claim pair 의 결과를 보고 값을
   정하거나 고치지 않는다.
5. threshold 파일 (`ChangeThresholds`, §4.2) 을 쓴다. 저장소 밖에 둔다 (§4.2, §6). claim spec 의 `thresholds` 가
   이 파일을 가리킨다.
   * `thresholds_id`, `frozen_at`.
   * `frame_gate`: 세 이름 모두. `{}`·일부·오타는 `thresholds_file` (U) 로 거부된다. 값은 유한한 양수이고 점 수는
     정수다 (§4.2, §12.2 C1).
   * `significance`: null. (i) 의 계약 개정 전에는 null 이 아니면 거부된다.
   * `calibration.change_ids`: calibration pair record 의 `change_id`.
   * `calibration.raw_asset_sha256`: calibration epoch 의 `epoch_x.raw_asset_sha256` (record 에서 그대로 옮긴다).
   * `calibration.dataset_hashes`: calibration epoch 의 `epoch_x.dataset_hash`.
   * `decision_ref`: 아래 6 의 ARCHITECTURE §14 항목.
6. 이 freeze 는 §13 #1 의 결정이므로 계약 개정과 ARCHITECTURE §14 기록으로 남긴다 (§13 머리말). 같은 PR 기록에
   threshold 파일의 경로와 sha256, calibration pair record 의 경로와 sha256 을 남긴다 (이 문서 §8). threshold 파일
   자체는 저장소에 두지 않는다.

**calibration 제외 (claim 쪽 확인).**
* claim epoch 의 raw digest 가 `calibration.raw_asset_sha256` 에 하나라도 있거나 `dataset_hash` 가
  `calibration.dataset_hashes` 에 있으면 `calibration_excluded` 가 refused (P) 다 (§4.2, §5.6). digest 는 값으로
  대조한다. 대소문자와 앞뒤 공백은 표기다 (§12.4 A1).
* digest 의 형식 (64 자 hex) 은 검사하지 않는다 (§12.6). 그래서 digest 는 손으로 치지 않고 record 에서 옮긴다.
* 주 키는 raw digest 다. calibration epoch 를 다른 config·commit 으로 다시 빌드해도 E57 digest 는 그대로이므로 claim
  데이터로 되돌릴 수 없다 (§4.2, §5.6).
* claim record 에서 `calibration_excluded` 가 pass 인지 본다. `calibration.change_ids` 는 어떤 판정도 읽지 않는다.

**유의성 gate.**
* (i) 전에는 이 부분을 구체적으로 쓸 수 없다. 규칙의 형태 (전파 모델, 상관 처리, 결정 규칙과 k, 최소 안정 station
  수·길이, 여러 range 의 `family_size`, 비검출을 결과로 볼지 거부로 볼지) 는 §13 #2 의 PO 결정이고 계약 개정이
  필요하다 (§5.6).
* 이 문서는 규칙의 형태도, 이름도, 값도 적지 않는다. 계약이 개정되면 그 개정이 이 절을 고친다.
* 정해진 것은 값의 출처뿐이다. 값은 claim 데이터가 아닌 pilot/calibration pair 에서 freeze 하고 ARCHITECTURE §14 에
  기록한다 (§5.6).
* 테스트 코드의 threshold (`TEST_FRAME_GATE`, `G1B_FRAME_GATE`) 는 PO freeze 도 제안도 아니다 (§12.2 C2·C3). 옮겨
  쓰지 않는다.

## 6. 평가와 record 확인

```bash
minegs eval change-pair <spec> --out <DIR> --diagnostic        # → <DIR>/change_pair.json (write-once)
python -c "from minegs.eval.change.pair import ChangePairRecord, check_change_record; \
check_change_record(ChangePairRecord.load('<DIR>/change_pair.json')); print('re-derived')"
```

* `<DIR>/change_pair.json` 은 write-once 다. 같은 `<DIR>` 로 다시 실행하면 `output_write_once` (exit 2) 로 거부된다.
  다시 평가하려면 새 `<DIR>` 을 쓴다 (계약 §6).
* 등록한 spec 으로 새 `<DIR2>` 에 다시 평가하고 (`minegs eval change-pair <spec> --out <DIR2> --diagnostic`), 두 record
  의 spec (`spec`·`spec_sha256`·`thresholds`·`thresholds_sha256`)·판정 (`judgement`·`claim`·`significance`)·측정값
  (`stations`·`change_ranges`·`stability`·`datum_check`·`diagnostics`) 이 같은지 비교한다. 어긋나면 사전 등록된
  실행이 아니다 (PO 결정 2026-12-13. 필드 목록은 구현의 해석, PO 확인, 계약 §12.2 "C4 이후"). 목록 밖의 필드
  (`change_id`, `provenance` 등) 는 비교하지 않는다. 같은 기계·같은 commit 의 두 평가는 `change_id` 와
  `provenance.created_at` 만 다르다.
* `--diagnostic` 없이 실행하면 Phase 7 에서는 record 없이 거부된다. 다른 거부가 하나도 없어도 `significance_gate`
  (P) 가 늘 undecidable 이라 exit 3 이다 (계약 §6, §5.6).
* `check_change_record` 는 library 함수다 (§13 #12). record 가 적은 절대 경로의 artifact 를 다시 열어 판정과 측정값을
  다시 도출한다 (§4.3). 어긋나면 `ContractError` 다. 그 범위 밖의 것은 이 문서 §3 의 "코드가 확인하지 않는 것" 과
  §12.6 에 있다.
* record 에서 본다: `claim` (Phase 7 에서는 늘 `geometry_diagnostic`), `maturity`, `judgement.checks` 의 23 개
  status, `judgement.refusals`, `notes`, `spec_sha256`·`thresholds_sha256` (이 문서 §3 의 5).

## 7. 사람 타당성 기록 양식

양식이다. 결과가 아니다. minegs 는 이 양식을 쓰거나 읽지 않는다. 값은 record 의 필드 이름 (§4.3) 으로 인용하고, record
의 경로와 sha256 을 함께 적는다. 양식에 G2 판정 칸은 없다.

**7.1 실행 머리 (pair 하나에 하나).**

| 항목 | 값 |
|---|---|
| 날짜 | `<YYYY-MM-DD>` |
| reviewer 역할 | `<역할>` (이름이 아니라 역할) |
| commit (`git rev-parse HEAD`) | `<sha>` |
| image digest | `<sha256:…>` |
| spec 경로 + sha256 | `<path>`, `<sha256>` |
| 사전 등록 기록 (이 문서 §3) | `<PR 링크>`; 등록 digest 와 record `spec_sha256`·`thresholds_sha256` 이 같은가: `<예 / 아니오>` |
| threshold 경로 + sha256 | `<path>`, `<sha256>`; `thresholds_id` `<id>`; `decision_ref` `<ARCHITECTURE §14 항목>` |
| calibration pair record 경로 + sha256 | `<path>`, `<sha256>` |
| record 경로 + sha256 | `<DIR>/change_pair.json`, `<sha256>`; `change_id` `<id>` |
| `check_change_record` | `<받음 / 거부: 메시지>` |
| `claim`, `maturity` | record 값 그대로 |

**7.2 epoch.**

| 항목 | epoch a | epoch b |
|---|---|---|
| `capture_epoch.id`, `capture_epoch.date` | | |
| `dataset_id`, `dataset_hash` | | |
| 측량 (장비, 날짜, 담당 역할) | | |
| 서로 다른 측량이라는 근거 (raw digest 서로소는 필요조건뿐, AD-3) | | |
| `compute.docker_digest`, `compute.runner` | | |
| `execution.real_gpu_training`, `execution.real_renderer_execution` | | |

**7.3 change range (range 마다 하나).**

| 항목 | 값 |
|---|---|
| `range_id`, `range_m` | |
| `intent`, `expected_direction` (사전 등록 값) | |
| `delta_volume_m3` (B − A), `volume_a_m3`, `volume_b_m3` | |
| `observed_sign`, `sign_consistent` | |
| `coverage_a`·`coverage_b` 의 `missing_intervals_m` (비어 있으면 완전), check `coverage_complete` | |
| `missing_intervals_m`, `a_only_intervals_m`, `b_only_intervals_m` | |
| `interpolated_bin_fraction_a`, `interpolated_bin_fraction_b` | |
| 사람 판단: ΔV 의 크기와 부호가 선언한 intent 와 현장 사실에 비추어 타당한가 | `<타당 / 타당하지 않음 / 판단 불가>` |
| 근거 (현장 기록, 작업 일지, 사진 경로 등) | |

**7.4 안정 구간 (`stability`).** 유의성 규칙이 정해지기 전에는 이 값으로 판정하지 않는다 (§5.6).

| 항목 | 값 |
|---|---|
| `ranges_m`, coverage (`coverage_a`·`coverage_b`) | |
| `n_stations`, `mean_m2`, `std_m2` (ddof=1), `max_abs_m2` | |
| `delta_volume_m3_per_range`, `delta_volume_per_m_m2` | |
| check `stability_declared`, `significance_gate` 의 status | |
| 사람 메모 | |

**7.5 datum check (`datum_check`).** 이 check 는 datum identity 자체를 보이지 않는다. 축 방향 평행이동과 축 회전은
관측할 수 없다 (`unobservable`, §5.2).

| 항목 | 값 |
|---|---|
| `support_ranges_m`, `n_support_points_a`, `n_support_points_b` | |
| `b_to_a` 의 `p90_m`·`rmse_m`, `a_to_b` 의 `p90_m`·`rmse_m` | |
| `gate` (`frozen`, `passed`, `reasons`), check `frame_gate` 의 status | |
| `datum_declaration` (선언, 증거 아님) | |
| 사람 메모 | |

**7.6 목록과 메모.**
* `judgement.refusals` 전부 (붙여 넣는다).
* `notes` 전부.
* 이상 소견.
* 재구성 (GS surface) 경로의 known-change 복원 기록의 위치 (§11 G2 조건의 마지막 항목, 이 문서 §8): `<경로·PR>`.

## 8. 기록 위치와 G2 조건 대조

* 기록은 PR 또는 ROADMAP 에 남긴다. 한 실행마다 [GATES.md](GATES.md) §9 의 기록 표 한 줄과 이 문서 §7 의
  양식을 붙인다. 사전 등록 digest (이 문서 §3) 와 freeze 기록 (이 문서 §5) 은 평가 전의 별도 PR 기록이다.
* GATES.md §9 줄의 "결과" 는 그 실행의 결과다 (예: `blocked`, 또는 record 의 claim). G2 의 status 가 아니다.
  G2 의 status 는 PO 의 수용만 바꾼다 (이 문서 머리말). 그 줄의 "reviewer" 도 이름이 아니라 역할로 적는다 (이
  문서 §7).
* 아래 표는 §11 의 G2 조건과 이 runbook 의 절을 잇는다. "지금" 칸은 이 문서를 쓴 시점의 사실이다.

| §11 의 G2 조건 | 이 runbook | 지금 |
|---|---|---|
| 실제 반복 TLS 측량 쌍 | §2 | 데이터 없음 (epoch 하나) |
| spec 을 결과 전에 등록 | §3 | 절차만 있음 |
| frame gate 와 유의성 규칙이 claim 이 아닌 calibration pair 에서 frozen | §5 | frame gate 값 없음 (§13 #1). 유의성 규칙 없음 ((i)) |
| 그 위에서 안정 구간이 gate 를 통과 | §6, §7.4, §7.5 | 이 계약 아래에서는 성립할 수 없다 (`significance_gate` 는 늘 undecidable, AD-1) |
| 변화 구간 ΔV 의 사람 타당성 기록 | §7 | 양식만 있음 |
| 두 epoch 모두 digest 고정 image 로 실제 GPU·renderer 실행 | §4 | (ii) 가 실행으로 확인되지 않음 |
| 합성 또는 실제 known-change 의 재구성 경로 복원 기록 | 아래 | 기록 없음 |

* 재구성 경로 복원은 실제 GPU 학습이 필요하다 (§10). G1 은 `raw_cloud` 산술 복원뿐이고, G1c 는 ΔV 를 단언하지
  않는다. 복원을 무엇으로 판단할지 (허용치) 는 계약이 정하지 않는다. 이 문서도 정하지 않는다.

## 9. 성숙도

출처: [PHASE7_CONTRACT.md](PHASE7_CONTRACT.md) §12.6 의 C4 시점 블록이다 (§11 의 블록은 C0 시점 기록이다).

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
