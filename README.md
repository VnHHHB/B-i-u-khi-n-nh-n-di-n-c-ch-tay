# Bộ điều khiển xe 4 động cơ bằng ESP32

> Hướng dẫn cài đặt và sử dụng chi tiết: xem [HUONG_DAN.md](HUONG_DAN.md).

Dự án gồm:

- Lõi điều khiển chính bằng C++17: lệnh, JSON payload, phối hợp bốn motor và watchdog.
- Firmware Arduino C++ cho ESP32: Wi-Fi, MQTT, PWM và tự dừng.
- GUI Python/Qt (PySide6): chọn chế độ thủ công hoặc cử chỉ tay; bản Tkinter vẫn giữ lại.
- OpenCV/MediaPipe: nhận diện một bàn tay qua camera.

## Sơ đồ hoạt động

~~~text
Bàn phím hoặc camera
        |
        v
GUI Python ---- MQTT broker ---- Wi-Fi ESP32 ---- H-bridge ---- 4 motor
                 (LAN/Internet)       ^
                                      |
                                hotspot Wi-Fi 4G/5G
~~~

ESP32 không kết nối trực tiếp với mạng 4G/5G. Hãy cho ESP32 kết nối vào Wi-Fi
của router hoặc hotspot điện thoại đang dùng dữ liệu 4G/5G. Máy tính và ESP32
cần cùng truy cập được MQTT broker.

## Phần cứng

ESP32 không được cấp motor từ chân GPIO; không nối động cơ trực tiếp vào ESP32.
Cần:

1. ESP32.
2. Hai driver H-bridge hai kênh hoặc một driver bốn kênh.
3. Nguồn riêng cho động cơ.
4. Nối chung GND giữa ESP32 và driver.

Mặc định firmware dùng quy ước:

| Motor | Vị trí | IN1 | IN2 | PWM |
|---|---|---:|---:|---:|
| M1 | trái trước | 25 | 26 | 27 |
| M2 | trái sau | 14 | 16 | 17 |
| M3 | phải trước | 32 | 33 | 23 |
| M4 | phải sau | 18 | 19 | 22 |

Nếu chiều quay thực tế bị ngược, đổi dây motor hoặc điều chỉnh chiều trong
motor_driver.cpp. Nếu chân khác, sửa firmware/esp32_car/config.h.

## MQTT

GUI gửi đến:

~~~text
car/xe01/command
~~~

ESP32 trả trạng thái đến:

~~~text
car/xe01/status
~~~

Payload lệnh:

~~~json
{"command":"FORWARD","speed":180,"seq":12}
~~~

Năm lệnh là STOP, FORWARD, BACKWARD, LEFT, RIGHT. Tốc độ hợp lệ từ 0 đến 255.

## Cấu hình firmware

Sao chép secrets.example.h thành secrets.h rồi điền:

~~~text
WIFI_SSID
WIFI_PASSWORD
MQTT_HOST
MQTT_PORT
MQTT_USERNAME
MQTT_PASSWORD
~~~

Không đưa secrets.h vào source control. Nạp thư mục firmware/esp32_car bằng
Arduino IDE hoặc Arduino CLI với board ESP32. Thư viện cần có:

- WiFi, có sẵn trong ESP32 Arduino core.
- PubSubClient.
- Core C++ được nối qua firmware/esp32_car/core_bridge.cpp.

## Cấu hình GUI

Sao chép config.example.json thành config.local.json rồi thay MQTT host,
port và thông tin đăng nhập. Có thể dùng biến môi trường theo .env.example;
chương trình không tự tải file .env để tránh ghi đè môi trường ngoài.

Cài thư viện:

~~~powershell
C:\Path\to\python.exe -m pip install -r requirements.txt
~~~

Chạy GUI Qt (khuyến nghị):

~~~powershell
C:\Path\to\python.exe -m controller.qt_main
~~~

Chạy GUI Tkinter (bản cũ, vẫn hoạt động):

~~~powershell
C:\Path\to\python.exe -m controller.main
~~~

Nếu chưa cấu hình MQTT, GUI vẫn có thể mở để kiểm tra bố cục nhưng sẽ hiển thị
trạng thái offline.

## Giao diện Qt (PySide6)

Bộ giao diện `controller/qt_app.py` dùng lại trực tiếp các hàm có sẵn của dự án:

- `controller.protocol` — `Command`, `build_command`, `parse_status`,
  `mix_motors` (bản sao Python của `vehicle::mixMotors` trong lõi C++ để xem
  trước giá trị từng motor M1–M4).
- `controller.mqtt_client` — `MqttTransport` (kết nối, publish, nhận status).
- `controller.camera_worker` — `CameraWorker` (luồng nền OpenCV/MediaPipe).
- `controller.gesture_recognizer` — `Gesture`, `gesture_to_command`.
- `controller.keyboard_control` — `command_for_key`, `command_for_pressed_keys`.
- `controller.config` — `load_config`.
- `controller.theme` — bảng màu tối dùng chung.

Toàn bộ logic ra quyết định nằm ở `controller/qt_controller.py` và không phụ
thuộc widget, nên kiểm thử headless không cần màn hình. Bố cục gồm: khung
camera + cử chỉ, khung trạng thái lệnh/tốc độ/M1–M4, khung điều khiển phím và
d-pad trên màn hình, thanh trượt tốc độ 0–255, nút STOP khẩn cấp và dải chú
thích cử chỉ.

## Điều khiển

### Thủ công

- W hoặc phím mũi tên lên: tiến.
- S hoặc phím mũi tên xuống: lùi.
- A hoặc mũi tên trái: rẽ trái.
- D hoặc mũi tên phải: rẽ phải.
- Space: dừng.

Nhả phím sẽ đưa xe về STOP nếu không còn phím hướng nào được giữ.

### Cử chỉ tay

- Ngón cái hướng lên: tiến.
- Ngón cái hướng xuống: lùi.
- Ngón trỏ chỉ trái: rẽ trái.
- Ngón trỏ chỉ phải: rẽ phải.
- Mở tay, nắm tay, mất tay hoặc độ tin cậy thấp: dừng.

Chọn Cử chỉ tay trên GUI, bấm Bật camera và đưa một bàn tay vào khung hình.
Phím Space vẫn là dừng khẩn cấp.

## Failsafe

GUI gửi lệnh định kỳ. ESP32 tự dừng cả bốn motor nếu quá 800 ms không nhận
được lệnh hợp lệ. Khi đóng GUI, chương trình gửi STOP trước khi ngắt MQTT.
Luôn thử xe khi nhấc bánh khỏi mặt đất trước khi đặt xe xuống sàn.

## Kiểm thử offline

C++:

~~~powershell
cmake -S . -B build-nmake -G "NMake Makefiles" -DBUILD_TESTING=ON
cmake --build build-nmake
ctest --test-dir build-nmake --output-on-failure
~~~

Python:

~~~powershell
python -m pytest tests/python -q
~~~

Kiểm thử offline không thay thế việc kiểm tra dây, nguồn, chiều motor và broker
trên xe thật.

