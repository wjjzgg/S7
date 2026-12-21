"""S7-1500 PLC 控制地址读写演示程序。

运行：python main.py
"""

from __future__ import annotations

import logging

from plc_client import PlcClient, PlcConfig

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)


def read_status(plc: PlcClient, cfg: PlcConfig) -> None:
    """读取并打印当前控制地址状态。"""
    ctrl = plc.read_bit(cfg.ctrl_bit_byte, cfg.ctrl_bit_no)
    setpoint = plc.read_int(cfg.setpoint_offset)
    feedback = plc.read_int(cfg.feedback_offset)
    speed = plc.read_real(cfg.speed_offset)
    print(f"  DB{cfg.db_number}.DBX{cfg.ctrl_bit_byte}.{cfg.ctrl_bit_no}  启动命令 : {ctrl}")
    print(f"  DB{cfg.db_number}.DBW{cfg.setpoint_offset}  设定值   : {setpoint}")
    print(f"  DB{cfg.db_number}.DBW{cfg.feedback_offset}  反馈值   : {feedback}")
    print(f"  DB{cfg.db_number}.DBD{cfg.speed_offset}  速度设定 : {speed:.2f}")


def run() -> None:
    cfg = PlcConfig()

    print("=" * 56)
    print(f" S7-1500 PLC 通讯程序   目标: {cfg.ip}:{cfg.tcp_port}")
    print(f" rack={cfg.rack}, slot={cfg.slot}, DB{cfg.db_number}")
    print("=" * 56)

    try:
        with PlcClient(cfg) as plc:
            print("连接成功。输入菜单编号执行操作。\n")
            while True:
                print("  1) 读取控制地址状态")
                print("  2) 写入启动命令 (DBX = True)")
                print("  3) 写入停止命令 (DBX = False)")
                print("  4) 写入设定值 (INT)")
                print("  5) 写入速度设定 (REAL)")
                print("  6) M 区读写示例 (M0.0)")
                print("  0) 退出")
                choice = input("请选择: ").strip()

                if choice == "0":
                    break
                if choice == "1":
                    read_status(plc, cfg)
                elif choice in {"2", "3"}:
                    value = choice == "2"
                    plc.write_bit(cfg.ctrl_bit_byte, cfg.ctrl_bit_no, value)
                    print(f"已写入启动命令 = {value}")
                    read_status(plc, cfg)
                elif choice == "4":
                    raw = input(f"请输入设定值 (INT, DBW{cfg.setpoint_offset}): ").strip()
                    try:
                        value = int(raw)
                    except ValueError:
                        print("错误：请输入整数")
                        continue
                    plc.write_int(cfg.setpoint_offset, value)
                    print(f"已写入设定值 = {value}")
                    read_status(plc, cfg)
                elif choice == "5":
                    raw = input(f"请输入速度设定 (REAL, DBD{cfg.speed_offset}): ").strip()
                    try:
                        value = float(raw)
                    except ValueError:
                        print("错误：请输入数字")
                        continue
                    plc.write_real(cfg.speed_offset, value)
                    print(f"已写入速度设定 = {value:.2f}")
                    read_status(plc, cfg)
                elif choice == "6":
                    before = plc.read_m_bit(0, 0)
                    plc.write_m_bit(0, 0, not before)
                    after = plc.read_m_bit(0, 0)
                    print(f"M0.0: {before} -> {after}")
                else:
                    print("无效选择，请重新输入")
    except ConnectionError as exc:
        log.error("PLC 通讯失败: %s", exc)
        print("\n排查清单：")
        print("  1. PLC 是否上电、网线是否连通（ping 192.168.0.1）")
        print("  2. TIA Portal：CPU 属性 → 保护 → 启用 PUT/GET 通信")
        print("  3. DB1 是否取消了'优化块访问'")
        print("  4. rack/slot 是否正确（S7-1500 通常 0/0，可试 0/1）")
    except KeyboardInterrupt:
        print("\n已退出")


if __name__ == "__main__":
    run()
