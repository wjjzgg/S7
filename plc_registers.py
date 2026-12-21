"""PLC 寄存器读写函数库（业务层）。

职责边界：
  plc_client.py     —— S7 通讯底层（连接、字节读写）
  plc_registers.py  —— 本文件：地址映射 + 通用读写函数
  ac1_cycle_enable.py / ac3_cycle_enable.py    —— 测试脚本：仅做函数调用

通用函数（寄存器编号由用户自定义传入）：
  read_word(plc, 100)      -> MW100     单字 WORD
  write_word(plc, 100, v)  -> MW100
  read_dword(plc, 100)     -> MD100     双字 DWORD
  write_dword(plc, 100, v) -> MD100
  read_bool(plc, 0, 1)     -> M0.1      布尔
  write_bool(plc, 0, 1, v) -> M0.1

地址规则：西门子 M 区编号即字节偏移（MW100/MD100 都从 MB100 起），
         Mx.y 中 x 为字节号、y 为位号（0-7）。
"""

from __future__ import annotations

import time

from plc_client import PlcClient

# ---------- AC1 地址映射（OB1 MOVE 程序）----------
MW0, MW2, MW4, MW6 = 0, 2, 4, 6
IW0, IW2 = 0, 2
QW0, QW2 = 0, 2

# ---------- AC3 地址映射（块接口截图）----------
# 双字 MD：ModePos=100, Position=110, Velocity=120, OverV=130,
#          OverAcc=140, OverDec=150, ConfigEPos=160,
#          ActVelocity=170, ActPosition=180, ActMode=190
# 布尔 M：EnableAxis=M0.0, Cancel=M0.1, IntermediateStop=M0.2,
#         Positive=M0.3, Negative=M0.4, Jog1=M0.5, Jog2=M0.6,
#         FlyRef=M1.0, AckError=M1.1, ExecuteMode=M1.2


# ==================== 通用读写函数（用户自定义寄存器）====================

def read_word(plc: PlcClient, reg: int) -> int:
    """读单字 MW。reg: 寄存器编号(字节偏移)，如 100 -> MW100。"""
    return plc.read_m_word(reg)


def write_word(plc: PlcClient, reg: int, value: int) -> None:
    """写单字 MW。reg: 寄存器编号，如 100 -> MW100。"""
    plc.write_m_word(reg, value)


def read_dword(plc: PlcClient, reg: int) -> int:
    """读双字 MD。reg: 寄存器编号，如 100 -> MD100。"""
    return plc.read_m_dword(reg)


def write_dword(plc: PlcClient, reg: int, value: int) -> None:
    """写双字 MD。reg: 寄存器编号，如 100 -> MD100。"""
    plc.write_m_dword(reg, value)


def read_bool(plc: PlcClient, byte: int, bit: int) -> bool:
    """读布尔 Mx.y。byte: 字节号，bit: 位号(0-7)，如 (0,1) -> M0.1。"""
    if not 0 <= bit <= 7:
        raise ValueError("位号必须在 0-7")
    return plc.read_m_bit(byte, bit)


def write_bool(plc: PlcClient, byte: int, bit: int, value: bool) -> None:
    """写布尔 Mx.y。byte: 字节号，bit: 位号(0-7)，如 (0,1) -> M0.1。"""
    if not 0 <= bit <= 7:
        raise ValueError("位号必须在 0-7")
    plc.write_m_bit(byte, bit, bool(value))


# ==================== 数值解析工具 ====================

def parse_word(raw: str) -> int:
    """解析 WORD 输入：支持 16#0340 / 0x340 / 十进制。"""
    raw = raw.strip()
    if raw.lower().startswith("16#"):
        value = int(raw[3:], 16)
    elif raw.lower().startswith("0x"):
        value = int(raw, 16)
    else:
        value = int(raw, 10)
    if not 0 <= value <= 0xFFFF:
        raise ValueError("超出 WORD 范围 (0-65535)")
    return value


def parse_dword(raw: str) -> int:
    """解析 DWORD 输入：支持 16# / 0x / 十进制。"""
    raw = raw.strip()
    if raw.lower().startswith("16#"):
        value = int(raw[3:], 16)
    elif raw.lower().startswith("0x"):
        value = int(raw, 16)
    else:
        value = int(raw, 10)
    if not 0 <= value <= 0xFFFFFFFF:
        raise ValueError("超出 DWORD 范围 (0-4294967295)")
    return value


def parse_bool(raw: str) -> bool:
    """解析布尔输入：1/0/true/false/yes/no。"""
    value = raw.strip().lower()
    if value in {"1", "true", "yes", "y", "on"}:
        return True
    if value in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError("布尔值须为 1/0 或 true/false")


# ==================== AC1 快捷函数（内部调用通用函数）====================

def read_all(plc: PlcClient) -> dict[str, int]:
    """读取 AC1 全部寄存器，返回 WORD 无符号值。"""
    return {
        "MW0": read_word(plc, MW0),
        "MW2": read_word(plc, MW2),
        "MW4": read_word(plc, MW4),
        "MW6": read_word(plc, MW6),
        "IW0": plc.read_i_word(IW0),
        "IW2": plc.read_i_word(IW2),
        "QW0": plc.read_q_word(QW0),
        "QW2": plc.read_q_word(QW2),
    }


def print_status(plc: PlcClient) -> None:
    """读取并打印当前寄存器状态。"""
    values = read_all(plc)
    print("\n--- 寄存器状态 (WORD / 十六进制) ---")
    for name, value in values.items():
        print(f"  {name:4s} = {value:6d}   (16#{value:04X})")


def write_mw0(plc: PlcClient, value: int) -> None:
    """写 MW0（控制字1，经 PLC 程序段1 -> QW0）。"""
    write_word(plc, MW0, value)


def write_mw2(plc: PlcClient, value: int) -> None:
    """写 MW2（控制字2，经 PLC 程序段1 -> QW2）。"""
    write_word(plc, MW2, value)


def write_qw0(plc: PlcClient, value: int) -> None:
    """直接写物理输出字 QW0。"""
    plc.write_q_word(QW0, value)


def write_qw2(plc: PlcClient, value: int) -> None:
    """直接写物理输出字 QW2。"""
    plc.write_q_word(QW2, value)


def print_header(ip: str) -> None:
    """打印脚本头部信息。"""
    print("=" * 56)
    print(f" AC1 寄存器读写脚本   目标 PLC: {ip}")
    print(" 程序段1: MW0 -> QW0    MW2 -> QW2")
    print(" 程序段2: IW0 -> MW4    IW2 -> MW6")
    print("=" * 56)


# ==================== AC3 地址常量与状态函数 ====================

MODE_POS = 100
POSITION = 110
VELOCITY = 120
OVER_V = 130
OVER_ACC = 140
OVER_DEC = 150
CONFIG_EPOS = 160
ACT_VELOCITY = 170
ACT_POSITION = 180
ACT_MODE = 190

AC3_DWORDS = [
    ("ModePos", MODE_POS), ("Position", POSITION), ("Velocity", VELOCITY),
    ("OverV", OVER_V), ("OverAcc", OVER_ACC), ("OverDec", OVER_DEC),
    ("ConfigEPos", CONFIG_EPOS), ("ActVelocity", ACT_VELOCITY),
    ("ActPosition", ACT_POSITION), ("ActMode", ACT_MODE),
]

AC3_BITS = [
    ("EnableAxis", 0, 0), ("CancelTraversing", 0, 1), ("IntermediateStop", 0, 2),
    ("Positive", 0, 3), ("Negative", 0, 4), ("Jog1", 0, 5), ("Jog2", 0, 6),
    ("FlyRef", 1, 0), ("AckError", 1, 1), ("ExecuteMode", 1, 2),
]


def print_ac3_status(plc: PlcClient) -> None:
    """打印 AC3 块接口的双字与布尔状态。"""
    print("\n--- AC3 双字 (MD) ---")
    for name, addr in AC3_DWORDS:
        value = read_dword(plc, addr)
        print(f"  MD{addr:<4d} {name:12s} = {value:10d}  (16#{value:08X})")
    print("\n--- AC3 布尔 (M) ---")
    for name, byte, bit in AC3_BITS:
        print(f"  M{byte}.{bit}  {name:18s} = {read_bool(plc, byte, bit)}")





def cycle_enable_word(plc: PlcClient, reg: int, cycles: int = 5,
                      step_sec: float = 1.0) -> None:
    """反复上下使能：向 MWreg 依次写入 0-6-7-F（上使能）、F-6（下使能）。

    reg:       目标字寄存器编号，如 0 -> MW0
    cycles:    循环次数
    step_sec:  每步之间的延时秒数
    """
    up = (0x0, 0x6, 0x7, 0xF)    # 上使能序列
    down = (0xF, 0x6)            # 下使能序列
    for i in range(1, cycles + 1):
        print(f"--- 第 {i}/{cycles} 轮：上使能 ---")
        for value in up:
            write_word(plc, reg, value)
            print(f"  MW{reg} = 16#{value:04X} (上使能)")
            time.sleep(step_sec)
        print(f"--- 第 {i}/{cycles} 轮：下使能 ---")
        for value in down:
            write_word(plc, reg, value)
            print(f"  MW{reg} = 16#{value:04X} (下使能)")
            time.sleep(step_sec)
    write_word(plc, reg, 0x0)
    print(f"反复上下使能完成，共 {cycles} 轮，MW{reg} 已归零")


def run_interactive(plc: PlcClient) -> None:
    """交互菜单：仅调用本模块的函数。"""
    while True:
        print("\n  --- AC1 快捷操作 ---")
        print("  1) 读取全部寄存器")
        print("  2) 写 MW0 (控制字1 -> QW0)")
        print("  3) 写 MW2 (控制字2 -> QW2)")
        print("  4) 直接写 QW0")
        print("  5) 直接写 QW2")
        print("  6) 连续监控 (Ctrl+C 停止)")
        print("  --- 自定义寄存器读写 ---")
        print("  7) 读单字 MWn")
        print("  8) 写单字 MWn")
        print("  9) 读双字 MDn")
        print("  a) 写双字 MDn")
        print("  b) 读布尔 Mn.y")
        print("  c) 写布尔 Mn.y")
        print("  0) 退出")
        choice = input("请选择: ").strip().lower()

        if choice == "0":
            break
        if choice == "1":
            print_status(plc)
        elif choice in {"2", "3", "4", "5"}:
            try:
                value = parse_word(input("输入 WORD 值 (如 16#0340 或 832): "))
            except ValueError as exc:
                print(f"错误：{exc}")
                continue
            if choice == "2":
                write_mw0(plc, value)
            elif choice == "3":
                write_mw2(plc, value)
            elif choice == "4":
                write_qw0(plc, value)
            elif choice == "5":
                write_qw2(plc, value)
            print(f"已写入 {value} (16#{value:04X})")
            time.sleep(0.2)
            print_status(plc)
        elif choice == "6":
            print("开始连续监控，Ctrl+C 停止...")
            try:
                while True:
                    print_status(plc)
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n监控已停止")
        elif choice in {"7", "8", "9", "a", "b", "c"}:
            try:
                if choice in {"7", "8"}:
                    reg = int(input("输入 MW 编号 (如 100): "))
                    if choice == "7":
                        print(f"MW{reg} = {read_word(plc, reg)} (16#{read_word(plc, reg):04X})")
                    else:
                        value = parse_word(input("输入 WORD 值: "))
                        write_word(plc, reg, value)
                        print(f"已写 MW{reg} = {value}")
                elif choice in {"9", "a"}:
                    reg = int(input("输入 MD 编号 (如 100): "))
                    if choice == "9":
                        print(f"MD{reg} = {read_dword(plc, reg)} (16#{read_dword(plc, reg):08X})")
                    else:
                        value = parse_dword(input("输入 DWORD 值: "))
                        write_dword(plc, reg, value)
                        print(f"已写 MD{reg} = {value}")
                else:
                    byte = int(input("输入 M 字节号 (如 0): "))
                    bit = int(input("输入位号 0-7 (如 1): "))
                    if choice == "b":
                        print(f"M{byte}.{bit} = {read_bool(plc, byte, bit)}")
                    else:
                        value = parse_bool(input("输入 true/false 或 1/0: "))
                        write_bool(plc, byte, bit, value)
                        print(f"已写 M{byte}.{bit} = {value}")
            except ValueError as exc:
                print(f"错误：{exc}")
        else:
            print("无效选择，请重新输入")
