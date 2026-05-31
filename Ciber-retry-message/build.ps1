# Build CIBER.exe (Windows)
# Run: powershell -ExecutionPolicy Bypass -File build.ps1

pip install pyinstaller keyboard pystray pillow customtkinter openai pyautogui pyttsx3 SpeechRecognition PyAudio

pyinstaller --noconfirm --windowed --name CIBER `
  --collect-all customtkinter `
  --hidden-import speech_recognition `
  --hidden-import pyttsx3.drivers `
  --hidden-import PIL._tkinter_finder `
  main.py

Write-Host ""
Write-Host "Done! Run: dist\CIBER\CIBER.exe"
Write-Host "Pin dist\CIBER\CIBER.exe to taskbar or set a hotkey in Settings."
