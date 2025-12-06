# Screen OCR utility

This small utility captures the screen (full or a rectangular region) or reads an image
file and runs OCR using Tesseract.

Quick start (macOS):

1. Install Tesseract (native binary):

```bash
brew install tesseract
```

2. Create a virtual environment and install Python deps:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. Grant Screen Recording permission to your Python interpreter (System Settings → Privacy & Security → Screen Recording) so the script can capture the screen.

4. Usage examples:

Capture the full screen and print OCR to stdout:

```bash
python3 main.py --full
```

Capture a region (x,y,w,h) and save the image and text:

```bash
python3 main.py --region 100,100,800,400 --out-image capture.png --save-text out.txt
```

Run OCR on an existing image:

```bash
python3 main.py --file screenshot.png
```

Live/watch mode:

Capture the screen repeatedly and print OCR output once per interval. Useful for following changing text on-screen.

```bash
# capture the whole screen every second and print only when text changes
# capture the whole screen every 5 seconds (default interval) and print only when text changes
python3 main.py --full --live --changes-only

# capture a region continuously and always print OCR result every 0.5s
python3 main.py --region 100,100,800,400 --live --interval 0.5

# capture the whole screen every 5s and save timestamped screenshots into `captures/` for 30 seconds
python3 main.py --full --live --out-dir captures --duration 30
```

Interactive stop

When running live mode from a terminal (TTY), you can stop the live protection by typing the word `Stop` and pressing Enter. Example:

```bash
python3 main.py --full --live --out-dir ~/Downloads/screenshots --verbose
# then type Stop<Enter> to stop the live run
```

Notes and caveats:
- The script uses `pyautogui.screenshot()` which may only capture the primary display on multi-monitor setups.
- Tesseract is a native dependency; ensure the `tesseract` binary is installed and on PATH.
- If you want a GUI region selector or continuous/live OCR, ask and I can add a small tkinter-based selector or a watch mode.

If you'd like, I can add an automated smoke test or a small GUI to draw/select regions interactively.
