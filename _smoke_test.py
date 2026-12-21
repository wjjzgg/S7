"""本地回环冒烟测试：用 s7.Server 模拟 PLC，验证控制地址读写。"""

import time
from ctypes import c_char

from s7 import Server, SrvArea
from s7.util import set_uint

from plc_client import PlcClient, PlcConfig
import plc_registers as reg

db_data = bytearray(1024)
db_array = (c_char * 1024).from_buffer(db_data)
mk_data = bytearray(256)
mk_array = (c_char * 256).from_buffer(mk_data)
pe_data = bytearray(128)
set_uint(pe_data, 0, 0x0500)  # 必须在 register 前设置，Server 会复制缓冲区
pe_array = (c_char * 128).from_buffer(pe_data)
pa_data = bytearray(128)
pa_array = (c_char * 128).from_buffer(pa_data)

server = Server()
server.register_area(SrvArea.DB, 1, db_array)
server.register_area(SrvArea.MK, 0, mk_array)
server.register_area(SrvArea.PE, 0, pe_array)
server.register_area(SrvArea.PA, 0, pa_array)
server.start(tcp_port=1102)
time.sleep(0.3)

cfg = PlcConfig(ip="127.0.0.1", slot=1, tcp_port=1102, retry=1, retry_delay=0.1)
try:
    with PlcClient(cfg) as plc:
        plc.write_bit(0, 0, True)
        assert plc.read_bit(0, 0) is True, "DBX bit write/read failed"
        plc.write_bit(0, 0, False)
        assert plc.read_bit(0, 0) is False, "DBX bit clear failed"

        plc.write_int(2, 1234)
        assert plc.read_int(2) == 1234, "INT write/read failed"

        plc.write_real(6, 12.5)
        assert abs(plc.read_real(6) - 12.5) < 1e-6, "REAL write/read failed"

        plc.write_m_bit(0, 0, True)
        assert plc.read_m_bit(0, 0) is True, "M bit write/read failed"
        plc.write_m_bit(0, 0, False)
        assert plc.read_m_bit(0, 0) is False, "M bit clear failed"

        plc.write_m_word(0, 0x0340)
        assert plc.read_m_word(0) == 0x0340, "MW word write/read failed"
        plc.write_q_word(0, 0x1234)
        assert plc.read_q_word(0) == 0x1234, "QW word write/read failed"
        assert plc.read_i_word(0) == 0x0500, "IW word read failed"

        # 通用函数：用户自定义寄存器编号
        reg.write_word(plc, 100, 0xABCD)
        assert reg.read_word(plc, 100) == 0xABCD, "generic MW100 failed"
        reg.write_dword(plc, 100, 0x12345678)
        assert reg.read_dword(plc, 100) == 0x12345678, "generic MD100 failed"
        reg.write_bool(plc, 0, 1, True)
        assert reg.read_bool(plc, 0, 1) is True, "generic M0.1 failed"
        reg.write_bool(plc, 1, 2, False)
        assert reg.read_bool(plc, 1, 2) is False, "generic M1.2 failed"

        print("SMOKE_TEST_OK: DBX/INT/REAL/M-bit/MW/IW/QW + generic MW/MD/M-bit all passed")
finally:
    server.stop()
