import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import math
import time

try:
    from gpiozero import Buzzer
    buzzer = Buzzer(18)
    buzzer.off()
    HAS_BUZZER = True
except Exception:
    buzzer = None
    HAS_BUZZER = False

try:
    from gpiozero import LED
    led_green = LED(17)
    led_yellow = LED(27)
    led_red = LED(22)
except Exception:
    led_green = led_yellow = led_red = None


def set_leds(green=False, yellow=False, red=False):
    for led, on in ((led_green, green), (led_yellow, yellow), (led_red, red)):
        if led is not None:
            if on:
                led.on()
            else:
                led.off()


def alarm(on):
    if HAS_BUZZER:
        if on:
            buzzer.on()
        else:
            buzzer.off()


MODEL_PATH = "face_landmarker.task"

RIGHT_EYE = [33, 160, 158, 133, 153, 144]
LEFT_EYE = [362, 385, 387, 263, 373, 380]

CALIB_SECONDS = 5
WARNING_SECONDS = 1.0
DROWSY_SECONDS = 2.0
NO_FACE_SECONDS = 2.0
LOW_LIGHT_THRESHOLD = 40
THRESHOLD_FACTOR = 0.75
DEFAULT_THRESHOLD = 0.21


def eye_ear(landmarks, idx, w, h):
    p1, p2, p3, p4, p5, p6 = [(landmarks[i].x * w, landmarks[i].y * h) for i in idx]
    horizontal = math.dist(p1, p4)
    if horizontal == 0:
        return 0.0
    return (math.dist(p2, p6) + math.dist(p3, p5)) / (2 * horizontal)


def average_ear(landmarks, w, h):
    return (eye_ear(landmarks, RIGHT_EYE, w, h) + eye_ear(landmarks, LEFT_EYE, w, h)) / 2


def compute_threshold(calib_values, factor=THRESHOLD_FACTOR):
    if not calib_values:
        return DEFAULT_THRESHOLD
    return (sum(calib_values) / len(calib_values)) * factor


def is_eye_closed(avg_ear, threshold):
    return avg_ear < threshold


closed_since = None
current_state = "NORMAL"


def reset_eye_state():
    global closed_since, current_state
    closed_since = None
    current_state = "NORMAL"


def update_eye_state(avg, threshold):
    global closed_since, current_state

    if is_eye_closed(avg, threshold):
        if closed_since is None:
            closed_since = time.time()

        closed_for = time.time() - closed_since

        if closed_for >= DROWSY_SECONDS:
            current_state = "DROWSY"
        elif closed_for >= WARNING_SECONDS:
            current_state = "WARNING"
        else:
            current_state = "NORMAL"
    else:
        closed_since = None
        current_state = "NORMAL"

    return current_state


def get_state_color(state):
    if state == "NORMAL":
        return (0, 255, 0)
    elif state == "WARNING":
        return (0, 255, 255)
    elif state == "DROWSY":
        return (0, 0, 255)
    return (255, 255, 255)


def display_state(frame, state):
    color = get_state_color(state)
    cv2.putText(frame, f"STATE: {state}", (30, 170),
                cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)


class SpecialCases:
    def __init__(self, low_light_threshold=40, drowsy_seconds=1.5):
        self.low_light_threshold = low_light_threshold
        self.drowsy_seconds = drowsy_seconds
        self.eye_closed_start = None

    def reset(self):
        self.eye_closed_start = None

    def check(self, face_detected, brightness, eye_closed):

        if not face_detected:
            self.reset()
            return "FACE_NOT_DETECTED"

        if brightness < self.low_light_threshold:
            self.reset()
            return "LOW_LIGHT"

        if not eye_closed:
            if self.eye_closed_start is None:
                return "NORMAL"

            closed_duration = time.monotonic() - self.eye_closed_start
            self.reset()

            if closed_duration >= self.drowsy_seconds:
                return "DROWSY"

            return "BLINK"

        if self.eye_closed_start is None:
            self.eye_closed_start = time.monotonic()

        closed_duration = time.monotonic() - self.eye_closed_start

        if closed_duration >= self.drowsy_seconds:
            return "DROWSY"

        return "EYES_CLOSED"


def draw_eye_points(frame, landmarks, w, h):
    for i in LEFT_EYE:
        cv2.circle(frame, (int(landmarks[i].x * w), int(landmarks[i].y * h)), 3, (0, 255, 0), -1)
    for i in RIGHT_EYE:
        cv2.circle(frame, (int(landmarks[i].x * w), int(landmarks[i].y * h)), 3, (0, 0, 255), -1)


def main():
    options = vision.FaceLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1
    )

    special = SpecialCases(LOW_LIGHT_THRESHOLD, DROWSY_SECONDS)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Cannot open camera")
        return

    calibrating = True
    calib_values = []
    calib_start = None
    threshold = None
    face_lost_since = None
    start_time = time.time()

    with vision.FaceLandmarker.create_from_options(options) as landmarker:
        fps_start = time.perf_counter()
        fps_frames = 0
        fps = 0.0

        while True:
            ret, frame = cap.read()
            if not ret:
                print("Failed to capture image")
                break

            h, w = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            brightness = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).mean()
            timestamp_ms = int((time.time() - start_time) * 1000)
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            face_detected = bool(result.face_landmarks)
            avg = None
            eye_closed = False

            if face_detected:
                lm = result.face_landmarks[0]
                avg = average_ear(lm, w, h)
                draw_eye_points(frame, lm, w, h)
                if threshold is not None:
                    eye_closed = is_eye_closed(avg, threshold)

            case = special.check(face_detected, brightness, eye_closed)

            if calibrating:
                if case == "FACE_NOT_DETECTED":
                    cv2.putText(frame, "CALIBRATING - show your face", (30, 40),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
                elif case == "LOW_LIGHT":
                    cv2.putText(frame, "LOW LIGHT - improve lighting", (30, 40),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
                else:
                    if calib_start is None:
                        calib_start = time.time()
                    calib_values.append(avg)
                    cv2.putText(frame, "CALIBRATING - keep eyes open", (30, 40),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
                    if time.time() - calib_start >= CALIB_SECONDS:
                        threshold = compute_threshold(calib_values)
                        calibrating = False
                set_leds()
                alarm(False)

            elif case == "FACE_NOT_DETECTED":
                reset_eye_state()
                if face_lost_since is None:
                    face_lost_since = time.time()
                face_lost_for = time.time() - face_lost_since
                cv2.putText(frame, f"NO FACE: {face_lost_for:.1f}s", (30, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
                if face_lost_for >= NO_FACE_SECONDS:
                    cv2.putText(frame, "FACE LOST!", (30, 130),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                    set_leds(red=True)
                    alarm(True)
                else:
                    set_leds(yellow=True)
                    alarm(False)

            elif case == "LOW_LIGHT":
                reset_eye_state()
                face_lost_since = None
                cv2.putText(frame, "LOW LIGHT - detection paused", (30, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
                set_leds(yellow=True)
                alarm(False)

            else:
                face_lost_since = None
                state = update_eye_state(avg, threshold)
                cv2.putText(frame, f"EAR: {avg:.2f}  thr: {threshold:.2f}", (30, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                display_state(frame, state)
                set_leds(green=state == "NORMAL", yellow=state == "WARNING", red=state == "DROWSY")
                if state == "DROWSY":
                    cv2.putText(frame, "DROWSY!", (30, 130),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                    alarm(True)
                else:
                    alarm(False)

            fps_frames += 1
            elapsed = time.perf_counter() - fps_start
            if elapsed >= 1.0:
                fps = fps_frames / elapsed
                fps_frames = 0
                fps_start = time.perf_counter()

            cv2.putText(frame, f"FPS: {fps:.1f}", (30, 210),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

            cv2.imshow("Drowsiness Detector", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    set_leds()
    alarm(False)
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
