# 2026-11-30-01-34-12.py - gui_recorder.py 생성 (이벤트 30개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: RPA strategy | Verify replacement contract and reserve
# Description: From the Deposit opened receipt, verify the active personal contract, calendar maturity and remaining checking balance.
# Target App: RPA Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge F11 fullscreen.
"From the Deposit opened receipt, verify the active personal contract, calendar maturity and remaining checking balance."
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

OCR_REGIONS = {'replacement_contract': {'name': 'replacement_contract',
                          'bbox': [453, 865, 278, 40],
                          'norm_bbox': [0.23606, 0.801668, 0.144792, 0.037037],
                          'resolution': [1920, 1080],
                          'min_confidence': 0.9,
                          'retries': 3,
                          'languages': ['en'],
                          'device': 'auto',
                          'masked': False,
                          'var_name': '',
                          'expected_text': 'RPA Term deposit'},
 'replacement_principal': {'name': 'replacement_principal',
                           'bbox': [453, 865, 278, 40],
                           'norm_bbox': [0.23606, 0.801668, 0.144792, 0.037037],
                           'resolution': [1920, 1080],
                           'min_confidence': 0.9,
                           'retries': 3,
                           'languages': ['en'],
                           'device': 'auto',
                           'masked': False,
                           'var_name': '',
                           'expected_text': 'KRW 1,000,000'},
 'replacement_maturity': {'name': 'replacement_maturity',
                          'bbox': [453, 892, 228, 36],
                          'norm_bbox': [0.23606, 0.826691, 0.11875, 0.033333],
                          'resolution': [1920, 1080],
                          'min_confidence': 0.9,
                          'retries': 3,
                          'languages': ['en'],
                          'device': 'auto',
                          'masked': False,
                          'var_name': '',
                          'expected_text': '2027-11-30'},
 'replacement_active': {'name': 'replacement_active',
                        'bbox': [453, 892, 228, 36],
                        'norm_bbox': [0.23606, 0.826691, 0.11875, 0.033333],
                        'resolution': [1920, 1080],
                        'min_confidence': 0.9,
                        'retries': 3,
                        'languages': ['en'],
                        'device': 'auto',
                        'masked': False,
                        'var_name': '',
                        'expected_text': 'Active'},
 'final_personal_checking': {'name': 'final_personal_checking',
                             'bbox': [452, 614, 184, 30],
                             'norm_bbox': [0.235539, 0.569045, 0.095833, 0.027778],
                             'resolution': [1920, 1080],
                             'min_confidence': 0.9,
                             'retries': 3,
                             'languages': ['en'],
                             'device': 'auto',
                             'masked': False,
                             'var_name': '',
                             'expected_text': '210-100-000121'},
 'remaining_liquid_balance': {'name': 'remaining_liquid_balance',
                              'bbox': [809, 647, 136, 33],
                              'norm_bbox': [0.421574, 0.599629, 0.070833, 0.030556],
                              'resolution': [1920, 1080],
                              'min_confidence': 0.9,
                              'retries': 3,
                              'languages': ['en'],
                              'device': 'auto',
                              'masked': False,
                              'var_name': '',
                              'expected_text': 'KRW 3,250,000'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-34-12.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'RPA strategy | Verify replacement contract and reserve',
              'description': 'From the Deposit opened receipt, verify the active personal '
                             'contract, calendar maturity and remaining checking balance.',
              'target_app': 'RPA Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; 100% scaling and browser zoom; English demo '
                                'UI; Edge F11 fullscreen.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'replacement_contract',
                  'bbox': [453, 865, 278, 40],
                  'norm_bbox': [0.23606, 0.801668, 0.144792, 0.037037],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'RPA Term deposit'},
                 {'name': 'replacement_principal',
                  'bbox': [453, 865, 278, 40],
                  'norm_bbox': [0.23606, 0.801668, 0.144792, 0.037037],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KRW 1,000,000'},
                 {'name': 'replacement_maturity',
                  'bbox': [453, 892, 228, 36],
                  'norm_bbox': [0.23606, 0.826691, 0.11875, 0.033333],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '2027-11-30'},
                 {'name': 'replacement_active',
                  'bbox': [453, 892, 228, 36],
                  'norm_bbox': [0.23606, 0.826691, 0.11875, 0.033333],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Active'},
                 {'name': 'final_personal_checking',
                  'bbox': [452, 614, 184, 30],
                  'norm_bbox': [0.235539, 0.569045, 0.095833, 0.027778],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '210-100-000121'},
                 {'name': 'remaining_liquid_balance',
                  'bbox': [809, 647, 136, 33],
                  'norm_bbox': [0.421574, 0.599629, 0.070833, 0.030556],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KRW 3,250,000'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 2.6239,
                  'action': 'pointer_down',
                  'x': 754,
                  'y': 580,
                  'nx': 0.392913,
                  'ny': 0.537535},
                 {'t': 3.7495,
                  'action': 'pointer_down',
                  'x': 1550,
                  'y': 400,
                  'nx': 0.807712,
                  'ny': 0.370714},
                 {'t': 10.2789,
                  'action': 'ocr_assert',
                  'region': 'replacement_contract',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 14.4971,
                  'action': 'ocr_assert',
                  'region': 'replacement_principal',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 18.9308,
                  'action': 'ocr_assert',
                  'region': 'replacement_maturity',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 23.1602,
                  'action': 'ocr_assert',
                  'region': 'replacement_active',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 24.5095,
                  'action': 'pointer_down',
                  'x': 1550,
                  'y': 400,
                  'nx': 0.807712,
                  'ny': 0.370714},
                 {'t': 27.9599,
                  'action': 'pointer_down',
                  'x': 746,
                  'y': 128,
                  'nx': 0.388744,
                  'ny': 0.118628},
                 {'t': 32.3771,
                  'action': 'ocr_assert',
                  'region': 'final_personal_checking',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 35.7037,
                  'action': 'ocr_assert',
                  'region': 'remaining_liquid_balance',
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
    wait(2.6239)
    vnc.mouse_move(754, 580)
    vnc.mouse_down(754, 580, 1)
    wait(0.0253)
    vnc.mouse_up(754, 580, 1)
    wait(1.1003)
    vnc.mouse_move(1550, 400)
    vnc.mouse_down(1550, 400, 1)
    wait(0.0253)
    vnc.mouse_up(1550, 400, 1)
    wait(1.1005)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0xff57)
    vnc.key_up(0xffe3)
    wait(1.1758)
    vnc.mouse_move(1600, 900)
    wait(4.2278)
    # [OCR ASSERT] region=replacement_contract min_conf=0.90 retries=3
    vnc.assert_ocr_text('replacement_contract', expected='RPA Term deposit', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(4.2182)
    # [OCR ASSERT] region=replacement_principal min_conf=0.90 retries=3
    vnc.assert_ocr_text('replacement_principal', expected='KRW 1,000,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(4.4337)
    # [OCR ASSERT] region=replacement_maturity min_conf=0.90 retries=3
    vnc.assert_ocr_text('replacement_maturity', expected='2027-11-30', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(4.2294)
    # [OCR ASSERT] region=replacement_active min_conf=0.90 retries=3
    vnc.assert_ocr_text('replacement_active', expected='Active', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(1.3493)
    vnc.mouse_move(1550, 400)
    vnc.mouse_down(1550, 400, 1)
    wait(0.0252)
    vnc.mouse_up(1550, 400, 1)
    wait(1.1006)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0xff50)
    vnc.key_up(0xffe3)
    wait(0.6759)
    vnc.mouse_move(1600, 900)
    wait(1.6487)
    vnc.mouse_move(746, 128)
    vnc.mouse_down(746, 128, 1)
    wait(0.0253)
    vnc.mouse_up(746, 128, 1)
    wait(1.1004)
    vnc.mouse_move(1600, 900)
    wait(3.2915)
    # [OCR ASSERT] region=final_personal_checking min_conf=0.90 retries=3
    vnc.assert_ocr_text('final_personal_checking', expected='210-100-000121', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(3.3266)
    # [OCR ASSERT] region=remaining_liquid_balance min_conf=0.90 retries=3
    vnc.assert_ocr_text('remaining_liquid_balance', expected='KRW 3,250,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
