"""AC1 脚本：读写 S7-1500 的 MW / IW / QW 寄存器。

地址映射（对应 TIA Portal OB1 中的 MOVE 程序）：
  程序段1：MW0 -> QW0 , MW2 -> QW2   （内部字 -> 物理输出）
  程序段2：IW0 -> MW4 , IW2 -> MW6   （物理输入 -> 内部字）

运行：python ac1.py
"""

from __future__ import annotations

import logging
import time

from plc_client import PlcClient, PlcConfig

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)

# ---------- 地址映射（字节偏移，WORD 占 2 字节）----------
MW0 = 0  # 控制字 1 -> QW0
MW2 = 2  # 控制字 2 -> QW2
MW4 = 4  # 输入字 1 镜像（IW0）
MW6 = 6  # 输入字 2 镜像（IW2）
IW0 = 0  # 物理输入字 1
IW2 = 2  # 物理输入字 2
QW0 = 0  # 物理输出字 1
QW2 = 2  # 物理输出字 2


def read_all(plc: PlcClient) -> dict[str, int]:
    """读取全部寄存器，返回 WORD 无符号值。"""
    return {
        "MW0": plc.read_m_word(MW0),
        "MW2": plc.read_m_word(MW2),
        "MW4": plc.read_m_word(MW4),  # IW0 镜像
        "MW6": plc.read_m_word(MW6),  # IW2 镜像
        "IW0": plc.read_i_word(IW0),
        "IW2": plc.read_i_word(IW2),
        "QW0": plc.read_q_word(QW0),
        "QW2": plc.read_q_word(QW2),
    }


def print_status(plc: PlcClient) -> None:
    """打印当前寄存器状态。"""
    values = read_all(plc)
    print("\n--- 寄存器状态 (WORD / 十六进制) ---")
    for name, value in values.items():
        print(f"  {name:4s} = {value:6d}   (16#{value:04X})")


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


def run() -> None:
    cfg = PlcConfig()

    print("=" * 56)
    print(f" AC1 寄存器读写脚本   目标 PLC: {cfg.ip}")
    print(" 程序段1: MW0 -> QW0    MW2 -> QW2")
    print(" 程序段2: IW0 -> MW4    IW2 -> MW6")
    print("=" * 56)

    try:
        with PlcClient(cfg) as plc:
            print("连接成功。\n")
            while True:
                print("  1) 读取全部寄存器")
                print("  2) 写 MW0 (控制字1 -> QW0)")
                print("  3) 写 MW2 (控制字2 -> QW2)")
                print("  4) 直接写 QW0")
                print("  5) 直接写 QW2")
                print("  6) 连续监控 (Ctrl+C 停止)")
                print("  0) 退出")
                choice = input("请选择: ").strip()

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
                        plc.write_m_word(MW0, value)
                    elif choice == "3":
                        plc.write_m_word(MW2, value)
                    elif choice == "4":
                        plc.write_q_word(QW0, value)
                    elif choice == "5":
                        plc.write_q_word(QW2, value)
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
                else:
                    print("无效选择，请重新输入")
    except ConnectionError as exc:
        log.error("PLC 通讯失败: %s", exc)
        print("\n排查清单：")
        print("  1. ping 192.168.0.1 是否通")
        print("  2. TIA Portal：CPU 属性 → 保护 → 启用 PUT/GET 通信")
        print("  3. M/I/Q 区可直接访问，无需 DB 非优化设置")
        print("  4. rack/slot 是否正确（S7-1500 通常 0/0，可试 0/1）")
    except KeyboardInterrupt:
        print("\n已退出")


if __name__ == "__main__":
    run()
