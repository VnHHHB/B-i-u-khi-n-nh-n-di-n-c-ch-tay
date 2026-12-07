# Checklist thử live ESP32 — BoDieuKhienXeNhanDienTay

Bản cập nhật 2026-12-07, đối chiếu trực tiếp với code trong folder Drive
`BoDieuKhienXeNhanDienTay` (GUI Qt đã nằm trong `controller/qt_app.py`,
chạy bằng `python -m controller.qt_main`). Thay cho bản
`KIEM_THU_LIVE_GUI_QT.md` cũ (viết khi GUI Qt còn là gói riêng `gui_qt/`).

Nguyên tắc: làm theo thứ tự, **dừng ngay ở bước đầu tiên sai**, ghi lại
kết quả vào bảng cuối file. Toàn bộ bước 1–6 làm khi **4 bánh nhấc khỏi
mặt đất**; chỉ bước 7 mới đặt xe xuống sàn.

## 0. Chuẩn bị

### Phần cứng / đấu dây

- [ ] Xe kê trên giá, 4 bánh quay tự do, không chạm đất.
- [ ] Nguồn motor riêng (không cấp motor từ GPIO ESP32); GND của ESP32
      nối chung GND với driver H-bridge.
- [ ] Đấu dây khớp `firmware/esp32_car/config.h` (hoặc đã sửa file này
      theo dây thật):

  | Motor | Vị trí | IN1 | IN2 | PWM |
  |---|---|---:|---:|---:|
  | M1 | trái trước | 25 | 26 | 27 |
  | M2 | trái sau | 14 | 16 | 17 |
  | M3 | phải trước | 32 | 33 | 23 |
  | M4 | phải sau | 18 | 19 | 22 |

- [ ] Đánh dấu chiều tiến trên từng bánh (băng dính/mũi tên) để nhìn
      chiều quay cho nhanh.
- [ ] Có sẵn cách cắt nguồn motor nhanh (công tắc/rút nguồn) trong tầm tay.

### Firmware ESP32

- [ ] Arduino IDE đã cài gói board **esp32** và thư viện **PubSubClient**.
- [ ] `firmware/esp32_car/secrets.h` đã điền Wi-Fi + MQTT thật
      (file này chứa mật khẩu — không gửi/chia sẻ).
- [ ] Nạp `firmware/esp32_car/esp32_car.ino` thành công, đúng board/cổng COM.
- [ ] Mở Serial Monitor 115200 baud để theo dõi khi thử (firmware in log
      ở tốc độ này).

### PC / GUI

- [ ] Python 3.10–3.12 (3.13+ có thể thiếu wheel `mediapipe`).
- [ ] Trong thư mục gốc project: `python -m pip install -r requirements.txt`
- [ ] `config.local.json` đã điền MQTT host/port; `car_id` = `xe01`
      khớp `kCarId` trong firmware; `camera_index` đúng webcam (thường 0).
- [ ] (Tùy chọn) Chạy offline trước: `python -m pytest tests/python -q`
      — kỳ vọng 36/36 đạt trên máy Windows có đủ thư viện.
- [ ] Broker MQTT đang chạy; PC và ESP32 cùng truy cập được broker
      (ESP32 vào Wi-Fi router hoặc hotspot điện thoại).

## 1. Khởi động và kết nối (chưa cho motor chạy)

- [ ] Bật nguồn ESP32 trước, chờ vài giây.
- [ ] Mở GUI: `python -m controller.qt_main`
      (không còn dùng `run_gui_qt.bat` / `python -m gui_qt` của gói cũ).
- [ ] Kéo slider tốc độ xuống **80** (mặc định 180) trước mọi lệnh chạy.
- [ ] Bấm **Kết nối MQTT** → dòng trạng thái báo "MQTT đã kết nối".
- [ ] Góc trên phải chuyển **ESP32: ONLINE** (ESP32 gửi status retained
      lên `car/xe01/status` mỗi 1 giây).
- [ ] Lệnh hiện tại là `STOP`, M1–M4 đều 0, cả 4 bánh đứng yên.
- [ ] Nếu OFFLINE: kiểm tra theo thứ tự — broker có chạy không →
      host/port trong `config.local.json` và `secrets.h` có khớp nhau
      không → ESP32 có vào được Wi-Fi không → `car_id` hai bên có cùng
      `xe01` không. Ghi lại triệu chứng, chưa sang bước 2.

## 2. Chế độ Thủ công — chiều từng motor (tốc độ 80)

Ở tốc độ 80, giá trị M1–M4 trên GUI phải đúng bảng này (đây là
`mix_motors` trong `controller/protocol.py`, khớp `vehicle::mixMotors`
ở lõi C++). Lưu ý **LEFT/RIGHT là quay tại chỗ kiểu xe tăng**: một bên
quay ngược, một bên quay xuôi — không phải rẽ cong.

| Phím | Lệnh | M1 | M2 | M3 | M4 | Bánh phải thấy |
|---|---|---:|---:|---:|---:|---|
| W / ↑ | FORWARD | +80 | +80 | +80 | +80 | Cả 4 quay chiều tiến |
| S / ↓ | BACKWARD | −80 | −80 | −80 | −80 | Cả 4 quay chiều lùi |
| A / ← | LEFT | −80 | −80 | +80 | +80 | Trái lùi, phải tiến (xe quay trái tại chỗ) |
| D / → | RIGHT | +80 | +80 | −80 | −80 | Trái tiến, phải lùi (xe quay phải tại chỗ) |

- [ ] Giữ **W** ~2 giây: cả 4 bánh quay chiều tiến. Bánh nào ngược →
      ghi vào bảng cuối (đó là bánh cần đảo dây motor hoặc đảo chiều
      trong `motor_driver.cpp`), dừng kiểm tra chiều tại đây.
- [ ] Nhả W: xe dừng ngay.
- [ ] Lặp lại với **S**, **A**, **D** theo bảng trên; nhả phím là dừng.
- [ ] Nếu bánh không quay ở 80 (ma sát tĩnh) nhưng GUI/M1–M4 đúng:
      tăng dần 100 → 120, vẫn nhấc bánh, và ghi lại mức bắt đầu quay.
- [ ] Giữ nút hướng trên d-pad bằng chuột: chạy; nhả chuột: dừng.
- [ ] Đang giữ W, bấm **Space**: dừng ngay. Bấm nút **■ STOP** trên
      màn hình: cũng dừng ngay.

## 3. Failsafe (vẫn nhấc bánh, tốc độ 80)

GUI gửi lệnh mỗi 100 ms; ESP32 tự dừng nếu quá **800 ms** không nhận
lệnh hợp lệ (`kCommandTimeoutMs` trong `core/include/vehicle/core.hpp`).

- [ ] Đang giữ W, click sang ứng dụng khác (GUI mất focus hẳn):
      xe dừng ngay.
- [ ] Đang chạy, đóng cửa sổ GUI: xe dừng (GUI gửi STOP trước khi
      ngắt MQTT).
- [ ] Mở lại GUI, kết nối, cho chạy, rồi **kill tiến trình Python**
      (Task Manager → End task) giữa lúc đang chạy: xe tự dừng trong
      khoảng dưới 1 giây nhờ watchdog 800 ms.
- [ ] Cho chạy lại, rồi tắt broker (hoặc ngắt Wi-Fi của PC): xe tự
      dừng trong khoảng dưới 1 giây.
- [ ] **Trước khi nối lại MQTT**: nhả hết phím và bấm Space (hoặc
      chuyển chế độ) để lệnh hiện tại về STOP, rồi mới bấm Kết nối
      MQTT. Lý do: GUI không tự xóa lệnh cũ khi mất kết nối — nếu lệnh
      đang là FORWARD, tick 100 ms sẽ gửi lại FORWARD ngay khi nối lại.
      Kiểm chứng: sau khi nối lại, xe đứng yên và GUI hiện STOP.
- [ ] Tắt nguồn ESP32 giữa lúc chạy rồi bật lại: motor đứng yên lúc
      khởi động, GUI về ONLINE, không tự chạy lại lệnh cũ.

## 4. Chế độ Cử chỉ tay (vẫn nhấc bánh, tốc độ 80)

- [ ] Chuyển sang **Cử chỉ tay** (chuyển chế độ tự đưa lệnh về STOP),
      bấm **Bật camera**: khung hình hiện, không báo lỗi camera.
      Nếu lỗi: thử `camera_index` 1, 2… và đóng ứng dụng khác đang
      chiếm webcam.
- [ ] Đưa một bàn tay vào khung, ánh sáng đủ, tay cách camera khoảng
      40–80 cm. Nhãn cử chỉ trên GUI phải đổi theo tay.
- [ ] Ngón cái lên (bốn ngón còn lại nắm) → `THUMB_UP` → FORWARD.
- [ ] Ngón cái xuống → `THUMB_DOWN` → BACKWARD.
- [ ] Chỉ ngón trỏ sang một bên (ba ngón còn lại nắm) → LEFT/RIGHT.
      **Ghi riêng mục này**: code không lật gương hình camera, nên kiểm
      tra "chỉ tay sang trái của mình" cho ra LEFT hay RIGHT trên GUI —
      ghi lại chiều thực tế để quyết định có cần đảo trong code không.
- [ ] Mở cả bàn tay → `OPEN_PALM` → STOP. Nắm tay → `FIST` → STOP.
- [ ] Rút tay khỏi khung hình → STOP (không giữ lệnh cũ).
- [ ] Đang tiến bằng cử chỉ, bấm **Space**: dừng ngay và giữ dừng
      chừng nào còn giữ Space, kể cả tay vẫn giơ ngón cái lên.
- [ ] Tắt camera giữa lúc đang chạy bằng cử chỉ: xe dừng.
- [ ] Mỗi cử chỉ thử 5 lần, đếm số lần nhận đúng; ghi cử chỉ nào hay
      nhầm và điều kiện ánh sáng/nền lúc thử.

## 5. Độ trễ và ổn định

- [ ] Bấm/nhả phím và đổi cử chỉ: bánh phản ứng gần như tức thì
      (mục tiêu cảm nhận dưới ~0,5 giây). Ghi lại nếu trễ rõ.
- [ ] Chạy FORWARD liên tục 60 giây (nhấc bánh): không tự dừng,
      không giật cục, ESP32 vẫn ONLINE, motor/driver không nóng bất
      thường.
- [ ] Kéo slider tốc độ khi đang chạy: tốc độ bánh đổi theo, không
      cần nhả phím.

## 6. Điều kiện qua vòng nhấc bánh

Chỉ sang bước 7 khi tất cả đều đúng:

- [ ] 4 bánh đúng chiều ở cả 4 lệnh; nhả phím/nhả chuột là dừng.
- [ ] Space và nút STOP dừng được ở cả hai chế độ.
- [ ] Cả 4 tình huống failsafe ở bước 3 đều dừng xe.
- [ ] 4 cử chỉ điều khiển đúng; mở tay/nắm tay/mất tay đều dừng.

## 7. Chạy trên sàn (chỉ khi bước 6 đạt hết)

- [ ] Không gian trống, không vật cản trong bán kính ~2 m; một người
      cầm sẵn nguồn motor để cắt khi cần.
- [ ] Tốc độ 80–100: tiến 2 m, dừng bằng Space; lùi; quay trái/phải
      tại chỗ. Xe đi thẳng hay lệch sang bên nào → ghi lại.
- [ ] Thử một vòng bằng cử chỉ tay ở tốc độ thấp.
- [ ] Mọi thứ ổn mới tăng tốc dần (120 → 150 → 180), mỗi mức thử lại
      Space một lần trước.

## Bảng ghi kết quả (điền rồi gửi lại)

| Mục | Kết quả (đạt / lỗi + mô tả) |
|---|---|
| Broker dùng (host/port, tự dựng hay công cộng) | |
| GUI kết nối MQTT + ESP32 ONLINE | |
| Bánh quay ngược (M1/M2/M3/M4, ở lệnh nào) | |
| Tốc độ tối thiểu bánh bắt đầu quay | |
| Failsafe: mất focus / đóng GUI / kill Python / tắt broker | |
| Nối lại MQTT sau khi bấm Space (xe có đứng yên không) | |
| Cử chỉ: số lần đúng /5 cho từng cử chỉ | |
| Chỉ tay sang trái của mình → GUI hiện LEFT hay RIGHT | |
| Độ trễ cảm nhận | |
| Chạy sàn: đi thẳng hay lệch, lệch phía nào | |
| Lỗi khác / log Serial đáng chú ý | |

## Số liệu gốc để đối chiếu

- Topic: `car/xe01/command` (GUI → ESP32), `car/xe01/status`
  (ESP32 → GUI, retained, mỗi 1 giây và sau mỗi lệnh nhận được).
- Payload lệnh: `{"command":"FORWARD","speed":80,"seq":12}`;
  5 lệnh STOP/FORWARD/BACKWARD/LEFT/RIGHT, tốc độ 0–255.
- GUI gửi lệnh mỗi 100 ms (tick trong `controller/qt_app.py`);
  watchdog ESP32 800 ms không lệnh hợp lệ → STOP.
- ESP32 mất MQTT thì thử nối lại mỗi 5 giây và dừng motor trước mỗi
  lần thử; mất kết nối bất thường thì broker phát status offline
  (Last Will) nên GUI chuyển OFFLINE.
- Nhận diện tay: MediaPipe tối đa 1 tay, ngưỡng tin cậy 0,6;
  cử chỉ phải ổn định qua bộ lọc `GestureSmoother` mới thành lệnh,
  riêng OPEN_PALM/FIST/UNKNOWN thì về STOP ngay.
