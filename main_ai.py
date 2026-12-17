
from click import command
import speech_recognition as sr
import webbrowser
import edge_tts
import asyncio
import pygame
import os
import time
import urllib.parse
import requests
import subprocess
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import screen_brightness_control as sbc

conversation = [
    {
        "role": "system",
        "content": "You are a friendly personal voice assistant. Give clear, natural and concise answers. Speak in a conversational way."
    }
]

# Initialize
recognizer = sr.Recognizer()
VOICE = "en-US-AriaNeural"
async def generate_voice(text):
    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save("assistant_voice.mp3")


def speak(text):
    print("Assistant:", text)

    try:
        asyncio.run(generate_voice(text))

        pygame.mixer.init()
        pygame.mixer.music.load("assistant_voice.mp3")
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)

        pygame.mixer.music.unload()

    except Exception as e:
        print("Voice Error:", e)

def play_spotify_song(query):
    speak("Searching Spotify for " + query)

    search_url = "https://open.spotify.com/search/" + urllib.parse.quote(query)

    webbrowser.open(search_url)
    time.sleep(5)

    speak("Please select your song and start playing.")


def listen():
    with sr.Microphone() as source:
        print("\nListening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)

        try:
            audio = recognizer.listen(
                source,
                timeout=5,
                phrase_time_limit=10
            )

            command = recognizer.recognize_google(audio).lower()
            print("You:", command)
            return command

        except sr.WaitTimeoutError:
            return ""

        except sr.UnknownValueError:
            speak("Sorry, I couldn't understand.")
            return ""

        except sr.RequestError:
            speak("Speech recognition service is unavailable.")
            return ""

def ask_ollama(question):

    global conversation

    url = "http://localhost:11434/api/chat"

    conversation.append({
        "role": "user",
        "content": question
    })

    data = {
        "model": "llama3.2:3b",
        "messages": conversation,
        "stream": False
    }

    try:
        response = requests.post(url, json=data, timeout=120)
        response.raise_for_status()

        result = response.json()
        answer = result["message"]["content"]

        conversation.append({
            "role": "assistant",
            "content": answer
        })

        return answer

    except Exception as e:
        return "Sorry, I am having trouble connecting to my AI brain."

def control_volume(action):

    devices = AudioUtilities.GetSpeakers()
    volume = devices.EndpointVolume

    current = volume.GetMasterVolumeLevelScalar()

    if action == "increase":
        new_volume = min(current + 0.10, 1.0)
        volume.SetMasterVolumeLevelScalar(new_volume, None)
        speak("Volume increased.")

    elif action == "decrease":
        new_volume = max(current - 0.10, 0.0)
        volume.SetMasterVolumeLevelScalar(new_volume, None)
        speak("Volume decreased.")

    elif action == "unmute":
        volume.SetMute(0, None)

        if volume.GetMute() == 0:
            speak("Volume successfully restored.")
        else:
            speak("Sorry, I couldn't unmute the system.")

    elif action == "mute":
        volume.SetMute(1, None)
        speak("Volume muted.")

def control_brightness(action, value=None):

    try:
        current = sbc.get_brightness()[0]

        if action == "increase":
            new_value = min(current + 10, 100)

        elif action == "decrease":
            new_value = max(current - 10, 0)

        elif action == "set":
            new_value = max(0, min(value, 100))

        sbc.set_brightness(new_value)

        speak(f"Brightness set to {new_value} percent.")

    except Exception as e:
        print("Brightness Error:", e)
        speak("Sorry, I couldn't change the brightness.")

def process_command(command):

    command = command.lower().strip()

    # OPEN GOOGLE
    if any(word in command for word in [
        "open google", "launch google", "start google", "go to google"
    ]):
        speak("Opening Google.")
        webbrowser.open("https://www.google.com")
        time.sleep(2)

    # OPEN YOUTUBE
    elif any(word in command for word in [
        "open youtube", "launch youtube", "start youtube", "go to youtube"
    ]):
        speak("Opening YouTube.")
        webbrowser.open("https://www.youtube.com")
        time.sleep(2)

    # OPEN SPOTIFY
    elif any(word in command for word in [
        "open spotify", "launch spotify", "start spotify", "go to spotify"
    ]):
        speak("Opening Spotify.")
        webbrowser.open("https://open.spotify.com")
        time.sleep(2)
    elif "open notepad" in command:
        speak("Opening Notepad.")
        subprocess.Popen("notepad.exe")

    elif "open calculator" in command:
        speak("Opening Calculator.")
        subprocess.Popen("calc.exe")

    elif "open file explorer" in command or "open files" in command:
        speak("Opening File Explorer.")
        subprocess.Popen("explorer.exe")

    elif "open task manager" in command:
        speak("Opening Task Manager.")
        subprocess.Popen("taskmgr.exe")

    elif "open settings" in command:
        speak("Opening Settings.")
        subprocess.Popen(["explorer.exe", "ms-settings:"])

    elif "open command prompt" in command:
        speak("Opening Command Prompt.")
        subprocess.Popen("cmd.exe")

    elif "increase volume" in command or "volume up" in command:
        control_volume("increase")

    elif "decrease volume" in command or "volume down" in command:
        control_volume("decrease")


    elif "unmute" in command:
        control_volume("unmute")

    elif "mute" in command:
        control_volume("mute")
    # SEARCH GOOGLE
    elif "search google for" in command:
        query = command.replace("search google for", "").strip()

        if query:
            speak("Searching Google for " + query)
            search_url = "https://www.google.com/search?q=" + urllib.parse.quote(query)
            webbrowser.open(search_url)
            time.sleep(2)
        else:
            speak("What should I search for?")

    # SEARCH YOUTUBE
    elif "search youtube for" in command:
        query = command.replace("search youtube for", "").strip()

        if query:
            speak("Searching YouTube for " + query)
            search_url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
            webbrowser.open(search_url)
            time.sleep(2)
        else:
            speak("What should I search for?")

    # PLAY SONG ON SPOTIFY
    elif command.startswith("play "):
        song = command.replace("play ", "", 1).strip()

        if song:
            play_spotify_song(song)

    # EXIT
    elif any(word in command for word in [
        "exit", "stop assistant", "quit assistant", "close assistant"
    ]):
        speak("Goodbye! Have a nice dayy.")
        return False

    elif "set brightness to" in command:
        try:
            value = int(command.split("set brightness to")[1].strip().replace("%", ""))
            control_brightness("set", value)
        except ValueError:
            speak("Please tell me a valid brightness percentage.")

    elif "increase brightness" in command or "brightness up" in command:
        control_brightness("increase")

    elif "decrease brightness" in command or "brightness down" in command:
        control_brightness("decrease")

    elif "maximum brightness" in command:
        control_brightness("set", 100)

    elif "minimum brightness" in command:
        control_brightness("set", 0)

    else:
        answer = ask_ollama(command)
        speak(answer)

    return True

# Main program
if __name__ == "__main__":

    speak("Helloow! I am your voice assistant siri.")

    while True:

        command = listen()

        if "siri" in command:

            speak("Yes, how can I help you?")

            command = listen()

            if command:
                if not process_command(command):
                    break
