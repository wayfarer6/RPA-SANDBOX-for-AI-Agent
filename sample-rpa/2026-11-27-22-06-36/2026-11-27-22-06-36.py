# 2026-11-27-22-06-36.py - gui_recorder.py 생성 (이벤트 3개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=1.0, vars={...})
"녹화한 마우스/키 입력 및 크레덴셜 바인딩을 VNC 서버로 재생한다."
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

CREDENTIALS_SCHEMA = [{'var': 'USER_ID', 'type': 'id', 'label': '', 'env': 'RPA_VAR_USER_ID', 'used_vkbd': False},
 {'var': 'USER_PW', 'type': 'pw', 'label': '', 'env': 'RPA_VAR_USER_PW', 'used_vkbd': False},
 {'var': 'RPA_OCR_EXPECT',
  'type': 'ocr_expect',
  'label': "Expected OCR text in 'ocr_check' (min_conf=0.90, retries=3)",
  'env': 'RPA_VAR_RPA_OCR_EXPECT',
  'used_vkbd': False,
  'used_ocr': True,
  'region': 'ocr_check'}]

VIRTUAL_KEYBOARDS = {}

OCR_REGIONS = {'ocr_check': {'name': 'ocr_check',
               'bbox': [1231, 172, 48, 27],
               'norm_bbox': [0.641473, 0.15971, 0.025194, 0.025442],
               'resolution': [1920, 1080],
               'min_confidence': 0.9,
               'retries': 3,
               'languages': ['ko', 'en'],
               'device': 'gpu',
               'masked': True,
               'var_name': 'RPA_OCR_EXPECT'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-27-22-06-36.py',
 'entrypoint': 'replay(speed=1.0, vars=dict, ocr_retries=None)',
 'metadata': {'title': '',
              'description': '',
              'target_app': '',
              'tags': [],
              'preconditions': [],
              'title_source': 'auto'},
 'resolution': [1920, 1080],
 'credentials': [{'var': 'USER_ID',
                  'type': 'id',
                  'label': '',
                  'env': 'RPA_VAR_USER_ID',
                  'used_vkbd': False},
                 {'var': 'USER_PW',
                  'type': 'pw',
                  'label': '',
                  'env': 'RPA_VAR_USER_PW',
                  'used_vkbd': False},
                 {'var': 'RPA_OCR_EXPECT',
                  'type': 'ocr_expect',
                  'label': "Expected OCR text in 'ocr_check' (min_conf=0.90, retries=3)",
                  'env': 'RPA_VAR_RPA_OCR_EXPECT',
                  'used_vkbd': False,
                  'used_ocr': True,
                  'region': 'ocr_check'}],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'ocr_check',
                  'bbox': [1231, 172, 48, 27],
                  'norm_bbox': [0.641473, 0.15971, 0.025194, 0.025442],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['ko', 'en'],
                  'device': 'gpu',
                  'masked': True,
                  'var_name': 'RPA_OCR_EXPECT'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 0.0,
                  'action': 'credential_input',
                  'cred_type': 'id',
                  'var': 'USER_ID',
                  'used_vkbd': False},
                 {'t': 11.9428,
                  'action': 'credential_input',
                  'cred_type': 'pw',
                  'var': 'USER_PW',
                  'used_vkbd': False},
                 {'t': 73.265,
                  'action': 'ocr_assert',
                  'region': 'ocr_check',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': True,
                  'on_fail': 'handover_to_cua',
                  'var': 'RPA_OCR_EXPECT'}]}


def replay(speed=1.0, vars=None, ocr_retries=None):
    def wait(sec):
        d = sec / speed
        if hasattr(vnc, 'wait_with_pause'):
            vnc.wait_with_pause(d)
        else:
            time.sleep(d)
    vars = dict(vars or {})
    if hasattr(vnc, 'set_source_resolution'):
        vnc.set_source_resolution(1920, 1080)

    # [CREDENTIAL] type=id var=USER_ID
    vnc.type_credential('USER_ID', cred_type='id', vars=vars)
    wait(4.17)
    # [CREDENTIAL] type=pw var=USER_PW
    vnc.type_credential('USER_PW', cred_type='pw', vars=vars)
    wait(47.21)
    # [OCR ASSERT] region=ocr_check var=RPA_OCR_EXPECT min_conf=0.90 retries=3
    vnc.assert_ocr_text('ocr_check', expected_var='RPA_OCR_EXPECT', vars=vars, min_confidence=0.9, languages=('ko', 'en'), device='gpu', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)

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
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--ocr-retries", type=int, default=None, help="OCR retry count on failure (default: 3)")
    ap.add_argument("--var", action="append", default=[], help="KEY=VALUE 크레덴셜 변수")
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
