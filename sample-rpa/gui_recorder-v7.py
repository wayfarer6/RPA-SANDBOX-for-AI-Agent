#!/usr/bin/env python3
"""noVNC RPA 레코더 GUI — 녹화/리플레이 통합 (단일 파일, 외부 라이브러리 없음).

    python sample-rpa/gui_recorder.py

백엔드 무관:
  QEMU / VirtualBox / VMware / TigerVNC / x11vnc 등 RFB 서버라면
  noVNC 가 접속 가능한 한 이 양방향 RFB 프록시가 입력을 그대로 기록한다.

주요 수정 사항:
  1. QEMU Extended KeyEvent (type 255, sub=0) 의 down 플래그 파싱 수정
     (msg[1] submessage-type 이 아니라 msg[2:4] U16 down-flag 사용 → 문자 2중 입력 및 Shift 고착 해결)
  2. RFB 3.3 / 3.7 / 3.8 핸드셰이크 및 XVP(4B) / Extended Clipboard(signed S32) 지원
  3. ServerInit 에서 실제 원격 해상도 자동 감지 (1920x1080 하드코딩 제거)
  4. 모디파이어 키 중복/오토-리피트 고착 방지 및 Shift+Tab/Ctrl+Shift 조합 지원
  5. 순수 파이썬 DES 내장 (pyDes 없이도 VNC 비밀번호 인증 지원)
  6. 리플레이 소켓 백그라운드 드레인 스레드 + TCP_NODELAY + Cross-host Shift 래핑 타이핑
"""
from __future__ import annotations

import argparse
import ast
import base64
from dataclasses import dataclass
import datetime
import errno
import hmac
import http.client
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.util import find_spec
import json
import os

os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
os.environ.setdefault("OMP_NUM_THREADS", "1")

from pathlib import Path
import platform
import pprint
import re
import runpy
import secrets
import select
import selectors
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import parse_qs, quote, urlencode, urlparse, urlsplit
from contextlib import contextmanager
import urllib.request
import webbrowser
import zlib

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk
except ImportError:  # headless 리플레이 환경에서는 tkinter 불필요
    tk = None  # type: ignore
    filedialog = messagebox = scrolledtext = ttk = None  # type: ignore

# ════════════════════════════════════════════════════════════════════
#  ① 순수 파이썬 DES (VNC Auth Type 2 용, 외부 라이브러리 불필요)
# ════════════════════════════════════════════════════════════════════
_DES_PC1 = (
    57, 49, 41, 33, 25, 17, 9, 1, 58, 50, 42, 34, 26, 18,
    10, 2, 59, 51, 43, 35, 27, 19, 11, 3, 60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15, 7, 62, 54, 46, 38, 30, 22,
    14, 6, 61, 53, 45, 37, 29, 21, 13, 5, 28, 20, 12, 4,
)
_DES_PC2 = (
    14, 17, 11, 24, 1, 5, 3, 28, 15, 6, 21, 10, 23, 19, 12, 4,
    26, 8, 16, 7, 27, 20, 13, 2, 41, 52, 31, 37, 47, 55, 30, 40,
    51, 45, 33, 48, 44, 49, 39, 56, 34, 53, 46, 42, 50, 36, 29, 32,
)
_DES_SHIFTS = (1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1)
_DES_IP = (
    58, 50, 42, 34, 26, 18, 10, 2, 60, 52, 44, 36, 28, 20, 12, 4,
    62, 54, 46, 38, 30, 22, 14, 6, 64, 56, 48, 40, 32, 24, 16, 8,
    57, 49, 41, 33, 25, 17, 9, 1, 59, 51, 43, 35, 27, 19, 11, 3,
    61, 53, 45, 37, 29, 21, 13, 5, 63, 55, 47, 39, 31, 23, 15, 7,
)
_DES_FP = (
    40, 8, 48, 16, 56, 24, 64, 32, 39, 7, 47, 15, 55, 23, 63, 31,
    38, 6, 46, 14, 54, 22, 62, 30, 37, 5, 45, 13, 53, 21, 61, 29,
    36, 4, 44, 12, 52, 20, 60, 28, 35, 3, 43, 11, 51, 19, 59, 27,
    34, 2, 42, 10, 50, 18, 58, 26, 33, 1, 41, 9, 49, 17, 57, 25,
)
_DES_E = (
    32, 1, 2, 3, 4, 5, 4, 5, 6, 7, 8, 9, 8, 9, 10, 11,
    12, 13, 12, 13, 14, 15, 16, 17, 16, 17, 18, 19, 20, 21, 20, 21,
    22, 23, 24, 25, 24, 25, 26, 27, 28, 29, 28, 29, 30, 31, 32, 1,
)
_DES_P = (
    16, 7, 20, 21, 29, 12, 28, 17, 1, 15, 23, 26, 5, 18, 31, 10,
    2, 8, 24, 14, 32, 27, 3, 9, 19, 13, 30, 6, 22, 11, 4, 25,
)
_DES_SBOX = (
    ((14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7),
     (0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8),
     (4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0),
     (15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13)),
    ((15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10),
     (3, 13, 4, 7, 15, 2, 8, 14, 12, 0, 1, 10, 6, 9, 11, 5),
     (0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15),
     (13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9)),
    ((10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8),
     (13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1),
     (13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7),
     (1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12)),
    ((7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15),
     (13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9),
     (10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4),
     (3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14)),
    ((2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9),
     (14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6),
     (4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14),
     (11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3)),
    ((12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11),
     (10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8),
     (9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6),
     (4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13)),
    ((4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1),
     (13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6),
     (1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2),
     (6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12)),
    ((13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7),
     (1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2),
     (7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8),
     (2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11)),
)


def _permute(val: int, table: tuple[int, ...], in_bits: int) -> int:
    out = 0
    for pos in table:
        out = (out << 1) | ((val >> (in_bits - pos)) & 1)
    return out


def _des_subkeys(key64: int) -> list[int]:
    k56 = _permute(key64, _DES_PC1, 64)
    c = (k56 >> 28) & 0xFFFFFFF
    d = k56 & 0xFFFFFFF
    subkeys = []
    for sh in _DES_SHIFTS:
        c = ((c << sh) | (c >> (28 - sh))) & 0xFFFFFFF
        d = ((d << sh) | (d >> (28 - sh))) & 0xFFFFFFF
        subkeys.append(_permute((c << 28) | d, _DES_PC2, 56))
    return subkeys


def _des_encrypt_block(block8: bytes, subkeys: list[int]) -> bytes:
    val = int.from_bytes(block8, "big")
    ip = _permute(val, _DES_IP, 64)
    left = (ip >> 32) & 0xFFFFFFFF
    right = ip & 0xFFFFFFFF
    for sk in subkeys:
        er = _permute(right, _DES_E, 32) ^ sk
        s_out = 0
        for i in range(8):
            chunk = (er >> (42 - 6 * i)) & 0x3F
            row = ((chunk >> 4) & 2) | (chunk & 1)
            col = (chunk >> 1) & 0xF
            s_out = (s_out << 4) | _DES_SBOX[i][row][col]
        f = _permute(s_out, _DES_P, 32)
        left, right = right, left ^ f
    pre = (right << 32) | left
    return _permute(pre, _DES_FP, 64).to_bytes(8, "big")


def vnc_des_encrypt(password: str, challenge16: bytes) -> bytes:
    """RFB Type-2 VNC Authentication 16바이트 챌린지 암호화."""
    raw = password.encode("latin-1", "replace")[:8].ljust(8, b"\x00")
    rev = bytes(int(f"{b:08b}"[::-1], 2) for b in raw)
    subkeys = _des_subkeys(int.from_bytes(rev, "big"))
    return _des_encrypt_block(challenge16[:8], subkeys) + _des_encrypt_block(challenge16[8:16], subkeys)


# ════════════════════════════════════════════════════════════════════
#  ② RFB 입력 라이브러리 (리플레이 클라이언트)
# ════════════════════════════════════════════════════════════════════
MSG_SET_ENCODINGS = 2
MSG_FB_UPDATE_REQUEST = 3
MSG_KEY_EVENT = 4
MSG_POINTER_EVENT = 5

BUTTON_MASK = {1: 0b001, 2: 0b010, 3: 0b100, 4: 0b1000, 5: 0b10000}

# US 키보드 기준 Shift 가 필요한 문자 (VMware / VirtualBox / QEMU / x11vnc 공통 호환)
_SHIFTED_CHARS = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ~!@#$%^&*()_+{}|:"<>?')


# ════════════════════════════════════════════════════════════════════
#  ②-A 마우스 좌표 정규화 서비스 (해상도/배율 무관 포인터 정밀도 보장)
# ════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class NormalizedPoint:
    x: int
    y: int
    nx: float
    ny: float
    clamped: bool
    raw_x: float
    raw_y: float


class CoordinateNormalizer:
    """VNC 프레임버퍼 크기 및 호스트 디스플레이 배율 기준 마우스 좌표 정규화기.

    - 녹화 시: 호스트 배율(display_scale) 또는 입력 공간(input_w x input_h)이
      실제 VNC 프레임버퍼(fb_w x fb_h)와 다를 때 좌표를 보정하고 [0.0, 1.0] 정규화 좌표를 함께 기록.
    - 재생 시: 녹화 원본 해상도(source_w x source_h) 또는 정규화 좌표(nx, ny)를
      현재 접속한 대상 VNC 서버의 실제 프레임버퍼 크기로 자동 매핑.
    """

    def __init__(self, fb_w: int = 1920, fb_h: int = 1080, display_scale: float = 1.0):
        if display_scale <= 0:
            raise ValueError("Display scale must be greater than zero.")
        self.fb_w = max(1, int(fb_w))
        self.fb_h = max(1, int(fb_h))
        self.display_scale = float(display_scale)
        self.source_w: int | None = None
        self.source_h: int | None = None

    def set_framebuffer(self, w: int, h: int) -> None:
        if w > 0 and h > 0:
            self.fb_w = int(w)
            self.fb_h = int(h)

    def set_display_scale(self, scale: float) -> None:
        if scale <= 0:
            raise ValueError("Display scale must be greater than zero.")
        self.display_scale = float(scale)

    def set_source_resolution(self, w: int | None, h: int | None) -> None:
        if w and h and w > 0 and h > 0:
            self.source_w = int(w)
            self.source_h = int(h)
        else:
            self.source_w = None
            self.source_h = None

    def normalize_raw(
        self,
        raw_x: int | float,
        raw_y: int | float,
        input_w: int | None = None,
        input_h: int | None = None,
    ) -> NormalizedPoint:
        w_max = max(0, self.fb_w - 1)
        h_max = max(0, self.fb_h - 1)

        if input_w and input_h and input_w > 0 and input_h > 0:
            sx = (raw_x * w_max / max(1, input_w - 1)) if input_w > 1 else 0.0
            sy = (raw_y * h_max / max(1, input_h - 1)) if input_h > 1 else 0.0
        elif self.display_scale != 1.0:
            sx = raw_x / self.display_scale
            sy = raw_y / self.display_scale
        else:
            sx = float(raw_x)
            sy = float(raw_y)

        ix = int(round(sx))
        iy = int(round(sy))
        clamped = ix < 0 or ix > w_max or iy < 0 or iy > h_max
        cx = min(max(ix, 0), w_max)
        cy = min(max(iy, 0), h_max)
        nx = round(cx / w_max, 6) if w_max > 0 else 0.0
        ny = round(cy / h_max, 6) if h_max > 0 else 0.0
        return NormalizedPoint(x=cx, y=cy, nx=nx, ny=ny, clamped=clamped, raw_x=float(raw_x), raw_y=float(raw_y))

    def map_to_framebuffer(self, x: int | float, y: int | float) -> tuple[int, int]:
        w_max = max(0, self.fb_w - 1)
        h_max = max(0, self.fb_h - 1)
        sx = float(x) / self.display_scale if self.display_scale != 1.0 else float(x)
        sy = float(y) / self.display_scale if self.display_scale != 1.0 else float(y)

        if self.source_w and self.source_h and (self.source_w != self.fb_w or self.source_h != self.fb_h):
            src_w_max = max(1, self.source_w - 1)
            src_h_max = max(1, self.source_h - 1)
            nx = min(max(sx / src_w_max, 0.0), 1.0)
            ny = min(max(sy / src_h_max, 0.0), 1.0)
            tx = round(nx * w_max)
            ty = round(ny * h_max)
        else:
            tx = round(sx)
            ty = round(sy)

        return min(max(int(tx), 0), w_max), min(max(int(ty), 0), h_max)

    def from_normalized(self, nx: float, ny: float) -> tuple[int, int]:
        w_max = max(0, self.fb_w - 1)
        h_max = max(0, self.fb_h - 1)
        cnx = min(max(float(nx), 0.0), 1.0)
        cny = min(max(float(ny), 0.0), 1.0)
        return round(cnx * w_max), round(cny * h_max)


_sock: socket.socket | None = None
_sock_lock = threading.Lock()
_drain_stop: threading.Event | None = None
_drain_thread: threading.Thread | None = None
_remote_w: int = 1920
_remote_h: int = 1080
_conn_host: str = "127.0.0.1"
_conn_port: int = 5900
_conn_password: str = ""
_normalizer = CoordinateNormalizer(_remote_w, _remote_h, 1.0)
_replay_vars: dict[str, str] = {}
_operator_guard = None
_operator_keys = set()
_operator_pointer = None
_operator_interrupted = False


def _recv_exact(n: int) -> bytes:
    assert _sock is not None
    buf = bytearray()
    while len(buf) < n:
        try:
            c = _sock.recv(n - len(buf))
        except socket.timeout:
            raise TimeoutError(
                f"VNC response timed out with {n - len(buf)} bytes outstanding. "
                f"Check which process is listening on the port."
            ) from None
        if not c:
            raise ConnectionError("The VNC server closed the connection.")
        buf.extend(c)
    return bytes(buf)


def _release_operator_inputs():
    global _operator_pointer, _operator_interrupted
    _operator_interrupted = True
    # Called with _sock_lock held. Only release keys/buttons sent by this replay.
    if _sock is not None:
        for keysym in _operator_keys:
            try:
                _sock.sendall(struct.pack(">BBHI", 4, 0, 0, keysym))
            except OSError:
                break
        if _operator_pointer:
            try:
                _sock.sendall(bytes((5, 0)) + _operator_pointer)
            except OSError:
                pass
    _operator_keys.clear()
    _operator_pointer = None


def _check_operator():
    if _operator_guard is None:
        return
    from human_control import HumanControl, input_guard
    with _sock_lock:
        try:
            with input_guard(*_operator_guard[:2]):
                pass
        except HumanControl:
            _release_operator_inputs()
            raise


def _send(m: bytes) -> None:
    global _operator_pointer
    with _sock_lock:
        if _sock is None:
            raise ConnectionError("The VNC socket is disconnected.")
        message = m[0] if m else -1
        action = (message == 4 and len(m) == 8) or (message == 5 and len(m) == 6) or (message == 6 and len(m) >= 8)
        if _operator_guard is None or not action or not _operator_guard[2]:
            _sock.sendall(m)
            return
        from human_control import HumanControl, input_guard
        try:
            with input_guard(*_operator_guard[:2]):
                _sock.sendall(m)
                if message == 4:
                    keysym = int.from_bytes(m[4:], "big")
                    if m[1]:
                        _operator_keys.add(keysym)
                    else:
                        _operator_keys.discard(keysym)
                elif message == 5:
                    _operator_pointer = m[2:] if m[1] & 7 else None
        except HumanControl:
            _release_operator_inputs()
            raise


def _drain_loop(sock: socket.socket, stop_ev: threading.Event) -> None:
    """서버가 보내는 FramebufferUpdate 등을 비워 TCP 버퍼 블로킹 방지 (QEMU/VBox 필수)."""
    sock.settimeout(0.5)
    while not stop_ev.is_set():
        try:
            data = sock.recv(65536)
            if not data:
                break
        except socket.timeout:
            continue
        except OSError:
            break


def _read_reason(sock_timeout: float) -> str:
    try:
        ln = struct.unpack(">I", _recv_exact(4))[0]
        if 0 < ln <= 4096:
            return _recv_exact(ln).decode("latin-1", "replace")
    except Exception:
        pass
    return ""


def connect_vnc(host="127.0.0.1", port=5900, password="", timeout=10.0):
    """RFB 3.3 / 3.7 / 3.8 범용 핸드셰이크 (QEMU / VirtualBox / VMware / x11vnc)."""
    global _sock, _drain_stop, _drain_thread, _remote_w, _remote_h, _conn_host, _conn_port, _conn_password
    disconnect_vnc()
    if _operator_guard is not None:
        _operator_guard[2] = False
    try:
        s = socket.create_connection((host, port), timeout=timeout)
    except OSError as e:
        raise ConnectionError(f"Could not connect to VNC at {host}:{port}: {e}") from e

    try:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    except OSError:
        pass
    s.settimeout(timeout)
    _sock = s
    _conn_host = str(host)
    _conn_port = int(port)
    _conn_password = str(password or "")

    try:
        ver = _recv_exact(12)
        if not ver.startswith(b"RFB "):
            raise ConnectionError(f"Invalid RFB version string: {ver!r}")
        mj, mi = int(ver[4:7]), int(ver[8:11])
        print(f"[vnc] Server RFB version {mj}.{mi}")

        if (mj, mi) >= (3, 8):
            client_ver = (3, 8)
            _send(b"RFB 003.008\n")
        elif (mj, mi) == (3, 7):
            client_ver = (3, 7)
            _send(b"RFB 003.007\n")
        else:
            client_ver = (3, 3)
            _send(b"RFB 003.003\n")

        sec = None
        if client_ver >= (3, 7):
            n = _recv_exact(1)[0]
            if n == 0:
                reason = _read_reason(timeout)
                raise ConnectionError(f"The VNC server refused the connection: {reason}")
            types = list(_recv_exact(n))
            print(f"[vnc] Available security types: {types}")
            if 1 in types and (not password or 2 not in types):
                sec = 1
                _send(b"\x01")
            elif 2 in types:
                sec = 2
                _send(b"\x02")
                chal = _recv_exact(16)
                _send(vnc_des_encrypt(password, chal))
            elif 1 in types:
                sec = 1
                _send(b"\x01")
            else:
                raise ConnectionError(f"Unsupported security types: {types}")
        else:
            sec = struct.unpack(">I", _recv_exact(4))[0]
            if sec == 0:
                reason = _read_reason(timeout)
                raise ConnectionError(f"Connection refused (security type 0): {reason}")
            if sec == 2:
                chal = _recv_exact(16)
                _send(vnc_des_encrypt(password, chal))
            elif sec != 1:
                raise ConnectionError(f"Unsupported RFB 3.3 security type: {sec}")

        # SecurityResult:
        # - RFB 3.3 / 3.7: sec == 2 일 때만 전송
        # - RFB 3.8: sec == 1 이어도 전송(일부 비표준 서버 생략 가능)
        if sec == 2 or client_ver >= (3, 8):
            wait_sec = timeout if sec == 2 else 0.5
            r, _, _ = select.select([_sock], [], [], wait_sec)
            if r:
                _sock.setblocking(False)
                try:
                    peek = _sock.recv(4, socket.MSG_PEEK)
                except (BlockingIOError, OSError):
                    peek = b""
                finally:
                    _sock.setblocking(True)
                    _sock.settimeout(timeout)
                if len(peek) >= 4:
                    code = struct.unpack(">I", _recv_exact(4))[0]
                    if code != 0:
                        reason = _read_reason(timeout) if client_ver >= (3, 8) else ""
                        raise ConnectionError(f"VNC authentication failed (code={code}) {reason}")
                    print("[vnc] SecurityResult: OK")
            elif sec == 2:
                raise TimeoutError("Timed out waiting for the VNC security result")

        _send(b"\x01")  # ClientInit (shared=1)
        hdr = _recv_exact(24)
        _remote_w, _remote_h = struct.unpack(">HH", hdr[0:4])
        _normalizer.set_framebuffer(_remote_w, _remote_h)
        nl = struct.unpack(">I", hdr[20:24])[0]
        name = _recv_exact(nl).decode("latin-1", "replace") if nl else ""
        print(f"[vnc] Desktop: {name!r} ({_remote_w}x{_remote_h})")

        # Raw(0) + DesktopSize(-223) 인코딩 요청 및 1x1 초기 업데이트로 스트림 활성화
        _send(struct.pack(">BBH", MSG_SET_ENCODINGS, 0, 2) + struct.pack(">ii", 0, -223))
        req_w = max(1, min(_remote_w, 1))
        req_h = max(1, min(_remote_h, 1))
        _send(struct.pack(">BBHHHH", MSG_FB_UPDATE_REQUEST, 0, 0, 0, req_w, req_h))

        _drain_stop = threading.Event()
        _drain_thread = threading.Thread(
            target=_drain_loop, args=(_sock, _drain_stop), daemon=True
        )
        _drain_thread.start()
        if _operator_guard is not None:
            _operator_guard[2] = True
    except Exception:
        disconnect_vnc()
        raise


def disconnect_vnc():
    global _sock, _drain_stop, _drain_thread, _conn_password
    if _drain_stop is not None:
        _drain_stop.set()
    with _sock_lock:
        s = _sock
        _sock = None
    if s is not None:
        try:
            s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            s.close()
        except OSError:
            pass
    if _drain_thread is not None and _drain_thread.is_alive():
        _drain_thread.join(timeout=1.0)
    _drain_stop = None
    _drain_thread = None
    _conn_password = ""


def set_source_resolution(w: int, h: int) -> None:
    """리플레이 시 녹화 당시 원본 해상도를 지정해 현재 서버 해상도로 자동 정규화한다."""
    _normalizer.set_source_resolution(w, h)


def set_display_scale(scale: float) -> None:
    """호스트 디스플레이 배율(예: 1.0, 1.25, 1.5, 2.0)을 지정한다."""
    _normalizer.set_display_scale(scale)


def mouse_move(x, y):
    tx, ty = _normalizer.map_to_framebuffer(x, y)
    _send(struct.pack(">BBHH", MSG_POINTER_EVENT, 0, tx, ty))


def mouse_down(x, y, b=1):
    tx, ty = _normalizer.map_to_framebuffer(x, y)
    _send(struct.pack(">BBHH", MSG_POINTER_EVENT, BUTTON_MASK.get(b, 0), tx, ty))


def mouse_up(x, y, b=1):
    tx, ty = _normalizer.map_to_framebuffer(x, y)
    _send(struct.pack(">BBHH", MSG_POINTER_EVENT, 0, tx, ty))


def mouse_click(x, y, b=1):
    mouse_down(x, y, b)
    time.sleep(0.025)
    mouse_up(x, y, b)


def mouse_move_norm(nx: float, ny: float):
    tx, ty = _normalizer.from_normalized(nx, ny)
    _send(struct.pack(">BBHH", MSG_POINTER_EVENT, 0, tx, ty))


def mouse_down_norm(nx: float, ny: float, b=1):
    tx, ty = _normalizer.from_normalized(nx, ny)
    _send(struct.pack(">BBHH", MSG_POINTER_EVENT, BUTTON_MASK.get(b, 0), tx, ty))


def mouse_up_norm(nx: float, ny: float, b=1):
    tx, ty = _normalizer.from_normalized(nx, ny)
    _send(struct.pack(">BBHH", MSG_POINTER_EVENT, 0, tx, ty))


def mouse_click_norm(nx: float, ny: float, b=1):
    mouse_down_norm(nx, ny, b)
    time.sleep(0.025)
    mouse_up_norm(nx, ny, b)


def key_down(k):
    _send(struct.pack(">BBHI", MSG_KEY_EVENT, 1, 0, int(k)))


def key_up(k):
    _send(struct.pack(">BBHI", MSG_KEY_EVENT, 0, 0, int(k)))


def key_press(k, hold=0.015):
    key_down(k)
    time.sleep(hold)
    key_up(k)


def _char_to_keysym(ch: str) -> int:
    o = ord(ch)
    if 0x20 <= o <= 0x7E:
        return o
    if o == 0x0A:
        return 0xFF0D
    if o == 0x09:
        return 0xFF09
    if o < 0x100:
        return o
    return 0x01000000 | o


def type_text(t: str, delay: float = 0.015):
    """QEMU / VirtualBox / VMware / x11vnc 공통 호환 문자열 입력.

    대문자 및 Shift 기호 입력 시 Shift_L(0xFFE1)을 명시적으로 눌러
    VMware/VirtualBox 등 scancode 기반 서버에서도 대소문자/기호가 누락되지 않도록 한다.
    """
    shift_down = False
    try:
        for ch in t:
            need_shift = ch in _SHIFTED_CHARS
            if need_shift and not shift_down:
                key_down(0xFFE1)
                time.sleep(0.01)
                shift_down = True
            elif not need_shift and shift_down:
                key_up(0xFFE1)
                time.sleep(0.01)
                shift_down = False
            ks = _char_to_keysym(ch)
            key_press(ks, hold=delay)
            time.sleep(delay)
    finally:
        if shift_down:
            try:
                key_up(0xFFE1)
            except Exception:
                pass


_browser_replay_vars: dict[str, str] = {}
_operator_guard = None
_operator_keys = set()
_operator_pointer = None
_operator_interrupted = False


def set_replay_vars(vars_dict: dict[str, str] | None) -> None:
    """AI/CUA 실행 시 크레덴셜 변수 딕셔너리를 전역 바인딩한다."""
    global _replay_vars
    _replay_vars = dict(vars_dict or {})


def resolve_credential(
    var_name: str,
    cred_type: str = "secret",
    vars: dict[str, str] | None = None,
    default: str | None = None,
) -> str:
    """변수 딕셔너리 → 전역 바인딩 → 환경변수(VAR / RPA_VAR_VAR) 순으로 민감 값을 조회한다."""
    if vars and var_name in vars and vars[var_name] is not None:
        return str(vars[var_name])
    if var_name in _browser_replay_vars:
        return _browser_replay_vars[var_name]
    if var_name in _replay_vars and _replay_vars[var_name] is not None:
        return str(_replay_vars[var_name])
    if var_name in os.environ:
        return os.environ[var_name]
    env_key = f"RPA_VAR_{var_name}"
    if env_key in os.environ:
        return os.environ[env_key]
    if default is not None:
        return str(default)
    raise ValueError(
        f"Missing value for credential '{var_name}' (type={cred_type}). "
        f"Use replay(vars={{'{var_name}': '...'}}), --var {var_name}=..., or the {env_key} environment variable."
    )


def normalize_workflow_url(value: str) -> str:
    """Validate a base URL before typing it into the browser."""
    value = value.strip()
    message = "Enter the application's base URL, including http:// or https://."
    if any(char.isspace() or ord(char) < 32 or char in '\\"<>'
           for char in value):
        raise ValueError(message)
    try:
        parts = urlsplit(value)
        valid = (parts.scheme in {"http", "https"} and bool(parts.hostname)
                 and parts.username is None and parts.password is None
                 and "?" not in value and "#" not in value and parts.port != 0)
    except ValueError as exc:
        raise ValueError(message) from exc
    if not valid:
        raise ValueError(message)
    return value.rstrip("/")


def type_credential(
    var_name: str,
    cred_type: str = "secret",
    vars: dict[str, str] | None = None,
    default: str | None = None,
    delay: float = 0.015,
) -> None:
    """민감 정보(ID/PW/Token)를 평문 노출 없이 변수에서 읽어 입력한다."""
    val = resolve_credential(var_name, cred_type=cred_type, vars=vars, default=default)
    if cred_type == "url":
        val = normalize_workflow_url(val)
    print(f"[vnc] Credential input: {var_name} (type={cred_type}, len={len(val)})")
    type_text(val, delay=delay)


def virtual_keyboard_tap(
    region_name: str,
    rx: float,
    ry: float,
    regions: dict[str, dict] | None = None,
    b: int = 1,
) -> None:
    """가상키보드 영역(bbox/norm_bbox) 내 상대 좌표(rx, ry ∈ [0,1])를 클릭한다."""
    if not regions or region_name not in regions:
        raise ValueError(f"Virtual keyboard region '{region_name}' is undefined.")
    reg = regions[region_name]
    if "norm_bbox" in reg and len(reg["norm_bbox"]) == 4:
        nx, ny, nw, nh = reg["norm_bbox"]
        target_nx = min(max(nx + float(rx) * nw, 0.0), 1.0)
        target_ny = min(max(ny + float(ry) * nh, 0.0), 1.0)
        mouse_click_norm(target_nx, target_ny, b=b)
        return
    bx, by, bw, bh = reg["bbox"]
    tx = bx + float(rx) * max(0, bw - 1)
    ty = by + float(ry) * max(0, bh - 1)
    mouse_click(tx, ty, b=b)


_last_pause_poll_ts: float = 0.0


def check_replay_pause(force: bool = False) -> None:
    """RPA_CONTROL_URL 이 설정된 경우 수동 일시정지 상태인지 확인하고 Resume/Abort 까지 대기한다."""
    global _last_pause_poll_ts
    _check_operator()
    ctrl_url = os.environ.get("RPA_CONTROL_URL", "").strip().rstrip("/")
    if not ctrl_url:
        return
    now = time.monotonic()
    if not force and (now - _last_pause_poll_ts) < 0.2:
        return
    _last_pause_poll_ts = now
    try:
        with urllib.request.urlopen(f"{ctrl_url}/api/replay/vkbd/state", timeout=2.0) as resp:
            st = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return
    if not st.get("paused"):
        if st.get("action") == "abort":
            raise RuntimeError("Replay aborted by user.")
        return
    release_all()
    print("[vnc] Replay paused — waiting for Resume...")
    while True:
        time.sleep(0.2)
        try:
            with urllib.request.urlopen(f"{ctrl_url}/api/replay/vkbd/state", timeout=2.0) as resp:
                st = json.loads(resp.read().decode("utf-8"))
        except Exception:
            continue
        if not st.get("paused"):
            if st.get("action") == "abort":
                raise RuntimeError("Replay aborted by user.")
            print("[vnc] Replay resumed.")
            return


def wait_with_pause(sec: float) -> None:
    """대기 중 일시정지 요청을 감지해 멈추고 Resume 시 남은 대기를 이어간다."""
    ctrl_url = os.environ.get("RPA_CONTROL_URL", "").strip().rstrip("/")
    if not ctrl_url and _operator_guard is None:
        if sec > 0:
            time.sleep(sec)
        return
    check_replay_pause(force=sec >= 0.05)
    remaining = max(0.0, float(sec))
    while remaining > 0:
        chunk = min(0.2, remaining)
        time.sleep(chunk)
        remaining -= chunk
        if remaining > 0.01 or _operator_guard:
            check_replay_pause(force=False)


def wait_for_virtual_keyboard_input(
    region_name: str,
    var_name: str | None = None,
    cred_type: str = "pin",
    regions: dict[str, dict] | None = None,
    vars: dict[str, str] | None = None,
    prompt: str = "",
) -> None:
    """가상키보드(숫자/배열 랜덤) 구간에서 noVNC 창을 열어 사용자가 직접 입력하고 Resume 할 때까지 대기한다."""
    release_all()
    reg = (regions or {}).get(region_name)
    _ = vars  # 향후 자동 OCR 매핑 확장용 시그니처 유지
    ctrl_url = os.environ.get("RPA_CONTROL_URL", "").strip().rstrip("/")
    if ctrl_url:
        payload = json.dumps({
            "reason": "virtual_keyboard",
            "region_name": region_name,
            "region": reg,
            "var_name": var_name or "",
            "cred_type": cred_type,
            "prompt": prompt or f"Enter input on virtual keyboard '{region_name}' in noVNC, then click Resume Replay.",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{ctrl_url}/api/replay/vkbd/pause",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            resp.read()
        print(f"[vnc] Waiting for manual virtual keyboard input on '{region_name}'...")
        while True:
            time.sleep(0.2)
            with urllib.request.urlopen(f"{ctrl_url}/api/replay/vkbd/state", timeout=5.0) as resp:
                st = json.loads(resp.read().decode("utf-8"))
            if not st.get("paused"):
                if st.get("action") == "abort":
                    raise RuntimeError(f"Replay aborted during virtual keyboard input ({region_name}).")
                print(f"[vnc] Resumed after virtual keyboard input ({region_name}).")
                return
    print(f"[vnc] Virtual keyboard pause ('{region_name}'): type directly in VNC, then press Enter to resume...")
    if sys.stdin is not None and sys.stdin.isatty():
        input()
    else:
        raise RuntimeError(
            f"Interactive virtual keyboard pause for '{region_name}' requires RPA_CONTROL_URL or an interactive TTY."
        )


def release_all():
    for b in (1, 2, 3):
        try:
            mouse_up(0, 0, b)
        except Exception:
            pass
    for m in (0xFFE1, 0xFFE2, 0xFFE3, 0xFFE4, 0xFFE7, 0xFFE8, 0xFFE9, 0xFFEA, 0xFFEB, 0xFFEC):
        try:
            key_up(m)
        except Exception:
            pass


# ════════════════════════════════════════════════════════════════════
#  ②-B PaddleOCR 엔진 (호스트 NPU → GPU → CPU 자동 선택 · 모델 다운로드 · 추론)
# ════════════════════════════════════════════════════════════════════
MODELS = {
    "ko": "korean_PP-OCRv5_mobile_rec",
    "ja": "PP-OCRv5_mobile_rec",
    "en": "en_PP-OCRv5_mobile_rec",
    "zh": "PP-OCRv5_mobile_rec",
}
# PP-OCRv5 recognition groups. Keep the existing short codes for saved workflows.
for _group, _languages in (
    ("latin", "af az bs cs cy da de es et fr ga hr hu id is it ku la lt lv mi ms mt nl no oc pi pl pt ro "
              "rs_latin sk sl sq sv sw tl tr uz vi french german fi eu gl lb rm ca qu"),
    ("eslav", "ru be uk"),
    ("arabic", "ar fa ug ur ps sd bal"),
    ("cyrillic", "rs_cyrillic bg mn abq ady kbd ava dar inh che lbe lez tab kk ky tg mk tt cv ba mhr mo "
                 "udm kv os bua xal tyv sah kaa"),
    ("devanagari", "hi mr ne bh mai ang bho mah sck new gom sa bgc"),
    ("th", "th"),
    ("el", "el"),
    ("te", "te"),
    ("ta", "ta"),
):
    MODELS.update(dict.fromkeys(_languages.split(), f"{_group}_PP-OCRv5_mobile_rec"))
MODELS.update({alias: MODELS[code] for alias, code in (
    ("korean", "ko"), ("japan", "ja"), ("ch", "zh"), ("chinese_cht", "zh"),
)})
OCR_MODELS = MODELS
OCR_DET_MODEL = "PP-OCRv5_mobile_det"
_PIPELINES: dict[tuple[str, str], object] = {}
_REC_PIPELINES: dict[tuple[str, str], object] = {}


def _shared_ocr_client():
    if os.environ.get("RPA_SHARED_OCR") != "1" or os.environ.get("RPA_OCR_SERVICE_PROCESS") == "1":
        return None
    try:
        import ocr_service
    except ImportError:
        source = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "integrations", "rpa-mcp")
        if not os.path.isfile(os.path.join(source, "ocr_service.py")):
            raise RuntimeError("Shared OCR support is missing from this recorder package")
        sys.path.insert(0, source)
        import ocr_service
    return ocr_service


def inspect_ocr_host() -> dict:
    """호스트의 NPU / GPU / CPU 가속기 및 OCR 백엔드 설치 상태를 점검한다."""
    shared = _shared_ocr_client()
    if shared:
        return shared.request("inspect")
    is_apple = sys.platform == "darwin"
    vision = {}
    if is_apple:
        from apple_vision import vision_info

        try:
            vision = vision_info()
        except (OSError, RuntimeError):
            pass
    has_paddle = find_spec("paddle") is not None
    has_paddleocr = find_spec("paddleocr") is not None
    npus: list[int] = []
    cuda_gpus = 0
    if has_paddle and not is_apple:
        try:
            import paddle  # type: ignore

            custom_devices = getattr(paddle.device, "get_available_custom_device", lambda: [])() or []
            npus = sorted(int(v.split(":")[1]) for v in custom_devices if re.fullmatch(r"npu:\d+", v))
            cuda_gpus = paddle.device.cuda.device_count() if paddle.device.is_compiled_with_cuda() else 0
        except Exception:
            pass
    hw_npu_nodes = [
        p for p in ("/dev/davinci0", "/dev/accel/accel0", "/dev/hailo0") if os.path.exists(p)
    ]
    rec_device = "cpu"
    try:
        rec_device = choose_ocr_device("auto")
    except Exception:
        rec_device = "cpu"
    return {
        "platform": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "ocr_backend": "apple-vision" if is_apple else "paddleocr",
        "vision_available": bool(vision),
        "ocr_architecture": vision.get("architecture"),
        "supported_languages": vision.get("languages", []) if is_apple else list(MODELS),
        "has_paddle": has_paddle,
        "has_paddleocr": has_paddleocr,
        "npus": [f"npu:{i}" for i in npus],
        "cuda_gpus": cuda_gpus,
        "hw_npu_nodes": hw_npu_nodes,
        "recommended_device": rec_device,
        "models": {} if is_apple else dict(MODELS),
        "det_model": None if is_apple else OCR_DET_MODEL,
    }


def choose_ocr_device(requested: str = "auto") -> str:
    """호스트 환경에 따라 NPU -> GPU -> CPU 순으로 최적 OCR 장치를 선택한다."""
    shared = _shared_ocr_client()
    if shared:
        return shared.request("choose_device", requested=requested)
    req = str(requested).lower().strip()
    if sys.platform == "darwin":
        return "apple-vision"
    if req == "auto" and os.environ.get("RPA_OCR_DEVICE", "").strip().lower() == "cpu":
        return "cpu"
    if req == "cpu":
        return "cpu"

    has_paddle = find_spec("paddle") is not None
    if not has_paddle:
        if req in ("auto", "gpu-first"):
            return "cpu"
        if req in ("npu", "ascend", "ascend-npu") or re.fullmatch(r"npu:\d+", req):
            raise RuntimeError("Requested PaddleOCR NPU is unavailable; install PaddlePaddle NPU backend")
        if req in ("cuda", "gpu", "nvidia") or re.fullmatch(r"gpu:\d+", req):
            raise RuntimeError("Requested PaddleOCR CUDA device is unavailable; install PaddlePaddle GPU build")
        raise ValueError("PaddleOCR device must be auto, cpu, gpu[:index] or npu[:index]")

    import paddle  # type: ignore

    custom_devices = getattr(paddle.device, "get_available_custom_device", lambda: [])() or []
    npus = sorted(int(value.split(":")[1]) for value in custom_devices if re.fullmatch(r"npu:\d+", value))
    available = paddle.device.cuda.device_count() if paddle.device.is_compiled_with_cuda() else 0

    if req in ("auto", "gpu-first"):
        if req == "auto" and npus:
            return f"npu:{npus[0]}"
        if available:
            return "gpu:0"
        if req == "gpu-first" and npus:
            return f"npu:{npus[0]}"
        return "cpu"
    if req in ("npu", "ascend", "ascend-npu"):
        req = "npu:0"
    if re.fullmatch(r"npu:\d+", req):
        if int(req.split(":")[1]) not in npus:
            raise RuntimeError("Requested PaddleOCR NPU is unavailable; install a compatible PaddlePaddle NPU backend")
        return req
    if req in ("cuda", "gpu", "nvidia"):
        req = "gpu:0"
    if not re.fullmatch(r"gpu:\d+", req):
        raise ValueError("PaddleOCR device must be auto, cpu, gpu[:index] or npu[:index]")
    if int(req.split(":")[1]) >= available:
        raise RuntimeError("Requested PaddleOCR CUDA device is unavailable; install a compatible PaddlePaddle GPU build")
    return req


def get_pipeline(language: str, device: str = "auto"):
    if language not in MODELS:
        raise ValueError(f"Unsupported OCR language '{language}'. Supported: {list(MODELS)}")
    dev = choose_ocr_device(device)
    name = MODELS[language]
    key = (name, dev)
    if key in _PIPELINES:
        return _PIPELINES[key]
    try:
        from paddleocr import PaddleOCR  # type: ignore
    except ImportError as e:
        raise RuntimeError(
            "PaddleOCR is not installed. Install with: pip install paddlepaddle paddleocr"
        ) from e
    try:
        _PIPELINES[key] = PaddleOCR(
            device=dev,
            text_recognition_model_name=name,
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            text_detection_model_name=OCR_DET_MODEL,
            text_det_thresh=0.2,
            text_det_box_thresh=0.35,
            text_det_unclip_ratio=1.8,
            enable_mkldnn=False,
            cpu_threads=4,
        )
    except TypeError:
        _PIPELINES[key] = PaddleOCR(
            device=dev,
            text_recognition_model_name=name,
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            text_detection_model_name=OCR_DET_MODEL,
            enable_mkldnn=False,
            cpu_threads=4,
        )
    return _PIPELINES[key]


def _get_rec_pipeline(language: str, device: str = "auto"):
    """det 실패 시 잘린 단일 ROI 를 직접 인식하기 위한 TextRecognition 파이프라인."""
    if language not in MODELS:
        return None
    dev = choose_ocr_device(device)
    name = MODELS[language]
    key = (name, dev)
    if key in _REC_PIPELINES:
        return _REC_PIPELINES[key]
    try:
        from paddleocr import TextRecognition  # type: ignore
    except ImportError:
        return None
    try:
        _REC_PIPELINES[key] = TextRecognition(model_name=name, device=dev)
    except TypeError:
        try:
            _REC_PIPELINES[key] = TextRecognition(model_name=name)
        except Exception:
            return None
    except Exception as error:
        if dev.startswith("gpu:") and _is_cuda_oom(error):
            raise
        return None
    return _REC_PIPELINES[key]


def _extract_ocr_items(result) -> tuple[list, list, list]:
    """PaddleOCR 2.x/3.x 및 TextRecognition 결과 객체에서 텍스트/점수/폴리곤 리스트를 추출한다."""
    src = None
    if isinstance(result, dict):
        src = result.get("res") if isinstance(result.get("res"), dict) and "rec_texts" not in result and "rec_text" not in result else result
    else:
        j = getattr(result, "json", None)
        if isinstance(j, dict):
            src = j.get("res") if isinstance(j.get("res"), dict) else j
        elif hasattr(result, "get"):
            src = result
    if src is not None:
        if "rec_texts" in src or (hasattr(src, "get") and src.get("rec_texts") is not None):
            texts = list(src.get("rec_texts") or [])
            scores = list(src.get("rec_scores") or [])
            polys = list(src.get("rec_polys") or [])
            return texts, scores, polys
        if "rec_text" in src or (hasattr(src, "get") and src.get("rec_text") is not None):
            txt = str(src.get("rec_text") or "")
            sc = float(src.get("rec_score") or 0.0)
            return ([txt] if txt else []), ([sc] if txt else []), ([[[0, 0], [1, 0], [1, 1], [0, 1]]] if txt else [])
    rec_texts = getattr(result, "rec_texts", None)
    if rec_texts is not None:
        return list(rec_texts or []), list(getattr(result, "rec_scores", None) or []), list(getattr(result, "rec_polys", None) or [])
    rec_text = getattr(result, "rec_text", None)
    if rec_text:
        return [str(rec_text)], [float(getattr(result, "rec_score", 0.0) or 0.0)], [[[0, 0], [1, 0], [1, 1], [0, 1]]]
    return [], [], []


def _write_png_rgb(path: str, width: int, height: int, rgb_bytes: bytes) -> str:
    """외부 Pillow 없이 순수 파이썬(zlib/struct)으로 RGB PNG 파일을 생성한다."""
    stride = width * 3
    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # filter type 0
        start = y * stride
        raw_rows.extend(rgb_bytes[start:start + stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw_rows), 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return path


_OCR_CUDA_LOCK = None
_OCR_CUDA_EXHAUSTED = False


def _ocr_cuda_available():
    """Give one local process the CUDA OCR models for its lifetime."""
    global _OCR_CUDA_LOCK
    if _OCR_CUDA_EXHAUSTED:
        return False
    if _OCR_CUDA_LOCK is not None:
        return True
    uid = getattr(os, "getuid", lambda: "local")()
    lock_path = os.path.join(tempfile.gettempdir(), f"rpa-sandbox-ocr-cuda-{uid}.lock")
    try:
        descriptor = os.open(lock_path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError:
        return False
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(descriptor)
        return False
    _OCR_CUDA_LOCK = descriptor
    return True


def _is_cuda_oom(error):
    while error is not None:
        message = str(error).lower()
        if ("cudaerrormemoryallocation" in message or "cuda_error_out_of_memory" in message
                or "cudnn_status_alloc_failed" in message
                or ("out of memory" in message and any(word in message for word in ("cuda", "gpu", "resourceexhausted")))):
            return True
        error = error.__cause__ or error.__context__
    return False


def _with_ocr_device(requested, execute):
    global _OCR_CUDA_EXHAUSTED
    device = choose_ocr_device(requested)
    if not device.startswith("gpu:"):
        return execute(device)
    if not _ocr_cuda_available():
        return execute("cpu")
    try:
        return execute(device)
    except Exception as error:
        if not _is_cuda_oom(error):
            raise
        _OCR_CUDA_EXHAUSTED = True
        for cache in (_PIPELINES, _REC_PIPELINES):
            for key in list(cache):
                if key[1].startswith("gpu:"):
                    del cache[key]
    print("CUDA OCR ran out of memory. Retrying on CPU.", file=sys.stderr)
    return execute("cpu")


def warmup(languages=("ko", "en", "ja", "zh"), *, device: str = "auto", run_predict: bool = True) -> dict:
    """선택된 장치(NPU > GPU > CPU)에 맞춰 OCR 모델을 다운로드·초기화하고 웜업을 수행한다."""
    shared = _shared_ocr_client()
    if shared:
        return shared.request("warmup", languages=list(languages), device=device, run_predict=run_predict)
    if sys.platform == "darwin":
        from apple_vision import vision_info

        vision = vision_info()
        return {"device": "apple-vision", "loaded": [], "supported_languages": vision["languages"],
                "host": inspect_ocr_host()}
    return _with_ocr_device(device, lambda dev: _warmup_on_device(languages, dev, run_predict))


def _warmup_on_device(languages, dev, run_predict):
    loaded = []
    for language in languages:
        get_pipeline(language, dev)
        loaded.append({"language": language, "model": MODELS[language], "device": dev})
    if run_predict and loaded:
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        tmp_path = tmp.name
        tmp.close()
        try:
            _write_png_rgb(tmp_path, 64, 32, b"\xff" * (64 * 32 * 3))
            seen_models: set[str] = set()
            for language in languages:
                m = MODELS[language]
                if m in seen_models:
                    continue
                seen_models.add(m)
                list(get_pipeline(language, dev).predict(tmp_path))
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    return {"device": dev, "det_model": OCR_DET_MODEL, "loaded": loaded, "host": inspect_ocr_host()}


def recognize(
    image,
    languages=("ko", "en", "ja", "zh"),
    *,
    device: str = "auto",
    min_confidence: float = 0.45,
    allow_rec_fallback: bool = False,
) -> list[dict]:
    """이미지 파일(또는 ndarray)에서 텍스트를 인식한다. device='auto' 시 NPU > GPU > CPU 순 선택."""
    shared = _shared_ocr_client()
    if shared:
        return shared.recognize(image, languages=list(languages), device=device,
                                min_confidence=min_confidence, allow_rec_fallback=allow_rec_fallback)
    if sys.platform == "darwin":
        from apple_vision import recognize_vision

        return recognize_vision(image, languages, min_confidence)
    return _with_ocr_device(device, lambda dev: _recognize_on_device(
        image, languages, dev, min_confidence, allow_rec_fallback,
    ))


def _recognize_on_device(image, languages, dev, min_confidence, allow_rec_fallback):
    lines: list[dict] = []
    predictions: dict[str, list[dict]] = {}
    for language in languages:
        if language not in MODELS:
            continue
        name = MODELS[language]
        if name not in predictions:
            predictions[name] = []
            pipe = get_pipeline(language, dev)
            for result in pipe.predict(image):
                rec_texts, rec_scores, rec_polys = _extract_ocr_items(result)
                for idx, (text, score) in enumerate(zip(rec_texts, rec_scores)):
                    text_s = str(text or "")
                    if not text_s.strip() or float(score) < min_confidence:
                        continue
                    poly = rec_polys[idx] if idx < len(rec_polys) else [[0, 0], [1, 0], [1, 1], [0, 1]]
                    coords = poly.tolist() if hasattr(poly, "tolist") else list(poly)
                    xs = [p[0] for p in coords]
                    ys = [p[1] for p in coords]
                    predictions[name].append({
                        "text": str(text),
                        "confidence": float(score),
                        "xyxy": [min(xs), min(ys), max(xs), max(ys)],
                    })
        lines.extend({**line, "language": language} for line in predictions[name])

    if not lines and allow_rec_fallback:
        rec_preds: dict[str, list[dict]] = {}
        for language in languages:
            if language not in MODELS:
                continue
            name = MODELS[language]
            if name not in rec_preds:
                rec_preds[name] = []
                rec_pipe = _get_rec_pipeline(language, dev)
                if rec_pipe is not None:
                    try:
                        for result in rec_pipe.predict(image):
                            rec_texts, rec_scores, rec_polys = _extract_ocr_items(result)
                            for idx, (text, score) in enumerate(zip(rec_texts, rec_scores)):
                                if float(score) < min_confidence or not str(text).strip():
                                    continue
                                poly = rec_polys[idx] if idx < len(rec_polys) else [[0, 0], [1, 0], [1, 1], [0, 1]]
                                coords = poly.tolist() if hasattr(poly, "tolist") else list(poly)
                                xs = [p[0] for p in coords]
                                ys = [p[1] for p in coords]
                                rec_preds[name].append({
                                    "text": str(text),
                                    "confidence": float(score),
                                    "xyxy": [min(xs), min(ys), max(xs), max(ys)],
                                })
                    except Exception as error:
                        if dev.startswith("gpu:") and _is_cuda_oom(error):
                            raise
            lines.extend({**line, "language": language} for line in rec_preds[name])
    return lines


def _upscale_rgb_bilinear(rgb: bytes, w: int, h: int, scale: int) -> tuple[bytes, int, int]:
    """작은 UI 글씨(10~14px)의 OCR 인식률을 높이기 위해 순수 파이썬 쌍선형 보간으로 확대한다."""
    s = max(1, min(4, int(scale)))
    if s <= 1 or w <= 0 or h <= 0 or len(rgb) != w * h * 3:
        return rgb, w, h
    out_w = w * s
    out_h = h * s
    stride = w * 3
    x_map: list[tuple[int, int, float, float]] = []
    for ox in range(out_w):
        gx = (ox + 0.5) / s - 0.5
        if gx <= 0.0:
            x_map.append((0, 0, 1.0, 0.0))
        elif gx >= w - 1:
            x_map.append((w - 1, w - 1, 1.0, 0.0))
        else:
            x0 = int(gx)
            fx = gx - x0
            x_map.append((x0, x0 + 1, 1.0 - fx, fx))

    out = bytearray(out_w * out_h * 3)
    di = 0
    for oy in range(out_h):
        gy = (oy + 0.5) / s - 0.5
        if gy <= 0.0:
            y0, y1, wy0, wy1 = 0, 0, 1.0, 0.0
        elif gy >= h - 1:
            y0, y1, wy0, wy1 = h - 1, h - 1, 1.0, 0.0
        else:
            y0 = int(gy)
            fy = gy - y0
            y1 = y0 + 1
            wy0 = 1.0 - fy
            wy1 = fy
        row0 = y0 * stride
        row1 = y1 * stride
        for x0, x1, wx0, wx1 in x_map:
            p00 = row0 + x0 * 3
            p01 = row0 + x1 * 3
            p10 = row1 + x0 * 3
            p11 = row1 + x1 * 3
            w00 = wx0 * wy0
            w01 = wx1 * wy0
            w10 = wx0 * wy1
            w11 = wx1 * wy1
            out[di] = int(rgb[p00] * w00 + rgb[p01] * w01 + rgb[p10] * w10 + rgb[p11] * w11 + 0.5)
            out[di + 1] = int(rgb[p00 + 1] * w00 + rgb[p01 + 1] * w01 + rgb[p10 + 1] * w10 + rgb[p11 + 1] * w11 + 0.5)
            out[di + 2] = int(rgb[p00 + 2] * w00 + rgb[p01 + 2] * w01 + rgb[p10 + 2] * w10 + rgb[p11 + 2] * w11 + 0.5)
            di += 3
    return bytes(out), out_w, out_h


def _pad_rgb_edge(rgb: bytes, w: int, h: int, pad: int) -> tuple[bytes, int, int]:
    """작은 OCR ROI 크롭 경계에 외곽 픽셀을 복제 패딩해 텍스트 탐지 누락을 방지한다."""
    p = max(0, int(pad))
    if p <= 0 or w <= 0 or h <= 0 or len(rgb) != w * h * 3:
        return rgb, w, h
    stride = w * 3
    out_w = w + 2 * p
    out_h = h + 2 * p
    rows: list[bytes] = []
    for row in range(h):
        rbytes = rgb[row * stride:(row + 1) * stride]
        rows.append(rbytes[:3] * p + rbytes + rbytes[-3:] * p)
    padded = ([rows[0]] * p) + rows + ([rows[-1]] * p)
    return b"".join(padded), out_w, out_h


def capture_vnc_framebuffer(
    host: str = "127.0.0.1",
    port: int = 5900,
    password: str = "",
    bbox: tuple[int, int, int, int] | list[int] | None = None,
    output_png: str | None = None,
    timeout: float = 8.0,
    pad: int = 0,
    scale: int = 1,
    info_out: dict | None = None,
) -> tuple[str, int, int]:
    """VNC 서버의 현재 프레임버퍼(Raw 인코딩)를 순수 파이썬으로 캡처해 PNG 로 저장한다."""
    s = socket.create_connection((host, port), timeout=timeout)
    s.settimeout(timeout)

    def rx(n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("VNC closed during screenshot capture")
            buf.extend(chunk)
        return bytes(buf)

    try:
        ver = rx(12)
        mj, mi = int(ver[4:7]), int(ver[8:11])
        cver = (3, 8) if (mj, mi) >= (3, 8) else ((3, 7) if (mj, mi) == (3, 7) else (3, 3))
        s.sendall(f"RFB {cver[0]:03d}.{cver[1]:03d}\n".encode("ascii"))
        if cver >= (3, 7):
            ntypes = rx(1)[0]
            types = list(rx(ntypes))
            if 1 in types and (not password or 2 not in types):
                sec = 1
                s.sendall(b"\x01")
            elif 2 in types:
                sec = 2
                s.sendall(b"\x02")
                s.sendall(vnc_des_encrypt(password, rx(16)))
            else:
                sec = 1
                s.sendall(b"\x01")
        else:
            sec = struct.unpack(">I", rx(4))[0]
            if sec == 2:
                s.sendall(vnc_des_encrypt(password, rx(16)))
        if sec == 2 or cver >= (3, 8):
            if struct.unpack(">I", rx(4))[0] != 0:
                raise ConnectionError("VNC auth failed during capture")

        s.sendall(b"\x01")  # ClientInit shared=1
        hdr = rx(24)
        fb_w, fb_h = struct.unpack(">HH", hdr[0:4])
        if info_out is not None:
            info_out["fb_resolution"] = [fb_w, fb_h]
        pf = hdr[4:20]
        nl = struct.unpack(">I", hdr[20:24])[0]
        if nl:
            rx(nl)

        bpp, _depth, big_endian, true_color, r_max, g_max, b_max, r_sh, g_sh, b_sh = struct.unpack(">BBBBHHHBBB3x", pf)
        if not true_color:
            # 8bpp 컬러맵 서버는 32bpp TrueColor 로 전환 요청
            pf32 = struct.pack(">BBBBHHHBBB3x", 32, 24, 0, 1, 255, 255, 255, 16, 8, 0)
            s.sendall(b"\x00\x00\x00\x00" + pf32)
            bpp, big_endian, r_max, g_max, b_max, r_sh, g_sh, b_sh = (32, 0, 255, 255, 255, 16, 8, 0)
        bytes_pp = max(1, bpp // 8)
        # Raw(0) 인코딩만 요청해 단순 파싱 보장
        s.sendall(struct.pack(">BBHi", MSG_SET_ENCODINGS, 0, 1, 0))
        rx_x, rx_y, rx_w, rx_h = (0, 0, fb_w, fb_h)
        if bbox and len(bbox) == 4:
            bx, by, bw, bh = [int(v) for v in bbox]
            rx_x = min(max(bx, 0), max(0, fb_w - 1))
            rx_y = min(max(by, 0), max(0, fb_h - 1))
            rx_w = min(max(bw, 1), max(1, fb_w - rx_x))
            rx_h = min(max(bh, 1), max(1, fb_h - rx_y))
        s.sendall(struct.pack(">BBHHHH", MSG_FB_UPDATE_REQUEST, 0, rx_x, rx_y, rx_w, rx_h))

        rgb = bytearray(rx_w * rx_h * 3)
        seen = bytearray(rx_w * rx_h)
        total_need = rx_w * rx_h
        covered = 0
        deadline = time.monotonic() + timeout
        first_overlap_ts: float | None = None
        while time.monotonic() < deadline and covered < total_need:
            if first_overlap_ts is not None and (time.monotonic() - first_overlap_ts) >= 0.45:
                break
            try:
                mtype = rx(1)[0]
            except socket.timeout:
                if covered > 0:
                    break
                raise
            if mtype == 0:  # FramebufferUpdate
                rx(1)
                nrects = struct.unpack(">H", rx(2))[0]
                for _ in range(nrects):
                    ux, uy, uw, uh, enc = struct.unpack(">HHHHi", rx(12))
                    if enc != 0:
                        raise RuntimeError(f"Unsupported RFB encoding {enc} during capture")
                    raw = rx(uw * uh * bytes_pp)
                    endian = "big" if big_endian else "little"
                    rm = max(1, r_max)
                    gm = max(1, g_max)
                    bm = max(1, b_max)
                    overlap_here = False
                    for row in range(uh):
                        py = uy + row - rx_y
                        if not (0 <= py < rx_h):
                            continue
                        for col in range(uw):
                            px = ux + col - rx_x
                            if not (0 <= px < rx_w):
                                continue
                            overlap_here = True
                            off = (row * uw + col) * bytes_pp
                            val = int.from_bytes(raw[off:off + bytes_pp], endian)
                            si = py * rx_w + px
                            di = si * 3
                            rgb[di] = (((val >> r_sh) & r_max) * 255) // rm
                            rgb[di + 1] = (((val >> g_sh) & g_max) * 255) // gm
                            rgb[di + 2] = (((val >> b_sh) & b_max) * 255) // bm
                            if not seen[si]:
                                seen[si] = 1
                                covered += 1
                    if overlap_here and first_overlap_ts is None:
                        first_overlap_ts = time.monotonic()
                        s.settimeout(min(timeout, 0.45))
            elif mtype == 1:  # SetColourMapEntries
                rx(3)
                nc = struct.unpack(">H", rx(2))[0]
                rx(nc * 6)
            elif mtype == 2:  # Bell
                continue
            elif mtype == 3:  # ServerCutText
                rx(3)
                cl = struct.unpack(">I", rx(4))[0]
                if cl:
                    rx(cl)

        if not output_png:
            tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
            output_png = tmp.name
            tmp.close()
        up_rgb, up_w, up_h = _upscale_rgb_bilinear(bytes(rgb), rx_w, rx_h, scale)
        out_rgb, out_w, out_h = _pad_rgb_edge(up_rgb, up_w, up_h, pad)
        _write_png_rgb(output_png, out_w, out_h, out_rgb)
        return output_png, out_w, out_h
    finally:
        try:
            s.close()
        except OSError:
            pass



def ocr_region_image_layout(width: int, height: int) -> tuple[int, int]:
    """Return the common OCR crop scale and edge padding."""
    if width >= 320 and height >= 120:
        return 1, 0
    scale = min(4, max(2, (119 + height) // height))
    while scale > 1 and (width * scale > 960 or height * scale > 480):
        scale -= 1
    return scale, 24


def ocr_read_vnc_region(
    host: str = "127.0.0.1",
    port: int = 5900,
    password: str = "",
    bbox: tuple[int, int, int, int] | list[int] | None = None,
    languages=("ko", "en"),
    device: str = "auto",
    min_confidence: float = 0.0,
    preview_out: dict | None = None,
) -> list[dict]:
    """Capture the VNC screen or ROI and read text with the selected OCR backend."""
    up_scale = 1
    pad = 0
    if bbox and len(bbox) == 4:
        bw, bh = max(1, int(bbox[2])), max(1, int(bbox[3]))
        up_scale, pad = ocr_region_image_layout(bw, bh)
    cap_info: dict = {}
    try:
        png_path, _w, _h = capture_vnc_framebuffer(
            host, port, password, bbox=bbox, pad=pad, scale=up_scale, info_out=cap_info
        )
    except TypeError:
        try:
            png_path, _w, _h = capture_vnc_framebuffer(host, port, password, bbox=bbox, pad=pad, scale=up_scale)
        except TypeError:
            png_path, _w, _h = capture_vnc_framebuffer(host, port, password, bbox=bbox, pad=pad)
    try:
        if preview_out is not None:
            if cap_info.get("fb_resolution"):
                preview_out["fb_resolution"] = cap_info["fb_resolution"]
            try:
                with open(png_path, "rb") as pf:
                    preview_out["data_url"] = "data:image/png;base64," + base64.b64encode(pf.read()).decode("ascii")
            except OSError:
                pass
        try:
            return recognize(
                png_path,
                min_confidence=min_confidence,
                languages=languages,
                device=device,
                allow_rec_fallback=bool(bbox),
            )
        except TypeError:
            return recognize(png_path, min_confidence=min_confidence, languages=languages, device=device)
    finally:
        try:
            os.remove(png_path)
        except OSError:
            pass


DEFAULT_REPLAY_SPEED = 0.8
DEFAULT_OCR_RETRIES = 3
CUA_HANDOVER_EXIT_CODE = 3


class OcrAssertionError(AssertionError):
    """OCR 영역에서 기대 문자열을 요구 신뢰도 이상으로 찾지 못했을 때 발생한다."""

    def __init__(
        self,
        message: str,
        *,
        handover: dict | None = None,
        result: dict | None = None,
    ):
        super().__init__(message)
        self.handover = handover
        self.result = result


def build_cua_handover(
    region_name: str = "",
    *,
    expected_text: str | None = None,
    expected_var: str | None = None,
    masked: bool = False,
    min_confidence: float = 0.90,
    confidence: float = 0.0,
    attempts: int = 1,
    retries: int = DEFAULT_OCR_RETRIES,
    detected_text: str = "",
    reason: str = "",
    bbox: list[int] | tuple[int, int, int, int] | None = None,
    norm_bbox: list[float] | tuple[float, float, float, float] | None = None,
    host: str | None = None,
    port: int | None = None,
    device: str = "auto",
) -> dict:
    h = str(host or _conn_host or DEFAULT_HOST)
    p = int(port if port is not None else (_conn_port or DEFAULT_PORT))
    rname = str(region_name or "ocr_region")
    is_masked = bool(masked or expected_var)
    target_desc = f"var={expected_var}" if is_masked else f"expected={expected_text!r}"
    prompt = (
        f"OCR verification failed in region '{rname}' ({target_desc}) after {int(attempts)} attempt(s) "
        f"(retries={int(retries)}, confidence={float(confidence):.3f}, threshold={float(min_confidence):.2f}, "
        f"detected={detected_text!r}). Hand over control to CUA agent on VNC {h}:{p}."
    )
    payload: dict = {
        "schema": "rpa.cua_handover.v1",
        "handover": True,
        "action": "handover_to_cua",
        "reason": "ocr_not_found_after_retries",
        "detail": reason or "Expected OCR string was not found within confidence threshold after retries.",
        "region_name": rname,
        "bbox": list(bbox) if bbox is not None else None,
        "norm_bbox": list(norm_bbox) if norm_bbox is not None else None,
        "min_confidence": round(float(min_confidence), 4),
        "confidence": round(float(confidence), 4),
        "attempts": int(attempts),
        "retries": int(retries),
        "masked": is_masked,
        "expected_var": str(expected_var or ""),
        "detected_text": str(detected_text or ""),
        "device": str(device or "auto"),
        "target": {
            "host": h,
            "port": p,
            "resolution": [_remote_w, _remote_h],
        },
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "prompt": prompt,
    }
    if not is_masked and expected_text:
        payload["expected_text"] = str(expected_text)
    return payload


def emit_cua_handover(handover: dict) -> dict:
    """OCR 실패 시 CUA 에이전트로 제어권을 인계하기 위한 구조화 신호를 출력/저장/전달한다."""
    payload = {k: v for k, v in dict(handover or {}).items() if not str(k).startswith("_")}
    if _browser_replay_vars:
        for key in ("detected_text", "expected_text", "prompt", "detail"):
            payload.pop(key, None)
    encoded = json.dumps(payload, ensure_ascii=False)
    print(f"[CUA_HANDOVER] {encoded}", file=sys.stderr, flush=True)
    out_file = os.environ.get("RPA_CUA_HANDOVER_FILE", "").strip()
    if out_file:
        try:
            out_dir = os.path.dirname(os.path.abspath(out_file))
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            with open(out_file, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    ctrl_url = os.environ.get("RPA_CONTROL_URL", "").strip()
    if ctrl_url:
        try:
            request = urllib.request.Request(
                f"{ctrl_url.rstrip('/')}/api/cua/handover",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=1.5):
                pass
        except Exception:
            pass
    if isinstance(handover, dict):
        handover["_emitted"] = True
    return payload


def _norm_ocr_text(text: str) -> str:
    return " ".join((text or "").split())


def _compact_ocr_text(text: str) -> str:
    return re.sub(r"\s+", "", str(text or ""))


def _ocr_box_iou(a: list | tuple | None, b: list | tuple | None) -> float:
    if not a or not b or len(a) < 4 or len(b) < 4:
        return 0.0
    try:
        ax0, ay0, ax1, ay1 = float(a[0]), float(a[1]), float(a[2]), float(a[3])
        bx0, by0, bx1, by1 = float(b[0]), float(b[1]), float(b[2]), float(b[3])
    except (TypeError, ValueError):
        return 0.0
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_a = max(1e-6, (ax1 - ax0) * (ay1 - ay0))
    area_b = max(1e-6, (bx1 - bx0) * (by1 - by0))
    return inter / max(1e-6, area_a + area_b - inter)


def _dedupe_ocr_lines(lines: list[dict]) -> list[dict]:
    """빈 텍스트를 제거하고 다국어 모델(ko/en) 간 동일·중첩 박스 중복을 신뢰도 우선으로 정리한다."""
    non_empty = [dict(l) for l in (lines or []) if str(l.get("text", "")).strip()]
    if len(non_empty) <= 1:
        return non_empty

    kept: list[dict] = []
    for cand in sorted(non_empty, key=lambda l: float(l.get("confidence", 0.0)), reverse=True):
        c_txt = _norm_ocr_text(str(cand.get("text", "")))
        c_box = cand.get("xyxy")
        dup = False
        for idx, prev in enumerate(kept):
            p_txt = _norm_ocr_text(str(prev.get("text", "")))
            p_box = prev.get("xyxy")
            iou = _ocr_box_iou(c_box, p_box)
            if c_txt == p_txt and (iou >= 0.35 or not c_box or not p_box):
                dup = True
                break
            if iou >= 0.55:
                dup = True
                break
        if not dup:
            kept.append(cand)

    def _sort_key(l: dict) -> tuple[float, float]:
        box = l.get("xyxy")
        if box and len(box) >= 4:
            try:
                return (round(float(box[1]) / 12.0), float(box[0]))
            except (TypeError, ValueError):
                pass
        return (0.0, 0.0)

    kept.sort(key=_sort_key)
    return kept


def _extract_ocr_word_tokens(lines: list[dict]) -> list[dict]:
    """인식된 라인에서 공백/구분자 없는 단일 단어 후보 목록을 추출한다."""
    tokens: dict[str, dict] = {}
    for line in (lines or []):
        txt = str(line.get("text", "")).strip()
        if not txt:
            continue
        conf = float(line.get("confidence", 0.0))
        parts = re.split(r"[\s|｜/•·│]+", txt)
        for part in parts:
            tok = part.strip(".,:;\"'`()[]{}<>")
            if not tok:
                continue
            has_word_char = bool(re.search(r"[0-9A-Za-z가-힣ぁ-んァ-ン一-龥]", tok))
            if not has_word_char:
                continue
            prev = tokens.get(tok)
            if prev is None or conf > prev["confidence"]:
                tokens[tok] = {
                    "text": tok,
                    "confidence": round(conf, 4),
                    "is_alpha_word": bool(re.search(r"[A-Za-z가-힣ぁ-んァ-ン一-龥]", tok)) and len(tok) >= 2,
                }
    ordered = list(tokens.values())
    ordered.sort(key=lambda item: (1 if item["is_alpha_word"] else 0, item["confidence"], len(item["text"])), reverse=True)
    return [{"text": item["text"], "confidence": item["confidence"]} for item in ordered]


def _suggest_ocr_expected_text(lines: list[dict], min_confidence: float = 0.90) -> str:
    """여러 박스가 함께 잡혔을 때 노이즈/낮은 신뢰도 토큰 대신 깔끔한 대표 단어를 우선 제안한다."""
    if not lines:
        return ""
    texts = [str(l.get("text", "")).strip() for l in lines if str(l.get("text", "")).strip()]
    if not texts:
        return ""
    if len(texts) == 1:
        return texts[0]
    tokens = _extract_ocr_word_tokens(lines)
    strong_words = [
        t for t in tokens
        if t["confidence"] >= min_confidence
        and len(t["text"]) >= 2
        and bool(re.search(r"[A-Za-z가-힣ぁ-んァ-ン一-龥]", t["text"]))
    ]
    has_weak_or_clutter = (
        any(float(l.get("confidence", 0.0)) < min_confidence for l in lines)
        or any(not bool(re.search(r"[A-Za-z가-힣ぁ-んァ-ン一-龥]{2,}", str(l.get("text", "")))) for l in lines)
    )
    if len(strong_words) == 1 and has_weak_or_clutter:
        return strong_words[0]["text"]
    hc_texts = [str(l.get("text", "")).strip() for l in lines if str(l.get("text", "")).strip() and float(l.get("confidence", 0.0)) >= min_confidence]
    if hc_texts and len(hc_texts) < len(texts):
        return " ".join(hc_texts)
    return " ".join(texts)


def _resolve_ocr_bbox(
    bbox: tuple[int, int, int, int] | list[int] | None = None,
    norm_bbox: tuple[float, float, float, float] | list[float] | None = None,
    resolution: tuple[int, int] | list[int] | None = None,
) -> list[int] | None:
    if norm_bbox and len(norm_bbox) == 4 and _remote_w > 0 and _remote_h > 0:
        if (
            bbox
            and len(bbox) == 4
            and resolution
            and len(resolution) == 2
            and int(resolution[0]) == int(_remote_w)
            and int(resolution[1]) == int(_remote_h)
        ):
            return [int(v) for v in bbox]
        nx, ny, nw, nh = [float(v) for v in norm_bbox]
        x0 = min(max(int(round(nx * max(0, _remote_w - 1))), 0), max(0, _remote_w - 1))
        y0 = min(max(int(round(ny * max(0, _remote_h - 1))), 0), max(0, _remote_h - 1))
        rw = min(max(int(round(nw * _remote_w)), 1), max(1, _remote_w - x0))
        rh = min(max(int(round(nh * _remote_h)), 1), max(1, _remote_h - y0))
        return [x0, y0, rw, rh]
    if bbox and len(bbox) == 4:
        return [int(v) for v in bbox]
    return None


def _evaluate_ocr_match(
    expected: str,
    lines: list[dict],
    min_confidence: float = 0.90,
) -> dict:
    exp = str(expected or "")
    if not exp:
        raise ValueError("Expected OCR text must not be empty.")
    min_conf = min(max(float(min_confidence), 0.0), 1.0)
    norm_exp = _norm_ocr_text(exp)
    exp_stripped = exp.strip()
    is_single_word = bool(exp_stripped) and not any(ch.isspace() for ch in exp_stripped)

    best_pass_conf = -1.0
    best_pass_text = ""
    best_below_conf = -1.0
    best_below_text = ""

    hc_texts: list[str] = []
    hc_confs: list[float] = []
    all_texts: list[str] = []
    all_confs: list[float] = []

    for line in lines:
        txt = str(line.get("text", ""))
        if not txt.strip():
            continue
        conf = float(line.get("confidence", 0.0))
        all_texts.append(txt)
        all_confs.append(conf)
        if conf >= min_conf:
            hc_texts.append(txt)
            hc_confs.append(conf)
        matched = (exp in txt) or (bool(norm_exp) and norm_exp in _norm_ocr_text(txt))
        if not matched and is_single_word:
            matched = exp_stripped in _compact_ocr_text(txt)
        if matched:
            if conf >= min_conf and conf > best_pass_conf:
                best_pass_conf = conf
                best_pass_text = txt
            elif conf < min_conf and conf > best_below_conf:
                best_below_conf = conf
                best_below_text = txt

    if best_pass_conf >= 0.0:
        return {
            "passed": True,
            "verdict": "PASS",
            "confidence": round(best_pass_conf, 4),
            "min_confidence": round(min_conf, 4),
            "matched_text": best_pass_text,
            "detected_text": " | ".join(all_texts),
            "reason": f"Matched line with confidence {best_pass_conf:.1%} >= {min_conf:.1%}.",
        }

    hc_joined = " ".join(t for t in hc_texts if t)
    hc_matched = bool(hc_joined) and (
        (exp in hc_joined)
        or (bool(norm_exp) and norm_exp in _norm_ocr_text(hc_joined))
        or (is_single_word and exp_stripped in _compact_ocr_text(hc_joined))
    )
    if hc_matched:
        agg_conf = min(hc_confs) if hc_confs else min_conf
        return {
            "passed": True,
            "verdict": "PASS",
            "confidence": round(agg_conf, 4),
            "min_confidence": round(min_conf, 4),
            "matched_text": hc_joined,
            "detected_text": " | ".join(all_texts),
            "reason": f"Matched combined lines with confidence {agg_conf:.1%} >= {min_conf:.1%}.",
        }

    all_joined = " ".join(t for t in all_texts if t)
    if best_below_conf >= 0.0:
        return {
            "passed": False,
            "verdict": "FAIL",
            "confidence": round(best_below_conf, 4),
            "min_confidence": round(min_conf, 4),
            "matched_text": best_below_text,
            "detected_text": " | ".join(all_texts),
            "reason": f"Text matched below confidence threshold ({best_below_conf:.1%} < {min_conf:.1%}).",
        }

    all_matched = bool(all_joined) and (
        (exp in all_joined)
        or (bool(norm_exp) and norm_exp in _norm_ocr_text(all_joined))
        or (is_single_word and exp_stripped in _compact_ocr_text(all_joined))
    )
    if all_matched:
        exp_parts = [p for p in re.split(r"\s+", norm_exp) if p]
        rel_confs = [
            c for t, c in zip(all_texts, all_confs)
            if any(p in t or p in _compact_ocr_text(t) for p in exp_parts)
        ] if exp_parts else all_confs
        agg_low = min(rel_confs) if rel_confs else (min(all_confs) if all_confs else 0.0)
        return {
            "passed": False,
            "verdict": "FAIL",
            "confidence": round(agg_low, 4),
            "min_confidence": round(min_conf, 4),
            "matched_text": all_joined,
            "detected_text": " | ".join(all_texts),
            "reason": f"Combined text matched below confidence threshold ({agg_low:.1%} < {min_conf:.1%}).",
        }

    return {
        "passed": False,
        "verdict": "FAIL",
        "confidence": 0.0,
        "min_confidence": round(min_conf, 4),
        "matched_text": "",
        "detected_text": " | ".join(all_texts),
        "reason": f"Expected text was not found in OCR region (threshold {min_conf:.1%}).",
    }


def verify_ocr_text(
    expected: str,
    *,
    host: str | None = None,
    port: int | None = None,
    password: str | None = None,
    bbox: tuple[int, int, int, int] | list[int] | None = None,
    norm_bbox: tuple[float, float, float, float] | list[float] | None = None,
    resolution: tuple[int, int] | list[int] | None = None,
    min_confidence: float = 0.90,
    languages=("ko", "en"),
    device: str = "auto",
    retries: int = DEFAULT_OCR_RETRIES,
    retry_interval: float = 0.5,
    region_name: str = "",
    expected_var: str | None = None,
    masked: bool = False,
    image: str | None = None,
) -> dict:
    """지정된 OCR 영역에서 기대 문자열이 min_confidence(기본 0.90) 이상으로 검출되는지 retries(기본 3회) 재시도 후 판정한다."""
    eff_retries = max(0, int(retries))
    max_attempts = 1 + eff_retries
    interval = max(0.0, float(retry_interval))
    eff_bbox = _resolve_ocr_bbox(bbox=bbox, norm_bbox=norm_bbox, resolution=resolution)
    h = str(host or _conn_host or DEFAULT_HOST)
    p = int(port if port is not None else (_conn_port or DEFAULT_PORT))
    pw = str(_conn_password if password is None else password)

    ev: dict | None = None
    attempts = 0
    for attempt in range(1, max_attempts + 1):
        attempts = attempt
        if image:
            lines = recognize(image, min_confidence=0.0, languages=languages, device=device)
        else:
            lines = ocr_read_vnc_region(
                host=h,
                port=p,
                password=pw,
                bbox=eff_bbox,
                languages=languages,
                device=device,
                min_confidence=0.0,
            )
        ev = _evaluate_ocr_match(expected, lines, min_confidence=min_confidence)
        ev["lines"] = lines
        ev["bbox"] = eff_bbox
        ev["device"] = choose_ocr_device(device)
        ev["attempts"] = attempts
        ev["retries"] = eff_retries
        ev["retries_used"] = attempts - 1
        if ev["passed"]:
            ev["cua_handover"] = None
            return ev
        if attempt < max_attempts and interval > 0:
            time.sleep(interval)

    assert ev is not None
    ev["reason"] = f"{ev['reason']} (attempts={attempts}/{max_attempts}, handover to CUA)"
    ev["cua_handover"] = build_cua_handover(
        region_name=region_name,
        expected_text=expected,
        expected_var=expected_var,
        masked=bool(masked or expected_var),
        min_confidence=min_confidence,
        confidence=ev.get("confidence", 0.0),
        attempts=attempts,
        retries=eff_retries,
        detected_text=ev.get("detected_text", ""),
        reason=ev.get("reason", ""),
        bbox=eff_bbox,
        norm_bbox=norm_bbox,
        host=h,
        port=p,
        device=ev.get("device", device),
    )
    return ev


def assert_ocr_text(
    region_name: str,
    expected: str | None = None,
    *,
    expected_var: str | None = None,
    vars: dict[str, str] | None = None,
    regions: dict[str, dict] | None = None,
    min_confidence: float | None = None,
    languages=("ko", "en"),
    device: str = "auto",
    host: str | None = None,
    port: int | None = None,
    password: str | None = None,
    retries: int | None = None,
    retry_interval: float = 0.5,
    timeout: float = 0.0,
    poll_interval: float = 0.4,
    handover_to_cua: bool = True,
    image: str | None = None,
) -> dict:
    """OCR 영역 내 기대 문자열을 min_confidence 이상으로 검증하고 retries 초과 실패 시 CUA로 인계한다."""
    reg = (regions or {}).get(region_name)
    if reg is None and regions is not None:
        raise ValueError(f"OCR region '{region_name}' is undefined.")

    eff_var = expected_var or (str(reg.get("var_name")) if reg and reg.get("var_name") else None)
    if expected_var:
        exp_val = resolve_credential(expected_var, cred_type="ocr_expect", vars=vars)
    elif expected is not None and expected != "":
        exp_val = str(expected)
    elif reg and reg.get("var_name"):
        exp_val = resolve_credential(str(reg["var_name"]), cred_type="ocr_expect", vars=vars)
    elif reg and reg.get("expected_text"):
        exp_val = str(reg["expected_text"])
    else:
        raise ValueError(f"OCR assertion for region '{region_name}' requires expected text or expected_var.")

    eff_min_conf = float(min_confidence if min_confidence is not None else (reg or {}).get("min_confidence", 0.90))
    eff_langs = tuple(languages or (reg or {}).get("languages") or ("ko", "en"))
    eff_dev = str(device or (reg or {}).get("device") or "auto")
    if retries is not None:
        eff_retries = max(0, int(retries))
    elif os.environ.get("RPA_OCR_RETRIES", "").strip():
        eff_retries = max(0, int(os.environ["RPA_OCR_RETRIES"].strip()))
    elif reg and reg.get("retries") is not None:
        eff_retries = max(0, int(reg["retries"]))
    else:
        eff_retries = DEFAULT_OCR_RETRIES

    bbox = reg.get("bbox") if reg else None
    norm_bbox = reg.get("norm_bbox") if reg else None
    reg_res = reg.get("resolution") if reg else None
    eff_masked = bool(eff_var or (reg and reg.get("masked")))

    if float(timeout) <= 0.0:
        last_res = verify_ocr_text(
            exp_val,
            host=host,
            port=port,
            password=password,
            bbox=bbox,
            norm_bbox=norm_bbox,
            resolution=reg_res,
            min_confidence=eff_min_conf,
            languages=eff_langs,
            device=eff_dev,
            retries=eff_retries,
            retry_interval=retry_interval,
            region_name=region_name,
            expected_var=eff_var,
            masked=eff_masked,
            image=image,
        )
        if last_res["passed"]:
            target_label = f"var={eff_var}" if eff_var else "literal"
            print(
                f"[vnc] OCR PASS: region={region_name!r} ({target_label}) "
                f"conf={last_res['confidence']:.3f} >= {eff_min_conf:.2f} "
                f"(attempt {last_res['attempts']}/{1 + eff_retries})"
            )
            return last_res
    else:
        deadline = time.monotonic() + max(0.0, float(timeout))
        min_attempts = 1 + eff_retries
        attempts = 0
        last_res = None
        while True:
            attempts += 1
            last_res = verify_ocr_text(
                exp_val,
                host=host,
                port=port,
                password=password,
                bbox=bbox,
                norm_bbox=norm_bbox,
                resolution=reg_res,
                min_confidence=eff_min_conf,
                languages=eff_langs,
                device=eff_dev,
                retries=0,
                retry_interval=0.0,
                region_name=region_name,
                expected_var=eff_var,
                masked=eff_masked,
                image=image,
            )
            last_res["attempts"] = attempts
            last_res["retries"] = eff_retries
            last_res["retries_used"] = attempts - 1
            if last_res["passed"]:
                last_res["cua_handover"] = None
                target_label = f"var={eff_var}" if eff_var else "literal"
                print(
                    f"[vnc] OCR PASS: region={region_name!r} ({target_label}) "
                    f"conf={last_res['confidence']:.3f} >= {eff_min_conf:.2f} (attempt {attempts})"
                )
                return last_res
            if attempts >= min_attempts and time.monotonic() >= deadline:
                break
            time.sleep(max(0.05, float(poll_interval)))

        assert last_res is not None
        last_res["cua_handover"] = build_cua_handover(
            region_name=region_name,
            expected_text=exp_val,
            expected_var=eff_var,
            masked=eff_masked,
            min_confidence=eff_min_conf,
            confidence=last_res.get("confidence", 0.0),
            attempts=attempts,
            retries=eff_retries,
            detected_text=last_res.get("detected_text", ""),
            reason=last_res.get("reason", ""),
            bbox=last_res.get("bbox") or bbox,
            norm_bbox=norm_bbox,
            host=host,
            port=port,
            device=last_res.get("device", eff_dev),
        )

    assert last_res is not None
    handover = last_res.get("cua_handover")
    if handover_to_cua and handover:
        emit_cua_handover(handover)
    target_label = f"var={eff_var}" if eff_var else f"expected={exp_val!r}"
    raise OcrAssertionError(
        f"OCR FAIL (handover to CUA): region={region_name!r} ({target_label}) "
        f"after {last_res.get('attempts', 1)} attempt(s) — {last_res['reason']} "
        f"(detected={last_res.get('detected_text', '')!r})",
        handover=handover,
        result=last_res,
    )


# ════════════════════════════════════════════════════════════════════
#  ③ 녹화기 / 양방향 RFB 파서 / 프록시
# ════════════════════════════════════════════════════════════════════
DEFAULT_W, DEFAULT_H = 1920, 1080


def _parse_list_field(val, *, split_commas: bool = True) -> list[str]:
    if val is None:
        return []
    raw_items: list[str] = []
    if isinstance(val, (list, tuple)):
        for x in val:
            s = str(x).strip()
            if s:
                raw_items.append(s)
    elif isinstance(val, str):
        text = val.strip()
        if text:
            if "\n" in text:
                parts = re.split(r"[\r\n]+", text)
            elif split_commas:
                parts = re.split(r"[,;\r\n]+", text)
            else:
                parts = re.split(r"[;\r\n]+", text)
            for p in parts:
                s = p.strip()
                if s:
                    raw_items.append(s)
    else:
        s = str(val).strip()
        if s:
            raw_items.append(s)
    out: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def normalize_script_metadata(data: dict | None = None) -> dict:
    d = dict(data or {})
    title = str(d.get("title") or "").strip()
    description = str(d.get("description") or "").strip()
    target_app = str(d.get("target_app") or "").strip()
    tags = _parse_list_field(d.get("tags"), split_commas=True)
    preconditions = _parse_list_field(d.get("preconditions"), split_commas=True)
    raw_src = str(d.get("title_source") or "").strip().lower()
    title_source = "user" if title and raw_src != "auto" else ("auto" if not title else raw_src)
    return {
        "title": title,
        "description": description,
        "target_app": target_app,
        "tags": tags,
        "preconditions": preconditions,
        "title_source": title_source,
    }


class Recorder:
    def __init__(self, base_dir: str, display_scale: float = 1.0, metadata: dict | None = None):
        self.base_dir = base_dir
        stamp = datetime.datetime.now()
        os.makedirs(base_dir, exist_ok=True)
        while True:
            self.outdir = os.path.join(base_dir, stamp.strftime("%Y-%m-%d-%H-%M-%S"))
            try:
                os.mkdir(self.outdir)
            except FileExistsError:
                stamp += datetime.timedelta(seconds=1)
            else:
                break
        self.lock = threading.Lock()
        self.events: list[dict] = []
        self.t0: float | None = None
        self.closed = False
        self.dropped = 0
        self.clamped = 0
        self.oob = 0
        self.normalizer = CoordinateNormalizer(DEFAULT_W, DEFAULT_H, display_scale=display_scale)
        self.screen_w = DEFAULT_W
        self.screen_h = DEFAULT_H
        self.display_scale = display_scale
        self.resolution_detected = False
        self.active_credential: dict | None = None
        self.credentials: list[dict] = []
        self.vkbd_regions: dict[str, dict] = {}
        self.ocr_regions: dict[str, dict] = {}
        self.metadata: dict = normalize_script_metadata(metadata)
        self.fp = open(os.path.join(self.outdir, "events.jsonl"), "x", encoding="utf-8")

    def _rel_t_locked(self) -> float:
        now = time.monotonic()
        if self.t0 is None:
            self.t0 = now
        return round(now - self.t0, 4)

    def set_resolution(self, w: int, h: int) -> None:
        if w > 0 and h > 0:
            with self.lock:
                self.screen_w = w
                self.screen_h = h
                self.normalizer.set_framebuffer(w, h)
                self.resolution_detected = True

    def _sanitize_var_name(self, var_name: str, cred_type: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9_]", "_", (var_name or "").strip())
        cleaned = re.sub(r"_+", "_", cleaned).strip("_")
        if not cleaned:
            cleaned = f"RPA_{cred_type.upper()}"
        if cleaned[0].isdigit():
            cleaned = "VAR_" + cleaned
        return cleaned

    def begin_credential(self, cred_type: str, var_name: str, label: str = "") -> dict:
        ctype = (cred_type or "secret").strip().lower()
        vname = self._sanitize_var_name(var_name, ctype)
        with self.lock:
            if self.closed:
                raise RuntimeError("Recording has already stopped.")
            if self.active_credential is not None:
                self._end_credential_locked()
            t_start = self._rel_t_locked()
            self.active_credential = {
                "cred_type": ctype,
                "var_name": vname,
                "label": (label or "").strip(),
                "t_start": t_start,
                "key_count": 0,
                "vkbd_taps": [],
            }
            return dict(self.active_credential)

    def _end_credential_locked(self) -> dict | None:
        cred = self.active_credential
        if cred is None:
            return None
        self.active_credential = None
        t_end = self._rel_t_locked()
        ev = {
            "t": cred["t_start"],
            "t_end": t_end,
            "type": "credential",
            "cred_type": cred["cred_type"],
            "var_name": cred["var_name"],
            "label": cred["label"],
            "key_count": cred["key_count"],
            "used_vkbd": bool(cred["vkbd_taps"]),
            "vkbd_taps": cred["vkbd_taps"],
        }
        self.events.append(ev)
        try:
            self.fp.write(json.dumps(ev, ensure_ascii=False) + "\n")
            self.fp.flush()
        except Exception:
            self.dropped += 1
        existing = {c["var"]: c for c in self.credentials}
        existing[cred["var_name"]] = {
            "var": cred["var_name"],
            "type": cred["cred_type"],
            "label": cred["label"],
            "env": f"RPA_VAR_{cred['var_name']}",
            "used_vkbd": bool(cred["vkbd_taps"]),
        }
        self.credentials = list(existing.values())
        return ev

    def end_credential(self) -> dict | None:
        with self.lock:
            if self.closed:
                return None
            return self._end_credential_locked()

    def add_vkbd_region(
        self,
        name: str,
        x: int,
        y: int,
        w: int,
        h: int,
        nx: float | None = None,
        ny: float | None = None,
        nw: float | None = None,
        nh: float | None = None,
    ) -> dict:
        rname = re.sub(r"\s+", "_", (name or "").strip()) or f"vkbd_{len(self.vkbd_regions) + 1}"
        with self.lock:
            fb_w, fb_h = self.screen_w, self.screen_h
            x0 = min(max(int(round(x)), 0), max(0, fb_w - 1))
            y0 = min(max(int(round(y)), 0), max(0, fb_h - 1))
            rw = min(max(int(round(w)), 1), max(1, fb_w - x0))
            rh = min(max(int(round(h)), 1), max(1, fb_h - y0))
            w_max = max(1, fb_w - 1)
            h_max = max(1, fb_h - 1)
            reg = {
                "name": rname,
                "bbox": [x0, y0, rw, rh],
                "norm_bbox": [
                    round(nx if nx is not None else x0 / w_max, 6),
                    round(ny if ny is not None else y0 / h_max, 6),
                    round(nw if nw is not None else rw / fb_w, 6),
                    round(nh if nh is not None else rh / fb_h, 6),
                ],
                "resolution": [fb_w, fb_h],
            }
            self.vkbd_regions[rname] = reg
            if not self.closed:
                ev = {"t": self._rel_t_locked(), "type": "vkbd_region", **reg}
                try:
                    self.fp.write(json.dumps(ev, ensure_ascii=False) + "\n")
                    self.fp.flush()
                except Exception:
                    pass
            return dict(reg)

    def remove_vkbd_region(self, name: str) -> bool:
        with self.lock:
            return self.vkbd_regions.pop(name, None) is not None

    def add_ocr_region(
        self,
        name: str,
        x: int,
        y: int,
        w: int,
        h: int,
        *,
        expected_text: str = "",
        var_name: str = "",
        mask_secret: bool = False,
        min_confidence: float = 0.90,
        retries: int = DEFAULT_OCR_RETRIES,
        languages: tuple[str, ...] | list[str] = ("ko", "en"),
        device: str = "auto",
        nx: float | None = None,
        ny: float | None = None,
        nw: float | None = None,
        nh: float | None = None,
        record_step: bool = True,
    ) -> dict:
        rname = re.sub(r"\s+", "_", (name or "").strip()) or f"ocr_{len(self.ocr_regions) + 1}"
        min_conf = min(max(float(min_confidence), 0.0), 1.0)
        eff_retries = max(0, int(retries))
        langs = [str(s).strip() for s in (languages or ("ko", "en")) if str(s).strip()] or ["ko", "en"]
        dev = str(device or "auto").strip() or "auto"
        with self.lock:
            fb_w, fb_h = self.screen_w, self.screen_h
            x0 = min(max(int(round(x)), 0), max(0, fb_w - 1))
            y0 = min(max(int(round(y)), 0), max(0, fb_h - 1))
            rw = min(max(int(round(w)), 1), max(1, fb_w - x0))
            rh = min(max(int(round(h)), 1), max(1, fb_h - y0))
            w_max = max(1, fb_w - 1)
            h_max = max(1, fb_h - 1)
            use_masked = bool(mask_secret or (var_name and not expected_text))
            reg: dict = {
                "name": rname,
                "bbox": [x0, y0, rw, rh],
                "norm_bbox": [
                    round(nx if nx is not None else x0 / w_max, 6),
                    round(ny if ny is not None else y0 / h_max, 6),
                    round(nw if nw is not None else rw / fb_w, 6),
                    round(nh if nh is not None else rh / fb_h, 6),
                ],
                "resolution": [fb_w, fb_h],
                "min_confidence": round(min_conf, 4),
                "retries": eff_retries,
                "languages": langs,
                "device": dev,
                "masked": use_masked,
            }
            if use_masked:
                vname = self._sanitize_var_name(var_name or f"OCR_{rname}", "ocr_expect")
                reg["var_name"] = vname
                existing = {c["var"]: c for c in self.credentials}
                existing[vname] = {
                    "var": vname,
                    "type": "ocr_expect",
                    "label": f"Expected OCR text in '{rname}' (min_conf={min_conf:.2f}, retries={eff_retries})",
                    "env": f"RPA_VAR_{vname}",
                    "used_vkbd": False,
                    "used_ocr": True,
                    "region": rname,
                }
                self.credentials = list(existing.values())
            else:
                reg["var_name"] = ""
                reg["expected_text"] = str(expected_text or "")

            self.ocr_regions[rname] = reg
            if not self.closed:
                t_now = self._rel_t_locked()
                reg_ev = {"t": t_now, "type": "ocr_region", **reg}
                try:
                    self.fp.write(json.dumps(reg_ev, ensure_ascii=False) + "\n")
                    self.fp.flush()
                except Exception:
                    pass
                if record_step and (reg["masked"] or reg.get("expected_text")):
                    step_ev: dict = {
                        "t": t_now,
                        "type": "ocr_assert",
                        "region_name": rname,
                        "min_confidence": round(min_conf, 4),
                        "retries": eff_retries,
                        "languages": langs,
                        "device": dev,
                        "masked": use_masked,
                    }
                    if use_masked:
                        step_ev["var_name"] = reg["var_name"]
                    else:
                        step_ev["expected_text"] = reg["expected_text"]
                    self.events.append(step_ev)
                    try:
                        self.fp.write(json.dumps(step_ev, ensure_ascii=False) + "\n")
                        self.fp.flush()
                    except Exception:
                        self.dropped += 1
            return dict(reg)

    def update_ocr_region(
        self,
        name: str,
        *,
        new_name: str | None = None,
        expected_text: str | None = None,
        var_name: str | None = None,
        mask_secret: bool | None = None,
        min_confidence: float | None = None,
        retries: int | None = None,
        languages: tuple[str, ...] | list[str] | None = None,
        device: str | None = None,
        record_step: bool = True,
    ) -> dict:
        rname = re.sub(r"\s+", "_", (name or "").strip())
        target_name = re.sub(r"\s+", "_", (new_name or "").strip()) or rname
        with self.lock:
            if not rname or rname not in self.ocr_regions:
                raise ValueError(f"OCR region '{name}' does not exist yet. Drag an OCR region first.")
            cur = dict(self.ocr_regions[rname])
            if target_name != rname:
                if target_name in self.ocr_regions:
                    raise ValueError(f"OCR region '{target_name}' already exists.")
                self.ocr_regions.pop(rname)
                cur["name"] = target_name
            old_var = cur.get("var_name", "")
            use_masked = bool(cur.get("masked")) if mask_secret is None else bool(mask_secret)
            eff_min_conf = float(cur.get("min_confidence", 0.90) if min_confidence is None else min_confidence)
            eff_min_conf = round(min(max(eff_min_conf, 0.0), 1.0), 4)
            eff_retries = max(0, int(cur.get("retries", DEFAULT_OCR_RETRIES) if retries is None else retries))
            eff_langs = (
                [str(s).strip() for s in languages if str(s).strip()] or ["ko", "en"]
                if languages is not None
                else list(cur.get("languages") or ["ko", "en"])
            )
            eff_dev = str(device if device is not None else cur.get("device") or "auto").strip() or "auto"

            cur["min_confidence"] = eff_min_conf
            cur["retries"] = eff_retries
            cur["languages"] = eff_langs
            cur["device"] = eff_dev
            cur["masked"] = use_masked

            if use_masked:
                raw_var = old_var if var_name is None else var_name
                vname = self._sanitize_var_name(raw_var or f"OCR_{target_name}", "ocr_expect")
                cur["var_name"] = vname
                cur.pop("expected_text", None)
                existing = {c["var"]: c for c in self.credentials}
                if old_var and old_var != vname and not any(
                    k != target_name and r.get("var_name") == old_var for k, r in self.ocr_regions.items()
                ):
                    if existing.get(old_var, {}).get("used_ocr"):
                        existing.pop(old_var, None)
                existing[vname] = {
                    "var": vname,
                    "type": "ocr_expect",
                    "label": f"Expected OCR text in '{target_name}' (min_conf={eff_min_conf:.2f}, retries={eff_retries})",
                    "env": f"RPA_VAR_{vname}",
                    "used_vkbd": False,
                    "used_ocr": True,
                    "region": target_name,
                }
                self.credentials = list(existing.values())
            else:
                cur["var_name"] = ""
                cur["expected_text"] = str(cur.get("expected_text", "") if expected_text is None else expected_text)
                if old_var and not any(
                    k != target_name and r.get("var_name") == old_var for k, r in self.ocr_regions.items()
                ):
                    self.credentials = [
                        c for c in self.credentials
                        if not (c.get("used_ocr") and c.get("var") == old_var)
                    ]

            self.ocr_regions[target_name] = cur
            if target_name != rname:
                for ev in self.events:
                    if ev.get("type") == "ocr_assert" and ev.get("region_name") == rname:
                        ev["region_name"] = target_name
            if not self.closed:
                t_now = self._rel_t_locked()
                try:
                    self.fp.write(json.dumps({"t": t_now, "type": "ocr_region", **cur}, ensure_ascii=False) + "\n")
                    self.fp.flush()
                except Exception:
                    pass
                if record_step and (cur["masked"] or cur.get("expected_text")):
                    matched_ev = None
                    for ev in reversed(self.events):
                        if ev.get("type") == "ocr_assert" and ev.get("region_name") == target_name:
                            matched_ev = ev
                            break
                    if matched_ev is not None:
                        matched_ev["min_confidence"] = eff_min_conf
                        matched_ev["retries"] = eff_retries
                        matched_ev["languages"] = eff_langs
                        matched_ev["device"] = eff_dev
                        matched_ev["masked"] = use_masked
                        if use_masked:
                            matched_ev["var_name"] = cur["var_name"]
                            matched_ev.pop("expected_text", None)
                        else:
                            matched_ev["expected_text"] = cur["expected_text"]
                            matched_ev.pop("var_name", None)
                    else:
                        step_ev: dict = {
                            "t": t_now,
                            "type": "ocr_assert",
                            "region_name": target_name,
                            "min_confidence": eff_min_conf,
                            "retries": eff_retries,
                            "languages": eff_langs,
                            "device": eff_dev,
                            "masked": use_masked,
                        }
                        if use_masked:
                            step_ev["var_name"] = cur["var_name"]
                        else:
                            step_ev["expected_text"] = cur["expected_text"]
                        self.events.append(step_ev)
                        try:
                            self.fp.write(json.dumps(step_ev, ensure_ascii=False) + "\n")
                            self.fp.flush()
                        except Exception:
                            self.dropped += 1
            return dict(cur)

    def remove_ocr_region(self, name: str) -> bool:
        with self.lock:
            removed = self.ocr_regions.pop(name, None)
            if removed is None:
                return False
            vname = removed.get("var_name")
            if vname:
                still_used = any(r.get("var_name") == vname for r in self.ocr_regions.values())
                if not still_used:
                    self.credentials = [
                        c for c in self.credentials
                        if not (c.get("used_ocr") and c.get("var") == vname)
                    ]
            self.events = [
                ev for ev in self.events
                if not (ev.get("type") == "ocr_assert" and ev.get("region_name") == name)
            ]
            return True

    def _find_vkbd_locked(self, x: int, y: int) -> dict | None:
        for reg in self.vkbd_regions.values():
            bx, by, bw, bh = reg["bbox"]
            if bx <= x < bx + bw and by <= y < by + bh:
                rx = round((x - bx) / max(1, bw - 1), 4)
                ry = round((y - by) / max(1, bh - 1), 4)
                return {"name": reg["name"], "rx": rx, "ry": ry}
        return None

    def set_metadata(self, data: dict | None = None, **kwargs) -> dict:
        merged = dict(data or {})
        merged.update(kwargs)
        norm = normalize_script_metadata(merged)
        with self.lock:
            self.metadata = norm
            return dict(self.metadata)

    def get_state_snapshot(self) -> dict:
        with self.lock:
            return {
                "closed": self.closed,
                "resolution": [self.screen_w, self.screen_h],
                "resolution_detected": self.resolution_detected,
                "display_scale": self.display_scale,
                "events_count": len(self.events),
                "active_credential": dict(self.active_credential) if self.active_credential else None,
                "credentials": list(self.credentials),
                "vkbd_regions": list(self.vkbd_regions.values()),
                "ocr_regions": list(self.ocr_regions.values()),
                "metadata": dict(self.metadata),
            }

    def record(self, kind: str, **fields) -> None:
        with self.lock:
            if self.closed:
                return
            t_rel = self._rel_t_locked()
            ev = {"t": t_rel, "type": kind, **fields}
            self.events.append(ev)
            try:
                self.fp.write(json.dumps(ev, ensure_ascii=False) + "\n")
                self.fp.flush()
            except Exception:
                self.dropped += 1

    def record_key(self, down: int, keysym: int, keycode: int | None = None) -> None:
        """키 입력 기록. 크레덴셜 입력 모드 활성 중에는 평문 keysym/keycode 를 마스킹한다."""
        with self.lock:
            if self.closed:
                return
            if self.active_credential is not None:
                # 평문 비밀값을 events.jsonl / 생성 스크립트에 절대 기록하지 않음
                self._rel_t_locked()
                if down and keysym not in ALL_MOD_KEYS:
                    self.active_credential["key_count"] += 1
                return
        fields: dict = {"down": down, "keysym": keysym}
        if keycode is not None:
            fields["keycode"] = keycode
        self.record("key", **fields)

    def record_pointer(self, mask: int, x: int, y: int) -> None:
        with self.lock:
            pt = self.normalizer.normalize_raw(x, y)
            if pt.clamped:
                self.oob += 1
                self.clamped += 1
            vkbd = self._find_vkbd_locked(pt.x, pt.y)
            fields: dict = {"mask": mask, "x": pt.x, "y": pt.y, "nx": pt.nx, "ny": pt.ny}
            if vkbd:
                fields["vkbd"] = vkbd["name"]
                fields["vkbd_rx"] = vkbd["rx"]
                fields["vkbd_ry"] = vkbd["ry"]
                if self.active_credential is not None and (mask & 0b111):
                    self.active_credential["vkbd_taps"].append({
                        "vkbd": vkbd["name"],
                        "rx": vkbd["rx"],
                        "ry": vkbd["ry"],
                        "x": pt.x,
                        "y": pt.y,
                    })
        self.record("pointer", **fields)

    def _release_stuck(self) -> bool:
        last = None
        for ev in reversed(self.events):
            if ev["type"] == "pointer":
                last = ev
                break
        if not last or not (last["mask"] & 0b111):
            return False
        self.events.append({
            "t": self.events[-1]["t"],
            "type": "pointer",
            "mask": 0,
            "x": last["x"],
            "y": last["y"],
            "nx": last.get("nx"),
            "ny": last.get("ny"),
        })
        return True

    def build_cua_manifest(self, name: str) -> dict:
        steps = []
        for ev in self.events:
            if ev["type"] == "credential":
                steps.append({
                    "t": ev["t"],
                    "action": "credential_input",
                    "cred_type": ev["cred_type"],
                    "var": ev["var_name"],
                    "used_vkbd": ev.get("used_vkbd", False),
                })
            elif ev["type"] == "virtual_keyboard_pause":
                steps.append({"t": ev["t"], "action": "virtual_keyboard_pause",
                              "region": ev["region_name"], "var": ev.get("var_name", "")})
            elif ev["type"] == "ocr_assert":
                item = {
                    "t": ev["t"],
                    "action": "ocr_assert",
                    "region": ev["region_name"],
                    "min_confidence": ev.get("min_confidence", 0.90),
                    "retries": ev.get("retries", DEFAULT_OCR_RETRIES),
                    "masked": bool(ev.get("masked")),
                    "on_fail": "handover_to_cua",
                }
                if ev.get("var_name"):
                    item["var"] = ev["var_name"]
                steps.append(item)
            elif ev["type"] == "pointer" and (ev["mask"] & 0b111):
                item: dict = {
                    "t": ev["t"],
                    "action": "pointer_down",
                    "x": ev["x"],
                    "y": ev["y"],
                    "nx": ev.get("nx"),
                    "ny": ev.get("ny"),
                }
                if ev.get("vkbd"):
                    item["vkbd"] = ev["vkbd"]
                    item["vkbd_rel"] = [ev.get("vkbd_rx"), ev.get("vkbd_ry")]
                steps.append(item)
        meta_info = normalize_script_metadata(self.metadata)
        return {
            "schema": "rpa.cua_replacement.v1",
            "script": f"{name}.py",
            "entrypoint": f"replay(speed={DEFAULT_REPLAY_SPEED}, vars=dict, ocr_retries=None)",
            "metadata": meta_info,
            "resolution": [self.screen_w, self.screen_h],
            "credentials": list(self.credentials),
            "virtual_keyboards": list(self.vkbd_regions.values()),
            "ocr_regions": list(self.ocr_regions.values()),
            "cua_handover_protocol": {
                "trigger": "ocr_assert_failed_after_retries",
                "default_ocr_retries": DEFAULT_OCR_RETRIES,
                "exit_code": CUA_HANDOVER_EXIT_CODE,
                "stderr_prefix": "[CUA_HANDOVER] ",
                "schema": "rpa.cua_handover.v1",
            },
            "key_actions": steps,
        }

    def finalize(self, extra: dict | None = None):
        with self.lock:
            if self.closed:
                return None
            if self.active_credential is not None:
                self._end_credential_locked()
            self.closed = True
            try:
                self.fp.flush()
                self.fp.close()
            except Exception:
                pass
        if not self.events:
            shutil.rmtree(self.outdir, ignore_errors=True)
            return None
        stuck = self._release_stuck()
        name = os.path.basename(self.outdir)
        meta_info = normalize_script_metadata(self.metadata)
        cua_manifest = self.build_cua_manifest(name)
        write_replay_script(
            self.outdir,
            name,
            self.events,
            stuck,
            self.screen_w,
            self.screen_h,
            credentials=self.credentials,
            vkbd_regions=self.vkbd_regions,
            ocr_regions=self.ocr_regions,
            cua_manifest=cua_manifest,
            metadata=meta_info,
        )
        robot_path = write_robot_script(
            self.outdir,
            name,
            self.screen_w,
            self.screen_h,
            credentials=self.credentials,
            vkbd_regions=self.vkbd_regions,
            ocr_regions=self.ocr_regions,
            metadata=meta_info,
        )
        meta = {
            "name": name,
            "title": meta_info["title"],
            "description": meta_info["description"],
            "target_app": meta_info["target_app"],
            "tags": meta_info["tags"],
            "preconditions": meta_info["preconditions"],
            "title_source": meta_info["title_source"],
            "resolution": f"{self.screen_w}x{self.screen_h}",
            "resolution_detected": self.resolution_detected,
            "scale": f"{int(round(self.display_scale * 100))}%",
            "display_scale": self.display_scale,
            "events": len(self.events),
            "dropped": self.dropped,
            "clamped": self.clamped,
            "oob": self.oob,
            "duration": self.events[-1]["t"],
            "released_stuck_buttons": stuck,
            "credentials": self.credentials,
            "virtual_keyboards": list(self.vkbd_regions.values()),
            "ocr_regions": list(self.ocr_regions.values()),
            "cua_manifest": cua_manifest,
            "robot_script": os.path.basename(robot_path),
        }
        if extra:
            meta.update(extra)
        with open(os.path.join(self.outdir, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        try:
            save_script_index(self.base_dir)
        except Exception:
            pass
        return {"dir": self.outdir, **meta}


class RfbSessionParser:
    """양방향 RFB 세션 파서 (연결당 1개 인스턴스).

    - RFB 3.3 / 3.7 / 3.8 핸드셰이크를 서버/클라이언트 양방향에서 추적
    - ServerInit 에서 실제 화면 해상도 추출
    - QEMU Extended KeyEvent (255, sub=0) 의 2바이트 down 플래그([2:4]) 정확히 파싱
    - Extended Clipboard (음수 S32 길이), XVP(4바이트) 등 stream desync 방지
    """

    _FIXED_SIZE = {
        0: 20,    # SetPixelFormat
        3: 10,    # FramebufferUpdateRequest
        4: 8,     # KeyEvent
        5: 6,     # PointerEvent
        150: 10,  # EnableContinuousUpdates
        250: 4,   # XVP Client Message (RFC/QEMU: 4 bytes)
    }

    def __init__(self, recorder: Recorder):
        self.rec = recorder
        self.cbuf = bytearray()
        self.sbuf = bytearray()
        self.proto: tuple[int, int] | None = None
        self.cstate = "version"
        self.sstate = "version"
        self.sec_type: int | None = None
        self.unsupported = False
        self.resync = 0

    def feed_client(self, data: bytes) -> None:
        if self.unsupported or self.rec.closed:
            return
        self.cbuf.extend(data)
        self._parse_client()

    def feed_server(self, data: bytes) -> None:
        if self.unsupported or self.rec.closed:
            return
        self.sbuf.extend(data)
        self._parse_server()

    def _unsup(self, why: str) -> None:
        self.unsupported = True
        self.cbuf.clear()
        self.sbuf.clear()
        print(f"[parser] {why}")

    def _unknown(self, t: int) -> None:
        head = bytes(self.cbuf[:min(24, len(self.cbuf))])
        print(f"[parser] unknown type {t} (0x{t:02x}) head={head.hex()}")
        self.resync += 1

    def _parse_server(self) -> None:
        while True:
            st = self.sstate
            if st == "version":
                i = self.sbuf.find(b"\n")
                if i < 0:
                    if len(self.sbuf) > 64:
                        self.sbuf.clear()
                    return
                del self.sbuf[:i + 1]
                self.sstate = "wait_proto"
            elif st == "wait_proto":
                # 클라이언트 버전 응답을 받은 뒤 보안 단계 결정
                if self.proto is None:
                    return
                if self.proto >= (3, 7):
                    if len(self.sbuf) < 1:
                        return
                    n = self.sbuf[0]
                    if n == 0:
                        self.sstate = "done"
                        return
                    if len(self.sbuf) < 1 + n:
                        return
                    del self.sbuf[:1 + n]
                    self.sstate = "wait_sec_result"
                else:
                    # RFB 3.3: 서버가 4바이트 security type 전송
                    if len(self.sbuf) < 4:
                        return
                    sec = int.from_bytes(self.sbuf[:4], "big")
                    del self.sbuf[:4]
                    self.sec_type = sec
                    if sec == 1:
                        self.sstate = "serverinit"
                        if self.cstate == "security_33":
                            self.cstate = "clientinit"
                            self._parse_client()
                    elif sec == 2:
                        self.sstate = "auth_chal"
                        if self.cstate == "security_33":
                            self.cstate = "auth"
                            self._parse_client()
                    else:
                        return self._unsup(f"RFB 3.3 security type {sec}")
            elif st == "auth_chal":
                if len(self.sbuf) < 16:
                    return
                del self.sbuf[:16]
                self.sstate = "sec_result"
            elif st == "wait_sec_result":
                if self.sec_type is None:
                    return
                if self.sec_type == 1:
                    if self.proto == (3, 7):
                        self.sstate = "serverinit"
                    else:
                        # RFB 3.8 SecurityResult (4B)
                        if len(self.sbuf) < 4:
                            return
                        res = int.from_bytes(self.sbuf[:4], "big")
                        del self.sbuf[:4]
                        if res != 0:
                            self.sstate = "done"
                            return
                        self.sstate = "serverinit"
                elif self.sec_type == 2:
                    if len(self.sbuf) < 16:
                        return
                    del self.sbuf[:16]
                    self.sstate = "sec_result"
                else:
                    self.sstate = "done"
                    return
            elif st == "sec_result":
                if len(self.sbuf) < 4:
                    return
                res = int.from_bytes(self.sbuf[:4], "big")
                del self.sbuf[:4]
                if res != 0:
                    self.sstate = "done"
                    return
                self.sstate = "serverinit"
            elif st == "serverinit":
                if len(self.sbuf) < 24:
                    return
                w = int.from_bytes(self.sbuf[0:2], "big")
                h = int.from_bytes(self.sbuf[2:4], "big")
                nl = int.from_bytes(self.sbuf[20:24], "big")
                if len(self.sbuf) < 24 + nl:
                    return
                name = bytes(self.sbuf[24:24 + nl]).decode("latin-1", "replace")
                del self.sbuf[:24 + nl]
                self.rec.set_resolution(w, h)
                print(f"[parser] Remote desktop detected: {name!r} ({w}x{h})")
                self.sstate = "done"
                self.sbuf.clear()
                return
            else:
                self.sbuf.clear()
                return

    def _parse_client(self) -> None:
        while True:
            st = self.cstate
            if st == "version":
                i = self.cbuf.find(b"\n")
                if i < 0:
                    if len(self.cbuf) > 64:
                        self.cbuf.clear()
                    return
                line = bytes(self.cbuf[:i]).strip()
                del self.cbuf[:i + 1]
                m = re.match(rb"RFB\s+(\d{3})\.(\d{3})", line)
                if not m:
                    return self._unsup(f"Unrecognized version: {line!r}")
                self.proto = (int(m.group(1)), int(m.group(2)))
                if self.proto >= (3, 7):
                    self.cstate = "security"
                else:
                    self.cstate = "security_33"
                self._parse_server()
            elif st == "security_33":
                # 서버의 4바이트 보안 타입 수신 대기
                if self.sec_type is None:
                    return
                if self.sec_type == 1:
                    self.cstate = "clientinit"
                elif self.sec_type == 2:
                    self.cstate = "auth"
                else:
                    return self._unsup(f"Security type {self.sec_type}")
            elif st == "security":
                if len(self.cbuf) < 1:
                    return
                sel = self.cbuf[0]
                del self.cbuf[:1]
                self.sec_type = sel
                if sel == 1:
                    self.cstate = "clientinit"
                elif sel == 2:
                    self.cstate = "auth"
                else:
                    return self._unsup(f"Unsupported security type {sel} for this proxy")
                self._parse_server()
            elif st == "auth":
                if len(self.cbuf) < 16:
                    return
                del self.cbuf[:16]
                self.cstate = "clientinit"
                self._parse_server()
            elif st == "clientinit":
                if len(self.cbuf) < 1:
                    return
                del self.cbuf[:1]
                self.cstate = "normal"
                print("[parser] Handshake complete. Recording started.")
            else:
                if not self.cbuf:
                    return
                t = self.cbuf[0]

                # ── 고정 길이 ──
                if t in self._FIXED_SIZE:
                    n = self._FIXED_SIZE[t]
                    if len(self.cbuf) < n:
                        return
                    msg = bytes(self.cbuf[:n])
                    del self.cbuf[:n]
                    if t == 4:  # KeyEvent (8B)
                        down = 1 if msg[1] else 0
                        keysym = int.from_bytes(msg[4:8], "big")
                        if keysym != 0:
                            self.rec.record_key(down=down, keysym=keysym)
                    elif t == 5:  # PointerEvent (6B)
                        self.rec.record_pointer(
                            msg[1],
                            int.from_bytes(msg[2:4], "big"),
                            int.from_bytes(msg[4:6], "big"),
                        )
                    continue

                # ── 가변 길이 ──
                if t == 2:  # SetEncodings: 4 + 4n
                    if len(self.cbuf) < 4:
                        return
                    n = int.from_bytes(self.cbuf[2:4], "big")
                    if n > 4096:
                        del self.cbuf[0]
                        self._unknown(t)
                        continue
                    size = 4 + 4 * n
                    if len(self.cbuf) < size:
                        return
                    del self.cbuf[:size]
                elif t == 6:  # ClientCutText (표준 U32 또는 Extended Clipboard 음수 S32)
                    if len(self.cbuf) < 8:
                        return
                    s32 = int.from_bytes(self.cbuf[4:8], "big", signed=True)
                    n = -s32 if s32 < 0 else s32
                    if n > (16 << 20):
                        del self.cbuf[0]
                        self._unknown(t)
                        continue
                    size = 8 + n
                    if len(self.cbuf) < size:
                        return
                    del self.cbuf[:size]
                elif t == 248:  # ClientFence: 9 + payloadLen
                    if len(self.cbuf) < 9:
                        return
                    size = 9 + self.cbuf[8]
                    if len(self.cbuf) < size:
                        return
                    del self.cbuf[:size]
                elif t == 251:  # SetDesktopSize: 8 + 16n
                    if len(self.cbuf) < 8:
                        return
                    new_w = int.from_bytes(self.cbuf[2:4], "big")
                    new_h = int.from_bytes(self.cbuf[4:6], "big")
                    n = self.cbuf[6]
                    size = 8 + 16 * n
                    if len(self.cbuf) < size:
                        return
                    del self.cbuf[:size]
                    self.rec.set_resolution(new_w, new_h)
                elif t == 253:  # gii (Generic Input Interface): 4 + length
                    if len(self.cbuf) < 4:
                        return
                    little_endian = bool(self.cbuf[1] & 0x80)
                    ln = int.from_bytes(self.cbuf[2:4], "little" if little_endian else "big")
                    size = 4 + ln
                    if len(self.cbuf) < size:
                        return
                    del self.cbuf[:size]
                elif t == 255:  # QEMU Client Message
                    if len(self.cbuf) < 2:
                        return
                    sub = self.cbuf[1]
                    if sub == 0:
                        # QEMU Extended KeyEvent (12B):
                        # [0]=255, [1]=0(sub), [2:4]=down(U16), [4:8]=keysym(U32), [8:12]=keycode(U32)
                        if len(self.cbuf) < 12:
                            return
                        msg = bytes(self.cbuf[:12])
                        del self.cbuf[:12]
                        down = 1 if int.from_bytes(msg[2:4], "big") else 0
                        keysym = int.from_bytes(msg[4:8], "big")
                        keycode = int.from_bytes(msg[8:12], "big")
                        if keysym != 0:
                            self.rec.record_key(down=down, keysym=keysym, keycode=keycode)
                    elif sub == 1:
                        # QEMU Audio
                        if len(self.cbuf) < 4:
                            return
                        op = int.from_bytes(self.cbuf[2:4], "big")
                        size = 10 if op == 2 else 4
                        if len(self.cbuf) < size:
                            return
                        del self.cbuf[:size]
                    else:
                        del self.cbuf[:2]
                        self._unknown(t)
                else:
                    del self.cbuf[0]
                    self._unknown(t)


class Proxy:
    def __init__(
        self,
        recorder: Recorder,
        listen_port: int,
        server_host: str,
        server_port: int,
        listen_host: str = "127.0.0.1",
    ):
        self.rec = recorder
        self.listen_host, self.listen_port = listen_host, listen_port
        self.server_host, self.server_port = server_host, server_port
        self.stop = threading.Event()
        self.threads: list[threading.Thread] = []
        self._socks: set[socket.socket] = set()
        self._slock = threading.Lock()
        self.resync = 0
        self.pending_bytes_at_stop = 0
        self.unsupported = False
        self._srv: socket.socket | None = None
        self.bound_port: int = int(listen_port)

    def _track(self, s: socket.socket) -> None:
        with self._slock:
            self._socks.add(s)

    def _untrack(self, s: socket.socket) -> None:
        with self._slock:
            self._socks.discard(s)

    def close_all(self) -> None:
        with self._slock:
            socks = list(self._socks)
            self._socks.clear()
        for s in socks:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                s.close()
            except OSError:
                pass

    def bind(self) -> int:
        if self._srv is not None:
            return self.bound_port
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self.listen_host, self.listen_port))
        srv.listen(5)
        srv.settimeout(0.3)
        self.bound_port = srv.getsockname()[1]
        self._srv = srv
        self._track(srv)
        return self.bound_port

    def serve(self) -> None:
        if self._srv is None:
            self.bind()
        srv = self._srv
        assert srv is not None
        try:
            while not self.stop.is_set():
                try:
                    client, _ = srv.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break
                self._track(client)
                t = threading.Thread(target=self._handle, args=(client,), daemon=True)
                t.start()
                self.threads.append(t)
        finally:
            self._untrack(srv)
            self._srv = None
            try:
                srv.close()
            except OSError:
                pass

    def _handle(self, client: socket.socket) -> None:
        client.settimeout(5.0)
        try:
            server = socket.create_connection((self.server_host, self.server_port), timeout=5.0)
        except OSError:
            self._untrack(client)
            try:
                client.close()
            except OSError:
                pass
            return
        self._track(server)
        for s in (client, server):
            s.settimeout(None)
            try:
                s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass

        parser = RfbSessionParser(self.rec)
        sel = selectors.DefaultSelector()
        sel.register(client, selectors.EVENT_READ, server)
        sel.register(server, selectors.EVENT_READ, client)
        try:
            while not self.stop.is_set():
                for key, _ in sel.select(timeout=0.2):
                    if not isinstance(key.fileobj, socket.socket):
                        continue
                    src: socket.socket = key.fileobj
                    dst = key.data
                    if not isinstance(dst, socket.socket):
                        return
                    try:
                        data = src.recv(65536)
                    except OSError:
                        return
                    if not data:
                        return
                    if src is client:
                        parser.feed_client(data)
                    else:
                        parser.feed_server(data)
                    try:
                        dst.sendall(data)
                    except OSError:
                        return
        finally:
            self.resync += parser.resync
            self.pending_bytes_at_stop = len(parser.cbuf)
            self.unsupported = self.unsupported or parser.unsupported
            sel.close()
            for s in (client, server):
                self._untrack(s)
                try:
                    s.close()
                except OSError:
                    pass


# ════════════════════════════════════════════════════════════════════
#  ④ 재생 스크립트 생성
# ════════════════════════════════════════════════════════════════════
KEYSYM_NAMES = {
    0xFF08: "BackSpace", 0xFF09: "Tab", 0xFF0D: "Return", 0xFF1B: "Escape",
    0xFF50: "Home", 0xFF51: "Left", 0xFF52: "Up", 0xFF53: "Right",
    0xFF54: "Down", 0xFF55: "PageUp", 0xFF56: "PageDown", 0xFF57: "End",
    0xFF63: "Insert", 0xFF8D: "KP_Enter", 0xFFFF: "Delete",
    0xFFBE: "F1", 0xFFBF: "F2", 0xFFC0: "F3", 0xFFC1: "F4",
    0xFFC2: "F5", 0xFFC3: "F6", 0xFFC4: "F7", 0xFFC5: "F8",
    0xFFC6: "F9", 0xFFC7: "F10", 0xFFC8: "F11", 0xFFC9: "F12",
    0xFF31: "Hangul", 0xFF34: "Hangul_Hanja",
    0xFFEB: "Super_L", 0xFFEC: "Super_R",
}
SHIFT_KEYS = {0xFFE1, 0xFFE2}
CTRL_KEYS = {0xFFE3, 0xFFE4}
ALT_KEYS = {0xFFE9, 0xFFEA, 0xFE03}
META_KEYS = {0xFFE7, 0xFFE8, 0xFFEB, 0xFFEC}
ALL_MOD_KEYS = SHIFT_KEYS | CTRL_KEYS | ALT_KEYS | META_KEYS
TAP_MOD_KEYS = {0xFFEB, 0xFFEC}  # 단독 탭 시 실행할 모디파이어 (Windows/Super 키)

SHIFT_MAP = {
    "1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "^",
    "7": "&", "8": "*", "9": "(", "0": ")", "-": "_", "=": "+",
    "[": "{", "]": "}", "\\": "|", ";": ":", "'": '"', ",": "<",
    ".": ">", "/": "?", "`": "~",
}


def _build_replay_lines(events: list[dict]) -> list[str]:
    lines: list[str] = []
    held_order: list[int] = []
    held_set: set[int] = set()
    mod_used: set[int] = set()
    active_pointer_mods: list[int] = []
    prev_t = 0.0
    prev_mask = 0
    last_pos: tuple[int, int] | None = None
    text_buf: list[str] = []
    text_start: float | None = None
    text_last: float | None = None

    def wait_to(t: float) -> None:
        nonlocal prev_t
        # Match the timestamp precision of events.jsonl, including quick clicks.
        d = round(t - prev_t, 4)
        if d > 0:
            lines.append(f"    wait({d!r})")
        if t > prev_t:
            prev_t = t

    def flush_text() -> None:
        nonlocal prev_t, text_start, text_last
        if not text_buf:
            return
        assert text_start is not None and text_last is not None
        wait_to(text_start)
        lines.append(f"    vnc.type_text({''.join(text_buf)!r})")
        prev_t = max(prev_t, text_last)
        text_buf.clear()
        text_start = None
        text_last = None

    def release_pointer_mods() -> None:
        if not active_pointer_mods:
            return
        for m in reversed(active_pointer_mods):
            lines.append(f"    vnc.key_up({hex(m)})")
        active_pointer_mods.clear()

    # 가상키보드 전용 크레덴셜 구간(t..t_end) 매핑 수집
    vkbd_cred_windows: list[tuple[float, float, str, str]] = []
    for ev in events:
        if ev.get("type") == "credential" and ev.get("used_vkbd") and ev.get("key_count", 0) == 0:
            vkbd_cred_windows.append((
                float(ev.get("t", 0.0)),
                float(ev.get("t_end", ev.get("t", 0.0))),
                str(ev.get("var_name", "")),
                str(ev.get("cred_type", "pin")),
            ))

    active_vkbd_block: str | None = None
    handled_vkbd_creds: set[tuple[float, str]] = set()

    def _matching_vkbd_cred(t_val: float) -> tuple[str, str, float] | None:
        for ts, te, vn, ct in vkbd_cred_windows:
            if ts - 1e-4 <= t_val <= te + 1e-4:
                return vn, ct, ts
        return None

    for ev in events:
        t = float(ev["t"])
        if ev["type"] == "key":
            active_vkbd_block = None
            k = int(ev["keysym"])
            down = int(ev.get("down", 1))
            if k in ALL_MOD_KEYS:
                if down:
                    if k not in held_set:
                        held_set.add(k)
                        held_order.append(k)
                else:
                    if k in held_set:
                        held_set.remove(k)
                        held_order.remove(k)
                        if k in TAP_MOD_KEYS and k not in mod_used:
                            flush_text()
                            wait_to(t)
                            name = KEYSYM_NAMES.get(k, "")
                            lines.append(
                                f"    vnc.key_press({hex(k)})" + (f"  # {name}" if name else "")
                            )
                        mod_used.discard(k)
                continue

            if not down:
                continue

            for m in held_order:
                mod_used.add(m)

            non_shift_mods = [m for m in held_order if m not in SHIFT_KEYS]
            shift_held = any(m in SHIFT_KEYS for m in held_order)

            # ISO_Left_Tab (0xFE20) 은 QEMU/VMware/VBox 호환을 위해 Shift + Tab(0xFF09) 으로 정규화
            if k == 0xFE20:
                k = 0xFF09
                if not shift_held:
                    held_order.append(0xFFE1)
                    held_set.add(0xFFE1)
                    shift_held = True

            ch: str | None = None
            if 0x20 <= k <= 0x7E:
                ch = chr(k)
                if shift_held and ch not in _SHIFTED_CHARS:
                    ch = SHIFT_MAP.get(ch, ch.upper())
            elif 0xA0 <= k <= 0xFF:
                ch = chr(k)
            elif k >= 0x01000000:
                try:
                    ch = chr(k & 0x00FFFFFF)
                except ValueError:
                    ch = None

            if ch is not None and not non_shift_mods:
                release_pointer_mods()
                if text_start is None:
                    text_start = t
                text_buf.append(ch)
                text_last = t
                continue

            flush_text()
            release_pointer_mods()
            wait_to(t)
            mods = list(held_order)
            if mods:
                lines.append("    # 수정키 조합")
                for m in mods:
                    lines.append(f"    vnc.key_down({hex(m)})")
                lines.append(f"    vnc.key_press({hex(k)})")
                for m in reversed(mods):
                    lines.append(f"    vnc.key_up({hex(m)})")
            else:
                name = KEYSYM_NAMES.get(k)
                lines.append(f"    vnc.key_press({hex(k)})" + (f"  # {name}" if name else ""))
        elif ev["type"] == "credential":
            flush_text()
            release_pointer_mods()
            wait_to(t)
            ctype = ev.get("cred_type", "secret")
            vname = ev.get("var_name", "RPA_SECRET")
            label = ev.get("label", "")
            note = f" ({label})" if label else ""
            lines.append(f"    # [CREDENTIAL] type={ctype} var={vname}{note}")
            if ev.get("used_vkbd") and ev.get("key_count", 0) == 0:
                lines.append(f"    # 가상키보드 클릭 기반 입력 구간 (필요 시 vars['{vname}'] 와 매핑)")
                if (t, vname) not in handled_vkbd_creds:
                    taps = ev.get("vkbd_taps") or []
                    vk_name = str(taps[0].get("vkbd")) if taps and taps[0].get("vkbd") else "virtual_keyboard"
                    lines.append(
                        f"    vnc.wait_for_virtual_keyboard_input({vk_name!r}, var_name={vname!r}, cred_type={ctype!r}, regions=VIRTUAL_KEYBOARDS, vars=vars)"
                    )
                    handled_vkbd_creds.add((t, vname))
            else:
                lines.append(f"    vnc.type_credential({vname!r}, cred_type={ctype!r}, vars=vars)")
            t_end = float(ev.get("t_end", t))
            if t_end > prev_t:
                prev_t = t_end
        elif ev["type"] == "virtual_keyboard_pause":
            flush_text()
            release_pointer_mods()
            wait_to(t)
            active_vkbd_block = ev["region_name"]
            lines.append(
                f"    vnc.wait_for_virtual_keyboard_input({active_vkbd_block!r}, "
                f"var_name={ev.get('var_name') or None!r}, regions=VIRTUAL_KEYBOARDS, vars=vars)"
            )
        elif ev["type"] == "ocr_assert":
            flush_text()
            release_pointer_mods()
            wait_to(t)
            rname = str(ev.get("region_name") or "ocr_region")
            min_conf = float(ev.get("min_confidence", 0.90))
            r_retries = max(0, int(ev.get("retries", DEFAULT_OCR_RETRIES)))
            langs = tuple(ev.get("languages") or ("ko", "en"))
            dev = str(ev.get("device") or "auto")
            if ev.get("masked") or ev.get("var_name"):
                vname = str(ev.get("var_name") or "OCR_EXPECT")
                lines.append(f"    # [OCR ASSERT] region={rname} var={vname} min_conf={min_conf:.2f} retries={r_retries}")
                lines.append(
                    f"    vnc.assert_ocr_text({rname!r}, expected_var={vname!r}, vars=vars, "
                    f"min_confidence={min_conf!r}, languages={langs!r}, device={dev!r}, "
                    f"retries=(ocr_retries if ocr_retries is not None else {r_retries!r}), regions=OCR_REGIONS)"
                )
            else:
                exp = str(ev.get("expected_text") or "")
                lines.append(f"    # [OCR ASSERT] region={rname} min_conf={min_conf:.2f} retries={r_retries}")
                lines.append(
                    f"    vnc.assert_ocr_text({rname!r}, expected={exp!r}, "
                    f"min_confidence={min_conf!r}, languages={langs!r}, device={dev!r}, "
                    f"retries=(ocr_retries if ocr_retries is not None else {r_retries!r}), regions=OCR_REGIONS)"
                )
        else:
            x, y, m = int(ev["x"]), int(ev["y"]), int(ev["mask"])
            flush_text()
            pressed = m & ~prev_mask
            released = prev_mask & ~m
            vkbd_name = ev.get("vkbd")
            if vkbd_name:
                if pressed & 0b111:
                    lines.append(
                        f"    # [가상키보드: {vkbd_name} rel=({ev.get('vkbd_rx')}, {ev.get('vkbd_ry')})] (수동 입력 대기)"
                    )
                if active_vkbd_block != vkbd_name:
                    wait_to(t)
                    active_vkbd_block = str(vkbd_name)
                    matched = _matching_vkbd_cred(t)
                    if matched:
                        mvn, mct, mts = matched
                        handled_vkbd_creds.add((mts, mvn))
                        lines.append(
                            f"    vnc.wait_for_virtual_keyboard_input({vkbd_name!r}, var_name={mvn!r}, cred_type={mct!r}, regions=VIRTUAL_KEYBOARDS, vars=vars)"
                        )
                    else:
                        lines.append(
                            f"    vnc.wait_for_virtual_keyboard_input({vkbd_name!r}, regions=VIRTUAL_KEYBOARDS, vars=vars)"
                        )
                prev_mask = m
                last_pos = (x, y)
                continue

            active_vkbd_block = None

            if pressed and held_order and not active_pointer_mods:
                wait_to(t)
                for mod in held_order:
                    mod_used.add(mod)
                    lines.append(f"    vnc.key_down({hex(mod)})")
                    active_pointer_mods.append(mod)

            if last_pos != (x, y):
                wait_to(t)
                lines.append(f"    vnc.mouse_move({x}, {y})")
                last_pos = (x, y)

            for bit, btn in ((1, 1), (2, 2), (4, 3)):
                if pressed & bit:
                    wait_to(t)
                    lines.append(f"    vnc.mouse_down({x}, {y}, {btn})")
                if released & bit:
                    wait_to(t)
                    lines.append(f"    vnc.mouse_up({x}, {y}, {btn})")
            if pressed & 8:
                wait_to(t)
                lines.append(f"    vnc.mouse_click({x}, {y}, 4)")
            if pressed & 16:
                wait_to(t)
                lines.append(f"    vnc.mouse_click({x}, {y}, 5)")

            if (m & 0b111) == 0:
                release_pointer_mods()
            prev_mask = m

    flush_text()
    release_pointer_mods()
    return lines


def write_replay_script(
    outdir: str,
    name: str,
    events: list[dict],
    stuck: bool,
    screen_w: int = DEFAULT_W,
    screen_h: int = DEFAULT_H,
    credentials: list[dict] | None = None,
    vkbd_regions: dict[str, dict] | None = None,
    ocr_regions: dict[str, dict] | None = None,
    cua_manifest: dict | None = None,
    metadata: dict | None = None,
) -> str:
    body = _build_replay_lines(events)
    creds_py = pprint.pformat(credentials or [], width=100, sort_dicts=False)
    vkbd_py = pprint.pformat(vkbd_regions or {}, width=100, sort_dicts=False)
    ocr_py = pprint.pformat(ocr_regions or {}, width=100, sort_dicts=False)
    manifest_py = pprint.pformat(cua_manifest or {}, width=100, sort_dicts=False)
    meta_info = normalize_script_metadata(metadata)
    recorder_file = os.path.abspath(__file__)
    recorder_dir = os.path.dirname(recorder_file)
    meta_comments = [
        f"# {label}: " + " ".join(value.splitlines()) + "\n"
        for label, value in (
            ("Title", meta_info["title"]),
            ("Description", meta_info["description"]),
            ("Target App", meta_info["target_app"]),
            ("Tags", ", ".join(meta_info["tags"])),
            ("Preconditions", ", ".join(meta_info["preconditions"])),
        )
        if value
    ]
    meta_block = "".join(meta_comments)
    doc_text = meta_info["description"] or meta_info["title"] or "Replay the recorded pointer and keyboard input on the VNC server."
    head = (
        f"# {name}.py - gui_recorder.py 생성 (이벤트 {len(events)}개)\n"
        f"# 녹화 해상도: {screen_w}x{screen_h} (다른 해상도 재생 시 자동 정규화 매핑)\n"
        f"# AI/CUA 대체 실행 가능: replay(speed={DEFAULT_REPLAY_SPEED}, vars={{...}})\n"
        f"{meta_block}"
        f"{json.dumps(doc_text, ensure_ascii=False)}\n"
        "import argparse\nimport importlib.util\nimport os\nimport sys\nimport time\n\n"
        "_here = os.path.dirname(os.path.abspath(__file__))\n"
        f"for _p in (_here, os.path.dirname(_here), {recorder_dir!r}):\n"
        "    if _p and _p not in sys.path:\n"
        "        sys.path.insert(0, _p)\n\n"
        "try:\n"
        "    import gui_recorder as vnc\n"
        "except ImportError:\n"
        "    try:\n"
        "        import rfb_client as vnc\n"
        "    except ImportError:\n"
        f"        _rec_path = os.environ.get('RPA_RECORDER_FILE', {recorder_file!r})\n"
        "        _spec = importlib.util.spec_from_file_location('gui_recorder', _rec_path)\n"
        "        if _spec is None or _spec.loader is None:\n"
        "            raise\n"
        "        vnc = importlib.util.module_from_spec(_spec)\n"
        "        sys.modules['gui_recorder'] = vnc\n"
        "        _spec.loader.exec_module(vnc)\n\n"
        f"CREDENTIALS_SCHEMA = {creds_py}\n\n"
        f"VIRTUAL_KEYBOARDS = {vkbd_py}\n\n"
        f"OCR_REGIONS = {ocr_py}\n\n"
        f"AI_CUA_MANIFEST = {manifest_py}\n\n\n"
        f"def replay(speed={DEFAULT_REPLAY_SPEED}, vars=None, ocr_retries=None):\n"
        "    def wait(sec):\n"
        "        d = sec / speed\n"
        "        if hasattr(vnc, 'wait_with_pause'):\n"
        "            vnc.wait_with_pause(d)\n"
        "        else:\n"
        "            time.sleep(d)\n"
        "    vars = dict(vars or {})\n"
        f"    if hasattr(vnc, 'set_source_resolution'):\n        vnc.set_source_resolution({screen_w}, {screen_h})\n"
        + ("\n    # 중단 시 눌린 버튼 있음 → release_all 로 해제\n" if stuck else "")
        + "\n"
    )
    tail = (
        "\n\ndef _parse_vars(items):\n"
        "    out = {}\n"
        "    for item in items or []:\n"
        "        if '=' in item:\n"
        "            k, v = item.split('=', 1)\n"
        "            out[k.strip()] = v\n"
        "    return out\n\n\n"
        "def main():\n"
        "    ap = argparse.ArgumentParser()\n"
        '    ap.add_argument("--host", default="127.0.0.1")\n'
        '    ap.add_argument("--port", type=int, default=5900)\n'
        '    ap.add_argument("--password", default=os.environ.get("VNC_PASSWORD", ""))\n'
        f'    ap.add_argument("--speed", type=float, default={DEFAULT_REPLAY_SPEED})\n'
        '    ap.add_argument("--scale", type=float, default=1.0)\n'
        '    ap.add_argument("--ocr-retries", type=int, default=None, help="OCR retry count on failure (default: 3)")\n'
        '    ap.add_argument("--var", action="append", default=[], help="Credential variable in KEY=VALUE format")\n'
        "    a = ap.parse_args()\n"
        "    if hasattr(vnc, 'set_display_scale'):\n        vnc.set_display_scale(a.scale)\n"
        "    vnc.connect_vnc(a.host, a.port, a.password)\n"
        "    try:\n"
        "        replay(a.speed, vars=_parse_vars(a.var), ocr_retries=a.ocr_retries)\n"
        "    except getattr(vnc, 'OcrAssertionError', AssertionError) as exc:\n"
        "        print(str(exc), file=sys.stderr)\n"
        "        sys.exit(getattr(vnc, 'CUA_HANDOVER_EXIT_CODE', 3))\n"
        "    finally:\n"
        "        try:\n            vnc.release_all()\n"
        "        except AttributeError:\n            pass\n"
        "        vnc.disconnect_vnc()\n\n"
        'if __name__ == "__main__":\n    main()\n'
    )
    path = os.path.join(outdir, name + ".py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(body) + tail)
    return path


def write_robot_script(
    outdir: str,
    name: str,
    screen_w: int = DEFAULT_W,
    screen_h: int = DEFAULT_H,
    credentials: list[dict] | None = None,
    vkbd_regions: dict[str, dict] | None = None,
    ocr_regions: dict[str, dict] | None = None,
    metadata: dict | None = None,
) -> str:
    """녹화 폴더에 Python 리플레이 스크립트를 실행하는 Robot Framework(.robot) 파일을 생성한다."""
    recorder_file = os.path.abspath(__file__)
    creds = list(credentials or [])
    vkbds = list((vkbd_regions or {}).values()) if isinstance(vkbd_regions, dict) else list(vkbd_regions or [])
    ocrs = list((ocr_regions or {}).values()) if isinstance(ocr_regions, dict) else list(ocr_regions or [])
    meta_info = normalize_script_metadata(metadata)
    robot_metadata = []
    for key, label in (("title", "Title"), ("description", "Description"), ("target_app", "Target App")):
        value = meta_info[key]
        if value:
            escaped = "".join(
                {"\n": r"\n", "\r": r"\r", "\t": r"\t"}.get(char, "\\" + char if char in "\\ $@&%#" else char)
                for char in value
            )
            robot_metadata.append(f"Metadata         {label}    {escaped}")

    lines: list[str] = [
        "*** Settings ***",
        f"Documentation    Execute {name}.py via the RPA Sandbox recorder.",
        f"...              Resolution: {screen_w}x{screen_h} | Credentials: {len(creds)} | Virtual keyboards: {len(vkbds)} | OCR checks: {len(ocrs)}",
        *robot_metadata,
        "Library          Process",
        "Library          OperatingSystem",
        "Library          Collections",
        "",
        "*** Variables ***",
        f"${{PYTHON}}           {sys.executable or 'python3'}",
        "${VNC_HOST}         127.0.0.1",
        "${VNC_PORT}         5900",
        "${VNC_PASSWORD}     ${EMPTY}",
        f"${{SPEED}}            {DEFAULT_REPLAY_SPEED}",
        "${SCALE}            1.0",
        f"${{OCR_RETRIES}}      {DEFAULT_OCR_RETRIES}",
        f"${{REPLAY_SCRIPT}}    ${{CURDIR}}${{/}}{name}.py",
        f"${{RECORDER_FILE}}    {recorder_file}",
    ]

    seen_vars: list[dict] = []
    seen_names: set[str] = set()
    for c in creds:
        vname = c.get("var", "")
        if vname and vname not in seen_names:
            seen_names.add(vname)
            seen_vars.append(c)
            pad = " " * max(4, 14 - len(vname))
            lines.append(f"${{{vname}}}{pad}${{EMPTY}}")

    lines.extend([
        "",
        "*** Test Cases ***",
        f"Replay {name}",
        f"    [Documentation]    Execute {name}.py against the target VNC server via Robot Framework.",
        "    Run Recorded Python Script",
        "",
        "*** Keywords ***",
        "Run Recorded Python Script",
        f"    [Documentation]    Invoke {name}.py using {os.path.basename(recorder_file)} --exec-replay (with direct fallback).",
        "    ${has_recorder}=    Run Keyword And Return Status    File Should Exist    ${RECORDER_FILE}",
        "    @{cmd}=    Create List    ${PYTHON}",
        "    IF    ${has_recorder}",
        "        Append To List    ${cmd}    ${RECORDER_FILE}    --exec-replay    ${REPLAY_SCRIPT}",
        "    ELSE",
        "        Append To List    ${cmd}    ${REPLAY_SCRIPT}",
        "    END",
        "    Append To List    ${cmd}    --host    ${VNC_HOST}    --port    ${VNC_PORT}    --speed    ${SPEED}    --scale    ${SCALE}    --ocr-retries    ${OCR_RETRIES}",
    ])

    env_pairs = ["env:VNC_PASSWORD=${final_pw}"]
    for c in seen_vars:
        vname = c.get("var", "")
        env_key = c.get("env", f"RPA_VAR_{vname}")
        lines.extend([
            f"    ${{val_{vname}}}=    Set Variable    ${{{vname}}}",
            f"    IF    $val_{vname} == ''",
            f"        ${{val_{vname}}}=    Get Environment Variable    {vname}    default=${{EMPTY}}",
            "    END",
            f"    IF    $val_{vname} == ''",
            f"        ${{val_{vname}}}=    Get Environment Variable    {env_key}    default=${{EMPTY}}",
            "    END",
            f"    IF    $val_{vname} == ''",
            f"        Fail    Missing required credential variable: {vname} (pass -v {vname}:... or env {env_key})",
            "    END",
        ])
        env_pairs.append(f"env:{vname}=${{val_{vname}}}")
        if env_key != vname:
            env_pairs.append(f"env:{env_key}=${{val_{vname}}}")

    lines.extend([
        "    IF    $VNC_PASSWORD != ''",
        "        ${final_pw}=    Set Variable    ${VNC_PASSWORD}",
        "    ELSE",
        "        ${final_pw}=    Get Environment Variable    VNC_PASSWORD    default=${EMPTY}",
        "    END",
        "    ${result}=    Run Process    @{cmd}    cwd=${CURDIR}    " + "    ".join(env_pairs),
        "    Log    ${result.stdout}",
        "    IF    $result.stderr != ''",
        "        Log    ${result.stderr}    level=WARN",
        "    END",
        "    Should Be Equal As Integers    ${result.rc}    0    msg=Python replay failed (rc=${result.rc}): ${result.stderr}",
        "",
    ])

    path = os.path.join(outdir, name + ".robot")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def _extract_script_literals(py_path: str) -> dict:
    """실행 없이 AST 로 CREDENTIALS_SCHEMA / VIRTUAL_KEYBOARDS / OCR_REGIONS / AI_CUA_MANIFEST 및 docstring 을 안전하게 읽는다."""
    out: dict = {}
    try:
        with open(py_path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=py_path)
    except Exception:
        return out
    doc = ast.get_docstring(tree)
    if doc:
        out["_DOCSTRING"] = doc.strip()
    wanted = {"CREDENTIALS_SCHEMA", "VIRTUAL_KEYBOARDS", "OCR_REGIONS", "AI_CUA_MANIFEST"}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            key = node.targets[0].id
            if key in wanted:
                try:
                    out[key] = ast.literal_eval(node.value)
                except Exception:
                    pass
    return out


def _resolve_script_meta_targets(py_path: str) -> tuple[str, str | None]:
    """스크립트에 대응하는 sidecar(<stem>.meta.json) 및 폴더 meta.json 경로를 반환한다."""
    ap = os.path.abspath(py_path)
    parent = os.path.dirname(ap)
    stem, _ = os.path.splitext(os.path.basename(ap))
    sidecar = os.path.splitext(ap)[0] + ".meta.json"
    folder_meta = os.path.join(parent, "meta.json")
    folder_applies = False
    if os.path.isfile(folder_meta):
        try:
            with open(folder_meta, encoding="utf-8") as f:
                fm = json.load(f)
            fm_name = str(fm.get("name") or "").strip()
            if fm_name == stem or os.path.basename(parent) == stem or not fm_name:
                folder_applies = True
        except Exception:
            folder_applies = os.path.basename(parent) == stem
    elif os.path.basename(parent) == stem:
        folder_applies = True
    return sidecar, (folder_meta if folder_applies else None)


def _load_json_safe(path: str) -> dict:
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            obj = json.load(f)
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def inspect_rpa_script(py_path: str, base_dir: str | None = None) -> dict:
    """선택한 .py 파일의 존재/확장자를 검증하고 메타데이터를 반환한다."""
    ap = os.path.abspath((py_path or "").strip())
    if not ap or not ap.lower().endswith(".py") or not os.path.isfile(ap):
        raise ValueError(f"Valid .py file not found: {py_path}")
    parent = os.path.dirname(ap)
    sidecar_path, folder_meta_path = _resolve_script_meta_targets(ap)
    meta: dict = {}
    if folder_meta_path:
        meta.update(_load_json_safe(folder_meta_path))
    meta.update(_load_json_safe(sidecar_path))

    need_ast = not meta or any(k not in meta for k in ("credentials", "virtual_keyboards", "ocr_regions", "resolution"))
    lits = _extract_script_literals(ap) if need_ast else {}
    credentials = meta.get("credentials") if meta.get("credentials") is not None else (lits.get("CREDENTIALS_SCHEMA") or [])
    vkbd_raw = meta.get("virtual_keyboards")
    if vkbd_raw is None:
        vk_lit = lits.get("VIRTUAL_KEYBOARDS")
        vkbd_raw = list(vk_lit.values()) if isinstance(vk_lit, dict) else (vk_lit or [])
    ocr_raw = meta.get("ocr_regions")
    if ocr_raw is None:
        ocr_lit = lits.get("OCR_REGIONS")
        ocr_raw = list(ocr_lit.values()) if isinstance(ocr_lit, dict) else (ocr_lit or [])
    manifest = meta.get("cua_manifest") or lits.get("AI_CUA_MANIFEST") or {}
    manifest_meta = manifest.get("metadata") if isinstance(manifest, dict) and isinstance(manifest.get("metadata"), dict) else {}
    merged_user_meta = {**manifest_meta, **meta}
    user_meta = normalize_script_metadata(merged_user_meta)

    resolution = meta.get("resolution") or ""
    if not resolution and isinstance(manifest.get("resolution"), (list, tuple)) and len(manifest["resolution"]) == 2:
        resolution = f"{manifest['resolution'][0]}x{manifest['resolution'][1]}"
    try:
        mtime = os.path.getmtime(ap)
    except OSError:
        mtime = 0.0
    rel = os.path.relpath(ap, base_dir) if base_dir else ap
    label = rel if (base_dir and not rel.startswith("..")) else os.path.basename(ap)
    stem, _ = os.path.splitext(ap)
    script_id = os.path.splitext(os.path.basename(ap))[0]
    robot_candidate = stem + ".robot"
    return {
        "id": script_id,
        "name": os.path.basename(ap),
        "label": label,
        "path": ap,
        "rel_path": rel,
        "dir": os.path.basename(parent) or ".",
        "mtime": mtime,
        "resolution": resolution,
        "duration": meta.get("duration"),
        "events": meta.get("events"),
        "credentials": credentials,
        "virtual_keyboards": vkbd_raw,
        "ocr_regions": ocr_raw,
        "robot_script": robot_candidate if os.path.isfile(robot_candidate) else "",
        "title": user_meta["title"],
        "description": user_meta["description"],
        "target_app": user_meta["target_app"],
        "tags": user_meta["tags"],
        "preconditions": user_meta["preconditions"],
        "title_source": user_meta["title_source"],
    }


def save_script_metadata(py_path: str, metadata: dict | None, base_dir: str | None = None) -> dict:
    """기존 .py 스크립트의 제목/설명/대상앱/태그/사전조건 메타데이터를 저장하고 script_index.json 을 갱신한다."""
    info = inspect_rpa_script(py_path, base_dir=base_dir)
    ap = info["path"]
    norm = normalize_script_metadata(metadata)
    sidecar_path, folder_meta_path = _resolve_script_meta_targets(ap)
    target_meta_path = folder_meta_path if folder_meta_path else sidecar_path

    existing = _load_json_safe(target_meta_path)
    if not folder_meta_path and not existing.get("name"):
        existing["name"] = info["id"]
    existing.update({
        "title": norm["title"],
        "description": norm["description"],
        "target_app": norm["target_app"],
        "tags": norm["tags"],
        "preconditions": norm["preconditions"],
        "title_source": norm["title_source"],
    })
    if isinstance(existing.get("cua_manifest"), dict):
        existing["cua_manifest"]["metadata"] = dict(norm)
    with open(target_meta_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    updated = inspect_rpa_script(ap, base_dir=base_dir)
    if base_dir and os.path.isdir(base_dir):
        try:
            save_script_index(base_dir)
        except Exception:
            pass
    return updated


def build_script_index(base_dir: str, *, host: str = "127.0.0.1", port: int = 5900) -> dict:
    """rpa.script_index.v1 스키마에 맞춘 전체 RPA 스크립트 인덱스를 생성한다."""
    abs_base = os.path.abspath(base_dir or ".")
    base_name = os.path.basename(abs_base) or abs_base
    workspace_root = os.path.dirname(abs_base)
    rec_abs = os.path.abspath(__file__)
    rec_rel = os.path.relpath(rec_abs, workspace_root).replace("\\", "/")
    recorder_cmd = rec_rel if not rec_rel.startswith("..") else rec_abs

    scripts_raw = discover_rpa_scripts(abs_base)
    entries: list[dict] = []
    for item in scripts_raw:
        ap = item["path"]
        rel_ws = os.path.relpath(ap, workspace_root).replace("\\", "/")
        idx_path = rel_ws if not rel_ws.startswith("..") else ap

        creds = item.get("credentials") or []
        vars_out = []
        var_flags = []
        for c in creds:
            vname = str(c.get("var") or "").strip()
            if not vname:
                continue
            used_vkbd = bool(c.get("used_vkbd", False))
            vars_out.append({
                "var": vname,
                "type": c.get("type", "secret"),
                "env": c.get("env", f"RPA_VAR_{vname}"),
                "used_vkbd": used_vkbd,
            })
            if not used_vkbd:
                var_flags.append(f"--var {vname}=...")

        ocr_out = []
        for r in (item.get("ocr_regions") or []):
            if not isinstance(r, dict):
                continue
            ocr_out.append({
                "region": r.get("name", ""),
                "min_confidence": r.get("min_confidence", 0.9),
                "retries": r.get("retries", DEFAULT_OCR_RETRIES),
                "masked": bool(r.get("masked", False)),
            })

        vkbd_names = []
        for r in (item.get("virtual_keyboards") or []):
            if isinstance(r, dict):
                rn = str(r.get("name") or "").strip()
                if rn:
                    vkbd_names.append(rn)
            elif isinstance(r, str) and r.strip():
                vkbd_names.append(r.strip())

        user_title = str(item.get("title") or "").strip()
        title_source = "user" if user_title else "auto"
        eff_title = user_title if user_title else item["id"]
        robot_base = os.path.basename(item["robot_script"]) if item.get("robot_script") else ""
        flags_str = (" " + " ".join(var_flags)) if var_flags else ""
        exec_cmd = f"python3 {recorder_cmd} --exec-replay {idx_path} --host {host} --port {port}{flags_str}"

        entries.append({
            "id": item["id"],
            "name": item["name"],
            "path": idx_path,
            "title": eff_title,
            "description": item.get("description") or "",
            "target_app": item.get("target_app") or "",
            "tags": list(item.get("tags") or []),
            "preconditions": list(item.get("preconditions") or []),
            "resolution": item.get("resolution") or "",
            "duration": item.get("duration"),
            "events": item.get("events"),
            "vars": vars_out,
            "ocr_checkpoints": ocr_out,
            "virtual_keyboards": vkbd_names,
            "robot_script": robot_base,
            "exec_command": exec_cmd,
            "mtime": item.get("mtime", 0.0),
            "title_source": title_source,
        })

    return {
        "schema": "rpa.script_index.v1",
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "base_dir": base_name,
        "scripts": entries,
    }


def save_script_index(base_dir: str, output_path: str | None = None, *, host: str = "127.0.0.1", port: int = 5900) -> tuple[str, dict]:
    """rpa.script_index.v1 인덱스를 파일(기본 <base_dir>/script_index.json)로 저장한다."""
    abs_base = os.path.abspath(base_dir or ".")
    os.makedirs(abs_base, exist_ok=True)
    out_file = os.path.abspath(output_path) if output_path else os.path.join(abs_base, "script_index.json")
    payload = build_script_index(abs_base, host=host, port=port)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return out_file, payload


def discover_rpa_scripts(base_dir: str) -> list[dict]:
    """base_dir 하위의 녹화/사용자 .py 리플레이 스크립트를 최신순으로 탐색한다."""
    results: list[dict] = []
    seen: set[str] = set()
    if not base_dir or not os.path.isdir(base_dir):
        return results

    def _add(py_path: str) -> None:
        ap = os.path.abspath(py_path)
        if ap in seen or not os.path.isfile(ap):
            return
        if os.path.basename(ap) in ("gui_recorder.py", "test_gui_recorder.py"):
            return
        seen.add(ap)
        try:
            results.append(inspect_rpa_script(ap, base_dir=base_dir))
        except Exception:
            pass

    try:
        entries = sorted(os.listdir(base_dir), reverse=True)
    except OSError:
        entries = []

    for entry in entries:
        full = os.path.join(base_dir, entry)
        if os.path.isdir(full):
            expected = os.path.join(full, f"{entry}.py")
            if os.path.isfile(expected):
                _add(expected)
            try:
                for fname in sorted(os.listdir(full)):
                    if fname.endswith(".py") and not fname.startswith("_"):
                        _add(os.path.join(full, fname))
            except OSError:
                pass
        elif entry.endswith(".py") and not entry.startswith("_"):
            _add(full)

    results.sort(key=lambda item: item["mtime"], reverse=True)
    return results


# ════════════════════════════════════════════════════════════════════
#  ⑤ noVNC 사이드바 툴바 웹 서버 + GUI
# ════════════════════════════════════════════════════════════════════
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5900
PROXY_PORT = 5901
WEB_PORT = 6080
WRAPPER_PORT = 6081
_BASE_URL = f"http://localhost:{WEB_PORT}/vnc.html?autoconnect=true&resize=scale"
NOVNC_URL_RECORD = f"http://localhost:{WRAPPER_PORT}/?mode=record"
NOVNC_URL_REPLAY = f"http://localhost:{WRAPPER_PORT}/?mode=replay"

_RPA_SHELL_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>noVNC RPA Studio — Sidebar Toolbar</title>
<style>
  :root {
    --bg: #0b0f17;
    --panel: #131a26;
    --card: #1a2333;
    --border: #2a364d;
    --text: #e6edf7;
    --muted: #8ea0bd;
    --accent: #3b82f6;
    --danger: #ef4444;
    --warn: #f59e0b;
    --ok: #10b981;
    --cyan: #22d3ee;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%;
    overflow: hidden; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 13px;
  }
  .layout { display: flex; width: 100%; height: 100%; }
  .stage { position: relative; flex: 1; height: 100%; background: #05070b; overflow: hidden; }
  #vncFrame { width: 100%; height: 100%; border: 0; display: block; background: #000; }
  #roiOverlay {
    position: absolute; inset: 0; pointer-events: none; z-index: 20;
  }
  #roiOverlay.selecting {
    pointer-events: auto; cursor: crosshair;
    background: rgba(34, 211, 238, 0.08);
    outline: 2px dashed var(--cyan); outline-offset: -4px;
  }
  .roi-box {
    position: absolute; border: 2px dashed var(--cyan);
    background: rgba(34, 211, 238, 0.14); border-radius: 4px;
    pointer-events: none;
  }
  .roi-box.active {
    border: 3px solid var(--warn);
    background: rgba(245, 158, 11, 0.18);
    box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.35);
  }
  .roi-box.active .roi-tag {
    background: var(--warn); color: #1f1300;
  }
  .roi-tag {
    position: absolute; top: -20px; left: -2px;
    background: var(--cyan); color: #05131a; font-weight: 700;
    font-size: 11px; padding: 1px 6px; border-radius: 3px; white-space: nowrap;
  }
  .roi-box.ocr {
    border: 2px dashed #a855f7;
    background: rgba(168, 85, 247, 0.14);
  }
  .roi-box.ocr .roi-tag {
    background: #a855f7; color: #ffffff;
  }
  .roi-box.ocr.pass {
    border: 2px solid var(--ok);
    background: rgba(16, 185, 129, 0.18);
  }
  .roi-box.ocr.pass .roi-tag {
    background: var(--ok); color: #052e16;
  }
  .roi-box.ocr.fail {
    border: 2px solid var(--danger);
    background: rgba(239, 68, 68, 0.18);
  }
  .roi-box.ocr.fail .roi-tag {
    background: var(--danger); color: #ffffff;
  }
  .roi-draft {
    position: absolute; border: 2px solid #fde047;
    background: rgba(250, 204, 21, 0.18); pointer-events: none;
  }
  .sidebar {
    width: 372px; height: 100%; background: var(--panel);
    border-left: 1px solid var(--border); display: flex; flex-direction: column;
    transition: width 0.15s ease; z-index: 30;
  }
  .sidebar.collapsed { width: 42px; }
  .sidebar.collapsed .sb-body, .sidebar.collapsed .sb-title { display: none; }
  .sb-head {
    display: flex; align-items: center; justify-content: space-between;
    padding: 10px 12px; border-bottom: 1px solid var(--border); background: #0f1520;
  }
  .sb-title { font-weight: 700; font-size: 14px; display: flex; align-items: center; gap: 6px; }
  .btn-icon {
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 4px 8px; cursor: pointer; font-size: 12px;
    white-space: nowrap;
  }
  .btn-icon:hover:not(:disabled) { border-color: var(--accent); }
  .btn-icon:disabled { opacity: 0.45; cursor: not-allowed; }
  .sb-body { flex: 1; overflow-y: auto; padding: 10px; display: flex; flex-direction: column; gap: 10px; }
  .card {
    background: var(--card); border: 1px solid var(--border);
    border-radius: 8px; padding: 10px; display: flex; flex-direction: column; gap: 8px;
  }
  .card.pause-alert {
    border-color: rgba(245, 158, 11, 0.85);
    background: linear-gradient(180deg, rgba(245, 158, 11, 0.16), rgba(26, 35, 51, 0.96));
  }
  .card.handover-alert {
    border-color: rgba(239, 68, 68, 0.85);
    background: linear-gradient(180deg, rgba(239, 68, 68, 0.18), rgba(26, 35, 51, 0.96));
  }
  .card-title { font-weight: 700; font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.5px; }
  .row { display: flex; align-items: center; gap: 6px; }
  .between { justify-content: space-between; }
  .badge {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700;
    background: #1f2937; color: var(--muted);
  }
  .badge.rec { background: rgba(239,68,68,0.18); color: #fca5a5; border: 1px solid rgba(239,68,68,0.45); }
  .badge.play { background: rgba(59,130,246,0.2); color: #93c5fd; border: 1px solid rgba(59,130,246,0.45); }
  .badge.paused { background: rgba(245,158,11,0.22); color: #fde68a; border: 1px solid rgba(245,158,11,0.55); }
  label { font-size: 11px; color: var(--muted); display: block; margin-bottom: 3px; }
  select, input[type="text"], input[type="password"], input[type="number"], textarea {
    width: 100%; background: #0d131d; color: var(--text);
    border: 1px solid var(--border); border-radius: 6px; padding: 6px 8px; font-size: 12px;
    font-family: inherit;
  }
  textarea { resize: vertical; line-height: 1.35; }
  button.primary {
    width: 100%; padding: 8px 10px; border: 0; border-radius: 6px;
    background: var(--accent); color: #fff; font-weight: 700; cursor: pointer; font-size: 12px;
  }
  button.primary.active { background: var(--ok); }
  button.ok {
    width: 100%; padding: 8px 10px; border: 0; border-radius: 6px;
    background: var(--ok); color: #052e16; font-weight: 700; cursor: pointer; font-size: 12px;
  }
  button.danger {
    padding: 8px 12px; border: 1px solid rgba(239,68,68,0.55); border-radius: 6px;
    background: rgba(239,68,68,0.18); color: #fecaca; font-weight: 700; cursor: pointer; font-size: 12px;
    white-space: nowrap;
  }
  button.cyan {
    width: 100%; padding: 7px 10px; border: 1px solid rgba(34,211,238,0.5);
    border-radius: 6px; background: rgba(34,211,238,0.14); color: #67e8f9;
    font-weight: 700; cursor: pointer; font-size: 12px;
  }
  button.cyan.active { background: var(--cyan); color: #05131a; }
  button.purple {
    width: 100%; padding: 7px 10px; border: 1px solid rgba(168,85,247,0.55);
    border-radius: 6px; background: rgba(168,85,247,0.16); color: #e9d5ff;
    font-weight: 700; cursor: pointer; font-size: 12px;
  }
  button.purple.active { background: #a855f7; color: #ffffff; }
  button:disabled { opacity: 0.45; cursor: not-allowed; }
  .list { display: flex; flex-direction: column; gap: 5px; max-height: 150px; overflow-y: auto; }
  .item {
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
    background: #101724; border: 1px solid var(--border); border-radius: 6px;
    padding: 5px 8px; font-size: 11px;
  }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
  .hint { font-size: 11px; color: var(--muted); line-height: 1.4; }
  .guide-steps { margin: 0; padding-left: 20px; color: var(--muted); font-size: 12px; line-height: 1.6; }
  .guide-steps strong { color: var(--text); }
  .status-copy { margin: 0; font-size: 12px; line-height: 1.5; }
  .status-card { border-color: rgba(59, 130, 246, 0.5); }
  .status-card[data-status="succeeded"] { border-color: var(--ok); }
  .status-card[data-status="failed"] { border-color: var(--danger); }
  details.advanced-tools > summary, details.custom-script > summary { cursor: pointer; color: var(--muted); font-size: 12px; padding: 8px 0; }
  .tool-stack { display: flex; flex-direction: column; gap: 10px; }
  #replayVarsBox { max-height: none !important; }
  [hidden] { display: none !important; }
  .banner {
    background: rgba(245, 158, 11, 0.14); border: 1px solid rgba(245, 158, 11, 0.5);
    color: #fde68a; border-radius: 6px; padding: 7px 8px; font-size: 11px; display: none;
  }
  .banner.show { display: block; }
  .verdict {
    border-radius: 6px; padding: 7px 8px; font-size: 11px; display: none;
    border: 1px solid var(--border); background: #101724; color: var(--text);
  }
  .verdict.show { display: block; }
  .verdict.pass {
    background: rgba(16, 185, 129, 0.16); border-color: rgba(16, 185, 129, 0.55); color: #a7f3d0;
  }
  .verdict.fail {
    background: rgba(239, 68, 68, 0.16); border-color: rgba(239, 68, 68, 0.55); color: #fecaca;
  }
  .divider { border-top: 1px solid var(--border); margin: 2px 0; }
  .toast {
    background: rgba(239, 68, 68, 0.14); border: 1px solid rgba(239, 68, 68, 0.45);
    color: #fecaca; border-radius: 6px; padding: 6px 8px; font-size: 11px; display: none;
  }
  .toast.show { display: block; }
  .seg-tabs {
    display: grid; grid-template-columns: 1fr 1fr; gap: 4px;
    background: #0d131d; border: 1px solid var(--border); border-radius: 6px; padding: 3px;
  }
  .seg-btn {
    border: 0; border-radius: 4px; background: transparent; color: var(--muted);
    padding: 5px 6px; font-size: 11px; font-weight: 700; cursor: pointer;
  }
  .seg-btn.active { background: #1e293b; color: var(--text); box-shadow: inset 0 0 0 1px rgba(168, 85, 247, 0.55); }
  .step-label {
    font-size: 10px; font-weight: 700; color: #c4b5fd; letter-spacing: 0.4px; text-transform: uppercase;
  }
  .roi-chip {
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
    background: #0d131d; border: 1px solid var(--border); border-radius: 6px;
    padding: 5px 8px; font-size: 11px; color: var(--muted);
  }
  .ocr-preview {
    display: none; flex-direction: column; align-items: stretch; gap: 6px;
    background: rgba(34, 211, 238, 0.08); border: 1px solid rgba(34, 211, 238, 0.35);
    border-radius: 6px; padding: 6px 8px; font-size: 11px; color: #cffafe;
  }
  .ocr-preview.show { display: flex; }
  .ocr-preview-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .ocr-token-bar { display: none; flex-wrap: wrap; gap: 4px; }
  .ocr-token-bar.show { display: flex; }
  .btn-chip {
    border: 1px solid rgba(34, 211, 238, 0.5); background: rgba(34, 211, 238, 0.16);
    color: #a5f3fc; border-radius: 4px; padding: 3px 7px; font-size: 10px; font-weight: 700;
    cursor: pointer; white-space: nowrap;
  }
  .btn-chip.word-chip {
    border-color: rgba(168, 85, 247, 0.5); background: rgba(168, 85, 247, 0.14); color: #e9d5ff;
  }
  .item.clickable { cursor: pointer; }
  .item.clickable:hover { border-color: rgba(168, 85, 247, 0.65); }
  .item.ocr-item { flex-direction: column; align-items: stretch; gap: 5px; padding: 7px 8px; }
  .item.ocr-item.active { border-color: rgba(168, 85, 247, 0.78); background: #141c2d; }
  .ocr-item-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; font-size: 11px; }
  .ocr-item-target { font-size: 11px; color: #cbd5e1; word-break: break-word; }
  .ocr-item-actions { display: flex; align-items: center; justify-content: flex-end; gap: 4px; }
  details.engine-box { border-top: 1px solid var(--border); padding-top: 6px; }
  details.engine-box summary {
    cursor: pointer; font-size: 11px; font-weight: 700; color: var(--muted);
    list-style: none; display: flex; align-items: center; justify-content: space-between;
  }
  details.engine-box[open] summary { margin-bottom: 6px; }
  .select-banner {
    position: absolute; top: 12px; left: 50%; transform: translateX(-50%);
    background: rgba(8, 14, 24, 0.92); border: 1px solid var(--cyan);
    color: #cffafe; padding: 6px 12px; border-radius: 999px; font-size: 12px;
    font-weight: 600; z-index: 25; display: none; pointer-events: none;
  }
  .select-banner.show { display: block; }
  .vkbd-stage-overlay {
    position: absolute; top: 12px; left: 50%; transform: translateX(-50%);
    z-index: 28; display: none; align-items: center; gap: 10px;
    background: rgba(15, 23, 36, 0.96); border: 2px solid var(--warn);
    border-radius: 10px; padding: 8px 14px; box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    max-width: calc(100% - 24px);
  }
  .vkbd-stage-overlay.show { display: flex; }
  .screen-placeholder {
    position: absolute; inset: 0; z-index: 15;
    display: flex; align-items: center; justify-content: center;
    background: radial-gradient(circle at center, #111927 0%, #06090f 100%);
    padding: 24px;
  }
  .ph-card {
    max-width: 420px; background: var(--card); border: 1px solid var(--border);
    border-radius: 12px; padding: 20px; text-align: center;
    display: flex; flex-direction: column; align-items: center; gap: 10px;
  }
  .ph-title { font-weight: 700; font-size: 15px; color: var(--text); }
  .ph-desc { font-size: 12px; color: var(--muted); line-height: 1.5; }
</style>
</head>
<body>
<div class="layout">
  <div class="stage" id="stage">
    <iframe id="vncFrame" title="noVNC"></iframe>
    <div id="screenPlaceholder" class="screen-placeholder" style="display:none;">
      <div class="ph-card">
        <div class="ph-title">Run a saved workflow</div>
        <div class="ph-desc">Choose a workflow in the sidebar, enter its inputs, then select Run Workflow. You can connect the screen to review the starting page before running. Workflows that need manual input open the screen automatically.</div>
        <button class="primary" id="btnConnectStage" style="width:auto;padding:8px 16px;">📺 Connect Screen</button>
      </div>
    </div>
    <div id="roiOverlay"></div>
    <div id="selectBanner" class="select-banner">Drag across the virtual keyboard area (ESC to cancel)</div>
    <div id="vkbdPauseOverlay" class="vkbd-stage-overlay">
      <div style="display:flex;flex-direction:column;gap:2px;">
        <span style="font-weight:700;color:#fde68a;font-size:12px;" id="stagePauseTitle">⌨ Virtual Keyboard Input Paused</span>
        <span class="hint" id="stagePauseDesc" style="color:#e6edf7;">Click directly in noVNC, then press Resume when finished.</span>
      </div>
      <button class="ok" id="btnStageResume" style="width:auto;padding:7px 14px;">▶ Resume</button>
      <button class="danger" id="btnStageAbort" style="padding:7px 10px;">✖ Abort</button>
    </div>
  </div>
  <aside class="sidebar" id="sidebar">
    <div class="sb-head">
      <div class="sb-title"><span>RPA Sandbox</span></div>
      <button class="btn-icon" id="btnCollapse" title="Collapse / Expand Sidebar">▶</button>
    </div>
    <div class="sb-body">
      <!-- RPA_FILE_EXCHANGE -->
      <div class="card">
        <div class="card-title">Start here</div>
        <div class="hint">VNC target: <strong id="targetLabel">Loading…</strong></div>
        <ol class="guide-steps">
          <li><strong>Review the screen.</strong> Open the expected starting page.</li>
          <li><strong>Choose a workflow.</strong> Check its notes and enter the inputs.</li>
          <li><strong>Run and review.</strong> Watch the result below.</li>
        </ol>
        <details>
          <summary class="hint">Before running a website example</summary>
          <p class="hint">Use a 1920 × 1080 desktop at 100% scaling. Prefer a full-screen browser, with the same window layout as the recording. Close first-run and password popups. If a hidden toolbar moves the page, use a stable maximized window and a recording made for that layout.</p>
        </details>
        <div class="row between">
          <span class="badge" id="recBadge">Idle</span>
          <span class="mono" id="resLabel" style="font-size:11px;color:var(--muted);">1920x1080</span>
        </div>
        <div class="row between">
          <span style="font-size:11px;color:var(--muted);">Events: <b id="evCount" style="color:var(--text);">0</b></span>
          <div class="row">
            <button class="btn-icon" id="btnConnectScreen" title="Connect noVNC screen">📺 Screen</button>
            <button class="btn-icon" id="btnReplayPause" title="Pause running replay" disabled>⏸ Pause</button>
            <button class="btn-icon" id="btnReplayResume" title="Resume paused replay" style="border-color:rgba(16,185,129,0.55);color:#6ee7b7;" disabled>▶ Resume</button>
            <button class="btn-icon" id="btnStopRec" style="border-color:rgba(239,68,68,0.5);color:#fca5a5;">■ Stop Rec</button>
          </div>
        </div>
        <div id="connectionNotice" class="toast" role="alert"></div>
        <div id="toastBanner" class="toast" role="alert"></div>
        <button class="btn-icon" id="btnClearMessage" hidden>Dismiss message</button>
      </div>

      <div class="card status-card" id="replayResultCard" role="status" aria-live="polite">
        <strong id="replayResultTitle">Choose a workflow to begin</strong>
        <p class="status-copy hint" id="replayResultHint">The result will stay here after the run finishes.</p>
      </div>

      <div class="card pause-alert" id="vkbdPauseCard" style="display:none;">
        <div class="card-title" style="color:#fde68a;">⏸ Replay Paused — Interactive Input</div>
        <div class="hint" id="vkbdPausePrompt" style="color:#fef3c7;">Enter input in noVNC, then click Resume Replay.</div>
        <div class="row">
          <button class="ok" id="btnVkbdResume">✅ Done / Resume Replay</button>
          <button class="danger" id="btnVkbdAbort">✖ Abort</button>
        </div>
      </div>

      <div class="card handover-alert" id="cuaHandoverBanner" style="display:none;">
        <div class="card-title" style="color:#fca5a5;">Screen check needs attention</div>
        <div class="hint" id="cuaHandoverMsg" style="color:#fee2e2;"></div>
        <div class="hint">Connect the screen and check for popups, a changed window size, or a different page. Check whether a form was already submitted before running again. An agent can continue from the failed step.</div>
        <details>
        <summary class="hint">Technical details</summary>
        <div class="mono" id="cuaHandoverJson" style="font-size:10px;color:#fecaca;background:#101724;border:1px solid rgba(239,68,68,0.4);border-radius:6px;padding:6px;max-height:90px;overflow:auto;word-break:break-all;"></div>
        </details>
        <button class="btn-icon" id="btnCuaHandoverClear">Dismiss screen check message</button>
      </div>

      <div class="card">
        <div class="card-title">Choose and run a workflow</div>
        <div>
          <label for="scriptSelect">Saved workflow</label>
          <div class="row">
            <select id="scriptSelect"></select>
            <button class="btn-icon" id="btnScriptRefresh" title="Refresh .py list">↻</button>
          </div>
        </div>
        <details class="custom-script">
          <summary>Choose a script by file path</summary>
        <div>
          <label for="scriptPathInput">Script Path (.py)</label>
          <div class="row">
            <input type="text" id="scriptPathInput" class="mono" placeholder="/path/to/script.py" />
            <button class="btn-icon" id="btnScriptApply">Apply</button>
            <button class="btn-icon" id="btnScriptBrowse">Browse...</button>
          </div>
        </div>
        </details>
        <details id="collectionPane" hidden>
          <summary>Collections</summary>
          <label for="collectionSelect">Website or app collection</label>
          <select id="collectionSelect"></select>
          <ul id="collectionMembers"></ul>
          <div class="row">
            <button type="button" id="collectionAdd">Add selected script</button>
            <button type="button" id="collectionRemove">Remove selected script</button>
            <button type="button" id="collectionRefresh">Refresh</button>
          </div>
          <label for="collectionTitle">New collection name</label>
          <div class="row">
            <input id="collectionTitle" maxlength="160" placeholder="Juice Shop">
            <button type="button" id="collectionCreate">Create</button>
          </div>
        </details>
        <div id="scriptMeta" class="hint">No workflow selected</div>
        <div id="scriptPreconditions" class="hint" hidden></div>
        <div class="step-label">Workflow inputs</div>
        <div id="replayInputHint" class="hint">Inputs apply to this run. Passwords are hidden. Values already set in the environment can be left blank.</div>
        <div id="replayVarsBox" class="list" style="max-height:130px;"></div>
        <div class="row">
          <div style="width:92px;">
            <label for="replayOcrRetries">Screen check retries</label>
            <input type="number" id="replayOcrRetries" value="3" min="0" step="1" />
          </div>
          <div style="flex:1;align-self:flex-end;">
            <button class="ok" id="btnRunScript">▶ Run Workflow</button>
          </div>
        </div>
      </div>

      <details class="advanced-tools" id="authoringTools">
        <summary>Recording tools &amp; workflow details</summary>
        <div class="tool-stack">
      <div class="card">
        <div class="row between">
          <div class="card-title">📝 Script Info &amp; Index (rpa.script_index.v1)</div>
          <button class="btn-icon" id="btnToggleIndexPreview" title="Preview rpa.script_index.v1 JSON">JSON</button>
        </div>
        <div id="metaScopeHint" class="hint mono">Editing selected script or active recording metadata</div>
        <div>
          <label for="metaTitle">Title</label>
          <input type="text" id="metaTitle" placeholder="e.g. ERP Login & Monthly Settlement Check" />
        </div>
        <div>
          <label for="metaDescription">Description</label>
          <textarea id="metaDescription" rows="2" placeholder="Step summary, menu flow, and OCR checkpoints..."></textarea>
        </div>
        <div>
          <label for="metaTargetApp">Target App</label>
          <input type="text" id="metaTargetApp" placeholder="e.g. ERP Web (Chrome, Internal Portal)" />
        </div>
        <div>
          <label for="metaTags">Tags (comma-separated)</label>
          <input type="text" id="metaTags" placeholder="e.g. erp, login, settlement" />
        </div>
        <div>
          <label for="metaPreconditions">Preconditions (newline or comma-separated)</label>
          <textarea id="metaPreconditions" rows="2" placeholder="e.g. VNC target 127.0.0.1:5900"></textarea>
        </div>
        <div class="row">
          <button class="primary" id="btnMetaSave" style="flex:1;">💾 Save Metadata</button>
          <button class="btn-icon" id="btnExportIndex" title="Write script_index.json (rpa.script_index.v1)">📋 Export Index</button>
        </div>
        <div id="scriptIndexStatus" class="hint mono"></div>
        <pre id="scriptIndexPreview" class="mono" style="display:none;margin:0;max-height:160px;overflow:auto;background:#0d131d;border:1px solid var(--border);border-radius:6px;padding:6px;font-size:10px;white-space:pre-wrap;word-break:break-all;"></pre>
      </div>

      <div class="card">
        <div class="card-title">🔐 Sensitive Credential (AI / CUA Var)</div>
        <div>
          <label for="credType">Credential / Variable Type</label>
          <select id="credType">
            <option value="id">id — Username / Account ID</option>
            <option value="pw">pw — Password</option>
            <option value="token">token — API / Auth Token</option>
            <option value="otp">otp — One-Time Passcode (OTP)</option>
            <option value="pin">pin — PIN / Passcode</option>
            <option value="email">email — Email Address</option>
            <option value="secret">secret — Other Secret</option>
          </select>
        </div>
        <div>
          <label for="varName">Variable Name (AI Runtime Injection)</label>
          <input type="text" id="varName" value="USER_ID" placeholder="e.g. LOGIN_ID, USER_PW, API_TOKEN" />
        </div>
        <div>
          <label for="credLabel">Step Note (Optional)</label>
          <input type="text" id="credLabel" placeholder="e.g. Enter login password" />
        </div>
        <div id="credBanner" class="banner"></div>
        <button class="primary" id="btnCredToggle">🔐 Start Credential Input</button>
        <div class="hint">Start masked mode, type into VNC, then click End. Plaintext keys are never saved; only the variable binding is recorded.</div>
        <div class="list" id="credList"></div>
      </div>

      <div class="card">
        <div class="card-title">⌨️ Virtual Keyboard Region (ROI)</div>
        <div>
          <label for="vkbdName">Region Name</label>
          <input type="text" id="vkbdName" value="virtual_keyboard" placeholder="e.g. security_keypad" />
        </div>
        <button class="cyan" id="btnVkbdSelect">📐 Drag to Select Region</button>
        <div class="row between">
          <label style="margin:0;display:flex;align-items:center;gap:6px;cursor:pointer;">
            <input type="checkbox" id="chkShowRoi" checked /> Show regions on screen
          </label>
          <span class="mono" id="roiPreview" style="font-size:11px;color:var(--muted);"></span>
        </div>
        <div class="list" id="vkbdList"></div>
      </div>

      <div class="card">
        <div class="row between">
          <div class="card-title">🔎 OCR Region Check</div>
          <span class="hint mono" id="ocrQuickTip" style="font-size:10px;white-space:nowrap;">≥90% → CUA</span>
        </div>

        <div class="step-label">1. Region &amp; Threshold</div>
        <div class="row">
          <div style="flex:1.25;">
            <label for="ocrCheckName">Region Name</label>
            <input type="text" id="ocrCheckName" value="ocr_check" placeholder="e.g. login_status" />
          </div>
          <div style="flex:0.7;">
            <label for="ocrMinConf">Min Conf</label>
            <input type="number" id="ocrMinConf" value="0.90" min="0.10" max="1.00" step="0.01" />
          </div>
          <div style="flex:0.65;">
            <label for="ocrRetries">Retries</label>
            <input type="number" id="ocrRetries" value="3" min="0" max="50" step="1" />
          </div>
        </div>
        <div class="row">
          <button class="purple" id="btnOcrSelect" style="flex:1;">📐 Drag OCR Region</button>
          <button class="btn-icon" id="btnOcrRead" title="Capture region and show detected text (auto-fills if empty)">📖 Read</button>
        </div>
        <div class="roi-chip mono">
          <span id="ocrRoiInfo">ROI: full screen (drag box around text + ~10px margin)</span>
        </div>
        <div id="ocrReadPreview" class="ocr-preview">
          <div class="ocr-preview-top">
            <div class="row" style="min-width:0;flex:1;">
              <img id="ocrReadThumb" alt="Captured OCR crop" style="display:none;max-height:28px;max-width:96px;border-radius:4px;border:1px solid var(--border);background:#fff;flex-shrink:0;" />
              <span id="ocrReadText" class="mono" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;"></span>
            </div>
            <button type="button" class="btn-chip" id="btnUseDetectedText">Use Text</button>
          </div>
          <div id="ocrTokenChips" class="ocr-token-bar"></div>
        </div>

        <div class="step-label">2. Expected Output</div>
        <div class="seg-tabs" role="tablist" aria-label="OCR Expected Mode">
          <button type="button" class="seg-btn active" id="btnOcrModePlain">📝 Plain Text</button>
          <button type="button" class="seg-btn" id="btnOcrModeMask">🔐 Masked Variable</button>
        </div>
        <div style="display:none;" aria-hidden="true">
          <label>
            <input type="checkbox" id="chkOcrMask" /> Mask as variable (like password)
          </label>
        </div>
        <div id="ocrVarNameRow" style="display:none;">
          <label for="ocrVarName">Variable Name (ASCII ID only, NOT expected text)</label>
          <input type="text" id="ocrVarName" value="OCR_CHECK_EXPECT" placeholder="ASCII e.g. EXPECTED_USER" pattern="[A-Za-z0-9_]+" />
        </div>
        <div>
          <label for="ocrExpectedText" id="ocrExpectedLabel">Expected Text (saved in script)</label>
          <input type="text" id="ocrExpectedText" placeholder="Enter expected text shown in region" />
        </div>

        <div class="step-label">3. Verify &amp; Save</div>
        <div class="row">
          <button class="ok" id="btnOcrVerifyNow" style="flex:1;" title="Verify expected text against live VNC region">✓ Test Now</button>
          <button class="btn-icon" id="btnOcrSave" title="Save updated text/threshold to selected region">💾 Save</button>
        </div>
        <div id="ocrVerifyResult" class="verdict mono"></div>
        <div class="list" id="ocrCheckList"></div>

        <details id="ocrEngineDetails" class="engine-box">
          <summary>
            <span>🔤 OCR Engine (NPU → GPU → CPU)</span>
            <span id="ocrEngineSummary" class="mono" style="font-size:10px;color:var(--cyan);">auto</span>
          </summary>
          <div style="display:flex;flex-direction:column;gap:6px;">
            <div id="ocrHostLabel" class="hint mono">Host probe pending...</div>
            <div class="row">
              <div style="flex:1;">
                <label for="ocrDevice">Device</label>
                <select id="ocrDevice">
                  <option value="auto">auto (Apple Vision on macOS)</option>
                  <option value="apple-vision">Apple Vision (macOS)</option>
                  <option value="npu">npu</option>
                  <option value="gpu">gpu</option>
                  <option value="cpu">cpu</option>
                </select>
                <div class="hint">Apple Vision chooses the accelerator automatically on macOS.</div>
              </div>
              <div style="flex:1;">
                <label for="ocrLangs">Languages</label>
                <input type="text" id="ocrLangs" value="ko,en" placeholder="ko,en,ja,zh,es,ar" />
              </div>
            </div>
            <button class="primary" id="btnOcrWarmup">⬇ Download / Warmup OCR Models</button>
            <div id="ocrStatus" class="hint mono"></div>
          </div>
        </details>
      </div>

      <div class="card">
        <div class="card-title">🤖 AI / CUA Deterministic Replacement</div>
        <div class="hint">
          Stopping a recording exports <span class="mono">meta.json</span> (<span class="mono">cua_manifest</span>) and
          <span class="mono">replay(vars=...)</span> so AI agents can invoke deterministic scripts instead of CUA.
        </div>
      </div>
        </div>
      </details>
    </div>
  </aside>
</div>
<script>
(() => {
  let activeNoVncPort = __NOVNC_PORT__;
  const params = new URLSearchParams(location.search);
  const mode = params.get("mode") || "";
  const isReplay = mode === "replay";
  const interactiveMode = params.get("interactive") === "1";
  const host = location.hostname || "127.0.0.1";
  const frame = document.getElementById("vncFrame");
  const screenPlaceholder = document.getElementById("screenPlaceholder");
  const btnConnectStage = document.getElementById("btnConnectStage");
  const btnConnectScreen = document.getElementById("btnConnectScreen");
  let screenConnected = false;
  let currentViewOnly = false;
  let connectedNoVncPort = activeNoVncPort;

  function loadVncFrame(viewOnly = isReplay && !interactiveMode) {
    const endpointParams = activeNoVncPort
      ? `host=${encodeURIComponent(host)}&port=${activeNoVncPort}&`
      : "host=&port=&";
    const targetUrl = `/vnc.html?${endpointParams}path=websockify&autoconnect=true&resize=scale${viewOnly ? "&view_only=true" : ""}`;
    if (screenConnected && currentViewOnly === Boolean(viewOnly) && connectedNoVncPort === activeNoVncPort && frame.src) {
      return;
    }
    screenConnected = true;
    currentViewOnly = Boolean(viewOnly);
    connectedNoVncPort = activeNoVncPort;
    screenPlaceholder.style.display = "none";
    frame.src = targetUrl;
  }

  if (mode === "record" || params.get("connect") === "1") {
    loadVncFrame(isReplay && !interactiveMode);
  } else {
    screenPlaceholder.style.display = "flex";
  }

  const stage = document.getElementById("stage");
  const overlay = document.getElementById("roiOverlay");
  const selectBanner = document.getElementById("selectBanner");
  const vkbdPauseOverlay = document.getElementById("vkbdPauseOverlay");
  const stagePauseTitle = document.getElementById("stagePauseTitle");
  const stagePauseDesc = document.getElementById("stagePauseDesc");
  const btnStageResume = document.getElementById("btnStageResume");
  const btnStageAbort = document.getElementById("btnStageAbort");
  const sidebar = document.getElementById("sidebar");
  const btnCollapse = document.getElementById("btnCollapse");
  const recBadge = document.getElementById("recBadge");
  const resLabel = document.getElementById("resLabel");
  const evCount = document.getElementById("evCount");
  const btnReplayPause = document.getElementById("btnReplayPause");
  const btnReplayResume = document.getElementById("btnReplayResume");
  const btnStopRec = document.getElementById("btnStopRec");
  const toastBanner = document.getElementById("toastBanner");
  const btnClearMessage = document.getElementById("btnClearMessage");
  const connectionNotice = document.getElementById("connectionNotice");
  const replayResultCard = document.getElementById("replayResultCard");
  const replayResultTitle = document.getElementById("replayResultTitle");
  const replayResultHint = document.getElementById("replayResultHint");
  const authoringTools = document.getElementById("authoringTools");
  const scriptPreconditions = document.getElementById("scriptPreconditions");
  let lastRecording = false;
  let failedRefreshes = 0;
  let replayStarting = false;

  const vkbdPauseCard = document.getElementById("vkbdPauseCard");
  const vkbdPausePrompt = document.getElementById("vkbdPausePrompt");
  const btnVkbdResume = document.getElementById("btnVkbdResume");
  const btnVkbdAbort = document.getElementById("btnVkbdAbort");
  const cuaHandoverBanner = document.getElementById("cuaHandoverBanner");
  const cuaHandoverMsg = document.getElementById("cuaHandoverMsg");
  const cuaHandoverJson = document.getElementById("cuaHandoverJson");
  const btnCuaHandoverClear = document.getElementById("btnCuaHandoverClear");

  const scriptSelect = document.getElementById("scriptSelect");
  const scriptPathInput = document.getElementById("scriptPathInput");
  const btnScriptRefresh = document.getElementById("btnScriptRefresh");
  const btnScriptApply = document.getElementById("btnScriptApply");
  const btnScriptBrowse = document.getElementById("btnScriptBrowse");
  if (!activeNoVncPort) btnScriptBrowse.hidden = true;
  const scriptMeta = document.getElementById("scriptMeta");
  const replayVarsBox = document.getElementById("replayVarsBox");
  const replayOcrRetries = document.getElementById("replayOcrRetries");
  const btnRunScript = document.getElementById("btnRunScript");

  const metaScopeHint = document.getElementById("metaScopeHint");
  const metaTitleEl = document.getElementById("metaTitle");
  const metaDescriptionEl = document.getElementById("metaDescription");
  const metaTargetAppEl = document.getElementById("metaTargetApp");
  const metaTagsEl = document.getElementById("metaTags");
  const metaPreconditionsEl = document.getElementById("metaPreconditions");
  const btnMetaSave = document.getElementById("btnMetaSave");
  const btnExportIndex = document.getElementById("btnExportIndex");
  const btnToggleIndexPreview = document.getElementById("btnToggleIndexPreview");
  const scriptIndexStatus = document.getElementById("scriptIndexStatus");
  const scriptIndexPreview = document.getElementById("scriptIndexPreview");

  const credTypeEl = document.getElementById("credType");
  const varNameEl = document.getElementById("varName");
  const credLabelEl = document.getElementById("credLabel");
  const credBanner = document.getElementById("credBanner");
  const btnCredToggle = document.getElementById("btnCredToggle");
  const credList = document.getElementById("credList");

  const vkbdNameEl = document.getElementById("vkbdName");
  const btnVkbdSelect = document.getElementById("btnVkbdSelect");
  const chkShowRoi = document.getElementById("chkShowRoi");
  const roiPreview = document.getElementById("roiPreview");
  const vkbdList = document.getElementById("vkbdList");

  const ocrCheckNameEl = document.getElementById("ocrCheckName");
  const ocrMinConfEl = document.getElementById("ocrMinConf");
  const ocrRetriesEl = document.getElementById("ocrRetries");
  const ocrExpectedLabel = document.getElementById("ocrExpectedLabel");
  const ocrExpectedTextEl = document.getElementById("ocrExpectedText");
  const chkOcrMaskEl = document.getElementById("chkOcrMask");
  const btnOcrModePlain = document.getElementById("btnOcrModePlain");
  const btnOcrModeMask = document.getElementById("btnOcrModeMask");
  const ocrVarNameRow = document.getElementById("ocrVarNameRow");
  const ocrVarNameEl = document.getElementById("ocrVarName");
  const btnOcrSelect = document.getElementById("btnOcrSelect");
  const btnOcrRead = document.getElementById("btnOcrRead");
  const ocrRoiInfo = document.getElementById("ocrRoiInfo");
  const ocrReadPreview = document.getElementById("ocrReadPreview");
  const ocrReadThumb = document.getElementById("ocrReadThumb");
  const ocrReadText = document.getElementById("ocrReadText");
  const btnUseDetectedText = document.getElementById("btnUseDetectedText");
  const btnOcrVerifyNow = document.getElementById("btnOcrVerifyNow");
  const btnOcrSave = document.getElementById("btnOcrSave");
  const ocrVerifyResult = document.getElementById("ocrVerifyResult");
  const ocrCheckList = document.getElementById("ocrCheckList");

  const ocrEngineDetails = document.getElementById("ocrEngineDetails");
  const ocrHostLabel = document.getElementById("ocrHostLabel");
  const ocrEngineSummary = document.getElementById("ocrEngineSummary");
  const ocrDevice = document.getElementById("ocrDevice");
  const ocrLangs = document.getElementById("ocrLangs");
  const btnOcrWarmup = document.getElementById("btnOcrWarmup");
  const ocrStatus = document.getElementById("ocrStatus");

  let state = {
    recording: false,
    replaying: false,
    resolution: [1920, 1080],
    active_credential: null,
    credentials: [],
    vkbd_regions: [],
    ocr_regions: [],
    metadata: { title: "", description: "", target_app: "", tags: [], preconditions: [], title_source: "auto" },
    cua_handover: null,
    vkbd_pause: { paused: false, action: "idle", reason: "", region_name: "", prompt: "" },
    scripts: [],
    selected_script: "",
    selected_script_info: null
  };
  let varTouched = false;
  let ocrVarTouched = false;
  let ocrNameTouched = false;
  let selectKind = null; // "vkbd" | "ocr" | null
  let dragStart = null;
  let draftEl = null;
  let lastOcrVerdicts = {};
  let lastScriptSig = "";
  let lastCredSig = "";
  let lastMetaSyncKey = "";
  let lastMetaPayloadSig = "";
  let metaDirty = false;

  const DEFAULT_VAR_BY_TYPE = {
    id: "USER_ID", pw: "USER_PW", token: "API_TOKEN",
    otp: "OTP_CODE", pin: "PIN_CODE", email: "USER_EMAIL", secret: "SECRET_VAL"
  };

  function showToast(msg) {
    btnClearMessage.hidden = !msg;
    if (!msg) {
      toastBanner.classList.remove("show");
      return;
    }
    toastBanner.textContent = msg;
    toastBanner.classList.add("show");
  }
  btnClearMessage.addEventListener("click", () => showToast(""));

  varNameEl.addEventListener("input", () => { varTouched = true; });
  credTypeEl.addEventListener("change", () => {
    if (!varTouched) {
      varNameEl.value = DEFAULT_VAR_BY_TYPE[credTypeEl.value] || "SECRET_VAL";
    }
  });

  btnCollapse.addEventListener("click", () => {
    sidebar.classList.toggle("collapsed");
    btnCollapse.textContent = sidebar.classList.contains("collapsed") ? "◀" : "▶";
  });

  async function postJson(url, body) {
    try {
      const r = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body || {})
      });
      const data = await r.json();
      if (!r.ok || data.ok === false) {
        showToast(data.error || `Request failed (${r.status}). Check the session and try again.`);
      }
      return data;
    } catch (_) {
      const error = "The local session could not be reached. Keep RPA Sandbox open and check its connection before retrying. If you had started a run, check the screen before submitting it again.";
      showToast(error);
      return { ok: false, error };
    }
  }

  function getCanvasRect() {
    const stageRect = stage.getBoundingClientRect();
    try {
      const fdoc = frame.contentDocument;
      const canvas = fdoc && fdoc.querySelector("canvas");
      if (canvas) {
        const fr = frame.getBoundingClientRect();
        const cr = canvas.getBoundingClientRect();
        if (cr.width > 10 && cr.height > 10) {
          return {
            left: fr.left - stageRect.left + cr.left,
            top: fr.top - stageRect.top + cr.top,
            width: cr.width,
            height: cr.height
          };
        }
      }
    } catch (_) {}
    const [fbW, fbH] = state.resolution || [1920, 1080];
    const ratio = fbW / Math.max(1, fbH);
    const sw = stageRect.width, sh = stageRect.height;
    let w = sw, h = sw / ratio;
    if (h > sh) { h = sh; w = sh * ratio; }
    return { left: (sw - w) / 2, top: (sh - h) / 2, width: w, height: h };
  }

  function getRemoteResolution() {
    try {
      const fdoc = frame.contentDocument;
      const canvas = fdoc && fdoc.querySelector("canvas");
      if (canvas && canvas.width > 10 && canvas.height > 10) {
        return [canvas.width, canvas.height];
      }
    } catch (_) {}
    return state.resolution || [1920, 1080];
  }

  function getCanvasSizeOrNull() {
    try {
      const fdoc = frame.contentDocument;
      const canvas = fdoc && fdoc.querySelector("canvas");
      if (canvas && canvas.width > 10 && canvas.height > 10) {
        return [canvas.width, canvas.height];
      }
    } catch (_) {}
    return null;
  }

  function renderRois() {
    overlay.querySelectorAll(".roi-box").forEach(el => el.remove());
    if (!chkShowRoi.checked) return;
    const crect = getCanvasRect();
    const [fbW, fbH] = getRemoteResolution();
    const paused = state.vkbd_pause && state.vkbd_pause.paused ? state.vkbd_pause : null;
    const regions = [...(state.vkbd_regions || [])];
    if (paused && paused.region && !regions.some(r => r.name === paused.region_name)) {
      regions.push(paused.region);
    }
    for (const reg of regions) {
      const [bx, by, bw, bh] = reg.bbox;
      const isActivePause = Boolean(paused && paused.region_name === reg.name);
      const box = document.createElement("div");
      box.className = "roi-box" + (isActivePause ? " active" : "");
      box.style.left = `${crect.left + (bx / fbW) * crect.width}px`;
      box.style.top = `${crect.top + (by / fbH) * crect.height}px`;
      box.style.width = `${(bw / fbW) * crect.width}px`;
      box.style.height = `${(bh / fbH) * crect.height}px`;
      const tag = document.createElement("div");
      tag.className = "roi-tag";
      tag.textContent = isActivePause ? `⌨ ${reg.name} (INPUT HERE)` : `⌨ ${reg.name}`;
      box.appendChild(tag);
      overlay.appendChild(box);
    }
    for (const oreg of (state.ocr_regions || [])) {
      const [bx, by, bw, bh] = oreg.bbox;
      const verd = lastOcrVerdicts[oreg.name];
      const vcls = verd ? (verd.passed ? " pass" : " fail") : "";
      const box = document.createElement("div");
      box.className = "roi-box ocr" + vcls;
      box.style.left = `${crect.left + (bx / fbW) * crect.width}px`;
      box.style.top = `${crect.top + (by / fbH) * crect.height}px`;
      box.style.width = `${(bw / fbW) * crect.width}px`;
      box.style.height = `${(bh / fbH) * crect.height}px`;
      const tag = document.createElement("div");
      tag.className = "roi-tag";
      const pct = Math.round(Number(oreg.min_confidence ?? 0.9) * 100);
      const statusTxt = verd ? ` · ${verd.verdict}` : "";
      tag.textContent = `🔎 ${oreg.name} (≥${pct}%${statusTxt})`;
      box.appendChild(tag);
      overlay.appendChild(box);
    }
  }

  function syncMetadataInputs() {
    const info = state.selected_script_info;
    const syncKey = state.recording ? "REC" : ("SCR:" + (state.selected_script || ""));
    const srcMeta = state.recording ? (state.metadata || {}) : (info || state.metadata || {});
    const metaObj = {
      title: srcMeta.title || "",
      description: srcMeta.description || "",
      target_app: srcMeta.target_app || "",
      tags: Array.isArray(srcMeta.tags) ? srcMeta.tags : [],
      preconditions: Array.isArray(srcMeta.preconditions) ? srcMeta.preconditions : [],
      title_source: srcMeta.title_source || "auto"
    };
    if (state.recording) {
      metaScopeHint.textContent = "Target: Active recording (saved on Stop / Save)";
    } else if (info) {
      const tagPreview = metaObj.tags.length ? ` · tags=[${metaObj.tags.join(", ")}]` : "";
      metaScopeHint.textContent = `Target: ${info.name} (${metaObj.title_source})${tagPreview}`;
    } else {
      metaScopeHint.textContent = "Target: Select a .py script or record to save metadata";
    }
    const payloadSig = JSON.stringify(metaObj);
    const metaInputs = [metaTitleEl, metaDescriptionEl, metaTargetAppEl, metaTagsEl, metaPreconditionsEl];
    const editingNow = metaInputs.includes(document.activeElement);
    if (syncKey !== lastMetaSyncKey) {
      lastMetaSyncKey = syncKey;
      metaDirty = false;
      lastMetaPayloadSig = "";
    }
    if (!metaDirty && !editingNow && payloadSig !== lastMetaPayloadSig) {
      lastMetaPayloadSig = payloadSig;
      metaTitleEl.value = metaObj.title;
      metaDescriptionEl.value = metaObj.description;
      metaTargetAppEl.value = metaObj.target_app;
      metaTagsEl.value = metaObj.tags.join(", ");
      metaPreconditionsEl.value = metaObj.preconditions.join("\\n");
    }
  }

  function renderScriptSelector() {
    const list = state.scripts || [];
    const sel = state.selected_script || "";
    const sig = JSON.stringify(list.map(s => `${s.path}|${s.title || ""}|${s.title_source || ""}`)) + "::" + sel;
    const scriptsChanged = sig !== lastScriptSig;
    if (scriptsChanged) {
      lastScriptSig = sig;
      scriptSelect.innerHTML = "";
      if (!list.length && !sel) {
        const opt = document.createElement("option");
        opt.value = "";
        opt.textContent = "(No .py scripts found)";
        scriptSelect.appendChild(opt);
      } else {
        let found = false;
        const titleCounts = new Map();
        for (const s of list) titleCounts.set(s.title, (titleCounts.get(s.title) || 0) + 1);
        if (!sel) {
          const placeholder = document.createElement("option");
          placeholder.value = "";
          placeholder.textContent = "Choose a workflow…";
          scriptSelect.appendChild(placeholder);
        }
        for (const s of list) {
          const opt = document.createElement("option");
          opt.value = s.path;
          const duplicate = s.title && titleCounts.get(s.title) > 1 ? ` (${s.name})` : "";
          opt.textContent = s.title ? `${s.title}${duplicate}` : s.label;
          opt.title = s.label;
          if (s.path === sel) { opt.selected = true; found = true; }
          scriptSelect.appendChild(opt);
        }
        if (sel && !found) {
          const opt = document.createElement("option");
          opt.value = sel;
          opt.textContent = sel;
          opt.selected = true;
          scriptSelect.appendChild(opt);
        }
      }
      if (document.activeElement !== scriptPathInput) {
        scriptPathInput.value = sel;
      }
    }

    const info = state.selected_script_info;
    if (info) {
      const description = info.description || info.title || info.name;
      scriptMeta.textContent = `${description}${info.resolution ? " · Recorded at " + info.resolution : ""}`;
    } else if (sel) {
      scriptMeta.textContent = sel;
    } else {
      scriptMeta.textContent = "No workflow selected";
    }
    const rawPreconditions = (info && info.preconditions) || [];
    const preconditions = Array.isArray(rawPreconditions) ? rawPreconditions : [rawPreconditions];
    scriptPreconditions.hidden = !preconditions.length;
    scriptPreconditions.textContent = preconditions.length ? `Before running: ${preconditions.join(" · ")}` : "";

    const reqCreds = (info && info.credentials) || [];
    document.getElementById("replayInputHint").textContent = reqCreds.length
      ? "Inputs apply to this run. Passwords are hidden. Values already set in the environment can be left blank."
      : "This workflow does not declare any inputs.";
    const credSig = sel + "::" + JSON.stringify(reqCreds.map(c => `${c.var}:${Boolean(c.used_vkbd)}:${c.type || ""}`));
    if (credSig !== lastCredSig) {
      lastCredSig = credSig;
      replayVarsBox.innerHTML = "";
      for (const [index, c] of reqCreds.entries()) {
        const row = document.createElement("div");
        row.style.display = "flex";
        row.style.flexDirection = "column";
        row.style.gap = "2px";
        const lbl = document.createElement("label");
        const vkbdNote = c.used_vkbd ? " · optional (manual in noVNC)" : "";
        lbl.textContent = `${c.label || c.var}${vkbdNote}`;
        lbl.htmlFor = `replay-input-${index}`;
        const inp = document.createElement("input");
        inp.id = lbl.htmlFor;
        inp.type = c.type === "pw" || c.type === "pin" || c.type === "secret" || c.type === "token" || c.type === "ocr_expect" ? "password" : "text";
        inp.autocomplete = inp.type === "password" ? "new-password" : "off";
        inp.spellcheck = false;
        inp.dataset.varName = c.var;
        inp.dataset.usedVkbd = c.used_vkbd ? "1" : "0";
        inp.placeholder = c.used_vkbd
          ? "Manual input in noVNC when paused"
          : (c.type === "ocr_expect" ? `Expected OCR text for ${c.var}` : `Value for ${c.var} (or env ${c.env || ""})`);
        row.appendChild(lbl);
        row.appendChild(inp);
        replayVarsBox.appendChild(row);
      }
    }
    btnRunScript.disabled = replayStarting || state.recording || state.replaying || !sel;
    syncMetadataInputs();
    if (scriptsChanged && !collectionsPane.hidden) renderCollection();
  }

  function renderState() {
    document.getElementById("targetLabel").textContent = state.target_vnc || "Not configured — check Welcome or VS Code Setup";
    if (state.recording && !lastRecording) authoringTools.open = true;
    lastRecording = Boolean(state.recording);
    if (state.novnc_port && Number(state.novnc_port) > 0 && Number(state.novnc_port) !== activeNoVncPort) {
      activeNoVncPort = Number(state.novnc_port);
      if (screenConnected) loadVncFrame(currentViewOnly);
    }
    const [fbW, fbH] = getRemoteResolution();
    resLabel.textContent = `${fbW}x${fbH}`;
    resLabel.title = state.target_vnc ? `Target VNC: ${state.target_vnc}` : "Remote VNC resolution";
    evCount.textContent = String(state.events_count || 0);
    const vp = state.vkbd_pause || {};
    const isPaused = Boolean(vp.paused);

    if (state.recording) {
      recBadge.textContent = "● Recording";
      recBadge.className = "badge rec";
    } else if (isPaused) {
      recBadge.textContent = "⏸ Paused";
      recBadge.className = "badge paused";
    } else if (state.replaying) {
      recBadge.textContent = "▶ Replaying";
      recBadge.className = "badge play";
    } else {
      recBadge.textContent = "Idle";
      recBadge.className = "badge";
    }
    const result = state.replay_result;
    replayResultCard.dataset.status = result?.status || "idle";
    let resultTitle;
    let resultHint;
    if (isPaused) {
      resultTitle = "Waiting for your input";
      resultHint = vp.prompt || "Complete the input on the screen, then select Resume.";
    } else if (state.recording) {
      resultTitle = "Recording your workflow";
      resultHint = "Perform the steps on the screen. Use the recording tools below for protected inputs and screen checks, then select Stop Rec to save.";
    } else if (state.replaying || replayStarting) {
      resultTitle = "Workflow is running";
      resultHint = "Avoid changing the target window while the workflow runs. Pause if you need to inspect it.";
    } else if (result) {
      resultTitle = `Last run: ${result.title}`;
      resultHint = result.hint;
    } else {
      resultTitle = state.selected_script ? "Ready to run" : "Choose a workflow to begin";
      resultHint = state.selected_script ? "Review the starting screen and workflow inputs, then select Run Workflow." : "Import a collection in Welcome or choose a recordings folder in VS Code Setup.";
    }
    // Do not announce the same status again on every polling response.
    if (replayResultTitle.textContent !== resultTitle) replayResultTitle.textContent = resultTitle;
    if (replayResultHint.textContent !== resultHint) replayResultHint.textContent = resultHint;

    btnStopRec.disabled = !state.recording;
    btnStopRec.hidden = !state.recording;
    btnCredToggle.disabled = !state.recording;
    btnReplayPause.disabled = !state.replaying || isPaused;
    btnReplayPause.hidden = !state.replaying || isPaused;
    btnReplayResume.disabled = !isPaused;
    btnReplayResume.hidden = !isPaused;
    if (!activeNoVncPort && screenConnected && !isPaused && currentViewOnly !== Boolean(state.replaying)) {
      loadVncFrame(Boolean(state.replaying));
    }

    if (isPaused) {
      vkbdPauseCard.style.display = "flex";
      vkbdPausePrompt.textContent = vp.prompt || "Enter input in noVNC, then click Resume Replay.";
      vkbdPauseOverlay.classList.add("show");
      stagePauseTitle.textContent = vp.reason === "manual"
        ? "⏸ Replay Paused"
        : `⌨ Virtual Keyboard: ${vp.region_name || "keypad"}`;
      stagePauseDesc.textContent = vp.prompt || "Click directly in noVNC, then press Resume when finished.";
      if (!screenConnected || currentViewOnly) {
        loadVncFrame(false);
      }
    } else {
      vkbdPauseCard.style.display = "none";
      vkbdPauseOverlay.classList.remove("show");
    }

    const ac = state.active_credential;
    if (ac) {
      btnCredToggle.textContent = "✅ End Credential Input";
      btnCredToggle.classList.add("active");
      credBanner.classList.add("show");
      credBanner.innerHTML = `<b>Protected Input Active</b>: [<span class="mono">${ac.cred_type}</span>] <span class="mono">${ac.var_name}</span> (${ac.key_count || 0} keys masked)`;
    } else {
      btnCredToggle.textContent = "🔐 Start Credential Input";
      btnCredToggle.classList.remove("active");
      credBanner.classList.remove("show");
    }

    credList.innerHTML = "";
    for (const c of (state.credentials || [])) {
      const div = document.createElement("div");
      div.className = "item";
      const srcBadge = c.used_ocr ? "🔎 ocr" : (c.used_vkbd ? "⌨ vkbd" : "keyboard");
      div.innerHTML = `<span><b class="mono">[${c.type}]</b> <span class="mono">${c.var}</span></span><span style="color:var(--muted)">${srcBadge}</span>`;
      credList.appendChild(div);
    }

    vkbdList.innerHTML = "";
    for (const r of (state.vkbd_regions || [])) {
      const div = document.createElement("div");
      div.className = "item";
      const [x, y, w, h] = r.bbox;
      div.innerHTML = `<span class="mono"><b>${r.name}</b> (${x},${y} ${w}x${h})</span>`;
      const del = document.createElement("button");
      del.className = "btn-icon";
      del.textContent = "Remove";
      del.onclick = async () => {
        await postJson("/api/vkbd/remove", { name: r.name });
        await refresh();
      };
      div.appendChild(del);
      vkbdList.appendChild(div);
    }

    const ho = state.cua_handover;
    if (ho && ho.handover) {
      cuaHandoverBanner.style.display = "flex";
      cuaHandoverMsg.textContent = `The screen did not match checkpoint '${ho.region_name || "screen check"}'. The workflow stopped at this step.`;
      const visibleHandover = { ...ho };
      if (ho.masked) {
        delete visibleHandover.expected_text;
        delete visibleHandover.prompt;
        delete visibleHandover.detail;
        visibleHandover.detected_text = "[hidden for protected check]";
      }
      cuaHandoverJson.textContent = JSON.stringify(visibleHandover);
    } else {
      cuaHandoverBanner.style.display = "none";
    }

    ocrCheckList.innerHTML = "";
    const ocrRegs = state.ocr_regions || [];
    if (ocrRegs.length > 0 && !ocrNameTouched && ocrCheckNameEl.value.trim() === "ocr_check" && !ocrRegs.some(r => r.name === "ocr_check") && !ocrExpectedTextEl.value.trim()) {
      loadOcrRegionIntoForm(ocrRegs[ocrRegs.length - 1]);
    }
    const activeRegName = (ocrCheckNameEl.value || "").trim();
    const activeReg = ocrRegs.find(r => r.name === activeRegName) || (ocrRegs.length === 1 ? ocrRegs[0] : null);
    if (ocrRoiInfo) {
      if (activeReg && activeReg.bbox) {
        const [rx, ry, rw, rh] = activeReg.bbox;
        ocrRoiInfo.textContent = `ROI [${activeReg.name}]: ${rx},${ry} (${rw}x${rh})`;
      } else if (ocrRegs.length) {
        ocrRoiInfo.textContent = `${ocrRegs.length} region(s) saved — click one below to edit`;
      } else {
        ocrRoiInfo.textContent = "ROI: full screen (drag box around text + ~10px margin)";
      }
    }
    for (const r of ocrRegs) {
      const div = document.createElement("div");
      const isActive = activeReg && activeReg.name === r.name;
      div.className = `item clickable ocr-item${isActive ? " active" : ""}`;
      div.title = "Click to load region into editor";
      const [x, y, w, h] = r.bbox;
      const pct = Math.round(Number(r.min_confidence ?? 0.9) * 100);
      const rtry = r.retries != null ? r.retries : 3;

      const topRow = document.createElement("div");
      topRow.className = "ocr-item-top";
      const nameSpan = document.createElement("b");
      nameSpan.className = "mono";
      nameSpan.textContent = r.name;
      const metaSpan = document.createElement("span");
      metaSpan.className = "mono";
      metaSpan.style.color = "var(--muted)";
      metaSpan.style.fontSize = "10px";
      metaSpan.textContent = `${x},${y} ${w}x${h} · ≥${pct}% · r=${rtry}`;
      topRow.appendChild(nameSpan);
      topRow.appendChild(metaSpan);

      const targetDiv = document.createElement("div");
      targetDiv.className = "ocr-item-target mono";
      targetDiv.textContent = r.masked ? `🔐 ${r.var_name || "VAR"}` : `Target: "${r.expected_text || "(empty)"}"`;

      div.onclick = (ev) => {
        if (ev.target && ev.target.tagName === "BUTTON") return;
        ocrNameTouched = true;
        loadOcrRegionIntoForm(r);
        renderState();
      };
      const btns = document.createElement("div");
      btns.className = "ocr-item-actions";
      const editBtn = document.createElement("button");
      editBtn.className = "btn-icon";
      editBtn.textContent = "Edit";
      editBtn.onclick = () => {
        ocrNameTouched = true;
        loadOcrRegionIntoForm(r);
        renderState();
      };
      const testBtn = document.createElement("button");
      testBtn.className = "btn-icon";
      testBtn.textContent = "Test";
      testBtn.onclick = async () => {
        ocrNameTouched = true;
        loadOcrRegionIntoForm(r);
        await runOcrVerify(r.name);
      };
      const del = document.createElement("button");
      del.className = "btn-icon";
      del.textContent = "Remove";
      del.onclick = async () => {
        delete lastOcrVerdicts[r.name];
        await postJson("/api/ocr/region/remove", { name: r.name });
        await refresh();
      };
      btns.appendChild(editBtn);
      btns.appendChild(testBtn);
      btns.appendChild(del);
      div.appendChild(topRow);
      div.appendChild(targetDiv);
      div.appendChild(btns);
      ocrCheckList.appendChild(div);
    }
    renderScriptSelector();
    renderRois();
  }

  const collectionsPane = document.getElementById("collectionPane");
  const collectionSelect = document.getElementById("collectionSelect");
  const collectionMembers = document.getElementById("collectionMembers");
  const collectionTitle = document.getElementById("collectionTitle");
  const collectionAdd = document.getElementById("collectionAdd");
  const collectionRemove = document.getElementById("collectionRemove");
  let collections = [];

  function renderCollection() {
    const collection = collections.find(item => item.id === collectionSelect.value);
    collectionMembers.replaceChildren();
    collectionAdd.disabled = !collection;
    collectionRemove.disabled = !collection;
    for (const workflow of collection?.workflows || []) {
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      const script = (state.scripts || []).find(entry => entry.name === workflow + ".py");
      button.textContent = script?.title || workflow;
      button.addEventListener("click", async () => {
        if (!script) {
          await refresh();
        }
        const match = (state.scripts || []).find(entry => entry.name === workflow + ".py");
        if (match) {
          await postJson("/api/script/select", { path: match.path });
          await refresh();
        }
      });
      item.append(button);
      collectionMembers.append(item);
    }
  }

  async function refreshCollections(preferred = collectionSelect.value) {
    try {
      const response = await fetch("/api/collections");
      if (!response.ok) return;
      collections = (await response.json()).collections || [];
      collectionsPane.hidden = false;
      collectionSelect.replaceChildren();
      for (const collection of collections) {
        const option = document.createElement("option");
        option.value = collection.id;
        option.textContent = collection.title;
        collectionSelect.append(option);
      }
      if (collections.some(item => item.id === preferred)) collectionSelect.value = preferred;
      renderCollection();
    } catch (_) {
      showToast("Unable to load collections.");
    }
  }

  collectionSelect.addEventListener("change", renderCollection);
  document.getElementById("collectionRefresh").addEventListener("click", () => refreshCollections());
  document.getElementById("collectionCreate").addEventListener("click", async () => {
    const title = collectionTitle.value.trim();
    if (!title) {
      showToast("Enter a collection name.");
      return;
    }
    const result = await postJson("/api/collections/create", { title, target_app: title });
    if (result.ok) {
      collectionTitle.value = "";
      await refreshCollections(result.collection.id);
    }
  });
  async function changeCollection(action) {
    const selected = (state.scripts || []).find(script => script.path === (state.selected_script || scriptSelect.value));
    if (!selected || !collectionSelect.value) {
      showToast("Select a script and a collection.");
      return;
    }
    const result = await postJson("/api/collections/member", {
      action, collection_id: collectionSelect.value, workflow: selected.name.replace(/\\.py$/, "")
    });
    if (result.ok) await refreshCollections();
  }
  collectionAdd.addEventListener("click", () => changeCollection("add"));
  collectionRemove.addEventListener("click", () => changeCollection("remove"));
  refreshCollections();

  scriptSelect.addEventListener("change", async () => {
    if (!scriptSelect.value) return;
    await postJson("/api/script/select", { path: scriptSelect.value });
    await refresh();
  });

  btnScriptApply.addEventListener("click", async () => {
    const p = scriptPathInput.value.trim();
    if (!p) { showToast("Enter a .py script path."); return; }
    await postJson("/api/script/select", { path: p });
    await refresh();
  });

  btnScriptBrowse.addEventListener("click", async () => {
    const res = await postJson("/api/script/browse", {});
    if (res && res.selected_script) {
      scriptPathInput.value = res.selected_script;
    }
    await refresh();
  });

  btnScriptRefresh.addEventListener("click", async () => {
    try {
      await fetch("/api/scripts");
    } catch (_) {}
    await refresh();
  });

  [metaTitleEl, metaDescriptionEl, metaTargetAppEl, metaTagsEl, metaPreconditionsEl].forEach(el => {
    el.addEventListener("input", () => { metaDirty = true; });
  });

  function collectMetadataPayload() {
    const target = state.recording
      ? ""
      : (scriptPathInput.value.trim() || scriptSelect.value || state.selected_script || "");
    return {
      target,
      title: metaTitleEl.value.trim(),
      description: metaDescriptionEl.value.trim(),
      target_app: metaTargetAppEl.value.trim(),
      tags: metaTagsEl.value,
      preconditions: metaPreconditionsEl.value
    };
  }

  btnMetaSave.addEventListener("click", async () => {
    const res = await postJson("/api/script/metadata", collectMetadataPayload());
    if (res && res.ok !== false) {
      metaDirty = false;
      lastMetaPayloadSig = "";
      const src = (res.metadata && res.metadata.title_source) || (res.script && res.script.title_source) || "user";
      scriptIndexStatus.textContent = `Saved metadata (${src})${res.index_path ? " -> " + res.index_path : ""}`;
      if (scriptIndexPreview.style.display !== "none" && res.index) {
        scriptIndexPreview.textContent = JSON.stringify(res.index, null, 2);
      }
      await refresh();
    }
  });

  btnExportIndex.addEventListener("click", async () => {
    const res = await postJson("/api/script/index/export", {});
    if (res && res.ok !== false) {
      const count = res.index && Array.isArray(res.index.scripts) ? res.index.scripts.length : 0;
      scriptIndexStatus.textContent = `Exported ${count} script(s) -> ${res.path || "script_index.json"}`;
      if (res.index) {
        scriptIndexPreview.textContent = JSON.stringify(res.index, null, 2);
      }
    }
  });

  btnToggleIndexPreview.addEventListener("click", async () => {
    const showing = scriptIndexPreview.style.display !== "none";
    if (showing) {
      scriptIndexPreview.style.display = "none";
      return;
    }
    try {
      const r = await fetch("/api/script/index");
      if (r.ok) {
        const d = await r.json();
        scriptIndexPreview.textContent = JSON.stringify(d.index || d, null, 2);
        scriptIndexPreview.style.display = "block";
      }
    } catch (_) {}
  });

  async function connectScreen(viewOnly = isReplay && !interactiveMode) {
    const res = await postJson("/api/screen/connect", { view_only: viewOnly });
    if (res && res.ok !== false) {
      loadVncFrame(viewOnly);
    }
  }

  const connectFromButton = () => connectScreen(!activeNoVncPort && state.replaying && !state.vkbd_pause?.paused);
  btnConnectStage.addEventListener("click", connectFromButton);
  btnConnectScreen.addEventListener("click", connectFromButton);

  async function sendPause() {
    await postJson("/api/replay/pause", {
      reason: "manual",
      prompt: "Replay paused manually. Click Resume when ready."
    });
    await refresh();
  }

  async function sendResume(action = "resume") {
    await postJson("/api/replay/vkbd/resume", { action });
    await refresh();
  }

  btnReplayPause.addEventListener("click", sendPause);
  btnReplayResume.addEventListener("click", () => sendResume("resume"));
  btnVkbdResume.addEventListener("click", () => sendResume("resume"));
  btnVkbdAbort.addEventListener("click", () => sendResume("abort"));
  btnStageResume.addEventListener("click", () => sendResume("resume"));
  btnStageAbort.addEventListener("click", () => sendResume("abort"));
  btnCuaHandoverClear.addEventListener("click", async () => {
    await postJson("/api/cua/handover/clear", {});
    await refresh();
  });

  function readRetryCount(el, fallback = 3) {
    const raw = el ? parseInt(el.value, 10) : fallback;
    return Number.isFinite(raw) && raw >= 0 ? raw : fallback;
  }

  ocrRetriesEl.addEventListener("change", () => {
    if (activeNoVncPort) replayOcrRetries.value = String(readRetryCount(ocrRetriesEl, 3));
  });

  btnRunScript.addEventListener("click", async () => {
    if (replayStarting || state.recording || state.replaying) return;
    const path = scriptPathInput.value.trim() || scriptSelect.value || "";
    if (!path) { showToast("Choose a saved workflow first."); return; }
    if (!replayOcrRetries.reportValidity()) return;
    const vars = {};
    const missing = [];
    replayVarsBox.querySelectorAll("input[data-var-name]").forEach(inp => {
      if (inp.value !== "") {
        vars[inp.dataset.varName] = inp.value;
      } else if (inp.dataset.usedVkbd !== "1") {
        missing.push(inp.dataset.varName);
      }
    });
    const info = state.selected_script_info;
    const hasVkbd = Boolean(info && (info.virtual_keyboards || []).length > 0);
    if (hasVkbd) {
      loadVncFrame(false);
    }
    const ocrRetriesVal = readRetryCount(replayOcrRetries, 3);
    replayStarting = true;
    showToast("");
    renderState();
    try {
      const res = await postJson("/api/replay/start", { script: path, vars, ocr_retries: ocrRetriesVal });
      if (res && res.ok === false && missing.length) {
        const firstEmpty = [...replayVarsBox.querySelectorAll("input[data-var-name]")].find(input => input.dataset.varName === missing[0]);
        if (firstEmpty) firstEmpty.focus();
      }
    } finally {
      replayStarting = false;
      await refresh();
      renderState();
    }
  });

  btnCredToggle.addEventListener("click", async () => {
    if (state.active_credential) {
      await postJson("/api/cred/end", {});
    } else {
      await postJson("/api/cred/start", {
        cred_type: credTypeEl.value,
        var_name: varNameEl.value,
        label: credLabelEl.value
      });
      varTouched = false;
    }
    await refresh();
  });

  btnStopRec.addEventListener("click", async () => {
    await postJson("/api/record/stop", {});
    await refresh();
  });

  btnOcrWarmup.addEventListener("click", async () => {
    const langs = (ocrLangs.value || "ko,en")
      .split(",")
      .map(s => s.trim())
      .filter(Boolean);
    ocrStatus.textContent = "Downloading / warming up OCR models...";
    const res = await postJson("/api/ocr/warmup", {
      device: ocrDevice.value || "auto",
      languages: langs.length ? langs : ["ko", "en"]
    });
    if (res && res.ok !== false) {
      const dev = res.device || (res.result && res.result.device) || "ready";
      ocrStatus.textContent = `OCR ready on ${dev}`;
      if (ocrEngineSummary) ocrEngineSummary.textContent = `ready: ${dev}`;
    } else {
      ocrStatus.textContent = res.error || "OCR warmup failed";
    }
  });

  async function refreshOcrHost() {
    try {
      const r = await fetch("/api/ocr/host");
      if (r.ok) {
        const d = await r.json();
        const h = d.host || d;
        const recDev = h.recommended_device || "cpu";
        ocrHostLabel.textContent = `Recommended: ${recDev} (NPU:${(h.npus || []).length}, GPU:${h.cuda_gpus || 0})`;
        if (ocrEngineSummary) ocrEngineSummary.textContent = recDev;
        if (ocrEngineDetails && h.available === false) ocrEngineDetails.open = true;
      }
    } catch (_) {}
  }

  let lastDetectedOcrText = "";
  let activeSelectedOcrName = "";

  function parseOcrLangs() {
    const langs = (ocrLangs.value || "ko,en")
      .split(",")
      .map(s => s.trim())
      .filter(Boolean);
    return langs.length ? langs : ["ko", "en"];
  }

  function getActiveOcrTargetName() {
    const list = state.ocr_regions || [];
    if (activeSelectedOcrName && list.some(r => r.name === activeSelectedOcrName)) {
      return activeSelectedOcrName;
    }
    const typedName = (ocrCheckNameEl.value || "").trim();
    const matched = list.find(r => r.name === typedName);
    if (matched) return matched.name;
    return list.length ? list[list.length - 1].name : typedName;
  }

  function syncOcrMaskUi() {
    const masked = Boolean(chkOcrMaskEl.checked);
    ocrExpectedTextEl.type = masked ? "password" : "text";
    if (btnOcrModePlain) btnOcrModePlain.classList.toggle("active", !masked);
    if (btnOcrModeMask) btnOcrModeMask.classList.toggle("active", masked);
    if (ocrExpectedLabel) {
      ocrExpectedLabel.textContent = masked
        ? "Live Test Secret (optional; NOT saved in script)"
        : "Expected Text (saved in script)";
    }
    ocrExpectedTextEl.placeholder = masked
      ? "Enter secret text for live test (or pass var on replay)"
      : "Enter expected text or click Read to auto-fill";
    ocrVarNameRow.style.display = masked ? "block" : "none";
  }

  function setOcrMode(masked) {
    chkOcrMaskEl.checked = Boolean(masked);
    syncOcrMaskUi();
  }

  if (btnOcrModePlain) btnOcrModePlain.addEventListener("click", () => setOcrMode(false));
  if (btnOcrModeMask) btnOcrModeMask.addEventListener("click", () => setOcrMode(true));
  chkOcrMaskEl.addEventListener("change", syncOcrMaskUi);
  ocrVarNameEl.addEventListener("input", () => { ocrVarTouched = true; });
  ocrCheckNameEl.addEventListener("input", () => {
    ocrNameTouched = true;
    if (!ocrVarTouched) {
      const cleaned = (ocrCheckNameEl.value || "OCR_CHECK").trim().toUpperCase().replace(/[^A-Z0-9_]+/g, "_").replace(/^_+|_+$/g, "");
      ocrVarNameEl.value = `OCR_${cleaned || "CHECK"}`;
    }
  });
  syncOcrMaskUi();

  function loadOcrRegionIntoForm(r) {
    if (!r) return;
    activeSelectedOcrName = r.name || "";
    ocrCheckNameEl.value = r.name || "ocr_check";
    if (r.min_confidence != null) ocrMinConfEl.value = Number(r.min_confidence).toFixed(2);
    if (r.retries != null) ocrRetriesEl.value = String(r.retries);
    setOcrMode(Boolean(r.masked));
    if (r.masked) {
      ocrVarNameEl.value = r.var_name || "OCR_CHECK_EXPECT";
      ocrVarTouched = true;
    } else {
      ocrExpectedTextEl.value = r.expected_text || "";
    }
    if (ocrRoiInfo && r.bbox) {
      const [rx, ry, rw, rh] = r.bbox;
      ocrRoiInfo.textContent = `ROI [${r.name}]: ${rx},${ry} (${rw}x${rh})`;
    }
  }

  async function readOcrRegion(regionName = "", { autoFillIfEmpty = true, silent = false } = {}) {
    const regName = regionName || getActiveOcrTargetName();
    if (!silent) {
      ocrVerifyResult.className = "verdict mono show";
      ocrVerifyResult.textContent = `Reading OCR text${regName ? " in '" + regName + "'" : " on full screen"}...`;
    }
    const canvasSize = getCanvasSizeOrNull();
    const reqBody = {
      region_name: regName,
      languages: parseOcrLangs(),
      device: ocrDevice.value || "auto",
      min_confidence: 0.0
    };
    if (canvasSize) reqBody.canvas_size = canvasSize;
    const r = await fetch("/api/ocr/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reqBody)
    });
    const res = await r.json();
    if (!r.ok || res.ok === false) {
      if (!silent) {
        showToast((res && res.error) || "OCR read failed");
        ocrVerifyResult.className = "verdict mono show fail";
        ocrVerifyResult.textContent = `READ FAIL — ${(res && res.error) || "Could not capture screen"}`;
      } else if (regName) {
        ocrVerifyResult.className = "verdict mono show";
        ocrVerifyResult.textContent = `Region '${regName}' saved. Enter Expected Text above and click 💾 Save (or click 📖 Read when VNC is live).`;
      }
      return null;
    }
    const lines = res.lines || [];
    const joined = res.text || lines.map(l => l.text).filter(Boolean).join(" ").trim();
    const suggested = String(res.suggested_text || joined || "").trim();
    const tokens = Array.isArray(res.tokens) ? res.tokens : [];
    const topConf = lines.length ? Math.max(...lines.map(l => Number(l.confidence || 0))) : 0;
    const warnMsg = res.warning ? String(res.warning) : "";
    const vncSrcNote = res.target_vnc
      ? ` [${res.target_vnc}${Array.isArray(res.fb_resolution) ? " " + res.fb_resolution.join("x") : ""}]`
      : "";
    lastDetectedOcrText = suggested || joined;
    if (ocrReadThumb) {
      if (res.preview_data_url) {
        ocrReadThumb.src = res.preview_data_url;
        ocrReadThumb.style.display = "block";
      } else {
        ocrReadThumb.style.display = "none";
      }
    }
    if (ocrReadPreview && ocrReadText) {
      ocrReadPreview.classList.add("show");
      ocrReadText.textContent = warnMsg
        ? warnMsg
        : (joined
            ? `Detected (${(topConf * 100).toFixed(1)}%): "${joined}"`
            : "No text detected in ROI — check crop preview or drag wider");
    }
    const tokenChipsEl = document.getElementById("ocrTokenChips");
    if (tokenChipsEl) {
      tokenChipsEl.innerHTML = "";
      if (!warnMsg && tokens.length > 0) {
        tokenChipsEl.classList.add("show");
        tokens.forEach((tok) => {
          const tVal = String((tok && tok.text) || "").trim();
          if (!tVal) return;
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "btn-chip word-chip";
          const pct = Math.round(Number(tok.confidence || 0) * 100);
          btn.textContent = `${tVal} (${pct}%)`;
          btn.title = "Use this single word for Expected Text";
          btn.addEventListener("click", async () => {
            if (chkOcrMaskEl.checked) setOcrMode(false);
            ocrExpectedTextEl.value = tVal;
            const targetReg = getActiveOcrTargetName();
            if (targetReg && (state.ocr_regions || []).some(item => item.name === targetReg)) {
              const sv = await saveOcrRegionChanges({ regionName: targetReg, quiet: true });
              if (sv && sv.ok !== false) {
                ocrVerifyResult.className = "verdict mono show pass";
                ocrVerifyResult.textContent = `Selected word "${tVal}" -> saved to '${targetReg}'. Click ✓ Test Now to verify.`;
                await refresh();
              }
            }
          });
          tokenChipsEl.appendChild(btn);
        });
      } else {
        tokenChipsEl.classList.remove("show");
      }
    }
    if (btnUseDetectedText) {
      btnUseDetectedText.style.display = joined ? "inline-block" : "none";
      btnUseDetectedText.textContent = (suggested && suggested !== joined) ? "Use Word" : "Use Text";
    }
    let autoSaved = false;
    if (autoFillIfEmpty && !warnMsg && !chkOcrMaskEl.checked && suggested && !ocrExpectedTextEl.value.trim()) {
      ocrExpectedTextEl.value = suggested;
      if (regName) {
        const sv = await saveOcrRegionChanges({ regionName: regName, quiet: true });
        autoSaved = Boolean(sv && sv.ok !== false);
      }
    }
    if (warnMsg) {
      showToast(warnMsg);
      ocrVerifyResult.className = "verdict mono show fail";
      ocrVerifyResult.textContent = warnMsg;
    } else if (joined) {
      ocrVerifyResult.className = "verdict mono show pass";
      ocrVerifyResult.textContent = autoSaved
        ? `AUTO-DETECTED (${(topConf * 100).toFixed(1)}%): "${suggested}"${vncSrcNote} -> saved to '${regName}'. Click ✓ Test Now to verify.`
        : `READ (${(topConf * 100).toFixed(1)}% on ${res.device || "ocr"}${vncSrcNote}): "${joined}"`;
    } else {
      ocrVerifyResult.className = silent ? "verdict mono show" : "verdict mono show fail";
      ocrVerifyResult.textContent = silent
        ? `Region '${regName || "ocr_check"}' saved, but no text was detected${vncSrcNote}. Enter Expected Text manually or enlarge ROI (~10px margin).`
        : `READ: no text detected inside box${vncSrcNote} (check preview image above or enlarge ROI).`;
    }
    return res;
  }

  if (btnUseDetectedText) {
    btnUseDetectedText.addEventListener("click", () => {
      if (!lastDetectedOcrText) return;
      if (chkOcrMaskEl.checked) setOcrMode(false);
      ocrExpectedTextEl.value = lastDetectedOcrText;
      ocrExpectedTextEl.focus();
    });
  }

  if (btnOcrRead) {
    btnOcrRead.addEventListener("click", () => readOcrRegion("", { autoFillIfEmpty: true, silent: false }));
  }

  async function saveOcrRegionChanges({ regionName = "", quiet = false } = {}) {
    const regName = regionName || getActiveOcrTargetName();
    if (!regName || !(state.ocr_regions || []).some(r => r.name === regName)) {
      if (!quiet) showToast("Drag an OCR region first before saving changes.");
      return null;
    }
    const isMasked = Boolean(chkOcrMaskEl.checked);
    const rawVar = (ocrVarNameEl.value || "").trim();
    if (isMasked && rawVar && !/[A-Za-z0-9]/.test(rawVar)) {
      showToast("Variable Name must use ASCII letters/numbers (e.g. OCR_USER). Put target text in 'Expected Text'.");
      ocrVarNameEl.focus();
      return null;
    }
    const typedName = (ocrCheckNameEl.value || "").trim();
    const minConf = Math.min(Math.max(parseFloat(ocrMinConfEl.value || "0.90") || 0.90, 0.1), 1.0);
    const retriesVal = readRetryCount(ocrRetriesEl, 3);
    const payload = {
      name: regName,
      expected_text: isMasked ? "" : ocrExpectedTextEl.value,
      var_name: isMasked ? (rawVar || "OCR_CHECK_EXPECT") : "",
      mask_secret: isMasked,
      min_confidence: minConf,
      retries: retriesVal,
      languages: parseOcrLangs(),
      device: ocrDevice.value || "auto"
    };
    if (!regionName && typedName && typedName !== regName) {
      payload.new_name = typedName;
    }
    const res = await postJson("/api/ocr/region/update", payload);
    if (res && res.ok !== false) {
      activeSelectedOcrName = (res.region && res.region.name) || regName;
      if (!quiet) {
        ocrVerifyResult.className = "verdict mono show pass";
        ocrVerifyResult.textContent = `SAVED region '${activeSelectedOcrName}' (${isMasked ? "var=" + res.region.var_name : 'expected="' + (res.region.expected_text || "") + '"'}, ≥${Math.round(minConf * 100)}%, retries=${retriesVal}).`;
        await refresh();
      }
    }
    return res;
  }

  if (btnOcrSave) {
    btnOcrSave.addEventListener("click", () => saveOcrRegionChanges({}));
  }

  async function runOcrVerify(regionName = "") {
    const langs = parseOcrLangs();
    const minConf = Math.min(Math.max(parseFloat(ocrMinConfEl.value || "0.90") || 0.90, 0.1), 1.0);
    const retriesVal = readRetryCount(ocrRetriesEl, 3);
    const expectedText = ocrExpectedTextEl.value;
    const isMasked = Boolean(chkOcrMaskEl.checked);
    const varName = isMasked ? (ocrVarNameEl.value || "").trim() : "";
    const regName = regionName || getActiveOcrTargetName();
    ocrVerifyResult.className = "verdict mono show";
    ocrVerifyResult.textContent = `Running OCR check (up to ${1 + retriesVal} attempt(s))...`;
    const payload = {
      region_name: regName,
      expected_text: expectedText,
      min_confidence: minConf,
      retries: retriesVal,
      mask_secret: isMasked,
      languages: langs,
      device: ocrDevice.value || "auto"
    };
    if (varName) payload.expected_var = varName;
    if (isMasked && expectedText && varName && /[A-Za-z0-9]/.test(varName)) {
      payload.vars = { [varName]: expectedText };
    }
    const canvasSize = getCanvasSizeOrNull();
    if (canvasSize) payload.canvas_size = canvasSize;
    const res = await postJson("/api/ocr/verify", payload);
    if (res && res.ok !== false) {
      const confPct = (Number(res.confidence || 0) * 100).toFixed(1);
      const thrPct = (Number(res.min_confidence ?? minConf) * 100).toFixed(0);
      const att = res.attempts != null ? res.attempts : 1;
      const tot = 1 + Number(res.retries ?? retriesVal);
      if (regName) {
        lastOcrVerdicts[regName] = { passed: Boolean(res.passed), verdict: res.verdict || (res.passed ? "PASS" : "FAIL") };
      }
      ocrVerifyResult.className = `verdict mono show ${res.passed ? "pass" : "fail"}`;
      const handoverNote = (!res.passed && res.cua_handover) ? " -> Hand over to CUA" : "";
      const detRaw = String(res.detected_text || "").trim();
      const detNote = (!isMasked && detRaw) ? ` | Detected: "${detRaw}"` : "";
      if (!isMasked && detRaw && ocrReadPreview && ocrReadText) {
        lastDetectedOcrText = detRaw;
        ocrReadPreview.classList.add("show");
        ocrReadText.textContent = `Detected: "${detRaw}"`;
        if (btnUseDetectedText) btnUseDetectedText.style.display = "inline-block";
      }
      ocrVerifyResult.textContent = `${res.verdict || (res.passed ? "PASS" : "FAIL")} (attempt ${att}/${tot}, ${confPct}% vs ≥${thrPct}%)${handoverNote}${detNote} — ${res.reason || ""}`;
      if (!res.passed && res.cua_handover) {
        state.cua_handover = res.cua_handover;
        renderState();
      } else {
        renderRois();
      }
    } else {
      ocrVerifyResult.className = "verdict mono show fail";
      ocrVerifyResult.textContent = `FAIL — ${(res && res.error) || "OCR verification failed"}`;
    }
  }

  btnOcrVerifyNow.addEventListener("click", () => {
    runOcrVerify(getActiveOcrTargetName());
  });

  function setSelectMode(kind) {
    selectKind = kind || null;
    const on = Boolean(selectKind);
    overlay.classList.toggle("selecting", on);
    selectBanner.classList.toggle("show", on);
    selectBanner.textContent = selectKind === "ocr"
      ? "Drag across the OCR verification region (ESC to cancel)"
      : "Drag across the virtual keyboard area (ESC to cancel)";
    btnVkbdSelect.classList.toggle("active", selectKind === "vkbd");
    btnVkbdSelect.textContent = selectKind === "vkbd" ? "✖ Cancel Selection" : "📐 Drag to Select Region";
    btnOcrSelect.classList.toggle("active", selectKind === "ocr");
    btnOcrSelect.textContent = selectKind === "ocr" ? "✖ Cancel OCR Drag" : "📐 Drag OCR Region";
    if (!on && draftEl) { draftEl.remove(); draftEl = null; }
  }

  btnVkbdSelect.addEventListener("click", () => {
    if (!state.recording) {
      showToast("Start recording first before selecting a virtual keyboard region.");
      return;
    }
    setSelectMode(selectKind === "vkbd" ? null : "vkbd");
  });

  btnOcrSelect.addEventListener("click", () => {
    if (selectKind !== "ocr" && chkOcrMaskEl.checked) {
      const rawVar = (ocrVarNameEl.value || "").trim();
      if (rawVar && !/[A-Za-z0-9]/.test(rawVar)) {
        showToast("Variable Name must use ASCII letters/numbers (e.g. OCR_USER). Put target text in 'Expected Text'.");
        ocrVarNameEl.focus();
        return;
      }
    }
    setSelectMode(selectKind === "ocr" ? null : "ocr");
  });

  chkShowRoi.addEventListener("change", renderRois);
  window.addEventListener("resize", renderRois);
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && selectKind) setSelectMode(null);
  });

  overlay.addEventListener("mousedown", (e) => {
    if (!selectKind) return;
    const sr = stage.getBoundingClientRect();
    dragStart = { x: e.clientX - sr.left, y: e.clientY - sr.top };
    if (draftEl) draftEl.remove();
    draftEl = document.createElement("div");
    draftEl.className = "roi-draft";
    overlay.appendChild(draftEl);
  });

  overlay.addEventListener("mousemove", (e) => {
    if (!selectKind || !dragStart || !draftEl) return;
    const sr = stage.getBoundingClientRect();
    const curX = e.clientX - sr.left;
    const curY = e.clientY - sr.top;
    const left = Math.min(dragStart.x, curX);
    const top = Math.min(dragStart.y, curY);
    const width = Math.abs(curX - dragStart.x);
    const height = Math.abs(curY - dragStart.y);
    draftEl.style.left = `${left}px`;
    draftEl.style.top = `${top}px`;
    draftEl.style.width = `${width}px`;
    draftEl.style.height = `${height}px`;
    const crect = getCanvasRect();
    const [fbW, fbH] = getRemoteResolution();
    const px = Math.round(((left - crect.left) / crect.width) * fbW);
    const py = Math.round(((top - crect.top) / crect.height) * fbH);
    const pw = Math.round((width / crect.width) * fbW);
    const ph = Math.round((height / crect.height) * fbH);
    roiPreview.textContent = `${px},${py} ${pw}x${ph}`;
  });

  overlay.addEventListener("mouseup", async (e) => {
    if (!selectKind || !dragStart) return;
    const activeKind = selectKind;
    const sr = stage.getBoundingClientRect();
    const curX = e.clientX - sr.left;
    const curY = e.clientY - sr.top;
    const left = Math.min(dragStart.x, curX);
    const top = Math.min(dragStart.y, curY);
    const width = Math.abs(curX - dragStart.x);
    const height = Math.abs(curY - dragStart.y);
    dragStart = null;
    if (width < 8 || height < 8) {
      setSelectMode(null);
      return;
    }
    const crect = getCanvasRect();
    const [fbW, fbH] = getRemoteResolution();
    const nx = Math.min(Math.max((left - crect.left) / crect.width, 0), 1);
    const ny = Math.min(Math.max((top - crect.top) / crect.height, 0), 1);
    const nw = Math.min(Math.max(width / crect.width, 0.01), 1 - nx);
    const nh = Math.min(Math.max(height / crect.height, 0.01), 1 - ny);
    const x = Math.round(nx * (fbW - 1));
    const y = Math.round(ny * (fbH - 1));
    const w = Math.max(1, Math.round(nw * fbW));
    const h = Math.max(1, Math.round(nh * fbH));
    let createdOcrName = "";
    let needAutoRead = false;
    if (activeKind === "ocr") {
      const langs = parseOcrLangs();
      const minConf = Math.min(Math.max(parseFloat(ocrMinConfEl.value || "0.90") || 0.90, 0.1), 1.0);
      const retriesVal = readRetryCount(ocrRetriesEl, 3);
      const isMasked = Boolean(chkOcrMaskEl.checked);
      const rawVar = (ocrVarNameEl.value || "").trim();
      const addRes = await postJson("/api/ocr/region/add", {
        name: ocrCheckNameEl.value || "ocr_check",
        x, y, w, h, nx, ny, nw, nh,
        expected_text: isMasked ? "" : ocrExpectedTextEl.value,
        var_name: isMasked ? (rawVar || "OCR_CHECK_EXPECT") : "",
        mask_secret: isMasked,
        min_confidence: minConf,
        retries: retriesVal,
        languages: langs,
        device: ocrDevice.value || "auto"
      });
      if (addRes && addRes.ok !== false && addRes.region) {
        createdOcrName = addRes.region.name || (ocrCheckNameEl.value || "ocr_check");
        activeSelectedOcrName = createdOcrName;
        needAutoRead = !isMasked && !ocrExpectedTextEl.value.trim();
        if (needAutoRead) {
          ocrVerifyResult.className = "verdict mono show";
          ocrVerifyResult.textContent = `Region '${createdOcrName}' saved. Reading text inside region...`;
        }
      }
    } else {
      await postJson("/api/vkbd/add", {
        name: vkbdNameEl.value || "virtual_keyboard",
        x, y, w, h, nx, ny, nw, nh
      });
    }
    setSelectMode(null);
    await refresh();
    if (needAutoRead && createdOcrName) {
      await readOcrRegion(createdOcrName, { autoFillIfEmpty: true, silent: true });
      await refresh();
    }
  });

  async function refresh() {
    try {
      const r = await fetch("/api/state");
      if (!r.ok) throw new Error("Session unavailable");
      state = await r.json();
      failedRefreshes = 0;
      connectionNotice.classList.remove("show");
      renderState();
    } catch (_) {
      failedRefreshes += 1;
      if (failedRefreshes >= 3) {
        connectionNotice.textContent = "Connection to the local session was lost. Keep RPA Sandbox open. Reopen the web console from Welcome or VS Code Setup if this message stays visible. Check the target screen before retrying a run.";
        connectionNotice.classList.add("show");
        btnRunScript.disabled = true;
      }
    }
  }

  refreshOcrHost();
  setInterval(refresh, 500);
  refresh();
})();
</script>
</body>
</html>
"""


class _ThreadingHttpServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def _recorder_rfb_module(body: bytes) -> bytes:
    # noVNC 1.3 coalesces mousemove events before they reach the VNC proxy.
    # Adjust only the copy served by the recorder; keep its button flush logic.
    return body.replace(b"const MOUSE_MOVE_DELAY = 17;", b"const MOUSE_MOVE_DELAY = 10;", 1)


_NOVNC_CREDENTIAL_BOOTSTRAP = """
        try {
            const credentials = await fetch("./api/screen/credentials", {
                credentials: "same-origin",
                cache: "no-store",
                headers: { "X-RPA-Viewer": "1" }
            });
            if (credentials.ok) {
                let password = (await credentials.json()).password;
                if (password) {
                    const connect = UI.connect;
                    UI.connect = function (event, explicitPassword) {
                        const initialPassword = password;
                        password = undefined;
                        return connect.call(UI, event, explicitPassword ?? initialPassword);
                    };
                }
            }
        } catch (_) {
            // noVNC will prompt normally if the session cannot supply a password.
        }
"""


def _recorder_file_binding(web_target):
    """Bind transfers to the explicitly selected, running managed workspace."""
    raw = os.environ.get("RPA_WORKSPACE")
    if os.name != "posix" or not raw or not os.path.isabs(raw) or not web_target:
        return None
    try:
        import viewer_files
        from isolated_viewer import generation
        workspace = Path(raw).resolve(strict=True)
        epoch = generation(workspace)
        state = json.loads((workspace / "config/sandbox.json").read_text(encoding="utf-8"))
        if not epoch or (state.get("host"), state.get("port")) != tuple(web_target):
            return None
        if generation(workspace) != epoch:
            return None
        return workspace, epoch, generation, viewer_files
    except (ImportError, OSError, ValueError, RuntimeError):
        return None


class RpaWebServer:
    """noVNC 사이드바 툴바 UI + .py 스크립트 선택/실행 + 가상키보드 ROI / 크레덴셜 API + Same-Origin noVNC 프록시."""

    def __init__(self, bridge, novnc_port: int = WEB_PORT, listen_port: int = WRAPPER_PORT,
                 *, web_assets=None, web_target=None, web_token=None, web_password=""):
        self.web_assets = web_assets
        self.web_target = web_target
        self.web_token = web_token
        self.web_password = web_password
        self.file_binding = _recorder_file_binding(web_target) if web_assets and web_token else None
        self.file_csrf = secrets.token_urlsafe(32)
        self.file_slots = threading.BoundedSemaphore(4)
        self.bridge = bridge
        self.novnc_port = novnc_port
        self.listen_port = listen_port
        self._httpd: _ThreadingHttpServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> int:
        if self._httpd is not None:
            return self.port
        bridge = self.bridge
        server_ref = self

        handler_base = BaseHTTPRequestHandler
        if self.web_assets:
            from websockify.websocketproxy import LibProxyServer, ProxyRequestHandler
            handler_base = ProxyRequestHandler

        class Handler(handler_base):
            def _browser_allowed(self) -> bool:
                try:
                    cookies = SimpleCookie(self.headers.get("Cookie", ""))
                except CookieError:
                    return False
                cookie = cookies.get(f"rpa_{server_ref.port}")
                return cookie is not None and hmac.compare_digest(cookie.value, server_ref.web_token)

            def _same_origin(self) -> bool:
                origin = self.headers.get("Origin")
                if not origin:
                    return True
                authority = urlparse(origin).netloc.lower()
                return authority in {
                    self.headers.get("Host", "").lower(),
                    self.headers.get("X-Forwarded-Host", "").lower(),
                } and bool(authority)

            def _allow_control(self, path: str) -> bool:
                if not server_ref.web_assets:
                    return True
                parts = path.split("/", 3)
                if (len(parts) == 4 and parts[1] == "control"
                        and hmac.compare_digest(parts[2], server_ref.web_token)
                        and parts[3] in ("api/state", "api/replay/vkbd/state", "api/replay/vkbd/pause",
                                         "api/replay/vkbd/resume", "api/cua/handover")):
                    self.path = "/" + parts[3]
                    return True
                return self._browser_allowed() and self._same_origin()

            def handle_upgrade(self):
                if urlparse(self.path).path != "/websockify" or not self._browser_allowed() or not self._same_origin():
                    self.send_error(403)
                    return
                try:
                    super().handle_upgrade()
                except OSError as exc:
                    if exc.errno not in (errno.ECONNRESET, errno.EPIPE, errno.ENOTCONN):
                        raise

            def do_HEAD(self):
                self.send_error(405)

            def list_directory(self, path):
                self.send_error(404)
                return None

            def log_message(self, format, *args):
                return

            def _send_json(self, code: int, payload: dict) -> None:
                raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)

            def _read_json(self) -> dict:
                ln = int(self.headers.get("Content-Length", "0") or 0)
                if server_ref.web_assets and ln > 16 * 1024 * 1024:
                    raise ValueError("Request too large.")
                if ln <= 0:
                    return {}
                raw = self.rfile.read(ln)
                return json.loads(raw.decode("utf-8"))

            def _file_exchange(self, path, *, write=False):
                self.close_connection = True
                origin = f"http://127.0.0.1:{server_ref.port}"
                binding = server_ref.file_binding
                if (not binding or not self._browser_allowed()
                        or self.headers.get("Host") != origin.removeprefix("http://")
                        or self.headers.get("X-RPA-File-Transfer") != "1"
                        or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin")
                        or self.headers.get("Origin") not in (None, origin)
                        or (write and (self.headers.get("Origin") != origin
                            or not hmac.compare_digest(server_ref.file_csrf.encode(),
                                                       self.headers.get("X-RPA-CSRF", "").encode())))):
                    return self._send_json(403, {"error": "File exchange is not authorized."})
                workspace, epoch, generation, exchange = binding

                def current():
                    if generation(workspace) != epoch:
                        raise exchange.Rejected(409, "The sandbox changed. Reopen the recorder to reconnect Files.")

                @contextmanager
                def finish():
                    from human_control import input_guard
                    with input_guard(workspace, expected=epoch[2]):
                        current()
                        yield

                if not server_ref.file_slots.acquire(blocking=False):
                    return self._send_json(429, {"error": "Too many file transfers."})
                try:
                    current()
                    if path == "/api/files" and not write:
                        files = exchange.list_files(workspace)
                        current()
                        return self._send_json(200, {"files": files, "csrf": server_ref.file_csrf})
                    if not path.startswith("/api/files/"):
                        raise exchange.Rejected(400, "Choose a file first.")
                    leaf = exchange.filename(path[len("/api/files/"):])
                    if write:
                        lengths = self.headers.get_all("Content-Length") or []
                        if (len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdecimal()
                                or len(lengths[0]) > 10 or self.headers.get("Expect")
                                or self.headers.get("Transfer-Encoding")
                                or self.headers.get_content_type() != "application/octet-stream"):
                            raise exchange.Rejected(400, "A binary upload with declared length is required.")
                        length = int(lengths[0])
                        if length > exchange.MAX_FILE:
                            raise exchange.Rejected(413, "File exceeds the 16 MiB limit.")
                        self.connection.settimeout(5)
                        exchange.upload(workspace, leaf, length, self.rfile, finish)
                        return self._send_json(201, {"name": leaf})
                    payload = exchange.download(workspace, leaf)
                    current()
                    self.connection.settimeout(10)
                    self.send_response(200)
                    self.send_header("Content-Type", "application/octet-stream")
                    self.send_header("Content-Length", str(len(payload)))
                    self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(leaf, safe=""))
                    self.send_header("X-Content-Type-Options", "nosniff")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(payload)
                except exchange.Rejected as exc:
                    return self._send_json(exc.status, {"error": str(exc)})
                except FileNotFoundError:
                    return self._send_json(404, {"error": "File not found. Refresh the list."})
                except TimeoutError:
                    return self._send_json(408, {"error": "File transfer timed out."})
                except (OSError, ValueError, RuntimeError):
                    return self._send_json(403, {"error": "Could not access the sandbox's RPA Exchange folder."})
                finally:
                    server_ref.file_slots.release()

            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                if parsed.path == "/api/files" or parsed.path.startswith("/api/files/"):
                    return self._file_exchange(parsed.path)
                if server_ref.web_assets:
                    prefix = "/session/"
                    if parsed.path.startswith(prefix) and hmac.compare_digest(parsed.path[len(prefix):], server_ref.web_token):
                        query = {"mode": "record" if bridge.is_recording else "idle", "connect": "1"}
                        for key, values in parse_qs(parsed.query).items():
                            if key in ("mode", "connect", "interactive"):
                                query[key] = values[-1]
                        self.send_response(303)
                        self.send_header("Location", "/?" + urlencode(query))
                        self.send_header("Set-Cookie", f"rpa_{server_ref.port}={server_ref.web_token}; HttpOnly; SameSite=Strict; Path=/")
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("Referrer-Policy", "no-referrer")
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    if not self._allow_control(parsed.path):
                        self.send_error(403)
                        return
                    parsed = urlparse(self.path)
                cur_novnc_port = int(server_ref.novnc_port or 0)
                if server_ref.web_assets and parsed.path == "/api/screen/credentials":
                    if self.headers.get("X-RPA-Viewer") != "1" or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin"):
                        self.send_error(403)
                        return
                    self._send_json(200, {"password": server_ref.web_password})
                    return
                if server_ref.web_assets and parsed.path == "/core/rfb.js":
                    with open(os.path.join(server_ref.web_assets, "core", "rfb.js"), "rb") as file:
                        body = _recorder_rfb_module(file.read())
                    self.send_response(200)
                    self.send_header("Content-Type", "text/javascript; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if server_ref.web_assets and parsed.path == "/vnc.html":
                    with open(os.path.join(server_ref.web_assets, "vnc.html"), encoding="utf-8") as file:
                        page = file.read()
                    if os.environ.get("RPA_DESKTOP_UI_LANGUAGE") == "en":
                        page = page.replace('import UI from "./app/ui.js";', (
                            'import UI from "./app/ui.js";\n'
                            '        import { l10n } from "./app/localization.js";\n'
                            '        l10n.setup = l10n.setup.bind(l10n, ["en"], "app/locale/");'
                        ), 1)
                    page = page.replace("        UI.start({ settings:", _NOVNC_CREDENTIAL_BOOTSTRAP + "        UI.start({ settings:", 1)
                    html = page.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(html)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(html)
                    return
                if parsed.path == "/rpa-file-exchange.js" and server_ref.file_binding:
                    script = server_ref.file_binding[3].FILES_JS.encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/javascript; charset=utf-8")
                    self.send_header("Content-Length", str(len(script)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(script)
                    return

                if parsed.path in ("/", "/rpa"):
                    html = _RPA_SHELL_HTML.replace("__NOVNC_PORT__", str(cur_novnc_port))
                    if server_ref.file_binding:
                        files = server_ref.file_binding[3].FILES_HTML.replace(
                            'id="rpa-files"', 'id="rpa-files" data-endpoint="/api/files"', 1)
                        files += '<script type="module" src="/rpa-file-exchange.js"></script>'
                    else:
                        files = ""
                    html = html.replace("<!-- RPA_FILE_EXCHANGE -->", files, 1)
                    if server_ref.web_assets:
                        retries = getattr(bridge, "ocr_retries", None)
                        if type(retries) is int and retries >= 0:
                            html = html.replace('id="replayOcrRetries" value="3"', f'id="replayOcrRetries" value="{retries}"')
                    html = html.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(html)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(html)
                    return

                if parsed.path == "/api/state":
                    self._send_json(200, bridge.get_web_state())
                    return

                if parsed.path == "/api/collections":
                    fn = getattr(bridge, "web_list_collections", None)
                    if not callable(fn):
                        self._send_json(404, {"ok": False, "error": "Collections are unavailable"})
                        return
                    self._send_json(200, {"ok": True, "collections": fn()})
                    return

                if parsed.path == "/api/scripts":
                    fn = getattr(bridge, "web_list_scripts", None)
                    payload = fn() if callable(fn) else {"scripts": [], "selected_script": ""}
                    self._send_json(200, {"ok": True, **payload})
                    return

                if parsed.path == "/api/script/index":
                    fn = getattr(bridge, "web_get_script_index", None)
                    save_flag = "save=1" in (parsed.query or "")
                    idx = fn(save=save_flag) if callable(fn) else build_script_index(".")
                    self._send_json(200, {"ok": True, "index": idx})
                    return

                if parsed.path in ("/api/replay/vkbd/state", "/api/replay/state"):
                    fn = getattr(bridge, "web_get_vkbd_pause_state", None)
                    st = fn() if callable(fn) else {"paused": False, "action": "idle"}
                    self._send_json(200, {"ok": True, **st})
                    return

                if parsed.path == "/api/ocr/host":
                    fn = getattr(bridge, "web_ocr_host_info", None)
                    host_info = fn() if callable(fn) else inspect_ocr_host()
                    self._send_json(200, {"ok": True, "host": host_info})
                    return

                if server_ref.web_assets:
                    # The websocket upgrade and static UI share the extension's HTTP port.
                    self.directory = server_ref.web_assets
                    return super().do_GET()

                # noVNC 정적 파일 Same-Origin 프록시 (iframe 내 canvas 좌표 정확 측정용)
                try:
                    conn = http.client.HTTPConnection("127.0.0.1", cur_novnc_port, timeout=4.0)
                    conn.request("GET", self.path)
                    resp = conn.getresponse()
                    body = resp.read()
                    if parsed.path == "/core/rfb.js" and resp.status == 200:
                        body = _recorder_rfb_module(body)
                    self.send_response(resp.status)
                    for hk, hv in resp.getheaders():
                        if hk.lower() in ("transfer-encoding", "connection", "content-length"):
                            continue
                        self.send_header(hk, hv)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    conn.close()
                except Exception as e:
                    msg = f"Waiting for noVNC (:{cur_novnc_port}): {e}".encode("utf-8")
                    self.send_response(503)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(msg)))
                    self.end_headers()
                    self.wfile.write(msg)

            def do_POST(self) -> None:
                path = urlparse(self.path).path
                if path == "/api/files" or path.startswith("/api/files/"):
                    return self._file_exchange(path, write=True)
                if server_ref.web_assets and (not self._allow_control(urlparse(self.path).path)
                        or self.headers.get_content_type() != "application/json"):
                    self._send_json(403, {"ok": False, "error": "Unauthorized session"})
                    return
                parsed = urlparse(self.path)
                try:
                    data = self._read_json()
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": f"Invalid JSON: {e}"})
                    return

                try:
                    if parsed.path in ("/api/collections/create", "/api/collections/member"):
                        method = ("web_create_collection" if parsed.path.endswith("/create") else "web_collection_member")
                        fn = getattr(bridge, method, None)
                        if not callable(fn):
                            raise ValueError("Collections are unavailable.")
                        self._send_json(200, {"ok": True, "collection": fn(data)})
                    elif parsed.path == "/api/cred/start":
                        res = bridge.web_begin_credential(
                            data.get("cred_type", "secret"),
                            data.get("var_name", ""),
                            data.get("label", ""),
                        )
                        self._send_json(200, {"ok": True, "active_credential": res})
                    elif parsed.path == "/api/cred/end":
                        res = bridge.web_end_credential()
                        self._send_json(200, {"ok": True, "credential": res})
                    elif parsed.path == "/api/vkbd/add":
                        res = bridge.web_add_vkbd_region(
                            data.get("name", "virtual_keyboard"),
                            data.get("x", 0),
                            data.get("y", 0),
                            data.get("w", 100),
                            data.get("h", 100),
                            data.get("nx"),
                            data.get("ny"),
                            data.get("nw"),
                            data.get("nh"),
                        )
                        self._send_json(200, {"ok": True, "region": res})
                    elif parsed.path == "/api/vkbd/remove":
                        removed = bridge.web_remove_vkbd_region(data.get("name", ""))
                        self._send_json(200, {"ok": True, "removed": removed})
                    elif parsed.path == "/api/script/select":
                        fn = getattr(bridge, "web_select_script", None)
                        if not callable(fn):
                            raise RuntimeError("Script selection is not supported by this bridge.")
                        info = fn(data.get("path", ""))
                        self._send_json(200, {"ok": True, "selected_script": info["path"], "script": info})
                    elif parsed.path == "/api/script/metadata":
                        fn = getattr(bridge, "web_save_script_metadata", None)
                        if not callable(fn):
                            raise RuntimeError("Script metadata editing is not supported by this bridge.")
                        res = fn(data)
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path == "/api/script/index/export":
                        fn = getattr(bridge, "web_export_script_index", None)
                        if not callable(fn):
                            raise RuntimeError("Script index export is not supported by this bridge.")
                        res = fn(data.get("output_path"))
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path == "/api/script/browse":
                        fn = getattr(bridge, "web_browse_script", None)
                        if not callable(fn):
                            raise RuntimeError("File dialog is not available in headless mode.")
                        res = fn()
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path == "/api/replay/start":
                        fn = getattr(bridge, "web_start_replay", None)
                        if not callable(fn):
                            raise RuntimeError("Replay trigger is not supported by this bridge.")
                        ocr_retries = data.get("ocr_retries")
                        try:
                            res = fn(data.get("script"), data.get("vars"), ocr_retries=ocr_retries)
                        except TypeError:
                            res = fn(data.get("script"), data.get("vars"))
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path in ("/api/replay/vkbd/pause", "/api/replay/pause"):
                        fn = getattr(bridge, "web_pause_vkbd", None)
                        if not callable(fn):
                            raise RuntimeError("Replay pause is not supported by this bridge.")
                        res = fn(data)
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path in ("/api/replay/vkbd/resume", "/api/replay/resume"):
                        fn = getattr(bridge, "web_resume_vkbd", None)
                        if not callable(fn):
                            raise RuntimeError("Replay resume is not supported by this bridge.")
                        res = fn(data.get("action", "resume"))
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path == "/api/cua/handover":
                        fn = getattr(bridge, "web_set_cua_handover", None)
                        res = fn(data) if callable(fn) else dict(data or {})
                        self._send_json(200, {"ok": True, "cua_handover": res})
                    elif parsed.path == "/api/cua/handover/clear":
                        fn = getattr(bridge, "web_clear_cua_handover", None)
                        if callable(fn):
                            fn()
                        self._send_json(200, {"ok": True, "cua_handover": None})
                    elif parsed.path == "/api/ocr/warmup":
                        fn = getattr(bridge, "web_ocr_warmup", None)
                        langs = tuple(data.get("languages") or ("ko", "en"))
                        dev = str(data.get("device") or "auto")
                        res = fn(langs, dev) if callable(fn) else warmup(langs, device=dev)
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path == "/api/ocr/region/add":
                        fn = getattr(bridge, "web_add_ocr_region", None)
                        if not callable(fn):
                            raise RuntimeError("OCR region management is not supported by this bridge.")
                        res = fn(data)
                        self._send_json(200, {"ok": True, "region": res})
                    elif parsed.path == "/api/ocr/region/update":
                        fn = getattr(bridge, "web_update_ocr_region", None)
                        if not callable(fn):
                            raise RuntimeError("OCR region update is not supported by this bridge.")
                        res = fn(data)
                        self._send_json(200, {"ok": True, "region": res})
                    elif parsed.path == "/api/ocr/region/remove":
                        fn = getattr(bridge, "web_remove_ocr_region", None)
                        removed = bool(fn(data.get("name", ""))) if callable(fn) else False
                        self._send_json(200, {"ok": True, "removed": removed})
                    elif parsed.path == "/api/ocr/verify":
                        fn = getattr(bridge, "web_verify_ocr", None)
                        if callable(fn):
                            res = fn(data)
                        else:
                            langs = tuple(data.get("languages") or ("ko", "en"))
                            dev = str(data.get("device") or "auto")
                            min_conf = float(data.get("min_confidence", 0.90))
                            retries_val = max(0, int(data.get("retries", DEFAULT_OCR_RETRIES)))
                            exp = str(data.get("expected_text") or data.get("expected") or "")
                            if not exp and data.get("expected_var"):
                                exp = resolve_credential(str(data["expected_var"]), cred_type="ocr_expect", vars=data.get("vars"))
                            res = verify_ocr_text(
                                exp,
                                host=data.get("host", DEFAULT_HOST),
                                port=int(data.get("port", DEFAULT_PORT)),
                                password=data.get("password", ""),
                                bbox=data.get("bbox"),
                                norm_bbox=data.get("norm_bbox"),
                                min_confidence=min_conf,
                                retries=retries_val,
                                region_name=str(data.get("region_name") or ""),
                                expected_var=data.get("expected_var"),
                                masked=bool(data.get("mask_secret", False)),
                                languages=langs,
                                device=dev,
                                image=data.get("image"),
                            )
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path == "/api/ocr/predict":
                        fn = getattr(bridge, "web_ocr_predict", None)
                        if callable(fn):
                            res = fn(data)
                        else:
                            langs = tuple(data.get("languages") or ("ko", "en"))
                            dev = str(data.get("device") or "auto")
                            min_conf = float(data.get("min_confidence", 0.0))
                            img = data.get("image")
                            if img:
                                lines = recognize(img, languages=langs, device=dev, min_confidence=min_conf)
                            else:
                                lines = ocr_read_vnc_region(
                                    host=data.get("host", DEFAULT_HOST),
                                    port=int(data.get("port", DEFAULT_PORT)),
                                    password=data.get("password", ""),
                                    bbox=data.get("bbox"),
                                    languages=langs,
                                    device=dev,
                                    min_confidence=min_conf,
                                )
                            text_joined = " ".join(str(l.get("text", "")).strip() for l in lines if str(l.get("text", "")).strip())
                            best_conf = max((float(l.get("confidence", 0.0)) for l in lines), default=0.0)
                            res = {
                                "device": choose_ocr_device(dev),
                                "lines": lines,
                                "text": text_joined,
                                "best_confidence": round(best_conf, 4),
                            }
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path == "/api/screen/connect":
                        fn = getattr(bridge, "web_connect_screen", None)
                        if not callable(fn):
                            raise RuntimeError("Screen connection is not supported by this bridge.")
                        res = fn(view_only=bool(data.get("view_only", False)))
                        self._send_json(200, {"ok": True, **(res or {})})
                    elif parsed.path == "/api/record/stop":
                        bridge.web_stop_recording()
                        self._send_json(200, {"ok": True})
                    else:
                        self._send_json(404, {"ok": False, "error": "Not found"})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})

        if self.web_assets:
            target_host, target_port = self.web_target
            self._httpd = LibProxyServer(Handler, listen_host="127.0.0.1", listen_port=self.listen_port,
                                         target_host=target_host, target_port=target_port)
            self._httpd.only_upgrade = False
            self._httpd.unix_listen = None
            self._httpd.daemon_threads = True
        else:
            self._httpd = _ThreadingHttpServer(("127.0.0.1", self.listen_port), Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.port

    @property
    def port(self) -> int:
        if self._httpd is None:
            return self.listen_port
        return int(self._httpd.server_address[1])

    def set_web_target(self, host, port, password):
        self.web_target = (host, port)
        self.web_password = password
        if self._httpd is not None:
            self._httpd.target_host, self._httpd.target_port = self.web_target

    def control_url(self):
        base = f"http://127.0.0.1:{self.port}"
        return f"{base}/control/{self.web_token}" if self.web_token else base

    def browser_url(self, query):
        base = f"http://127.0.0.1:{self.port}"
        path = f"/session/{self.web_token}" if self.web_token else "/"
        return f"{base}{path}?{query}" if query else f"{base}{path}"

    def stop(self) -> None:
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                pass
            self._httpd = None
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None


def _port_open(host: str, port: int, timeout: float = 0.3) -> bool:
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def _pick_free_tcp_port(preferred: int, host: str = "127.0.0.1", span: int = 30) -> int:
    for cand in range(int(preferred), int(preferred) + max(1, int(span)) + 1):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((host, cand))
            return int(s.getsockname()[1])
        except OSError:
            continue
        finally:
            try:
                s.close()
            except OSError:
                pass
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((host, 0))
        return int(s.getsockname()[1])
    finally:
        s.close()


def _kill_pattern(pattern: str) -> None:
    try:
        subprocess.run(
            ["pkill", "-f", pattern],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass


def _find_novnc_cmd(web_port: int, target_host: str, target_port: int) -> list[str] | None:
    if shutil.which("novnc"):
        return [
            "novnc",
            "--listen", f"0.0.0.0:{web_port}",
            "--target", f"{target_host}:{target_port}",
        ]
    if shutil.which("novnc_proxy"):
        return [
            "novnc_proxy",
            "--listen", str(web_port),
            "--vnc", f"{target_host}:{target_port}",
        ]
    if shutil.which("websockify"):
        for web_dir in ("/usr/share/novnc", "/usr/local/share/novnc"):
            if os.path.isdir(web_dir):
                return [
                    "websockify",
                    "--web", web_dir,
                    str(web_port),
                    f"{target_host}:{target_port}",
                ]
    return None


def _web_replay_result(exit_code: int | None, error: str = "") -> dict:
    """Public run feedback without returning subprocess output or input values."""
    if exit_code is None:
        return {"status": "running", "title": "Workflow is running", "hint": "Leave the target window in place while the workflow runs.", "exit_code": None}
    if exit_code == 0:
        return {"status": "succeeded", "title": "Workflow completed", "hint": "All recorded steps finished. Review the target screen to confirm the expected outcome.", "exit_code": 0}
    if exit_code == 3:
        title = "Screen check needs attention"
        hint = "The workflow stopped at a screen checkpoint. Connect the screen, check the page and popups, and review any submission before retrying."
    elif exit_code == 2:
        title = "Recording could not be started"
        hint = "The recording rejected its run options. Check its compatibility with this version, or choose another workflow."
    elif exit_code < 0 or "aborted by user" in error.lower():
        title = "Workflow stopped"
        hint = "The workflow may have completed some steps. Review the target screen before starting it again."
    elif "modulenotfounderror" in error.lower() or "not installed" in error.lower():
        title = "A required component is missing"
        hint = "Run environment setup in Welcome or VS Code Setup. Re-import the complete collection if its supporting files are missing."
    elif "missing value for credential" in error.lower():
        title = "Workflow input is missing"
        hint = "Fill in the workflow inputs or configure their environment values, then try again."
    elif "connection" in error.lower() or "refused" in error.lower():
        title = "Could not connect to the target"
        hint = "Start the sandbox and check the VNC host, port and password in Welcome or VS Code Setup."
    else:
        title = "Workflow could not complete"
        hint = "Check the target screen and the recording log. Confirm the starting page, inputs and VNC connection before retrying."
    return {"status": "failed", "title": title, "hint": hint, "exit_code": exit_code}


class RecorderGUI:
    def __init__(self, root: tk.Tk, *, base_dir=None, host=DEFAULT_HOST, port=DEFAULT_PORT,
                 password="", speed=DEFAULT_REPLAY_SPEED, scale=1.0, ocr_retries=DEFAULT_OCR_RETRIES, managed=False):
        self.root = root
        self.managed = managed
        self.root.title("Recorder GUI" if managed else "noVNC RPA Recorder")
        self.root.geometry("960x760")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.base_dir = base_dir if base_dir is not None else os.path.dirname(os.path.abspath(__file__))
        self.recorder: Recorder | None = None
        self.proxy: Proxy | None = None
        self.proxy_thread: threading.Thread | None = None
        self.web_procs: dict[str, subprocess.Popen] = {}
        if managed and find_spec("novnc") is not None:
            try:
                from novnc import server_path
            except ImportError:
                server_path = None
        else:
            server_path = None
        self.web_server = RpaWebServer(
            self, novnc_port=0 if server_path else WEB_PORT, listen_port=0 if managed else WRAPPER_PORT,
            web_assets=server_path, web_target=(host, port),
            web_token=secrets.token_urlsafe(32) if server_path else None, web_password=password,
        )
        self.is_recording = False
        self.is_replaying = False
        self._vkbd_pause_lock = threading.Lock()
        self._vkbd_pause_state: dict = {
            "paused": False,
            "action": "idle",
            "reason": "",
            "region_name": "",
            "region": None,
            "var_name": "",
            "cred_type": "",
            "prompt": "",
        }
        self._scripts_cache: list[dict] = []
        self._scripts_cache_ts: float = 0.0
        self._idle_ocr_regions: dict[str, dict] = {}
        self._last_cua_handover: dict | None = None
        self._idle_draft_metadata: dict = normalize_script_metadata()
        self._meta_edited_for_draft: bool = False
        self.selected_script: str = ""
        self.selected_script_info: dict | None = None

        self.var_host = tk.StringVar(value=host)
        self.var_port = tk.StringVar(value=str(port))
        self.var_pass = tk.StringVar(value=password)
        self.var_speed = tk.StringVar(value=str(speed))
        self.var_scale = tk.StringVar(value=str(scale))
        self.var_ocr_retries = tk.StringVar(value=str(ocr_retries))
        self.var_auto_x11 = tk.BooleanVar(value=False)
        self.var_open_viewer = tk.BooleanVar(value=False)
        self.var_script = tk.StringVar(value="")
        self.var_meta_title = tk.StringVar(value="")
        self.var_meta_desc = tk.StringVar(value="")
        self.var_meta_target = tk.StringVar(value="")
        self.var_meta_tags = tk.StringVar(value="")
        self.var_meta_preconds = tk.StringVar(value="")
        self._cred_entries: list[tuple[dict, tk.StringVar, ttk.Entry]] = []

        self._build_ui()
        self.refresh_scripts(select_latest=True)
        try:
            p = self.web_server.start()
            self.log_msg(f"noVNC sidebar toolbar listening: http://localhost:{p}/")
        except Exception as e:
            self.log_msg(f"Failed to start sidebar web server: {e}")
        self._poll()

    # ------ 스크립트 탐색/선택 ------
    def _load_meta_fields(self, meta: dict | None) -> None:
        m = normalize_script_metadata(meta)
        self.var_meta_title.set(m["title"])
        self.var_meta_desc.set(m["description"])
        self.var_meta_target.set(m["target_app"])
        self.var_meta_tags.set(", ".join(m["tags"]))
        self.var_meta_preconds.set(", ".join(m["preconditions"]))
        self._meta_edited_for_draft = False

    def _read_meta_fields(self) -> dict:
        return normalize_script_metadata({
            "title": self.var_meta_title.get(),
            "description": self.var_meta_desc.get(),
            "target_app": self.var_meta_target.get(),
            "tags": self.var_meta_tags.get(),
            "preconditions": self.var_meta_preconds.get(),
        })

    def _set_selected_script(self, py_path: str) -> dict | None:
        cleaned = (py_path or "").strip()
        if not cleaned:
            self.selected_script = ""
            self.selected_script_info = None
            self.var_script.set("")
            if not self.is_recording:
                self._load_meta_fields(self._idle_draft_metadata)
            if hasattr(self, "vars_inner"):
                self._render_script_vars()
            return None
        info = inspect_rpa_script(cleaned, base_dir=self.base_dir)
        self.selected_script = info["path"]
        self.selected_script_info = info
        self.var_script.set(info["path"])
        if not self.is_recording:
            self._load_meta_fields(info)
        if hasattr(self, "cmb_script"):
            vals = list(self.cmb_script["values"] or ())
            if info["path"] not in vals:
                self.cmb_script["values"] = [info["path"], *vals]
        if hasattr(self, "vars_inner"):
            self._render_script_vars()
        return info

    def _render_script_vars(self) -> None:
        prev_vals = {schema["var"]: var.get() for schema, var, _ in self._cred_entries}
        for child in self.vars_inner.winfo_children():
            child.destroy()
        self._cred_entries.clear()

        info = self.selected_script_info
        if info is None:
            if hasattr(self, "lbl_script_info"):
                self.lbl_script_info.config(text="No .py script selected")
            ttk.Label(self.vars_inner, text="Select a .py script to inspect its variables.", foreground="#666").pack(anchor=tk.W)
            return

        creds = info.get("credentials") or []
        vkbds = info.get("virtual_keyboards") or []
        ocrs = info.get("ocr_regions") or []
        res_txt = f" · {info['resolution']}" if info.get("resolution") else ""
        if hasattr(self, "lbl_script_info"):
            self.lbl_script_info.config(
                text=f"{info['name']}{res_txt} · {len(creds)} var(s) · {len(vkbds)} vkbd · {len(ocrs)} ocr"
            )

        if not creds:
            ttk.Label(self.vars_inner, text="No credential variables required for this script.", foreground="#666").pack(anchor=tk.W)
            return

        for idx, item in enumerate(creds):
            vname = item.get("var", "")
            ctype = item.get("type", "secret")
            env_key = item.get("env", f"RPA_VAR_{vname}")
            sv = tk.StringVar(value=prev_vals.get(vname, ""))
            row = ttk.Frame(self.vars_inner)
            row.pack(fill=tk.X, pady=2)
            ttk.Label(row, text=f"[{ctype}] {vname}:", width=22, anchor=tk.W).pack(side=tk.LEFT)
            mask_char = "*" if ctype in ("pw", "pin", "secret", "token", "ocr_expect") else ""
            ent = ttk.Entry(row, textvariable=sv, width=30, show=mask_char)
            ent.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
            ttk.Label(row, text=f"(env: {env_key})", foreground="#666").pack(side=tk.LEFT)
            self._cred_entries.append((item, sv, ent))
            if idx == 0 and not sv.get():
                ent.focus_set()

    def _collect_gui_vars(self) -> tuple[dict[str, str], list[str]]:
        vars_out: dict[str, str] = {}
        missing: list[str] = []
        for item, sv, _ent in self._cred_entries:
            vname = item.get("var", "")
            if not vname:
                continue
            val = sv.get()
            if val != "":
                vars_out[vname] = val
            elif item.get("used_vkbd"):
                # 가상키보드 입력 구간은 리플레이 중 noVNC에서 수동 입력하므로 사전 입력 불필요
                continue
            else:
                env_key = item.get("env", f"RPA_VAR_{vname}")
                if vname not in os.environ and env_key not in os.environ:
                    missing.append(vname)
        return vars_out, missing

    def refresh_scripts(self, select_latest: bool = False) -> list[dict]:
        scripts = discover_rpa_scripts(self.base_dir)
        self._scripts_cache = scripts
        self._scripts_cache_ts = time.monotonic()
        paths = [s["path"] for s in scripts]
        cur = self.var_script.get().strip() or self.selected_script
        if cur and os.path.isfile(cur) and cur not in paths:
            paths = [cur, *paths]
        if hasattr(self, "cmb_script"):
            self.cmb_script["values"] = paths
        if (select_latest or not cur or not os.path.isfile(cur)) and scripts:
            self._set_selected_script(scripts[0]["path"])
        elif cur and os.path.isfile(cur):
            self._set_selected_script(cur)
        return scripts

    def browse_script(self) -> str | None:
        if filedialog is None:
            return None
        cur = self.var_script.get().strip() or self.selected_script
        initial_dir = os.path.dirname(cur) if cur and os.path.isdir(os.path.dirname(cur)) else self.base_dir
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Select Replay Python Script (.py)",
            initialdir=initial_dir,
            filetypes=[("Python Script", "*.py"), ("All Files", "*.*")],
        )
        if path:
            info = self._set_selected_script(path)
            if info:
                self.log_msg(f"Selected replay script: {info['path']}")
                return info["path"]
        return None

    # ------ 사이드바 웹 브리지 API ------
    def get_web_state(self) -> dict:
        if time.monotonic() - self._scripts_cache_ts > 3.0:
            self._scripts_cache = discover_rpa_scripts(self.base_dir)
            self._scripts_cache_ts = time.monotonic()
        sel = self.var_script.get().strip() or self.selected_script
        sel_info = self.selected_script_info
        if sel and (not sel_info or sel_info.get("path") != sel) and os.path.isfile(sel):
            try:
                sel_info = inspect_rpa_script(sel, base_dir=self.base_dir)
            except Exception:
                sel_info = None
        if self.is_recording and self.proxy is not None:
            cur_host, cur_port = self.proxy.server_host, self.proxy.server_port
        else:
            cur_host = self.var_host.get().strip() or DEFAULT_HOST
            try:
                cur_port = int(self.var_port.get().strip() or DEFAULT_PORT)
            except ValueError:
                cur_port = DEFAULT_PORT
        base_extra = {
            "replaying": self.is_replaying,
            "replay_result": getattr(self, "_last_replay_result", None),
            "vkbd_pause": self.web_get_vkbd_pause_state(),
            "cua_handover": dict(self._last_cua_handover) if self._last_cua_handover else None,
            "scripts": self._scripts_cache,
            "selected_script": sel,
            "selected_script_info": sel_info,
            "novnc_port": int(getattr(self.web_server, "novnc_port", WEB_PORT)),
            "target_vnc": f"{cur_host}:{cur_port}",
        }
        if self.recorder is not None:
            snap = self.recorder.get_state_snapshot()
            snap["recording"] = self.is_recording
            snap.update(base_extra)
            return snap
        return {
            "recording": False,
            "closed": True,
            "resolution": [DEFAULT_W, DEFAULT_H],
            "resolution_detected": False,
            "display_scale": float(self.var_scale.get() or 1.0),
            "events_count": 0,
            "active_credential": None,
            "credentials": [],
            "vkbd_regions": [],
            "ocr_regions": list(self._idle_ocr_regions.values()),
            "metadata": dict(self._idle_draft_metadata),
            **base_extra,
        }

    def web_list_scripts(self) -> dict:
        scripts = discover_rpa_scripts(self.base_dir)
        self._scripts_cache = scripts
        self._scripts_cache_ts = time.monotonic()
        return {
            "scripts": scripts,
            "selected_script": self.var_script.get().strip() or self.selected_script,
        }

    def web_get_script_index(self, save: bool = False) -> dict:
        host = self.var_host.get().strip() or DEFAULT_HOST
        try:
            port = int(self.var_port.get().strip() or DEFAULT_PORT)
        except ValueError:
            port = DEFAULT_PORT
        if save:
            _path, idx = save_script_index(self.base_dir, host=host, port=port)
            return idx
        return build_script_index(self.base_dir, host=host, port=port)

    def web_export_script_index(self, output_path: str | None = None) -> dict:
        host = self.var_host.get().strip() or DEFAULT_HOST
        try:
            port = int(self.var_port.get().strip() or DEFAULT_PORT)
        except ValueError:
            port = DEFAULT_PORT
        out_path, idx = save_script_index(self.base_dir, output_path=output_path, host=host, port=port)
        self.root.after(0, lambda p=out_path, n=len(idx.get("scripts", [])): self.log_msg(f"Exported script_index.json ({n} script(s)): {p}"))
        return {"path": out_path, "index": idx}

    def web_save_script_metadata(self, data: dict | None = None) -> dict:
        d = dict(data or {})
        target = str(d.get("target") or d.get("path") or "").strip()
        meta_in = normalize_script_metadata(d)

        if self.recorder is not None and self.is_recording and (not target or target == "__recording__"):
            saved_meta = self.recorder.set_metadata(meta_in)
            self.root.after(0, lambda m=saved_meta: (
                self._load_meta_fields(m),
                self.log_msg(f"Updated active recording metadata: title={m['title']!r}"),
            ))
            return {"mode": "recording", "metadata": saved_meta}

        if not target:
            target = self.var_script.get().strip() or self.selected_script or ""

        if target:
            updated = save_script_metadata(target, meta_in, base_dir=self.base_dir)
            idx_path, idx = save_script_index(self.base_dir)
            self._scripts_cache = discover_rpa_scripts(self.base_dir)
            self._scripts_cache_ts = time.monotonic()

            def apply() -> None:
                if updated["path"] == (self.var_script.get().strip() or self.selected_script):
                    self.selected_script_info = updated
                    self._load_meta_fields(updated)
                self.log_msg(f"Saved metadata for {updated['name']} -> {idx_path}")

            self.root.after(0, apply)
            return {
                "mode": "script",
                "metadata": normalize_script_metadata(updated),
                "script": updated,
                "index_path": idx_path,
                "index": idx,
            }

        self._idle_draft_metadata = meta_in
        self.root.after(0, lambda m=meta_in: (
            self._load_meta_fields(m),
            self.log_msg(f"Saved draft metadata for next recording: title={m['title']!r}"),
        ))
        return {"mode": "draft", "metadata": meta_in}

    def web_select_script(self, py_path: str) -> dict:
        info = inspect_rpa_script(py_path, base_dir=self.base_dir)
        done = threading.Event()
        err: list[Exception] = []

        def apply():
            try:
                self._set_selected_script(info["path"])
                self.log_msg(f"Selected replay script (web): {info['path']}")
            except Exception as exc:
                err.append(exc)
            finally:
                done.set()

        self.root.after(0, apply)
        done.wait(timeout=3.0)
        if err:
            raise err[0]
        return info

    def web_browse_script(self) -> dict:
        done = threading.Event()
        result: dict = {"selected_script": self.selected_script, "canceled": True}

        def pick():
            try:
                chosen = self.browse_script()
                if chosen:
                    result["selected_script"] = chosen
                    result["script"] = self.selected_script_info
                    result["canceled"] = False
            finally:
                done.set()

        self.root.after(0, pick)
        done.wait(timeout=120.0)
        return result

    def _replay_environment(self):
        return os.environ

    def web_start_replay(
        self,
        script_path: str | None = None,
        vars_dict: dict | None = None,
        ocr_retries: int | None = None,
    ) -> dict:
        if self.is_recording:
            raise RuntimeError("Cannot start replay while recording is active.")
        if self.is_replaying:
            raise RuntimeError("Replay is already running.")
        target = (script_path or self.var_script.get().strip() or self.selected_script or "").strip()
        if not target:
            scripts = discover_rpa_scripts(self.base_dir)
            target = scripts[0]["path"] if scripts else ""
        info = inspect_rpa_script(target, base_dir=self.base_dir)
        merged_vars = dict(vars_dict or {})
        missing = []
        environment = self._replay_environment()
        for item in info.get("credentials") or []:
            vname = item.get("var", "")
            if not vname or item.get("used_vkbd"):
                continue
            env_key = item.get("env", f"RPA_VAR_{vname}")
            if (vname not in merged_vars or merged_vars[vname] == "") and vname not in environment and env_key not in environment:
                missing.append(vname)
        if missing:
            raise ValueError(f"Fill in variable value(s) before Replay: {', '.join(missing)}")
        eff_retries = max(0, int(ocr_retries)) if ocr_retries is not None else None
        self.root.after(
            0,
            lambda: self.replay_selected(
                script_path=info["path"],
                vars_dict=merged_vars,
                open_browser=False,
                ocr_retries=eff_retries,
            ),
        )
        return {"script": info["path"], "has_vkbd": bool(info.get("virtual_keyboards")), "ocr_retries": eff_retries}

    def _reset_vkbd_pause_state(self) -> None:
        with self._vkbd_pause_lock:
            self._vkbd_pause_state = {
                "paused": False,
                "action": "idle",
                "reason": "",
                "region_name": "",
                "region": None,
                "var_name": "",
                "cred_type": "",
                "prompt": "",
            }

    def _ensure_interactive_novnc_on_pause(self) -> None:
        try:
            host, port, _password, _speed, _scale = self._get_target()
            if self._ensure_target_vnc(host, port):
                self._restart_novnc(host, port, view_only=False)
        except Exception:
            pass

    def web_get_vkbd_pause_state(self) -> dict:
        with self._vkbd_pause_lock:
            return dict(self._vkbd_pause_state)

    def web_pause_vkbd(self, data: dict | None = None) -> dict:
        d = dict(data or {})
        reason = str(d.get("reason") or "virtual_keyboard")
        region_name = str(d.get("region_name") or "")
        with self._vkbd_pause_lock:
            self._vkbd_pause_state = {
                "paused": True,
                "action": "waiting",
                "reason": reason,
                "region_name": region_name,
                "region": d.get("region"),
                "var_name": str(d.get("var_name") or ""),
                "cred_type": str(d.get("cred_type") or ""),
                "prompt": str(
                    d.get("prompt")
                    or (
                        f"Enter input on virtual keyboard '{region_name}' in noVNC, then click Resume."
                        if reason == "virtual_keyboard"
                        else "Replay paused. Click Resume when ready."
                    )
                ),
            }
            snap = dict(self._vkbd_pause_state)
        if reason == "virtual_keyboard":
            self.root.after(0, self._ensure_interactive_novnc_on_pause)
            self.root.after(
                0,
                lambda rn=region_name: self.log_msg(
                    f"Paused on virtual keyboard '{rn or 'keypad'}' — enter input in noVNC and click Resume."
                ),
            )
        else:
            self.root.after(0, lambda: self.log_msg("Replay paused — click Resume to continue."))
        return snap

    def web_resume_vkbd(self, action: str = "resume") -> dict:
        act = "abort" if str(action).lower() == "abort" else "resume"
        with self._vkbd_pause_lock:
            self._vkbd_pause_state["paused"] = False
            self._vkbd_pause_state["action"] = act
            snap = dict(self._vkbd_pause_state)
        msg = "Replay abort requested." if act == "abort" else "Replay resumed."
        self.root.after(0, lambda: self.log_msg(msg))
        return snap

    def web_ocr_host_info(self) -> dict:
        return inspect_ocr_host()

    def web_ocr_warmup(self, languages=("ko", "en"), device: str = "auto") -> dict:
        res = warmup(tuple(languages), device=device)
        dev = res.get("device", device)
        self.root.after(0, lambda: self.log_msg(f"OCR models ready on {dev}: {list(languages)}"))
        return {"device": dev, "result": res}

    def web_ocr_predict(self, data: dict | None = None) -> dict:
        d = dict(data or {})
        region_name = str(d.get("region_name") or "").strip()
        reg = None
        if region_name:
            if self.recorder and region_name in self.recorder.ocr_regions:
                reg = self.recorder.ocr_regions.get(region_name)
            elif region_name in self._idle_ocr_regions:
                reg = self._idle_ocr_regions.get(region_name)
        langs = tuple(d.get("languages") or (reg or {}).get("languages") or ("ko", "en"))
        dev = str(d.get("device") or (reg or {}).get("device") or "auto")
        min_conf = float(d.get("min_confidence", 0.0))
        bbox = d.get("bbox") or (reg.get("bbox") if reg else None)
        norm_bbox = d.get("norm_bbox") or (reg.get("norm_bbox") if reg else None)
        reg_res = d.get("resolution") or (reg.get("resolution") if reg else None)
        eff_bbox = _resolve_ocr_bbox(bbox=bbox, norm_bbox=norm_bbox, resolution=reg_res)
        img = d.get("image")
        preview_out: dict = {}
        host = str(
            d.get("host")
            or (self.proxy.server_host if (getattr(self, "is_recording", False) and getattr(self, "proxy", None) is not None) else None)
            or self.var_host.get().strip()
            or DEFAULT_HOST
        )
        port = int(
            d.get("port")
            or (self.proxy.server_port if (getattr(self, "is_recording", False) and getattr(self, "proxy", None) is not None) else None)
            or self.var_port.get().strip()
            or DEFAULT_PORT
        )
        if img:
            lines = recognize(img, languages=langs, device=dev, min_confidence=min_conf)
        else:
            password = str(d.get("password") if d.get("password") is not None else self.var_pass.get())
            try:
                lines = ocr_read_vnc_region(
                    host=host,
                    port=port,
                    password=password,
                    bbox=eff_bbox,
                    languages=langs,
                    device=dev,
                    min_confidence=min_conf,
                    preview_out=preview_out,
                )
            except TypeError:
                lines = ocr_read_vnc_region(
                    host=host,
                    port=port,
                    password=password,
                    bbox=eff_bbox,
                    languages=langs,
                    device=dev,
                    min_confidence=min_conf,
                )
        deduped = _dedupe_ocr_lines(lines)
        text_joined = " ".join(str(l.get("text", "")).strip() for l in deduped if str(l.get("text", "")).strip())
        suggested_text = _suggest_ocr_expected_text(deduped, min_confidence=max(min_conf, 0.90))
        tokens = _extract_ocr_word_tokens(deduped)
        best_conf = max((float(l.get("confidence", 0.0)) for l in deduped), default=0.0)
        res = {
            "device": choose_ocr_device(dev),
            "bbox": eff_bbox,
            "lines": deduped,
            "text": text_joined,
            "suggested_text": suggested_text,
            "tokens": tokens,
            "best_confidence": round(best_conf, 4),
            "target_vnc": f"{host}:{port}",
        }
        fb_res = preview_out.get("fb_resolution")
        if fb_res:
            res["fb_resolution"] = fb_res
            csize = d.get("canvas_size")
            if isinstance(csize, (list, tuple)) and len(csize) == 2:
                try:
                    cw, ch = int(csize[0]), int(csize[1])
                    if cw > 0 and ch > 0 and (int(fb_res[0]) != cw or int(fb_res[1]) != ch):
                        res["warning"] = (
                            f"VNC target mismatch: noVNC screen is {cw}x{ch}, but {host}:{port} captured "
                            f"{int(fb_res[0])}x{int(fb_res[1])}. Check Target Host/Port or click Connect Screen."
                        )
                except (TypeError, ValueError):
                    pass
        if preview_out.get("data_url"):
            res["preview_data_url"] = preview_out["data_url"]
        return res

    def web_connect_screen(self, view_only: bool = False) -> dict:
        done = threading.Event()
        err: list[Exception] = []

        def connect():
            try:
                host, port, _password, _speed, _scale = self._get_target()
                if not self.is_recording:
                    if not self._ensure_target_vnc(host, port):
                        raise RuntimeError(f"Cannot reach VNC server ({host}:{port}).")
                    if not self._restart_novnc(host, port, view_only=view_only):
                        raise RuntimeError("Failed to start noVNC.")
            except Exception as exc:
                err.append(exc)
            finally:
                done.set()

        self.root.after(0, connect)
        done.wait(timeout=10.0)
        if err:
            raise err[0]
        return {"connected": True, "novnc_port": self.web_server.novnc_port}

    def web_begin_credential(self, cred_type: str, var_name: str, label: str = "") -> dict:
        if not self.recorder or not self.is_recording:
            raise RuntimeError("Credential input can only be started while recording.")
        res = self.recorder.begin_credential(cred_type, var_name, label)
        self.root.after(0, lambda: self.log_msg(f"Credential input started: [{res['cred_type']}] {res['var_name']}"))
        return res

    def web_end_credential(self) -> dict | None:
        if not self.recorder:
            return None
        res = self.recorder.end_credential()
        if res:
            self.root.after(
                0,
                lambda: self.log_msg(
                    f"Credential input ended: [{res['cred_type']}] {res['var_name']} ({res['key_count']} keys masked)"
                ),
            )
        return res

    def web_add_vkbd_region(
        self, name: str, x: int, y: int, w: int, h: int, nx=None, ny=None, nw=None, nh=None
    ) -> dict:
        if not self.recorder or not self.is_recording:
            raise RuntimeError("Virtual keyboard regions can only be added while recording.")
        reg = self.recorder.add_vkbd_region(name, x, y, w, h, nx, ny, nw, nh)
        self.root.after(0, lambda: self.log_msg(f"Virtual keyboard region saved: {reg['name']} {reg['bbox']}"))
        return reg

    def web_remove_vkbd_region(self, name: str) -> bool:
        if not self.recorder:
            return False
        ok = self.recorder.remove_vkbd_region(name)
        if ok:
            self.root.after(0, lambda: self.log_msg(f"Virtual keyboard region removed: {name}"))
        return ok

    def web_set_cua_handover(self, data: dict | None = None) -> dict:
        payload = dict(data or {})
        payload["handover"] = True
        self._last_cua_handover = payload
        msg = payload.get("prompt") or payload.get("detail") or "OCR check failed -> handed over to CUA."
        self.root.after(0, lambda m=msg: self.log_msg(f"CUA Handover triggered: {m}"))
        return dict(payload)

    def web_clear_cua_handover(self) -> None:
        self._last_cua_handover = None

    def web_add_ocr_region(self, data: dict | None = None) -> dict:
        d = dict(data or {})
        name = str(d.get("name") or "ocr_check")
        x = int(round(float(d.get("x", 0))))
        y = int(round(float(d.get("y", 0))))
        w = max(1, int(round(float(d.get("w", 100)))))
        h = max(1, int(round(float(d.get("h", 40)))))
        expected_text = str(d.get("expected_text") or "")
        raw_var_name = str(d.get("var_name") or "").strip()
        mask_secret = bool(d.get("mask_secret", False))
        if (mask_secret or (raw_var_name and not expected_text)) and raw_var_name and not re.search(r"[A-Za-z0-9]", raw_var_name):
            raise ValueError(
                "Variable Name must contain ASCII letters or numbers (e.g. OCR_USER_NAME). "
                "Enter target/Korean text in 'Expected Text to Verify'."
            )
        min_conf = float(d.get("min_confidence", 0.90))
        eff_retries = max(0, int(d.get("retries", DEFAULT_OCR_RETRIES)))
        langs = tuple(d.get("languages") or ("ko", "en"))
        dev = str(d.get("device") or "auto")
        nx, ny, nw, nh = d.get("nx"), d.get("ny"), d.get("nw"), d.get("nh")

        if self.recorder and self.is_recording:
            reg = self.recorder.add_ocr_region(
                name,
                x,
                y,
                w,
                h,
                expected_text=expected_text,
                var_name=raw_var_name,
                mask_secret=mask_secret,
                min_confidence=min_conf,
                retries=eff_retries,
                languages=langs,
                device=dev,
                nx=nx,
                ny=ny,
                nw=nw,
                nh=nh,
            )
            self.root.after(
                0,
                lambda r=reg: self.log_msg(
                    f"OCR check region saved: {r['name']} {r['bbox']} (min_conf={r['min_confidence']:.2f}, retries={r['retries']})"
                ),
            )
            return reg

        rname = re.sub(r"\s+", "_", name.strip()) or f"ocr_{len(self._idle_ocr_regions) + 1}"
        use_masked = bool(mask_secret or (raw_var_name and not expected_text))
        clean_var = ""
        if use_masked:
            cleaned = re.sub(r"[^A-Za-z0-9_]", "_", raw_var_name or f"OCR_{rname}")
            cleaned = re.sub(r"_+", "_", cleaned).strip("_") or "RPA_OCR_EXPECT"
            if cleaned[0].isdigit():
                cleaned = "VAR_" + cleaned
            clean_var = cleaned
        reg = {
            "name": rname,
            "bbox": [x, y, w, h],
            "norm_bbox": [
                round(float(nx) if nx is not None else x / max(1, DEFAULT_W - 1), 6),
                round(float(ny) if ny is not None else y / max(1, DEFAULT_H - 1), 6),
                round(float(nw) if nw is not None else w / DEFAULT_W, 6),
                round(float(nh) if nh is not None else h / DEFAULT_H, 6),
            ],
            "resolution": [DEFAULT_W, DEFAULT_H],
            "min_confidence": round(min(max(min_conf, 0.0), 1.0), 4),
            "retries": eff_retries,
            "languages": list(langs),
            "device": dev,
            "masked": use_masked,
            "var_name": clean_var,
        }
        if not reg["masked"]:
            reg["expected_text"] = expected_text
        self._idle_ocr_regions[rname] = reg
        self.root.after(
            0,
            lambda r=reg: self.log_msg(f"OCR preview region saved: {r['name']} {r['bbox']} (retries={r['retries']})"),
        )
        return dict(reg)

    def web_update_ocr_region(self, data: dict | None = None) -> dict:
        d = dict(data or {})
        name = str(d.get("name") or "").strip()
        if not name:
            raise ValueError("Region name is required to update.")
        new_name = str(d.get("new_name")).strip() if d.get("new_name") is not None else None
        expected_text = d.get("expected_text")
        raw_var_name = str(d.get("var_name")).strip() if d.get("var_name") is not None else None
        mask_secret = bool(d["mask_secret"]) if "mask_secret" in d else None
        if mask_secret and raw_var_name and not re.search(r"[A-Za-z0-9]", raw_var_name):
            raise ValueError(
                "Variable Name must contain ASCII letters or numbers (e.g. OCR_USER_NAME). "
                "Enter target/Korean text in 'Expected Text'."
            )
        min_conf = float(d["min_confidence"]) if "min_confidence" in d and d["min_confidence"] is not None else None
        eff_retries = max(0, int(d["retries"])) if "retries" in d and d["retries"] is not None else None
        langs = tuple(d["languages"]) if d.get("languages") else None
        dev = str(d["device"]) if d.get("device") else None

        if self.recorder and self.is_recording:
            reg = self.recorder.update_ocr_region(
                name,
                new_name=new_name,
                expected_text=str(expected_text) if expected_text is not None else None,
                var_name=raw_var_name,
                mask_secret=mask_secret,
                min_confidence=min_conf,
                retries=eff_retries,
                languages=langs,
                device=dev,
            )
            self.root.after(
                0,
                lambda r=reg: self.log_msg(
                    f"OCR check region updated: {r['name']} (min_conf={r['min_confidence']:.2f}, retries={r['retries']})"
                ),
            )
            return reg

        rname = re.sub(r"\s+", "_", name)
        target_name = re.sub(r"\s+", "_", new_name) if new_name else rname
        if rname not in self._idle_ocr_regions:
            raise ValueError(f"OCR region '{name}' does not exist yet. Drag an OCR region first.")
        reg = dict(self._idle_ocr_regions[rname])
        if target_name != rname:
            if target_name in self._idle_ocr_regions:
                raise ValueError(f"OCR region '{target_name}' already exists.")
            self._idle_ocr_regions.pop(rname)
            reg["name"] = target_name
        use_masked = bool(reg.get("masked")) if mask_secret is None else bool(mask_secret)
        if min_conf is not None:
            reg["min_confidence"] = round(min(max(min_conf, 0.0), 1.0), 4)
        if eff_retries is not None:
            reg["retries"] = eff_retries
        if langs is not None:
            reg["languages"] = list(langs)
        if dev is not None:
            reg["device"] = dev
        reg["masked"] = use_masked
        if use_masked:
            src_var = reg.get("var_name") or f"OCR_{target_name}" if raw_var_name is None else raw_var_name
            cleaned = re.sub(r"[^A-Za-z0-9_]", "_", src_var or f"OCR_{target_name}")
            cleaned = re.sub(r"_+", "_", cleaned).strip("_") or "RPA_OCR_EXPECT"
            if cleaned[0].isdigit():
                cleaned = "VAR_" + cleaned
            reg["var_name"] = cleaned
            reg.pop("expected_text", None)
        else:
            reg["var_name"] = ""
            if expected_text is not None:
                reg["expected_text"] = str(expected_text)
        self._idle_ocr_regions[target_name] = reg
        return dict(reg)

    def web_remove_ocr_region(self, name: str) -> bool:
        if self.recorder and self.is_recording:
            ok = self.recorder.remove_ocr_region(name)
        else:
            ok = self._idle_ocr_regions.pop(name, None) is not None
        if ok:
            self.root.after(0, lambda: self.log_msg(f"OCR check region removed: {name}"))
        return ok

    def web_verify_ocr(self, data: dict | None = None) -> dict:
        d = dict(data or {})
        region_name = str(d.get("region_name") or "").strip()
        reg = None
        if region_name:
            if self.recorder and region_name in self.recorder.ocr_regions:
                reg = self.recorder.ocr_regions.get(region_name)
            elif region_name in self._idle_ocr_regions:
                reg = self._idle_ocr_regions.get(region_name)
        bbox = d.get("bbox") or (reg.get("bbox") if reg else None)
        norm_bbox = d.get("norm_bbox") or (reg.get("norm_bbox") if reg else None)
        reg_res = d.get("resolution") or (reg.get("resolution") if reg else None)
        min_conf = float(d.get("min_confidence", (reg or {}).get("min_confidence", 0.90)))
        eff_retries = max(0, int(d.get("retries", (reg or {}).get("retries", DEFAULT_OCR_RETRIES))))
        langs = tuple(d.get("languages") or (reg or {}).get("languages") or ("ko", "en"))
        dev = str(d.get("device") or (reg or {}).get("device") or "auto")

        exp_var = str(d.get("expected_var") or (reg.get("var_name") if reg else "") or "").strip()
        is_masked = bool(d.get("mask_secret", (reg or {}).get("masked", bool(exp_var))))
        exp = str(d.get("expected_text") or d.get("expected") or "")
        if not exp and exp_var:
            try:
                exp = resolve_credential(exp_var, cred_type="ocr_expect", vars=d.get("vars"))
            except ValueError:
                exp = ""
        if not exp and reg and reg.get("expected_text"):
            exp = str(reg["expected_text"])
        if not exp:
            if is_masked and exp_var:
                raise ValueError(
                    f"Masked variable '{exp_var}' has no runtime value. "
                    f"Enter a test string in 'Expected Text to Verify' above (not saved to script), "
                    f"or set env RPA_VAR_{exp_var}."
                )
            raise ValueError("Enter expected text in 'Expected Text to Verify' before testing.")

        img = d.get("image")
        host = str(
            d.get("host")
            or (self.proxy.server_host if (getattr(self, "is_recording", False) and getattr(self, "proxy", None) is not None) else None)
            or self.var_host.get().strip()
            or DEFAULT_HOST
        )
        port = int(
            d.get("port")
            or (self.proxy.server_port if (getattr(self, "is_recording", False) and getattr(self, "proxy", None) is not None) else None)
            or self.var_port.get().strip()
            or DEFAULT_PORT
        )
        password = str(d.get("password") if d.get("password") is not None else self.var_pass.get())
        res = verify_ocr_text(
            exp,
            host=host,
            port=port,
            password=password,
            bbox=bbox,
            norm_bbox=norm_bbox,
            resolution=reg_res,
            min_confidence=min_conf,
            retries=eff_retries,
            region_name=region_name,
            expected_var=exp_var or None,
            masked=is_masked,
            languages=langs,
            device=dev,
            image=img,
        )
        verdict = res.get("verdict") or ("PASS" if res.get("passed") else "FAIL")
        conf = float(res.get("confidence", 0.0) or 0.0)
        attempts = res.get("attempts", 1)
        if not res.get("passed") and res.get("cua_handover"):
            self._last_cua_handover = dict(res["cua_handover"])
            self.root.after(
                0,
                lambda: self.log_msg(
                    f"OCR {verdict} (attempts={attempts}/{1 + eff_retries}, conf={conf:.3f}) -> Handed over to CUA"
                ),
            )
        else:
            if res.get("passed"):
                self._last_cua_handover = None
            self.root.after(
                0,
                lambda: self.log_msg(
                    f"OCR {verdict}: region={region_name or 'full'} conf={conf:.3f} (threshold={min_conf:.2f}, attempts={attempts})"
                ),
            )
        return res

    def web_stop_recording(self) -> None:
        self.root.after(0, self.stop_recording)

    def _build_ui(self) -> None:
        cfg = ttk.LabelFrame(self.root, text="Target VNC Server (QEMU / VirtualBox / VMware / x11vnc)", padding=6)
        cfg.pack(fill=tk.X, padx=8, pady=(8, 2))
        ttk.Label(cfg, text="Host:").pack(side=tk.LEFT, padx=(2, 2))
        ttk.Entry(cfg, textvariable=self.var_host, width=15).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(cfg, text="Port:").pack(side=tk.LEFT, padx=(0, 2))
        ttk.Entry(cfg, textvariable=self.var_port, width=6).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(cfg, text="Password:").pack(side=tk.LEFT, padx=(0, 2))
        ttk.Entry(cfg, textvariable=self.var_pass, width=10, show="*").pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(cfg, text="Speed:").pack(side=tk.LEFT, padx=(0, 2))
        ttk.Entry(cfg, textvariable=self.var_speed, width=5).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(cfg, text="Scale:").pack(side=tk.LEFT, padx=(0, 2))
        ttk.Combobox(
            cfg,
            textvariable=self.var_scale,
            values=("1.0", "1.25", "1.5", "2.0"),
            width=5,
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(cfg, text="OCR Retries:").pack(side=tk.LEFT, padx=(0, 2))
        ttk.Entry(cfg, textvariable=self.var_ocr_retries, width=4).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Checkbutton(cfg, text="Auto-start local x11vnc", variable=self.var_auto_x11).pack(side=tk.LEFT)

        scr = ttk.LabelFrame(self.root, text="Replay Script (.py)", padding=6)
        scr.pack(fill=tk.X, padx=8, pady=(4, 2))
        scr_top = ttk.Frame(scr)
        scr_top.pack(fill=tk.X)
        ttk.Label(scr_top, text="Script (.py):").pack(side=tk.LEFT, padx=(2, 4))
        self.cmb_script = ttk.Combobox(scr_top, textvariable=self.var_script, width=62)
        self.cmb_script.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.cmb_script.bind("<<ComboboxSelected>>", self._on_script_combo)
        self.btn_browse = ttk.Button(scr_top, text="📂 Browse .py...", command=self.browse_script)
        self.btn_browse.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_refresh = ttk.Button(scr_top, text="↻ Refresh", command=lambda: self.refresh_scripts(select_latest=False))
        self.btn_refresh.pack(side=tk.LEFT)
        self.lbl_script_info = ttk.Label(scr, text="No .py script selected", foreground="#555")
        self.lbl_script_info.pack(anchor=tk.W, padx=2, pady=(4, 0))

        meta_frm = ttk.LabelFrame(self.root, text="Script Metadata & Index (rpa.script_index.v1)", padding=6)
        meta_frm.pack(fill=tk.X, padx=8, pady=(4, 2))
        meta_row1 = ttk.Frame(meta_frm)
        meta_row1.pack(fill=tk.X, pady=(0, 3))
        ttk.Label(meta_row1, text="Title:").pack(side=tk.LEFT, padx=(2, 4))
        ent_title = ttk.Entry(meta_row1, textvariable=self.var_meta_title, width=36)
        ent_title.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        ttk.Label(meta_row1, text="Target App:").pack(side=tk.LEFT, padx=(0, 4))
        ent_target = ttk.Entry(meta_row1, textvariable=self.var_meta_target, width=26)
        ent_target.pack(side=tk.LEFT, fill=tk.X, expand=True)

        meta_row2 = ttk.Frame(meta_frm)
        meta_row2.pack(fill=tk.X, pady=(0, 3))
        ttk.Label(meta_row2, text="Description:").pack(side=tk.LEFT, padx=(2, 4))
        ent_desc = ttk.Entry(meta_row2, textvariable=self.var_meta_desc)
        ent_desc.pack(side=tk.LEFT, fill=tk.X, expand=True)

        meta_row3 = ttk.Frame(meta_frm)
        meta_row3.pack(fill=tk.X)
        ttk.Label(meta_row3, text="Tags:").pack(side=tk.LEFT, padx=(2, 4))
        ent_tags = ttk.Entry(meta_row3, textvariable=self.var_meta_tags, width=24)
        ent_tags.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        ttk.Label(meta_row3, text="Preconditions:").pack(side=tk.LEFT, padx=(0, 4))
        ent_pre = ttk.Entry(meta_row3, textvariable=self.var_meta_preconds, width=28)
        ent_pre.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.btn_save_meta = ttk.Button(meta_row3, text="💾 Save Metadata", command=self.save_metadata_clicked)
        self.btn_save_meta.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_export_index = ttk.Button(meta_row3, text="Export Index", command=self.export_index_clicked)
        self.btn_export_index.pack(side=tk.LEFT)

        for ent_w in (ent_title, ent_target, ent_desc, ent_tags, ent_pre):
            ent_w.bind("<KeyRelease>", lambda _e: setattr(self, "_meta_edited_for_draft", True))

        self.vars_frame = ttk.LabelFrame(self.root, text="Script Variables (Fill before clicking Replay)", padding=6)
        self.vars_frame.pack(fill=tk.X, padx=8, pady=(4, 2))
        self.vars_inner = ttk.Frame(self.vars_frame)
        self.vars_inner.pack(fill=tk.X)

        bar = ttk.Frame(self.root, padding=8)
        bar.pack(fill=tk.X)
        self.btn_start = ttk.Button(bar, text="● Start Recording", command=self.start_recording)
        self.btn_start.pack(side=tk.LEFT, padx=3)
        self.btn_stop = ttk.Button(bar, text="■ Stop Recording", command=self.stop_recording, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=3)
        self.btn_replay = ttk.Button(bar, text="Replay Selected", command=self.replay_selected)
        self.btn_replay.pack(side=tk.LEFT, padx=3)
        self.btn_pause = ttk.Button(bar, text="Pause", command=self.pause_replay, state=tk.DISABLED)
        self.btn_pause.pack(side=tk.LEFT, padx=3)
        self.btn_resume = ttk.Button(bar, text="Resume", command=self.resume_replay, state=tk.DISABLED)
        self.btn_resume.pack(side=tk.LEFT, padx=3)
        ttk.Checkbutton(bar, text="Open Screen on Replay", variable=self.var_open_viewer).pack(side=tk.LEFT, padx=(4, 4))
        ttk.Separator(bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        self.btn_browser = ttk.Button(
            bar, text="🌐 Connect Screen", command=self.open_novnc_sidebar
        )
        self.btn_browser.pack(side=tk.LEFT, padx=3)
        self.btn_ocr_warmup = ttk.Button(bar, text="Warmup OCR", command=self.warmup_ocr_clicked)
        self.btn_ocr_warmup.pack(side=tk.LEFT, padx=3)
        self.btn_folder = ttk.Button(bar, text="📁 Open Folder", command=self.open_folder)
        self.btn_folder.pack(side=tk.LEFT, padx=3)
        self.btn_reset = ttk.Button(bar, text="⟲ Reset VNC", command=self.reset_vnc)
        self.btn_reset.pack(side=tk.LEFT, padx=3)

        status = ttk.Frame(self.root, padding=(8, 0))
        status.pack(fill=tk.X)
        self.lbl_status = ttk.Label(status, text="Idle", font=("TkDefaultFont", 10, "bold"))
        self.lbl_status.pack(side=tk.LEFT)
        self.lbl_count = ttk.Label(status, text="Events: 0")
        self.lbl_count.pack(side=tk.RIGHT)

        lf = ttk.LabelFrame(self.root, text="Logs", padding=4)
        lf.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.log = scrolledtext.ScrolledText(lf, height=22, state=tk.DISABLED, font=("Consolas", 9))
        self.log.pack(fill=tk.BOTH, expand=True)

    def _on_script_combo(self, _event=None) -> None:
        val = self.var_script.get().strip()
        if val and os.path.isfile(val):
            try:
                info = self._set_selected_script(val)
                if info:
                    self.log_msg(f"Selected replay script: {info['path']}")
            except Exception as e:
                self.log_msg(f"Invalid script selection: {e}")

    def _get_target(self) -> tuple[str, int, str, float, float]:
        host = self.var_host.get().strip() or DEFAULT_HOST
        try:
            port = int(self.var_port.get().strip())
        except ValueError:
            raise ValueError("Port must be an integer.")
        password = self.var_pass.get()
        try:
            speed = float(self.var_speed.get().strip())
            if speed <= 0:
                raise ValueError
        except ValueError:
            raise ValueError("Speed must be greater than 0.")
        try:
            scale = float(self.var_scale.get().strip())
            if scale <= 0:
                raise ValueError
        except ValueError:
            raise ValueError("Scale must be greater than 0.")
        return host, port, password, speed, scale

    def _get_ocr_retries(self) -> int:
        try:
            val = int((self.var_ocr_retries.get() or str(DEFAULT_OCR_RETRIES)).strip())
            if val < 0:
                raise ValueError
            return val
        except ValueError:
            raise ValueError("OCR Retries must be a non-negative integer (>= 0).")

    def log_msg(self, msg: str) -> None:
        self.log.config(state=tk.NORMAL)
        self.log.insert(tk.END, f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}\n")
        self.log.see(tk.END)
        self.log.config(state=tk.DISABLED)
        # GUI logging must never interrupt a recording on legacy Windows codecs.
        if sys.stdout is not None:
            encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
            safe_msg = msg.encode(encoding, errors="backslashreplace").decode(encoding)
            print(safe_msg)

    def _poll(self) -> None:
        if self.is_recording and self.recorder:
            res = f" | {self.recorder.screen_w}x{self.recorder.screen_h}" if self.recorder.resolution_detected else ""
            cred = f" | {self.recorder.active_credential['var_name']}" if self.recorder.active_credential else ""
            self.lbl_count.config(text=f"Events: {len(self.recorder.events)}{res}{cred}")
        elif self.is_replaying:
            vp = self.web_get_vkbd_pause_state()
            is_paused = bool(vp.get("paused"))
            if hasattr(self, "btn_pause"):
                self.btn_pause.config(state=tk.DISABLED if is_paused else tk.NORMAL)
            if hasattr(self, "btn_resume"):
                self.btn_resume.config(state=tk.NORMAL if is_paused else tk.DISABLED)
            if is_paused:
                rn = vp.get("region_name") or "manual"
                self.lbl_status.config(text=f"Paused ({rn})", foreground="orange")
            else:
                self.lbl_status.config(text="Replaying", foreground="blue")
        self.root.after(200, self._poll)

    # ------ VNC 스택 ------
    def _ensure_target_vnc(self, host: str, port: int) -> bool:
        if _port_open(host, port, timeout=0.5):
            return True
        is_local = host in ("127.0.0.1", "localhost", "::1")
        if not is_local or not self.var_auto_x11.get():
            self.log_msg(f"Cannot connect to VNC server ({host}:{port}).")
            return False
        if not shutil.which("x11vnc"):
            self.log_msg("x11vnc is not installed — sudo apt install x11vnc (or start QEMU/VBox/VMware VNC server first)")
            return False
        self.log_msg(f"Starting x11vnc (:{port}, -shared -nopw)")
        try:
            p = subprocess.Popen(
                ["x11vnc", "-localhost", "-nopw", "-rfbport", str(port), "-forever", "-shared", "-quiet"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self.web_procs["x11vnc"] = p
            time.sleep(1.5)
        except Exception as e:
            self.log_msg(f"x11vnc failed: {e}")
            return False
        if not _port_open(host, port, timeout=0.5):
            self.log_msg(f"x11vnc (:{port}) is not responding — check DISPLAY")
            return False
        return True

    def _restart_novnc(self, target_host: str, target_port: int, view_only: bool = False) -> bool:
        if self.web_server.web_assets:
            self.web_server.set_web_target(target_host, target_port, self.var_pass.get())
            self.web_server.start()
            return True
        old = self.web_procs.pop("novnc", None)
        if old:
            try:
                old.terminate()
                old.wait(timeout=3)
            except Exception:
                try:
                    old.kill()
                except Exception:
                    pass
            time.sleep(0.3)
        web_port = WEB_PORT
        if not self.managed and _port_open("127.0.0.1", web_port, timeout=0.2):
            _kill_pattern("novnc")
            _kill_pattern("websockify")
            time.sleep(0.4)
        if _port_open("127.0.0.1", web_port, timeout=0.2):
            web_port = _pick_free_tcp_port(WEB_PORT + 2)
            self.log_msg(f"Port {WEB_PORT} is held by another process; using dedicated noVNC :{web_port} -> {target_host}:{target_port}")
        cmd = _find_novnc_cmd(web_port, target_host, target_port)
        if not cmd:
            self.log_msg("novnc / novnc_proxy / websockify not installed — pip install novnc")
            return False
        if hasattr(self, "web_server") and self.web_server is not None:
            self.web_server.novnc_port = web_port
        mode = "view-only" if view_only else "interactive"
        self.log_msg(f"Starting noVNC (:{web_port} -> {target_host}:{target_port}, {mode})")
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.web_procs["novnc"] = p
            time.sleep(1.5)
        except Exception as e:
            self.log_msg(f"noVNC failed: {e}")
            return False
        return True

    def reset_vnc(self) -> None:
        if self.is_recording:
            self.log_msg("Cannot reset while recording — stop recording first.")
            return
        self.log_msg("Stopping managed VNC/noVNC processes...")
        if not self.managed:
            _kill_pattern("x11vnc")
            _kill_pattern("novnc")
            _kill_pattern("websockify")
        for _, p in list(self.web_procs.items()):
            try:
                p.terminate()
            except Exception:
                pass
        self.web_procs.clear()
        time.sleep(0.8)
        self.log_msg("Reset complete. Close any open browser tabs manually.")

    def save_metadata_clicked(self) -> None:
        meta_in = self._read_meta_fields()
        if self.is_recording and self.recorder is not None:
            saved = self.recorder.set_metadata(meta_in)
            self._meta_edited_for_draft = False
            self.log_msg(f"Saved active recording metadata: title={saved['title']!r}")
            return
        sel = self.var_script.get().strip() or self.selected_script
        if sel and os.path.isfile(sel):
            try:
                updated = save_script_metadata(sel, meta_in, base_dir=self.base_dir)
                self.selected_script_info = updated
                self._load_meta_fields(updated)
                self.refresh_scripts(select_latest=False)
                self.log_msg(f"Saved metadata for {updated['name']} & updated script_index.json")
            except Exception as e:
                self.log_msg(f"Failed to save metadata: {e}")
        else:
            self._idle_draft_metadata = meta_in
            self._meta_edited_for_draft = True
            self.log_msg(f"Draft metadata ready for next recording: title={meta_in['title']!r}")

    def export_index_clicked(self) -> None:
        try:
            res = self.web_export_script_index()
            self.log_msg(f"Saved rpa.script_index.v1 ({len(res['index']['scripts'])} script(s)): {res['path']}")
        except Exception as e:
            self.log_msg(f"Failed to export script_index.json: {e}")

    # ------ 녹화 ------
    def _sidebar_url(self, query: str) -> str:
        return self.web_server.browser_url(query)

    def start_recording(self) -> None:
        if self.is_recording:
            return
        try:
            host, port, _password, _speed, scale = self._get_target()
            if not self._ensure_target_vnc(host, port):
                return
            proxy_port = _pick_free_tcp_port(PROXY_PORT)
            if proxy_port != PROXY_PORT:
                self.log_msg(f"Proxy port {PROXY_PORT} is busy (another VNC/VM?); using :{proxy_port} instead.")
            initial_meta = (
                self._read_meta_fields()
                if (self._meta_edited_for_draft or not self.selected_script)
                else normalize_script_metadata(self._idle_draft_metadata)
            )
            if not initial_meta["title"] and not initial_meta["description"]:
                self._load_meta_fields(initial_meta)
            self.recorder = Recorder(self.base_dir, display_scale=scale, metadata=initial_meta)
            self.proxy = Proxy(self.recorder, proxy_port, host, port)
            self.proxy.bind()
            if not self._restart_novnc("127.0.0.1", proxy_port, view_only=False):
                self.proxy.close_all()
                self.proxy = None
                return
            self.web_server.start()
            self.proxy_thread = threading.Thread(target=self.proxy.serve, daemon=True)
            self.proxy_thread.start()
            time.sleep(0.4)
            webbrowser.open(self._sidebar_url("mode=record"))
            self.is_recording = True
            self.btn_start.config(state=tk.DISABLED)
            self.btn_stop.config(state=tk.NORMAL)
            self.btn_replay.config(state=tk.DISABLED)
            self.lbl_status.config(text="● Recording", foreground="red")
            self.log_msg(f"Recording started: {self.recorder.outdir} (target: {host}:{port})")
            self.log_msg(f"Recording toolbar open on local port {self.web_server.port}.")
        except Exception as e:
            self.log_msg(f"Failed to start recording: {e}")

    def stop_recording(self) -> None:
        if not self.is_recording or not self.proxy or not self.recorder:
            return
        self.lbl_status.config(text="Stopping...", foreground="orange")
        try:
            self.proxy.stop.set()
            self.proxy.close_all()
            if self.proxy_thread:
                self.proxy_thread.join(timeout=3)
            for th in self.proxy.threads:
                th.join(timeout=3)
            info = self.recorder.finalize(extra={
                "resync": self.proxy.resync,
                "pending_bytes_at_stop": self.proxy.pending_bytes_at_stop,
                "unsupported": self.proxy.unsupported,
            })
            if info:
                c_cnt = len(info.get("credentials", []))
                v_cnt = len(info.get("virtual_keyboards", []))
                self.log_msg(
                    f"Saved: {info['dir']} ({info['events']} events, {info['resolution']}, "
                    f"{c_cnt} credentials, {v_cnt} vkbd)"
                )
                saved_py = os.path.join(info["dir"], f"{info['name']}.py")
                self._idle_draft_metadata = normalize_script_metadata()
                self._meta_edited_for_draft = False
                self.is_recording = False
                self.refresh_scripts(select_latest=False)
                if os.path.isfile(saved_py):
                    self._set_selected_script(saved_py)
                if info.get("resync", 0) > 0:
                    self.log_msg(f"Parser resync {info['resync']}x — check unknown types in log")
            else:
                self.log_msg("0 events recorded — directory was not created")
        except Exception as e:
            self.log_msg(f"Error stopping recording: {e}")
        finally:
            self.is_recording = False
            self.recorder = None
            self.proxy = None
            self.proxy_thread = None
            self.btn_start.config(state=tk.NORMAL)
            self.btn_stop.config(state=tk.DISABLED)
            self.btn_replay.config(state=tk.NORMAL)
            self.lbl_status.config(text="Idle", foreground="black")
            self.lbl_count.config(text="Events: 0")

    # ------ 리플레이 ------
    def _find_latest_script(self) -> str | None:
        scripts = discover_rpa_scripts(self.base_dir)
        return scripts[0]["path"] if scripts else None

    def open_novnc_sidebar(self) -> None:
        if self.is_recording:
            self.web_server.start()
            webbrowser.open(self._sidebar_url("mode=record"))
            return
        try:
            host, port, _password, _speed, _scale = self._get_target()
        except ValueError as e:
            messagebox.showerror("Configuration Error", str(e))
            return
        if not self._ensure_target_vnc(host, port):
            return
        if not self._restart_novnc(host, port, view_only=self.is_replaying):
            return
        self.web_server.start()
        url = self._sidebar_url(f"mode={'replay' if self.is_replaying else 'idle'}&connect=1")
        webbrowser.open(url)
        self.log_msg(f"Opened noVNC screen sidebar on local port {self.web_server.port}.")

    def replay_latest(self) -> None:
        self.replay_selected()

    def pause_replay(self) -> None:
        if not self.is_replaying:
            return
        self.web_pause_vkbd({"reason": "manual", "prompt": "Replay paused manually. Click Resume to continue."})

    def resume_replay(self) -> None:
        self.web_resume_vkbd("resume")

    def warmup_ocr_clicked(self) -> None:
        host_info = inspect_ocr_host()
        self.log_msg(f"OCR host probe: recommended={host_info['recommended_device']}, npus={host_info['npus']}, gpus={host_info['cuda_gpus']}")

        def work() -> None:
            try:
                res = warmup(("ko", "en"), device="auto")
                self.root.after(0, lambda: self.log_msg(f"OCR warmup ready on {res['device']}"))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self.log_msg(f"OCR warmup note: {e}"))

        threading.Thread(target=work, daemon=True).start()

    def replay_selected(
        self,
        script_path: str | None = None,
        vars_dict: dict[str, str] | None = None,
        open_browser: bool | None = None,
        ocr_retries: int | None = None,
    ) -> None:
        if self.is_replaying or self.is_recording:
            return
        script = (script_path or self.var_script.get().strip() or self.selected_script or "").strip()
        if not script:
            script = self._find_latest_script() or ""
        if not script or not os.path.isfile(script) or not script.lower().endswith(".py"):
            self._last_replay_result = _web_replay_result(2)
            messagebox.showwarning("Notice", "Select a valid .py replay script or record one first.")
            return
        info = self._set_selected_script(script) or inspect_rpa_script(script, base_dir=self.base_dir)
        has_vkbd = bool(info.get("virtual_keyboards"))

        if vars_dict is None:
            resolved_vars, missing_vars = self._collect_gui_vars()
            if missing_vars:
                for item, _sv, ent in self._cred_entries:
                    if item.get("var") in missing_vars:
                        ent.focus_set()
                        break
                msg = f"Please fill in variable value(s) before Replay: {', '.join(missing_vars)}"
                self._last_replay_result = _web_replay_result(1, "Missing value for credential")
                self.log_msg(f"{msg}")
                messagebox.showwarning("Missing Variables", msg)
                return
        else:
            resolved_vars = {str(k): str(v) for k, v in vars_dict.items() if k and v is not None and v != ""}

        try:
            host, port, password, speed, scale = self._get_target()
            eff_ocr_retries = max(0, int(ocr_retries)) if ocr_retries is not None else self._get_ocr_retries()
        except ValueError as e:
            self._last_replay_result = _web_replay_result(2)
            messagebox.showerror("Configuration Error", str(e))
            return

        should_open_screen = (
            True if (has_vkbd and open_browser is None)
            else (self.var_open_viewer.get() if open_browser is None else bool(open_browser))
        )
        if not self._ensure_target_vnc(host, port):
            self._last_replay_result = _web_replay_result(1, "connection")
            return
        self.web_server.start()
        if has_vkbd or should_open_screen:
            if not self._restart_novnc(host, port, view_only=not has_vkbd):
                self._last_replay_result = _web_replay_result(1)
                return
            if should_open_screen:
                url = self._sidebar_url(f"mode=replay{'&interactive=1' if has_vkbd else ''}&connect=1")
                webbrowser.open(url)

        self._reset_vkbd_pause_state()
        self._last_cua_handover = None
        self._last_replay_result = _web_replay_result(None)
        self.is_replaying = True
        self.btn_replay.config(state=tk.DISABLED)
        self.btn_start.config(state=tk.DISABLED)
        if hasattr(self, "btn_pause"):
            self.btn_pause.config(state=tk.NORMAL)
        if hasattr(self, "btn_resume"):
            self.btn_resume.config(state=tk.DISABLED)
        self.lbl_status.config(text="Replaying", foreground="blue")
        self.log_msg(f"Replaying: {script} ({host}:{port}, {speed}x, scale={scale}, ocr_retries={eff_ocr_retries})")
        if has_vkbd:
            self.log_msg("Interactive noVNC enabled for virtual keyboard pause/resume.")
        elif should_open_screen:
            self.log_msg("Starting replay after opening view-only browser...")
        else:
            self.log_msg("Running direct VNC replay (screen viewer deferred).")

        recorder_file = os.path.abspath(__file__)
        cmd = [
            sys.executable,
            recorder_file,
            "--exec-replay",
            script,
            "--host", host,
            "--port", str(port),
            "--speed", str(speed),
            "--scale", str(scale),
            "--ocr-retries", str(eff_ocr_retries),
        ]
        def run_script() -> None:
            if should_open_screen:
                time.sleep(2.5)
            history_exit = 1
            try:
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                env["VNC_PASSWORD"] = password
                env["RPA_RECORDER_FILE"] = recorder_file
                env["RPA_CONTROL_URL"] = self.web_server.control_url()
                env["RPA_OCR_RETRIES"] = str(eff_ocr_retries)
                env["RPA_REPLAY_VARS_JSON"] = json.dumps(resolved_vars)
                extra_paths = [self.base_dir, os.path.dirname(script)]
                prev_pp = env.get("PYTHONPATH", "")
                if prev_pp:
                    extra_paths.append(prev_pp)
                env["PYTHONPATH"] = os.pathsep.join(extra_paths)
                r = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=900,
                    cwd=os.path.dirname(script),
                    env=env,
                )
                history_exit = r.returncode
                out = (r.stdout or "").strip()
                err = (r.stderr or "").strip()
                self._last_replay_result = _web_replay_result(r.returncode, err)
                if out:
                    self.root.after(0, lambda o=out: self.log_msg(o))
                if r.returncode == 0:
                    self.root.after(0, lambda: self.log_msg("Replay completed"))
                else:
                    for line in err.splitlines():
                        if line.startswith("[CUA_HANDOVER] "):
                            try:
                                ho = json.loads(line[len("[CUA_HANDOVER] "):])
                                self._last_cua_handover = ho
                                self.root.after(0, lambda p=ho.get("prompt", ""): self.log_msg(f"OCR failed -> Handed over to CUA: {p}"))
                            except Exception:
                                pass
                    tail = err[-2000:] if len(err) > 2000 else err
                    self.root.after(0, lambda t=tail: self.log_msg(f"Replay failed (rc={r.returncode}):\n{t}"))
            except Exception as e:
                self._last_replay_result = _web_replay_result(1, str(e))
                self.root.after(0, lambda e=e: self.log_msg(f"Replay error: {e}"))
            finally:
                if any(os.environ.get(key) == "1" for key in ("RPA_UI_MANUAL_HISTORY", "RPA_VSIX_MANUAL_HISTORY")):
                    try:
                        from pipelines import save_run
                        workflow = Path(script).stem
                        save_run(Path(self.base_dir).resolve(), info.get("title") or workflow,
                                 {"workflow": workflow, "exit_code": history_exit}, actor={"kind": "manual"})
                    except (ImportError, OSError, ValueError):
                        self.root.after(0, lambda: self.log_msg("Could not save the manual replay to Run History."))
                self.root.after(0, self._end_replay)

        threading.Thread(target=run_script, daemon=True).start()

    def _end_replay(self) -> None:
        self.is_replaying = False
        self._reset_vkbd_pause_state()
        self.btn_replay.config(state=tk.NORMAL)
        self.btn_start.config(state=tk.NORMAL)
        if hasattr(self, "btn_pause"):
            self.btn_pause.config(state=tk.DISABLED)
        if hasattr(self, "btn_resume"):
            self.btn_resume.config(state=tk.DISABLED)
        self.lbl_status.config(text="Idle", foreground="black")

    # ------ 기타 ------
    def open_folder(self) -> None:
        sel = self.var_script.get().strip() or self.selected_script
        script = sel if (sel and os.path.exists(sel)) else self._find_latest_script()
        target = os.path.dirname(script) if script else self.base_dir
        try:
            subprocess.run(["xdg-open", target])
        except Exception as e:
            self.log_msg(f"Failed to open folder: {e}")

    def _on_close(self) -> None:
        if self.is_recording:
            if not messagebox.askyesno("Confirm", "Recording is in progress. Exit anyway?"):
                return
            self.stop_recording()
        self.web_server.stop()
        for _, p in list(self.web_procs.items()):
            try:
                p.terminate()
                p.wait(timeout=3)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        self.root.destroy()


def _exec_replay_cli(argv: list[str]) -> int:
    global _operator_guard, _operator_interrupted
    if not argv:
        print("Usage: --exec-replay <script.py> [args...]", file=sys.stderr)
        return 2
    script = os.path.abspath(argv[0])
    if not os.path.isfile(script) or not script.lower().endswith(".py"):
        print(f"Valid .py script not found: {argv[0]}", file=sys.stderr)
        return 2
    self_mod = sys.modules[__name__]
    sys.modules.setdefault("gui_recorder", self_mod)
    sys.modules.setdefault("rfb_client", self_mod)
    rec_dir = os.path.dirname(os.path.abspath(__file__))
    scr_dir = os.path.dirname(script)
    for p in (scr_dir, rec_dir):
        if p and p not in sys.path:
            sys.path.insert(0, p)
    sys.argv = [script, *argv[1:]]
    raw_browser_vars = os.environ.pop("RPA_REPLAY_VARS_JSON", "")
    if raw_browser_vars:
        _browser_replay_vars.update(json.loads(raw_browser_vars))
    control_workspace = os.environ.get("RPA_OPERATOR_WORKSPACE")
    if control_workspace:
        from human_control import input_guard, HumanControl, EXIT
        _operator_guard = [control_workspace, os.environ["RPA_OPERATOR_EPOCH"], False]
        _operator_interrupted = False
        try:
            with input_guard(_operator_guard[0], _operator_guard[1]):
                pass
        except HumanControl as exc:
            print(str(exc), file=sys.stderr)
            return EXIT
    try:
        runpy.run_path(script, run_name="__main__")
    except OcrAssertionError as exc:
        if getattr(exc, "handover", None) and not exc.handover.get("_emitted"):
            emit_cua_handover(exc.handover)
        print(str(exc), file=sys.stderr)
        return CUA_HANDOVER_EXIT_CODE
    except SystemExit as exc:
        if _operator_interrupted:
            return 75
        if exc.code is None:
            return 0
        if isinstance(exc.code, int):
            return exc.code
        return 1
    except RuntimeError as exc:
        if _operator_interrupted:
            print(str(exc), file=sys.stderr)
            return 75
        raise
    if _operator_interrupted:
        return 75
    if _operator_guard:
        try:
            with input_guard(_operator_guard[0], _operator_guard[1]):
                pass
        except HumanControl:
            return EXIT
    return 0


def _write_desktop_endpoint(path, gui):
    """Publish the owned recorder endpoint to its desktop launcher only."""
    if not path:
        return
    filename = os.path.abspath(path)
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    payload = {"schema": "rpa.recorder.endpoint.v1", "pid": os.getpid(),
               "base_dir": os.path.abspath(gui.base_dir),
               "host": gui.var_host.get().strip(), "port": int(gui.var_port.get()),
               "web_url": gui.web_server.browser_url("mode=idle&connect=1"),
               "control_url": gui.web_server.control_url()}
    fd, temporary = tempfile.mkstemp(prefix=".recorder-endpoint-", dir=os.path.dirname(filename))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream)
        os.replace(temporary, filename)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _remove_desktop_endpoint(path):
    if not path:
        return
    try:
        with open(path, encoding="utf-8") as stream:
            owned = json.load(stream).get("pid") == os.getpid()
        if owned:
            os.unlink(path)
    except (OSError, ValueError):
        pass


def open_recorder_gui(options=None) -> int:
    if options is not None and find_spec("ocr_runtime") is not None:
        from ocr_runtime import require_ocr
        try:
            device = require_ocr()
        except RuntimeError as exc:
            print(exc, file=sys.stderr)
            return 1
        print(f"OCR runtime ready ({device}).", file=sys.stderr)
    if tk is None:
        print("Recorder GUI requires Tkinter in the selected Python environment.", file=sys.stderr)
        return 1
    try:
        root = tk.Tk()
        if os.environ.get("RPA_DESKTOP_ICON"):
            root.iconphoto(True, tk.PhotoImage(master=root, file=os.environ["RPA_DESKTOP_ICON"]))
        if os.environ.get("RPA_DESKTOP_UI_LANGUAGE") == "en":
            root.tk.call("::msgcat::mclocale", "en")
    except tk.TclError as exc:
        print(f"Recorder GUI requires a graphical display on the VS Code extension host: {exc}", file=sys.stderr)
        return 1
    if options is None:
        if find_spec("novnc") is None and not any(shutil.which(name) for name in ("novnc", "novnc_proxy", "websockify")):
            print("Warning: noVNC not installed — pip install novnc")
        RecorderGUI(root)
    else:
        controlled = getattr(options, "desktop_controls", False)
        if controlled:
            root.withdraw()
        gui = RecorderGUI(root, base_dir=options.base_dir, host=options.host, port=options.port,
                          password=os.environ.get("VNC_PASSWORD", ""), speed=options.speed, scale=options.scale,
                          ocr_retries=options.ocr_retries, managed=True)
        if controlled:
            _write_desktop_endpoint(getattr(options, "endpoint_file", None), gui)
            last_welcome_password = None

            def show_view(command):
                nonlocal last_welcome_password
                same_target = (gui.var_host.get().strip(), gui.var_port.get().strip()) == (options.host, str(options.port))
                if same_target and command["password"] != last_welcome_password:
                    gui.var_pass.set(command["password"])
                    gui.web_server.web_password = command["password"]
                    last_welcome_password = command["password"]
                _write_desktop_endpoint(getattr(options, "endpoint_file", None), gui)
                if command["view"] == "gui":
                    root.deiconify()
                    root.lift()
                    root.focus_force()
                    return
                if not gui.web_server.web_assets:
                    root.deiconify()
                    messagebox.showerror("Web UI", "Install noVNC using Set Up Environment.", parent=root)
                    return
                if not gui.is_recording and not gui.is_replaying:
                    host, port, password, _, _ = gui._get_target()
                    gui.web_server.set_web_target(host, port, password)
                gui.web_server.start()
                mode = "record" if gui.is_recording else "replay" if gui.is_replaying else "idle"
                if not webbrowser.open(gui._sidebar_url(f"mode={mode}&connect=1")):
                    root.deiconify()
                    messagebox.showerror("Web UI", "Could not open the default browser.", parent=root)

            def receive_views():
                with os.fdopen(os.dup(sys.stdin.fileno()), "r", encoding="utf-8") as commands:
                    for line in commands:
                        root.after(0, show_view, json.loads(line))
                # Keep an active recorder accessible after Welcome closes.
                root.after(0, root.deiconify)

            threading.Thread(target=receive_views, daemon=True).start()
    try:
        root.mainloop()
    finally:
        _remove_desktop_endpoint(getattr(options, "endpoint_file", None))
    return 0


def main() -> None:
    if len(sys.argv) >= 2 and sys.argv[1] == "--exec-replay":
        sys.exit(_exec_replay_cli(sys.argv[2:]))

    if len(sys.argv) >= 2 and sys.argv[1] == "--gui":
        ap = argparse.ArgumentParser(description="Open Recorder GUI")
        ap.add_argument("--desktop-controls", action="store_true", help=argparse.SUPPRESS)
        ap.add_argument("--endpoint-file", default="", help=argparse.SUPPRESS)
        ap.add_argument("--base-dir", required=True)
        ap.add_argument("--host", default=DEFAULT_HOST)
        ap.add_argument("--port", type=int, default=DEFAULT_PORT)
        ap.add_argument("--speed", type=float, default=DEFAULT_REPLAY_SPEED)
        ap.add_argument("--scale", type=float, default=1.0)
        ap.add_argument("--ocr-retries", type=int, default=DEFAULT_OCR_RETRIES)
        options = ap.parse_args(sys.argv[2:])
        options.base_dir = os.path.abspath(options.base_dir)
        if not os.path.isdir(options.base_dir):
            ap.error("base directory must be an existing recordings folder")
        sys.exit(open_recorder_gui(options))

    cli_flags = ("--ocr-host-info", "--ocr-warmup", "--ocr", "--export-index", "--set-meta")
    if any(flag in sys.argv[1:] for flag in cli_flags):
        ap = argparse.ArgumentParser(description="noVNC RPA Recorder / OCR / Index CLI")
        ap.add_argument("--ocr-host-info", action="store_true")
        ap.add_argument("--ocr-warmup", action="store_true")
        ap.add_argument("--ocr", dest="ocr_image", default="")
        ap.add_argument("--languages", default="ko,en")
        ap.add_argument("--device", default="auto")
        ap.add_argument("--export-index", action="store_true")
        ap.add_argument("--set-meta", dest="set_meta_script", default="")
        ap.add_argument("--base-dir", default=os.path.dirname(os.path.abspath(__file__)))
        ap.add_argument("--title", default="")
        ap.add_argument("--description", default="")
        ap.add_argument("--target-app", default="")
        ap.add_argument("--tags", default="")
        ap.add_argument("--preconditions", default="")
        ap.add_argument("--output", default="")
        args = ap.parse_args(sys.argv[1:])
        langs = tuple(s.strip() for s in args.languages.split(",") if s.strip()) or ("ko", "en")
        if args.set_meta_script:
            updated = save_script_metadata(
                args.set_meta_script,
                {
                    "title": args.title,
                    "description": args.description,
                    "target_app": args.target_app,
                    "tags": args.tags,
                    "preconditions": args.preconditions,
                },
                base_dir=args.base_dir,
            )
            out_data: dict = {"script": updated}
            if args.export_index:
                idx_file, idx_payload = save_script_index(args.base_dir, output_path=(args.output or None))
                out_data["index_path"] = idx_file
                out_data["index"] = idx_payload
        elif args.export_index:
            idx_file, idx_payload = save_script_index(args.base_dir, output_path=(args.output or None))
            out_data = idx_payload
            if not args.output:
                # script_index.json saved at <base_dir>/script_index.json and printed to stdout
                pass
        elif args.ocr_host_info:
            out_data = inspect_ocr_host()
        elif args.ocr_warmup:
            out_data = warmup(langs, device=args.device)
        else:
            out_data = {"device": choose_ocr_device(args.device), "lines": recognize(args.ocr_image, languages=langs, device=args.device)}
        encoded = json.dumps(out_data, ensure_ascii=False, indent=2)
        if args.output and not args.export_index:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(encoded)
        else:
            print(encoded)
        sys.exit(0)

    sys.exit(open_recorder_gui())


if __name__ == "__main__":
    main()
