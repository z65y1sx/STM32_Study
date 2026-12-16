# STM32 (STM32 Learning)

## 🛠 开发环境
- **硬件平台**：STM32F103C8T6 (波特律动开发板)
- **软件环境**：STM32CubeIDE / STM32CubeMX
- **调试工具**：ST-LINK V2 (SWD模式)

## 📂 目录结构
- `03_I2C_AHT20_BLE`：`02_I2C_AHT20` 的进阶，把串口输出改成蓝牙发送。
    - 实现功能：I2C1 (PB6 = SCL / PB7 = SDA) 读 AHT20，每 5 秒通过 USART3 (PB10 = TX / PB11 = RX，9600) 把温湿度发给 BT24 蓝牙模块（网页 serial.keysking.com 或手机接收）。

## 🕳 踩坑记录
1. **编译报 `expected declaration or statement at end of input`**：少写了两个 `}`（`else if` 块和 `Error_Handler()` 各一个）。
2. **`i2c.c` 漏了 DMA 完成回调**：少了 `HAL_I2C_MasterTxCpltCallback()` / `HAL_I2C_MasterRxCpltCallback()`，`aht20State` 卡在 1，永远走不到发送 → 没有任何数据。补上回调，并在 `main.h` 里 `extern` 声明 `aht20State`。
3. **DMA 外设忘了开 NVIC 中断**：没勾 `I2C1 event interrupt` / `I2C1 error interrupt`，DMA 传完也不会回调，状态机同样卡在 1 → 没有数据。
4. **newlib-nano 默认不支持 printf 打印浮点数**：`%.1f` 打不出来 → 工程设置里勾选 "Use float with printf from newlib-nano"（等价于链接加 `-u _printf_float`）。
5. **Debug 必须设 Serial Wire**：CubeMX 里 `Debug = No Debug` 会生成 `__HAL_AFIO_REMAP_SWJ_DISABLE()` 关掉 SWD，之后下载不了程序。
6. **BT24 蓝牙（BLE）**：波特率 9600；用网页串口助手时设备若显示"已配对"，先在 Windows 蓝牙设置里删除配对再连。
