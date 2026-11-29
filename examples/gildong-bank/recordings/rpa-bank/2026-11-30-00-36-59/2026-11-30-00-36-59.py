# 2026-11-30-00-36-59.py - gui_recorder.py 생성 (이벤트 12개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: RPA Bank | Authenticate certificate
# Description: Read the displayed synthetic PIN and shuffled keypad, sign in, verify Account overview.
# Target App: RPA Bank
# Preconditions: 1920x1080 desktop; browser at 100% zoom; English demo UI.
"Read the displayed synthetic PIN and shuffled keypad, sign in, verify Account overview."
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
              'bbox': [731, 556, 275, 172],
              'norm_bbox': [0.380928, 0.515292, 0.143229, 0.159259],
              'resolution': [1920, 1080]}}

OCR_REGIONS = {'signed_in': {'name': 'signed_in',
               'bbox': [450, 340, 450, 70],
               'norm_bbox': [0.234497, 0.315107, 0.234375, 0.064815],
               'resolution': [1920, 1080],
               'min_confidence': 0.9,
               'retries': 3,
               'languages': ['en'],
               'device': 'auto',
               'masked': False,
               'var_name': '',
               'expected_text': 'Account overview'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-00-36-59.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'RPA Bank | Authenticate certificate',
              'description': 'Read the displayed synthetic PIN and shuffled keypad, sign in, '
                             'verify Account overview.',
              'target_app': 'RPA Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; browser at 100% zoom; English demo UI.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'DEMO_PIN',
                  'type': 'pin',
                  'label': 'Public synthetic code on demo screen',
                  'env': 'RPA_VAR_DEMO_PIN',
                  'used_vkbd': True}],
 'virtual_keyboards': [{'name': 'demo_pin',
                        'bbox': [731, 556, 275, 172],
                        'norm_bbox': [0.380928, 0.515292, 0.143229, 0.159259],
                        'resolution': [1920, 1080]}],
 'ocr_regions': [{'name': 'signed_in',
                  'bbox': [450, 340, 450, 70],
                  'norm_bbox': [0.234497, 0.315107, 0.234375, 0.064815],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Account overview'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 0.0012,
                  'action': 'pointer_down',
                  'x': 766,
                  'y': 665,
                  'nx': 0.399166,
                  'ny': 0.616311,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.1277, 0.6374]},
                 {'t': 0.1768,
                  'action': 'pointer_down',
                  'x': 868,
                  'y': 710,
                  'nx': 0.452319,
                  'ny': 0.658017,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.5, 0.9006]},
                 {'t': 0.3526,
                  'action': 'pointer_down',
                  'x': 970,
                  'y': 575,
                  'nx': 0.505472,
                  'ny': 0.532901,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.8723, 0.1111]},
                 {'t': 0.5285,
                  'action': 'pointer_down',
                  'x': 767,
                  'y': 620,
                  'nx': 0.399687,
                  'ny': 0.574606,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.1314, 0.3743]},
                 {'t': 0.0002,
                  'action': 'credential_input',
                  'cred_type': 'pin',
                  'var': 'DEMO_PIN',
                  'used_vkbd': True},
                 {'t': 5.8712,
                  'action': 'pointer_down',
                  'x': 758,
                  'y': 767,
                  'nx': 0.394997,
                  'ny': 0.710843},
                 {'t': 74.9851,
                  'action': 'ocr_assert',
                  'region': 'signed_in',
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

    # [가상키보드: demo_pin rel=(0.1277, 0.6374)] (수동 입력 대기)
    wait(0.0012)
    vnc.wait_for_virtual_keyboard_input('demo_pin', var_name='DEMO_PIN', cred_type='pin', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_pin rel=(0.5, 0.9006)] (수동 입력 대기)
    # [가상키보드: demo_pin rel=(0.8723, 0.1111)] (수동 입력 대기)
    # [가상키보드: demo_pin rel=(0.1314, 0.3743)] (수동 입력 대기)
    # [CREDENTIAL] type=pin var=DEMO_PIN (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_PIN'] 와 매핑)
    wait(5.1671)
    vnc.mouse_move(758, 767)
    vnc.mouse_down(758, 767, 1)
    wait(0.0253)
    vnc.mouse_up(758, 767, 1)
    wait(69.0886)
    # [OCR ASSERT] region=signed_in min_conf=0.90 retries=3
    vnc.assert_ocr_text('signed_in', expected='Account overview', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
