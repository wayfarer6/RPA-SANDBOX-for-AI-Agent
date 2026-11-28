# 2026-11-28-13-06-43.py - gui_recorder.py 생성 (이벤트 58개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=1.0, vars={...})
# Title: Juice Shop | Register a user
# Description: Register a Juice Shop user using email, password and first security-question answer.
# Target App: OWASP Juice Shop
# Tags: juice-shop, signup, writes-account
# Preconditions: Firefox is open and focused in the original window; English Juice Shop; welcome dialog dismissed., User authorized creating an account., VNC guest 1920 × 1080 at 100% with replay scale 1.0.
"Register a Juice Shop user using email, password and first security-question answer."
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
  'used_vkbd': False},
 {'var': 'JUICE_SIGNUP_EMAIL',
  'type': 'email',
  'label': '',
  'env': 'RPA_VAR_JUICE_SIGNUP_EMAIL',
  'used_vkbd': False},
 {'var': 'JUICE_SIGNUP_PASSWORD',
  'type': 'pw',
  'label': '',
  'env': 'RPA_VAR_JUICE_SIGNUP_PASSWORD',
  'used_vkbd': False},
 {'var': 'JUICE_SIGNUP_ANSWER',
  'type': 'secret',
  'label': '',
  'env': 'RPA_VAR_JUICE_SIGNUP_ANSWER',
  'used_vkbd': False}]

VIRTUAL_KEYBOARDS = {}

OCR_REGIONS = {'registration_form': {'name': 'registration_form',
                       'bbox': [748, 281, 405, 77],
                       'norm_bbox': [0.389786, 0.260426, 0.210938, 0.071296],
                       'resolution': [1920, 1080],
                       'min_confidence': 0.9,
                       'retries': 3,
                       'languages': ['ko', 'en'],
                       'device': 'auto',
                       'masked': False,
                       'var_name': '',
                       'expected_text': 'User Registration'},
 'security_question': {'name': 'security_question',
                       'bbox': [764, 713, 392, 52],
                       'norm_bbox': [0.398124, 0.660797, 0.204167, 0.048148],
                       'resolution': [1920, 1080],
                       'min_confidence': 0.9,
                       'retries': 3,
                       'languages': ['ko', 'en'],
                       'device': 'auto',
                       'masked': False,
                       'var_name': '',
                       'expected_text': 'eldest siblings middle name'},
 'registration_success': {'name': 'registration_success',
                          'bbox': [520, 910, 880, 126],
                          'norm_bbox': [0.270974, 0.843373, 0.458333, 0.116667],
                          'resolution': [1920, 1080],
                          'min_confidence': 0.85,
                          'retries': 3,
                          'languages': ['en'],
                          'device': 'auto',
                          'masked': False,
                          'var_name': '',
                          'expected_text': 'Registration completed successfully'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-28-13-06-43.py',
 'entrypoint': 'replay(speed=1.0, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Juice Shop | Register a user',
              'description': 'Register a Juice Shop user using email, password and first '
                             'security-question answer.',
              'target_app': 'OWASP Juice Shop',
              'tags': ['juice-shop', 'signup', 'writes-account'],
              'preconditions': ['Firefox is open and focused in the original window; English Juice '
                                'Shop; welcome dialog dismissed.',
                                'User authorized creating an account.',
                                'VNC guest 1920 × 1080 at 100% with replay scale 1.0.'],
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
                  'label': '',
                  'env': 'RPA_VAR_JUICE_SIGNUP_EMAIL',
                  'used_vkbd': False},
                 {'var': 'JUICE_SIGNUP_PASSWORD',
                  'type': 'pw',
                  'label': '',
                  'env': 'RPA_VAR_JUICE_SIGNUP_PASSWORD',
                  'used_vkbd': False},
                 {'var': 'JUICE_SIGNUP_ANSWER',
                  'type': 'secret',
                  'label': '',
                  'env': 'RPA_VAR_JUICE_SIGNUP_ANSWER',
                  'used_vkbd': False}],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'registration_form',
                  'bbox': [748, 281, 405, 77],
                  'norm_bbox': [0.389786, 0.260426, 0.210938, 0.071296],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['ko', 'en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'User Registration'},
                 {'name': 'security_question',
                  'bbox': [764, 713, 392, 52],
                  'norm_bbox': [0.398124, 0.660797, 0.204167, 0.048148],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['ko', 'en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'eldest siblings middle name'},
                 {'name': 'registration_success',
                  'bbox': [520, 910, 880, 126],
                  'norm_bbox': [0.270974, 0.843373, 0.458333, 0.116667],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.85,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Registration completed successfully'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 0.0255,
                  'action': 'credential_input',
                  'cred_type': 'url',
                  'var': 'JUICE_SHOP_URL',
                  'used_vkbd': False},
                 {'t': 4.8706,
                  'action': 'ocr_assert',
                  'region': 'registration_form',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 4.8709,
                  'action': 'pointer_down',
                  'x': 1133,
                  'y': 739,
                  'nx': 0.590412,
                  'ny': 0.684893},
                 {'t': 6.5387,
                  'action': 'ocr_assert',
                  'region': 'security_question',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 6.5389,
                  'action': 'pointer_down',
                  'x': 910,
                  'y': 407,
                  'nx': 0.474205,
                  'ny': 0.377201},
                 {'t': 6.5645,
                  'action': 'credential_input',
                  'cred_type': 'email',
                  'var': 'JUICE_SIGNUP_EMAIL',
                  'used_vkbd': False},
                 {'t': 7.6149,
                  'action': 'pointer_down',
                  'x': 910,
                  'y': 503,
                  'nx': 0.474205,
                  'ny': 0.466172},
                 {'t': 7.6404,
                  'action': 'credential_input',
                  'cred_type': 'pw',
                  'var': 'JUICE_SIGNUP_PASSWORD',
                  'used_vkbd': False},
                 {'t': 8.0755,
                  'action': 'pointer_down',
                  'x': 910,
                  'y': 598,
                  'nx': 0.474205,
                  'ny': 0.554217},
                 {'t': 8.101,
                  'action': 'credential_input',
                  'cred_type': 'pw',
                  'var': 'JUICE_SIGNUP_PASSWORD',
                  'used_vkbd': False},
                 {'t': 8.5353,
                  'action': 'pointer_down',
                  'x': 920,
                  'y': 833,
                  'nx': 0.479416,
                  'ny': 0.772011},
                 {'t': 8.5607,
                  'action': 'credential_input',
                  'cred_type': 'secret',
                  'var': 'JUICE_SIGNUP_ANSWER',
                  'used_vkbd': False},
                 {'t': 8.8607,
                  'action': 'pointer_down',
                  'x': 960,
                  'y': 935,
                  'nx': 0.500261,
                  'ny': 0.866543},
                 {'t': 9.3361,
                  'action': 'ocr_assert',
                  'region': 'registration_success',
                  'min_confidence': 0.85,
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
    wait(0.43)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x72)
    vnc.key_up(0xffe3)
    wait(3.41)
    # [OCR ASSERT] region=registration_form min_conf=0.90 retries=3
    vnc.assert_ocr_text('registration_form', expected='User Registration', min_confidence=0.9, languages=('ko', 'en'), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    vnc.mouse_move(1133, 739)
    vnc.mouse_down(1133, 739, 1)
    wait(0.03)
    vnc.mouse_up(1133, 739, 1)
    wait(0.25)
    vnc.key_press(0xff50)  # Home
    wait(0.03)
    vnc.key_press(0xff0d)  # Return
    wait(1.37)
    # [OCR ASSERT] region=security_question min_conf=0.90 retries=3
    vnc.assert_ocr_text('security_question', expected='eldest siblings middle name', min_confidence=0.9, languages=('ko', 'en'), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    vnc.mouse_move(910, 407)
    vnc.mouse_down(910, 407, 1)
    wait(0.03)
    vnc.mouse_up(910, 407, 1)
    # [CREDENTIAL] type=email var=JUICE_SIGNUP_EMAIL
    vnc.type_credential('JUICE_SIGNUP_EMAIL', cred_type='email', vars=vars)
    vnc.mouse_move(910, 503)
    vnc.mouse_down(910, 503, 1)
    wait(0.03)
    vnc.mouse_up(910, 503, 1)
    # [CREDENTIAL] type=pw var=JUICE_SIGNUP_PASSWORD
    vnc.type_credential('JUICE_SIGNUP_PASSWORD', cred_type='pw', vars=vars)
    vnc.mouse_move(910, 598)
    vnc.mouse_down(910, 598, 1)
    wait(0.03)
    vnc.mouse_up(910, 598, 1)
    # [CREDENTIAL] type=pw var=JUICE_SIGNUP_PASSWORD
    vnc.type_credential('JUICE_SIGNUP_PASSWORD', cred_type='pw', vars=vars)
    vnc.mouse_move(920, 833)
    vnc.mouse_down(920, 833, 1)
    wait(0.03)
    vnc.mouse_up(920, 833, 1)
    # [CREDENTIAL] type=secret var=JUICE_SIGNUP_ANSWER
    vnc.type_credential('JUICE_SIGNUP_ANSWER', cred_type='secret', vars=vars)
    vnc.mouse_move(960, 935)
    vnc.mouse_down(960, 935, 1)
    vnc.mouse_up(960, 935, 1)
    wait(0.28)
    # [OCR ASSERT] region=registration_success min_conf=0.85 retries=3
    vnc.assert_ocr_text('registration_success', expected='Registration completed successfully', min_confidence=0.85, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
