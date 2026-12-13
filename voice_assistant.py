"""Голосовой ассистент «Аида»: Google STT, слово активации и гипотезы."""
import sys
from datetime import datetime
from pathlib import Path

try:
    import speech_recognition as sr
except ImportError:
    sr = None  # позволяет запускать офлайн-тесты логики без установленной библиотеки

ACTIVATION_WORDS = ("аида", "айда")
LOG_FILE = Path("log_speech.txt")


def has_activation(text):
    words = text.lower().replace("ё", "е").split()
    return any(word.strip(".,!?;:") in ACTIVATION_WORDS for word in words)


def react(text):
    t = text.lower()
    if "спасибо" in t:
        return "Пожалуйста! Рада помочь."
    if "музык" in t:
        return "Я пока не включаю музыку, но могу помочь подобрать трек."
    if "погод" in t:
        return "Проверь актуальный прогноз погоды в надёжном приложении."
    if "привет" in t:
        return "Привет! Чем могу помочь?"
    return "Я услышала тебя. Уточни, что именно нужно сделать."


def log_line(spoken, recognized, activated):
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
                f"Произнесено: {spoken} | Распознано: {recognized} | "
                f"Активация: {'да' if activated else 'нет'}\n")


def process_recognized(spoken, recognized):
    activated = has_activation(recognized)
    print("Распознано:", recognized)
    print("Слово активации:", "обнаружено" if activated else "не обнаружено")
    log_line(spoken, recognized, activated)
    if activated:
        # Удаляем имя активации из фразы перед реакцией.
        cleaned = recognized.lower()
        for word in ACTIVATION_WORDS:
            cleaned = cleaned.replace(word, "").strip(" ,.!?")
        print("Аида:", react(cleaned))
    else:
        print("Фраза проигнорирована: сначала произнесите «Аида».")


def print_hypotheses(result):
    print("Гипотезы распознавания (show_all=True):")
    if not result:
        print("Сервис не вернул гипотез.")
    elif isinstance(result, dict):
        alternatives = result.get("alternative", [])
        if alternatives:
            for i, item in enumerate(alternatives, 1):
                print(f"  {i}. {item.get('transcript', '(нет текста)')}")
        else:
            print(result)
    else:
        print(result)


def recognize_audio(recognizer, audio):
    result = recognizer.recognize_google(audio, language="ru-RU", show_all=True)
    print_hypotheses(result)
    if isinstance(result, dict) and result.get("alternative"):
        return result["alternative"][0].get("transcript", "")
    if isinstance(result, str):
        return result
    return ""


def from_wav(path):
    if sr is None:
        print("Сначала установите зависимости: py -m pip install -r requirements.txt")
        return
    recognizer = sr.Recognizer()
    with sr.AudioFile(str(path)) as source:
        audio = recognizer.record(source)
    try:
        recognized = recognize_audio(recognizer, audio)
        process_recognized(str(path), recognized)
    except sr.UnknownValueError:
        print("Не удалось распознать речь.")
    except sr.RequestError as exc:
        print("Проблема со связью/сервисом распознавания:", exc)


def from_microphone():
    if sr is None:
        print("Сначала установите зависимости: py -m pip install -r requirements.txt")
        return
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print("Настройка на фоновый шум...")
            recognizer.adjust_for_ambient_noise(source, duration=1)
            print("Говорите. Ожидание начала речи — 5 секунд; длина фразы — до 8 секунд.")
            while True:
                try:
                    audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
                    recognized = recognize_audio(recognizer, audio)
                    process_recognized("микрофон", recognized)
                except sr.WaitTimeoutError:
                    print("Речь не обнаружена за 5 секунд.")
                except sr.UnknownValueError:
                    print("Не удалось распознать речь.")
                except sr.RequestError as exc:
                    print("Проблема со связью/сервисом распознавания:", exc)
                except KeyboardInterrupt:
                    print("\nОстановка.")
                    break
    except (AttributeError, OSError) as exc:
        print("Микрофон недоступен. Используйте WAV-файлы как резервный режим.", exc)


def demo():
    samples = [
        ("Аида, привет", "Аида привет"),
        ("Расскажи погоду", "Расскажи погоду"),
        ("Аида, спасибо", "Аида спасибо"),
        ("Айда, расскажи про музыку", "Айда расскажи про музыку"),
        ("Как дела, Аида?", "Как дела Аида"),
        ("Включи музыку", "Включи музыку"),
    ]
    print("Демонстрация логики на учебных строках (это НЕ реальное распознавание микрофона):")
    for spoken, recognized in samples:
        process_recognized(spoken, recognized)


def main():
    args = sys.argv[1:]
    if "--demo" in args:
        demo()
        return
    wav_files = [a for a in args if not a.startswith("--")]
    if wav_files:
        for path in wav_files:
            if not Path(path).is_file():
                print(f"Файл не найден: {path}")
                continue
            from_wav(path)
    else:
        from_microphone()


if __name__ == "__main__":
    main()
