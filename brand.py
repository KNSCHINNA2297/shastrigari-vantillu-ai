import pathlib, subprocess, os
from google import genai
from media import narrate
from datetime import datetime, timezone, timedelta
p=pathlib.Path("output")
def run(*args): subprocess.run(["ffmpeg","-y",*map(str,args)],check=True)
def duration(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(f)]))
def main():
    client=genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    voice=os.getenv("RECIPE_VOICE") or ("Charon" if datetime.now(timezone(timedelta(hours=5,minutes=30))).toordinal()%2 else "Kore")
    font="/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf"
    # Pango via ImageMagick provides Telugu shaping.
    def label(name, text, size):
        subprocess.run(["convert","-background","none","-fill","#FFF2CF","-font",font,"-pointsize",str(size),"-gravity","center","-size","960x", "pango:"+text,str(p/name)],check=True)
    label("logo.png","శాస్త్రిగారి వంటిల్లు",70)
    label("welcome.png","మీ అందరికీ సుస్వాగతం!",55)
    label("subscribe.png","లైక్ • షేర్ • సబ్‌స్క్రైబ్",58)
    narrate(client,"నమస్కారం అండీ! శాస్త్రిగారి వంటింటికి సుస్వాగతం!",voice,p/"intro.wav")
    narrate(client,"మన వంటకం నచ్చితే లైక్ చేయండి, షేర్ చేయండి, సబ్‌స్క్రైబ్ చేసుకోండి. ధన్యవాదాలు!",voice,p/"outro.wav")
    src=p/"short.mp4"
    run("-i",src,"-frames:v","1",p/"cover.png")
    def card(name, audio, label_file):
        d=duration(p/audio)+0.3
        run("-loop","1","-i",p/"cover.png","-i",p/"logo.png","-i",p/label_file,"-i",p/audio,"-filter_complex","[0:v]scale=1080:1920,boxblur=18:2,eq=brightness=-0.32[b];[b][1:v]overlay=(W-w)/2:680[c];[c][2:v]overlay=(W-w)/2:1000,setsar=1[v]","-map","[v]","-map","3:a","-af","apad","-t",d,"-r","30","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1",p/name)
    card("intro.mp4","intro.wav","welcome.png")
    card("outro.mp4","outro.wav","subscribe.png")
    run("-i",src,"-i",p/"logo.png","-filter_complex","[1:v]scale=400:-1[l];[0:v][l]overlay=W-w-24:35,setsar=1[v]","-map","[v]","-map","0:a","-r","30","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1",p/"body.mp4")
    run("-i",p/"intro.mp4","-i",p/"body.mp4","-i",p/"outro.mp4","-filter_complex","[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]","-map","[v]","-map","[a]","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",p/"branded.mp4")
    (p/"branded.mp4").replace(src)
if __name__=="__main__": main()
