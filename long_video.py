import os,json,pathlib,subprocess,math
from google import genai
from google.genai import types
from media import generate_image,narrate
p=pathlib.Path("output");p.mkdir(exist_ok=True)
def run(*a): subprocess.run(["ffmpeg","-y",*map(str,a)],check=True)
def duration(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(f)]))
def main():
    if os.getenv("ALLOW_PAID_IMAGES")!="true": raise SystemExit("Approval required")
    client=genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    schema={"type":"OBJECT","properties":{"title":{"type":"STRING"},"description":{"type":"STRING"},"scenes":{"type":"ARRAY","minItems":10,"maxItems":10,"items":{"type":"OBJECT","properties":{"narration":{"type":"STRING"},"image":{"type":"STRING"}},"required":["narration","image"]}}},"required":["title","description","scenes"]}
    prompt="""Write an original five-minute Andhra vegetarian Gutti Vankaya Kura cooking tutorial in natural Andhra Telugu. Exactly ten scenes, each 45-55 Telugu words of narration, each with English photorealistic landscape 16:9 image prompt. Start with finished curry and welcome to శాస్త్రిగారి వంటిల్లు, then ingredients with quantities, preparation, stuffing, tempering, simmering until tender, tips, serving and final like share subscribe. Consistent small purple brinjals and utensils. No eggs or meat, no health claims. Accurate safe recipe. Title and description for YouTube."""
    result=client.models.generate_content(model="gemini-3.5-flash-lite",contents=prompt,config=types.GenerateContentConfig(response_mime_type="application/json",response_schema=schema))
    recipe=json.loads(result.text)
    if not isinstance(recipe,dict) or len(recipe.get("scenes",[]))!=10: raise ValueError("Invalid scene count")
    (p/"recipe.json").write_text(json.dumps(recipe,ensure_ascii=False),encoding="utf-8")
    durations=[]
    for i,s in enumerate(recipe["scenes"]):
        narrate(client,s["narration"],"Kore",p/f"voice{i}.wav")
        durations.append(duration(p/f"voice{i}.wav"))
    total=sum(durations)
    if not 180<=total<=420: raise ValueError(f"Narration duration unsuitable: {total}")
    # Fit narration to 290 seconds, leaving ten seconds for final serving hold.
    speed=total/290
    subprocess.run(["convert","-background","none","-fill","#FFF2CF","-font","/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf","-pointsize","42","-gravity","center","-size","640x","pango:శాస్త్రిగారి వంటిల్లు",str(p/"logo.png")],check=True)
    for i,s in enumerate(recipe["scenes"]):
        generate_image(client,s["image"]+"; landscape 16:9, realistic Andhra home kitchen, no text",p/f"image{i}.png")
        d=durations[i]/speed+(10 if i==9 else 0)
        frames=round(d*30)
        run("-i",p/f"image{i}.png","-i",p/"logo.png","-i",p/f"voice{i}.wav","-filter_complex",f"[0:v]scale=2560:1440:force_original_aspect_ratio=increase,crop=2560:1440,zoompan=z='min(1.12,1+0.00012*on)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1920x1080:fps=30,setsar=1[b];[1:v]scale=420:-1[l];[b][l]overlay=W-w-24:24[v]","-map","[v]","-map","2:a","-af",f"atempo={speed},apad","-t",d,"-c:v","libx264","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1",p/f"clip{i}.mp4")
    (p/"concat.txt").write_text("\n".join(f"file 'clip{i}.mp4'" for i in range(10)))
    run("-f","concat","-safe","0","-i",p/"concat.txt","-vf","tpad=stop_mode=clone:stop_duration=1","-af","apad","-t","300","-c:v","libx264","-preset","fast","-c:a","aac","-movflags","+faststart",p/"gutti-vankaya-5min.mp4")
    print("Final duration:",duration(p/"gutti-vankaya-5min.mp4"))
if __name__=="__main__": main()
