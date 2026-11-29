# 2026-11-30-01-29-04.py - gui_recorder.py 생성 (이벤트 133개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: Deposit strategy | Transfer redeemed principal to same owner
# Description: Transfer exactly KRW1,000,000 to Gildong Hong personal RPA account210-100-000121 after verified redemption and recipient review.
# Target App: Gildong Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge maximized with stable toolbar.
"Transfer exactly KRW1,000,000 to Gildong Hong personal RPA account210-100-000121 after verified redemption and recipient review."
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

OCR_REGIONS = {'same_owner_transfer_complete': {'name': 'same_owner_transfer_complete',
                                  'bbox': [693, 416, 163, 42],
                                  'norm_bbox': [0.361126, 0.385542, 0.084896, 0.038889],
                                  'resolution': [1920, 1080],
                                  'min_confidence': 0.9,
                                  'retries': 3,
                                  'languages': ['en'],
                                  'device': 'auto',
                                  'masked': False,
                                  'var_name': '',
                                  'expected_text': 'Transfer complete'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-29-04.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Deposit strategy | Transfer redeemed principal to same owner',
              'description': 'Transfer exactly KRW1,000,000 to Gildong Hong personal RPA '
                             'account210-100-000121 after verified redemption and recipient '
                             'review.',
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
 'ocr_regions': [{'name': 'same_owner_transfer_complete',
                  'bbox': [693, 416, 163, 42],
                  'norm_bbox': [0.361126, 0.385542, 0.084896, 0.038889],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Transfer complete'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 2.6885,
                  'action': 'pointer_down',
                  'x': 754,
                  'y': 592,
                  'nx': 0.392913,
                  'ny': 0.548656},
                 {'t': 3.8141,
                  'action': 'pointer_down',
                  'x': 1550,
                  'y': 400,
                  'nx': 0.807712,
                  'ny': 0.370714},
                 {'t': 7.8012,
                  'action': 'pointer_down',
                  'x': 952,
                  'y': 208,
                  'nx': 0.496092,
                  'ny': 0.192771},
                 {'t': 15.6568,
                  'action': 'pointer_down',
                  'x': 546,
                  'y': 652,
                  'nx': 0.284523,
                  'ny': 0.604263},
                 {'t': 24.9469,
                  'action': 'pointer_down',
                  'x': 565,
                  'y': 792,
                  'nx': 0.294424,
                  'ny': 0.734013},
                 {'t': 33.0964,
                  'action': 'pointer_down',
                  'x': 563,
                  'y': 880,
                  'nx': 0.293382,
                  'ny': 0.81557},
                 {'t': 41.2024,
                  'action': 'pointer_down',
                  'x': 552,
                  'y': 929,
                  'nx': 0.28765,
                  'ny': 0.860982},
                 {'t': 81.132,
                  'action': 'pointer_down',
                  'x': 762,
                  'y': 658,
                  'nx': 0.397082,
                  'ny': 0.609824},
                 {'t': 88.1485,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 690,
                  'nx': 0.449192,
                  'ny': 0.639481,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5074, 0.9053]},
                 {'t': 88.3243,
                  'action': 'pointer_down',
                  'x': 759,
                  'y': 600,
                  'nx': 0.395518,
                  'ny': 0.55607,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.1287, 0.3728]},
                 {'t': 88.5,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 600,
                  'nx': 0.449192,
                  'ny': 0.55607,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5074, 0.3728]},
                 {'t': 88.6757,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 600,
                  'nx': 0.501303,
                  'ny': 0.55607,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.875, 0.3728]},
                 {'t': 88.8514,
                  'action': 'pointer_down',
                  'x': 759,
                  'y': 600,
                  'nx': 0.395518,
                  'ny': 0.55607,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.1287, 0.3728]},
                 {'t': 89.027,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 690,
                  'nx': 0.449192,
                  'ny': 0.639481,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5074, 0.9053]},
                 {'t': 88.1484,
                  'action': 'credential_input',
                  'cred_type': 'otp',
                  'var': 'DEMO_OTP',
                  'used_vkbd': True},
                 {'t': 89.2028,
                  'action': 'pointer_down',
                  'x': 774,
                  'y': 746,
                  'nx': 0.403335,
                  'ny': 0.691381},
                 {'t': 95.8632,
                  'action': 'ocr_assert',
                  'region': 'same_owner_transfer_complete',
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
    wait(2.6885)
    vnc.mouse_move(754, 592)
    vnc.mouse_down(754, 592, 1)
    wait(0.0253)
    vnc.mouse_up(754, 592, 1)
    wait(1.1003)
    vnc.mouse_move(1550, 400)
    vnc.mouse_down(1550, 400, 1)
    wait(0.0253)
    vnc.mouse_up(1550, 400, 1)
    wait(1.1005)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0xff50)
    vnc.key_up(0xffe3)
    wait(1.1756)
    vnc.mouse_move(1600, 900)
    wait(1.6857)
    vnc.mouse_move(952, 208)
    vnc.mouse_down(952, 208, 1)
    wait(0.0252)
    vnc.mouse_up(952, 208, 1)
    wait(1.1004)
    vnc.mouse_move(1600, 900)
    wait(6.73)
    vnc.mouse_move(546, 652)
    vnc.mouse_down(546, 652, 1)
    wait(0.0253)
    vnc.mouse_up(546, 652, 1)
    wait(1.1003)
    vnc.key_press(0xff50)  # Home
    wait(0.1756)
    vnc.key_press(0xff54)  # Down
    wait(0.1756)
    vnc.key_press(0xff0d)  # Return
    wait(0.1758)
    vnc.key_press(0xff09)  # Tab
    wait(0.1756)
    vnc.type_text('210-100-000121')
    wait(0.0307)
    vnc.mouse_move(1600, 900)
    wait(7.0331)
    vnc.mouse_move(565, 792)
    vnc.mouse_down(565, 792, 1)
    wait(0.0253)
    vnc.mouse_up(565, 792, 1)
    wait(0.2004)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x61)
    vnc.key_up(0xffe3)
    wait(0.1757)
    vnc.type_text('1000000')
    wait(0.0307)
    vnc.mouse_move(1600, 900)
    wait(7.5335)
    vnc.mouse_move(563, 880)
    vnc.mouse_down(563, 880, 1)
    wait(0.0253)
    vnc.mouse_up(563, 880, 1)
    wait(0.2005)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x61)
    vnc.key_up(0xffe3)
    wait(0.186)
    vnc.type_text('Rate migration')
    wait(0.0308)
    vnc.mouse_move(1600, 900)
    wait(7.2526)
    vnc.mouse_move(552, 929)
    vnc.mouse_down(552, 929, 1)
    wait(0.0252)
    vnc.mouse_up(552, 929, 1)
    wait(36.6446)
    vnc.mouse_move(1600, 900)
    wait(3.2598)
    vnc.mouse_move(762, 658)
    vnc.mouse_down(762, 658, 1)
    wait(0.0253)
    vnc.mouse_up(762, 658, 1)
    wait(2.1006)
    vnc.mouse_move(1600, 900)
    # [가상키보드: demo_otp rel=(0.5074, 0.9053)] (수동 입력 대기)
    wait(4.8906)
    vnc.wait_for_virtual_keyboard_input('demo_otp', var_name='DEMO_OTP', cred_type='otp', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_otp rel=(0.1287, 0.3728)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5074, 0.3728)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.875, 0.3728)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.1287, 0.3728)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5074, 0.9053)] (수동 입력 대기)
    # [CREDENTIAL] type=otp var=DEMO_OTP (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_OTP'] 와 매핑)
    wait(0.0003)
    vnc.mouse_move(774, 746)
    vnc.mouse_down(774, 746, 1)
    wait(0.0253)
    vnc.mouse_up(774, 746, 1)
    wait(2.1004)
    vnc.mouse_move(1600, 900)
    wait(4.5347)
    # [OCR ASSERT] region=same_owner_transfer_complete min_conf=0.90 retries=3
    vnc.assert_ocr_text('same_owner_transfer_complete', expected='Transfer complete', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
