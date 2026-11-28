# 2026-11-27-23-09-31.py - gui_recorder.py 생성 (이벤트 739개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=1.0, vars={...})
# Title: coupang_login
# Description: coupang_login
# Target App: msedge
# Tags: #shopping
"coupang_login"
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
 {'var': 'USER_PW', 'type': 'pw', 'label': '', 'env': 'RPA_VAR_USER_PW', 'used_vkbd': False}]

VIRTUAL_KEYBOARDS = {}

OCR_REGIONS = {'ocr_check': {'name': 'ocr_check',
               'bbox': [1227, 155, 119, 48],
               'norm_bbox': [0.639535, 0.143411, 0.062016, 0.044789],
               'resolution': [1920, 1080],
               'min_confidence': 0.9,
               'retries': 3,
               'languages': ['ko', 'en'],
               'device': 'auto',
               'masked': False,
               'var_name': '',
               'expected_text': '서훈님 로그아웃 0'}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-27-23-09-31.py',
 'entrypoint': 'replay(speed=1.0, vars=dict, ocr_retries=None)',
 'metadata': {'title': 'coupang_login',
              'description': 'coupang_login',
              'target_app': 'msedge',
              'tags': ['#shopping'],
              'preconditions': [],
              'title_source': 'user'},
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
                  'used_vkbd': False}],
 'virtual_keyboards': [],
 'ocr_regions': [{'name': 'ocr_check',
                  'bbox': [1227, 155, 119, 48],
                  'norm_bbox': [0.639535, 0.143411, 0.062016, 0.044789],
                  'resolution': [1920, 1080],
                  'min_confidence': 0.9,
                  'retries': 3,
                  'languages': ['ko', 'en'],
                  'device': 'auto',
                  'masked': False,
                  'var_name': '',
                  'expected_text': '서훈님 로그아웃 0'}],
 'cua_handover_protocol': {'trigger': 'ocr_assert_failed_after_retries',
                           'default_ocr_retries': 3,
                           'exit_code': 3,
                           'stderr_prefix': '[CUA_HANDOVER] ',
                           'schema': 'rpa.cua_handover.v1'},
 'key_actions': [{'t': 22.5939,
                  'action': 'pointer_down',
                  'x': 652,
                  'y': 447,
                  'nx': 0.33976,
                  'ny': 0.414272},
                 {'t': 24.7129,
                  'action': 'pointer_down',
                  'x': 756,
                  'y': 755,
                  'nx': 0.393955,
                  'ny': 0.699722},
                 {'t': 47.612,
                  'action': 'pointer_down',
                  'x': 1270,
                  'y': 164,
                  'nx': 0.661803,
                  'ny': 0.151993},
                 {'t': 54.0052,
                  'action': 'pointer_down',
                  'x': 863,
                  'y': 280,
                  'nx': 0.449713,
                  'ny': 0.2595},
                 {'t': 57.0577,
                  'action': 'pointer_down',
                  'x': 869,
                  'y': 290,
                  'nx': 0.45284,
                  'ny': 0.268767},
                 {'t': 55.8731,
                  'action': 'credential_input',
                  'cred_type': 'id',
                  'var': 'USER_ID',
                  'used_vkbd': False},
                 {'t': 67.8337,
                  'action': 'pointer_down',
                  'x': 986,
                  'y': 364,
                  'nx': 0.513809,
                  'ny': 0.337349},
                 {'t': 67.8492,
                  'action': 'pointer_down',
                  'x': 986,
                  'y': 363,
                  'nx': 0.513809,
                  'ny': 0.336423},
                 {'t': 67.8661,
                  'action': 'pointer_down',
                  'x': 984,
                  'y': 362,
                  'nx': 0.512767,
                  'ny': 0.335496},
                 {'t': 68.0601,
                  'action': 'pointer_down',
                  'x': 984,
                  'y': 362,
                  'nx': 0.512767,
                  'ny': 0.335496},
                 {'t': 69.9256,
                  'action': 'pointer_down',
                  'x': 1056,
                  'y': 352,
                  'nx': 0.550287,
                  'ny': 0.326228},
                 {'t': 69.9485,
                  'action': 'pointer_down',
                  'x': 1056,
                  'y': 352,
                  'nx': 0.550287,
                  'ny': 0.326228},
                 {'t': 70.0817,
                  'action': 'pointer_down',
                  'x': 1056,
                  'y': 352,
                  'nx': 0.550287,
                  'ny': 0.326228},
                 {'t': 69.0989,
                  'action': 'credential_input',
                  'cred_type': 'pw',
                  'var': 'USER_PW',
                  'used_vkbd': False},
                 {'t': 85.078,
                  'action': 'pointer_down',
                  'x': 972,
                  'y': 424,
                  'nx': 0.506514,
                  'ny': 0.392956},
                 {'t': 99.0791,
                  'action': 'ocr_assert',
                  'region': 'ocr_check',
                  'min_confidence': 0.9,
                  'retries': 3,
                  'masked': False,
                  'on_fail': 'handover_to_cua'}]}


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

    vnc.mouse_move(740, 1052)
    vnc.mouse_move(737, 1064)
    vnc.mouse_move(737, 1067)
    vnc.mouse_move(736, 1071)
    wait(0.27)
    vnc.mouse_move(735, 1070)
    wait(0.03)
    vnc.mouse_move(735, 1067)
    vnc.mouse_move(734, 1064)
    vnc.mouse_move(734, 1057)
    vnc.mouse_move(733, 1055)
    wait(0.10)
    vnc.mouse_move(735, 1059)
    vnc.mouse_move(736, 1062)
    vnc.mouse_move(739, 1067)
    vnc.mouse_move(741, 1073)
    wait(0.08)
    vnc.mouse_move(757, 1071)
    vnc.mouse_move(764, 1052)
    vnc.mouse_move(775, 1019)
    wait(0.05)
    vnc.mouse_move(776, 1018)
    vnc.mouse_move(777, 1031)
    vnc.mouse_move(777, 1057)
    wait(0.93)
    vnc.mouse_move(715, 962)
    vnc.mouse_move(698, 910)
    wait(20.01)
    vnc.mouse_move(1560, 7)
    vnc.mouse_move(1502, 39)
    vnc.mouse_move(1425, 71)
    vnc.mouse_move(1343, 104)
    vnc.mouse_move(1263, 133)
    vnc.mouse_move(1186, 153)
    vnc.mouse_move(1112, 163)
    vnc.mouse_move(1040, 171)
    vnc.mouse_move(914, 183)
    vnc.mouse_move(822, 193)
    vnc.mouse_move(740, 198)
    vnc.mouse_move(663, 203)
    vnc.mouse_move(586, 203)
    vnc.mouse_move(507, 203)
    vnc.mouse_move(427, 205)
    vnc.mouse_move(351, 205)
    vnc.mouse_move(239, 208)
    vnc.mouse_move(177, 208)
    vnc.mouse_move(115, 208)
    vnc.mouse_move(58, 208)
    vnc.mouse_move(6, 208)
    vnc.mouse_move(0, 208)
    wait(0.09)
    vnc.mouse_move(8, 211)
    vnc.mouse_move(33, 229)
    vnc.mouse_move(74, 260)
    vnc.mouse_move(126, 300)
    vnc.mouse_move(215, 371)
    vnc.mouse_move(245, 391)
    vnc.mouse_move(327, 438)
    vnc.mouse_move(373, 447)
    vnc.mouse_move(413, 450)
    vnc.mouse_move(432, 452)
    vnc.mouse_move(437, 452)
    vnc.mouse_move(442, 452)
    vnc.mouse_move(460, 452)
    vnc.mouse_move(499, 452)
    vnc.mouse_move(556, 452)
    vnc.mouse_move(602, 452)
    vnc.mouse_move(632, 452)
    vnc.mouse_move(644, 452)
    vnc.mouse_move(647, 452)
    wait(0.02)
    vnc.mouse_move(648, 451)
    vnc.mouse_move(651, 448)
    vnc.mouse_move(652, 447)
    wait(0.06)
    vnc.mouse_down(652, 447, 3)
    wait(0.09)
    vnc.mouse_up(652, 447, 3)
    wait(1.01)
    vnc.mouse_move(654, 463)
    vnc.mouse_move(659, 515)
    vnc.mouse_move(662, 575)
    vnc.mouse_move(674, 659)
    vnc.mouse_move(684, 709)
    vnc.mouse_move(694, 753)
    vnc.mouse_move(703, 786)
    vnc.mouse_move(709, 806)
    vnc.mouse_move(713, 819)
    vnc.mouse_move(715, 824)
    vnc.mouse_move(716, 827)
    vnc.mouse_move(718, 828)
    wait(0.11)
    vnc.mouse_move(718, 825)
    vnc.mouse_move(718, 823)
    wait(0.13)
    vnc.mouse_move(721, 823)
    wait(0.06)
    vnc.mouse_move(726, 820)
    vnc.mouse_move(731, 813)
    vnc.mouse_move(734, 808)
    wait(0.04)
    vnc.mouse_move(736, 799)
    vnc.mouse_move(740, 794)
    vnc.mouse_move(741, 789)
    wait(0.03)
    vnc.mouse_move(742, 787)
    vnc.mouse_move(742, 786)
    wait(0.03)
    vnc.mouse_move(744, 784)
    wait(0.02)
    vnc.mouse_move(745, 781)
    vnc.mouse_move(745, 780)
    vnc.mouse_move(746, 777)
    wait(0.03)
    vnc.mouse_move(746, 775)
    vnc.mouse_move(749, 767)
    vnc.mouse_move(751, 762)
    vnc.mouse_move(752, 760)
    wait(0.08)
    vnc.mouse_move(755, 756)
    vnc.mouse_move(756, 755)
    wait(0.18)
    vnc.mouse_down(756, 755, 1)
    wait(0.08)
    vnc.mouse_up(756, 755, 1)
    wait(0.52)
    vnc.mouse_move(757, 757)
    vnc.mouse_move(765, 765)
    wait(1.19)
    vnc.type_text('s')
    wait(0.86)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.44)
    vnc.type_text('start msedge')
    wait(0.18)
    vnc.key_press(0xff0d)  # Return
    wait(1.87)
    vnc.mouse_move(766, 750)
    vnc.mouse_move(770, 730)
    vnc.mouse_move(773, 724)
    vnc.mouse_move(778, 717)
    vnc.mouse_move(782, 713)
    vnc.mouse_move(787, 708)
    vnc.mouse_move(798, 695)
    vnc.mouse_move(818, 675)
    vnc.mouse_move(838, 654)
    vnc.mouse_move(866, 626)
    vnc.mouse_move(893, 600)
    vnc.mouse_move(915, 575)
    vnc.mouse_move(942, 541)
    vnc.mouse_move(955, 526)
    vnc.mouse_move(960, 518)
    vnc.mouse_move(962, 508)
    vnc.mouse_move(966, 493)
    vnc.mouse_move(966, 471)
    vnc.mouse_move(964, 457)
    vnc.mouse_move(961, 452)
    vnc.mouse_move(953, 448)
    vnc.mouse_move(947, 447)
    vnc.mouse_move(931, 445)
    vnc.mouse_move(912, 440)
    vnc.mouse_move(895, 435)
    vnc.mouse_move(875, 431)
    vnc.mouse_move(860, 427)
    vnc.mouse_move(842, 422)
    vnc.mouse_move(835, 420)
    vnc.mouse_move(823, 414)
    vnc.mouse_move(809, 407)
    vnc.mouse_move(798, 404)
    vnc.mouse_move(793, 400)
    vnc.mouse_move(787, 395)
    vnc.mouse_move(785, 394)
    wait(0.03)
    vnc.mouse_move(783, 393)
    vnc.mouse_move(782, 391)
    wait(0.03)
    vnc.mouse_move(781, 390)
    vnc.mouse_move(780, 393)
    vnc.mouse_move(778, 399)
    vnc.mouse_move(778, 409)
    vnc.mouse_move(783, 436)
    vnc.mouse_move(793, 453)
    vnc.mouse_move(821, 461)
    wait(0.35)
    vnc.mouse_move(819, 461)
    vnc.mouse_move(817, 461)
    vnc.mouse_move(817, 457)
    vnc.mouse_move(813, 451)
    vnc.mouse_move(807, 447)
    vnc.mouse_move(798, 443)
    vnc.mouse_move(793, 440)
    vnc.mouse_move(775, 424)
    vnc.mouse_move(765, 407)
    vnc.mouse_move(759, 391)
    vnc.mouse_move(755, 374)
    vnc.mouse_move(750, 355)
    vnc.mouse_move(744, 339)
    vnc.mouse_move(740, 324)
    vnc.mouse_move(736, 309)
    vnc.mouse_move(736, 302)
    vnc.mouse_move(734, 296)
    vnc.mouse_move(733, 292)
    vnc.mouse_move(731, 290)
    vnc.mouse_move(729, 286)
    vnc.mouse_move(728, 281)
    vnc.mouse_move(726, 278)
    vnc.mouse_move(725, 275)
    vnc.mouse_move(725, 271)
    vnc.mouse_move(725, 268)
    vnc.mouse_move(725, 266)
    vnc.mouse_move(725, 262)
    vnc.mouse_move(725, 260)
    vnc.mouse_move(726, 257)
    vnc.mouse_move(726, 256)
    vnc.mouse_move(728, 254)
    wait(0.12)
    vnc.mouse_move(728, 252)
    vnc.mouse_move(726, 244)
    vnc.mouse_move(710, 226)
    vnc.mouse_move(685, 204)
    vnc.mouse_move(661, 182)
    vnc.mouse_move(608, 136)
    vnc.mouse_move(559, 99)
    vnc.mouse_move(507, 56)
    vnc.mouse_move(466, 30)
    vnc.mouse_move(440, 13)
    vnc.mouse_move(427, 4)
    vnc.mouse_move(425, 3)
    wait(0.16)
    vnc.mouse_move(422, 1)
    wait(0.79)
    vnc.type_text('https://coupang.com')
    wait(0.12)
    vnc.key_press(0xff0d)  # Return
    wait(2.19)
    vnc.mouse_move(475, 11)
    vnc.mouse_move(551, 25)
    vnc.mouse_move(636, 40)
    vnc.mouse_move(735, 60)
    vnc.mouse_move(847, 85)
    vnc.mouse_move(961, 112)
    vnc.mouse_move(1067, 135)
    vnc.mouse_move(1167, 149)
    vnc.mouse_move(1286, 179)
    vnc.mouse_move(1343, 194)
    vnc.mouse_move(1375, 203)
    vnc.mouse_move(1395, 210)
    vnc.mouse_move(1406, 216)
    vnc.mouse_move(1412, 221)
    vnc.mouse_move(1417, 225)
    vnc.mouse_move(1423, 233)
    vnc.mouse_move(1425, 234)
    vnc.mouse_move(1425, 236)
    wait(0.10)
    vnc.mouse_move(1425, 240)
    wait(0.05)
    vnc.mouse_move(1425, 241)
    wait(0.11)
    vnc.mouse_move(1428, 242)
    wait(0.04)
    vnc.mouse_move(1436, 244)
    vnc.mouse_move(1443, 244)
    vnc.mouse_move(1451, 244)
    vnc.mouse_move(1457, 244)
    vnc.mouse_move(1462, 242)
    vnc.mouse_move(1469, 239)
    wait(0.02)
    vnc.mouse_move(1475, 235)
    vnc.mouse_move(1484, 230)
    vnc.mouse_move(1489, 228)
    vnc.mouse_move(1495, 225)
    vnc.mouse_move(1499, 223)
    vnc.mouse_move(1505, 220)
    vnc.mouse_move(1513, 218)
    vnc.mouse_move(1524, 214)
    vnc.mouse_move(1554, 213)
    vnc.mouse_move(1572, 213)
    vnc.mouse_move(1587, 213)
    vnc.mouse_move(1601, 213)
    vnc.mouse_move(1611, 213)
    vnc.mouse_move(1617, 214)
    vnc.mouse_move(1623, 216)
    vnc.mouse_move(1634, 224)
    vnc.mouse_move(1642, 228)
    vnc.mouse_move(1645, 231)
    vnc.mouse_move(1649, 235)
    vnc.mouse_move(1650, 239)
    vnc.mouse_move(1652, 241)
    wait(0.02)
    vnc.mouse_move(1652, 242)
    vnc.mouse_move(1653, 245)
    wait(0.03)
    vnc.mouse_move(1653, 247)
    vnc.mouse_move(1654, 249)
    wait(1.00)
    vnc.mouse_move(1652, 250)
    vnc.mouse_move(1649, 252)
    vnc.mouse_move(1647, 252)
    vnc.mouse_move(1644, 255)
    vnc.mouse_move(1640, 255)
    vnc.mouse_move(1635, 255)
    vnc.mouse_move(1626, 255)
    vnc.mouse_move(1590, 255)
    vnc.mouse_move(1562, 255)
    vnc.mouse_move(1556, 255)
    vnc.mouse_move(1555, 255)
    vnc.mouse_move(1550, 255)
    vnc.mouse_move(1544, 251)
    vnc.mouse_move(1519, 245)
    vnc.mouse_move(1490, 239)
    vnc.mouse_move(1441, 234)
    vnc.mouse_move(1386, 226)
    vnc.mouse_move(1344, 226)
    vnc.mouse_move(1311, 225)
    vnc.mouse_move(1297, 221)
    vnc.mouse_move(1296, 221)
    wait(0.11)
    vnc.mouse_move(1293, 219)
    vnc.mouse_move(1289, 213)
    vnc.mouse_move(1284, 209)
    vnc.mouse_move(1277, 206)
    vnc.mouse_move(1270, 203)
    vnc.mouse_move(1256, 198)
    vnc.mouse_move(1250, 195)
    wait(0.03)
    vnc.mouse_move(1246, 193)
    vnc.mouse_move(1242, 192)
    vnc.mouse_move(1241, 190)
    wait(0.08)
    vnc.mouse_move(1239, 188)
    vnc.mouse_move(1237, 183)
    vnc.mouse_move(1236, 179)
    vnc.mouse_move(1235, 175)
    vnc.mouse_move(1235, 171)
    vnc.mouse_move(1234, 167)
    vnc.mouse_move(1234, 164)
    vnc.mouse_move(1234, 163)
    vnc.mouse_move(1234, 161)
    vnc.mouse_move(1235, 158)
    vnc.mouse_move(1236, 158)
    vnc.mouse_move(1237, 157)
    wait(0.03)
    vnc.mouse_move(1239, 156)
    vnc.mouse_move(1242, 154)
    vnc.mouse_move(1244, 153)
    vnc.mouse_move(1246, 152)
    wait(0.03)
    vnc.mouse_move(1247, 152)
    wait(0.03)
    vnc.mouse_move(1252, 152)
    vnc.mouse_move(1258, 152)
    vnc.mouse_move(1267, 154)
    vnc.mouse_move(1268, 156)
    vnc.mouse_move(1271, 158)
    wait(0.03)
    vnc.mouse_move(1272, 159)
    wait(0.07)
    vnc.mouse_move(1273, 161)
    vnc.mouse_move(1273, 162)
    vnc.mouse_move(1275, 164)
    vnc.mouse_move(1275, 167)
    vnc.mouse_move(1276, 169)
    vnc.mouse_move(1277, 174)
    vnc.mouse_move(1277, 178)
    vnc.mouse_move(1278, 182)
    vnc.mouse_move(1280, 183)
    vnc.mouse_move(1280, 184)
    wait(0.21)
    vnc.mouse_move(1278, 183)
    wait(0.03)
    vnc.mouse_move(1277, 180)
    vnc.mouse_move(1277, 178)
    vnc.mouse_move(1277, 177)
    wait(0.03)
    vnc.mouse_move(1276, 174)
    wait(0.03)
    vnc.mouse_move(1275, 173)
    wait(0.13)
    vnc.mouse_move(1275, 172)
    wait(0.52)
    vnc.mouse_move(1275, 171)
    wait(0.03)
    vnc.mouse_move(1273, 169)
    wait(0.13)
    vnc.mouse_move(1272, 168)
    wait(1.03)
    vnc.mouse_move(1271, 166)
    wait(0.15)
    vnc.mouse_move(1270, 166)
    wait(0.15)
    vnc.mouse_move(1270, 164)
    wait(0.33)
    vnc.mouse_down(1270, 164, 1)
    wait(0.11)
    vnc.mouse_up(1270, 164, 1)
    wait(1.06)
    vnc.mouse_move(1270, 166)
    vnc.mouse_move(1268, 168)
    wait(0.04)
    vnc.mouse_move(1268, 169)
    wait(0.07)
    vnc.mouse_move(1267, 171)
    vnc.mouse_move(1266, 173)
    wait(0.02)
    vnc.mouse_move(1263, 175)
    wait(0.02)
    vnc.mouse_move(1260, 178)
    vnc.mouse_move(1256, 179)
    vnc.mouse_move(1251, 182)
    wait(0.02)
    vnc.mouse_move(1242, 184)
    vnc.mouse_move(1236, 185)
    vnc.mouse_move(1227, 187)
    vnc.mouse_move(1222, 189)
    vnc.mouse_move(1211, 190)
    vnc.mouse_move(1204, 193)
    vnc.mouse_move(1198, 195)
    wait(0.26)
    vnc.mouse_move(1196, 197)
    vnc.mouse_move(1201, 202)
    vnc.mouse_move(1203, 203)
    wait(0.05)
    vnc.mouse_move(1204, 213)
    vnc.mouse_move(1203, 219)
    vnc.mouse_move(1199, 224)
    vnc.mouse_move(1194, 229)
    vnc.mouse_move(1189, 233)
    vnc.mouse_move(1182, 235)
    vnc.mouse_move(1175, 236)
    vnc.mouse_move(1170, 240)
    wait(0.03)
    vnc.mouse_move(1165, 244)
    vnc.mouse_move(1159, 249)
    vnc.mouse_move(1155, 252)
    vnc.mouse_move(1153, 256)
    vnc.mouse_move(1153, 257)
    vnc.mouse_move(1153, 262)
    vnc.mouse_move(1155, 267)
    vnc.mouse_move(1179, 276)
    vnc.mouse_move(1214, 281)
    vnc.mouse_move(1278, 293)
    vnc.mouse_move(1368, 303)
    vnc.mouse_move(1459, 313)
    vnc.mouse_move(1536, 321)
    vnc.mouse_move(1640, 333)
    vnc.mouse_move(1690, 340)
    vnc.mouse_move(1724, 347)
    vnc.mouse_move(1751, 353)
    vnc.mouse_move(1787, 358)
    vnc.mouse_move(1814, 365)
    vnc.mouse_move(1841, 373)
    vnc.mouse_move(1884, 380)
    wait(2.86)
    vnc.mouse_move(1817, 579)
    vnc.mouse_move(1693, 541)
    vnc.mouse_move(1568, 512)
    vnc.mouse_move(1452, 489)
    vnc.mouse_move(1340, 462)
    vnc.mouse_move(1246, 445)
    vnc.mouse_move(1216, 438)
    wait(0.06)
    vnc.mouse_move(1213, 432)
    vnc.mouse_move(1206, 428)
    vnc.mouse_move(1194, 424)
    vnc.mouse_move(1173, 419)
    vnc.mouse_move(1115, 404)
    vnc.mouse_move(1055, 381)
    vnc.mouse_move(991, 354)
    vnc.mouse_move(931, 334)
    vnc.mouse_move(896, 313)
    vnc.mouse_move(891, 309)
    vnc.mouse_move(888, 306)
    vnc.mouse_move(883, 302)
    vnc.mouse_move(876, 301)
    vnc.mouse_move(870, 297)
    vnc.mouse_move(863, 293)
    vnc.mouse_move(859, 290)
    vnc.mouse_move(857, 285)
    vnc.mouse_move(855, 281)
    vnc.mouse_move(855, 276)
    vnc.mouse_move(854, 267)
    vnc.mouse_move(854, 261)
    vnc.mouse_move(853, 256)
    vnc.mouse_move(852, 251)
    vnc.mouse_move(850, 245)
    vnc.mouse_move(849, 240)
    wait(0.11)
    vnc.mouse_move(849, 245)
    vnc.mouse_move(849, 251)
    vnc.mouse_move(850, 256)
    vnc.mouse_move(850, 260)
    vnc.mouse_move(852, 262)
    vnc.mouse_move(852, 264)
    wait(0.15)
    vnc.mouse_move(854, 266)
    wait(0.07)
    vnc.mouse_move(855, 267)
    wait(0.03)
    vnc.mouse_move(858, 271)
    vnc.mouse_move(858, 272)
    vnc.mouse_move(859, 273)
    wait(0.07)
    vnc.mouse_move(860, 275)
    vnc.mouse_move(862, 278)
    vnc.mouse_move(863, 280)
    wait(0.09)
    vnc.mouse_down(863, 280, 1)
    wait(0.14)
    vnc.mouse_up(863, 280, 1)
    wait(0.45)
    vnc.mouse_move(866, 282)
    vnc.mouse_move(899, 283)
    vnc.mouse_move(956, 288)
    vnc.mouse_move(1053, 303)
    vnc.mouse_move(1199, 331)
    vnc.mouse_move(1333, 358)
    vnc.mouse_move(1452, 380)
    vnc.mouse_move(1561, 407)
    vnc.mouse_move(1658, 437)
    vnc.mouse_move(1784, 487)
    vnc.mouse_move(1846, 522)
    vnc.mouse_move(1893, 556)
    wait(1.29)
    vnc.mouse_move(1893, 742)
    vnc.mouse_move(1804, 720)
    vnc.mouse_move(1702, 688)
    vnc.mouse_move(1598, 653)
    vnc.mouse_move(1452, 608)
    vnc.mouse_move(1387, 591)
    vnc.mouse_move(1364, 580)
    vnc.mouse_move(1361, 577)
    vnc.mouse_move(1361, 576)
    vnc.mouse_move(1358, 570)
    vnc.mouse_move(1351, 564)
    vnc.mouse_move(1322, 539)
    vnc.mouse_move(1262, 499)
    vnc.mouse_move(1143, 430)
    vnc.mouse_move(1069, 395)
    vnc.mouse_move(1007, 365)
    vnc.mouse_move(963, 348)
    vnc.mouse_move(940, 337)
    vnc.mouse_move(932, 331)
    vnc.mouse_move(926, 326)
    vnc.mouse_move(917, 319)
    vnc.mouse_move(916, 319)
    vnc.mouse_move(915, 318)
    wait(0.04)
    vnc.mouse_move(914, 312)
    vnc.mouse_move(912, 304)
    vnc.mouse_move(907, 290)
    vnc.mouse_move(902, 281)
    vnc.mouse_move(897, 275)
    vnc.mouse_move(888, 270)
    vnc.mouse_move(880, 266)
    vnc.mouse_move(875, 265)
    wait(0.21)
    vnc.mouse_move(875, 267)
    vnc.mouse_move(873, 277)
    vnc.mouse_move(870, 285)
    vnc.mouse_move(869, 288)
    wait(0.03)
    vnc.mouse_move(869, 290)
    wait(0.14)
    vnc.mouse_down(869, 290, 1)
    wait(0.10)
    vnc.mouse_up(869, 290, 1)
    wait(0.27)
    vnc.mouse_move(871, 293)
    vnc.mouse_move(875, 298)
    vnc.mouse_move(876, 300)
    wait(3.57)
    vnc.mouse_move(880, 301)
    vnc.mouse_move(910, 308)
    vnc.mouse_move(1019, 333)
    vnc.mouse_move(1193, 370)
    vnc.mouse_move(1379, 420)
    vnc.mouse_move(1523, 469)
    vnc.mouse_move(1644, 502)
    vnc.mouse_move(1658, 504)
    wait(0.04)
    vnc.mouse_move(1664, 503)
    vnc.mouse_move(1688, 483)
    vnc.mouse_move(1701, 474)
    vnc.mouse_move(1709, 473)
    vnc.mouse_move(1715, 473)
    vnc.mouse_move(1721, 478)
    vnc.mouse_move(1722, 481)
    wait(0.05)
    vnc.mouse_move(1726, 483)
    vnc.mouse_move(1742, 488)
    vnc.mouse_move(1778, 503)
    vnc.mouse_move(1849, 535)
    vnc.mouse_move(1901, 557)
    # [CREDENTIAL] type=id var=USER_ID
    vnc.type_credential('USER_ID', cred_type='id', vars=vars)
    wait(4.05)
    vnc.mouse_move(1880, 448)
    vnc.mouse_move(1746, 446)
    vnc.mouse_move(1590, 436)
    vnc.mouse_move(1381, 424)
    vnc.mouse_move(1280, 416)
    vnc.mouse_move(1215, 414)
    vnc.mouse_move(1175, 414)
    vnc.mouse_move(1158, 414)
    vnc.mouse_move(1143, 414)
    vnc.mouse_move(1126, 414)
    vnc.mouse_move(1118, 414)
    vnc.mouse_move(1116, 414)
    vnc.mouse_move(1110, 414)
    vnc.mouse_move(1106, 414)
    vnc.mouse_move(1098, 411)
    vnc.mouse_move(1090, 411)
    vnc.mouse_move(1072, 411)
    vnc.mouse_move(1051, 411)
    vnc.mouse_move(1020, 407)
    vnc.mouse_move(981, 401)
    wait(0.06)
    vnc.mouse_move(979, 400)
    vnc.mouse_move(979, 397)
    vnc.mouse_move(978, 393)
    vnc.mouse_move(978, 388)
    vnc.mouse_move(978, 378)
    vnc.mouse_move(982, 373)
    vnc.mouse_move(984, 368)
    wait(0.03)
    vnc.mouse_move(984, 366)
    wait(0.07)
    vnc.mouse_move(986, 365)
    wait(0.03)
    vnc.mouse_move(986, 364)
    wait(0.07)
    vnc.mouse_down(986, 364, 1)
    vnc.mouse_move(986, 363)
    vnc.mouse_move(984, 362)
    wait(0.07)
    vnc.mouse_up(984, 362, 1)
    wait(0.12)
    vnc.mouse_down(984, 362, 1)
    wait(0.09)
    vnc.mouse_up(984, 362, 1)
    wait(0.08)
    vnc.mouse_move(986, 362)
    vnc.mouse_move(994, 362)
    vnc.mouse_move(1003, 363)
    vnc.mouse_move(1005, 364)
    vnc.mouse_move(1012, 364)
    vnc.mouse_move(1020, 365)
    vnc.mouse_move(1046, 365)
    vnc.mouse_move(1132, 368)
    vnc.mouse_move(1221, 368)
    vnc.mouse_move(1335, 373)
    vnc.mouse_move(1489, 380)
    vnc.mouse_move(1640, 390)
    vnc.mouse_move(1774, 397)
    vnc.mouse_move(1884, 402)
    wait(0.81)
    vnc.mouse_move(1888, 472)
    vnc.mouse_move(1814, 472)
    vnc.mouse_move(1727, 472)
    vnc.mouse_move(1571, 462)
    vnc.mouse_move(1462, 447)
    vnc.mouse_move(1360, 425)
    vnc.mouse_move(1256, 405)
    vnc.mouse_move(1174, 383)
    vnc.mouse_move(1121, 373)
    vnc.mouse_move(1116, 370)
    wait(0.11)
    vnc.mouse_move(1115, 368)
    vnc.mouse_move(1111, 364)
    vnc.mouse_move(1110, 360)
    vnc.mouse_move(1107, 352)
    vnc.mouse_move(1100, 347)
    vnc.mouse_move(1090, 342)
    vnc.mouse_move(1085, 340)
    vnc.mouse_move(1084, 340)
    wait(0.06)
    vnc.mouse_move(1082, 340)
    vnc.mouse_move(1079, 342)
    vnc.mouse_move(1074, 344)
    wait(0.05)
    vnc.mouse_move(1070, 345)
    vnc.mouse_move(1064, 348)
    wait(0.03)
    vnc.mouse_move(1060, 350)
    vnc.mouse_move(1057, 352)
    wait(0.09)
    vnc.mouse_move(1056, 352)
    wait(0.04)
    vnc.mouse_down(1056, 352, 1)
    wait(0.09)
    vnc.mouse_up(1056, 352, 1)
    wait(0.06)
    vnc.mouse_down(1056, 352, 1)
    wait(0.10)
    vnc.mouse_up(1056, 352, 1)
    wait(3.21)
    vnc.mouse_move(1278, 375)
    vnc.mouse_move(1392, 388)
    vnc.mouse_move(1457, 395)
    vnc.mouse_move(1509, 402)
    vnc.mouse_move(1568, 414)
    vnc.mouse_move(1593, 417)
    vnc.mouse_move(1611, 422)
    vnc.mouse_move(1635, 426)
    vnc.mouse_move(1659, 433)
    vnc.mouse_move(1673, 438)
    vnc.mouse_move(1689, 446)
    vnc.mouse_move(1711, 463)
    vnc.mouse_move(1786, 502)
    vnc.mouse_move(1853, 526)
    vnc.mouse_move(1912, 544)
    # [CREDENTIAL] type=pw var=USER_PW
    vnc.type_credential('USER_PW', cred_type='pw', vars=vars)
    wait(3.76)
    vnc.mouse_move(1864, 641)
    vnc.mouse_move(1750, 641)
    vnc.mouse_move(1640, 636)
    vnc.mouse_move(1554, 626)
    vnc.mouse_move(1482, 613)
    vnc.mouse_move(1442, 607)
    vnc.mouse_move(1440, 605)
    wait(0.05)
    vnc.mouse_move(1436, 601)
    vnc.mouse_move(1427, 593)
    vnc.mouse_move(1404, 582)
    vnc.mouse_move(1330, 549)
    vnc.mouse_move(1276, 526)
    vnc.mouse_move(1224, 502)
    vnc.mouse_move(1167, 472)
    vnc.mouse_move(1115, 455)
    vnc.mouse_move(1060, 440)
    vnc.mouse_move(1018, 432)
    vnc.mouse_move(992, 430)
    vnc.mouse_move(988, 428)
    wait(0.15)
    vnc.mouse_move(984, 426)
    vnc.mouse_move(981, 421)
    vnc.mouse_move(978, 419)
    wait(0.18)
    vnc.mouse_move(977, 419)
    vnc.mouse_move(972, 422)
    wait(0.05)
    vnc.mouse_move(972, 424)
    wait(0.20)
    vnc.mouse_down(972, 424, 1)
    wait(0.11)
    vnc.mouse_up(972, 424, 1)
    wait(0.57)
    vnc.mouse_move(973, 424)
    vnc.mouse_move(982, 424)
    vnc.mouse_move(1002, 424)
    vnc.mouse_move(1036, 424)
    vnc.mouse_move(1070, 424)
    vnc.mouse_move(1116, 426)
    vnc.mouse_move(1186, 428)
    vnc.mouse_move(1241, 433)
    vnc.mouse_move(1298, 436)
    vnc.mouse_move(1373, 436)
    vnc.mouse_move(1459, 436)
    vnc.mouse_move(1544, 436)
    vnc.mouse_move(1613, 436)
    vnc.mouse_move(1670, 436)
    vnc.mouse_move(1705, 436)
    vnc.mouse_move(1733, 437)
    vnc.mouse_move(1740, 438)
    vnc.mouse_move(1742, 438)
    wait(0.06)
    vnc.mouse_move(1748, 438)
    vnc.mouse_move(1763, 438)
    vnc.mouse_move(1788, 438)
    vnc.mouse_move(1813, 438)
    vnc.mouse_move(1841, 438)
    vnc.mouse_move(1876, 438)
    vnc.mouse_move(1907, 441)
    wait(12.85)
    vnc.mouse_move(1348, 204)
    wait(0.03)
    # [OCR ASSERT] region=ocr_check min_conf=0.90 retries=3
    vnc.assert_ocr_text('ocr_check', expected='서훈님 로그아웃 0', min_confidence=0.9, languages=('ko', 'en'), device='auto', retries=(ocr_retries if ocr_retries is not None else 3), regions=OCR_REGIONS)
    wait(0.14)
    vnc.mouse_move(1349, 205)
    vnc.mouse_move(1359, 209)
    vnc.mouse_move(1431, 246)
    vnc.mouse_move(1493, 273)
    vnc.mouse_move(1555, 303)
    vnc.mouse_move(1624, 338)
    vnc.mouse_move(1686, 385)
    vnc.mouse_move(1746, 442)
    vnc.mouse_move(1825, 524)
    vnc.mouse_move(1875, 579)
    wait(4.96)
    vnc.mouse_move(1916, 584)
    vnc.mouse_move(1911, 584)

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
