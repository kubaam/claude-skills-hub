---
name: directx-imgui-overlays
description: DirectX 11/12 and Dear ImGui transparent overlays, 3D coordinate projection, and real-time visual telemetry HUDs.
---

# DirectX & Dear ImGui Overlay Architecture

This skill provides comprehensive, production-grade implementations for hardware-accelerated diagnostic overlays, 3D coordinate projection mathematics, and rendering pipelines.

---

## 1. Transparent Topmost Window Architecture

### Win32 Window Styles & Desktop Composition
Create an unclickable, click-through, transparent overlay window that stays topmost:

```cpp
#include <windows.h>
#include <dwmapi.h>

HWND CreateOverlayWindow(HINSTANCE hInstance, int width, int height) {
    WNDCLASSEXW wc = { sizeof(WNDCLASSEXW), CS_CLASSDC, DefWindowProcW, 0, 0, hInstance, nullptr, nullptr, nullptr, nullptr, L"OverlayClass", nullptr };
    RegisterClassExW(&wc);

    HWND hWnd = CreateWindowExW(
        WS_EX_TOPMOST | WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_NOACTIVATE,
        L"OverlayClass",
        L"Telemetry HUD",
        WS_POPUP,
        0, 0, width, height,
        nullptr, nullptr, hInstance, nullptr
    );

    // Set full transparency key & opacity
    SetLayeredWindowAttributes(hWnd, RGB(0, 0, 0), 255, LWA_ALPHA);

    // Extend DWM glass frame across the entire client area
    MARGINS margins = { -1, -1, -1, -1 };
    DwmExtendFrameIntoClientArea(hWnd, &margins);

    ShowWindow(hWnd, SW_SHOWDEFAULT);
    UpdateWindow(hWnd);
    return hWnd;
}
```

---

## 2. DirectX 11 Swapchain & Dear ImGui Integration

### Clean Setup Routine
- Initialize `D3D11CreateDeviceAndSwapChain` targeting `hWnd`.
- Create Render Target View (`ID3D11RenderTargetView`) with `DXGI_FORMAT_R8G8B8A8_UNORM`.
- Initialize `ImGui::CreateContext()`, `ImGui_ImplWin32_Init(hWnd)`, `ImGui_ImplDX11_Init(device, context)`.
- In render loop: Clear render target with zero alpha (`{ 0.0f, 0.0f, 0.0f, 0.0f }`), render ImGui draw data, call `pSwapChain->Present(1, 0)` for VSync or `(0, 0)` for uncapped refresh.

---

## 3. 3D Coordinate Projection Mathematics (`WorldToScreen`)

### Complete 4x4 ViewMatrix Transformation Pipeline
Given a 3D position in world space $(X, Y, Z)$ and a $4 \times 4$ ViewMatrix (Row-major or Column-major):

```cpp
struct Vector3 { float x, y, z; };
struct Vector2 { float x, y; };

struct Matrix4x4 {
    float m[4][4];
};

bool WorldToScreen(const Vector3& worldPos, Vector2& screenPos, const Matrix4x4& viewMatrix, int screenWidth, int screenHeight) {
    // Row-major clip coordinates calculation
    float clipX = worldPos.x * viewMatrix.m[0][0] + worldPos.y * viewMatrix.m[0][1] + worldPos.z * viewMatrix.m[0][2] + viewMatrix.m[0][3];
    float clipY = worldPos.x * viewMatrix.m[1][0] + worldPos.y * viewMatrix.m[1][1] + worldPos.z * viewMatrix.m[1][2] + viewMatrix.m[1][3];
    float clipZ = worldPos.x * viewMatrix.m[2][0] + worldPos.y * viewMatrix.m[2][1] + worldPos.z * viewMatrix.m[2][2] + viewMatrix.m[2][3];
    float clipW = worldPos.x * viewMatrix.m[3][0] + worldPos.y * viewMatrix.m[3][1] + worldPos.z * viewMatrix.m[3][2] + viewMatrix.m[3][3];

    // Near-plane clipping: object is behind the camera viewport
    if (clipW < 0.001f) {
        return false;
    }

    // Normalized Device Coordinates (NDC)
    float ndcX = clipX / clipW;
    float ndcY = clipY / clipW;

    // Viewport coordinate transformation (Screen space)
    screenPos.x = (screenWidth / 2.0f) * (1.0f + ndcX);
    screenPos.y = (screenHeight / 2.0f) * (1.0f - ndcY); // Inverted Y for screen coordinates

    return true;
}
```

---

## 4. Euler Angle Math & Delta Smoothing

### Pitch / Yaw Calculation
```cpp
#include <cmath>

void CalculateAngles(const Vector3& src, const Vector3& dst, float& pitch, float& yaw) {
    Vector3 delta = { dst.x - src.x, dst.y - src.y, dst.z - src.z };
    float hyp = std::sqrt(delta.x * delta.x + delta.y * delta.y);

    pitch = std::atan2(-delta.z, hyp) * (180.0f / 3.14159265358979323846f);
    yaw = std::atan2(delta.y, delta.x) * (180.0f / 3.14159265358979323846f);
}
```
