# Findings

- Người dùng yêu cầu ESP32 nhận lệnh qua Wi-Fi; đường truyền Internet có thể đi qua hotspot dùng dữ liệu 4G/5G.
- Người dùng đồng ý dùng MQTT vì đơn giản và phù hợp điều khiển từ xa.
- Người dùng yêu cầu phần lõi chính dùng C/C++; GUI và nhận diện ảnh được phép dùng ngôn ngữ khác.
- Vì vậy lõi giao thức, lệnh, phối hợp bốn motor và failsafe sẽ là C++17; GUI/camera/adapter là Python.
- E:/Visual_Code/BoDieuKhienXeNhanDienTay ban đầu là tệp rỗng không có phần mở rộng. Tệp đã được đổi tên thành E:/Visual_Code/BoDieuKhienXeNhanDienTay.placeholder và thư mục dự án được tạo tại đường dẫn ban đầu.
- Chưa có phần cứng thật, broker, camera hoặc Arduino toolchain được xác nhận; ưu tiên test offline và ghi rõ phần chưa kiểm thử.
- Thiết kế dùng H-bridge ngoài, nguồn motor riêng, GND chung; M1/M2 bên trái, M3/M4 bên phải.
- Người dùng yêu cầu giao diện GUI phải làm bằng WinForms hoặc Qt. Không có .NET SDK
  nên WinForms (C#) cần cài thêm SDK; Qt C++ cần MediaPipe/OpenCV native rất nặng.
  Chọn Qt for Python (PySide6): vẫn là Qt, tái sử dụng trực tiếp các hàm Python
  hiện có và giữ nguyên luồng camera/MediaPipe/OpenCV/MQTT đã làm.

