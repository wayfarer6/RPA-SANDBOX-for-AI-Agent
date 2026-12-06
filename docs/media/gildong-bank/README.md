# Banking demo media / 은행 데모 미디어

- `demo.en.mp4` / `demo.en.srt`: English captioned explainer, 3:29.
- `demo.ko.mp4` / `demo.ko.srt`: 한국어 설명 자막 영상, 3분 29초.
- `multiview-full.mp4`: full observed Multi-View session, about 18:07, transcoded to 1920×1080 / 10 fps. Includes preparation, OCR waits, calibration and recovery.
- PNG files: actual VNC guest or Multi-View screenshots. All accounts, codes, balances and transactions belong to the fictional demo.
- `storyboard.en.json` / `storyboard.ko.json`: exact source time ranges and captions. Two explicitly labelled screenshot segments supplement the live Multi-View clips. The highlights are edited, not a claim of uninterrupted autonomous execution.

전체 녹화는 준비·OCR 대기·화면 보정·복구를 포함합니다. 설명 영상은 실제 멀티뷰 장면과 명시적으로 표시한 스크린샷 두 장을 편집한 것입니다. 은행 UI는 영어이며 한영 설명은 같은 검증 실행을 공유합니다.

From the repository root, rebuild using FFmpeg on PATH or the optional `imageio-ffmpeg` package. Korean rendering needs an installed CJK font such as Noto Sans CJK. The edit tool does not modify the bank or its ledger.

```sh
.venv/bin/python examples/gildong-bank/tools/edit_demo_video.py \
  docs/media/gildong-bank/multiview-full.mp4 \
  docs/media/gildong-bank/storyboard.en.json \
  /tmp/banking-demo.en.mp4 --language en
.venv/bin/python examples/gildong-bank/tools/edit_demo_video.py \
  docs/media/gildong-bank/multiview-full.mp4 \
  docs/media/gildong-bank/storyboard.ko.json \
  /tmp/banking-demo.ko.mp4 --language ko
```

See the [English walkthrough](../../examples/banking-agents.en.md) or [한국어 안내](../../examples/banking-agents.ko.md) for verified outcomes and replay limitations.
