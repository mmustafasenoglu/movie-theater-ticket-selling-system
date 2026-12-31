"""Encode actual Chrome screencast frames from the recorded Selenium test run."""
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CAPTURES = ROOT / 'tmp/assignment5/browser-recording'
OUTPUT = ROOT / 'output/demo/selenium_browser_execution.mp4'
ORDER = [
    ('catalogShowtimesAndSeatMapHavePositiveAndNegativePaths', 'US1-US3: catalog, future showtimes and seat availability'),
    ('bookingValidAndInvalidCustomerInput', 'US4-US5: invalid e-mail, correction and Pending booking'),
    ('failedDemoPaymentCanBeRetriedAndIssuesTicketOnSuccess', 'US6: failed payment, retry, Confirmed booking and Issued ticket'),
    ('expiredHoldReleasesSeatAndRejectsCheckout', 'US7: expired hold, rejected payment and released seat'),
    ('customerNameCannotExecuteMarkupInTheBrowser', 'Security: customer markup is displayed as text'),
]

def run(*args):
    subprocess.run(args, check=True)

def build():
    parts=[]
    for index,(name,label) in enumerate(ORDER):
        folder=CAPTURES/name
        events=[json.loads(line) for line in (folder/'frames.jsonl').read_text().splitlines()]
        assert events
        listing=folder/'sequence.txt'
        lines=[]
        for i,event in enumerate(events):
            canvas=Image.new('RGB',(1280,720),'#0b1018')
            draw=ImageDraw.Draw(canvas)
            font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
            draw.text((30,12),'ACTUAL SELENIUM / CHROME CAPTURE - 0.25x speed',font=font,fill='white')
            draw.text((30,43),label,font=font,fill='#e9a06e')
            with Image.open(folder/event['file']) as image:
                image=ImageOps.contain(image,(1280,640))
                canvas.paste(image,((1280-image.width)//2,80))
            rendered=folder/f'rendered-{i:05d}.png'
            canvas.save(rendered)
            delta=(events[i+1]['seconds']-event['seconds']) if i+1<len(events) else .75
            lines += [f"file '{rendered}'", f'duration {max(.04,delta*4):.5f}']
        lines.append(f"file '{rendered}'")
        listing.write_text('\n'.join(lines)+'\n')
        title=folder/'title.txt'
        title.write_text('ACTUAL SELENIUM / CHROME CAPTURE - 0.25x speed\n'+label)
        part=folder/'clip.mp4'
        filters='fps=24'
        run('ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(listing),
            '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-vf',filters,'-shortest',
            '-c:v','libx264','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-c:a','aac',str(part))
        parts.append(part)
    concat=CAPTURES/'clips.txt'
    concat.write_text(''.join(f"file '{part}'\n" for part in parts))
    run('ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(concat),
        '-c:v','copy','-ar','22050','-ac','1','-c:a','aac','-movflags','+faststart',str(OUTPUT))
    print(OUTPUT)

if __name__=='__main__': build()
