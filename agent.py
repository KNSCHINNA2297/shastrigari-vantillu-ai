import os, json, datetime, pathlib, subprocess, wave
from zoneinfo import ZoneInfo

def main():
    from google import genai
    from google.genai import types
    from google.cloud import texttospeech
    from google.oauth2 import service_account
    today = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).date()
    out = pathlib.Path("output"); out.mkdir(exist_ok=True)
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""Create an original Andhra vegetarian recipe short for {today}. Required dish: {os.environ.get('RECIPE_DISH', 'choose an Andhra vegetarian dish')}. First scene must show the finished dish; remaining scenes show ingredients and cooking in order. No eggs, meat or fish. Return JSON with title, description, narration (natural Telugu, about 90 words), and scenes (exactly 6 English photorealistic vertical food image prompts, consistent ingredients and utensils). Include quantities and safe cooking instructions. No health claims."""
    import time
    from google.genai import errors
    for attempt in range(4):
        try:
            result = client.models.generate_content(model=os.environ.get("TEXT_MODEL","gemini-3.5-flash-lite"), contents=prompt, config=types.GenerateContentConfig(response_mime_type="application/json", response_schema={"type":"OBJECT","properties":{"title":{"type":"STRING"},"description":{"type":"STRING"},"narration":{"type":"STRING"},"scenes":{"type":"ARRAY","items":{"type":"STRING"},"minItems":6,"maxItems":6}},"required":["title","description","narration","scenes"]}))
            break
        except errors.APIError as exc:
            if exc.code not in (500, 502, 503, 504) or attempt == 3:
                raise
            delay = 15 * 2**attempt
            print(f"Temporary AI service error; retrying in {delay}s")
            time.sleep(delay)
    recipe = json.loads(result.text)
    if isinstance(recipe, list) and len(recipe) == 1:
        recipe = recipe[0]
    if not isinstance(recipe, dict) or not all(isinstance(recipe.get(k),str) and recipe[k].strip() for k in ("title","description","narration")) or not isinstance(recipe.get("scenes"),list) or len(recipe["scenes"]) != 6 or not all(isinstance(s,str) and s.strip() for s in recipe["scenes"]):
        raise ValueError("Invalid recipe schema; stopping before paid media")
    (out/"recipe.json").write_text(json.dumps(recipe,ensure_ascii=False),encoding="utf-8")
    if os.environ.get("ENABLE_MEDIA") != "true":
        print("Recipe draft only; media disabled."); return
    creds = service_account.Credentials.from_service_account_info(json.loads(os.environ["GOOGLE_TTS_CREDENTIALS"]))
    tts = texttospeech.TextToSpeechClient(credentials=creds)
    gender = texttospeech.SsmlVoiceGender.MALE if today.toordinal()%2 else texttospeech.SsmlVoiceGender.FEMALE
    audio = tts.synthesize_speech(input=texttospeech.SynthesisInput(text=recipe["narration"]),voice=texttospeech.VoiceSelectionParams(language_code="te-IN",ssml_gender=gender),audio_config=texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.LINEAR16))
    (out/"voice.wav").write_bytes(audio.audio_content)
    with wave.open(str(out/"voice.wav")) as w: duration=w.getnframes()/w.getframerate()
    if not 20 <= duration <= 60: raise ValueError("Narration duration outside test limits")
    for i, scene in enumerate(recipe["scenes"]):
        response=client.models.generate_images(model=os.environ["IMAGE_MODEL"],prompt=scene,config=types.GenerateImagesConfig(number_of_images=1,aspect_ratio="9:16"))
        (out/f"scene{i}.png").write_bytes(response.generated_images[0].image.image_bytes)
        subprocess.run(["ffmpeg","-y","-i",str(out/f"scene{i}.png"),"-vf","scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='min(zoom+0.0005,1.1)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=250:s=1080x1920:fps=25","-t",str(max(45,duration)/6),"-an","-c:v","libx264","-pix_fmt","yuv420p",str(out/f"clip{i}.mp4")],check=True)
    (out/"concat.txt").write_text("".join(f"file 'clip{i}.mp4'\n" for i in range(6)))
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(out/"concat.txt"),"-i",str(out/"voice.wav"),"-af","apad","-c:v","copy","-c:a","aac","-shortest",str(out/"short.mp4")],check=True)
    print("Draft video rendered. No upload performed.")

if __name__ == "__main__":
    main()
