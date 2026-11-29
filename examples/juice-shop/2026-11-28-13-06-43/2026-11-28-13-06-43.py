# 2026-11-28-13-06-43.py - gui_recorder.py 생성 (이벤트 58개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=1.0, vars={...})
# Title: Juice Shop | Register a user
# Description: Create a new account using protected runtime inputs and verify the resulting Login form. A subsequent fresh-account login verifies account creation.
# Target App: OWASP Juice Shop
# Tags: juice-shop, signup, writes-account
# Preconditions: Firefox is installed in the VNC guest; use the English Juice Shop UI., Use a logged-out session before starting signup or password login., VNC guest 1920 x 1080 at 100% scaling; Display Scale 1.0.
'Create a new account using protected runtime inputs and verify the resulting Login form. A subsequent fresh-account login verifies account creation.'
import argparse
import importlib.util
import os
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (_here, os.path.dirname(_here), '/home/ssh1032007/Workspace/RPA-Sandbox/sample-rpa'):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

from juice_login import register_user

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
  'used_vkbd': False},
 {'var': 'JUICE_SIGNUP_EMAIL',
  'type': 'email',
  'label': 'New Juice Shop account email',
  'env': 'RPA_VAR_JUICE_SIGNUP_EMAIL',
  'used_vkbd': False},
 {'var': 'JUICE_SIGNUP_PASSWORD',
  'type': 'pw',
  'label': 'New Juice Shop account password',
  'env': 'RPA_VAR_JUICE_SIGNUP_PASSWORD',
  'used_vkbd': False},
 {'var': 'JUICE_SIGNUP_ANSWER',
  'type': 'secret',
  'label': 'Answer to the first security question',
  'env': 'RPA_VAR_JUICE_SIGNUP_ANSWER',
  'used_vkbd': False}]

VIRTUAL_KEYBOARDS = {}

OCR_REGIONS = {}  # Regions are located from the live OCR screen by juice_login.py.

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-28-13-06-43.py',
 'entrypoint': 'replay(speed=1.0, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Juice Shop | Register a user',
              'description': 'Create a new account using protected runtime inputs and verify the '
                             'resulting Login form. A subsequent fresh-account login verifies '
                             'account creation.',
              'target_app': 'OWASP Juice Shop',
              'tags': ['juice-shop', 'signup', 'writes-account'],
              'preconditions': ['Firefox is installed in the VNC guest; use the English Juice Shop '
                                'UI.',
                                'Use a logged-out session before starting signup or password '
                                'login.',
                                'VNC guest 1920 x 1080 at 100% scaling; Display Scale 1.0.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'JUICE_SHOP_URL',
                  'type': 'url',
                  'label': 'Juice Shop base URL reachable from the VNC guest (include http:// or '
                           'https://)',
                  'env': 'RPA_VAR_JUICE_SHOP_URL',
                  'used_vkbd': False},
                 {'var': 'JUICE_SIGNUP_EMAIL',
                  'type': 'email',
                  'label': 'New Juice Shop account email',
                  'env': 'RPA_VAR_JUICE_SIGNUP_EMAIL',
                  'used_vkbd': False},
                 {'var': 'JUICE_SIGNUP_PASSWORD',
                  'type': 'pw',
                  'label': 'New Juice Shop account password',
                  'env': 'RPA_VAR_JUICE_SIGNUP_PASSWORD',
                  'used_vkbd': False},
                 {'var': 'JUICE_SIGNUP_ANSWER',
                  'type': 'secret',
                  'label': 'Answer to the first security question',
                  'env': 'RPA_VAR_JUICE_SIGNUP_ANSWER',
                  'used_vkbd': False}],
 'virtual_keyboards': [],
 'ocr_regions': [],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [],
 'description': 'Create a new account using protected runtime inputs and verify the resulting '
                'Login form. A subsequent fresh-account login verifies account creation.',
 'replay_mode': 'ocr_guided',
 'preconditions': ['Firefox is installed in the VNC guest; use the English Juice Shop UI.',
                   'Use a logged-out session before starting signup or password login.',
                   'VNC guest 1920 x 1080 at 100% scaling; Display Scale 1.0.'],
 'source_notes': 'OCR-guided replay resolves live controls at runtime; historical pointer '
                 'coordinates do not apply.'}


def replay(speed=1.0, vars=None, ocr_retries=None):
    register_user(vnc, vars, ocr_retries)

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
