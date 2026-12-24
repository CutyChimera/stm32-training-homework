# -*- coding: utf-8 -*-
"""极简串口收发工具：只做发送和接收，替代 VOFA 的文字收发部分。
默认 115200 / 8N1 / 自动追加 \r\n，且打开串口时不拉高 DTR/RTS（避免误复位蓝板）。
"""
import sys
import time
import threading
import serial
from serial.tools import list_ports

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BAUDRATE = 115200


def main():
    ports = list(list_ports.comports())
    if not ports:
        print("没有检测到任何串口设备。")
        return

    print("=" * 56)
    print("可用串口列表：")
    for i, p in enumerate(ports, 1):
        print("  %d. %-8s %s" % (i, p.device, p.description))
    print("=" * 56)

    # 默认自动选中带 CH340 字样的端口
    default = 1
    for i, p in enumerate(ports, 1):
        if "CH340" in p.description.upper():
            default = i
            break

    choice = input("输入序号或 COM 号 [默认 %d]: " % default).strip()
    if not choice:
        dev = ports[default - 1].device
    elif choice.isdigit() and 1 <= int(choice) <= len(ports):
        dev = ports[int(choice) - 1].device
    else:
        dev = choice.upper() if choice.upper().startswith("COM") else choice

    try:
        ser = serial.Serial(
            port=dev,
            baudrate=BAUDRATE,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=0.1,
        )
        # 关键：打开后立刻拉低 DTR/RTS，避免蓝板被复位或拉进串口下载模式
        ser.dtr = False
        ser.rts = False
    except Exception as e:
        print("\n打开 %s 失败：%s" % (dev, e))
        print("最常见原因：VOFA+ 还连着这个口。先在 VOFA 里点蓝色连接按钮断开，再运行本脚本。")
        return

    append_newline = True  # 默认回车即追加 \r\n，任务二这类“等换行”的程序才能收到完整一行
    print("\n已连接 %s（%d, 8N1, 自动追加换行, DTR/RTS=关）" % (dev, BAUDRATE))
    print("说明：[RX] = 板子发来的真实数据；[TX] = 你发出去的内容")
    print("指令：直接输入内容回车发送 | /nl 切换自动追加 \\r\\n | /quit 退出")
    print("-" * 56)

    stop = threading.Event()

    def rx_loop():
        while not stop.is_set():
            try:
                data = ser.read(4096)
            except Exception:
                break
            if data:
                ts = time.strftime("%H:%M:%S")
                text = data.decode("utf-8", errors="replace")
                print("\r[%s RX %dB] %s" % (ts, len(data), text.replace("\r", "").rstrip("\n")))
                print("> ", end="", flush=True)

    t = threading.Thread(target=rx_loop, daemon=True)
    t.start()

    try:
        while True:
            line = input("> ")
            if line == "/quit":
                break
            if line == "/nl":
                append_newline = not append_newline
                print("  自动追加换行：%s" % ("开 (\\r\\n)" if append_newline else "关"))
                continue
            payload = line.encode("utf-8")
            if append_newline:
                payload += b"\r\n"
            if not payload:
                continue
            try:
                ser.write(payload)
            except Exception as e:
                print("  发送失败：%s" % e)
                break
            ts = time.strftime("%H:%M:%S")
            print("  [%s TX %dB] %s" % (ts, len(payload), line))
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        stop.set()
        ser.close()
        print("\n已关闭串口。")


if __name__ == "__main__":
    main()
