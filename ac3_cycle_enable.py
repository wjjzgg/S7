import logging
import time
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
            # 初始化：设置 Configepos\ModePos
            reg.write_dword(plc, reg.CONFIG_EPOS, 3)
            reg.write_dword(plc, reg.MODE_POS, 1)
            #reg.write_dword(plc, reg.POSITION, 1000)
            #reg.write_bool(plc, 0, 0,0)
            print("已初始化成功\n")
            # 反复上下使能 EnableAxis = M0.0（自定义循环次数，每次 ON/OFF 各 1 秒）
            '''
            反复上下使能：对指定布尔位循环 ON/OFF 翻转。
            byte/bit: 目标位，如 EnableAxis=M0.0 传 (0, 0)
            cycles:   循环次数
            on_sec:   每次使能保持秒数
            off_sec:  每次失能保持秒数
            '''
            cycles=10
            for i in range(1, cycles + 1):
                reg.write_bool(plc, 0, 0, True)
                print("使能 = ON ")
                time.sleep(1)
                reg.write_bool(plc, 0, 0, False)
                print("使能 = OFF ")
                time.sleep(1)
                print("反复使能完成")
            reg.print_ac3_status(plc)
    except ConnectionError as exc:
        log.error("PLC 通讯失败: %s", exc)
        print("\n排查：ping 192.168.0.1 / 启用 PUT/GET / 检查 rack-slot")
    except KeyboardInterrupt:
        print("\n已退出")
