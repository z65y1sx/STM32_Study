# -*- coding: utf-8 -*-
"""
Bad Apple on OLED (STM32) —— PC 端抽帧 + 串口发送脚本
=====================================================
功能:
    1. 如果还没有 badapple.raw, 先用 ffmpeg 把视频抽成 128x64 灰度原始帧
    2. 按 OLED 显存格式 (8页 x 128列, 每字节8个竖排像素) 打包成 1024 字节一帧
    3. 通过串口发给 STM32: 一帧发完等单片机回一个 ready 字节再发下一帧

用法:
    python send_frames.py                完整流程(抽帧 + 发送)
    python send_frames.py --preview 0    只看第 0 帧的字符画(不发送, 方便确认画面/阈值)
    python send_frames.py --preview 100  看第 100 帧

需要安装:
    pip install pyserial
需要 ffmpeg:
    https://www.gyan.dev/ffmpeg/builds/  (解压后把 bin\ffmpeg.exe 的路径填到下面)
"""

import os
import sys
import time
import subprocess

# ==================== 需要你改的地方 ====================
VIDEO_FILE = r"C:\Users\admin\Desktop\badapple\Bad Apple.mp4"  # 你的视频文件
FFMPEG     = r"C:\Users\admin\Desktop\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe"  # ffmpeg.exe 的完整路径
RAW_FILE   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "badapple.raw")
PORT       = "COM8"      # 串口号, 在"设备管理器 -> 端口(COM 和 LPT)"里看, 改成你的
BAUD       = 921600      # 必须和 STM32 里 USART2 的波特率一致
FPS        = 15          # 播放帧率(和抽帧帧率一致)
THRESHOLD  = 128         # 二值化阈值 0~255: 画面太黑调小, 太白调大
LOOP       = False       # True = 播完从头循环
# =======================================================

W, H = 128, 64
FRAME_PIXELS = W * H        # 8192 字节 = 一帧灰度图
FRAME_BYTES  = W * H // 8   # 1024 字节 = 一帧位图(OLED 显存格式)


def extract_raw():
    """没有 raw 文件时, 用 ffmpeg 把视频抽成 128x64 灰度原始帧"""
    if os.path.exists(RAW_FILE):
        print("[跳过] 已有 raw 文件:", RAW_FILE)
        return
    if not os.path.exists(VIDEO_FILE):
        print("[错误] 找不到视频:", VIDEO_FILE)
        sys.exit(1)
    if not os.path.exists(FFMPEG):
        print("[错误] 找不到 ffmpeg.exe:", FFMPEG)
        print("       请先下载 ffmpeg 并修改脚本开头的 FFMPEG 路径")
        sys.exit(1)

    vf = ("fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,"
          "pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black").format(fps=FPS, w=W, h=H)
    cmd = [FFMPEG, "-y", "-i", VIDEO_FILE, "-vf", vf,
           "-f", "rawvideo", "-pix_fmt", "gray", RAW_FILE]
    print("[抽帧] 开始处理视频 ...")
    r = subprocess.call(cmd)
    if r != 0 or not os.path.exists(RAW_FILE):
        print("[错误] ffmpeg 抽帧失败, 返回码", r)
        sys.exit(1)
    print("[完成] 抽帧完成:", RAW_FILE)


def pack_frame(gray):
    """把 8192 字节灰度帧 -> 1024 字节 OLED 显存格式
    显存布局: OLED_GRAM[页][列] , 页 = y/8, 列 = x, 位 = y%8 (1=亮)
    顺序: page 0..7, 每页内 column 0..127
    """
    out = bytearray(FRAME_BYTES)
    for page in range(8):
        base = page * W
        for x in range(W):
            v = 0
            for bit in range(8):
                if gray[(page * 8 + bit) * W + x] > THRESHOLD:
                    v |= (1 << bit)
            out[base + x] = v
    return bytes(out)


def preview(index):
    """在终端里用字符画显示某一帧, 确认画面方向和阈值是否合适"""
    with open(RAW_FILE, "rb") as f:
        data = f.read()
    total = len(data) // FRAME_PIXELS
    if total == 0:
        print("[错误] raw 文件是空的")
        return
    index = index % total
    gray = data[index * FRAME_PIXELS:(index + 1) * FRAME_PIXELS]
    print("预览第 {} 帧 (共 {} 帧) , 阈值={}".format(index, total, THRESHOLD))
    for y in range(H):
        row = ""
        for x in range(0, W, 2):        # 横向隔一列取一个, 不然 128 列太宽
            row += "#" if gray[y * W + x] > THRESHOLD else " "
        print(row)


def pick_port():
    """串口选择: 填了 PORT 就直接用, 留空就列出来让你选"""
    try:
        import serial.tools.list_ports
    except ImportError:
        print("[错误] 缺少 pyserial, 请先运行:")
        print("       D:\\anaconda\\python.exe -m pip install pyserial")
        sys.exit(1)
    ports = list(serial.tools.list_ports.comports())
    if PORT:
        return PORT
    if not ports:
        print("[错误] 没有找到任何串口, 检查 USB-TTL 是否插好")
        sys.exit(1)
    print("检测到的串口:")
    for i, p in enumerate(ports):
        print("  [{}] {}  {}".format(i, p.device, p.description))
    k = input("输入串口编号: ").strip()
    return ports[int(k)].device


def send():
    try:
        import serial
    except ImportError:
        print("[错误] 缺少 pyserial, 请先运行:")
        print("       D:\\anaconda\\python.exe -m pip install pyserial")
        sys.exit(1)

    with open(RAW_FILE, "rb") as f:
        data = f.read()
    total = len(data) // FRAME_PIXELS
    if total == 0:
        print("[错误] raw 文件是空的")
        sys.exit(1)
    print("共 {} 帧, 15fps 约 {:.1f} 秒".format(total, total / float(FPS)))

    port = pick_port()
    print("打开串口 {} @ {} ...".format(port, BAUD))
    try:
        ser = serial.Serial(port, BAUD, timeout=5)
    except Exception as e:
        print("[错误] 打开串口失败:", e)
        print("       串口可能被别的程序占用(串口助手/浏览器网页), 先关掉它们")
        sys.exit(1)

    ser.reset_input_buffer()          # 清掉之前的旧数据
    time.sleep(0.2)                   # 等一下, 把开机时可能残留在缓冲区里的 ready 冲掉
    ser.reset_input_buffer()
    try:
        while True:
            t0 = time.time()
            for i in range(total):
                gray = data[i * FRAME_PIXELS:(i + 1) * FRAME_PIXELS]
                ser.write(pack_frame(gray))          # 发一帧 1024 字节
                ready = ser.read(1)                  # 等单片机回 ready
                if len(ready) == 0:
                    print("\n[超时] 等不到单片机的 ready")
                    print("       检查: 接线(TX->PA3, RX->PA2, GND->GND) / 波特率 / 程序是否在跑")
                    return
                wait = t0 + (i + 1) / float(FPS) - time.time()
                if wait > 0:
                    time.sleep(wait)                 # 按帧率限速
                if i % 30 == 0:
                    sys.stdout.write("\r发送中 {}/{}".format(i + 1, total))
                    sys.stdout.flush()
            print("\n播放完成")
            if not LOOP:
                break
            ser.reset_input_buffer()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        ser.close()


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--preview":
        extract_raw()
        preview(int(sys.argv[2]) if len(sys.argv) >= 3 else 0)
    else:
        extract_raw()
        send()
