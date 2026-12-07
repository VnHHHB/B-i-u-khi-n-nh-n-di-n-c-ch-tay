# Hướng dẫn cài đặt và sử dụng — Bộ điều khiển xe 4 động cơ ESP32

Hướng dẫn này đi kèm với mã nguồn tại `E:\Visual_Code\BoDieuKhienXeNhanDienTay`.
Hệ thống gồm ba phần:

1. **PC** — GUI điều khiển (Qt/PySide6) + nhận diện cử chỉ tay (OpenCV/MediaPipe).
2. **MQTT broker** — cầu nối trung gian giữa PC và xe (LAN hoặc Internet).
3. **ESP32** — firmware nhận lệnh qua Wi-Fi/MQTT rồi điều khiển 4 motor qua H-bridge.

---

## 1. Yêu cầu hệ thống

### Phần mềm (PC điều khiển)
- **Python 3.10 – 3.12** (khuyến nghị 3.12). Dùng 3.13/3.14 trở lên có thể thiếu
  wheel `mediapipe`; nếu gặp lỗi cài đặt, hãy hạ xuống 3.12.
- `pip` đi kèm Python.
- Camera webcam (bất kỳ camera nào OpenCV nhận diện được), chỉ cần khi dùng chế độ
  cử chỉ tay.

### Phần cứng
- 1 board ESP32.
- 2 driver H-bridge 2 kênh **hoặc** 1 driver H-bridge 4 kênh.
- Nguồn riêng cho động cơ (không lấy nguồn motor từ chân GPIO của ESP32).
- 4 động cơ DC.
- Nối **chung GND** giữa ESP32 và driver.

### Mạng
- Một MQTT broker (công cộng hoặc tự dựng, ví dụ Mosquitto).
- ESP32 và PC phải cùng truy cập được broker. ESP32 kết nối vào Wi-Fi router hoặc
  hotspot điện thoại đang dùng dữ liệu 4G/5G.

---

## 2. Cài đặt phần mềm điều khiển (PC)

### 2.1 Vào thư mục dự án

```powershell
cd E:\Visual_Code\BoDieuKhienXeNhanDienTay
```

### 2.2 Cài thư viện Python

```powershell
python -m pip install -r requirements.txt
```

`requirements.txt` gồm: `paho-mqtt`, `opencv-python`, `mediapipe`, `Pillow`,
`PySide6-Essentials` và `pytest`.

### 2.3 Cấu hình MQTT

Sao chép file mẫu thành file cấu hình thật:

```powershell
Copy-Item config.example.json config.local.json
```

Mở `config.local.json` rồi điền thông tin broker:

```json
{
  "mqtt": {
    "host": "your-mqtt-broker.example",
    "port": 1883,
    "username": "",
    "password": ""
  },
  "car_id": "xe01",
  "speed": 180,
  "camera_index": 0
}
```

| Trường | Ý nghĩa |
|---|---|
| `mqtt.host` | Địa chỉ (host/IP) của MQTT broker. |
| `mqtt.port` | Cổng MQTT, mặc định `1883`. |
| `mqtt.username/password` | Đăng nhập broker; để rỗng nếu broker không yêu cầu. |
| `car_id` | Mã xe, phải khớp với `kCarId` trong firmware (mặc định `xe01`). |
| `speed` | Tốc độ mặc định (0–255), mặc định `180`. |
| `camera_index` | Chỉ số webcam (thường `0`). |

Có thể dùng biến môi trường thay cho file (xem `.env.example`):
`MQTT_HOST`, `MQTT_PORT`, `MQTT_USERNAME`, `MQTT_PASSWORD`, `CAR_ID`, `SPEED`,
`CAMERA_INDEX`. Chương trình **không** tự tải file `.env`.

> Nếu chưa có broker, GUI vẫn mở được để xem bố cục nhưng hiển thị trạng thái
> `ESP32: OFFLINE`.

---

## 3. Cài đặt firmware ESP32

### 3.1 Cài Arduino IDE hoặc Arduino CLI

- **Arduino IDE**: tải từ arduino.cc, vào *Boards Manager* cài gói **esp32**
  (ESP32 by Espressif Systems).
- **Arduino CLI** (tuỳ chọn):

```powershell
arduino-cli core update-index
arduino-cli core install esp32:esp32
```

### 3.2 Cài thư viện PubSubClient

Trong Arduino IDE vào *Library Manager*, tìm và cài **PubSubClient** by Nick
O'Leary. Thư viện `WiFi` có sẵn trong ESP32 core.

### 3.3 Cấu hình bí mật Wi-Fi/MQTT

Trong thư mục `firmware/esp32_car`, sao chép:

```powershell
Copy-Item firmware\esp32_car\secrets.example.h firmware\esp32_car\secrets.h
```

Điền vào `secrets.h`:

```cpp
#define WIFI_SSID "TEN_WIFI_HOAC_HOTSPOT"
#define WIFI_PASSWORD "MAT_KHAU_WIFI"

#define MQTT_HOST "your-mqtt-broker.example"
#define MQTT_PORT 1883
#define MQTT_USERNAME ""
#define MQTT_PASSWORD ""
```

> `secrets.h` chứa mật khẩu nên **không** đưa vào source control (đã có
> `.gitignore`/quy ước trong dự án).

### 3.4 Nạp firmware

1. Mở `firmware/esp32_car/esp32_car.ino` trong Arduino IDE.
2. Chọn board ESP32 và đúng cổng COM.
3. Bấm **Upload**.

Lõi C++ (`core/`) được nối tự động qua `core_bridge.cpp` nên không cần build
riêng.

---

## 4. Đấu dây phần cứng

Mặc định firmware dùng quy ước chân sau (sửa trong `firmware/esp32_car/config.h`
nếu dùng chân khác):

| Motor | Vị trí | IN1 | IN2 | PWM |
|---:|---|---:|---:|---:|
| M1 | trái trước | 25 | 26 | 27 |
| M2 | trái sau | 14 | 16 | 17 |
| M3 | phải trước | 32 | 33 | 23 |
| M4 | phải sau | 18 | 19 | 22 |

- M1/M2 = bên **trái**, M3/M4 = bên **phải**.
- **Không** nối động cơ trực tiếp vào chân GPIO của ESP32.
- Cấp nguồn động cơ từ nguồn riêng; nối chung GND giữa ESP32 và driver.
- Nếu motor quay ngược chiều mong muốn: đổi dây motor hoặc sửa chiều trong
  `motor_driver.cpp`.

---

## 5. Sử dụng GUI

### 5.1 Khởi động

```powershell
python -m controller.qt_main
```

(Bản Tkinter cũ chạy bằng `python -m controller.main`.)

### 5.2 Các thành phần giao diện

- **Camera / nhận diện** (trái): khung xem camera và cử chỉ hiện tại.
- **Lệnh hiện tại** (giữa): lệnh đang chạy, tốc độ, thanh trượt tốc độ 0–255,
  chỉ số từng motor **M1–M4** và dòng trạng thái.
- **Điều khiển** (phải): phím điều khiển, d-pad trên màn hình, nút **STOP**.
- Thanh công cụ trên: chọn chế độ **Thủ công** / **Cử chỉ tay**, **Kết nối MQTT**,
  **Bật/Tắt camera**.
- Góc trên phải: trạng thái `ESP32: ONLINE/OFFLINE`.

### 5.3 Điều khiển bằng bàn phím (chế độ Thủ công)

| Phím | Lệnh |
|---|---|
| `W` hoặc `↑` | Tiến |
| `S` hoặc `↓` | Lùi |
| `A` hoặc `←` | Rẽ trái |
| `D` hoặc `→` | Rẽ phải |
| `Space` | Dừng |

Nhả phím → xe tự về `STOP` khi không còn phím hướng nào được giữ. `Space` luôn là
dừng khẩn cấp, kể cả trong chế độ cử chỉ tay.

### 5.4 Điều khiển bằng cử chỉ tay

1. Bấm **Cử chỉ tay** để chuyển chế độ.
2. Bấm **Bật camera**, đưa một bàn tay vào khung hình.

| Cử chỉ | Lệnh |
|---|---|
| Ngón cái hướng lên | Tiến |
| Ngón cái hướng xuống | Lùi |
| Ngón trỏ chỉ trái | Rẽ trái |
| Ngón trỏ chỉ phải | Rẽ phải |
| Mở tay / nắm tay / mất tay / độ tin cậy thấp | Dừng |

### 5.5 Điều khiển bằng chuột

Dùng d-pad trên màn hình: giữ nút hướng để chạy, nhả để dừng; bấm nút **■** để
dừng khẩn cấp.

### 5.6 Failsafe

GUI gửi lệnh định kỳ (100 ms). ESP32 tự dừng cả 4 motor nếu quá **800 ms** không
nhận lệnh hợp lệ. Khi đóng GUI, chương trình gửi `STOP` trước khi ngắt MQTT.

---

## 6. Kiểm thử và xử lý sự cố

### Kiểm thử offline

Python:

```powershell
python -m pytest tests/python -q
```

C++ (tuỳ chọn, cần MSVC/CMake):

```powershell
cmake -S . -B build-nmake -G "NMake Makefiles" -DBUILD_TESTING=ON
cmake --build build-nmake
ctest --test-dir build-nmake --output-on-failure
```

### Sự cố thường gặp

| Triệu chứng | Nguyên nhân / cách xử lý |
|---|---|
| GUI hiển thị `Cấu hình lỗi` | Chưa có `config.local.json` hoặc thiếu `mqtt.host`. Sao chép và điền như mục 2.3. |
| `ESP32: OFFLINE` | Broker chưa chạy, sai host/port, hoặc ESP32 chưa nạp/kết nối Wi-Fi. |
| `Không mở được camera` | Sai `camera_index`; thử giá trị `0`, `1`, … hoặc webcam đang bị ứng dụng khác chiếm. |
| Motor quay ngược | Đổi dây motor hoặc sửa chiều trong `motor_driver.cpp`. |
| `ModuleNotFoundError: mediapipe` | Phiên bản Python quá mới; dùng Python 3.10–3.12. |
| Thiếu font khi chạy offscreen | Bình thường với nền offscreen; khi chạy GUI thật trên Windows, font hệ thống tự được dùng. |

---

## 7. Trình tự khởi động xe an toàn

1. Đặt xe lên giá, bánh **nhấc khỏi mặt đất**.
2. Bật nguồn ESP32 → chờ kết nối Wi-Fi/MQTT (thấy `ESP32: ONLINE`).
3. Mở GUI, bấm **Kết nối MQTT**.
4. Thử từng lệnh tiến/lùi/rẽ, kiểm tra chiều và tốc độ.
5. Kiểm tra failsafe: tắt GUI hoặc ngắt mạng → xe phải tự dừng trong 800 ms.
6. Xác nhận an toàn rồi mới đặt xe xuống sàn.

> Luôn thử xe khi nhấc bánh trước khi đặt xuống sàn để tránh xe lao mất kiểm soát.
