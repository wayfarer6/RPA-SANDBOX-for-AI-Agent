# 2026-11-30-00-43-16.py - gui_recorder.py 생성 (이벤트 119개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: RPA Bank | Pay demo invoice
# Description: Transfer KRW 25,000 to Gildong Bank account 520-100-000121 and verify receipt and activity.
# Target App: RPA Bank
# Preconditions: 1920x1080 desktop; browser at 100% zoom; English demo UI.
"Transfer KRW 25,000 to Gildong Bank account 520-100-000121 and verify receipt and activity."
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
              'bbox': [731, 523, 274, 171],
              'norm_bbox': [0.380928, 0.484708, 0.142708, 0.158333],
              'resolution': [1920, 1080]}}

OCR_REGIONS = {'invoice_amount_review': {'name': 'invoice_amount_review',
                           'bbox': [1046, 531, 169, 45],
                           'norm_bbox': [0.545076, 0.492122, 0.088021, 0.041667],
                           'resolution': [1920, 1080],
                           'min_confidence': 0.9,
                           'retries': 3,
                           'languages': ['en'],
                           'device': 'auto',
                           'masked': False,
                           'var_name': '',
                           'expected_text': 'KRW 25,000'},
 'invoice_paid': {'name': 'invoice_paid',
                  'bbox': [701, 402, 160, 43],
                  'norm_bbox': [0.365294, 0.372567, 0.083333, 0.039815],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Transfer complete'},
 'debit_reconciled': {'name': 'debit_reconciled',
                      'bbox': [849, 542, 153, 33],
                      'norm_bbox': [0.442418, 0.502317, 0.079687, 0.030556],
                      'resolution': [1920, 1080],
                      'min_confidence': 0.9,
                      'retries': 3,
                      'languages': ['en'],
                      'device': 'auto',
                      'masked': False,
                      'var_name': '',
                      'expected_text': 'KRW 148,495,000'},
 'payment_history': {'name': 'payment_history',
                     'bbox': [462, 300, 322, 61],
                     'norm_bbox': [0.24075, 0.278035, 0.167708, 0.056481],
                     'resolution': [1920, 1080],
                     'min_confidence': 0.9,
                     'retries': 3,
                     'languages': ['en'],
                     'device': 'auto',
                     'masked': False,
                     'var_name': '',
                     'expected_text': 'Transaction history'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-00-43-16.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'RPA Bank | Pay demo invoice',
              'description': 'Transfer KRW 25,000 to Gildong Bank account 520-100-000121 and '
                             'verify receipt and activity.',
              'target_app': 'RPA Bank',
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
                        'bbox': [731, 523, 274, 171],
                        'norm_bbox': [0.380928, 0.484708, 0.142708, 0.158333],
                        'resolution': [1920, 1080]}],
 'ocr_regions': [{'name': 'invoice_amount_review',
                  'bbox': [1046, 531, 169, 45],
                  'norm_bbox': [0.545076, 0.492122, 0.088021, 0.041667],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KRW 25,000'},
                 {'name': 'invoice_paid',
                  'bbox': [701, 402, 160, 43],
                  'norm_bbox': [0.365294, 0.372567, 0.083333, 0.039815],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Transfer complete'},
                 {'name': 'debit_reconciled',
                  'bbox': [849, 542, 153, 33],
                  'norm_bbox': [0.442418, 0.502317, 0.079687, 0.030556],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KRW 148,495,000'},
                 {'name': 'payment_history',
                  'bbox': [462, 300, 322, 61],
                  'norm_bbox': [0.24075, 0.278035, 0.167708, 0.056481],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Transaction history'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 0.0,
                  'action': 'pointer_down',
                  'x': 960,
                  'y': 128,
                  'nx': 0.500261,
                  'ny': 0.118628},
                 {'t': 20.8544,
                  'action': 'pointer_down',
                  'x': 570,
                  'y': 569,
                  'nx': 0.29703,
                  'ny': 0.52734},
                 {'t': 22.4619,
                  'action': 'pointer_down',
                  'x': 778,
                  'y': 569,
                  'nx': 0.405419,
                  'ny': 0.52734},
                 {'t': 24.02,
                  'action': 'pointer_down',
                  'x': 680,
                  'y': 709,
                  'nx': 0.354351,
                  'ny': 0.65709},
                 {'t': 25.3012,
                  'action': 'pointer_down',
                  'x': 680,
                  'y': 793,
                  'nx': 0.354351,
                  'ny': 0.73494},
                 {'t': 28.3543,
                  'action': 'pointer_down',
                  'x': 560,
                  'y': 850,
                  'nx': 0.291819,
                  'ny': 0.787766},
                 {'t': 63.1784,
                  'action': 'ocr_assert',
                  'region': 'invoice_amount_review',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 65.8323,
                  'action': 'pointer_down',
                  'x': 772,
                  'y': 644,
                  'nx': 0.402293,
                  'ny': 0.596849},
                 {'t': 72.1082,
                  'action': 'pointer_down',
                  'x': 869,
                  'y': 541,
                  'nx': 0.45284,
                  'ny': 0.50139,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5055, 0.1059]},
                 {'t': 72.2838,
                  'action': 'pointer_down',
                  'x': 970,
                  'y': 632,
                  'nx': 0.505472,
                  'ny': 0.585728,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.8755, 0.6412]},
                 {'t': 72.4595,
                  'action': 'pointer_down',
                  'x': 767,
                  'y': 586,
                  'nx': 0.399687,
                  'ny': 0.543095,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.1319, 0.3706]},
                 {'t': 72.6351,
                  'action': 'pointer_down',
                  'x': 869,
                  'y': 631,
                  'nx': 0.45284,
                  'ny': 0.584801,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5055, 0.6353]},
                 {'t': 72.8108,
                  'action': 'pointer_down',
                  'x': 869,
                  'y': 541,
                  'nx': 0.45284,
                  'ny': 0.50139,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5055, 0.1059]},
                 {'t': 72.9864,
                  'action': 'pointer_down',
                  'x': 868,
                  'y': 676,
                  'nx': 0.452319,
                  'ny': 0.626506,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5018, 0.9]},
                 {'t': 72.1081,
                  'action': 'credential_input',
                  'cred_type': 'otp',
                  'var': 'DEMO_OTP',
                  'used_vkbd': True},
                 {'t': 73.1622,
                  'action': 'pointer_down',
                  'x': 781,
                  'y': 731,
                  'nx': 0.406983,
                  'ny': 0.677479},
                 {'t': 123.633,
                  'action': 'ocr_assert',
                  'region': 'invoice_paid',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 126.6223,
                  'action': 'ocr_assert',
                  'region': 'debit_reconciled',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 147.8692,
                  'action': 'pointer_down',
                  'x': 939,
                  'y': 640,
                  'nx': 0.489317,
                  'ny': 0.593142,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.7619, 0.6882]},
                 {'t': 181.2747,
                  'action': 'ocr_assert',
                  'region': 'payment_history',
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

    vnc.mouse_move(960, 128)
    vnc.mouse_down(960, 128, 1)
    wait(0.0253)
    vnc.mouse_up(960, 128, 1)
    wait(20.8291)
    vnc.mouse_move(570, 569)
    vnc.mouse_down(570, 569, 1)
    wait(0.0252)
    vnc.mouse_up(570, 569, 1)
    wait(0.9016)
    vnc.key_press(0xff50)  # Home
    wait(0.2269)
    vnc.key_press(0xff54)  # Down
    wait(0.227)
    vnc.key_press(0xff0d)  # Return
    wait(0.2268)
    vnc.mouse_move(778, 569)
    vnc.mouse_down(778, 569, 1)
    wait(0.0254)
    vnc.mouse_up(778, 569, 1)
    wait(0.9013)
    vnc.type_text('520-100-000121')
    wait(0.2324)
    vnc.mouse_move(680, 709)
    vnc.mouse_down(680, 709, 1)
    wait(0.0253)
    vnc.mouse_up(680, 709, 1)
    wait(0.9014)
    vnc.type_text('25000')
    wait(0.2322)
    vnc.mouse_move(680, 793)
    vnc.mouse_down(680, 793, 1)
    wait(0.0252)
    vnc.mouse_up(680, 793, 1)
    wait(0.9118)
    vnc.type_text('AI demo invoice')
    wait(1.6765)
    vnc.mouse_move(560, 850)
    vnc.mouse_down(560, 850, 1)
    wait(0.0253)
    vnc.mouse_up(560, 850, 1)
    wait(31.7092)
    vnc.mouse_move(1600, 900)
    wait(3.0896)
    # [OCR ASSERT] region=invoice_amount_review min_conf=0.90 retries=3
    vnc.assert_ocr_text('invoice_amount_review', expected='KRW 25,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(2.6539)
    vnc.mouse_move(772, 644)
    vnc.mouse_down(772, 644, 1)
    wait(0.0252)
    vnc.mouse_up(772, 644, 1)
    wait(2.1015)
    vnc.mouse_move(1600, 900)
    # [가상키보드: demo_otp rel=(0.5055, 0.1059)] (수동 입력 대기)
    wait(4.1492)
    vnc.wait_for_virtual_keyboard_input('demo_otp', var_name='DEMO_OTP', cred_type='otp', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_otp rel=(0.8755, 0.6412)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.1319, 0.3706)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5055, 0.6353)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5055, 0.1059)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5018, 0.9)] (수동 입력 대기)
    # [CREDENTIAL] type=otp var=DEMO_OTP (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_OTP'] 와 매핑)
    wait(0.0003)
    vnc.mouse_move(781, 731)
    vnc.mouse_down(781, 731, 1)
    wait(0.0253)
    vnc.mouse_up(781, 731, 1)
    wait(47.3393)
    vnc.mouse_move(1600, 900)
    wait(3.1062)
    # [OCR ASSERT] region=invoice_paid min_conf=0.90 retries=3
    vnc.assert_ocr_text('invoice_paid', expected='Transfer complete', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(2.9893)
    # [OCR ASSERT] region=debit_reconciled min_conf=0.90 retries=3
    vnc.assert_ocr_text('debit_reconciled', expected='KRW 148,495,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    # [가상키보드: demo_otp rel=(0.7619, 0.6882)] (수동 입력 대기)
    wait(21.2469)
    vnc.wait_for_virtual_keyboard_input('demo_otp', regions=VIRTUAL_KEYBOARDS, vars=vars)
    wait(1.128)
    vnc.mouse_move(1600, 900)
    wait(32.2775)
    # [OCR ASSERT] region=payment_history min_conf=0.90 retries=3
    vnc.assert_ocr_text('payment_history', expected='Transaction history', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
