# 2026-11-30-01-21-13.py - gui_recorder.py 생성 (이벤트 111개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: RPA strategy | Sign in as Gildong Hong
# Description: Select the personal Gildong Hong certificate, not the OpenTech business certificate; verify the personal destination account.
# Target App: RPA Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge F11 fullscreen.
"Select the personal Gildong Hong certificate, not the OpenTech business certificate; verify the personal destination account."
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

CREDENTIALS_SCHEMA = [{'var': 'DEMO_PIN',
  'type': 'pin',
  'label': 'Public synthetic code on demo screen',
  'env': 'RPA_VAR_DEMO_PIN',
  'used_vkbd': True}]

VIRTUAL_KEYBOARDS = {'demo_pin': {'name': 'demo_pin',
              'bbox': [731, 557, 275, 170],
              'norm_bbox': [0.380928, 0.516219, 0.143229, 0.157407],
              'resolution': [1920, 1080]}}

OCR_REGIONS = {'personal_certificate_selected': {'name': 'personal_certificate_selected',
                                   'bbox': [719, 403, 342, 43],
                                   'norm_bbox': [0.374674, 0.373494, 0.178125, 0.039815],
                                   'resolution': [1920, 1080],
                                   'min_confidence': 0.9,
                                   'retries': 3,
                                   'languages': ['en'],
                                   'device': 'auto',
                                   'masked': False,
                                   'var_name': '',
                                   'expected_text': 'Gildong Hong'},
 'same_owner_signed_in': {'name': 'same_owner_signed_in',
                          'bbox': [462, 407, 304, 40],
                          'norm_bbox': [0.24075, 0.377201, 0.158333, 0.037037],
                          'resolution': [1920, 1080],
                          'min_confidence': 0.9,
                          'retries': 3,
                          'languages': ['en'],
                          'device': 'auto',
                          'masked': False,
                          'var_name': '',
                          'expected_text': 'Gildong Hong'},
 'personal_funding_account': {'name': 'personal_funding_account',
                              'bbox': [452, 614, 184, 30],
                              'norm_bbox': [0.235539, 0.569045, 0.095833, 0.027778],
                              'resolution': [1920, 1080],
                              'min_confidence': 0.9,
                              'retries': 3,
                              'languages': ['en'],
                              'device': 'auto',
                              'masked': False,
                              'var_name': '',
                              'expected_text': '210-100-000121'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-21-13.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'RPA strategy | Sign in as Gildong Hong',
              'description': 'Select the personal Gildong Hong certificate, not the OpenTech '
                             'business certificate; verify the personal destination account.',
              'target_app': 'RPA Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; 100% scaling and browser zoom; English demo '
                                'UI; Edge F11 fullscreen.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'DEMO_PIN',
                  'type': 'pin',
                  'label': 'Public synthetic code on demo screen',
                  'env': 'RPA_VAR_DEMO_PIN',
                  'used_vkbd': True}],
 'virtual_keyboards': [{'name': 'demo_pin',
                        'bbox': [731, 557, 275, 170],
                        'norm_bbox': [0.380928, 0.516219, 0.143229, 0.157407],
                        'resolution': [1920, 1080]}],
 'ocr_regions': [{'name': 'personal_certificate_selected',
                  'bbox': [719, 403, 342, 43],
                  'norm_bbox': [0.374674, 0.373494, 0.178125, 0.039815],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Gildong Hong'},
                 {'name': 'same_owner_signed_in',
                  'bbox': [462, 407, 304, 40],
                  'norm_bbox': [0.24075, 0.377201, 0.158333, 0.037037],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Gildong Hong'},
                 {'name': 'personal_funding_account',
                  'bbox': [452, 614, 184, 30],
                  'norm_bbox': [0.235539, 0.569045, 0.095833, 0.027778],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '210-100-000121'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 12.6729,
                  'action': 'pointer_down',
                  'x': 555,
                  'y': 444,
                  'nx': 0.289213,
                  'ny': 0.411492},
                 {'t': 15.9213,
                  'action': 'pointer_down',
                  'x': 880,
                  'y': 425,
                  'nx': 0.458572,
                  'ny': 0.393883},
                 {'t': 21.6596,
                  'action': 'ocr_assert',
                  'region': 'personal_certificate_selected',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 27.9698,
                  'action': 'pointer_down',
                  'x': 868,
                  'y': 576,
                  'nx': 0.452319,
                  'ny': 0.533828,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.5, 0.1124]},
                 {'t': 28.1454,
                  'action': 'pointer_down',
                  'x': 766,
                  'y': 575,
                  'nx': 0.399166,
                  'ny': 0.532901,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.1277, 0.1065]},
                 {'t': 28.3213,
                  'action': 'pointer_down',
                  'x': 868,
                  'y': 710,
                  'nx': 0.452319,
                  'ny': 0.658017,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.5, 0.9053]},
                 {'t': 28.4971,
                  'action': 'pointer_down',
                  'x': 971,
                  'y': 621,
                  'nx': 0.505993,
                  'ny': 0.575533,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.8759, 0.3787]},
                 {'t': 27.9696,
                  'action': 'credential_input',
                  'cred_type': 'pin',
                  'var': 'DEMO_PIN',
                  'used_vkbd': True},
                 {'t': 28.6731,
                  'action': 'pointer_down',
                  'x': 758,
                  'y': 767,
                  'nx': 0.394997,
                  'ny': 0.710843},
                 {'t': 34.3125,
                  'action': 'ocr_assert',
                  'region': 'same_owner_signed_in',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 37.9323,
                  'action': 'ocr_assert',
                  'region': 'personal_funding_account',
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
    wait(0.5004)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x6c)
    vnc.key_up(0xffe3)
    wait(0.7758)
    vnc.type_text('http://192.168.122.1:8765/?lang=en')
    wait(0.4309)
    vnc.key_press(0xff0d)  # Return
    wait(9.881)
    vnc.mouse_move(555, 444)
    vnc.mouse_down(555, 444, 1)
    wait(0.0254)
    vnc.mouse_up(555, 444, 1)
    wait(1.1004)
    vnc.mouse_move(1600, 900)
    wait(2.1226)
    vnc.mouse_move(880, 425)
    vnc.mouse_down(880, 425, 1)
    wait(0.0253)
    vnc.mouse_up(880, 425, 1)
    wait(1.1004)
    vnc.key_press(0xff50)  # Home
    wait(0.1756)
    vnc.key_press(0xff54)  # Down
    wait(0.1757)
    vnc.key_press(0xff0d)  # Return
    wait(0.1761)
    vnc.mouse_move(1600, 900)
    wait(4.0852)
    # [OCR ASSERT] region=personal_certificate_selected min_conf=0.90 retries=3
    vnc.assert_ocr_text('personal_certificate_selected', expected='Gildong Hong', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    # [가상키보드: demo_pin rel=(0.5, 0.1124)] (수동 입력 대기)
    wait(6.3102)
    vnc.wait_for_virtual_keyboard_input('demo_pin', var_name='DEMO_PIN', cred_type='pin', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_pin rel=(0.1277, 0.1065)] (수동 입력 대기)
    # [가상키보드: demo_pin rel=(0.5, 0.9053)] (수동 입력 대기)
    # [가상키보드: demo_pin rel=(0.8759, 0.3787)] (수동 입력 대기)
    # [CREDENTIAL] type=pin var=DEMO_PIN (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_PIN'] 와 매핑)
    wait(0.0004)
    vnc.mouse_move(758, 767)
    vnc.mouse_down(758, 767, 1)
    wait(0.0253)
    vnc.mouse_up(758, 767, 1)
    wait(2.1005)
    vnc.mouse_move(1600, 900)
    wait(3.5136)
    # [OCR ASSERT] region=same_owner_signed_in min_conf=0.90 retries=3
    vnc.assert_ocr_text('same_owner_signed_in', expected='Gildong Hong', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(3.6198)
    # [OCR ASSERT] region=personal_funding_account min_conf=0.90 retries=3
    vnc.assert_ocr_text('personal_funding_account', expected='210-100-000121', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
