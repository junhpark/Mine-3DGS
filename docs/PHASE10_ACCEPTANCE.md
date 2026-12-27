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

**AC-16.** 원본 영상 파일에 아래 명령을 돌려, 나온 줄만 §3.7 의 iPhone 행 비고에 적는다. 줄이 없으면 "없음" 이라고
적는다. 파일은 commit 하지 않는다.

```bash
ffprobe -v error -show_entries format_tags "$W/in/iphone.mov" | grep focal_length.35mm
```

* minegs 가 읽은 값은 `$W/iphone_fs/frameset.json` 의 `camera_metadata` 이고, 읽지 못했으면 null 이다. V1 후속 2 뒤에
  만든 frame set 에만 값이 있다. 그 앞에 만든 frame set 의 null 과 `no_35mm_value` 는 "읽지 않음" 이라는 뜻이므로, 값을
  보려면 `ingest video frameset` 을 새 출력 폴더로 다시 돌린다.
* 두 결과는 다를 수 있다. minegs 는 파일의 `moov/meta` 에 있는 key 만 읽는다. ffprobe 6.1.1 은 영상 트랙 안의 key 와,
  형식이 QuickTime 67 (32 비트 정수) 인 값을 보이지 않는다. 거꾸로 ffmpeg 로 자르거나 복사한 파일은 key 가 다른 상자로
  옮겨져, ffprobe 에는 줄이 있어도 minegs 의 값은 null 일 수 있다. 다르면 다르다고 적는다.
* SfM 뒤에는 `$W/iphone_sfm/sfm.json` 의 `focal_diagnostics` 에 추정한 초점거리와 환산값의 비 (`ratio`) 가 있다. 이
  비에는 합격 기준이 없고, 멀어도 명령은 거부하지 않는다.

### 3.5 Matterport (E57): 검출만

M1a 의 detect 는 0C dataset (`camera.mode: e57_pinhole`) 을 source 로 받는다. E57 쪽 삼각측량
(`ingest tags triangulate --e57-dataset`) 은 M1b 이므로 파일럿에서는 검출만 적는다. 아래의 0C 경로는 M1a 의 읽기다 (PO
확인; 계약 §12.6 의 M1a).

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
0B staging 폴더를 detect 에 주면 exit 2 다. sweep 마다 pinhole face 와 자세가 있는지 (AC-9) 는 M1b 의 항목이다. XGRIDS
K2 는 M1a 에 검출 경로가 없다 (M2).

### 3.6 `site datum-check`

```bash
minegs site datum-check "$W/site/site.yaml"
```

`--out-root` 가 없으면 읽기만 하고 계산한 숫자 (대각, fit, 배치, centerline 거리) 를 모두 찍는다. M1b 가 merge 되기
전에는 E57 쪽 핀 (E57 `tags.json` 또는 picked CSV 의 `datum.e57_tags`, `datum.reference_cloud`) 이 없으므로 빠진 핀을
모두 짚는 exit 2 가 기대되는 H1 기록이다 (AC-2, 계약 `:2454`). `datum.e57_dataset` 은 §3.5 에서 만든 `$W/e57_dataset`
(`manifest.json`) 으로 지금 핀할 수 있다. 통과 경로에는 M1b 의 E57 쪽 입력과 태그 9 장 이상이 필요하다. 통과하고
`--out-root` 를 주면 `datum_<id>/` 에 통제·검사·PnP CSV 와 `datum.json` 을 쓴다. 종료는 0 또는 2 이고 OpenCV 가 없어도 4
가 아니다.

### 3.7 PO 기록 (H1)

PO 가 사실만 적는다. 숫자는 명령이 찍은 값 그대로이고, 거부·제외·0 검출도 숫자와 함께 발견으로 적는다. 그 기록을 이유로
임계값을 바꾸지 않는다 (계약 §5.2).

| 센서 | 입력 (frame set·dataset 과 설정) | detect: 받은 검출 / 태그 | detect: 거부 사유별 수 | triangulate: 받은 태그 / 거부 사유 | 360 한 줄 (TH7–TH10) 또는 exit 2 메시지 | exit code | 비고 |
|---|---|---|---|---|---|---|---|
| Theta 스틸 | | | | | | | |
| Theta 영상 | | | | | | | |
| iPhone | | | | | — | | |
| Matterport (E57) | | | | — (M1b) | — | | |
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

돌리는 때. 이 측정은 V1 후속 2 (`claude/phase10-v1fu-rig`) 가 들어 있지 않은 main 의 commit 에서 돌린다 (`13d5a63` 부터
V1 후속 2 의 merge 바로 앞까지). V1 후속 2 뒤에는 `ingest video sfm` 이 crop 사이의 관계를 설정값으로 고정하므로 TH10 이
언제나 0 근처이고, 재는 뜻이 없다 (계약 §13.9 의 P10-36 ⑫). V1 후속 2 의 merge 는 이 기록을 기다리지 않는다 (PO 답
2026-12-27, Q53 (b)). merge 뒤에 돌릴 때는 그 바로 앞의 commit 을 checkout 한다 (`git switch --detach <V1 후속 2 의
merge commit>^`). 어느 쪽이든 네 명령 (frameset, sfm, detect, triangulate) 을 모두 같은 commit 에서 새 폴더로 돌린다. V1
후속 2 뒤에 만든 frame set 은 앞의 commit 이 읽지 못한다 (exit 2). `git rev-parse HEAD` 와 `colmap -h | head -1` 의
결과를 함께 적는다.

| 촬영 | commit / COLMAP | frame set (파노라마 수, crop 수) | 360 한 줄 (TH7 / TH8 / TH9 / TH10 p50·p95·max) 또는 exit 2 메시지 | minegs 밖 값 (다른 설정) | 날짜 |
|---|---|---|---|---|---|
| 1차 360 스틸 | | | | 0.4° | |
| 2차 360 스틸 | | | | 0.79° | |

### 4.1 실제 360 SfM 의 관계 기록 (AC-17)

V1 후속 2 뒤에 실제 360 자료로 `ingest video sfm --fix-intrinsics` 를 돌릴 때마다 (§3.2, §3.3) `sfm.json` 의
`rig_relation` 을 아래 표에 사실로만 적는다. `unchanged` 는 COLMAP 이 한 파노라마의 crop 사이의 관계를 바꾸지 않았다는
뜻뿐이고, 스티칭이나 자세가 맞다는 뜻이 아니다. `free_ba` 는 관계를 풀고 한 번 더 돌린 계산에서 관계가 움직인 크기다.
여기에는 합격 기준이 없고, 이 값을 보고 기준을 만들지 않는다. 값이 크면 파노라마의 스티칭이나 렌즈 보정을 의심할
단서로만 읽는다.

```bash
python - "$W/theta_still_sfm/sfm.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1], encoding="utf-8"))["rig_relation"]
print(r["verdict"], r["max_rotation_deg"], r["max_translation_over_step"], r["free_ba"])
PY
```

* `ingest video sfm` 이 COLMAP 을 부른 뒤 exit 2 이고 메시지에 `P10-36` 이 있으면 관계나 K 에 대한 발견이다. 메시지를
  그대로 적는다. 관계가 달라졌거나, 등록된 파노라마가 둘보다 적거나 간격이 0 이어서 판정할 수 없거나, COLMAP 이 재구성을
  둘 이상 냈거나, crop 레코드에 없는 이미지가 등록됐거나, 결과의 K 가 crop 의 K 와 다른 경우다. 이때 새 `sfm.json` 은
  없다. 거부는 발견이고 허용치를 바꾸지 않는다.
* 메시지에 `P10-36` 이 없는 exit 2 는 보통의 SfM 실패다. COLMAP 명령의 실패, 4.0 보다 낮은 COLMAP, 비어 있지 않은 출력
  폴더가 그렇다. 이 표에 적지 않고, 메시지의 까닭을 고친 뒤 새 출력 폴더로 다시 돌린다. 출력 폴더가 비어 있지 않아서
  거부된 경우에는 그 안에 앞 실행의 `sfm.json` 이 남아 있을 수 있으므로 그 값을 적지 않는다.
* V1 후속 2 앞에 만든 360 SfM 은 `ingest tags triangulate` 가 exit 2 로 거부한다. TH7–TH10 의 한 줄은 그래도 먼저
  나온다. `ingest video sfm` 을 새 출력 폴더로 다시 돌린다. frame set 은 그대로 써도 된다.
* `--fix-intrinsics` 를 빼면 COLMAP 을 부르기 전에 exit 2 다 (계약 §12.6 의 "V1 후속 2" PQ4). 이 거부의 메시지에도
  `P10-36` 이 있지만 관계에 대한 발견이 아니므로 표에 적지 않는다. 옵션을 넣고 다시 돌린다.
* 360 SfM 의 출력 폴더에는 모델이 셋 들어간다 (`mapper/`, `sparse/`, `free_rig/`). 디스크 자리를 그만큼 더 둔다.

| 자료 | commit / COLMAP | verdict 또는 exit 2 메시지 | `max_rotation_deg` | `max_translation_over_step` | `free_ba` 회전 (°) | `free_ba` 위치 (간격의 배) | 날짜 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

## 5. 학습 profile (AC-13)

모든 센서를 같은 profile 로 학습하고 `--profile` 을 명시한다 (기본값 `heavy-base`, PO 확인 답 2026-12-22 의 Q34).
CLI 기본은 light (7,000 steps) 라 M3-b·M4 가 거부한다.

```bash
minegs train run <DATASET_DIR> --profile heavy-base
```

run 마다 step 14999·29999 의 checkpoint (`ckpt/`) 와 PLY (`point_cloud_14999.ply`, `point_cloud_29999.ply`) 가 있는지
본다. heavy profile 넷은 M1a 부터 PLY 를 15,000 과 30,000 에서 쓴다 (`ply_steps: [15000, 30000]`). 그 전에 학습한 run
에는 15,000 PLY 가 없다. 30,000 steps 의 시간과 GPU 메모리는 잰 값을 H1 에 사실로만 적는다.

## 6. 다른 단계의 항목

* M1b: AC-9 (실제 Matterport E57 에 `ingest e57 inventory`·`ingest e57 pano-map` 을 돌려 sweep 마다 pinhole face 6 장과
  자세가 있는지 확인), AC-11 (`site reference-cloud` 의 메모리), E57 쪽 삼각측량과 정합 항목.
* M3-a: AC-14 (깊이 감사의 GPU 실행).
* V1 후속 2 와 M6: AC-16 (§3.4, iPhone 원본의 35 mm 환산 tag 줄), AC-17 (§4.1, 실제 360 SfM 의 관계 기록).
* M4: 검사 사진 (AC-6) 과 실제 gsplat RGB 렌더 (PO 데스크톱 또는 RunPod 에서 사람이 돌림).
* M6: 현장 체크리스트 마감 (AC-12–AC-16, Q2 의 지침) 과 성숙도 표.
