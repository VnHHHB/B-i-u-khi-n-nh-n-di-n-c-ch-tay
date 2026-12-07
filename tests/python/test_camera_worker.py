from controller.camera_worker import CameraWorker


def test_camera_worker_can_stop_before_start():
    worker = CameraWorker()
    worker.stop()
    assert worker.running is False
