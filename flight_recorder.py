import os
import cv2
import time
from datetime import datetime
from djitellopy import Tello
from pynput import keyboard

# 1. تحميل خوارزمية الوجوه
xml_file = "haarcascade_frontalface_default.xml"

if not os.path.exists(xml_file):
    print("خطأ: لم يتم العثور على ملف haarcascade_frontalface_default.xml في مجلد Documents!")
else:
    face_cascade = cv2.CascadeClassifier(xml_file)

    # 2. الاتصال بالدرون وتشغيل الكاميرا
    tello = Tello()
    tello.connect()
    tello.streamon()

    frame_read = tello.get_frame_read()

    # 3. إعداد مسجل الفيديو (VideoWriter) لحفظ المقطع على اللابتوب
    now_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    video_filename = f"Tello_Record_{now_str}.avi"
    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    # الحجم 640x480 وعدد الإطارات 30 إطار/ثانية
    video_writer = cv2.VideoWriter(video_filename, fourcc, 30.0, (640, 480))

    print(f"بدأ التسجيل تلقائياً! سيتم حفظ المقطع باسم: {video_filename}")

    speed = 40
    lr, fb, ud, yv = 0, 0, 0, 0
    command_text = "Hovering"
    is_landing = False

    # 4. مستمع أزرار الكيبورد للتحكم اليدوي
    def on_press(key):
        global lr, fb, ud, yv, command_text, is_landing
        if is_landing:
            return
            
        try:
            k = key.char.lower()
            if k == 't':
                if not tello.is_flying:
                    print("جاري الإقلاع...")
                    tello.takeoff()
                    command_text = "Takeoff"
            elif k == 'q':
                print("جاري الهبوط اليدوي...")
                tello.land()
                command_text = "Landing"
                is_landing = True
            elif k == 'w':
                fb = speed
                command_text = "Forward"
            elif k == 's':
                fb = -speed
                command_text = "Backward"
            elif k == 'a':
                lr = -speed
                command_text = "Left"
            elif k == 'd':
                lr = speed
                command_text = "Right"
            elif k == 'i':
                ud = speed
                command_text = "Up"
            elif k == 'k':
                ud = -speed
                command_text = "Down"
            elif k == 'j':
                yv = -speed
                command_text = "Rotate Left"
            elif k == 'l':
                yv = speed
                command_text = "Rotate Right"
        except AttributeError:
            if key == keyboard.Key.up:
                fb = speed
                command_text = "Forward"
            elif key == keyboard.Key.down:
                fb = -speed
                command_text = "Backward"
            elif key == keyboard.Key.left:
                lr = -speed
                command_text = "Left"
            elif key == keyboard.Key.right:
                lr = speed
                command_text = "Right"

    def on_release(key):
        global lr, fb, ud, yv, command_text, is_landing
        if is_landing:
            return
        lr, fb, ud, yv = 0, 0, 0, 0
        command_text = "Hovering"

    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()

    print("النظام جاهز والتسجيل يعمل! اضغط T للإقلاع و W/A/S/D للتحرك.")

    # 5. الحلقة الرئيسية
    while True:
        frame = frame_read.frame
        frame = cv2.resize(frame, (640, 480))
        
        # تحويل الصورة إلى الرمادي للتعرف على الوجه
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30))
        
        # تصحيح الألوان للعرض الطبيعي (RGB إلى BGR)
        display_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        
        battery = tello.get_battery()

        # فحوصات السلامة واكتشاف الوجوه أثناء الطيران
        if tello.is_flying and not is_landing:
            for (x, y, w, h) in faces:
                if w > 180: # اقتراب خطر جداً
                    color = (0, 0, 255) # أحمر
                    cv2.putText(display_frame, "TOO CLOSE! SAFETY LANDING...", (x, y - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    
                    tello.send_rc_control(0, 0, 0, 0)
                    tello.land()
                    is_landing = True
                    command_text = "Safety Landing!"
                else:
                    color = (0, 255, 0) # أخضر
                    cv2.putText(display_frame, "Face Monitored", (x, y - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                
                cv2.rectangle(display_frame, (x, y), (x + w, y + h), color, 2)

            if not is_landing:
                tello.send_rc_control(lr, fb, ud, yv)

        elif is_landing:
            cv2.putText(display_frame, "LANDING IN PROGRESS...", (150, 240), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            if not tello.is_flying:
                print("اكتمل الهبوط وبات الفيديو محفوظاً بحجمه الكامل.")
                break

        # طباعة معلومات الشاشة
        cv2.putText(display_frame, f"Battery: {battery}%", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        status = "FLYING" if tello.is_flying else "ON GROUND (Press T)"
        cv2.putText(display_frame, f"Status: {status}", (20, 70), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(display_frame, f"Action: {command_text}", (20, 100), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        # إضافة كلمة REC باللون الأحمر لتوضيح التسجيل
        cv2.circle(display_frame, (610, 30), 8, (0, 0, 255), -1)
        cv2.putText(display_frame, "REC", (550, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # 6. كتابة الإطار الحالي في ملف الفيديو المسجل
        video_writer.write(display_frame)

        # عرض الكاميرا للمستخدم
        cv2.imshow("Tello AI Control & Recording", display_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            if tello.is_flying and not is_landing:
                tello.land()
            break

    # 7. حفظ وتفريغ ملف الفيديو وإغلاق البث
    video_writer.release()
    print(f"تم حفظ مقطع الفيديو بنجاح في مجلد المستندات باسم: {video_filename}")
    
    time.sleep(1)
    tello.streamoff()
    cv2.destroyAllWindows()
    tello.end()
