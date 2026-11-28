# 2026-11-28-12-57-14.py - gui_recorder.py 생성 (이벤트 52개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=1.0, vars={...})
# Title: Juice Shop | Open login
# Description: Launch Firefox in the VNC guest, navigate to Juice Shop, and check the email, password and Log in controls.
# Target App: OWASP Juice Shop
# Tags: juice-shop, login
# Preconditions: GNOME desktop with Firefox installed and the Run Command shortcut available., VNC guest 1920 × 1080 at 100% with replay scale 1.0.
"Launch Firefox in the VNC guest, navigate to Juice Shop, and check the email, password and Log in controls."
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

OCR_REGIONS = {'login_email_field': {'name': 'login_email_field',
                       'bbox': [770, 362, 350, 66],
                       'norm_bbox': [0.401251, 0.335496, 0.182292, 0.061111],
                       'resolution': [1920, 1080],
                       'min_confidence': 0.9,
                       'retries': 3,
                       'languages': ['en'],
                       'device': 'auto',
                       'masked': False,
                       'var_name': '',
                       'expected_text': 'Email'},
 'login_password_field': {'name': 'login_password_field',
                          'bbox': [770, 455, 350, 66],
                          'norm_bbox': [0.401251, 0.421687, 0.182292, 0.061111],
                          'resolution': [1920, 1080],
                          'min_confidence': 0.9,
                          'retries': 3,
                          'languages': ['en'],
                          'device': 'auto',
                          'masked': False,
                          'var_name': '',
                          'expected_text': 'Password'},
 'login_submit_button': {'name': 'login_submit_button',
                         'bbox': [847, 589, 230, 66],
                         'norm_bbox': [0.441376, 0.545876, 0.119792, 0.061111],
                         'resolution': [1920, 1080],
                         'min_confidence': 0.9,
                         'retries': 3,
                         'languages': ['en'],
                         'device': 'auto',
                         'masked': False,
                         'var_name': '',
                         'expected_text': 'Log in'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-28-12-57-14.py',
 'entrypoint': 'replay(speed=1.0, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Juice Shop | Open login',
              'description': 'Launch Firefox in the VNC guest, navigate to Juice Shop, and check '
                             'the email, password and Log in controls.',
              'target_app': 'OWASP Juice Shop',
              'tags': ['juice-shop', 'login'],
              'preconditions': ['GNOME desktop with Firefox installed and the Run Command shortcut '
                                'available.',
                                'VNC guest 1920 × 1080 at 100% with replay scale 1.0.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'JUICE_SHOP_URL',
                  'type': 'url',
                  'label': 'Juice Shop base URL reachable from the VNC guest (include http:// or '
                           'https://)',
                  'env': 'RPA_VAR_JUICE_SHOP_URL',
                  'used_vkbd': False}],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'login_email_field',
                  'bbox': [770, 362, 350, 66],
                  'norm_bbox': [0.401251, 0.335496, 0.182292, 0.061111],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Email'},
                 {'name': 'login_password_field',
                  'bbox': [770, 455, 350, 66],
                  'norm_bbox': [0.401251, 0.421687, 0.182292, 0.061111],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Password'},
                 {'name': 'login_submit_button',
                  'bbox': [847, 589, 230, 66],
                  'norm_bbox': [0.441376, 0.545876, 0.119792, 0.061111],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Log in'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 5.7086,
                  'action': 'credential_input',
                  'cred_type': 'url',
                  'var': 'JUICE_SHOP_URL',
                  'used_vkbd': False},
                 {'t': 12.3339,
                  'action': 'ocr_assert',
                  'region': 'login_email_field',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 12.334,
                  'action': 'ocr_assert',
                  'region': 'login_password_field',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 12.334,
                  'action': 'ocr_assert',
                  'region': 'login_submit_button',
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
    vnc.key_down(0xffe9)
    vnc.key_press(0xffbf)
    vnc.key_up(0xffe9)
    wait(0.67)
    vnc.type_text('firefox ')
    wait(0.03)
    vnc.key_press(0xff0d)  # Return
    wait(4.51)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x6c)
    vnc.key_up(0xffe3)
    wait(0.29)
    # [CREDENTIAL] type=url var=JUICE_SHOP_URL (Juice Shop base URL reachable from the VNC guest (include http:// or https://))
    vnc.type_credential('JUICE_SHOP_URL', cred_type='url', vars=vars)
    wait(0.65)
    vnc.type_text('/#/login')
    wait(0.03)
    vnc.key_press(0xff0d)  # Return
    wait(4.02)
    vnc.key_press(0xff1b)  # Escape
    wait(1.70)
    # [OCR ASSERT] region=login_email_field min_conf=0.90 retries=3
    vnc.assert_ocr_text('login_email_field', expected='Email', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    # [OCR ASSERT] region=login_password_field min_conf=0.90 retries=3
    vnc.assert_ocr_text('login_password_field', expected='Password', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    # [OCR ASSERT] region=login_submit_button min_conf=0.90 retries=3
    vnc.assert_ocr_text('login_submit_button', expected='Log in', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
