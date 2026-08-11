from djitellopy import Tello
import cv2
import time

tello = Tello()

try:
    print("Connecting to RoboMaster TT...")
    tello.connect()

    print("Starting video...")
    tello.streamoff()
    time.sleep(1)

    tello.streamon()
    time.sleep(2)

    frame_read = tello.get_frame_read()

    while True:
        frame = frame_read.frame

        if frame is None:
            continue

        cv2.imshow("RoboMaster TT Camera", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

except Exception as e:
    print("ERROR:", e)

finally:
    try:
        tello.streamoff()
    except Exception:
        pass

    cv2.destroyAllWindows()
    tello.end()
