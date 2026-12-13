import os
import tempfile
import time
import subprocess
from typing import Union

# Try to use pygame first (more reliable on Windows), fallback to playsound
try:
    import pygame
    pygame.mixer.init()
    USE_PYGAME = True
except ImportError:
    try:
        from playsound import playsound
        USE_PYGAME = False
    except ImportError:
        print("Warning: pygame or playsound not found. Install with: pip install pygame")
        USE_PYGAME = None

# Try pyttsx3 for offline TTS (Windows SAPI)
try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False

# Check if edge-tts is available
EDGE_TTS_AVAILABLE = False
try:
    result = subprocess.run(
        ['edge-tts', '--version'], 
        capture_output=True, 
        timeout=2,
        shell=True,
        encoding='utf-8',
        errors='ignore'  # Ignore encoding errors
    )
    if result.returncode == 0:
        EDGE_TTS_AVAILABLE = True
except:
    pass

def generate_audio_edge_tts(message: str, voice: str = "en-US-ChristopherNeural") -> Union[bytes, None]:
    """
    Generate audio using Microsoft Edge TTS (free, high quality)
    
    Args:
        message: Text to convert to speech
        voice: Edge TTS voice name (default: en-US-ChristopherNeural - deep male voice)
    
    Returns:
        Audio content as bytes, or None if failed
    """
    if not EDGE_TTS_AVAILABLE:
        return None
    
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as tmpfile:
            output_file = tmpfile.name
        
        # Use edge-tts to generate audio
        # Use subprocess with list of arguments to avoid shell escaping issues
        # This is safer and handles Unicode properly
        result = subprocess.run(
            ['edge-tts', '--voice', voice, '--text', message, '--write-media', output_file],
            capture_output=True,
            timeout=30,
            text=True,
            encoding='utf-8',
            errors='ignore'  # Ignore encoding errors in output
        )
        
        if result.returncode == 0 and os.path.exists(output_file):
            with open(output_file, 'rb') as f:
                audio_content = f.read()
            os.remove(output_file)
            return audio_content
        else:
            if os.path.exists(output_file):
                os.remove(output_file)
            return None
    except Exception as e:
        print(f"Edge-TTS error: {e}")
        return None

def speak_pyttsx3(message: str, voice_name: str = None) -> Union[None, str]:
    """
    Text-to-speech using pyttsx3 (offline, uses Windows SAPI)
    
    Args:
        message: Text to speak
        voice_name: Optional voice name (if None, uses default system voice)
    
    Returns:
        None if successful, error message string if failed
    """
    if not PYTTSX3_AVAILABLE:
        return None
    
    try:
        engine = pyttsx3.init()
        
        # Set voice if specified
        if voice_name:
            voices = engine.getProperty('voices')
            for voice in voices:
                if voice_name.lower() in voice.name.lower():
                    engine.setProperty('voice', voice.id)
                    break
        
        # Set speech rate and volume
        engine.setProperty('rate', 150)  # Speed of speech
        engine.setProperty('volume', 1.0)  # Volume level (0.0 to 1.0)
        
        engine.say(message)
        engine.runAndWait()
        return None
    except Exception as e:
        return f"pyttsx3 error: {str(e)}"

def speak(message: str, voice: str = "Matthew", folder: str = "", extension: str = ".mp3") -> Union[None, str]:
    """
    Text-to-speech with multiple fallback methods
    
    Args:
        message: Text to speak
        voice: Voice name (for edge-tts: en-US-ChristopherNeural, en-US-AriaNeural, etc.)
               For pyttsx3: voice name or None for default
        folder: Folder to temporarily save audio file (uses temp dir if empty)
        extension: File extension (default .mp3)
    
    Returns:
        None if successful, error message string if failed
    """
    # Method 1: Try Edge-TTS (best quality, requires internet)
    if EDGE_TTS_AVAILABLE:
        # Map common voice names to Edge-TTS voices
        voice_map = {
            "Matthew": "en-US-ChristopherNeural",  # Deep male voice
            "Brian": "en-US-GuyNeural",  # Male voice
            "Joanna": "en-US-AriaNeural",  # Female voice
            "Amy": "en-US-JennyNeural",  # Female voice
            "Justin": "en-US-BrandonNeural",  # Male voice
            "Nicole": "en-US-MichelleNeural",  # Female voice
        }
        edge_voice = voice_map.get(voice, "en-US-ChristopherNeural")
        
        result_content = generate_audio_edge_tts(message, edge_voice)
        
        if result_content is not None:
            # Play the audio
            file_path = None
            try:
                # Use temp directory if folder is empty
                if not folder:
                    folder = tempfile.gettempdir()
                
                os.makedirs(folder, exist_ok=True)
                
                # Create unique file path with absolute path
                file_path = os.path.join(folder, f"tts_{int(time.time())}{extension}")
                file_path = os.path.abspath(file_path)
                
                # Write audio file
                with open(file_path, "wb") as file:
                    file.write(result_content)
                
                # Play audio
                if USE_PYGAME:
                    pygame.mixer.music.load(file_path)
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.1)
                    pygame.mixer.music.stop()
                    pygame.mixer.music.unload()
                elif USE_PYGAME is False:
                    playsound(file_path)
                else:
                    # No audio player, use pyttsx3 fallback
                    return speak_pyttsx3(message)
                
                return None
            except Exception as e:
                error_msg = f"Error playing audio: {str(e)}"
                print(error_msg)
                # Fall through to pyttsx3
            finally:
                # Cleanup
                if file_path and os.path.exists(file_path):
                    try:
                        time.sleep(0.1)
                        os.remove(file_path)
                    except:
                        pass
    
    # Method 2: Fallback to pyttsx3 (offline, works without internet)
    if PYTTSX3_AVAILABLE:
        result = speak_pyttsx3(message, voice)
        if result is None:
            return None
        else:
            print(f"pyttsx3 warning: {result}")
    
    # If all methods failed
    return "No TTS method available. Install edge-tts (pip install edge-tts) or pyttsx3 (pip install pyttsx3)"