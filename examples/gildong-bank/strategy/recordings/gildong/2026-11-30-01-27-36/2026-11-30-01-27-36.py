# 2026-11-30-01-27-36.py - gui_recorder.py 생성 (이벤트 21개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: Deposit strategy | Redeem after positive benefit decision
# Description: Redeem only deposit b3a69fef-20613a2a after the live same-owner decision confirms zero early interest and positive net benefit.
# Target App: Gildong Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge maximized with stable toolbar.
"Redeem only deposit b3a69fef-20613a2a after the live same-owner decision confirms zero early interest and positive net benefit."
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

CREDENTIALS_SCHEMA = [{'var': 'DEMO_OTP',
  'type': 'otp',
  'label': 'Public synthetic code on demo screen',
  'env': 'RPA_VAR_DEMO_OTP',
  'used_vkbd': True}]

VIRTUAL_KEYBOARDS = {'demo_otp': {'name': 'demo_otp',
              'bbox': [724, 537, 273, 170],
              'norm_bbox': [0.37728, 0.497683, 0.142187, 0.157407],
              'resolution': [1920, 1080]}}

OCR_REGIONS = {'source_deposit_redeemed': {'name': 'source_deposit_redeemed',
                             'bbox': [691, 475, 167, 46],
                             'norm_bbox': [0.360083, 0.440222, 0.086979, 0.042593],
                             'resolution': [1920, 1080],
                             'min_confidence': 0.9,
                             'retries': 3,
                             'languages': ['en'],
                             'device': 'auto',
                             'masked': False,
                             'var_name': '',
                             'expected_text': 'Deposit redeemed'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-27-36.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Deposit strategy | Redeem after positive benefit decision',
              'description': 'Redeem only deposit b3a69fef-20613a2a after the live same-owner '
                             'decision confirms zero early interest and positive net benefit.',
              'target_app': 'Gildong Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; 100% scaling and browser zoom; English demo '
                                'UI; Edge maximized with stable toolbar.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'DEMO_OTP',
                  'type': 'otp',
                  'label': 'Public synthetic code on demo screen',
                  'env': 'RPA_VAR_DEMO_OTP',
                  'used_vkbd': True}],
 'virtual_keyboards': [{'name': 'demo_otp',
                        'bbox': [724, 537, 273, 170],
                        'norm_bbox': [0.37728, 0.497683, 0.142187, 0.157407],
                        'resolution': [1920, 1080]}],
 'ocr_regions': [{'name': 'source_deposit_redeemed',
                  'bbox': [691, 475, 167, 46],
                  'norm_bbox': [0.360083, 0.440222, 0.086979, 0.042593],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Deposit redeemed'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 3.6438,
                  'action': 'pointer_down',
                  'x': 763,
                  'y': 716,
                  'nx': 0.397603,
                  'ny': 0.663577},
                 {'t': 12.0073,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 646,
                  'nx': 0.501303,
                  'ny': 0.598703,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.875, 0.645]},
                 {'t': 12.1831,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 556,
                  'nx': 0.501303,
                  'ny': 0.515292,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.875, 0.1124]},
                 {'t': 12.359,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 555,
                  'nx': 0.449192,
                  'ny': 0.514365,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5074, 0.1065]},
                 {'t': 12.5348,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 646,
                  'nx': 0.501303,
                  'ny': 0.598703,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.875, 0.645]},
                 {'t': 12.7106,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 646,
                  'nx': 0.449192,
                  'ny': 0.598703,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5074, 0.645]},
                 {'t': 12.8865,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 556,
                  'nx': 0.501303,
                  'ny': 0.515292,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.875, 0.1124]},
                 {'t': 12.0072,
                  'action': 'credential_input',
                  'cred_type': 'otp',
                  'var': 'DEMO_OTP',
                  'used_vkbd': True},
                 {'t': 13.0625,
                  'action': 'pointer_down',
                  'x': 803,
                  'y': 746,
                  'nx': 0.418447,
                  'ny': 0.691381},
                 {'t': 19.9308,
                  'action': 'ocr_assert',
                  'region': 'source_deposit_redeemed',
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
    wait(3.6438)
    vnc.mouse_move(763, 716)
    vnc.mouse_down(763, 716, 1)
    wait(0.0253)
    vnc.mouse_up(763, 716, 1)
    wait(2.1008)
    vnc.mouse_move(1600, 900)
    # [가상키보드: demo_otp rel=(0.875, 0.645)] (수동 입력 대기)
    wait(6.2374)
    vnc.wait_for_virtual_keyboard_input('demo_otp', var_name='DEMO_OTP', cred_type='otp', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_otp rel=(0.875, 0.1124)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5074, 0.1065)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.875, 0.645)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5074, 0.645)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.875, 0.1124)] (수동 입력 대기)
    # [CREDENTIAL] type=otp var=DEMO_OTP (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_OTP'] 와 매핑)
    wait(0.0005)
    vnc.mouse_move(803, 746)
    vnc.mouse_down(803, 746, 1)
    wait(0.0253)
    vnc.mouse_up(803, 746, 1)
    wait(2.1005)
    vnc.mouse_move(1600, 900)
    wait(4.7425)
    # [OCR ASSERT] region=source_deposit_redeemed min_conf=0.90 retries=3
    vnc.assert_ocr_text('source_deposit_redeemed', expected='Deposit redeemed', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
