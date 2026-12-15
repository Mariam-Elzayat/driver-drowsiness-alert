# Driver Drowsiness Alert

A standalone real-time driver drowsiness detection system built on Raspberry Pi 5 (4 GB) using a USB camera, computer vision (OpenCV and MediaPipe), and visual and audible warnings via LEDs and a buzzer.

## Project Overview

The system continuously monitors the driver's face and eye closure state in real time and classifies the driver's condition into three alert levels:

* Normal State (Green LED): The driver is alert and eyes are open within the normal threshold.
* Fatigue / Drowsy Warning (Yellow LED): Early signs of fatigue or repeated eye closure are detected.
* Asleep Alert (Red LED + Buzzer): The eyes remain closed continuously beyond a defined time threshold, triggering the red warning LED and audible alarm.

## Hardware Components

* Raspberry Pi 5 (4 GB) with Power Supply, Active Cooler, and microSD card
* USB Camera for real-time driver face and eye monitoring
* 3 LEDs (Green, Yellow, Red) with current-limiting resistors
* Active Buzzer for audible drowsiness alerts
* Breadboard and Jumper Wires for circuit connections

## Estimated Project Cost

* **Total Estimated Cost:** 14,863 EGP
* **Cost Breakdown:**
  * Raspberry Pi 5 (4 GB): 11,500 EGP
  * Power Supply: 1,300 EGP
  * microSD Card: 750 EGP
  * USB Camera: 650 EGP
  * Active Cooler: 600 EGP
  * Breadboard & Jumper Wires: 50 EGP
  * Active Buzzer: 10 EGP
  * 3 LEDs (Green, Yellow, Red): 3 EGP

## Scalability & Future Enhancements

The Driver Drowsiness Alert system is designed to be modular and adaptable for future upgrades and real-world integration beyond the current prototype:

* Vehicle Braking & Control Integration: Future versions can explore interfacing alert signals with vehicle braking or speed-control systems (such as gradual deceleration or braking assistance in controlled or simulated environments) when severe drowsiness is detected.
* Mobile Application Connectivity: The system can be extended to connect with a dedicated mobile application to send real-time drowsiness alerts, display driver status, log fatigue events, and notify emergency contacts or fleet supervisors.
* Additional Sensors & AI Features: Future iterations can incorporate yawning detection, head-pose tracking, or infrared camera support for low-light conditions, alongside configurable thresholds in settings.json.

## Project Documentation & Links
* Active Members : [Active Team Members](team/active_team.md)
* Contributors & Support: [Contributors & Support](team/Contributors_Support.md)
* Supervision: [Supervising Professors & Teaching Assistants](team/Supervision.md)
* Presentation: [Project Presentation](Presentation/Driver_presentation.pptx)
* Media: [Project Photos & Media](media/Media.jpeg)

## Repository Files

* drowsiness_detector_leds.py — Main Python script for eye-state detection and GPIO control
* face_landmarker.task — MediaPipe facial landmark detection model
* settings.json — Configurable thresholds and timing settings

## Disclaimer

This is a student academic demonstration project intended for testing and evaluation in a controlled environment and is not a certified vehicle safety system.
