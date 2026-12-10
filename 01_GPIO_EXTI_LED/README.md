# STM32 (STM32 Learning)


## 🛠 开发环境
- **硬件平台**：STM32F103C8T6 (波特律动开发板)
- **软件环境**：STM32CubeIDE / STM32CubeMX
- **调试工具**：板载 DAP-Link (SWD模式)

##  目录结构
- `01_GPIO_EXTI_LED`：外部中断 (EXTI) 练习。
    - 实现功能：KEY1 点按翻转红灯；KEY2 长按亮/松手灭蓝灯；主循环独立绿灯闪烁。

##  踩坑记录
1. **不同动作的触发边沿**：
   - **点按亮/灭**：配 `Falling edge` (下降沿)，代码里用 `HAL_GPIO_TogglePin()`。
   - **长按亮/松手灭**：配 `Rising/Falling edge` (双边沿)，代码里用 `HAL_GPIO_WritePin()` 分别判断高低电平。