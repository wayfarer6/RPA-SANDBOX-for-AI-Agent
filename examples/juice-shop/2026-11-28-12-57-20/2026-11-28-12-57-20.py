# 2026-11-28-12-57-20.py - gui_recorder.py 생성 (이벤트 32개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=1.0, vars={...})
# Title: Juice Shop | Open registration
# Description: Open the registration form without submitting an account.
# Target App: OWASP Juice Shop
# Tags: juice-shop, example
# Preconditions: Firefox is open and focused inside the VNC guest.
"Open the registration form without submitting an account."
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

CREDENTIALS_SCHEMA = [{'var': 'JUICE_SHOP_URL',
  'type': 'url',
  'label': 'Juice Shop base URL reachable from the VNC guest (include http:// or https://)',
  'env': 'RPA_VAR_JUICE_SHOP_URL',
  'used_vkbd': False}]

VIRTUAL_KEYBOARDS = {}

OCR_REGIONS = {'register_visible': {'name': 'register_visible',
                      'bbox': [680, 218, 610, 650],
                      'norm_bbox': [0.354351, 0.202039, 0.317708, 0.601852],
                      'resolution': [1920, 1080],
                      'min_confidence': 0.9,
                      'retries': 3,
                      'languages': ['ko', 'en'],
                      'device': 'auto',
                      'masked': False,
                      'var_name': '',
                      'expected_text': 'User Registration'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-28-12-57-20.py',
 'entrypoint': 'replay(speed=1.0, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Juice Shop | Open registration',
              'description': 'Open the registration form without submitting an account.',
              'target_app': 'OWASP Juice Shop',
              'tags': ['juice-shop', 'example'],
              'preconditions': ['Firefox is open and focused inside the VNC guest.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'JUICE_SHOP_URL',
                  'type': 'url',
                  'label': 'Juice Shop base URL reachable from the VNC guest (include http:// or '
                           'https://)',
                  'env': 'RPA_VAR_JUICE_SHOP_URL',
                  'used_vkbd': False}],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'register_visible',
                  'bbox': [680, 218, 610, 650],
                  'norm_bbox': [0.354351, 0.202039, 0.317708, 0.601852],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['ko', 'en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'User Registration'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 0.0256,
                  'action': 'credential_input',
                  'cred_type': 'url',
                  'var': 'JUICE_SHOP_URL',
                  'used_vkbd': False},
                 {'t': 4.8514,
                  'action': 'ocr_assert',
                  'region': 'register_visible',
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

    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x6c)
    vnc.key_up(0xffe3)
    wait(0.03)
    # [CREDENTIAL] type=url var=JUICE_SHOP_URL (Juice Shop base URL reachable from the VNC guest (include http:// or https://))
    vnc.type_credential('JUICE_SHOP_URL', cred_type='url', vars=vars)
    wait(0.65)
    vnc.type_text('/#/register')
    wait(0.03)
    vnc.key_press(0xff0d)  # Return
    wait(3.82)
    # [OCR ASSERT] region=register_visible min_conf=0.90 retries=3
    vnc.assert_ocr_text('register_visible', expected='User Registration', min_confidence=0.9, languages=('ko', 'en'), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
