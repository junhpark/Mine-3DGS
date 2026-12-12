# 실데이터 gate 준비 — 공통 선행 조건과 runbook 색인

이 문서는 아직 통과하지 않은 **실데이터·GPU gate** 를 실행하기 전에 저장소 쪽에서 갖춰야 할 것과, 각 gate 의
runbook 을 한 곳에 모은다. gate 를 **실행한 기록이 아니다.** 어느 gate 도 이 문서로 통과하지 않는다.

* 용어는 ROADMAP §0 을 따른다: implemented ≠ validated. gate 결과는 사람이 PR 로 남기는 기록으로만 status 를
  바꾼다 (§9).
* **비용.** 실제 RunPod pod 를 만들어 과금되는 실행은 Product Owner 의 별도 명시적 승인 없이는 하지 않는다.
  pytest·CI 는 과금 호출을 하지 않는다 (`runpod_live` marker + `MINEGS_RUNPOD_LIVE=1` 이중 opt-in).
* **비밀값.** `RUNPOD_API_KEY`·rclone 비밀번호·S3 secret·registry token·SSH key 는 어디에도 기록하지 않는다.
  기록에는 변수 **이름**만 쓴다. `minegs gate preflight` 도 존재 여부만 보고한다.

## 0. 먼저: `minegs gate preflight`

```bash
minegs gate preflight                          # 모든 gate
minegs gate preflight -g 0d -g 1 --config configs/runner/local.yaml --out preflight.json
minegs gate preflight -g 2 --config configs/runner/local.yaml --work-dir /data/g2 --min-free-gb <N>
minegs gate preflight -g 6 --config configs/runner/runpod.yaml
```

이 명령은 **보기만 한다**: image pull·container 실행·provider 호출·파일 쓰기 (`--out` 제외) 를 하지 않는다.
실행하는 것은 timeout 이 있는 로컬 probe 뿐이다: `nvidia-smi -L`, `nvidia-smi --query-gpu=index,compute_cap`,
`colmap` banner, `rclone listremotes` (로컬 rclone 설정만 읽고 remote 에 접속하지 않는다). torch 는 CUDA 를 묻기
위해 import 한다. docker·ffmpeg 는 PATH 만 본다.
gate 마다 이 머신에서 갖춰진 것 (`ok`)·없는 것 (`missing`, remedy 와 함께)·판정할 수 없는 것 (`unknown`)·참고
(`info`) 를 출력하고, 하나라도 `missing`/`unknown` 이면 exit 2 다. **`ready` 는 "실행할 준비가 됐다" 는 뜻이지
gate 를 통과했다는 뜻이 아니다.**

* 학습 경로는 `--config` 의 runner config 가 정한다: `runner: runpod` 면 RunPod 요건 (SDK·`RUNPOD_API_KEY`·
  고정 이미지·volume·`sync.remote`, runner 가 과금 전에 거부하는 항목 전부), `native: true` (또는 `--native`) 면
  host 의 torch·gsplat 1.5.3·`MINEGS_GSPLAT_TRAINER`, 그 밖에는 로컬 docker (docker·고정 이미지·GPU 1 장·
  architecture) 를 본다. `--config` 없이 docker 경로를 보면 `image:pinned` 가 `missing` 이다.
* 0D.2 는 로컬 docker 기준선이다: native 나 RunPod config 로는 `ready` 가 되지 않는다 (§5).
* 디스크: 얼마가 충분한지는 survey 가 정하므로 숫자는 운영자가 `--min-free-gb` 로 준다 (이 명령은 추정하지
  않는다). 디스크가 요건인 gate 2 는 숫자가 없으면 `unknown` 이다.
* `sync.remote` 는 존재하는 mount 디렉터리면 경로 전체를, rclone remote 면 검증을 통과한 뒤 앞부분 (`name:`)
  만 보여 준다. 그 밖의 값 (없는 mount 경로, 연결 문자열 remote `:s3,…secret_access_key=…:` 등) 은 출력하지
  않고 `missing` 으로 보고한다. runner config 의 schema 오류·YAML 오류 메시지에도 입력값을 싣지 않는다.
* runner config 의 `runner` 가 `local`·`runpod` 가 아니면 어느 학습 gate 도 `ready` 가 되지 않는다.
* gate 6 은 pod 쪽 요건과 이 머신의 docker·GPU 만 본다. 로컬 짝 run 의 장치·architecture 는
  `-g 0d --config configs/runner/local.yaml` 로 따로 확인한다.
* 텍스트 인코딩은 로케일과 무관하다. minegs 가 쓰는 텍스트 artifact (JSON·YAML·CSV·COLMAP txt) 는 전부
  BOM 없는 UTF-8 이고, 사람이 쓰는 입력 (build config·mapping·centerline·target CSV) 은 BOM 이 붙어 있어도
  (PowerShell 5.1 `Out-File -Encoding utf8`, Excel "CSV UTF-8") UTF-8 로 읽는다. 한국어 Windows (cp949) 에서
  `PYTHONUTF8` 를 설정할 필요가 없다. 출력을 파일·파이프로 돌리면 cp949 에 없는 문자 (`—`, `≈`, `✓`, `µ`)
  만 `\uXXXX` 로 적힌다. cp949 로 저장된 입력 (Excel 기본 "CSV (쉼표로 분리)") 에 한글이 있으면 읽지 않고
  거부하니 "CSV UTF-8" 로 다시 저장한다.

## 1. GPU 이미지: build · push · digest 고정 (공통 차단 1)

GPU 이미지는 아직 한 번도 빌드·고정된 적이 없다. 두 runner config 의 `image:` 는 0 으로 채운 placeholder
digest 다 (`configs/runner/local.yaml`, `configs/runner/runpod.yaml`).

```bash
docker build -f docker/Dockerfile.gpu --build-arg MINEGS_GIT_SHA="$(git rev-parse HEAD)" \
  -t <registry>/minegs:gpu .
docker push <registry>/minegs:gpu             # 출력된 sha256 digest 를 적는다
```

두 config 의 `image:` 를 **같은** `<registry>/minegs:gpu@sha256:<digest>` 로 바꾼다.

* placeholder digest (`sha256:000…0`) 와 tag 만 있는 참조는 docker 경로·RunPod 경로 모두 **학습 전에 거부**된다
  (`require_pinned_image`, exit 2).
* `MINEGS_GIT_SHA` 없이 빌드한 이미지는 code 가 `unknown` 이라 Local↔RunPod 재현성 쌍이 되지 않는다.
* CI 는 Dockerfile 을 lint 만 하고 빌드하지 않는다.

## 2. gsplat 1.5.3 (공통 차단 2)

depth render (Phase 1B) 와 승격 판정은 run 에 기록된 `backend.version` 을 고정값 `1.5.3` 과 비교한다.

* **docker 경로**: run.json 의 `backend.version` 은 container 안 probe 가 보고한 gsplat 버전이다. 출처는
  `runtime` 에 있다 (`source: "container"`, `gsplat`). `backend` 의 key 는 pod 의 기록과 같은 `{name, version}`
  이어야 Local↔RunPod 쌍의 fingerprint 가 맞으므로 key 를 더하지 않는다. container 가 gsplat 을 보고하지 않거나
  고정값과 다르면 학습 전에 거부한다.
* **native 경로와 depth render**: host 에 gsplat 이 정확히 1.5.3 이어야 한다. `pip install -e ".[train]"` 은
  `gsplat==1.5.3` 을 요구한다 (CUDA 빌드 torch 를 먼저 설치한다).

## 3. depth render 는 로컬 CUDA 에서 (공통 차단 3)

RunPod 는 **학습만** 대신한다. `minegs eval render-depth` 와 그 뒤 단계는 이 머신의 CUDA·torch·gsplat 1.5.3 이
필요하다 (원격 render 경로는 없다).

## 4. e2e 학습 stage 의 이미지 (공통 차단 4)

`minegs e2e run` 의 config 에 `runner_config: configs/runner/local.yaml` 을 주면 TRAIN stage 가 그 runner config
(고정된 이미지 포함) 로 학습한다. 경로는 config 파일 기준으로 해석된다. TRAIN fingerprint 에는 계산과 장비를
정하는 항목만 들어간다 (`runner`·`native`·`image`·`gpus`·`gpu_types`·`gpu_count`, `e2e/stages.py`
`TRAIN_IDENTITY_FIELDS`): digest 를 다시 고정하면 다른 run 이고, poll 간격·volume·`sync.remote` 를 바꿔도 끝난
학습은 stale 이 되지 않는다. RunPod runner config 면 config 의 `poll_interval_s` 로 상태를 묻는다 (`train run`
과 같다; 과금). 주지 않으면 이전처럼 `RunnerConfig(runner, native)` 기본값이다 (docker 경로는 이미지가 없어
거부된다).

## 5. native 학습: `MINEGS_GSPLAT_TRAINER` (공통 차단 5)

`native: true` 는 upstream `simple_trainer.py` 를 host 에서 실행한다. 경로는 환경 변수
`MINEGS_GSPLAT_TRAINER` 또는 `/opt/gsplat/examples/simple_trainer.py` 다. 둘 다 없으면 학습 전에 거부된다.
native run 은 image digest 를 기록하지 않으므로 digest 를 요구하는 비교 (0D.2 1 번 항목, Local↔RunPod 쌍) 에는
쓸 수 없다.

## 6. GPU architecture · CUDA (공통 차단 6)

이미지는 compute capability 7.5/8.0/8.6/8.9/9.0 용으로 빌드된다 (`docker/Dockerfile.gpu`). docker 경로는 container
probe 가 보고한 capability 가 그 목록에 없거나, probe 가 capability 를 보고하지 않으면 학습 전에 거부한다 (pod
쪽 검사와 같다: 판정할 수 없는 것은 통과가 아니다). preflight 는 학습할 device 의 capability 를
`nvidia-smi --query-gpu=index,compute_cap` 로 묻고, driver 가 답하지 못하면 `unknown` 이다. RunPod config 의
`allowed_cuda_versions: null` 은 RunPod 가 어느 host CUDA 버전에든 pod 를 둘 수 있다는 뜻이다. 이미지는 CUDA
12.4 이다 — 그 영향은 관찰되지 않았고 (NOT VERIFIED), live acceptance 전에 PO 가 값을 정할 수 있다.

## 7. gate 표

순서는 의존 관계다: 앞 gate 의 산출물이 뒤 gate 의 입력이다. "합격 기준 미정" 칸의 숫자는 **PO 가 pilot
데이터로 정해 freeze** 해야 하고, 그 전에는 실행해도 PASS 가 될 수 없다 (이 저장소는 그 값을 정하지 않는다).
"—" 인 gate 는 지금 규칙만으로 판정한다.

| gate | preflight | 필요한 것 (데이터·사람) | GPU / 비용 | runbook | 합격 기준 미정 |
|---|---|---|---|---|---|
| 0B real E57 | `0b` | 실제 E57, 사람의 scan 수·pose·배치·이미지·SOURCE frame 확인 | 불필요 / 없음 | ROADMAP §Phase 0B (명령 3 개) | — |
| 0C G2 (DEFERRED, PO) | `0c` | 0B 를 거친 E57, RGB scan, 떨어진 station ≥ 3, SOURCE→TLS_GLOBAL 선언, 사람의 overlay·viewer 검토 | 불필요 / 없음 | ROADMAP §Phase 0C, `docs/PHASE2_E57_G2.md` §5 `--through dataset`, `minegs viz view DS --golden-gate GG` | — |
| 0D.2 GPU baseline | `0d` | 작은 dataset (합성 허용), 2·10 번 항목은 사람 판단 | CUDA 1 장, docker, §1 / 로컬 없음 | ROADMAP §Phase 0D (10 항목), `docs/PHASE6_ACCEPTANCE.md` §0.1·§1 | — |
| 1 G2 | `1` | 성공한 GPU run (pinhole, pose_opt·antialiased 없음), 실제 TLS holdout, 사람 리뷰 | CUDA + host gsplat 1.5.3 / 로컬 없음 | `docs/PHASE2_E57_G2.md` (DEPTH stage 가 renderer 첫 실행) | — (현재 규칙: 선언 holdout 의 완전 coverage, ROADMAP §Phase 1. 최소 coverage·최대 section 간격은 완화할 때의 미결 값이고 PASS 를 막지 않는다, PHASE7 §13 #11) |
| 2 real E57 G2 | `2` | 실제 갱도 E57, build config, centerline CSV, `TLS_GLOBAL` reference, holdout, 디스크 ~60 GB (17 GB E57), 사람의 `human_visual_review_status` | CUDA 1 장 / 로컬 없음 | `docs/PHASE2_E57_G2.md` | — (1 G2 와 같다) |
| 3 manual acceptance | `3-acceptance` | 실사진 20–100 장, ffmpeg (영상 입력일 때만), COLMAP ≥ 4.0, A3–A5 는 두 frame 의 target CSV | 불필요 / 없음 | `docs/PHASE3_ACCEPTANCE.md` | — |
| 3 G2 | `3` | 실제 영상/360, 실제 COLMAP, TLS reference, 같은 갱도의 TLS-assisted 실행 | 필요 / 로컬 없음 | (3C 계획만) | registration 임계값 |
| 4 G3 | `4` | TLS holdout 실데이터, depth supervision artifact | light (7k step) + heavy 4 종 (30k step) / 로컬 없음 (RunPod 이면 과금) | — | "개선" 의 정의 |
| 5 G3 | `5` | 실제 장대 갱도, 사용자 chunk 크기 | chunk 마다 run / RunPod 이면 chunk 마다 과금 | — (e2e 가 chunk 미지원, 수동 체인) | seam 합격 기준, chunk 크기 |
| 6 live + G3 | `6` | §1 이미지, network volume, rclone remote, `RUNPOD_API_KEY` | pod GPU + 로컬 GPU / **과금, PO 승인 필요** | `docs/PHASE6_ACCEPTANCE.md` | Local↔RunPod tolerance |
| 8 H1 / G2 | `8` | export 파일 (H1, 실데이터 불필요) / 실데이터 장면 (G2) | 불필요 / 없음 | `docs/PHASE8_ACCEPTANCE.md` | H1 도구 목록·reviewer (PO) |

Phase 7 (multi-epoch change) 의 G2/G3 는 이 표에 없다. epoch-pair evaluator 는 implemented and structurally tested
(G1) 이다 (thresholds NOT FROZEN; significance NOT DETERMINED; change_volume NOT GRANTABLE in Phase 7; G2/G3 PENDING;
NOT VALIDATED). G2 의 시작 조건 (`docs/PHASE7_CONTRACT.md` §11 의 전제 (i)·(ii) 와 데이터 조건: 같은 구간의
반복 TLS 측량, claim 과 다른 calibration pair) 이 갖춰지지 않았고 preflight 도 없다. claim 은 `docs/PHASE7_CONTRACT.md` §11·§13 (frame gate, 유의성 규칙의 PO 결정)
에 막혀 있다. runbook: `docs/PHASE7_ACCEPTANCE.md`.

## 8. gate 를 돌린 뒤 생기는 일

* 실데이터에서 나온 수정은 별도 closeout PR 로 들어간다 (ROADMAP Phase 0C 의 closeout 선례). gate 실행은 결과
  기록 외에 후속 PR 을 만든다고 보고 계획한다.
* 수치 기준 (위 표의 마지막 칸) 은 결과를 본 **뒤에** 정하지 않는다. pilot 데이터로 정하고 freeze 한 다음
  claim 이 걸린 실행을 한다.

## 9. 기록 template

사람이 확인한 결과는 아래 표를 해당 runbook (또는 이 파일 끝) 에 PR 로 더한다. minegs 는 이 표를 쓰거나 읽지
않는다. 각 줄은 자신이 본 artifact 를 digest 로 인용한다.

| date | gate | reviewer | commit (`git rev-parse HEAD`) | image digest (해당 시) | dataset_id / dataset_hash | 본 artifact (경로 + sha256) | 결과 (pass / fail / blocked) | 사람 판단 항목과 메모 |
|---|---|---|---|---|---|---|---|---|

* `blocked` 는 실행하지 못한 이유 (`preflight` 의 missing 항목) 와 함께 쓴다.
* 0C·Phase 2 의 사람 status (`human_visual_review_status` 등) 는 각 runbook 이 정한 artifact 필드에서만 사람이
  바꾼다. 이 표는 그 변경을 대신하지 않는다.

## 10. 이 준비 단계의 기록 (2026-12-09)

gate 를 실행한 기록이 아니라, 이 문서와 `minegs gate preflight` 를 만든 단계의 기록이다.

| commit | 내용 |
|---|---|
| `c305629` | preflight, 고정 이미지 거부 (`require_pinned_image`), docker 경로의 container gsplat 기록·architecture 검사, `E2EConfig.runner_config`, `dataset validate` 의 `dataset_hash=`, `train` extra 의 `gsplat==1.5.3`, 이 문서 |
| `3d2dd05` | `docs/PHASE7_CONTRACT.md` §5.8·§11·§13 #4 에 `runner_config` 반영 (그 commit 과 같은 commit 에 들어가지 못했다) |
| `f9a4e18` | hostile review (3 개 관점, 31 건 중 30 건 확인) 수정. blocking 1 건: docker 경로가 `backend` 에 key 를 더해 Local↔RunPod 쌍이 성립할 수 없었다 |
| `02b675d` | 수정의 재검증 (29/30 닫힘, 새 5 건) 수정: 모르는 runner 이름, gate 6 의 로컬 장치, mount 경로 출력, runner config 오류 메시지의 입력값, 정규식의 `$` |
| (다음 commit) | 두 번째 재검증 (5/5 닫힘, 새 nit 2 건) 수정: console 의 emoji shortcode, 제어 문자 YAML 오류의 위치 |

검증: 각 수정은 되돌리면 실패하는 테스트로 확인했다 (mutation). `02b675d` 기준 core 전체 1172 passed,
1 skipped (live RunPod opt-in), viz 3 passed. 실제 GPU·이미지·RunPod pod·실데이터는 쓰지 않았다.
