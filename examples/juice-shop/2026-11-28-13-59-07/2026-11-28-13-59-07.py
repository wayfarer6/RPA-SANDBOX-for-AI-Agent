# 2026-11-28-13-59-07.py - gui_recorder.py 생성 (이벤트 4개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=1.0, vars={...})
# Title: Juice Shop | Verify signed-in account
# Description: Open the Account menu and require the Logout control as evidence of a signed-in session.
# Target App: OWASP Juice Shop
# Tags: juice-shop, login
# Preconditions: Run Submit login form first. Keep Firefox in the same layout.
"Open the Account menu and require the Logout control as evidence of a signed-in session."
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

OCR_REGIONS = {'account_menu_button': {'name': 'account_menu_button',
                         'bbox': [1235, 165, 130, 60],
                         'norm_bbox': [0.643564, 0.152919, 0.067708, 0.055556],
                         'resolution': [1920, 1080],
                         'min_confidence': 0.9,
                         'retries': 3,
                         'languages': ['en'],
                         'device': 'auto',
                         'masked': False,
                         'var_name': '',
                         'expected_text': 'Account'},
 'signed_in_logout': {'name': 'signed_in_logout',
                      'bbox': [1090, 215, 315, 430],
                      'norm_bbox': [0.568004, 0.199259, 0.164062, 0.398148],
                      'resolution': [1920, 1080],
                      'min_confidence': 0.9,
                      'retries': 3,
                      'languages': ['en'],
                      'device': 'auto',
                      'masked': False,
                      'var_name': '',
                      'expected_text': 'Logout'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-28-13-59-07.py',
 'entrypoint': 'replay(speed=1.0, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Juice Shop | Verify signed-in account',
              'description': 'Open the Account menu and require the Logout control as evidence of '
                             'a signed-in session.',
              'target_app': 'OWASP Juice Shop',
              'tags': ['juice-shop', 'login'],
              'preconditions': ['Run Submit login form first. Keep Firefox in the same layout.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'account_menu_button',
                  'bbox': [1235, 165, 130, 60],
                  'norm_bbox': [0.643564, 0.152919, 0.067708, 0.055556],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Account'},
                 {'name': 'signed_in_logout',
                  'bbox': [1090, 215, 315, 430],
                  'norm_bbox': [0.568004, 0.199259, 0.164062, 0.398148],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Logout'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 0.0,
                  'action': 'ocr_assert',
                  'region': 'account_menu_button',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 0.0001,
                  'action': 'pointer_down',
                  'x': 1310,
                  'y': 190,
                  'nx': 0.682647,
                  'ny': 0.176089},
                 {'t': 0.1705,
                  'action': 'ocr_assert',
                  'region': 'signed_in_logout',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'}]}


def replay(speed=1.0, vars=None, ocr_retries=None):
    def wait(sec):
        d = sec / speed
        if hasattr(vnc, 'wait_with_pause'):
            vnc.wait_with_pause(d)
        else:
            time.sleep(d)
    vars = dict(vars or {})
    if hasattr(vnc, 'set_source_resolution'):
        vnc.set_source_resolution(1920, 1080)

    # [OCR ASSERT] region=account_menu_button min_conf=0.90 retries=3
    vnc.assert_ocr_text('account_menu_button', expected='Account', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    vnc.mouse_move(1310, 190)
    vnc.mouse_down(1310, 190, 1)
    wait(0.05)
    vnc.mouse_up(1310, 190, 1)
    wait(0.12)
    # [OCR ASSERT] region=signed_in_logout min_conf=0.90 retries=3
    vnc.assert_ocr_text('signed_in_logout', expected='Logout', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--ocr-retries", type=int, default=None, help="OCR retry count on failure (default: 3)")
    ap.add_argument("--var", action="append", default=[], help="KEY=VALUE 크레덴셜 변수")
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
