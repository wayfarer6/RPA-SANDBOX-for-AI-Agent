# 2026-11-30-00-45-32.py - gui_recorder.py 생성 (이벤트 55개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: Gildong Bank | Disburse demo loan
# Description: Apply for KRW100,000 in the zero-interest loan simulation and verify receipt and outstanding principal. Changes fictional balances.
# Target App: Gildong Bank
# Preconditions: 1920x1080 desktop; browser at 100% zoom; English demo UI.
"Apply for KRW100,000 in the zero-interest loan simulation and verify receipt and outstanding principal. Changes fictional balances."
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
              'bbox': [725, 536, 273, 172],
              'norm_bbox': [0.377801, 0.496756, 0.142187, 0.159259],
              'resolution': [1920, 1080]}}

OCR_REGIONS = {'loan_principal_receipt': {'name': 'loan_principal_receipt',
                            'bbox': [697, 540, 268, 44],
                            'norm_bbox': [0.36321, 0.500463, 0.139583, 0.040741],
                            'resolution': [1920, 1080],
                            'min_confidence': 0.9,
                            'retries': 3,
                            'languages': ['en'],
                            'device': 'auto',
                            'masked': False,
                            'var_name': '',
                            'expected_text': 'Remaining principal KRW 100,000'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-00-45-32.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Gildong Bank | Disburse demo loan',
              'description': 'Apply for KRW100,000 in the zero-interest loan simulation and verify '
                             'receipt and outstanding principal. Changes fictional balances.',
              'target_app': 'Gildong Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; browser at 100% zoom; English demo UI.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'DEMO_OTP',
                  'type': 'otp',
                  'label': 'Public synthetic code on demo screen',
                  'env': 'RPA_VAR_DEMO_OTP',
                  'used_vkbd': True}],
 'virtual_keyboards': [{'name': 'demo_otp',
                        'bbox': [725, 536, 273, 172],
                        'norm_bbox': [0.377801, 0.496756, 0.142187, 0.159259],
                        'resolution': [1920, 1080]}],
 'ocr_regions': [{'name': 'loan_principal_receipt',
                  'bbox': [697, 540, 268, 44],
                  'norm_bbox': [0.36321, 0.500463, 0.139583, 0.040741],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Remaining principal KRW 100,000'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 1.6986,
                  'action': 'pointer_down',
                  'x': 547,
                  'y': 256,
                  'nx': 0.285044,
                  'ny': 0.237257},
                 {'t': 59.2894,
                  'action': 'pointer_down',
                  'x': 543,
                  'y': 836,
                  'nx': 0.28296,
                  'ny': 0.774791},
                 {'t': 62.4188,
                  'action': 'pointer_down',
                  'x': 538,
                  'y': 888,
                  'nx': 0.280354,
                  'ny': 0.822984},
                 {'t': 83.015,
                  'action': 'pointer_down',
                  'x': 763,
                  'y': 626,
                  'nx': 0.397603,
                  'ny': 0.580167},
                 {'t': 90.2519,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 690,
                  'nx': 0.449192,
                  'ny': 0.639481,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5037, 0.9006]},
                 {'t': 90.4276,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 554,
                  'nx': 0.449192,
                  'ny': 0.513438,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5037, 0.1053]},
                 {'t': 90.6033,
                  'action': 'pointer_down',
                  'x': 760,
                  'y': 601,
                  'nx': 0.39604,
                  'ny': 0.556997,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.1287, 0.3801]},
                 {'t': 90.779,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 556,
                  'nx': 0.501303,
                  'ny': 0.515292,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.8713, 0.117]},
                 {'t': 90.9547,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 556,
                  'nx': 0.501303,
                  'ny': 0.515292,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.8713, 0.117]},
                 {'t': 91.1304,
                  'action': 'pointer_down',
                  'x': 760,
                  'y': 645,
                  'nx': 0.39604,
                  'ny': 0.597776,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.1287, 0.6374]},
                 {'t': 90.2518,
                  'action': 'credential_input',
                  'cred_type': 'otp',
                  'var': 'DEMO_OTP',
                  'used_vkbd': True},
                 {'t': 91.3067,
                  'action': 'pointer_down',
                  'x': 776,
                  'y': 746,
                  'nx': 0.404377,
                  'ny': 0.691381},
                 {'t': 111.8714,
                  'action': 'ocr_assert',
                  'region': 'loan_principal_receipt',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 114.7127,
                  'action': 'pointer_down',
                  'x': 746,
                  'y': 606,
                  'nx': 0.388744,
                  'ny': 0.561631,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.0772, 0.4094]}]}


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
    wait(1.6986)
    vnc.mouse_move(547, 256)
    vnc.mouse_down(547, 256, 1)
    wait(0.0252)
    vnc.mouse_up(547, 256, 1)
    wait(26.3108)
    vnc.mouse_move(1500, 850)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0003)
    vnc.mouse_click(1500, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1500, 850, 5)
    wait(31.2537)
    vnc.mouse_move(543, 836)
    vnc.mouse_down(543, 836, 1)
    wait(0.0253)
    vnc.mouse_up(543, 836, 1)
    wait(1.1003)
    vnc.type_text('100000')
    wait(0.031)
    vnc.mouse_move(1600, 900)
    wait(1.8182)
    vnc.mouse_move(538, 888)
    vnc.mouse_down(538, 888, 1)
    wait(0.0254)
    vnc.mouse_up(538, 888, 1)
    wait(17.5012)
    vnc.mouse_move(1600, 900)
    wait(3.0696)
    vnc.mouse_move(763, 626)
    vnc.mouse_down(763, 626, 1)
    wait(0.0253)
    vnc.mouse_up(763, 626, 1)
    wait(2.1005)
    vnc.mouse_move(1600, 900)
    # [가상키보드: demo_otp rel=(0.5037, 0.9006)] (수동 입력 대기)
    wait(5.1111)
    vnc.wait_for_virtual_keyboard_input('demo_otp', var_name='DEMO_OTP', cred_type='otp', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_otp rel=(0.5037, 0.1053)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.1287, 0.3801)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.8713, 0.117)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.8713, 0.117)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.1287, 0.6374)] (수동 입력 대기)
    # [CREDENTIAL] type=otp var=DEMO_OTP (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_OTP'] 와 매핑)
    wait(0.0004)
    vnc.mouse_move(776, 746)
    vnc.mouse_down(776, 746, 1)
    wait(0.0253)
    vnc.mouse_up(776, 746, 1)
    wait(20.5394)
    # [OCR ASSERT] region=loan_principal_receipt min_conf=0.90 retries=3
    vnc.assert_ocr_text('loan_principal_receipt', expected='Remaining principal KRW 100,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(0.0009)
    vnc.mouse_move(1600, 900)
    # [가상키보드: demo_otp rel=(0.0772, 0.4094)] (수동 입력 대기)
    wait(2.8404)
    vnc.wait_for_virtual_keyboard_input('demo_otp', regions=VIRTUAL_KEYBOARDS, vars=vars)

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
