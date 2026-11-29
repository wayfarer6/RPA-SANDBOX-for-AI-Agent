# 2026-11-30-00-48-50.py - gui_recorder.py 생성 (이벤트 140개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: Gildong Bank | Compare deposit and loan rates
# Description: Compare illustrative deposit and loan rates in English. Read-only; no application or ledger changes.
# Target App: Financial rate comparison
# Preconditions: 1920x1080 desktop; browser at 100% zoom; English demo UI.
"Compare illustrative deposit and loan rates in English. Read-only; no application or ledger changes."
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

OCR_REGIONS = {'comparison_loaded': {'name': 'comparison_loaded',
                       'bbox': [408, 277, 477, 59],
                       'norm_bbox': [0.212611, 0.256719, 0.248438, 0.05463],
                       'resolution': [1920, 1080],
                       'min_confidence': 0.9,
                       'retries': 3,
                       'languages': ['en'],
                       'device': 'auto',
                       'masked': False,
                       'var_name': '',
                       'expected_text': 'Compare bank interest rates'},
 'loan_rates_visible': {'name': 'loan_rates_visible',
                        'bbox': [420, 702, 134, 39],
                        'norm_bbox': [0.218864, 0.650602, 0.069792, 0.036111],
                        'resolution': [1920, 1080],
                        'min_confidence': 0.9,
                        'retries': 3,
                        'languages': ['en'],
                        'device': 'auto',
                        'masked': False,
                        'var_name': '',
                        'expected_text': 'Personal loan'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-00-48-50.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Gildong Bank | Compare deposit and loan rates',
              'description': 'Compare illustrative deposit and loan rates in English. Read-only; '
                             'no application or ledger changes.',
              'target_app': 'Financial rate comparison',
              'tags': [],
              'preconditions': ['1920x1080 desktop; browser at 100% zoom; English demo UI.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'comparison_loaded',
                  'bbox': [408, 277, 477, 59],
                  'norm_bbox': [0.212611, 0.256719, 0.248438, 0.05463],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Compare bank interest rates'},
                 {'name': 'loan_rates_visible',
                  'bbox': [420, 702, 134, 39],
                  'norm_bbox': [0.218864, 0.650602, 0.069792, 0.036111],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Personal loan'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 5.282,
                  'action': 'pointer_down',
                  'x': 1550,
                  'y': 400,
                  'nx': 0.807712,
                  'ny': 0.370714},
                 {'t': 10.0901,
                  'action': 'ocr_assert',
                  'region': 'comparison_loaded',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 15.4207,
                  'action': 'ocr_assert',
                  'region': 'loan_rates_visible',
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
    wait(0.7757)
    vnc.type_text('http://192.168.122.1:8766/financial_rates.html?lang=en')
    wait(0.4309)
    vnc.key_press(0xff0d)  # Return
    wait(2.1761)
    vnc.key_press(0xff1b)  # Escape
    wait(0.1756)
    vnc.mouse_move(1550, 400)
    vnc.mouse_down(1550, 400, 1)
    wait(0.0253)
    vnc.mouse_up(1550, 400, 1)
    wait(1.1004)
    vnc.mouse_move(1600, 900)
    wait(3.6824)
    # [OCR ASSERT] region=comparison_loaded min_conf=0.90 retries=3
    vnc.assert_ocr_text('comparison_loaded', expected='Compare bank interest rates', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(1.3027)
    vnc.mouse_move(1400, 850)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0001)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0002)
    vnc.mouse_click(1400, 850, 5)
    wait(0.0001)
    vnc.mouse_click(1400, 850, 5)
    wait(1.0004)
    vnc.mouse_move(1600, 900)
    wait(3.0269)
    # [OCR ASSERT] region=loan_rates_visible min_conf=0.90 retries=3
    vnc.assert_ocr_text('loan_rates_visible', expected='Personal loan', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
