# 2026-11-30-01-25-55.py - gui_recorder.py 생성 (이벤트 268개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: RPA strategy | Inspect move and keep decisions
# Description: Read the live gain and illustrative loss decisions in separate English and Korean report views.
# Target App: RPA Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge F11 fullscreen.
"Read the live gain and illustrative loss decisions in separate English and Korean report views."
import argparse
import importlib.util
import os
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (_here, os.path.dirname(_here), '/home/ssh1032007/Workspace/RPA-Sandbox/sample-rpa'):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import gui_recorder as vnc
except ImportError:
    try:
        import rfb_client as vnc
    except ImportError:
        _rec_path = os.environ.get('RPA_RECORDER_FILE', '/home/ssh1032007/Workspace/RPA-Sandbox/sample-rpa/gui_recorder-v7.py')
        _spec = importlib.util.spec_from_file_location('gui_recorder', _rec_path)
        if _spec is None or _spec.loader is None:
            raise
        vnc = importlib.util.module_from_spec(_spec)
        sys.modules['gui_recorder'] = vnc
        _spec.loader.exec_module(vnc)

CREDENTIALS_SCHEMA = []

VIRTUAL_KEYBOARDS = {}

OCR_REGIONS = {'move_decision': {'name': 'move_decision',
                   'bbox': [259, 279, 418, 45],
                   'norm_bbox': [0.134966, 0.258573, 0.217708, 0.041667],
                   'resolution': [1920, 1080],
                   'min_confidence': 0.9,
                   'retries': 3,
                   'languages': ['en'],
                   'device': 'auto',
                   'masked': False,
                   'var_name': '',
                   'expected_text': 'MOVE'},
 'positive_gain': {'name': 'positive_gain',
                   'bbox': [808, 584, 132, 40],
                   'norm_bbox': [0.421053, 0.541242, 0.06875, 0.037037],
                   'resolution': [1920, 1080],
                   'min_confidence': 0.9,
                   'retries': 3,
                   'languages': ['en'],
                   'device': 'auto',
                   'masked': False,
                   'var_name': '',
                   'expected_text': '3,000 KRW'},
 'keep_decision': {'name': 'keep_decision',
                   'bbox': [995, 277, 280, 46],
                   'norm_bbox': [0.518499, 0.256719, 0.145833, 0.042593],
                   'resolution': [1920, 1080],
                   'min_confidence': 0.9,
                   'retries': 3,
                   'languages': ['en'],
                   'device': 'auto',
                   'masked': False,
                   'var_name': '',
                   'expected_text': 'KEEP'},
 'loss_prevents_move': {'name': 'loss_prevents_move',
                        'bbox': [1528, 585, 149, 38],
                        'norm_bbox': [0.796248, 0.542169, 0.077604, 0.035185],
                        'resolution': [1920, 1080],
                        'min_confidence': 0.9,
                        'retries': 3,
                        'languages': ['en'],
                        'device': 'auto',
                        'masked': False,
                        'var_name': '',
                        'expected_text': '-21,604 KRW'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-25-55.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'RPA strategy | Inspect move and keep decisions',
              'description': 'Read the live gain and illustrative loss decisions in separate '
                             'English and Korean report views.',
              'target_app': 'RPA Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; 100% scaling and browser zoom; English demo '
                                'UI; Edge F11 fullscreen.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'move_decision',
                  'bbox': [259, 279, 418, 45],
                  'norm_bbox': [0.134966, 0.258573, 0.217708, 0.041667],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'MOVE'},
                 {'name': 'positive_gain',
                  'bbox': [808, 584, 132, 40],
                  'norm_bbox': [0.421053, 0.541242, 0.06875, 0.037037],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '3,000 KRW'},
                 {'name': 'keep_decision',
                  'bbox': [995, 277, 280, 46],
                  'norm_bbox': [0.518499, 0.256719, 0.145833, 0.042593],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KEEP'},
                 {'name': 'loss_prevents_move',
                  'bbox': [1528, 585, 149, 38],
                  'norm_bbox': [0.796248, 0.542169, 0.077604, 0.035185],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '-21,604 KRW'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 46.0212,
                  'action': 'ocr_assert',
                  'region': 'move_decision',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 50.8812,
                  'action': 'ocr_assert',
                  'region': 'positive_gain',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 54.5884,
                  'action': 'ocr_assert',
                  'region': 'keep_decision',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 58.3896,
                  'action': 'ocr_assert',
                  'region': 'loss_prevents_move',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 58.3908,
                  'action': 'pointer_down',
                  'x': 1646,
                  'y': 48,
                  'nx': 0.857738,
                  'ny': 0.044486}]}


def replay(speed=0.8, vars=None, ocr_retries=None):
    def wait(sec):
        d = sec / speed
        if hasattr(vnc, 'wait_with_pause'):
            vnc.wait_with_pause(d)
        else:
            time.sleep(d)
    vars = dict(vars or {})
    if hasattr(vnc, 'set_source_resolution'):
        vnc.set_source_resolution(1920, 1080)

    wait(0.0001)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x74)
    vnc.key_up(0xffe3)
    wait(0.1768)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x6c)
    vnc.key_up(0xffe3)
    wait(0.7757)
    vnc.type_text('http://192.168.122.1:8765/deposit_strategy.html?lang=en')
    wait(0.431)
    vnc.key_press(0xff0d)  # Return
    wait(19.9121)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x6c)
    vnc.key_up(0xffe3)
    wait(0.7757)
    vnc.type_text('http://192.168.122.1:8765/deposit_strategy.html?lang=en')
    wait(0.4308)
    vnc.key_press(0xff0d)  # Return
    wait(3.1784)
    vnc.key_press(0xff1b)  # Escape
    wait(12.1712)
    vnc.mouse_move(1600, 900)
    wait(4.6963)
    # [OCR ASSERT] region=move_decision min_conf=0.90 retries=3
    vnc.assert_ocr_text('move_decision', expected='MOVE', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(4.86)
    # [OCR ASSERT] region=positive_gain min_conf=0.90 retries=3
    vnc.assert_ocr_text('positive_gain', expected='3,000 KRW', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(3.7072)
    # [OCR ASSERT] region=keep_decision min_conf=0.90 retries=3
    vnc.assert_ocr_text('keep_decision', expected='KEEP', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(3.8012)
    # [OCR ASSERT] region=loss_prevents_move min_conf=0.90 retries=3
    vnc.assert_ocr_text('loss_prevents_move', expected='-21,604 KRW', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(0.0012)
    vnc.mouse_move(1646, 48)
    vnc.mouse_down(1646, 48, 1)
    wait(0.0252)
    vnc.mouse_up(1646, 48, 1)
    wait(2.9725)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0xff56)
    vnc.key_up(0xffe3)

def _parse_vars(items):
    out = {}
    for item in items or []:
        if '=' in item:
            k, v = item.split('=', 1)
            out[k.strip()] = v
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5900)
    ap.add_argument("--password", default=os.environ.get("VNC_PASSWORD", ""))
    ap.add_argument("--speed", type=float, default=0.8)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--ocr-retries", type=int, default=None, help="OCR retry count on failure (default: 3)")
    ap.add_argument("--var", action="append", default=[], help="Credential variable in KEY=VALUE format")
    a = ap.parse_args()
    if hasattr(vnc, 'set_display_scale'):
        vnc.set_display_scale(a.scale)
    vnc.connect_vnc(a.host, a.port, a.password)
    try:
        replay(a.speed, vars=_parse_vars(a.var), ocr_retries=a.ocr_retries)
    except getattr(vnc, 'OcrAssertionError', AssertionError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(getattr(vnc, 'CUA_HANDOVER_EXIT_CODE', 3))
    finally:
        try:
            vnc.release_all()
        except AttributeError:
            pass
        vnc.disconnect_vnc()

if __name__ == "__main__":
    main()
