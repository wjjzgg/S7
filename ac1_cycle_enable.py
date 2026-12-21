"""AC1 反复上下使能脚本 —— 仅做函数调用，不含函数定义。

逻辑：向 MW0 依次写入 0-6-7-F（上使能）、F-6（下使能），反复循环。
MW0 经 OB1 程序段1 的 MOVE 指令传送到 QW0 输出。

运行：python ac1_cycle_enable.py
"""

import logging

from plc_client import PlcClient, PlcConfig
import plc_registers as reg

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)


if __name__ == "__main__":
    cfg = PlcConfig()
    reg.print_header(cfg.ip)

    try:
        with PlcClient(cfg) as plc:
            print("连接成功。\n")
            # 反复上下使能 MW0：上使能 0-6-7-F，下使能 F-6
            reg.cycle_enable_word(plc, reg=0, cycles=5, step_sec=1.0)
    except ConnectionError as exc:
        log.error("PLC 通讯失败: %s", exc)
        print("\n排查清单：")
        print("  1. ping 192.168.0.1 是否通")
        print("  2. TIA Portal：CPU 属性 → 保护 → 启用 PUT/GET 通信")
        print("  3. M 区可直接访问，无需 DB 非优化设置")
        print("  4. rack/slot 是否正确（S7-1500 通常 0/0，可试 0/1）")
    except KeyboardInterrupt:
        print("\n已退出")
