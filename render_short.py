import os, pathlib, subprocess, json
from google import genai
from media import generate_image, narrate

def main():
    if os.getenv("ALLOW_PAID_IMAGES") != "true":
        raise SystemExit("Paid image generation disabled; billing approval required.")
    out=pathlib.Path("output")
    out.mkdir(exist_ok=True)
    recipe=json.loads((out/"recipe.json").read_text())
    prompts=recipe["scenes"]
    if len(prompts)!=6:
        raise ValueError("Expected exactly six scenes")
    client=genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    from datetime import datetime, timezone, timedelta
    voice=os.getenv("RECIPE_VOICE") or ("Charon" if datetime.now(timezone(timedelta(hours=5,minutes=30))).toordinal()%2 else "Kore")
    narrate(client,recipe["narration"],voice,out/"voice.wav")
    duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(out/"voice.wav")]))
    if not 20<=duration<=60:
        raise ValueError("Narration outside permitted duration")
    total=max(45,duration)
    frames=__import__("math").ceil(total*30/6)
    for i,prompt in enumerate(prompts):
        image=out/f"scene{i}.png"
        generate_image(client,prompt+"; photorealistic Andhra kitchen, vertical composition, no text",image)
        subprocess.run(["ffmpeg","-y","-i",str(image),"-vf",f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='min(1.12,1+0.0004*on)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=30,setsar=1","-frames:v",str(frames),"-c:v","libx264","-pix_fmt","yuv420p",str(out/f"scene{i}.mp4")],check=True)
    (out/"concat.txt").write_text("\n".join(f"file 'scene{i}.mp4'" for i in range(6)))
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(out/"concat.txt"),"-i",str(out/"voice.wav"),"-c:v","copy","-c:a","aac","-af","apad","-t",str(total),"-movflags","+faststart",str(out/"short.mp4")],check=True)
if __name__=="__main__":
    main()
