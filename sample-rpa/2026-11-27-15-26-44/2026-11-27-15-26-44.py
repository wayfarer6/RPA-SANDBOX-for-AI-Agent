# 2026-11-27-15-26-44.py - gui_recorder.py 생성 (이벤트 839개)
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

VIRTUAL_KEYBOARDS = {'virtual_keyboard': {'name': 'virtual_keyboard',
                      'bbox': [183, 558, 1541, 451],
                      'norm_bbox': [0.09557, 0.51744, 0.802532, 0.41744],
                      'resolution': [1920, 1080]}}

AI_CUA_MANIFEST = {'schema': 'rpa.cua_replacement.v1',
 'script': '2026-11-27-15-26-44.py',
 'entrypoint': 'replay(speed=1.0, vars=dict)',
 'resolution': [1920, 1080],
 'credentials': [],
 'virtual_keyboards': [{'name': 'virtual_keyboard',
                        'bbox': [183, 558, 1541, 451],
                        'norm_bbox': [0.09557, 0.51744, 0.802532, 0.41744],
                        'resolution': [1920, 1080]}],
 'key_actions': [{'t': 1.5308,
                  'action': 'pointer_down',
                  'x': 1893,
                  'y': 12,
                  'nx': 0.986451,
                  'ny': 0.011121},
                 {'t': 3.1882,
                  'action': 'pointer_down',
                  'x': 702,
                  'y': 1044,
                  'nx': 0.365816,
                  'ny': 0.967563},
                 {'t': 15.978,
                  'action': 'pointer_down',
                  'x': 769,
                  'y': 451,
                  'nx': 0.40073,
                  'ny': 0.41798},
                 {'t': 17.7339,
                  'action': 'pointer_down',
                  'x': 1249,
                  'y': 123,
                  'nx': 0.65086,
                  'ny': 0.113994},
                 {'t': 17.7772,
                  'action': 'pointer_down',
                  'x': 1249,
                  'y': 123,
                  'nx': 0.65086,
                  'ny': 0.113994},
                 {'t': 17.8126,
                  'action': 'pointer_down',
                  'x': 1249,
                  'y': 132,
                  'nx': 0.65086,
                  'ny': 0.122335},
                 {'t': 17.8296,
                  'action': 'pointer_down',
                  'x': 1249,
                  'y': 145,
                  'nx': 0.65086,
                  'ny': 0.134384},
                 {'t': 17.8467,
                  'action': 'pointer_down',
                  'x': 1254,
                  'y': 202,
                  'nx': 0.653465,
                  'ny': 0.18721},
                 {'t': 17.8631,
                  'action': 'pointer_down',
                  'x': 1271,
                  'y': 312,
                  'nx': 0.662324,
                  'ny': 0.289157},
                 {'t': 17.8808,
                  'action': 'pointer_down',
                  'x': 1280,
                  'y': 353,
                  'nx': 0.667014,
                  'ny': 0.327155},
                 {'t': 17.8975,
                  'action': 'pointer_down',
                  'x': 1305,
                  'y': 460,
                  'nx': 0.680042,
                  'ny': 0.426321},
                 {'t': 17.9148,
                  'action': 'pointer_down',
                  'x': 1322,
                  'y': 526,
                  'nx': 0.6889,
                  'ny': 0.487488},
                 {'t': 17.9337,
                  'action': 'pointer_down',
                  'x': 1337,
                  'y': 584,
                  'nx': 0.696717,
                  'ny': 0.541242},
                 {'t': 17.9501,
                  'action': 'pointer_down',
                  'x': 1339,
                  'y': 591,
                  'nx': 0.697759,
                  'ny': 0.547729},
                 {'t': 18.2497,
                  'action': 'pointer_down',
                  'x': 1337,
                  'y': 590,
                  'nx': 0.696717,
                  'ny': 0.546803},
                 {'t': 18.266,
                  'action': 'pointer_down',
                  'x': 1337,
                  'y': 589,
                  'nx': 0.696717,
                  'ny': 0.545876},
                 {'t': 18.2837,
                  'action': 'pointer_down',
                  'x': 1336,
                  'y': 588,
                  'nx': 0.696196,
                  'ny': 0.544949},
                 {'t': 18.3005,
                  'action': 'pointer_down',
                  'x': 1336,
                  'y': 586,
                  'nx': 0.696196,
                  'ny': 0.543095},
                 {'t': 18.3267,
                  'action': 'pointer_down',
                  'x': 1336,
                  'y': 585,
                  'nx': 0.696196,
                  'ny': 0.542169},
                 {'t': 18.3284,
                  'action': 'pointer_down',
                  'x': 1335,
                  'y': 584,
                  'nx': 0.695675,
                  'ny': 0.541242},
                 {'t': 19.0619,
                  'action': 'pointer_down',
                  'x': 1201,
                  'y': 150,
                  'nx': 0.625847,
                  'ny': 0.139018},
                 {'t': 19.5223,
                  'action': 'pointer_down',
                  'x': 1158,
                  'y': 105,
                  'nx': 0.603439,
                  'ny': 0.097312},
                 {'t': 19.8979,
                  'action': 'pointer_down',
                  'x': 1149,
                  'y': 75,
                  'nx': 0.598749,
                  'ny': 0.069509},
                 {'t': 28.4601,
                  'action': 'pointer_down',
                  'x': 398,
                  'y': 697,
                  'nx': 0.2074,
                  'ny': 0.645968,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.1396, 0.3089]},
                 {'t': 28.7201,
                  'action': 'pointer_down',
                  'x': 475,
                  'y': 694,
                  'nx': 0.247525,
                  'ny': 0.643188,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.1896, 0.3022]},
                 {'t': 28.9683,
                  'action': 'pointer_down',
                  'x': 497,
                  'y': 696,
                  'nx': 0.258989,
                  'ny': 0.645042,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.2039, 0.3067]},
                 {'t': 29.1618,
                  'action': 'pointer_down',
                  'x': 770,
                  'y': 721,
                  'nx': 0.401251,
                  'ny': 0.668211,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3812, 0.3622]},
                 {'t': 29.3647,
                  'action': 'pointer_down',
                  'x': 770,
                  'y': 721,
                  'nx': 0.401251,
                  'ny': 0.668211,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3812, 0.3622]},
                 {'t': 29.3919,
                  'action': 'pointer_down',
                  'x': 771,
                  'y': 721,
                  'nx': 0.401772,
                  'ny': 0.668211,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3818, 0.3622]},
                 {'t': 29.4086,
                  'action': 'pointer_down',
                  'x': 772,
                  'y': 722,
                  'nx': 0.402293,
                  'ny': 0.669138,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3825, 0.3644]},
                 {'t': 29.4254,
                  'action': 'pointer_down',
                  'x': 772,
                  'y': 725,
                  'nx': 0.402293,
                  'ny': 0.671918,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3825, 0.3711]},
                 {'t': 29.556,
                  'action': 'pointer_down',
                  'x': 685,
                  'y': 759,
                  'nx': 0.356957,
                  'ny': 0.703429,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.326, 0.4467]},
                 {'t': 29.752,
                  'action': 'pointer_down',
                  'x': 698,
                  'y': 762,
                  'nx': 0.363731,
                  'ny': 0.706209,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3344, 0.4533]},
                 {'t': 29.7623,
                  'action': 'pointer_down',
                  'x': 699,
                  'y': 762,
                  'nx': 0.364252,
                  'ny': 0.706209,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3351, 0.4533]},
                 {'t': 29.8216,
                  'action': 'pointer_down',
                  'x': 702,
                  'y': 762,
                  'nx': 0.365816,
                  'ny': 0.706209,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.337, 0.4533]},
                 {'t': 29.944,
                  'action': 'pointer_down',
                  'x': 868,
                  'y': 759,
                  'nx': 0.452319,
                  'ny': 0.703429,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4448, 0.4467]},
                 {'t': 30.1219,
                  'action': 'pointer_down',
                  'x': 877,
                  'y': 739,
                  'nx': 0.457009,
                  'ny': 0.684893,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4506, 0.4022]},
                 {'t': 30.1839,
                  'action': 'pointer_down',
                  'x': 877,
                  'y': 739,
                  'nx': 0.457009,
                  'ny': 0.684893,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4506, 0.4022]},
                 {'t': 30.3104,
                  'action': 'pointer_down',
                  'x': 752,
                  'y': 765,
                  'nx': 0.391871,
                  'ny': 0.70899,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3695, 0.46]},
                 {'t': 30.325,
                  'action': 'pointer_down',
                  'x': 747,
                  'y': 767,
                  'nx': 0.389265,
                  'ny': 0.710843,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3662, 0.4644]},
                 {'t': 30.3425,
                  'action': 'pointer_down',
                  'x': 744,
                  'y': 770,
                  'nx': 0.387702,
                  'ny': 0.713624,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3643, 0.4711]},
                 {'t': 30.359,
                  'action': 'pointer_down',
                  'x': 742,
                  'y': 772,
                  'nx': 0.38666,
                  'ny': 0.715477,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.363, 0.4756]},
                 {'t': 30.3717,
                  'action': 'pointer_down',
                  'x': 740,
                  'y': 773,
                  'nx': 0.385618,
                  'ny': 0.716404,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3617, 0.4778]},
                 {'t': 30.5122,
                  'action': 'pointer_down',
                  'x': 730,
                  'y': 775,
                  'nx': 0.380406,
                  'ny': 0.718258,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3552, 0.4822]},
                 {'t': 30.7119,
                  'action': 'pointer_down',
                  'x': 1192,
                  'y': 773,
                  'nx': 0.621157,
                  'ny': 0.716404,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6552, 0.4778]},
                 {'t': 30.922,
                  'action': 'pointer_down',
                  'x': 1162,
                  'y': 753,
                  'nx': 0.605524,
                  'ny': 0.697868,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6357, 0.4333]},
                 {'t': 31.1083,
                  'action': 'pointer_down',
                  'x': 882,
                  'y': 765,
                  'nx': 0.459614,
                  'ny': 0.70899,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4539, 0.46]},
                 {'t': 31.2778,
                  'action': 'pointer_down',
                  'x': 664,
                  'y': 766,
                  'nx': 0.346014,
                  'ny': 0.709917,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3123, 0.4622]},
                 {'t': 31.478,
                  'action': 'pointer_down',
                  'x': 640,
                  'y': 725,
                  'nx': 0.333507,
                  'ny': 0.671918,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.2968, 0.3711]},
                 {'t': 31.4914,
                  'action': 'pointer_down',
                  'x': 650,
                  'y': 715,
                  'nx': 0.338718,
                  'ny': 0.662651,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3032, 0.3489]},
                 {'t': 31.5084,
                  'action': 'pointer_down',
                  'x': 661,
                  'y': 705,
                  'nx': 0.34445,
                  'ny': 0.653383,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3104, 0.3267]},
                 {'t': 31.5259,
                  'action': 'pointer_down',
                  'x': 667,
                  'y': 704,
                  'nx': 0.347577,
                  'ny': 0.652456,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3143, 0.3244]},
                 {'t': 31.543,
                  'action': 'pointer_down',
                  'x': 672,
                  'y': 704,
                  'nx': 0.350182,
                  'ny': 0.652456,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3175, 0.3244]},
                 {'t': 31.5607,
                  'action': 'pointer_down',
                  'x': 698,
                  'y': 704,
                  'nx': 0.363731,
                  'ny': 0.652456,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3344, 0.3244]},
                 {'t': 31.5735,
                  'action': 'pointer_down',
                  'x': 720,
                  'y': 704,
                  'nx': 0.375195,
                  'ny': 0.652456,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3487, 0.3244]},
                 {'t': 31.698,
                  'action': 'pointer_down',
                  'x': 953,
                  'y': 782,
                  'nx': 0.496613,
                  'ny': 0.724745,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5, 0.4978]},
                 {'t': 31.7086,
                  'action': 'pointer_down',
                  'x': 972,
                  'y': 789,
                  'nx': 0.506514,
                  'ny': 0.731233,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5123, 0.5133]},
                 {'t': 31.7252,
                  'action': 'pointer_down',
                  'x': 981,
                  'y': 793,
                  'nx': 0.511204,
                  'ny': 0.73494,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5182, 0.5222]},
                 {'t': 31.7429,
                  'action': 'pointer_down',
                  'x': 983,
                  'y': 793,
                  'nx': 0.512246,
                  'ny': 0.73494,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5195, 0.5222]},
                 {'t': 31.8942,
                  'action': 'pointer_down',
                  'x': 998,
                  'y': 806,
                  'nx': 0.520063,
                  'ny': 0.746988,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5292, 0.5511]},
                 {'t': 32.0996,
                  'action': 'pointer_down',
                  'x': 1238,
                  'y': 823,
                  'nx': 0.645128,
                  'ny': 0.762743,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6851, 0.5889]},
                 {'t': 32.3157,
                  'action': 'pointer_down',
                  'x': 1186,
                  'y': 798,
                  'nx': 0.61803,
                  'ny': 0.739574,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6513, 0.5333]},
                 {'t': 32.3313,
                  'action': 'pointer_down',
                  'x': 1184,
                  'y': 798,
                  'nx': 0.616988,
                  'ny': 0.739574,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.65, 0.5333]},
                 {'t': 32.3524,
                  'action': 'pointer_down',
                  'x': 1182,
                  'y': 798,
                  'nx': 0.615946,
                  'ny': 0.739574,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6487, 0.5333]},
                 {'t': 32.3636,
                  'action': 'pointer_down',
                  'x': 1178,
                  'y': 798,
                  'nx': 0.613861,
                  'ny': 0.739574,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6461, 0.5333]},
                 {'t': 32.4799,
                  'action': 'pointer_down',
                  'x': 911,
                  'y': 794,
                  'nx': 0.474726,
                  'ny': 0.735867,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4727, 0.5244]},
                 {'t': 32.4943,
                  'action': 'pointer_down',
                  'x': 910,
                  'y': 798,
                  'nx': 0.474205,
                  'ny': 0.739574,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4721, 0.5333]},
                 {'t': 32.5122,
                  'action': 'pointer_down',
                  'x': 907,
                  'y': 805,
                  'nx': 0.472642,
                  'ny': 0.746061,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4701, 0.5489]},
                 {'t': 32.5294,
                  'action': 'pointer_down',
                  'x': 906,
                  'y': 809,
                  'nx': 0.472121,
                  'ny': 0.749768,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4695, 0.5578]},
                 {'t': 32.5468,
                  'action': 'pointer_down',
                  'x': 904,
                  'y': 812,
                  'nx': 0.471079,
                  'ny': 0.752549,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4682, 0.5644]},
                 {'t': 32.5494,
                  'action': 'pointer_down',
                  'x': 898,
                  'y': 818,
                  'nx': 0.467952,
                  'ny': 0.758109,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4643, 0.5778]},
                 {'t': 32.6523,
                  'action': 'pointer_down',
                  'x': 822,
                  'y': 849,
                  'nx': 0.428348,
                  'ny': 0.78684,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4149, 0.6467]},
                 {'t': 32.6654,
                  'action': 'pointer_down',
                  'x': 821,
                  'y': 852,
                  'nx': 0.427827,
                  'ny': 0.78962,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4143, 0.6533]},
                 {'t': 32.8262,
                  'action': 'pointer_down',
                  'x': 1049,
                  'y': 849,
                  'nx': 0.546639,
                  'ny': 0.78684,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5623, 0.6467]},
                 {'t': 33.0262,
                  'action': 'pointer_down',
                  'x': 1080,
                  'y': 838,
                  'nx': 0.562793,
                  'ny': 0.776645,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5825, 0.6222]},
                 {'t': 33.1946,
                  'action': 'pointer_down',
                  'x': 698,
                  'y': 826,
                  'nx': 0.363731,
                  'ny': 0.765524,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3344, 0.5956]},
                 {'t': 33.3919,
                  'action': 'pointer_down',
                  'x': 650,
                  'y': 797,
                  'nx': 0.338718,
                  'ny': 0.738647,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3032, 0.5311]},
                 {'t': 33.5862,
                  'action': 'pointer_down',
                  'x': 707,
                  'y': 715,
                  'nx': 0.368421,
                  'ny': 0.662651,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3403, 0.3489]},
                 {'t': 33.5966,
                  'action': 'pointer_down',
                  'x': 709,
                  'y': 715,
                  'nx': 0.369463,
                  'ny': 0.662651,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3416, 0.3489]},
                 {'t': 33.6134,
                  'action': 'pointer_down',
                  'x': 715,
                  'y': 716,
                  'nx': 0.37259,
                  'ny': 0.663577,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3455, 0.3511]},
                 {'t': 33.6307,
                  'action': 'pointer_down',
                  'x': 720,
                  'y': 716,
                  'nx': 0.375195,
                  'ny': 0.663577,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3487, 0.3511]},
                 {'t': 33.6477,
                  'action': 'pointer_down',
                  'x': 763,
                  'y': 720,
                  'nx': 0.397603,
                  'ny': 0.667285,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.3766, 0.36]},
                 {'t': 33.6498,
                  'action': 'pointer_down',
                  'x': 799,
                  'y': 722,
                  'nx': 0.416363,
                  'ny': 0.669138,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.4, 0.3644]},
                 {'t': 33.7576,
                  'action': 'pointer_down',
                  'x': 1103,
                  'y': 722,
                  'nx': 0.574779,
                  'ny': 0.669138,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5974, 0.3644]},
                 {'t': 33.7822,
                  'action': 'pointer_down',
                  'x': 1104,
                  'y': 724,
                  'nx': 0.5753,
                  'ny': 0.670992,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.5981, 0.3689]},
                 {'t': 33.9319,
                  'action': 'pointer_down',
                  'x': 1138,
                  'y': 789,
                  'nx': 0.593017,
                  'ny': 0.731233,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6201, 0.5133]},
                 {'t': 34.1277,
                  'action': 'pointer_down',
                  'x': 1515,
                  'y': 793,
                  'nx': 0.789474,
                  'ny': 0.73494,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.8649, 0.5222]},
                 {'t': 34.316,
                  'action': 'pointer_down',
                  'x': 1505,
                  'y': 749,
                  'nx': 0.784263,
                  'ny': 0.694161,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.8584, 0.4244]},
                 {'t': 34.3329,
                  'action': 'pointer_down',
                  'x': 1505,
                  'y': 748,
                  'nx': 0.784263,
                  'ny': 0.693234,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.8584, 0.4222]},
                 {'t': 34.3824,
                  'action': 'pointer_down',
                  'x': 1503,
                  'y': 748,
                  'nx': 0.78322,
                  'ny': 0.693234,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.8571, 0.4222]},
                 {'t': 34.3854,
                  'action': 'pointer_down',
                  'x': 1501,
                  'y': 748,
                  'nx': 0.782178,
                  'ny': 0.693234,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.8558, 0.4222]},
                 {'t': 34.4861,
                  'action': 'pointer_down',
                  'x': 1311,
                  'y': 699,
                  'nx': 0.683168,
                  'ny': 0.647822,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.7325, 0.3133]},
                 {'t': 34.4998,
                  'action': 'pointer_down',
                  'x': 1309,
                  'y': 699,
                  'nx': 0.682126,
                  'ny': 0.647822,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.7312, 0.3133]},
                 {'t': 34.5166,
                  'action': 'pointer_down',
                  'x': 1305,
                  'y': 704,
                  'nx': 0.680042,
                  'ny': 0.652456,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.7286, 0.3244]},
                 {'t': 34.5333,
                  'action': 'pointer_down',
                  'x': 1299,
                  'y': 720,
                  'nx': 0.676915,
                  'ny': 0.667285,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.7247, 0.36]},
                 {'t': 34.5474,
                  'action': 'pointer_down',
                  'x': 1265,
                  'y': 759,
                  'nx': 0.659197,
                  'ny': 0.703429,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.7026, 0.4467]},
                 {'t': 34.6364,
                  'action': 'pointer_down',
                  'x': 1125,
                  'y': 800,
                  'nx': 0.586243,
                  'ny': 0.741427,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6117, 0.5378]},
                 {'t': 34.7136,
                  'action': 'pointer_down',
                  'x': 1124,
                  'y': 801,
                  'nx': 0.585722,
                  'ny': 0.742354,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.611, 0.54]},
                 {'t': 34.8097,
                  'action': 'pointer_down',
                  'x': 1178,
                  'y': 803,
                  'nx': 0.613861,
                  'ny': 0.744208,
                  'vkbd': 'virtual_keyboard',
                  'vkbd_rel': [0.6461, 0.5444]}]}


def replay(speed=1.0, vars=None):
    def wait(sec):
        time.sleep(sec / speed)
    vars = dict(vars or {})
    if hasattr(vnc, 'set_source_resolution'):
        vnc.set_source_resolution(1920, 1080)

    vnc.mouse_move(1809, 100)
    wait(0.21)
    vnc.mouse_move(1811, 100)
    vnc.mouse_move(1815, 101)
    vnc.mouse_move(1871, 104)
    vnc.mouse_move(1900, 106)
    wait(0.52)
    vnc.mouse_move(1915, 483)
    vnc.mouse_move(1883, 405)
    vnc.mouse_move(1873, 340)
    vnc.mouse_move(1873, 286)
    vnc.mouse_move(1879, 228)
    vnc.mouse_move(1885, 200)
    vnc.mouse_move(1887, 180)
    vnc.mouse_move(1887, 168)
    vnc.mouse_move(1887, 161)
    vnc.mouse_move(1885, 157)
    vnc.mouse_move(1884, 155)
    vnc.mouse_move(1883, 149)
    vnc.mouse_move(1883, 143)
    vnc.mouse_move(1881, 135)
    vnc.mouse_move(1881, 129)
    vnc.mouse_move(1878, 121)
    vnc.mouse_move(1878, 115)
    vnc.mouse_move(1878, 109)
    vnc.mouse_move(1877, 100)
    vnc.mouse_move(1877, 84)
    vnc.mouse_move(1877, 80)
    vnc.mouse_move(1877, 75)
    vnc.mouse_move(1877, 69)
    vnc.mouse_move(1877, 59)
    vnc.mouse_move(1879, 50)
    vnc.mouse_move(1881, 48)
    vnc.mouse_move(1883, 38)
    vnc.mouse_move(1883, 36)
    vnc.mouse_move(1884, 32)
    vnc.mouse_move(1884, 31)
    wait(0.04)
    vnc.mouse_move(1887, 26)
    vnc.mouse_move(1887, 25)
    vnc.mouse_move(1887, 24)
    vnc.mouse_move(1888, 22)
    wait(0.04)
    vnc.mouse_move(1889, 19)
    vnc.mouse_move(1890, 15)
    vnc.mouse_move(1892, 13)
    wait(0.02)
    vnc.mouse_move(1893, 12)
    wait(0.06)
    vnc.mouse_down(1893, 12, 1)
    wait(0.08)
    vnc.mouse_up(1893, 12, 1)
    wait(0.09)
    vnc.mouse_move(1888, 15)
    vnc.mouse_move(1851, 41)
    vnc.mouse_move(1774, 87)
    vnc.mouse_move(1645, 167)
    vnc.mouse_move(1453, 274)
    vnc.mouse_move(1395, 298)
    vnc.mouse_move(1295, 342)
    vnc.mouse_move(1234, 364)
    vnc.mouse_move(1217, 370)
    wait(0.09)
    vnc.mouse_move(1217, 368)
    vnc.mouse_move(1222, 360)
    vnc.mouse_move(1233, 347)
    vnc.mouse_move(1249, 331)
    vnc.mouse_move(1262, 321)
    vnc.mouse_move(1271, 318)
    vnc.mouse_move(1272, 317)
    wait(0.11)
    vnc.mouse_move(1273, 323)
    vnc.mouse_move(1273, 342)
    vnc.mouse_move(1271, 400)
    vnc.mouse_move(1256, 502)
    vnc.mouse_move(1249, 575)
    wait(0.05)
    vnc.mouse_move(1234, 646)
    vnc.mouse_move(1207, 707)
    wait(0.04)
    vnc.mouse_move(1156, 782)
    vnc.mouse_move(1122, 823)
    vnc.mouse_move(1094, 841)
    vnc.mouse_move(1080, 846)
    vnc.mouse_move(1065, 848)
    vnc.mouse_move(1047, 849)
    vnc.mouse_move(1018, 854)
    vnc.mouse_move(997, 856)
    vnc.mouse_move(980, 857)
    vnc.mouse_move(960, 860)
    vnc.mouse_move(922, 865)
    vnc.mouse_move(896, 879)
    vnc.mouse_move(860, 911)
    vnc.mouse_move(819, 947)
    vnc.mouse_move(758, 996)
    vnc.mouse_move(714, 1027)
    vnc.mouse_move(670, 1059)
    vnc.mouse_move(651, 1076)
    wait(0.25)
    vnc.mouse_move(650, 1078)
    vnc.mouse_move(656, 1074)
    vnc.mouse_move(662, 1069)
    vnc.mouse_move(684, 1055)
    vnc.mouse_move(692, 1050)
    vnc.mouse_move(702, 1044)
    wait(0.29)
    vnc.mouse_down(702, 1044, 1)
    wait(0.07)
    vnc.mouse_up(702, 1044, 1)
    wait(1.09)
    vnc.mouse_move(706, 1050)
    vnc.mouse_move(713, 1060)
    vnc.mouse_move(716, 1063)
    vnc.mouse_move(718, 1064)
    vnc.mouse_move(720, 1064)
    vnc.mouse_move(731, 1043)
    vnc.mouse_move(738, 1013)
    vnc.mouse_move(741, 1003)
    vnc.mouse_move(741, 1002)
    vnc.mouse_move(743, 996)
    vnc.mouse_move(748, 992)
    vnc.mouse_move(758, 982)
    vnc.mouse_move(766, 973)
    vnc.mouse_move(783, 959)
    vnc.mouse_move(787, 957)
    vnc.mouse_move(802, 950)
    vnc.mouse_move(805, 947)
    vnc.mouse_move(816, 941)
    vnc.mouse_move(822, 936)
    vnc.mouse_move(831, 931)
    vnc.mouse_move(836, 928)
    vnc.mouse_move(844, 923)
    vnc.mouse_move(850, 919)
    vnc.mouse_move(865, 905)
    vnc.mouse_move(872, 897)
    vnc.mouse_move(874, 894)
    vnc.mouse_move(878, 885)
    vnc.mouse_move(879, 884)
    vnc.mouse_move(879, 880)
    vnc.mouse_move(881, 873)
    vnc.mouse_move(883, 856)
    vnc.mouse_move(884, 841)
    vnc.mouse_move(888, 817)
    vnc.mouse_move(890, 804)
    vnc.mouse_move(893, 793)
    vnc.mouse_move(895, 783)
    vnc.mouse_move(896, 780)
    vnc.mouse_move(896, 775)
    wait(0.20)
    vnc.mouse_move(885, 769)
    vnc.mouse_move(877, 765)
    vnc.mouse_move(870, 761)
    vnc.mouse_move(865, 758)
    vnc.mouse_move(862, 755)
    vnc.mouse_move(859, 748)
    vnc.mouse_move(855, 743)
    vnc.mouse_move(853, 736)
    vnc.mouse_move(850, 732)
    vnc.mouse_move(849, 727)
    vnc.mouse_move(848, 725)
    vnc.mouse_move(848, 724)
    vnc.mouse_move(848, 722)
    wait(0.05)
    vnc.mouse_move(849, 721)
    vnc.mouse_move(850, 721)
    vnc.mouse_move(853, 722)
    vnc.mouse_move(855, 725)
    vnc.mouse_move(856, 726)
    vnc.mouse_move(859, 728)
    vnc.mouse_move(859, 730)
    vnc.mouse_move(861, 733)
    vnc.mouse_move(862, 737)
    vnc.mouse_move(864, 742)
    vnc.mouse_move(865, 743)
    vnc.mouse_move(865, 745)
    vnc.mouse_move(865, 747)
    wait(0.03)
    vnc.mouse_move(865, 748)
    wait(0.14)
    vnc.mouse_move(866, 748)
    vnc.mouse_move(871, 748)
    vnc.mouse_move(876, 748)
    vnc.mouse_move(879, 749)
    vnc.mouse_move(884, 750)
    vnc.mouse_move(888, 750)
    vnc.mouse_move(893, 753)
    vnc.mouse_move(896, 754)
    vnc.mouse_move(902, 756)
    vnc.mouse_move(905, 758)
    vnc.mouse_move(907, 760)
    vnc.mouse_move(908, 760)
    vnc.mouse_move(910, 761)
    vnc.mouse_move(910, 762)
    vnc.mouse_move(911, 764)
    wait(1.37)
    vnc.mouse_move(906, 753)
    vnc.mouse_move(890, 687)
    vnc.mouse_move(879, 566)
    vnc.mouse_move(879, 556)
    vnc.mouse_move(881, 546)
    vnc.mouse_move(882, 543)
    vnc.mouse_move(883, 540)
    vnc.mouse_move(884, 539)
    vnc.mouse_move(885, 539)
    vnc.mouse_move(887, 539)
    vnc.mouse_move(889, 538)
    vnc.mouse_move(890, 538)
    wait(0.03)
    vnc.mouse_move(890, 539)
    wait(0.05)
    vnc.mouse_move(884, 535)
    vnc.mouse_move(876, 519)
    vnc.mouse_move(873, 477)
    vnc.mouse_move(877, 455)
    vnc.mouse_move(883, 438)
    vnc.mouse_move(887, 431)
    vnc.mouse_move(894, 422)
    vnc.mouse_move(902, 414)
    wait(0.19)
    vnc.type_text('virtual key')
    wait(0.99)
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
    wait(0.04)
    vnc.key_press(0xff08)  # BackSpace
    wait(0.33)
    vnc.key_press(0xff31)  # Hangul
    wait(0.20)
    vnc.type_text('zl')
    wait(2.13)
    vnc.mouse_move(889, 421)
    vnc.mouse_move(851, 439)
    vnc.mouse_move(833, 445)
    vnc.mouse_move(831, 445)
    wait(0.02)
    vnc.mouse_move(828, 445)
    vnc.mouse_move(827, 445)
    vnc.mouse_move(817, 448)
    vnc.mouse_move(802, 448)
    vnc.mouse_move(800, 448)
    vnc.mouse_move(792, 449)
    vnc.mouse_move(785, 449)
    vnc.mouse_move(775, 450)
    vnc.mouse_move(774, 450)
    wait(0.07)
    vnc.mouse_move(771, 450)
    vnc.mouse_move(770, 450)
    vnc.mouse_move(769, 451)
    wait(0.08)
    vnc.mouse_down(769, 451, 1)
    wait(0.07)
    vnc.mouse_up(769, 451, 1)
    wait(0.33)
    vnc.mouse_move(770, 451)
    wait(0.02)
    vnc.mouse_move(776, 451)
    wait(0.38)
    vnc.mouse_move(777, 450)
    vnc.mouse_move(777, 443)
    vnc.mouse_move(772, 394)
    vnc.mouse_move(748, 348)
    vnc.mouse_move(719, 304)
    vnc.mouse_move(646, 241)
    vnc.mouse_move(605, 207)
    vnc.mouse_move(593, 200)
    wait(0.04)
    vnc.mouse_move(593, 197)
    vnc.mouse_move(596, 194)
    vnc.mouse_move(651, 171)
    vnc.mouse_move(726, 146)
    vnc.mouse_move(772, 134)
    vnc.mouse_move(928, 103)
    vnc.mouse_move(1032, 90)
    vnc.mouse_move(1154, 83)
    vnc.mouse_move(1183, 83)
    vnc.mouse_move(1207, 83)
    wait(0.14)
    vnc.mouse_move(1210, 83)
    vnc.mouse_move(1213, 86)
    vnc.mouse_move(1222, 92)
    wait(0.02)
    vnc.mouse_move(1229, 95)
    vnc.mouse_move(1241, 99)
    wait(0.02)
    vnc.mouse_move(1269, 99)
    wait(0.02)
    vnc.mouse_move(1299, 99)
    vnc.mouse_move(1317, 99)
    vnc.mouse_move(1322, 100)
    vnc.mouse_move(1323, 101)
    vnc.mouse_move(1324, 103)
    wait(0.07)
    vnc.mouse_move(1318, 105)
    vnc.mouse_move(1302, 108)
    vnc.mouse_move(1296, 109)
    vnc.mouse_move(1289, 112)
    vnc.mouse_move(1274, 116)
    vnc.mouse_move(1261, 118)
    vnc.mouse_move(1251, 122)
    vnc.mouse_move(1250, 123)
    wait(0.04)
    vnc.mouse_move(1249, 123)
    wait(0.09)
    vnc.mouse_down(1249, 123, 1)
    wait(0.08)
    vnc.mouse_move(1249, 132)
    vnc.mouse_move(1249, 145)
    vnc.mouse_move(1254, 202)
    vnc.mouse_move(1271, 312)
    vnc.mouse_move(1280, 353)
    vnc.mouse_move(1305, 460)
    vnc.mouse_move(1322, 526)
    vnc.mouse_move(1337, 584)
    vnc.mouse_move(1339, 591)
    wait(0.30)
    vnc.mouse_move(1337, 590)
    vnc.mouse_move(1337, 589)
    vnc.mouse_move(1336, 588)
    vnc.mouse_move(1336, 586)
    wait(0.03)
    vnc.mouse_move(1336, 585)
    vnc.mouse_move(1335, 584)
    vnc.mouse_up(1335, 584, 1)
    wait(0.02)
    vnc.mouse_move(1334, 580)
    vnc.mouse_move(1334, 574)
    vnc.mouse_move(1329, 560)
    vnc.mouse_move(1323, 549)
    vnc.mouse_move(1314, 515)
    vnc.mouse_move(1290, 456)
    vnc.mouse_move(1254, 371)
    vnc.mouse_move(1205, 279)
    vnc.mouse_move(1154, 174)
    vnc.mouse_move(1142, 139)
    vnc.mouse_move(1142, 135)
    wait(0.21)
    vnc.mouse_move(1143, 134)
    vnc.mouse_move(1149, 134)
    vnc.mouse_move(1153, 134)
    vnc.mouse_move(1159, 139)
    vnc.mouse_move(1164, 140)
    vnc.mouse_move(1173, 143)
    vnc.mouse_move(1177, 144)
    vnc.mouse_move(1186, 145)
    vnc.mouse_move(1189, 145)
    vnc.mouse_move(1192, 145)
    wait(0.02)
    vnc.mouse_move(1193, 145)
    vnc.mouse_move(1194, 145)
    vnc.mouse_move(1196, 145)
    vnc.mouse_move(1199, 148)
    wait(0.02)
    vnc.mouse_move(1200, 149)
    wait(0.06)
    vnc.mouse_move(1201, 150)
    wait(0.03)
    vnc.mouse_down(1201, 150, 1)
    wait(0.08)
    vnc.mouse_up(1201, 150, 1)
    wait(0.05)
    vnc.mouse_move(1200, 148)
    vnc.mouse_move(1194, 142)
    vnc.mouse_move(1188, 135)
    vnc.mouse_move(1184, 131)
    vnc.mouse_move(1179, 125)
    vnc.mouse_move(1172, 117)
    vnc.mouse_move(1169, 114)
    vnc.mouse_move(1160, 108)
    wait(0.04)
    vnc.mouse_move(1159, 106)
    wait(0.15)
    vnc.mouse_move(1158, 105)
    wait(0.02)
    vnc.mouse_down(1158, 105, 1)
    wait(0.05)
    vnc.mouse_up(1158, 105, 1)
    wait(0.07)
    vnc.mouse_move(1155, 98)
    vnc.mouse_move(1152, 88)
    vnc.mouse_move(1150, 84)
    vnc.mouse_move(1149, 78)
    vnc.mouse_move(1149, 76)
    wait(0.04)
    vnc.mouse_move(1149, 75)
    wait(0.14)
    vnc.mouse_down(1149, 75, 1)
    wait(0.09)
    vnc.mouse_up(1149, 75, 1)
    wait(0.38)
    vnc.mouse_move(1155, 81)
    vnc.mouse_move(1169, 95)
    vnc.mouse_move(1193, 120)
    vnc.mouse_move(1228, 155)
    vnc.mouse_move(1299, 223)
    vnc.mouse_move(1354, 274)
    vnc.mouse_move(1413, 323)
    vnc.mouse_move(1471, 369)
    vnc.mouse_move(1559, 422)
    vnc.mouse_move(1602, 447)
    vnc.mouse_move(1712, 505)
    vnc.mouse_move(1743, 519)
    vnc.mouse_move(1802, 552)
    vnc.mouse_move(1803, 552)
    wait(0.07)
    vnc.mouse_move(1805, 552)
    vnc.mouse_move(1809, 550)
    vnc.mouse_move(1814, 530)
    vnc.mouse_move(1814, 466)
    vnc.mouse_move(1797, 426)
    vnc.mouse_move(1777, 405)
    vnc.mouse_move(1770, 402)
    vnc.mouse_move(1766, 402)
    vnc.mouse_move(1757, 402)
    vnc.mouse_move(1715, 402)
    vnc.mouse_move(1672, 402)
    vnc.mouse_move(1621, 402)
    vnc.mouse_move(1578, 402)
    vnc.mouse_move(1567, 402)
    wait(0.22)
    vnc.mouse_move(1568, 400)
    vnc.mouse_move(1572, 398)
    vnc.mouse_move(1577, 396)
    vnc.mouse_move(1579, 396)
    vnc.mouse_move(1584, 396)
    vnc.mouse_move(1597, 396)
    vnc.mouse_move(1619, 399)
    vnc.mouse_move(1656, 416)
    vnc.mouse_move(1717, 455)
    vnc.mouse_move(1831, 533)
    vnc.mouse_move(1904, 586)
    wait(5.29)
    vnc.mouse_move(1725, 1008)
    vnc.mouse_move(1724, 1007)
    wait(0.22)
    vnc.mouse_move(1721, 1006)
    vnc.mouse_move(1719, 1003)
    vnc.mouse_move(1717, 999)
    vnc.mouse_move(1715, 998)
    vnc.mouse_move(1713, 996)
    vnc.mouse_move(1707, 989)
    vnc.mouse_move(1700, 980)
    vnc.mouse_move(1692, 973)
    vnc.mouse_move(1684, 965)
    vnc.mouse_move(1678, 959)
    vnc.mouse_move(1670, 952)
    vnc.mouse_move(1669, 947)
    vnc.mouse_move(1669, 940)
    vnc.mouse_move(1675, 906)
    vnc.mouse_move(1689, 888)
    vnc.mouse_move(1754, 841)
    vnc.mouse_move(1808, 815)
    vnc.mouse_move(1885, 773)
    vnc.mouse_move(1910, 761)
    wait(0.13)
    vnc.mouse_move(1899, 733)
    vnc.mouse_move(1841, 733)
    vnc.mouse_move(1797, 733)
    vnc.mouse_move(1580, 733)
    vnc.mouse_move(1437, 731)
    vnc.mouse_move(1243, 702)
    vnc.mouse_move(1131, 690)
    vnc.mouse_move(1036, 682)
    vnc.mouse_move(946, 675)
    vnc.mouse_move(878, 670)
    vnc.mouse_move(842, 670)
    vnc.mouse_move(832, 670)
    vnc.mouse_move(829, 670)
    vnc.mouse_move(822, 670)
    vnc.mouse_move(815, 670)
    vnc.mouse_move(804, 673)
    vnc.mouse_move(780, 676)
    vnc.mouse_move(726, 680)
    vnc.mouse_move(663, 682)
    vnc.mouse_move(588, 690)
    vnc.mouse_move(558, 692)
    vnc.mouse_move(538, 697)
    vnc.mouse_move(514, 704)
    vnc.mouse_move(482, 714)
    vnc.mouse_move(476, 716)
    vnc.mouse_move(475, 718)
    vnc.mouse_move(472, 721)
    vnc.mouse_move(471, 722)
    vnc.mouse_move(469, 726)
    vnc.mouse_move(469, 727)
    vnc.mouse_move(467, 728)
    wait(0.29)
    vnc.mouse_move(470, 728)
    vnc.mouse_move(471, 728)
    vnc.mouse_move(472, 727)
    wait(0.03)
    vnc.mouse_move(472, 726)
    vnc.mouse_move(472, 721)
    vnc.mouse_move(467, 715)
    vnc.mouse_move(464, 714)
    vnc.mouse_move(456, 713)
    vnc.mouse_move(453, 711)
    vnc.mouse_move(452, 711)
    vnc.mouse_move(448, 710)
    vnc.mouse_move(445, 709)
    vnc.mouse_move(441, 708)
    vnc.mouse_move(438, 707)
    vnc.mouse_move(431, 703)
    vnc.mouse_move(424, 702)
    vnc.mouse_move(409, 698)
    vnc.mouse_move(403, 697)
    vnc.mouse_move(401, 697)
    wait(0.02)
    vnc.mouse_move(399, 697)
    vnc.mouse_move(398, 697)
    wait(0.07)
    vnc.mouse_down(398, 697, 1)  # [가상키보드: virtual_keyboard rel=(0.1396, 0.3089)]
    wait(0.06)
    vnc.mouse_up(398, 697, 1)
    wait(0.08)
    vnc.mouse_move(399, 694)
    vnc.mouse_move(415, 694)
    vnc.mouse_move(470, 694)
    vnc.mouse_move(475, 694)
    wait(0.07)
    vnc.mouse_down(475, 694, 1)  # [가상키보드: virtual_keyboard rel=(0.1896, 0.3022)]
    wait(0.07)
    vnc.mouse_up(475, 694, 1)
    wait(0.06)
    vnc.mouse_move(481, 694)
    vnc.mouse_move(483, 694)
    vnc.mouse_move(489, 694)
    vnc.mouse_move(492, 696)
    wait(0.05)
    vnc.mouse_move(494, 696)
    vnc.mouse_move(495, 696)
    vnc.mouse_move(497, 696)
    vnc.mouse_down(497, 696, 1)  # [가상키보드: virtual_keyboard rel=(0.2039, 0.3067)]
    wait(0.05)
    vnc.mouse_up(497, 696, 1)
    wait(0.02)
    vnc.mouse_move(500, 697)
    vnc.mouse_move(511, 697)
    vnc.mouse_move(535, 701)
    vnc.mouse_move(607, 708)
    vnc.mouse_move(636, 710)
    vnc.mouse_move(729, 718)
    vnc.mouse_move(770, 721)
    vnc.mouse_down(770, 721, 1)  # [가상키보드: virtual_keyboard rel=(0.3812, 0.3622)]
    wait(0.09)
    vnc.mouse_up(770, 721, 1)
    wait(0.11)
    vnc.mouse_down(770, 721, 1)  # [가상키보드: virtual_keyboard rel=(0.3812, 0.3622)]
    wait(0.03)
    vnc.mouse_move(771, 721)
    vnc.mouse_move(772, 722)
    vnc.mouse_move(772, 725)
    vnc.mouse_up(772, 725, 1)
    vnc.mouse_move(772, 728)
    vnc.mouse_move(761, 737)
    vnc.mouse_move(743, 745)
    vnc.mouse_move(716, 750)
    vnc.mouse_move(706, 753)
    vnc.mouse_move(685, 759)
    wait(0.03)
    vnc.mouse_down(685, 759, 1)  # [가상키보드: virtual_keyboard rel=(0.326, 0.4467)]
    wait(0.08)
    vnc.mouse_up(685, 759, 1)
    wait(0.08)
    vnc.mouse_move(685, 760)
    vnc.mouse_move(691, 761)
    vnc.mouse_move(696, 761)
    vnc.mouse_move(698, 762)
    vnc.mouse_down(698, 762, 1)  # [가상키보드: virtual_keyboard rel=(0.3344, 0.4533)]
    vnc.mouse_move(699, 762)
    wait(0.06)
    vnc.mouse_move(702, 762)
    vnc.mouse_up(702, 762, 1)
    vnc.mouse_move(704, 762)
    vnc.mouse_move(713, 764)
    vnc.mouse_move(786, 764)
    vnc.mouse_move(839, 759)
    vnc.mouse_move(867, 759)
    vnc.mouse_move(868, 759)
    vnc.mouse_down(868, 759, 1)  # [가상키보드: virtual_keyboard rel=(0.4448, 0.4467)]
    wait(0.06)
    vnc.mouse_up(868, 759, 1)
    wait(0.04)
    vnc.mouse_move(870, 759)
    vnc.mouse_move(873, 752)
    vnc.mouse_move(876, 742)
    vnc.mouse_move(877, 741)
    wait(0.02)
    vnc.mouse_move(877, 739)
    vnc.mouse_down(877, 739, 1)  # [가상키보드: virtual_keyboard rel=(0.4506, 0.4022)]
    wait(0.07)
    vnc.mouse_up(877, 739, 1)
    vnc.mouse_move(876, 738)
    vnc.mouse_move(864, 736)
    wait(0.03)
    vnc.mouse_move(846, 736)
    vnc.mouse_move(827, 736)
    wait(0.02)
    vnc.mouse_move(804, 737)
    vnc.mouse_move(781, 748)
    vnc.mouse_move(757, 761)
    vnc.mouse_move(752, 765)
    vnc.mouse_down(752, 765, 1)  # [가상키보드: virtual_keyboard rel=(0.3695, 0.46)]
    vnc.mouse_move(747, 767)
    vnc.mouse_move(744, 770)
    vnc.mouse_move(742, 772)
    vnc.mouse_move(740, 773)
    vnc.mouse_up(740, 773, 1)
    vnc.mouse_move(738, 773)
    vnc.mouse_move(733, 773)
    vnc.mouse_move(732, 775)
    vnc.mouse_move(730, 775)
    wait(0.08)
    vnc.mouse_down(730, 775, 1)  # [가상키보드: virtual_keyboard rel=(0.3552, 0.4822)]
    wait(0.04)
    vnc.mouse_up(730, 775, 1)
    vnc.mouse_move(729, 778)
    vnc.mouse_move(732, 780)
    vnc.mouse_move(791, 788)
    vnc.mouse_move(883, 788)
    vnc.mouse_move(1070, 786)
    vnc.mouse_move(1119, 783)
    vnc.mouse_move(1192, 773)
    wait(0.04)
    vnc.mouse_down(1192, 773, 1)  # [가상키보드: virtual_keyboard rel=(0.6552, 0.4778)]
    wait(0.08)
    vnc.mouse_up(1192, 773, 1)
    wait(0.05)
    vnc.mouse_move(1193, 771)
    vnc.mouse_move(1184, 766)
    vnc.mouse_move(1179, 760)
    vnc.mouse_move(1171, 755)
    vnc.mouse_move(1162, 753)
    vnc.mouse_down(1162, 753, 1)  # [가상키보드: virtual_keyboard rel=(0.6357, 0.4333)]
    wait(0.06)
    vnc.mouse_up(1162, 753, 1)
    wait(0.02)
    vnc.mouse_move(1160, 753)
    vnc.mouse_move(1148, 753)
    vnc.mouse_move(1099, 753)
    vnc.mouse_move(1026, 753)
    vnc.mouse_move(946, 760)
    vnc.mouse_move(882, 765)
    vnc.mouse_down(882, 765, 1)  # [가상키보드: virtual_keyboard rel=(0.4539, 0.46)]
    wait(0.06)
    vnc.mouse_up(882, 765, 1)
    vnc.mouse_move(879, 765)
    vnc.mouse_move(876, 766)
    vnc.mouse_move(860, 766)
    vnc.mouse_move(775, 766)
    vnc.mouse_move(704, 766)
    vnc.mouse_move(664, 766)
    vnc.mouse_down(664, 766, 1)  # [가상키보드: virtual_keyboard rel=(0.3123, 0.4622)]
    wait(0.07)
    vnc.mouse_up(664, 766, 1)
    vnc.mouse_move(661, 766)
    vnc.mouse_move(651, 764)
    vnc.mouse_move(631, 756)
    vnc.mouse_move(622, 754)
    wait(0.04)
    vnc.mouse_move(622, 752)
    vnc.mouse_move(630, 736)
    vnc.mouse_move(640, 725)
    vnc.mouse_down(640, 725, 1)  # [가상키보드: virtual_keyboard rel=(0.2968, 0.3711)]
    vnc.mouse_move(650, 715)
    vnc.mouse_move(661, 705)
    vnc.mouse_move(667, 704)
    vnc.mouse_move(672, 704)
    vnc.mouse_move(698, 704)
    vnc.mouse_move(720, 704)
    vnc.mouse_up(720, 704, 1)
    vnc.mouse_move(727, 704)
    vnc.mouse_move(743, 704)
    vnc.mouse_move(759, 704)
    vnc.mouse_move(782, 704)
    vnc.mouse_move(795, 707)
    vnc.mouse_move(856, 733)
    vnc.mouse_move(905, 758)
    vnc.mouse_move(953, 782)
    vnc.mouse_down(953, 782, 1)  # [가상키보드: virtual_keyboard rel=(0.5, 0.4978)]
    vnc.mouse_move(972, 789)
    vnc.mouse_move(981, 793)
    vnc.mouse_move(983, 793)
    vnc.mouse_up(983, 793, 1)
    wait(0.02)
    vnc.mouse_move(985, 793)
    vnc.mouse_move(991, 793)
    vnc.mouse_move(997, 793)
    wait(0.03)
    vnc.mouse_move(998, 795)
    vnc.mouse_move(998, 801)
    vnc.mouse_move(998, 804)
    vnc.mouse_move(998, 806)
    vnc.mouse_down(998, 806, 1)  # [가상키보드: virtual_keyboard rel=(0.5292, 0.5511)]
    wait(0.08)
    vnc.mouse_up(998, 806, 1)
    vnc.mouse_move(1000, 807)
    vnc.mouse_move(1006, 809)
    vnc.mouse_move(1013, 809)
    vnc.mouse_move(1069, 811)
    vnc.mouse_move(1147, 818)
    vnc.mouse_move(1238, 823)
    wait(0.02)
    vnc.mouse_down(1238, 823, 1)  # [가상키보드: virtual_keyboard rel=(0.6851, 0.5889)]
    wait(0.08)
    vnc.mouse_up(1238, 823, 1)
    wait(0.05)
    vnc.mouse_move(1234, 820)
    vnc.mouse_move(1226, 811)
    vnc.mouse_move(1212, 805)
    vnc.mouse_move(1204, 804)
    vnc.mouse_move(1190, 799)
    vnc.mouse_move(1186, 798)
    vnc.mouse_down(1186, 798, 1)  # [가상키보드: virtual_keyboard rel=(0.6513, 0.5333)]
    vnc.mouse_move(1184, 798)
    wait(0.02)
    vnc.mouse_move(1182, 798)
    vnc.mouse_move(1178, 798)
    vnc.mouse_up(1178, 798, 1)
    vnc.mouse_move(1172, 797)
    vnc.mouse_move(1143, 790)
    vnc.mouse_move(1097, 778)
    vnc.mouse_move(1043, 773)
    vnc.mouse_move(996, 773)
    vnc.mouse_move(932, 781)
    vnc.mouse_move(919, 784)
    vnc.mouse_move(911, 794)
    vnc.mouse_down(911, 794, 1)  # [가상키보드: virtual_keyboard rel=(0.4727, 0.5244)]
    vnc.mouse_move(910, 798)
    vnc.mouse_move(907, 805)
    vnc.mouse_move(906, 809)
    vnc.mouse_move(904, 812)
    vnc.mouse_move(898, 818)
    vnc.mouse_up(898, 818, 1)
    vnc.mouse_move(893, 822)
    vnc.mouse_move(882, 827)
    vnc.mouse_move(860, 828)
    vnc.mouse_move(844, 832)
    vnc.mouse_move(829, 840)
    vnc.mouse_move(823, 846)
    vnc.mouse_move(822, 849)
    vnc.mouse_down(822, 849, 1)  # [가상키보드: virtual_keyboard rel=(0.4149, 0.6467)]
    vnc.mouse_move(821, 852)
    wait(0.04)
    vnc.mouse_up(821, 852, 1)
    wait(0.04)
    vnc.mouse_move(825, 852)
    vnc.mouse_move(870, 849)
    vnc.mouse_move(933, 849)
    vnc.mouse_move(1008, 849)
    vnc.mouse_move(1049, 849)
    vnc.mouse_down(1049, 849, 1)  # [가상키보드: virtual_keyboard rel=(0.5623, 0.6467)]
    wait(0.08)
    vnc.mouse_up(1049, 849, 1)
    wait(0.04)
    vnc.mouse_move(1053, 849)
    vnc.mouse_move(1066, 841)
    vnc.mouse_move(1080, 838)
    wait(0.05)
    vnc.mouse_down(1080, 838, 1)  # [가상키보드: virtual_keyboard rel=(0.5825, 0.6222)]
    wait(0.06)
    vnc.mouse_up(1080, 838, 1)
    vnc.mouse_move(1077, 838)
    vnc.mouse_move(1074, 838)
    vnc.mouse_move(994, 835)
    vnc.mouse_move(789, 826)
    vnc.mouse_move(746, 826)
    vnc.mouse_move(698, 826)
    vnc.mouse_down(698, 826, 1)  # [가상키보드: virtual_keyboard rel=(0.3344, 0.5956)]
    wait(0.08)
    vnc.mouse_up(698, 826, 1)
    wait(0.03)
    vnc.mouse_move(697, 826)
    vnc.mouse_move(695, 824)
    vnc.mouse_move(690, 822)
    vnc.mouse_move(672, 810)
    vnc.mouse_move(654, 799)
    vnc.mouse_move(650, 797)
    vnc.mouse_down(650, 797, 1)  # [가상키보드: virtual_keyboard rel=(0.3032, 0.5311)]
    wait(0.06)
    vnc.mouse_up(650, 797, 1)
    vnc.mouse_move(650, 795)
    vnc.mouse_move(653, 775)
    vnc.mouse_move(662, 755)
    vnc.mouse_move(686, 720)
    vnc.mouse_move(690, 718)
    vnc.mouse_move(692, 715)
    vnc.mouse_move(696, 715)
    vnc.mouse_move(707, 715)
    vnc.mouse_down(707, 715, 1)  # [가상키보드: virtual_keyboard rel=(0.3403, 0.3489)]
    vnc.mouse_move(709, 715)
    vnc.mouse_move(715, 716)
    vnc.mouse_move(720, 716)
    vnc.mouse_move(763, 720)
    vnc.mouse_move(799, 722)
    vnc.mouse_up(799, 722, 1)
    vnc.mouse_move(843, 722)
    vnc.mouse_move(1006, 722)
    vnc.mouse_move(1049, 722)
    vnc.mouse_move(1103, 722)
    wait(0.04)
    vnc.mouse_down(1103, 722, 1)  # [가상키보드: virtual_keyboard rel=(0.5974, 0.3644)]
    wait(0.02)
    vnc.mouse_move(1104, 724)
    wait(0.03)
    vnc.mouse_up(1104, 724, 1)
    wait(0.03)
    vnc.mouse_move(1107, 725)
    vnc.mouse_move(1115, 730)
    vnc.mouse_move(1121, 732)
    vnc.mouse_move(1133, 750)
    vnc.mouse_move(1137, 772)
    vnc.mouse_move(1138, 787)
    vnc.mouse_move(1138, 789)
    vnc.mouse_down(1138, 789, 1)  # [가상키보드: virtual_keyboard rel=(0.6201, 0.5133)]
    wait(0.06)
    vnc.mouse_up(1138, 789, 1)
    wait(0.02)
    vnc.mouse_move(1139, 790)
    vnc.mouse_move(1154, 790)
    vnc.mouse_move(1216, 790)
    vnc.mouse_move(1311, 790)
    vnc.mouse_move(1413, 790)
    vnc.mouse_move(1509, 790)
    vnc.mouse_move(1515, 793)
    vnc.mouse_down(1515, 793, 1)  # [가상키보드: virtual_keyboard rel=(0.8649, 0.5222)]
    wait(0.06)
    vnc.mouse_up(1515, 793, 1)
    wait(0.04)
    vnc.mouse_move(1516, 792)
    vnc.mouse_move(1516, 775)
    vnc.mouse_move(1512, 761)
    vnc.mouse_move(1506, 752)
    vnc.mouse_move(1505, 749)
    vnc.mouse_down(1505, 749, 1)  # [가상키보드: virtual_keyboard rel=(0.8584, 0.4244)]
    vnc.mouse_move(1505, 748)
    wait(0.05)
    vnc.mouse_move(1503, 748)
    vnc.mouse_move(1501, 748)
    vnc.mouse_up(1501, 748, 1)
    vnc.mouse_move(1499, 748)
    vnc.mouse_move(1484, 737)
    vnc.mouse_move(1436, 714)
    vnc.mouse_move(1336, 699)
    vnc.mouse_move(1311, 699)
    vnc.mouse_down(1311, 699, 1)  # [가상키보드: virtual_keyboard rel=(0.7325, 0.3133)]
    vnc.mouse_move(1309, 699)
    vnc.mouse_move(1305, 704)
    vnc.mouse_move(1299, 720)
    vnc.mouse_move(1265, 759)
    vnc.mouse_up(1265, 759, 1)
    vnc.mouse_move(1252, 770)
    vnc.mouse_move(1240, 782)
    vnc.mouse_move(1181, 798)
    vnc.mouse_move(1139, 800)
    vnc.mouse_move(1125, 800)
    vnc.mouse_down(1125, 800, 1)  # [가상키보드: virtual_keyboard rel=(0.6117, 0.5378)]
    wait(0.08)
    vnc.mouse_move(1124, 801)
    vnc.mouse_up(1124, 801, 1)
    wait(0.04)
    vnc.mouse_move(1125, 801)
    vnc.mouse_move(1147, 801)
    vnc.mouse_move(1173, 801)
    vnc.mouse_move(1178, 803)
    vnc.mouse_down(1178, 803, 1)  # [가상키보드: virtual_keyboard rel=(0.6461, 0.5444)]
    wait(0.07)
    vnc.mouse_up(1178, 803, 1)
    vnc.mouse_move(1182, 804)
    vnc.mouse_move(1206, 804)
    vnc.mouse_move(1248, 804)
    vnc.mouse_move(1408, 804)
    vnc.mouse_move(1542, 804)
    vnc.mouse_move(1687, 806)
    vnc.mouse_move(1826, 828)
    vnc.mouse_move(1889, 843)
    wait(8.95)
    vnc.mouse_move(1902, 569)
    vnc.mouse_move(1881, 572)
    vnc.mouse_move(1861, 581)
    wait(0.15)
    vnc.mouse_move(1865, 581)
    vnc.mouse_move(1871, 581)
    vnc.mouse_move(1913, 544)
    wait(1.10)
    vnc.mouse_move(1820, 413)
    vnc.mouse_move(1606, 566)
    vnc.mouse_move(1392, 697)
    vnc.mouse_move(1203, 794)
    vnc.mouse_move(1057, 860)
    vnc.mouse_move(930, 925)
    vnc.mouse_move(908, 946)
    vnc.mouse_move(908, 950)
    vnc.mouse_move(910, 956)
    vnc.mouse_move(915, 965)
    vnc.mouse_move(916, 968)
    vnc.mouse_move(917, 978)
    vnc.mouse_move(917, 987)
    vnc.mouse_move(917, 1016)
    vnc.mouse_move(917, 1027)
    vnc.mouse_move(913, 1033)
    vnc.mouse_move(900, 1044)
    vnc.mouse_move(867, 1055)
    vnc.mouse_move(827, 1076)
    wait(1.41)
    vnc.mouse_move(1083, 1046)
    vnc.mouse_move(1198, 944)
    vnc.mouse_move(1305, 832)
    vnc.mouse_move(1390, 722)
    vnc.mouse_move(1450, 601)
    vnc.mouse_move(1465, 411)
    vnc.mouse_move(1426, 304)
    vnc.mouse_move(1336, 219)
    vnc.mouse_move(1273, 183)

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
