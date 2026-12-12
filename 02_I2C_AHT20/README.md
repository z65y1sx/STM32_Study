# STM32 (STM32 Learning)


##  开发环境
- **硬件平台**：STM32F103C8T6 (波特律动开发板)
- **软件环境**：STM32CubeIDE / STM32CubeMX
- **调试工具**：板载 DAP-Link (SWD模式)

##  目录结构
- `02_I2C_AHT20`：I2C + DMA 读取温湿度练习。
    - 实现功能：I2C1 (PB6 = SCL / PB7 = SDA) 读 AHT20，每 5 秒通过 USART2 (PA2 = TX，115200) 打印一次温度和湿度。
##  踩坑记录
1. **I2C 地址要左移一位**：手册上 AHT20 的地址是 `0x38`，HAL 里要写 `0x70`（`0x38 << 1`），写 `0x38` 会一直没应答。
2. **Debug 一定要设 Serial Wire**：CubeMX 里 `Debug = No Debug` 会生成 `__HAL_AFIO_REMAP_SWJ_DISABLE()`，把 SWD 关掉，之后无法下载程序（只能靠 BOOT0 拉高回调。）
3. CubeMX自动生成的（带hal、i2c底层的）不能修改，否则除/* USER CODE BEGIN */ 和 /* USER CODE END */之间的代码其他的都会被默认模板覆盖。