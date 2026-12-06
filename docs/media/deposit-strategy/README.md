# Deposit strategy videos / 예금 이동 설명 영상

`demo.en.mp4` and `demo.ko.mp4` (3:22 each) show the same verified fictional banking run with separate English and Korean explanations. Small 22px captions occupy a 78px bottom band on the 1920×1080 video. The explanations cover why the agent moves or keeps a deposit, not just which button it presses. Matching SRT files are included. These are captioned videos without voice narration.

한·영 영상은 동일한 검증 실행을 공유하며, 각각 작은 영어·한국어 설명 자막을 제공합니다. 금리 비교, 중도해지 손실, 명의 확인, 이동·유지 판단 이유를 설명합니다. 음성 내레이션은 없습니다.

`multiview-full.mp4` (15:32) preserves the observed bank session, including browser restoration, OCR waits and calibration. It starts after the Windows update wait. PNGs are actual VNC or Multi-View captures; highlighted still segments are explicitly labelled. Scenario A executes UI transactions. Scenario B is a 180-day model and performs no transaction. Neither the videos nor the decision report claim that projected maturity interest has already been earned.

The storyboard files specify source ranges, speed changes, still images and captions. `provenance.json` records capture timing and file hashes. Rebuild from the repository root:

```sh
.venv/bin/python examples/gildong-bank/tools/edit_demo_video.py \
  docs/media/deposit-strategy/multiview-full.mp4 \
  docs/media/deposit-strategy/storyboard.en.json \
  /tmp/deposit-demo.en.mp4 --language en --compact-captions
.venv/bin/python examples/gildong-bank/tools/edit_demo_video.py \
  docs/media/deposit-strategy/multiview-full.mp4 \
  docs/media/deposit-strategy/storyboard.ko.json \
  /tmp/deposit-demo.ko.mp4 --language ko --compact-captions
```

Requires FFmpeg or `imageio-ffmpeg`, and a Korean font such as Noto Sans CJK. See the [English walkthrough](../../examples/deposit-strategy.en.md) or [한국어 설명](../../examples/deposit-strategy.ko.md).
