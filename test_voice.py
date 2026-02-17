
"""
Test voice service compatibility
"""
import sys
print(f"Python version: {sys.version}")
try:
    import numpy
    print(f"NumPy version: {numpy.__version__}")
except ImportError:
    print("NumPy not available")

try:
    import whisper
    print(f"Whisper version: {whisper.__version__}")
except ImportError:
    print("Whisper not available")

try:
    import kokoro_onnx
    print("Kokoro ONNX available")
    # Test if we can create the Kokoro class
    try:
        k = kokoro_onnx.Kokoro(lang_code='a')
        print("Kokoro class instantiated successfully")
    except Exception as e:
        print(f"Kokoro instantiation failed: {e}")
except ImportError:
    print("Kokoro ONNX not available")
