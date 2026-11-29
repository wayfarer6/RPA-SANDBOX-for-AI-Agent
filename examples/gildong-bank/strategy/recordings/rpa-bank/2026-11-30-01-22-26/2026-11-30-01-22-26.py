# 2026-11-30-01-22-26.py - gui_recorder.py 생성 (이벤트 29개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: RPA strategy | Inspect eligible destination deposits
# Description: Read the personal customer deposit products, rates, minimums and early-redemption rules before the move decision.
# Target App: RPA Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge F11 fullscreen.
"Read the personal customer deposit products, rates, minimums and early-redemption rules before the move decision."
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

OCR_REGIONS = {'best_eligible_rate': {'name': 'best_eligible_rate',
                        'bbox': [964, 688, 138, 52],
                        'norm_bbox': [0.502345, 0.637627, 0.071875, 0.048148],
                        'resolution': [1920, 1080],
                        'min_confidence': 0.9,
                        'retries': 3,
                        'languages': ['en'],
                        'device': 'auto',
                        'masked': False,
                        'var_name': '',
                        'expected_text': '3.2%'},
 'eligible_term': {'name': 'eligible_term',
                   'bbox': [968, 727, 274, 33],
                   'norm_bbox': [0.504429, 0.673772, 0.142708, 0.030556],
                   'resolution': [1920, 1080],
                   'min_confidence': 0.9,
                   'retries': 3,
                   'languages': ['en'],
                   'device': 'auto',
                   'masked': False,
                   'var_name': '',
                   'expected_text': '12 months'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-22-26.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'RPA strategy | Inspect eligible destination deposits',
              'description': 'Read the personal customer deposit products, rates, minimums and '
                             'early-redemption rules before the move decision.',
              'target_app': 'RPA Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; 100% scaling and browser zoom; English demo '
                                'UI; Edge F11 fullscreen.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'best_eligible_rate',
                  'bbox': [964, 688, 138, 52],
                  'norm_bbox': [0.502345, 0.637627, 0.071875, 0.048148],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '3.2%'},
                 {'name': 'eligible_term',
                  'bbox': [968, 727, 274, 33],
                  'norm_bbox': [0.504429, 0.673772, 0.142708, 0.030556],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '12 months'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 2.2148,
                  'action': 'pointer_down',
                  'x': 1372,
                  'y': 175,
                  'nx': 0.714956,
                  'ny': 0.162187},
                 {'t': 162.363,
                  'action': 'ocr_assert',
                  'region': 'best_eligible_rate',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 167.7735,
                  'action': 'ocr_assert',
                  'region': 'eligible_term',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'}]}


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

    vnc.mouse_move(1600, 900)
    wait(2.2148)
    vnc.mouse_move(1372, 175)
    vnc.mouse_down(1372, 175, 1)
    wait(0.0262)
    vnc.mouse_up(1372, 175, 1)
    wait(2.644)
    vnc.mouse_move(1500, 850)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0001)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0001)
    vnc.mouse_click(1500, 850, 5)
    wait(32.0797)
    vnc.mouse_move(1400, 850)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0001)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0001)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1400, 850, 5)
    wait(121.0461)
    vnc.mouse_move(1600, 900)
    wait(4.3508)
    # [OCR ASSERT] region=best_eligible_rate min_conf=0.90 retries=3
    vnc.assert_ocr_text('best_eligible_rate', expected='3.2%', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(5.4105)
    # [OCR ASSERT] region=eligible_term min_conf=0.90 retries=3
    vnc.assert_ocr_text('eligible_term', expected='12 months', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
