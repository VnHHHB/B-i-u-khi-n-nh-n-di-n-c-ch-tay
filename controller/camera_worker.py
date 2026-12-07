"""Background OpenCV/MediaPipe camera worker for the Tkinter UI."""

from __future__ import annotations

import threading
from collections.abc import Callable

from .gesture_recognizer import Gesture, GestureSmoother, classify_landmarks


FrameCallback = Callable[[object | None, Gesture], None]


class CameraWorker:
    def __init__(
        self,
        camera_index: int = 0,
        on_update: FrameCallback | None = None,
    ) -> None:
        self.camera_index = camera_index
        self.on_update = on_update
        self.last_error: str | None = None
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self.last_error = None
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=1.0)
        if thread is None or not thread.is_alive():
            self._thread = None

    def _emit(self, frame: object | None, gesture: Gesture) -> None:
        if self.on_update is not None:
            self.on_update(frame, gesture)

    def _run(self) -> None:
        capture = None
        try:
            import cv2
            import mediapipe as mp

            capture = cv2.VideoCapture(self.camera_index)
            if not capture.isOpened():
                raise RuntimeError(f"Không mở được camera index {self.camera_index}")

            smoother = GestureSmoother()
            with mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                min_detection_confidence=0.6,
                min_tracking_confidence=0.6,
            ) as hands:
                while not self._stop_event.is_set():
                    ok, frame = capture.read()
                    if not ok:
                        self._emit(None, Gesture.UNKNOWN)
                        continue

                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    result = hands.process(rgb_frame)
                    gesture = Gesture.UNKNOWN
                    if result.multi_hand_landmarks:
                        gesture = classify_landmarks(
                            result.multi_hand_landmarks[0].landmark
                        )
                    self._emit(frame, smoother.update(gesture))
        except Exception as error:
            self.last_error = str(error)
            self._emit(None, Gesture.UNKNOWN)
        finally:
            if capture is not None:
                capture.release()
            self._thread = None
