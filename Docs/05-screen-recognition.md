# Screen Recognition Engine

Some UI elements cannot be accessed through UI frameworks.

In such cases screen recognition is used.

## Technologies

OpenCV
Tesseract OCR

## Flow

capture screen
detect template
extract coordinates
execute tap



Screen Recognition — OpenCV + OCR (Tesseract) Patterns
Why

Some UI elements cannot be reached reliably by resource-id (webviews, games, custom renderers). Vision + template matching becomes necessary.

Typical flow

Capture screenshot (screencap / minicap / scrcpy stream).

Preprocess (resize, convert grayscale, blur/threshold).

Template match / feature match / color cluster / shape detection (OpenCV).

Optional OCR with Tesseract for text detection.

Translate matched coordinates to device coordinates and inject tap/swipe.

Tools & examples

OpenCV template matching (cv2.matchTemplate), feature detectors (ORB/SIFT).

pytesseract for OCR.

usefuladbplus bundles many helpers (template matching, OCR integration).

mergebot is a concrete example of game automation with OpenCV + ADB.

Code snippet (template matching)
import cv2
screen = cv2.imread("screen.png",0)
needle = cv2.imread("button.png",0)
res = cv2.matchTemplate(screen, needle, cv2.TM_CCOEFF_NORMED)
min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
if max_val > 0.85:
    x,y = max_loc
    # convert to device coords, adb tap...

References: usefuladbplus, mergebot.