# 2026-11-27-15-33-28.py - gui_recorder.py 생성 (이벤트 700개)
# 녹화 해상도: 1920x1080 (다른 해상도 재생 시 자동 정규화 매핑)
# AI/CUA 대체 실행 가능: replay(speed=1.0, vars={...})
"""녹화한 마우스/키 입력 및 크레덴셜 바인딩을 VNC 서버로 재생한다."""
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
        _rec_path = os.environ.get('RPA_RECORDER_FILE', '/home/ssh1032007/Workspace/RPA-Sandbox/sample-rpa/gui_recorder-v5-almost-final.py')
        _spec = importlib.util.spec_from_file_location('gui_recorder', _rec_path)
        if _spec is None or _spec.loader is None:
            raise
        vnc = importlib.util.module_from_spec(_spec)
        sys.modules['gui_recorder'] = vnc
        _spec.loader.exec_module(vnc)

CREDENTIALS_SCHEMA = []

VIRTUAL_KEYBOARDS = {'virtual_keyboard': {'name': 'virtual_keyboard',
                      'bbox': [195, 560, 1520, 429],
                      'norm_bbox': [0.101675, 0.519139, 0.791866, 0.397661],
                      'resolution': [1920, 1080]}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-27-15-33-28.py',
 'entrypoint': 'replay(speed=1.0, vars=dict)',
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [{'name': 'virtual_keyboard',
                        'bbox': [195, 560, 1520, 429],
                        'norm_bbox': [0.101675, 0.519139, 0.791866, 0.397661],
                        'resolution': [1920, 1080]}],
 'key_actions': [{'t': 2.3421,
                  'action': 'pointer_down',
                  'x': 1697,
                  'y': 590,
                  'nx': 0.884315,
                  'ny': 0.546803},
                 {'t': 4.5762,
                  'action': 'pointer_down',
                  'x': 686,
                  'y': 243,
                  'nx': 0.357478,
                  'ny': 0.225209},
                 {'t': 5.1753,
                  'action': 'pointer_down',
                  'x': 624,
                  'y': 239,
                  'nx': 0.325169,
                  'ny': 0.221501},
                 {'t': 9.8298,
                  'action': 'pointer_down',
                  'x': 1015,
                  'y': 599,
                  'nx': 0.528921,
                  'ny': 0.555144},
                 {'t': 10.9657,
                  'action': 'pointer_down',
                  'x': 732,
                  'y': 1049,
                  'nx': 0.381449,
                  'ny': 0.972196},
                 {'t': 22.3177,
                  'action': 'pointer_down',
                  'x': 960,
                  'y': 349,
                  'nx': 0.500261,
                  'ny': 0.323448},
                 {'t': 29.5116,
                  'action': 'pointer_down',
                  'x': 571,
                  'y': 751,
                  'nx': 0.297551,
                  'ny': 0.696015,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.2475, 0.4463]},
                 {'t': 29.7431,
                  'action': 'pointer_down',
                  'x': 1100,
                  'y': 751,
                  'nx': 0.573215,
                  'ny': 0.696015,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5958, 0.4463]},
                 {'t': 29.9618,
                  'action': 'pointer_down',
                  'x': 1086,
                  'y': 765,
                  'nx': 0.56592,
                  'ny': 0.70899,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5866, 0.479]},
                 {'t': 29.9772,
                  'action': 'pointer_down',
                  'x': 1084,
                  'y': 765,
                  'nx': 0.564878,
                  'ny': 0.70899,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5853, 0.479]},
                 {'t': 29.9944,
                  'action': 'pointer_down',
                  'x': 1081,
                  'y': 765,
                  'nx': 0.563314,
                  'ny': 0.70899,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5833, 0.479]},
                 {'t': 30.2078,
                  'action': 'pointer_down',
                  'x': 810,
                  'y': 767,
                  'nx': 0.422095,
                  'ny': 0.710843,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4049, 0.4836]},
                 {'t': 30.2412,
                  'action': 'pointer_down',
                  'x': 808,
                  'y': 765,
                  'nx': 0.421053,
                  'ny': 0.70899,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4036, 0.479]},
                 {'t': 30.4054,
                  'action': 'pointer_down',
                  'x': 760,
                  'y': 714,
                  'nx': 0.39604,
                  'ny': 0.661724,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.372, 0.3598]},
                 {'t': 30.4705,
                  'action': 'pointer_down',
                  'x': 755,
                  'y': 714,
                  'nx': 0.393434,
                  'ny': 0.661724,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3687, 0.3598]},
                 {'t': 30.4872,
                  'action': 'pointer_down',
                  'x': 741,
                  'y': 721,
                  'nx': 0.386139,
                  'ny': 0.668211,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3594, 0.3762]},
                 {'t': 30.4928,
                  'action': 'pointer_down',
                  'x': 732,
                  'y': 726,
                  'nx': 0.381449,
                  'ny': 0.672845,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3535, 0.3879]},
                 {'t': 30.6094,
                  'action': 'pointer_down',
                  'x': 626,
                  'y': 774,
                  'nx': 0.326212,
                  'ny': 0.717331,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.2837, 0.5]},
                 {'t': 30.8011,
                  'action': 'pointer_down',
                  'x': 718,
                  'y': 785,
                  'nx': 0.374153,
                  'ny': 0.727525,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3443, 0.5257]},
                 {'t': 30.9798,
                  'action': 'pointer_down',
                  'x': 923,
                  'y': 785,
                  'nx': 0.48098,
                  'ny': 0.727525,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4793, 0.5257]},
                 {'t': 31.1633,
                  'action': 'pointer_down',
                  'x': 1005,
                  'y': 788,
                  'nx': 0.52371,
                  'ny': 0.730306,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5332, 0.5327]},
                 {'t': 31.3655,
                  'action': 'pointer_down',
                  'x': 918,
                  'y': 829,
                  'nx': 0.478374,
                  'ny': 0.768304,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.476, 0.6285]},
                 {'t': 31.5337,
                  'action': 'pointer_down',
                  'x': 918,
                  'y': 829,
                  'nx': 0.478374,
                  'ny': 0.768304,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.476, 0.6285]}]}


def replay(speed=1.0, vars=None):
    def wait(sec):
        time.sleep(sec / speed)
    vars = dict(vars or {})
    if hasattr(vnc, 'set_source_resolution'):
        vnc.set_source_resolution(1920, 1080)

    vnc.mouse_move(1272, 18)
    vnc.mouse_move(1221, 96)
    vnc.mouse_move(1093, 303)
    vnc.mouse_move(1042, 404)
    vnc.mouse_move(1019, 438)
    vnc.mouse_move(1005, 471)
    wait(0.25)
    vnc.mouse_move(1008, 473)
    vnc.mouse_move(1019, 473)
    vnc.mouse_move(1038, 473)
    vnc.mouse_move(1129, 457)
    vnc.mouse_move(1175, 448)
    vnc.mouse_move(1265, 436)
    vnc.mouse_move(1350, 436)
    vnc.mouse_move(1384, 436)
    vnc.mouse_move(1414, 436)
    vnc.mouse_move(1430, 436)
    vnc.mouse_move(1433, 436)
    wait(0.25)
    vnc.mouse_move(1435, 436)
    wait(0.05)
    vnc.mouse_move(1442, 432)
    vnc.mouse_move(1453, 429)
    vnc.mouse_move(1481, 429)
    vnc.mouse_move(1534, 429)
    vnc.mouse_move(1699, 415)
    vnc.mouse_move(1759, 411)
    vnc.mouse_move(1901, 406)
    wait(0.30)
    vnc.mouse_move(1887, 457)
    vnc.mouse_move(1855, 457)
    vnc.mouse_move(1809, 466)
    vnc.mouse_move(1773, 471)
    vnc.mouse_move(1761, 473)
    vnc.mouse_move(1756, 475)
    vnc.mouse_move(1754, 477)
    wait(0.06)
    vnc.mouse_move(1752, 480)
    vnc.mouse_move(1747, 487)
    vnc.mouse_move(1740, 500)
    vnc.mouse_move(1731, 517)
    vnc.mouse_move(1729, 519)
    vnc.mouse_move(1717, 535)
    vnc.mouse_move(1711, 544)
    vnc.mouse_move(1704, 556)
    vnc.mouse_move(1692, 567)
    vnc.mouse_move(1683, 574)
    wait(0.14)
    vnc.mouse_move(1681, 576)
    vnc.mouse_move(1676, 588)
    vnc.mouse_move(1671, 599)
    vnc.mouse_move(1669, 606)
    vnc.mouse_move(1667, 613)
    wait(0.11)
    vnc.mouse_move(1671, 611)
    vnc.mouse_move(1681, 606)
    vnc.mouse_move(1683, 604)
    wait(0.17)
    vnc.mouse_move(1685, 602)
    vnc.mouse_move(1690, 595)
    wait(0.09)
    vnc.mouse_move(1692, 592)
    vnc.mouse_move(1697, 590)
    wait(0.18)
    vnc.mouse_down(1697, 590, 1)
    wait(0.10)
    vnc.mouse_up(1697, 590, 1)
    wait(0.36)
    vnc.mouse_move(1692, 585)
    vnc.mouse_move(1678, 583)
    vnc.mouse_move(1605, 567)
    vnc.mouse_move(1449, 535)
    vnc.mouse_move(1242, 461)
    vnc.mouse_move(989, 356)
    vnc.mouse_move(911, 328)
    vnc.mouse_move(705, 255)
    wait(0.03)
    vnc.mouse_move(631, 223)
    wait(0.03)
    vnc.mouse_move(629, 220)
    vnc.mouse_move(626, 218)
    wait(0.03)
    vnc.mouse_move(626, 209)
    vnc.mouse_move(624, 202)
    vnc.mouse_move(624, 200)
    vnc.mouse_move(622, 197)
    vnc.mouse_move(622, 193)
    vnc.mouse_move(620, 190)
    vnc.mouse_move(606, 186)
    vnc.mouse_move(590, 186)
    vnc.mouse_move(532, 174)
    vnc.mouse_move(509, 165)
    vnc.mouse_move(434, 149)
    vnc.mouse_move(431, 144)
    wait(0.09)
    vnc.mouse_move(438, 144)
    vnc.mouse_move(466, 151)
    vnc.mouse_move(528, 170)
    vnc.mouse_move(546, 174)
    vnc.mouse_move(548, 177)
    vnc.mouse_move(551, 179)
    vnc.mouse_move(555, 184)
    vnc.mouse_move(560, 188)
    vnc.mouse_move(562, 190)
    vnc.mouse_move(569, 195)
    vnc.mouse_move(571, 197)
    vnc.mouse_move(576, 197)
    vnc.mouse_move(578, 200)
    vnc.mouse_move(592, 204)
    vnc.mouse_move(601, 206)
    vnc.mouse_move(613, 211)
    wait(0.02)
    vnc.mouse_move(617, 216)
    wait(0.09)
    vnc.mouse_move(620, 216)
    vnc.mouse_move(622, 218)
    wait(0.03)
    vnc.mouse_move(624, 220)
    vnc.mouse_move(626, 223)
    vnc.mouse_move(629, 225)
    vnc.mouse_move(636, 229)
    vnc.mouse_move(645, 232)
    vnc.mouse_move(652, 232)
    vnc.mouse_move(659, 232)
    vnc.mouse_move(663, 232)
    vnc.mouse_move(668, 232)
    vnc.mouse_move(670, 232)
    vnc.mouse_move(675, 234)
    vnc.mouse_move(677, 236)
    vnc.mouse_move(679, 236)
    vnc.mouse_move(682, 239)
    wait(0.04)
    vnc.mouse_move(682, 241)
    wait(0.08)
    vnc.mouse_move(684, 241)
    wait(0.19)
    vnc.mouse_move(686, 243)
    wait(0.35)
    vnc.mouse_down(686, 243, 1)
    wait(0.08)
    vnc.mouse_up(686, 243, 1)
    wait(0.13)
    vnc.mouse_move(682, 243)
    vnc.mouse_move(663, 243)
    vnc.mouse_move(640, 241)
    vnc.mouse_move(631, 241)
    vnc.mouse_move(626, 239)
    wait(0.03)
    vnc.mouse_move(624, 239)
    wait(0.28)
    vnc.mouse_down(624, 239, 3)
    wait(0.09)
    vnc.mouse_up(624, 239, 3)
    wait(1.86)
    vnc.mouse_move(624, 241)
    vnc.mouse_move(631, 255)
    vnc.mouse_move(640, 280)
    vnc.mouse_move(649, 296)
    vnc.mouse_move(663, 317)
    vnc.mouse_move(677, 333)
    vnc.mouse_move(684, 344)
    vnc.mouse_move(693, 353)
    vnc.mouse_move(700, 367)
    vnc.mouse_move(705, 374)
    vnc.mouse_move(709, 383)
    vnc.mouse_move(714, 397)
    vnc.mouse_move(718, 429)
    vnc.mouse_move(721, 464)
    vnc.mouse_move(725, 491)
    vnc.mouse_move(730, 514)
    vnc.mouse_move(730, 519)
    vnc.mouse_move(732, 523)
    wait(0.07)
    vnc.mouse_move(732, 526)
    vnc.mouse_move(732, 533)
    vnc.mouse_move(732, 535)
    vnc.mouse_move(734, 540)
    vnc.mouse_move(734, 549)
    vnc.mouse_move(734, 560)
    vnc.mouse_move(734, 574)
    vnc.mouse_move(734, 592)
    vnc.mouse_move(734, 597)
    wait(0.13)
    vnc.mouse_move(734, 592)
    vnc.mouse_move(737, 588)
    vnc.mouse_move(741, 581)
    vnc.mouse_move(744, 576)
    wait(0.07)
    vnc.mouse_move(744, 574)
    wait(0.02)
    vnc.mouse_move(746, 572)
    vnc.mouse_move(746, 569)
    vnc.mouse_move(748, 565)
    wait(0.02)
    vnc.mouse_move(748, 560)
    vnc.mouse_move(753, 553)
    vnc.mouse_move(755, 549)
    vnc.mouse_move(760, 542)
    wait(0.92)
    vnc.mouse_move(769, 544)
    vnc.mouse_move(806, 546)
    vnc.mouse_move(966, 556)
    vnc.mouse_move(1283, 588)
    vnc.mouse_move(1508, 615)
    vnc.mouse_move(1554, 615)
    vnc.mouse_move(1564, 618)
    wait(0.17)
    vnc.mouse_move(1559, 618)
    vnc.mouse_move(1552, 618)
    vnc.mouse_move(1515, 618)
    vnc.mouse_move(1357, 597)
    vnc.mouse_move(1210, 583)
    vnc.mouse_move(1026, 574)
    vnc.mouse_move(875, 574)
    vnc.mouse_move(760, 574)
    wait(0.15)
    vnc.mouse_move(757, 572)
    vnc.mouse_move(755, 569)
    vnc.mouse_move(753, 567)
    vnc.mouse_move(751, 565)
    wait(0.05)
    vnc.mouse_move(748, 562)
    vnc.mouse_move(760, 562)
    vnc.mouse_move(767, 562)
    vnc.mouse_move(796, 562)
    vnc.mouse_move(806, 562)
    vnc.mouse_move(819, 562)
    vnc.mouse_move(826, 562)
    vnc.mouse_move(865, 567)
    vnc.mouse_move(909, 579)
    vnc.mouse_move(957, 588)
    vnc.mouse_move(1005, 597)
    vnc.mouse_move(1012, 599)
    vnc.mouse_move(1015, 599)
    wait(0.04)
    vnc.mouse_down(1015, 599, 1)
    wait(0.06)
    vnc.mouse_up(1015, 599, 1)
    wait(0.06)
    vnc.mouse_move(1017, 599)
    wait(0.02)
    vnc.mouse_move(999, 613)
    wait(0.02)
    vnc.mouse_move(943, 654)
    vnc.mouse_move(863, 714)
    wait(0.03)
    vnc.mouse_move(744, 820)
    vnc.mouse_move(688, 884)
    vnc.mouse_move(663, 925)
    vnc.mouse_move(654, 955)
    vnc.mouse_move(647, 985)
    vnc.mouse_move(647, 1006)
    vnc.mouse_move(647, 1024)
    vnc.mouse_move(647, 1031)
    vnc.mouse_move(647, 1045)
    vnc.mouse_move(647, 1056)
    vnc.mouse_move(647, 1070)
    wait(0.46)
    vnc.mouse_move(714, 1079)
    vnc.mouse_move(714, 1077)
    vnc.mouse_move(721, 1065)
    vnc.mouse_move(730, 1052)
    vnc.mouse_move(732, 1049)
    wait(0.25)
    vnc.mouse_down(732, 1049, 1)
    wait(0.09)
    vnc.mouse_up(732, 1049, 1)
    wait(0.33)
    vnc.mouse_move(734, 1049)
    vnc.mouse_move(737, 1040)
    vnc.mouse_move(739, 1029)
    vnc.mouse_move(746, 997)
    vnc.mouse_move(751, 990)
    vnc.mouse_move(764, 964)
    vnc.mouse_move(767, 960)
    vnc.mouse_move(776, 948)
    wait(0.17)
    vnc.mouse_move(778, 946)
    wait(0.02)
    vnc.mouse_move(780, 944)
    vnc.mouse_move(787, 941)
    vnc.mouse_move(796, 941)
    vnc.mouse_move(817, 939)
    vnc.mouse_move(822, 937)
    vnc.mouse_move(833, 935)
    vnc.mouse_move(845, 932)
    vnc.mouse_move(875, 930)
    vnc.mouse_move(900, 921)
    vnc.mouse_move(1028, 898)
    vnc.mouse_move(1095, 882)
    vnc.mouse_move(1118, 877)
    wait(0.04)
    vnc.mouse_move(1120, 875)
    vnc.mouse_move(1116, 866)
    vnc.mouse_move(1095, 854)
    vnc.mouse_move(1081, 852)
    vnc.mouse_move(1042, 836)
    vnc.mouse_move(1001, 820)
    vnc.mouse_move(987, 813)
    vnc.mouse_move(980, 806)
    vnc.mouse_move(978, 801)
    vnc.mouse_move(973, 797)
    wait(0.05)
    vnc.mouse_move(973, 792)
    vnc.mouse_move(969, 788)
    vnc.mouse_move(964, 781)
    vnc.mouse_move(960, 774)
    vnc.mouse_move(957, 771)
    wait(0.02)
    vnc.mouse_move(955, 771)
    vnc.mouse_move(950, 767)
    vnc.mouse_move(941, 762)
    vnc.mouse_move(932, 758)
    vnc.mouse_move(920, 753)
    vnc.mouse_move(909, 748)
    vnc.mouse_move(902, 744)
    vnc.mouse_move(895, 742)
    vnc.mouse_move(888, 735)
    vnc.mouse_move(881, 726)
    vnc.mouse_move(879, 723)
    wait(0.08)
    vnc.mouse_move(879, 719)
    vnc.mouse_move(881, 703)
    vnc.mouse_move(891, 691)
    vnc.mouse_move(897, 682)
    vnc.mouse_move(911, 664)
    vnc.mouse_move(939, 636)
    vnc.mouse_move(1012, 574)
    vnc.mouse_move(1056, 535)
    vnc.mouse_move(1088, 510)
    vnc.mouse_move(1095, 505)
    wait(0.02)
    vnc.mouse_move(1097, 505)
    wait(0.04)
    vnc.mouse_move(1097, 503)
    vnc.mouse_move(1102, 496)
    vnc.mouse_move(1104, 489)
    vnc.mouse_move(1106, 484)
    wait(0.07)
    vnc.mouse_move(1106, 477)
    vnc.mouse_move(1111, 471)
    vnc.mouse_move(1118, 459)
    wait(0.38)
    vnc.type_text('vir')
    wait(0.64)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.14)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.15)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.05)
    vnc.key_press(0xff31)  # Hangul
    wait(0.32)
    vnc.type_text('keyboard')
    wait(0.84)
    vnc.key_press(0xff08)  # BackSpace
    wait(1.62)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.50)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.03)
    vnc.key_press(0xff08)  # BackSpace
    wait(1.62)
    vnc.mouse_move(1106, 455)
    vnc.mouse_move(1093, 452)
    vnc.mouse_move(1058, 445)
    vnc.mouse_move(1035, 438)
    vnc.mouse_move(1028, 436)
    vnc.mouse_move(1019, 434)
    vnc.mouse_move(1010, 432)
    vnc.mouse_move(992, 432)
    vnc.mouse_move(989, 432)
    vnc.mouse_move(987, 432)
    vnc.mouse_move(985, 429)
    vnc.mouse_move(973, 422)
    vnc.mouse_move(969, 420)
    vnc.mouse_move(955, 413)
    wait(0.02)
    vnc.mouse_move(953, 411)
    wait(0.04)
    vnc.mouse_move(948, 409)
    wait(0.17)
    vnc.mouse_move(948, 406)
    vnc.mouse_move(946, 399)
    vnc.mouse_move(946, 390)
    wait(0.10)
    vnc.mouse_move(946, 388)
    wait(0.06)
    vnc.mouse_move(946, 386)
    vnc.mouse_move(946, 374)
    vnc.mouse_move(957, 351)
    vnc.mouse_move(960, 349)
    wait(0.22)
    vnc.mouse_down(960, 349, 1)
    wait(0.09)
    vnc.mouse_up(960, 349, 1)
    wait(0.79)
    vnc.mouse_move(962, 347)
    vnc.mouse_move(989, 335)
    vnc.mouse_move(1010, 328)
    vnc.mouse_move(1026, 324)
    wait(0.07)
    vnc.mouse_move(1028, 324)
    wait(0.03)
    vnc.mouse_move(1033, 324)
    vnc.mouse_move(1042, 324)
    vnc.mouse_move(1058, 326)
    vnc.mouse_move(1067, 328)
    vnc.mouse_move(1079, 333)
    vnc.mouse_move(1095, 337)
    vnc.mouse_move(1109, 340)
    vnc.mouse_move(1120, 342)
    vnc.mouse_move(1132, 347)
    vnc.mouse_move(1180, 356)
    vnc.mouse_move(1235, 363)
    vnc.mouse_move(1302, 376)
    vnc.mouse_move(1366, 390)
    vnc.mouse_move(1405, 409)
    vnc.mouse_move(1407, 411)
    vnc.mouse_move(1423, 420)
    vnc.mouse_move(1479, 461)
    vnc.mouse_move(1598, 567)
    vnc.mouse_move(1722, 691)
    vnc.mouse_move(1823, 801)
    vnc.mouse_move(1910, 930)
    vnc.mouse_move(1917, 957)
    vnc.mouse_move(1917, 960)
    wait(0.12)
    vnc.mouse_move(1917, 962)
    wait(4.63)
    vnc.mouse_move(1715, 990)
    vnc.wait_for_virtual_keyboard_input('virtual_keyboard', regions=VIRTUAL_KEYBOARDS, vars=vars)
    wait(0.08)
    vnc.mouse_move(1720, 909)
    vnc.mouse_move(1733, 866)
    vnc.mouse_move(1745, 840)
    vnc.mouse_move(1756, 820)
    vnc.mouse_move(1763, 799)
    vnc.mouse_move(1766, 790)
    vnc.mouse_move(1766, 783)
    vnc.mouse_move(1766, 781)
    vnc.mouse_move(1754, 778)
    vnc.mouse_move(1720, 778)
    vnc.wait_for_virtual_keyboard_input('virtual_keyboard', regions=VIRTUAL_KEYBOARDS, vars=vars)
    # [가상키보드: virtual_keyboard rel=(0.2475, 0.4463)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.5958, 0.4463)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.5866, 0.479)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.4049, 0.4836)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.372, 0.3598)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.2837, 0.5)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.3443, 0.5257)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.4793, 0.5257)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.5332, 0.5327)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.476, 0.6285)] (수동 입력 대기)
    # [가상키보드: virtual_keyboard rel=(0.476, 0.6285)] (수동 입력 대기)
    wait(3.00)
    vnc.mouse_move(1743, 813)
    vnc.mouse_move(1880, 813)
    wait(6.94)
    vnc.mouse_move(1887, 549)
    vnc.mouse_move(1745, 498)
    vnc.mouse_move(1603, 457)
    vnc.mouse_move(1456, 415)
    vnc.mouse_move(1322, 393)
    vnc.mouse_move(1162, 379)
    vnc.mouse_move(1120, 379)
    vnc.mouse_move(1118, 379)
    wait(0.12)
    vnc.mouse_move(1116, 379)
    vnc.mouse_move(1113, 381)
    wait(0.07)
    vnc.mouse_move(1113, 383)
    vnc.mouse_move(1111, 388)
    vnc.mouse_move(1111, 393)
    vnc.mouse_move(1111, 397)
    wait(0.03)
    vnc.mouse_move(1111, 399)
    vnc.mouse_move(1111, 404)
    vnc.mouse_move(1111, 406)
    vnc.mouse_move(1111, 409)
    vnc.mouse_move(1116, 413)
    vnc.mouse_move(1118, 413)
    vnc.mouse_move(1120, 415)
    wait(0.09)
    vnc.mouse_move(1123, 415)
    vnc.mouse_move(1120, 422)
    vnc.mouse_move(1104, 434)
    vnc.mouse_move(1090, 445)
    vnc.mouse_move(1081, 457)
    vnc.mouse_move(1077, 466)
    vnc.mouse_move(1072, 473)
    wait(0.02)
    vnc.mouse_move(1072, 475)
    vnc.mouse_move(1072, 482)
    vnc.mouse_move(1072, 491)
    vnc.mouse_move(1081, 505)
    vnc.mouse_move(1088, 517)
    vnc.mouse_move(1093, 530)
    vnc.mouse_move(1097, 551)
    vnc.wait_for_virtual_keyboard_input('virtual_keyboard', regions=VIRTUAL_KEYBOARDS, vars=vars)
    wait(0.91)
    vnc.mouse_move(764, 558)
    vnc.mouse_move(755, 542)
    vnc.mouse_move(705, 480)
    vnc.mouse_move(656, 429)
    vnc.mouse_move(610, 367)
    vnc.mouse_move(560, 308)
    vnc.mouse_move(498, 232)
    vnc.mouse_move(473, 202)
    vnc.mouse_move(463, 188)
    vnc.mouse_move(461, 186)
    wait(0.45)
    vnc.mouse_move(466, 186)
    vnc.mouse_move(491, 186)
    vnc.mouse_move(539, 188)
    vnc.mouse_move(686, 193)
    vnc.mouse_move(741, 193)
    vnc.mouse_move(925, 197)
    vnc.mouse_move(1063, 197)
    vnc.mouse_move(1315, 197)
    vnc.mouse_move(1398, 197)
    vnc.mouse_move(1550, 197)
    vnc.mouse_move(1733, 197)
    vnc.mouse_move(1779, 197)
    vnc.mouse_move(1880, 184)
    wait(1.35)
    vnc.mouse_move(1887, 461)
    vnc.mouse_move(1750, 415)
    vnc.mouse_move(1676, 402)
    vnc.mouse_move(1469, 383)
    vnc.mouse_move(1332, 379)
    vnc.mouse_move(1152, 379)
    vnc.mouse_move(1102, 379)
    vnc.mouse_move(964, 425)
    vnc.mouse_move(872, 457)
    vnc.mouse_move(783, 517)
    vnc.mouse_move(762, 537)
    vnc.wait_for_virtual_keyboard_input('virtual_keyboard', regions=VIRTUAL_KEYBOARDS, vars=vars)
    wait(0.44)
    vnc.mouse_move(1329, 503)
    vnc.mouse_move(1329, 475)
    vnc.mouse_move(1315, 425)
    vnc.mouse_move(1293, 406)
    vnc.mouse_move(1231, 379)
    vnc.mouse_move(1061, 365)
    vnc.mouse_move(996, 365)
    vnc.mouse_move(794, 365)
    vnc.mouse_move(679, 365)
    vnc.mouse_move(546, 374)
    vnc.mouse_move(519, 379)
    vnc.mouse_move(484, 402)
    vnc.mouse_move(477, 411)
    vnc.mouse_move(473, 436)
    vnc.mouse_move(473, 450)
    vnc.mouse_move(473, 494)
    vnc.mouse_move(473, 523)
    vnc.mouse_move(475, 553)
    vnc.mouse_move(477, 558)
    vnc.wait_for_virtual_keyboard_input('virtual_keyboard', regions=VIRTUAL_KEYBOARDS, vars=vars)
    wait(0.52)
    vnc.mouse_move(1745, 574)
    vnc.mouse_move(1835, 574)
    vnc.mouse_move(1906, 579)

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
    ap.add_argument("--var", action="append", default=[], help="KEY=VALUE 크레덴셜 변수")
    a = ap.parse_args()
    if hasattr(vnc, 'set_display_scale'):
        vnc.set_display_scale(a.scale)
    vnc.connect_vnc(a.host, a.port, a.password)
    try:
        replay(a.speed, vars=_parse_vars(a.var))
    finally:
        try:
            vnc.release_all()
        except AttributeError:
            pass
        vnc.disconnect_vnc()

if __name__ == "__main__":
    main()
