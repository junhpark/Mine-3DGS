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
쓸 수 없다. Windows PC 의 WSL2 안에서 이 경로를 준비하는 절차는 §11 이다 (아직 실행된 적 없음).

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

## 11. WSL2 (Windows PC 안의 Linux) 에서 E57 gate 를 native 로

이 절은 Windows PC 의 WSL2 (Windows Subsystem for Linux 2) 안에 Linux venv 를 만들어 E57 gate 를 §5 의 native
경로로 준비하는 절차다. minegs 는 WSL2 의 Linux 배포판 안에서 Linux 프로그램으로 실행되고, Windows 쪽은 GPU
driver 와 디스크만 내준다. Windows 의 Python 으로 직접 실행하는 경로는 이 절이 다루지 않는다.

* **이 절은 아직 아무도 실행하지 않았다.** 어느 명령도 WSL2 에서 실행된 적이 없고 (2026-12-16), CI 도 WSL2 를
  돌리지 않는다. 첫 실행은 결과가 `blocked` 여도 §9 template 으로 기록하고, 실제와 다른 단계는 그 기록 PR 에서
  이 절을 고친다. 기록은 §9 대로 해당 runbook 에 둔다 (1 G2·2 real E57 G2 는 `docs/PHASE2_E57_G2.md`, 0B 는
  ROADMAP §Phase 0B). 이 파일에 둔다면 §11 안이 아니라 새 절 §12 로 더한다.
* 표시: `파일:줄` 은 이 저장소에서 읽은 사실이다. **[web]** 은 upstream 저장소나 공개 문서에서 읽었고 이 저장소에서
  확인하지 않은 것이다 (출처는 §11.8). **[Linux probe]** 는 WSL2 가 아닌 Linux (GPU·CUDA Toolkit 없는 scratch venv,
  Python 3.10·3.11) 에서 실행해 본 것이다. **NOT VERIFIED** 는 실행으로 확인한 사람이 없는 추론이다.

### 11.1 범위

* **0B real E57** (`-g 0b`): GPU 가 필요 없다. preflight 는 pye57 과 디스크만 본다
  (`minegs/gates/preflight.py:695-699`). 0B 만 준비하면 NVIDIA driver·CUDA Toolkit·torch 가 필요 없다 (§11.5 끝의
  "0B 만").
* **1 G2** (`-g 1`): native 학습 (§5), host 의 gsplat 1.5.3 (§2), 이 머신의 CUDA 로 하는 depth render (§3)
  (`preflight.py:706-710`).
* **2 real E57 G2** (`-g 2`): 1 G2 의 요건에 pye57 과 디스크 (숫자 필수) 를 더한다 (`preflight.py:711-720`).
* 1 G2·2 real E57 G2 에서 이 절이 갖추는 것은 preflight 와 runbook 의 실행까지다. 두 gate 를 끝내는 사람 검토
  (§7 표의 사람 리뷰·`human_visual_review_status`. runbook 은 둘 다 `docs/PHASE2_E57_G2.md` 이고 그 §10 이 육안
  검토다) 는 이 절 밖이다 (§11.7).
* **들어가지 않는 것.** 0D.2 는 로컬 docker 기준선이라 native 로는 `ready` 가 되지 않고 충족되지도 않는다 (§0, §5,
  `preflight.py:662-670`). native run 은 image digest 를 기록하지 않으므로 Local↔RunPod 쌍 (gate 6) 에도 쓸 수 없다
  (§5). 0C·8 은 viewer 를 쓰는데, viewer 는 `127.0.0.1` 에만 bind 하고 (`minegs/viz/viser_adapter.py:33`) page 의
  Origin 이 `http://localhost:<port>`·`http://127.0.0.1:<port>` 가 아니면 websocket 을 1008 로 닫는다
  (`docs/PHASE8_CONTRACT.md` §12.2). Windows 브라우저에서 WSL2 안의 그 주소에 닿는지는 NOT VERIFIED 다. gate 3
  (COLMAP) 도 이 절 밖이다.

### 11.2 Windows 쪽

* WSL2 와 배포판을 설치한다 [web]. PowerShell 을 **관리자 권한으로** 열어 ("관리자 권한으로 실행") 아래 명령을
  실행하고, `wsl --install` 뒤에는 PC 를 다시 시작한다. 배포판이 이미 있으면 `wsl -l -v` 로 VERSION 만 확인한다.

  ```powershell
  wsl --install -d Ubuntu-22.04      # 이름은 wsl --list --online 이 보여 주는 것
  # (여기서 PC 를 다시 시작하고, 관리자 PowerShell 을 다시 열어 아래를 실행한다)
  wsl --update
  wsl -l -v                          # 이 배포판의 VERSION 이 2 여야 한다
  wsl --set-version Ubuntu-22.04 2   # VERSION 이 1 일 때만. 이름은 위 목록에 보이는 그대로 쓴다
  ```

* 설치가 오류 (예: 0x80370102) 로 실패하면 BIOS (펌웨어) 에서 CPU 가상화가 켜져 있는지 본다. 켜는 방법은 PC 마다
  다르다 [web].
* 배포판을 처음 열면 (시작 메뉴, 또는 PowerShell 에서 `wsl -d Ubuntu-22.04`) Linux 사용자 이름과 비밀번호를 만든다.
  Windows 계정과 무관하고, 비밀번호는 입력해도 화면에 보이지 않으며, 이 계정이 `sudo` 를 쓴다 [web]. §11.3–§11.6
  의 bash 블록은 모두 이렇게 연 WSL2 셸에서 실행한다.
* (gate 1·2) NVIDIA GPU driver 는 **Windows 용 하나만** 설치한다 (WSL 을 지원하는 driver). Windows driver 가 WSL2
  안에서 `libcuda.so` 로 보이므로 WSL2 안에 Linux NVIDIA driver 를 설치하지 않는다 [web]. GPU 는 WSL 2 에서만 쓸 수
  있다 (WSL 1 은 안 된다) [web].
* driver 는 CUDA 12.4 (§11.4) 를 지원하는 버전이어야 한다. 최소 버전은 NVIDIA 의 CUDA 12.4 release notes 표를
  따른다 (이 절은 그 숫자를 확인하지 않았다, NOT VERIFIED). 실제 버전은 첫 실행이 기록한다: native run 의
  `run.json` `runtime` 에 `nvidia-smi` 가 보고한 `gpu_model`·`driver_version` 이 남는다
  (`minegs/train/runner/base.py:541-571`).
* WSL2 VM 의 메모리 상한은 `%UserProfile%\.wslconfig` 의 `[wsl2]` 아래 `memory=` 다. 기본값은 Windows 메모리의
  50 % 이고, `swap=` 의 기본값은 Windows 메모리의 25 % (GB 단위로 올림) 다. 바꾼 뒤 `wsl --shutdown` 으로 VM 을 다시
  시작해야 적용된다 [web].
* 17 GB E57 에 필요한 메모리는 측정된 적이 없다 (NOT VERIFIED). pye57 은 scan 을 통째로 읽으므로 (ROADMAP §Phase 0B
  "대용량", `minegs/ingest/e57/extract.py:111`) peak 는 가장 큰 scan 이 정한다. `extract` 는 scan 별 peak 를
  점 개수 × field 수 × 16 B 로 추정해 2 GiB 를 넘으면 note 로 알린다 (`extract.py:109-112,372-375,436-441`).
  `inventory` 의 scan 별 점 개수로 이 값을 미리 계산해 `memory` 를 정한다. e2e 경로에서 이 peak 를 견디는 길은
  `.wslconfig` 의 `memory`·`swap` 을 올리는 것이고 (상한이 오를 뿐 peak 는 그대로다), peak 를 줄이는 길은 큰 scan 을
  빼는 것 (`extract --scan`, workflow 의 `scan_ids`, `minegs/cli/ingest.py:251`) 뿐이다. 코드의 메시지가 권하는 PDAL
  tiling (`minegs ingest e57 tiles`, `extract.py:434,440`) 은 e2e workflow 가 부르지 않고 (`minegs/e2e/` 에 호출이
  없다), 이 절의 venv 에 없는 PDAL (`pdal` extra, `pyproject.toml:39`) 이 필요하다. `--max-scan-points` 는 scan 을
  줄이지 않고, 점 데이터를 읽지 않는 inventory (`minegs/ingest/e57/inventory.py:330-333`) 뒤 점을 읽기 전에
  거부하며 (`extract.py:429-435,930-931`), `voxel_m` 은 scan 을 다 읽은 뒤에 적용된다 (`extract.py:972-973`).
  `docs/PHASE2_E57_G2.md` §3 의 손잡이 (`voxel_m`·`max_scan_points`·`scan_ids`) 는 디스크를 줄이는 것이다.

### 11.3 데이터와 디스크

* 이 저장소의 checkout, gsplat checkout, venv, E57 과 workflow config 가 가리키는 다른 입력 (`build_config`·centerline
  CSV·`tls_reference_ply`·`images_dir` 등, `docs/PHASE2_E57_G2.md` §2·§4), `--work-dir` 을 모두 WSL2 의 Linux 파일
  시스템 (ext4, 예: `$HOME/…`) 에 둔다. `/mnt/c`·`/mnt/d` 는 Windows 드라이브를 9P 프로토콜로 붙인 것이라 Linux
  프로그램이 읽고 쓰기에 느리고, Microsoft 는 Linux 도구로 다루는 파일을 Linux 파일 시스템에 두라고 권한다 [web]. 0B 의
  `inventory` 는 파일 전체의 SHA-256 을 계산하므로 (O(파일 크기), ROADMAP §Phase 0B) E57 을 `/mnt/<drive>` 에서
  바로 읽으면 그 속도를 그대로 탄다. 얼마나 느린지는 측정하지 않았다 (NOT VERIFIED).
* 그래서 E57 과 위의 입력은 한 번 ext4 로 복사하고 그 사본을 쓴다. 복사도 `/mnt` 에서 읽으므로 느리다. Windows 의
  `D:\survey\x.e57` 은 WSL2 안에서 `/mnt/d/survey/x.e57` 이다 [web]. 경로는 예시다:

  ```bash
  mkdir -p "$HOME/minegs-data/e57"
  cp /mnt/d/survey/x.e57 "$HOME/minegs-data/e57/"
  ```

* 결과는 Windows 탐색기에서 `\\wsl$\Ubuntu-22.04\home\<user>\…` 로 열고, WSL2 셸에서는 `explorer.exe .` 가 현재
  디렉터리를 탐색기로 연다 [web].
* gsplat 은 WSL2 안에서 clone 한다. Windows 쪽 git 은 설정에 따라 줄바꿈을 CRLF 로 바꿔 checkout 하고
  (NOT VERIFIED), 줄바꿈이 바뀐 `simple_trainer.py` 는 sha256 이 고정값과 달라 preflight 가 `missing` 으로 보고한다
  (`preflight.py:296-302`).
* 디스크: gate 2 는 17 GB E57 에 `--work-dir` 의 여유 약 60 GB 다 (§7 표, `docs/PHASE2_E57_G2.md` §3). 0B 는 staging
  tree 가 E57 의 1–2 배이므로 (같은 §3 표) `--min-free-gb` 를 E57 크기의 2 배 이상으로 준다. E57 원본을 ext4 로
  복사하면 그 크기가 더해지고, venv (torch 포함) 와 CUDA Toolkit 도 수 GB 를 쓴다 (크기 NOT VERIFIED).
* WSL2 의 ext4 는 Windows 드라이브 위의 가상 디스크 파일 (`ext4.vhdx`) 안에 있다. 그 파일은 쓰는 만큼 커지고
  지워도 저절로 줄지 않으며, 최대 크기는 기본 1 TB 다 [web]. Store 로 설치한 배포판의 기본 위치는 C: 의
  `%LocalAppData%\Packages\…\LocalState\` 아래이고, PowerShell 로 확인한다 [web]:

  ```powershell
  (Get-ChildItem HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss |
    Where-Object { $_.GetValue("DistributionName") -eq "Ubuntu-22.04" }).GetValue("BasePath")
  ```

  그 Windows 드라이브에 E57 사본과 약 60 GB (gate 2) 가 함께 들어가야 한다. 모자라면 배포판을 다른 드라이브로
  옮긴다. Microsoft 는 export → unregister → import 순서를 안내하고, unregister 는 배포판을 지우므로 export 결과를
  확인한 뒤에 한다 [web].
* preflight 의 `disk` 는 WSL2 안에서 `shutil.disk_usage` 로 본 여유라서 (`preflight.py:547-574`) `ext4.vhdx` 가 놓인
  Windows 드라이브의 실제 여유와 같다는 보장이 없다 (NOT VERIFIED). 그 Windows 드라이브의 여유도 Windows 에서 따로
  확인한다.
* `docs/PHASE2_E57_G2.md` §3 의 "`--work-dir` 은 E57 원본과 다른 디스크" 권고는 한 `ext4.vhdx` 안에서는 지켜지지
  않는다 (E57 사본과 `--work-dir` 이 같은 가상 디스크에 있다). 원본 E57 은 Windows 쪽에 그대로 남겨 둔다.

### 11.4 배포판 · Python · CUDA Toolkit

* 배포판은 Ubuntu 22.04 를 권한다. GPU 이미지와 같은 base 다 (`docker/Dockerfile.gpu:10`
  `nvidia/cuda:12.4.1-devel-ubuntu22.04`). 다른 배포판은 NOT VERIFIED 다.
* Python 은 3.10–3.12 다 (`pyproject.toml:16-18`, `docs/PHASE2_E57_G2.md` §1). Ubuntu 22.04 의 기본 `python3` 는
  3.10 이다 [web].
* **venv 를 켠 셸에서 실행한다.** native 학습은 trainer 를 PATH 의 `python` 으로 실행하고
  (`minegs/train/backends/gsplat.py:457,482`), 그 환경은 minegs 를 부른 셸의 것 그대로다
  (`minegs/train/runner/local.py:329-331,410-413`). 다른 `python` 이 PATH 앞에 있으면 그 interpreter 가 학습한다.
* WSL2 안에서 `nvidia-smi` 가 GPU 를 보여야 한다. preflight 와 runner 는 PATH 의 `nvidia-smi -L` 로 GPU 를 확인한다
  (`minegs/train/runner/base.py:1098-1115`, `preflight.py:152-159`). WSL2 의 `nvidia-smi` 는 `/usr/lib/wsl/lib/` 에
  있고, PATH 에 없으면 그 디렉터리를 더한다 [web]. WSL2 의 `nvidia-smi` 는 기능 일부만 지원한다 [web]. native
  preflight 는 `-L` 만 쓰고 `gpu:architecture` 를 묻지 않으며 (`preflight.py:597-604`), run 의 GPU 기록은 실패해도
  학습을 막지 않는다 (`base.py:541-547`).
* **CUDA Toolkit (`nvcc`) 은 컴파일에 쓴다: 설치할 때, 그리고 첫 학습·첫 depth render 때의 JIT.** 그래서 학습하는
  셸에서도 찾을 수 있어야 한다 (§11.5 의 activate). 컴파일된 코드가 GPU 에 닿는 것은 Windows driver 를 통해서다
  [web]. 컴파일하는 것은 두 가지다. (1) trainer 의존성 fused-ssim·fused-bilagrid: git 소스의 CUDA extension 이고
  설치할 때 컴파일된다 [web]. (2) gsplat 의 CUDA kernel: PyPI 의 `gsplat==1.5.3` 은 CUDA 바이너리가 없는 wheel 이라
  처음 CUDA 를 쓸 때 JIT 컴파일한다. torch 는 `CUDA_HOME` (또는 `CUDA_PATH`) → PATH 의 `nvcc` → `/usr/local/cuda`
  순으로 Toolkit 을 찾고, gsplat 은 Toolkit 을 찾지 못하면 CUDA backend 를 끈다. JIT 에 필요한 `ninja` 는 gsplat 의
  의존성으로 venv 에 같이 설치된다 [web].
* 버전은 12.4 다. torch `cu124` (§11.5) 와 GPU 이미지 (`Dockerfile.gpu:10,15`) 가 12.4 다. torch 2.4.1 은 `setup.py`
  로 빌드하는 extension (fused-ssim·fused-bilagrid 의 `BuildExtension`) 에서 `$CUDA_HOME/bin/nvcc` 의 CUDA major 가
  torch 의 것과 다르면 거부하고 minor 만 다르면 경고한다. gsplat 의 JIT 컴파일 (torch 의 `_jit_compile` 을 직접
  부른다) 은 이 검사를 거치지 않는다 [web]. JIT 쪽의 Toolkit 버전은 §11.6 의 `nvcc --version` 으로 손으로 확인한다.
* WSL2 에는 NVIDIA 의 WSL-Ubuntu 용 저장소에서 `cuda-toolkit-12-4` 만 설치한다. `cuda`·`cuda-12-4`·`cuda-drivers`
  meta-package 는 WSL2 안에 Linux driver 를 설치하려 하므로 고르지 않는다 (CUDA 12.x 판 안내) [web]. 저장소를 더하는
  명령은 NVIDIA 의 CUDA 12.4 다운로드 페이지에서 WSL-Ubuntu 항목을 골라 그대로 쓴다 [web]. 설치한 뒤 아래처럼
  확인한다. 경로는 NVIDIA 패키지의 기본값이다 [web]. 이 두 export 는 §11.5 에서 venv 의 activate 에 넣는다.

  ```bash
  export CUDA_HOME=/usr/local/cuda-12.4
  export PATH="$CUDA_HOME/bin:$PATH"
  nvcc --version                # "release 12.4" 여야 한다
  ```

* host compiler 는 `nvcc` 가 받아들이는 gcc 여야 한다. CUDA 12.4 안내는 x86_64 gcc 6.x–13.2 를 지원하고 Ubuntu
  22.04 의 기본 gcc 를 11.4 로 적는다 [web].
* `TORCH_CUDA_ARCH_LIST`: GPU 이미지는 `7.5;8.0;8.6;8.9;9.0` 으로 빌드한다 (`Dockerfile.gpu:19,24`, §6). native 에서
  설정하지 않으면 torch 는 지금 보이는 GPU 의 compute capability 로 컴파일하고, fused-ssim 은 설치할 때 torch 가 본
  GPU 의 architecture 로 컴파일한다 (GPU 가 보이지 않으면 7.5·8.0·8.9) [web]. 그래서 torch 가 GPU 를 보는 것을
  확인한 뒤 §11.5 의 3 단계를 한다. §6 의 목록 검사는 docker 경로의 것이고 native preflight 는 하지 않는다.

### 11.5 설치 순서

GPU 이미지 (`docker/Dockerfile.gpu:46-59,71`) 와 같은 순서다: CUDA 빌드 torch → gsplat → upstream trainer 와 그
의존성 → minegs. 이미지와 다른 점은 다음과 같다.

* Python: 이미지는 deadsnakes 의 3.11 (`Dockerfile.gpu:13,33-35`), 여기는 Ubuntu 22.04 의 `python3` (3.10) 다.
* pip·setuptools: 이미지는 pip 만 올린다 (`Dockerfile.gpu:49`). 여기는 setuptools 도 68 이상으로 올린다 (아래).
* `--no-build-isolation`: 이미지의 3 단계 (`Dockerfile.gpu:57`) 에는 없고 여기는 붙인다 (아래).
* `TORCH_CUDA_ARCH_LIST`: 이미지는 고정하고 (`Dockerfile.gpu:19,24`) 여기는 설정하지 않는다 (§11.4).
* CUDA Toolkit: 이미지는 base image (`Dockerfile.gpu:10`) 의 것, 여기는 WSL-Ubuntu 저장소의 `cuda-toolkit-12-4` 다
  (§11.4).
* minegs extra: 이미지는 `pip install -e .` (`Dockerfile.gpu:71`), 여기는 pye57 이 들어가는 `.[e57,train]` 이다.
* torchvision 과 constraint: 이미지는 torch 만 설치하고 3 단계에 constraint 가 없다 (`Dockerfile.gpu:50,57`).
  여기는 1 단계에서 torchvision 을 같이 설치하고 2–4 단계에 constraint 파일을 준다 (아래 "torch 를 먼저 설치하는
  것만으로는"). 이미지의 순서도 같은 결과를 냈다 [Linux probe: 이미지와 같은 Python 3.11, 아래 probe 와 같은
  방법으로 `gsplat==1.5.3` 과 requirements 의 PyPI 줄]: torch 만 있는 venv 에 `torch-2.15.0`·`torchvision-0.29.2`·
  `cuda-toolkit-13.2.2` 를 설치하겠다고 했다. 또 이미지는 pip 을 최신으로 올리고 (`Dockerfile.gpu:49`) 3 단계에
  `--no-build-isolation` 이 없어서, 아래 fused-ssim probe 대로라면 3 단계의 fused-ssim 빌드가 실패한다. 그래서
  §1 의 첫 이미지 빌드는 `Dockerfile.gpu:57` 에서 실패하거나, 지나가더라도 CUDA 13 용 torch 를 담을 것이다
  (이미지는 빌드된 적이 없다, NOT VERIFIED). Dockerfile 을 고치는 것은 이 절의 범위 밖이다.

경로는 예시다. 저장소 URL 은 `pyproject.toml:65-66` 의 것이다. 저장소는 2026-12-16 에 public 이었다 [web, GitHub
API 의 `visibility`]. 비공개로 바뀌면 WSL2 안의 git 에 GitHub 인증을 따로 설정해야 clone 된다. CUDA Toolkit 은
§11.4 대로 이미 설치했다고 본다.

```bash
# WSL2 (Ubuntu 22.04) 셸
sudo apt-get update
sudo apt-get install -y python3-venv python3-dev build-essential git
git clone https://github.com/junhpark/Mine-3DGS "$HOME/src/Mine-3DGS"
python3 -m venv "$HOME/venvs/minegs"
# 학습하는 셸에도 있어야 하는 세 변수를 venv 의 activate 에 넣는다 (아래)
cat >> "$HOME/venvs/minegs/bin/activate" <<'EOF'
export CUDA_HOME=/usr/local/cuda-12.4
export PATH="$CUDA_HOME/bin:$PATH"
export MINEGS_GSPLAT_TRAINER="$HOME/src/gsplat/examples/simple_trainer.py"
EOF
. "$HOME/venvs/minegs/bin/activate"
echo "$CUDA_HOME" "$MINEGS_GSPLAT_TRAINER"; nvcc --version | tail -n 2
python -m pip install -U pip "setuptools>=68" wheel   # 3 단계가 이 setuptools 로 빌드한다 (아래)

# 1. CUDA 빌드 torch 와 그 짝인 torchvision (torch 는 Dockerfile.gpu:14-15,50 과 같은 버전)
pip install torch==2.4.1 torchvision==0.19.1 --index-url https://download.pytorch.org/whl/cu124
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
#    "2.4.1+cu124 12.4 True" 가 아니면 여기서 멈춘다 (§11.2, §11.4)
#    2–4 단계가 torch·torchvision 을 바꾸지 못하게 하는 constraint 파일 (아래)
printf 'torch==2.4.1\ntorchvision==0.19.1\n' > "$HOME/venvs/minegs/constraints.txt"

# 2. gsplat 1.5.3, PyPI (Dockerfile.gpu:51)
pip install -c "$HOME/venvs/minegs/constraints.txt" gsplat==1.5.3

# 3. upstream trainer 와 그 의존성 (Dockerfile.gpu:56-59)
git clone --depth 1 --branch v1.5.3 https://github.com/nerfstudio-project/gsplat.git "$HOME/src/gsplat"
pip install --no-build-isolation -c "$HOME/venvs/minegs/constraints.txt" \
  -r "$HOME/src/gsplat/examples/requirements.txt"

# 4. minegs
cd "$HOME/src/Mine-3DGS"
pip install -c "$HOME/venvs/minegs/constraints.txt" -e ".[e57,train]"
python -c "import torch, torchvision; print(torch.__version__, torch.version.cuda, torchvision.__version__)"
#    torch 가 "2.4.1+cu124 12.4", torchvision 이 0.19.1 로 시작하지 않으면 멈춘다 (아래)
```

* **activate 에 넣는 세 변수.** trainer 는 minegs 를 부른 셸의 환경을 그대로 받고
  (`minegs/train/runner/local.py:329-331,410-413`), gsplat 의 CUDA kernel 은 첫 학습 (또는 §11.6 의 마지막 확인)
  에서 그 셸 안에서 JIT 컴파일된다 (§11.4). 학습은 설치한 셸보다 나중에 연 셸에서 하므로, 설치한 셸에서 한 번
  export 한 것으로는 부족하다.
  `/usr/local/cuda` 가 WSL-Ubuntu 패키지로 생기는지는 NOT VERIFIED 라서 torch 의 마지막 추측에 기대지 않는다.
  activate 대신 `~/.bashrc` 에 넣어도 된다. preflight 와 `minegs e2e run` 전에
  `echo "$CUDA_HOME" "$MINEGS_GSPLAT_TRAINER"` 로 둘 다 비어 있지 않은지 본다.
* 1 단계가 먼저다 (§2). `train` extra 는 `torch>=2.2` 만 요구하므로 (`pyproject.toml:43`) pip 이 고르는 torch 의
  CUDA 버전이 12.4 Toolkit 과 맞는다는 보장이 없다 (§11.4 의 major 비교). trainer requirements 도 첫 줄에서 torch 가
  이미 설치되어 있다고 가정한다 [web].
* **torch 를 먼저 설치하는 것만으로는 고정되지 않는다.** trainer requirements 14 행의 `torchmetrics[image]` 는
  torchvision 을 하한 (`>=0.15.1`) 만으로 요구하고, trainer 는 torchmetrics 를 import 한다 (gsplat
  `examples/simple_trainer.py:28-29`) [web]. torchvision 은 torch 를 정확한 버전으로 요구한다 (0.19.1 은
  `torch==2.4.1`) [web]. [Linux probe: Python 3.10, pip 26.3.1, `pip install --dry-run`. 설치된 torch·torchvision 은
  버전 `2.4.1+cu124`·`0.19.1+cu124` 메타데이터만 있는 가짜. 3 단계는 requirements 의 PyPI 줄만 (git 줄은 가짜 torch
  로 빌드할 수 없다), 4 단계는 저장소 HEAD 의 archive]: torch 만 설치된 venv 에서 constraint 없이 3 단계를 하면
  `torch-2.14.1`·`torchvision-0.29.2` 와 CUDA 13 용 `nvidia-*`·`cuda-toolkit-13.0.3.0` 을 설치하겠다고 했다.
  torchvision 까지 설치된 venv 에 위 constraint 를 주면 2·3·4 단계 어디서도 torch·torchvision 을 설치 목록에 넣지
  않았다. torch 가 그렇게 바뀌면 3 단계에서 torch 2.4.1 로 빌드된 fused-ssim
  과 12.4 Toolkit 이 새 torch 와 맞지 않게 될 것이다 (NOT VERIFIED). 4 단계 뒤의 버전 출력이 이것을 잡는다.
  preflight 의 `python:torch+cuda` 는 버전을 비교하지 않는다 (§11.6). cu124 index 에 torchvision 0.19.1 이 있는지는
  download.pytorch.org 에 닿지 못해 확인하지 못했다 (NOT VERIFIED). 없으면 1 단계가 실패하고, 그때는 진행하지 않고
  기록한다.
* **setuptools 를 올리는 이유.** Ubuntu 22.04 의 `python3 -m venv` 는 배포판의 pip 22.0.2 와 setuptools 59.6.0 을
  넣는다 [web]. 3 단계의 git 의존성 중 pycolmap fork 와 nerfview 는 이름·버전을 `pyproject.toml` 의 `[project]`
  (PEP 621) 에만 적고 (pycolmap fork 에는 `setup.py` 가 없다, nerfview 는 `setuptools>=68.0.0` 을 요구한다) [web],
  `--no-build-isolation` 은 venv 의 setuptools 로 빌드한다. setuptools 59.6 은 그 표를 읽지 못한다. `wheel` 이
  있으면 pycolmap fork 가 오류 없이 `UNKNOWN-0.0.0` 으로 설치되고 `import pycolmap` 이 실패하며, `wheel` 이 없으면
  메타데이터 생성이 `invalid command 'bdist_wheel'` 로 실패한다. 올린 뒤에는 `pycolmap 0.0.1` 로 설치되고 import
  된다 [Linux probe, Python 3.10: pip 22.0.2 + setuptools 59.6.0 (wheel 0.43.0 이 있을 때와 없을 때) 과 pip 26.3.1 +
  setuptools 84.2.1]. preflight 의 `trainer:simple_trainer.py` 는 파일의 sha256 만 보므로 이것을 잡지 못한다
  (`preflight.py:274-303`). 잡는 것은 §11.6 의 import 확인과 `default --help` 다. torch 2.4.1 의 extension 빌드
  코드는 Linux 에서 `setuptools` 와 그 `build_ext` 만 쓴다 [web]. 올린 setuptools 로 fused-ssim 을 빌드한 사람은
  아직 없다 (NOT VERIFIED).
* `"setuptools>=68"` 에는 상한이 없다. setuptools 는 82.0.0 부터 `pkg_resources` 를 싣지 않는다 [Linux probe,
  Python 3.11: 2026-12-16 의 최신판 84.2.1 과 82.0.0 에서는 `import pkg_resources` 가 `No module named
  'pkg_resources'` 로 실패했고, 81.0.0 에서는 되었다]. 3 단계의 git 의존성 네 개의 빌드 파일과 torch 2.4.1 의
  `cpp_extension.py` 는 `pkg_resources` 를 쓰지 않는다 [web]. 그래도 3 단계가 `No module named 'pkg_resources'` 로
  실패하면 `"setuptools>=68,<82"` 로 다시 설치하고 3 단계를 다시 한 뒤 그 사실을 기록한다 (NOT VERIFIED).
* 2 단계의 버전 문자열은 정확히 `1.5.3` 이어야 한다. preflight 는 설치된 배포 버전을 고정값과 문자열로 비교한다
  (`preflight.py:264`). run 의 성공 판정 (`minegs/train/runner/base.py:1063-1065`, `verify_postconditions` 가
  부른다. 다르면 run 이 `FAILED` 다) 과 real GPU training 판정 (`base.py:602`) 은 run 이 기록한 `gsplat.__version__`
  을 고정값과 비교한다. 그래서 gsplat README 가 안내하는 다른 두 길은 쓰지 않는다 [web].
  (1) 사전 빌드 wheel (`https://docs.gsplat.studio/whl` index 와 GitHub release 의 것): 빌드할 때 버전에
  `+pt24cu124` 같은 꼬리표를 붙이므로 고정값으로 인정되지 않는다. (2) tag 없는
  `pip install git+https://github.com/nerfstudio-project/gsplat.git`: main 의 버전을 설치한다 (2026-12-16 의 main 은
  `1.6.0`). 이 절은 PyPI 의 `gsplat==1.5.3` (CUDA 바이너리가 없는 `py3-none-any` wheel) 만 쓴다.
* 3 단계의 `--no-build-isolation`: fused-ssim·fused-bilagrid 는 `pyproject.toml` 없이 `setup.py` 만 있고 그 맨
  위에서 `torch` 를 import 한다 [web]. pip 25.3 이상은 모든 프로젝트를 PEP 517 로만 빌드하고 [web], 그 기본 격리
  환경에는 torch 가 없다. [Linux probe: Python 3.11, pip 26.3, torch 2.15.0 이 설치된 venv, requirements 가 고정한
  fused-ssim commit 을 `pip install --dry-run --no-deps`]: 이 옵션 없이는 빌드 요건을 묻는 단계에서 `setup.py` 가
  `No module named 'torch'` 로 실패했고, 이 옵션을 주면 venv 의 torch 를 import 해 그 단계를 지났다 (그 뒤 이
  probe 에는 Toolkit 이 없어 `CUDA_HOME` 오류로 멈췄다). fused-bilagrid 는 probe 하지 않았다. 그보다 낮은 pip 은
  이런 프로젝트를 격리 없이 `setup.py` 로 빌드하기도 한다 [web]. 위에서 pip 을 올리므로 이 옵션이 필요하고, pip
  버전과 무관하게 붙여도 된다.
* `MINEGS_GSPLAT_TRAINER` 는 preflight 와 `minegs e2e run` 을 실행하는 셸에 있어야 한다 (`preflight.py:281`,
  `minegs/train/backends/gsplat.py:139`). 위에서 activate 에 넣었다. 그 파일의 sha256 은 고정값
  `UPSTREAM_TRAINER_SHA256` (`minegs/train/backends/gsplat.py:68-70`, tag v1.5.3, commit `937e299`) 과 같아야 한다.
  v1.5.3 tag 의 파일 (LF) 을 받아 계산한 sha256 은 이 값과 같았다 [web, 2026-12-16].
* 이 venv 에는 `[video]`·`[viz]`·`[all]` 을 넣지 않는다. `[video]` 의 `pycolmap>=3.11` (`pyproject.toml:41`) 은
  trainer 가 쓰는 pycolmap fork 와 배포 이름이 같아서 나중에 설치한 쪽이 남는다 [web]. trainer requirements 는
  `viser` 를 버전 없이 설치하므로 [web] `[viz]` 의 `viser>=1.1.1,<1.2` 와 부딪칠 수 있다 (NOT VERIFIED).
* numpy 는 trainer requirements 의 `numpy<2.0.0` [web] 대로 1.x 로 둔다. minegs 는 `numpy>=1.26` 이라
  (`pyproject.toml:24`) 4 단계가 numpy 를 올리지 않는다. pycolmap fork 는 numpy 2 에서 import 가 실패했고, numpy
  1.26.4 에서는 pycolmap fork 와 pye57 이 모두 import 되었다 [Linux probe].

**0B 만 준비할 때.** GPU·NVIDIA driver·CUDA Toolkit·torch 가 필요 없다 (`-g 0b` 는 `python:pye57` 과 `disk` 만 본다,
`preflight.py:695-699`). 위 블록 대신 다음으로 충분하다. gate 1·2 는 위 블록의 venv 를 따로 만든다 (torch 가 먼저,
§2).

```bash
sudo apt-get update && sudo apt-get install -y python3-venv git
git clone https://github.com/junhpark/Mine-3DGS "$HOME/src/Mine-3DGS" && cd "$HOME/src/Mine-3DGS"
python3 -m venv "$HOME/venvs/minegs-0b" && . "$HOME/venvs/minegs-0b/bin/activate"
python -m pip install -U pip
pip install -e ".[e57]"
```

[Linux probe: Python 3.10·3.11] 에서 마지막 두 줄 (저장소 HEAD 의 archive 에서) 뒤의 §11.6 `-g 0b` preflight 는
`ready` (exit 0) 였고, `--work-dir` 도 그 부모도 없으면 `disk` 가 `unknown` (exit 2) 이었다. apt·clone 줄은 실행하지
않았고, WSL2 에서는 NOT VERIFIED 다.

### 11.6 확인과 preflight

preflight 가 보지 않는 것부터 손으로 확인한다 (gate 1·2 의 venv 에서).

```bash
nvcc --version                                                  # release 12.4
python -c "import torch, torchvision; print(torch.__version__, torch.version.cuda, torchvision.__version__)"
#    2.4.1+cu124 12.4 와 0.19.1 로 시작하는 torchvision 버전 (§11.5)
echo "$CUDA_HOME" "$MINEGS_GSPLAT_TRAINER"                      # 둘 다 비어 있지 않아야 한다
python -c "import fused_ssim, pycolmap, nerfview, pye57, gsplat; print(gsplat.__version__)"  # 1.5.3
python "$MINEGS_GSPLAT_TRAINER" default --help > /dev/null      # Dockerfile.gpu:58 과 같은 확인
sha256sum "$MINEGS_GSPLAT_TRAINER"
python -c "from minegs.train.backends.gsplat import UPSTREAM_TRAINER_SHA256 as h; print(h)"  # 위와 같아야 한다
python -c "from gsplat.cuda._backend import _C; assert _C is not None"   # gsplat CUDA kernel 컴파일 (아래)
```

* 마지막 줄 말고는 위 확인들이 gsplat 의 CUDA kernel 을 컴파일하지 않을 것이다. `import gsplat` 은 kernel 을 처음
  부를 때까지 backend 를 불러오지 않는다 (gsplat `gsplat/cuda/_wrapper.py:12-24`) [web]. [Linux probe: Python 3.11,
  GPU·Toolkit 없음] 에서 `import gsplat` 과 trainer 의 gsplat import 들 (`simple_trainer.py:33-38`) 뒤에도
  `gsplat.cuda._backend` 는 불러와지지 않았고, 마지막 줄의 import 는 "No CUDA toolkit found" 를 출력하고 `_C` 가
  `None` 이었다. `default --help` 자체는 실행하지 않았고, WSL2 에서는 NOT VERIFIED 다. 마지막 줄은
  upstream 이 컴파일을 일으키는 방법으로 적은 것이고 (`gsplat/cuda/_backend.py:1-5`) [web], Toolkit 을 찾지 못하면 `_C` 가
  `None` 으로 남아 (`_backend.py:162,231-234`) assert 가 실패한다 [web]. 첫 컴파일은 몇 분 걸리고 torch 의
  extension 디렉터리 (기본 `~/.cache/torch_extensions/py310_cu124/gsplat_cuda`) 에 캐시된다 [web]. 같은 venv 와 같은
  환경 변수로 하는 학습·depth render 가 이 캐시를 다시 쓰는지는 NOT VERIFIED 다.
* 이 확인을 미리 하는 이유: 17 GB E57 이면 첫 학습은 ingest·dataset 단계가 끝난 뒤에야 시작되므로, Toolkit·gcc·
  architecture 문제가 그때 처음 드러나지 않게 한다.
* gsplat 은 `MAX_JOBS` 가 없으면 10 으로 컴파일한다 (`_backend.py:29-34`) [web]. 컴파일 중 WSL2 메모리 상한에
  걸리면 `MAX_JOBS=2 python -c …` 처럼 낮춰 다시 한다 (NOT VERIFIED).

그다음 preflight (§0). 숫자 `--min-free-gb` 는 이 survey 에 맞게 운영자가 정한다. 아래의 60 (gate 2) 과
`N=34` (0B, E57 크기의 2 배 이상, §11.3) 은 17 GB E57 기준이다 (§7 표). 다른 크기면 붙여 넣기 전에 바꾼다.

```bash
cd "$HOME/src/Mine-3DGS"
mkdir -p "$HOME/minegs-data/0b" "$HOME/minegs-data/wf"   # work-dir 도 그 부모도 없으면 disk 가 unknown (preflight.py:555-557)
N=34                                                    # 0B 의 --min-free-gb: E57 크기 (GB) 의 2 배 이상
minegs gate preflight -g 0b --work-dir "$HOME/minegs-data/0b" --min-free-gb "$N"
minegs gate preflight -g 1 -g 2 --native --work-dir "$HOME/minegs-data/wf" --min-free-gb 60 \
  --out "$HOME/minegs-data/preflight.json"
# workflow 가 native: true 인 runner config 를 줄 때 (§11.7) 만: 아래 줄의 맨 앞 # 를 지우고 <…> 를 그 파일 경로로 바꾼다
# minegs gate preflight -g 1 -g 2 --config <그 runner config> --work-dir "$HOME/minegs-data/wf" --min-free-gb 60
```

* `-g 0b` 의 항목: `python:pye57`, `disk`.
* `-g 1` 의 항목: `gpu:nvidia-smi`, `config:gpus`, `python:torch+cuda`, `python:gsplat`, `trainer:simple_trainer.py`
  (`preflight.py:597-604,674-676`).
* `-g 2` 의 항목: 위 다섯과 `python:pye57`, `disk` (`--min-free-gb` 가 없으면 `unknown`).
* `--config` 없이 `--native` 면 `config:gpus` 는 기본값 `device=0` 을 본다. workflow 가 `runner_config` 를 주지 않을
  때 e2e 가 쓰는 값과 같다 (`minegs/e2e/stages.py:435-436`). `native: true` 인 config 를 주면 `--native` 없이도
  native 경로를 본다 (`minegs/cli/gate.py:47`).
* preflight 가 보지 않는 것: torch·torchvision 의 버전 (`python:torch+cuda` 는 `torch.cuda.is_available()` 만
  판정하고 버전은 출력만 한다, `preflight.py:228-247`), `nvcc` 와 CUDA Toolkit 버전, `CUDA_HOME`, fused-ssim·
  pycolmap fork·nerfview 의 import, gsplat 의 JIT 컴파일 (위 손 확인), WSL2 메모리 상한, `ext4.vhdx` 가 놓인
  Windows 드라이브의 여유. 그래서 `ready` 여도 첫 학습이나 render 에서 멈출 수 있다. `ready` 는 gate 통과가 아니다
  (§0).

### 11.7 runbook 은 그대로

* **0B**: ROADMAP §Phase 0B 의 세 명령 (`minegs ingest e57 inventory`·`pano-map`·`extract`) 과 사람 확인 항목
  그대로다. E57 경로만 WSL2 경로다.
* **1 G2 · 2 real E57 G2**: `docs/PHASE2_E57_G2.md` 그대로다 (그 문서 §1 의 환경은 이 절로 갖춘다). 다른 점은 셋이다.
  * workflow config (`docs/PHASE2_E57_G2.md` §4) 는 `native: true` 로 쓰고, `runner_config` 는 비우거나 (`null`.
    그러면 기본 runner config, GPU `device=0`) `native: true` 인 runner config 를 준다. `configs/runner/local.yaml` 은
    `native: false` 라서 `native: true` 인 workflow 와 함께 주면 e2e 가 학습 전에 거부한다
    (`minegs/e2e/stages.py:437-442`).
  * 경로는 WSL2 경로 (`/home/<user>/…`) 로 쓴다. `docs/PHASE2_E57_G2.md` §4 의 Windows 경로 예시 (`D:/…`) 는 이
    경로가 아니다.
  * **`docs/PHASE2_E57_G2.md` §10 의 사람 육안 검토는 이 절이 갖추지 않는다.** 그 검토를 돕는 `minegs viz view`
    는 이 절 밖이다: 이 venv 에는 `[viz]` 를 넣지 않고 (§11.5), Windows 브라우저가 WSL2 안의 `127.0.0.1` 에 닿는지는
    NOT VERIFIED 다 (§11.1). §10 의 샘플 RGB 렌더·surface vs TLS overlay·section overlay 를 이미지로 쓰는 minegs
    명령도 찾지 못했다 (`minegs/e2e/`·`minegs/eval/` 에 이미지 writer 가 없고, depth 맵은 `.npy` 다,
    `docs/PHASE2_E57_G2.md` §3). 그래서 이 절로 갖춘 환경은 preflight 와 runbook 의 실행까지이고, gate 1·2 를
    끝내는 사람 검토 (§10 검토와 `human_visual_review_status` 기록. 1 G2 도 §7 표에서 사람 리뷰가 필요하고 runbook 이
    같다) 는 이 절의 범위 밖이다. viewer 를 쓰는 별도 venv 의 경로는 확인된 적이 없다 (NOT VERIFIED).
* **증거**: `docs/PHASE2_E57_G2.md` §9 의 `nvidia-smi` 출력·`pip freeze` 에 더해 §9 template 의 메모에 다음을
  적는다: WSL2 native 라는 것, Windows 쪽 `wsl --version` 출력과 NVIDIA driver 버전, 배포판 (`/etc/os-release`),
  `nvcc --version`, `.wslconfig` 의 `memory`. image digest 칸은 "해당 없음 (native)" 이다.

### 11.8 출처 ([web], 2026-12-16)

* gsplat v1.5.3 (tag 의 원문을 읽었다): `examples/requirements.txt` (1 행 torch 전제, 4 행 pycolmap fork, 8 행
  `viser`, 14 행 `torchmetrics[image]`, 22–23 행 fused-ssim·fused-bilagrid), `examples/simple_trainer.py` (28–29 행
  torchmetrics import, 33–38 행 gsplat import), `gsplat/cuda/_backend.py` (1–5 행 컴파일을 일으키는 명령, 18–23·79
  행 torch `_jit_compile` 직접 호출, 29–34 행 `MAX_JOBS` 기본 10, 123–142 행 Toolkit 탐색, 162·231–234 행 Toolkit 이
  없으면 `_C` 는 `None`, 첫 컴파일 안내), `gsplat/cuda/_wrapper.py` (12–24 행 backend 의 지연 import),
  `.github/workflows/building.yml` ("Set version" 단계가 release wheel 의 `__version__` 에 `+pt…cu…` 를 붙인다),
  `README.md` (`docs.gsplat.studio/whl` index 와 tag 없는 `git+` 설치 안내), `docs/INSTALL_WIN.md` (같은 index).
  main 의 `gsplat/version.py` 는 `1.6.0` 이었다.
* PyPI 의 JSON metadata: gsplat 1.5.3 (파일은 `py3-none-any` wheel 과 sdist 뿐), torchvision 0.19.1
  (`torch==2.4.1`), torchmetrics 1.9.0 (`image` extra 의 `torchvision>=0.15.1`).
* trainer 의 git 의존성 (requirements 가 고정한 commit 의 원문을 읽었다): fused-ssim
  `328dc9836f513d00c4b5bc38fe30478b4435cbb5` `setup.py` (맨 위 `import torch`, 설치할 때 GPU architecture 감지,
  `pyproject.toml` 없음), fused-bilagrid `90f9788e57d3545e3a033c1038bb9986549632fe` `setup.py` (맨 위 `import torch`,
  `BuildExtension`, `pyproject.toml` 없음), pycolmap fork `cc7ea4b` `pyproject.toml` (`[project]` 만, `setup.py` 없음),
  nerfview `4538024` `pyproject.toml` (`setuptools>=68.0.0`, `[project]`). 네 파일 모두 `pkg_resources` 를 쓰지 않는다.
* torch v2.4.1 `torch/utils/cpp_extension.py` (import 목록과 `pkg_resources` 가 없다는 것, `_find_cuda_home`,
  `_check_cuda_version` 과 그것을 부르는 곳은 `BuildExtension.build_extensions` 뿐이라는 것, `_get_cuda_arch_flags`,
  `_get_build_directory`).
* Microsoft WSL 문서의 원문 저장소 (https://github.com/MicrosoftDocs/WSL, main, learn.microsoft.com 페이지의 원본):
  `WSL/install.md` (관리자 PowerShell, `wsl --install` 뒤 재시작, 사용자 계정), `WSL/setup/environment.md` (Linux
  사용자 이름·비밀번호, `sudo`, `\\wsl$` 경로, `explorer.exe .`), `WSL/troubleshooting.md` (BIOS 의 가상화,
  0x80370102), `WSL/wsl-config.md` (`memory` 기본 50 %, `swap` 기본 25 % 와 GB 올림, `wsl --shutdown`),
  `WSL/filesystems.md` (`/mnt/<drive>`, Linux 파일 시스템에 두라는 권고, `\\wsl$`). 아래 목록의 Microsoft 문서에서
  나온 나머지 사실은 여전히 요약으로만 확인한 것이다.
* Ubuntu 22.04 패키지 (원문 페이지를 열었다): https://packages.ubuntu.com/jammy/python3 (3.10.6),
  https://packages.ubuntu.com/jammy-updates/python3-setuptools-whl (59.6.0-1.2ubuntu0.22.04.3),
  https://packages.ubuntu.com/jammy-updates/python3-pip-whl (22.0.2+dfsg-1ubuntu0.7).
* 아래 문서는 검색 결과의 요약으로만 확인했고 원문 페이지를 열지 못했다.
  * NVIDIA CUDA on WSL User Guide: https://docs.nvidia.com/cuda/wsl-user-guide/index.html (12.x 판:
    https://docs.nvidia.com/cuda/archive/12.2.0/wsl-user-guide/index.html)
  * NVIDIA CUDA 12.4 Installation Guide for Linux: https://docs.nvidia.com/cuda/archive/12.4.0/cuda-installation-guide-linux/
  * Microsoft WSL: https://learn.microsoft.com/en-us/windows/wsl/install,
    https://learn.microsoft.com/en-us/windows/wsl/basic-commands, https://learn.microsoft.com/en-us/windows/wsl/faq
    (다른 드라이브로 옮기기), https://learn.microsoft.com/en-us/windows/wsl/filesystems,
    https://learn.microsoft.com/en-us/windows/wsl/wsl-config, https://learn.microsoft.com/en-us/windows/wsl/disk-space
  * pip 25.3 release (PEP 517 만 남음): https://discuss.python.org/t/announcement-pip-25-3-release/104550
