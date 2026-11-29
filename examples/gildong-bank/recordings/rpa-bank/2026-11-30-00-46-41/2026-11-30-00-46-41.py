# 2026-11-30-00-46-41.py - gui_recorder.py 생성 (이벤트 85개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: RPA Bank | Open certificate login
# Description: Open the English demo bank and verify the certificate-selection dialog. Requires a full-screen browser at 100% zoom.
# Target App: RPA Bank
# Preconditions: 1920x1080 desktop; browser at 100% zoom; English demo UI.
"Open the English demo bank and verify the certificate-selection dialog. Requires a full-screen browser at 100% zoom."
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

CREDENTIALS_SCHEMA = []

VIRTUAL_KEYBOARDS = {}

OCR_REGIONS = {'certificate_dialog': {'name': 'certificate_dialog',
                        'bbox': [703, 282, 169, 32],
                        'norm_bbox': [0.366337, 0.261353, 0.088021, 0.02963],
                        'resolution': [1920, 1080],
                        'min_confidence': 0.9,
                        'retries': 3,
                        'languages': ['en'],
                        'device': 'auto',
                        'masked': False,
                        'var_name': '',
                        'expected_text': 'Choose a certificate'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-00-46-41.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'RPA Bank | Open certificate login',
              'description': 'Open the English demo bank and verify the certificate-selection '
                             'dialog. Requires a full-screen browser at 100% zoom.',
              'target_app': 'RPA Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; browser at 100% zoom; English demo UI.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'certificate_dialog',
                  'bbox': [703, 282, 169, 32],
                  'norm_bbox': [0.366337, 0.261353, 0.088021, 0.02963],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Choose a certificate'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 6.0623,
                  'action': 'pointer_down',
                  'x': 555,
                  'y': 444,
                  'nx': 0.289213,
                  'ny': 0.411492},
                 {'t': 10.152,
                  'action': 'ocr_assert',
                  'region': 'certificate_dialog',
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

    wait(0.0001)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x6c)
    vnc.key_up(0xffe3)
    wait(0.7756)
    vnc.type_text('http://192.168.122.1:8765/?lang=en')
    wait(0.4307)
    vnc.key_press(0xff0d)  # Return
    wait(2.1768)
    vnc.mouse_move(1600, 900)
    wait(1.6091)
    vnc.mouse_move(555, 444)
    vnc.mouse_down(555, 444, 1)
    wait(0.0253)
    vnc.mouse_up(555, 444, 1)
    wait(1.1012)
    vnc.mouse_move(1600, 900)
    wait(2.9632)
    # [OCR ASSERT] region=certificate_dialog min_conf=0.90 retries=3
    vnc.assert_ocr_text('certificate_dialog', expected='Choose a certificate', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
