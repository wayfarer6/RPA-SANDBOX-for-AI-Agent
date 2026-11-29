# 2026-11-30-00-45-06.py - gui_recorder.py 생성 (이벤트 4개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: Gildong Bank | Verify incoming demo invoice
# Description: Verify the KRW25,000 RPA Bank invoice credit and resulting KRW5,025,000 checking balance. Read-only reconciliation.
# Target App: Gildong Bank
# Preconditions: 1920x1080 desktop; browser at 100% zoom; English demo UI.
"Verify the KRW25,000 RPA Bank invoice credit and resulting KRW5,025,000 checking balance. Read-only reconciliation."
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

OCR_REGIONS = {'incoming_invoice_transaction': {'name': 'incoming_invoice_transaction',
                                  'bbox': [641, 609, 134, 40],
                                  'norm_bbox': [0.334028, 0.564411, 0.069792, 0.037037],
                                  'resolution': [1920, 1080],
                                  'min_confidence': 0.9,
                                  'retries': 3,
                                  'languages': ['en'],
                                  'device': 'auto',
                                  'masked': False,
                                  'var_name': '',
                                  'expected_text': '75623de0-6cd4b048'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-00-45-06.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Gildong Bank | Verify incoming demo invoice',
              'description': 'Verify the KRW25,000 RPA Bank invoice credit and resulting '
                             'KRW5,025,000 checking balance. Read-only reconciliation.',
              'target_app': 'Gildong Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; browser at 100% zoom; English demo UI.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'incoming_invoice_transaction',
                  'bbox': [641, 609, 134, 40],
                  'norm_bbox': [0.334028, 0.564411, 0.069792, 0.037037],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '75623de0-6cd4b048'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 1.6173,
                  'action': 'pointer_down',
                  'x': 1165,
                  'y': 208,
                  'nx': 0.607087,
                  'ny': 0.192771},
                 {'t': 24.8646,
                  'action': 'ocr_assert',
                  'region': 'incoming_invoice_transaction',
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
    wait(1.6173)
    vnc.mouse_move(1165, 208)
    vnc.mouse_down(1165, 208, 1)
    wait(0.0253)
    vnc.mouse_up(1165, 208, 1)
    wait(23.222)
    # [OCR ASSERT] region=incoming_invoice_transaction min_conf=0.90 retries=3
    vnc.assert_ocr_text('incoming_invoice_transaction', expected='75623de0-6cd4b048', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
