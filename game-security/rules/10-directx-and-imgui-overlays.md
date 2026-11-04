# Rule 10: DirectX & Dear ImGui Overlay Architecture

## 1. Topmost Transparent Window Composition
- **Window Styles:** Initialize topmost, unclickable, click-through overlay windows using extended styles: `WS_EX_TOPMOST | WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_NOACTIVATE`.
- **DWM Frame Extension:** Use `DwmExtendFrameIntoClientArea` with negative margins (`{-1, -1, -1, -1}`) to achieve true hardware alpha blending across the client area without magenta chroma-key artifacts.

## 2. Rendering Pipelines (DirectX 11/12 & Dear ImGui)
- **Swapchain Architecture:** Initialize `D3D11CreateDeviceAndSwapChain` or DirectX 12 command queues targeting the overlay `HWND`.
- **Clear State:** Clear the render target with zero alpha (`{ 0.0f, 0.0f, 0.0f, 0.0f }`) before rendering ImGui draw lists to maintain complete background transparency.
- **VSync Synchronization:** Use `pSwapChain->Present(1, 0)` for smooth 60/144/240 Hz desktop frame synchronization, or `(0, 0)` for minimum latency profiling.

## 3. 3D Coordinate Projection Mathematics (`WorldToScreen`)
- **Transformation Pipeline:** Implement full $4 \times 4$ ViewMatrix multiplication transforming 3D world space $(X, Y, Z)$ into homogeneous clip coordinates.
- **Near-Plane Clipping:** Explicitly guard against clip coordinates with $W < 0.001f$ to prevent division-by-zero or inverted rendering behind the camera frustum.
- **Normalized Device Coordinates (NDC) to Viewport:**
  $$\text{Screen}_X = \frac{\text{Width}}{2} \times (1.0 + \text{NDC}_X)$$
  $$\text{Screen}_Y = \frac{\text{Height}}{2} \times (1.0 - \text{NDC}_Y)$$

## 4. Euler Angle Calculations & Smooth Interpolation
- **Vector Arithmetic:** Implement vector normalization, dot products, cross products, and 3D Euclidean distance calculations.
- **Angle Conversion:** Calculate pitch and yaw from directional delta vectors using `std::atan2`.
- **Interpolation:** Implement linear (`lerp`), exponential, and cubic bezier smoothing for angle transitions and visual tracking elements.
