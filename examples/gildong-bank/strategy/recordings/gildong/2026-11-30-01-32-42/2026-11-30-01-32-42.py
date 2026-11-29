# 2026-11-30-01-32-42.py - gui_recorder.py 생성 (이벤트 97개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: Deposit strategy | Gildong personal sign-in
# Description: Verify the Gildong Hong personal certificate and source account before setting up the deposit scenario.
# Target App: Gildong Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge maximized with stable toolbar.
"Verify the Gildong Hong personal certificate and source account before setting up the deposit scenario."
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
              'bbox': [730, 570, 275, 173],
              'norm_bbox': [0.380406, 0.528267, 0.143229, 0.160185],
              'resolution': [1920, 1080]}}

OCR_REGIONS = {}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-32-42.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Deposit strategy | Gildong personal sign-in',
              'description': 'Verify the Gildong Hong personal certificate and source account '
                             'before setting up the deposit scenario.',
              'target_app': 'Gildong Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; 100% scaling and browser zoom; English demo '
                                'UI; Edge maximized with stable toolbar.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'DEMO_PIN',
                  'type': 'pin',
                  'label': 'Public synthetic code on demo screen',
                  'env': 'RPA_VAR_DEMO_PIN',
                  'used_vkbd': True}],
 'virtual_keyboards': [{'name': 'demo_pin',
                        'bbox': [730, 570, 275, 173],
                        'norm_bbox': [0.380406, 0.528267, 0.143229, 0.160185],
                        'resolution': [1920, 1080]}],
 'ocr_regions': [],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 13.7524,
                  'action': 'pointer_down',
                  'x': 554,
                  'y': 522,
                  'nx': 0.288692,
                  'ny': 0.483781},
                 {'t': 23.2554,
                  'action': 'pointer_down',
                  'x': 766,
                  'y': 588,
                  'nx': 0.399166,
                  'ny': 0.544949,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.1314, 0.1047]},
                 {'t': 23.4312,
                  'action': 'pointer_down',
                  'x': 970,
                  'y': 635,
                  'nx': 0.505472,
                  'ny': 0.588508,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.8759, 0.3779]},
                 {'t': 23.6069,
                  'action': 'pointer_down',
                  'x': 869,
                  'y': 634,
                  'nx': 0.45284,
                  'ny': 0.587581,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.5073, 0.3721]},
                 {'t': 23.7826,
                  'action': 'pointer_down',
                  'x': 970,
                  'y': 679,
                  'nx': 0.505472,
                  'ny': 0.629286,
                  'vkbd': 'demo_pin',
                  'vkbd_rel': [0.8759, 0.6337]},
                 {'t': 23.2553,
                  'action': 'credential_input',
                  'cred_type': 'pin',
                  'var': 'DEMO_PIN',
                  'used_vkbd': True},
                 {'t': 23.9584,
                  'action': 'pointer_down',
                  'x': 758,
                  'y': 782,
                  'nx': 0.394997,
                  'ny': 0.724745}]}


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

    wait(0.0001)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x6c)
    vnc.key_up(0xffe3)
    wait(0.7758)
    vnc.type_text('http://192.168.122.1:8766/?lang=en')
    wait(0.4309)
    vnc.key_press(0xff0d)  # Return
    wait(2.1758)
    vnc.mouse_move(1600, 900)
    wait(9.2948)
    vnc.mouse_move(554, 522)
    vnc.mouse_down(554, 522, 1)
    wait(0.0254)
    vnc.mouse_up(554, 522, 1)
    wait(2.1005)
    vnc.mouse_move(1600, 900)
    # [가상키보드: demo_pin rel=(0.1314, 0.1047)] (수동 입력 대기)
    wait(7.3771)
    vnc.wait_for_virtual_keyboard_input('demo_pin', var_name='DEMO_PIN', cred_type='pin', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_pin rel=(0.8759, 0.3779)] (수동 입력 대기)
    # [가상키보드: demo_pin rel=(0.5073, 0.3721)] (수동 입력 대기)
    # [가상키보드: demo_pin rel=(0.8759, 0.6337)] (수동 입력 대기)
    # [CREDENTIAL] type=pin var=DEMO_PIN (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_PIN'] 와 매핑)
    wait(0.0003)
    vnc.mouse_move(758, 782)
    vnc.mouse_down(758, 782, 1)
    wait(0.0252)
    vnc.mouse_up(758, 782, 1)
    wait(2.1004)
    vnc.mouse_move(1600, 900)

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
