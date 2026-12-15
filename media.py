import os, pathlib, wave, subprocess
from google import genai
from google.genai import types

def generate_image(client, prompt, path):
    response = client.models.generate_content(model="gemini-3.1-flash-lite-image", contents=prompt, config=types.GenerateContentConfig(response_modalities=["IMAGE"]))
    for part in response.candidates[0].content.parts:
        if part.inline_data and part.inline_data.mime_type.startswith("image/"):
            path.write_bytes(part.inline_data.data)
            return
    raise RuntimeError("No image returned")

def narrate(client, text, voice, path):
    response = client.models.generate_content(model="gemini-3.8-flash-lite-tts", contents="Read aloud naturally in Andhra Telugu, warm cooking presenter style: "+text, config=types.GenerateContentConfig(response_modalities=["AUDIO"], speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
    for part in response.candidates[0].content.parts:
        if part.inline_data and part.inline_data.mime_type.startswith("audio/"):
            data=part.inline_data.data
            if data[:4]==b"RIFF":
                path.write_bytes(data)
            else:
                import re
                mime=part.inline_data.mime_type
                rate=re.search(r"rate=(\d+)",mime)
                with wave.open(str(path),"wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(rate.group(1)) if rate else 24000); w.writeframes(data)
            return
    raise RuntimeError("No audio returned")

def main():
    out=pathlib.Path("output"); out.mkdir(exist_ok=True)
    client=genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    generate_image(client,"Photorealistic vertical 9:16 close-up of Andhra pesarattu on a steel plate with ginger chutney, natural kitchen light, no text",out/"food.png")
    text="నమస్కారం! శాస్త్రిగారి వంటింటికి స్వాగతం. ఈ రోజు రుచికరమైన పెసరట్టు తయారు చేద్దాం."
    for voice, name in [("Charon","male"),("Kore","female")]:
        narrate(client,text,voice,out/(name+".wav"))
    subprocess.run(["ffmpeg","-y","-loop","1","-i",str(out/"food.png"),"-i",str(out/"female.wav"),"-vf","scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest","-t","15",str(out/"preview.mp4")],check=True)

if __name__=="__main__":
    main()
