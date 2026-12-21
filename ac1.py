"""AC1 测试脚本 —— 仅做函数调用，不含函数定义。

运行：python ac1.py
职责边界：读写函数统一在 plc_registers.py，通讯底层在 plc_client.py。
"""

import logging

from plc_client import PlcClient, PlcConfig
from plc_registers import print_header, run_interactive

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)


if __name__ == "__main__":
    cfg = PlcConfig()
    print_header(cfg.ip)

    try:
        with PlcClient(cfg) as plc:
            print("连接成功。\n")
            run_interactive(plc)
    except ConnectionError as exc:
        log.error("PLC 通讯失败: %s", exc)
        print("\n排查清单：")
        print("  1. ping 192.168.0.1 是否通")
        print("  2. TIA Portal：CPU 属性 → 保护 → 启用 PUT/GET 通信")
        print("  3. M/I/Q 区可直接访问，无需 DB 非优化设置")
        print("  4. rack/slot 是否正确（S7-1500 通常 0/0，可试 0/1）")
    except KeyboardInterrupt:
        print("\n已退出")
