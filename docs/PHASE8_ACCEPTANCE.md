# Phase 8 — 사람 기록 (H1 형식 관찰 · G2 실데이터 검토)

계약: [PHASE8_CONTRACT.md](PHASE8_CONTRACT.md) §4.4, §9. 이 파일은 **사람이 PR 로만** 채운다. minegs 는 여기에
아무것도 쓰지 않고, 어떤 코드도 이 파일을 읽어 status 를 정하지 않는다.

현재 상태 (이 파일이 처음 만들어진 시점):

```
External-tool compatibility (H1):     NOT VERIFIED (H1 not performed)
Human review (G2):                    NOT PERFORMED (real data not available; 0C G2 DEFERRED)
H1 도구 목록·reviewer:                 PO 미지정 (계약 §13 #6)
```

## H1 — 형식 관찰 (실데이터 불필요)

형식을 보는 것이지 과학을 보는 것이 아니다. PO 가 정한 reviewer 가 기록된 export (`export_id` 와 파일 sha256
인용) 를 PO 가 정한 도구에서 연다. 기록 뒤에만 문서가 "<format> observed loading in <tool> <version>" 이라고 쓸
수 있다.

절차:
1. `minegs viz export RUN_DIR --dataset DS --format ply --format splat --format spz` (필요하면 `--spz-version 3`).
2. `minegs viz verify-export EXPORT_DIR` 가 exit 0 인지 확인한다.
3. 도구에서 파일을 열고 아래 표에 한 줄을 더한다 (screenshot 은 경로만 적고 파일은 PR 에 첨부).

| date | reviewer | export_id | file sha256 | format | tool + version/commit/URL | loads (Y/N) | count shown | observed up axis | screenshots | notes |
|---|---|---|---|---|---|---|---|---|---|---|

## G2 — 실데이터 사람 검토 (ROADMAP §2 의 G2)

실데이터가 있어야 하므로 막혀 있다 (0C G2 DEFERRED, Phase 2 real E57 G2 NOT RUN). 합성 데이터로 한 walk-through 는
"usability only" 로 적고 G2 가 아니다.

절차:
1. `minegs viz view DS --run ... [--tls | --golden-gate] [--surface] [--sections] --describe scene.json` 으로 장면
   description 을 쓰고 그 sha256 을 기록한다.
2. 같은 인자로 `minegs viz view` 를 띄워 (127.0.0.1) 두 목록을 확인한다: `docs/PHASE2_E57_G2.md` §10 체크리스트와
   0C G2 의 Viser 항목 (`docs/ROADMAP.md` Phase 0C).
3. export 하고 `verify-export` 를 돌린다.

| date | reviewer | dataset_id / dataset_hash | run_ids | SceneDescription sha256 | §10 항목별 pass/fail/notes | 0C G2 Viser 항목 pass/fail/notes | export_ids |
|---|---|---|---|---|---|---|---|
