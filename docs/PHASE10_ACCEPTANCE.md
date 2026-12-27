# Phase 10 — 현장 runbook 과 사람 기록 (M1a: 10 m 파일럿)

계약: [PHASE10_CONTRACT.md](PHASE10_CONTRACT.md) §10.1 (H1), §10.4 (ACCEPTANCE 현장 항목), §13.6 (AC-12–AC-16). 이
파일의 runbook 은 단계 PR 이 쓰고 (M1a: 10 m 파일럿, M1b: E57 자세 출처·reference cloud·정합, M6: 현장 체크리스트 마감),
아래 기록 표는 **PO 가 PR 로만** 채운다. minegs 는 이 파일에 아무것도 쓰지 않고, 어떤 코드도 이 파일을 읽어 판정을
정하지 않는다.

현재 상태. 아래 줄은 PO 의 기록 PR 에서만 바뀐다:

```
G1 (M1a):              합성 테스트 통과, 실데이터 미실행
H1 (10 m 파일럿):      PO 기록 없음 (실행하지 않음)
G2 (70 m 비교):        PO 기록 없음 (비교 명령은 M3·M4 이고 아직 없다)
native Windows:        NOT VERIFIED
```

도구는 숫자와 사유 코드만 낸다. 어느 센서가 낫다는 판단은 사람이 하고, 이 파일의 기록도 숫자와 사실만 적는다. 이 runbook
과 기록의 예시에는 실좌표를 쓰지 않는다. 측량 좌표, 사진, 영상, E57, 점군, K2 파일은 commit 하지 않는다
(`docs/PHASE10_CONTRACT.md` §10.4 의 끝 문단과 §13.6 의 "추가 ACCEPTANCE 항목"). H1 과 G2 는 PO 가 기록한 사실만이고,
도구·구현 PR·이 문서는 그것을 통과로 적지 않는다.

**촬영 번호 (2026-12-26 에 더함).** 이 문서에서 "3차" 는 앞으로 할 다음 촬영, 곧 4차 촬영으로 읽는다. 실제 3차 촬영은
2026-12-21 에 끝났고 그 태그는 2차와 같은 tagStandard41h12 였다 (PO 답 2026-12-26). 그래서 tag36h11 판은 4차 촬영부터
붙이고, 2차와 3차에 쓴 41h12 판은 4차 촬영 전에 모두 뗀다. 3차 자료의 태그도 2차 자료의 태그처럼 minegs 가 읽지 않는다.
"1차" 와 "2차" 는 그대로다. 자세한 읽기는 `docs/PHASE10_CONTRACT.md` §13.9 의 "촬영 번호" 에 있다.

## 0. 환경 (WSL2 Ubuntu 22.04)

실행 기준은 WSL2 Ubuntu 22.04 다 (`docs/GATES.md` §11). native Windows 에서는 실행한 기록이 없다.

| 필요한 것 | 비고 |
|---|---|
| Python 3.10–3.12, `pip install -e ".[e57,video,tags]"` | `tags` extra 는 `opencv-python-headless>=4.11,<4.12` 다. 4.11 밖이거나 없으면 `ingest tags detect`·`site tag-sheet` 가 exit 4 (`pip install 'minegs[tags]'` 안내) 다 |
| COLMAP ≥ 4.0 | `apt install colmap` (3.9.1) 은 쓸 수 없다 (`docs/PHASE3_ACCEPTANCE.md` §0). CI 가 쓰는 것은 4.0.4 다 |
| ffmpeg | 영상 파일에서만. 없으면 `MissingDependencyError` (exit 4) |
| GPU | 이 runbook 에는 필요 없다 (학습은 AC-13 의 별도 단계) |

환경을 기록에 적는다.

```bash
git rev-parse HEAD
python -c "import minegs; print(minegs.__version__)"
python -c "import cv2; print(cv2.__version__)"
python -V && colmap -h | head -1 && (. /etc/os-release && echo "$PRETTY_NAME")
```

경로. 입력은 WSL 의 경로로 준다 (`/mnt/<drive>/…` 또는 Linux 쪽 폴더). `site.yaml` 안의 상대 경로는 그 `site.yaml` 이
있는 폴더 기준이고, `D:\…`·`D:/…`·`\\host\…`·`~`·백슬래시는 `/mnt/<drive>/…` 안내와 함께 exit 2 다.
`ingest tags triangulate` 는 detect 가 받은 frame set 경로를 그대로 다시 찾으므로 detect 에는 절대 경로를 준다 (아래
명령은 `"$W"` 를 절대 경로로 둔다). Phase 9 의 작업 폴더 (`visual run` 의 WORKDIR) 와 Phase 8 export 트리 안의 경로는
Phase 10 입력에서 exit 2 다. 모든 Phase 10 출력은 `--out-root` 아래 `<prefix>_<id>/` 에 한 번만 쓰고 덮어쓰지 않는다.
같은 입력·설정으로 다시 돌리면 "already computed at" 으로 exit 2 다.

## 1. 태그 인쇄 (AC-3, AC-12)

태그 family 는 tag36h11 하나다 (P10-4, P10-31). 3차 촬영부터 tag36h11 이고, 2차 자료의 tagStandard41h12 판은 minegs 가
읽지 않는다 (`--family tagStandard41h12` 는 exit 2).

인쇄 원본은 `site tag-sheet` 다 (P10-3, AC-3). 쪽마다 태그 하나의 SVG 이고, 칸은 OpenCV `generateImageMarker` 의 무늬,
흰 여백은 사방 2 칸, 모서리 번호 `T<n>.c0`–`c3` 은 여백 밖에 OpenCV (cv2.aruco) 순서로, id 와 100 mm 막대가 있다.

```bash
minegs site tag-sheet --family tag36h11 --ids 0-13 --side-mm 168 --page A3 --out-root "$W/print"
```

* 흰 여백 2 칸이면 검은 변의 최대는 A4 에서 140 mm, A3 에서 198 mm 다. 더 크면 exit 2 이고 메시지가 맞는 최대 변을
  적는다. `--page` 를 빼면 쪽이 태그에 맞춰진다 (예: `--side-mm 200`). 100 % 로 인쇄한다.
* id 186·314·487·548 은 인쇄하지 않는다. 이 넷은 거울상 코드가 자기 코드에서 Hamming 4 라 오류 수정의 여유가 1
  비트뿐이다 (AD-16). tag-sheet 는 이 넷이 있으면 notes 에 적는다.
* `site tag-sheet` 전에 인쇄한 판 (기본값, PO 확인 답 2026-12-22 의 Q1 (ii)) 도 받는다. 그 판은 AC-12 를 기록하고,
  모서리 번호는 무늬 기준 (cv2.aruco) 으로 적고, 종이 밖에 흰 폼보드 테두리를 1 칸 (168 mm 판에서 21 mm) 이상 둔다. 흰
  보드가 아니면 종이 위 흰 여백 2 칸이다 (A4 에서 검은 변 최대 140 mm).
* AprilRobotics 의 공식 PNG 는 OpenCV 그림을 180° 돌린 것이라 그 번호를 쓰지 않는다. 그 PNG 를 바로 세워 붙였다면 OpenCV
  의 c0·c1·c2·c3 은 오른쪽 아래·왼쪽 아래·왼쪽 위·오른쪽 위다. 측량 CSV 의 id 는 이 무늬 번호로 적는다 (`T3.c0` 등).
  minegs 는 붙인 방향을 읽지 않는다.

**AC-12 인쇄 기록** (판마다). 잰 변은 `site.yaml` 의 `tags.side_m`·`side_m_by_id` (m) 에 적는다 (기본 0.2 m 는 그대로
남으므로 잰 값을 꼭 적는다, Q4 (a)). 한 촬영 안에서 family 를 섞지 않는다. 2차의 41h12 판은 3차 전에 뗀다.

| 판 (id) | 인쇄 원본 (tag-sheet 의 `sheet_<id>` 또는 다른 원본) | 종이 위 흰 여백 (칸) | 폼보드 흰 테두리 (mm) | 붙인 방향 | 자로 잰 검은 변 (mm) | 자로 잰 100 mm 막대 (mm) |
|---|---|---|---|---|---|---|
| | | | | | | |

## 2. 현장 배치·측량·촬영 (지시서 §9 와 AC-1·AC-4·AC-5·AC-7·AC-8)

지시서 §9 의 항목이다. 이 계약이 바꾸거나 보탠 곳은 "→" 뒤에 적었다 (계약 §10.4, §13.6).
1. 태그 id 가 서로 다르고 family 를 확인했다. 같은 id 를 두 장 붙이지 않았다. → family 는 tag36h11 뿐이다 (3차부터,
   P10-31). 인쇄는 위 §1.
2. 태그 크기와 촬영 거리. → 검출 하한은 사진 속 가장 짧은 변 20 px 이고 30 px 를 권한다 (TH5). 태그는 360 의 crop (기본
   1200 px, 90°, f = 600 px) 에서 검출한다. 168 mm 태그의 검은 변은 3.36 m 에서 30 px, 5.04 m 에서 20 px 다. 현장 지침
   (기본값, PO 확인 답 2026-12-22 의 Q2 (a)): 태그마다 정면 ±45°, 3 m 안에 360 위치 세 곳 이상.
3. 투광등이 태그에 정반사하지 않는다 (광택판 주의). 태그는 단단히 고정해 네 센서 촬영 내내 움직이지 않는다.
4. 70 m 에 5–8 m 간격으로 12–14 장. 양쪽 벽에 번갈아, 높이를 바꿔, 몇 장은 천장·바닥 가까이. → 통제 배치는 비평면 규칙
   (TH15) 을 통과해야 한다. 10 m 파일럿에서는 아래 AC-2.
5. 통제·검사 태그 분할을 비교 실행 전에 `site.yaml` 에 적었다. → 통제 ≥ 5, 검사 ≥ 4, chainage 덮음 ≥ 0.80 (TH15, TH24).
   사진 태그는 `split.photo`.
6. 토탈스테이션으로 태그 모서리를 쟀다 (최소 대각 두 점, tag-sheet 번호 기준). → 정합·datum 의 점은 대각 중점 `.ctr`
   이고 모서리는 진단·PnP 용이다. AC-4.
7. 태그 사이 줄자 거리 여러 개를 `distances.csv` 에 적었다. → 검사-검사 쌍 ≥ 3 (AC-5).
8. 검사 사진 20 장 이상. → M4 의 항목 (AC-6). 이 runbook 의 범위 밖이다.
9. 조명은 고정 투광등. 네 센서 촬영 내내 배치를 바꾸지 않았다.
10. 센서별 설정을 기록했다: Theta (영상 해상도·스틸 간격), iPhone (4K, AE/AF 고정, HDR 끔), Matterport (스캔 간격 2–3
    m), K2 (내보내기 형식). → AC-7.
11. 촬영 시간을 센서별로 재었다. → `site.yaml` 의 `sensors[].capture_time_min` (AC-8).
12. 한 센서는 반복 촬영을 한 번 더 했다. → `site.yaml` 의 `repeat_of` (AC-8).

* **AC-1** 통제 6–7 장 (하나가 빠져도 5 장). 양쪽 벽·높이·천장을 섞는다. 검사 ≥ 4 장.
* **AC-2** 10 m 파일럿에서 `site datum-check` 의 통과 경로를 보려면 E57 쪽 입력 (M1b 의 E57 `tags.json`, 또는 M1b 의
  reference cloud 에서 사람이 찍은 picked CSV), ReferenceCloudRecord (M1b), 태그 9 장 이상 (통제 5, 검사 4, 비평면) 이
  필요하다. M1a 만 있으면 `datum-check` 의 거부가 기대되는 H1 기록이다 (§3.6).
* **AC-4** 측량은 태그마다 두 대각 (네 모서리) 을 권하고, 검사·사진 태그는 네 모서리를 모두 잰다. 대각 하나만 재면
  모서리 20 mm 오류가 중심을 10 mm 치우치게 남길 수 있다. 축 순서 (ENU/NEU) 와 좌표 종류 (지상 좌표, 또는 투영 grid 와
  축척계수 k) 를 `site.yaml` 에 기본값 없이 적는다.
* **AC-5** 줄자는 검사-검사 쌍을 3 개 이상 잰다. 줄자는 정규 점 id 사이의 직선 거리이고 `.ctr` 에 십자 인쇄를 권한다.
* **AC-7** Theta 스틸은 카메라 원본 JPEG. Theta 360 영상은 스티칭된 equirectangular 내보내기다 (§3.3). iPhone 은 4K,
  AE/AF 고정, HDR 끔, 전자식 손떨림 보정 끔. Theta 360 의 SfM 은 `--fix-intrinsics` 로 돈다 (CLI 기본은 끔).
* **AC-8** 촬영 시간을 센서마다 재서 `capture_time_min` 에 적는다. 한 센서는 반복 촬영해 `repeat_of` 로 적는다.
* Theta 360 스틸의 촬영 간격은 1–2 m 를 권한다. COLMAP 이 등록하지 못한 스틸은 기록에 남는다 (지시서 §8).

## 3. 10 m 파일럿 runbook (H1)

H1 은 파일럿 자료로 `ingest tags detect`·`ingest tags triangulate --sfm`·`site datum-check` 를 돌리고, 센서별 검출 태그
수, `datum-check` 결과, 실패 사유를 아래 §3.7 에 적는 것이다 (계약 §10.1). 파일럿에는 M1a 만 필요하다. 아래 `"$W"` 는
작업 폴더의 절대 경로다 (예: `W="$HOME/pilot_work"`).

### 3.1 site.yaml 과 `site validate`

`site.yaml` 은 사람이 쓴다 (형식은 계약 §6.1 의 합성 예시). 태그 id 는 따옴표 문자열 (`"T0"`) 이고, 통제·검사·사진
목록은 겹치지 않으며, `geometry`·`view_model`·`datum.basis`·`survey.axis_order`·`survey.coordinate_kind` 는 기본값이
없다. `description`·`exclude.reason` 같은 자유 문장은 화면에 찍히지 않는다.

```bash
minegs site validate "$W/site/site.yaml"
```

exit 0 이면 해석한 경로, `split_sha256`, `tag_spec_sha256`, 핀마다 sha256 과 "verified", 센서 행이 `site.yaml` 순서로
나온다. exit 2 는 거부 (메시지가 위치와 규칙을 적는다), exit 3 은 분할이 핀으로 준 DatumRecord 와 다를 때다. 아무것도
쓰지 않는다.

### 3.2 Theta 360 스틸 (파노라마 폴더)

```bash
minegs ingest video frameset "$W/in/theta_still" "$W/theta_still_fs" --kind video360 --hamming -1 \
  --pano-source "theta preset v1 (unverified; docs/PHASE9_CONTRACT.md §5.5)" --pano-vendor "RICOH THETA" \
  --pano-az-sign -1 --pano-az-offset-deg 180
minegs ingest video sfm "$W/theta_still_fs" "$W/theta_still_sfm" --fix-intrinsics
minegs ingest tags detect "$W/theta_still_fs" --family tag36h11 --ids 0-13 --out-root "$W/tags"
minegs ingest tags triangulate "$W/tags/det_<id>" --sfm "$W/theta_still_sfm" --out-root "$W/tags"
```

* `det_<id>` 는 detect 가 첫 줄에 찍는 "tags detect: wrote …" 의 디렉터리다. detect 는 받은 검출의 수와 태그
  (`accepted: … detections of … tags`), 거부 사유별 수, 거울상 검사를 찍는다. 다른 family 와 뒤집힌 인쇄는 기록만 하고,
  뒤집힌 검출이 정상 검출 이상이면 `mirrored_input` 으로 exit 2 다.
* triangulate 는 360 frame set 에서 첫 줄에 TH7–TH10 의 잰 값을 한 줄로 찍는다
  (`360 preconditions (TH7-TH10): …; pass|refused`). 그 줄은 통과·거부와 검출 수에 관계없이 나온다. 하나라도 한계를
  넘으면 모든 값과 한계를 담은 메시지로 exit 2 다. 받은 태그가 없으면 exit 0 이고 `tags.json` 만 쓴다 (모든 태그와
  사유).
* 태그마다 광학 중심 셋 이상, 교차각 20° 이상, 재투영 RMS 4 mrad 이하가 필요하다 (TH2–TH4). 거부된 태그는 사유와 잰
  값으로 찍힌다.
* 결과는 `SFM_INTERNAL` (SfM 자신의 좌표와 축척) 이고 metric 이 아니다. 길이 단위로 읽지 않는다.

### 3.3 Theta 360 영상

Theta 360 영상은 스티칭된 equirectangular 내보내기여야 한다. `--kind video360` 영상 파일의 메타데이터가 스티칭되지
않았다고 하거나 (RICOH Image Type 2, equirectangular 가 아님) 그 증거를 읽을 수 없으면 exit 2 로 거부된다 (V1 후속 1,
#41; Phase 3 §17.10). 그런 증거가 없는 (absent) 파일은 그대로 진행하므로 증거 없는 dual-fisheye 파일은 거부되지 않는다
(Phase 10 §12.6 의 V1 후속 1 PQ2). 그래서 PO 가 내보내기 설정을 확인한다.
파노라마 스틸 폴더 (§3.2) 는 이 거부와 무관하다.

```bash
minegs ingest video frameset "$W/in/theta.mp4" "$W/theta_video_fs" --kind video360 --fps <F> \
  --pano-source "theta preset v1 (unverified; docs/PHASE9_CONTRACT.md §5.5)" --pano-vendor "RICOH THETA" \
  --pano-az-sign -1 --pano-az-offset-deg 180
```

`--fps <F>` 는 Phase 3 의 옵션이고 계약이 값을 정하지 않으므로 PO 가 정한다 (PO 확인; 이 runbook 은 기본값을 두지
않는다). 쓴 값을 §3.7 에 적는다. 그 뒤는 §3.2 의 `ingest video sfm --fix-intrinsics`, `ingest tags detect`,
`ingest tags triangulate --sfm` 과 같다.

### 3.4 iPhone 영상

`--kind video` 의 영상 파일은 0.5 s 창마다 초당 10 장 표본 가운데 `blur_score` 가 가장 큰 한 장을 남긴다 (V1 후속 1,
#41, P10-33; PO 확인 답 2026-12-22 의 Q48 (b)). 그래서 `--fps`·`--blur`·`--hamming` 을 주면 exit 2 이고, Phase 10 자료는
기본 0.5 s 로 처리하므로 `--interval-s` 도 주지 않는다 (Q24 (a)). #41 앞의 main (`b8814fe` 까지) 에서 만든 휴대폰 frame
set 은 옛 선별 (fps·blur·dHash) 이므로 Phase 10 자료로 쓰지 않는다.

```bash
minegs ingest video frameset "$W/in/iphone.mov" "$W/iphone_fs" --kind video
minegs ingest video sfm "$W/iphone_fs" "$W/iphone_sfm"
minegs ingest tags detect "$W/iphone_fs" --family tag36h11 --ids 0-13 --out-root "$W/tags"
minegs ingest tags triangulate "$W/tags/det_<id>" --sfm "$W/iphone_sfm" --out-root "$W/tags"
```

ffmpeg 가 PATH 에 없으면 exit 4 다. 판은 요구하지 않는다.

### 3.5 Matterport (E57): 검출만

M1a 의 detect 는 0C dataset (`camera.mode: e57_pinhole`) 을 source 로 받는다. 이 절은 검출까지다. E57 쪽 삼각측량
(`ingest tags triangulate --e57-dataset`) 과 그 뒤의 단계는 §7 에 있다. 아래의 앞 세 명령을 돌리기 전에 §7.2 의 지킬 것
셋을 먼저 읽는다. 아래의 0C 경로는 M1a 의 읽기다 (PO 확인; 계약 §12.6 의 M1a).

```bash
minegs ingest e57 extract "$W/in/scan.e57" "$W/e57_staging"
minegs dataset calibrate-camera "$W/e57_staging" --out "$W/camera_convention.json"
minegs dataset from-e57 "$W/e57_staging" "$W/e57_dataset" --config "$W/e57_build.yaml"
minegs ingest tags detect "$W/e57_dataset" --family tag36h11 --ids 0-13 --out-root "$W/tags"
```

build config `$W/e57_build.yaml` 은 `minegs dataset build-config-example` 이 찍는 예에서 시작한다. 필요한 키는
`dataset_id`, `source_frame` (E57 의 frame 을 TLS_GLOBAL 로 삼는 PO 의 선언, Phase 0C 와 같음) 과
`camera: {mode: e57_pinhole, convention_file: <calibrate-camera 의 출력>}` 이다. 예의 `centerline` 과 `geometry_holdout`
은 centerline 파일이 있어야 하므로 빼거나 현장의 파일로 바꾼다. 이 파일에 좌표를 적지 않는다. `e57_spherical` dataset 과
0B staging 폴더를 detect 에 주면 exit 2 다. sweep 마다 pinhole face 와 자세가 있는지 (AC-9) 는 §7.1 에서 본다. XGRIDS K2
는 M1a 에 검출 경로가 없다 (M2).

### 3.6 `site datum-check`

```bash
minegs site datum-check "$W/site/site.yaml"
```

`--out-root` 가 없으면 읽기만 하고 계산한 숫자 (대각, fit, 배치, centerline 거리) 를 모두 찍는다. E57 쪽 핀 (E57
`tags.json` 또는 picked CSV 의 `datum.e57_tags`, `datum.reference_cloud`) 이 없으면 빠진 핀을 모두 짚는 exit 2 다. 그
핀은 §7 의 M1b 명령이 만든다. M1b 앞의 main 으로 파일럿을 돌렸다면 이 exit 2 가 기대되는 H1 기록이다 (AC-2, 계약
`:2454`). `datum.e57_dataset` 은 §3.5 에서 만든 `$W/e57_dataset` (`manifest.json`) 으로 지금 핀할 수 있다. 통과 경로에는
M1b 의 E57 쪽 입력과 태그 9 장 이상이 필요하다. 통과하고 `--out-root` 를 주면 `datum_<id>/` 에 통제·검사·PnP CSV 와
`datum.json` 을 쓴다. 종료는 0 또는 2 이고 OpenCV 가 없어도 4 가 아니다.

### 3.7 PO 기록 (H1)

PO 가 사실만 적는다. 숫자는 명령이 찍은 값 그대로이고, 거부·제외·0 검출도 숫자와 함께 발견으로 적는다. 그 기록을 이유로
임계값을 바꾸지 않는다 (계약 §5.2).

| 센서 | 입력 (frame set·dataset 과 설정) | detect: 받은 검출 / 태그 | detect: 거부 사유별 수 | triangulate: 받은 태그 / 거부 사유 | 360 한 줄 (TH7–TH10) 또는 exit 2 메시지 | exit code | 비고 |
|---|---|---|---|---|---|---|---|
| Theta 스틸 | | | | | | | |
| Theta 영상 | | | | | | | |
| iPhone | | | | | — | | |
| Matterport (E57) | | | | — (§7.6) | — | | |
| XGRIDS K2 | — (M1a 에 검출 경로 없음, M2) | — | — | — | — | — | |

| 명령 | exit code | 메시지 (빠진 핀, 실패한 규칙) | 날짜 |
|---|---|---|---|
| `site validate` | | | |
| `site datum-check` | | | |

## 4. TH10 재측정 (AC-15)

1·2차 촬영의 360 스틸 (범위는 기본값, PO 확인 답 2026-12-22 의 Q5 (b)) 을 §3.2 의 경로로 돌린다:
`ingest video frameset --kind video360 --hamming -1` (파노라마 폴더, 기본 링, Theta preset convention) →
`ingest video sfm --fix-intrinsics` → `ingest tags detect` → `ingest tags triangulate --sfm`. 1차에는 태그가 없고 2차는
41h12 판이라 detect 의 검출은 0 이다. triangulate 는 TH7–TH10 을 검출보다 먼저 판정하고 그 한 줄을 언제나 찍으므로
(Q51), 그 줄이나 exit 2 메시지를 아래에 적는다. `visual run` 은 쓰지 않는다 (Phase 9 작업 폴더 안의 SfM 은 Phase 10
입력에서 거부된다). minegs 밖의 값 (1차 0.4°, 2차 0.79°) 은 다른 설정의 값으로 옆에 적는다. 거부는 발견이고 TH10 을
바꾸지 않는다.

| 촬영 | frame set (파노라마 수, crop 수) | 360 한 줄 (TH7 / TH8 / TH9 / TH10 p50·p95·max) 또는 exit 2 메시지 | minegs 밖 값 (다른 설정) | 날짜 |
|---|---|---|---|---|
| 1차 360 스틸 | | | 0.4° | |
| 2차 360 스틸 | | | 0.79° | |

## 5. 학습 profile (AC-13)

모든 센서와 조합을 같은 profile 로 학습하고 `--profile` 을 명시한다 (기본값 `heavy-base`, PO 확인 답 2026-12-22 의 Q34).
CLI 기본은 light (7,000 steps) 라 M3-b·M4 가 거부한다.

```bash
minegs train run <DATASET_DIR> --profile heavy-base
```

run 마다 step 14999·29999 의 checkpoint (`ckpt/`) 와 PLY (`point_cloud_14999.ply`, `point_cloud_29999.ply`) 가 있는지
본다. heavy profile 넷은 M1a 부터 PLY 를 15,000 과 30,000 에서 쓴다 (`ply_steps: [15000, 30000]`). 그 전에 학습한 run
에는 15,000 PLY 가 없다. 30,000 steps 의 시간과 GPU 메모리는 잰 값을 H1 에 사실로만 적는다.

## 6. 다른 단계의 항목

* M1b: §7 에 있다 (AC-9, AC-11, E57 쪽 삼각측량, 정합).
* M3-a: AC-14 (깊이 감사의 GPU 실행).
* V1 후속 2 와 M6: AC-16 (iPhone 원본의 35 mm 환산 tag 줄).
* M4: 검사 사진 (AC-6) 과 실제 gsplat RGB 렌더 (PO 데스크톱 또는 RunPod 에서 사람이 돌림).
* M6: 현장 체크리스트 마감 (AC-12–AC-16, Q2 의 지침) 과 성숙도 표.

## 7. M1b: E57 자세 출처, reference cloud, 정합

M1b 의 명령 셋 (`ingest tags triangulate --e57-dataset`, `site reference-cloud`, `site register-check`) 을 쓰는 순서다.
핀의 순서는 계약 §6.1 의 "핀 순서" 와 같다. 실제 Matterport E57 로 돌린 기록은 아직 없다. 태그를 읽는 7.3 부터는
tag36h11 판을 붙인 4차 촬영의 자료가 필요하다. 3차 자료의 태그는 tagStandard41h12 라서 7.1 과 7.2 만 돌릴 수 있다 (위의
"촬영 번호"). `"$W"` 와 `$W/e57_staging`, `$W/e57_dataset` 은 §3 과 §3.5 의 것이다.

### 7.1 E57 에 사진과 자세가 있는지 (AC-9)

M1b 의 PR 은 이 결과가 있어야 merge 한다 (계약 §13.9 의 단계 PR 표). 태그를 읽지 않으므로 3차 촬영의 E57 로 돌려도 된다.
두 명령은 점과 화소를 해석하지 않지만 파일 전체의 sha256 을 계산하므로, 큰 파일에서는 시간이 걸린다.

```bash
minegs ingest e57 inventory "$W/in/scan.e57" --json "$W/e57_inventory.json"
minegs ingest e57 pano-map  "$W/in/scan.e57" --json "$W/e57_pano_map.json"
python "$W/ac9_summary.py" "$W/e57_pano_map.json"
```

`$W/ac9_summary.py` 는 아래를 그대로 저장한 파일이다. 개수와 참·거짓만 찍고, 좌표와 파일 이름은 찍지 않는다.

```python
import collections
import json
import sys

r = json.load(open(sys.argv[1], encoding="utf-8"))
scan = {m["image_id"]: m["scan_id"] for m in r["mappings"]}
K = {"focalLength", "pixelWidth", "pixelHeight", "principalPointX", "principalPointY"}
POSE = {"pose_rotation_wxyz", "pose_translation"}
kinds = collections.Counter(i["representation"] for i in r["images"])
faces = [i for i in r["images"] if i["representation"] == "pinhole"]
meta = [i["vendor_metadata"] or {} for i in faces]
per_scan = collections.Counter(scan.get(i["image_id"]) for i in faces)
unmapped = per_scan.pop(None, 0)
sweeps = collections.Counter(per_scan.values())
sweeps[0] = r["scan_count"] - len(per_scan)
with_k, with_pose = (sum(keys <= set(m) for m in meta) for keys in (K, POSE))
size = max((abs(v) for m in meta for v in m.get("pose_translation", [])), default=None)
print("scans", r["scan_count"])
print("images", len(r["images"]), dict(kinds))
print("faces in a scan: number of scans", dict(sorted(sweeps.items())), "- in no scan", unmapped)
print("pinhole faces", len(faces), "- with K", with_k, "- with a pose", with_pose)
print("every pose coordinate under 4096 m:", None if size is None else size < 4096)
```

PO 는 두 명령의 exit code 와 요약의 다섯 줄을 알려 준다. E57, JSON 파일 둘, 파일 이름, 좌표는 저장소에 넣지 않는다.

| 요약 | 뜻과 다음 일 |
|---|---|
| 모든 scan 에 face 가 6 장이고 (`{0: 0, 6: <scan 수>}`), 모든 face 에 K 와 자세가 있고, 마지막 줄이 `True` | E57 경로를 지금 그대로 쓴다 |
| 이미지가 0 장, 또는 이미지는 있는데 pinhole face 가 0 장 | 멈추고 보고한다. `e57_pinhole` dataset 을 만들 수 없으므로 DatumRecord 도 비교 표도 만들 수 없다. 사람이 찍은 태그 좌표는 이것을 대신하지 못한다 (계약 §13.9 의 "PO 가 직접 하는 일") |
| face 가 6 장이 아닌 scan 이 있음, 또는 scan 에 묶이지 않은 face 가 있음 | 개수를 보고한다. 그 자리에서는 태그를 덜 보거나 보지 못한다 |
| K 나 자세가 없는 face 가 있음 | 보고한다. 0C 는 그런 face 를 거부하므로 (`dataset from-e57` 이 exit 2) dataset 을 만들 수 없다 |
| 마지막 줄이 `False` | 보고한다. `--e57-dataset` 은 이런 dataset 을 `pose_precision_unknown_at_magnitude` 로 거부한다 (계약 TH11). P10-28 (b) 를 할지는 PO 가 정한다 |

### 7.2 reference cloud (AC-11)

`extract` 와 `dataset from-e57` (§3.5) 을 돌리기 전에 지킬 것이 셋이다. 어기면 긴 계산이 끝난 뒤에 거부된다.
* build config 의 `source_frame` 이 회전을 담으면 그 수를 12 자리 이상으로 적는다. 소수 8 자리로 적은 기울어진 회전은 0C
  를 통과하지만 M1b 의 두 명령이 `source_transform_not_rigid` 로 거부한다. 그러면 dataset 과 검출을 다시 만들어야 한다.
* dataset 을 만든 staging 폴더를 지우지 않는다. 같은 E57 을 다시 `extract` 한 폴더는 `staging_not_of_dataset` 으로
  거부된다.
* `extract` 에 `--raw`, `--no-hash`, `--voxel`, `--scan` 을 주지 않는다. 앞의 둘은 거부되고, 뒤의 둘은 cloud 의 점을
  줄인다 (console 이 scan 의 수와 voxel 을 찍는다).

```bash
/usr/bin/time -v minegs site reference-cloud "$W/e57_dataset" --staging "$W/e57_staging" --out-root "$W/site/ref"
sha256sum "$W/site/ref/ref_<id>/reference.json"
```

`ref_<id>/` 에 `reference_TLS_GLOBAL.ply` (모든 점, float64), `reference_TLS_GLOBAL_reg.ply` (많아야 2,000,000 점,
`eval register` 의 입력), `reference.json` 이 생긴다. `site.yaml` 의 `datum.reference_cloud` 에 `path` (`ref_<id>` 폴더)
와 `record_sha256` (`reference.json` 의 sha256) 을 적는다. 아래의 모든 핀이 같은 꼴이다: 폴더와 그 안의 레코드 JSON 의
sha256.

AC-11: cloud 전체가 메모리에 올라간다 (점마다 24 B, 색이 있으면 27 B). 정합용 점을 뽑는 동안에는 점마다 8–10 B 가 더
들고 (1e8 점부터는 약 50 MB 만), scan 하나를 읽는 동안에는 그 scan 의 점마다 약 105 B 가 더 든다. 색이 있는 5e7 점이면
뽑을 때 약 1.8 GB 다. 이 값은 합성 자료에서 잰 것으로 어림한 것이다. 돌리기 전에 WSL2 의 메모리 (`free -h`) 와 비교한다.
`/usr/bin/time -v` 가 찍는 "Maximum resident set size" 와 걸린 시간, 명령이 찍는 점의 수를 7.6 에 적는다.
`/usr/bin/time` 이 없으면 `sudo apt install time` 으로 넣는다.

### 7.3 E57 쪽 태그

```bash
minegs ingest tags detect "$W/e57_dataset" --family tag36h11 --ids 0-13 --out-root "$W/tags"
minegs ingest tags triangulate "$W/tags/det_<id>" --e57-dataset "$W/e57_dataset" --out-root "$W/tags"
```

* 결과의 frame 은 TLS_GLOBAL 이다. `tags_<id>` 를 `datum.e57_tags` 에 핀한다 (레코드는 `tags.json`). 태그마다 station 셋
  이상, 교차각 20° 이상, 재투영 RMS 4 mrad 이하가 필요하다. 거부된 태그는 사유와 함께 찍힌다.
* 분할 (`split`) 의 태그가 하나라도 E57 쪽에서 거부되거나 없으면 `site datum-check` 가 exit 2 다. 그때는 사람이
  `reference_TLS_GLOBAL.ply` 에서 분할의 모든 태그의 모서리를 찍어 `id,x,y,z` CSV 로 적고, `datum.e57_tags` 에 `picked`
  를 핀한다 (계약 §6.7; 형식은 측량 CSV 와 같고 태그마다 대각 한 쌍 이상). 삼각측량한 태그와 찍은 태그를 섞을 수는 없다.
* `picked_in_sha256` 은 `reference_TLS_GLOBAL.ply` 의 sha256 이다. `site reference-cloud` 가 찍는 값을 옮긴다. `_reg`
  파일이나 다른 점군에서 찍은 좌표는 exit 2 다.

### 7.4 datum

```bash
minegs site datum-check "$W/site/site.yaml" --out-root "$W/site/out"
```

통과하면 `datum_<id>` 를 `datum.record` 에 핀한다 (레코드는 `datum.json`). 이 명령은 센서마다 돌릴 `eval register` 의
템플릿 한 줄을 찍는다. 분할이나 태그 크기, datum 입력을 바꾸면 이 단계부터 다시 한다.

### 7.5 센서의 정합과 `site register-check`

센서마다 §3.2–§3.4 의 `tags_<id>` 가 있어야 한다. 7.4 의 템플릿에서 `SFM_DIR`, `SITE_DIR`, `SENSOR_ID`, `TAG_DIR`,
`DATUM_DIR`, `REF_DIR` 을 채워 그대로 돌린다. ICP 와 임계값 옵션은 더하지 않는다 (P10-17, P10-25). 그래서 정합의
`claim_allowed` 는 `false` 이고, 그것이 기대되는 값이다. 그 다음에 그 센서의 `artifacts.tags` (`tags.json`) 와
`artifacts.registration` (`registration.json`) 을 핀하고 검사를 돌린다.

```bash
minegs site register-check "$W/site/site.yaml" --sensor <sensor_id> --out-root "$W/site/out"
```

* exit 0: 기록된 정합이 통제 태그의 fit 그대로이고, 그 fit 이 쓴 통제 태그가 배치와 반사 규칙을 지난다. "dropped by
  RANSAC" 으로 찍힌 통제 태그는 발견이고 오류가 아니다. 잔차와 함께 기록한다. 그 태그는 검사 태그로 세지 않는다.
* exit 2: 메시지가 어긋난 규칙을 모두 적는다. 계산한 숫자는 그 위에 찍힌다. `near_coplanar`, `near_collinear`,
  `chainage_coverage_below_min`, `too_few_control_tags` 는 그 센서가 본 통제 태그의 배치가 모자란다는 뜻이다.
  `rederive_mismatch` 는 정합 뒤에 태그나 레코드가 바뀌었다는 뜻이므로 `eval register` 부터 다시 한다. 거부도 발견으로
  기록하고 임계값을 바꾸지 않는다.
* exit 3: 검사 태그가 fit 에 들어갔거나 들어갔을 수 있다. 정합이 datum 의 통제 CSV 가 아닌 파일로 맞춰졌거나, 그 CSV 에
  검사 태그가 있거나, datum 을 만든 뒤에 분할이 바뀐 경우다. 그 정합은 쓰지 않는다. 지금의 분할로 7.4 부터 다시 한다.
* 화면에는 태그의 좌표가 찍힌다. 실제 현장의 출력을 저장소나 PR 에 붙이지 않는다.

### 7.6 PO 기록 (M1b)

PO 가 사실만 적는다. 숫자는 명령이 찍은 값 그대로다.

| AC-9 (몇 차 촬영의 E57) | exit code (inventory / pano-map) | scan 수 | 이미지 종류별 수 | face 수별 scan 수, 묶이지 않은 face | K / 자세가 있는 face | 4096 m 아래 | 날짜 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

| AC-11 (몇 차 촬영의 E57) | 점 수 | scan 수 | Maximum resident set size | 걸린 시간 | 기계의 RAM | 날짜 |
|---|---|---|---|---|---|---|
| | | | | | | |

| 명령 | 센서 | exit code | 결과 (받은 태그 / 거부 사유, 또는 실패한 규칙) | 날짜 |
|---|---|---|---|---|
| `ingest tags triangulate --e57-dataset` | Matterport | | | |
| `site datum-check` | — | | | |
| `site register-check` | Theta | | | |
| `site register-check` | iPhone | | | |

`site register-check` 의 결과에는 통제 태그의 수 (쓴 것 / 본 것 / 분할), RANSAC 이 뺀 태그와 그 잔차, 검사 태그마다의
오차를 적는다. 좌표는 적지 않는다.
