# Phase 8 — Viewer / Export 계약 (freeze)

구현 **전에** 고정한다. 구현은 같은 단계에서 이 문서 뒤에 이어지고 (§12 C1–C4), 계약이 비어 있던 곳은 §12
구현 기록에 남긴다. 범위·gate 는 [ROADMAP.md](ROADMAP.md) §Phase 8 (`docs/ROADMAP.md:935-945`), 불변식은
ROADMAP §5 의 12 개 (`docs/ROADMAP.md:962-980`) 와 [ARCHITECTURE.md](ARCHITECTURE.md).

**인용 규칙.**
* `minegs/` 아래 코드는 패키지 기준 경로 (`viz/viewer.py:35`), 그 밖은 repo root 기준 (`tests/…`, `docs/…`).
* 코드·테스트·`pyproject.toml`·`.github/` 의 줄 번호는 base `d0792f02` 기준이다. Phase 7 C0 commit `a9d4c99` 는
  문서 4 개만 바꿨으므로 그 commit 에서도 같다.
* 문서 (`docs/ROADMAP.md`·`docs/ARCHITECTURE.md`·`README.md`) 의 줄 번호는 Phase 8 이 시작하는 commit
  `a9d4c99` 기준이다 (§0).
* `viser/…` 는 `/root/venv-minegs/lib/python3.11/site-packages/viser/` (viser 1.1.1) 다. CI 환경이 아니다 (§0 "환경").
* `spz_spec.md:N` 은 C0 작업 노트다 (nianticlabs/spz 의 README·`load-spz.cc`·`load-spz.h`·`splat-types.h`·
  `splat-utils.h` 를 읽은 기록, 저장소 밖, commit SHA 없음 — `spz_spec.md:1-3`). 이 계약이 쓰는 SPZ 사실은
  §5.4 에 옮겨 적어서 노트 없이도 선다.
* `load-spz.cc:N` 은 reference 저장소 nianticlabs/spz 를 **commit `d5abdee9b37c426a0b66b961c3d43b5857a24f4f`
  (2026-11-13)** 에서 읽은 줄이다 (읽기만 했고 빌드·실행하지 않았다). legacy (v1–3) 경로의 근거다 (§5.4.4).
* "probe" 는 repo 를 바꾸지 않은 실행이다 (메모리 안, 또는 scratch 디렉터리).

## 0. 시작 기록 (2026-12-09)

| 항목 | 값 |
|---|---|
| base | `main @ d0792f02c35a034822f0966216b61a5e26d91dd9` (PR #18 merge) |
| branch | `claude/underground-3dgs-project-lfy3au` |
| 선행 commit | `a9d4c99` "Phase 7 C0: multi-epoch change contract freeze" (같은 branch, main 에 없음). 바뀐 파일은 `README.md`·`docs/ARCHITECTURE.md`·`docs/PHASE7_CONTRACT.md`·`docs/ROADMAP.md` 뿐 (`git diff --stat d0792f02 a9d4c99`). **Phase 8 은 이 commit 에서 시작한다** |
| 문서 줄 이동 (base → `a9d4c99`) | ROADMAP Phase 8 절 925 → 935, 그 뒤 +10 (§5 불변식 956–967 → 966–977, §6 change 행 979 → 989). status 행 34 는 그대로. README Phase 8 행 796 → 798. ARCHITECTURE §12 386 → 387, §14 410 → 411, FastAPI 결정 417 → 418 |
| 테스트 수 (base) | 1009 collected (1008 passed, 1 skipped — live RunPod), CPU torch 포함 (`docs/PHASE7_CONTRACT.md:18`) |
| viz 코드 | `viz/viewer.py` (`launch`, layer 4 개), `viz/export.py` (`.splat`·`.spz`), `viz/compare.py` (호출자 없음), `viz/overlay.py`, `cli/viz.py` (`view`·`overlay`·`export`) |
| viz 를 부르는 테스트 | `write_splat`·`overlay` 만 import 한다 (`tests/test_train_ingest_viz.py:25-26`). `.splat` 테스트는 파일 크기만 본다 (`:406-417`). viser 관련은 손으로 만든 오류 메시지 하나 (`tests/test_cli.py:470-478`) |
| `viz` extra | `viser>=0.2.7`, 상한 없음 (`pyproject.toml:47`). `spz`·zstd 는 어느 extra 에도 없다 (`:33-57`) |
| CI | `.[dev,e57]` + CPU torch, Python 3.10/3.11/3.12 (`.github/workflows/ci.yml:14,27,31`). ci.yml 에 `viz`·`viser` 문자열이 없다 |
| 환경 | `/root/venv-minegs` (Python 3.11.18) 에 viser 1.1.1·zstandard 0.26.0 이 2026-12-09 00:31:26 UTC 에 설치됐다 (site-packages mtime, 감사 시작 뒤). 이 환경에서 본 것은 "env" 로 표시하고 CI 증거로 쓰지 않는다 |
| stash | `stash@{0}` (base 아님): `viz/spz.py` (gzip v3 WIP), `tests/test_phase8_spz.py`, 그리고 실데이터 gate 준비 단계의 코드. 그 코드는 증거가 아니다. 그것이 따른 legacy layout 은 reference 를 고정 commit 에서 다시 읽어 이 계약에 옮겨 적었다 (§5.4.4 v3). 복원하면 `train/runner/{base,local,runpod}.py`·`cli/main.py`·`e2e/{runner,stages}.py` 의 줄 번호가 바뀐다. C1 이후는 실제 HEAD 에서 인용한다 |

시작 성숙도 (이 문서가 바꾸지 않는다):
* Phase 0B–6 은 어느 것도 validated 가 아니다 (`docs/ROADMAP.md:24-32`): 0B not validated · 0C G2 DEFERRED /
  NOT VALIDATED · 0D NOT COMPLETE · 1 실제 GPU rendering 미실행 · 2 real E57 G2 NOT RUN · 3 manual acceptance
  DEFERRED, G2 PENDING · 4·5·6 G3 PENDING.
* Phase 7: contract frozen (C0), implementation NOT STARTED (`docs/ROADMAP.md:33`).
* Phase 8 status 행은 "부분 implemented (Viser·export), FastAPI 미착수" (`docs/ROADMAP.md:34`;
  `README.md:798`). §2 Q1 이 이 문구가 과장임을 보인다.

## 1. 목적과 non-goals

**목적.** ROADMAP gate "연구자가 CLI 결과를 시각적으로 검토하고 export 할 수 있을 것"
(`docs/ROADMAP.md:944`) 을 fail-closed 로 채운다.
1. **viewer.** dataset 하나와, 그 dataset 에 **바인딩된** 산출물을 하나의 `LOCAL_METRIC` 장면에 그린다:
   SUCCEEDED run, golden-gate sample, 검증된 surface·`SectionRecord`·chunk plan/set. 표시 전용이다.
   아무것도 측정하거나 판정하지 않는다.
2. **export.** 바인딩된 run 하나의 final model 을 `.ply`·`.splat`·`.spz` 로 내보낸다. 각 export 는
   `export/<export_id>/export.json` provenance 를 가진다 (불변식 9, `docs/ROADMAP.md:974`).
3. **상태 문구.** 실제 기능과 맞춘다 (불변식 11, `docs/ROADMAP.md:976`).

Web application 은 core research gate 가 아니다 (`docs/ROADMAP.md:945`).

**non-goals.** 별도 계약 또는 ARCHITECTURE §14 결정 없이는 열지 않는다.
* FastAPI·multi-user·인증·non-loopback bind·`--host`·share URL. 기록된 필요가 없다 (`docs/ROADMAP.md:942`).
* mesh layer·mesh toggle·mesh export. mesh 를 만드는 코드가 없다 (`eval/surface/tsdf.py:13-19`;
  `eval/surface/mesh.py:12-37` 의 OBJ helper 는 호출자가 없다).
* epoch·before/after·ΔA/ΔV·`ChangeReport`·차이 표시. Phase 7 은 계약만 있고 구현이 없으며
  (`docs/ROADMAP.md:33`), Phase 7 계약 스스로 Phase 8 시각화를 제외한다 (`docs/PHASE7_CONTRACT.md:59`).
* Gaussian 병합·연결·dedup·opacity blending·core crop (layer 든 파일이든), chunk set 단일 export
  (Phase 5 AD-6, `docs/PHASE5_CONTRACT.md:64`).
* Gaussian 중심·init·run PLY 를 surface·section·heatmap 입력으로 쓰는 것 (불변식 8, `docs/ROADMAP.md:973`).
* report 패널: `geometry.json`·`volume.json`·`run_comparison.json`·`execution_comparison.json`·
  `path_comparison.json`·`chunk_run_set.json` 의 수치·`phase2_report.json`. claim badge, viewer 안의
  `check_claim_evidence`.
* human status·validation status 쓰기 (`docs/PHASE2_E57_G2.md:319-320`).
* RUB/RDF 축 변환, SPZ Adobe coordinate-system extension.
* SPZ v4 extension, SH degree 4, `fractionalBits ≠ 12`, 범위 밖 Gaussian 의 drop·wrap.
* PyPI `spz` 패키지. reference 의 압축 바이트 재현.
* `.ksplat`·`.sog`·glTF splat·LOD·streaming.
* frustum image 기본 크기, heatmap 기본 scale, 그 밖의 모든 새 threshold.
* H1 기록 (§9) 없는 외부 viewer 호환 주장.
* `dataset/golden_gate_sfm.py:125` 의 colormap 이중 scale 수정 (별도 수정, §13 #14).

## 2. C0 reality audit (증거 표)

네 영역 (viewer, export, eval artifact, 문서와 코드의 일치) 을 독립 감사했고, 각 답은 별도 verifier 가 다시
확인했다. 반박된 진술은 버렸고, 정정된 것은 정정본을 쓴다.

| Q | 코드 | 발견 | 결정 |
|---|---|---|---|
| Q1 status 문구 vs 실행 | `docs/ROADMAP.md:13-14,34`; `README.md:798`; `tests/test_train_ingest_viz.py:25-26,406-417`; `tests/test_cli.py:470-478`; `.github/workflows/ci.yml:27`; `viz/compare.py:12,20` | §0 의 implemented 는 "코드가 있고 synthetic/unit 에서 동작" 이다. 이 기준을 채우는 viz 코드는 overlay calibrator 와 legacy `.splat` writer 뿐이고, `.splat` 은 크기만 테스트된다. viewer·`write_spz`·`export_run`·compare helper 는 어떤 테스트·CI job 도 실행하지 않는다. CI 는 viz extra 를 설치하지 않는다. `git grep` 결과 `distance_heatmap`·`section_polyline` 은 정의에만 나온다 | C0 에서 status 행을 component 별로 고친다 (§10). 실행된 테스트 없이 implemented 라고 쓰지 않는다 |
| Q2 viewer 입력과 frame | `viz/viewer.py:33-34,38,66-67,89-93`; `core/frames.py:42-57`; `cli/viz.py:16`; `core/pointcloud.py:206` | init 의 frame label 을 보지 않는다. run PLY 는 bare 경로로 받고 label 을 무시한다. TLS 는 `TLS_GLOBAL` 일 때만 변환하고 그 밖의 label (`UNKNOWN`·`SOURCE`·`SFM_INTERNAL`·`BACKEND_INTERNAL`) 은 그대로 그린다. `require_metric_frame` 은 viz 가 쓰지 않는다. help 의 "LOCAL_METRIC or TLS_GLOBAL" 은 강제되지 않는다. probe (stand-in): `UNKNOWN` 라벨 UTM cloud 가 float32 max\|xyz\| 4,012,314.5 m 로 전송되고, viser 1.1.1 (env) 에서는 float16 cast 로 `inf` 가 된다. `SFM_INTERNAL` cloud 도 그려진다 | label 은 기대값과 정확히 같아야 한다. `SFM_INTERNAL` 은 `require_metric_frame` 의 문구로 거부한다 (§5.1) |
| Q3 binding | `viz/viewer.py:21,33-35,66-67,126-130`; `eval/compare/runs.py:173-187,362-370`; `chunks/compose.py:144-154`; `cli/viz.py:27-36`; `dataset/golden_gate.py:265-315`; `core/manifest.py:396-399`; `eval/geometry/evaluate.py:65-66` | run.json 을 읽지 않으므로 FAILED run·다른 dataset 의 run 도 그려진다. 바인딩 패턴은 compare-runs 의 `_check_run` 에 이미 있다 (status, id/hash, `frame_of_outputs`, `require_metric_outputs`). chunk compose 의 `_check_run` 은 status 를 따로 본다. `--golden-gate` 는 `is_file` 만 확인하고 `--tls` 를 조용히 대체한다. report 에는 `dataset_id` (`:267`)·`input_hashes["manifest.json"]` (`:289-290`)·`structural_result` (`:301`) 가 있다. gate 는 report 를 쓴 **뒤에** 실패를 올린다 (`:308-315`). centerline 은 `dataset_dir/file` 에 없으면 조용히 빠진다. `validate_layout` 만 parent fallback 을 허용하고 evaluator 는 `dataset_dir/file` 만 읽는다. server 는 manifest·COLMAP 다음, 나머지 load 전에 만들어진다 (`viewer.py:35`) | binding 정의는 하나 (`check_run_binding`, AD-3). 실패한 golden gate 는 거부하지 않고 banner 와 함께 그린다. centerline 은 evaluator 와 같이 `dataset_dir/file` 만 읽는다. 모든 검증은 viser import 전에 끝낸다 |
| Q4 정밀도 | `viz/viewer.py:41,83,96,135,165`; `viz/export.py:22`; `core/frames.py:60-81`; `dataset/frames.py:161-166`; `viser/_scene_api.py:2113,2157,2731` | float32 cast 6 곳이 `check_float32_safe` 없이 cast 한다. viser 1.1.1 `add_point_cloud` 의 `precision` 기본값은 `"float16"` 이고 splat covariance 는 float16 으로 고정 pack 된다. float16 간격은 1000 m 에서 0.5 m 이고 65504 를 넘으면 `inf` 다. dataset 은 `LOCAL_METRIC` station 을 1000 m 안으로 제한한다. 프로젝트 규칙은 5000 m 이다 (`FLOAT32_SAFE_MAGNITUDE_M`) | display frame = `LOCAL_METRIC`, offset 0. float64 에서 해석한 뒤 `check_float32_safe`, 그 다음에만 cast. point cloud 는 `precision="float32"` (AD-4) |
| Q5 viser API (env 1.1.1) | `pyproject.toml:47,96`; `viz/viewer.py:135`; `viser/_scene_api.py:1092-1104,1107,1171,1465-1473,1680-1692,2674,2694`; `viser/_scene_handles.py:1019-1023`; `viser/_gui_api.py:1128,1423,1548,2002,2346,2478` | viewer 가 부르는 이름은 1.1.1 에 모두 있다. `add_gaussian_splats` 는 "Experimental" 이다. `line_width` 는 deprecated 이고 (`thickness`, `thickness_units="screen"` 으로 바뀜) viewer 가 그것을 넘긴다. pytest 는 `minegs.*` 에 귀속된 `DeprecationWarning` 을 오류로 만든다 (`pyproject.toml:96`). viser 경고 (`stacklevel=2`, shim 경유) 가 `minegs` 에 귀속되는지는 NOT VERIFIED. `add_camera_frustum(image=)`·frustum handle 의 `image` setter·`add_line_segments(points (N,2,3), thickness=)` 가 있다. 0.2.7 하한에서의 API 는 확인하지 않았다 | `viser>=1.1.1,<1.2` (읽은 signature 가 근거, runpod 선례 `pyproject.toml:49`). deprecated kwarg 를 넘기지 않는다. signature guard (§5.6) |
| Q6 network | `viz/viewer.py:35,152`; `viser/_viser.py:1129,1495-1510,1613`; `viser/infra/_infra.py:836-879` | `ViserServer` 의 host 기본값은 `"0.0.0.0"` 이고 viewer 는 port 만 넘긴다. 그래서 장면이 모든 interface 에 인증 없이 열린다. 요청 port 가 쓰이고 있으면 viser 는 다음 port 를 쓰는데 (최대 1000 번), viewer 는 요청 port 를 `localhost` 로 출력한다 (probe: 37097 요청 → 37098 bind, 출력은 37097) | 항상 `host="127.0.0.1"`, `--host` 없음. URL 은 `get_host()`·`get_port()` 로 만든다 (AD-9) |
| Q7 headless·CI | `viz/viewer.py:27-30,153-158`; `cli/viz.py:36`; `tests/test_e2e_gate.py:42` | viser import 는 함수 안에 있어서 stand-in 으로 headless 실행이 된다 (probe). `block` 이면 무한 loop 이고 CLI 는 `block`·`max_points` 를 넘기지 않는다. `launch` 는 handle 을 돌려주지 않는다. repo 의 `importorskip` 패턴은 CI 에서 조용히 skip 한다 | 순수 scene builder + `--describe` (viser 없음), 실제 viser smoke 는 별도 `viz` job (AD-2, §5.6) |
| Q8 성능 | `viz/viewer.py:24,38,66-86,93,161-170`; `viz/export.py:40-44`; `core/frames.py:99-100`; `viser/_scene_api.py:2716-2738` | covariance 와 `.splat` 이 splat 마다 Python loop 를 돈다 (probe: 약 10 µs/splat; 벡터화하면 100k 에 0.04 s, 최대 차이 3.6e-7). `max_points` 는 init·TLS 에만 적용된다. 영 quaternion 은 `FrameError` 로 viewer 전체를 멈춘다. viser 는 splat 마다 32 B 를 보낸다 | 벡터화. 모든 layer 에 같은 cap 과 "k of N" 표시. 영 quaternion 은 load 시점에 거부 (§5.4.1) |
| Q9 eval artifact | `eval/sections/models.py:155,177-202,205-238`; `eval/surface/models.py:70,107-179`; `eval/surface/depth.py:421-485`; `eval/geometry/metrics.py:24-33`; `eval/volume/volume.py:27-70`; `chunks/plan.py:384`; `chunks/compose.py:45-59,364-369` | viz 에는 eval artifact 를 읽는 코드가 없다. 검증기가 있는 것: `SectionRecord` (frame Literal `TLS_GLOBAL`, `check_section_record` 는 identity 만), `SurfaceRecord` (Literal `LOCAL_METRIC`, `check_surface`, `rederive_depth_source`), `ChunkPlanRecord` (`verify_chunk_plan`), `ChunkRunSet` (model sha 또는 None). `GeometryReport` 는 aggregate 뿐이고 id 가 없으며, `VolumeReport` 는 dataset binding 이 없다. report 의 `frame` 필드는 상수다 (`eval/geometry/metrics.py:26`; `eval/volume/volume.py:46`; `eval/compare/runs.py:110`; `chunks/compose.py:75`) | 그리는 artifact 는 검증기를 통과한 surface·section·chunk plan/set 뿐이다. report 패널은 non-goal. report 의 `frame` 문자열로는 아무것도 배치하지 않는다 |
| Q10 section 배치 | `eval/sections/sections.py:91-92,103-140`; `core/centerline.py:77-87`; `eval/sections/models.py:79-80,92-94,280-305`; `eval/sections/build.py:44,267-320`; `viz/compare.py:20-36`; `eval/geometry/evaluate.py:57-70` | `Section.center`·`tangent` 는 어떤 검증기도 보지 않는다 (station grid 는 chainage 만, `_compare_series` 는 면적·radii 만). 둘 다 `frame_at(chainage)` 에서 결정적으로 다시 계산된다. ring 은 bin 중심각에서의 per-bin median 반경으로 만든 star-shaped polygon 이고 표면 slice 가 아니다. `section_polyline` 은 `valid`·`empty_bins` 를 보지 않는다 (probe: `valid=False`, 72 bin 중 36 개가 빈 station 이 73 점짜리 닫힌 ring 이 된다). `raw_cloud` 는 Gaussian 중심 dump 일 수 있고, 그 `point_sha256` 은 원본 PLY 의 `sha256_file` 이다 | 배치는 항상 다시 계산한다. ring 은 valid station 에만 그린다. `raw_cloud` 는 장면에 올린 `--tls` 파일의 digest 와 같을 때만 받는다 (§5.3) |
| Q11 `.splat` | `viz/export.py:17-45` | antimatter15 32 B layout 이다 (probe 의 독립 decoder 와 일치. antimatter15 `convert.py` 와의 동등성은 기억에 근거한 것이다). 정렬은 `np.argsort` 기본 (non-stable). RGB 는 truncation. 영 quaternion 은 NaN → rot byte 0 이 되고 exit 0 으로 끝난다 (probe). 부분 PLY 는 `KeyError` exit 1 | structured dtype 벡터화, `kind="stable"`, non-finite·영 norm 거부, 독립 decoder (§5.4.3) |
| Q12 `.spz` 경로 | `viz/export.py:48-64`; `cli/viz.py:75`; `core/errors.py:25-27`; `pyproject.toml:47` | `import spz` 뒤 `spz.GaussianCloud`·`spz.save_spz` 를 부른다. 이름이 `spz` 인 유일한 PyPI 패키지 (0.0.1, Jackneill, maturin/Rust sdist) 에는 그 이름이 없다: `GaussianSplat`·`.save` 가 있고 rotation 은 `(w, x, y, z)`, alpha 는 inverse-sigmoid 값이다 (sdist `pypkg/spz/spz.pyi:100,145-146,193`). export 는 sigmoid 뒤의 opacity 를 넘기므로 reference 의미로는 sigmoid 가 두 번 걸린다. SH 를 버린다 (`:61`). 기본 형식이 spz 라서 선언된 어떤 extra 로 설치해도 기본 `viz export` 가 exit 4 다. remedy 가 spz 가 없는 `minegs[viz]` 를 안내한다 | 삭제. 저장소 안의 native writer (§5.4.4) |
| Q13 SPZ container | `spz_spec.md:3,9-12,14-47,37,179-202`; `load-spz.cc:141-149,300-414,615-640,797-870,1043-1060` (@`d5abdee`); `.github/workflows/ci.yml:14`; `viser-1.1.1.dist-info/METADATA` | 현재 reference writer 는 v4 를 쓴다: 32 B header + TOC + stream 마다 독립 zstd frame. legacy v1–3 은 파일 전체 gzip 이고 reference loader 가 아직 읽는다 (`load-spz.cc:1057-1060`, version 1–4 허용 `:804`). legacy payload 는 16 B header (`:141-149`) 뒤 positions·alphas·colors·scales·rotations·sh 순서다 (`serializePackedGaussians`, `:615-640`; 읽기 `:858-863`). v3 은 smallest-three rotation (`:337,848`). Python 3.10–3.12 stdlib 에는 zstd 가 없다 (env: `import compression.zstd` 실패). zstandard 는 viser 1.1.1 을 통해 간접으로만 들어온다 | v4 를 native 로 쓰고 `export` extra 에 zstandard 를 명시한다. v3 (gzip, 의존성 없음) 도 native 로 쓴다 — v4 를 못 읽는 도구용 (AD-10) |
| Q14 축 | `docs/ARCHITECTURE.md:79-124,123-124`; `viz/viewer.py:36`; `core/centerline.py:80`; `spz_spec.md:156-177` | `LOCAL_METRIC` 은 `TLS_GLOBAL` 의 translation-only 사본이고, up 축은 계약에 없다. +z 는 code 의 가정이다. SPZ 는 기본으로 RUB 에 저장하고 header 에 좌표계 필드가 없다. spz PLY loader 는 RDF 를 가정한다 | 모든 형식에 축을 그대로 쓰고 export.json 에 선언한다 (AD-11) |
| Q15 run PLY | `train/backends/gsplat.py:515-528`; `core/pointcloud.py:136-137,183-185,206`; `tests/test_gpu_baseline.py:61-63`; `train/runner/local.py:70-72,348`; `train/runner/base.py:201-202,741`; `spz_spec.md:204-208` | `normalize_outputs` 가 backend PLY 를 `point_cloud/` 에 다시 쓴다: binary LE, 모든 property 가 float, upstream 순서, 그리고 format 줄과 element 줄 **사이**에 `comment minegs frame=LOCAL_METRIC`. `final_model` 은 run 기준 상대 경로이고 `outputs` 가 모든 PLY 를 나열한다. `gaussian_count = len(final.xyz)`. `is_gaussian_cloud` 는 `opacity`·`scale_0` 만 본다. `backend_out/ply` 는 comment 가 없어 `UNKNOWN` 으로 읽힌다. spz PLY loader 는 header 줄을 순서대로 요구한다 (노트 §7). comment 허용 여부는 **NOT VERIFIED** | canonical header (comment 없음) + vertex payload 바이트 복사 (§5.4.2) |
| Q16 provenance | `docs/ARCHITECTURE.md:27-28,70-76,325-334`; `core/provenance.py:25-44,47-55,155-184,218-236`; `viz/export.py:39,67-74`; `train/backends/gsplat.py:552-556`; `train/runner/runpod.py:124`; `train/runner/base.py:303` | 문서는 `export/<id>/` 와 `export.json` 을 약속하지만, 코드는 `out_dir/<PLY stem>.<fmt>` 를 `'wb'` 로 쓸 뿐이다. light run 의 final PLY 는 모두 `point_cloud_6999.ply` 라서 같은 out_dir 에서 서로 덮어쓴다. local run 은 model digest 를 기록하지 않는다 (remote 만). `make_id`·`stamp`·`source_asset` 은 있다 | `ExportRecord` (§4.1), write-once·atomic |
| Q17 chunk | `docs/PHASE5_CONTRACT.md:31-34,55-56,64`; `chunks/compose.py:14-15,45-59,364-369`; `train/runner/base.py:233` | chunk K 개 = 독립 run K 개이고 모두 같은 `LOCAL_METRIC` 에 있다. support 가 겹친다. `ChunkEntry.model` 은 `{path (run 기준 상대), sha256 \| None, gaussian_count}` 이고 run_dir 이 없다 | chunk 마다 별도 layer·별도 export. sha 를 교차 확인한다 (§5.3) |
| Q18 change | `docs/ROADMAP.md:33,940,989`; `eval/change/change.py:29,38-39`; `docs/PHASE7_CONTRACT.md:59` | scope 의 "before/after 비교" 는 정의되어 있지 않다. `ChangeReport` 는 ΔA(s) 와 'excavation' 으로 표기된 ΔV 를 담는다. 정확히 before/after heatmap 의 모양이다. base 의 `minegs/viz`·`cli/viz.py` 에는 epoch/change/before/after/diff 가 없다 (`git grep`) | change 표시 없음, lexical guard (AD-8) |
| Q19 사람 status | `docs/PHASE2_E57_G2.md:309-323`; `e2e/report.py:415-416,629-635`; `core/config.py:114-122` | `human_visual_review_status` 는 사람만 바꾼다. report 를 다시 만들면 `pending` 으로 덮어쓴다 | viewer 는 아무 status 도 쓰지 않는다 (AD-1) |
| Q20 문서 drift | `docs/ARCHITECTURE.md:64,387-392,418`; `README.md:5,74`; `viz/viewer.py:1-2`; `cli/viz.py:22,50`; `viz/overlay.py:1-3`; `ingest/common/geometry.py:1-4,95`; `cli/ingest.py:408`; `dataset/golden_gate.py:7-9,46-52,288` | 다음 문구가 실제와 다르다. ARCHITECTURE §12 와 viewer docstring 은 없는 heatmap·section slider 를 말한다. viewer docstring 은 FastAPI 를 'Phase 4' 라고 한다. `cli/viz.py:22` 의 '§26' 은 저장소 안에 대상이 없다. `viz.overlay` 를 '골든 게이트' 라고 부르지만 0C gate 는 `dataset/reprojection` 을 쓴다. ARCHITECTURE:418 은 'Viser → FastAPI' 를 조건 없이 적는다. README:5 는 change 평가를 pipeline 출력으로 적는다. golden-gate report 는 `--tls` 명령을 출력한다 | C0 와 C4 에서 고친다 (§10) |

## 3. Architecture decisions

* **AD-1 viewer 는 표시 전용이다.** 아무것도 측정·판정·승격하지 않는다. viewer 가 쓰는 파일은 선택적인
  `--describe` 결과 (§4.2) 하나다. `phase2_report.json`·golden-gate `report.json`·human status·pass/fail 은
  쓰지 않는다. claim badge 와 승인 버튼은 없다. 근거: implemented ≠ validated (`docs/ROADMAP.md:13-14`),
  사람만 status 를 쓴다 (`docs/PHASE2_E57_G2.md:319-320`).
* **AD-2 순수 scene builder + 얇은 adapter.** `viz/scene.py` 의 `build_scene` 은 viser 를 import 하지 않는다.
  모든 load·binding·frame·float32·cap 을 처리하고 `SceneDescription` 과 배열을 돌려준다.
  `viz/viser_adapter.py` 는 그것을 그대로 그릴 뿐이다. viser 는 검증이 끝난 뒤에만 import 한다. 그래서 데이터
  거부 (exit 2) 가 viser 없음 (exit 4) 보다 먼저다.
* **AD-3 "바인딩됨" 의 정의는 하나다.** compare-runs 의 `_check_run` (`eval/compare/runs.py:173-187`) 을 공개
  `check_run_binding` 으로 올린다. 동작·메시지는 그대로이고 compare-runs 는 계속 그것을 부른다. viewer 와
  export 는 그 위에 model 검사 (§5.1) 를 더한다. chunk compose 의 binding (`chunks/compose.py:144-154`) 은
  그대로 둔다.
* **AD-4 display frame 은 `LOCAL_METRIC`, offset 0 이다.** `LOCAL_METRIC` 이 이미 재중심된 translation-only
  frame 이다 (`docs/ARCHITECTURE.md:123-124`). 두 번째 offset 을 두면 화면 좌표가 모든 `LOCAL_METRIC` artifact
  와 달라진다. 모든 배열은 float64 에서 해석하고 `check_float32_safe` (5000 m, `core/frames.py:62,70-81`) 를
  통과해야 cast 한다. point cloud 는 `precision="float32"`. splat covariance 의 float16 은 viser 1.1.x 에
  고정이고 (`viser/_scene_api.py:2731`) display 전용으로 기록한다 (§13 #5).
* **AD-5 frame label 은 정확히 기대값이어야 한다.** 기대값이 아니면 거부한다. `SFM_INTERNAL` 은
  `require_metric_frame` 의 문구로 거부한다. Frame enum 은 `SOURCE`·`SFM_INTERNAL`·`TLS_GLOBAL`·`LOCAL_METRIC`·
  `BACKEND_INTERNAL` (`core/frames.py:23-34`) 이고 `read_ply` 의 기본값은 `UNKNOWN` (`core/pointcloud.py:206`)
  이다. report 의 `frame` 문자열로는 아무것도 배치하지 않는다.
* **AD-6 Gaussian 을 병합하지 않는다** (Phase 5 AD-6). chunk run 마다 별도 layer, 별도 export 다. 겹침에는
  고정 banner 가 붙는다. set 단위 파일은 없다.
* **AD-7 Gaussian 중심은 surface 가 아니다** (불변식 8). surface·heatmap·section 의 입력은 검증된
  `SurfaceRecord`, `TLS_GLOBAL` 로 라벨된 TLS 파일, 검증된 `SectionRecord` 뿐이다. `raw_cloud` section 은
  장면의 TLS 파일 digest 에 묶일 때만 받는다. run layer 는 "Gaussian splats, not a surface" 로 라벨한다.
* **AD-8 change·merge·validation 문구가 없다.** word-boundary lexical guard (§5.3.4) 가 장면 문자열과 viz
  `--help` 를 검사한다. 예외는 짧은 whitelist 의 고정 부정 상수뿐이다. `ChangeReport`·`eval change` 출력은
  load 하지 않는다.
* **AD-9 loopback 만.** `ViserServer(host="127.0.0.1")` 이고 `--host` 는 없다. 원격 사용은 검증하지 않은 SSH
  port-forward 안내 한 줄뿐이다. non-loopback 은 기록된 필요와 함께 PO 결정 (§13 #2).
* **AD-10 export 형식.** 기본 형식은 없다. `.ply` 는 canonical header + payload 바이트 복사, `.splat` 은
  antimatter15, `.spz` 는 native v4 (zstd, 기본) 또는 `--spz-version 3` 의 native v3 (legacy gzip, 표준
  라이브러리만). v3 layout 은 reference `load-spz.cc` 를 고정 commit `d5abdee` 에서 읽어 §5.4.4 에 기록했다.
  두 version 의 stream 내용 (양자화) 은 같고 container 만 다르다. PyPI `spz` 경로는 삭제한다. 우선 형식
  ("primary") 은 없다.
* **AD-11 축은 그대로 쓴다.** 회전·뒤집기·재중심·scale 이 없다. export.json 이 source frame, 계약에 없는 up 축,
  형식별 reader 가정 (spz RUB, spz PLY loader RDF) 을 선언하고 `T_tls_from_local` 을 기록한다.
* **AD-12 export provenance.** `export/<export_id>/export.json` (`ExportRecord` 1.0). write-once 이고,
  `<export_id>.partial/` 에서 만든 뒤 export.json 을 마지막에 쓰고 디렉터리를 rename 한다. parents 는 실제로
  읽은 것뿐이다.
* **AD-13 optional 의존성.** `viz = ["viser>=1.1.1,<1.2"]`, 새 extra `export = ["zstandard>=0.26,<1"]`.
  core CI 가 export extra 를 설치하고 Phase 8 테스트는 skip 하지 않는다. viser 테스트는 별도 `viz` job 에서
  `MINEGS_REQUIRE_VIZ=1` 로 돈다.
* **AD-14 gate 셋.** G1 (CI, 구조) 은 "implemented + structurally tested" 만 준다. H1 (사람, 실데이터 불필요)
  은 외부 viewer 가 파일을 여는지 관찰해 기록한다. G2 (사람, 실데이터) 는 ROADMAP §2 의 G2 정의
  (`docs/ROADMAP.md:44`) 를 따른다. 사람 기록은 `docs/PHASE8_ACCEPTANCE.md` 에 PR 로만 남는다.
* **AD-15 golden-gate report 에 key 하나를 더한다.** `tls_sample_sha256` 이다. 기존 key 는 바뀌지 않는다
  (§4.3). Phase 0C artifact 의 additive 변경이므로 ARCHITECTURE §14 에 기록한다.
* **AD-16 범위에는 우선순위가 있다.** C1 > C2 > C3a > C3b (surface > sections > chunk > heatmap) 이다 (§12.1).
  이번 단계에 들어가지 않은 항목은 merge 전에 문서·help·status 에서 지우거나 NOT IMPLEMENTED 로 적는다
  (불변식 11).

## 4. Records

### 4.1 `ExportRecord` (schema 1.0, `export/<export_id>/export.json`, 새로 만든다)

위치: 기본은 `<dataset_dir>.parent/export/<export_id>/` 이다 (run 기본 위치
`dataset_dir.parent/runs/` 와 같은 규칙, `train/runner/base.py:303`; `docs/ARCHITECTURE.md:70-76`).
`--out-root DIR` 이면 `DIR/<export_id>/`. `export_id = make_id("export")` (`core/provenance.py:218-220`).

```
schema_version "1.0", export_id, created_at,
purpose: "distribution only; minegs evaluation never reads exports",
dataset: {dataset_id, dataset_hash (지금 다시 계산, run 의 값과 같아야 함), manifest_sha256},
run: {run_id, run_dir (절대), run_record_sha256 (export 시점 run.json), status, profile (name),
      runner, real_gpu_training (real_gpu_evidence), chunk (RunRecord.chunk 사본 | null),
      final_model (run 기준 상대), source_sha256, source_size_bytes, source_payload_sha256,
      gaussian_count_file, gaussian_count_run_json (| null), sh_degree, property_names,
      antialiased_witnesses: [{source, value}]},
chunk_set: {chunk_set_id, plan_id, plan_digest, entry_model_sha256} | null   (--chunk-set 를 읽었을 때만)
frame: "LOCAL_METRIC", unit: "m",
transforms_applied: [],                       (위치를 옮기거나 돌리거나 scale 하지 않는다)
T_tls_from_local: 4x4 (manifest 값),
axes: {source_frame: "LOCAL_METRIC (translation-only copy of the declared TLS_GLOBAL axes)",
       up_axis: "not contracted", handedness: "not contracted", conversion: "none",
       reader_assumption: {spz: "RUB (spz reader storage default)",
                           ply: "RDF (spz reference PLY loader)", splat: "none declared"}},
files: [{path (상대), format: ply|splat|spz, format_version, sha256, size_bytes, gaussian_count,
         sh_degree_written, flags (spz), encoding {...}, losses [{name, count | null, note}],
         roundtrip {decoder, count_equal, per_attribute_max_abs_error, within_format_quantum}}],
compatibility: {supersplat: "NOT_VERIFIED", antimatter15_viewer: "NOT_VERIFIED",
                spz_reference_loader: "NOT_VERIFIED"},
notes: ["gsplat antialiased mode <-> spz FlagAntialiased equivalence: NOT VERIFIED",
        ".ply and .splat cannot carry the antialiased flag", (chunk run 이면) 고정 chunk 문구],
claims: [],
provenance: stamp(parameters, parents=[dataset_id, run_id] (+ chunk_set_id, plan_id 는 읽었을 때만),
                  assets=[source_asset(final_model), source_asset(run.json)],
                  tools={"zstandard": <version>} (spz 를 썼을 때))
```

* 디렉터리마다 `--format` 하나당 파일 하나이고 이름은 `<run_id>.<ply|splat|spz>` 다 (PLY stem 아님, Q16).
* `encoding` (spz): `version`, `fractional_bits` 12, `color_scale` 0.15, `sh1_bucket` 8, `sh_rest_bucket` 16,
  `zstd_level` (`zstandard.ZstdCompressor()` 기본값을 기록한다. 0.26.0 에서는 3, zstandard
  `backend_cffi.py:1809`). (splat): `sort_key`, `sort_kind: "stable"`, `colour_rule: "truncate"`.
  (ply): `header: "canonical, no comment"`, `payload: "verbatim"`.
* `losses`: f_rest 제거 (splat), 속성별 byte clamp 수, 양자화 간격 (위치 1/4096 m, scale 1/16 log, alpha·colour·
  rotation·SH), SH degree in/out.
* `gaussian_count_file ≠ gaussian_count_run_json` (뒤가 null 이 아닐 때) 이면 거부한다.
* 원본 digest 는 export 시점에 계산한다. local run 은 model digest 를 기록하지 않는다 (`train/runner/runpod.py:124`
  는 remote 만).
* 평가 parent 는 넣지 않는다. export 는 eval artifact 를 읽지 않는다 (선례: `eval/sections/build.py:121-133`
  는 읽은 것만 parent 로 둔다).

**write-once·atomic.** `<root>/<export_id>.partial/` 에 파일을 쓴다. 각 파일을 in-repo decoder 로 다시 읽어
검증한 뒤 export.json 을 **마지막에** 쓰고, `<export_id>/` 로 rename 한다. 대상이 이미 있으면 거부한다. 처리된
거부에서는 `.partial` 을 지운다. crash 로 남은 `.partial` 은 export 가 아니다 (`verify-export` 거부).

**`minegs viz verify-export DIR`.** export.json 을 load 하고, 모든 파일을 다시 hash 하고, decoder 로 decode
하고, 개수를 비교한다. export.json 이 없는 디렉터리와 `.partial` 디렉터리는 거부한다. run·dataset 을 다시
검증하지는 않는다고 출력한다.

### 4.2 `SceneDescription` (schema 1.0, `viz view --describe OUT.json` 일 때만 쓴다)

stdout 에 JSON 을 내지 않는다. rich console 출력과 섞이기 때문이다 (`cli/_common.py:58-65`). `OUT` 이 이미
있으면 거부한다. 배열은 저장하지 않고 개수와 digest 만 저장한다. 사람 검토 기록은 이 파일의 sha256 을
인용한다 (§9).

```
schema_version "1.0", dataset {dataset_id, dataset_hash},
display {frame: "LOCAL_METRIC", offset: [0,0,0], up: "+z (assumed; not part of the frame contract)",
         point_precision: "float32", splat_covariance_precision: "float16 (viser 1.1.x, fixed)"},
banners [고정 상수, §5.3.4], legend {camera_roles: {train, test, holdout_excluded, other: count}},
layers [{name, kind, sources [{path, sha256}], bindings {run_id | surface_id | section_id |
         chunk_id | plan_id | golden_gate ...}, frame_in, transform ("identity" | "T_local_from_tls"),
         total, shown, selection ("all" | "uniform, seed 0"), labels [], notes []}],
golden_gate {sample_digest: "verified" | "not digested by its report"} | null,
verbatim {golden_gate: {structural_result, structural_problems, real_data_validation_status} | null,
          ids, paths}    (입력에서 그대로 옮긴 값. 문구 guard 대상 아님, §5.3.4),
centerline {declared: bool, file, frame} , not_loaded [이유와 함께 빠진 것],
provenance (stamp, parents = 읽은 id 들)
```

### 4.3 golden-gate `report.json` (Phase 0C artifact, additive)

* 새 key `tls_sample_sha256` = 쓴 sample 의 `sha256_file` 이다 (sample 은 `dataset/golden_gate.py:265` 에서
  쓴다). 기존 key 는 바뀌지 않는다. report 는 plain dict JSON 이고 (`:309`), 읽는 쪽은
  `tests/test_golden_gate.py:67,161` 와 `tests/test_e2e.py:426-428` 다.
* `"viser"` 명령 (`:288`) 은 `minegs viz view {ds} --golden-gate {out}` 로 바뀐다. 기존 `--tls` 형식은 §5.1 에서
  거부된다.
* viewer 는 key 가 있으면 sample 과 대조하고, 없으면 (이전 report) layer 에 "sample not digested by its report"
  라고 라벨한다.
* golden-gate 테스트를 갱신하고 ARCHITECTURE §14 에 기록한다 (AD-15).

### 4.4 `docs/PHASE8_ACCEPTANCE.md` (C4, 사람이 PR 로 채운다)

* H1 표: date, reviewer, export_id, file sha256, format, tool + version/commit/URL, loads Y/N, count shown,
  observed up axis, screenshot paths, notes.
* G2 표: date, reviewer, dataset_id/hash, run_ids, SceneDescription sha256, §10 체크리스트와 0C G2 Viser 항목마다
  pass/fail/notes, export_ids.

### 4.5 쓰지 않는 것

viewer 는 `--describe` 말고는 파일을 쓰지 않는다. 다음은 Phase 8 의 어떤 코드도 쓰지 않는다:
`phase2_report.json`, golden-gate report 의 status 필드, `human_visual_review_status`,
`real_data_validation_status`, eval artifact, review 기록.

## 5. 규칙

### 5.1 binding 과 frame

**dataset.** viewer 는 `Manifest.load_dataset(ds)` (strict) 로 연다. export 는 compare-runs 처럼
`strict_layout=False` 로 연다 (`eval/compare/runs.py:364-366`). `dataset_hash = sha256_tree(ds,
DATASET_HASH_PATTERNS)` (`train/runner/base.py:33-44`) 는 한 번 계산해 모든 binding 에 쓴다. 입력 경로가 없으면
명시적으로 `ContractError` 다 (`FileNotFoundError` traceback 이 아니다).

**run** (`--run RUN_DIR`, 반복 가능 / `viz export RUN_DIR`):
1. `run.json` 이 없으면 거부한다. 있으면 `load_record` (`train/runner/base.py:1029-1033`).
2. `check_run_binding` (AD-3): status SUCCEEDED · `dataset_id`·`dataset_hash` 가 지금의 dataset 과 같음 ·
   `frame_of_outputs == "LOCAL_METRIC"` · `require_metric_outputs` (`eval/surface/render.py:453-481`).
3. model 은 `rec.final_model` 하나다. null 이 아니고, `rec.outputs` 에 있고, 경로가 `run_dir/point_cloud/`
   안으로 해석되고 (`..` 와 symlink 로 밖에 나가면 거부), 파일이 있어야 한다. `backend_out/` 과 중간 step PLY 는
   받지 않는다.
4. PLY 의 frame comment 는 정확히 `LOCAL_METRIC` 이다.
5. Gaussian property 계약 (§5.4.1) 을 지켜야 한다. Gaussian 이 아닌 final model 은 거부한다.
6. vertex 수 == `rec.gaussian_count` (null 이 아닐 때; `train/runner/base.py:741` 이 final PLY 에서 정한다).

여러 run 은 모두 같은 dataset 에 바인딩되어야 하고 각자 layer 하나가 된다.

**golden gate** (`--golden-gate DIR`):
* `report.json` 과 sample 파일이 있어야 한다.
* `report.dataset_id == manifest.dataset_id`.
* `report.input_hashes["manifest.json"] == sha256_file(ds/manifest.json)`.
* sample 의 PLY label 은 `LOCAL_METRIC`.
* `tls_sample_sha256` 가 있으면 그것과 같아야 한다.
* `structural_result`·`structural_problems`·`real_data_validation_status` 는 그대로 보인다.
* `structural_result == "fail"` 이어도 **거부하지 않는다.** gate 는 사람이 보라고 증거를 먼저 쓴다
  (`dataset/golden_gate.py:308-315`). 그래서 fail banner 와 함께 그린다.
* `--tls` 와 함께 주면 `ContractError` 다 (조용히 대체하지 않는다).

**frame** (기대값이 아니면 거부. 판정은 `if label != expected: require_metric_frame(label, what); raise
FrameError(...)` 순서다 — `SFM_INTERNAL` 은 자기 문구로, metric 이지만 다른 label 은 기대값을 이름 붙여):

| 입력 | 기대 label | 처리 |
|---|---|---|
| `init_points.ply` | `LOCAL_METRIC` | 아니면 거부하고 `--no-init` 을 안내한다. `--no-init` 이면 layer 가 없고 그 사실을 적는다. 비 chunk staging (`train/staging.py:274`, `UNKNOWN` 허용) 보다 엄격한 표시 규칙이다. 모든 빌더는 `LOCAL_METRIC` 을 쓴다 (`dataset/materialize.py:273,674`; `dataset/from_sfm.py:305-310`; `core/synthetic.py:219-220`) |
| run final model | `LOCAL_METRIC` | run.json 의 `frame_of_outputs` 검사에 더해 |
| `--tls` | `TLS_GLOBAL` | manifest `T_local_from_tls` 로 float64 에서 옮긴다. `LOCAL_METRIC` 파일은 dataset 에 묶을 수 없으므로 거부하고 `--golden-gate` 를 안내한다 |
| golden-gate sample | `LOCAL_METRIC` | 위 binding 으로 묶인다 |
| surface points | `SurfaceRecord.frame` (Literal `LOCAL_METRIC`) | `check_surface` |
| section rings | `SectionRecord.frame` (Literal `TLS_GLOBAL`) | `TLS_GLOBAL` 에서 만들고 float64 에서 옮긴다 (§5.3.2) |
| centerline | manifest `centerline.frame` (Literal) | `TLS_GLOBAL` 이면 옮긴다 |
| camera pose | dataset 계약상 `LOCAL_METRIC` | `colmap_io.read_model(sparse/0)` |

**centerline.**
* evaluator 처럼 `dataset_dir/<manifest.centerline.file>` 만 읽는다 (`eval/geometry/evaluate.py:65-66`). 선언됐는데
  거기 없으면 거부한다 (`validate_layout` 의 parent fallback, `core/manifest.py:396-399` 는 따르지 않는다).
* 선언이 없으면 장면이 "no centerline declared: no chainage, no holdout bands, no sections" 라고 말한다. 이때
  `--sections`·`--chunk-plan`·holdout 영역 heatmap 은 거부한다.

### 5.2 float32 안전

* display frame 은 `LOCAL_METRIC`, offset `[0,0,0]` 이고 `SceneDescription.display` 에 기록한다.
* 모든 배열은 float64 에서 `LOCAL_METRIC` 으로 해석한다: init, splat 중심, TLS, golden-gate sample, surface,
  ring, centerline, frustum 위치, marker, heatmap 점. 그 다음 `check_float32_safe(arr, f"layer {name}")` 를
  통과해야 float32 로 cast 한다. 실패하면 `FrameError` (exit 2) 이고 layer 이름을 말한다. 새 상수는 없다.
* 모든 `add_point_cloud` 는 `precision="float32"` 를 받는다. viser 1.1.1 의 기본값은 float16 이다
  (`viser/_scene_api.py:2113`).
* splat covariance 는 float64 에서 벡터화해 계산하고 (R·S·S·Rᵀ) 넘긴다. viser 가 float16 으로 pack 하는 것은
  display 전용이고 범례와 `SceneDescription` 에 적는다. 이 손실에 대해서는 PO acknowledgement 를 받는다 (§13 #5).
  viewer 안에서 측정하는 것은 없다.
* up 은 `set_up_direction("+z")` 를 유지하고 "+z up assumed (not part of the frame contract)" 로 라벨한다.
* `TLS_GLOBAL` 파일 중 hop 뒤에 5000 m 를 넘는 부분이 있으면 파일 전체를 거부한다 (crop 은 viewer 밖의 일, §13 #13).

### 5.3 layer 와 그리지 않는 것

#### 5.3.1 기본 layer

| layer | 내용 | 라벨·주석 |
|---|---|---|
| cameras | `sparse/0` image 마다 frustum 하나. 역할별 색과 범례: train (`train_images()`), test (`test_images()`), holdout-excluded (`split.train_groups` 의 구성원 중 `train_images()` 가 뺀 것), other (`core/manifest.py:280-293`) | 범례에 역할별 개수. camera picker (GUI dropdown) 로 고른 image 하나를 dataset `images/` 에서 읽어 GUI 이미지 (`gui.add_image`) 와 그 frustum (`handle.image`) 에 붙인다. 일괄 texture 와 downscale 기본값은 없다 |
| init | init points | `k of N` |
| `runs/<run_id>` | run 마다 `add_gaussian_splats` layer 하나. 절대 이어 붙이지 않는다 | run_id, profile, (있으면) chunk binding, "Gaussian splats, not a surface; view-independent DC colour" |
| tls / golden-gate sample | `TLS_GLOBAL` 파일 (옮긴 것) 또는 바인딩된 sample | 출처, golden-gate status 그대로, digest 상태 |
| centerline | chainage 가 정의된 직선 polyline 그대로 (`add_line_segments`, 꼭짓점 = `Centerline.vertices` 를 옮긴 것). Catmull-Rom 은 쓰지 않는다 (`viz/viewer.py:134-136` vs `core/centerline.py:58-68`) | `thickness=3.0, thickness_units="screen"` (base `line_width=3` 의 1.1.1 등가, `viser/_scene_api.py:1465-1473`) |
| holdout | `split.geometry_holdout.chainage_ranges_m` 을 polyline 위의 band 로 | "holdout (not trained)" |
| scrubber | slider (기존 step 0.5 m, `viz/viewer.py:139`). marker 위치 = `point_at(s)` | s, holdout 안인지, 그리고 load 한 `SectionRecord` 마다 가장 가까운 station (\|Δs\| 최소, 동률은 작은 chainage) 의 `valid`·`empty_bins`·`area_m2` 를 "as recorded, not re-derived" 로 보인다. 그 ring 을 강조한다 |
| info | dataset_id, `dataset_hash[:12]`, offset 0, up 주석, layer 별 `k of N`, banner | §5.3.4 |

* `--max-points` (기존 기본 1,000,000, `viz/viewer.py:24`) 는 splat 을 포함한 모든 point·splat layer 에 같게
  적용된다. 규칙은 `PointCloud.subsample` 과 같다 (uniform, seed 0, `core/pointcloud.py:101-105`). 줄인
  layer 는 모두 "showing k of N (uniform, seed 0)" 을 단다.
* 기존 표시 상수 (point size, frustum scale 0.3, marker radius 0.15, 색) 는 표시 상수이고 threshold 가 아니다.

#### 5.3.2 검증된 artifact layer (C3b, 우선순위 순)

**surface** (`--surface DIR`):
* `find_surface`·`load_surface`·`check_surface(rec, points, dataset_id, dataset_hash)`
  (`eval/surface/models.py:107-179`) 를 통과한 점만 그린다.
* 라벨: `rederive_depth_source(surface, ds)` (`eval/surface/depth.py:421-485`) 가 None 이면 "depth_source
  re-derived: minegs_render", 아니면 "depth_source not re-derived: <이유>". "claim-capable" 이라는 말은 쓰지 않는다.
* Gaussian PLY 는 이 경로로 들어올 수 없다 (`surface.json` 이 필요하다).

**sections** (`--sections JSON`, 반복 가능):
* `load_section_input` 이 record 를 돌려줘야 한다. bare `SectionSeries` (rec None) 는 거부한다.
* `check_section_record(rec, dataset_id, dataset_hash, ds, manifest, axis)` 를 부른다. `axis` 는 eval sections 가
  자를 때 쓰는 바로 그 `TLS_GLOBAL` 축이다 (`load_dataset_and_centerline`, `eval/geometry/evaluate.py:57-70`;
  `cli/eval_cmd.py:337`).
* **배치는 항상 다시 계산한다.** `T = axis.frame_at(chainage_m)` (float64). ring 꼭짓점 k =
  `T.apply([0, r_k·cos θ_k, r_k·sin θ_k])` 이고 θ_k 는 bin 중심 `(k + 0.5)·2π/n` 이다 (`eval/sections/sections.py:91-92,107,114`).
  그 다음 `TLS_GLOBAL → LOCAL_METRIC` (float64). 저장된 `center`·`tangent` 는 배치에 쓰지 않는다. 다시 계산한 값과의
  편차 (m, deg) 는 정보로만 보인다 (threshold 없음, §13 #10).
* valid station 만 ring 이 된다. invalid station (`valid=False`, `area_m2=None`) 은 centerline 위에 "unobserved"
  marker 를 두고, gap 을 가로질러 선을 긋지 않는다.
* valid ring 의 빈 bin 은 면적이 쓴 것과 같은 원형 보간 (`eval/sections/sections.py:125-128`) 으로 그리고,
  "interpolated bin" 이라는 다른 색으로 표시한다.
* 라벨: section_id, `source.kind`, interval, thickness, angle_bins, "derived polygon: per-bin median radius about
  the reference axis (star-shaped approximation)", "identity-checked; areas as recorded, not re-derived".
* `source.kind == "raw_cloud"` 는 `source.point_sha256 == sha256_file(--tls 파일)` 일 때만 받는다. `point_sha256`
  은 원본 PLY digest 다 (`eval/sections/build.py:44`). `--tls` 가 없거나 (`--golden-gate` 포함) 다르면 거부한다.
  Gaussian 중심 dump 를 막기 위해서다 (`eval/sections/models.py:79-80`).

**chunk** (`--chunk-plan PLAN [--chunk-set JSON]`):
* chunk run 은 언제나 자기 layer 이고 `RunRecord.chunk` (chunk_id, plan_id, core/support) 로 라벨한다.
* `--chunk-plan`: `verify_chunk_plan(ds, PLAN)` (`chunks/plan.py:384`). 모든 `--run` 은 그 plan 의 chunk run
  이어야 한다 (`rec.chunk.plan_digest == plan.plan_digest`, `chunk_id ∈ plan`). 같은 chunk 를 두 번 주거나 비
  chunk run 을 섞으면 거부한다. core·support band 를 그리고, run 이 없는 plan chunk 는 "no run loaded" band 로
  그린다.
* `--chunk-set` (`--chunk-plan` 필요): `dataset_id`·`dataset_hash` 가 지금과 같고, `plan_id`·`plan_digest` 가 검증한
  plan 과 같고, 각 run 의 `run_id` 가 같은 chunk_id 로 `chunks[]` 에 있어야 한다. `entry.model.sha256` 은 null
  이 아니고 `sha256_file(run_dir/final_model)` 과 지금 같아야 한다 (`chunks/compose.py:364-369`).
  `chunk_run_set.json` 의 수치 (coverage·seam·evaluation) 는 보이지 않는다.
* chunk run 이 둘 이상이면 고정 chunk banner 를 단다 (§5.3.4).

**heatmap** (`--heatmap-max-m M`, 마지막 우선순위):
* 필요한 것: 검증된 `--surface` 와 `TLS_GLOBAL` `--tls`. golden-gate sample·run PLY·Gaussian 중심·init 은 받지 않는다.
* 계산: surface 점을 float64 에서 `TLS_GLOBAL` 로 옮긴다. 두 방향 모두 계산한다: surface→TLS (surface 점 위)
  와 TLS→surface (TLS 점 위). `nn_distances(query, reference, max_dist=M)` (`eval/geometry/metrics.py:36-42`)
  를 쓴다. 각 방향은 별도 layer 다.
* 영역: 기본은 manifest holdout 범위다. 축에 투영해 자르는 방식은 geometry gate 와 같다
  (`eval/geometry/evaluate.py:217-226`). holdout 이 선언되지 않았으면 거부한다. `--heatmap-all-chainage` 는 영역을
  넓히고 "includes trained geometry" 라벨을 단다.
* `M` 은 **필수**이고 기본값이 없다. 범례에 보인다. `M` 을 넘는 점 (`inf`) 은 "beyond scale" 색과 개수로 보인다.
* query 쪽은 display cap 으로 줄일 수 있지만 reference 쪽은 항상 전체다.
* 라벨: "view-time recomputation from verified inputs; not the GeometryReport; no claim".
* 구현되지 않으면 이 규칙을 계약에 남기고 문서는 heatmap 을 NOT IMPLEMENTED 로 적는다 (AD-16).

#### 5.3.3 그리지 않는 것

mesh layer · `ChangeReport`·ΔA·ΔV · 이어 붙이거나 병합한 splat · report 의 저장된 `claim`·`frame`·
`supports_accuracy_claim` 문자열로 정한 색·badge · better/worse 색 · 다른 dataset 에 바인딩된 어떤 것 · invalid
section ring · `backend_out/` PLY · `points3D` (COLMAP pose 는 `read_model` 그대로 읽는다. 더 빠른 pose 전용 parser
는 non-goal).

#### 5.3.4 문구 guard

* 테스트 하나가 `SceneDescription` 의 모든 문자열 (layer name, label, note, legend, banner) 과 `viz view`·
  `viz export`·`viz verify-export`·`viz overlay` 의 `--help` 를 검사한다. 패턴은 대소문자 무시, word boundary 다:
  `\bbefore\b`, `\bafter\b`, `\bepochs?\b`, `\bchang(e|es|ed|ing)\b`, `\bdiffs?\b`, `Δ`, `\bexcavat\w*`,
  `\bmerg(e|ed|es|ing)\b`, `\bvalidat(e|ed|es|ion)\b`. "different" 같은 말은 걸리지 않는다.
* 검사 대상은 minegs 가 만드는 문자열이다. 입력에서 그대로 옮긴 값 (id, 경로, golden-gate `structural_problems`·
  `real_data_validation_status`) 은 `SceneDescription` 의 `verbatim` 필드에 따로 담고 검사하지 않는다. 화면에서는
  "as recorded by <artifact>" 라벨과 함께 보인다.
* 예외는 `viz/wording.py` 의 고정 부정 상수뿐이고, C4 hostile review 가 그 목록을 확인한다. 제안 문구 (C4 에서
  고정):
  * `DISPLAY_ONLY` = "Display only: nothing shown here is a measurement or an accuracy claim, and no change between
    captures is shown (the viewer does not show change)." (PO 결정 2026-12-13)
  * `CHUNK_OVERLAP` = "K chunk models are shown as separate layers; their support regions overlap, so an
    overlapping stretch shows two reconstructions. Nothing is merged, deduplicated or cropped (Phase 5 AD-6)."
  * `SAME_DATASET_RUNS` = "Separate runs of one dataset, side by side. No comparison verdict."
* 같은 dataset 의 여러 run 을 "before/after" 라고 부르지 않는다. compare-runs 는 같은 dataset 의 configuration
  비교이고 verdict 가 없다 (`eval/compare/runs.py:49-55`).

### 5.4 export 형식

공통: 입력은 §5.1 로 바인딩된 run 이다. `--format` 은 **필수**이고 반복 가능하며 기본값이 없다. 개수는 같아야
한다 (subsample·crop 없음).

#### 5.4.1 `load_gaussians(path) -> GaussianSet` (viewer 와 모든 형식이 공유)

`export.gaussian_attributes` (`viz/export.py:17-29`) 를 대체한다. 요구 조건:
* 첫 줄 `ply`, `format binary_little_endian 1.0`, `element vertex N` 하나 (N > 0).
* 다른 element·list property 없음. 모든 vertex property 는 `property float`.
* comment 는 minegs frame comment 하나만 허용한다 (`core/pointcloud.py:184`). 그 밖의 comment 는 거부한다.
* 이름: 필수 `x,y,z, f_dc_0..2, opacity, scale_0..2, rot_0..3`. `f_rest_0..f_rest_{n-1}` 은 n ∈ {0, 9, 24, 45}
  (SH degree d 에서 n = 3·((d+1)² − 1)). 선택 `nx,ny,nz`. 그 밖의 property 는 거부한다.
* 모든 값이 finite 이고 모든 quaternion 의 norm 이 0 이 아니다 (정확히 0 이면 거부, tolerance 없음).
* 실패하면 `ContractError` (exit 2) 이고 처음 걸린 index 를 말한다. `KeyError`·NaN byte 는 생기지 않는다.

`GaussianSet` 은 원본 값을 그대로 담는다: float32 배열 (logit opacity, log scale, wxyz `rot_0..3`, `f_dc`,
channel-major `f_rest`), float64 xyz, property 순서, header 끝 offset. 각 소비자가 자기 encoding 을 만든다.

#### 5.4.2 `.ply` (canonical header + payload 복사)

* header 는 `ply` / `format binary_little_endian 1.0` / `element vertex N` / 원본 property 줄을 원본 순서대로 /
  `end_header`, LF 줄 끝이다. **comment 줄은 없다.** minegs comment 는 format 줄과 element 줄 사이에 있는데
  (`core/pointcloud.py:183-185`), spz reference PLY loader 는 header 줄을 순서대로 기대한다 (`spz_spec.md:206`).
  comment 를 허용하는지는 NOT VERIFIED 이다.
* vertex payload (`end_header\n` 뒤 N × 4 × property 수 바이트) 는 바이트 그대로 복사한다. 원본 파일 sha256 과
  payload sha256 을 둘 다 기록하고, `payload_sha256(out) == payload_sha256(source)` 를 단언한다.
* frame 은 export.json 에 있다. minegs `read_ply` 는 이 파일을 `UNKNOWN` 으로 읽으므로
  (`core/pointcloud.py:206`), 배포 파일이 `LOCAL_METRIC` 으로 평가에 다시 들어올 수 없다 (claim geometry 의 raw
  PLY 거부, `docs/ROADMAP.md:1028`).
* 손실 없음. rotation 은 run 이 저장한 정규화·부호 정규형 그대로다 (`core/pointcloud.py:78-99`).

#### 5.4.3 `.splat` (antimatter15, 32 B, header 없음)

Gaussian 마다 little-endian:
* `pos` f32×3 = 저장된 x, y, z.
* `scale` f32×3 = `exp(scale_i)` (float32, base 와 같음).
* `rgba` u8×4: `r,g,b = uint8(clip((0.5 + SH_C0·f_dc)·255, 0, 255))` (truncation), `a = uint8(clip(sigmoid(opacity)·255, 0, 255))`.
* `rot` u8×4 = `uint8(clip(q/|q|·128 + 128, 0, 255))`, wxyz 순 (`rot_0..3`).

순서: `sigmoid(opacity)·∏exp(scale)` 내림차순, `np.argsort(-key, kind="stable")`. 동률은 index 오름차순이다.
base 는 non-stable 기본 정렬이라 (`viz/export.py:36`) 동률에서 base 와 바이트가 같다고 약속하지 않는다. 동률이
없으면 base 와 같다.

구현은 numpy structured dtype `[("pos","<f4",3),("scale","<f4",3),("rgba","u1",4),("rot","u1",4)]` 이다.

손실 기록: f_rest 제거 (개수), colour clip 수, truncation 규칙, 8 bit alpha·rotation.

decoder 는 같은 layout 정의에서 독립으로 쓴다 (writer helper 를 import 하지 않는다).

#### 5.4.4 `.spz` version 4 (native)

container (`spz_spec.md:14-47`):
* 32 B LE header: `magic 0x5053474E` (디스크 바이트 `4E 47 53 50`), `version 4`, `numPoints N` (u32),
  `shDegree` (u8), `fractionalBits 12`, `flags`, `numStreams`, `tocByteOffset 32` (u32), `reserved` 12 바이트 0.
* offset 32 의 TOC: `numStreams × (u64 compressedSize, u64 uncompressedSize)`.
* 그 뒤 stream 마다 독립 zstd frame 하나 (`zstandard.ZstdCompressor()` 기본값, level 기록).
* stream 순서와 크기: positions N·9 · alphas N · colors N·3 · scales N·3 · rotations N·4 · sh N·dim·3.
  dim = 0, 3, 8, 15 (d = 0..3). d = 0 이면 sh stream 이 없다 (`numStreams` 5, 아니면 6).
* extension zone 없음, `flags & 0x2` 없음. 파일은 마지막 stream 끝에서 정확히 끝난다.
* `flags & 0x1` (`FlagAntialiased`) 는 antialiased witness 가 있을 때만 켠다 (아래).

encoding (`spz_spec.md:51-154`). 모든 곱셈·덧셈은 **float32** 로 한다. 반올림은 C `std::round` (half away from
zero) 이고, float32 값에 대해 float64 에서 `sign(v)·floor(|v| + 0.5)` 로 계산한다 (float32 입력에서 정확하다.
`np.round` 는 half-to-even 이라 쓰지 않는다). `toUint8(x) = clamp(round(x), 0, 255)`.

| stream | 원본 (PLY 원본 값, `gaussian_attributes` 를 거치지 않는다) | 값 |
|---|---|---|
| positions | x, y, z (float32) | `round(x·4096)` 을 24 bit two's complement LE 로, 점마다 [x0 x1 x2][y0 y1 y2][z0 z1 z2] |
| alphas | `opacity` (logit) | `toUint8(sigmoid(a)·255)` |
| colors | `f_dc_0..2` | `toUint8(c·38.25 + 127.5)` (`0.15f·255 = 38.25`) |
| scales | `scale_0..2` (log) | `toUint8((s + 10)·16)` |
| rotations | `(rot_1, rot_2, rot_3, rot_0)` = xyzw | 아래 smallest-three |
| sh | `f_rest` channel-major (`f_rest[c·dim + k]`) | coefficient-major channel-inner (`sh[k·3 + c]`). `q = int(round(x·128) + 128)`, `q = (q + b/2) / b · b` (정수 나눗셈; 음수 q 는 어느 쪽이든 clamp 0), clamp 0..255. degree-1 계수 (k < 3) 는 b = 8, 나머지는 16 |

smallest-three:
1. `q = normalized(xyzw)` (float32).
2. `iLargest = argmax |q_i|` (동률이면 처음 것).
3. `negate = q[iLargest] < 0`.
4. `iLargest` 를 뺀 i 를 오름차순으로: `negbit = (q_i < 0) xor negate`,
   `mag = (uint32)(511.0f·(|q_i| / sqrt1_2) + 0.5f)` (truncating cast), `comp = (comp << 10) | (negbit << 9) | mag`.
   `comp` 는 `iLargest` 에서 시작한다.
5. 4 바이트 LE.

예: wxyz (1,0,0,0) → xyzw (0,0,0,1) → `iLargest` 3 → `comp = 0xC0000000` → `00 00 00 C0`.

**범위.**
* `round(x·4096)` 이 [−2²³, 2²³−1] 밖인 좌표가 하나라도 있으면 거부한다 (exit 2, 해당 Gaussian 개수, 아무것도
  쓰지 않음). reference 는 그 밖에서 조용히 wrap 한다 (`spz_spec.md:62`). 이 한계는 형식의 것이고 새 threshold 가
  아니다. drop·wrap·rescale 하지 않는다 (§13 #4).
* 나머지 byte clamp (scale, colour, alpha 0/255, SH) 는 형식의 양자화다. 속성별 개수를 `losses` 에 기록한다.

**antialiased flag.**
* `require_reproducible_render` 의 witness 수집 (`eval/surface/render.py:358-395`: argv, `backend_out/cfg.yml`,
  profile requests, backend_args) 을 예외를 내지 않는 collector 로 떼어 낸다. `require_reproducible_render` 는
  그 collector 위에서 지금과 **똑같이** 거부한다 (기존 테스트 그대로).
* export 는 거기에 두 witness 를 더한다: `run_dir/trainer/cfg.yml` (`normalize_outputs` 가 cfg.yml 을 복사하는 곳,
  `train/backends/gsplat.py:539-542`. render gate 는 `backend_out/cfg.yml` 만 읽는다 — §13 #11) 와
  `run.json.trainer_config["antialiased"]` (`train/runner/base.py:221,872`; 기대값 `train/backends/gsplat.py:494`).
* 하나라도 true 이면 flag 를 켠다. witness 전부를 export.json 에 기록한다. gsplat antialiased ↔ spz
  `FlagAntialiased` 의 동등성은 NOT VERIFIED 로 적는다. `.ply`·`.splat` 은 이 flag 를 담을 수 없다.

**read-back.** writer 의 출력은 in-repo `read_spz` 를 통과해야 export.json 이 쓰인다. `read_spz` 는 reference
reader 의 검증 목록 (`spz_spec.md:191-199`) 을 따른다:
* magic.
* `size ≥ 32`.
* `version == 4`.
* `0 < numPoints ≤ size·1024/9`.
* `tocByteOffset ≥ 32`, TOC 가 EOF 안.
* `compressedSize ≤` 남은 크기, stream 이 정확히 EOF 에서 끝남.
* TOC 개수 == 비지 않은 core stream 수.
* uncompressed 크기 == 기대값.

여기에 더 엄격한 것: `reserved` 0, `flags & 0x2` 거부, `shDegree ≤ 3`. `read_spz` 는 첫 바이트로 container 를
고른다: `4E 47 53 50` → v4 경로, `1f 8b` → legacy 경로 (version 3 만, 아래).

압축률이 매우 높은 (거의 상수인) cloud 는 `numPoints ≤ size·1024/9` 를 어길 수 있다. 그러면 reference reader 도
거부하므로 export 를 거부한다 (exit 2).

**v3 (legacy gzip, `--spz-version 3`).** reference `load-spz.cc` @`d5abdee` 에서 읽은 그대로다:
* 16 B LE header `LegacyPackedGaussiansHeader {u32 magic 0x5053474E, u32 version 3, u32 numPoints, u8 shDegree,
  u8 fractionalBits 12, u8 flags, u8 reserved 0}` (`:141-149`, 쓰기 `:624-630`).
* 바로 뒤에 stream 을 이어 붙인다: positions N·9 · alphas N · colors N·3 · scales N·3 · rotations N·4 · sh N·dim·3
  (`:632-637`). stream 의 바이트는 v4 와 같다 (위 표). v3 rotation 은 smallest-three 다 (`:337`; 읽기 `:848`).
* 전체를 gzip 으로 압축한다 (`compressGzipped`, `:977-979`; 읽기는 `1f 8b` 로 판별 `:1057-1060`). 압축 바이트는
  비교하지 않는다. gzip `mtime=0` 으로 같은 입력 → 같은 파일.
* reader 검증 (`deserializePackedGaussians`, `:797-835`): magic, `1 ≤ version ≤ 4`, `0 < numPoints ≤ remaining/9`,
  `shDegree ≤ 4`. 이 저장소의 reader 는 더 엄격하다: version 3 만, `shDegree ≤ 3`, `flags & 0x2` 거부, 크기 정확히 일치.
* v3 를 고른 export 는 zstandard 를 import 하지 않는다 (extra 불필요).

#### 5.4.5 축

세 형식 모두 `LOCAL_METRIC` 미터를 그대로 저장한다. export.json `axes` 가 선언한다 (§4.1). Adobe
coordinate-system extension 은 쓰지 않는다. RUB/RDF 변환 (위치·quaternion·SH band) 은 두 조건이 갖춰질 때까지
하지 않는다: up 축·handedness 의 ARCHITECTURE §14 결정, SH 회전 conformance 테스트 (§13 #1). 외부 도구에서 갱도가
옆으로 누워 보일 수 있다. 상대 metric 형상은 바뀌지 않는다.

#### 5.4.6 conformance (G1 안에서)

* **L1 독립 decoder.** 테스트 쪽 decoder 는 형식 정의 (§5.4.3, §5.4.4 와 `spz_spec.md:179-189` 의 역공식) 에서
  쓴다. writer helper 를 import 하지 않는다. 확인 항목: header 필드, byte 수, `.splat` 순서, 속성별 decode 오차가
  형식의 양자화 간격 안, 같은 입력 → 같은 uncompressed stream.
* **L2 손으로 유도한 golden bytes.** 기대 바이트를 테스트 docstring 에서 손으로 유도한다. 비교 대상은 header,
  TOC 의 uncompressed 크기, **압축 전** stream 바이트다. 압축 바이트는 비교하지 않는다. 경우:
  * 위치 tie: ±1/8192 → ±1, 5/8192 → 3 (half-to-even 이면 2).
  * 음수 24 bit: −1.0 → `00 F0 FF`.
  * 경계: −2048.0 → `00 00 80` (허용), (2²³−1)/4096 → `FF FF 7F` (허용), 2048.0 → 거부.
  * scale tie: −9.96875 → 1. scale clamp: −11 → 0, 7 → 255.
  * alpha: logit 0 → 128, ±40 → 255/0.
  * colour: 0 → 128, ±4 → clamp.
  * rotation: 정확히 단위 norm 인 quaternion 만 쓴다 (정규화 연산 순서에 무관하게 하려고 — 노트에 `normalized` 의
    float 연산 순서가 없다). `iLargest` 0..3 네 경우, 음수 largest, (0.5,0.5,0.5,0.5) 동률 → index 0.
  * SH degree 0 (stream 5 개) 과 degree 3 (stream 6 개, channel·coefficient 마다 다른 값으로 재배열 확인).
  * SH clamp.
* 일반 (단위 norm 이 아닌) quaternion·sigmoid 값은 L1 의 양자화 오차로만 확인한다. reference binary 와의 bit 일치는
  주장하지 않는다 (H1 이전).

### 5.5 provenance

* `ExportRecord` (§4.1) 가 raw → dataset → run → **export** 고리를 닫는다 (불변식 9;
  `docs/ARCHITECTURE.md:27-28,325-334`).
* parents 는 실제로 읽은 것뿐이다: `[dataset_id, run_id]`, 그리고 읽었을 때만 `chunk_set_id`·`plan_id`. eval id
  는 넣지 않는다.
* assets 는 `final_model` 과 `run.json` 의 `SourceAsset(path, sha256, size_bytes)` (`core/provenance.py:25-29,91-94`)
  이다. spz 면 tools 에 zstandard 버전을 넣는다 (`_TOOLS` 에 없으므로 `tools=` 로, `core/provenance.py:155-184`).
* `SceneDescription` 도 `stamp` 를 쓰고, parents 는 장면에 올린 id 들이다.
* minegs 의 어떤 평가도 export 를 읽지 않는다 (module docstring `viz/export.py:1-2` 의 기존 의도).

### 5.6 optional 의존성과 CI

* `pyproject.toml`:
  * `viz = ["viser>=1.1.1,<1.2"]`, 주석 "signatures read from 1.1.1 (docs/PHASE8_CONTRACT.md §2 Q5)".
  * 새 `export = ["zstandard>=0.26,<1"]`: 0.26.0 에서 시험했고, `<1` 은 viser 자신의 상한과 같다
    (`viser-1.1.1.dist-info/METADATA`).
  * `all` 에 둘 다 넣는다.
  * marker `viz` 를 등록한다.
* import 위치: viser 는 `viz/viser_adapter.py` 안에서만, zstandard 는 spz encode/decode 함수 안에서만 import
  한다. scene builder·binding·ply/splat 은 둘 다 import 하지 않는다.
* 오류 문구: `MissingDependencyError` 는 실제 extra 만 이름 붙인다 (`minegs[viz]`, `minegs[export]`).
  `pip install spz` 문자열과 `import spz` 를 codebase 에서 없앤다 (정적 grep 테스트).
* **core job** (3.10–3.12): `.[dev,e57,export]` + CPU torch, `pytest -m "not viz"`.
  * Phase 8 테스트는 skip 하지 않는다. spz 테스트는 zstandard 를 그냥 import 하므로, 없으면 실패한다.
  * exit 4 경로는 `sys.modules` monkeypatch 로 import 를 실패시켜 시험한다.
  * `importorskip` 은 Phase 8 테스트 어디에도 없다.
* **viz job** (3.11): `.[dev,viz]`, `MINEGS_REQUIRE_VIZ=1`, `pytest -m viz`.
  * `tests/conftest.py` hook: 변수가 있는데 viser 가 import 되지 않으면 collection 을 실패시킨다 (skip 아님).
  * 내용: signature guard, 127.0.0.1 실제 server smoke.
  * job 을 나눈 이유: core gate 를 viser 의존성 묶음과 떼어 놓는다.
* **signature guard** (viz job): `inspect.signature` 로 확인한다.
  * `ViserServer(host, port)`, `get_host`/`get_port`/`stop`.
  * `scene.set_up_direction`.
  * `add_point_cloud(precision)` 와 그 Literal 에 `"float32"` 가 있는지.
  * `add_gaussian_splats(centers, covariances, rgbs, opacities)`.
  * `add_camera_frustum(image, thickness)` 와 frustum handle 의 `image` setter.
  * `add_line_segments(points, colors, thickness, thickness_units)`, `add_icosphere`.
  * `gui.add_folder`/`add_checkbox`/`add_slider`/`add_dropdown`/`add_image`/`add_markdown`.
  * recording stand-in 으로 adapter 가 deprecated kwarg (`line_width`) 를 하나도 넘기지 않는지.

## 6. CLI 와 exit code

```
minegs viz view DATASET_DIR [--run RUN_DIR]... [--tls PLY | --golden-gate DIR] [--surface DIR]
    [--sections JSON]... [--chunk-plan PLAN [--chunk-set JSON]]
    [--heatmap-max-m M [--heatmap-all-chainage]] [--no-init] [--max-points N] [--port P]
    [--describe OUT.json]
minegs viz export RUN_DIR --dataset DATASET_DIR --format {ply,splat,spz} [--format ...]
    [--spz-version {4,3}] [--out-root DIR] [--chunk-set JSON]
minegs viz verify-export EXPORT_DIR
minegs viz overlay ...                      (help 문구만 바뀐다, §10)
```

* `view`:
  * `--describe` 는 장면을 만들고 검증해 `SceneDescription` 을 파일로 쓰고, viser 를 import 하지 않고 exit 0 이다.
  * `--describe` 가 없으면 `127.0.0.1` 에서 serve 하고, `get_host()`·`get_port()` 로 만든 URL 을 출력하고, Ctrl-C
    까지 막는다. Ctrl-C 면 `server.stop()`.
  * library `serve(scene, port, block=False)` 는 `ServedScene(server, handles, url)` 를 돌려준다 (테스트용).
* `export`: export 디렉터리와 파일별 sha256 을 출력한다. `--spz-version` 기본값은 4 다.
* 삭제: `--run-ply`, positional `viz export PLY OUT_DIR --fmt`, spz 기본값. typer 는 이것들을 사용 오류 (exit 2)
  로 처리한다. 저장소 안에 다른 참조는 없다 (`grep -rn 'run-ply\|viz export\|--fmt'`).
* `dataset/golden_gate.py:288` 은 `--golden-gate` 형식을 출력한다 (§4.3).

| exit | 경우 |
|---|---|
| 0 | 성공 (`--describe`, export, verify-export, serve 의 정상 종료) |
| 2 | `ContractError`·`FrameError`: 모든 binding·frame·float32·property·형식 범위·기존 출력·옵션 충돌 거부. 없는 입력 경로 (명시적으로 `ContractError` 로 바꾼다). typer/click 사용 오류 (C1 테스트로 고정) |
| 4 | `MissingDependencyError`: serve 할 때 viser 없음 (`minegs[viz]`), spz v4 에 zstandard 없음 (`minegs[export]`) |
| 3 | 쓰지 않는다 (Phase 8 은 claim 을 판정하지 않는다) |
| 1 | 버그. 모든 negative test 가 exit ≠ 1 을 단언한다 |

exit 대응은 `run_guarded` 그대로다 (`cli/_common.py:17-19,33-55`; `FrameError` 는 `MinegsError` 라 2,
`core/errors.py:18-19`). 데이터 거부가 viser 없음보다 먼저다 (AD-2).

## 7. Fail-closed 목록 (Phase 8 추가)

| 요청 | 결과 | 근거 |
|---|---|---|
| run 디렉터리에 `run.json` 없음, 없는 입력 경로 | `ContractError` (2) | §5.1 |
| run status 가 SUCCEEDED 아님 | `ContractError` (2) | AD-3 |
| run 의 `dataset_id`/`dataset_hash` 가 지금의 dataset 과 다름 | `ContractError` (2) | AD-3 |
| `frame_of_outputs ≠ LOCAL_METRIC`, `T_local_from_internal` 없음·비항등 | `ContractError` (2) | `eval/surface/render.py:453-481` |
| `final_model` null·없음·`outputs` 에 없음·`point_cloud/` 밖 (`..`, symlink)·`backend_out/` | `ContractError` (2) | §5.1 |
| model PLY frame comment 가 `LOCAL_METRIC` 아님 (`UNKNOWN` 포함) | `FrameError` (2) | AD-5 |
| PLY vertex 수 ≠ run.json `gaussian_count` (null 아닐 때) | `ContractError` (2) | `train/runner/base.py:741` |
| 필수 property 누락, 이름 없는 property, f_rest 수 ∉ {0,9,24,45}, ascii·big-endian·비 float·list property·추가 element·알 수 없는 comment, Gaussian 아닌 final model | `ContractError` (2) (base: `KeyError` exit 1) | §5.4.1 |
| non-finite 값, norm 0 quaternion | `ContractError` (2) (base: NaN byte, exit 0) | §5.4.1 |
| `init_points.ply` label ≠ `LOCAL_METRIC` | `FrameError` (2), `--no-init` 안내 | §5.1 |
| `--tls` label ≠ `TLS_GLOBAL` (`LOCAL_METRIC`·`UNKNOWN`·`SOURCE`·`SFM_INTERNAL`·`BACKEND_INTERNAL`) | `FrameError` (2). `SFM_INTERNAL` 은 `require_metric_frame` 문구, `LOCAL_METRIC` 은 `--golden-gate` 안내 | AD-5 |
| `--tls` 와 `--golden-gate` 를 함께 줌 | `ContractError` (2) | §5.1 |
| golden-gate: report·sample 없음, 다른 `dataset_id`, manifest sha 불일치, sample label ≠ `LOCAL_METRIC`, `tls_sample_sha256` 불일치 | `ContractError`/`FrameError` (2) | §5.1 |
| golden-gate `structural_result == "fail"` | **거부하지 않음**. fail banner 와 함께 표시 | `dataset/golden_gate.py:308-315` |
| hop 뒤 어느 layer 든 \|coord\| > 5000 m | `FrameError` (2), layer 이름 | §5.2 |
| manifest 가 centerline 을 선언했는데 `dataset_dir/<file>` 에 없음 | `ContractError` (2) | §5.1 |
| centerline 없는 dataset 에 `--sections`·`--chunk-plan`·holdout heatmap | `ContractError` (2) | §5.1 |
| bare `SectionSeries`, `check_section_record` 실패, record 가 아닌 JSON (`ChangeReport`·volume·geometry) | `ContractError` (2) | §5.3.2 |
| `raw_cloud` section 의 `point_sha256` ≠ 장면의 `--tls` digest, 또는 `--tls` 없음 | `ContractError` (2) | AD-7 |
| `--surface` 가 `surface.json`·points 쌍이 아니거나 `check_surface` 실패 | `ContractError` (2) | §5.3.2 |
| heatmap: 검증된 surface 없음, `TLS_GLOBAL` `--tls` 없음, `--heatmap-max-m` 없이 `--heatmap-all-chainage`, holdout 미선언 + 기본 영역 | `ContractError` (2) | §5.3.2 |
| chunk: plan 이 `verify_chunk_plan` 실패, 다른 plan 의 run, 같은 chunk 두 번, plan 모드에 비 chunk run, `--chunk-plan` 없이 `--chunk-set` | `ContractError` (2) | §5.3.2 |
| chunk set: 다른 dataset/plan, run_id 가 `chunks[]` 에 없음, `model.sha256` null 또는 지금 파일과 다름 | `ContractError` (2) | §5.3.2 |
| `--describe OUT` 이 이미 있음 | `ContractError` (2) | §4.2 |
| `viz view` (serve) 에 viser 없음 | `MissingDependencyError` (4) | §5.6 |
| `--format` 없음·알 수 없음 | 사용 오류 (2) | AD-10 |
| export 대상 디렉터리가 이미 있음 | `ContractError` (2), 아무것도 덮어쓰지 않음 | §4.1 |
| spz: 어떤 좌표든 `round(x·4096) ∉ [−2²³, 2²³−1]` | `ContractError` (2), 개수, 아무것도 쓰지 않음 | §5.4.4 |
| spz 출력이 reference reader 검증을 통과하지 못함 (`numPoints > size·1024/9` 포함) | `ContractError` (2) | §5.4.4 |
| spz 에 zstandard 없음 | `MissingDependencyError` (4), `minegs[export]` | §5.6 |
| v3 `.spz` 가 legacy reader 검증 (magic·version·크기·`flags & 0x2`·`shDegree`) 을 통과하지 못함 | `ContractError` (2) | §5.4.4 |
| `read_spz`·`verify-export` 가 잘못된 magic·version ≠ 4·gzip legacy·TOC·크기·꼬리 바이트·reserved ≠ 0·`flags & 0x2` 를 만남 | `ContractError` (2) | §5.4.4 |
| verify-export: export.json 없음, `.partial`, sha·크기·decode 개수 불일치 | `ContractError` (2) | §4.1 |
| export `--chunk-set` 의 sha null·불일치, run 이 set 에 없음, 다른 dataset | `ContractError` (2) | §5.3.2 |
| Phase 8 의 어떤 경로든 `import spz` 를 하거나 `pip install spz` 를 출력함 | 없음 (정적 테스트) | Q12 |

## 8. negative tests (planned)

모든 거부 테스트는 정확한 exit code 를 단언하고 1 이 아님을 단언한다. viewer 거부는 recording stand-in 으로
viser 가 import 되지 않았음 (`ViserServer` 미생성) 을 함께 확인한다.

* **T1** run 디렉터리에 `run.json` 없음 → `view --describe`·`export` 둘 다 2.
* **T2** status FAILED, 그리고 PENDING → 2, 메시지에 status.
* **T3** 다른 `dataset_id` 의 run → 2. 학습 뒤 dataset image 한 바이트를 바꾼 run (hash 불일치) → 2.
* **T4** `frame_of_outputs = BACKEND_INTERNAL` → 2. scale 1.01 인 `T_local_from_internal` → 2.
* **T5** `final_model` 이 null / 지운 파일 / `outputs` 에 없음 / `../x.ply` / `backend_out/ply/point_cloud_6999.ply`
  → 각각 2.
* **T6** comment 없이 다시 쓴 final model (`UNKNOWN` 으로 읽힘) → 2.
* **T7** vertex 수 ≠ `gaussian_count` → 2.
* **T8** `opacity`+`scale_0` 만 있는 PLY (base 의 `KeyError`) → 2. 같은 판정: f_rest 7 개, `uchar red`, ascii,
  big-endian, list property, 추가 element, 알 수 없는 comment.
* **T9** NaN scale 하나, 영 quaternion 하나 → view 와 세 형식 모두 2. export 디렉터리·`.partial` 이 남지 않는다.
* **T10** init 이 `UNKNOWN` / `SFM_INTERNAL` → 2 (`--no-init` 안내). `--no-init` 이면 init layer 없이 만들어지고
  description 에 적힌다.
* **T11** `--tls` 가 `UNKNOWN` UTM 규모 (합성 `TLS_OFFSET`, `core/synthetic.py:42`) → 2. `SFM_INTERNAL` → 2
  (`require_metric_frame` 문구). `LOCAL_METRIC` → 2 (`--golden-gate` 안내). `TLS_GLOBAL` UTM 규모 → 받고, hop 뒤
  max\|xyz\| ≤ 5000.
* **T12** hop 뒤 원점에서 6 km 인 점이 있는 `TLS_GLOBAL` 파일 → `FrameError` 2, tls layer 이름.
* **T13** `--tls` + `--golden-gate` → 2.
* **T14** golden-gate 디렉터리:
  * 다른 dataset 에서 복사 / manifest 편집 뒤 sha 불일치 / sample 변조 / `report.json` 없음 / sample 없음 → 2.
  * (positive) `tls_sample_sha256` 없는 report → 받고 "not digested" 라벨.
  * (positive) `structural_result=fail` → 표시되고 banner 에 `structural_problems` 가 그대로 있다.
* **T15** (positive) `run_golden_gate` 가 sample digest 와 같은 `tls_sample_sha256` 을 쓰고 `--golden-gate` 명령을
  출력한다 (기존 golden-gate 테스트 갱신).
* **T16** centerline 파일이 `dataset_dir.parent` 에만 있음 → 2. centerline 미선언 → description 에 적히고,
  `--sections`·`--chunk-plan`·holdout heatmap 은 2.
* **T17** centerline layer 의 선분 꼭짓점 == 옮긴 `Centerline.vertices` (정확히). marker == `point_at(s)`.
* **T18** `images_excluded` holdout manifest → 세 역할과 범례 개수. picker 는 고른 frustum 에만 image 를 붙인다.
* **T19** bare `SectionSeries` → 2. 다른 dataset 의 `SectionRecord` → 2. `ChangeReport`·volume·geometry JSON 을
  `--sections` 로 → 2.
* **T20** 모든 station 의 center·tangent 를 10 m 옮긴 record → ring 꼭짓점이 변조 전과 같다.
* **T21** `valid=False` station (72 bin 중 36 개 빔) → ring 없음, unobserved marker. 빈 bin 3 개인 valid station →
  정확히 그 3 개가 interpolated 로 표시.
* **T22** Gaussian 중심 dump 에서 자른 `raw_cloud` record (`point_sha256 ≠ --tls`) → 2. `--golden-gate` 만 있는
  `raw_cloud` → 2. (positive) 같은 TLS 파일에서 자른 `raw_cloud` → 받음.
* **T23** `--surface` 가 run 의 `point_cloud/` 또는 Gaussian PLY → 2. surface 점 하나를 바꿈 → 2.
  `depth_source` 문자열만 `minegs_render` 로 고친 record → 라벨이 "not re-derived" (claim 문구 없음).
* **T24** heatmap:
  * surface 없이 → 2. golden-gate sample 만 있음 → 2. `--heatmap-max-m` 없이 `--heatmap-all-chainage` → 2. holdout
    미선언 → 2.
  * (positive) 기본 영역에서는 holdout 밖 점이 없다. 두 방향 layer 가 다 있다. 범례에 M, saturated 개수.
* **T25** chunk:
  * 다른 plan 의 chunk run (`plan_digest` 다름) → 2. 같은 chunk 두 번 → 2.
  * `--chunk-set` 의 `model.sha256` 이 null / 다름 / `run_id` 가 `chunks[]` 에 없음 / 다른 dataset → 2.
  * (positive) chunk K 개 → splat layer K 개, 각자 run_id 하나. 개수가 합과 같은 layer 는 없다 (이어 붙이지 않음).
    banner 가 있다. run 없는 plan chunk 는 "no run loaded" band.
* **T26** 문구 guard (§5.3.4): 모든 `SceneDescription` 문자열과 viz `--help` 4 개에서, whitelist 상수 밖에는 패턴이
  하나도 없다. 그리고 whitelist 상수는 `viz/wording.py` 에만 있다.
* **T27** `--max-points` 가 layer 크기보다 작다 → 줄인 모든 layer (splat 포함) 에 "k of N (uniform, seed 0)".
* **T28** recording adapter:
  * 모든 `add_point_cloud` 가 `precision="float32"` 를 받는다.
  * `ViserServer` host 는 `"127.0.0.1"` 이다.
  * `line_width` kwarg 가 없다.
  * adapter 에 들어간 배열은 모두 \|x\| ≤ 5000.
* **T29** viser 를 import 할 수 없게 함:
  * `viz view` → 4, `minegs[viz]` 를 말한다.
  * `--describe` → 0, 파일이 올바른 JSON 이고 stdout 에 JSON 이 없다.
  * 잘못된 dataset + viser 없음 → 2 (우선순위).
* **T30** (viz job) loopback 실제 server: 요청 port 를 점유해 두면 출력 URL 이 `get_port()` 의 port 다. 모든 layer
  에 handle 이 있다. `stop()` 이 돌아온다.
* **T31** (viz job) signature guard (§5.6).
* **T32** `--format` 없음, `--format glb` → 2.
* **T33** export:
  * 대상 디렉터리가 있음 → 2, 기존 파일 그대로.
  * payload 뒤·export.json 전에 crash 를 흉내 → `.partial` 만 남는다. `verify-export` 는 그것을 2 로 거부.
  * 연속 두 번 export → 다른 export_id, 파일 이름 `<run_id>.<ext>`.
* **T34** `.ply`:
  * payload sha 가 같다. header 에 comment 가 없다. `read_ply` 가 `UNKNOWN` 으로 읽는다.
  * 출력 바이트 하나를 뒤집으면 `verify-export` → 2. export.json 의 sha 를 고치면 → 2.
* **T35** `.splat`: 독립 decoder, 32·N 바이트, stable 순서 (동률 fixture 포함), 속성별 공식.
* **T36** `.spz` golden bytes (§5.4.6 L2 의 모든 경우).
* **T37** `.spz` 범위: x = 2048.0 → 2, 아무것도 쓰지 않음. x = −2048.0 과 (2²³−1)/4096 → 받음.
* **T38** `read_spz` 거부 목록: 손상된 magic, v4 header 의 version 3, version ≠ 3 인 gzip 파일, `numPoints` 0, `numPoints >
  size·1024/9`, `tocByteOffset < 32`, EOF 밖 TOC, stream 수 불일치, 잘린 stream, 꼬리 바이트, TOC 의 잘못된
  uncompressed 크기, reserved ≠ 0, `flags & 0x2`.
* **T39** 거의 상수인 큰 cloud → reference reader 의 비율 한계 때문에 export 거부 (2).
* **T40** zstandard 를 import 할 수 없게 함 → `--format spz` 는 4 (`minegs[export]`), ply·splat 은 성공. 정적 grep:
  `minegs/` 에 `import spz`·`pip install spz` 가 없다.
* **T41** `--spz-version 3` → 0, gzip 파일, zstandard 를 import 할 수 없게 해도 성공. 손으로 유도한 legacy header
  16 B 와 압축 전 stream 바이트가 v4 stream 바이트와 같다. legacy reader 거부 목록 (magic, version ≠ 3, 크기,
  `flags & 0x2`).
* **T42** antialiased witness 가 있는 run → `flags & 0x1`, export.json 에 witness 와 "NOT VERIFIED" 주석. witness 가
  없는 run → 0. `require_reproducible_render` 의 기존 테스트는 바뀌지 않는다.
* **T43** export.json: parents == `[dataset_id, run_id]` (chunk set 을 줄 때만 그 id 들이 더해짐), `claims == []`,
  compatibility 는 모두 `NOT_VERIFIED`. app_opt run (f_rest 0) → `sh_degree_written` 0, stream 5 개.
* **T44** chunk run export: `--chunk-set` sha 불일치·null → 2. record 에 chunk binding 과 고정 문구가 있다.
* **T45** compare-runs 회귀: `check_run_binding` 으로 올린 뒤 기존 compare-runs 테스트가 바뀌지 않고 통과한다.

## 9. G1 구조 gate 와 사람 검토 gate

**G1 (CI, 합성, CPU, headless).** 아래가 **모두** 통과할 때만 통과다.
* (a) **core job scene build.** 합성 fixture (`tests/conftest.py:30-37`, centerline 있음 `core/synthetic.py:74-81`)
  위에서 `build_scene` 을 돌린다. 입력:
  * 손으로 쓴 SUCCEEDED Gaussian run 디렉터리 (`write_ply` 로 `LOCAL_METRIC`, f_rest 45 와 0).
  * chunk 에 묶인 run 과 plan.
  * `minegs dataset golden-gate` 디렉터리.
  * 기존 합성 eval 경로로 만든 surface 와 `SectionRecord`.

  선언된 layer, binding, camera 역할, float64 기준값과 같은 배열 (cast 전), centerline 꼭짓점, marker, ring, `k of
  N`, 문구 guard 를 단언한다.
* (b) **negative test.** §8 의 모든 테스트가 정확한 exit code 로 통과하고, exit 1 이 없다.
* (c) **형식 conformance.** L1 + L2 (§5.4.6), `.ply` payload 동일성, `verify-export`.
* (d) **ci.yml CLI smoke.**
  * `minegs viz view <syn> --run … --describe out.json` → 0, JSON 파일.
  * `minegs viz export … --format ply --format splat --format spz` → 0, `export/<id>/export.json`.
  * `minegs viz verify-export` → 0.
  * 거부 하나 → 2.
* (e) **viz job.** signature guard 와 127.0.0.1 실제 server smoke (T30, T31).
* (f) **skip 없음.** CI 에서 optional 의존성이 없으면 실패다. skip 이 아니다.

G1 이 주는 것은 "implemented + structurally tested" 뿐이다. 외부 도구 호환도, 과학적 타당성도 주지 않는다.

**H1 — format-interop 관찰** (사람, 실데이터 불필요; 형식을 보는 것이지 과학을 보는 것이 아니다):
* PO 가 정한 reviewer 가 기록된 export (export_id 와 파일 sha256 인용) 를 PO 가 정한 도구에서 연다. 예: SuperSplat,
  antimatter15 호환 `.splat` viewer, spz reference loader build.
* 기록할 것: 도구 이름 + version/commit/URL + 날짜, loads Y/N, 보이는 개수, 위로 보이는 축, screenshot.
  `docs/PHASE8_ACCEPTANCE.md` 에 PR 로 남긴다.
* 그 뒤에만 문서가 "<format> observed loading in <tool> <version>" 이라고 쓸 수 있다. 그 전에는
  "external-tool compatibility: NOT VERIFIED" 다.

**G2 — 실데이터 사람 검토** (ROADMAP §2 의 G2, `docs/ROADMAP.md:44`):
* 연구자가 `viz view` 로 두 목록을 확인한다: PHASE2_E57_G2 §10 체크리스트 (`docs/PHASE2_E57_G2.md:309-317`) 와 0C G2
  의 Viser 항목 (`docs/ROADMAP.md:279-283`). `--describe` 파일 sha256 을 인용한다. 그 뒤 export 하고
  `verify-export` 를 돌린다.
* 기록은 H1 과 같은 방식이다.
* 실데이터가 있어야 하므로 막혀 있다 (0C G2 DEFERRED, Phase 2 real E57 G2 NOT RUN).
* 합성 데이터로 한 walk-through 는 "usability only" 로 기록하고 G2 가 아니다.

minegs 는 pass/fail 을 쓰지 않는다. `phase2_report.json`·golden-gate `report.json` 의 status 필드를 고치지 않는다.
승인 control 도 없다 (`docs/PHASE2_E57_G2.md:319-320`). 상태 문구는 기록을 더하는 PR 에서만 "observed"·"validated"
로 바뀐다.

## 10. 문서 정합 (status 문구 수정)

줄 번호는 `a9d4c99` 기준이다. 각 수정 PR 은 그 시점의 HEAD 에서 줄을 다시 인용한다 (특히 `stash@{0}` 를 복원한
경우).

**C0 (이 freeze commit, 문서만):**
* `docs/ROADMAP.md:34` 와 `README.md:798` → "Phase 8: contract frozen (C0, docs/PHASE8_CONTRACT.md). 기존 Viser
  viewer·`.spz` writer·compare helper 는 test 아래 실행된 적 없음 (§0 의 implemented 아님); legacy `.splat` writer 는
  크기만 test; FastAPI 는 기록된 필요 없이 계획 없음".
* `docs/ROADMAP.md:935-945` (Phase 8 절):
  * 현재 상태 문단과 계약 링크를 넣는다.
  * gate 를 나눈다: G1 (구조) / H1 (형식 관찰) / G2 (실데이터 사람 검토).
  * 범위 문구: 'TLS/GS/mesh 토글' → 'TLS/GS/surface 토글 (mesh 는 mesh artifact 가 생길 때까지 없음)'.
  * 범위 문구: 'before/after 비교' → 'epoch 간 비교는 Phase 7 이후, 같은 dataset 의 run 은 별도 layer'.
  * 범위 문구: '`.spz` export' → '`.ply`·`.splat`·`.spz` (v4 native) export + export.json'.
  * 범위 문구: 'SuperSplat 호환' → 'H1 관찰 기록'.
  * 범위 문구: heatmap 에 "검증된 surface 에서만".
* `docs/ARCHITECTURE.md` §14 에 Phase 8 C0 결정 항목 하나: display frame `LOCAL_METRIC` offset 0, loopback 만,
  `.ply` export 추가와 "primary" 형식 없음, `.spz` v4 native·축 무변환, golden-gate `tls_sample_sha256` (additive),
  compare helper 삭제, Gaussian 병합 없음.

**C1 (코드와 같은 PR):** `dataset/golden_gate.py:288` 명령 문자열.

**C4:**
* ROADMAP §6 (`docs/ROADMAP.md:982-984` 의 서문: 행마다 회귀 테스트) 에 §7 의 행들을 테스트 이름과 함께 넣는다.
* ROADMAP·README status 행은 §11 의 문구로 바꾼다.
* `docs/ARCHITECTURE.md`:
  * `:64` → `viz/ viewer(Viser, loopback) · overlay(파노라마 PanoConvention 추정 보조) · export(.ply/.splat/.spz)`.
  * `:76` → `export/<export_id>/ export.json + <run_id>.{ply,splat,spz}`.
  * §12 (`:387-392`) 를 실제 기능으로 다시 쓴다 (FastAPI 조건 포함).
  * `:418` 에 FastAPI 조건을 붙인다.
* `README.md`:
  * `:5` 에서 Phase 7 이 구현될 때까지 change 평가를 pipeline 출력에서 뺀다.
  * `:27` 에 viz/export extra.
  * `:74` overlay 문구와 export 목록.
  * `:79` export 디렉터리.
  * `viz export`·`viz view --describe`·`verify-export` 사용 예.
* docstring·help:
  * `viz/viewer.py:1-2` (scene/adapter docstring 으로 대체, 'Phase 4' 삭제).
  * `cli/viz.py:16` (`--tls` → "TLS_GLOBAL PLY"), `:22` ('§26' 삭제), `:50` ('(golden gate)' 삭제).
  * `viz/export.py:1-2,49` ("primary"·"Niantic package" 삭제).
  * `viz/__init__.py:1`. `viz/compare.py` 는 삭제.
  * overlay 의 'golden gate' 문구 다섯 곳 (`viz/overlay.py:1-3`, `ingest/common/geometry.py:1-4,95`,
    `cli/ingest.py:408`, `README.md:74`) → "spherical-panorama PanoConvention estimation aid; not part of the 0C
    golden-gate structural_result".
  * `core/provenance.py:33` (export.json 은 실재, eval.json 은 아직 없음).
* `docs/PHASE2_E57_G2.md:309-317` §10: viewer 가 어느 항목을 돕는지 적는다 (camera/TLS, surface vs TLS, holdout 위치,
  section overlay). run layer 는 surface 가 아니라 splat 이라는 것, 기록은 여전히 사람이 한다는 것도 적는다.
* 구현되지 않은 항목 (AD-16) 은 이 모든 곳에서 NOT IMPLEMENTED 로 적거나 뺀다.

## 11. claim 경계와 종료 성숙도

**허용 (C4 뒤).** "Phase 8 viewer scene builder, Viser 1.1.x adapter (loopback), bound `.ply`/`.splat`/`.spz` v4
export with export.json: implemented and structurally tested (G1)". 함께 적어야 하는 것: "external-tool
compatibility NOT VERIFIED (H1 not performed); human review NOT PERFORMED; real data NOT USED; NOT VALIDATED".

**금지.**
* SuperSplat compatible·viewer validated·export validated.
* 모든 change·before/after·차이 주장.
* 병합된 chunk model.
* viewer 가 보이는 정확도·면적·거리를 측정이나 claim 으로 부르는 것.
* G2 passed.
* 구현되지 않은 heatmap·mesh 를 implemented 로 쓰는 것.

**이 문서 시점:**

```
Phase 8 contract:                     FROZEN (이 문서)
Phase 8 implementation:               NOT STARTED
Viewer (existing launch):             CODE PRESENT, NEVER EXECUTED UNDER TEST
.spz writer (existing):               CODE PRESENT, NEVER EXECUTED (assumed API absent)
.splat writer (existing):             SIZE-TESTED ONLY
Phase 7 implementation:               NOT STARTED (contract C0 only)
Phase 6 G3 / 5 G3 / 4 G3:             PENDING
Phase 3 G2:                           PENDING
Phase 0C G2:                          DEFERRED / NOT VALIDATED
```

**기대하는 종료 성숙도 (C4, real data 없이):**

```
Phase 8 implementation:               COMPLETE
Structural validation (G1):           PASS
Viewer scene builder (headless):      IMPLEMENTED
Viser 1.1.x adapter (127.0.0.1):      IMPLEMENTED (viz CI job)
Bound .ply / .splat / .spz v4 export: IMPLEMENTED
export.json provenance:               IMPLEMENTED
.spz v3 (legacy gzip):                IMPLEMENTED (layout read at reference commit d5abdee)
Verified surface / section / chunk:   IMPLEMENTED | NOT IMPLEMENTED (§12.1 기록대로)
Distance heatmap:                     IMPLEMENTED | NOT IMPLEMENTED (§12.1 기록대로)
Mesh layer:                           NONE (no mesh producer)
Epoch before/after:                   NOT IN PHASE 8 (Phase 7 NOT IMPLEMENTED)
FastAPI / remote serving:             NOT PLANNED (no recorded need)
External-tool compatibility (H1):     NOT VERIFIED
Human review (G2):                    NOT PERFORMED
Real data:                            NOT USED
Phase 7 implementation:               NOT STARTED
Phase 6 G3 / 5 G3 / 4 G3:             PENDING
Phase 3 G2:                           PENDING
```

## 12. 구현 기록 (구현 단계에서 채운다)

### 12.1 checkpoint

우선순위 (AD-16): C1 > C2 > C3a (ply·splat·ExportRecord·verify-export) > C3a spz v4 > C3b surface > sections >
chunk > heatmap. 들어가지 않은 항목은 merge 전에 문서·help·status 에서 지우거나 NOT IMPLEMENTED 로 적는다.

| checkpoint | 내용 | 테스트 | 같은 PR 의 문서 |
|---|---|---|---|
| C0 | 이 문서를 `docs/PHASE8_CONTRACT.md` 로 freeze | — (문서만, CI green) | §10 C0 |
| C1 | 아래 C1 목록 | T1–T18, T26, T27, T29 (describe·우선순위), T45 | golden-gate 명령 |
| C2 | 아래 C2 목록 | T28–T31 | — |
| C3a | 아래 C3a 목록 | T32–T44 | — |
| C3b | 아래 C3b 목록 (우선순위 순) | T19–T25 | 들어가지 않은 것 표시 |
| C4 | 아래 C4 목록 | 전체 G1 | §10 C4 |

C1 (binding 과 scene builder, viser 없음):
* `check_run_binding` 공개 (compare-runs 는 그대로).
* `viz/gaussians.py` 의 `load_gaussians`/`GaussianSet`.
* `viz/scene.py` 의 `build_scene` 기본 layer (§5.3.1), float32, cap, `SceneDescription`.
* `viz/wording.py` 와 guard.
* `viz view` CLI 재작성과 `--describe`.
* golden-gate `tls_sample_sha256` 와 명령 문자열.
* `viz/compare.py` 와 `viewer.launch` 삭제.

C2 (viser adapter 와 CI):
* `viz/viser_adapter.py`: `serve`, 127.0.0.1, float32, segments, picker, 범례·info, 실제 port URL, Ctrl-C stop.
* pyproject `viz` 고정과 marker.
* conftest `MINEGS_REQUIRE_VIZ` hook.
* ci.yml: core `-m "not viz"`, viz job.
* Actions 에서 port bind 가 실패하면 멈추고 기록한다 (skip 하지 않는다).

C3a (export):
* `viz/formats/` (`ply3dgs.py`·`splat.py`·`spz.py`, 각자 writer 와 독립 reader).
* `ExportRecord`, atomic 쓰기, `verify-export`.
* 예외를 내지 않는 antialiased witness collector.
* `export` extra.
* `viz export` CLI 와 ci.yml smoke.
* PyPI spz 경로와 remedy 삭제.

C3b (검증된 artifact layer, 우선순위 순): surface → sections → chunk plan/set → heatmap.

C4 (hostile review 와 문서):
* bounded hostile review 한 번: AD-1–16·§5·§7 을 코드와 테스트로 추적하고, whitelist 상수를 검토한다.
* §10 C4 문서.
* ROADMAP §6 행.
* `docs/PHASE8_ACCEPTANCE.md` (H1/G2 표는 비워 둔다).
* §11 문구.
* §12.2–12.6.

실제 commit (branch `claude/underground-3dgs-project-lfy3au`, base `d0792f0` = PR #18 merge). Phase 7 C0 보정
commit 이 사이에 끼어 있지만 Phase 8 코드는 바꾸지 않는다.

| commit | checkpoint | 내용 | CI |
|---|---|---|---|
| `ac38f7f` | C0 | 이 문서 freeze | — (문서만) |
| `b171160` | C1–C3 (C3b 포함) | scene builder·binding·wording guard, viser adapter·CI viz job, `.ply`/`.splat`/`.spz` export·ExportRecord·verify-export | 3.10 red (zstandard 0.26 은 Python ≥3.11), 나머지 green |
| `22bd4b8` | C4 (문서) | ROADMAP §6 행, ARCHITECTURE, README 사용법, `PHASE8_ACCEPTANCE.md` 틀 | 3.10 red (같은 원인) |
| `ebcdef6` | C3a 보정 | `export` extra 를 `zstandard>=0.25,<1` 로 (0.25.0 은 3.10 지원) | 전부 green |
| `6df733a` | C4 (review) | hostile review 확인 49건 수정과 §12.2–12.4·12.6 | 전부 green |
| `7cfbae1` | C4 (재검증) | 수정의 재검증에서 나온 16건 수정 | §12.5 |

C3b 는 우선순위 순서 전부 (surface → sections → chunk plan/set → heatmap) 가 C1–C3 commit 에 들어갔다. 따로
NOT IMPLEMENTED 로 적을 항목은 없다.

### 12.2 구현하며 정한 것

계약이 비어 있던 곳, 또는 계약 문구보다 좁게 구현한 곳이다. 모두 fail-closed 방향이다.

* **파일 배치.** `viz/scene.py` (`build_scene`·`load_bound_run`·`SceneDescription`), `viz/gaussians.py`
  (`load_gaussians`·`covariances`), `viz/wording.py`, `viz/viser_adapter.py` (`serve`·`wait`·`ServedScene`),
  `viz/export.py` (`ExportRecord`·`export_run`·`verify_export`), `viz/formats/{ply3dgs,splat,spz}.py`.
  `viz/viewer.py`·`viz/compare.py` 는 지웠다. stash 의 `viz/spz.py` (gzip v3 WIP) 는 `viz/formats/spz.py` 로
  다시 썼다 (v4 + v3, fractionalBits 12 고정, 범위 밖은 거부).
* **frame 판정 문구.** `_expect_frame` 은 기대값과 다르면 먼저 `require_metric_frame` 을 부르고, 그것이 내는
  `FrameError` (SFM_INTERNAL·UNKNOWN 등 비 metric) 의 문구 뒤에 힌트 (`--no-init`, `--golden-gate`) 를 붙여 다시
  올린다. metric 이지만 다른 label 은 "is labelled X, not Y" 로 거부한다.
* **`check_run_binding`.** 이름만 공개로 바꿨고 (줄 수 불변, compare-runs 호출 그대로) 동작·메시지는 같다.
* **zstd level.** `ZstdCompressor()` 기본값을 "기록" 하는 대신 `ZstdCompressor(level=3)` 으로 명시해 넘긴다
  (0.26.0 의 기본값과 같음). 기록한 값이 실제로 쓴 값이 되게 하려는 것이다.
* **antialiased witness collector.** `eval/surface/render.py` 에 `collect_render_witnesses(record, run_dir,
  cfg_files)` 를 두고 `(option, source, why)` 목록을 돌려준다 (예외 없음). `require_reproducible_render` 는 그
  위에서 이전과 같은 dict 를 만들어 같은 문구로 거부한다 (argv 는 덮어쓰기, 나머지는 setdefault — 이전 순서
  그대로). export 는 cfg.yml 두 곳을 직접 읽고 (아래 "antialiased witness"), argv·profile witness 만 이
  collector (`cfg_files=()`) 에서 가져온다. flag 는 witness 하나라도 true 일 때만 켠다.
* **loss 이름.** 사람이 읽는 문구 ("alpha at byte 0 or 255 (saturated)" 등) 로 적는다. `roundtrip` 은 아래
  "`roundtrip` 기록".
* **export 의 거부 순서.** 형식 인자 → 경로 존재 → dataset·run 바인딩 → chunk set → (spz) 범위 → (spz v4)
  zstandard. 데이터 거부 (2) 가 의존성 없음 (4) 보다 먼저다 (viewer 와 같은 원칙).
* **`.partial` 정리.** `MinegsError` (처리된 거부) 와 파일을 만들지 못한 `OSError` (거부로 바꿈) 에서 `.partial`
  을 지운다. 그 밖의 예외는 crash 로 보고 `.partial` 을 남긴다 (`verify-export` 가 거부). `verify-export` 는 `export.json` 에 없는 파일이 디렉터리에 있어도
  거부한다.
* **section ring.** 빈 bin 은 bin 중심각에 대한 주기적 선형 보간 (`np.interp(period=2π)`) 으로 그린다. 저장된
  `center`·`tangent` 와 다시 계산한 값의 차이 (m, 부호 있는 각도 deg; 길이 0 인 tangent 는 "undefined") 를 layer
  note 로만 보인다.
* **CLI.** `viz view --describe` 는 부모 디렉터리를 만든다. `viz export` 의 `--format` 은 typer 필수 옵션이라
  없으면 typer 사용 오류 (exit 2) 다. 중복 형식도 거부한다.
* **golden-gate T15.** 기존 `tests/test_golden_gate.py` 를 고치지 않고 `tests/test_phase8_viewer.py::test_t15_*`
  로 새 key 와 명령 문자열을 단언한다 (같은 session fixture).
* **기존 테스트 갱신.** `tests/test_train_ingest_viz.py::test_splat_export` 는 지운 `write_splat` 대신
  `load_gaussians` + `formats.splat.encode` 로 같은 단언 (32·N 바이트) 을 한다.
* **`export` extra 하한.** 계약 AD-13·§5.6 은 `zstandard>=0.26,<1` 이었다. 0.26.0 은 Python ≥ 3.11 만 지원해
  CI 의 3.10 job 이 설치 단계에서 실패했다 (`b171160`). `zstandard>=0.25,<1` 로 바꿨다: 3.10 은 0.25.0 을 받고,
  Phase 8 export 테스트는 0.26.0 (로컬 3.11) 과 0.25.0 (로컬 `--target` 설치, 그리고 CI 3.10) 둘 다에서 통과한다.
  level 은 두 버전 모두 명시적으로 3 을 넘긴다.
* **장면의 입력 값과 문구 guard (hostile review 뒤).** layer 이름과 label 은 **template** 으로 저장한다
  (`runs/{run_id}`, `profile {profile}`, `depth_source not re-derived: {reason}` 등). 채울 값은 layer 의 `values`
  에, centreline 파일 이름은 `verbatim.paths` 에 둔다. guard 는 `SceneDescription` 전체를 key 와 값까지 훑되
  `verbatim`·`dataset`·`provenance` 와 각 layer 의 `name`·`values`·`sources`·`bindings` 만 뺀다. 그래서 run·profile·
  파일 이름에 guard 단어가 있어도 장면은 그려지고 (exit 0), minegs 가 쓴 문구만 검사된다. §4.2 의 layer 항목에
  `name_template`·`values` 두 key 가 더해졌다. adapter 는 화면에 그릴 때만 template 을 채운다.
* **화면에 보이는 것.** adapter 는 각 layer 의 label·note (채운 것), camera 역할 범례 (개수·색), 색 범례
  (interpolated bin·unobserved station·beyond scale·scrubber 강조) 를 GUI markdown 으로 보인다. interpolated bin
  색 (160,0,255) 과 beyond-scale 색 (255,0,255) 은 다르다.
* **scrubber.** 가장 가까운 station 은 `(|Δs|, chainage)` 사전순 최소로 고른다 (record 의 station 순서와 무관하게
  동률은 작은 chainage). 그 station 의 ring 을 굵은 흰 선으로 강조하고 (marker 와 별도 root
  `/scrubber_ring:<layer>` — viser 는 `/a/b` 를 `/a` 의 자식으로 그리므로 marker 아래에 두면 위치가 어긋난다),
  invalid 이면 강조를 숨긴다.
* **scene 경로.** 각 layer 는 `/layer:<name, '/'→':'>` 하나의 최상위 node 다. section 의 interpolated·unobserved
  하위 layer 가 부모 node 의 자식이 되어 부모 checkbox 로 함께 숨는 일이 없다.
* **화면의 입력 값.** GUI markdown 에 채우는 입력 값 (id·profile·경로·이유) 은 code span 으로 감싼다 (viser 는
  markdown 의 raw HTML 을 그대로 그린다). template 채우기는 한 번에 한 번만 한다 (채운 값을 다시 훑지 않는다).
* **frame label 하나.** viewer 가 읽는 PLY (`--tls`·init·golden-gate sample) 는 frame comment 가 둘 이상이거나
  `comment minegs frame=` 이 아니면 거부한다 (`read_ply` 는 마지막 것을 택한다).
* **입력 파싱 거부.** `VersionedModel.load` 가 JSON/YAML 파싱 오류를 `ContractError` 로 바꾼다 (run.json·chunk
  plan/set·export.json 모두). `--tls`·`--sections`·`--chunk-plan`·`--chunk-set` 은 파일, `--run`·`--golden-gate` 는
  디렉터리여야 한다. 깨진 PLY·centreline·golden-gate report 는 2 로 거부한다.
* **float32 검사 범위.** init·splat 중심·golden-gate sample·surface 도 TLS 처럼 cap **전에** 전체 배열을
  `check_float32_safe` 로 검사한다 (거부가 `--max-points` 에 달려 있지 않게).
* **같은 run 두 번.** plan 모드가 아니어도 같은 `run_id` 를 두 번 주면 거부한다 (한 run = 한 layer).
* **section 자기 일관성.** valid 인데 관측 bin 이 하나도 없거나, `None` radius 수가 `empty_bins` 와 다르면
  그리기 전에 거부한다. 저장된 tangent 와 다시 계산한 축 방향의 각도 차 (deg) 도 정보로 적는다.
* **export 강화.** `export.json` 의 `files[]`·`run` 은 typed model (`extra="forbid"`) 이다. `run_id` 는 하나의
  파일 이름이어야 한다 (`/`·`\`·`..` 거부). `--out-root` 가 파일이면 거부한다. `.splat` alpha 는 base 와 같은
  float64 sigmoid → float32 이다 (동률이 없으면 base 와 바이트가 같다). v4 reader 는 stream 안의 zstd frame 뒤
  여분 바이트·두 번째 frame 을 거부하고 (`allow_extra_data=False`), v3 reader 는 손상된 deflate (`zlib.error`) 를
  거부한다. float32 제곱 norm 이 0 이나 inf 가 되는 quaternion 은 load 시점에 거부한다. 같은 header 안의 두 번째
  `comment minegs frame=` 줄·두 번째 `format` 줄도 거부한다.
* **`roundtrip` 기록.** `within_format_quantum` 이라는 이름 대신 실제로 확인한 것만 적는다: `.spz` 는
  `streams_equal` 과 `position_within_quantum` (≤ 0.5/4096 m) 에 더해 위치·alpha·colour·log scale·rotation·SH 의
  decode 오차를 모두 기록하고, `.splat` 은 `position_and_scale_exact` 와 alpha·rgb·rotation 오차를 기록한다.
* **antialiased witness.** cfg.yml 두 곳은 값이 true 든 false 든 `{source, value, recorded}` 로 남긴다. argv 와
  profile 은 "켜짐" 만 증언할 수 있으므로 켜져 있을 때만 남는다.
* **포트.** serve 경로는 viser import 전에 `--port` 가 0–65535 인지 확인하고, viser 대신 먼저 127.0.0.1 에서
  `--port` 부터 최대 1000 개를 bind 해 보아 처음 되는 port 를 viser 에 넘긴다 (viser 의 walk 는 65535 를 넘거나
  1000 번 실패하면 server thread 가 죽고 CLI 가 멈췄다). 되는 port 가 없으면 거부 (2). viser 가 1.1.x 가 아니면
  `MissingDependencyError` (4) 다. CI 의 core job 도 `timeout-minutes: 60` 이다.
* **CI viz job.** `pytest -m viz` 를 tree 전체에 돌리고 (core extra·CPU torch 설치), `timeout-minutes: 20` 이다.
* **viser guard (2026-12-16, PO 결정 Phase 9 #25).** viser 1.1.1 은 기본 UI 에 Share 버튼을 보이고 서버가
  `ShareUrlRequest` handler 를 무조건 등록해, 버튼 하나로 `share.viser.studio` 공개 tunnel 이 열릴 수 있었다 (§1
  non-goal "share URL"). websockets 는 Origin 을 보지 않아, 사용자 브라우저에 열린 다른 페이지가
  `ws://127.0.0.1:<port>` 에 붙어 checkbox·slider·dropdown 값을 바꿀 수 있었다 (AD-9 "loopback 만" 의 빈틈).
  `serve` 는 server 를 `viz/viser_guard.py` 의 `new_server` 로 만들고, 그 뒤에 그린다. guard 가 걸린 server 를
  얻는 길은 `new_server` 하나다. 먼저 아무것도 listen 하기 전에 거부한다 (`ContractError`, 2): host 가
  `127.0.0.1` 이 아닐 때, port 80 일 때 (브라우저는 port 80 page 의 Origin 을 port 없이 `http://127.0.0.1` 로 보내므로
  어떤 브라우저도 붙을 수 없다), `share` 인자가 있을 때. 그 다음 첫 listen 부터 막는다: class 가
  `request_share_url` 을 거부하고 (viser 의 share handler 는 실행될 때 이 method 를 찾는다), viser 가 websocket
  server 를 속성에 넣는 순간 (`start()` 의 listen 전) Origin guard 를 단다. guard 는 websocket Origin 이
  `http://127.0.0.1:<port>`·`http://localhost:<port>` 와 정확히 같을 때만 받는다. 그 밖과 Origin 없음은 1008 로
  닫고, 그 client 의 message 는 (닫히기 전에 도착한 것도) 처리하지 않는다. Origin header 가 둘 이상이면 websockets 가
  handshake 를 400 으로 거부하고, guard 도 Origin 없음으로 본다. viser 는 거부된 client 에도 console 에
  `Connection opened` 를 찍지만, 그 client 는 바로 닫히고 data 를 받지 않는다. 그 다음 `harden` 을 부른다.
  `harden` 은 (1) Share 버튼을 숨긴다 (`configure_theme(show_share_button=False)`, 나중의 `configure_theme`
  호출에도 강제한다. 나머지 theme 값은 viser client 의 기본값과 같고, `show_logo=True` 가 client 의
  `?hideViserLogo` URL 인자를 덮는 것만 다르다). (2) share handler 둘을 지운다. `harden` 은 `new_server` 가 만들지
  않은 server 를 거부하고 멈춘다 (`ContractError`). 그런 server 는 constructor 부터 guard 없이 listen 했으므로,
  `harden` 전에 붙은 client 는 이미 backlog 를 받았고, 그때 보낸 share 요청은 원래의 `request_share_url` 을 쥔 채
  viser 의 thread pool 에서 기다리다 `harden` 뒤에 tunnel 을 열 수 있다 (server 를 멈춰도 viser 는 pool 에서 기다리는
  job 을 취소하지 않는다). 그래서 이 모듈을 재사용하는 쪽도 server 를
  `new_server` 로 만든다 (`harden` 만 부르면 거부된다). constructor 가 websocket server 를 넣은 뒤 예외를 내면
  `new_server` 는 server 를 멈추고 그 예외를 그대로 낸다. viser private 속성을 쓰므로 `VISER_RANGE` 고정에 더해,
  속성이 하나라도 없거나 websocket server 가 listen 뒤에 들어오면 theme·share handler 를 건드리기 전에 server 를
  멈추고 `MissingDependencyError` (4) 로 거부한다 (Origin guard 는 이미 달렸을 수 있지만 server 는 멈춘 상태다).
  class 가 share 를 거부하는 이름인 viser 의 `request_share_url` 이 base class 에 없으면 server 를 만들기 전에 같은
  이유 (4) 로 거부한다.
  거부 문구는 설치된 viser 버전과 guard 를 시험한 버전 (`pip install viser==1.1.1`) 을 적는다. 이 검사는 속성이
  있는지만 보므로, viser 1.1.x 를 올리면 `pytest -m viz` 를 다시 돌린다 (CI viz job 은 그때 설치된 버전을
  시험한다). 측정용 장면의 내용·label·판정·`--describe` 출력은 그대로다. 바뀐 사용법 둘: SSH port-forward 는 같은
  port 번호로 (`ssh -L <port>:127.0.0.1:<port>`) 해야 한다. 다른 local port 로 받으면 page 의 Origin 이 달라 1008 로
  닫히고 화면이 연결되지 않는다 (allowlist 는 넓히지 않는다). `--port 80` 은 port 80 에 bind 할 수 있을 때 (root, 또는
  `net.ipv4.ip_unprivileged_port_start` 가 80 이하) 위 이유로 거부된다 (2). bind 할 수 없으면 전과 같이 `bindable_port` 가
  bind 되는 다음 port (보통 1024) 로 옮긴다.
  남은 것: viser 의 HTTP 응답에는 X-Frame-Options·CSP `frame-ancestors` 가 없어 다른 페이지가 viewer 를 frame 으로
  띄울 수 있다 (frame 안의 websocket 은 viewer 자신의 Origin 이다). 사용자가 frame 안을 직접 눌러야 하고 viewer 는
  표시 전용이라 그대로 둔다. 테스트는 `tests/test_viewer_guard.py` 다 (순수 truth table·생성 거부는 core job, 실제
  viser·websocket 은 viz job). 기존 테스트 함수·assert 는 그대로이고, `tests/phase8_scene.py` 의 recording stand-in
  에 `new_server` recorder 를 더했다 (stand-in 에는 viser private API 가 없어 guard 가 거부한다). §1·AD-9 의 문장은
  바꾸지 않았다. 이 수정은 그 문장을 지키는 것이다.

### 12.3 negative test 대응 (§8)

| § 8 | 테스트 |
|---|---|
| T1 | `test_phase8_viewer.py::test_t1_*`, `test_phase8_export.py::test_t1_*` |
| T2–T7 | `test_phase8_viewer.py::test_t2_*` … `test_t7_*` |
| T8 | `test_phase8_viewer.py::test_t8_*` (thin·f_rest 7·uchar·ascii·big-endian·list·element·comment) |
| T9 | `test_phase8_viewer.py::test_t9_*`, `test_phase8_export.py::test_t9_*` (세 형식, export 디렉터리 없음) |
| T10–T14 | `test_phase8_viewer.py::test_t10_*` … `test_t14_*` |
| T15 | `test_phase8_viewer.py::test_t15_*` |
| T16–T18 | `test_phase8_viewer.py::test_t16_*` … `test_t18_*` (T18 picker 는 recording stand-in) |
| T19–T25 | `test_phase8_layers.py::test_t19_*` … `test_t25_*` |
| T26–T29 | `test_phase8_viewer.py::test_t26_*` … `test_t29_*` |
| T30–T31 | `test_phase8_viewer.py::test_t30_*`, `test_t31_*` (`@pytest.mark.viz`, CI `viz` job) |
| T32–T44 | `test_phase8_export.py::test_t32_*` … `test_t44_*` (T36 은 다섯 테스트, L1 은 `test_l1_*`) |
| T45 | 기존 compare-runs 테스트 (`tests/test_phase4_compare.py`) 가 바뀌지 않고 통과 |

추가: `test_the_run_layer_is_one_splat_layer_per_run_never_concatenated`,
`test_refusals_on_the_serve_path_never_construct_a_server`, `test_a_describe_file_is_written_once_and_never_over`,
`test_the_old_cli_spellings_are_usage_errors`.

hostile review 회귀 테스트 (§12.4) 는 각 파일 끝의 `test_review_*` 이고, docstring 이 finding id 를 적는다.

### 12.4 hostile review

한 번, bounded (Workflow `phase8-hostile-review`). 네 관점 (binding·frame·float32 / export·형식 / adapter·CI·의존성 /
layer·문구) 이 각자 AD-1–16·§5·§7 을 코드와 테스트로 추적했고, 관점마다 별도 검증자가 모든 finding 을 probe 로
반박하려 했다. **51 건 중 49 건 확인, 2 건 반박** (verify-export `--help` 가 guard 대상 아님 → 이미 대상;
golden-gate 문제 목록이 banner 에 없음 → §5.3.4 에 따라 `verbatim` 이 맞음). 확인된 49 건은 모두 고쳤고, 회귀
테스트는 `test_review_*` 다 (두 곳은 수정분 재검증이 빈틈을 찾아 그 뒤에 테스트를 더했다, 아래). 그중 blocking 이던 것:

| finding | 결함 | 수정 |
|---|---|---|
| export-formats-01 | `.splat` alpha 를 float32 sigmoid 로 계산해 동률 없는 입력에서도 base 와 바이트·순서가 달랐다 | float64 sigmoid → float32 (base 와 같음), base 공식과 바이트 비교 테스트 |
| export-formats-02 | 손상된 v3 deflate 가 `zlib.error` 로 exit 1 | `zlib.error` 도 `ContractError` |
| binding-frames-01 | `point_cloud/` 자체가 symlink 이면 바깥 model 이 바인딩되었다 | run 디렉터리에 anchor, 디렉터리 symlink 거부 |
| binding-frames-02 / layers-wording-1 | run·profile·파일 이름의 guard 단어가 exit 1 을 냈다 | template + `values`/`verbatim` 분리 (§12.2) |
| layers-wording-2 / adapter-ci-deps-1 | 화면에 label·note·범례가 하나도 보이지 않았다 (describe JSON 에만 있음) | GUI markdown 으로 표시, 색 범례 |
| adapter-ci-deps-2 | camera picker 가 다른 camera 의 이미지를 이전 이름으로 보였다 | label 갱신, "(none)" 이면 숨김 |

should_fix 이던 것: v4 stream 안 여분 바이트 수용, 파싱 오류·누락 key 의 exit 1 (export.json·run.json·chunk set·
golden-gate report·PLY·centreline), 파일인 `--out-root`/`--describe` 부모, `run_id` 경로 탈출, float32 norm 이
깨지는 quaternion, cap 에 달린 float32 거부, 같은 run 두 번, golden-gate sample label 테스트 없음, section 자기
불일치의 exit 1, ring 공식·heatmap 방향·chunk 행을 잡지 못하던 테스트, stable 정렬·SH bucket·rotation 을 잡지
못하던 테스트, `within_format_quantum` 과장, scrubber 동률·강조 없음, 범위 밖 `--port` 로 CLI 멈춤, 호환되지 않는
viser 의 exit 1, T30 이 모든 layer·callback 을 보지 않음, serve 성공 경로 테스트 없음. nit: 동어반복 assert,
guard 가 legend key 등을 보지 않음, interpolated layer cap, tangent 편차, `inf` heatmap scale, checkbox 가 하위
layer 까지 토글, cfg false witness 누락, 중복 frame comment, viz job 범위, serve 경로 거부 테스트 한 행뿐.

수정이 실제로 잡히는지 확인하려고 핵심 수정 여섯 개를 하나씩 되돌려 보았다 (bin 중심 θ 의 +0.5, float64 sigmoid,
stable 정렬, SH bucket, rotation 정규화, `point_cloud/` anchor): 각각 해당 회귀 테스트가 실패한다. 나머지 수정은
되돌려 보지 않았다.

**수정분 재검증** (Workflow `phase8-fix-reverify`, 두 관점 + 관점마다 반박 검증자): 16 건 확인, 모두 고쳤다
(`test_reverify_*`). blocking 하나: 새로 넣은 ring 강조가 scrubber marker 의 viser 자식 node 여서 marker 위치만큼
밀려 (약 2 배 좌표) 그려졌다 → 별도 root, 실제 viser 로 위치를 단언하는 `viz` 테스트. should_fix: port walk 가
65535 를 넘으면 CLI 가 멈춤 (→ 먼저 bind 해 보는 walk), `--tls`·init·golden-gate sample 의 두 번째 frame comment
(→ 하나의 minegs label 만), GUI markdown 의 입력 값이 raw HTML 로 그려짐 (→ code span). nit: checkbox 회귀
테스트가 실패할 수 없었음·하위 layer 가 부모 node 아래에 있음 (→ 평평한 scene 경로와 그 테스트), port·version
테스트가 되돌리면 멈춤 (→ adapter 시계 대체, core job timeout), surface·golden-gate 의 float32 전체 검사 테스트 없음
(→ golden-gate 테스트 추가; surface 는 digest 를 다시 봉인해야 해서 테스트하지 않음), tangent 편차가 0–90 으로
접힘, OS 가 만들 수 없는 `run_id` 의 exit 1·`.partial` (→ 제어 문자·길이 거부, `OSError` 를 거부로), template 을
두 번 채움, §12.2 의 서로 어긋난 문장 (→ 이 절을 정리).

### 12.5 검증

Phase 8 마지막 commit `7cfbae1` 기준 (2026-12-09). 이후 commit (실데이터 gate 준비) 의 수치는 이 표에 넣지 않는다.

| 항목 | 결과 |
|---|---|
| `ruff check .` / `ruff format --check .` | 둘 다 통과 (로컬, CI core job 3 개) |
| core `pytest -m "not viz"` (로컬, Python 3.11, torch 2.15.0 CUDA 빌드지만 CUDA 장치 없음) | 1108 passed, 1 skipped, 3 deselected. skip 1 건은 base 와 같은 live RunPod opt-in (`tests/test_phase6_live.py`) |
| core job (CI, 3.10/3.11/3.12, CPU torch 2.15.0) | 세 버전 모두 green. 3.11 로그: 1108 passed, 1 skipped, 3 deselected |
| viz job (CI, 3.11, viser 1.1.1, `MINEGS_REQUIRE_VIZ=1`, CPU torch) | `pytest -m viz`: 3 passed, 1109 deselected. 로컬도 3 passed (실제 viser, 127.0.0.1) |
| torch 테스트 | core 전체가 torch 를 설치한 상태로 돈다 (로컬과 CI 모두). CUDA·gsplat 은 없으므로 실제 GPU 경로는 실행하지 않았다 |
| CI CLI smoke | `phase 8 scene description smoke ok`, `phase 8 fail-closed smoke ok` (`viz view --describe`, `viz export --format ply --format splat`, `viz verify-export`, 없는 run·format 없는 export 의 거부) |
| 테스트 수 | base 1009 collected → 1112 collected (+103: core 1109 + viz 3). 삭제한 테스트 없음 |
| CI 이력 | `b171160`·`22bd4b8` 은 3.10 job 이 red (zstandard 0.26 이 Python ≥3.11 만 지원). `ebcdef6` 에서 extra 를 `>=0.25,<1` 로 넓혀 green, 그 뒤 commit 은 전부 green |

실행하지 않은 것: H1 (외부 도구에서 `.splat`/`.spz` 를 여는 관찰), G2 (실데이터 장면의 사람 리뷰), Niantic SPZ
reference 구현과의 교차 검증 (빌드·실행하지 않았다. 읽기만 했다). `docs/PHASE8_ACCEPTANCE.md` 의 H1/G2 표는
비어 있다.

### 12.6 한계와 미룬 것

* **external-tool compatibility: NOT VERIFIED.** reference SPZ library 의 build·실행은 이 환경에서 하지 않았다
  (읽기만). 바이트 conformance 는 손으로 유도한 golden bytes (L2) 와 독립 decoder (L1) 뿐이다. H1 은 사람 기록
  (`docs/PHASE8_ACCEPTANCE.md`) 전까지 수행되지 않은 것이다.
* **G2 (실데이터 사람 검토): NOT PERFORMED**, real data NOT USED. 합성 walk-through 도 하지 않았다.
* **viewer 의 실제 브라우저 렌더링은 시험하지 않았다.** CI `viz` job 은 127.0.0.1 server 가 뜨고 handle 이 생기는
  것까지만 본다. 화면에 무엇이 보이는지는 G2/H1 의 사람 관찰이다.
* splat covariance 는 viser 1.1.x 가 float16 으로 pack 한다 (display 전용, §13 #5).
* 축 변환 (RUB/RDF) 없음 (§13 #1). 외부 도구에서 갱도가 옆으로 누워 보일 수 있다.
* mesh layer 없음 (mesh producer 없음). epoch before/after 없음 (Phase 7 미구현). FastAPI 계획 없음.
* chunk set 단위 export 는 미룸 (§13 #12). ±2048 m 밖 Gaussian 의 `.spz` 는 거부 (§13 #4).

### 12.7 H1 준비 (2026-12-13)

PO 결정 (2026-12-13): "Phase 8 개발" 은 H1 준비다. 이 절은 그 작업 (base `main @ a40e6ca`) 이 정한
것을 적는다. §0–§11·§13 은 바꾸지 않았다. H1 은 수행하지 않았고, 도구 목록·reviewer 는 여전히 PO 미지정이다
(§13 #6). status 는 그대로다:

```
External-tool compatibility (H1): NOT VERIFIED (H1 not performed)
Human review (G2): NOT PERFORMED
```

**PO 확인 항목.** 계약 문구를 이 작업이 읽은 방식이다. ACCEPTANCE 의 해당 자리에 "(PO 확인 n)" 으로 표시했다. 바꾸려면
PO 결정이 필요하다.
1. 생성기는 패키지 밖의 `scripts/phase8_h1_sample.py` 이고 minegs 명령·옵션이 아니다 (§6 그대로). 설치되는 패키지에
   "손으로 쓴 SUCCEEDED run" 을 만드는 함수를 두지 않으려는 것이다.
2. 손으로 쓴 run 의 status `SUCCEEDED` 는 export binding 의 전제 (AD-3) 이고, 이 기록에서는 "기록이 끝났고 final model
   이 있다" 는 뜻이다. 학습했다는 뜻이 아니다 (backend·runner·profile label 이 그렇게 말한다).
3. §9 의 "상태 문구는 기록을 더하는 PR 에서만 바뀐다" 를 기록 PR 이 함께 바꾸는 목록으로 읽는다 (ACCEPTANCE H1.0):
   (1) H1 표의 줄. (2) 기록 뒤에 틀린 말이 되는 문장 모두 (테스트의 `H1_STATUS_SENTENCES` 와 `STATUS` 가 고정한
   목록): ACCEPTANCE 첫머리의 H1 줄, README 의 Phase 8 status 행과 Phase 8 절의 외부 도구 NOT VERIFIED 문장과 "H1 준비"
   문단의 "H1 은 수행되지 않았다", ROADMAP 의 Phase 8 status 행과 Phase 8 절의 외부 도구 NOT VERIFIED 문장과
   "H1 준비" 문장의 "H1 은 수행되지 않았다", ARCHITECTURE §12 의 외부 도구 NOT VERIFIED 문장, 생성기의 `STATUS_H1`.
   (3) status 테스트와 문서 guard 를 ACCEPTANCE H1.0 의 방법으로만 고치는 것 (새 status 문장을 글자 그대로 허용
   목록에, 지정된 도구 이름을 도구 목록에 더하고, 검사 범위를 줄이거나 테스트를 지우지 않는다). §12 의 날짜가 붙은
   기록은 고치지 않는다. G2 기록 PR 도 같은 일을 한다. 그 문장은 ACCEPTANCE 첫머리의 G2 줄과 G2 절의 "실데이터가
   있어야 하므로 막혀 있다", README·ROADMAP 의 Phase 8 status 행의 human review·real data 문구, ROADMAP Phase 8 절의
   "human review NOT PERFORMED, real data NOT USED", 생성기의 `STATUS_G2` 다 (테스트의 `G2_STATUS_SENTENCES` 와
   `STATUS`). 이 목록은 Phase 8 문서 안의 것이고, G2 기록이 다른 Phase 의 기록 (0C G2 DEFERRED 등) 까지 바꾸는지는
   G2 를 시작할 수 있게 될 때 PO 가 정한다.
4. 도구 목록·reviewer 의 지정 (§13 #6) 은 기록 PR 이 아니라 그보다 먼저 merge 되는 PR 이 적는다. §13 이 결정은
   "계약 개정과 ARCHITECTURE §14 기록으로만" 바뀐다고 하기 때문이다. ACCEPTANCE 첫머리의 "PO 미지정" 줄, H1.0 의
   "지금은 미지정이다", ROADMAP 의 같은 말도 그 PR 에서 바뀐다. H1 관찰은 그 지정이 있어야 시작한다 (H1.0 시작 조건).
5. H1 표의 한 줄은 파일 하나 × 도구 version 하나다 (기록 규칙). 기록 뒤의 status 문구는 §9 가 허락하는
   "<format> observed loading in <tool> <version>" 이고, 기록된 형식 (표의 `format` 칸처럼, 예: `spz v4`)·도구·version
   을 넘지 않는다.
6. §9 의 "loads Y/N" 과 "보이는 개수": Y 는 오류 없이 Gaussian 이 화면에 그려진 것 (화면 없는 loader 는 오류 없이
   개수를 돌려준 것), 오류·빈 화면·멈춤·그 형식을 여는 메뉴 없음은 N 이다. 개수는 도구가 보이는 값이고, 보이지 않으면
   `not shown` 이다.
7. §9 의 "위로 보이는 축": 화면 위를 향하는 팔의 저장 축 (아래를 향하면 그 음의 축), turntable 궤도면 돌려도 수직으로
   남는 축이다. 어느 팔도 수직에서 약 30° 안에 없으면 `none`, 화면 없는 loader 는 `n/a` 다.
8. §4.4 의 "screenshot paths" 는 PR 대화에 첨부한 파일의 이름과 그 첨부 URL 이다. 이름만으로는 commit 된 줄에서 그림을
   찾을 수 없다. screenshot 은 commit 하지 않는다.
9. §9 의 "usability only 로 기록" 은 ACCEPTANCE 끝의 별도 절과 표다 (§4.4 의 두 표와 열이 다르다).
10. H1 기록 뒤 생성기의 `STATUS_H1` 은 ACCEPTANCE 첫머리의 새 H1 줄과 같은 문장으로 바꾼다 (G2 뒤의 `STATUS_G2` 도
    같다). 새로 만든 bundle 의 `.splat`·`.spz` 는 기록된 파일과 바이트가 다를 수 있으므로, bundle 마다 참인 다른 문구
    (예: "이 bundle 의 파일은 기록되지 않았다") 도 고를 수 있다.
11. §9 의 "기록된 export" 는 `export.json` 이 있고 `minegs viz verify-export` 가 exit 0 인 export 다. 기록은 export_id 와
    파일 sha256 으로 인용하고 `export.json` 은 첨부하지 않는다 (run 디렉터리의 절대 경로와 컴퓨터 이름을 담는다).
    commit 하지 않는 sample 의 export 도 이렇게 인용한다.

구현하며 정한 것 (계약이 비어 있던 곳. 계약 문구의 해석은 위 PO 확인 항목이다):

* **생성기 (PO 확인 1).** `python scripts/phase8_h1_sample.py <OUT>` 로 실행한다 (`pyproject.toml` 은 `minegs*` 만
  담으므로 wheel 에 들어가지 않는다). import 된 minegs 가 이 checkout 이 아니면 거부한다 (exit 2,
  `pip install -e ".[export]"` 안내). run 에 적히는 git commit 과 생성기 sha256 이 같은 tree 를 가리키게 하려는 것이다.
  인자를 읽기 전에는 표준 library 만 import 한다. 그래서 numpy 나 minegs 가 없으면 traceback 이 아니라 거부다.
* **재사용한 code path.** 생성기는 CLI 가 감싸는 함수를 process 안에서 그대로 부른다: `core.synthetic.generate`
  (`dataset synthetic`), `viz.export.export_run` (`viz export`), `viz.export.verify_export` (`viz verify-export`),
  `viz.scene.build_scene` (`viz view --describe`, 파일을 쓰지 않는 preflight). 생성기 자신은 subprocess 를 시작하지
  않는다. minegs provenance stamp 가 git 과 colmap·ffmpeg·pdal·rclone 에 version 을 묻는 것은 기존 동작이다. 텍스트
  쓰기는 모두 `encoding="utf-8"`, `newline="\n"` 이다. exit code 는 0 (완료), 2 (거부), 4 (zstandard 없음), 1 (버그)
  이다. 쓰기 전의 거부는 아무것도 쓰지 않고 "Nothing was written" 이라고 말한다. 쓰기 시작한 뒤의 거부와 예기치 않은
  오류는 `<OUT>` 을 지우고 다시 실행하라는 문장으로 끝난다. exit 4 는 minegs 의 일반 안내
  (`pip install 'minegs[export]'`) 뒤에 이 checkout 의 설치 (`In this checkout (<checkout>) run pip install -e ".[export]"`)
  를 덧붙인다.
* **label (PO 확인 2, schema 변경 없음).** `backend = {name: handmade_h1_sample, version: "1", generator:
  scripts/phase8_h1_sample.py, trained: "no", note: "Gaussian parameters written by hand; no training run, no GPU, no real
  data"}`, `runner = handwritten_no_execution`, `profile = {name: h1_handmade_not_trained, sh_degree: 0 | 3, note: …}`,
  `command = []`, `runtime = {}`, `trainer_config = {}`, 나머지 실행 필드는 모두 null 이다. `final_model =
  point_cloud/h1_axes.ply` (step 번호 없음). `T_local_from_internal` 은 항등이다: model 을 `LOCAL_METRIC` 미터로 직접
  썼다. provenance 는 parent 로 dataset_id 를, source asset 으로 생성기 파일 (POSIX 상대 경로와 sha256) 을 담는다.
  `check_run_binding`·`load_bound_run` 은 backend·runner·profile 을 읽지 않고, `export.json` 은 `run.runner` 와
  `run.profile` (name) 을 옮기며 `run.real_gpu_training` 을 false 로 적는다. 정직한 label 을 거부하는 곳이 없으므로
  학습 기록을 꾸밀 일이 없었다.
* **dataset.** `SyntheticSpec(dataset_id="h1_sample_synthetic_v001", length_m=60, station_spacing_m=15,
  image_size=32)`. export 가 run 을 dataset 에 묶기 때문에만 있다. 그 갱도는 Gaussian 의 출처가 아니다.
* **무늬 (pattern version 1).** `LOCAL_METRIC` 미터, 저장 그대로 (변환 없음). 흰 원점 1 개 (log scale −3.25, σ 0.039 m),
  양의 방향 팔 셋에 0.125 m 간격 구슬 (log scale −3.75): +x 빨강 8 개, +y 초록 16 개, +z 파랑 24 개. 팔마다 끝 1 개가
  (n+1)·0.125 m 에 있고 log scale (−3.0, −4.5, −4.5) 이며 rotation 으로 팔 방향에 눕혀 있다. 합계 52. DC ±1.6, opacity
  logit 3.0. 위치는 1/4096 m, log scale 은 1/16 격자 위라서 `.spz` 의 위치·scale decode 오차가 0 이다. SH 3 변형
  `h1_axes_sh3` 은 위치·DC 가 같고 `f_rest_1` = +0.5 만 0 이 아니다 (빨강 channel, 카메라→Gaussian 방향의 z 성분에
  곱해지는 degree 1 계수). 0.5 는 `.spz` 의 degree 1 격자 위 (byte 192) 라서 SH decode 오차도 0 이다 (v4·v3). 3DGS
  reference 식으로 계산하면 −z 쪽에서 볼 때 더 빨갛고 +z 쪽에서 볼 때 덜 빨갛다. 저장 값의 계산이고 도구에 대한 주장이
  아니다. +z 는 viewer 의 가정일 뿐이고 (§13 #1) 도구가 위로 보이는 축은 reviewer 가 적는다.
* **export.** export 4 개, 파일 7 개, 파일마다 52 개: `h1_axes_sh0` 의 `ply`·`splat`·`spz` v4 와 `spz` v3,
  `h1_axes_sh3` 의 `ply`·`spz` v4 와 `spz` v3. `.splat` 은 `f_rest` 를 버리므로 (§5.4.3) `h1_axes_sh3.splat` 은 만들지
  않는다. sh0 의 `.splat` 과 바이트가 같기 때문이다.
* **manifest.** `h1_sample.json` 다음 `H1_SAMPLE.md` (영어, 생성물) 를 네 export 를 모두 `verify_export` 로 다시 읽은
  뒤 맨 마지막에 쓴다 (UTF-8, BOM 없음, LF, POSIX 상대 경로만). 내용: status 두 줄, provenance 문장, export_id, 파일
  경로·형식·version·sha256·크기·개수·SH degree, 만들지 않은 파일과 이유, 색·축 key, 파일 기록에서 끌어낸 Gaussian 수,
  `fixture_values_not_claims` 목록, `<OUT>` 에서 실행할 `verify-export` 명령과 viewer 명령, ACCEPTANCE H1 표에 옮길 줄의
  틀 7 개 (fenced code block, §4.4 열 순서, Markdown 에서 HTML 로 읽히지 않는 `{…}` 자리 표시). fixture 목록은 출처처럼
  읽힐 수 있는 값이 주장이 아님을 적는다: 합성 manifest 의 source `tls`·pano_convention `E57Embedded`·`capture_epoch`·
  scale basis, `T_tls_from_local` (`core/synthetic.py` 의 float32 시험용 offset 318300, 4012300, 120 에 갱도 중심을 더한
  값, 위치가 아님), `provenance.tool_versions` (설치된 package 목록, 쓰였다는 뜻 아님), status succeeded (AD-3 전제),
  antialiased 고정 문구, `axes.reader_assumption` (계약이 spz reference 를 읽은 내용, §5.4.5). 이 값들은 하나도 바꾸지
  않았다. `scene.json` 은 쓰지 않는다. viewer 명령은 reviewer 가 날짜를 넣은 새 파일 이름
  (`review/scene_{YYYYMMDD}.json`) 으로 쓴다. 날짜 자리 표시는 생성기·ACCEPTANCE·이 절 모두 `{YYYYMMDD}` 한 가지다.
  파일 이름 안에 있어 Markdown 에서 HTML 태그로 숨지 않고, 바꾸지 않은 채 실행해도 shell redirect 가 되지 않는다. 경로
  전체를 가리키는 `<OUT>`·`<export_id>`·`<file>` 은 ACCEPTANCE 의 명령에서 따옴표 안에 둔다 (생성기의 `cd "<OUT>"` 와
  같다). 어느 자리 표시든 실행 전에 바꾼다.
* **출력 위치.** `<OUT>` 은 새 (또는 빈) 디렉터리이고 checkout 밖이어야 한다. `data/` 를 포함해 checkout 안 전체를
  거부한다 (`data/` 는 원본 실데이터의 자리다). 입력한 대로의 절대 경로 (`..` 는 글자로 접는다) 와 link 를 따라간
  경로를, 그대로의 checkout·`data/` 와 link 를 따라간 checkout·`data/` 에 비교한다. 그리고 `<OUT>` 에서 위로 올라가며
  있는 디렉터리마다 checkout·`data/` 와 같은 디렉터리인지 (`os.path.samefile`) 본다. 그래서 다른 디스크로 가는 `data/`
  link·junction, 밖에서 안으로 가는 link, 대소문자를 가리지 않는 volume 의 다른 표기, bind mount 도 거부된다. 일반
  파일 아래의 경로, 경로 해석 오류, link loop, 만들 수 없는 `<OUT>` 도 쓰기 전의 거부다. `<OUT>` 은 마지막 검사로
  만들고, 실패하면 그때 만든 parent 디렉터리를 지운 뒤 거부한다. POSIX 에서 Python 이 UTF-8 로 바꾸지 않는 비 UTF-8
  locale (예: EUC-KR. C·POSIX 는 Python 3.10 이상이 UTF-8 로 다룬다) 이 읽을 수 없는 경로와 zstandard 없음 (exit 4) 도
  아무것도 쓰기 전에 거부한다. 거부 문장은 ASCII 경로나 UTF-8 locale 을 권한다.
* **ACCEPTANCE.** H1 절차를 H1.0 (시작 조건과 범위) · H1.1 (sample 만들기) · H1.2 (key) · H1.3 (기록 규칙) 으로 다시
  썼다. §4.4 의 H1·G2 표의 열은 바꾸지 않았다. 첫머리는 둘로 나눴다: H1·G2 status 두 줄은 기록 PR 에서만 바뀌고
  (PO 확인 3), "H1 도구 목록·reviewer" 줄은 지정 PR 에서 바뀐다 (PO 확인 4). 전에는 "이 파일이 처음 만들어진 시점" 의
  기록이었다. H1.0 은 지정 확인을 시작 조건으로 두고, 기록 PR 이 바꾸는 문장과 테스트를 고치는 방법을 적는다. 해석한
  자리에는 "(PO 확인 n)" 을 붙였다. §9 의 "usability only" walk-through 는 맨 끝의 별도 절과 표다 (PO 확인 9).
  walk-through 는 bundle 로 `build_scene` 을 돌려 본 장면을 적는다: 합성 갱도 벽 (init) 이 원점에서 약 2.5 m 부터라서
  +z 팔의 끝 쪽은 벽에 걸치거나 벽 밖에 있고, 노란 centerline 이 원점 약 0.03 m 옆을 +x 팔과 거의 나란히 지나고, 파랑
  train frustum 둘이 약 1.3 m 에 있다. 무늬만 보려면 `init`·`centerline`·`holdout`·`cameras` 를 모두 끈다
  (`--no-init` 는 init 만 뺀다).
* **테스트.** `tests/test_phase8_h1_sample.py` (core job, ci.yml 변경 없음). 생성기를 공백·한글 경로와 한글을 못 쓰는
  stdout (`PYTHONIOENCODING=ascii`) 으로 끝까지 실행한다. 파일은 형식 정의로 decode 하고 (writer 를 쓰지 않는다),
  reviewer 가 읽는 것을 그 값과 비교한다. 확인하는 것:
  * 네 export 의 `verify-export`. `h1_sample.json` 과 `H1_SAMPLE.md` 파일 표의 id·sha256·개수·SH degree·형식·version
    (표의 칸은 모두 파일에서 만든 값과 같아야 한다), 파일 수 문장.
  * 무늬 (PLY 와 `.spz` SH stream). 색·축 key 는 JSON key, `H1_SAMPLE.md` key 표와 길이 순서 문장, ACCEPTANCE H1.2 표
    (모양 칸의 σ 포함) 와 길이 순서·원점 간격 문장 모두를 decode 한 위치·DC·scale 에서 만든 값과 비교한다. SH 변형의 읽는 법 ("−z 쪽에서 더 빨갛다")
    은 decode 한 계수로 3DGS reference 식을 계산해 JSON·`H1_SAMPLE.md`·ACCEPTANCE (예시 값 포함) 와 비교한다.
  * label: backend·runner·profile 전체, provenance 문장과 fixture 문장 여섯 개를 글자 그대로, 비어 있는 실행 필드,
    만들지 않은 파일과 이유, manifest 의 git commit = run 의 commit.
  * bundle 의 글: `H1_SAMPLE.md` 의 줄을 모두 고정한다. 표와 fenced block 밖의 줄은 글자 그대로 (시각·commit·
    version·export_id·sha256 만 이름으로 바꿔 비교), 표와 block 은 그 수와 자리를 함께 본다. status block 과 두 명령
    block 은 줄마다 같아야 하고, 파일 표·key 표·줄 틀 block 은 파일에서 만든 값과 같아야 한다. bundle 은 도구를 세
    고정 문자열 (status 줄, `antimatter15 32-byte`, `axes.reader_assumption` fixture 문장) 에서만 부른다.
  * bundle 이 출력하는 viewer 명령의 실행. ACCEPTANCE 의 명령 block 이 bundle 과 같은 `cd "<OUT>"` 로 시작하고 H1.3 이
    "Re-check every export" 절을 가리킴. walk-through 가 적은 장면 (layer 목록, 벽 거리, centerline, 가까운 frustum)
    이 `build_scene` 결과와 같음.
  * `.ply` 두 파일의 sha256. manifest 를 JSON 다음 Markdown 순서로 쓰고, 다시 쓰면 바이트가 같음.
  * 거부 경로 (모두 아무것도 쓰지 않음): 비어 있지 않은 `<OUT>`; checkout 안 (절대 경로, checkout 에서 실행한 상대 경로
    `h1`·`data/h1`·`elsewhere/../h1`·`.`); link 로 닿는 checkout (다른 디스크로 가는 `data/` link, 그 실제 위치, 밖에서
    `data/` 로 가는 link, 아직 없는 이름으로 가는 link, link 뒤의 `..`); 경로 해석이 link 를 따르지 않는 다른 이름
    (모의. checkout 과 `data/` 아래의 있는 디렉터리를 지나는 경로, 다른 디스크에 있는 `data/` 의 실제 위치를
    checkout 을 지나지 않는 다른 이름으로 가리키는 경로 포함. 대소문자를 가리지 않는 volume 이면 실제 대소문자도); 일반 파일 아래의 경로; 만들 수 없는 `<OUT>` (그때 만든 parent 만 지움); link loop; numpy·minegs 없음
    (stub module 로 가린 subprocess); 다른 checkout 의 minegs; zstandard 없음; 비 UTF-8 locale. checkout 검사는
    stand-in checkout 으로만 한다.
  * 쓰기 시작한 뒤: 다시 읽히지 않는 export (exit 2), 예기치 않은 오류 (두 번째 export 의 `OSError`, preflight 의
    `RuntimeError`: exit 1, "unexpected error", 상대 경로로 준 `<OUT>` 을 절대 경로로 지우라는 문장, manifest 없음).
  * encoding·shell 정적 검사, §4.4 열, ACCEPTANCE 세 표의 줄 완결성 (오류 메시지는 `{}`·`<>` 를 `()` 로 옮기면 받는다).
  * status: 기록 PR 이 바꾸는 문장 (PO 확인 3 의 목록과 G2 의 문장) 을 모두 고정한다. 이 절의 status block 은 날짜가
    붙은 기록으로 따로 고정한다 (기록 PR 이 고치지 않는다).
  * Phase 8 문서의 주장 guard (줄 단위): README·ROADMAP 의 Phase 8 절과 status 행, ARCHITECTURE §12, ACCEPTANCE (기록한
    표의 줄은 빼고), 이 절. 허용 구절을 지운 나머지에서 영어 claim 단어는 어디서나, 도구 이름이 있으면 영어 동사·판정
    말 (부정이어도) 과 한국어 claim 동사 (어간마다 같은 어미 묶음, 같은 절에 부정이 없을 때) 를 잡는다. G2·G3 이
    판정의 주어인 줄 (`GATE_CLAIM` 의 말, 같은 절에 부정이 없을 때) 도 잡는다. 도구 이름과 G2·G3 은 바로 뒤에 붙은
    한국어 조사 (`SuperSplat에서`, `G2는`) 가 있어도 찾는다. 절은 `;`·`:`·`,`·괄호·문장 끝·대조 어미 (`지만` 등) 에서
    나눈다. 놓치면 안 되는 줄 (probe, 절 나누기가 있어야 잡히는 줄 포함) 과 잡으면 안 되는 줄을 함께 시험하고, guard
    가 빼는 줄이 기록한 표의 줄뿐인지도 본다.
* **고정한 `.ply` digest (pattern version 1).** `h1_axes_sh0.ply` `93016d22…`, `h1_axes_sh3.ply` `df85114f…` (전체 값은
  테스트에 있다). 바뀌면 이전 기록이 다른 바이트를 인용하게 되므로 `PATTERN_VERSION` 을 올리고 ACCEPTANCE 에 적는다.
* **검증 (2026-12-13, Python 3.11, 로컬).** `ruff check .`·`ruff format --check .` 통과. 아래는 모두
  minegs 를 그 사본에서 import 하는 scratch 사본에서 돌렸다. 새 테스트 28 개가 약 7 s 에 통과한다 (Python 3.10·3.12
  에서도 28 개). `tests/test_phase8_*.py`·`tests/test_text_encoding.py`·`tests/test_gate_prep.py` 는 210 개 통과
  (viz 표시 3 개 포함, viser 1.1.1). core `pytest -m "not viz"` 는 1836 개 통과, 1 개 skip (live RunPod opt-in),
  3 개 deselect. `pytest -m viz` 는 3 개 통과. 수집 수는 `a40e6ca` 1812 개, 작업 트리 1840 개 (+28, 새 테스트 파일).
  생성기를 ASCII 경로와 공백·한글 경로에 실행했다: 둘 다 exit 0, 네 export 모두 `minegs viz verify-export` exit 0,
  두 `.ply` 의 sha256 은 위 고정값과 같다. site-packages 없이 실행하면 exit 2 이고 "numpy is not importable …
  Nothing was written" 이라고 말한다. 이 문서의 §0–§11·§13 은 `a40e6ca` 와 바이트가 같다.
* **review 이력.** 구현 뒤 review 를 세 번 했다 (`e8589f6`·`3d01283` 뒤, 그리고 그 반영의 검증). 찾은 것은 reviewer 가
  읽는 `H1_SAMPLE.md` 를 보지 않던 테스트, link 로 닿는 `data/`, import 때의 numpy, 시험되지 않은 crash 분기, 문서
  guard 의 범위·어형·조사·부정 처리, 기록 PR 목록과 "PO 확인" 표시의 누락이다. 모두 반영했고, review 와 검증이 만든
  변이는 동등 변이 5 개 (inode 번호가 0 인 file system 에서만 다른 것, 입력한 경로와 해석한 경로 중 한쪽만 보아도
  같은 것 셋, 아직 없는 기록 줄에서만 다른 것) 를 빼고 모두 테스트가 잡는다. H1.0 대로 한 H1 기록 PR 과 G2 기록 PR 을
  사본에 흉내 내면 테스트가 모두 통과한다.

한계:

* `export.json` 은 `run.run_dir` 절대 경로와 `provenance.host` 를 담는다 (schema 그대로). 그래서 bundle 의 파일은 PR 에
  첨부하지 않고 export_id 와 sha256 으로 인용한다 (PO 확인 11).
* Python 이 UTF-8 로 바꾸지 않는 비 UTF-8 locale 에서 그 locale 로 읽을 수 없는 비 ASCII 경로로 export 하면
  `export.json` 쓰기에서 `UnicodeEncodeError` 가 난다 (기존 동작, C locale 에서 Python 의 UTF-8 전환을 끄고 재현).
  생성기는 그런 경로를 미리 거부할 뿐이고 export 자체는 바꾸지 않았다. EUC-KR 같은 locale 에서 그 locale 로 읽히는
  한글 경로는 시험하지 않았다.
* `.splat`·`.spz` 바이트는 numpy (float32 `exp`), zstandard, zlib, Python version 과 OS 에 따라 다를 수 있어 고정하지
  않았다. `.spz` v3 의 gzip header 는 OS byte 를 담고 그 값이 Python version 에 따라 다르다 (예: 3.10 과 3.11). 기록은
  연 파일의 sha256 을 적는다.
* Windows·macOS 에서 실행한 기록은 없다 (CI 는 Linux). Windows 대비는 정적 검사 (encoding, shell 없음, POSIX 상대 경로)
  와 ASCII locale·ascii stdout 실행뿐이고, junction·대소문자를 가리지 않는 volume 의 거부는 Linux 의 symlink 와 모의로만
  시험했다. OneDrive·백신이 export 의 `.partial` 디렉터리 rename 을 막으면 exit 1 이 날 수 있다 (export 는 바꾸지
  않았다). ACCEPTANCE 는 짧은 로컬·비동기화 폴더를 쓰고, 멈추면 `<OUT>` 을 지우고 다시 만들라고 적는다.
* 문서 guard 는 줄 단위이고 단어 목록만 안다. 목록에 없는 말, 이름 없는 도구에 대한 주장, 여러 줄에 나뉜 주장, 같은
  절에 부정이 있는 한국어 문장, 기록한 표의 칸에 적힌 말은 걸러 내지 못한다. 기록 PR 은 status 문구와 함께 이 guard 와
  status 테스트를 ACCEPTANCE H1.0 의 방법으로 고친다.
* walk-through 의 장면 설명 (벽 거리, centerline, frustum) 은 합성 fixture (`core/synthetic.py`) 의 값이다. fixture 가
  바뀌면 테스트가 실패하고 ACCEPTANCE 를 고쳐야 한다.

### 12.8 Phase 9 계약의 개정 표시 (2026-12-16)

Phase 9 계약 (`docs/PHASE9_CONTRACT.md` §14) 이 이 계약을 시각용 모드에 한해 개정한다. §0–§11·§13 의 본문은 고치지
않았다 (Phase 9 #21). 효력: Phase 9 계약 freeze (PO 결정 2026-12-16, PO 가 그 PR 을 merge 한 때) 부터다. 측정용
`viz view`·`viz export` 의 규칙은 그대로다. 아래 `:N` 은 이 파일의 줄이고, 코드 줄 (`viz/viser_adapter.py:166-170`) 은 base
`359c388` 기준이다 (이 계약의 인용 규칙이 정한 base `d0792f02` 에는 그 파일이 없다).

* R1 (§1 목적 1, `:49`): `viz view-visual` 은 `check_visual` 을 통과한 `visual/<id>/` 하나를 `SFM_INTERNAL` 장면에
  "NOT METRIC — arbitrary scale" 배너와 함께 그린다.
* R2 (AD-5, `:126-127`): 시각용 모드의 기대 label 은 `SFM_INTERNAL` 이고 그 밖의 label 을 거부한다.
* R3 (§5.1 frame 판정, `:299-300`): 시각용 장면의 `expected` 는 `"SFM_INTERNAL"` 이고 dataset 대신 `visual.json` 에
  바인딩된다.
* R4 (§5.4.2 `.ply` header, `:453-454`): 시각용 `.ply` export 의 header 에는 `comment minegs frame=SFM_INTERNAL` 이 있다.
* R5 (§4.1 `verify-export`, `:217`): `visual_export.json` 이 있는 디렉터리도 같은 방식으로 검사한다. `export.json` 과 둘
  다 있으면 `ContractError` (2) 다.
* R12 (§4.2 `SceneDescription`, `:228-229`): `viz view-visual --describe` 는 `dataset` 대신
  `visual {visual_id, visual_json_sha256}` 를 담고 `display` 는 `frame: "SFM_INTERNAL"`, `unit: "arbitrary"`,
  `metric: false` 다.
* R13 (§5.3.3, `:408-411`): 시각용 모드에 한해 SfM `points3D` 를 `sparse_points` layer 로 그린다.
* R14 (§5.4 export 형식, `:434`): `viz export-visual` 의 입력은 `check_visual` 을 통과한 `visual/<id>/` 이고, 형식별
  writer·decoder·양자화를 재사용한다.
* R6 (§6 `viz export`, `:637-638`)·R7 (§4.1 `ExportRecord`, `:180`): 개정 없음 (Phase 9 #16·#17: 별도 `viz export-visual`
  과 `VisualExportRecord`).
* R10 (코드, 계약 문장의 개정이 아님): 측정용 viewer server (`viz/viser_adapter.py:166-170`) 를 `viz/viser_guard.py` 의
  `new_server` 로 만든다: 첫 listen 부터 share 요청을 거부하고, page 자신의 Origin 이 아닌 websocket 은 1008 로 닫고
  그 message 를 처리하지 않는다. `new_server` 가 server 를 돌려주기 전에 Share 버튼을 숨기고 share handler 를 지운다.
  이 계약의 non-goal (`:59`) 과 AD-9 를 지키는 수정이고 장면의 내용·판정은 그대로다. Phase 9 밖의 별도 PR
  (`claude/viewer-guard`, Phase 9 #25, PR #33) 이 했다. `viz view` 의 사용법은 둘이 바뀐다: `bindable_port` 가 고른 port 가
  80 이면 `ContractError` (2) 이고, SSH port-forward 는 같은 port 번호로만 된다 (그 PR 이 둘을 §12.2 에, port-forward
  를 README·`docs/PHASE8_ACCEPTANCE.md`·`cli/viz.py` 의 `view` docstring 에 적었다). 테스트 함수·assert 는 그대로이고,
  test-support `tests/phase8_scene.py` 의 recording stand-in 에 `new_server` recorder 를 더했다 (Phase 9 §14 R10, §13.4 F13).
* R15·R16·R20 (코드, 이 계약 문장의 개정이 아님): raw PLY diagnostic 경로 (`eval geometry --diagnostic`·`eval sections`·
  `dataset centerline-extract`) 와 reference 자리 (`eval geometry --tls-ply`·`eval register --reference-ply`, R20) 가 frame
  comment 없이 3DGS property 를 가진 PLY 를 거부한다 (Phase 9 #14 (ii')·O-18, 구현은 Phase 9 V1). 이 계약의 `.ply` export
  도 거기에 걸린다. §5.4.2 의 "배포 파일이 `LOCAL_METRIC` 으로 평가에 다시 들어올 수 없다" (`:459-461`) 와 어긋나지 않고,
  diagnostic 경로에서는 그 문장을, reference 자리 (export 를 `TLS_GLOBAL` 좌표로 쓰던 곳) 에서는 그 뜻을 참으로 만든다.
* 개정하지 않는다: §1 non-goal (`:59`), §13 #1·#2 (base `359c388` 의 `:1387-1388`. 이 소절이 그 앞에 들어가 이 파일에서는
  아래로 밀린다), §5.3.4 문구 guard, T1–T45 (Phase 9 §14 "개정하지 않는다").

### 12.9 Phase 10 계약의 개정 표시: CI core job 의 tags extra (M1a)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §14.1, §14.3) 이 이 계약에 대해 적은 개정이다. §0–§11·§13 의 본문은 고치지
않았다 (Phase 9 #21 선례). 효력: Phase 10 계약 freeze (PO 결정 2026-12-17, PO 가 그 PR 을 merge 한 때) 부터다. 구현은
Phase 10 의 단계 PR M1a (`claude/phase10-m1a`) 다. 아래 `:N` 은 base `b8814fe` 에서 이 파일의 줄이고,
`.github/workflows/ci.yml` 의 줄도 base `b8814fe` 다.
* §5.6 의 core job 문장 (`:612`, "`.[dev,e57,export]` + CPU torch, `pytest -m "not viz"`") 은 이 개정부터 설치가
  `.[dev,e57,export,tags]` 와 `opencv-python-headless==4.11.0.86` 이다 (`ci.yml:30` 의 한 줄이 두 줄로). `tags` extra 는
  `opencv-python-headless>=4.11,<4.12` 이고 Phase 10 의 태그 검출기와 인쇄 원본이 쓴다 (Phase 10 §6.2, TH5·TH6). 줄
  자체는 고치지 않았다. 테스트 줄은 이 PR 앞에 이미 `-m "not viz and not visual_real"` 이고 (Phase 9 V1) 이 개정이
  바꾸지 않는다.
* Phase 8 의 코드와 테스트는 cv2 를 import 하지 않는다. minegs 의 어느 모듈도 머리에서 cv2 를 import 하지 않고 (Phase 10
  의 코드는 함수 안에서만), 그래서 OpenCV 를 설치하지 않는 viz job (`:616`) 과 visual-real job 은 지금처럼 모든 테스트
  모듈을 collect 한다. 두 job 의 설치 줄은 이 PR 이 바꾸지 않는다.
* 같은 PR 이 Phase 10 의 G1-M1a-360-real 용 별도 CPU job `m1a-360-real` 을 더한다 (Phase 10 §14.1, §12.2). 그 job 은
  실제 COLMAP 4.0.4 를 쓰고 core job 과 viz job 에는 닿지 않는다. 그 항목은 `tests/conftest.py` 의 새 hook 이 `-m` 이
  이름 짓지 않는 한 뺀다.
* 개정하지 않는다: §5.6 의 나머지 (exit 4 경로의 시험 방식, `importorskip` 없음, viz job 의 `MINEGS_REQUIRE_VIZ=1`),
  §5.3.4 문구 guard 와 `minegs/viz/wording.py` 의 1–157 행 (Phase 10 은 그 뒤에 순위 문구 패턴만 더한다, Phase 10
  P10-22; `:413-418` 의 인용은 그대로), T1–T45.

### 12.10 Phase 10 계약의 개정 표시: CI core job 의 k2 extra (M2)

Phase 10 계약 (`docs/PHASE10_CONTRACT.md` §13.9 의 "P10-39", §14.1 의 RD48) 이 이 계약에 대해 적은 개정이다. §0–§11·§13
의 본문은 고치지 않았다 (Phase 9 #21 선례). 효력: PO 결정 2026-12-25 와 답 2026-12-26 을 적은 Phase 10 개정 PR (#43) 을
PO 가 merge 한 때부터다. 구현은 Phase 10 의 단계 PR M2 (`claude/phase10-m2`) 다. 아래 `:N` 은 base `e3acd74` 에서 이
파일의 줄이고, `.github/workflows/ci.yml` 의 줄도 base `e3acd74` 다.
* §5.6 의 core job 문장 (`:612`, "`.[dev,e57,export]` + CPU torch, `pytest -m "not viz"`") 은 §12.9 가 적은 대로
  `.[dev,e57,export,tags]` 와 `opencv-python-headless==4.11.0.86` 으로 읽었다. 이 개정부터 그 설치는
  `.[dev,e57,export,tags,k2]` 이고 (`ci.yml:32`), OpenCV 의 줄은 그대로다. `k2` extra 는 `laspy[lazrs]>=2.7,<2.8` 이고
  `minegs ingest k2 cloud` 만 쓴다. 이 계약의 줄 자체와 테스트 줄은 고치지 않았다.
* 같은 PR 이 job `m1a-360-real` 의 설치 줄 (`ci.yml:561`) 에도 `k2` 를 더한다. 이 계약에는 그 job 의 문장이 없다.
* Phase 8 의 코드와 테스트는 laspy 를 import 하지 않는다. minegs 의 어느 모듈도, 어느 테스트 모듈도 머리에서 laspy 나
  lazrs 를 import 하지 않는다. 그래서 둘을 설치하지 않는 viz job (`:616`) 과 visual-real job 은 지금처럼 모든 테스트
  모듈을 collect 한다. 두 job 의 설치 줄은 이 PR 이 바꾸지 않는다.
* 개정하지 않는다: §5.6 의 나머지 (exit 4 경로의 시험 방식, `importorskip` 없음, viz job 의 `MINEGS_REQUIRE_VIZ=1`),
  §5.3.4 문구 guard 와 `minegs/viz/wording.py`, T1–T45.

## 13. PO 결정이 필요한 항목

결정 전에는 오른쪽 기본값이 계약이다. 어느 결정이든 계약 개정과 ARCHITECTURE §14 기록으로만 바뀐다.

| # | 항목 | 결정 전 기본값 |
|---|---|---|
| 1 | `LOCAL_METRIC` (= `TLS_GLOBAL` 축) 의 up 축·handedness 를 계약에 넣을지. 넣어야만 RUB/RDF 변환 (SH band 회전 포함) 을 구현하고 시험할 수 있다 | 계약에 없음. export 는 축 그대로이고 선언한다. viewer 는 "+z assumed" |
| 2 | non-loopback serving (Docker port mapping, lab LAN 등). 인증 없는 노출이다 | loopback 만, `--host` 없음. 필요를 기록해야 연다 |
| 3 | `.spz` 기본 version (v4 는 reference 의 현재 writer, v3 는 v4 를 못 읽는 도구용) | 기본 v4, `--spz-version 3` 선택. 둘 다 H1 전에는 external-tool compatibility NOT VERIFIED |
| 4 | LOCAL_METRIC 원점에서 ±2048 m 밖의 Gaussian (floater) 과 spz | 거부 (`.ply`·`.splat` 은 가능). 대안 (명시적으로 기록하는 drop, 다른 fractionalBits) 은 결정이 필요하다. 다른 fractionalBits 를 third-party reader 가 받는지는 확인하지 않았다 |
| 5 | viser 1.1.x 의 고정 float16 splat covariance (display 전용) | 받아들이고 범례·description 에 기록. viewer 는 그것으로 계산하지 않는다 |
| 6 | H1 도구 목록 (예: SuperSplat, antimatter15 viewer, spz reference loader) 과 H1·G2 reviewer | 지정 없음. status 는 NOT VERIFIED / NOT PERFORMED |
| 7 | heatmap scale 의 출처 | 사용자가 매번 주는 `--heatmap-max-m` (필수, 기본값 없음). 다른 출처 (binding 된 GeometryReport 등) 는 결정 뒤 |
| 8 | display cap 기본값 (`viz/viewer.py:24` 의 1,000,000) | 그대로, 모든 layer 에 |
| 9 | `.splat` colour truncation vs 반올림 (antimatter15 동등성은 기억에 근거) | truncation (base 바이트) |
| 10 | 저장된 section center/tangent 와 재계산 값의 편차를 거부 기준으로 쓸지 | 기준 없음. 배치는 항상 재계산, 편차는 정보로만 |
| 11 | `require_reproducible_render` 가 `backend_out/cfg.yml` 만 읽는데 `normalize_outputs` 는 cfg.yml 을 `trainer/` 로 복사함 (`train/backends/gsplat.py:539-542`) | Phase 8 은 render gate 를 바꾸지 않는다. export collector 만 `trainer/cfg.yml` 도 읽는다. gate 수정은 별도 결정 |
| 12 | chunk set 단위 export (병합 없는 K 파일 + record 하나) | 미룸. chunk run 마다 export |
| 13 | `LOCAL_METRIC` 원점에서 5000 m 너머까지 퍼진 TLS 파일 | 거부. crop 은 viewer 밖에서 |
| 14 | `dataset/golden_gate_sfm.py:125` colormap 이중 scale (uint8 에 다시 ×255 → 색 반전) | Phase 8 밖, 별도 수정 |
| 15 | digest 로 묶인 reviewer 입력 artifact | 없음. `PHASE8_ACCEPTANCE.md` 표를 PR 로 |
| 16 | frustum image 의 기본 downscale 크기 | 없음. picker 로 한 장씩 원본 |
