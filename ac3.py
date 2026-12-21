"""AC3 测试脚本 —— 仅做函数调用，不含函数定义。

AC3 块接口地址（来自截图）：
  双字 MD：ModePos=100, Position=110, Velocity=120, OverV=130,
           OverAcc=140, OverDec=150, ConfigEPos=160,
           ActVelocity=170, ActPosition=180, ActMode=190
  布尔 M：EnableAxis=M0.0, Cancel=M0.1, IntermediateStop=M0.2,
          Positive=M0.3, Negative=M0.4, Jog1=M0.5, Jog2=M0.6,
          FlyRef=M1.0, AckError=M1.1, ExecuteMode=M1.2

运行：python ac3.py
"""

import logging

from plc_client import PlcClient, PlcConfig
import plc_registers as reg

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)


if __name__ == "__main__":
    cfg = PlcConfig()
    print("=" * 56)
    print(f" AC3 块接口读写脚本   目标 PLC: {cfg.ip}")
    print("=" * 56)
    try:
        with PlcClient(cfg) as plc:
            print("连接成功。\n")
            # 初始化：设置 ModePos 与 Position
            reg.write_dword(plc, reg.MODE_POS, 1)
            reg.write_dword(plc, reg.POSITION, 1000)
            print("已初始化：MD100(ModePos)=1, MD110(Position)=1000\n")

            # 反复上下使能 EnableAxis = M0.0（5 次，每次 ON/OFF 各 1 秒）
            reg.toggle_enable(plc, byte=0, bit=0, cycles=5, on_sec=1.0, off_sec=1.0)

            reg.print_ac3_status(plc)
    except ConnectionError as exc:
        log.error("PLC 通讯失败: %s", exc)
        print("\n排查：ping 192.168.0.1 / 启用 PUT/GET / 检查 rack-slot")
    except KeyboardInterrupt:
        print("\n已退出")
