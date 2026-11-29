# 2026-11-30-01-32-03.py - gui_recorder.py 생성 (이벤트 74개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=0.8, vars={...})
# Title: RPA strategy | Open verified higher-rate deposit
# Description: Verify and open one KRW1,000,000 12-month 3.2% real-time deposit for Gildong Hong; confirm the successful receipt. Financial execution evidence; do not repeat against the completed state.
# Target App: RPA Bank
# Preconditions: 1920x1080 desktop; 100% scaling and browser zoom; English demo UI; Edge F11 fullscreen.
"Verify and open one KRW1,000,000 12-month 3.2% real-time deposit for Gildong Hong; confirm the successful receipt. Financial execution evidence; do not repeat against the completed state."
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
              'bbox': [724, 523, 273, 170],
              'norm_bbox': [0.37728, 0.484708, 0.142187, 0.157407],
              'resolution': [1920, 1080]}}

OCR_REGIONS = {'destination_rate': {'name': 'destination_rate',
                      'bbox': [961, 685, 144, 57],
                      'norm_bbox': [0.500782, 0.634847, 0.075, 0.052778],
                      'resolution': [1920, 1080],
                      'min_confidence': 0.9,
                      'retries': 3,
                      'languages': ['en'],
                      'device': 'auto',
                      'masked': False,
                      'var_name': '',
                      'expected_text': '3.2%'},
 'destination_term': {'name': 'destination_term',
                      'bbox': [964, 720, 282, 44],
                      'norm_bbox': [0.502345, 0.667285, 0.146875, 0.040741],
                      'resolution': [1920, 1080],
                      'min_confidence': 0.9,
                      'retries': 3,
                      'languages': ['en'],
                      'device': 'auto',
                      'masked': False,
                      'var_name': '',
                      'expected_text': '12 months'},
 'destination_minimum': {'name': 'destination_minimum',
                         'bbox': [964, 720, 282, 44],
                         'norm_bbox': [0.502345, 0.667285, 0.146875, 0.040741],
                         'resolution': [1920, 1080],
                         'min_confidence': 0.9,
                         'retries': 3,
                         'languages': ['en'],
                         'device': 'auto',
                         'masked': False,
                         'var_name': '',
                         'expected_text': '500,000'},
 'deposit_payout_account': {'name': 'deposit_payout_account',
                            'bbox': [995, 492, 135, 39],
                            'norm_bbox': [0.518499, 0.455978, 0.070312, 0.036111],
                            'resolution': [1920, 1080],
                            'min_confidence': 0.9,
                            'retries': 3,
                            'languages': ['en'],
                            'device': 'auto',
                            'masked': False,
                            'var_name': '',
                            'expected_text': '210-100-000121'},
 'deposit_principal': {'name': 'deposit_principal',
                       'bbox': [994, 447, 131, 43],
                       'norm_bbox': [0.517978, 0.414272, 0.068229, 0.039815],
                       'resolution': [1920, 1080],
                       'min_confidence': 0.9,
                       'retries': 3,
                       'languages': ['en'],
                       'device': 'auto',
                       'masked': False,
                       'var_name': '',
                       'expected_text': 'KRW 1,000,000'},
 'real_time_clock': {'name': 'real_time_clock',
                     'bbox': [993, 577, 98, 44],
                     'norm_bbox': [0.517457, 0.534754, 0.051042, 0.040741],
                     'resolution': [1920, 1080],
                     'min_confidence': 0.9,
                     'retries': 3,
                     'languages': ['en'],
                     'device': 'auto',
                     'masked': False,
                     'var_name': '',
                     'expected_text': 'Real time'},
 'deposit_maturity': {'name': 'deposit_maturity',
                      'bbox': [994, 534, 110, 43],
                      'norm_bbox': [0.517978, 0.494903, 0.057292, 0.039815],
                      'resolution': [1920, 1080],
                      'min_confidence': 0.9,
                      'retries': 3,
                      'languages': ['en'],
                      'device': 'auto',
                      'masked': False,
                      'var_name': '',
                      'expected_text': '2027-11-30'},
 'maturity_interest': {'name': 'maturity_interest',
                       'bbox': [995, 622, 111, 39],
                       'norm_bbox': [0.518499, 0.57646, 0.057813, 0.036111],
                       'resolution': [1920, 1080],
                       'min_confidence': 0.9,
                       'retries': 3,
                       'languages': ['en'],
                       'device': 'auto',
                       'masked': False,
                       'var_name': '',
                       'expected_text': 'KRW 32,000'},
 'deposit_opened': {'name': 'deposit_opened',
                    'bbox': [692, 463, 147, 42],
                    'norm_bbox': [0.360604, 0.429101, 0.076563, 0.038889],
                    'resolution': [1920, 1080],
                    'min_confidence': 0.9,
                    'retries': 3,
                    'languages': ['en'],
                    'device': 'auto',
                    'masked': False,
                    'var_name': '',
                    'expected_text': 'Deposit opened'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-30-01-32-03.py',
 'entrypoint': 'replay(speed=0.8, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'RPA strategy | Open verified higher-rate deposit',
              'description': 'Prepare a KRW1,000,000 12-month 3.2% real-time deposit for Gildong '
                             'Hong; verify terms without submitting.',
              'target_app': 'RPA Bank',
              'tags': [],
              'preconditions': ['1920x1080 desktop; 100% scaling and browser zoom; English demo '
                                'UI; Edge F11 fullscreen.'],
              'title_source': 'user'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'DEMO_OTP',
                  'type': 'otp',
                  'label': 'Public synthetic code on demo screen',
                  'env': 'RPA_VAR_DEMO_OTP',
                  'used_vkbd': True}],
 'virtual_keyboards': [{'name': 'demo_otp',
                        'bbox': [724, 523, 273, 170],
                        'norm_bbox': [0.37728, 0.484708, 0.142187, 0.157407],
                        'resolution': [1920, 1080]}],
 'ocr_regions': [{'name': 'destination_rate',
                  'bbox': [961, 685, 144, 57],
                  'norm_bbox': [0.500782, 0.634847, 0.075, 0.052778],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '3.2%'},
                 {'name': 'destination_term',
                  'bbox': [964, 720, 282, 44],
                  'norm_bbox': [0.502345, 0.667285, 0.146875, 0.040741],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '12 months'},
                 {'name': 'destination_minimum',
                  'bbox': [964, 720, 282, 44],
                  'norm_bbox': [0.502345, 0.667285, 0.146875, 0.040741],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '500,000'},
                 {'name': 'deposit_payout_account',
                  'bbox': [995, 492, 135, 39],
                  'norm_bbox': [0.518499, 0.455978, 0.070312, 0.036111],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '210-100-000121'},
                 {'name': 'deposit_principal',
                  'bbox': [994, 447, 131, 43],
                  'norm_bbox': [0.517978, 0.414272, 0.068229, 0.039815],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KRW 1,000,000'},
                 {'name': 'real_time_clock',
                  'bbox': [993, 577, 98, 44],
                  'norm_bbox': [0.517457, 0.534754, 0.051042, 0.040741],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Real time'},
                 {'name': 'deposit_maturity',
                  'bbox': [994, 534, 110, 43],
                  'norm_bbox': [0.517978, 0.494903, 0.057292, 0.039815],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '2027-11-30'},
                 {'name': 'maturity_interest',
                  'bbox': [995, 622, 111, 39],
                  'norm_bbox': [0.518499, 0.57646, 0.057813, 0.036111],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'KRW 32,000'},
                 {'name': 'deposit_opened',
                  'bbox': [692, 463, 147, 42],
                  'norm_bbox': [0.360604, 0.429101, 0.076563, 0.038889],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': 'Deposit opened'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 1.7385,
                  'action': 'pointer_down',
                  'x': 1372,
                  'y': 175,
                  'nx': 0.714956,
                  'ny': 0.162187},
                 {'t': 2.8641,
                  'action': 'pointer_down',
                  'x': 1550,
                  'y': 400,
                  'nx': 0.807712,
                  'ny': 0.370714},
                 {'t': 13.4119,
                  'action': 'ocr_assert',
                  'region': 'destination_rate',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 18.0943,
                  'action': 'ocr_assert',
                  'region': 'destination_term',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 22.6873,
                  'action': 'ocr_assert',
                  'region': 'destination_minimum',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 26.1197,
                  'action': 'pointer_down',
                  'x': 1046,
                  'y': 812,
                  'nx': 0.545076,
                  'ny': 0.752549},
                 {'t': 30.8281,
                  'action': 'pointer_down',
                  'x': 807,
                  'y': 632,
                  'nx': 0.420532,
                  'ny': 0.585728},
                 {'t': 35.8266,
                  'action': 'pointer_down',
                  'x': 846,
                  'y': 707,
                  'nx': 0.440855,
                  'ny': 0.655236},
                 {'t': 43.2514,
                  'action': 'ocr_assert',
                  'region': 'deposit_payout_account',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 50.1109,
                  'action': 'ocr_assert',
                  'region': 'deposit_principal',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 56.9223,
                  'action': 'ocr_assert',
                  'region': 'real_time_clock',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 63.5916,
                  'action': 'ocr_assert',
                  'region': 'deposit_maturity',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 70.1707,
                  'action': 'ocr_assert',
                  'region': 'maturity_interest',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'},
                 {'t': 98.083,
                  'action': 'pointer_down',
                  'x': 762,
                  'y': 700,
                  'nx': 0.397082,
                  'ny': 0.648749},
                 {'t': 105.215,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 587,
                  'nx': 0.449192,
                  'ny': 0.544022,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5074, 0.3787]},
                 {'t': 105.3908,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 676,
                  'nx': 0.449192,
                  'ny': 0.626506,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5074, 0.9053]},
                 {'t': 105.5665,
                  'action': 'pointer_down',
                  'x': 862,
                  'y': 676,
                  'nx': 0.449192,
                  'ny': 0.626506,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5074, 0.9053]},
                 {'t': 105.7422,
                  'action': 'pointer_down',
                  'x': 760,
                  'y': 542,
                  'nx': 0.39604,
                  'ny': 0.502317,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.1324, 0.1124]},
                 {'t': 105.9179,
                  'action': 'pointer_down',
                  'x': 861,
                  'y': 541,
                  'nx': 0.448671,
                  'ny': 0.50139,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5037, 0.1065]},
                 {'t': 106.0935,
                  'action': 'pointer_down',
                  'x': 861,
                  'y': 541,
                  'nx': 0.448671,
                  'ny': 0.50139,
                  'vkbd': 'demo_otp',
                  'vkbd_rel': [0.5037, 0.1065]},
                 {'t': 105.2149,
                  'action': 'credential_input',
                  'cred_type': 'otp',
                  'var': 'DEMO_OTP',
                  'used_vkbd': True},
                 {'t': 106.2693,
                  'action': 'pointer_down',
                  'x': 794,
                  'y': 732,
                  'nx': 0.413757,
                  'ny': 0.678406},
                 {'t': 112.7741,
                  'action': 'ocr_assert',
                  'region': 'deposit_opened',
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
    wait(1.7385)
    vnc.mouse_move(1372, 175)
    vnc.mouse_down(1372, 175, 1)
    wait(0.0253)
    vnc.mouse_up(1372, 175, 1)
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
    wait(1.1757)
    vnc.mouse_move(1600, 900)
    wait(8.2463)
    # [OCR ASSERT] region=destination_rate min_conf=0.90 retries=3
    vnc.assert_ocr_text('destination_rate', expected='3.2%', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(4.6824)
    # [OCR ASSERT] region=destination_term min_conf=0.90 retries=3
    vnc.assert_ocr_text('destination_term', expected='12 months', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(4.593)
    # [OCR ASSERT] region=destination_minimum min_conf=0.90 retries=3
    vnc.assert_ocr_text('destination_minimum', expected='500,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(3.4324)
    vnc.mouse_move(1046, 812)
    vnc.mouse_down(1046, 812, 1)
    wait(0.0253)
    vnc.mouse_up(1046, 812, 1)
    wait(1.1004)
    vnc.mouse_move(1600, 900)
    wait(3.5827)
    vnc.mouse_move(807, 632)
    vnc.mouse_down(807, 632, 1)
    wait(0.0253)
    vnc.mouse_up(807, 632, 1)
    wait(0.2005)
    # 수정키 조합
    vnc.key_down(0xffe3)
    vnc.key_press(0x61)
    vnc.key_up(0xffe3)
    wait(0.1758)
    vnc.type_text('1000000')
    wait(0.0307)
    vnc.mouse_move(1600, 900)
    wait(4.381)
    vnc.mouse_move(846, 707)
    vnc.mouse_down(846, 707, 1)
    wait(0.0252)
    vnc.mouse_up(846, 707, 1)
    wait(1.1003)
    vnc.mouse_move(1600, 900)
    wait(6.2993)
    # [OCR ASSERT] region=deposit_payout_account min_conf=0.90 retries=3
    vnc.assert_ocr_text('deposit_payout_account', expected='210-100-000121', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(6.8595)
    # [OCR ASSERT] region=deposit_principal min_conf=0.90 retries=3
    vnc.assert_ocr_text('deposit_principal', expected='KRW 1,000,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(6.8114)
    # [OCR ASSERT] region=real_time_clock min_conf=0.90 retries=3
    vnc.assert_ocr_text('real_time_clock', expected='Real time', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(6.6693)
    # [OCR ASSERT] region=deposit_maturity min_conf=0.90 retries=3
    vnc.assert_ocr_text('deposit_maturity', expected='2027-11-30', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(6.5791)
    # [OCR ASSERT] region=maturity_interest min_conf=0.90 retries=3
    vnc.assert_ocr_text('maturity_interest', expected='KRW 32,000', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(27.9123)
    vnc.mouse_move(762, 700)
    vnc.mouse_down(762, 700, 1)
    wait(0.0253)
    vnc.mouse_up(762, 700, 1)
    wait(2.1011)
    vnc.mouse_move(1600, 900)
    # [가상키보드: demo_otp rel=(0.5074, 0.3787)] (수동 입력 대기)
    wait(5.0056)
    vnc.wait_for_virtual_keyboard_input('demo_otp', var_name='DEMO_OTP', cred_type='otp', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: demo_otp rel=(0.5074, 0.9053)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5074, 0.9053)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.1324, 0.1124)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5037, 0.1065)] (수동 입력 대기)
    # [가상키보드: demo_otp rel=(0.5037, 0.1065)] (수동 입력 대기)
    # [CREDENTIAL] type=otp var=DEMO_OTP (Public synthetic code on demo screen)
    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['DEMO_OTP'] 와 매핑)
    wait(0.0003)
    vnc.mouse_move(794, 732)
    vnc.mouse_down(794, 732, 1)
    wait(0.0254)
    vnc.mouse_up(794, 732, 1)
    wait(2.1004)
    vnc.mouse_move(1600, 900)
    wait(4.379)
    # [OCR ASSERT] region=deposit_opened min_conf=0.90 retries=3
    vnc.assert_ocr_text('deposit_opened', expected='Deposit opened', min_confidence=0.9, languages=('en',), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
