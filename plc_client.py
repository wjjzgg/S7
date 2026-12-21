"""S7-1500 PLC 通讯封装（基于 python-snap7 3.x，导入名为 s7）。

使用前须在 TIA Portal 中完成：
  1. CPU 属性 → 保护 → 勾选"允许 PUT/GET 通信访问"
  2. 访问的 DB 块 → 属性 → 取消"优化块访问"
  3. 编译并下载到 PLC
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

from s7 import Area, Client
from s7.util import get_dword, get_uint, set_dword, set_uint

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PlcConfig:
    """连接参数与地址映射。按现场实际修改。"""

    ip: str = "192.168.0.1"
    rack: int = 0
    slot: int = 0          # S7-1500 通常为 0；连不上时可试 1 或 2
    tcp_port: int = 102
    retry: int = 3
    retry_delay: float = 1.0

    # 控制地址（DB1，必须为非优化块）
    db_number: int = 1
    ctrl_bit_byte: int = 0      # DB1.DBX0.0 —— 启动/停止命令
    ctrl_bit_no: int = 0
    setpoint_offset: int = 2    # DB1.DBW2 —— 设定值 (INT)
    feedback_offset: int = 4    # DB1.DBW4 —— 反馈值 (INT)
    speed_offset: int = 6       # DB1.DBD6 —— 速度设定 (REAL)


class PlcClient:
    """带重试与断线重连的 S7 客户端。"""

    def __init__(self, config: PlcConfig | None = None) -> None:
        self.config = config or PlcConfig()
        self._client = Client()

    def __enter__(self) -> "PlcClient":
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.disconnect()

    def connect(self) -> None:
        cfg = self.config
        last_error: Exception | None = None
        for attempt in range(1, cfg.retry + 1):
            try:
                self._client.connect(cfg.ip, cfg.rack, cfg.slot, cfg.tcp_port)
                logger.info("已连接 PLC %s (rack=%d, slot=%d)", cfg.ip, cfg.rack, cfg.slot)
                return
            except Exception as exc:  # noqa: BLE001 —— 记录原因后重试
                last_error = exc
                logger.warning("连接失败 %d/%d: %s", attempt, cfg.retry, exc)
                if attempt < cfg.retry:
                    time.sleep(cfg.retry_delay)
        raise ConnectionError(
            f"无法连接 PLC {cfg.ip}（rack={cfg.rack}, slot={cfg.slot}）: {last_error}"
        ) from last_error

    def disconnect(self) -> None:
        try:
            self._client.disconnect()
            logger.info("已断开 PLC 连接")
        except Exception:
            logger.exception("断开连接时发生错误")

    def _ensure_connected(self) -> None:
        if not self._client.get_connected():
            self.connect()

    # ---------- DB 位控制 ----------
    def read_bit(self, byte_offset: int, bit_offset: int, db_number: int | None = None) -> bool:
        self._ensure_connected()
        return self._client.db_read_bool(db_number or self.config.db_number, byte_offset, bit_offset)

    def write_bit(self, byte_offset: int, bit_offset: int, value: bool,
                  db_number: int | None = None) -> None:
        self._ensure_connected()
        self._client.db_write_bool(db_number or self.config.db_number,
                                   byte_offset, bit_offset, value)

    # ---------- DB 数值 ----------
    def read_int(self, offset: int, db_number: int | None = None) -> int:
        self._ensure_connected()
        return self._client.db_read_int(db_number or self.config.db_number, offset)

    def write_int(self, offset: int, value: int, db_number: int | None = None) -> None:
        self._ensure_connected()
        self._client.db_write_int(db_number or self.config.db_number, offset, value)

    def read_real(self, offset: int, db_number: int | None = None) -> float:
        self._ensure_connected()
        return self._client.db_read_real(db_number or self.config.db_number, offset)

    def write_real(self, offset: int, value: float, db_number: int | None = None) -> None:
        self._ensure_connected()
        self._client.db_write_real(db_number or self.config.db_number, offset, value)

    # ---------- M 区位存储器 ----------
    def read_m_bit(self, byte_offset: int, bit_offset: int) -> bool:
        self._ensure_connected()
        data = self._client.mb_read(byte_offset, 1)
        return bool(data[0] & (1 << bit_offset))

    def write_m_bit(self, byte_offset: int, bit_offset: int, value: bool) -> None:
        self._ensure_connected()
        data = self._client.mb_read(byte_offset, 1)
        if value:
            data[0] = data[0] | (1 << bit_offset)
        else:
            data[0] = data[0] & (~(1 << bit_offset) & 0xFF)
        self._client.mb_write(byte_offset, 1, data)

    # ---------- M 区字 (MW) ----------
    def read_m_word(self, offset: int) -> int:
        """读取 MW（WORD，无符号），offset 为字节偏移。"""
        self._ensure_connected()
        return get_uint(self._client.mb_read(offset, 2), 0)

    def write_m_word(self, offset: int, value: int) -> None:
        """写入 MW（WORD），offset 为字节偏移。"""
        self._ensure_connected()
        data = bytearray(2)
        set_uint(data, 0, value & 0xFFFF)
        self._client.mb_write(offset, 2, data)

    # ---------- 输入字 (IW) / 输出字 (QW) ----------
    def read_i_word(self, offset: int) -> int:
        """读取物理输入字 IW（WORD），offset 为字节偏移。"""
        self._ensure_connected()
        return get_uint(self._client.read_area(Area.PE, 0, offset, 2), 0)

    def read_q_word(self, offset: int) -> int:
        """读取输出字 QW（WORD），offset 为字节偏移。"""
        self._ensure_connected()
        return get_uint(self._client.read_area(Area.PA, 0, offset, 2), 0)

    def write_q_word(self, offset: int, value: int) -> None:
        """写入物理输出字 QW（WORD），offset 为字节偏移。"""
        self._ensure_connected()
        data = bytearray(2)
        set_uint(data, 0, value & 0xFFFF)
        self._client.write_area(Area.PA, 0, offset, data)

    # ---------- M 区双字 (MD) ----------
    def read_m_dword(self, offset: int) -> int:
        """读取 MD（DWORD，无符号），offset 为字节偏移（如 MD100 传 100）。"""
        self._ensure_connected()
        return get_dword(self._client.mb_read(offset, 4), 0)

    def write_m_dword(self, offset: int, value: int) -> None:
        """写入 MD（DWORD），offset 为字节偏移。"""
        self._ensure_connected()
        data = bytearray(4)
        set_dword(data, 0, value & 0xFFFFFFFF)
        self._client.mb_write(offset, 4, data)
