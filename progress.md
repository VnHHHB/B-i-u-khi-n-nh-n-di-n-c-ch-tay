# Native execution ledger

Plan: E:/Visual_Code/docs/superpowers/plans/2026-11-10-dieu-khien-xe-4-dong-co-esp32.md

Setup complete:
- Target project directory created.
- Original zero-byte marker preserved as E:/Visual_Code/BoDieuKhienXeNhanDienTay.placeholder.
- Work is in place because E:/Visual_Code is not a Git repository.
- Native execution selected by user.

Current task: Task 1
Current phase: Phase 1 — Cấu trúc và lõi C++
Status: complete

Task 1: complete
- RED: CMake/NMake configure failed because core/src/core.cpp was intentionally missing.
- GREEN: CMake 4.3.1 + MSVC 19.51 via NMake built vehicle_core and test_core.
- Tests: 1/1 passed with ctest --test-dir build-nmake --output-on-failure.
- Ruling: use NMake with VsDevCmd because the installed Build Tools exposes cl.exe but the Visual Studio generator cannot locate an instance.

Current task: Task 2
Current phase: Phase 2 — Firmware ESP32 và watchdog
Status: complete

Task 2: complete
- RED: test compile failed because CommandWatchdog was not declared.
- GREEN: added CommandWatchdog, Arduino C++ MotorDriver, Wi-Fi/MQTT firmware, and reusable core_bridge.cpp.
- Tests: 1/1 core test passed after build-nmake.
- Firmware compile: arduino-cli is not available in PATH, so ESP32 toolchain compilation remains unverified.
- Ruling: keep a core_bridge.cpp in the sketch folder so Arduino compiles the shared portable core without duplicating it.

Current task: Task 3
Current phase: Phase 3 — Adapter MQTT và bàn phím
Status: complete

Task 3: complete
- RED: pytest collection failed because controller.protocol, keyboard_control, and mqtt_client were absent.
- GREEN: protocol/keyboard/MQTT adapter implemented; fake-client tests cover connect, publish, topics, and clean disconnect.
- Tests: 7 passed with pytest 9.2.0 using Python 3.14 and temporary test dependency path.
- Ruling: runtime MQTT import is optional at module import so GUI can show a clear missing-dependency status instead of crashing.

Current task: Task 4
Current phase: Phase 4 — Nhận diện cử chỉ và camera
Status: complete

Task 4: complete
- RED: pytest collection failed because gesture_recognizer and camera_worker were absent.
- GREEN: classifier, gesture mapping, 3-frame smoothing, and background camera worker implemented.
- Tests: 5 passed without opening a real camera.
- Ruling: camera/OpenCV/MediaPipe imports stay inside the worker so offline tests and GUI startup can report missing dependencies safely.

Current task: Task 5
Current phase: Phase 5 — GUI và tích hợp
Status: complete

Task 5: complete
- RED: pytest collection failed because controller.app was absent.
- GREEN: Tkinter app, theme, manual/hand mode selection, camera/status display, 100 ms tick, and safe shutdown implemented.
- Tests: 3 passed with headless dependency-injected smoke tests.
- Ruling: GUI construction is optional in ControllerApp so command/shutdown behavior remains testable without a display.

Current task: Task 6
Current phase: Phase 6 — Tài liệu và xác minh toàn bộ
Status: complete

Task 6: complete
- RED: config test found README missing the explicit direct-motor wiring warning.
- Root cause: documentation used a different but less searchable wording.
- GREEN: README now states that motors must not be connected directly to ESP32 GPIO.
- Final tests: Python 22 passed; C++ 1/1 passed; Python compileall passed; static diagnostics reported no errors in the reviewed controller/core files.
- Dependency check: requirements dry-run resolved on Python 3.14.10; runtime packages were not installed into the system environment.
- Hardware check: arduino-cli, broker, camera, ESP32, motor driver, and physical car were not available for live testing.

Final review:
- Independent read-only reviewer identified two Critical safety issues: Space did not override HAND mode, and MQTT reconnect could block before watchdog stop.
- Fixed Critical 1 with app smoke coverage in test_space_is_emergency_stop_in_hand_mode.
- Fixed Critical 2 by stopping motors before connectMqtt and covering the ordering in test_firmware_stops_before_blocking_mqtt_reconnect.
- Fixed Important parser issue by validating the complete JSON object envelope; added truncated/trailing payload tests.
- Fixed Important focus-loss issue by clearing held keys and forcing STOP on FocusOut; added test_focus_loss_clears_manual_keys_and_stops.
- Fixed Minor speed-display issue by exposing configured speed_text and using it in the GUI; added test_speed_display_uses_configured_speed.
- No remaining Important/Critical findings were reported by the independent reviewer after these fixes.

All phases complete.

---

## Task 7 — Giao diện Qt (PySide6) thay thế Tkinter

Status: complete

- Yêu cầu: thiết kế GUI bằng WinForms hoặc Qt, tái sử dụng các hàm có sẵn.
- Quyết định: dùng Qt for Python (PySide6) vì .NET SDK không có sẵn để build
  WinForms, còn Qt C++ đòi MediaPipe/OpenCV native rất nặng; PySide6 tái sử dụng
  nguyên vẹn các module Python hiện có (protocol, mqtt_client, camera_worker,
  gesture_recognizer, keyboard_control, config, theme).
- GREEN: tách logic ra `controller/qt_controller.py` (không phụ thuộc Qt, test
  headless), view ở `controller/qt_app.py`, entry `python -m controller.qt_main`.
- GREEN: thêm `mix_motors` vào `protocol.py` (bản sao `vehicle::mixMotors`) để
  xem trước giá trị M1–M4.
- GREEN: cài PySide6-Essentials 6.12.0; toàn bộ pytest 36 passed (gồm test Qt
  chạy trên nền offscreen `QT_QPA_PLATFORM=offscreen`).

