# 2026-11-30-01-23-30.py - gui_recorder.py 생성 (이벤트 82개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: Deposit strategy | Prepare lower-rate source deposit
# Description: Explicit scenario setup: prepare one KRW1,000,000 12-month 2.9% real-time deposit owned by Gildong Hong. Do not submit twice.
# Target App: Gildong Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge maximized with stable toolbar.
"Explicit scenario setup: prepare one KRW1,000,000 12-month 2.9% real-time deposit owned by Gildong Hong. Do not submit twice."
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
              'bbox': [724, 536, 274, 172],
              'norm_bbox': [0.37728, 0.496756, 0.142708, 0.159259],
              'resolution': [1920, 1080]}}

OCR_REGIONS = {'source_contract_rate': {'name': 'source_contract_rate',
                          'bbox': [960, 633, 146, 57],
                          'norm_bbox': [0.500261, 0.586654, 0.076042, 0.052778],
                          'resolution': [1920, 1080],
                          'min_confidence': 0.9,
                          'retries': 3,
                          'languages': ['en'],
                          'device': 'auto',
                          'masked': False,
                          'var_name': '',
                          'expected_text': '2.9%'},
 'source_payout_account': {'name': 'source_payout_account',
                           'bbox': [971, 503, 141, 45],
                           'norm_bbox': [0.505993, 0.466172, 0.073438, 0.041667],
                           'resolution': [1920, 1080],
                           'min_confidence': 0.9,
                           'retries': 3,
                           'languages': ['en'],
                           'device': 'auto',
                           'masked': False,
                           'var_name': '',
                           'expected_text': '520-100-000121'},
 'source_principal': {'name': 'source_principal',
                      'bbox': [971, 459, 134, 46],
                      'norm_bbox': [0.505993, 0.425394, 0.069792, 0.042593],
                      'resolution': [1920, 1080],
                      'min_confidence': 0.9,
                      'retries': 3,
                      'languages': ['en'],
                      'device': 'auto',
                      'masked': False,
                      'var_name': '',
                      'expected_text': 'KRW 1,000,000'},
 'source_real_time': {'name': 'source_real_time',
                      'bbox': [970, 590, 98, 44],
                      'norm_bbox': [0.505472, 0.546803, 0.051042, 0.040741],
                      'resolution': [1920, 1080],
                      'min_confidence': 0.9,
                      'retries': 3,
                      'languages': ['en'],
                      'device': 'auto',
                      'masked': False,
                      'var_name': '',
                      'expected_text': 'Real time'},
 'source_maturity_interest': {'name': 'source_maturity_interest',
                              'bbox': [970, 633, 117, 45],
                              'norm_bbox': [0.505472, 0.586654, 0.060937, 0.041667],
                              'resolution': [1920, 1080],
                              'min_confidence': 0.9,
                              'retries': 3,
                              'languages': ['en'],
                              'device': 'auto',
                              'masked': False,
                              'var_name': '',
                              'expected_text': 'KRW 29,000'},
 'source_deposit_opened': {'name': 'source_deposit_opened',
                           'bbox': [692, 475, 148, 44],
                           'norm_bbox': [0.360604, 0.440222, 0.077083, 0.040741],
                           'resolution': [1920, 1080],
                           'min_confidence': 0.9,
                           'retries': 3,
                           'languages': ['en'],
                           'device': 'auto',
                           'masked': False,
                           'var_name': '',
                           'expected_text': 'Deposit opened'},
 'source_deposit_id': {'name': 'source_deposit_id',
                       'bbox': [639, 614, 130, 33],
                       'norm_bbox': [0.332986, 0.569045, 0.067708, 0.030556],
                       'resolution': [1920, 1080],
                       'min_confidence': 0.9,
                       'retries': 3,
                       'languages': ['en'],
                       'device': 'auto',
                       'masked': False,
                       'var_name': '',
                       'expected_text': 'b3a69fef-20613a2a'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-23-30.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'Deposit strategy | Prepare lower-rate source deposit',
              'description': 'Explicit scenario setup: prepare one KRW1,000,000 12-month 2.9% '
                             'real-time deposit owned by Gildong Hong. Do not submit twice.',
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
                        'bbox': [724, 536, 274, 172],
                        'norm_bbox': [0.37728, 0.496756, 0.142708, 0.159259],
                        'resolution': [1920, 1080]}],
 'ocr_regions': [{'name': 'source_contract_rate',
                  'bbox': [960, 633, 146, 57],
                  'norm_bbox': [0.500261, 0.586654, 0.076042, 0.052778],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '2.9%'},
                 {'name': 'source_payout_account',
                  'bbox': [971, 503, 141, 45],
                  'norm_bbox': [0.505993, 0.466172, 0.073438, 0.041667],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '520-100-000121'},
                 {'name': 'source_principal',
                  'bbox': [971, 459, 134, 46],
                  'norm_bbox': [0.505993, 0.425394, 0.069792, 0.042593],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KRW 1,000,000'},
                 {'name': 'source_real_time',
                  'bbox': [970, 590, 98, 44],
                  'norm_bbox': [0.505472, 0.546803, 0.051042, 0.040741],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Real time'},
                 {'name': 'source_maturity_interest',
                  'bbox': [970, 633, 117, 45],
                  'norm_bbox': [0.505472, 0.586654, 0.060937, 0.041667],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KRW 29,000'},
                 {'name': 'source_deposit_opened',
                  'bbox': [692, 475, 148, 44],
                  'norm_bbox': [0.360604, 0.440222, 0.077083, 0.040741],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Deposit opened'},
                 {'name': 'source_deposit_id',
                  'bbox': [639, 614, 130, 33],
                  'norm_bbox': [0.332986, 0.569045, 0.067708, 0.030556],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'b3a69fef-20613a2a'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 1.9808,
                  'action': 'pointer_down',
                  'x': 1372,
                  'y': 256,
                  'nx': 0.714956,
                  'ny': 0.237257},
                 {'t': 3.1064,
                  'action': 'pointer_down',
                  'x': 1550,
                  'y': 400,
                  'nx': 0.807712,
                  'ny': 0.370714},
                 {'t': 17.4131,
                  'action': 'ocr_assert',
                  'region': 'source_contract_rate',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 21.8028,
                  'action': 'pointer_down',
                  'x': 1045,
                  'y': 760,
                  'nx': 0.544554,
                  'ny': 0.704356},
                 {'t': 27.1912,
                  'action': 'pointer_down',
                  'x': 807,
                  'y': 646,
                  'nx': 0.420532,
                  'ny': 0.598703},
                 {'t': 32.8629,
                  'action': 'pointer_down',
                  'x': 847,
                  'y': 722,
                  'nx': 0.441376,
                  'ny': 0.669138},
                 {'t': 39.9039,
                  'action': 'ocr_assert',
                  'region': 'source_payout_account',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 46.605,
                  'action': 'ocr_assert',
                  'region': 'source_principal',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 53.3323,
                  'action': 'ocr_assert',
                  'region': 'source_real_time',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 59.8272,
                  'action': 'ocr_assert',
                  'region': 'source_maturity_interest',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 84.0428,
                  'action': 'pointer_down',
                  'x': 762,
                  'y': 714,
                  'nx': 0.397082,
                  'ny': 0.661724},
                 {'t': 93.7004,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 646,
                  'nx': 0.501303,
                  'ny': 0.598703,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.8718, 0.6433]},
                 {'t': 93.8778,
                  'action': 'pointer_down',
                  'x': 963,
                  'y': 554,
                  'nx': 0.501824,
                  'ny': 0.513438,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.8755, 0.1053]},
                 {'t': 94.0538,
                  'action': 'pointer_down',
                  'x': 963,
                  'y': 554,
                  'nx': 0.501824,
                  'ny': 0.513438,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.8755, 0.1053]},
                 {'t': 94.2308,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 600,
                  'nx': 0.501303,
                  'ny': 0.55607,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.8718, 0.3743]},
                 {'t': 94.4067,
                  'action': 'pointer_down',
                  'x': 962,
                  'y': 600,
                  'nx': 0.501303,
                  'ny': 0.55607,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.8718, 0.3743]},
                 {'t': 94.5828,
                  'action': 'pointer_down',
                  'x': 760,
                  'y': 645,
                  'nx': 0.39604,
                  'ny': 0.597776,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.1319, 0.6374]},
                 {'t': 93.7002,
                  'action': 'credential_input',
                  'cred_type': 'otp',
                  'var': 'DEMO_OTP',
                  'used_vkbd': True},
                 {'t': 94.7592,
                  'action': 'pointer_down',
                  'x': 794,
                  'y': 746,
                  'nx': 0.413757,
                  'ny': 0.691381},
                 {'t': 102.9204,
                  'action': 'ocr_assert',
                  'region': 'source_deposit_opened',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 124.5278,
                  'action': 'pointer_down',
                  'x': 754,
                  'y': 594,
                  'nx': 0.392913,
                  'ny': 0.55051,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.1099, 0.3392]},
                 {'t': 125.6536,
                  'action': 'pointer_down',
                  'x': 1550,
                  'y': 400,
                  'nx': 0.807712,
                  'ny': 0.370714},
                 {'t': 130.1472,
                  'action': 'pointer_down',
                  'x': 1157,
                  'y': 208,
                  'nx': 0.602918,
                  'ny': 0.192771},
                 {'t': 153.54,
                  'action': 'ocr_assert',
                  'region': 'source_deposit_id',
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
    wait(1.9808)
    vnc.mouse_move(1372, 256)
    vnc.mouse_down(1372, 256, 1)
    wait(0.0253)
    vnc.mouse_up(1372, 256, 1)
    wait(1.1003)
    vnc.mouse_move(1550, 400)
    vnc.mouse_down(1550, 400, 1)
    wait(0.0255)
    vnc.mouse_up(1550, 400, 1)
    wait(1.1006)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0xff57)
    vnc.key_up(0xffe3)
    wait(1.1757)
    vnc.mouse_move(1600, 900)
    wait(12.0049)
    # [OCR ASSERT] region=source_contract_rate min_conf=0.90 retries=3
    vnc.assert_ocr_text('source_contract_rate', expected='2.9%', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(4.3897)
    vnc.mouse_move(1045, 760)
    vnc.mouse_down(1045, 760, 1)
    wait(0.0254)
    vnc.mouse_up(1045, 760, 1)
    wait(1.1005)
    vnc.mouse_move(1600, 900)
    wait(4.2625)
    vnc.mouse_move(807, 646)
    vnc.mouse_down(807, 646, 1)
    wait(0.0254)
    vnc.mouse_up(807, 646, 1)
    wait(0.2006)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x61)
    vnc.key_up(0xffe3)
    wait(0.1759)
    vnc.type_text('1000000')
    wait(0.032)
    vnc.mouse_move(1600, 900)
    wait(5.0512)
    vnc.mouse_move(847, 722)
    vnc.mouse_down(847, 722, 1)
    wait(0.0253)
    vnc.mouse_up(847, 722, 1)
    wait(1.1005)
    vnc.mouse_move(1600, 900)
    wait(5.9152)
    # [OCR ASSERT] region=source_payout_account min_conf=0.90 retries=3
    vnc.assert_ocr_text('source_payout_account', expected='520-100-000121', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(6.7011)
    # [OCR ASSERT] region=source_principal min_conf=0.90 retries=3
    vnc.assert_ocr_text('source_principal', expected='KRW 1,000,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(6.7273)
    # [OCR ASSERT] region=source_real_time min_conf=0.90 retries=3
    vnc.assert_ocr_text('source_real_time', expected='Real time', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(6.4949)
    # [OCR ASSERT] region=source_maturity_interest min_conf=0.90 retries=3
    vnc.assert_ocr_text('source_maturity_interest', expected='KRW 29,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(24.2156)
    vnc.mouse_move(762, 714)
    vnc.mouse_down(762, 714, 1)
    wait(0.0253)
    vnc.mouse_up(762, 714, 1)
    wait(2.1012)
    vnc.mouse_move(1600, 900)
    # [가상키보드: demo_otp rel=(0.8718, 0.6433)] (수동 입력 대기)
    wait(7.5311)
    vnc.wait_for_virtual_keyboard_input('demo_otp', var_name='DEMO_OTP', cred_type='otp', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_otp rel=(0.8755, 0.1053)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.8755, 0.1053)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.8718, 0.3743)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.8718, 0.3743)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.1319, 0.6374)] (수동 입력 대기)
    # [CREDENTIAL] type=otp var=DEMO_OTP (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_OTP'] 와 매핑)
    wait(0.0005)
    vnc.mouse_move(794, 746)
    vnc.mouse_down(794, 746, 1)
    wait(0.0256)
    vnc.mouse_up(794, 746, 1)
    wait(2.1007)
    vnc.mouse_move(1600, 900)
    wait(6.0349)
    # [OCR ASSERT] region=source_deposit_opened min_conf=0.90 retries=3
    vnc.assert_ocr_text('source_deposit_opened', expected='Deposit opened', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    # [가상키보드: demo_otp rel=(0.1099, 0.3392)] (수동 입력 대기)
    wait(21.6074)
    vnc.wait_for_virtual_keyboard_input('demo_otp', regions=VIRTUAL_KEYBOARDS, vars=vars)
    wait(1.1258)
    vnc.mouse_move(1550, 400)
    vnc.mouse_down(1550, 400, 1)
    wait(0.0255)
    vnc.mouse_up(1550, 400, 1)
    wait(1.1008)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0xff50)
    vnc.key_up(0xffe3)
    wait(1.1763)
    vnc.mouse_move(1600, 900)
    wait(2.191)
    vnc.mouse_move(1157, 208)
    vnc.mouse_down(1157, 208, 1)
    wait(0.0254)
    vnc.mouse_up(1157, 208, 1)
    wait(18.7878)
    vnc.mouse_move(1600, 900)
    wait(4.5796)
    # [OCR ASSERT] region=source_deposit_id min_conf=0.90 retries=3
    vnc.assert_ocr_text('source_deposit_id', expected='b3a69fef-20613a2a', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
