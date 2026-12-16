# STM32 (STM32 Learning)

## 🛠 开发环境
- **硬件平台**：STM32F103C8T6 (波特律动开发板) + 0.96 寸 OLED（CH1116，兼容 SH1106，I²C）
- **软件环境**：STM32CubeIDE 1.19.0 / STM32CubeMX、Python 3.6 + pyserial、ffmpeg
- **调试工具**：ST-LINK V2 (SWD模式)

## 📂 目录结构
- `04_BAD_APPLE`：在 OLED 上播放 Bad Apple 动画（电脑通过串口实时发帧）。
    - 实现功能：ffmpeg 把视频抽成 128×64 灰度帧，Python 二值化后按 OLED 显存格式打包成 1024 字节/帧，经 USART2（921600）发给 STM32；STM32 用 DMA 把一整帧收进显存 `OLED_GRAM`，再用 I2C（400kHz）刷到 OLED，15fps 播放。
    - 硬件连接：USB-TTL 的 TX → PA3（USART2_RX），RX → PA2（USART2_TX），GND → GND（3.3V 电平）。
    - `tools/send_frames.py`：PC 端脚本（抽帧 + 串口发送），需要改开头的路径和串口号。

## 🧠 通信流程
```
PC (send_frames.py)                             STM32 (BAD_APPLE)
  ffmpeg 抽帧 → 二值化 → 打包 1024B/帧
        │ USART2 921600
        └───────────── 1024 字节 ──────────────▶ USART2_RX DMA → OLED_GRAM
                                                      ↓
                                                  OLED_ShowFrame() 刷屏（约 30ms）
        ◀────────────── 0x06 (ready) ───────────── 刷完回一个字节
        收到 ready 才发下一帧
```
- 一帧 = 1024 字节 = `OLED_GRAM[8][128]`：8 页 × 128 列，每个字节的 8 位就是这一列竖着的 8 个像素（bit0 在最上面）。
- 15fps 需要 1024×15 ≈ 15KB/s，115200 只有约 11.5KB/s（不够），所以用 921600。

## ▶️ 怎么运行
1. 装 Python 库：`pip install pyserial`；下载 ffmpeg 并记下 `ffmpeg.exe` 的路径。
2. 改 `tools/send_frames.py` 开头的 4 个配置：`VIDEO_FILE`（视频）、`FFMPEG`（ffmpeg.exe）、`PORT`（串口号）、`BAUD`（和 CubeMX 里 USART2 一致，默认 921600）。没有 raw 文件时脚本会自动调用 ffmpeg 抽帧。
3. 用 CubeIDE 打开 `BAD_APPLE.ioc`，编译并下载到板子。
4. 接好 USB-TTL，**先给板子上电**，关掉串口助手（会占用 COM 口）。
5. 运行 `python tools/send_frames.py`，屏幕开始播放。
    - `python tools/send_frames.py --preview 300`：不连板子，用字符画预览第 300 帧（确认画面和阈值）。
    - 画面太黑/太白就改 `THRESHOLD`（0~255）。

## 🕳 踩坑记录
1. **64KB Flash 装不下整段视频**：128×64 单色一帧 1024B，3 分 52 秒 15fps 共 3482 帧 ≈ 3.4MB。所以不存 Flash，改成电脑实时发、单片机实时显示。
2. **USART2 接收要配 DMA**：一次收 1024 字节，逐字节中断太频繁；USART2 DMA 里加 USART2_RX → DMA1_Channel6，NVIC 勾 USART2 / DMA1_Channel6。没配 DMA 时 `HAL_UART_Receive_DMA()` 会访问空的 `hdmarx` 指针，直接死机。
3. **帧数据要和 OLED 显存的排列一致**：`OLED_GRAM[页][列]`，bit0 是这一页最上面一行（驱动里 `OLED_SetPixel` 用 `y/8` 和 `y%8`）。Python 打包时用 `页 = y//8`、`位 = y%8`、`下标 = 页*128 + x`，顺序错了就会花屏。
4. **SH1106 / CH1116 有 2 列偏移**：列地址要从 0x02 开始（OLED 驱动里已经处理）。
5. **发一帧要等单片机回 ready（0x06）**：单片机刷完屏才回，电脑收到才发下一帧；不然发太快会丢帧/错位。播放中不要按 RESET。
6. **串口助手要关掉**：一个 COM 口只能被一个程序占用。
7. **921600 不通就降 460800 / 115200**：两边要一致；115200 的话帧率会掉到 8fps 左右。

## 🤖 说明
- 本工程在跟教程学习的基础上完成：PC 端 `tools/send_frames.py` 由 AI 协助编写；STM32 端程序、接线、调试由本人完成，部分配置（USART2 DMA / 中断）在 AI 协助下补全。
- 工程中OLED屏幕驱动由波特律动提供。

## 注意事项
- 我，喜欢，博丽灵梦👍。
