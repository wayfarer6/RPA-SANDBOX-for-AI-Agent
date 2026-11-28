# 2026-11-27-15-23-33.py - gui_recorder.py 생성 (이벤트 393개)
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
        _rec_path = os.environ.get('RPA_RECORDER_FILE', '/home/ssh1032007/Workspace/RPA-Sandbox/sample-rpa/gui_recorder-v4-with-robot.py')
        _spec = importlib.util.spec_from_file_location('gui_recorder', _rec_path)
        if _spec is None or _spec.loader is None:
            raise
        vnc = importlib.util.module_from_spec(_spec)
        sys.modules['gui_recorder'] = vnc
        _spec.loader.exec_module(vnc)

CREDENTIALS_SCHEMA = []

VIRTUAL_KEYBOARDS = {}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-27-15-23-33.py',
 'entrypoint': 'replay(speed=1.0, vars=dict)',
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [],
 'key_actions': [{'t': 1.5694,
                  'action': 'pointer_down',
                  'x': 1908,
                  'y': 34,
                  'nx': 0.994268,
                  'ny': 0.031511},
                 {'t': 4.9129,
                  'action': 'pointer_down',
                  'x': 1327,
                  'y': 282,
                  'nx': 0.691506,
                  'ny': 0.261353},
                 {'t': 5.5711,
                  'action': 'pointer_down',
                  'x': 1327,
                  'y': 259,
                  'nx': 0.691506,
                  'ny': 0.240037},
                 {'t': 6.2528,
                  'action': 'pointer_down',
                  'x': 1327,
                  'y': 252,
                  'nx': 0.691506,
                  'ny': 0.23355},
                 {'t': 7.815,
                  'action': 'pointer_down',
                  'x': 1467,
                  'y': 562,
                  'nx': 0.764461,
                  'ny': 0.520853},
                 {'t': 9.4514,
                  'action': 'pointer_down',
                  'x': 663,
                  'y': 291,
                  'nx': 0.345492,
                  'ny': 0.269694},
                 {'t': 22.6253,
                  'action': 'pointer_down',
                  'x': 298,
                  'y': 315,
                  'nx': 0.155289,
                  'ny': 0.291937},
                 {'t': 28.7832,
                  'action': 'pointer_down',
                  'x': 1014,
                  'y': 953,
                  'nx': 0.5284,
                  'ny': 0.883225}]}


def replay(speed=1.0, vars=None):
    def wait(sec):
        time.sleep(sec / speed)
    vars = dict(vars or {})
    if hasattr(vnc, 'set_source_resolution'):
        vnc.set_source_resolution(1920, 1080)

    vnc.mouse_move(50, 432)
    vnc.mouse_move(271, 280)
    vnc.mouse_move(353, 225)
    vnc.mouse_move(496, 110)
    vnc.mouse_move(505, 101)
    wait(0.25)
    vnc.mouse_move(509, 96)
    vnc.mouse_move(523, 96)
    vnc.mouse_move(564, 110)
    vnc.mouse_move(615, 179)
    vnc.mouse_move(688, 353)
    vnc.mouse_move(716, 455)
    vnc.mouse_move(723, 482)
    vnc.mouse_move(723, 487)
    vnc.mouse_move(723, 494)
    vnc.mouse_move(723, 503)
    vnc.mouse_move(721, 510)
    vnc.mouse_move(718, 521)
    vnc.mouse_move(716, 540)
    vnc.mouse_move(714, 553)
    vnc.mouse_move(714, 558)
    vnc.mouse_move(714, 588)
    vnc.mouse_move(714, 629)
    vnc.mouse_move(716, 647)
    vnc.mouse_move(718, 650)
    vnc.mouse_move(725, 659)
    vnc.mouse_move(734, 661)
    vnc.mouse_move(762, 664)
    vnc.mouse_move(785, 664)
    vnc.mouse_move(934, 618)
    vnc.mouse_move(1063, 567)
    vnc.mouse_move(1196, 507)
    vnc.mouse_move(1329, 448)
    vnc.mouse_move(1527, 360)
    vnc.mouse_move(1660, 301)
    vnc.mouse_move(1724, 268)
    vnc.mouse_move(1846, 190)
    vnc.mouse_move(1890, 149)
    vnc.mouse_move(1915, 108)
    wait(0.33)
    vnc.mouse_move(1917, 16)
    wait(0.03)
    vnc.mouse_move(1917, 18)
    vnc.mouse_move(1913, 27)
    vnc.mouse_move(1913, 32)
    wait(0.16)
    vnc.mouse_move(1910, 32)
    vnc.mouse_move(1908, 34)
    wait(0.12)
    vnc.mouse_down(1908, 34, 1)
    wait(0.07)
    vnc.mouse_up(1908, 34, 1)
    wait(0.09)
    vnc.mouse_move(1908, 32)
    vnc.mouse_move(1908, 30)
    vnc.mouse_move(1908, 0)
    wait(2.50)
    vnc.mouse_move(1522, 2)
    vnc.mouse_move(1380, 89)
    vnc.mouse_move(1334, 122)
    vnc.mouse_move(1325, 126)
    wait(0.03)
    vnc.mouse_move(1322, 128)
    vnc.mouse_move(1320, 135)
    wait(0.05)
    vnc.mouse_move(1318, 138)
    vnc.mouse_move(1318, 142)
    vnc.mouse_move(1311, 156)
    vnc.mouse_move(1309, 158)
    vnc.mouse_move(1309, 165)
    vnc.mouse_move(1309, 172)
    vnc.mouse_move(1313, 190)
    vnc.mouse_move(1313, 211)
    vnc.mouse_move(1313, 239)
    vnc.mouse_move(1313, 255)
    wait(0.13)
    vnc.mouse_move(1313, 259)
    vnc.mouse_move(1313, 262)
    vnc.mouse_move(1318, 271)
    vnc.mouse_move(1322, 275)
    vnc.mouse_move(1325, 280)
    vnc.mouse_move(1327, 282)
    wait(0.12)
    vnc.mouse_down(1327, 282, 1)
    wait(0.08)
    vnc.mouse_up(1327, 282, 1)
    wait(0.35)
    vnc.mouse_move(1327, 280)
    vnc.mouse_move(1327, 268)
    vnc.mouse_move(1327, 266)
    wait(0.02)
    vnc.mouse_move(1327, 262)
    wait(0.12)
    vnc.mouse_move(1327, 259)
    wait(0.06)
    vnc.mouse_down(1327, 259, 1)
    wait(0.08)
    vnc.mouse_up(1327, 259, 1)
    wait(0.30)
    vnc.mouse_move(1327, 257)
    vnc.mouse_move(1327, 255)
    vnc.mouse_move(1327, 252)
    wait(0.27)
    vnc.mouse_down(1327, 252, 3)
    wait(0.06)
    vnc.mouse_up(1327, 252, 3)
    wait(0.07)
    vnc.mouse_move(1329, 250)
    vnc.mouse_move(1334, 252)
    wait(0.06)
    vnc.mouse_move(1336, 257)
    vnc.mouse_move(1338, 262)
    vnc.mouse_move(1359, 310)
    vnc.mouse_move(1398, 383)
    vnc.mouse_move(1440, 471)
    vnc.mouse_move(1442, 519)
    vnc.mouse_move(1442, 544)
    vnc.mouse_move(1442, 551)
    vnc.mouse_move(1442, 558)
    vnc.mouse_move(1442, 565)
    vnc.mouse_move(1437, 581)
    vnc.mouse_move(1435, 590)
    vnc.mouse_move(1433, 599)
    vnc.mouse_move(1433, 606)
    vnc.mouse_move(1430, 618)
    vnc.mouse_move(1428, 622)
    vnc.mouse_move(1428, 624)
    wait(0.07)
    vnc.mouse_move(1428, 627)
    vnc.mouse_move(1428, 629)
    vnc.mouse_move(1428, 631)
    wait(0.12)
    vnc.mouse_move(1430, 627)
    vnc.mouse_move(1435, 615)
    vnc.mouse_move(1444, 602)
    vnc.mouse_move(1449, 592)
    wait(0.07)
    vnc.mouse_move(1451, 592)
    vnc.mouse_move(1453, 588)
    vnc.mouse_move(1453, 585)
    vnc.mouse_move(1456, 583)
    wait(0.03)
    vnc.mouse_move(1456, 581)
    wait(0.06)
    vnc.mouse_move(1458, 579)
    wait(0.25)
    vnc.mouse_move(1462, 569)
    vnc.mouse_move(1465, 567)
    wait(0.06)
    vnc.mouse_move(1467, 565)
    vnc.mouse_move(1467, 562)
    wait(0.25)
    vnc.mouse_down(1467, 562, 1)
    wait(0.07)
    vnc.mouse_up(1467, 562, 1)
    wait(0.11)
    vnc.mouse_move(1472, 558)
    vnc.mouse_move(1518, 510)
    vnc.mouse_move(1619, 432)
    vnc.mouse_move(1729, 335)
    vnc.mouse_move(1848, 229)
    wait(0.82)
    vnc.mouse_move(1678, 75)
    vnc.mouse_move(1673, 77)
    vnc.mouse_move(1672, 77)
    vnc.mouse_move(1666, 81)
    vnc.mouse_move(1661, 83)
    vnc.mouse_move(1653, 88)
    vnc.mouse_move(1647, 90)
    vnc.mouse_move(1625, 99)
    vnc.mouse_move(1610, 109)
    vnc.mouse_move(1590, 121)
    vnc.mouse_move(1562, 139)
    vnc.mouse_move(1476, 188)
    vnc.mouse_move(1405, 219)
    vnc.mouse_move(1325, 246)
    vnc.mouse_move(1250, 263)
    vnc.mouse_move(1141, 265)
    vnc.mouse_move(1099, 265)
    vnc.mouse_move(970, 265)
    vnc.mouse_move(871, 273)
    vnc.mouse_move(778, 280)
    vnc.mouse_move(720, 282)
    vnc.mouse_move(676, 286)
    vnc.mouse_move(669, 289)
    vnc.mouse_move(663, 291)
    wait(0.17)
    vnc.mouse_down(663, 291, 1)
    wait(0.08)
    vnc.mouse_up(663, 291, 1)
    wait(0.43)
    vnc.type_text('start edge')
    wait(1.40)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.12)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.12)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.14)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.50)
    vnc.type_text('msedge')
    wait(0.56)
    vnc.key_press(0xff0d)  # Return
    wait(1.23)
    vnc.mouse_move(662, 290)
    wait(0.14)
    vnc.mouse_move(662, 289)
    vnc.mouse_move(662, 280)
    vnc.mouse_move(664, 275)
    wait(0.04)
    vnc.mouse_move(665, 272)
    vnc.mouse_move(680, 250)
    vnc.mouse_move(703, 211)
    vnc.mouse_move(723, 180)
    vnc.mouse_move(731, 168)
    vnc.mouse_move(735, 160)
    vnc.mouse_move(737, 155)
    vnc.mouse_move(741, 149)
    vnc.mouse_move(743, 145)
    vnc.mouse_move(747, 139)
    wait(0.94)
    vnc.type_text('juiceshop')
    wait(0.24)
    vnc.key_press(0xff0d)  # Return
    wait(1.83)
    vnc.mouse_move(744, 140)
    vnc.mouse_move(742, 143)
    vnc.mouse_move(741, 143)
    vnc.mouse_move(740, 143)
    wait(0.15)
    vnc.mouse_move(737, 144)
    wait(0.03)
    vnc.mouse_move(736, 145)
    wait(0.26)
    vnc.mouse_move(731, 149)
    vnc.mouse_move(701, 167)
    vnc.mouse_move(653, 199)
    vnc.mouse_move(605, 225)
    vnc.mouse_move(565, 246)
    vnc.mouse_move(499, 269)
    vnc.mouse_move(475, 276)
    vnc.mouse_move(399, 298)
    vnc.mouse_move(359, 306)
    vnc.mouse_move(329, 309)
    vnc.mouse_move(309, 313)
    vnc.mouse_move(301, 314)
    vnc.mouse_move(298, 315)
    wait(0.30)
    vnc.mouse_down(298, 315, 1)
    wait(0.09)
    vnc.mouse_up(298, 315, 1)
    wait(2.80)
    vnc.mouse_move(366, 313)
    vnc.mouse_move(516, 313)
    vnc.mouse_move(606, 313)
    vnc.mouse_move(667, 313)
    vnc.mouse_move(738, 313)
    vnc.mouse_move(763, 313)
    vnc.mouse_move(840, 313)
    vnc.mouse_move(894, 313)
    vnc.mouse_move(941, 313)
    vnc.mouse_move(980, 313)
    vnc.mouse_move(1006, 313)
    vnc.mouse_move(1049, 313)
    vnc.mouse_move(1081, 313)
    vnc.mouse_move(1178, 313)
    vnc.mouse_move(1232, 313)
    vnc.mouse_move(1267, 313)
    vnc.mouse_move(1273, 313)
    vnc.mouse_move(1278, 313)
    vnc.mouse_move(1300, 313)
    vnc.mouse_move(1357, 313)
    vnc.mouse_move(1425, 308)
    vnc.mouse_move(1493, 303)
    vnc.mouse_move(1544, 295)
    vnc.mouse_move(1548, 293)
    vnc.mouse_move(1553, 291)
    vnc.mouse_move(1563, 290)
    vnc.mouse_move(1619, 282)
    vnc.mouse_move(1646, 278)
    vnc.mouse_move(1717, 270)
    vnc.mouse_move(1732, 270)
    wait(0.29)
    vnc.mouse_move(1731, 270)
    vnc.mouse_move(1730, 272)
    vnc.mouse_move(1724, 275)
    vnc.mouse_move(1712, 289)
    vnc.mouse_move(1703, 298)
    vnc.mouse_move(1697, 307)
    vnc.mouse_move(1691, 320)
    vnc.mouse_move(1683, 334)
    vnc.mouse_move(1670, 348)
    vnc.mouse_move(1655, 366)
    vnc.mouse_move(1636, 385)
    vnc.mouse_move(1625, 394)
    vnc.mouse_move(1624, 396)
    wait(0.09)
    vnc.mouse_move(1623, 397)
    vnc.mouse_move(1622, 398)
    vnc.mouse_move(1617, 402)
    vnc.mouse_move(1613, 404)
    vnc.mouse_move(1612, 405)
    wait(0.04)
    vnc.mouse_click(1612, 405, 5)
    wait(0.07)
    vnc.mouse_click(1612, 405, 5)
    wait(0.15)
    vnc.mouse_move(1602, 413)
    vnc.mouse_move(1583, 425)
    vnc.mouse_move(1557, 443)
    vnc.mouse_move(1531, 465)
    vnc.mouse_move(1472, 494)
    vnc.mouse_move(1397, 540)
    vnc.mouse_move(1300, 591)
    vnc.mouse_move(1169, 649)
    vnc.mouse_move(1130, 664)
    vnc.mouse_move(1052, 690)
    vnc.mouse_move(1013, 709)
    vnc.mouse_move(963, 742)
    vnc.mouse_move(949, 754)
    vnc.mouse_move(921, 772)
    vnc.mouse_move(898, 784)
    vnc.mouse_move(883, 794)
    vnc.mouse_move(870, 798)
    vnc.mouse_move(864, 800)
    vnc.mouse_move(857, 805)
    vnc.mouse_move(848, 809)
    vnc.mouse_move(825, 812)
    vnc.mouse_move(817, 814)
    vnc.mouse_move(804, 815)
    vnc.mouse_move(802, 815)
    vnc.mouse_move(800, 815)
    wait(0.05)
    vnc.mouse_click(800, 815, 5)
    wait(0.06)
    vnc.mouse_click(800, 815, 5)
    wait(0.31)
    vnc.mouse_move(800, 816)
    vnc.mouse_move(800, 821)
    vnc.mouse_move(805, 838)
    vnc.mouse_move(821, 867)
    vnc.mouse_move(855, 916)
    vnc.mouse_move(916, 972)
    vnc.mouse_move(951, 985)
    vnc.mouse_move(969, 987)
    vnc.mouse_move(975, 987)
    vnc.mouse_move(981, 984)
    vnc.mouse_move(987, 976)
    vnc.mouse_move(1002, 964)
    vnc.mouse_move(1006, 959)
    vnc.mouse_move(1014, 953)
    wait(0.81)
    vnc.mouse_down(1014, 953, 1)
    wait(0.10)
    vnc.mouse_up(1014, 953, 1)
    wait(1.29)
    vnc.mouse_move(1015, 952)
    vnc.mouse_move(1008, 941)
    vnc.mouse_move(989, 913)
    vnc.mouse_move(958, 882)
    vnc.mouse_move(906, 840)
    vnc.mouse_move(873, 815)
    vnc.mouse_move(829, 777)
    vnc.mouse_move(817, 766)
    vnc.mouse_move(798, 748)
    vnc.mouse_move(783, 735)
    vnc.mouse_move(774, 727)
    vnc.mouse_move(759, 711)
    vnc.mouse_move(742, 687)
    vnc.mouse_move(713, 645)
    vnc.mouse_move(664, 572)
    vnc.mouse_move(630, 523)
    vnc.mouse_move(605, 488)
    vnc.mouse_move(596, 470)
    vnc.mouse_move(595, 468)
    wait(0.85)
    vnc.mouse_move(597, 467)
    vnc.mouse_move(603, 467)
    vnc.mouse_move(618, 467)
    vnc.mouse_move(637, 467)
    vnc.mouse_move(680, 467)
    vnc.mouse_move(710, 467)
    vnc.mouse_move(851, 477)
    vnc.mouse_move(961, 479)
    vnc.mouse_move(1119, 479)
    vnc.mouse_move(1170, 479)
    vnc.mouse_move(1265, 479)
    vnc.mouse_move(1369, 479)
    vnc.mouse_move(1410, 479)
    wait(0.33)
    vnc.mouse_move(1412, 479)
    vnc.mouse_move(1415, 481)
    vnc.mouse_move(1421, 482)
    vnc.mouse_move(1443, 485)
    vnc.mouse_move(1495, 499)
    vnc.mouse_move(1636, 547)
    vnc.mouse_move(1695, 572)
    vnc.mouse_move(1853, 623)
    vnc.mouse_move(1896, 635)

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
